/* Case study 3 page. Data: window.CLF (src/classifier.py). */
(function () {
  const C = window.CLF, M = C.model;
  const NS = "http://www.w3.org/2000/svg";
  const pct = (v) => Math.round(v * 100) + "%";
  const fmtM = (v) => (v / 1e6).toFixed(1).replace(/\.0$/, "") + "M";
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function el(tag, attrs, parent) { const n = document.createElementNS(NS, tag); for (const k in attrs) n.setAttribute(k, attrs[k]); if (parent) parent.appendChild(n); return n; }
  function tooltip(container) {
    const t = document.createElement("div"); t.className = "tip"; container.appendChild(t);
    return {
      show(html, e) { t.innerHTML = html; t.classList.add("on"); const r = container.getBoundingClientRect();
        let x = e.clientX - r.left + 14; if (x + t.offsetWidth > r.width) x = e.clientX - r.left - t.offsetWidth - 14;
        t.style.left = x + "px"; t.style.top = e.clientY - r.top + 14 + "px"; },
      hide() { t.classList.remove("on"); },
    };
  }

  /* Headline stats */
  const m = C.metrics;
  document.getElementById("s-prec").textContent = pct(m.prec20.logit);
  document.getElementById("s-prec-l").textContent =
    `of the model’s top-20% picks were real hits, against a ${pct(m.base_rate)} base rate and ${pct(m.prec20.baseline)} for a language-and-format rule of thumb.`;
  document.getElementById("s-auc").textContent = m.auc.logit.toFixed(2);
  document.getElementById("s-auc-l").textContent =
    `AUC on ${m.n_test} unseen 2026 titles (1.0 is perfect, 0.5 is a coin flip). The rule of thumb scores ${m.auc.baseline.toFixed(2)}.`;

  /* 1. Lift chart */
  (function () {
    const c = document.getElementById("chart-lift");
    const W = 760, H = 300, left = 44, right = 14, top = 22, bottom = 44;
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Actual hit rate by predicted decile" }, c);
    const tip = tooltip(c);
    const y = (v) => top + (1 - v) * (H - top - bottom);
    [0, 0.25, 0.5, 0.75, 1].forEach((v) => {
      el("line", { x1: left, x2: W - right, y1: y(v), y2: y(v), stroke: v ? "var(--grid)" : "var(--axis)" }, svg);
      const t = el("text", { x: left - 8, y: y(v) + 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg); t.textContent = pct(v);
    });
    const n = C.lift.length, bw = (W - left - right) / n;
    C.lift.forEach((d, i) => {
      const x = left + i * bw + 6, w = bw - 12, by = y(d.hit_rate), h = y(0) - by, r = Math.min(4, h);
      el("path", { d: `M${x},${y(0)} V${by + r} Q${x},${by} ${x + r},${by} H${x + w - r} Q${x + w},${by} ${x + w},${by + r} V${y(0)} Z`, fill: "var(--s1)" }, svg);
      const vl = el("text", { x: x + w / 2, y: by - 6, "text-anchor": "middle", "font-size": 12, fill: "var(--ink)" }, svg); vl.textContent = pct(d.hit_rate);
      const lb = el("text", { x: x + w / 2, y: H - bottom + 18, "text-anchor": "middle", "font-size": 12, fill: "var(--muted)" }, svg); lb.textContent = d.decile;
      const hit = el("rect", { x, y: top, width: w, height: y(0) - top, fill: "transparent" }, svg);
      hit.addEventListener("mousemove", (e) => tip.show(`<strong>Group ${d.decile} of 10</strong><br>${d.n} titles · ${pct(d.hit_rate)} were hits<br>Model’s average prediction ${pct(d.mean_p)}`, e));
      hit.addEventListener("mouseleave", tip.hide);
    });
    el("line", { x1: left, x2: W - right, y1: y(m.base_rate), y2: y(m.base_rate), stroke: "var(--ink-2)", "stroke-width": 2, "stroke-dasharray": "6 4" }, svg);
    const xl = el("text", { x: W - right, y: H - 4, "text-anchor": "end", "font-size": 12, fill: "var(--muted)" }, svg);
    xl.textContent = "Predicted likelihood group (1 = least likely, 10 = most likely)";
    document.getElementById("table-lift").innerHTML = `<table><tr><th>Group</th><th class="num">Titles</th><th class="num">Predicted</th><th class="num">Actual hit rate</th></tr>` +
      C.lift.map((d) => `<tr><td>${d.decile}</td><td class="num">${d.n}</td><td class="num">${pct(d.mean_p)}</td><td class="num">${pct(d.hit_rate)}</td></tr>`).join("") + `</table>`;
  })();

  /* 2. Importance */
  (function () {
    const LABEL = { prior_season_log_views: "Previous season’s views", available_globally: "Available globally", has_prior_season: "Has an earlier season",
      lang_group: "Language", format: "Format", log_runtime: "Runtime", weekday: "Release weekday", window: "Release window", type: "Series vs film" };
    const rows = C.importance.filter((r) => r.drop_in_auc > 0);
    const c = document.getElementById("chart-imp");
    const W = 760, rowH = 34, left = 200, right = 60, top = 4;
    const H = top + rows.length * rowH + 8;
    const max = Math.max(...rows.map((r) => r.drop_in_auc));
    const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Permutation importance" }, c);
    rows.forEach((r, i) => {
      const cy = top + i * rowH + rowH / 2, w = (r.drop_in_auc / max) * (W - left - right);
      const t = el("text", { x: left - 12, y: cy + 5, "text-anchor": "end", "font-size": 14, fill: "var(--ink)" }, svg); t.textContent = LABEL[r.feature] || r.feature;
      el("rect", { x: left, y: cy - 10, width: Math.max(2, w), height: 20, rx: 4, fill: "var(--orange-ink)" }, svg);
      const v = el("text", { x: left + w + 8, y: cy + 5, "font-size": 13, fill: "var(--ink-2)" }, svg); v.textContent = "−" + r.drop_in_auc.toFixed(3);
    });
  })();

  /* 3. Scorer */
  const sel = (id, opts, def) => { const s = document.getElementById(id); s.innerHTML = opts.map((o) => `<option>${o}</option>`).join(""); if (def) s.value = def; return s; };
  const langs = Object.keys(M.cat.lang_group), formats = Object.keys(M.cat.format), windows = Object.keys(M.cat.window);
  const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].filter((d) => d in M.cat.weekday);
  sel("f-lang", langs, "Korean"); sel("f-format", formats, "New series (Season 1)"); sel("f-window", windows, "New: early (M1-2)"); sel("f-weekday", days, "Thursday");
  const ids = ["f-type", "f-lang", "f-format", "f-window", "f-weekday", "f-global", "f-runtime", "f-prior"];
  const get = (id) => document.getElementById(id).value;
  function score() {
    const type = get("f-type");
    const fmtSel = document.getElementById("f-format");
    if (type === "Movie") fmtSel.value = "Movie";
    else if (fmtSel.value === "Movie") fmtSel.value = "New series (Season 1)";
    const prior = fmtSel.value === "Returning season" ? parseFloat(get("f-prior")) || 0 : 0;
    const x = { type, lang_group: get("f-lang"), format: fmtSel.value, window: get("f-window"), weekday: get("f-weekday"), available_globally: get("f-global") };
    let z = M.intercept;
    for (const f in x) z += (M.cat[f][x[f]] || 0);
    const num = { log_runtime: Math.log1p(parseFloat(get("f-runtime")) || 1), prior_season_log_views: Math.log1p(prior * 1e6), has_prior_season: prior > 0 ? 1 : 0 };
    for (const f in num) { const n = M.num[f]; z += ((num[f] - n.mean) / n.scale) * n.coef; }
    const p = 1 / (1 + Math.exp(-z));
    document.getElementById("g-p").textContent = pct(p);
    document.getElementById("g-bar").style.width = p * 100 + "%";
    document.getElementById("g-base").style.left = m.base_rate * 100 + "%";
    const ratio = p / m.base_rate;
    document.getElementById("g-txt").textContent = ratio >= 1.5 ? `${ratio.toFixed(1)}× the base rate: worth a close look.`
      : ratio >= 0.75 ? "Close to the base rate: an average bet." : "Well below the base rate: needs a specific reason to buy.";
  }
  ids.forEach((id) => document.getElementById(id).addEventListener("input", score));
  score();

  /* 4. Misses */
  const li = (r) => `<li><strong>${esc(r.title_en)}</strong>: predicted ${pct(r.p)}, actual ${fmtM(r.views)} views</li>`;
  document.getElementById("l-hits").innerHTML = C.surprise_hits.map(li).join("");
  document.getElementById("l-flops").innerHTML = C.surprise_flops.map(li).join("");
})();
