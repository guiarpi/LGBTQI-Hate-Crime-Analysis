# =============================================================================
# LGBTQI+ Hate Crime Analysis — Build Reference Datasets (offline)
# =============================================================================
# Turns the official source extracts in data/raw/ (refreshed by
# 00_fetch_reference_sources.R) into the four state × year reference panels
# that 01_data_pipeline.R joins onto the FBI incidents.
#
# Outputs (written to data/)
#   gini_index_1991_2024.csv          State, Year, GINI_Index, GINI_Source, GINI_ACS
#   total_population_1991_2024.csv    State, Year, Total_Population      (Track 1 denominator)
#   lgbt_population_2012_2024.csv     State, Year, LGBT_Pct, LGBT_Pct_Source (Track 2 input)
#   state_law_panel.csv               State, Year, HC_LAW_SO, HC_LAW_GI, LAW_LEVEL,
#                                     SO_ADOPT_YEAR, GI_ADOPT_YEAR, Confidence, Notes
#
# Usage (from the repository root, no internet needed):
#   Rscript R/00_build_reference_data.R
# =============================================================================

suppressPackageStartupMessages(library(tidyverse))

BASE_DIR <- if (basename(getwd()) == "R") dirname(getwd()) else getwd()  # works from repo root or from R/
DATA     <- file.path(BASE_DIR, "data")
RAW      <- file.path(DATA, "raw")
YEARS <- 1991:2024

saved <- function(df, path) {
  write_csv(df, path, na = "")
  cat(sprintf("✓ Saved %s rows → data/%s\n", format(nrow(df), big.mark = ","), basename(path)))
  invisible(df)
}


# ── 1. Gini panel ─────────────────────────────────────────────────────────────
# Primary series = Frank (SHSU) IRS-based Gini: one methodology for every year
# 1991–2023. Splicing it with the ACS household Gini (a different income
# concept, ~0.1 lower in level) would build a structural break into the panel.
# 2024 is not yet published, so the 2023 value is carried forward and flagged.
# GINI_ACS (Census ACS B19083, 2010–2024, no 2020 release) is kept alongside
# as the robustness check used in 03_statistical_analysis.R.

# Values pass through as text, exactly as published (readr would otherwise
# print binary noise such as 0.61240000000000006).
frank <- read_csv(file.path(RAW, "frank_state_gini_1991_2023.csv"),
                  col_types = cols(Year = "i", .default = "c"))
acs   <- read_csv(file.path(RAW, "acs_b19083_state_2010_2024.csv"),
                  col_types = cols(Year = "i", .default = "c"))

gini <- expand_grid(State = sort(unique(frank$State)), Year = YEARS) |>
  left_join(frank, by = c("State", "Year")) |>
  group_by(State) |>
  mutate(GINI_Source = if_else(is.na(Gini_Frank), "Frank (2023 carried forward)", "Frank"),
         GINI_Index  = coalesce(Gini_Frank, Gini_Frank[Year == 2023])) |>
  ungroup() |>
  left_join(select(acs, State, Year, GINI_ACS = Gini_ACS), by = c("State", "Year")) |>
  select(State, Year, GINI_Index, GINI_Source, GINI_ACS)

stopifnot(nrow(gini) == 51 * length(YEARS), !anyNA(gini$GINI_Index))
saved(gini, file.path(DATA, "gini_index_1991_2024.csv"))


# ── 2. Population denominators ────────────────────────────────────────────────
# Track 1: Census PEP July 1 estimates, every value a published Census figure
# (1991–99 ST-99-3 · 2000–09 intercensal · 2010–19 vintage 2020 · 2020–24 vintage 2024).

pop <- read_csv(file.path(RAW, "census_pep_state_population_1991_2024.csv"),
                col_types = cols(Year = "i", Total_Population = "i")) |>
  select(State, Year, Total_Population) |>
  arrange(State, Year)

stopifnot(nrow(pop) == 51 * length(YEARS))
saved(pop, file.path(DATA, "total_population_1991_2024.csv"))

# Track 2: Williams Institute (Dec 2023) share of adults identifying as LGBT,
# BRFSS 2020–21 pooled, applied to every year 2012–2024 (held constant).
# No published source gives comparable state-level shares for every year, and
# the national share roughly doubled 2012–2024 mostly because disclosure became
# safer. A year-varying state series would mean inventing the state-level trend;
# holding the one published cross-section constant re-weights states by the
# relative size of their LGBT community and makes no claim about change over
# time. Pre-2012 stays blank, matching the start of systematic LGBT polling.

lgbt <- read_csv(file.path(RAW, "williams_lgbt_adults_by_state_2020_2021.csv"),
                 col_types = cols(.default = "c")) |>
  cross_join(tibble(Year = 2012:2024)) |>
  transmute(State, Year, LGBT_Pct = LGBT_Pct_Adults,
            LGBT_Pct_Source = "Williams Institute 2023 (BRFSS 2020-21), held constant") |>
  arrange(State, Year)

saved(lgbt, file.path(DATA, "lgbt_population_2012_2024.csv"))


# ── 3. Hate crime law panel ───────────────────────────────────────────────────
# Sexual orientation (SO) and gender identity (GI) coverage in state hate crime
# statutes, by year.
#   Adoption years : Wikipedia, "Hate crime laws in the United States",
#                    §2.1 timeline (permanent link oldid 1380683655).
#   Current status : Movement Advancement Project (MAP), Hate Crime Laws map,
#                    https://www.mapresearch.org/equality-maps/hate_crime_laws
#                    (data as of Dec 2026).
# Where the two disagree, MAP's classification of the *statute* wins and the
# conflict is recorded in Notes with Confidence = MEDIUM. Only enumerated state
# statutes count: data-collection-only laws, AG interpretations and the federal
# Shepard-Byrd Act (2009) do not change LAW_LEVEL.
# NA = never covered within the study window.

laws <- tribble(
  ~State,                 ~SO,  ~GI,  ~Repeal, ~Confidence, ~Notes,
  "Alabama",              NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Alaska",               NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Arizona",              2003, NA,   NA,      "HIGH",   "SO only",
  "Arkansas",             NA,   NA,   NA,      "HIGH",   "No bias-crime statute",
  "California",           1984, 1998, NA,      "HIGH",   "",
  "Colorado",             2005, 2005, NA,      "HIGH",   "",
  "Connecticut",          1987, 2004, NA,      "HIGH",   "",
  "Delaware",             1997, 2013, NA,      "HIGH",   "",
  "District of Columbia", 1990, 1990, NA,      "HIGH",   "",
  "Florida",              1991, NA,   NA,      "HIGH",   "SO only",
  "Georgia",              2020, 2020, NA,      "MEDIUM", paste(
    "2000 statute (struck down 2004) did not reliably enumerate SO/GI",
    "(Wikipedia entry is 'citation needed'); coded from 2020 law"),
  "Hawaii",               2003, 2003, NA,      "HIGH",   "",
  "Idaho",                NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Illinois",             1991, 2016, NA,      "HIGH",   "",
  "Indiana",              NA,   NA,   NA,      "MEDIUM",
    "MAP: no hate crime law (2019 statute not enumerated; data collection covers SO)",
  "Iowa",                 1992, NA,   NA,      "HIGH",   "SO only",
  "Kansas",               2002, NA,   NA,      "HIGH",   "SO only",
  "Kentucky",             2000, NA,   NA,      "HIGH",   "SO only",
  "Louisiana",            1997, NA,   NA,      "HIGH",   "SO only",
  "Maine",                1993, 2019, NA,      "HIGH",   "",
  "Maryland",             2005, 2005, NA,      "HIGH",   "",
  "Massachusetts",        1996, 2012, NA,      "HIGH",   "",
  "Michigan",             NA,   NA,   NA,      "MEDIUM",
    "SO+GI law enacted after the study window (MAP: 2025; Wikipedia: 2024)",
  "Minnesota",            1989, 1993, NA,      "HIGH",   "",
  "Mississippi",          NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Missouri",             1999, 1999, NA,      "HIGH",   "",
  "Montana",              NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Nebraska",             1997, NA,   NA,      "HIGH",   "SO only",
  "Nevada",               1989, 2013, NA,      "HIGH",   "",
  "New Hampshire",        1991, 2019, NA,      "HIGH",   "",
  "New Jersey",           1990, 2008, NA,      "HIGH",   "",
  "New Mexico",           2003, 2003, NA,      "HIGH",   "",
  "New York",             2000, 2019, NA,      "HIGH",   "GI added by GENDA (2019)",
  "North Carolina",       NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "North Dakota",         NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Ohio",                 NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Oklahoma",             NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Oregon",               1989, 2008, NA,      "HIGH",   "",
  "Pennsylvania",         2002, 2002, 2008,    "HIGH",
    "2002 amendment struck down by PA Supreme Court in 2008",
  "Rhode Island",         1998, NA,   NA,      "MEDIUM",
    "MAP: statute covers SO only (data collection covers GI); Wikipedia lists GI 2012",
  "South Carolina",       NA,   NA,   NA,      "HIGH",   "No bias-crime statute",
  "South Dakota",         NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Tennessee",            2000, NA,   NA,      "MEDIUM",
    "MAP: statute names SO only (AG interprets 'gender' to cover GI); Wikipedia lists GI 2019",
  "Texas",                1993, NA,   NA,      "HIGH",   "SO only ('sexual preference')",
  "Utah",                 2019, 2019, NA,      "HIGH",   "",
  "Vermont",              1990, 1999, NA,      "HIGH",   "",
  "Virginia",             2020, 2020, NA,      "HIGH",   "",
  "Washington",           1993, 2009, NA,      "MEDIUM", "GI year from MAP (2009); Wikipedia lists 2019",
  "West Virginia",        NA,   NA,   NA,      "HIGH",   "No SO/GI coverage",
  "Wisconsin",            1988, NA,   NA,      "HIGH",   "SO only",
  "Wyoming",              NA,   NA,   NA,      "HIGH",   "No bias-crime statute"
)
stopifnot(nrow(laws) == 51, !anyDuplicated(laws$State))

# In force from the adoption year up to (not including) any repeal year
in_force <- function(adopt, repeal, year) {
  as.integer(!is.na(adopt) & year >= adopt & (is.na(repeal) | year < repeal))
}

law_panel <- laws |>
  cross_join(tibble(Year = YEARS)) |>
  mutate(HC_LAW_SO = in_force(SO, Repeal, Year),
         HC_LAW_GI = in_force(GI, Repeal, Year),
         LAW_LEVEL = case_when(HC_LAW_SO == 1 & HC_LAW_GI == 1 ~ 2L,
                               HC_LAW_SO == 1                  ~ 1L,
                               TRUE                            ~ 0L)) |>
  transmute(State, Year, HC_LAW_SO, HC_LAW_GI, LAW_LEVEL,
            SO_ADOPT_YEAR = as.integer(SO), GI_ADOPT_YEAR = as.integer(GI),
            Confidence, Notes) |>
  arrange(State, Year)

saved(law_panel, file.path(DATA, "state_law_panel.csv"))
law_panel |>
  filter(Year == 2024) |>
  count(LAW_LEVEL) |>
  with(cat(sprintf("  2024: SO+GI=%d  SO only=%d  none=%d\n",
                   n[LAW_LEVEL == 2], n[LAW_LEVEL == 1], n[LAW_LEVEL == 0])))
