# Content & commercial analytics portfolio

**Live site: https://www.hongmingchan.com**

Case studies on public or synthetic data only. No employer or client data.

| # | Case study | Status |
|---|---|---|
| ★ | [Which assets actually earn their keep? (RPI model, synthetic data)](docs/case-studies/rpi/) | Live |
| 1 | [Which content is worth the money?](docs/case-studies/content-value/) | Live |
| 2 | [Reach vs staying power](docs/case-studies/reach-vs-staying-power/) | Live |
| 3 | [Can you spot a hit before it launches?](docs/case-studies/hit-classifier/) | Live |
| 4 | [Automating the weekly Top 20 deck (synthetic data)](docs/case-studies/deck-automation/) | Live |

## Structure

```
src/fetch_data.ps1        downloads Netflix public data into data/raw (not committed)
src/build_dataset.py      tidy title dataset -> data/processed/titles.csv
src/validate_language.py  checks language tags against Netflix Top 10 categories
src/benchmark.py          case study 1: quartile benchmarks -> outputs/, data/tableau/, docs/.../data.js
src/quadrant.py           case study 2: reach vs staying power quadrants (Top 10 weekly data)
src/classifier.py         case study 3: hit classifier (needs scikit-learn; run after benchmark.py)
src/deck_automation.py    case study 4: synthetic weekly data -> validated Top 20 .pptx (needs python-pptx)
src/rpi_synthetic.py      flagship: synthetic portfolio for the RPI demo
src/site_meta.py          link-preview cards, Open Graph tags, sitemap.xml, robots.txt (rerun after title changes)
docs/                     GitHub Pages site (hub + case studies)
```

## Rebuild

```powershell
./src/fetch_data.ps1
python src/build_dataset.py
python src/validate_language.py
python src/benchmark.py
python src/quadrant.py
python src/classifier.py
python src/deck_automation.py
python src/rpi_synthetic.py
python -m http.server 8765 --directory docs   # preview at http://localhost:8765
```

Requires Python 3.10+ with `pandas` and `openpyxl`.

## Publishing

- **GitHub Pages:** push this repo, then Settings → Pages → Deploy from branch → `main` / `/docs`.
- **Tableau Public:** build the dashboard from `data/tableau/new_releases_with_peer_bands.csv`
  (one row per new release with its peer group's P25/P50/P75) and `data/tableau/top10_runs_quadrants.csv`
  (one row per Top 10 run with its quadrant), then link them from the case study pages.

## Design credit

Visual style adapted from the "JCREA" Product Designer Portfolio template by Jayesh Patil
(Figma Community). Its licence allows personal use only and asks for credit, which is in the site footer.
The template's photo areas were removed on purpose: the site uses no personal photos.

## Data sources

- Netflix, "What We Watched" engagement reports, H2 2024 – H1 2026 (about.netflix.com)
- Netflix Top 10 weekly global data (netflix.com/tudum/top10)
