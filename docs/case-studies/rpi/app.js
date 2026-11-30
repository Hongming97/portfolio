/* Interactive RPI demo. Data: window.RPI (synthetic, from src/rpi_synthetic.py). */
(function () {
  const D = window.RPI;
  const NS = "http://www.w3.org/2000/svg";
  const A = D.assets;

  const IND = {
    streaming: { label: "Streaming", noun: "titles", users: ["New subscriber", "Returning subscriber", "Existing subscriber"], depth: "viewing minutes" },
    news: { label: "News", noun: "sections", users: ["New subscriber", "Returning subscriber", "Loyal subscriber"], depth: "reading minutes" },
    saas: { label: "SaaS", noun: "modules", users: ["New paid account", "Reactivated account", "Retained account"], depth: "active minutes" },
    elearning: { label: "E-learning", noun: "courses", users: ["New member", "Returning member", "Continuing member"], depth: "learning minutes" },
  };
  const PRESETS = {
    naive: { w: [1, 1, 1], b: 0 },
    equal: { w: [1, 1, 1], b: 50 },
    lifecycle: { w: [2.5, 3, 1], b: 50 },
  };
  const VERDICT = [
    { key: "pays", label: "Pays back (≥100%)", color: "var(--s1)", test: (r) => r >= 1 },
    { key: "part", label: "Partly recovers (50–99%)", color: "var(--neutral)", test: (r) => r >= 0.5 && r < 1 },
    { key: "loss", label: "Loss-making (<50%)", color: "var(--s2)", test: (r) => r < 0.5 },
  ];
  const verdictOf = (r) => VERDICT.find((v) => v.test(r));

  let state = { ind: "streaming", w: [...PRESETS.lifecycle.w], b: PRESETS.lifecycle.b };

  const fmt$ = (v) => (v >= 1e6 ? "$" + (v / 1e6).toFixed(2) + "M" : "$" + Math.round(v / 1e3) + "K");
  const pct = (v) => Math.round(v * 100) + "%";
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function el(tag, attrs, parent) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function tooltip(container) {
    const t = document.createElement("div");
    t.className = "tip";
    container.appendChild(t);
    return {
      show(html, cx, cy) {
        t.innerHTML = html; t.classList.add("on");
        const r = container.getBoundingClientRect();
        let x = cx - r.left + 14, y = cy - r.top + 14;
        if (x + t.offsetWidth > r.width) x = cx - r.left - t.offsetWidth - 14;
        t.style.left = x + "px"; t.style.top = y + "px";
      },
      hide() { t.classList.remove("on"); },
    };
  }

  /* ---- The model ---- */
  function attribute(w, b) {
    const blend = b / 100;
    const reach = A.map((a) => a.users.reduce((s, u, i) => s + u * w[i], 0));
    const depth = A.map((a) => a.minutes.reduce((s, m, i) => s + m * w[i], 0));
    const R = reach.reduce((s, x) => s + x, 0) || 1;
    const Dp = depth.reduce((s, x) => s + x, 0) || 1;
    const F = A.reduce((s, a) => s + a.free_views, 0);
    return A.map((a, i) => {
      const share = blend * (reach[i] / R) + (1 - blend) * (depth[i] / Dp);
      const sub = D.sub_pool * share;
      const ad = D.ad_pool * (a.free_views / F);
      const rev = sub + ad + a.direct_rev;
      const cost = a.content_cost + a.marketing_cost;
      return { i, sub, ad, direct: a.direct_rev, rev, cost, rpi: rev / cost };
    });
  }

  /* ---- Controls ---- */
  const seg = document.getElementById("ind-seg");
  seg.innerHTML = Object.entries(IND).map(([k, v]) => `<button type="button" data-v="${k}" aria-pressed="${k === state.ind}">${v.label}</button>`).join("");
  seg.addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    state.ind = b.dataset.v;
    seg.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
    render();
  });
  const sliders = ["w0", "w1", "w2"].map((id) => document.getElementById(id));
  const bSlider = document.getElementById("b");
  function syncInputs() {
    sliders.forEach((s, i) => { s.value = state.w[i]; document.getElementById("o-" + s.id).textContent = state.w[i] + "×"; });
    bSlider.value = state.b;
    document.getElementById("o-b").textContent = `${state.b}% reach / ${100 - state.b}% depth`;
  }
  sliders.forEach((s, i) => s.addEventListener("input", () => { state.w[i] = parseFloat(s.value); render(); }));
  bSlider.addEventListener("input", () => { state.b = parseInt(bSlider.value, 10); render(); });
  document.querySelectorAll(".presets button").forEach((btn) =>
    btn.addEventListener("click", () => { const p = PRESETS[btn.dataset.p]; state.w = [...p.w]; state.b = p.b; render(); })
  );

  /* ---- Charts ---- */
  function scatter(res, names, cats) {
    const c = document.getElementById("chart-sc");
    c.innerHTML = "";
    const W = 560, H = 400, left = 58, right = 14, top = 10, bottom = 42;
    const xs = res.map((r) => r.cost), ys = res.map((r) => r.rev);
    const lo = Math.min(...xs, ...ys) * 0.8, hi = Math.max(...xs, ...ys) * 1.15;
    const L = (v) => Math.log10(Math.max(v, lo));
    const x = (v) => left + ((L(v) - L(lo)) / (L(hi) - L(lo))) * (W - left - right);
    const y = (v) => top + (1 - (L(v) - L(lo)) / (L(hi) - L(lo))) * (H - top - bottom);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Cost against attributed revenue per asset" }, c);
    const tip = tooltip(c);
    [3e4, 1e5, 3e5, 1e6, 3e6].filter((v) => v >= lo && v <= hi).forEach((v) => {
      el("line", { x1: x(v), x2: x(v), y1: top, y2: H - bottom, stroke: "var(--grid)" }, svg);
      el("line", { x1: left, x2: W - right, y1: y(v), y2: y(v), stroke: "var(--grid)" }, svg);
      const tx = el("text", { x: x(v), y: H - bottom + 18, "text-anchor": "middle", "font-size": 12, fill: "var(--muted)" }, svg); tx.textContent = fmt$(v);
      const ty = el("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg); ty.textContent = fmt$(v);
    });
    el("line", { x1: x(lo), y1: y(lo), x2: x(hi), y2: y(hi), stroke: "var(--ink-2)", "stroke-dasharray": "5 5" }, svg);
    const bl = el("text", { x: x(hi) - 6, y: y(hi) + 16, "text-anchor": "end", "font-size": 12, fill: "var(--ink-2)" }, svg); bl.textContent = "Break-even (RPI 100%)";
    const xl = el("text", { x: W - right, y: H - 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg); xl.textContent = "Total cost (log scale)";
    const yl = el("text", { x: 12, y: top + (H - top - bottom) / 2, "font-size": 12, fill: "var(--muted)", "text-anchor": "middle", transform: `rotate(-90 12 ${top + (H - top - bottom) / 2})` }, svg); yl.textContent = "Attributed revenue";
    const pts = res.map((r) => ({ r, cx: x(r.cost), cy: y(r.rev) }));
    pts.forEach(({ r, cx, cy }) => el("circle", { cx, cy, r: 6, fill: verdictOf(r.rpi).color, stroke: "var(--surface)", "stroke-width": 1.5 }, svg));
    const ring = el("circle", { r: 9, fill: "none", stroke: "var(--ink)", "stroke-width": 2, visibility: "hidden" }, svg);
    const pt = svg.createSVGPoint();
    svg.addEventListener("mousemove", (e) => {
      pt.x = e.clientX; pt.y = e.clientY;
      const loc = pt.matrixTransform(svg.getScreenCTM().inverse());
      let best = null, bd = 16 * 16;
      for (const p of pts) { const d = (p.cx - loc.x) ** 2 + (p.cy - loc.y) ** 2; if (d < bd) { bd = d; best = p; } }
      if (!best) { tip.hide(); ring.setAttribute("visibility", "hidden"); return; }
      ring.setAttribute("cx", best.cx); ring.setAttribute("cy", best.cy); ring.setAttribute("visibility", "visible");
      const r = best.r;
      tip.show(`<strong>${esc(names[r.i])}</strong> · ${esc(cats[r.i])}<br>RPI <strong>${pct(r.rpi)}</strong> · cost ${fmt$(r.cost)}<br>` +
        `Subscription ${fmt$(r.sub)} · ads ${fmt$(r.ad)} · direct ${fmt$(r.direct)}`, e.clientX, e.clientY);
    });
    svg.addEventListener("mouseleave", () => { tip.hide(); ring.setAttribute("visibility", "hidden"); });
    document.getElementById("legend-sc").innerHTML = VERDICT.map((v) => `<span class="key"><span class="sw" style="background:${v.color};border-radius:50%"></span>${v.label}</span>`).join("");
  }

  function movers(res, base, names) {
    const c = document.getElementById("chart-mv");
    c.innerHTML = "";
    const rows = res.map((r) => ({ r, b: base[r.i], d: r.rpi - base[r.i].rpi }))
      .sort((p, q) => Math.abs(q.d) - Math.abs(p.d)).slice(0, 10);
    document.getElementById("legend-mv").innerHTML =
      `<span class="key"><span class="sw" style="background:transparent;border:2px solid var(--muted);border-radius:50%"></span>Minutes only</span>` +
      `<span class="key"><span class="sw" style="background:var(--s1);border-radius:50%"></span>Current weights</span>`;
    if (rows.every((p) => Math.abs(p.d) < 0.005)) {
      c.innerHTML = '<p class="small" style="padding:40px 0">These settings match “minutes only”, so no asset moves. Try the lifecycle-weighted preset.</p>';
      return;
    }
    const W = 480, rowH = 34, left = 170, right = 20, top = 6, bottom = 34;
    const H = top + rows.length * rowH + bottom;
    const maxV = Math.max(1.2, ...rows.flatMap((p) => [p.r.rpi, p.b.rpi])) * 1.05;
    const x = (v) => left + (v / maxV) * (W - left - right);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Largest changes in RPI versus minutes-only attribution" }, c);
    const tip = tooltip(c);
    const step = maxV > 3 ? 1 : 0.5;
    for (let v = 0; v <= maxV; v += step) {
      el("line", { x1: x(v), x2: x(v), y1: top, y2: H - bottom, stroke: v === 0 ? "var(--axis)" : "var(--grid)" }, svg);
      const t = el("text", { x: x(v), y: H - bottom + 16, "text-anchor": "middle", "font-size": 12, fill: "var(--muted)" }, svg); t.textContent = pct(v);
    }
    el("line", { x1: x(1), x2: x(1), y1: top, y2: H - bottom, stroke: "var(--ink-2)", "stroke-dasharray": "4 4" }, svg);
    rows.forEach((p, k) => {
      const cy = top + k * rowH + rowH / 2;
      const lab = el("text", { x: left - 10, y: cy + 4, "text-anchor": "end", "font-size": 13, fill: "var(--ink)" }, svg);
      const nm = names[p.r.i];
      lab.textContent = nm.length > 22 ? nm.slice(0, 21) + "…" : nm;
      el("line", { x1: x(p.b.rpi), x2: x(p.r.rpi), y1: cy, y2: cy, stroke: "var(--axis)", "stroke-width": 3, "stroke-linecap": "round" }, svg);
      el("circle", { cx: x(p.b.rpi), cy, r: 5, fill: "var(--surface)", stroke: "var(--muted)", "stroke-width": 2 }, svg);
      el("circle", { cx: x(p.r.rpi), cy, r: 6, fill: "var(--s1)", stroke: "var(--surface)", "stroke-width": 1.5 }, svg);
      const hit = el("rect", { x: 0, y: cy - rowH / 2, width: W, height: rowH, fill: "transparent" }, svg);
      hit.addEventListener("mousemove", (e) => tip.show(`<strong>${esc(nm)}</strong><br>Minutes only ${pct(p.b.rpi)} → now ${pct(p.r.rpi)}<br>Pattern: ${esc(A[p.r.i].archetype)}`, e.clientX, e.clientY));
      hit.addEventListener("mouseleave", tip.hide);
    });
    const xl = el("text", { x: W - right, y: H - 2, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg); xl.textContent = "RPI (dashed line = 100%)";
  }

  function table(res, names, cats) {
    const rows = [...res].sort((p, q) => q.rpi - p.rpi);
    document.getElementById("tbl").innerHTML =
      `<table><tr><th>Asset</th><th>Category</th><th class="num">Cost</th><th class="num">Subscription</th><th class="num">Ads</th><th class="num">Direct</th><th class="num">RPI</th></tr>` +
      rows.map((r) => `<tr><td>${esc(names[r.i])}</td><td>${esc(cats[r.i])}</td><td class="num">${fmt$(r.cost)}</td><td class="num">${fmt$(r.sub)}</td><td class="num">${fmt$(r.ad)}</td><td class="num">${fmt$(r.direct)}</td><td class="num"><strong>${pct(r.rpi)}</strong></td></tr>`).join("") +
      `</table>`;
  }

  function insight(res, base) {
    const groups = {};
    A.forEach((a, i) => {
      (groups[a.archetype] ||= { now: [], base: [] });
      groups[a.archetype].now.push(res[i].rpi); groups[a.archetype].base.push(base[i].rpi);
    });
    const avg = (v) => v.reduce((s, x) => s + x, 0) / v.length;
    const g = Object.entries(groups).map(([k, v]) => ({ k, now: avg(v.now), base: avg(v.base), d: avg(v.now) - avg(v.base) }));
    const up = [...g].sort((p, q) => q.d - p.d)[0], down = [...g].sort((p, q) => p.d - q.d)[0];
    const el2 = document.getElementById("insight");
    if (Math.abs(up.d) < 0.01 && Math.abs(down.d) < 0.01) {
      el2.textContent = "With these settings the result matches minutes-only attribution. Switch to the lifecycle-weighted preset to see how the ranking changes.";
      return;
    }
    el2.innerHTML = `Compared with minutes-only attribution, <strong>${up.k.toLowerCase()}</strong> assets rise from an average RPI of ${pct(up.base)} to ${pct(up.now)}, ` +
      `while <strong>${down.k.toLowerCase()}</strong> assets fall from ${pct(down.base)} to ${pct(down.now)}. ` +
      `Minutes reward whatever fills the most hours; lifecycle weights reward the assets that win and win back customers.`;
  }

  function render() {
    syncInputs();
    const ind = IND[state.ind];
    ["lbl-w0", "lbl-w1", "lbl-w2"].forEach((id, i) => (document.getElementById(id).textContent = ind.users[i]));
    const names = D.labels[state.ind].names, cats = D.labels[state.ind].categories;
    const res = attribute(state.w, state.b);
    const base = attribute(PRESETS.naive.w, PRESETS.naive.b);
    const totRev = res.reduce((s, r) => s + r.rev, 0), totCost = res.reduce((s, r) => s + r.cost, 0);
    document.getElementById("k1").textContent = pct(totRev / totCost);
    const pays = res.filter((r) => r.rpi >= 1).length;
    document.getElementById("k2").textContent = `${pays} of ${A.length}`;
    document.getElementById("k2l").textContent = `${ind.noun} pay back their cost`;
    const flips = res.filter((r) => verdictOf(r.rpi).key !== verdictOf(base[r.i].rpi).key).length;
    document.getElementById("k3").textContent = flips;
    document.getElementById("k3l").textContent = `${ind.noun} get a different verdict than under minutes-only`;
    scatter(res, names, cats);
    movers(res, base, names);
    table(res, names, cats);
    insight(res, base);
  }
  render();
})();
