<div align="center">

# 📦 Retail Supply Chain Analytics & Margin Intelligence
### *End-to-End ETL, FLAML AutoML Risk & Profit Anomaly Engine with Power BI Star-Schema Visualization*

[![Python](https://img.shields.io/badge/Python-3-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Pandas](https://img.shields.io/badge/Pandas-2.3.3-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org)
[![FLAML](https://img.shields.io/badge/AutoML-FLAML%202.8-0078D4?style=for-the-badge)](#)
[![LightGBM](https://img.shields.io/badge/Champion%20Model-LightGBM-02569B?style=for-the-badge)](#)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-1.7.2-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org)
[![PyArrow](https://img.shields.io/badge/Storage-Parquet%20%7C%20PyArrow-0A9EDC?style=for-the-badge)](#)
[![Power BI](https://img.shields.io/badge/Visualization-Power%20BI%20Desktop-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](https://powerbi.microsoft.com)

<p align="center">
  <b>A modular, production-style Supply Chain Analytics pipeline that transforms 180K+ DataCo order records into AutoML late-delivery risk scores, expected profit benchmarks, and an interactive 3-page Power BI Star-Schema dashboard.</b>
</p>

[Executive Summary](#-executive-summary--problem-formulation) • [Key Features](#-key-features) • [Architecture](#-system-architecture) • [4-Step Pipeline](#-4-step-analytics--automl-pipeline) • [Power BI Dashboard](#-power-bi-dashboard-walkthrough) • [Star Schema & Metrics](#-star-schema--automl-metrics) • [Quickstart](#-quickstart--local-deployment)

---

</div>

## 📌 Executive Summary & Problem Formulation

Retail supply chains frequently lose margin from two compounding operational blind spots:
1. **Unpredicted SLA Slippage**: In the DataCo dataset (**180,519** order-item records across **65,752** orders), **54.83%** of shipments miss their scheduled delivery window (`Late_Flag = 1`).
2. **Hidden Margin Erosion**: **33,784** order items operate at a net loss (`Is_Loss_Order = 1`), and **22,140** records exhibit severe negative profit variance against expected pricing/discount dynamics (`Profit_Variance < -50`).
3. **Disconnected Analytics & BI**: Static spreadsheets make it hard for operations teams to score incoming orders and refresh executive dashboards seamlessly.

**Retail Supply Chain Analytics & Margin Intelligence** solves this with a 4-stage Python + **FLAML AutoML** pipeline that exports a clean **5-table Star Schema** directly into **Power BI Desktop** (`Supply_Chain_Margin_Intelligence.pbix`), complete with Excel/CSV batch scoring for new orders.

---

## 🚀 Key Features

* **Automated ETL & Feature Engineering**: Cleans raw DataCo order records, aligns dates by `+8` years (`2023-01-01` to `2026-01-31`), and engineers domain signals (`Delay_Days`, `Discount_Depth_Ratio`, `Is_On_Time`, `Is_Loss_Order`, `Order_Month`, `Is_Weekend_Order`, and `Market_Region_Key`).
* **Dual-Task FLAML AutoML**: Competes `LGBM`, `RF`, and `EXTRA_TREE` across both **classification** (late-delivery SLA risk) and **regression** (expected order profit) using an 80/20 split and 45-second budgets per task.
* **Risk Tiering & Profit Anomaly Detection**: Assigns `ML_Delay_Risk_Pct` and `ML_Risk_Tier` (`Low Risk`, `Medium Risk`, `High Risk`) while flagging margin leaks via `Profit_Variance` and `Is_Profit_Anomaly`.
* **5-Table Power BI Star Schema**: Separates facts, dimensions (`Dim_Product`, `Dim_Market_Region`, `Dim_Date`), and AutoML explainability (`AutoML_Model_Performance`) for fast DAX aggregation and cross-filtering in Power BI.
* **Interactive 3-Page Power BI Dashboard**: Visualizes executive KPIs, AutoML delivery risk distributions, and margin/feature-importance explainability inside `Supply_Chain_Margin_Intelligence.pbix`.
* **Batch Scoring for New Orders**: Reads `new_orders_input.xlsx` or `new_orders_input.csv` (or auto-generates a sample Excel template), scores orders with saved `.pkl` champion models, updates `Dim_Date.csv`, and upserts rows into `Fact_Supply_Chain_Orders.csv` for one-click Power BI refresh.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A["Raw DataCo CSV (DataCoSupplyChainDataset.csv)"] --> B["Step 1: ETL & Feature Engineering (1_etl_cleaning.py)"]
    B --> C["staging_data/cleaned_orders.parquet"]

    C --> D["Step 2: FLAML AutoML Training & Scoring (2_automl_training.py)"]
    D --> D1["Classifier: Late_delivery_risk (LGBM / RF / ExtraTree)"]
    D --> D2["Regressor: Order Profit Per Order"]
    D1 --> E["staging_data/champion_classifier.pkl & automl_insights.parquet"]
    D2 --> F["staging_data/champion_regressor.pkl & scored_orders.parquet"]

    E --> G["Step 3: Power BI Star Schema Export (3_export_powerbi_schema.py)"]
    F --> G
    G --> H["powerbi_star_schema/ (5 Star-Schema & AutoML CSVs)"]

    N["New Orders (new_orders_input.xlsx / .csv)"] --> S["Step 4: Batch Scoring (4_predict_new_orders.py)"]
    E -.-> S
    F -.-> S
    S --> H

    H --> P["Power BI Desktop (Supply_Chain_Margin_Intelligence.pbix)"]
```

---

## 🔬 4-Step Analytics & AutoML Pipeline

1. **Step 1 — ETL & Feature Engineering (`1_etl_cleaning.py`)**
   * Loads `Retail dataset/DataCoSupplyChainDataset.csv` (`latin-1` encoding) and parses `order date (DateOrders)`.
   * Shifts historical dates by `+8` years to align with `2023–2026` operations and generates integer `Date_Key` (`%Y%m%d`).
   * Engineers `Order_Month`, `Order_DayOfWeek`, `Is_Weekend_Order`, `Discount_Depth_Ratio`, `Delay_Days`, `Is_On_Time`, `Is_Loss_Order`, and `Market_Region_Key`, saving to `staging_data/cleaned_orders.parquet`.

2. **Step 2 — Dual-Task AutoML Training (`2_automl_training.py`)**
   * Uses **11 features**: 5 categorical (`Shipping Mode`, `Market`, `Order Region`, `Customer Segment`, `Department Name`) and 6 numerical (`Days for shipment (scheduled)`, `Order Item Quantity`, `Order Item Discount Rate`, `Sales`, `Order_Month`, `Is_Weekend_Order`).
   * **Task A (Classification)**: Optimizes `roc_auc` on `Late_delivery_risk`, produces `ML_Delay_Risk_Pct` and `ML_Risk_Tier`, and logs the model leaderboard + feature importances to `automl_insights.parquet`.
   * **Task B (Regression)**: Optimizes `r2` on `Order Profit Per Order`, computes `ML_Expected_Profit` and `Profit_Variance`, and flags `Is_Profit_Anomaly` where `Profit_Variance < -50`.
   * Persists `scored_orders.parquet`, `champion_classifier.pkl`, and `champion_regressor.pkl`.

3. **Step 3 — Power BI Star Schema Export (`3_export_powerbi_schema.py`)**
   * Transforms `scored_orders.parquet` and `automl_insights.parquet` into a clean 5-table model inside `powerbi_star_schema/` for Power BI Desktop.

4. **Step 4 — New-Order Batch Inference (`4_predict_new_orders.py`)**
   * Reads `new_orders_input.xlsx` or `new_orders_input.csv` (automatically creating a 2-row sample Excel template if missing).
   * Loads `champion_classifier.pkl` and `champion_regressor.pkl` to predict delay risk and expected profit, updates `Dim_Date.csv`, and deduplicates/appends scored rows by `Order_Item_ID` into `Fact_Supply_Chain_Orders.csv`.

---

## 📊 Power BI Dashboard Walkthrough

All analytics feed into **`Supply_Chain_Margin_Intelligence.pbix`**, organized into three interactive report pages:

* **Page 1 — `Executive Overview`**
  * High-level operational KPI cards (`cardVisual` × 5) summarizing sales, profit, and delivery performance.
  * Time-series and comparative breakdown using a **Line & Clustered Column Combo Chart** and **Clustered Bar Chart**.
* **Page 2 — `AutoML Delivery Risk`**
  * Visualizes predicted SLA risk tiers (`Low Risk`, `Medium Risk`, `High Risk`) via a **Donut Chart**, **Clustered Column Chart**, and a detailed **Order Risk Table** (`tableEx`) for drill-down investigation.
* **Page 3 — `Margin & Explainability`**
  * Highlights expected vs. actual profit anomalies via a **Scatter Chart** alongside an **LGBM Feature Importance** **Clustered Bar Chart** powered by `AutoML_Model_Performance.csv`.

---

## ⭐ Star Schema & AutoML Metrics

### Power BI Star Schema (`powerbi_star_schema/`)

| Table | Role | Scope / Observed Volume |
| :--- | :--- | :--- |
| `Fact_Supply_Chain_Orders.csv` | Central Fact Table | **180,519** order items across **65,752** orders (sales, discount, delay, ML risk & profit anomaly flags) |
| `Dim_Product.csv` | Product Dimension | **118** unique products (`Product_ID`, `Category_Name`, `Department_Name`, `Unit_List_Price`) |
| `Dim_Market_Region.csv` | Geography & Segment Dim | **69** `Market_Region_Key` combinations (`Market`, `Order_Region`, `Order_Country`, `Customer_Segment`) |
| `Dim_Date.csv` | Calendar Dimension | Daily calendar from `2023-01-01` to `2026-01-31` (`Date_Key`, `Year`, `Quarter`, `Month_Name`, `Year_Month`) |
| `AutoML_Model_Performance.csv` | Model Explainability | Classifier leaderboard (`LGBM`, `RF`, `EXTRA_TREE`) and feature importance percentages |

### AutoML Classifier Benchmark (`Late_delivery_risk`)

| Estimator | Best Validation ROC-AUC | Test Accuracy | Test F1 |
| :--- | :---: | :---: | :---: |
| **LGBM (Champion)** | **0.7483** | **69.91%** | **67.08%** |
| `EXTRA_TREE` | 0.7405 | — | — |
| `RF` | 0.7353 | — | — |

**Top LGBM Feature Importances:** `Order Item Discount Rate` (`22.85%`) • `Order_Month` (`22.03%`) • `Sales` (`21.70%`) • `Order Region` (`10.46%`) • `Customer Segment` (`8.12%`)

---

## 📂 Project Repository Structure

```text
.
├── 1_etl_cleaning.py                       # Step 1: Raw CSV cleaning & feature engineering -> staging_data/
├── 2_automl_training.py                    # Step 2: FLAML AutoML classification & regression training/scoring
├── 3_export_powerbi_schema.py              # Step 3: 5-table Star Schema export -> powerbi_star_schema/
├── 4_predict_new_orders.py                 # Step 4: Batch scoring for new Excel/CSV orders
├── Supply_Chain_Margin_Intelligence.pbix   # 3-page Power BI Desktop dashboard
├── requirements.txt                        # Python dependencies
├── .gitignore                              # Excludes raw ~95 MB CSVs, staging_data/, and Fact table
├── README.md                               # Project documentation
├── Retail dataset/
│   ├── DescriptionDataCoSupplyChain.csv    # Dataset field dictionary
│   └── DataCoSupplyChainDataset.csv        # Raw dataset (download locally; excluded from Git)
├── staging_data/                           # Generated parquet & .pkl models (excluded from Git)
└── powerbi_star_schema/
    ├── AutoML_Model_Performance.csv        # Classifier leaderboard & feature importances
    ├── Dim_Date.csv                        # Date dimension table
    ├── Dim_Market_Region.csv               # Market-Region-Segment dimension table
    ├── Dim_Product.csv                     # Product dimension table
    └── Fact_Supply_Chain_Orders.csv        # Generated fact table (excluded from Git; rebuilt by Step 3)
```

---

## ⚡ Quickstart & Local Deployment

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/Nivetha15122006/Retail-supply-chain-analytics.git
cd Retail-supply-chain-analytics

# (Recommended) Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\activate      # Windows PowerShell
# source venv/bin/activate    # Linux / macOS

# Install dependencies
pip install -r requirements.txt
```

### 2. Add the Raw Dataset
Place `DataCoSupplyChainDataset.csv` inside the `Retail dataset/` folder (excluded from Git due to its ~96 MB file size).

### 3. Run the 3-Step Pipeline
```bash
python 1_etl_cleaning.py
python 2_automl_training.py
python 3_export_powerbi_schema.py
```

### 4. Score New Orders & Refresh Power BI (Optional)
```bash
python 4_predict_new_orders.py
```
Open **`Supply_Chain_Margin_Intelligence.pbix`** in **Power BI Desktop** and click **Refresh** to visualize the newly generated Star Schema and batch predictions.

---

## 💻 Built By

**Nivetha G** — M.Sc. AI & ML, Coimbatore Institute of Technology

* **GitHub**: [@Nivetha15122006](https://github.com/Nivetha15122006)
