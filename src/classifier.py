"""Case study 3: can we tell a hit before it launches?

Target   : top_quartile (top 25% of views among new releases of the same type in the same half),
           from outputs/new_releases_scored.csv (built by src/benchmark.py).
Features : only things a buyer knows BEFORE release:
           type, language group, format, release window, release weekday, runtime,
           global availability, and, for returning seasons, how the previous season did.
Split    : train on Jul-2024 to Dec-2025 releases, test on Jan-Jun 2026 releases
           (a time split, so the model never sees the future).
Models   : logistic regression (transparent, exported to the web page) and gradient boosting (benchmark).
Output   : docs/case-studies/hit-classifier/data.js, outputs/classifier_*.csv
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "docs" / "case-studies" / "hit-classifier"
OUT = ROOT / "outputs"
TEST_PERIOD = "2026H1"
CAT = ["type", "lang_group", "format", "window", "weekday", "available_globally"]
NUM = ["log_runtime", "prior_season_log_views", "has_prior_season"]


def franchise_key(title: str) -> str:
    t = title.split(" // ")[0]
    t = re.split(r":\s*(season|part|volume|limited series)\b", t, flags=re.I)[0]
    t = re.sub(r"\s\d{1,2}$", "", t)
    return t.strip().lower()


def season_no(title: str) -> int | None:
    m = re.search(r"\b(?:season|part|volume)\s+(\d+)", title, re.I) or re.search(r"\s(\d{1,2})$", title.split(" // ")[0])
    return int(m.group(1)) if m else None


def build_features() -> pd.DataFrame:
    d = pd.read_csv(OUT / "new_releases_scored.csv", parse_dates=["release_date"])
    allt = pd.read_csv(ROOT / "data/processed/titles.csv", parse_dates=["release_date"])
    d["weekday"] = d["release_date"].dt.day_name()
    d["log_runtime"] = np.log1p(d["runtime_hours"].fillna(d["runtime_hours"].median()))

    # Previous season's best half-year views, from any EARLIER report period (no look-ahead).
    allt = allt[allt["type"] == "Show"].copy()
    allt["fkey"] = allt["title_en"].map(franchise_key)
    allt["sno"] = allt["title_en"].map(season_no)
    order = {p: i for i, p in enumerate(sorted(allt["period"].unique()))}
    allt["pidx"] = allt["period"].map(order)
    d["fkey"] = d["title_en"].map(franchise_key)
    d["sno"] = d["title_en"].map(season_no)
    d["pidx"] = d["period"].map(order)
    prior = []
    for _, r in d.iterrows():
        if r["type"] != "Show" or r["format"] != "Returning season" or not r["sno"]:
            prior.append(np.nan)
            continue
        cand = allt[(allt["fkey"] == r["fkey"]) & (allt["sno"] < r["sno"]) & (allt["pidx"] < r["pidx"])]
        prior.append(cand["views"].max() if len(cand) else np.nan)
    d["prior_season_views"] = prior
    d["has_prior_season"] = d["prior_season_views"].notna().astype(int)
    d["prior_season_log_views"] = np.log1p(d["prior_season_views"].fillna(0))
    d["available_globally"] = d["available_globally"].fillna("No")
    d["y"] = d["top_quartile"].astype(int)
    return d


def main() -> None:
    d = build_features()
    train, test = d[d["period"] != TEST_PERIOD], d[d["period"] == TEST_PERIOD]
    X_tr, y_tr, X_te, y_te = train[CAT + NUM], train["y"], test[CAT + NUM], test["y"]

    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", drop=None), CAT),
        ("num", StandardScaler(), NUM),
    ])
    logit = Pipeline([("pre", pre), ("m", LogisticRegression(C=0.5, max_iter=2000))]).fit(X_tr, y_tr)
    gbm = Pipeline([
        ("pre", ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CAT), ("num", "passthrough", NUM)])),
        ("m", HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=300, random_state=0)),
    ]).fit(X_tr, y_tr)

    p_l = logit.predict_proba(X_te)[:, 1]
    p_g = gbm.predict_proba(X_te)[:, 1]
    # Naive baseline: hit rate of the title's language group x format in training data
    prior_rate = train.groupby(["lang_group", "format"])["y"].mean()
    p_b = [prior_rate.get((a, b), y_tr.mean()) for a, b in zip(test["lang_group"], test["format"])]

    def prec_at(p, frac=0.2):
        k = max(1, int(len(p) * frac))
        idx = np.argsort(-np.asarray(p))[:k]
        return float(y_te.values[idx].mean())

    metrics = {
        "n_train": int(len(train)), "n_test": int(len(test)), "base_rate": float(y_te.mean()),
        "auc": {"logit": roc_auc_score(y_te, p_l), "gbm": roc_auc_score(y_te, p_g), "baseline": roc_auc_score(y_te, p_b)},
        "prec20": {"logit": prec_at(p_l), "gbm": prec_at(p_g), "baseline": prec_at(p_b)},
        "brier": {"logit": brier_score_loss(y_te, p_l), "gbm": brier_score_loss(y_te, p_g)},
    }

    # Lift by predicted decile (logistic model)
    t = test.assign(p=p_l)
    t["decile"] = pd.qcut(t["p"].rank(method="first"), 10, labels=False) + 1
    lift = t.groupby("decile").agg(n=("y", "size"), hit_rate=("y", "mean"), mean_p=("p", "mean")).reset_index()

    # Permutation importance on test set (grouped by original feature)
    imp = permutation_importance(logit, X_te, y_te, scoring="roc_auc", n_repeats=30, random_state=0)
    importance = sorted(
        [{"feature": f, "drop_in_auc": float(m)} for f, m in zip(CAT + NUM, imp.importances_mean)],
        key=lambda r: -r["drop_in_auc"],
    )

    # Surprises: what the model could not see coming
    t["views"] = test["views"].values
    surprise_hits = t[(t["y"] == 1)].nsmallest(5, "p")[["title_en", "type", "lang_group", "format", "p", "views"]]
    surprise_flops = t[(t["y"] == 0)].nlargest(5, "p")[["title_en", "type", "lang_group", "format", "p", "views"]]

    # Export the logistic model so the page can score a hypothetical title
    enc = logit.named_steps["pre"].named_transformers_["cat"]
    sc = logit.named_steps["pre"].named_transformers_["num"]
    coefs = logit.named_steps["m"].coef_[0]
    n_cat = sum(len(c) for c in enc.categories_)
    cat_coef = {}
    k = 0
    for f, levels in zip(CAT, enc.categories_):
        cat_coef[f] = {str(lv): float(coefs[k + j]) for j, lv in enumerate(levels)}
        k += len(levels)
    num_coef = {f: {"coef": float(coefs[n_cat + j]), "mean": float(sc.mean_[j]), "scale": float(sc.scale_[j])} for j, f in enumerate(NUM)}
    model = {"intercept": float(logit.named_steps["m"].intercept_[0]), "cat": cat_coef, "num": num_coef}

    OUT.mkdir(exist_ok=True)
    lift.to_csv(OUT / "classifier_lift.csv", index=False)
    t.to_csv(OUT / "classifier_test_scored.csv", index=False)
    payload = {
        "metrics": metrics,
        "lift": json.loads(lift.to_json(orient="records")),
        "importance": importance,
        "surprise_hits": json.loads(surprise_hits.to_json(orient="records")),
        "surprise_flops": json.loads(surprise_flops.to_json(orient="records")),
        "model": model,
        "returning_with_prior": int(d["has_prior_season"].sum()),
    }
    WEB.mkdir(parents=True, exist_ok=True)
    (WEB / "data.js").write_text("window.CLF = " + json.dumps(payload, ensure_ascii=False) + ";\n", encoding="utf-8")

    print(json.dumps(metrics, indent=1))
    print(lift.round(3).to_string(index=False))
    print(pd.DataFrame(importance).round(4).to_string(index=False))
    print("Returning seasons with prior-season data:", payload["returning_with_prior"])
    print("Surprise hits:\n", surprise_hits.to_string(index=False))
    print("Surprise flops:\n", surprise_flops.to_string(index=False))


if __name__ == "__main__":
    main()
