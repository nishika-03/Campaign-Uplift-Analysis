"""Charts for the campaign uplift analysis."""
from pathlib import Path
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
TYPE_COLOURS = {"Type A": "#257de0", "Type B": "#f47230", "Type C": "#00b894"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT,
                     "axes.labelcolor": TEXT2, "xtick.color": TEXT2, "ytick.color": TEXT,
                     "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False})

score = pd.read_csv(OUT / "campaign_scorecard.csv")
ci = pd.read_csv(OUT / "did_confidence_intervals.csv")

def title(fig, text, sub=None):
    fig.text(0.015, 0.97, text, ha="left", va="top", fontsize=12, fontweight="bold")
    if sub:
        fig.text(0.015, 0.03, sub, ha="left", va="bottom", fontsize=8.5, color=TEXT2)

# 1. Conversion gap before vs during
before, during = score.pre_conversion_gap_pp.mean() * 100, score.conversion_gap_pp.mean() * 100
fig, ax = plt.subplots(figsize=(9, 3.4))
labels, vals = ["Gap during campaign", "Gap already there before"], [during, before]
bars = ax.barh(labels, vals, color="#257de0", height=0.5)
for b, v in zip(bars, vals):
    ax.text(v + 0.4, b.get_y() + b.get_height() / 2, f"{v:.1f} pp", va="center", color=TEXT)
ax.set_xlim(0, 32); ax.tick_params(axis="y", length=0)
ax.set_xlabel("Targeted minus non-targeted households buying promoted products (pp)")
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
title(fig, "Most of the 'conversion uplift' existed before the campaigns started",
      f"Average across {len(score)} campaigns. Only ~{during - before:.1f} pp of the gap appears during the campaign itself.")
fig.subplots_adjust(left=0.25, right=0.97, top=0.85, bottom=0.3)
fig.savefig(OUT / "01_conversion_gap.png", dpi=200); plt.close(fig)

# 2. Forest plot of DiD uplift with 95% CI
ci = ci.sort_values("did").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(8, 6.5))
for i, r in ci.iterrows():
    col = TYPE_COLOURS[r.campaign_type]
    ax.plot([r.ci_low, r.ci_high], [i, i], color=col, lw=2, solid_capstyle="round")
    ax.plot(r.did, i, "o", ms=8, color=col, markeredgecolor="white", markeredgewidth=2)
ax.set_yticks(range(len(ci)))
ax.set_yticklabels([f"Campaign {c}" + (" *" if s else "") for c, s in zip(ci.campaign_id, ci.significant_5pct)])
ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
ax.axvline(0, color=TEXT2, lw=1); ax.set_xlim(-2.0, 2.0)
ax.set_xlabel("Change in weekly spend on promoted products per household, targeted vs control ($)")
ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
for t, c in TYPE_COLOURS.items():
    ax.plot([], [], "o", color=c, ms=8, label=t)
ax.legend(loc="lower right", frameon=False)
title(fig, "Only 2 of 19 campaigns show a statistically clear effect on spend",
      "Difference-in-differences: 4 weeks before vs campaign period. Lines = 95% confidence intervals. * = significant at 5%.")
fig.subplots_adjust(left=0.17, right=0.97, top=0.92, bottom=0.14)
fig.savefig(OUT / "02_spend_uplift_forest.png", dpi=200); plt.close(fig)

# 3. Redemption rate by campaign type
ts = pd.read_csv(OUT / "type_summary.csv").sort_values("campaign_type")
fig, ax = plt.subplots(figsize=(6.5, 3.6))
bars = ax.bar(ts.campaign_type, ts.redemption_rate * 100, color=[TYPE_COLOURS[t] for t in ts.campaign_type], width=0.5)
for b, v in zip(bars, ts.redemption_rate * 100):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.4, f"{v:.1f}%", ha="center", color=TEXT)
ax.set_ylabel("Households redeeming (%)"); ax.set_ylim(0, 20)
ax.tick_params(axis="x", length=0, labelcolor=TEXT)
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
title(fig, "Type A campaigns get over twice the redemption rate",
      "Share of targeted households redeeming at least one campaign coupon during the campaign.")
fig.subplots_adjust(left=0.13, right=0.97, top=0.85, bottom=0.2)
fig.savefig(OUT / "03_redemption_by_type.png", dpi=200); plt.close(fig)
print("charts saved")
