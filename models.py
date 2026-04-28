from sqlalchemy import Column, Integer, Float, DateTime, String, Text
from datetime import datetime
from database import Base


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    plan = Column(String(50), default="Starter")
    subscription_status = Column(String(50), default="trial")
    machine_limit = Column(Integer, default=3)
    payment_link = Column(String(255), nullable=True)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, index=True, nullable=False)
    password = Column(String(100), nullable=False)
    company_id = Column(Integer, nullable=False)


class Metric(Base):
    __tablename__ = "metrics"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, nullable=False)
    machine_id = Column(String(150), index=True)
    cpu = Column(Float)
    ram = Column(Float)
    energy = Column(Float)
    co2 = Column(Float)
    processes_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(Integer, nullable=True)