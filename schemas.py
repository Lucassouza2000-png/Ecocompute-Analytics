from pydantic import BaseModel
from typing import List, Optional


class ProcessData(BaseModel):
    pid: int
    name: str
    cpu: float
    memory: float


class CompanyCreate(BaseModel):
    name: str


class CompanyRegister(BaseModel):
    company_name: str
    username: str
    password: str


class CompanyPlanUpdate(BaseModel):
    plan: str


class CompanyResponse(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    username: str
    password: str
    company_id: int


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    company_id: int

    class Config:
        from_attributes = True


class MetricCreate(BaseModel):
    cpu: float
    ram: float
    machine_id: str
    company_id: Optional[int] = None
    processes: Optional[List[ProcessData]] = []


class MetricResponse(BaseModel):
    id: int
    company_id: Optional[int]
    machine_id: str
    cpu: float
    ram: float
    energy: float
    co2: float

    class Config:
        from_attributes = True