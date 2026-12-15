# Did the coupon campaigns actually work? Campaign uplift analysis on retail data

**Question:** a retailer ran 27 coupon campaigns in 2017. Targeted households look far more likely to buy the promoted products, but how much of that is the campaign, and what should the retailer do next?

**Data:** dunnhumby *The Complete Journey*: 1.47 million transactions from 2,469 households over one year, plus campaign targeting, coupons and redemptions. The data is loaded through the open-source [`completejourney`](https://github.com/bradleyboehmke/completejourney) package. It is not stored in this repo.

**Tools:** SQL (DuckDB, Spark SQL), Python (pandas, PySpark, SciPy), Matplotlib, Microsoft Fabric and Power BI.

---

## Headline findings

**1. The usual "conversion uplift" is mostly selection, not campaign effect.**
During campaigns, 55.9% of targeted households bought a promoted product, against 29.1% of non-targeted households. That looks like a 27-point uplift. But the same gap was already about **24 points in the 4 weeks before each campaign started**. Only about **2.7 points** of it appears during the campaign itself. The retailer targets its most loyal shoppers, who were going to buy anyway.

![Conversion gap](outputs/01_conversion_gap.png)

**2. Measured properly, most campaigns show no clear effect on spend.**
I used difference-in-differences: the change in weekly spend on promoted products from before to during the campaign, for targeted households, minus the same change for everyone else. Only **2 of 19 campaigns** show a statistically clear effect at the 5% level, and they point in opposite directions:
- Campaign 3 is positive, but it reached only 12 households.
- Campaign 7 is slightly negative.

The largest campaigns (Type A, about 1,100 households each) swing from +$0.78 to −$0.75 per household per week, with wide confidence intervals.

![Spend uplift](outputs/02_spend_uplift_forest.png)

**3. High redemption does not mean incremental sales.**
Type A campaigns get more than twice the redemption rate of Types B and C (16.6% vs about 7%). Even so, their combined estimated incremental sales are not positive. Coupons are often redeemed on purchases that would have happened anyway.

![Redemption by type](outputs/03_redemption_by_type.png)

## Recommendations

1. **Stop reporting targeted vs non-targeted conversion as campaign success.** Most of that gap existed before the campaigns, so it overstates impact.
2. **Build a random holdout group into every campaign.** Hold back about 10% of the households who would have been targeted. This is the only reliable way to measure true incremental sales.
3. **Re-test Type A campaigns with a holdout before scaling them.** They have the biggest reach and redemption, but no proven sales uplift.
4. **Prioritise Campaigns 16 and 19 (Type B) for re-testing.** Both have positive point estimates (+$0.17 and +$0.53 per household per week), and Campaign 16 is close to significant (p = 0.07). These are the best candidates to prove an effect with a cleaner test.

## Method

- **Campaigns analysed:** 19 of 27. These are the campaigns whose 4-week pre-period and full run both fall inside the 2017 data window.
- **Treated:** households targeted by the campaign. **Control:** all other active households.
- **Outcome:** spend on the products covered by that campaign's coupons, normalised to spend per household per week.
- **Uplift:** difference-in-differences (DiD), using household-level changes, with Welch 95% confidence intervals and p-values.
- **Estimated incremental sales:** DiD × campaign weeks × households reached.

## Limitations

- **Targeting isn't random.** DiD removes stable differences between the groups, but it can't remove differences in trends. For example, loyal shoppers may react more to seasonal events like Christmas.
- **Campaigns overlap.** Some "control" households were being targeted by other campaigns at the same time.
- **Only promoted products are measured.** Knock-on effects on other products ("halo" effects) aren't measured.
- **The pre-period is short.** Using 4 weeks can make the baseline noisy.
- **Currency:** values are in US dollars, because the data comes from a US retailer.

## Microsoft Fabric version

The `fabric/` folder rebuilds the pipeline on Microsoft Fabric. The raw Parquet files go into a Lakehouse. A PySpark notebook (`fabric/campaign_uplift_fabric.ipynb`) writes Delta tables, and a Direct Lake Power BI report uses the measures in `fabric/powerbi_measures.dax`. See [fabric/README.md](fabric/README.md) for the steps.

## How to run

```bash
pip install -r requirements.txt
python src/get_data.py          # downloads the data into ./data
python src/stats.py data        # runs sql/campaign_uplift.sql and the significance tests
python src/charts.py            # builds the charts in ./outputs
```

## Repo structure

```
sql/campaign_uplift.sql   core analysis in SQL (eligibility, treated/control, DiD scorecard)
src/get_data.py           data download and conversion to Parquet
src/stats.py              runs the SQL, household-level DiD with 95% CIs
src/charts.py             charts
outputs/                  scorecards (CSV) and charts (PNG)
fabric/                   Microsoft Fabric notebook (PySpark), Power BI DAX measures, setup guide
```
