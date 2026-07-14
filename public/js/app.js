// ================= Navigation =================
document.querySelectorAll(".nav-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("view-" + btn.dataset.view).classList.add("active");
    ({ dashboard: loadDashboard, records: loadRecords, analytics: loadAnalytics,
       recommend: loadRecommend }[btn.dataset.view] || (() => {}))();
  });
});

const charts = {};
function drawChart(id, config) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), config);
}

// ================= Dashboard =================
async function loadDashboard() {
  const start = document.getElementById("db-start").value;
  const end = document.getElementById("db-end").value;
  const qs = `?start=${start}&end=${end}`;
  try {
    const [s, hs] = await Promise.all([
      api("/api/analytics/summary" + qs),
      api("/api/analytics/hotspots" + qs),
    ]);
    document.getElementById("kpi-total").textContent = fmt(s.total_kgco2e);
    document.getElementById("kpi-ton").textContent = fmt(s.total_tco2e, 3);
    document.getElementById("kpi-count").textContent = s.record_count;
    const top = s.by_category[0];
    document.getElementById("kpi-hotspot").textContent = top ? top.label_th : "–";
    document.getElementById("kpi-hotspot-share").textContent = top ? `${top.share_pct}% ของทั้งหมด` : "";

    // Spectrum bar (signature)
    const spec = document.getElementById("spectrum");
    const legend = document.getElementById("spectrum-legend");
    spec.innerHTML = ""; legend.innerHTML = "";
    hs.hotspots.forEach((h) => {
      if (h.kgco2e <= 0) return;
      const seg = document.createElement("div");
      seg.className = "seg" + (h.is_hotspot ? " hot" : "");
      seg.style.width = h.share_pct + "%";
      seg.style.background = CATS[h.category].color;
      seg.title = `${h.label_th} ${fmt(h.kgco2e)} kgCO2e (${h.share_pct}%)`;
      spec.appendChild(seg);
      legend.insertAdjacentHTML("beforeend",
        `<span><span class="dot" style="background:${CATS[h.category].color}"></span>${h.label_th} ${h.share_pct}%</span>`);
    });

    drawChart("chart-trend", {
      type: "line",
      data: {
        labels: s.monthly_trend.map((m) => m.month),
        datasets: [{
          label: "kgCO2e", data: s.monthly_trend.map((m) => m.kgco2e),
          borderColor: "#5BC98C", backgroundColor: "rgba(91,201,140,.12)",
          fill: true, tension: 0.3, pointRadius: 3,
        }],
      },
      options: { plugins: { legend: { display: false } } },
    });

    drawChart("chart-donut", {
      type: "doughnut",
      data: {
        labels: s.by_category.map((c) => c.label_th),
        datasets: [{
          data: s.by_category.map((c) => c.kgco2e),
          backgroundColor: s.by_category.map((c) => CATS[c.category].color),
          borderColor: "#16221C", borderWidth: 3,
        }],
      },
      options: { cutout: "62%" },
    });
  } catch (e) { toast("โหลดข้อมูลไม่สำเร็จ: " + e.message, true); }
}

// ================= Module 1: Accounting =================
let FACTORS = [];

async function loadRecords() {
  try {
    FACTORS = await api("/api/accounting/factors");
    buildRecordForm();
    renderFactorTable();
    const rows = await api("/api/accounting/records");
    const tb = document.querySelector("#rec-table tbody");
    tb.innerHTML = rows.map((r) => `
      <tr>
        <td>${r.record_date}</td>
        <td>${CATS[r.category]?.th || r.category}</td>
        <td>${labelOf(r.category, r.subtype)}</td>
        <td class="num">${fmt(r.amount)} ${r.unit}</td>
        <td class="num">${r.factor}</td>
        <td class="num">${fmt(r.emission_kgco2e)}</td>
        <td>${r.note || ""}</td>
        <td><button class="btn danger" data-del="${r.id}">ลบ</button></td>
      </tr>`).join("");
    tb.querySelectorAll("[data-del]").forEach((b) =>
      b.addEventListener("click", async () => {
        if (!confirm("ยืนยันการลบรายการนี้?")) return;
        await api(`/api/accounting/records/${b.dataset.del}`, { method: "DELETE" });
        toast("ลบรายการแล้ว");
        loadRecords();
      }));
  } catch (e) { toast("โหลดข้อมูลไม่สำเร็จ: " + e.message, true); }
}

const labelOf = (cat, sub) =>
  FACTORS.find((f) => f.category === cat && f.subtype === sub)?.label_th || sub;

function buildRecordForm() {
  const catSel = document.getElementById("rec-category");
  const subSel = document.getElementById("rec-subtype");
  const cats = [...new Set(FACTORS.map((f) => f.category))];
  catSel.innerHTML = cats.map((c) => `<option value="${c}">${CATS[c]?.th || c}</option>`).join("");

  const fillSub = () => {
    const list = FACTORS.filter((f) => f.category === catSel.value);
    subSel.innerHTML = list.map((f) => `<option value="${f.subtype}">${f.label_th}</option>`).join("");
    updateUnitPreview();
  };
  const updateUnitPreview = () => {
    const f = FACTORS.find((x) => x.category === catSel.value && x.subtype === subSel.value);
    document.getElementById("rec-unit").textContent = f ? f.unit : "หน่วย";
    const amt = parseFloat(document.getElementById("rec-amount").value) || 0;
    document.getElementById("rec-preview").innerHTML =
      `= ${fmt(amt * (f ? f.factor : 0))} kgCO<sub>2</sub>e`;
  };
  catSel.onchange = fillSub;
  subSel.onchange = updateUnitPreview;
  document.getElementById("rec-amount").oninput = updateUnitPreview;
  if (!document.getElementById("rec-date").value)
    document.getElementById("rec-date").value = isoDate(new Date());
  fillSub();
}

document.getElementById("rec-save").addEventListener("click", async () => {
  const body = {
    record_date: document.getElementById("rec-date").value,
    category: document.getElementById("rec-category").value,
    subtype: document.getElementById("rec-subtype").value,
    amount: parseFloat(document.getElementById("rec-amount").value),
    note: document.getElementById("rec-note").value,
  };
  if (!body.record_date || !(body.amount > 0)) return toast("กรอกวันที่และปริมาณให้ครบ", true);
  try {
    await api("/api/accounting/records", { method: "POST", body: JSON.stringify(body) });
    toast("บันทึกข้อมูลแล้ว");
    document.getElementById("rec-amount").value = "";
    document.getElementById("rec-note").value = "";
    loadRecords();
  } catch (e) { toast(e.message, true); }
});

function renderFactorTable() {
  const tb = document.querySelector("#ef-table tbody");
  tb.innerHTML = FACTORS.map((f) => `
    <tr>
      <td>${CATS[f.category]?.th || f.category}</td>
      <td>${f.label_th}</td>
      <td class="num"><span class="ef-editable" data-ef="${f.id}">${f.factor}</span></td>
      <td>${f.unit}</td>
      <td>${f.source}</td>
    </tr>`).join("");
  tb.querySelectorAll("[data-ef]").forEach((el) =>
    el.addEventListener("click", async () => {
      const val = prompt("ค่า Emission Factor ใหม่ (kgCO2e/หน่วย):", el.textContent);
      if (val === null) return;
      const factor = parseFloat(val);
      if (!(factor > 0)) return toast("ค่าต้องเป็นตัวเลขมากกว่า 0", true);
      const source = prompt("แหล่งอ้างอิง (เช่น TGO EF ประกาศปี 2569):") || undefined;
      await api(`/api/accounting/factors/${el.dataset.ef}`, {
        method: "PUT", body: JSON.stringify({ factor, source }),
      });
      toast("อัปเดต Emission Factor แล้ว");
      loadRecords();
    }));
}

// ================= Module 2: Analytics =================
async function loadAnalytics() {
  const qs = `?start=${document.getElementById("an-start").value}&end=${document.getElementById("an-end").value}`;
  try {
    const [hs, s] = await Promise.all([
      api("/api/analytics/hotspots" + qs),
      api("/api/analytics/summary" + qs),
    ]);
    const tb = document.querySelector("#hs-table tbody");
    tb.innerHTML = hs.hotspots.map((h, i) => `
      <tr>
        <td class="mono">${i + 1}</td>
        <td>${h.label_th}</td>
        <td class="num">${fmt(h.kgco2e)}</td>
        <td class="num">${h.share_pct}%</td>
        <td class="num">${h.cumulative_pct}%</td>
        <td class="trend-${h.trend_dir}">${h.trend_dir === "up" ? "▲" : h.trend_dir === "down" ? "▼" : "–"} ${h.trend_pct}%</td>
        <td>${h.is_hotspot ? '<span class="badge hot">HOTSPOT</span>' : '<span class="badge ok">ปกติ</span>'}</td>
      </tr>`).join("");

    const cats = Object.keys(CATS);
    drawChart("chart-stack", {
      type: "bar",
      data: {
        labels: s.monthly_by_category.map((m) => m.month),
        datasets: cats.map((c) => ({
          label: CATS[c].th,
          data: s.monthly_by_category.map((m) => m[c] || 0),
          backgroundColor: CATS[c].color,
        })),
      },
      options: { scales: { x: { stacked: true }, y: { stacked: true } } },
    });
  } catch (e) { toast("วิเคราะห์ไม่สำเร็จ: " + e.message, true); }
}

// ================= Module 3: Recommendation =================
let SIM_BASE = null;

async function loadRecommend() {
  const start = document.getElementById("rc-start").value;
  const end = document.getElementById("rc-end").value;
  const qs = `?start=${start}&end=${end}`;
  try {
    const data = await api("/api/recommendations" + qs);
    const priClass = { "สูง": "p0", "กลาง": "p1", "ต่ำ": "p2" };
    document.getElementById("rec-list").innerHTML = data.recommendations.map((r) => `
      <div class="rec-item">
        <div class="pri ${priClass[r.priority]}">${r.priority}</div>
        <div class="body">
          <div class="title">${r.title}</div>
          <div class="meta">${r.category_th} · Hotspot ${r.hotspot_share_pct}% · คาดว่าลดได้ ${r.reduction_range_pct[0]}–${r.reduction_range_pct[1]}%</div>
        </div>
        <div class="save">−${fmt(r.est_saving_kgco2e[0], 0)} ถึง ${fmt(r.est_saving_kgco2e[1], 0)} kgCO2e</div>
      </div>`).join("") || '<p class="hint">ยังไม่มีข้อมูลกิจกรรมในช่วงที่เลือก</p>';

    buildSimulator(start, end, data.total_kgco2e);
  } catch (e) { toast("โหลดคำแนะนำไม่สำเร็จ: " + e.message, true); }
}

function buildSimulator(start, end, baseline) {
  SIM_BASE = { start, end, baseline };
  const wrap = document.getElementById("sim-sliders");
  wrap.innerHTML = Object.entries(CATS).map(([c, v]) => `
    <div class="sim-cell">
      <div class="sim-top"><span>${v.th}</span><span class="sim-val" id="simv-${c}">0%</span></div>
      <input type="range" min="0" max="50" value="0" data-sim="${c}">
    </div>`).join("");
  document.getElementById("sim-base").textContent = fmt(baseline) + " kgCO2e";

  let timer;
  wrap.querySelectorAll("[data-sim]").forEach((sl) =>
    sl.addEventListener("input", () => {
      document.getElementById("simv-" + sl.dataset.sim).textContent = sl.value + "%";
      clearTimeout(timer);
      timer = setTimeout(runSimulation, 250);
    }));
  runSimulation();
}

async function runSimulation() {
  if (!SIM_BASE) return;
  const reductions = {};
  document.querySelectorAll("[data-sim]").forEach((sl) => (reductions[sl.dataset.sim] = +sl.value));
  try {
    const r = await api("/api/recommendations/simulate", {
      method: "POST",
      body: JSON.stringify({ start: SIM_BASE.start, end: SIM_BASE.end, reductions }),
    });
    document.getElementById("sim-proj").textContent = fmt(r.projected_kgco2e) + " kgCO2e";
    document.getElementById("sim-save").textContent =
      `−${fmt(r.total_saving_kgco2e)} (${r.total_reduction_pct}%)`;
  } catch (e) { toast(e.message, true); }
}

// ================= Module 4: Evaluation =================
document.getElementById("ev-run").addEventListener("click", async () => {
  const g = (id) => document.getElementById(id).value;
  if (![g("ev-bs"), g("ev-be"), g("ev-as"), g("ev-ae")].every(Boolean))
    return toast("เลือกช่วงวันที่ให้ครบทั้งก่อนและหลัง", true);
  try {
    const r = await api(`/api/evaluation/compare?before_start=${g("ev-bs")}&before_end=${g("ev-be")}&after_start=${g("ev-as")}&after_end=${g("ev-ae")}`);
    document.getElementById("ev-result").classList.remove("hidden");
    document.getElementById("ev-before").textContent = fmt(r.before.total_kgco2e);
    document.getElementById("ev-after").textContent = fmt(r.after.total_kgco2e);
    const chEl = document.getElementById("ev-change");
    chEl.textContent = (r.overall_change_pct > 0 ? "+" : "") + r.overall_change_pct;
    chEl.classList.toggle("good", r.overall_change_pct < 0);

    const t = r.t_test;
    document.getElementById("ev-ttest").innerHTML = t.available
      ? `จำนวนคู่เดือน n = <span class="mono">${t.n_pairs}</span> · 
         ค่าเฉลี่ยผลต่าง = <span class="mono">${fmt(t.mean_diff)}</span> kgCO2e ·
         t = <span class="mono">${t.t_statistic}</span> (df = ${t.df}, t วิกฤต = ${t.t_critical_05})<br>
         <span class="verdict ${t.significant ? (t.mean_diff > 0 ? "sig" : "bad") : "nosig"}">${t.interpretation}</span>`
      : `<span class="hint">${t.reason}</span>`;

    document.querySelector("#ev-table tbody").innerHTML = r.by_category.map((c) => `
      <tr>
        <td>${c.label_th}</td>
        <td class="num">${fmt(c.before)}</td>
        <td class="num">${fmt(c.after)}</td>
        <td class="num ${c.change_pct < 0 ? "trend-down" : c.change_pct > 0 ? "trend-up" : ""}">
          ${c.change_pct > 0 ? "+" : ""}${c.change_pct}%</td>
      </tr>`).join("");

    drawChart("chart-eval", {
      type: "bar",
      data: {
        labels: r.by_category.map((c) => c.label_th),
        datasets: [
          { label: "ก่อนมาตรการ", data: r.by_category.map((c) => c.before), backgroundColor: "#8FA79A" },
          { label: "หลังมาตรการ", data: r.by_category.map((c) => c.after), backgroundColor: "#5BC98C" },
        ],
      },
    });
    toast("เปรียบเทียบผลสำเร็จ");
  } catch (e) { toast("เปรียบเทียบไม่สำเร็จ: " + e.message, true); }
});

// ================= Init =================
(function init() {
  const [s, e] = defaultRange(12);
  ["db", "an", "rc"].forEach((p) => {
    document.getElementById(p + "-start").value = s;
    document.getElementById(p + "-end").value = e;
  });
  document.getElementById("db-refresh").addEventListener("click", loadDashboard);
  document.getElementById("an-refresh").addEventListener("click", loadAnalytics);
  document.getElementById("rc-refresh").addEventListener("click", loadRecommend);
  loadDashboard();
})();
