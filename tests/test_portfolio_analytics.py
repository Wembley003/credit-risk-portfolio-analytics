"""Tests over the REAL LendingClub book (50,000 loans, verified download).

The numbers asserted here are the numbers in the README. If the data file
changes, these tests fail loudly instead of silently publishing new figures.
"""
import numpy as np
import pandas as pd
import pytest

from src.portfolio_analytics import CreditPortfolioAnalytics

EXPECTED_LOANS = 50_000
EXPECTED_EAD_USD = 721_548_750.00
EXPECTED_TOTAL_EL_USD = 67_645_508.69
EXPECTED_REALISED_LOSS_USD = 69_132_969.80


@pytest.fixture(scope="module")
def analytics():
    a = CreditPortfolioAnalytics()
    a.load_lendingclub()
    return a


def test_book_shape_and_ead(analytics):
    silver = pd.read_sql_query("SELECT COUNT(*) AS n, SUM(ead_usd) AS ead "
                               "FROM loans_silver", analytics.conn)
    assert int(silver["n"][0]) == EXPECTED_LOANS
    assert np.isclose(silver["ead"][0], EXPECTED_EAD_USD, rtol=1e-9)


def test_segment_expected_loss_matches_readme(analytics):
    seg = analytics.compute_segment_expected_loss()
    total_el = seg["expected_loss_usd"].sum()
    assert np.isclose(total_el, EXPECTED_TOTAL_EL_USD, rtol=1e-6), total_el
    # The model EL (PD x LGD x EAD) must stay close to what actually
    # happened: realised loss on defaulted loans. A wide gap would mean
    # the PD/LGD estimates no longer describe this book.
    realised = seg["realised_loss_on_defaults_usd"].sum()
    assert np.isclose(realised, EXPECTED_REALISED_LOSS_USD, rtol=1e-6), realised
    assert abs(total_el - realised) / realised < 0.05


def test_segment_pd_ordering_is_real(analytics):
    # Risk must price monotonically: the worst grade fold defaults most.
    # This is a property of the real data, not of the code — if LendingClub
    # ever re-graded, this test is the tripwire.
    seg = analytics.compute_segment_expected_loss().set_index("segment")
    assert (seg.loc["SUBPRIME", "observed_pd_pct"]
            > seg.loc["NEAR_PRIME", "observed_pd_pct"]
            > seg.loc["PRIME", "observed_pd_pct"])
    assert seg.loc["PRIME", "observed_pd_pct"] > 0


def test_vintage_rates_are_bounded_and_lagged(analytics):
    vint = analytics.compute_vintage_default_rates()
    assert len(vint) == 12  # issue years 2007..2018
    assert vint["observed_pd_pct"].between(0, 100).all()
    # LAG(): every vintage after the first has a cohort-over-cohort move.
    assert vint["pd_change_vs_prev_vintage_pp"].isna().sum() == 1
    assert pd.isna(vint["pd_change_vs_prev_vintage_pp"].iloc[0])


def test_delinquency_mix_sums_to_100(analytics):
    mix = analytics.compute_delinquency_mix()
    assert np.isclose(mix["loan_share_pct"].sum(), 100.0, atol=0.05)
    assert np.isclose(mix["ead_share_pct"].sum(), 100.0, atol=0.05)
    default_row = mix[mix["delinquency_bucket"] == "4_DEFAULT"]
    assert len(default_row) == 1
    # 9,703 defaults / 50,000 loans = 19.41%
    assert np.isclose(default_row["loan_share_pct"].iloc[0], 19.41, atol=0.05)
