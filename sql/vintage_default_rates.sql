-- Credit Risk Portfolio Analytics: Vintage Default Rates (by origination year)
-- Author: Wembley Emmanuel Ibarra Tepato (github.com/Wembley003)
--
-- Gold layer over loans_silver. A vintage is a birth cohort: loans issued in
-- the same year faced the same underwriting standards and the same macro
-- weather at birth, so their default rates are comparable the way survival
-- curves of same-age cohorts are comparable. LAG() over the ordered
-- vintages gives the cohort-over-cohort move in percentage points.
--
-- Honest caveat: these are "so far" rates, not lifetime rates. The file is
-- a single snapshot, so recent vintages (2017-2018) are right-censored —
-- their loans have had less time to default — and read low. The 2007
-- vintage has only 22 loans; treat its rate as noisy.

SELECT
    origination_cohort AS vintage_year,
    COUNT(*) AS loans,
    SUM(is_default) AS defaults,
    ROUND(SUM(ead_usd), 2) AS vintage_ead_usd,
    ROUND(100.0 * AVG(is_default), 2) AS observed_pd_pct,
    ROUND(
        100.0 * AVG(is_default)
        - 100.0 * LAG(AVG(is_default)) OVER (ORDER BY origination_cohort),
        2
    ) AS pd_change_vs_prev_vintage_pp
FROM loans_silver
GROUP BY origination_cohort
ORDER BY origination_cohort;
