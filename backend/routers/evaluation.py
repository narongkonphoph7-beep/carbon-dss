import math
from datetime import date
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.routers.analytics import emissions_query
from backend.emission_factors import CATEGORIES

router = APIRouter(prefix="/api/evaluation", tags=["Green Office Evaluation"])

# ค่าวิกฤต t สองหาง α = 0.05 (df 1–30)
T_CRIT_05 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
             2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
             2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]


def period_stats(db: Session, start: date, end: date):
    rows = emissions_query(db, start, end)
    total = sum(e for _, e in rows)
    by_cat = defaultdict(float)
    by_month = defaultdict(float)
    for r, e in rows:
        by_cat[r.category] += e
        by_month[r.record_date.strftime("%Y-%m")] += e
    monthly = [by_month[m] for m in sorted(by_month)]
    return total, by_cat, monthly


def paired_t_test(before: list, after: list):
    """Paired t-test บนค่ารายเดือน (จับคู่ตามลำดับเดือน) — ต้องมีจำนวนเดือนเท่ากัน ≥ 2"""
    n = min(len(before), len(after))
    if n < 2:
        return {"available": False, "reason": "ต้องมีข้อมูลรายเดือนอย่างน้อย 2 เดือนในแต่ละช่วง"}
    d = [before[i] - after[i] for i in range(n)]
    mean_d = sum(d) / n
    var = sum((x - mean_d) ** 2 for x in d) / (n - 1)
    sd = math.sqrt(var)
    if sd == 0:
        return {"available": False, "reason": "ความแปรปรวนของผลต่างเป็นศูนย์"}
    t = mean_d / (sd / math.sqrt(n))
    df = n - 1
    t_crit = T_CRIT_05[min(df, 30) - 1]
    return {
        "available": True, "n_pairs": n, "mean_diff": round(mean_d, 2),
        "t_statistic": round(t, 4), "df": df, "t_critical_05": t_crit,
        "significant": abs(t) > t_crit,
        "interpretation": (
            "การปล่อยก๊าซเรือนกระจกลดลงอย่างมีนัยสำคัญทางสถิติ (α = 0.05)"
            if t > t_crit else
            "การปล่อยเพิ่มขึ้นอย่างมีนัยสำคัญทางสถิติ (α = 0.05)" if t < -t_crit else
            "ผลต่างยังไม่มีนัยสำคัญทางสถิติที่ระดับ α = 0.05"
        ),
    }


@router.get("/compare")
def compare(before_start: date, before_end: date, after_start: date, after_end: date,
            db: Session = Depends(get_db)):
    b_total, b_cat, b_monthly = period_stats(db, before_start, before_end)
    a_total, a_cat, a_monthly = period_stats(db, after_start, after_end)

    by_category = []
    for c, label in CATEGORIES.items():
        b, a = b_cat.get(c, 0), a_cat.get(c, 0)
        change = round((a - b) / b * 100, 1) if b else (100.0 if a else 0.0)
        by_category.append({
            "category": c, "label_th": label,
            "before": round(b, 2), "after": round(a, 2),
            "change_pct": change,
        })

    overall_change = round((a_total - b_total) / b_total * 100, 2) if b_total else 0
    return {
        "before": {"total_kgco2e": round(b_total, 2), "monthly": [round(x, 2) for x in b_monthly]},
        "after": {"total_kgco2e": round(a_total, 2), "monthly": [round(x, 2) for x in a_monthly]},
        "overall_change_pct": overall_change,
        "overall_saving_kgco2e": round(b_total - a_total, 2),
        "by_category": by_category,
        "t_test": paired_t_test(b_monthly, a_monthly),
    }
