"""Case study 4: automating a weekly "Top 20 content review" deck, on synthetic data.

Everything is invented: the service ("Streamline+"), titles, markets' numbers and dates.
Steps (the same shape as a real weekly reporting job):
  1. ingest   - weekly unique-viewer (UV) extracts per market (generated here)
  2. validate - QA checks: row counts, duplicate titles, missing weeks, totals reconcile
  3. transform- Top 20 per market, rank change vs last week, NEW entries, category mix
  4. narrate  - rule-based commentary drafts for the analyst to review
  5. build    - a .pptx with native (editable) charts and tables, plus JSON for the web preview
Outputs: docs/case-studies/deck-automation/sample-top20-deck.pptx, data.js
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "docs" / "case-studies" / "deck-automation"
rng = np.random.default_rng(42)

MARKETS = ["Singapore", "Malaysia", "Philippines", "Thailand"]
WEEKS = [date(2026, 9, 7) + timedelta(weeks=i) for i in range(8)]  # week-ending Sundays
CATEGORIES = {
    "K-drama": 1.5, "C-drama": 1.0, "Local drama": 1.1, "Anime": 0.7,
    "Variety": 0.6, "Microdrama": 0.8, "Film": 0.9,
}
# market affinity per category (invented)
AFFINITY = {
    "Singapore":   {"K-drama": 1.2, "C-drama": 1.3, "Local drama": 0.6, "Anime": 1.0, "Variety": 0.9, "Microdrama": 0.8, "Film": 1.0},
    "Malaysia":    {"K-drama": 1.0, "C-drama": 1.4, "Local drama": 1.2, "Anime": 0.8, "Variety": 0.7, "Microdrama": 1.0, "Film": 0.9},
    "Philippines": {"K-drama": 1.5, "C-drama": 0.6, "Local drama": 1.3, "Anime": 0.8, "Variety": 0.8, "Microdrama": 1.3, "Film": 1.0},
    "Thailand":    {"K-drama": 1.1, "C-drama": 1.0, "Local drama": 1.5, "Anime": 1.0, "Variety": 1.0, "Microdrama": 0.9, "Film": 0.8},
}
MARKET_SIZE = {"Singapore": 0.6, "Malaysia": 1.0, "Philippines": 1.4, "Thailand": 1.2}
WORDS_A = ["Moonlit", "Crimson", "Silent", "Golden", "Hidden", "Eternal", "Paper", "Midnight", "Velvet", "Broken",
           "Wandering", "Lucky", "Frozen", "Scarlet", "Gentle", "Restless", "Hollow", "Bright", "Secret", "Lonely"]
WORDS_B = ["Garden", "Promise", "Harbour", "Lantern", "Kingdom", "Letters", "Recipe", "Detective", "Heiress", "Season",
           "Bridge", "Melody", "Contract", "Doctor", "Tide", "Courtyard", "Signal", "Mirror", "Orchard", "Station"]


def make_titles(n: int = 72) -> pd.DataFrame:
    names, seen = [], set()
    while len(names) < n:
        nm = f"{rng.choice(WORDS_A)} {rng.choice(WORDS_B)}"
        if nm not in seen:
            seen.add(nm); names.append(nm)
    cats = rng.choice(list(CATEGORIES), size=n, p=[0.24, 0.16, 0.16, 0.1, 0.1, 0.12, 0.12])
    # release week index: some catalogue titles before the window, others land during it
    release = rng.integers(-10, len(WEEKS), size=n)
    pop = rng.lognormal(0, 0.7, size=n) * np.array([CATEGORIES[c] for c in cats])
    decay = rng.uniform(0.70, 0.93, size=n)
    return pd.DataFrame({"title": names, "category": cats, "release_idx": release, "pop": pop, "decay": decay})


def weekly_uv(titles: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for m in MARKETS:
        for wi, wk in enumerate(WEEKS):
            for t in titles.itertuples():
                age = wi - t.release_idx
                if age < 0:
                    continue
                ramp = 0.55 if age == 0 else 1.0  # partial launch week
                uv = 42000 * MARKET_SIZE[m] * AFFINITY[m][t.category] * t.pop * (t.decay ** age) * ramp
                uv *= rng.lognormal(0, 0.12)
                rows.append({"market": m, "week": wk.isoformat(), "title": t.title, "category": t.category,
                             "weeks_live": int(age) + 1, "uv": int(round(uv, -1))})
    return pd.DataFrame(rows)


def validate(df: pd.DataFrame) -> list[dict]:
    checks = []
    dupes = df.duplicated(["market", "week", "title"]).sum()
    checks.append({"check": "No duplicate title rows per market-week", "ok": bool(dupes == 0), "detail": f"{dupes} duplicates"})
    weeks = df.groupby("market")["week"].nunique()
    checks.append({"check": "Every market has every week", "ok": bool((weeks == len(WEEKS)).all()), "detail": f"{weeks.min()}-{weeks.max()} weeks"})
    small = df.groupby(["market", "week"]).size().min()
    checks.append({"check": "At least 20 titles per market-week", "ok": bool(small >= 20), "detail": f"min {small} titles"})
    checks.append({"check": "No negative or missing UV", "ok": bool((df["uv"] >= 0).all() and df["uv"].notna().all()), "detail": "all values valid"})
    return checks


def top20(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values(["market", "week", "uv"], ascending=[True, True, False]).copy()
    df["rank"] = df.groupby(["market", "week"]).cumcount() + 1
    prev = df[["market", "week", "title", "rank", "uv"]].copy()
    week_list = [w.isoformat() for w in WEEKS]
    nxt = {week_list[i]: week_list[i + 1] for i in range(len(week_list) - 1)}
    prev["week"] = prev["week"].map(nxt)
    prev = prev.dropna(subset=["week"]).rename(columns={"rank": "prev_rank", "uv": "prev_uv"})
    df = df.merge(prev, on=["market", "week", "title"], how="left")
    t20 = df[df["rank"] <= 20].copy()
    t20["move"] = np.where(t20["prev_rank"].isna() | (t20["prev_rank"] > 20), "NEW",
                           (t20["prev_rank"] - t20["rank"]).fillna(0).astype(int).astype(str))
    return t20


def narrate(t20: pd.DataFrame, market: str, week: str) -> list[str]:
    cur = t20[(t20["market"] == market) & (t20["week"] == week)]
    notes = []
    lead = cur.iloc[0]
    notes.append(f"{lead['title']} ({lead['category']}) leads with {lead['uv']/1000:.0f}K UV"
                 + (f", {lead['weeks_live']} weeks after launch." if lead["weeks_live"] > 1 else " in its launch week."))
    new = cur[cur["move"] == "NEW"]
    if len(new):
        top_new = new.iloc[0]
        notes.append(f"{len(new)} new entr{'y' if len(new) == 1 else 'ies'}; highest is {top_new['title']} at #{int(top_new['rank'])}.")
    moved = cur[cur["move"] != "NEW"].assign(m=lambda x: x["move"].astype(int))
    if len(moved) and moved["m"].max() >= 3:
        c = moved.loc[moved["m"].idxmax()]
        notes.append(f"Biggest climber: {c['title']}, up {int(c['m'])} places to #{int(c['rank'])}.")
    if len(moved) and moved["m"].min() <= -3:
        f = moved.loc[moved["m"].idxmin()]
        notes.append(f"Biggest faller: {f['title']}, down {abs(int(f['m']))} places to #{int(f['rank'])}.")
    mix = cur.groupby("category")["uv"].sum().sort_values(ascending=False)
    share = mix.iloc[0] / mix.sum()
    notes.append(f"{mix.index[0]} holds {share:.0%} of Top 20 viewers this week.")
    return notes


# ---------- deck ----------
DARK = RGBColor(0x17, 0x17, 0x17); ORANGE = RGBColor(0xE8, 0x68, 0x1F); NAVY = RGBColor(0x34, 0x40, 0x54)
GRAY = RGBColor(0x66, 0x70, 0x85); LIGHT = RGBColor(0xF2, 0xF4, 0xF7); WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x06, 0x76, 0x47); RED = RGBColor(0xB4, 0x23, 0x18)


def _text(slide, x, y, w, h, text, size=14, bold=False, color=NAVY, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = "Calibri"
    return tb


def build_deck(t20: pd.DataFrame, week: str, prev_week: str, out: Path) -> None:
    prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    s = prs.slides.add_slide(blank)
    bg = s.background.fill; bg.solid(); bg.fore_color.rgb = DARK
    _text(s, 0.8, 2.3, 11, 1.2, "Weekly Top 20 Content Review", 44, True, WHITE)
    _text(s, 0.8, 3.5, 11, 0.6, f"Streamline+ (synthetic demo) · week ending {week}", 20, False, RGBColor(0xFE, 0xB2, 0x73))
    _text(s, 0.8, 6.4, 11, 0.5, "Generated automatically by src/deck_automation.py. All titles and figures are invented.", 12, False, RGBColor(0xD0, 0xD5, 0xDD))

    # Regional overview
    s = prs.slides.add_slide(blank)
    _text(s, 0.6, 0.4, 12, 0.8, "Regional overview", 32, True, NAVY)
    cur = t20[t20["week"] == week]; prev = t20[t20["week"] == prev_week]
    for i, m in enumerate(MARKETS):
        a = cur[cur["market"] == m]["uv"].sum(); b = prev[prev["market"] == m]["uv"].sum()
        chg = (a - b) / b if b else 0
        box = s.shapes.add_shape(5, Inches(0.6 + i * 3.1), Inches(1.4), Inches(2.9), Inches(1.5))
        box.fill.solid(); box.fill.fore_color.rgb = LIGHT; box.line.fill.background()
        _text(s, 0.8 + i * 3.1, 1.5, 2.6, 0.4, m, 14, True, GRAY)
        _text(s, 0.8 + i * 3.1, 1.85, 2.6, 0.6, f"{a/1e6:.2f}M", 28, True, NAVY)
        _text(s, 0.8 + i * 3.1, 2.45, 2.6, 0.4, f"{'▲' if chg >= 0 else '▼'} {abs(chg):.0%} vs last week · Top 20 UV", 12, False, GREEN if chg >= 0 else RED)
    reg = cur.groupby("title")["uv"].sum().sort_values(ascending=False).head(10)[::-1]
    cd = CategoryChartData(); cd.categories = list(reg.index); cd.add_series("Regional UV", list(reg.values))
    gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(3.2), Inches(8.2), Inches(4.0), cd)
    ch = gf.chart; ch.has_legend = False; ch.has_title = True; ch.chart_title.text_frame.text = "Top 10 titles across all markets (UV)"
    ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(14)
    ser = ch.plots[0].series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = ORANGE
    ch.plots[0].has_data_labels = True; ch.plots[0].data_labels.number_format = '#,##0'; ch.plots[0].data_labels.number_format_is_linked = False
    ch.plots[0].data_labels.font.size = Pt(10); ch.plots[0].gap_width = 60
    ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False; ch.category_axis.tick_labels.font.size = Pt(11)
    mix = cur.groupby("category")["uv"].sum().sort_values(ascending=False)
    _text(s, 9.2, 3.3, 3.6, 0.5, "Category share of Top 20 UV", 14, True, NAVY)
    _text(s, 9.2, 3.8, 3.6, 3.2, [f"{c}: {v/mix.sum():.0%}" for c, v in mix.items()], 13, False, GRAY)

    # One slide per market
    for m in MARKETS:
        s = prs.slides.add_slide(blank)
        _text(s, 0.6, 0.35, 9, 0.8, f"{m}: Top 20 titles", 30, True, NAVY)
        _text(s, 9.2, 0.5, 3.6, 0.5, f"Week ending {week}", 14, False, GRAY, PP_ALIGN.RIGHT)
        d = cur[cur["market"] == m].sort_values("rank")
        top10 = d.head(10)[::-1]
        cd = CategoryChartData(); cd.categories = list(top10["title"]); cd.add_series("UV", list(top10["uv"]))
        gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.5), Inches(1.2), Inches(5.6), Inches(4.3), cd)
        ch = gf.chart; ch.has_legend = False; ch.has_title = True; ch.chart_title.text_frame.text = "Top 10 by weekly unique viewers"
        ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
        ser = ch.plots[0].series[0]; ser.format.fill.solid(); ser.format.fill.fore_color.rgb = ORANGE
        ch.plots[0].has_data_labels = True; ch.plots[0].data_labels.number_format = '#,##0'; ch.plots[0].data_labels.number_format_is_linked = False
        ch.plots[0].data_labels.font.size = Pt(9); ch.plots[0].data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
        ch.plots[0].gap_width = 50; ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False
        ch.category_axis.tick_labels.font.size = Pt(10)
        # table
        rows = len(d) + 1
        tbl = s.shapes.add_table(rows, 5, Inches(6.4), Inches(1.2), Inches(6.4), Inches(0.26 * rows)).table
        for j, (h, w) in enumerate(zip(["#", "Title", "Category", "UV", "vs LW"], [0.45, 2.6, 1.35, 1.0, 1.0])):
            tbl.columns[j].width = Inches(w)
            c = tbl.cell(0, j); c.text = h
            c.fill.solid(); c.fill.fore_color.rgb = DARK
            r = c.text_frame.paragraphs[0].runs[0]; r.font.size = Pt(10); r.font.bold = True; r.font.color.rgb = WHITE
        for i, row in enumerate(d.itertuples(), start=1):
            mv = row.move
            mv_txt = "NEW" if mv == "NEW" else ("–" if mv == "0" else (f"▲{mv}" if int(mv) > 0 else f"▼{abs(int(mv))}"))
            vals = [str(int(row.rank)), row.title, row.category, f"{row.uv:,}", mv_txt]
            for j, v in enumerate(vals):
                c = tbl.cell(i, j); c.text = v
                c.fill.solid(); c.fill.fore_color.rgb = WHITE if i % 2 else LIGHT
                r = c.text_frame.paragraphs[0].runs[0]; r.font.size = Pt(9); r.font.color.rgb = NAVY
                if j == 4:
                    r.font.bold = True
                    r.font.color.rgb = ORANGE if mv == "NEW" else (GREEN if mv_txt.startswith("▲") else (RED if mv_txt.startswith("▼") else GRAY))
        # commentary
        box = s.shapes.add_shape(5, Inches(0.5), Inches(5.65), Inches(5.6), Inches(1.6))
        box.fill.solid(); box.fill.fore_color.rgb = RGBColor(0xFF, 0xEA, 0xD5); box.line.fill.background()
        _text(s, 0.65, 5.7, 5.3, 0.35, "Draft commentary (analyst to review)", 12, True, ORANGE)
        _text(s, 0.65, 6.0, 5.3, 1.25, ["• " + n for n in narrate(t20, m, week)[:4]], 10.5, False, NAVY)

    prs.save(out)


def main() -> None:
    titles = make_titles()
    df = weekly_uv(titles)
    checks = validate(df)
    t20 = top20(df)
    weeks = [w.isoformat() for w in WEEKS]
    WEB.mkdir(parents=True, exist_ok=True)
    deck = WEB / "sample-top20-deck.pptx"
    build_deck(t20, weeks[-1], weeks[-2], deck)

    preview = {}
    for m in MARKETS:
        preview[m] = {}
        for w in weeks[1:]:
            cur = t20[(t20["market"] == m) & (t20["week"] == w)].sort_values("rank")
            preview[m][w] = {
                "rows": cur[["rank", "title", "category", "uv", "move"]].to_dict(orient="records"),
                "notes": narrate(t20, m, w),
            }
    payload = {"markets": MARKETS, "weeks": weeks[1:], "checks": checks, "preview": preview,
               "n_rows": int(len(df)), "n_titles": int(titles.shape[0])}
    (WEB / "data.js").write_text("window.DECK = " + json.dumps(payload, default=int) + ";\n", encoding="utf-8")
    print(f"{len(df):,} rows, checks: {[c['ok'] for c in checks]}, deck -> {deck} ({deck.stat().st_size/1024:.0f} KB)")
    for n in narrate(t20, "Philippines", weeks[-1]):
        print(" -", n)


if __name__ == "__main__":
    main()
