# LGBTQI+ Hate Crime Analysis in the United States (1991–2024)

**A data science portfolio project by Guilherme Arpi**

---

## Overview

This project analyses LGBTQI+-motivated hate crime incidents reported to the FBI between 1991 and 2024 (45,318 incidents). The core questions:

1. How have *recorded* anti-LGBTQI+ hate crimes changed over time, and for which groups?
2. Do state hate crime laws, income inequality or population size explain differences in recorded rates between states?
3. Can state-level context predict whether an individual incident is violent?

It covers the full lifecycle in R: reproducible data acquisition from official sources, a cleaning and feature-engineering pipeline, EDA, statistical testing with robustness checks, and machine learning with tidymodels, plus a Tableau dashboard (work in progress).

---

## Key Findings

**1. Recorded incidents rose significantly over the 34 years** (Mann-Kendall Z = 4.79, p < 0.001; Sen's slope = +27 incidents/year). They were broadly flat at roughly 1,050–1,500 a year from 1997 to 2019, then rose to 2,779 in 2023 and 2,548 in 2024. Reporting coverage changed over the same period, so this is a trend in *recorded* crime; see [Data Limitations](#data-limitations--read-this-before-the-numbers).

**2. Anti-transgender incidents grew fastest among the large categories: 23 in 2013 → 362 in 2024** (CAGR 28.5%). The FBI only began recording gender-identity bias in 2013, so growth is measured from 2013. Anti-Gay (Male) incidents remain the largest category every year (294 → 1,080 since 1991). Anti-Bisexual incidents rose from 1 to 40, a base too small for the percentage to mean anything.

**3. States whose hate crime laws cover LGBTQI+ people record higher rates, but the gap is between states, not within them.** Covered state-years record about twice the rate of uncovered ones (Track 1: 0.74 vs. 0.35 per 100k; Cohen's d = 0.44). The association survives state-clustered standard errors (p = 0.02). It disappears in a two-way fixed-effects model (p = 0.43): a state's rate doesn't shift measurably when it adopts a law. The most plausible reading is a **reporting / selection effect**: states with stronger LGBTQI+ legal infrastructure also identify and record more bias crime. This is not evidence that the laws increase or decrease crime.

**4. Income inequality is *not* a robust predictor.** Gini is significant in naive pooled OLS but not with state-clustered SEs (p = 0.36), not within states (fixed effects p = 0.08), and not with the Census ACS Gini in place of the IRS-based series (p = 0.12). The naive significance comes from treating ~1,500 state-years from 51 states as independent observations.

**5. Incidents peak in Summer** (4.2 incidents/day vs. 2.9 in Winter; goodness-of-fit χ² = 699, p < 0.001). The *mix* of violent vs. non-violent incidents barely changes by season (Cramér's V = 0.013).

**6. Predicting whether an incident is violent: a modest but real lift.** The random forest reaches 64.1% accuracy (ROC AUC 0.685) against a 50.8% majority-class baseline; the tuned decision tree reaches 63.3% (AUC 0.682). The most important features are state-level (population, Gini), ahead of bias category. That pattern more likely reflects differences in *what each state's agencies record* than causal drivers of violence. Whether an incident turns violent depends mostly on situational factors (setting, offender, weapon) the model can't see; see *Future enhancements*.

**7. Washington, D.C. is an extreme outlier in every per-capita view.** K-Means isolates it in its own 21-observation cluster (mean 7.6 incidents per 100k vs. ≤ 0.55 for the other three clusters). It's a city with a small resident denominator, a large commuter and visitor population, and dense reporting.

### At a glance

![Annual recorded LGBTQI+ hate crime incidents, 1991–2024](charts/01_annual_trend.png)

| Law coverage vs. recorded rate | Model performance |
|---|---|
| ![Median rate by state law coverage](charts/13_law_comparison_bar.png) | ![Decision tree vs. random forest on the test set](charts/16_model_comparison.png) |

All 17 charts are in [`charts/`](charts/). The full analysis, with code and commentary, is in four rendered notebooks:

| Notebook | Covers |
|---|---|
| [01 · Data pipeline](https://guiarpi.github.io/LGBTQI-Hate-Crime-Analysis/notebooks/01_data_pipeline.html) | Cleaning, bias categories, violence flag, state × year panel |
| [02 · Exploratory analysis](https://guiarpi.github.io/LGBTQI-Hate-Crime-Analysis/notebooks/02_eda.html) | Trends, subgroups, states, seasonality (charts 01–10) |
| [03 · Statistical analysis](https://guiarpi.github.io/LGBTQI-Hate-Crime-Analysis/notebooks/03_statistical_analysis.html) | Trend tests, law and inequality models, robustness checks |
| [04 · Machine learning](https://guiarpi.github.io/LGBTQI-Hate-Crime-Analysis/notebooks/04_ml_models.html) | K-Means, decision tree, random forest |

---

## Validation & Corrections (December 2026)

A full audit of this project found and fixed the following issues. They're listed because the earlier version's headline numbers differed, and because checking your own pipeline is part of the work.

| Issue | Impact | Fix |
|---|---|---|
| The FBI label *"Anti-Lesbian, Gay, Bisexual, or Transgender (Mixed Group)"* matched the `transgender` rule first | ~9,800 mixed-group incidents were counted as anti-transgender, including 68 "anti-transgender" incidents in 1991, before the category existed | Mixed-group label is removed before single-group matching; Anti-Transgender now starts in 2013 |
| ML outcome factor had `Non-violent` as the first level | yardstick scored the wrong class: reported ROC AUC was 1 − AUC (0.32 instead of ~0.68), and CV tuned F1 for the non-violent class | `Violent` is now the first level |
| Reference covariates were not traceable to their stated sources (Gini, population, LGBT share) | e.g. Alabama 1991 Gini 0.470 vs. 0.558 published; 2021–24 population extrapolated; LGBT shares off by up to 3 points | All rebuilt from official files ([`00_fetch_reference_sources.R`](R/00_fetch_reference_sources.R)); extracts committed in `data/raw/` |
| Hate crime law panel misclassified 28 states in at least one year (17 still wrong in 2024) | e.g. Utah (2019) and Colorado/Oregon/Vermont gender-identity coverage missing; Alaska, North Carolina and Pennsylvania (post-2008) coded as covered | Rebuilt from MAP + the Wikipedia timeline, with source conflicts documented per state |
| "Within-state" interpretation of the law effect was asserted but untested | Overclaim | Added state-clustered SEs and two-way fixed effects |
| Seasonality claim cited a test of violent *share* by season | Test didn't answer the question asked | Added a goodness-of-fit test on seasonal counts |
| Two different "violent" definitions across scripts | Inconsistent outcomes | One definition in the pipeline, used everywhere |

---

## Data Limitations — Read This Before the Numbers

**This analysis measures *recorded* hate crime, not *actual* hate crime.**

1. **Reporting propensity changed enormously between 1991 and 2024.** Police training, victims' willingness to report, advocacy support and the FBI's transition to NIBRS (the only accepted format from 2021) all changed what gets recorded. A rising line mixes rising incidence with rising visibility, and this data can't separate the two.
2. **Gender-identity bias codes start in 2013.** Earlier anti-transgender incidents were recorded under other codes or not at all.
3. **Small bases make percentages meaningless.** Anti-Bisexual: 1 incident in 1991, 40 in 2024. Always quote counts.
4. **UCR participation is voluntary and uneven.** State comparisons are partly comparisons of reporting infrastructure. That's the mechanism behind Finding 3.
5. **The LGBT denominator is a single cross-section.** Track 2 applies the Williams Institute's 2020–21 state shares to every year from 2012. It re-weights states by the relative size of their LGBT community but says nothing about change over time.
6. **Two-way fixed effects have limited power for rare changes.** 32 states change law status within the window, some only once and late. A null within-state effect means "no detectable shift", not proof of no effect.

| More defensible | Treat with caution |
|---|---|
| Within-year comparisons between states | Absolute growth percentages over 1991–2024 |
| Post-2013 subgroup composition | Any claim that victimisation *itself* rose by X% |
| Seasonality (reporting conditions stable within a year) | Causal readings of law coverage or inequality |

---

## Project Structure

```
LGBTQI-Hate-Crime-Analysis/
│
├── R/                               ← Everything runs in R. The .R scripts are the single source of truth;
│   ├── 00_fetch_reference_sources.R     Downloads official sources → data/raw/ (optional, needs internet)
│   ├── 00_build_reference_data.R        data/raw/ → Gini, population and law panels (offline)
│   ├── 01_data_pipeline.R/.Rmd          each .Rmd pulls its code from the matching .R via
│   ├── 02_eda.R/.Rmd                    knitr::read_chunk() and adds the narrative.
│   ├── 03_statistical_analysis.R/.Rmd
│   └── 04_ml_models.R/.Rmd
│
├── notebooks/                       ← Rendered HTML notebooks (open these to read the analysis)
├── charts/                          ← 17 charts (PNG, 150 dpi)
├── reports/                         ← statistical_findings.txt, ml_results.txt
├── tableau/                         ← Dashboard workbook (.twb)
├── data/
│   ├── raw/                             Official source extracts (committed, ~150 KB)
│   ├── hate_crime.csv                   FBI UCR master file (download separately, gitignored)
│   ├── gini_index_1991_2024.csv         ┐
│   ├── total_population_1991_2024.csv   │ built by 00_build_reference_data.R
│   ├── lgbt_population_2012_2024.csv    │
│   ├── state_law_panel.csv              ┘
│   ├── state_year_aggregate.csv         Pipeline output, Tableau source (committed)
│   └── lgbtq_hate_crimes_*.csv          Pipeline outputs (gitignored)
├── docs/                            ← Source citations
└── archive/                         ← Artefacts from the original 2024 college submission
```

---

## Data Sources

| Source | Used for | Years |
|--------|----------|-------|
| [FBI Crime Data Explorer — Hate Crime Statistics](https://cde.ucr.cjis.gov/LATEST/webapp/#/pages/downloads) | Incidents | 1991–2024 |
| [Frank, M. W. — U.S. State-Level Income Inequality Data](https://profiles.shsu.edu/eco_mwf/inequality.html) (IRS-based Gini) | Gini, primary series | 1991–2023 (2023 carried forward to 2024) |
| [US Census Bureau — ACS 1-year, Table B19083](https://data.census.gov/table?q=B19083) | Gini, robustness check | 2010–2024 (no 2020 release) |
| [US Census Bureau — Population Estimates Program](https://www.census.gov/programs-surveys/popest.html) | Total population (Track 1) | 1991–2024 |
| [Williams Institute — Adult LGBT Population in the US (Dec 2023)](https://williamsinstitute.law.ucla.edu/publications/adult-lgbt-pop-us/) | LGBT adult share by state (Track 2) | BRFSS 2020–21 |
| [Movement Advancement Project — Hate Crime Laws](https://www.mapresearch.org/equality-maps/hate_crime_laws) + [Wikipedia timeline](https://en.wikipedia.org/wiki/Hate_crime_laws_in_the_United_States) | State hate crime law coverage (SO / GI) and adoption years | 1991–2024 |

Why the Frank series is the primary Gini: it uses one methodology for every year. Splicing it with the ACS (a different income concept, about 0.1 lower in level) would build a structural break into the panel.

---

## How to Run

### 1. Get the FBI source file

The FBI master file (~68 MB, 265k rows) is not tracked. Download *Hate Crime Statistics* from the [FBI Crime Data Explorer](https://cde.ucr.cjis.gov/LATEST/webapp/#/pages/downloads) and save it as `data/hate_crime.csv`.

### 2. Requirements

```r
install.packages(c("tidyverse", "tidymodels", "scales", "patchwork", "RColorBrewer",
                   "broom", "rpart", "rpart.plot", "randomForest", "cluster",
                   "factoextra", "rmarkdown", "knitr"))

# Only for R/00_fetch_reference_sources.R (refreshing data/raw/)
install.packages(c("readxl", "jsonlite", "pdftools"))
```

### 3. Execution order (from the repository root)

```bash
# Optional — only to refresh data/raw/ from the official sources (needs internet)
Rscript R/00_fetch_reference_sources.R

# Build reference datasets (offline)
Rscript R/00_build_reference_data.R

# Analysis
Rscript R/01_data_pipeline.R          # ~5 s
Rscript R/02_eda.R                    # ~5 s
Rscript R/03_statistical_analysis.R   # ~5 s
Rscript R/04_ml_models.R              # ~5–10 min (cross-validated tuning)

# Notebooks (each re-runs its script)
for f in R/0*.Rmd; do Rscript -e "rmarkdown::render('$f', output_dir = 'notebooks')"; done
```

Each script finds the project root itself, so it also runs from the `R/` folder or from RStudio.

---

## Tableau Dashboard

`tableau/lgbtq_hate_crime_dashboard.twb` (Tableau Desktop / Public) is built on `data/state_year_aggregate.csv` and `data/lgbtq_hate_crimes_full.csv`. One dashboard holds ten worksheets:

| Worksheet | What it shows |
|---|---|
| Tiles A–D | Total incidents, % violent, states with law coverage, largest subgroup |
| National Trend | Incident counts (bars) + rate per 100k (line), 1991–2024 |
| Subgroup Area | Stacked composition by bias category |
| State Map | Bubble map sized by volume, coloured by rate, driven by the year parameter |
| Policy Box Plots | Rate distribution across the three law-coverage tiers |
| Gini Scatter | Inequality × rate by policy tier |
| Seasonality Heatmap | Month × violent / non-violent |

**Status: work in progress.** All ten worksheets and the dashboard layout are built. A `Rate Track` control switches between the two denominators, and selecting marks highlights related data across sheets. Still to do: a year control on the dashboard (the map and KPI tiles currently show a fixed `Selected Year`), click-a-state filtering of the trend chart, and publishing to Tableau Public.

> The workbook stores the data folder as an absolute path from the machine it was built on. On another machine Tableau will ask you to locate the two CSVs: point it at this repo's `data/` folder. `lgbtq_hate_crimes_full.csv` is gitignored, so run `R/01_data_pipeline.R` first.

---

## Methodology Notes

- **LGBTQI+ filter:** `BIAS_DESC` contains gay, lesbian, bisexual, transgender, gender non-conforming, sexual orientation or gender identity. Multi-bias incidents are kept when any motivation matches.
- **Bias category:** the FBI mixed-group label is matched last. In multi-bias incidents, the first specific LGBTQI+ group wins (GNC → transgender → bisexual → lesbian → gay).
- **Violent incident:** at least one offense involving physical violence or force against a person: homicide, assault, robbery, rape and other sexual offenses, kidnapping, trafficking. Arson (an FBI property crime) and intimidation are excluded. 48% of incidents qualify.
- **Two-track normalisation:** Track 1 = per 100k residents (all years); Track 2 = per 100k LGBT adults (2012–2024; constant state shares, see Limitations).
- **Law coverage:** 0 = no SO/GI coverage, 1 = sexual orientation only, 2 = SO + gender identity, using the statute in force that year. Data-collection-only laws, AG interpretations and the federal Shepard–Byrd Act (2009) don't count. Pennsylvania's 2002 coverage ends in 2008, when it was struck down.
- **Inference:** pooled OLS is reported for transparency, but conclusions rest on state-clustered SEs and two-way (state + year) fixed effects.

---

## Future Enhancements

Parked deliberately. Each is scoped so it could be picked up on its own.

**Analysis**
- **Model counts directly.** Use a Poisson / negative-binomial panel model with a population offset in place of OLS on rates; rates for small states are noisy and heteroskedastic.
- **Event-study design for law adoption.** Estimate leads and lags around adoption with a staggered-adoption estimator (e.g. Callaway–Sant'Anna) to test properly whether recording rises *after* a law, rather than relying on one fixed-effects coefficient.
- **Control for reporting coverage.** Add each state's share of population covered by agencies submitting to the UCR (available from the FBI participation tables), the main confounder of every between-state comparison.
- **Year-varying LGBT denominator.** Combine Gallup's published annual national series with the Williams state cross-section, with sensitivity analysis.
- **Autocorrelation-robust trend test.** Annual counts are serially correlated; a modified Mann-Kendall (Hamed–Rao) or block bootstrap would give a more conservative p-value.
- **Bias-category robustness.** Re-run subgroup trends with each multi-bias incident counted once per group rather than assigned to a single group.

**Machine learning**
- **Incident-level features:** location type, offender count/race, victim type, multiple-offense flag, already in the FBI file and much closer to what determines violence.
- **Time-based split** (train ≤ 2020, test 2021–2024) and calibration plots.
- **Gradient boosting** (xgboost / lightgbm via tidymodels) with SHAP explanations in place of permutation importance.

**Engineering**
- **Pin R package versions** with `renv`, and add a `Makefile` (or `targets` pipeline) so one command rebuilds everything.
- **CI on GitHub Actions** using a small synthetic `hate_crime.csv` fixture, with data-validation tests: row counts, no anti-transgender incidents before 2013, rates non-negative, 51 states × 34 years in every reference panel.
- **2026 SRS Master File:** test the fixed-width parser against a real file and append parsed rows *before* aggregation rather than after.
- **Tableau Public:** publish the workbook and link it here; switch the data connection to relative paths.

---

## Original College Project

This is a complete rebuild of a project first completed at the National College of Ireland. The original used a 2010–2019 subset (~11k rows) with K-Means, linear regression, a decision tree and a random forest. This version:

- extends the window to 1991–2024 (45k incidents);
- replaces static covariates with sourced, year-specific state panels (Gini, population, law coverage);
- fixes a bug in the original regression (the Gini column was overwritten with integer-encoded offense names);
- predicts a meaningful target (violence) rather than offense type;
- adds formal inference with robustness checks (clustered SEs, two-way fixed effects);
- uses tidymodels with cross-validated tuning;
- adds reproducible notebooks and a Tableau dashboard (in progress).

---

## License

Code is released under the [MIT License](LICENSE). The data belongs to its publishers (FBI, US Census Bureau, M. W. Frank, Williams Institute, Movement Advancement Project) and remains under their terms.
