"""
Advanced ML Pipeline — KMRL Predictive Maintenance
Three components:
  1. Failure Prediction  — XGBoost on 90-day time-series with rolling/lag features
  2. Remaining Useful Life (RUL) — days until next IBL event per rake
  3. Smart Score Integration — ML risk penalty feeds directly into optimizer
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import joblib
import warnings
warnings.filterwarnings("ignore")

from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.metrics import (classification_report, confusion_matrix,
                              ConfusionMatrixDisplay, roc_curve, auc,
                              precision_recall_curve, average_precision_score)

np.random.seed(42)

# ---------------------------------------------------------------------------
# 1. Load 90-day fleet history
# ---------------------------------------------------------------------------
history = pd.read_csv("data/fleet_history.csv").sort_values(["train_id", "day"]).reset_index(drop=True)
print(f"Fleet history loaded: {len(history)} rows | "
      f"Failure rate: {history['failure_tomorrow'].mean():.1%}")

# ---------------------------------------------------------------------------
# 2. Feature Engineering — rolling windows + lag features
# ---------------------------------------------------------------------------
def engineer_features(df):
    df = df.copy().sort_values(["train_id", "day"])

    grp = df.groupby("train_id")

    # Rolling 3-day averages (trend)
    df["km_roll3"]        = grp["km_today"].transform(lambda x: x.rolling(3, min_periods=1).mean())
    df["jobs_roll3"]      = grp["critical_jobs"].transform(lambda x: x.rolling(3, min_periods=1).sum())
    df["fitness_roll3"]   = grp["fitness_ok"].transform(lambda x: x.rolling(3, min_periods=1).mean())
    df["clean_roll3"]     = grp["clean_flag"].transform(lambda x: x.rolling(3, min_periods=1).mean())

    # Rolling 7-day averages (medium-term degradation)
    df["km_roll7"]        = grp["km_today"].transform(lambda x: x.rolling(7, min_periods=1).mean())
    df["jobs_roll7"]      = grp["critical_jobs"].transform(lambda x: x.rolling(7, min_periods=1).sum())

    # Lag features (yesterday's state)
    df["km_lag1"]         = grp["cumulative_km"].shift(1)
    df["jobs_lag1"]       = grp["critical_jobs"].shift(1)
    df["fitness_lag1"]    = grp["fitness_ok"].shift(1)
    df["bogie_lag1"]      = grp["bogie_km"].shift(1)

    # Rate of change
    df["km_delta"]        = grp["cumulative_km"].diff().fillna(0)
    df["bogie_delta"]     = grp["bogie_km"].diff().fillna(0)

    # Wear indicators
    df["bogie_pct"]       = (df["bogie_km"] / 10000).clip(0, 1)   # 10000 km overhaul interval
    df["brake_pct"]       = (1 - df["brake_km_remaining"] / 4000).clip(0, 1)

    return df.dropna()

history = engineer_features(history)
print(f"After feature engineering: {len(history)} rows")

FEATURES = [
    "fitness_ok", "critical_jobs", "open_jobs",
    "km_today", "cumulative_km", "bogie_km", "brake_km_remaining",
    "clean_flag", "brand_priority",
    "km_roll3", "jobs_roll3", "fitness_roll3", "clean_roll3",
    "km_roll7", "jobs_roll7",
    "km_lag1", "jobs_lag1", "fitness_lag1", "bogie_lag1",
    "km_delta", "bogie_delta",
    "bogie_pct", "brake_pct",
]

TARGET = "failure_tomorrow"

# ---------------------------------------------------------------------------
# 3. Temporal train/test split — NEVER shuffle time-series data
#    Train on days 0-71 (80%), test on days 72-89 (20%)
# ---------------------------------------------------------------------------
SPLIT_DAY  = int(history["day"].max() * 0.8)
train_data = history[history["day"] <= SPLIT_DAY]
test_data  = history[history["day"] >  SPLIT_DAY]

X_train, y_train = train_data[FEATURES], train_data[TARGET]
X_test,  y_test  = test_data[FEATURES],  test_data[TARGET]

print(f"\nTemporal split — Train: {len(X_train)} rows (days 0-{SPLIT_DAY}) | "
      f"Test: {len(X_test)} rows (days {SPLIT_DAY+1}-{history['day'].max()})")
print(f"Train failure rate: {y_train.mean():.1%} | Test failure rate: {y_test.mean():.1%}")

# ---------------------------------------------------------------------------
# 4. Train and compare three models
# ---------------------------------------------------------------------------
models = {
    "XGBoost": XGBClassifier(
        n_estimators=200, max_depth=5, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        use_label_encoder=False, eval_metric="logloss",
        random_state=42, verbosity=0,
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=200, max_depth=8, min_samples_leaf=5,
        random_state=42, n_jobs=-1,
    ),
    "Logistic Regression": Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=1000, C=0.5, random_state=42)),
    ]),
}

print("\n--- Model Comparison (temporal hold-out) ---")
results = {}
for name, model in models.items():
    model.fit(X_train, y_train)
    y_pred  = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]
    ap      = average_precision_score(y_test, y_proba)
    fpr, tpr, _ = roc_curve(y_test, y_proba)
    roc_auc_val = auc(fpr, tpr)
    results[name] = {
        "model": model, "y_pred": y_pred, "y_proba": y_proba,
        "auc": roc_auc_val, "ap": ap, "fpr": fpr, "tpr": tpr,
    }
    print(f"  {name:<22}  AUC={roc_auc_val:.3f}  AP={ap:.3f}")

# Best model = highest AUC
best_name  = max(results, key=lambda k: results[k]["auc"])
best_model = results[best_name]["model"]
print(f"\nBest model: {best_name} (AUC={results[best_name]['auc']:.3f})")

print(f"\n--- Classification Report ({best_name}) ---")
print(classification_report(y_test, results[best_name]["y_pred"],
                             target_names=["No Failure", "Failure"],
                             labels=[0, 1]))

# ---------------------------------------------------------------------------
# 5. Predict on the LATEST day for each rake (today's risk)
# ---------------------------------------------------------------------------
latest = history.sort_values("day").groupby("train_id").last().reset_index()
X_today = latest[FEATURES]

latest["risk_probability"] = best_model.predict_proba(X_today)[:, 1].round(3)
latest["risk_label"]       = latest["risk_probability"].apply(
    lambda p: "HIGH" if p >= 0.65 else ("MEDIUM" if p >= 0.35 else "LOW")
)
latest["ml_penalty"]       = (latest["risk_probability"] * 100).round(2)

# ---------------------------------------------------------------------------
# 6. Remaining Useful Life (RUL) estimation
#    RUL = estimated days until next IBL event
#    Method: for each rake, find the next day where failure_tomorrow=1
#    and compute days remaining. For rakes with no future failure, use
#    a regression estimate based on bogie wear rate.
# ---------------------------------------------------------------------------
def estimate_rul(df):
    """
    For each rake on each day, RUL = days until next failure event.
    Uses actual labels in history; for the latest day uses wear-based projection.
    """
    rul_rows = []
    for train_id, grp in df.groupby("train_id"):
        grp = grp.sort_values("day").reset_index(drop=True)
        failure_days = grp[grp["failure_tomorrow"] == 1]["day"].tolist()

        for i, row in grp.iterrows():
            future_failures = [d for d in failure_days if d > row["day"]]
            if future_failures:
                rul = future_failures[0] - row["day"]
            else:
                # Wear-based projection: estimate days until bogie overhaul
                bogie_remaining = max(0, 10000 - row["bogie_km"])
                daily_km        = max(1, row["km_roll7"] if row["km_roll7"] > 0 else row["km_today"])
                rul             = int(bogie_remaining / daily_km)
            rul_rows.append({"train_id": train_id, "day": row["day"], "rul_days": min(rul, 90)})

    return pd.DataFrame(rul_rows)

rul_df   = estimate_rul(history)
rul_today = rul_df.sort_values("day").groupby("train_id").last().reset_index()[["train_id", "rul_days"]]
latest   = latest.merge(rul_today, on="train_id", how="left")

print("\n--- RUL Estimates (today) ---")
print(latest[["train_code", "risk_probability", "risk_label", "rul_days",
              "bogie_km", "brake_km_remaining"]].to_string(index=False))

# ---------------------------------------------------------------------------
# 7. Feature importance
# ---------------------------------------------------------------------------
if hasattr(best_model, "feature_importances_"):
    importances = pd.Series(best_model.feature_importances_, index=FEATURES).sort_values(ascending=False)
else:
    importances = pd.Series(
        np.abs(best_model.named_steps["clf"].coef_[0]),
        index=FEATURES
    ).sort_values(ascending=False)

print("\n--- Top 10 Feature Importances ---")
print(importances.head(10).round(4).to_string())

# ---------------------------------------------------------------------------
# 8. Save outputs
# ---------------------------------------------------------------------------
export_cols = ["train_id", "train_code", "depot", "day", "date",
               "fitness_ok", "critical_jobs", "open_jobs",
               "km_today", "cumulative_km", "bogie_km", "brake_km_remaining",
               "clean_flag", "brand_priority",
               "failure_tomorrow", "risk_probability", "risk_label",
               "ml_penalty", "rul_days"]

# Full history with predictions (for time-series chart in dashboard)
history_with_risk = history.merge(
    rul_df, on=["train_id", "day"], how="left"
)
history_with_risk["risk_probability"] = best_model.predict_proba(history_with_risk[FEATURES])[:, 1].round(3)
history_with_risk["risk_label"]       = history_with_risk["risk_probability"].apply(
    lambda p: "HIGH" if p >= 0.65 else ("MEDIUM" if p >= 0.35 else "LOW")
)
history_with_risk.to_csv("data/fleet_risk_history.csv", index=False)

# Today's predictions (used by optimizer and dashboard)
today_export = latest[["train_id", "train_code", "fitness_ok", "critical_jobs", "open_jobs",
                        "km_today", "cumulative_km", "clean_flag", "brand_priority",
                        "risk_probability", "risk_label", "ml_penalty", "rul_days"]]
today_export = today_export.copy()
today_export["failure_risk"]    = (today_export["risk_probability"] >= 0.65).astype(int)
today_export["predicted_risk"]  = today_export["failure_risk"]
today_export.to_csv("data/ml_predictions.csv", index=False)

joblib.dump(best_model, "data/risk_model.pkl")
joblib.dump({"features": FEATURES, "best_model_name": best_name}, "data/model_meta.pkl")

print(f"\nSaved: ml_predictions.csv, fleet_risk_history.csv, risk_model.pkl")

# ---------------------------------------------------------------------------
# 9. Visualisations — 6-panel dashboard
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(20, 14))
gs  = gridspec.GridSpec(3, 3, figure=fig, hspace=0.5, wspace=0.35)
fig.suptitle("KMRL Advanced ML Pipeline — Predictive Maintenance", fontsize=14, fontweight="bold")

# Panel 1: Risk probability per rake (today)
ax1 = fig.add_subplot(gs[0, :2])
colors = latest["risk_label"].map({"HIGH": "#dc3545", "MEDIUM": "#ffc107", "LOW": "#28a745"})
ax1.bar(latest["train_code"], latest["risk_probability"], color=colors)
ax1.axhline(0.65, color="#dc3545", linestyle="--", lw=1, label="High threshold")
ax1.axhline(0.35, color="#ffc107", linestyle="--", lw=1, label="Medium threshold")
ax1.set_title(f"Failure Risk Probability — Today ({best_name})")
ax1.set_xlabel("Rake"); ax1.set_ylabel("Risk Probability")
ax1.tick_params(axis="x", rotation=90); ax1.legend(fontsize=8)

# Panel 2: RUL per rake
ax2 = fig.add_subplot(gs[0, 2])
rul_colors = latest["rul_days"].apply(lambda d: "#dc3545" if d < 7 else ("#ffc107" if d < 20 else "#28a745"))
ax2.barh(latest["train_code"], latest["rul_days"], color=rul_colors)
ax2.axvline(7,  color="#dc3545", linestyle="--", lw=1, label="Critical (<7d)")
ax2.axvline(20, color="#ffc107", linestyle="--", lw=1, label="Warning (<20d)")
ax2.set_title("Remaining Useful Life (days)")
ax2.set_xlabel("Days until next IBL"); ax2.legend(fontsize=7); ax2.invert_yaxis()

# Panel 3: ROC curves for all models
ax3 = fig.add_subplot(gs[1, 0])
for name, res in results.items():
    ax3.plot(res["fpr"], res["tpr"], lw=2, label=f"{name} (AUC={res['auc']:.3f})")
ax3.plot([0, 1], [0, 1], "k--", lw=1)
ax3.set_title("ROC Curves — Model Comparison")
ax3.set_xlabel("FPR"); ax3.set_ylabel("TPR"); ax3.legend(fontsize=7)

# Panel 4: Confusion matrix (best model)
ax4 = fig.add_subplot(gs[1, 1])
cm  = confusion_matrix(y_test, results[best_name]["y_pred"])
ConfusionMatrixDisplay(cm, display_labels=["No Failure", "Failure"]).plot(ax=ax4, colorbar=False)
ax4.set_title(f"Confusion Matrix — {best_name}")

# Panel 5: Feature importance (top 12)
ax5 = fig.add_subplot(gs[1, 2])
importances.head(12).plot(kind="barh", ax=ax5, color="steelblue")
ax5.set_title("Feature Importances (Top 12)")
ax5.set_xlabel("Importance"); ax5.invert_yaxis()

# Panel 6: Risk trend over time for 3 sample rakes
ax6 = fig.add_subplot(gs[2, :])
sample_rakes = [1, 8, 15]
for tid in sample_rakes:
    rake_hist = history_with_risk[history_with_risk["train_id"] == tid]
    code      = rake_hist["train_code"].iloc[0]
    ax6.plot(rake_hist["day"], rake_hist["risk_probability"], label=code, lw=1.5)
ax6.axhline(0.65, color="#dc3545", linestyle="--", lw=1, alpha=0.6)
ax6.axhline(0.35, color="#ffc107", linestyle="--", lw=1, alpha=0.6)
ax6.set_title("Risk Probability Trend — 90-Day History (Sample Rakes)")
ax6.set_xlabel("Day"); ax6.set_ylabel("Risk Probability")
ax6.legend(fontsize=9); ax6.set_xlim(0, history["day"].max())

plt.savefig("data/risk_analysis.png", dpi=150, bbox_inches="tight")
print("Saved: data/risk_analysis.png")
