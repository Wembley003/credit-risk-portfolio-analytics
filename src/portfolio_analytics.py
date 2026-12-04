"""
Credit Risk Portfolio Analytics: Expected Loss (EL = PD x LGD x EAD) and Vintage
Analysis on the REAL LendingClub portfolio.

Author: Wembley Emmanuel Ibarra Tepato

A loan book is an ensemble of decaying exposures. Each loan carries a mass at
risk (EAD, the funded amount), a decay rate (PD, the observed share that
charges off) and a fraction of mass that never comes back (LGD, the share of
a defaulted loan's funded amount that payments never recover). Expected loss
is the product of the three, the same way a decay rate times a mass times a
trapped fraction gives the mass you expect to lose. Nothing here is assumed:
PD and LGD are measured from loans that actually defaulted, not picked.

Pipeline — Bronze -> Silver -> Gold:

- Bronze: the LendingClub train split, read exactly as downloaded
  (50,000 loans x 112 columns). No rows are invented, no values imputed.
- Silver: one row per loan in SQLite. Grade maps to segment (the lender's own
  risk rank), loan_status maps to an IFRS 9 stage and a delinquency bucket,
  EAD is the funded amount, realised loss is funded minus paid, floored at 0.
- Gold: SQL window functions compute expected loss by segment and the
  default rate of each origination vintage, with LAG() showing how the
  default rate moves from one vintage to the next.

Data provenance (see README for the full note):
  Hugging Face zyplai/stabilization-uplift, lending_club/train.parquet —
  a documented subset of the LendingClub accepted-loans file, issues
  2007-07 to 2018-03. Downloaded 4 Dec 2026.
  SHA-256: 5780cb1819e822325946db81ad2280e6bbab92c1c0412e9ac4d5f234d4eb69ab
"""
import hashlib
import sqlite3
import urllib.request
from pathlib import Path
from typing import Optional

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PARQUET = REPO_ROOT / "data" / "lendingclub-zyplai-train.parquet"
HF_URL = (
    "https://huggingface.co/datasets/zyplai/stabilization-uplift"
    "/resolve/main/lending_club/train.parquet"
)
EXPECTED_SHA256 = (
    "5780cb1819e822325946db81ad2280e6bbab92c1c0412e9ac4d5f234d4eb69ab"
)

# LendingClub's own risk rank, folded into the three segments this portfolio
# has always reported. The fold is checked, not assumed: mean FICO falls
# monotonically PRIME (708) > NEAR_PRIME (686) > SUBPRIME (681), and so does
# the observed default rate (10.27% < 24.52% < 38.97% — see the tests).
GRADE_TO_SEGMENT = {
    "A": "PRIME", "B": "PRIME",
    "C": "NEAR_PRIME", "D": "NEAR_PRIME",
    "E": "SUBPRIME", "F": "SUBPRIME", "G": "SUBPRIME",
}

# Default, in the sense the recognition report fixes for the whole credit
# column: the loan charged off (or the equivalent rare statuses). A loan that
# is merely late has not defaulted yet — it is still decaying, not decayed.
DEFAULT_STATUSES = {
    "Charged Off",
    "Default",
    "Does not meet the credit policy. Status:Charged Off",
}
LATE_STATUSES = {"Late (16-30 days)", "Late (31-120 days)", "In Grace Period"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


class CreditPortfolioAnalytics:
    """Portfolio analytics over the real LendingClub book."""

    def __init__(self) -> None:
        self.conn = sqlite3.connect(":memory:")

    def load_lendingclub(
        self,
        parquet_path: Optional[Path] = None,
        max_rows: Optional[int] = None,
        sample_seed: int = 42,
    ) -> pd.DataFrame:
        """Bronze -> Silver. Returns the Silver loan table (one row per loan).

        Uses every row of the verified train split by default — the file
        itself is the documented sample (50,000 loans), so no further
        subsampling is applied. ``max_rows`` exists only for fast tests: it
        takes a seeded random sample so the subset is reproducible.
        """
        path = Path(parquet_path) if parquet_path is not None else DEFAULT_PARQUET
        if not path.exists():
            print(f"Local file not found, downloading from {HF_URL} ...")
            path.parent.mkdir(parents=True, exist_ok=True)
            urllib.request.urlretrieve(HF_URL, path)
        checksum = _sha256(path)
        if checksum != EXPECTED_SHA256:
            print(
                "WARNING: SHA-256 does not match the verified download "
                f"(expected {EXPECTED_SHA256[:12]}..., got {checksum[:12]}...). "
                "Numbers below may not reproduce the README."
            )
        bronze = pd.read_parquet(path)
        if max_rows is not None and len(bronze) > max_rows:
            bronze = bronze.sample(n=max_rows, random_state=sample_seed)
        silver = self._to_silver(bronze)
        silver.to_sql("loans_silver", self.conn, index=False, if_exists="replace")
        return silver

    @staticmethod
    def _to_silver(bronze: pd.DataFrame) -> pd.DataFrame:
        # Grade is the lender's ranking; a loan with no grade cannot be
        # placed in a segment, so it is dropped loudly rather than guessed.
        silver = bronze[
            ["grade", "loan_status", "issue_d", "funded_amnt",
             "total_pymnt", "fico_range_low", "dti"]
        ].copy()
        silver["segment"] = silver["grade"].map(GRADE_TO_SEGMENT)
        unmapped = silver["segment"].isna().sum()
        if unmapped:
            raise ValueError(f"{unmapped} loans have a grade with no segment mapping")
        silver["is_default"] = silver["loan_status"].isin(DEFAULT_STATUSES).astype(int)
        # A defaulted loan's realised loss is what was funded minus what
        # ever came back (payments plus recoveries both sit in total_pymnt).
        # The floor at zero matters: a loan that overpaid on fees is not a
        # negative loss, it is a loan that paid in full.
        silver["realised_loss_usd"] = (
            silver["funded_amnt"] - silver["total_pymnt"]
        ).clip(lower=0)
        silver["lgd_realised"] = (
            silver["realised_loss_usd"] / silver["funded_amnt"]
        ).clip(0, 1)
        # IFRS 9 stage follows the loan's state, not a model: performing,
        # showing strain (late or in grace), or already non-performing.
        silver["ifrs9_stage"] = "Stage_1_Performing"
        silver.loc[silver["loan_status"].isin(LATE_STATUSES), "ifrs9_stage"] = (
            "Stage_2_Underperforming"
        )
        silver.loc[silver["is_default"] == 1, "ifrs9_stage"] = "Stage_3_NonPerforming"
        silver["delinquency_bucket"] = "0_CURRENT"
        silver.loc[
            silver["loan_status"] == "In Grace Period", "delinquency_bucket"
        ] = "1_GRACE"
        silver.loc[
            silver["loan_status"] == "Late (16-30 days)", "delinquency_bucket"
        ] = "2_DPD_16_30"
        silver.loc[
            silver["loan_status"] == "Late (31-120 days)", "delinquency_bucket"
        ] = "3_DPD_31_120"
        silver.loc[silver["is_default"] == 1, "delinquency_bucket"] = "4_DEFAULT"
        # Vintage: loans born in the same year shared the same macro
        # weather at origination, so the issue year is the cohort.
        silver["origination_cohort"] = pd.to_datetime(silver["issue_d"]).dt.year
        return silver.rename(columns={
            "funded_amnt": "ead_usd",
            "fico_range_low": "fico_low",
        })[
            ["segment", "origination_cohort", "ifrs9_stage", "delinquency_bucket",
             "ead_usd", "is_default", "realised_loss_usd", "lgd_realised",
             "fico_low", "dti"]
        ]

    def _run_sql(self, filename: str) -> pd.DataFrame:
        sql_path = Path(__file__).resolve().parent.parent / "sql" / filename
        return pd.read_sql_query(sql_path.read_text(encoding="utf-8"), self.conn)

    def compute_segment_expected_loss(self) -> pd.DataFrame:
        """Gold: EL = PD x LGD x EAD by segment, all three measured.

        PD is the observed default share of the segment; LGD is the
        EAD-weighted realised loss on the segment's defaulted loans. The
        query also returns the realised loss on defaulted loans, so the
        model EL can be checked against what actually happened.
        """
        return self._run_sql("portfolio_analytics_queries.sql")

    def compute_vintage_default_rates(self) -> pd.DataFrame:
        """Gold: observed default rate per origination vintage (issue year).

        LAG() over the ordered vintages gives the cohort-over-cohort move
        in percentage points — the closest this single-snapshot file gets
        to a transition: how much riskier each birth year was than the one
        before it. Note the right edge: recent vintages are censored, their
        loans have had less time to default, so their rates read low.
        """
        return self._run_sql("vintage_default_rates.sql")

    def compute_delinquency_mix(self) -> pd.DataFrame:
        """Gold: share of loans (count and EAD) in each delinquency bucket."""
        query = """
        SELECT
            delinquency_bucket,
            COUNT(*) AS loan_count,
            ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS loan_share_pct,
            ROUND(SUM(ead_usd), 2) AS bucket_ead_usd,
            ROUND(100.0 * SUM(ead_usd) / SUM(SUM(ead_usd)) OVER (), 2) AS ead_share_pct
        FROM loans_silver
        GROUP BY delinquency_bucket
        ORDER BY delinquency_bucket;
        """
        return pd.read_sql_query(query, self.conn)


if __name__ == "__main__":
    analytics = CreditPortfolioAnalytics()
    loans = analytics.load_lendingclub()
    print(f"Loaded {len(loans):,} real LendingClub loans "
          f"(EAD ${loans['ead_usd'].sum():,.2f})")
    print("\n=== EXPECTED LOSS BY SEGMENT (EL = PD x LGD x EAD) ===")
    print(analytics.compute_segment_expected_loss().to_string(index=False))
    print("\n=== VINTAGE DEFAULT RATES (by issue year) ===")
    print(analytics.compute_vintage_default_rates().to_string(index=False))
    print("\n=== DELINQUENCY MIX ===")
    print(analytics.compute_delinquency_mix().to_string(index=False))
