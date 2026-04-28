import os
import tempfile
import psutil

PROCESSOS_PROTEGIDOS = [
    "system",
    "registry",
    "smss.exe",
    "csrss.exe",
    "wininit.exe",
    "services.exe",
    "lsass.exe",
    "svchost.exe",
    "explorer.exe",
    "python.exe",
    "pythonw.exe",
    "postgres.exe",
    "code.exe",
    "chrome.exe"
]


def limpar_temporarios():
    pasta_temp = tempfile.gettempdir()
    arquivos_removidos = 0

    for raiz, pastas, arquivos in os.walk(pasta_temp):
        for arquivo in arquivos:
            caminho = os.path.join(raiz, arquivo)

            try:
                os.remove(caminho)
                arquivos_removidos += 1
            except:
                pass

    return arquivos_removidos


def reduzir_prioridade_processos():
    processos_alterados = []

    for proc in psutil.process_iter(["pid", "name", "cpu_percent"]):
        try:
            nome = proc.info["name"]

            if not nome:
                continue

            if nome.lower() in PROCESSOS_PROTEGIDOS:
                continue

            cpu = proc.cpu_percent(interval=0.1)

            if cpu >= 20:
                processo = psutil.Process(proc.info["pid"])

                try:
                    processo.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
                except:
                    continue

                processos_alterados.append({
                    "pid": proc.info["pid"],
                    "name": nome,
                    "cpu": cpu,
                    "acao": "Prioridade reduzida"
                })

        except:
            pass

    return processos_alterados


def otimizar_maquina():
    arquivos_removidos = limpar_temporarios()
    processos_alterados = reduzir_prioridade_processos()

    return {
        "status": "Otimização concluída com segurança",
        "arquivos_temporarios_removidos": arquivos_removidos,
        "processos_alterados": processos_alterados
    }