"""Case study 2: reach vs staying power, from Netflix's public weekly Top 10 (global).

Each "run" is one title (show + season) in one Top 10 list.
  reach    = launch views: the higher of its first two chart weeks. Netflix weeks
             run Monday-Sunday and most titles launch Wednesday-Friday, so the
             first week is usually partial; taking the better of weeks 1-2 avoids
             penalising a Friday launch.
  staying  = total weeks in the Top 10.

Universe: runs that debut once weekly views are published for every list
(from 2023-07-02) and that have left the chart at least 3 weeks before the
latest week, so their run length is final.
Quadrants split each list at its own medians, so English and non-English
titles are judged against their own lists.
"""
from __future__ import annotations

import json
from pathlib import Path
import warnings

import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "docs" / "case-studies" / "reach-vs-staying-power"
OUT = ROOT / "outputs"

QUADRANTS = {
    (True, True): "Franchise anchor",
    (True, False): "Launch spike",
    (False, True): "Slow burner",
    (False, False): "Catalogue filler",
}


def main() -> None:
    d = pd.read_excel(ROOT / "data/raw/all-weeks-global.xlsx")
    d["week"] = pd.to_datetime(d["week"])
    d["season_title"] = d["season_title"].fillna("")
    d["title"] = d["season_title"].where(d["season_title"] != "", d["show_title"])
    key = ["category", "show_title", "season_title"]
    d = d.sort_values(key + ["week"])
    d["chart_week_no"] = d.groupby(key).cumcount() + 1

    latest = d["week"].max()
    first_full_views_week = d.loc[d["weekly_views"].notna()].groupby("week")["weekly_views"].count()
    views_from = first_full_views_week[first_full_views_week == 40].index.min()

    runs = d.groupby(key).agg(
        title=("title", "first"),
        debut=("week", "min"),
        last=("week", "max"),
        weeks=("cumulative_weeks_in_top_10", "max"),
        cum_at_debut=("cumulative_weeks_in_top_10", "min"),
        best_rank=("weekly_rank", "min"),
        top10_views=("weekly_views", "sum"),
    ).reset_index()
    launch = (
        d[d["chart_week_no"] <= 2].groupby(key)["weekly_views"].max().rename("reach").reset_index()
    )
    runs = runs.merge(launch, on=key)

    keep = (
        (runs["debut"] >= views_from)
        & (runs["cum_at_debut"] == 1)
        & (runs["last"] <= latest - pd.Timedelta(weeks=3))
        & runs["reach"].notna()
    )
    excluded_active = int(((runs["debut"] >= views_from) & (runs["last"] > latest - pd.Timedelta(weeks=3))).sum())
    r = runs[keep].copy()

    r["reach_med"] = r.groupby("category")["reach"].transform("median")
    r["weeks_med"] = r.groupby("category")["weeks"].transform("median")
    r["high_reach"] = r["reach"] > r["reach_med"]
    r["high_stay"] = r["weeks"] > r["weeks_med"]
    r["quadrant"] = [QUADRANTS[(a, b)] for a, b in zip(r["high_reach"], r["high_stay"])]
    r["reach_pct"] = r.groupby("category")["reach"].rank(pct=True)

    # Summary per category x quadrant
    summ = (
        r.groupby(["category", "quadrant"])
        .agg(n=("title", "size"), median_reach=("reach", "median"), median_weeks=("weeks", "median"),
             top10_views=("top10_views", "sum"))
        .reset_index()
    )
    summ["share_titles"] = summ["n"] / summ.groupby("category")["n"].transform("sum")
    summ["share_views"] = summ["top10_views"] / summ.groupby("category")["top10_views"].transform("sum")

    overall = (
        r.groupby("quadrant")
        .agg(n=("title", "size"), top10_views=("top10_views", "sum"))
        .reset_index()
    )
    overall["share_titles"] = overall["n"] / overall["n"].sum()
    overall["share_views"] = overall["top10_views"] / overall["top10_views"].sum()

    # Does launch reach predict staying power? Spearman rank correlation per list.
    # (Pearson on ranks = Spearman, without needing scipy)
    corr = {c: float(g["reach"].rank().corr(g["weeks"].rank())) for c, g in r.groupby("category")}
    # Of high-reach titles, how many stay? Of low-reach, how many still stay?
    stay_given = r.groupby("high_reach")["high_stay"].mean().to_dict()

    medians = r.groupby("category")[["reach_med", "weeks_med"]].first().reset_index()

    examples = (
        r.sort_values("top10_views", ascending=False)
        .groupby(["category", "quadrant"]).head(3)[["category", "quadrant", "title", "reach", "weeks"]]
    )

    OUT.mkdir(exist_ok=True)
    r.to_csv(OUT / "quadrant_runs.csv", index=False, encoding="utf-8")
    summ.to_csv(OUT / "quadrant_summary.csv", index=False)
    tab = ROOT / "data" / "tableau"
    tab.mkdir(parents=True, exist_ok=True)
    r[["category", "title", "debut", "last", "reach", "weeks", "best_rank", "top10_views",
       "quadrant", "reach_med", "weeks_med"]].to_csv(tab / "top10_runs_quadrants.csv", index=False, encoding="utf-8")

    pts = r[["category", "title", "reach", "weeks", "quadrant", "best_rank", "debut"]].copy()
    pts["debut"] = pts["debut"].dt.strftime("%Y-%m-%d")
    payload = {
        "n_runs": int(len(r)),
        "excluded_active": excluded_active,
        "views_from": views_from.strftime("%Y-%m-%d"),
        "latest": latest.strftime("%Y-%m-%d"),
        "medians": json.loads(medians.to_json(orient="records")),
        "summary": json.loads(summ.to_json(orient="records")),
        "overall": json.loads(overall.to_json(orient="records")),
        "spearman": corr,
        "stay_given_high_reach": float(stay_given.get(True, 0)),
        "stay_given_low_reach": float(stay_given.get(False, 0)),
        "examples": json.loads(examples.to_json(orient="records")),
        "points": json.loads(pts.to_json(orient="records")),
    }
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / "data.js").write_text("window.QUAD = " + json.dumps(payload, ensure_ascii=False) + ";\n", encoding="utf-8")

    pd.set_option("display.width", 200)
    print(f"Runs: {len(r):,} (views from {views_from.date()}, latest {latest.date()}, {excluded_active} still charting excluded)")
    print(medians.to_string(index=False))
    print(summ.round(3).to_string(index=False))
    print(overall.round(3).to_string(index=False))
    print("Spearman reach~weeks:", {k: round(v, 2) for k, v in corr.items()})
    print("P(high stay | high reach) =", round(stay_given.get(True, 0), 3),
          " P(high stay | low reach) =", round(stay_given.get(False, 0), 3))
    print(examples.to_string(index=False))


if __name__ == "__main__":
    main()
