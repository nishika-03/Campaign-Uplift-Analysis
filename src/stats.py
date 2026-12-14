"""Household-level DiD with 95% confidence intervals (Welch), per campaign."""
import sys
from pathlib import Path
import duckdb, numpy as np, pandas as pd
from scipy import stats

DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
con = duckdb.connect()
for name in ["transactions", "campaigns", "campaign_descriptions", "coupons", "coupon_redemptions"]:
    con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{DATA / (name + '.parquet')}')")
con.execute((ROOT / "sql" / "campaign_uplift.sql").read_text())
hh = con.execute("""
    SELECT s.*, e.campaign_type, e.campaign_days
    FROM hh_spend s JOIN eligible_campaigns e USING (campaign_id)""").df()
hh["change"] = hh.during_spend / (hh.campaign_days / 7) - hh.pre_spend / 4

rows = []
for cid, g in hh.groupby("campaign_id"):
    t, c = g[g.treated].change, g[~g.treated].change
    diff = t.mean() - c.mean()
    se = np.sqrt(t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c))
    dof = se**4 / ((t.var(ddof=1) / len(t))**2 / (len(t) - 1) + (c.var(ddof=1) / len(c))**2 / (len(c) - 1))
    q = stats.t.ppf(0.975, dof)
    p = stats.ttest_ind(t, c, equal_var=False).pvalue
    rows.append(dict(campaign_id=cid, campaign_type=g.campaign_type.iloc[0], reach=len(t),
                     did=diff, ci_low=diff - q * se, ci_high=diff + q * se, p_value=p))
res = pd.DataFrame(rows).sort_values("did", ascending=False)
res["significant_5pct"] = res.p_value < 0.05
res.to_csv(OUT / "did_confidence_intervals.csv", index=False)
print(res.round(3).to_string(index=False))

score = con.execute("SELECT * FROM campaign_scorecard").df()
score.to_csv(OUT / "campaign_scorecard.csv", index=False)
con.execute("SELECT * FROM type_summary").df().to_csv(OUT / "type_summary.csv", index=False)
print("\nmean conversion gap during:", round(score.conversion_gap_pp.mean(), 3),
      "| mean gap BEFORE campaign:", round(score.pre_conversion_gap_pp.mean(), 3))
print("sum est incremental:", round(score.est_incremental_sales.sum(), 1),
      "| sum reach:", score.reach.sum(), "| campaigns:", len(score))
