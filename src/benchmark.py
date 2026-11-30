"""Quartile benchmarks for new Netflix releases (public "What We Watched" data).

Question: for a title of a given type / language / format / release window, what
level of views is typical (P50), weak (<P25) and strong (>P75)? Those bands are
the yardstick for "is this worth the money": they set the expected return you
compare a licence fee against.

Universe: titles whose Netflix release date falls inside the report half
(n ~ 1,850 across Jul-2024 to Jun-2026), so each is measured on its first
half-year on the service.
Outputs: outputs/*.csv and docs/case-studies/content-value/data.json
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
WEB = ROOT / "docs" / "case-studies" / "content-value"
MIN_N = 15  # peer groups smaller than this are not benchmarked

LANG_GROUP = {
    "English": "English",
    "Korean": "Korean",
    "Japanese": "Japanese",
    "Chinese": "Other Asian",
    "Thai": "Other Asian",
    "Indian languages": "Other Asian",
    "Other non-English (Latin script)": "Europe & LatAm",
    "Other non-English": "Other non-English",
    "Arabic": "Other non-English",
}
WINDOW_ORDER = ["New: early (M1-2)", "New: mid (M3-4)", "New: late (M5-6)"]


def bands(g: pd.DataFrame) -> pd.Series:
    v = g["views"]
    return pd.Series(
        {
            "n": len(v),
            "p25": v.quantile(0.25),
            "p50": v.quantile(0.50),
            "p75": v.quantile(0.75),
            "p90": v.quantile(0.90),
            "top_q_rate": g["top_quartile"].mean(),
            "median_runtime_h": g["runtime_hours"].median(),
        }
    )


def table(df: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    t = df.groupby(by).apply(bands, include_groups=False).reset_index()
    t["n"] = t["n"].astype(int)
    t["benchmarked"] = t["n"] >= MIN_N
    return t


def main() -> None:
    d = pd.read_csv(ROOT / "data/processed/titles.csv", parse_dates=["release_date"])
    new = d[d["is_new_release"]].copy()
    new["lang_group"] = new["language"].map(LANG_GROUP)
    # "Top quartile" is relative to all new releases of the same type in the same half,
    # so a title is only compared with what it competed against.
    cut = new.groupby(["period", "type"])["views"].transform(lambda s: s.quantile(0.75))
    new["top_quartile"] = new["views"] >= cut
    new["quartile"] = new.groupby(["period", "type"])["views"].transform(
        lambda s: pd.qcut(s.rank(method="first"), 4, labels=["Q4", "Q3", "Q2", "Q1"])
    )

    OUT.mkdir(exist_ok=True)
    tabs = {
        "type": table(new, ["type"]),
        "lang": table(new, ["type", "lang_group"]),
        "format": table(new, ["type", "format"]),
        "window": table(new, ["type", "window"]),
        "lang_window": table(new, ["type", "lang_group", "window"]),
    }
    for name, t in tabs.items():
        t.to_csv(OUT / f"benchmark_{name}.csv", index=False)
    new.to_csv(OUT / "new_releases_scored.csv", index=False)

    # Concentration: share of all new-release views captured by the top 10% of titles
    conc = {}
    for typ, g in new.groupby("type"):
        s = g["views"].sort_values(ascending=False)
        conc[typ] = float(s.head(max(1, round(len(s) * 0.1))).sum() / s.sum())

    # Compact JSON for the web page
    def rows(t):
        t = t[t["benchmarked"]].copy()
        return json.loads(t.to_json(orient="records"))

    top_titles = (
        new.sort_values("views", ascending=False)
        .groupby("type")
        .head(5)[["type", "title_en", "lang_group", "format", "window", "views", "period"]]
    )
    WEB.mkdir(parents=True, exist_ok=True)
    payload = {
        "n_new": int(len(new)),
        "n_all": int(len(d)),
        "periods": sorted(d["period"].unique().tolist()),
        "concentration_top10pct": conc,
        "type": rows(tabs["type"]),
        "lang": rows(tabs["lang"]),
        "format": rows(tabs["format"]),
        "window": rows(tabs["window"]),
        "lang_window": rows(tabs["lang_window"]),
        "top_titles": json.loads(top_titles.to_json(orient="records")),
        "min_n": MIN_N,
    }
    (WEB / "data.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
    # Same payload as a script so the page also works when opened from disk.
    (WEB / "data.js").write_text(
        "window.BENCH = " + json.dumps(payload) + ";\n", encoding="utf-8"
    )

    # Tableau Public extract: one row per new release, with its peer-group bands.
    tab = ROOT / "data" / "tableau"
    tab.mkdir(parents=True, exist_ok=True)
    lw = tabs["lang_window"][["type", "lang_group", "window", "n", "p25", "p50", "p75"]]
    lw = lw.rename(columns={"n": "peer_n", "p25": "peer_p25", "p50": "peer_p50", "p75": "peer_p75"})
    new.merge(lw, on=["type", "lang_group", "window"], how="left").to_csv(
        tab / "new_releases_with_peer_bands.csv", index=False, encoding="utf-8"
    )

    pd.set_option("display.width", 200)
    for name, t in tabs.items():
        print(f"\n== {name}")
        print(t.round(3).to_string(index=False))
    print("\nTop-10% share of views:", {k: round(v, 3) for k, v in conc.items()})


if __name__ == "__main__":
    main()
