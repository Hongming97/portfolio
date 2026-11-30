"""Insert (or refresh) the TL;DR box at the end of each case study's <header class="hero">."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs" / "case-studies"
SOLO = "Solo: framing, data, model and write-up"
TLDR = {
    "rpi": [
        ("My role", "Designed and ran this model in my current role; rebuilt here from scratch"),
        ("Stack", "Python (synthetic data generator) · JavaScript attribution engine running live in the page"),
        ("Data", "48 synthetic assets over one quarter. No company data or real weights"),
        ("Outcome", "Lifecycle weighting lifts acquisition-driving titles from 58% to 107% RPI and changes 10 of 48 verdicts"),
    ],
    "content-value": [
        ("My role", SOLO),
        ("Stack", "Python (pandas) · interactive JavaScript charts"),
        ("Data", "4 Netflix engagement reports (65,583 title-periods), checked against Netflix Top 10 data"),
        ("Outcome", "Peer-group benchmarks: new Korean series reach 3.9× the English median and the top quartile 53% of the time"),
    ],
    "reach-vs-staying-power": [
        ("My role", SOLO),
        ("Stack", "Python (pandas) · interactive JavaScript charts"),
        ("Data", "2,592 completed Netflix global Top 10 runs, 2023–2026"),
        ("Outcome", "30% of titles earn 72% of views; launch reach strongly predicts run length (rank correlation 0.74–0.81)"),
    ],
    "hit-classifier": [
        ("My role", SOLO),
        ("Stack", "Python (scikit-learn: logistic regression, gradient boosting) · in-page scoring tool"),
        ("Data", "1,370 Netflix releases to train; 481 unseen 2026 releases to test"),
        ("Outcome", "AUC 0.83 vs 0.77 rule of thumb; 67% of top-20% picks were real hits (25% base rate)"),
    ],
    "deck-automation": [
        ("My role", "Automated this in my current role; rebuilt here end to end"),
        ("Stack", "Python (pandas, python-pptx) · native, editable PowerPoint charts"),
        ("Data", "Synthetic weekly extracts: 4 markets × 8 weeks, 72 invented titles"),
        ("Outcome", "Validated, ranked and annotated deck generated in one run; the analyst only reviews the commentary"),
    ],
}


def block(items):
    cells = "".join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in items)
    return f'<!-- tldr:start --><dl class="tldr" aria-label="Summary">{cells}</dl><!-- tldr:end -->'


for slug, items in TLDR.items():
    f = ROOT / slug / "index.html"
    html = f.read_text(encoding="utf-8")
    b = block(items).replace("&", "&amp;").replace("&amp;amp;", "&amp;")
    if "<!-- tldr:start -->" in html:
        s, e = html.index("<!-- tldr:start -->"), html.index("<!-- tldr:end -->") + len("<!-- tldr:end -->")
        html = html[:s] + b + html[e:]
    else:
        i = html.index('<header class="hero">')
        j = html.index("</header>", i)
        html = html[:j] + b + "\n" + html[j:]
    f.write_text(html, encoding="utf-8")
    print("ok", slug)
