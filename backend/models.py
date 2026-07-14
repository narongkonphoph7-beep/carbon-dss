from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, func
from backend.database import Base


class EmissionFactor(Base):
    """ค่า Emission Factor ต่อหน่วยกิจกรรม (ค่าตั้งต้นอ้างอิง TGO — อัปเดตผ่าน API ได้)"""
    __tablename__ = "emission_factors"

    id = Column(Integer, primary_key=True)
    category = Column(String(30), nullable=False)        # electricity, water, fuel, paper, travel, waste
    subtype = Column(String(50), nullable=False)          # เช่น grid, gasoline, diesel, a4, car, landfill
    label_th = Column(String(120), nullable=False)
    factor = Column(Float, nullable=False)                # kgCO2e ต่อหน่วย
    unit = Column(String(20), nullable=False)             # kWh, m3, L, kg, km
    source = Column(String(200), default="TGO (ค่าตั้งต้น)")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())


class ActivityRecord(Base):
    """ข้อมูลกิจกรรมของสำนักงาน (Activity Data)"""
    __tablename__ = "activity_records"

    id = Column(Integer, primary_key=True)
    record_date = Column(Date, nullable=False)
    category = Column(String(30), nullable=False)
    subtype = Column(String(50), nullable=False)
    amount = Column(Float, nullable=False)
    note = Column(Text, default="")
    created_at = Column(DateTime, server_default=func.now())


class Measure(Base):
    """มาตรการ Green Office ที่นำไปใช้จริง (สำหรับประเมินก่อน-หลัง)"""
    __tablename__ = "measures"

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    category = Column(String(30), nullable=False)
    expected_reduction_pct = Column(Float, default=0)
    started_at = Column(Date, nullable=False)
    status = Column(String(20), default="active")   # active / done / cancelled
    note = Column(Text, default="")
    created_at = Column(DateTime, server_default=func.now())
