---

## Executive Business Intelligence Module (`bi_powerbi_tableau/`)

This repository integrates a Business Intelligence reporting layer for **Credit Risk Committee** monitoring in **Power BI** and **Tableau Desktop**:

* **`bi_powerbi_tableau/datasets_estrella/Fact_Cartera_IFRS9_RollRates.csv`**: Star-schema dataset by origination cohort, portfolio segment, IFRS 9 Stage (`Stage 1`, `Stage 2`, `Stage 3`), delinquency bucket, $\text{EAD}$, $\text{PD}$, $\text{LGD}$, Expected Loss ($\text{EL}$), Markovian Roll-Rates, and Population Stability Index ($\text{PSI}$).
* **`bi_powerbi_tableau/powerbi/Medidas_DAX_Portafolio_IFRS9.dax`**: DAX formula library computing $\text{EL} = \text{PD} \times \text{LGD} \times \text{EAD}$ via `SUMX`, exposure-weighted $\text{PD}$/$\text{LGD}$, and Stage 3 NPL ratios.
* **`bi_powerbi_tableau/powerbi/Tema_Ejecutivo_Portafolio_IFRS9.json`**: Executive risk theme for Power BI Desktop.
* **`bi_powerbi_tableau/tableau/Tablero_Portafolio_Credito_IFRS9.twb`**: Native Tableau Desktop workbook featuring IFRS 9 Expected Loss decomposition, transition matrices, and vintage curves.
