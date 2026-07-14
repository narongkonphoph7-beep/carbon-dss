from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend import models, schemas

router = APIRouter(prefix="/api/accounting", tags=["Carbon Accounting"])


def factor_map(db: Session):
    return {(f.category, f.subtype): f for f in db.query(models.EmissionFactor).all()}


def to_record_out(r: models.ActivityRecord, fm) -> dict:
    f = fm.get((r.category, r.subtype))
    factor = f.factor if f else 0
    unit = f.unit if f else "-"
    return {
        "id": r.id,
        "record_date": r.record_date,
        "category": r.category,
        "subtype": r.subtype,
        "amount": r.amount,
        "unit": unit,
        "factor": factor,
        "emission_kgco2e": round(r.amount * factor, 4),
        "note": r.note or "",
    }


@router.get("/factors")
def list_factors(db: Session = Depends(get_db)):
    rows = db.query(models.EmissionFactor).order_by(models.EmissionFactor.category, models.EmissionFactor.id).all()
    return [
        {
            "id": f.id, "category": f.category, "subtype": f.subtype,
            "label_th": f.label_th, "factor": f.factor, "unit": f.unit, "source": f.source,
        }
        for f in rows
    ]


@router.put("/factors/{factor_id}")
def update_factor(factor_id: int, body: schemas.FactorUpdate, db: Session = Depends(get_db)):
    f = db.get(models.EmissionFactor, factor_id)
    if not f:
        raise HTTPException(404, "ไม่พบ Emission Factor นี้")
    f.factor = body.factor
    if body.source:
        f.source = body.source
    db.commit()
    return {"ok": True}


@router.get("/records")
def list_records(
    start: Optional[date] = None,
    end: Optional[date] = None,
    category: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(models.ActivityRecord)
    if start:
        q = q.filter(models.ActivityRecord.record_date >= start)
    if end:
        q = q.filter(models.ActivityRecord.record_date <= end)
    if category:
        q = q.filter(models.ActivityRecord.category == category)
    rows = q.order_by(models.ActivityRecord.record_date.desc(), models.ActivityRecord.id.desc()).limit(500).all()
    fm = factor_map(db)
    return [to_record_out(r, fm) for r in rows]


@router.post("/records", status_code=201)
def create_record(body: schemas.RecordCreate, db: Session = Depends(get_db)):
    fm = factor_map(db)
    if (body.category, body.subtype) not in fm:
        raise HTTPException(400, "ไม่พบ Emission Factor ของหมวด/ประเภทนี้")
    r = models.ActivityRecord(**body.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    return to_record_out(r, fm)


@router.delete("/records/{record_id}")
def delete_record(record_id: int, db: Session = Depends(get_db)):
    r = db.get(models.ActivityRecord, record_id)
    if not r:
        raise HTTPException(404, "ไม่พบรายการนี้")
    db.delete(r)
    db.commit()
    return {"ok": True}
