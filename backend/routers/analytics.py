from datetime import date
from typing import Optional
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend import models
from backend.emission_factors import CATEGORIES

router = APIRouter(prefix="/api/analytics", tags=["Carbon Analytics"])


def emissions_query(db: Session, start: Optional[date], end: Optional[date]):
    """คืน list ของ (record, emission_kgco2e)"""
    fm = {(f.category, f.subtype): f.factor for f in db.query(models.EmissionFactor).all()}
    q = db.query(models.ActivityRecord)
    if start:
        q = q.filter(models.ActivityRecord.record_date >= start)
    if end:
        q = q.filter(models.ActivityRecord.record_date <= end)
    out = []
    for r in q.all():
        out.append((r, r.amount * fm.get((r.category, r.subtype), 0)))
    return out


@router.get("/summary")
def summary(start: Optional[date] = None, end: Optional[date] = None, db: Session = Depends(get_db)):
    rows = emissions_query(db, start, end)
    total = sum(e for _, e in rows)
    by_cat = defaultdict(float)
    by_month = defaultdict(float)
    by_month_cat = defaultdict(lambda: defaultdict(float))
    for r, e in rows:
        by_cat[r.category] += e
        mk = r.record_date.strftime("%Y-%m")
        by_month[mk] += e
        by_month_cat[mk][r.category] += e

    months = sorted(by_month.keys())
    return {
        "total_kgco2e": round(total, 2),
        "total_tco2e": round(total / 1000, 4),
        "record_count": len(rows),
        "by_category": [
            {"category": c, "label_th": CATEGORIES.get(c, c), "kgco2e": round(v, 2),
             "share_pct": round(v / total * 100, 1) if total else 0}
            for c, v in sorted(by_cat.items(), key=lambda x: -x[1])
        ],
        "monthly_trend": [{"month": m, "kgco2e": round(by_month[m], 2)} for m in months],
        "monthly_by_category": [
            {"month": m, **{c: round(by_month_cat[m].get(c, 0), 2) for c in CATEGORIES}}
            for m in months
        ],
    }


@router.get("/hotspots")
def hotspots(start: Optional[date] = None, end: Optional[date] = None, db: Session = Depends(get_db)):
    """จัดอันดับ Carbon Hotspot + วิเคราะห์ปัจจัย (สัดส่วน, แนวโน้ม, สะสม 80% แบบ Pareto)"""
    s = summary(start, end, db)
    total = s["total_kgco2e"]
    trend = s["monthly_by_category"]

    result = []
    cumulative = 0.0
    for item in s["by_category"]:
        c = item["category"]
        vals = [m.get(c, 0) for m in trend]
        # slope อย่างง่าย: ครึ่งหลัง - ครึ่งแรก
        if len(vals) >= 2:
            mid = len(vals) // 2
            first = sum(vals[:mid]) / max(mid, 1)
            second = sum(vals[mid:]) / max(len(vals) - mid, 1)
            trend_pct = round((second - first) / first * 100, 1) if first else 0
        else:
            trend_pct = 0
        cumulative += item["share_pct"]
        result.append({
            **item,
            "trend_pct": trend_pct,
            "trend_dir": "up" if trend_pct > 5 else ("down" if trend_pct < -5 else "flat"),
            "cumulative_pct": round(cumulative, 1),
            "is_hotspot": cumulative - item["share_pct"] < 80,  # Pareto 80%
        })
    return {"total_kgco2e": total, "hotspots": result}
