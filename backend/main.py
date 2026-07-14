from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import engine, SessionLocal, Base
from backend import models
from backend.emission_factors import DEFAULT_FACTORS, CATEGORIES
from backend.routers import accounting, analytics, recommendations, evaluation

app = FastAPI(
    title="Carbon DSS API",
    description="ระบบสนับสนุนการตัดสินใจอัจฉริยะสำหรับการลดการปล่อยก๊าซเรือนกระจกในสำนักงาน",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # ปรับเป็นโดเมนจริงตอน production
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(accounting.router)
app.include_router(analytics.router)
app.include_router(recommendations.router)
app.include_router(evaluation.router)


@app.on_event("startup")
def init_db():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(models.EmissionFactor).count() == 0:
            for cat, sub, label, factor, unit in DEFAULT_FACTORS:
                db.add(models.EmissionFactor(
                    category=cat, subtype=sub, label_th=label, factor=factor, unit=unit,
                ))
            db.commit()
    finally:
        db.close()


@app.get("/api/health")
def health():
    return {"status": "ok", "categories": CATEGORIES}
