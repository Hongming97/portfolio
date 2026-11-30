/* Charts and benchmark tool for case study 1. Data: window.BENCH (data.js, built by src/benchmark.py). */
(function () {
  const B = window.BENCH;
  const NS = "http://www.w3.org/2000/svg";
  const TYPE_LABEL = { Show: "Series", Movie: "Films" };
  const WINDOWS = ["New: early (M1-2)", "New: mid (M3-4)", "New: late (M5-6)"];
  const WINDOW_LABEL = { "New: early (M1-2)": "Early (months 1–2)", "New: mid (M3-4)": "Mid (months 3–4)", "New: late (M5-6)": "Late (months 5–6)" };

  const fmtM = (v) => {
    const m = v / 1e6;
    return (m >= 10 ? m.toFixed(0) : m.toFixed(1)).replace(/\.0$/, "") + "M";
  };
  const pct = (v) => Math.round(v * 100) + "%";
  const usd = (v) => "US$" + (v >= 1e6 ? (v / 1e6).toFixed(1) + "M" : Math.round(v / 1e3) + "K");

  function el(tag, attrs, parent) {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function niceMax(v) {
    const p = Math.pow(10, Math.floor(Math.log10(v)));
    for (const m of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * p >= v) return m * p;
    return 10 * p;
  }

  // Shared tooltip per chart container
  function tooltip(container) {
    const t = document.createElement("div");
    t.className = "tip";
    container.appendChild(t);
    return {
      show(html, evt) {
        t.innerHTML = html;
        t.classList.add("on");
        const r = container.getBoundingClientRect();
        let x = evt.clientX - r.left + 14, y = evt.clientY - r.top + 14;
        if (x + t.offsetWidth > r.width) x = evt.clientX - r.left - t.offsetWidth - 14;
        t.style.left = x + "px"; t.style.top = y + "px";
      },
      hide() { t.classList.remove("on"); },
    };
  }

  function bandsLegend(container) {
    const lg = document.createElement("div");
    lg.className = "legend";
    lg.innerHTML =
      '<span class="key"><span class="sw" style="background:var(--s1);width:22px"></span>Middle 50% (P25–P75)</span>' +
      '<span class="key"><span class="sw" style="background:var(--ink);width:2px;height:14px;border-radius:1px"></span>Median</span>' +
      '<span class="key"><span class="sw" style="background:var(--s1);border-radius:50%;width:9px;height:9px"></span>90th percentile (a hit)</span>';
    container.appendChild(lg);
  }

  /* Horizontal quartile-band chart: one row per peer group. */
  function renderBands(container, rows, labelOf) {
    container.innerHTML = "";
    bandsLegend(container);
    const W = 760, rowH = 42, top = 8, left = 190, right = 24, bottom = 44;
    const H = top + rows.length * rowH + bottom;
    const max = niceMax(Math.max(...rows.map((r) => r.p90)));
    const x = (v) => left + (v / max) * (W - left - right);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Quartile bands of views per peer group" }, container);
    const tip = tooltip(container);

    // grid + axis
    const ticks = 5;
    for (let i = 0; i <= ticks; i++) {
      const v = (max / ticks) * i, xx = x(v);
      el("line", { x1: xx, x2: xx, y1: top, y2: H - bottom, stroke: i ? "var(--grid)" : "var(--axis)", "stroke-width": 1 }, svg);
      const t = el("text", { x: xx, y: H - bottom + 18, "text-anchor": "middle", "font-size": 12, fill: "var(--muted)" }, svg);
      t.textContent = i ? fmtM(v) : "0";
    }
    const ax = el("text", { x: W - right, y: H - 2, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg);
    ax.textContent = "Views in first half-year";

    rows.forEach((r, i) => {
      const cy = top + i * rowH + rowH / 2;
      const g = el("g", {}, svg);
      const lab = el("text", { x: left - 12, y: cy + 4, "text-anchor": "end", "font-size": 14, fill: "var(--ink)" }, g);
      lab.textContent = labelOf(r);
      const nl = el("text", { x: left - 12, y: cy + 18, "text-anchor": "end", "font-size": 11, fill: "var(--muted)" }, g);
      nl.textContent = "n=" + r.n;
      el("rect", { x: x(r.p25), y: cy - 9, width: Math.max(2, x(r.p75) - x(r.p25)), height: 18, rx: 4, fill: "var(--s1)" }, g);
      el("line", { x1: x(r.p75), x2: x(r.p90), y1: cy, y2: cy, stroke: "var(--s1)", "stroke-width": 2 }, g);
      el("circle", { cx: x(r.p90), cy, r: 5, fill: "var(--s1)", stroke: "var(--surface)", "stroke-width": 2 }, g);
      el("line", { x1: x(r.p50), x2: x(r.p50), y1: cy - 12, y2: cy + 12, stroke: "var(--ink)", "stroke-width": 2.5, "stroke-linecap": "round" }, g);
      const ml = el("text", { x: x(r.p50), y: cy - 15, "text-anchor": "middle", "font-size": 11, fill: "var(--ink-2)" }, g);
      ml.textContent = fmtM(r.p50);
      const hit = el("rect", { x: 0, y: cy - rowH / 2, width: W, height: rowH, fill: "transparent" }, g);
      hit.addEventListener("mousemove", (e) =>
        tip.show(
          `<strong>${labelOf(r)}</strong> · ${r.n} titles<br>Median ${fmtM(r.p50)} · P25–P75 ${fmtM(r.p25)}–${fmtM(r.p75)}<br>` +
            `90th pct ${fmtM(r.p90)}<br>Top-quartile rate ${pct(r.top_q_rate)} (base 25%)`,
          e
        )
      );
      hit.addEventListener("mouseleave", tip.hide);
    });
  }

  function renderTable(container, rows, firstCol, labelOf) {
    const head = `<tr><th>${firstCol}</th><th class="num">Titles</th><th class="num">P25</th><th class="num">Median</th><th class="num">P75</th><th class="num">P90</th><th class="num">Top-quartile rate</th></tr>`;
    const body = rows
      .map((r) => `<tr><td>${labelOf(r)}</td><td class="num">${r.n}</td><td class="num">${fmtM(r.p25)}</td><td class="num">${fmtM(r.p50)}</td><td class="num">${fmtM(r.p75)}</td><td class="num">${fmtM(r.p90)}</td><td class="num">${pct(r.top_q_rate)}</td></tr>`)
      .join("");
    container.innerHTML = `<table>${head}${body}</table>`;
  }

  /* 1. Language */
  function drawLang(type) {
    const rows = B.lang.filter((r) => r.type === type).sort((a, b) => b.p50 - a.p50);
    renderBands(document.getElementById("chart-lang"), rows, (r) => r.lang_group);
    renderTable(document.getElementById("table-lang"), rows, "Language", (r) => r.lang_group);
  }
  const seg = document.getElementById("lang-type");
  seg.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    seg.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
    drawLang(b.dataset.v);
  });
  drawLang("Show");

  /* 2. Format (series only; films have one format) */
  const fRows = B.format.filter((r) => r.type === "Show").sort((a, b) => b.p50 - a.p50);
  renderBands(document.getElementById("chart-format"), fRows, (r) => r.format.replace(" (no season label)", ""));
  renderTable(document.getElementById("table-format"), fRows, "Format", (r) => r.format);

  /* 3. Release window: median indexed to early = 100, grouped bars */
  (function drawWindow() {
    const container = document.getElementById("chart-window");
    const types = ["Movie", "Show"];
    const color = { Movie: "var(--s1)", Show: "var(--s2)" };
    document.getElementById("legend-window").innerHTML = types
      .map((t) => `<span class="key"><span class="sw" style="background:${color[t]}"></span>${TYPE_LABEL[t]}</span>`)
      .join("");
    const idx = {};
    types.forEach((t) => {
      const base = B.window.find((r) => r.type === t && r.window === WINDOWS[0]).p50;
      idx[t] = WINDOWS.map((w) => {
        const r = B.window.find((x) => x.type === t && x.window === w);
        return { ...r, index: (r.p50 / base) * 100 };
      });
    });
    const W = 760, H = 280, left = 44, right = 16, top = 24, bottom = 40;
    const max = 120;
    const y = (v) => top + (1 - v / max) * (H - top - bottom);
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Median views by release window, indexed to early releases" }, container);
    const tip = tooltip(container);
    [0, 25, 50, 75, 100].forEach((v) => {
      el("line", { x1: left, x2: W - right, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
      const t = el("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg);
      t.textContent = v;
    });
    const groupW = (W - left - right) / WINDOWS.length, barW = 56, gap = 2;
    WINDOWS.forEach((w, i) => {
      const cx = left + groupW * i + groupW / 2;
      const lab = el("text", { x: cx, y: H - bottom + 22, "text-anchor": "middle", "font-size": 13, fill: "var(--ink-2)" }, svg);
      lab.textContent = WINDOW_LABEL[w];
      types.forEach((t, j) => {
        const r = idx[t][i];
        const bx = cx - barW - gap / 2 + j * (barW + gap);
        const by = y(r.index), bh = y(0) - by;
        // rounded data end at the top, square at the baseline
        const rr = 4;
        const d = `M${bx},${y(0)} V${by + rr} Q${bx},${by} ${bx + rr},${by} H${bx + barW - rr} Q${bx + barW},${by} ${bx + barW},${by + rr} V${y(0)} Z`;
        el("path", { d, fill: color[t] }, svg);
        const vl = el("text", { x: bx + barW / 2, y: by - 6, "text-anchor": "middle", "font-size": 12, fill: "var(--ink)" }, svg);
        vl.textContent = Math.round(r.index);
        const hit = el("rect", { x: bx, y: top, width: barW, height: y(0) - top, fill: "transparent" }, svg);
        hit.addEventListener("mousemove", (e) =>
          tip.show(`<strong>${TYPE_LABEL[t]} · ${WINDOW_LABEL[w]}</strong><br>Index ${Math.round(r.index)} (early = 100)<br>Median ${fmtM(r.p50)} views · ${r.n} titles`, e)
        );
        hit.addEventListener("mouseleave", tip.hide);
      });
    });
    const rows = types.flatMap((t) => idx[t].map((r) => ({ ...r, label: `${TYPE_LABEL[t]} · ${WINDOW_LABEL[r.window]}` })));
    renderTable(document.getElementById("table-window"), rows, "Group", (r) => r.label);
  })();

  /* 4. Benchmark tool */
  const tType = document.getElementById("t-type"), tLang = document.getElementById("t-lang"),
    tWin = document.getElementById("t-window"), tViews = document.getElementById("t-views"),
    tVpv = document.getElementById("t-vpv"), out = document.getElementById("t-out");

  function fillLangs() {
    const cur = tLang.value;
    const langs = [...new Set(B.lang.filter((r) => r.type === tType.value).map((r) => r.lang_group))];
    tLang.innerHTML = langs.map((l) => `<option>${l}</option>`).join("");
    if (langs.includes(cur)) tLang.value = cur;
  }
  function run() {
    const type = tType.value, lang = tLang.value, win = tWin.value;
    const g = win
      ? B.lang_window.find((r) => r.type === type && r.lang_group === lang && r.window === win)
      : B.lang.find((r) => r.type === type && r.lang_group === lang);
    if (!g) {
      out.innerHTML = `<div class="big">Not enough titles</div><p class="small" style="margin:6px 0 0">Fewer than ${B.min_n} ${TYPE_LABEL[type].toLowerCase()} in this language and window. Try “Any window”.</p>`;
      return;
    }
    const v = (parseFloat(tViews.value) || 0) * 1e6;
    const q = v >= g.p75 ? ["Top quartile", "Outperforms three in four peers."]
      : v >= g.p50 ? ["Second quartile", "Above the peer median."]
      : v >= g.p25 ? ["Third quartile", "Below the peer median."]
      : ["Bottom quartile", "Underperforms three in four peers."];
    const vpv = parseFloat(tVpv.value) || 0;
    const fee = vpv
      ? `<p class="small" style="margin:10px 0 0">At US$${vpv.toFixed(2)} per view, a typical title in this group is worth <strong>${usd(g.p25 * vpv)}–${usd(g.p75 * vpv)}</strong> (median ${usd(g.p50 * vpv)}). Paying above ${usd(g.p50 * vpv)} is a bet on beating the median.</p>`
      : "";
    out.innerHTML =
      `<div class="big">${q[0]}</div><p class="small" style="margin:4px 0 0">${q[1]} Peer group: ${TYPE_LABEL[type].toLowerCase()}, ${lang}${win ? ", " + WINDOW_LABEL[win].toLowerCase() : ""} (${g.n} titles). ` +
      `P25 ${fmtM(g.p25)} · median ${fmtM(g.p50)} · P75 ${fmtM(g.p75)}.</p>` + fee;
  }
  tType.addEventListener("change", () => { fillLangs(); run(); });
  [tLang, tWin, tViews, tVpv].forEach((n) => n.addEventListener("input", run));
  fillLangs();
  run();
})();
