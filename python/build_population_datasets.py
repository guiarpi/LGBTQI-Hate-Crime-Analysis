"""
build_population_datasets.py
============================
Builds the two population denominators used by the pipeline.

Inputs (committed; refresh with fetch_reference_sources.py)
-----------------------------------------------------------
  data/raw/census_pep_state_population_1991_2024.csv
      Census Population Estimates Program, July 1 estimates:
      1991–1999 ST-99-3 · 2000–2009 2000s intercensal · 2010–2019 vintage 2020
      · 2020–2024 vintage 2024. Every value is a published Census estimate.
  data/raw/williams_lgbt_adults_by_state_2020_2021.csv
      Williams Institute (Dec 2023), % of adults identifying as LGBT,
      BRFSS 2020–2021 pooled.

Outputs
-------
  data/total_population_1991_2024.csv   State, Year, Total_Population
      Track 1 denominator.

  data/lgbt_population_2012_2024.csv    State, Year, LGBT_Pct, LGBT_Pct_Source
      Track 2 denominator input. The Williams 2020–21 state share is applied
      to every year 2012–2024 (held constant).

Why the LGBT share is held constant
-----------------------------------
No published source gives comparable state-level LGBT shares for every year.
The national share roughly doubled between 2012 and 2024, largely because
disclosure became safer rather than because the population changed. Building a
year-varying state series would mean inventing the state-level trend. Holding
the one published cross-section constant keeps Track 2 honest: it re-weights
states by the relative size of their LGBT community, and makes no claim about
change over time. Pre-2012 years stay blank by design, matching the start of
systematic LGBT identification polling.

Usage (from the repository root, no internet needed):
    python3 python/build_population_datasets.py
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW  = ROOT / "data" / "raw"
DATA = ROOT / "data"

# ── Track 1: total population ────────────────────────────────────────────────
pop_rows = []
with open(RAW / "census_pep_state_population_1991_2024.csv") as f:
    for r in csv.DictReader(f):
        pop_rows.append({"State": r["State"], "Year": int(r["Year"]),
                         "Total_Population": int(r["Total_Population"])})
pop_rows.sort(key=lambda d: (d["State"], d["Year"]))

out1 = DATA / "total_population_1991_2024.csv"
with open(out1, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["State", "Year", "Total_Population"])
    w.writeheader()
    w.writerows(pop_rows)
print(f"✓ Saved {len(pop_rows):,} rows → {out1.relative_to(ROOT)}")

# ── Track 2: LGBT adult share ────────────────────────────────────────────────
with open(RAW / "williams_lgbt_adults_by_state_2020_2021.csv") as f:
    share = {r["State"]: float(r["LGBT_Pct_Adults"]) for r in csv.DictReader(f)}

lgbt_rows = [{"State": s, "Year": y, "LGBT_Pct": share[s],
              "LGBT_Pct_Source": "Williams Institute 2023 (BRFSS 2020-21), held constant"}
             for s in sorted(share) for y in range(2012, 2025)]

out2 = DATA / "lgbt_population_2012_2024.csv"
with open(out2, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["State", "Year", "LGBT_Pct", "LGBT_Pct_Source"])
    w.writeheader()
    w.writerows(lgbt_rows)
print(f"✓ Saved {len(lgbt_rows):,} rows → {out2.relative_to(ROOT)}")
