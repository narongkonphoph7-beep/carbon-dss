-- =====================================================
-- Carbon DSS — Schema สำหรับ PostgreSQL (NeonDB)
-- หมายเหตุ: ตารางจะถูกสร้างอัตโนมัติตอน startup อยู่แล้ว
-- ไฟล์นี้มีไว้สำหรับสร้างเอง/ตรวจสอบผ่าน DBeaver
-- =====================================================

CREATE TABLE IF NOT EXISTS emission_factors (
    id          SERIAL PRIMARY KEY,
    category    VARCHAR(30)  NOT NULL,
    subtype     VARCHAR(50)  NOT NULL,
    label_th    VARCHAR(120) NOT NULL,
    factor      DOUBLE PRECISION NOT NULL,
    unit        VARCHAR(20)  NOT NULL,
    source      VARCHAR(200) DEFAULT 'TGO (ค่าตั้งต้น)',
    updated_at  TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS activity_records (
    id          SERIAL PRIMARY KEY,
    record_date DATE NOT NULL,
    category    VARCHAR(30) NOT NULL,
    subtype     VARCHAR(50) NOT NULL,
    amount      DOUBLE PRECISION NOT NULL,
    note        TEXT DEFAULT '',
    created_at  TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_records_date ON activity_records (record_date);
CREATE INDEX IF NOT EXISTS idx_records_cat  ON activity_records (category);

CREATE TABLE IF NOT EXISTS measures (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    category    VARCHAR(30)  NOT NULL,
    expected_reduction_pct DOUBLE PRECISION DEFAULT 0,
    started_at  DATE NOT NULL,
    status      VARCHAR(20) DEFAULT 'active',
    note        TEXT DEFAULT '',
    created_at  TIMESTAMP DEFAULT NOW()
);

-- ค่า Emission Factor ตั้งต้น (seed อัตโนมัติตอน startup ถ้าตารางว่าง)
-- ** ควรอัปเดตเป็นค่าปีล่าสุดจากประกาศ TGO ก่อนใช้ในงานวิจัยจริง **
