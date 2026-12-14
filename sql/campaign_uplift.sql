-- Campaign uplift analysis: dunnhumby "The Complete Journey" (2017)
-- Engine: DuckDB. Tables are loaded from Parquet by src/run_analysis.py.
-- Design: for each campaign, compare households targeted by the campaign
-- ("treated") with all other active households ("control"), on spend in the
-- campaign's coupon products, in the 4 weeks before the campaign ("pre")
-- and during the campaign. Uplift = difference-in-differences (DiD).

-- 1. Campaigns whose 4-week pre-period and full run sit inside the 2017 data window
CREATE OR REPLACE TABLE eligible_campaigns AS
SELECT campaign_id,
       campaign_type,
       start_date,
       end_date,
       start_date - INTERVAL 28 DAY                     AS pre_start,
       datediff('day', start_date, end_date) + 1        AS campaign_days
FROM campaign_descriptions
WHERE start_date - INTERVAL 28 DAY >= DATE '2017-01-01'
  AND end_date <= DATE '2017-12-31';

-- 2. Products promoted by each campaign's coupons
CREATE OR REPLACE TABLE campaign_products AS
SELECT DISTINCT campaign_id, product_id FROM coupons;

-- 3. Every active household, flagged treated/control for each eligible campaign
CREATE OR REPLACE TABLE hh_campaign AS
SELECT e.campaign_id,
       h.household_id,
       (c.household_id IS NOT NULL) AS treated
FROM eligible_campaigns e
CROSS JOIN (SELECT DISTINCT household_id FROM transactions) h
LEFT JOIN campaigns c
       ON c.campaign_id = e.campaign_id AND c.household_id = h.household_id;

-- 4. Spend on the campaign's coupon products, pre-period and during, per household
CREATE OR REPLACE TABLE hh_spend AS
SELECT hc.campaign_id,
       hc.household_id,
       hc.treated,
       COALESCE(SUM(CASE WHEN t.transaction_timestamp::DATE >= e.pre_start
                          AND t.transaction_timestamp::DATE <  e.start_date
                         THEN t.sales_value END), 0)                         AS pre_spend,
       COALESCE(SUM(CASE WHEN t.transaction_timestamp::DATE BETWEEN e.start_date AND e.end_date
                         THEN t.sales_value END), 0)                         AS during_spend,
       MAX(CASE WHEN t.transaction_timestamp::DATE >= e.pre_start
                 AND t.transaction_timestamp::DATE <  e.start_date
                THEN 1 ELSE 0 END)                                           AS bought_pre,
       MAX(CASE WHEN t.transaction_timestamp::DATE BETWEEN e.start_date AND e.end_date
                THEN 1 ELSE 0 END)                                           AS bought_during
FROM hh_campaign hc
JOIN eligible_campaigns e USING (campaign_id)
LEFT JOIN (
      SELECT t.household_id, t.product_id, t.sales_value, t.transaction_timestamp, cp.campaign_id
      FROM transactions t
      JOIN campaign_products cp USING (product_id)
) t ON t.household_id = hc.household_id AND t.campaign_id = hc.campaign_id
GROUP BY 1, 2, 3;

-- 5. Coupon redemptions during the campaign (targeted households only)
CREATE OR REPLACE TABLE redemptions AS
SELECT r.campaign_id, COUNT(DISTINCT r.household_id) AS redeeming_households
FROM coupon_redemptions r
JOIN eligible_campaigns e USING (campaign_id)
WHERE r.redemption_date BETWEEN e.start_date AND e.end_date
GROUP BY 1;

-- 6. Campaign scorecard: reach, conversion, weekly spend and DiD uplift
CREATE OR REPLACE TABLE campaign_scorecard AS
WITH g AS (
  SELECT s.campaign_id, s.treated,
         COUNT(*)                                   AS households,
         AVG(s.bought_pre)                          AS pre_conversion_rate,
         AVG(s.bought_during)                       AS conversion_rate,
         AVG(s.pre_spend / 4.0)                     AS pre_weekly_spend,
         AVG(s.during_spend / (e.campaign_days / 7.0)) AS during_weekly_spend
  FROM hh_spend s JOIN eligible_campaigns e USING (campaign_id)
  GROUP BY 1, 2
)
SELECT e.campaign_id,
       e.campaign_type,
       e.start_date,
       e.end_date,
       e.campaign_days,
       t.households                                           AS reach,
       COALESCE(r.redeeming_households, 0)                    AS redeeming_households,
       COALESCE(r.redeeming_households, 0) / t.households     AS redemption_rate,
       t.conversion_rate                                      AS treated_conversion,
       c.conversion_rate                                      AS control_conversion,
       t.conversion_rate - c.conversion_rate                  AS conversion_gap_pp,
       t.pre_conversion_rate - c.pre_conversion_rate          AS pre_conversion_gap_pp,
       t.pre_weekly_spend    AS treated_pre,  t.during_weekly_spend AS treated_during,
       c.pre_weekly_spend    AS control_pre,  c.during_weekly_spend AS control_during,
       (t.during_weekly_spend - t.pre_weekly_spend)
         - (c.during_weekly_spend - c.pre_weekly_spend)       AS did_weekly_uplift_per_hh,
       ((t.during_weekly_spend - t.pre_weekly_spend)
         - (c.during_weekly_spend - c.pre_weekly_spend))
         * (e.campaign_days / 7.0) * t.households             AS est_incremental_sales
FROM eligible_campaigns e
JOIN g t ON t.campaign_id = e.campaign_id AND t.treated
JOIN g c ON c.campaign_id = e.campaign_id AND NOT c.treated
LEFT JOIN redemptions r ON r.campaign_id = e.campaign_id
ORDER BY est_incremental_sales DESC;

-- 7. Roll-up by campaign type
CREATE OR REPLACE TABLE type_summary AS
SELECT campaign_type,
       COUNT(*)                                    AS campaigns,
       SUM(reach)                                  AS total_reach,
       SUM(redeeming_households) / SUM(reach)      AS redemption_rate,
       AVG(conversion_gap_pp)                      AS avg_conversion_gap_pp,
       AVG(did_weekly_uplift_per_hh)               AS avg_did_weekly_uplift_per_hh,
       SUM(est_incremental_sales)                  AS est_incremental_sales,
       SUM(est_incremental_sales) / SUM(reach)     AS incremental_sales_per_reached_hh
FROM campaign_scorecard
GROUP BY 1
ORDER BY incremental_sales_per_reached_hh DESC;
