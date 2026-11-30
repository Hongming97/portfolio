"""Build a tidy title-level dataset from Netflix's public "What We Watched" reports.

Inputs  : data/raw/wwr_*.xlsx  (see src/fetch_data.ps1 for sources)
Output  : data/processed/titles.csv

Derived fields
--------------
language  : inferred from the script of the original-language title Netflix
            appends after " // " (e.g. "Black Space // בלקספייס"). Titles with no
            original-language name are tagged "English (no original title)".
format    : Movie / Limited series / New series (Season 1) / Returning season / Other TV
window    : when the title premiered relative to the report half
            New: early (months 1-2) / mid (3-4) / late (5-6), Prior release, No date listed
"""
from __future__ import annotations

import glob
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

PERIOD_START = {
    "2024H2": "2024-07-01",
    "2025H1": "2025-01-01",
    "2025H2": "2025-07-01",
    "2026H1": "2026-01-01",
}


def _dominant_script(text: str) -> str | None:
    counts: Counter[str] = Counter()
    for ch in text:
        if ch.isalpha():
            counts[unicodedata.name(ch, "UNKNOWN").split()[0]] += 1
    if not counts:
        return None
    # Japanese titles mix kanji (CJK) with kana: any kana means Japanese.
    if counts["HIRAGANA"] or counts["KATAKANA"]:
        return "JAPANESE"
    return counts.most_common(1)[0][0]


SCRIPT_TO_LANGUAGE = {
    "HANGUL": "Korean",
    "JAPANESE": "Japanese",
    "CJK": "Chinese",
    "THAI": "Thai",
    "DEVANAGARI": "Indian languages",
    "TAMIL": "Indian languages",
    "TELUGU": "Indian languages",
    "KANNADA": "Indian languages",
    "MALAYALAM": "Indian languages",
    "BENGALI": "Indian languages",
    "ARABIC": "Arabic",
    "LATIN": "Other non-English (Latin script)",
}


def infer_language(title: str) -> str:
    if " // " not in title:
        return "English (no original title)"
    original = title.split(" // ", 1)[1]
    script = _dominant_script(original)
    return SCRIPT_TO_LANGUAGE.get(script, "Other non-English")


def infer_format(title: str, kind: str) -> str:
    if kind == "Movie":
        return "Movie"
    english = title.split(" // ", 1)[0]
    if re.search(r"limited series", english, re.I):
        return "Limited series"
    m = re.search(r"\b(?:season|part|volume|vol\.)\s+(\d+)", english, re.I)
    if not m:
        # Sequel numbering such as "Stranger Things 5" (but not years like "1992")
        m = re.search(r"\s(\d{1,2})$", english)
    if m:
        return "New series (Season 1)" if int(m.group(1)) == 1 else "Returning season"
    return "Other TV (no season label)"


def runtime_hours(value) -> float | None:
    if pd.isna(value):
        return None
    # Some cells carry footnote markers, e.g. "1:44*"
    parts = re.findall(r"\d+", str(value))
    if len(parts) < 2:
        return None
    return int(parts[0]) + int(parts[1]) / 60


def release_window(release, period: str) -> str:
    if pd.isna(release):
        return "No date listed"
    start = pd.Timestamp(PERIOD_START[period])
    release = pd.Timestamp(release)
    if release < start:
        return "Prior release"
    month = (release.year - start.year) * 12 + release.month - start.month + 1
    if month <= 2:
        return "New: early (M1-2)"
    if month <= 4:
        return "New: mid (M3-4)"
    return "New: late (M5-6)"


def load_report(path: Path) -> pd.DataFrame:
    period = re.search(r"(\d{4}H[12])", path.name).group(1)
    sheets = pd.ExcelFile(path).sheet_names  # [TV, Film] or [Shows, Movies]
    frames = []
    for sheet, kind in zip(sheets, ["Show", "Movie"]):
        df = pd.read_excel(path, sheet_name=sheet, header=5).iloc[:, 1:]
        df = df.dropna(subset=["Title"])
        # Drop footnote rows and the aggregate "Other Shows/Movies" rows (titles
        # under 50k views), which later reports add and which have no views figure.
        df["Views"] = pd.to_numeric(df["Views"], errors="coerce")
        df["Hours Viewed"] = pd.to_numeric(df["Hours Viewed"], errors="coerce")
        df = df.dropna(subset=["Views", "Hours Viewed"])
        df["type"] = kind
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["period"] = period
    return df


def main() -> None:
    files = sorted(RAW.glob("wwr_*.xlsx"))
    if not files:
        sys.exit("No reports in data/raw. Run src/fetch_data.ps1 first.")
    df = pd.concat([load_report(p) for p in files], ignore_index=True)
    df = df.rename(
        columns={
            "Title": "title",
            "Available Globally?": "available_globally",
            "Release Date": "release_date",
            "Hours Viewed": "hours_viewed",
            "Runtime": "runtime",
            "Views": "views",
        }
    )
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    df["runtime_hours"] = df["runtime"].map(runtime_hours)
    df["title_en"] = df["title"].str.split(" // ").str[0].str.strip()
    df["language"] = df["title"].map(infer_language)
    df["language_source"] = df["language"].str.startswith("English").map(
        {True: "default", False: "original-title script"}
    )
    # Titles whose original name matches the English one (e.g. "Lupin") carry no
    # " // " suffix. Where Netflix's Top 10 files them as Non-English, use that.
    top10_path = RAW / "all-weeks-global.xlsx"
    if top10_path.exists():
        t10 = pd.read_excel(top10_path)
        t10["key"] = t10["season_title"].fillna(t10["show_title"]).str.strip().str.lower()
        non_en = set(t10.loc[t10["category"].str.contains("Non-English"), "key"])
        en = set(t10.loc[~t10["category"].str.contains("Non-English"), "key"])
        key = df["title_en"].str.lower()
        override = df["language"].str.startswith("English") & key.isin(non_en)
        df.loc[override, "language"] = "Other non-English"
        df.loc[override, "language_source"] = "Netflix Top 10 category"
        confirm = df["language"].str.startswith("English") & key.isin(en)
        df.loc[confirm, "language_source"] = "Netflix Top 10 category"
    df["language"] = df["language"].replace({"English (no original title)": "English"})
    df["format"] = [infer_format(t, k) for t, k in zip(df["title"], df["type"])]
    df["window"] = [release_window(r, p) for r, p in zip(df["release_date"], df["period"])]
    df["is_new_release"] = df["window"].str.startswith("New")

    cols = [
        "period", "type", "title", "title_en", "language", "language_source", "format", "window",
        "is_new_release", "release_date", "available_globally", "runtime_hours",
        "hours_viewed", "views",
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    df[cols].to_csv(OUT / "titles.csv", index=False, encoding="utf-8")
    print(f"{len(df):,} title-periods written to {OUT / 'titles.csv'}")
    print(df.groupby(["period", "type"]).size().unstack())


if __name__ == "__main__":
    main()
