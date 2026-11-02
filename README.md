# Credit Risk Portfolio Analytics (SQL Window Functions & Markov Roll Rates)

**Author:** Wembley Emmanuel Ibarra Tepato ([github.com/Wembley003](https://github.com/Wembley003))  
**Focus:** Delinquency Transition Matrices (Markov Chains), Vintage Analysis, and Expected Loss ($EL = PD 	imes LGD 	imes EAD$) Decomposition in SQL and Python.

## Overview
Reproducible analytical pipeline using **SQL (`sqlite3`)** and **Python (`pandas`, `numpy`)** to monitor consumer and commercial credit portfolios:
- **Markov Transition Matrices (Roll Rates)**: Uses SQL `LAG() OVER (PARTITION BY loan_id ORDER BY snapshot_month)` and window aggregations to estimate transition probabilities across delinquency buckets (`0_CURRENT`, `1-29 DPD`, `30-59 DPD`, `60-89 DPD`, `90+ DEFAULT`).
- **Expected Loss Decomposition**: Separates Exposure at Default ($EAD$), Probability of Default ($PD$), and Loss Given Default ($LGD$) by risk tier.

```bash
pip install -r requirements.txt
python -m src.portfolio_analytics
pytest -v
```

---

## Executive Business Intelligence Module (`bi_powerbi_tableau/`)

This repository integrates a Business Intelligence reporting layer for **Credit Risk Committee** monitoring in **Power BI** and **Tableau Desktop**:

* **`bi_powerbi_tableau/datasets_estrella/Fact_Cartera_IFRS9_RollRates.csv`**: Star-schema dataset by origination cohort, portfolio segment, IFRS 9 Stage (`Stage 1`, `Stage 2`, `Stage 3`), delinquency bucket, $\text{EAD}$, $\text{PD}$, $\text{LGD}$, Expected Loss ($\text{EL}$), Markovian Roll-Rates, and Population Stability Index ($\text{PSI}$).
* **`bi_powerbi_tableau/powerbi/Medidas_DAX_Portafolio_IFRS9.dax`**: DAX formula library computing $\text{EL} = \text{PD} \times \text{LGD} \times \text{EAD}$ via `SUMX`, exposure-weighted $\text{PD}$/$\text{LGD}$, and Stage 3 NPL ratios.
* **`bi_powerbi_tableau/powerbi/Tema_Ejecutivo_Portafolio_IFRS9.json`**: Executive risk theme for Power BI Desktop.
* **`bi_powerbi_tableau/tableau/Tablero_Portafolio_Credito_IFRS9.twb`**: Native Tableau Desktop workbook featuring IFRS 9 Expected Loss decomposition, transition matrices, and vintage curves.
