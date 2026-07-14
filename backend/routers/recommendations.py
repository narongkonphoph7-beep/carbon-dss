from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend import models, schemas
from backend.routers.analytics import hotspots as hotspot_api

router = APIRouter(prefix="/api", tags=["Recommendation Engine"])

# ฐานความรู้มาตรการ (Rule-based Knowledge Base) — ช่วงลดโดยประมาณจากแนวปฏิบัติ Green Office
MEASURE_KB = {
    "electricity": [
        ("ปรับอุณหภูมิเครื่องปรับอากาศเป็น 26°C และล้างแอร์ทุก 6 เดือน", 5, 15),
        ("เปลี่ยนหลอดไฟเป็น LED ทั้งสำนักงาน", 8, 20),
        ("ตั้งเวลาปิดอุปกรณ์ไฟฟ้า/โหมดประหยัดพลังงานคอมพิวเตอร์", 3, 8),
        ("รณรงค์ปิดไฟช่วงพักเที่ยงและเลิกงาน", 2, 6),
    ],
    "water": [
        ("ติดตั้งอุปกรณ์ประหยัดน้ำ (หัวก๊อก Aerator, สุขภัณฑ์ประหยัดน้ำ)", 10, 25),
        ("ตรวจสอบและซ่อมจุดรั่วไหลของระบบประปา", 5, 15),
    ],
    "fuel": [
        ("วางแผนเส้นทาง/รวมรอบการเดินทางราชการ (Trip Consolidation)", 10, 20),
        ("บำรุงรักษายานพาหนะตามรอบเพื่อลดสิ้นเปลืองเชื้อเพลิง", 3, 8),
    ],
    "paper": [
        ("ใช้ระบบเอกสารอิเล็กทรอนิกส์ (e-Document) แทนการพิมพ์", 20, 50),
        ("ตั้งค่าพิมพ์ 2 หน้าเป็นค่าเริ่มต้น และใช้กระดาษ Reuse", 15, 30),
    ],
    "travel": [
        ("ประชุมออนไลน์แทนการเดินทาง (กรณีไม่จำเป็นต้องพบหน้า)", 15, 40),
        ("ส่งเสริม Carpool / ใช้ขนส่งสาธารณะ", 5, 15),
    ],
    "waste": [
        ("คัดแยกขยะรีไซเคิลออกจากขยะฝังกลบ (3R)", 15, 40),
        ("ลดขยะพลาสติกใช้ครั้งเดียว / ทำปุ๋ยหมักจากขยะอินทรีย์", 10, 25),
    ],
}


@router.get("/recommendations")
def recommendations(start: Optional[date] = None, end: Optional[date] = None, db: Session = Depends(get_db)):
    """แนะนำมาตรการตาม Carbon Hotspot (จัดลำดับความสำคัญตามสัดส่วนการปล่อย)"""
    hs = hotspot_api(start, end, db)
    total = hs["total_kgco2e"]
    recs = []
    for h in hs["hotspots"]:
        if h["kgco2e"] <= 0:
            continue
        priority = "สูง" if h["is_hotspot"] else ("กลาง" if h["share_pct"] >= 10 else "ต่ำ")
        for title, lo, hi in MEASURE_KB.get(h["category"], []):
            recs.append({
                "category": h["category"],
                "category_th": h["label_th"],
                "title": title,
                "priority": priority,
                "hotspot_share_pct": h["share_pct"],
                "reduction_range_pct": [lo, hi],
                "est_saving_kgco2e": [
                    round(h["kgco2e"] * lo / 100, 1),
                    round(h["kgco2e"] * hi / 100, 1),
                ],
            })
    order = {"สูง": 0, "กลาง": 1, "ต่ำ": 2}
    recs.sort(key=lambda r: (order[r["priority"]], -r["hotspot_share_pct"]))
    return {"total_kgco2e": total, "recommendations": recs}


@router.post("/recommendations/simulate")
def simulate(body: schemas.SimulationInput, db: Session = Depends(get_db)):
    """What-if Analysis: จำลองผลถ้าลดการปล่อยแต่ละหมวดตาม % ที่กำหนด"""
    hs = hotspot_api(body.start, body.end, db)
    baseline = hs["total_kgco2e"]
    detail = []
    projected = 0.0
    for h in hs["hotspots"]:
        pct = float(body.reductions.get(h["category"], 0))
        after = h["kgco2e"] * (1 - pct / 100)
        projected += after
        detail.append({
            "category": h["category"], "label_th": h["label_th"],
            "before": h["kgco2e"], "reduction_pct": pct, "after": round(after, 2),
            "saving": round(h["kgco2e"] - after, 2),
        })
    return {
        "baseline_kgco2e": baseline,
        "projected_kgco2e": round(projected, 2),
        "total_saving_kgco2e": round(baseline - projected, 2),
        "total_reduction_pct": round((baseline - projected) / baseline * 100, 2) if baseline else 0,
        "detail": detail,
    }


@router.get("/measures")
def list_measures(db: Session = Depends(get_db)):
    rows = db.query(models.Measure).order_by(models.Measure.started_at.desc()).all()
    return [
        {"id": m.id, "title": m.title, "category": m.category,
         "expected_reduction_pct": m.expected_reduction_pct,
         "started_at": m.started_at, "status": m.status, "note": m.note or ""}
        for m in rows
    ]


@router.post("/measures", status_code=201)
def create_measure(body: schemas.MeasureCreate, db: Session = Depends(get_db)):
    m = models.Measure(**body.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id}
