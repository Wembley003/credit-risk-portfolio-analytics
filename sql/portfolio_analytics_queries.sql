-- Credit Risk Portfolio Analytics: Expected Loss by Segment (EL = PD x LGD x EAD)
-- Author: Wembley Emmanuel Ibarra Tepato (github.com/Wembley003)
--
-- Gold layer over loans_silver (one row per real LendingClub loan).
-- PD is the OBSERVED default share of the segment; LGD is the EAD-weighted
-- realised loss on the segment's defaulted loans (funded minus paid, over
-- funded). No assumed rates anywhere: the 3% / 35% assumptions of the old
-- synthetic version are gone.
-- The window function SUM() OVER () gives each segment's share of total EL,
-- so the concentration of loss is visible next to the loss itself.

SELECT
    segment,
    COUNT(*) AS active_loans,
    ROUND(SUM(ead_usd), 2) AS total_ead_usd,
    ROUND(100.0 * AVG(is_default), 2) AS observed_pd_pct,
    ROUND(
        100.0 * SUM(CASE WHEN is_default = 1 THEN realised_loss_usd ELSE 0 END)
              / NULLIF(SUM(CASE WHEN is_default = 1 THEN ead_usd ELSE 0 END), 0),
        2
    ) AS observed_lgd_pct,
    ROUND(
        SUM(ead_usd) * AVG(is_default)
        * SUM(CASE WHEN is_default = 1 THEN realised_loss_usd ELSE 0 END)
        / NULLIF(SUM(CASE WHEN is_default = 1 THEN ead_usd ELSE 0 END), 0),
        2
    ) AS expected_loss_usd,
    ROUND(
        SUM(CASE WHEN is_default = 1 THEN realised_loss_usd ELSE 0 END), 2
    ) AS realised_loss_on_defaults_usd,
    ROUND(
        100.0 * (
            SUM(ead_usd) * AVG(is_default)
            * SUM(CASE WHEN is_default = 1 THEN realised_loss_usd ELSE 0 END)
            / NULLIF(SUM(CASE WHEN is_default = 1 THEN ead_usd ELSE 0 END), 0)
        ) / SUM(
            SUM(ead_usd) * AVG(is_default)
            * SUM(CASE WHEN is_default = 1 THEN realised_loss_usd ELSE 0 END)
            / NULLIF(SUM(CASE WHEN is_default = 1 THEN ead_usd ELSE 0 END), 0)
        ) OVER (),
        2
    ) AS share_of_total_el_pct
FROM loans_silver
GROUP BY segment
ORDER BY total_ead_usd DESC;
