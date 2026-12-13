import os
import pandas as pd

STAGING_DIR = "staging_data"
OUTPUT_DIR = "powerbi_star_schema"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def export_star_schema():
    print("[Step 3/3] Building 5 Star-Schema & AutoML Explainability tables for Power BI...")
    df = pd.read_parquet(os.path.join(STAGING_DIR, "scored_orders.parquet"))
    insights_df = pd.read_parquet(os.path.join(STAGING_DIR, "automl_insights.parquet"))

    # 1. Dim_Product
    dim_product = (
        df[["Product Card Id", "Product Name", "Category Id", "Category Name", "Department Name", "Product Price"]]
        .drop_duplicates(subset=["Product Card Id"])
        .rename(columns={
            "Product Card Id": "Product_ID",
            "Product Name": "Product_Name",
            "Category Id": "Category_ID",
            "Category Name": "Category_Name",
            "Department Name": "Department_Name",
            "Product Price": "Unit_List_Price",
        })
    )

    # 2. Dim_Market_Region
    dim_market = (
        df[["Market_Region_Key", "Market", "Order Region", "Order Country", "Customer Segment"]]
        .drop_duplicates(subset=["Market_Region_Key"])
        .rename(columns={
            "Order Region": "Order_Region",
            "Order Country": "Order_Country",
            "Customer Segment": "Customer_Segment",
        })
    )

    # 3. Dim_Date
    unique_dates = pd.DataFrame({"Date": pd.Series(df["order_dt"].dt.date.unique()).sort_values()})
    unique_dates["Date"] = pd.to_datetime(unique_dates["Date"])
    dim_date = pd.DataFrame({
        "Date_Key": unique_dates["Date"].dt.strftime("%Y%m%d").astype(int),
        "Full_Date": unique_dates["Date"].dt.strftime("%Y-%m-%d"),
        "Year": unique_dates["Date"].dt.year,
        "Quarter": "Q" + unique_dates["Date"].dt.quarter.astype(str),
        "Month_Num": unique_dates["Date"].dt.month,
        "Month_Name": unique_dates["Date"].dt.strftime("%b"),
        "Year_Month": unique_dates["Date"].dt.strftime("%Y-%m"),
    })

    # 4. Fact_Supply_Chain_Orders
    fact_orders = pd.DataFrame({
        "Order_Item_ID": df["Order Item Id"],
        "Order_ID": df["Order Id"],
        "Date_Key": df["Date_Key"],
        "Product_ID": df["Product Card Id"],
        "Market_Region_Key": df["Market_Region_Key"],
        "Shipping_Mode": df["Shipping Mode"],
        "Delivery_Status": df["Delivery Status"],
        "Scheduled_Days": df["Days for shipment (scheduled)"],
        "Actual_Days": df["Days for shipping (real)"],
        "Delay_Days": df["Delay_Days"],
        "Is_On_Time": df["Is_On_Time"],
        "Late_Flag": df["Late_delivery_risk"].astype(int),
        "Order_Qty": df["Order Item Quantity"],
        "Gross_Sales": df["Sales"].round(2),
        "Discount_Amount": df["Order Item Discount"].round(2),
        "Discount_Rate": df["Order Item Discount Rate"].round(4),
        "Net_Profit": df["Order Profit Per Order"].round(2),
        "Is_Loss_Order": df["Is_Loss_Order"],
        "ML_Delay_Risk_Pct": df["ML_Delay_Risk_Pct"],
        "ML_Risk_Tier": df["ML_Risk_Tier"],
        "ML_Expected_Profit": df["ML_Expected_Profit"],
        "Profit_Variance": df["Profit_Variance"],
        "Is_Profit_Anomaly": df["Is_Profit_Anomaly"],
    })

    # Save all 5 tables for Power BI Desktop
    dim_product.to_csv(os.path.join(OUTPUT_DIR, "Dim_Product.csv"), index=False)
    dim_market.to_csv(os.path.join(OUTPUT_DIR, "Dim_Market_Region.csv"), index=False)
    dim_date.to_csv(os.path.join(OUTPUT_DIR, "Dim_Date.csv"), index=False)
    fact_orders.to_csv(os.path.join(OUTPUT_DIR, "Fact_Supply_Chain_Orders.csv"), index=False)
    insights_df.to_csv(os.path.join(OUTPUT_DIR, "AutoML_Model_Performance.csv"), index=False)

    print("   -> Exported 5 Star-Schema & AutoML CSV tables to ./powerbi_star_schema/")


if __name__ == "__main__":
    export_star_schema()