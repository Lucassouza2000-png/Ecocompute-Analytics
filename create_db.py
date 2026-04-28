from database import engine
from models import Base
from sqlalchemy import text

Base.metadata.create_all(bind=engine)

with engine.connect() as connection:
    connection.execute(text("ALTER TABLE companies ADD COLUMN IF NOT EXISTS plan VARCHAR(50) DEFAULT 'Starter'"))
    connection.execute(text("ALTER TABLE companies ADD COLUMN IF NOT EXISTS subscription_status VARCHAR(50) DEFAULT 'trial'"))
    connection.execute(text("ALTER TABLE companies ADD COLUMN IF NOT EXISTS machine_limit INTEGER DEFAULT 3"))
    connection.execute(text("ALTER TABLE companies ADD COLUMN IF NOT EXISTS payment_link VARCHAR(255)"))
    connection.commit()

print("Banco atualizado com sucesso!")