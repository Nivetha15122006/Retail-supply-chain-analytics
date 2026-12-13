import os
import numpy as np
import pandas as pd

INPUT_CSV = os.path.join("Retail dataset", "DataCoSupplyChainDataset.csv")
STAGING_DIR = "staging_data"
os.makedirs(STAGING_DIR, exist_ok=True)


def run_etl():
    print("[Step 1/3] Loading and cleaning raw DataCo supply chain records...")
    df = pd.read_csv(INPUT_CSV, encoding="latin-1")

    # Parse dates and align historical benchmark timeline (+8 years) to current 2025-2026 operations
    raw_dt = pd.to_datetime(df["order date (DateOrders)"], errors="coerce")
    df = df[raw_dt.notna()].copy()
    df["order_dt"] = raw_dt[raw_dt.notna()] + pd.DateOffset(years=8)
    df["Date_Key"] = df["order_dt"].dt.strftime("%Y%m%d").astype(int)

    # Engineer domain features for AutoML
    df["Order_Month"] = df["order_dt"].dt.month
    df["Order_DayOfWeek"] = df["order_dt"].dt.dayofweek
    df["Is_Weekend_Order"] = (df["Order_DayOfWeek"] >= 5).astype(int)
    df["Discount_Depth_Ratio"] = (df["Order Item Discount"] / df["Sales"].replace(0, np.nan)).fillna(0)
    df["Delay_Days"] = df["Days for shipping (real)"] - df["Days for shipment (scheduled)"]
    df["Is_On_Time"] = (df["Late_delivery_risk"] == 0).astype(int)
    df["Is_Loss_Order"] = (df["Order Profit Per Order"] < 0).astype(int)

    # Create composite surrogate key for Market-Region-Segment
    df["Market_Region_Key"] = (
        df["Market"].astype(str) + "_" + df["Order Region"].astype(str) + "_" + df["Customer Segment"].astype(str)
    )

    clean_path = os.path.join(STAGING_DIR, "cleaned_orders.parquet")
    df.to_parquet(clean_path, index=False)
    print(f"   -> Saved {len(df):,} cleaned records to {clean_path}")


if __name__ == "__main__":
    run_etl()