# Credit Risk Portfolio Analytics (SQL Window Functions & Markov Roll Rates)

> **Verified result** — synthetic portfolio, 400 loans, 6 monthly snapshots, seed 42:
> - **Total EAD $38,271,048.83 MXN · total expected loss $2,425,132.68 MXN** (EL = PD × LGD × EAD, by segment)
> - **Roll rates (EAD-weighted):** 91.89% of current loans stay current next month; 8.11% roll to 30–59 DPD; of loans at 60–89 DPD, 13.33% fall to 90+ (default) and only 3.33% cure
> - **Worst segment:** SUBPRIME — 49 loans, EAD $4,761,445.72, observed PD 4.08%, EL $692,936.12
> - **2 pytest tests passing** (transition rows sum to 100%; observed SUBPRIME PD ≥ PRIME PD)

**Author:** Wembley Emmanuel Ibarra Tepato ([github.com/Wembley003](https://github.com/Wembley003))
**Focus:** Delinquency Transition Matrices (Markov Chains), Vintage Analysis, and Expected Loss ($EL = PD \times LGD \times EAD$) Decomposition in SQL and Python. This is the SQL project of the portfolio: the roll-rate matrix and the loss decomposition are computed by SQL window functions (`LAG() OVER`), not by Python loops.

## The problem it solves

A lending portfolio does not sit still: every month, some current loans slip into delinquency, some delinquent loans cure, and some fall into default. The question a risk committee asks is not "how many loans are late today" but "at what rate do loans migrate between buckets, and how much loss does that migration imply by segment". This pipeline answers it: it generates a 400-loan portfolio with monthly snapshots, computes the Markov transition matrix with SQL, and decomposes expected loss by segment.

## Results (seed 42)

### Transition matrix — roll rates between delinquency buckets (EAD-weighted)

| From \ To | 0_CURRENT | 30–59 DPD | 60–89 DPD | 90+ DEFAULT |
|---|---:|---:|---:|---:|
| **0_CURRENT** | **91.89%** | 8.11% | — | — |
| **30–59 DPD** | 5.12% | **85.43%** | 9.45% | — |
| **60–89 DPD** | 3.33% | — | **83.33%** | 13.33% |
| **90+ DEFAULT** | — | — | — | **100.00%** |

Reading: of every $100 of exposure that is current this month, $91.89 stays current and $8.11 rolls to 30–59 DPD. Default is absorbing: once a loan reaches 90+ DPD it stays there (100%). The 1–29 DPD bucket is empty in this simulation — the generator moves delinquency in 30-day steps, so no loan lands there.

### Expected loss by segment (latest snapshot)

| Segment | Active loans | Total EAD (MXN) | Observed PD (90+ DPD) | Avg LGD | Expected loss (MXN) |
|---|---:|---:|---:|---:|---:|
| PRIME | 204 | 19,063,917.00 | 0.00% | 35.0% | 586,675.12 |
| NEAR_PRIME | 147 | 14,445,686.11 | 1.36% | 50.0% | 1,145,521.44 |
| SUBPRIME | 49 | 4,761,445.72 | 4.08% | 65.0% | 692,936.12 |
| **Total** | **400** | **38,271,048.83** | — | — | **2,425,132.68** |

Note on method: the EL in this table uses the model's PD assumption (3% for current loans, 35% for loans 30+ DPD) times LGD times EAD. The "observed PD" column is the measured share of loans at 90+ DPD — a different, descriptive number. NEAR_PRIME carries the largest expected loss in pesos despite a lower PD than SUBPRIME, because its exposure is three times larger: exposure concentration matters as much as riskiness.

## What the pipeline does

- **Markov Transition Matrices (Roll Rates)**: Uses SQL `LAG() OVER (PARTITION BY loan_id ORDER BY snapshot_month)` and window aggregations to estimate transition probabilities across delinquency buckets (`0_CURRENT`, `1-29 DPD`, `30-59 DPD`, `60-89 DPD`, `90+ DEFAULT`).
- **Expected Loss Decomposition**: Separates Exposure at Default ($EAD$), Probability of Default ($PD$), and Loss Given Default ($LGD$) by risk tier.
- Reproducible data preparation in Python (`pandas`, `numpy`) with the portfolio stored in SQLite; the `.sql` file is a standalone, readable query set.

```bash
pip install -r requirements.txt
python -m src.portfolio_analytics   # prints the matrix and the EL by segment
pytest -v   # 2 tests, all passing
```

---

## Executive Business Intelligence Module (`bi_powerbi_tableau/`)

Supporting material for **Credit Risk Committee** monitoring in **Power BI** and **Tableau Desktop**:

* **`bi_powerbi_tableau/datasets_estrella/Fact_Cartera_IFRS9_RollRates.csv`**: Star-schema dataset by origination cohort, portfolio segment, IFRS 9 Stage (`Stage 1`, `Stage 2`, `Stage 3`), delinquency bucket, $EAD$, $PD$, $LGD$, Expected Loss ($EL$), Markovian roll rates, and Population Stability Index ($PSI$).
* **`bi_powerbi_tableau/powerbi/Medidas_DAX_Portafolio_IFRS9.dax`**: DAX formula library computing $EL = PD \times LGD \times EAD$ via `SUMX`, exposure-weighted $PD$/$LGD$, and Stage 3 NPL ratios.
* **`bi_powerbi_tableau/powerbi/Tema_Ejecutivo_Portafolio_IFRS9.json`**: Executive risk theme for Power BI Desktop.
* **`bi_powerbi_tableau/tableau/Tablero_Portafolio_Credito_IFRS9.twb`**: Tableau Desktop workbook with the IFRS 9 expected-loss decomposition, transition matrices, and vintage curves defined.

## Limitations

- The portfolio is **synthetic** (400 loans, seed 42): the value here is the SQL method and the arithmetic, not the numbers of any real lender.
- The EL uses a fixed PD assumption (3% / 35%) rather than an estimated PD model; estimating PD from real data would be a separate project.
- The 1–29 DPD bucket never occurs in this simulation because delinquency moves in 30-day steps.

## Author

Wembley Emmanuel Ibarra Tepato — November 2026. Balance Risk Specialist, Bancomext.

## License

MIT.

---

## Contact

Do you run a bank, SOFOM or fintech and need to monitor a credit portfolio — roll rates, expected loss by segment, IFRS 9 staging? I offer credit-risk diagnostics and Power BI dashboards for lenders: <wembleibarra@gmail.com> · [LinkedIn](https://www.linkedin.com/in/wembley-ibarra) · [github.com/Wembley003](https://github.com/Wembley003)
