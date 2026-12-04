---

## Executive Business Intelligence Module (`bi_powerbi_tableau/`)

This repository integrates a Business Intelligence reporting layer for **Credit Risk Committee** monitoring in **Power BI** and **Tableau Desktop**:

* **`bi_powerbi_tableau/datasets_estrella/Fact_Cartera_IFRS9_RollRates.csv`**: Star-schema fact table regenerated 4 Dec 2026 from the real LendingClub book (50,000 loans, `data/lendingclub-zyplai-train.parquet`) — 9 rows: 3 segments (PRIME / NEAR_PRIME / SUBPRIME, from LendingClub grades A–B / C–D / E–G) × 3 IFRS 9 stages, with real EAD (MUSD), observed PD, observed LGD and EL = PD × LGD × EAD. Stage 3 rows carry PD = 1.0 (already defaulted: full LGD allowance); Stage 1/2 rows carry the segment's observed PD as the forward-looking proxy — a documented simplification, because the file is a single snapshot with no monthly transitions, so no SICR uplift can be estimated. The old roll-rate and PSI columns were dropped: neither can be measured from a single cross-section, and inventing them would be inventing data.
* **`bi_powerbi_tableau/powerbi/Medidas_DAX_Portafolio_IFRS9.dax`**: DAX formula library computing EL = PD × LGD × EAD via `SUMX`, exposure-weighted PD/LGD, and Stage 3 NPL ratios.
* **`bi_powerbi_tableau/powerbi/Tema_Ejecutivo_Portafolio_IFRS9.json`**: Executive risk theme for Power BI Desktop.
* **`bi_powerbi_tableau/tableau/Tablero_Portafolio_Credito_IFRS9.twb`**: Tableau Desktop workbook with the IFRS 9 expected-loss decomposition, transition matrices, and vintage curves defined.

### Two EL totals — read them as two lenses, not a contradiction

* **Portfolio EL, $67.65M** (main README): ex-ante EL = EAD × observed PD × observed LGD over the whole book. The loss you expect at origination.
* **Fact-table EL, $119.39M**: the IFRS 9 stage view. Stage 3 is provided at PD = 100% (its $69.13M is the realised loss on defaulted loans), while Stages 1–2 carry the segment PD on their surviving EAD. A stage-view allowance is larger than origination EL by construction: the defaulted book is fully provided instead of probability-weighted.
