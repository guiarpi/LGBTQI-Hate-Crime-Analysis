"""
build_law_panel.py
==================
Builds data/state_law_panel.csv — time-varying state hate crime law coverage
for sexual orientation (SO) and gender identity (GI), 51 states × 1991–2024.

Sources
-------
  Adoption years : Wikipedia, "Hate crime laws in the United States",
                   §2.1 timeline (permanent link oldid 1380683655).
  Current status : Movement Advancement Project (MAP), Hate Crime Laws map,
                   https://www.mapresearch.org/equality-maps/hate_crime_laws
                   (data as of Dec 2026).

Where the two sources disagree, MAP's classification of the *statute* wins and
the conflict is recorded in Notes with Confidence = MEDIUM. Only enumerated
state statutes count: data-collection-only laws, AG interpretations and the
federal Shepard-Byrd Act (2009) do not change LAW_LEVEL.

Output columns
--------------
  State, Year, HC_LAW_SO, HC_LAW_GI,
  LAW_LEVEL      0 = no SO/GI coverage | 1 = SO only | 2 = SO + GI
  SO_ADOPT_YEAR, GI_ADOPT_YEAR, Confidence, Notes

Usage (from the repository root, no internet needed):
    python3 python/build_law_panel.py
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT  = ROOT / "data" / "state_law_panel.csv"
YEARS = range(1991, 2025)

# State: (SO year, GI year, repeal year or None, confidence, note)
# None = never covered within the source data.
LAWS = {
    "Alabama":              (None, None, None, "HIGH", "No SO/GI coverage"),
    "Alaska":               (None, None, None, "HIGH", "No SO/GI coverage"),
    "Arizona":              (2003, None, None, "HIGH", "SO only"),
    "Arkansas":             (None, None, None, "HIGH", "No bias-crime statute"),
    "California":           (1984, 1998, None, "HIGH", ""),
    "Colorado":             (2005, 2005, None, "HIGH", ""),
    "Connecticut":          (1987, 2004, None, "HIGH", ""),
    "Delaware":             (1997, 2013, None, "HIGH", ""),
    "District of Columbia": (1990, 1990, None, "HIGH", ""),
    "Florida":              (1991, None, None, "HIGH", "SO only"),
    "Georgia":              (2020, 2020, None, "MEDIUM",
                             "2000 statute (struck down 2004) did not reliably enumerate SO/GI "
                             "(Wikipedia entry is 'citation needed'); coded from 2020 law"),
    "Hawaii":               (2003, 2003, None, "HIGH", ""),
    "Idaho":                (None, None, None, "HIGH", "No SO/GI coverage"),
    "Illinois":             (1991, 2016, None, "HIGH", ""),
    "Indiana":              (None, None, None, "MEDIUM",
                             "MAP: no hate crime law (2019 statute not enumerated; data collection covers SO)"),
    "Iowa":                 (1992, None, None, "HIGH", "SO only"),
    "Kansas":               (2002, None, None, "HIGH", "SO only"),
    "Kentucky":             (2000, None, None, "HIGH", "SO only"),
    "Louisiana":            (1997, None, None, "HIGH", "SO only"),
    "Maine":                (1993, 2019, None, "HIGH", ""),
    "Maryland":             (2005, 2005, None, "HIGH", ""),
    "Massachusetts":        (1996, 2012, None, "HIGH", ""),
    "Michigan":             (None, None, None, "MEDIUM",
                             "SO+GI law enacted after the study window (MAP: 2025; Wikipedia: 2024)"),
    "Minnesota":            (1989, 1993, None, "HIGH", ""),
    "Mississippi":          (None, None, None, "HIGH", "No SO/GI coverage"),
    "Missouri":             (1999, 1999, None, "HIGH", ""),
    "Montana":              (None, None, None, "HIGH", "No SO/GI coverage"),
    "Nebraska":             (1997, None, None, "HIGH", "SO only"),
    "Nevada":               (1989, 2013, None, "HIGH", ""),
    "New Hampshire":        (1991, 2019, None, "HIGH", ""),
    "New Jersey":           (1990, 2008, None, "HIGH", ""),
    "New Mexico":           (2003, 2003, None, "HIGH", ""),
    "New York":             (2000, 2019, None, "HIGH", "GI added by GENDA (2019)"),
    "North Carolina":       (None, None, None, "HIGH", "No SO/GI coverage"),
    "North Dakota":         (None, None, None, "HIGH", "No SO/GI coverage"),
    "Ohio":                 (None, None, None, "HIGH", "No SO/GI coverage"),
    "Oklahoma":             (None, None, None, "HIGH", "No SO/GI coverage"),
    "Oregon":               (1989, 2008, None, "HIGH", ""),
    "Pennsylvania":         (2002, 2002, 2008, "HIGH",
                             "2002 amendment struck down by PA Supreme Court in 2008"),
    "Rhode Island":         (1998, None, None, "MEDIUM",
                             "MAP: statute covers SO only (data collection covers GI); Wikipedia lists GI 2012"),
    "South Carolina":       (None, None, None, "HIGH", "No bias-crime statute"),
    "South Dakota":         (None, None, None, "HIGH", "No SO/GI coverage"),
    "Tennessee":            (2000, None, None, "MEDIUM",
                             "MAP: statute names SO only (AG interprets 'gender' to cover GI); Wikipedia lists GI 2019"),
    "Texas":                (1993, None, None, "HIGH", "SO only ('sexual preference')"),
    "Utah":                 (2019, 2019, None, "HIGH", ""),
    "Vermont":              (1990, 1999, None, "HIGH", ""),
    "Virginia":             (2020, 2020, None, "HIGH", ""),
    "Washington":           (1993, 2009, None, "MEDIUM",
                             "GI year from MAP (2009); Wikipedia lists 2019"),
    "West Virginia":        (None, None, None, "HIGH", "No SO/GI coverage"),
    "Wisconsin":            (1988, None, None, "HIGH", "SO only"),
    "Wyoming":              (None, None, None, "HIGH", "No bias-crime statute"),
}
assert len(LAWS) == 51


def covered(adopt, repeal, year):
    return int(adopt is not None and year >= adopt and (repeal is None or year < repeal))


rows = []
for state, (so, gi, repeal, conf, note) in sorted(LAWS.items()):
    for y in YEARS:
        has_so, has_gi = covered(so, repeal, y), covered(gi, repeal, y)
        rows.append({
            "State": state, "Year": y,
            "HC_LAW_SO": has_so, "HC_LAW_GI": has_gi,
            "LAW_LEVEL": 2 if (has_so and has_gi) else 1 if has_so else 0,
            "SO_ADOPT_YEAR": so or "", "GI_ADOPT_YEAR": gi or "",
            "Confidence": conf, "Notes": note,
        })

with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

lvl24 = [r["LAW_LEVEL"] for r in rows if r["Year"] == 2024]
print(f"✓ Saved {len(rows):,} rows → {OUT.relative_to(ROOT)}")
print(f"  2024: SO+GI={lvl24.count(2)}  SO only={lvl24.count(1)}  none={lvl24.count(0)}")
