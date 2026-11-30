"""Synthetic portfolio for the Relative Performance Index (RPI) showcase.

Everything here is invented. No company data is used: asset names, costs, users,
minutes and revenue pools are generated from archetypes below, with a fixed seed.

Each asset carries the raw inputs the RPI method needs:
  users_new / users_returning / users_existing   paying users by lifecycle stage
  min_new / min_returning / min_existing         engagement minutes by lifecycle stage
  free_views                                     free-tier / ad-supported views
  direct_rev                                     revenue attributable directly (sponsorship, syndication)
  content_cost, marketing_cost
The page (docs/case-studies/rpi/app.js) does the attribution live, so the weights can be changed.
Output: docs/case-studies/rpi/data.js
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "case-studies" / "rpi" / "data.js"
rng = np.random.default_rng(20261130)

# archetype: count, cost range (US$k), user mix (new, returning, existing), users per $k cost,
# minutes per user, free views per $k, chance of direct revenue
ARCHETYPES = {
    "Tentpole":          dict(n=5,  cost=(900, 1800), mix=(0.30, 0.15, 0.55), upk=95,  mpu=420, fpk=120, direct=0.8),
    "Acquisition magnet": dict(n=8,  cost=(250, 600),  mix=(0.55, 0.12, 0.33), upk=150, mpu=210, fpk=60,  direct=0.25),
    "Win-back":          dict(n=6,  cost=(150, 400),  mix=(0.12, 0.48, 0.40), upk=140, mpu=260, fpk=50,  direct=0.15),
    "Comfort binge":     dict(n=10, cost=(200, 700),  mix=(0.06, 0.08, 0.86), upk=120, mpu=900, fpk=40,  direct=0.1),
    "Free-tier reach":   dict(n=7,  cost=(60, 200),   mix=(0.15, 0.10, 0.75), upk=60,  mpu=150, fpk=900, direct=0.1),
    "Niche":             dict(n=12, cost=(40, 220),   mix=(0.10, 0.10, 0.80), upk=45,  mpu=200, fpk=40,  direct=0.2),
}

CATEGORY = {
    "streaming": {"Tentpole": "Drama", "Acquisition magnet": "Drama", "Win-back": "Reality", "Comfort binge": "Long-running series",
                  "Free-tier reach": "Microdrama", "Niche": "Documentary"},
    "news":      {"Tentpole": "Investigations", "Acquisition magnet": "Breaking news", "Win-back": "Newsletters",
                  "Comfort binge": "Opinion & columns", "Free-tier reach": "Lifestyle", "Niche": "Specialist desks"},
    "saas":      {"Tentpole": "Core platform", "Acquisition magnet": "Onboarding tools", "Win-back": "Re-engagement",
                  "Comfort binge": "Daily workflow", "Free-tier reach": "Free utilities", "Niche": "Power-user add-ons"},
    "elearning": {"Tentpole": "Flagship programmes", "Acquisition magnet": "Career starters", "Win-back": "Refresher courses",
                  "Comfort binge": "Long-form tracks", "Free-tier reach": "Free taster courses", "Niche": "Specialist electives"},
}

NAMES = {
    "streaming": ["Harbour Lights", "The Quiet Ledger", "Monsoon Hearts", "Neon Alley", "Paper Crowns", "Ninth Floor",
                  "Salt & Silk", "Midnight Canteen", "The Long Shift", "Glass Orchard", "River of Strangers",
                  "Second Chances", "Kitchen Wars", "Island Escape", "Love on Repeat", "The Inheritance Game",
                  "Family Table", "Hospital Rounds", "Precinct 12", "Sunday Brunch Club", "Old Town Stories",
                  "Office Hours", "The Neighbours", "Weekend Dads", "Market Street", "Ten-Minute Romance",
                  "Revenge in 60 Seconds", "The Contract Bride", "CEO's Secret", "Midnight Swap", "Hidden Heiress",
                  "Deep Sea Giants", "Mountain Kitchens", "The Last Craftsman", "Rail Journeys", "City of Lanterns",
                  "Spice Routes", "Night Markets", "Saving the Reef", "Forgotten Temples", "Street Artists",
                  "Desert Stars", "Tidal Life", "Factory Floor", "Small Town Doctors", "Bamboo Builders",
                  "Monsoon Farmers", "Coffee Origins"],
    "news":      ["Follow the Money", "Port Authority Files", "The Water Inquiry", "Hidden Payroll", "Supply Chain Secrets",
                  "Live: Election Night", "Markets Today", "Storm Tracker", "Breaking: Transport", "Live: Budget Day",
                  "Court Watch", "Tech Wire", "Morning Briefing", "Weekend Long Read", "Money Weekly", "The Recap",
                  "Climate Notes", "Founders' Letter", "Editor's View", "The Columnist", "Letters Page",
                  "Policy Explained", "Arts Review", "Sports Analysis", "Asia Desk", "Property Watch",
                  "Readers' Questions", "Recipes", "Travel Deals", "Horoscopes", "Gadget Picks", "Puzzles",
                  "Health Tips", "Shipping & Logistics", "Agri-business", "Energy Desk", "Insurance Brief",
                  "Legal Notes", "Maritime", "Aviation", "Semiconductor Watch", "Mining Weekly", "Retail Pulse",
                  "Fintech Brief", "Telco Watch", "Pharma Desk", "Data & Privacy", "Infrastructure"],
    "saas":      ["Workspace", "Reporting Suite", "Billing Engine", "Integrations Hub", "Analytics Core",
                  "Guided Setup", "Template Library", "Import Wizard", "Team Invites", "Quick Start Kit",
                  "Mobile App", "Starter Dashboards", "Win-back Campaigns", "Usage Digest", "Smart Reminders",
                  "Weekly Summary", "Re-onboarding", "Saved Views", "Task Board", "Calendar Sync", "Inbox",
                  "Comments", "Search", "File Storage", "Approvals", "Time Tracking", "Notifications", "Docs Editor",
                  "PDF Converter", "Free Forms", "Link Shortener", "QR Builder", "Image Resizer", "Free Calculator",
                  "Public Pages", "Audit Log", "SSO Connector", "API Sandbox", "Custom Fields", "Data Warehouse Sync",
                  "Advanced Permissions", "Webhooks", "Scripting", "Forecasting", "Sandbox Envs",
                  "Compliance Pack", "Bulk Export", "White-labelling"],
    "elearning": ["Data Analytics Professional", "Product Management Pro", "Full-Stack Bootcamp", "MBA Essentials",
                  "UX Design Programme", "Excel for Analysts", "SQL in 30 Days", "Intro to Python", "Digital Marketing 101",
                  "Project Management Basics", "Public Speaking", "Presentation Skills", "Business Writing",
                  "Leadership Refresher", "Stats Refresher", "Finance for Managers", "Negotiation", "Machine Learning Track",
                  "Cloud Architect Path", "Accounting Track", "Design Systems Path", "Spanish A1-B2", "Mandarin Path",
                  "Cybersecurity Track", "Interview Prep", "Free: Intro to AI", "Free: Spreadsheet Tips",
                  "Free: Career Quiz", "Free: Time Management", "Free: Prompt Writing", "Free: Resume Clinic",
                  "Free: Study Skills", "Supply Chain Analytics", "Actuarial Basics", "GIS Mapping", "Healthcare Data",
                  "ESG Reporting", "Tax Fundamentals", "Bioinformatics", "Quant Finance", "Audio Production",
                  "3D Modelling", "Game Design", "Copyediting", "Legal English", "Lab Safety", "Event Planning",
                  "Wine Studies"],
}


def main() -> None:
    assets = []
    i = 0
    for arch, a in ARCHETYPES.items():
        for _ in range(a["n"]):
            content_cost = float(rng.uniform(*a["cost"]))  # US$k
            marketing_cost = content_cost * float(rng.uniform(0.03, 0.15)) if arch != "Niche" else 0.0
            # performance noise: some assets in each archetype over- or under-deliver
            perf = float(rng.lognormal(0, 0.45))
            users = content_cost * a["upk"] * perf
            mix = np.array(a["mix"]) * rng.uniform(0.8, 1.2, 3)
            mix = mix / mix.sum()
            u = users * mix
            mpu = a["mpu"] * float(rng.uniform(0.7, 1.3))
            # returning users watch a bit more per head, new users a bit less
            m = u * mpu * np.array([0.85, 1.1, 1.0])
            free_views = content_cost * a["fpk"] * float(rng.lognormal(0, 0.5))
            direct = content_cost * float(rng.uniform(0.15, 0.6)) if rng.random() < a["direct"] else 0.0
            assets.append({
                "id": i,
                "archetype": arch,
                "users": [round(x) for x in u],
                "minutes": [round(x) for x in m],
                "free_views": round(free_views),
                "direct_rev": round(direct * 1000),
                "content_cost": round(content_cost * 1000),
                "marketing_cost": round(marketing_cost * 1000),
            })
            i += 1

    total_cost = sum(a["content_cost"] + a["marketing_cost"] for a in assets)
    total_direct = sum(a["direct_rev"] for a in assets)
    # Size the pools so the portfolio as a whole roughly breaks even (RPI ~ 100%).
    sub_pool = round((total_cost - total_direct) * 0.86, -3)
    ad_pool = round((total_cost - total_direct) * 0.14, -3)

    labels = {}
    for ind, names in NAMES.items():
        cats = CATEGORY[ind]
        labels[ind] = {"names": names[: len(assets)], "categories": [cats[a["archetype"]] for a in assets]}

    payload = {
        "note": "Synthetic data generated by src/rpi_synthetic.py. Not company data.",
        "period": "One quarter (illustrative)",
        "sub_pool": sub_pool,
        "ad_pool": ad_pool,
        "assets": assets,
        "labels": labels,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("window.RPI = " + json.dumps(payload) + ";\n", encoding="utf-8")
    print(f"{len(assets)} assets, cost ${total_cost/1e6:.1f}M, direct ${total_direct/1e6:.2f}M, "
          f"subscription pool ${sub_pool/1e6:.1f}M, ad pool ${ad_pool/1e6:.2f}M -> {OUT}")


if __name__ == "__main__":
    main()
