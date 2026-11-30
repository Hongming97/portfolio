/* Charts for case study 2. Data: window.QUAD (data.js, built by src/quadrant.py). */
(function () {
  const Q = window.QUAD;
  const NS = "http://www.w3.org/2000/svg";
  const LISTS = ["TV (English)", "TV (Non-English)", "Films (English)", "Films (Non-English)"];
  const ORDER = ["Franchise anchor", "Launch spike", "Slow burner", "Catalogue filler"];
  const COLOR = {
    "Franchise anchor": "var(--s1)",
    "Launch spike": "var(--s2)",
    "Slow burner": "var(--s3)",
    "Catalogue filler": "var(--neutral)",
  };
  const INK_ON = { "Franchise anchor": "#fff", "Launch spike": "#fff", "Slow burner": "#fff", "Catalogue filler": "var(--ink)" };

  const fmtM = (v) => {
    const m = v / 1e6;
    return (m >= 10 ? m.toFixed(0) : m.toFixed(1)).replace(/\.0$/, "") + "M";
  };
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
        t.innerHTML = html;
        t.classList.add("on");
        const r = container.getBoundingClientRect();
        let x = cx - r.left + 14, y = cy - r.top + 14;
        if (x + t.offsetWidth > r.width) x = cx - r.left - t.offsetWidth - 14;
        t.style.left = x + "px"; t.style.top = y + "px";
      },
      hide() { t.classList.remove("on"); },
    };
  }
  // deterministic jitter so the chart is identical on every load
  function jitter(s) {
    let h = 0;
    for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0;
    return ((h >>> 0) % 1000) / 1000 - 0.5;
  }

  /* 1. Scatter */
  const seg = document.getElementById("list-seg");
  seg.innerHTML = LISTS.map((l, i) => `<button type="button" data-v="${l}" aria-pressed="${i === 0}">${l}</button>`).join("");
  seg.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    seg.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
    drawScatter(b.dataset.v);
  });

  function drawScatter(list) {
    const container = document.getElementById("chart-scatter");
    container.innerHTML = "";
    const lg = document.createElement("div");
    lg.className = "legend";
    lg.innerHTML = ORDER.map((q) => `<span class="key"><span class="sw" style="background:${COLOR[q]};border-radius:50%"></span>${q}</span>`).join("");
    container.appendChild(lg);

    const pts = Q.points.filter((p) => p.category === list);
    const med = Q.medians.find((m) => m.category === list);
    const W = 760, H = 440, left = 52, right = 20, top = 16, bottom = 44;
    const minX = Math.log10(Math.min(...pts.map((p) => p.reach)) * 0.8), maxX = Math.log10(Math.max(...Q.points.map((p) => p.reach)) * 1.1);
    const maxW = Math.max(...pts.map((p) => p.weeks));
    const yMax = Math.max(8, Math.ceil(Math.sqrt(maxW + 0.5)) ** 2);
    const x = (v) => left + ((Math.log10(Math.max(v, 2e5)) - minX) / (maxX - minX)) * (W - left - right);
    const y = (w) => top + (1 - Math.sqrt(w) / Math.sqrt(yMax)) * (H - top - bottom);

    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `Launch reach vs weeks in Top 10, ${list}` }, container);
    const tip = tooltip(container);

    [3e5, 1e6, 3e6, 1e7, 3e7, 1e8].forEach((v) => {
      if (Math.log10(v) > maxX) return;
      el("line", { x1: x(v), x2: x(v), y1: top, y2: H - bottom, stroke: "var(--grid)" }, svg);
      const t = el("text", { x: x(v), y: H - bottom + 18, "text-anchor": "middle", "font-size": 12, fill: "var(--muted)" }, svg);
      t.textContent = fmtM(v);
    });
    [1, 2, 4, 8, 16, 32, 64].filter((w) => w <= yMax).forEach((w) => {
      el("line", { x1: left, x2: W - right, y1: y(w), y2: y(w), stroke: "var(--grid)" }, svg);
      const t = el("text", { x: left - 8, y: y(w) + 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg);
      t.textContent = w;
    });
    el("line", { x1: left, x2: W - right, y1: H - bottom, y2: H - bottom, stroke: "var(--axis)" }, svg);
    const xl = el("text", { x: W - right, y: H - 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg);
    xl.textContent = "Launch reach (views, best of first two weeks)";
    const yl = el("text", { x: 14, y: top + (H - top - bottom) / 2, "font-size": 12, fill: "var(--muted)", "text-anchor": "middle", transform: `rotate(-90 14 ${top + (H - top - bottom) / 2})` }, svg);
    yl.textContent = "Weeks in Top 10";

    // median lines (weeks threshold sits between median and median+1)
    const mx = x(med.reach_med), my = y(med.weeks_med + 0.5);
    el("line", { x1: mx, x2: mx, y1: top, y2: H - bottom, stroke: "var(--ink-2)", "stroke-dasharray": "4 4" }, svg);
    el("line", { x1: left, x2: W - right, y1: my, y2: my, stroke: "var(--ink-2)", "stroke-dasharray": "4 4" }, svg);
    const corner = [
      ["Slow burner", left + 8, top + 14, "start"],
      ["Franchise anchor", W - right - 8, top + 14, "end"],
      ["Catalogue filler", left + 8, H - bottom - 8, "start"],
      ["Launch spike", W - right - 8, H - bottom - 8, "end"],
    ];
    corner.forEach(([q, cx, cy, a]) => {
      const t = el("text", { x: cx, y: cy, "text-anchor": a, "font-size": 13, "font-weight": 600, fill: "var(--ink-2)" }, svg);
      t.textContent = q;
    });

    const placed = pts.map((p) => ({
      p,
      cx: x(p.reach),
      cy: y(Math.max(0.6, p.weeks + jitter(p.title + p.debut) * 0.6)),
    }));
    const g = el("g", {}, svg);
    placed.forEach(({ p, cx, cy }) => {
      el("circle", { cx, cy, r: 4, fill: COLOR[p.quadrant], "fill-opacity": 0.8, stroke: "var(--surface)", "stroke-width": 1 }, g);
    });
    const ring = el("circle", { r: 7, fill: "none", stroke: "var(--ink)", "stroke-width": 2, visibility: "hidden" }, svg);

    // nearest-point hover
    const pt = svg.createSVGPoint();
    svg.addEventListener("mousemove", (e) => {
      pt.x = e.clientX; pt.y = e.clientY;
      const loc = pt.matrixTransform(svg.getScreenCTM().inverse());
      let best = null, bd = 14 * 14;
      for (const q of placed) {
        const d = (q.cx - loc.x) ** 2 + (q.cy - loc.y) ** 2;
        if (d < bd) { bd = d; best = q; }
      }
      if (!best) { tip.hide(); ring.setAttribute("visibility", "hidden"); return; }
      ring.setAttribute("cx", best.cx); ring.setAttribute("cy", best.cy); ring.setAttribute("visibility", "visible");
      const p = best.p;
      tip.show(`<strong>${esc(p.title)}</strong><br>${p.quadrant}<br>Launch reach ${fmtM(p.reach)} · ${p.weeks} week${p.weeks > 1 ? "s" : ""} · best rank #${p.best_rank}<br>Debut week ending ${p.debut}`, e.clientX, e.clientY);
    });
    svg.addEventListener("mouseleave", () => { tip.hide(); ring.setAttribute("visibility", "hidden"); });
  }
  drawScatter(LISTS[0]);

  /* 2. Share of titles vs share of views (100% stacked bars) */
  (function drawShare() {
    const container = document.getElementById("chart-share");
    document.getElementById("legend-share").innerHTML = ORDER.map(
      (q) => `<span class="key"><span class="sw" style="background:${COLOR[q]}"></span>${q}</span>`
    ).join("");
    const byQ = Object.fromEntries(Q.overall.map((r) => [r.quadrant, r]));
    const bars = [["Share of titles", "share_titles"], ["Share of Top 10 views", "share_views"]];
    const W = 760, left = 160, right = 10, barH = 40, gapY = 22, top = 6;
    const H = top + bars.length * (barH + gapY);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Share of titles and views by quadrant" }, container);
    const tip = tooltip(container);
    const span = W - left - right;
    bars.forEach(([label, key], i) => {
      const yy = top + i * (barH + gapY);
      const t = el("text", { x: left - 12, y: yy + barH / 2 + 5, "text-anchor": "end", "font-size": 14, fill: "var(--ink)" }, svg);
      t.textContent = label;
      let acc = 0;
      ORDER.forEach((q, j) => {
        const v = byQ[q][key];
        const x0 = left + acc * span, w = v * span;
        acc += v;
        const rw = Math.max(0, w - (j < ORDER.length - 1 ? 2 : 0)); // 2px surface gap between segments
        el("rect", { x: x0, y: yy, width: rw, height: barH, fill: COLOR[q], rx: j === 0 || j === ORDER.length - 1 ? 4 : 0 }, svg);
        if (v >= 0.07) {
          const tl = el("text", { x: x0 + rw / 2, y: yy + barH / 2 + 5, "text-anchor": "middle", "font-size": 13, "font-weight": 600, fill: INK_ON[q] }, svg);
          tl.textContent = pct(v);
        }
        const hit = el("rect", { x: x0, y: yy, width: Math.max(w, 6), height: barH, fill: "transparent" }, svg);
        hit.addEventListener("mousemove", (e) =>
          tip.show(`<strong>${q}</strong><br>${pct(byQ[q].share_titles)} of titles (${byQ[q].n})<br>${pct(byQ[q].share_views)} of Top 10 views`, e.clientX, e.clientY)
        );
        hit.addEventListener("mouseleave", tip.hide);
      });
    });
    const rows = ORDER.map((q) => byQ[q]);
    document.getElementById("table-share").innerHTML =
      `<table><tr><th>Quadrant</th><th class="num">Titles</th><th class="num">Share of titles</th><th class="num">Share of Top 10 views</th></tr>` +
      rows.map((r) => `<tr><td>${r.quadrant}</td><td class="num">${r.n}</td><td class="num">${pct(r.share_titles)}</td><td class="num">${pct(r.share_views)}</td></tr>`).join("") +
      `</table>`;
  })();

  /* 3. Quadrant action cards */
  const ACTIONS = {
    "Franchise anchor": {
      what: "High reach and long runs. These carry the service.",
      act: "Renew early, lock in multi-season or multi-year rights, and build spin-offs and sequels around them. Worth a premium.",
    },
    "Launch spike": {
      what: "Big opening, quick exit: live events, sports bouts, true-crime documentaries.",
      act: "Buy for the moment. Short windows, heavy launch marketing, no long-tail premium in the fee.",
    },
    "Slow burner": {
      what: "Quiet launch, long run. More than half are non-English series, mostly Korean dramas and anime; the rest are a mix of films and English series.",
      act: "Give them time before judging, keep them in recommendations, and favour longer, cheaper licences over big upfront fees.",
    },
    "Catalogue filler": {
      what: "Below-median reach, gone within two weeks.",
      act: "Price as library volume, not exclusives. Package deals beat one-off premiums.",
    },
  };
  const ex = (q) => {
    // one example per list, so each card shows the spread across lists
    const seen = new Set();
    return Q.examples
      .filter((e) => e.quadrant === q && !seen.has(e.category) && seen.add(e.category))
      .slice(0, 3)
      .map((e) => `<li>${esc(e.title)} <span class="muted">(${fmtM(e.reach)}, ${e.weeks} wks)</span></li>`)
      .join("");
  };
  const byQ = Object.fromEntries(Q.overall.map((r) => [r.quadrant, r]));
  document.getElementById("quad-cards").innerHTML = ORDER.map(
    (q) => `<div class="card"><h3><span class="sw" style="background:${COLOR[q]}"></span>${q}</h3>
      <p class="small" style="margin:0">${ACTIONS[q].what} ${pct(byQ[q].share_titles)} of titles, ${pct(byQ[q].share_views)} of views.</p>
      <div class="act">Action</div><p class="small" style="margin:0 0 10px">${ACTIONS[q].act}</p>
      <div class="act">Examples</div><ul>${ex(q)}</ul></div>`
  ).join("");

  document.getElementById("m-excl").textContent =
    `That leaves ${Q.n_runs.toLocaleString()} runs; ${Q.excluded_active} titles still charting were left out.`;
})();
