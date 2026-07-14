// ===== API base: สลับ local/production อัตโนมัติ =====
const API_BASE = ["localhost", "127.0.0.1"].includes(location.hostname)
  ? "http://localhost:8000"
  : "";

async function api(path, options = {}) {
  const res = await fetch(API_BASE + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try { msg = (await res.json()).detail || msg; } catch {}
    throw new Error(msg);
  }
  return res.json();
}

// ===== หมวดกิจกรรม + สีประจำหมวด =====
const CATS = {
  electricity: { th: "ไฟฟ้า",       color: "#E8A33D" },
  water:       { th: "น้ำประปา",    color: "#46B5A6" },
  fuel:        { th: "เชื้อเพลิง",  color: "#E0604F" },
  paper:       { th: "กระดาษ",     color: "#B9C46A" },
  travel:      { th: "การเดินทาง", color: "#7C8FE0" },
  waste:       { th: "ของเสีย",    color: "#A06BC8" },
};

const fmt = (n, d = 2) =>
  Number(n).toLocaleString("th-TH", { minimumFractionDigits: d, maximumFractionDigits: d });

const isoDate = (d) => d.toISOString().slice(0, 10);

function defaultRange(months = 12) {
  const end = new Date();
  const start = new Date();
  start.setMonth(start.getMonth() - months);
  return [isoDate(start), isoDate(end)];
}

let toastTimer;
function toast(msg, isError = false) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.className = "toast show" + (isError ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (el.className = "toast"), 2600);
}

// ===== Chart.js defaults =====
Chart.defaults.color = "#8FA79A";
Chart.defaults.borderColor = "#27392F";
Chart.defaults.font.family = '"IBM Plex Sans Thai", sans-serif';
