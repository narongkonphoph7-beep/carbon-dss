# Carbon DSS

ระบบสนับสนุนการตัดสินใจอัจฉริยะสำหรับการลดการปล่อยก๊าซเรือนกระจกในสำนักงาน
(Carbon Accounting · Carbon Analytics · Recommendation Engine · Green Office Evaluation)

**Stack:** FastAPI + PostgreSQL (NeonDB) + Vanilla JS + Chart.js · Deploy บน Vercel

## โครงสร้าง

```
carbon-dss/
├── api/index.py            # Vercel entrypoint
├── backend/
│   ├── main.py             # FastAPI app + seed EF ตอน startup
│   ├── database.py         # ไม่ตั้ง DATABASE_URL = ใช้ SQLite dev อัตโนมัติ
│   ├── models.py           # emission_factors / activity_records / measures
│   ├── emission_factors.py # ค่า EF ตั้งต้น (อ้างอิง TGO — ควรอัปเดตค่าปีล่าสุด)
│   └── routers/
│       ├── accounting.py      # โมดูล 1: บันทึกกิจกรรม + จัดการ EF
│       ├── analytics.py       # โมดูล 2: summary / trend / hotspot (Pareto 80%)
│       ├── recommendations.py # โมดูล 3: rule-based แนะนำมาตรการ + what-if simulation
│       └── evaluation.py      # โมดูล 4: เปรียบเทียบก่อน-หลัง + paired t-test
├── public/                 # frontend (SPA 5 หน้า, dark theme)
├── schema.sql              # สำหรับสร้างตารางเองผ่าน DBeaver (ระบบสร้างอัตโนมัติอยู่แล้ว)
├── requirements.txt
└── vercel.json
```

## รันบนเครื่อง (Fedora)

```bash
cd carbon-dss
pip install -r requirements.txt

# โหมด dev (SQLite อัตโนมัติ ไม่ต้องตั้งค่าอะไร)
uvicorn backend.main:app --reload --port 8000

# หรือใช้ NeonDB จริง
export DATABASE_URL="postgresql://user:pass@ep-xxx.aws.neon.tech/carbondb"
uvicorn backend.main:app --reload --port 8000
```

เปิด frontend: `python -m http.server 3000 -d public` แล้วเข้า `http://localhost:3000`
(utils.js สลับ API เป็น `http://localhost:8000` ให้อัตโนมัติเมื่อรันบน localhost)

API docs: `http://localhost:8000/docs`

## Deploy Vercel

1. สร้างฐานข้อมูลบน NeonDB แล้วคัดลอก connection string
2. Vercel → Project Settings → Environment Variables → เพิ่ม `DATABASE_URL`
3. `vercel --prod` (หรือเชื่อม GitHub repo)
4. ตาราง + ค่า EF ตั้งต้นจะถูกสร้างอัตโนมัติเมื่อ API ถูกเรียกครั้งแรก

## API หลัก

| Method | Endpoint | โมดูล |
|---|---|---|
| GET/POST/DELETE | `/api/accounting/records` | 1 — ข้อมูลกิจกรรม |
| GET / PUT | `/api/accounting/factors` | 1 — Emission Factor |
| GET | `/api/analytics/summary` | 2 — ภาพรวม + แนวโน้มรายเดือน |
| GET | `/api/analytics/hotspots` | 2 — จัดอันดับ Hotspot (Pareto 80%) |
| GET | `/api/recommendations` | 3 — มาตรการตาม Hotspot |
| POST | `/api/recommendations/simulate` | 3 — What-if Analysis |
| GET | `/api/evaluation/compare` | 4 — ก่อน-หลัง + Paired t-test |

## หมายเหตุสำหรับงานวิจัย

- ค่า EF ตั้งต้นอ้างอิงแนวทาง TGO แต่**ต้องตรวจสอบ/อัปเดตเป็นค่าประกาศปีล่าสุด**ก่อนเก็บข้อมูลจริง (แก้ได้ในหน้า Carbon Accounting → ตาราง Emission Factor)
- Paired t-test จับคู่ค่ารายเดือนตามลำดับ ต้องมีข้อมูล ≥ 2 เดือนทั้งช่วงก่อนและหลัง
- Recommendation Engine เป็น rule-based ตามหลัก Pareto — ช่วง % ที่ลดได้เป็นค่าประมาณจากแนวปฏิบัติ Green Office ปรับแก้ได้ที่ `MEASURE_KB` ใน `recommendations.py`
