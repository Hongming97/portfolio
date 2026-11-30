"""Check the script-based language tag against Netflix's own English / Non-English
split in the weekly Top 10 data (for titles that appear in both sources)."""
from pathlib import Path
import warnings

import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]

titles = pd.read_csv(ROOT / "data/processed/titles.csv")
top10 = pd.read_excel(ROOT / "data/raw/all-weeks-global.xlsx")
top10["key"] = top10["season_title"].fillna(top10["show_title"]).str.strip().str.lower()
top10["netflix_lang"] = top10["category"].str.contains("Non-English").map(
    {True: "Non-English", False: "English"}
)
ref = top10.drop_duplicates("key")[["key", "netflix_lang"]]

t = titles.drop_duplicates("title_en").copy()
t["key"] = t["title_en"].str.lower()
# Validate the script-only tag (before the Top 10 override), otherwise the check is circular.
t["ours"] = (t["language_source"] == "original-title script").map(
    {True: "Non-English", False: "English"}
)
m = t.merge(ref, on="key")

ct = pd.crosstab(m["ours"], m["netflix_lang"], margins=True)
acc = (m["ours"] == m["netflix_lang"]).mean()
print(f"Matched {len(m):,} titles to Top 10 entries. Agreement: {acc:.1%}")
print(ct)
miss = m[(m["ours"] == "English") & (m["netflix_lang"] == "Non-English")]
print("\nSample of non-English titles we tagged English:")
print(miss["title"].head(15).to_string())

out = ROOT / "outputs"
out.mkdir(exist_ok=True)
ct.to_csv(out / "language_validation.csv")
