"""
build_gini_dataset.py
=====================
Builds data/gini_index_1991_2024.csv — a state × year Gini panel (51 × 34).

Inputs (committed; refresh with fetch_reference_sources.py)
-----------------------------------------------------------
  data/raw/frank_state_gini_1991_2023.csv   Frank (SHSU) IRS-based state Gini
  data/raw/acs_b19083_state_2010_2024.csv   Census ACS 1-year B19083

Output columns
--------------
  State, Year
  GINI_Index   primary series = Frank Gini (one consistent definition for the
               whole 1991–2024 window). 2024 is not yet published, so the 2023
               value is carried forward and flagged in GINI_Source.
  GINI_Source  "Frank" | "Frank (2023 carried forward)"
  GINI_ACS     Census ACS household-income Gini, 2010–2024 (2020 not released;
               left blank). Used only as a robustness check in 03_statistical_analysis.R.

Why Frank as the primary series
-------------------------------
Splicing two Gini definitions (IRS tax units vs. ACS households) would create a
level break in the panel — the two series differ by ~0.1 in level. Frank covers
every year 1991–2023 with one methodology, so within-state changes over time are
real changes rather than artefacts of switching source.

Usage (from the repository root, no internet needed):
    python3 python/build_gini_dataset.py
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW  = ROOT / "data" / "raw"
OUT  = ROOT / "data" / "gini_index_1991_2024.csv"

YEARS = range(1991, 2025)

frank = {}
with open(RAW / "frank_state_gini_1991_2023.csv") as f:
    for r in csv.DictReader(f):
        frank[(r["State"], int(r["Year"]))] = float(r["Gini_Frank"])

acs = {}
with open(RAW / "acs_b19083_state_2010_2024.csv") as f:
    for r in csv.DictReader(f):
        acs[(r["State"], int(r["Year"]))] = float(r["Gini_ACS"])

states = sorted({s for s, _ in frank})
rows = []
for s in states:
    for y in YEARS:
        if (s, y) in frank:
            g, src = frank[(s, y)], "Frank"
        else:
            g, src = frank[(s, 2023)], "Frank (2023 carried forward)"
        rows.append({"State": s, "Year": y, "GINI_Index": round(g, 4),
                     "GINI_Source": src,
                     "GINI_ACS": acs.get((s, y), "")})

with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["State", "Year", "GINI_Index", "GINI_Source", "GINI_ACS"])
    w.writeheader()
    w.writerows(rows)

print(f"✓ Saved {len(rows):,} rows ({len(states)} states × {len(YEARS)} years) → {OUT.relative_to(ROOT)}")
