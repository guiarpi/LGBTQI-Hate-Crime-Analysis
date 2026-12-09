# =============================================================================
# LGBTQI+ Hate Crime Analysis — Fetch Reference Sources (optional, needs internet)
# =============================================================================
# Downloads the official source files behind every reference dataset and writes
# small, tidy extracts to data/raw/. Those extracts are committed to the repo,
# so 00_build_reference_data.R runs offline; re-run this script only to refresh them.
#
# Sources (all public, no API key required)
#   Gini index
#     Frank, M. W. "U.S. State-Level Income Inequality Data" (IRS tax-return
#     based; Cowell-Mehta compromise Gini). https://profiles.shsu.edu/eco_mwf/inequality.html
#       -> data/raw/frank_state_gini_1991_2023.csv
#     US Census Bureau, ACS 1-year Table B19083 (household income Gini), via
#     the data.census.gov table API. 2020 1-year estimates were never released.
#       -> data/raw/acs_b19083_state_2010_2024.csv
#
#   Total population (Census Population Estimates Program, July 1 estimates)
#     1990s : ST-99-3  (postcensal, vintage 1999)
#     2000s : ST-EST00INT-ALLDATA (2000-2010 intercensal)
#     2010s : NST-EST2020-ALLDATA (vintage 2020)
#     2020s : NST-EST2024-ALLDATA (vintage 2024)
#       -> data/raw/census_pep_state_population_1991_2024.csv
#
#   LGBT adult share by state
#     Williams Institute (UCLA), "Adult LGBT Population in the United States",
#     Dec 2023, Appendix table (BRFSS 2020-2021, adults 18+).
#       -> data/raw/williams_lgbt_adults_by_state_2020_2021.csv
#
# Extra packages: readxl (Frank workbook), jsonlite (ACS API), pdftools (Williams PDF)
#
# Usage (from the repository root):
#   Rscript R/00_fetch_reference_sources.R
# =============================================================================

suppressPackageStartupMessages({
  library(tidyverse)
  library(readxl)
  library(jsonlite)
  library(pdftools)
})

BASE_DIR <- if (basename(getwd()) == "R") dirname(getwd()) else getwd()  # works from repo root or from R/
RAW_DIR  <- file.path(BASE_DIR, "data", "raw")
dir.create(RAW_DIR, recursive = TRUE, showWarnings = FALSE)

STATES <- c(state.name, "District of Columbia") |> sort()

download <- function(url) {
  path <- tempfile(fileext = paste0(".", tools::file_ext(sub("\\?.*$", "", url))))
  download.file(url, path, mode = "wb", quiet = TRUE,
                headers = c("User-Agent" = "Mozilla/5.0 (reference-data fetch)"))
  path
}

save_raw <- function(df, file) {
  write_csv(df, file.path(RAW_DIR, file), na = "")
  cat(sprintf("  wrote %s rows -> %s\n", format(nrow(df), big.mark = ","),
              file.path("data/raw", file)))
}

# ── 1. Frank state Gini ───────────────────────────────────────────────────────
cat("Frank state Gini…\n")
read_excel(download("https://profiles.shsu.edu/eco_mwf/Frank_StateGini_2023.xlsx"),
           sheet = "Measures", na = c("", ".")) |>
  transmute(State, Year = as.integer(Year),
            # as.character() drops binary noise (0.61240000000000006 -> "0.6124")
            Gini_Frank = as.character(round(as.numeric(Gini), 4))) |>
  filter(State %in% STATES, !is.na(Year), Year >= 1991) |>
  arrange(State, Year) |>
  save_raw("frank_state_gini_1991_2023.csv")

# ── 2. ACS B19083 ─────────────────────────────────────────────────────────────
cat("ACS B19083 (data.census.gov)…\n")
fetch_acs_year <- function(year) {
  url <- paste0("https://data.census.gov/api/access/data/table?",
                "id=ACSDT1Y", year, ".B19083&g=010XX00US$0400000")
  m <- fromJSON(download(url))$response$data      # character matrix, row 1 = header
  colnames(m) <- m[1, ]
  as_tibble(m[-1, , drop = FALSE]) |>
    transmute(State = NAME, Year = year,
              Gini_ACS = as.numeric(B19083_001E), MOE = as.numeric(B19083_001M))
}
setdiff(2010:2024, 2020) |>
  map(fetch_acs_year) |>
  list_rbind() |>
  filter(State %in% STATES) |>
  arrange(State, Year) |>
  save_raw("acs_b19083_state_2010_2024.csv")

# ── 3. Census PEP population ──────────────────────────────────────────────────
cat("Census PEP population…\n")
base <- "https://www2.census.gov/programs-surveys/popest"

# 1990s — fixed-width text table ST-99-3, printed in two blocks of year columns.
# Header lines carry the years ("7/1/99 7/1/98 ..."); data lines are
# "<block no.> <State name>  <values for that block's years>".
parse_st99 <- function(path) {
  lines <- read_lines(path, locale = locale(encoding = "latin1"))
  out <- list(); years_block <- NULL
  for (line in lines) {
    hdr <- str_match_all(line, "7/1/(\\d\\d)")[[1]][, 2]
    if (length(hdr) > 0) { years_block <- 1900L + as.integer(hdr); next }
    m <- str_match(line, "^\\s*\\d\\s+(.+?)\\s{2,}([\\d\\s]+)$")
    if (!is.na(m[1]) && !is.null(years_block) && str_trim(m[2]) %in% STATES) {
      vals <- as.integer(str_split(str_trim(m[3]), "\\s+")[[1]])
      n <- min(length(vals), length(years_block))
      out[[length(out) + 1]] <- tibble(State = str_trim(m[2]),
                                       Year = years_block[seq_len(n)],
                                       Total_Population = vals[seq_len(n)])
    }
  }
  list_rbind(out) |>
    filter(between(Year, 1991, 1999)) |>
    mutate(Source = "ST-99-3 (vintage 1999)")
}

read_pep_csv <- function(url, years, label, ...) {
  read_csv(download(url), col_types = cols(.default = "c"),
           locale = locale(encoding = "latin1")) |>
    filter(NAME %in% STATES, ...) |>
    select(State = NAME, all_of(paste0("POPESTIMATE", years))) |>
    pivot_longer(-State, names_to = "Year", names_prefix = "POPESTIMATE",
                 values_to = "Total_Population") |>
    mutate(Year = as.integer(Year), Total_Population = as.integer(Total_Population),
           Source = label)
}

pop <- bind_rows(
  parse_st99(download(paste0(base, "/tables/1990-2000/state/totals/st-99-03.txt"))),
  read_pep_csv(paste0(base, "/datasets/2000-2010/intercensal/state/st-est00int-alldata.csv"),
               2000:2009, "ST-EST00INT (2000-2010 intercensal)",
               SEX == "0", ORIGIN == "0", RACE == "0", AGEGRP == "0"),
  read_pep_csv(paste0(base, "/datasets/2010-2020/state/totals/nst-est2020-alldata.csv"),
               2010:2019, "NST-EST2020 (vintage 2020)", SUMLEV == "040"),
  read_pep_csv(paste0(base, "/datasets/2020-2024/state/totals/NST-EST2024-ALLDATA.csv"),
               2020:2024, "NST-EST2024 (vintage 2024)", SUMLEV == "040")
) |>
  distinct(State, Year, .keep_all = TRUE) |>
  arrange(State, Year)

missing <- anti_join(expand_grid(State = STATES, Year = 1991:2024), pop,
                     by = c("State", "Year"))
if (nrow(missing) > 0)
  stop("Population missing for ", nrow(missing), " state-years, e.g. ",
       paste(head(paste(missing$State, missing$Year)), collapse = ", "))
save_raw(pop, "census_pep_state_population_1991_2024.csv")

# ── 4. Williams Institute LGBT share ──────────────────────────────────────────
cat("Williams Institute LGBT adult share (BRFSS 2020-2021)…\n")
pdf_lines <- pdf_text(download(paste0(
  "https://williamsinstitute.law.ucla.edu/wp-content/uploads/",
  "LGBT-Adult-US-Pop-Dec-2023.pdf"))) |>
  str_split("\n") |> unlist() |> str_squish()

# pdftools sometimes wraps a starred state name onto its own line ("Florida *")
# with the figures on the next line: glue those pairs back together.
name_only <- str_detect(pdf_lines, "^[A-Za-z .]+ ?\\*?$")
wrapped   <- which(name_only & str_detect(lead(pdf_lines, default = ""), "^[\\d.]+%"))
pdf_lines[wrapped] <- paste(str_remove(pdf_lines[wrapped], " \\*$"), pdf_lines[wrapped + 1])

# Appendix rows: "<State>[*] <18-24 % #> <25-34 % #> ... <ALL 18+ % #>"
# The sixth percentage on the row is the all-adults (18+) share.
williams <- tibble(line = pdf_lines) |>
  mutate(m = str_match(line, "^([A-Za-z .]+?)\\*? ((?:[\\d.]+% [\\d,]+ ?){6})$"),
         State = str_trim(m[, 2]), cells = m[, 3]) |>
  filter(State %in% STATES) |>
  # kept as printed in the report (e.g. "6.0", not 6)
  mutate(LGBT_Pct_Adults = map_chr(cells, \(x) str_match_all(x, "([\\d.]+)%")[[1]][6, 2])) |>
  distinct(State, .keep_all = TRUE) |>
  select(State, LGBT_Pct_Adults) |>
  arrange(State)

if (!setequal(williams$State, STATES))
  stop("Williams table parse failed for: ",
       paste(setdiff(STATES, williams$State), collapse = ", "))
save_raw(williams, "williams_lgbt_adults_by_state_2020_2021.csv")

cat("\nDone. Now run R/00_build_reference_data.R.\n")
