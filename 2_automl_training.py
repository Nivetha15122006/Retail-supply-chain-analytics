import os
import warnings
import joblib
import numpy as np
import pandas as pd
from flaml import AutoML
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, r2_score, roc_auc_score
from sklearn.model_selection import train_test_split

warnings.filterwarnings("ignore")

STAGING_DIR = "staging_data"
CLEAN_PATH = os.path.join(STAGING_DIR, "cleaned_orders.parquet")


def run_automl():
    print("[Step 2/3] Loading cleaned dataset for AutoML training...")
    df = pd.read_parquet(CLEAN_PATH)

    cat_cols = ["Shipping Mode", "Market", "Order Region", "Customer Segment", "Department Name"]
    num_cols = [
        "Days for shipment (scheduled)",
        "Order Item Quantity",
        "Order Item Discount Rate",
        "Sales",
        "Order_Month",
        "Is_Weekend_Order",
    ]
    features = cat_cols + num_cols

    X = df[features].copy()
    for col in cat_cols:
        X[col] = X[col].astype("category")

    # ---------------------------------------------------------
    # Task A: AutoML Classification (Late Delivery SLA Risk)
    # ---------------------------------------------------------
    print("   -> Running FLAML AutoML Classification (Late Delivery Risk)...")
    y_cls = df["Late_delivery_risk"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(X, y_cls, test_size=0.20, random_state=42, stratify=y_cls)

    automl_cls = AutoML()
    automl_cls.fit(
        X_train=X_train,
        y_train=y_train,
        task="classification",
        metric="roc_auc",
        time_budget=45,
        estimator_list=["lgbm", "rf", "extra_tree"],
        seed=42,
        verbose=0,
    )

    cls_preds = automl_cls.predict(X_test)
    cls_probs = automl_cls.predict_proba(X_test)[:, 1]
    best_cls_name = automl_cls.best_estimator
    cls_auc = roc_auc_score(y_test, cls_probs)
    cls_acc = accuracy_score(y_test, cls_preds)
    cls_f1 = f1_score(y_test, cls_preds)

    print(f"      Winning Classifier: {best_cls_name.upper()} | ROC-AUC: {cls_auc:.3f} | Accuracy: {cls_acc:.3f}")

    # Score full dataset
    df["ML_Delay_Risk_Pct"] = np.round(automl_cls.predict_proba(X)[:, 1] * 100, 1)
    df["ML_Risk_Tier"] = pd.cut(
        df["ML_Delay_Risk_Pct"],
        bins=[-1, 40, 70, 101],
        labels=["Low Risk", "Medium Risk", "High Risk"],
    )

    # ---------------------------------------------------------
    # Task B: AutoML Regression (Expected Order Profit)
    # ---------------------------------------------------------
    print("   -> Running FLAML AutoML Regression (Expected Profit & Anomaly Detection)...")
    y_reg = df["Order Profit Per Order"].astype(float)
    Xr_train, Xr_test, yr_train, yr_test = train_test_split(X, y_reg, test_size=0.20, random_state=42)

    automl_reg = AutoML()
    automl_reg.fit(
        X_train=Xr_train,
        y_train=yr_train,
        task="regression",
        metric="r2",
        time_budget=45,
        estimator_list=["lgbm", "rf", "extra_tree"],
        seed=42,
        verbose=0,
    )

    reg_preds = automl_reg.predict(Xr_test)
    best_reg_name = automl_reg.best_estimator
    reg_r2 = r2_score(yr_test, reg_preds)
    reg_mae = mean_absolute_error(yr_test, reg_preds)

    print(f"      Winning Regressor:  {best_reg_name.upper()} | R2: {reg_r2:.3f} | MAE: ${reg_mae:.2f}")

    df["ML_Expected_Profit"] = np.round(automl_reg.predict(X), 2)
    df["Profit_Variance"] = np.round(df["Order Profit Per Order"] - df["ML_Expected_Profit"], 2)
    df["Is_Profit_Anomaly"] = (df["Profit_Variance"] < -50).astype(int)

    # ---------------------------------------------------------
    # Extract AutoML Leaderboard & Feature Importance for Power BI
    # ---------------------------------------------------------
    insights = []
    for est, loss in automl_cls.best_loss_per_estimator.items():
        if loss is not None and not np.isinf(loss):
            insights.append({
                "Record_Type": "AutoML_Classifier_Leaderboard",
                "Estimator_Name": est.upper(),
                "Feature_Name": "All Features",
                "Best_Validation_AUC": round(1.0 - float(loss), 4),
                "Test_Accuracy_Pct": round(cls_acc * 100, 2) if est == best_cls_name else np.nan,
                "Test_F1_Pct": round(cls_f1 * 100, 2) if est == best_cls_name else np.nan,
                "Feature_Importance_Pct": np.nan,
            })

    raw_imp = automl_cls.feature_importances_
    if raw_imp is not None:
        imp_pct = (raw_imp / raw_imp.sum()) * 100
        for feat, val in zip(features, imp_pct):
            insights.append({
                "Record_Type": "Feature_Importance",
                "Estimator_Name": best_cls_name.upper(),
                "Feature_Name": feat,
                "Best_Validation_AUC": np.nan,
                "Test_Accuracy_Pct": np.nan,
                "Test_F1_Pct": np.nan,
                "Feature_Importance_Pct": round(float(val), 2),
            })

    pd.DataFrame(insights).to_parquet(os.path.join(STAGING_DIR, "automl_insights.parquet"), index=False)
    df.to_parquet(os.path.join(STAGING_DIR, "scored_orders.parquet"), index=False)
    joblib.dump(automl_cls, os.path.join(STAGING_DIR, "champion_classifier.pkl"))
    joblib.dump(automl_reg, os.path.join(STAGING_DIR, "champion_regressor.pkl"))
    print("   -> Saved AutoML scored dataset & trained models to staging_data/")


if __name__ == "__main__":
    run_automl()