# Credit Risk Portfolio Analytics (SQL Window Functions, Vintage Analysis & Expected Loss)

> **Verified result** — real LendingClub portfolio, 50,000 loans, issues 2007-07 → 2018-03:
> - **Total EAD $721,548,750.00 USD · total expected loss $67,645,508.69 USD** (EL = PD × LGD × EAD, by segment; PD and LGD both *observed*, not assumed)
> - **Observed default rate 19.41%** (9,703 of 50,000 loans charged off); realised loss on defaulted loans $69,132,969.80 — the model EL sits 2.2% below what actually happened
> - **Worst segment:** SUBPRIME — 5,140 loans, EAD $94,379,625.00, observed PD 38.97%, EL $17,060,439.11. NEAR_PRIME carries the largest expected loss in dollars ($36,145,292.61) because its exposure is 3.3× larger: exposure concentration matters as much as riskiness
> - **5 pytest tests passing** (book shape and EAD, EL vs README, PD ordering, vintage bounds and LAG, delinquency mix sums to 100%)

**Author:** Wembley Emmanuel Ibarra Tepato ([github.com/Wembley003](https://github.com/Wembley003))
**Focus:** Expected Loss (EL = PD × LGD × EAD) Decomposition, Vintage Analysis, and Delinquency Mix in SQL and Python. This is the SQL project of the portfolio: the loss decomposition and the vintage default rates are computed by SQL window functions (`LAG() OVER`, `SUM() OVER`), not by Python loops.

## Data — real loans, not a simulation

| Item | Detail |
|---|---|
| Source | LendingClub accepted-loans file, via Hugging Face dataset `zyplai/stabilization-uplift`, file `lending_club/train.parquet` |
| Download | https://huggingface.co/datasets/zyplai/stabilization-uplift/resolve/main/lending_club/train.parquet — downloaded 4 Dec 2026 |
| File in this repo | `data/lendingclub-zyplai-train.parquet` (7,116,352 bytes) |
| SHA-256 | `5780cb1819e822325946db81ad2280e6bbab92c1c0412e9ac4d5f234d4eb69ab` (verified on load; a mismatch prints a warning) |
| Rows × columns | **50,000 loans × 112 columns** — every row is used; the file itself is the documented sample (the train split), so no further subsampling is applied |
| Coverage | Issues 2007-07 → 2018-03; personal unsecured loans (no collateral, so no LTV) |
| Default definition | `loan_status` in {Charged Off, Default, "Does not meet the credit policy. Status:Charged Off"} — the same definition used across the whole credit column of this portfolio |
| Currency | USD (LendingClub is a US lender). Previous version figures were MXN on synthetic data and are **not** comparable — see "What changed" below |

Segment mapping (LendingClub's own risk rank, folded into the three segments this repo has always reported): grades **A–B → PRIME, C–D → NEAR_PRIME, E–G → SUBPRIME**. The fold is checked, not assumed: mean FICO falls monotonically (PRIME 708 > NEAR_PRIME 686 > SUBPRIME 681) and so does the observed default rate — the tests enforce the ordering.

## The problem it solves

A lending portfolio does not sit still: some current loans slip into delinquency, some delinquent loans cure, and some fall into default. The question a risk committee asks is not "how many loans are late today" but "how much loss does this book imply, by segment, and which origination vintages went wrong". This pipeline answers it: it loads the real LendingClub book, decomposes expected loss by segment with observed PD and LGD, and tracks the default rate of each origination vintage.

## Results

### Expected loss by segment (EL = PD × LGD × EAD, all observed)

| Segment | Active loans | Total EAD (USD) | Observed PD | Observed LGD* | Expected loss (USD) | Realised loss on defaults (USD) | Share of total EL |
|---|---:|---:|---:|---:|---:|---:|---:|
| PRIME | 23,162 | 311,086,350.00 | 10.27% | 45.19% | 14,439,776.97 | 14,494,777.80 | 21.35% |
| NEAR_PRIME | 21,698 | 316,082,775.00 | 24.52% | 46.63% | 36,145,292.61 | 37,357,288.12 | 53.43% |
| SUBPRIME | 5,140 | 94,379,625.00 | 38.97% | 46.39% | 17,060,439.11 | 17,280,903.88 | 25.22% |
| **Total** | **50,000** | **721,548,750.00** | **19.41%** | **46.26%** | **67,645,508.69** | **69,132,969.80** | **100%** |

\* LGD is the EAD-weighted realised loss on the segment's defaulted loans: (funded − total paid) / funded, where total paid includes recoveries. Note LGD barely varies by segment (45–47%): once a LendingClub borrower charges off, the recovery outcome is similar whatever the grade — the risk lives in PD, not in LGD.

### Vintage default rates (by issue year)

| Vintage | Loans | Defaults | Observed PD | Change vs prev. vintage (pp) |
|---|---:|---:|---:|---:|
| 2007 | 22 | 5 | 22.73% | — |
| 2008 | 105 | 20 | 19.05% | −3.68 |
| 2009 | 218 | 33 | 15.14% | −3.91 |
| 2010 | 491 | 64 | 13.03% | −2.10 |
| 2011 | 875 | 145 | 16.57% | +3.54 |
| 2012 | 2,101 | 329 | 15.66% | −0.91 |
| 2013 | 5,210 | 824 | 15.82% | +0.16 |
| 2014 | 8,469 | 1,537 | 18.15% | +2.33 |
| 2015 | 14,596 | 2,859 | 19.59% | +1.44 |
| 2016 | 9,998 | 2,260 | 22.60% | +3.02 |
| 2017 | 6,921 | 1,490 | 21.53% | −1.08 |
| 2018 | 994 | 137 | 13.78% | −7.75 |

Reading: the 2016 vintage is the worst of the large cohorts (22.60% defaulted); the crisis-era improvement from 2007 (22.73%) to 2010 (13.03%) is visible. The 2018 rate reads low because the file is a single snapshot — those loans had the least time to default (right-censoring). The 2007 vintage has only 22 loans; treat its rate as noisy.

### Delinquency mix (current state of the book)

| Bucket | Loans | Share of loans | EAD (USD) | Share of EAD |
|---|---:|---:|---:|---:|
| 0_CURRENT | 39,320 | 78.64% | 555,471,875.00 | 76.98% |
| 1_GRACE | 218 | 0.44% | 4,028,050.00 | 0.56% |
| 2_DPD_16_30 | 116 | 0.23% | 1,938,525.00 | 0.27% |
| 3_DPD_31_120 | 643 | 1.29% | 10,670,475.00 | 1.48% |
| 4_DEFAULT | 9,703 | 19.41% | 149,439,825.00 | 20.71% |

## What the pipeline does

- **Bronze → Silver → Gold**: the parquet is read as-is (Bronze); one row per loan is cleaned and enriched in SQLite — segment from grade, IFRS 9 stage from `loan_status`, EAD = `funded_amnt`, realised loss = funded − paid floored at 0 (Silver); SQL window functions compute EL by segment and vintage default rates (Gold).
- **Expected Loss Decomposition**: separates Exposure at Default (EAD), Probability of Default (PD) and Loss Given Default (LGD) by risk tier — all three measured from the loans themselves.
- **Vintage Analysis**: default rate per origination year, with `LAG()` giving the cohort-over-cohort move in percentage points.
- **Delinquency Mix**: the current stock of the book across buckets, by loan count and by EAD.
- Reproducible data preparation in Python (`pandas`, `pyarrow`) with the portfolio stored in SQLite; the `.sql` files are standalone, readable query sets.

```bash
pip install -r requirements.txt
python -m src.portfolio_analytics   # prints EL by segment, vintage rates, delinquency mix
pytest -v   # 5 tests, all passing
```

If `data/lendingclub-zyplai-train.parquet` is missing, the loader downloads it from the Hugging Face URL above and verifies the SHA-256.

## What changed (4 Dec 2026)

The previous version ran on a **synthetic 400-loan portfolio (seed 42)**: EAD $38,271,048.83 MXN, EL $2,425,132.68 MXN, with a Markov roll-rate matrix built from 6 simulated monthly snapshots and fixed PD/LGD assumptions (3% for current loans, 35% for loans 30+ DPD). That version is gone — no synthetic generator remains in the code.

The roll-rate matrix is also gone, deliberately: a Markov transition matrix needs monthly delinquency snapshots per loan, and this file is a single snapshot — one row per loan at its final status. Inventing monthly transitions would be inventing data. It is replaced by the vintage analysis above, which is the time dimension this file honestly supports. A monthly roll-rate matrix would need loan-level performance history (e.g. Fannie Mae loan performance data, which requires free registration).

---

## Executive Business Intelligence Module (`bi_powerbi_tableau/`)

Supporting material for **Credit Risk Committee** monitoring in **Power BI** and **Tableau Desktop**:

* **`bi_powerbi_tableau/datasets_estrella/Fact_Cartera_IFRS9_RollRates.csv`**: Star-schema fact table regenerated from the real LendingClub book — 9 rows (3 segments × 3 IFRS 9 stages), with real EAD, observed PD/LGD and EL. Stage 3 rows carry PD = 1.0 (already defaulted: full LGD allowance); Stage 1/2 rows carry the segment's observed PD as the forward-looking proxy (documented simplification — the file has no monthly transitions, so no SICR uplift can be estimated). The old roll-rate and PSI columns were dropped: neither can be measured from a single cross-section. Note the fact table's EL total ($119.39M) is the IFRS 9 stage view (Stage 3 at 100% PD), not the portfolio EL above ($67.65M, ex-ante PD × LGD × EAD) — two different lenses, both documented in `bi_powerbi_tableau/README.md`.
* **`bi_powerbi_tableau/powerbi/Medidas_DAX_Portafolio_IFRS9.dax`**: DAX formula library computing EL = PD × LGD × EAD via `SUMX`, exposure-weighted PD/LGD, and Stage 3 NPL ratios.
* **`bi_powerbi_tableau/powerbi/Tema_Ejecutivo_Portafolio_IFRS9.json`**: Executive risk theme for Power BI Desktop.
* **`bi_powerbi_tableau/tableau/Tablero_Portafolio_Credito_IFRS9.twb`**: Tableau Desktop workbook with the IFRS 9 expected-loss decomposition, transition matrices, and vintage curves defined.

## Limitations

- The portfolio is a **train split of 50,000 loans**, not the full LendingClub accepted-loans file (~1.35M+ loans, 2007–2018Q4, 1.67 GB). Same population, smaller sample — the figures are estimates of that population.
- **No monthly snapshots**: no Markov roll-rate matrix can be computed from this file (see "What changed"). Vintage rates are "so far" rates; recent vintages are right-censored.
- **Personal unsecured loans**: no collateral, so no LTV, no mortgage-style UPB, no cure/roll behaviour by collateral type.
- LGD is realised (funded minus paid) on defaulted loans; it mixes recoveries, fees and timing, and it is not discounted.
- FICO is a range (`fico_range_low`/`fico_range_high`), not an exact score; the segment fold uses grade, not FICO.

## Author

Wembley Emmanuel Ibarra Tepato — December 2026. Balance Risk Specialist, Bancomext.

## License

MIT.

---

## Contact

Do you run a bank, SOFOM or fintech and need to monitor a credit portfolio — roll rates, expected loss by segment, IFRS 9 staging? I offer credit-risk diagnostics and Power BI dashboards for lenders: <wembleibarra@gmail.com> · [LinkedIn](https://www.linkedin.com/in/wembley-ibarra) · [github.com/Wembley003](https://github.com/Wembley003)
