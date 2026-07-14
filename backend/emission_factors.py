"""
ค่า Emission Factor ตั้งต้น (Default Seed)
อ้างอิงแนวทาง TGO (องค์การบริหารจัดการก๊าซเรือนกระจก) — **ควรตรวจสอบ/อัปเดต
เป็นค่าปีล่าสุดจากประกาศ TGO หรือ API ของหน่วยงานมาตรฐานก่อนใช้งานจริงในงานวิจัย**
แก้ไขได้ผ่าน endpoint: PUT /api/accounting/factors/{id}
"""

CATEGORIES = {
    "electricity": "ไฟฟ้า",
    "water": "น้ำประปา",
    "fuel": "เชื้อเพลิง",
    "paper": "กระดาษ",
    "travel": "การเดินทาง",
    "waste": "ของเสีย",
}

DEFAULT_FACTORS = [
    # (category, subtype, label_th, factor kgCO2e/unit, unit)
    ("electricity", "grid",     "ไฟฟ้าจากระบบสายส่ง",          0.4999, "kWh"),
    ("water",       "tap",      "น้ำประปา",                     0.7948, "m3"),
    ("fuel",        "gasoline", "น้ำมันเบนซิน",                 2.2376, "L"),
    ("fuel",        "diesel",   "น้ำมันดีเซล",                  2.7406, "L"),
    ("fuel",        "lpg",      "ก๊าซ LPG",                     3.1133, "kg"),
    ("paper",       "a4",       "กระดาษ A4",                    2.93,   "kg"),
    ("travel",      "car",      "รถยนต์ส่วนบุคคล (เบนซิน)",     0.1826, "km"),
    ("travel",      "motorcycle","รถจักรยานยนต์",               0.0435, "km"),
    ("travel",      "van",      "รถตู้/รถราชการ (ดีเซล)",       0.2218, "km"),
    ("waste",       "landfill", "ขยะทั่วไป (ฝังกลบ)",           2.53,   "kg"),
    ("waste",       "recycle",  "ขยะรีไซเคิล",                  0.02,   "kg"),
]
