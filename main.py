from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from datetime import datetime, date
import json
import os

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from database import SessionLocal, engine
from models import Base, User, Metric, Company
from schemas import UserLogin, MetricCreate, CompanyCreate, UserCreate, CompanyRegister, CompanyPlanUpdate
from auth import create_token, get_current_user
from optimizer import otimizar_maquina

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Ecocompute Analytics API Multiempresas")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

PLANS = {
    "Starter": {
        "price": "R$39,90/mês",
        "machine_limit": 3,
        "payment_link": "https://mpago.la/1qh6e6A"
    },
    "Pro": {
        "price": "R$97,90/mês",
        "machine_limit": 15,
        "payment_link": "https://mpago.la/28vsFpx"
    },
    "Business": {
        "price": "R$297,90/mês",
        "machine_limit": 50,
        "payment_link": "https://mpago.la/2nmqvji"
    }
}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def home():
    return {"mensagem": "Ecocompute Analytics API Multiempresas rodando"}


@app.get("/plans")
def listar_planos():
    return PLANS


@app.post("/register-company")
def cadastrar_empresa_com_usuario(data: CompanyRegister, db: Session = Depends(get_db)):
    empresa_existente = db.query(Company).filter(Company.name == data.company_name).first()

    if empresa_existente:
        raise HTTPException(status_code=400, detail="Empresa já existe")

    usuario_existente = db.query(User).filter(User.username == data.username).first()

    if usuario_existente:
        raise HTTPException(status_code=400, detail="Usuário já existe")

    plano = PLANS["Starter"]

    empresa = Company(
        name=data.company_name,
        plan="Starter",
        subscription_status="trial",
        machine_limit=plano["machine_limit"],
        payment_link=plano["payment_link"]
    )

    db.add(empresa)
    db.commit()
    db.refresh(empresa)

    usuario = User(
        username=data.username,
        password=data.password,
        company_id=empresa.id
    )

    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    return {
        "mensagem": "Empresa cadastrada com sucesso",
        "company_id": empresa.id,
        "company_name": empresa.name,
        "plan": empresa.plan,
        "subscription_status": empresa.subscription_status,
        "machine_limit": empresa.machine_limit,
        "payment_link": empresa.payment_link,
        "user_id": usuario.id,
        "username": usuario.username
    }


@app.post("/companies")
def criar_empresa(data: CompanyCreate, db: Session = Depends(get_db)):
    empresa_existente = db.query(Company).filter(Company.name == data.name).first()

    if empresa_existente:
        raise HTTPException(status_code=400, detail="Empresa já existe")

    plano = PLANS["Starter"]

    empresa = Company(
        name=data.name,
        plan="Starter",
        subscription_status="trial",
        machine_limit=plano["machine_limit"],
        payment_link=plano["payment_link"]
    )

    db.add(empresa)
    db.commit()
    db.refresh(empresa)

    return empresa


@app.get("/companies")
def listar_empresas(db: Session = Depends(get_db)):
    return db.query(Company).order_by(Company.id.asc()).all()


@app.post("/users")
def criar_usuario(data: UserCreate, db: Session = Depends(get_db)):
    usuario_existente = db.query(User).filter(User.username == data.username).first()

    if usuario_existente:
        raise HTTPException(status_code=400, detail="Usuário já existe")

    empresa = db.query(Company).filter(Company.id == data.company_id).first()

    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa não encontrada")

    usuario = User(
        username=data.username,
        password=data.password,
        company_id=data.company_id
    )

    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    return {
        "id": usuario.id,
        "username": usuario.username,
        "company_id": usuario.company_id
    }


@app.post("/login")
def login(data: UserLogin, db: Session = Depends(get_db)):
    usuario = db.query(User).filter(
        User.username == data.username,
        User.password == data.password
    ).first()

    if not usuario:
        raise HTTPException(status_code=401, detail="Login inválido")

    empresa = db.query(Company).filter(Company.id == usuario.company_id).first()

    company_id = usuario.company_id if usuario.company_id else 1

    token = create_token({
        "sub": usuario.username,
        "user_id": usuario.id,
        "company_id": company_id
    })

    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": usuario.id,
        "company_id": company_id,
        "company_name": empresa.name if empresa else "Empresa não identificada",
        "plan": empresa.plan if empresa else "Starter",
        "subscription_status": empresa.subscription_status if empresa else "trial",
        "machine_limit": empresa.machine_limit if empresa else 3
    }


@app.get("/my-plan")
def meu_plano(
    usuario=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = usuario.get("company_id", 1)

    empresa = db.query(Company).filter(Company.id == company_id).first()

    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa não encontrada")

    return {
        "company_id": empresa.id,
        "company_name": empresa.name,
        "plan": empresa.plan or "Starter",
        "subscription_status": empresa.subscription_status or "trial",
        "machine_limit": empresa.machine_limit or 3,
        "payment_link": empresa.payment_link
    }


@app.put("/my-plan")
def atualizar_plano(
    data: CompanyPlanUpdate,
    usuario=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = usuario.get("company_id", 1)

    empresa = db.query(Company).filter(Company.id == company_id).first()

    if not empresa:
        raise HTTPException(status_code=404, detail="Empresa não encontrada")

    if data.plan not in PLANS:
        raise HTTPException(status_code=400, detail="Plano inválido")

    plano = PLANS[data.plan]

    empresa.plan = data.plan
    empresa.subscription_status = "active"
    empresa.machine_limit = plano["machine_limit"]
    empresa.payment_link = plano["payment_link"]

    db.commit()
    db.refresh(empresa)

    return {
        "mensagem": "Plano atualizado com sucesso",
        "company_id": empresa.id,
        "company_name": empresa.name,
        "plan": empresa.plan,
        "subscription_status": empresa.subscription_status,
        "machine_limit": empresa.machine_limit,
        "payment_link": empresa.payment_link
    }


@app.post("/metrics")
def receber_metricas(data: MetricCreate, db: Session = Depends(get_db)):
    company_id = data.company_id if data.company_id else 1

    empresa = db.query(Company).filter(Company.id == company_id).first()

    if empresa:
        limite = empresa.machine_limit or 3

        maquinas_existentes = db.query(Metric.machine_id).filter(
            Metric.company_id == company_id
        ).distinct().all()

        maquinas = [m[0] for m in maquinas_existentes]

        if data.machine_id not in maquinas and len(maquinas) >= limite:
            raise HTTPException(
                status_code=403,
                detail=f"Limite de máquinas atingido no plano {empresa.plan}. Faça upgrade para adicionar mais máquinas."
            )

    energy = round(data.cpu * 0.0005, 4)
    co2 = round(energy * 0.4, 4)

    processos = []

    if data.processes:
        try:
            processos = [p.dict() for p in data.processes]
        except:
            processos = []

    nova = Metric(
        company_id=company_id,
        machine_id=data.machine_id,
        cpu=data.cpu,
        ram=data.ram,
        energy=energy,
        co2=co2,
        processes_json=json.dumps(processos),
        created_at=datetime.utcnow()
    )

    db.add(nova)
    db.commit()
    db.refresh(nova)

    return {
        "mensagem": "Métrica salva com sucesso",
        "id": nova.id,
        "company_id": nova.company_id,
        "machine_id": nova.machine_id
    }


@app.get("/metrics")
def listar_metricas(
    usuario=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = usuario.get("company_id", 1)

    metricas = db.query(Metric).filter(
        Metric.company_id == company_id
    ).order_by(Metric.id.asc()).all()

    resultado = []

    for m in metricas:
        try:
            processos = json.loads(m.processes_json) if m.processes_json else []
        except:
            processos = []

        resultado.append({
            "id": m.id,
            "company_id": m.company_id,
            "machine_id": m.machine_id,
            "cpu": m.cpu,
            "ram": m.ram,
            "energy": m.energy,
            "co2": m.co2,
            "created_at": m.created_at.isoformat() if m.created_at else None,
            "processes": processos
        })

    return resultado


@app.get("/ranking")
def ranking(
    usuario=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = usuario.get("company_id", 1)

    metricas = db.query(Metric).filter(
        Metric.company_id == company_id
    ).order_by(Metric.energy.desc()).limit(10).all()

    return [
        {
            "id": m.id,
            "company_id": m.company_id,
            "machine_id": m.machine_id,
            "cpu": m.cpu,
            "ram": m.ram,
            "energy": m.energy,
            "co2": m.co2,
            "created_at": m.created_at.isoformat() if m.created_at else None
        }
        for m in metricas
    ]


@app.get("/optimization")
def optimization(
    usuario=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = usuario.get("company_id", 1)

    ultima = db.query(Metric).filter(
        Metric.company_id == company_id
    ).order_by(Metric.id.desc()).first()

    if not ultima:
        return {
            "recomendacoes": [],
            "processes": []
        }

    try:
        processos = json.loads(ultima.processes_json) if ultima.processes_json else []
    except:
        processos = []

    recomendacoes = []

    if ultima.cpu >= 80:
        recomendacoes.append("CPU alta detectada.")

    if ultima.ram >= 85:
        recomendacoes.append("RAM alta detectada.")

    for p in processos:
        if p.get("cpu", 0) >= 20:
            recomendacoes.append(f"Processo {p.get('name')} consumindo muita CPU.")

        if p.get("memory", 0) >= 10:
            recomendacoes.append(f"Processo {p.get('name')} consumindo muita memória.")

    return {
        "company_id": ultima.company_id,
        "machine_id": ultima.machine_id,
        "cpu": ultima.cpu,
        "ram": ultima.ram,
        "processes": processos,
        "recomendacoes": recomendacoes
    }


@app.post("/optimize")
def optimize_machine(usuario=Depends(get_current_user)):
    return otimizar_maquina()


@app.post("/auto-optimize")
def auto_optimize(
    usuario=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = usuario.get("company_id", 1)

    ultima = db.query(Metric).filter(
        Metric.company_id == company_id
    ).order_by(Metric.id.desc()).first()

    if not ultima:
        return {
            "executado": False,
            "motivo": "Nenhuma métrica encontrada."
        }

    motivos = []

    if ultima.cpu >= 85:
        motivos.append(f"CPU alta ({ultima.cpu}%)")

    if ultima.ram >= 90:
        motivos.append(f"RAM alta ({ultima.ram}%)")

    if len(motivos) == 0:
        return {
            "executado": False,
            "motivo": "Nenhuma otimização necessária."
        }

    resultado = otimizar_maquina()

    return {
        "executado": True,
        "motivo": motivos,
        "resultado": resultado
    }


@app.get("/report")
def report(
    usuario=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = usuario.get("company_id", 1)

    empresa = db.query(Company).filter(Company.id == company_id).first()

    metricas = db.query(Metric).filter(
        Metric.company_id == company_id
    ).all()

    if not metricas:
        return {
            "company_id": company_id,
            "company_name": empresa.name if empresa else "Empresa não identificada",
            "plan": empresa.plan if empresa else "Starter",
            "subscription_status": empresa.subscription_status if empresa else "trial",
            "machine_limit": empresa.machine_limit if empresa else 3,
            "mensagem": "Nenhuma métrica encontrada.",
            "total_metricas": 0,
            "media_cpu": 0,
            "media_ram": 0,
            "energia_total": 0,
            "co2_total": 0,
            "economia_estimada_percentual": 0,
            "co2_evitado_estimado": 0,
            "saude_maquina": "Sem dados",
            "ranking_maquinas": []
        }

    hoje = date.today()

    metricas_hoje = [
        m for m in metricas
        if m.created_at and m.created_at.date() == hoje
    ]

    if not metricas_hoje:
        metricas_hoje = metricas

    total = len(metricas_hoje)

    media_cpu = round(sum(m.cpu for m in metricas_hoje) / total, 2)
    media_ram = round(sum(m.ram for m in metricas_hoje) / total, 2)
    energia_total = round(sum(m.energy for m in metricas_hoje), 4)
    co2_total = round(sum(m.co2 for m in metricas_hoje), 4)

    if media_cpu < 50 and media_ram < 60:
        saude = "Excelente"
        economia = 15
    elif media_cpu < 70 and media_ram < 75:
        saude = "Boa"
        economia = 8
    elif media_cpu < 85 and media_ram < 90:
        saude = "Atenção"
        economia = 3
    else:
        saude = "Crítica"
        economia = 0

    co2_evitado = round(co2_total * (economia / 100), 4)

    maquinas = {}

    for m in metricas_hoje:
        if m.machine_id not in maquinas:
            maquinas[m.machine_id] = {
                "machine_id": m.machine_id,
                "quantidade_metricas": 0,
                "energia_total": 0,
                "co2_total": 0
            }

        maquinas[m.machine_id]["quantidade_metricas"] += 1
        maquinas[m.machine_id]["energia_total"] += m.energy
        maquinas[m.machine_id]["co2_total"] += m.co2

    ranking_maquinas = list(maquinas.values())

    for item in ranking_maquinas:
        item["energia_total"] = round(item["energia_total"], 4)
        item["co2_total"] = round(item["co2_total"], 4)

    ranking_maquinas = sorted(
        ranking_maquinas,
        key=lambda x: x["energia_total"],
        reverse=True
    )

    return {
        "company_id": company_id,
        "company_name": empresa.name if empresa else "Empresa não identificada",
        "plan": empresa.plan if empresa else "Starter",
        "subscription_status": empresa.subscription_status if empresa else "trial",
        "machine_limit": empresa.machine_limit if empresa else 3,
        "data": str(hoje),
        "total_metricas": total,
        "media_cpu": media_cpu,
        "media_ram": media_ram,
        "energia_total": energia_total,
        "co2_total": co2_total,
        "economia_estimada_percentual": economia,
        "co2_evitado_estimado": co2_evitado,
        "saude_maquina": saude,
        "ranking_maquinas": ranking_maquinas
    }


@app.get("/report/pdf")
def report_pdf(
    usuario=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    company_id = usuario.get("company_id", 1)

    metricas = db.query(Metric).filter(
        Metric.company_id == company_id
    ).all()

    if not metricas:
        raise HTTPException(
            status_code=404,
            detail="Nenhuma métrica encontrada"
        )

    empresa = db.query(Company).filter(Company.id == company_id).first()

    total = len(metricas)

    media_cpu = round(sum(m.cpu for m in metricas) / total, 2)
    media_ram = round(sum(m.ram for m in metricas) / total, 2)
    energia_total = round(sum(m.energy for m in metricas), 4)
    co2_total = round(sum(m.co2 for m in metricas), 4)

    nome_arquivo = f"relatorio_ecocompute_empresa_{company_id}.pdf"
    caminho = os.path.join(os.getcwd(), nome_arquivo)

    pdf = canvas.Canvas(caminho, pagesize=A4)
    largura, altura = A4

    y = altura - 50

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, y, "Relatório Ecocompute Analytics")

    y -= 30
    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, y, f"Empresa: {empresa.name if empresa else 'Empresa não identificada'}")

    y -= 25
    pdf.drawString(50, y, f"Plano: {empresa.plan if empresa else 'Starter'}")

    y -= 25
    pdf.drawString(50, y, f"Status: {empresa.subscription_status if empresa else 'trial'}")

    y -= 25
    pdf.drawString(50, y, f"Gerado em: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")

    y -= 40

    linhas = [
        f"Total de métricas: {total}",
        f"Média CPU: {media_cpu}%",
        f"Média RAM: {media_ram}%",
        f"Energia total: {energia_total} kWh",
        f"CO2 total: {co2_total} kg"
    ]

    pdf.setFont("Helvetica", 12)

    for linha in linhas:
        pdf.drawString(50, y, linha)
        y -= 25

    y -= 15
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, y, "Últimas Métricas")

    y -= 25
    pdf.setFont("Helvetica", 10)

    for m in metricas[-15:]:
        texto = (
            f"ID {m.id} | {m.machine_id} | "
            f"CPU {m.cpu}% | RAM {m.ram}% | "
            f"Energia {m.energy} | CO2 {m.co2}"
        )

        pdf.drawString(50, y, texto)
        y -= 18

        if y < 60:
            pdf.showPage()
            y = altura - 50

    pdf.save()

    return FileResponse(
        caminho,
        media_type="application/pdf",
        filename=nome_arquivo
    )