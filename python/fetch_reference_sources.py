"""
fetch_reference_sources.py
==========================
Downloads the official source files behind every reference dataset and writes
small, tidy extracts to data/raw/. Those extracts are committed to the repo,
so the build_*.py scripts run offline; re-run this script only to refresh them.

Sources (all public, no API key required)
-----------------------------------------
  Gini index
    Frank, M. W. "U.S. State-Level Income Inequality Data" (IRS tax-return
    based; Cowell-Mehta compromise Gini). https://profiles.shsu.edu/eco_mwf/inequality.html
      -> data/raw/frank_state_gini_1991_2023.csv
    US Census Bureau, ACS 1-year Table B19083 (household income Gini), via
    the data.census.gov table API. 2020 1-year estimates were never released.
      -> data/raw/acs_b19083_state_2010_2024.csv

  Total population (Census Population Estimates Program, July 1 estimates)
    1990s : ST-99-3  (postcensal, vintage 1999)
    2000s : ST-EST00INT-ALLDATA (2000-2010 intercensal)
    2010s : NST-EST2020-ALLDATA (vintage 2020)
    2020s : NST-EST2024-ALLDATA (vintage 2024)
      -> data/raw/census_pep_state_population_1991_2024.csv

  LGBT adult share by state
    Williams Institute (UCLA), "Adult LGBT Population in the United States",
    Dec 2023, Appendix table (BRFSS 2020-2021, adults 18+).
      -> data/raw/williams_lgbt_adults_by_state_2020_2021.csv

Requirements: openpyxl (Frank workbook) and pypdf (Williams PDF):
    pip install openpyxl pypdf

Usage (from the repository root):
    python3 python/fetch_reference_sources.py
"""

import csv
import io
import json
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

ROOT    = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia",
    "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota",
    "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire",
    "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota",
    "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
    "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont",
    "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming",
]

UA = {"User-Agent": "Mozilla/5.0 (reference-data fetch)"}


def get(url: str) -> bytes:
    """Download a URL. Falls back to the system curl if Python's bundled
    OpenSSL rejects the certificate chain (common with python.org builds on
    macOS that have not run 'Install Certificates.command')."""
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(e):
            raise
        return subprocess.run(["curl", "-sSfL", "--max-time", "300", url],
                              check=True, capture_output=True).stdout


def write_csv(path: Path, fieldnames, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    print(f"  wrote {len(rows):,} rows -> {path.relative_to(ROOT)}")


# ── 1. Frank state Gini ───────────────────────────────────────────────────────
def fetch_frank():
    import openpyxl
    print("Frank state Gini…")
    url = "https://profiles.shsu.edu/eco_mwf/Frank_StateGini_2023.xlsx"
    wb  = openpyxl.load_workbook(io.BytesIO(get(url)), read_only=True)
    ws  = wb["Measures"]
    rows_iter = ws.iter_rows(values_only=True)
    header = list(next(rows_iter))
    i_year, i_state, i_gini = header.index("Year"), header.index("State"), header.index("Gini")
    rows = []
    for r in rows_iter:
        if r[i_state] in STATES and r[i_year] is not None and int(r[i_year]) >= 1991:
            rows.append({"State": r[i_state], "Year": int(r[i_year]),
                         "Gini_Frank": round(float(r[i_gini]), 4)})
    rows.sort(key=lambda d: (d["State"], d["Year"]))
    write_csv(RAW_DIR / "frank_state_gini_1991_2023.csv",
              ["State", "Year", "Gini_Frank"], rows)


# ── 2. ACS B19083 ─────────────────────────────────────────────────────────────
def fetch_acs():
    print("ACS B19083 (data.census.gov)…")
    rows = []
    for year in [y for y in range(2010, 2025) if y != 2020]:
        url = ("https://data.census.gov/api/access/data/table?"
               f"id=ACSDT1Y{year}.B19083&g=010XX00US$0400000")
        data = json.loads(get(url))["response"]["data"]
        hdr  = data[0]
        i_nm, i_e, i_m = hdr.index("NAME"), hdr.index("B19083_001E"), hdr.index("B19083_001M")
        for r in data[1:]:
            if r[i_nm] in STATES:
                rows.append({"State": r[i_nm], "Year": year,
                             "Gini_ACS": float(r[i_e]), "MOE": float(r[i_m])})
    rows.sort(key=lambda d: (d["State"], d["Year"]))
    write_csv(RAW_DIR / "acs_b19083_state_2010_2024.csv",
              ["State", "Year", "Gini_ACS", "MOE"], rows)


# ── 3. Census PEP population ──────────────────────────────────────────────────
def fetch_population():
    print("Census PEP population…")
    base = "https://www2.census.gov/programs-surveys/popest"
    out  = {}

    # 1990s — fixed-width text table ST-99-3 (two blocks of year columns)
    txt = get(f"{base}/tables/1990-2000/state/totals/st-99-03.txt").decode("latin-1")
    years_block = None
    for line in txt.splitlines():
        hdr = re.findall(r"7/1/(\d\d)", line)
        if hdr:
            years_block = [1900 + int(y) for y in hdr]
            continue
        m = re.match(r"^\s*\d\s+(.+?)\s{2,}([\d\s]+)$", line)
        if m and years_block and m.group(1).strip() in STATES:
            vals = [int(v) for v in m.group(2).split()]
            for y, v in zip(years_block, vals):
                if 1991 <= y <= 1999:
                    out[(m.group(1).strip(), y)] = (v, "ST-99-3 (vintage 1999)")

    def from_csv(url, years, label, filt=None):
        text = get(url).decode("latin-1")
        for r in csv.DictReader(io.StringIO(text)):
            if r["NAME"] in STATES and (filt is None or filt(r)):
                for y in years:
                    out[(r["NAME"], y)] = (int(r[f"POPESTIMATE{y}"]), label)

    from_csv(f"{base}/datasets/2000-2010/intercensal/state/st-est00int-alldata.csv",
             range(2000, 2010), "ST-EST00INT (2000-2010 intercensal)",
             filt=lambda r: r["SEX"] == "0" and r["ORIGIN"] == "0"
                            and r["RACE"] == "0" and r["AGEGRP"] == "0")
    from_csv(f"{base}/datasets/2010-2020/state/totals/nst-est2020-alldata.csv",
             range(2010, 2020), "NST-EST2020 (vintage 2020)",
             filt=lambda r: r["SUMLEV"] == "040")
    from_csv(f"{base}/datasets/2020-2024/state/totals/NST-EST2024-ALLDATA.csv",
             range(2020, 2025), "NST-EST2024 (vintage 2024)",
             filt=lambda r: r["SUMLEV"] == "040")

    rows = [{"State": s, "Year": y, "Total_Population": p, "Source": src}
            for (s, y), (p, src) in sorted(out.items())]
    missing = [(s, y) for s in STATES for y in range(1991, 2025) if (s, y) not in out]
    if missing:
        raise SystemExit(f"Population missing for {len(missing)} state-years, e.g. {missing[:5]}")
    write_csv(RAW_DIR / "census_pep_state_population_1991_2024.csv",
              ["State", "Year", "Total_Population", "Source"], rows)


# ── 4. Williams Institute LGBT share ──────────────────────────────────────────
def fetch_williams():
    from pypdf import PdfReader
    print("Williams Institute LGBT adult share (BRFSS 2020-2021)…")
    url = "https://williamsinstitute.law.ucla.edu/wp-content/uploads/LGBT-Adult-US-Pop-Dec-2023.pdf"
    reader = PdfReader(io.BytesIO(get(url)))
    pct = {}
    # Appendix rows: "<State>[*] <18-24 % #> <25-34 % #> ... <ALL 18+ % #>"
    pat = re.compile(r"^([A-Za-z .]+?)\*? ((?:[\d.]+% [\d,]+ ?){6})\s*$")
    for page in reader.pages:
        for line in (page.extract_text() or "").splitlines():
            m = pat.match(line.strip())
            if m and m.group(1).strip() in STATES:
                pct[m.group(1).strip()] = float(re.findall(r"([\d.]+)%", m.group(2))[5])
    missing = sorted(set(STATES) - set(pct))
    if missing:
        raise SystemExit(f"Williams table parse failed for: {missing}")
    rows = [{"State": s, "LGBT_Pct_Adults": pct[s]} for s in STATES]
    write_csv(RAW_DIR / "williams_lgbt_adults_by_state_2020_2021.csv",
              ["State", "LGBT_Pct_Adults"], rows)


if __name__ == "__main__":
    fetch_frank()
    fetch_acs()
    fetch_population()
    fetch_williams()
    print("\nDone. Now run the build_*.py scripts.")
