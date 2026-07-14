import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ไม่ตั้ง DATABASE_URL = ใช้ SQLite ชั่วคราว (dev เท่านั้น) / production ใช้ NeonDB
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./carbon_dev.db")

if DATABASE_URL.startswith("postgres"):
    # NeonDB ต้องใช้ sslmode=require
    if "sslmode" not in DATABASE_URL:
        sep = "&" if "?" in DATABASE_URL else "?"
        DATABASE_URL = f"{DATABASE_URL}{sep}sslmode=require"
    engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=5, max_overflow=2)
else:
    engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
