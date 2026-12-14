"""Download The Complete Journey data and save it as Parquet in ./data.

Source: the `completejourney` R package by Bradley Boehmke, which packages
dunnhumby's "The Complete Journey" dataset. The data is not stored in this repo.
"""
import subprocess, sys
from pathlib import Path
import pyreadr

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
DATA.mkdir(exist_ok=True)
if not RAW.exists():
    subprocess.run(["git", "clone", "--depth", "1",
                    "https://github.com/bradleyboehmke/completejourney.git", str(RAW)], check=True)
src = RAW / "data"
for name in ["campaigns", "campaign_descriptions", "coupons", "coupon_redemptions"]:
    list(pyreadr.read_r(str(src / f"{name}.rda")).values())[0].to_parquet(DATA / f"{name}.parquet")
list(pyreadr.read_r(str(src / "transactions.rds")).values())[0].to_parquet(DATA / "transactions.parquet")
print("Data saved to", DATA)
