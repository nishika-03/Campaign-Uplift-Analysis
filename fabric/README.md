# Microsoft Fabric version: Lakehouse → Notebook → Power BI

This folder rebuilds the campaign uplift analysis on Microsoft Fabric. Raw files go into a **Lakehouse**, a **PySpark notebook** turns them into Delta tables, and a **Power BI report** reads those tables through Direct Lake.

```
Lakehouse Files/raw (Parquet)
        │  campaign_uplift_fabric.ipynb (PySpark + Spark SQL)
        ▼
Lakehouse Tables (Delta): dim_campaign · fact_weekly_sales · campaign_scorecard · campaign_type_summary
        │  Direct Lake semantic model + powerbi_measures.dax
        ▼
Power BI report: campaign scorecard, conversion gap before vs during, uplift by campaign
```

## Steps (about 1 hour)

1. **Start a free Fabric trial.** Sign in at [app.fabric.microsoft.com](https://app.fabric.microsoft.com) with a Microsoft account. Then click your profile picture → **Start trial**.
2. **Create a workspace.** Go to **Workspaces → New workspace** and name it `Campaign Uplift`.
3. **Create a Lakehouse.** In the workspace, go to **New item → Lakehouse** and name it `retail_lakehouse`.
4. **Upload the data.** In the Lakehouse, right-click **Files → New subfolder** and name it `raw`. Then right-click `raw` → **Upload → Upload files**, and upload the five Parquet files:
   - `transactions.parquet`
   - `campaigns.parquet`
   - `campaign_descriptions.parquet`
   - `coupons.parquet`
   - `coupon_redemptions.parquet`

   To create them, run `python src/get_data.py` from the repo root.
5. **Import the notebook.** In the workspace, go to **Import → Notebook → From this computer** and choose `campaign_uplift_fabric.ipynb`. Open it, then click **Lakehouses → Add** and attach `retail_lakehouse`.
6. **Run it.** Click **Run all**. The last cell should show **19 campaigns**, an average conversion gap of **26.8 pp** during the campaigns, **24.0 pp** before them, and total estimated incremental sales of about **−2,935**.
7. **Build the semantic model.** In the Lakehouse, go to **New semantic model** and select the four tables. Create a relationship from `dim_campaign[campaign_id]` to `campaign_scorecard[campaign_id]`. Then add the measures from `powerbi_measures.dax`.
8. **Build the report** (**New report**). Suggested visuals:
   - **Cards:** Households Reached, Redemption Rate, Est. Incremental Sales.
   - **Clustered bar:** Conversion Gap Before (pp) vs Conversion Gap During (pp).
   - **Bar chart:** Avg Weekly Uplift per Household by campaign_id, coloured by campaign_type.
   - **Line chart:** Total Sales by fact_weekly_sales[week].
   - **Slicer:** campaign_type.
9. **Save the report** as `Campaign Uplift Report`, then take a screenshot and add it to this folder.

## Notes
- The notebook uses Spark SQL that matches the DuckDB analysis in `sql/campaign_uplift.sql`. It was tested on local Spark and gives the same results.
- `RAW = "Files/raw"` at the top of the notebook is the only path. Change it if you upload the data somewhere else.
