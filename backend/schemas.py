from datetime import date
from typing import Optional, Dict
from pydantic import BaseModel, Field


class RecordCreate(BaseModel):
    record_date: date
    category: str
    subtype: str
    amount: float = Field(gt=0)
    note: str = ""


class RecordOut(BaseModel):
    id: int
    record_date: date
    category: str
    subtype: str
    amount: float
    unit: str
    factor: float
    emission_kgco2e: float
    note: str


class FactorUpdate(BaseModel):
    factor: float = Field(gt=0)
    source: Optional[str] = None


class MeasureCreate(BaseModel):
    title: str
    category: str
    expected_reduction_pct: float = Field(ge=0, le=100)
    started_at: date
    note: str = ""


class SimulationInput(BaseModel):
    start: date
    end: date
    reductions: Dict[str, float]   # {"electricity": 15, "paper": 30} = ลด %
