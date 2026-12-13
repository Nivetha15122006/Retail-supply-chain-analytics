# Retail Supply Chain Analytics — Margin & Delivery Risk Intelligence

An end-to-end **ETL, AutoML, and Power BI Star-Schema** analytics pipeline built on the DataCo Supply Chain dataset. It transforms raw order and shipment records into predictive **late-delivery SLA risk scores** and **profit-margin anomaly detection**, ready for interactive reporting in Power BI Desktop.

## Key Capabilities

- **Automated ETL & Feature Engineering (`1_etl_cleaning.py`)**: Cleans raw DataCo records, aligns the timeline (`+8` years to `2023–2026`), and engineers operational features (`Delay_Days`, `Discount_Depth_Ratio`, `Is_On_Time`, `Is_Loss_Order`, `Order_Month`, `Is_Weekend_Order`, and `Market_Region_Key`).
- **Dual-Task AutoML with FLAML (`2_automl_training.py`)**:
  - **Classification (`Late_delivery_risk`)**: Evaluates `LGBM`, `RF`, and `EXTRA_TREE` using ROC-AUC optimization and assigns `ML_Delay_Risk_Pct` and `ML_Risk_Tier` (`Low Risk`, `Medium Risk`, `High Risk`).
  - **Regression (`Order Profit Per Order`)**: Predicts `ML_Expected_Profit`, calculates `Profit_Variance`, and flags margin anomalies (`Is_Profit_Anomaly` when `Profit_Variance < -50`).
- **Power BI Star Schema Export (`3_export_powerbi_schema.py`)**: Outputs normalized dimension, fact, and AutoML explainability CSVs consumed by `Supply_Chain_Margin_Intelligence.pbix`.
- **New-Order Batch Scoring (`4_predict_new_orders.py`)**: Scores incoming orders from Excel (`new_orders_input.xlsx`) or CSV (`new_orders_input.csv`) using saved champion models, updates `Dim_Date.csv`, and upserts predictions into `Fact_Supply_Chain_Orders.csv` for one-click Power BI refresh.

## Pipeline & Data Summary

- **Volume**: 180,519 order-item records across 65,752 unique orders (`2023-01-01` to `2026-01-31`), 118 products, and 69 market-region-segment combinations.
- **Operational Baseline**: 54.83% late-delivery rate, 33,784 loss-making order items, and 22,140 flagged profit anomalies.
- **Winning Classifier (`LGBM`)**:
  - Best Validation ROC-AUC: `0.7483` (vs. `EXTRA_TREE` `0.7405`, `RF` `0.7353`)
  - Test Accuracy: `69.91%` | Test F1: `67.08%`
  - Top Feature Importances: `Order Item Discount Rate` (`22.85%`), `Order_Month` (`22.03%`), `Sales` (`21.70%`), `Order Region` (`10.46%`), `Customer Segment` (`8.12%`)

## Project Structure

```text
Retail Supply Chain Analytics/
├── 1_etl_cleaning.py                       # Raw CSV cleaning & feature engineering -> staging_data/
├── 2_automl_training.py                    # FLAML AutoML classification & regression training/scoring
├── 3_export_powerbi_schema.py              # Star-schema CSV generator -> powerbi_star_schema/
├── 4_predict_new_orders.py                 # Batch scoring for new Excel/CSV orders
├── Supply_Chain_Margin_Intelligence.pbix   # Power BI Desktop dashboard
├── requirements.txt                        # Python dependencies
├── Retail dataset/
│   ├── DescriptionDataCoSupplyChain.csv    # Data dictionary
│   └── DataCoSupplyChainDataset.csv        # Raw dataset (not tracked in Git; ~96 MB)
├── staging_data/                           # Generated parquet & .pkl models (ignored in Git)
└── powerbi_star_schema/
    ├── AutoML_Model_Performance.csv        # Classifier leaderboard & feature importances
    ├── Dim_Date.csv                        # Date dimension table
    ├── Dim_Market_Region.csv               # Market-Region-Segment dimension table
    ├── Dim_Product.csv                     # Product dimension table
    └── Fact_Supply_Chain_Orders.csv        # Generated fact table (ignored in Git; ~27.5 MB)
```

## Setup & Usage

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Place Raw Dataset

Download the DataCo Supply Chain dataset (`DataCoSupplyChainDataset.csv`) and place it inside `Retail dataset/` (large raw CSVs and generated staging/fact outputs are excluded in `.gitignore`).

### 3. Run the Pipeline

```bash
python 1_etl_cleaning.py
python 2_automl_training.py
python 3_export_powerbi_schema.py
```

### 4. Score New Orders (Optional)

Run the batch scorer to generate a sample `new_orders_input.xlsx` template (or score your own `new_orders_input.xlsx` / `new_orders_input.csv`) and update the Power BI star schema:

```bash
python 4_predict_new_orders.py
```

Then open `Supply_Chain_Margin_Intelligence.pbix` in **Power BI Desktop** and click **Refresh** to load the updated tables.
