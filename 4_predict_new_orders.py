import os
import joblib
import numpy as np
import pandas as pd

STAGING_DIR = "staging_data"
OUTPUT_DIR = "powerbi_star_schema"
EXCEL_INPUT = "new_orders_input.xlsx"
CSV_INPUT = "new_orders_input.csv"


def create_sample_excel():
    """Creates a clean Excel input template for business users."""
    sample = pd.DataFrame([
        {
            "Order_ID": 999001,
            "Order_Item_ID": 9990011,
            "Order_Date": "2026-11-27",
            "Product_ID": 1360,
            "Market": "LATAM",
            "Order Region": "Central America",
            "Customer Segment": "Consumer",
            "Department Name": "Fan Shop",
            "Shipping Mode": "First Class",
            "Days for shipment (scheduled)": 1,
            "Order Item Quantity": 2,
            "Order Item Discount Rate": 0.20,
            "Sales": 450.00,
            "Net_Profit": -35.00,
        },
        {
            "Order_ID": 999002,
            "Order_Item_ID": 9990021,
            "Order_Date": "2026-11-27",
            "Product_ID": 1360,
            "Market": "Europe",
            "Order Region": "Western Europe",
            "Customer Segment": "Corporate",
            "Department Name": "Apparel",
            "Shipping Mode": "Standard Class",
            "Days for shipment (scheduled)": 4,
            "Order Item Quantity": 1,
            "Order Item Discount Rate": 0.05,
            "Sales": 220.00,
            "Net_Profit": 48.00,
        },
    ])
    sample.to_excel(EXCEL_INPUT, index=False)
    print(f"Created Excel user input template: {EXCEL_INPUT}")


def load_user_file():
    if os.path.exists(EXCEL_INPUT):
        print(f"Reading Excel user input: {EXCEL_INPUT}...")
        return pd.read_excel(EXCEL_INPUT)
    elif os.path.exists(CSV_INPUT):
        print(f"Reading CSV user input: {CSV_INPUT}...")
        return pd.read_csv(CSV_INPUT)
    else:
        create_sample_excel()
        return pd.read_excel(EXCEL_INPUT)


def score_user_orders():
    new_df = load_user_file()
    dt = pd.to_datetime(new_df["Order_Date"])
    new_df["Order_Month"] = dt.dt.month
    new_df["Is_Weekend_Order"] = (dt.dt.dayofweek >= 5).astype(int)

    cat_cols = ["Shipping Mode", "Market", "Order Region", "Customer Segment", "Department Name"]
    num_cols = [
        "Days for shipment (scheduled)",
        "Order Item Quantity",
        "Order Item Discount Rate",
        "Sales",
        "Order_Month",
        "Is_Weekend_Order",
    ]
    X_new = new_df[cat_cols + num_cols].copy()
    for col in cat_cols:
        X_new[col] = X_new[col].astype("category")

    # Load saved AutoML champion models
    clf = joblib.load(os.path.join(STAGING_DIR, "champion_classifier.pkl"))
    reg = joblib.load(os.path.join(STAGING_DIR, "champion_regressor.pkl"))

    risk_pct = np.round(clf.predict_proba(X_new)[:, 1] * 100, 1)
    exp_profit = np.round(reg.predict(X_new), 2)
    date_keys = dt.dt.strftime("%Y%m%d").astype(int)
    market_keys = new_df["Market"] + "_" + new_df["Order Region"] + "_" + new_df["Customer Segment"]

    formatted = pd.DataFrame({
        "Order_Item_ID": new_df["Order_Item_ID"],
        "Order_ID": new_df["Order_ID"],
        "Date_Key": date_keys,
        "Product_ID": new_df["Product_ID"],
        "Market_Region_Key": market_keys,
        "Shipping_Mode": new_df["Shipping Mode"],
        "Delivery_Status": "Pending Dispatch",
        "Scheduled_Days": new_df["Days for shipment (scheduled)"],
        "Actual_Days": np.nan,
        "Delay_Days": 0,
        "Is_On_Time": 1,
        "Late_Flag": 0,
        "Order_Qty": new_df["Order Item Quantity"],
        "Gross_Sales": new_df["Sales"],
        "Discount_Amount": np.round(new_df["Sales"] * new_df["Order Item Discount Rate"], 2),
        "Discount_Rate": new_df["Order Item Discount Rate"],
        "Net_Profit": new_df["Net_Profit"],
        "Is_Loss_Order": (new_df["Net_Profit"] < 0).astype(int),
        "ML_Delay_Risk_Pct": risk_pct,
        "ML_Risk_Tier": pd.cut(risk_pct, bins=[-1, 40, 70, 101], labels=["Low Risk", "Medium Risk", "High Risk"]),
        "ML_Expected_Profit": exp_profit,
        "Profit_Variance": np.round(new_df["Net_Profit"] - exp_profit, 2),
        "Is_Profit_Anomaly": ((new_df["Net_Profit"] - exp_profit) < -50).astype(int),
    })

    # Ensure new dates exist in Dim_Date so Power BI Star Schema stays intact
    dim_date_path = os.path.join(OUTPUT_DIR, "Dim_Date.csv")
    dim_date = pd.read_csv(dim_date_path)
    new_dates = pd.DataFrame({
        "Date_Key": date_keys,
        "Full_Date": dt.dt.strftime("%Y-%m-%d"),
        "Year": dt.dt.year,
        "Quarter": "Q" + dt.dt.quarter.astype(str),
        "Month_Num": dt.dt.month,
        "Month_Name": dt.dt.strftime("%b"),
        "Year_Month": dt.dt.strftime("%Y-%m"),
    }).drop_duplicates(subset=["Date_Key"])
    dim_date = pd.concat([dim_date, new_dates], ignore_index=True).drop_duplicates(subset=["Date_Key"])
    dim_date.to_csv(dim_date_path, index=False)

    # Append scored user orders to Fact_Supply_Chain_Orders.csv
    fact_path = os.path.join(OUTPUT_DIR, "Fact_Supply_Chain_Orders.csv")
    fact_df = pd.read_csv(fact_path)
    fact_df = fact_df[~fact_df["Order_Item_ID"].isin(formatted["Order_Item_ID"])]
    updated_fact = pd.concat([fact_df, formatted], ignore_index=True)
    updated_fact.to_csv(fact_path, index=False)

    print("\nAutoML Predictions for Uploaded Excel Orders:")
    print(formatted[["Order_ID", "Shipping_Mode", "ML_Delay_Risk_Pct", "ML_Risk_Tier", "ML_Expected_Profit"]])
    print("\nSaved to Power BI Star Schema! Click 'Refresh' in Power BI Desktop.")


if __name__ == "__main__":
    score_user_orders()