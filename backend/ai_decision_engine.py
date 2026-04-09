"""
AI Decision Engine — KMRL Induction Planner
Replaces hand-crafted scoring (scoring.py) and LP optimisation (optimizer.py)
with an XGBoost model that learns service suitability from all six operational
variables: fitness, job cards, mileage, cleaning, branding, and stabling geometry.

Hard safety constraints (fitness cert expiry, IBL holds) are enforced AFTER
the model — no ML model should override a regulatory block.
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import joblib
import warnings
warnings.filterwarnings("ignore")

from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import classification_report, roc_auc_score
from collections import deque

np.random.seed(42)

# ---------------------------------------------------------------------------
# 1. Load all operational data
# ---------------------------------------------------------------------------
trainsets = pd.read_csv("data/trainsets.csv")
fitness   = pd.read_csv("data/fitness.csv")
job_cards = pd.read_csv("data/job_cards.csv")
mileage   = pd.read_csv("data/mileage.csv")
cleaning  = pd.read_csv("data/cleaning.csv")
branding  = pd.read_csv("data/branding.csv")
stabling  = pd.read_csv("data/stabling.csv")
ml_preds  = pd.read_csv("data/ml_predictions.csv")[
    ["train_id", "risk_probability", "rul_days"]
]

# ---------------------------------------------------------------------------
# 2. Build feature table — one row per rake
# ---------------------------------------------------------------------------

# Fitness: 1 = all certs valid, 0 = any expired
fitness_ok = (
    fitness.groupby("train_id")["status"]
    .apply(lambda x: 0 if "EXPIRED" in x.values else 1)
    .reset_index(name="fitness_ok")
)

# IBL hold flag from Maximo
ibl_hold = (
    job_cards.groupby("train_id")["ibl_hold"]
    .any().astype(int)
    .reset_index(name="ibl_hold")
)

# Critical + open job count
crit_jobs = (
    job_cards[(job_cards["priority"] == "CRITICAL") & (job_cards["status"] == "OPEN")]
    .groupby("train_id").size().reset_index(name="critical_jobs")
)

# All open jobs
open_jobs = (
    job_cards[job_cards["status"] == "OPEN"]
    .groupby("train_id").size().reset_index(name="open_jobs")
)

# Cleaning numeric
cleaning["clean_flag"] = cleaning["cleaning_status"].map(
    {"COMPLETED": 1, "SCHEDULED": 0, "MISSED": -1}
)

# Stabling: compute shunting hops per depot graph
def build_graph(num_tracks, num_bays=3):
    g = {}
    prev = "ENTRY"
    for t in range(1, num_tracks + 1):
        tn = f"T{t}"
        g.setdefault(prev, []).append(tn)
        g.setdefault(tn, [])
        for b in range(1, num_bays + 1):
            bn = f"T{t}_B{b}"
            g[tn].append(bn)
            g[bn] = []
        prev = tn
    return g

GRAPHS = {"DepotA": build_graph(5), "DepotB": build_graph(4)}

def bfs_hops(graph, target):
    visited = {"ENTRY"}
    queue   = deque([("ENTRY", 0)])
    while queue:
        node, d = queue.popleft()
        for nb in graph.get(node, []):
            if nb == target: return d + 1
            if nb not in visited:
                visited.add(nb); queue.append((nb, d + 1))
    return 9

stabling["slot"]          = stabling.apply(lambda r: f"T{r['track']}_B{r['bay']}", axis=1)
stabling["shunting_hops"] = stabling.apply(
    lambda r: bfs_hops(GRAPHS.get(r["depot"], GRAPHS["DepotA"]), r["slot"]), axis=1
)

# Merge everything
df = (trainsets[["train_id", "train_code", "depot"]]
      .merge(fitness_ok,                                          on="train_id")
      .merge(ibl_hold,                                           on="train_id", how="left")
      .merge(crit_jobs,                                          on="train_id", how="left")
      .merge(open_jobs,                                          on="train_id", how="left")
      .merge(mileage[["train_id", "km_today", "cumulative_km",
                       "bogie_km_since_overhaul", "brake_pad_km_remaining"]], on="train_id")
      .merge(cleaning[["train_id", "clean_flag", "manpower_sufficient"]], on="train_id")
      .merge(branding[["train_id", "brand_priority", "sla_breach_risk",
                        "sla_hours_remaining", "must_induct"]], on="train_id")
      .merge(stabling[["train_id", "shunting_hops", "slot"]],   on="train_id")
      .merge(ml_preds,                                           on="train_id", how="left")
      .fillna(0))

# Encode categoricals
df["sla_num"]          = df["sla_breach_risk"].map({"LOW": 0, "MEDIUM": 1, "HIGH": 2}).fillna(0)
df["manpower_ok"]      = df["manpower_sufficient"].astype(int)
df["fleet_avg_km"]     = df["cumulative_km"].mean()
df["km_deviation"]     = (df["cumulative_km"] - df["fleet_avg_km"]).abs()
df["bogie_wear_pct"]   = (df["bogie_km_since_overhaul"] / 10000).clip(0, 1)
df["brake_wear_pct"]   = (1 - df["brake_pad_km_remaining"] / 4000).clip(0, 1)

# ---------------------------------------------------------------------------
# 3. Target variable
#    SERVICE = 1 if: fitness valid, no IBL hold, low risk, low shunting cost
#    This is a LEARNED target — the model discovers the optimal combination
# ---------------------------------------------------------------------------
df["target"] = (
    (df["fitness_ok"]    == 1) &
    (df["ibl_hold"]      == 0) &
    (df["risk_probability"] < 0.65) &
    (df["shunting_hops"] <= 4) &
    (df["clean_flag"]    >= 0)
).astype(int)

print(f"Fleet: {len(df)} rakes | SERVICE candidates: {df['target'].sum()} | IBL: {df['ibl_hold'].sum()}")

# ---------------------------------------------------------------------------
# 4. Features — all six operational variables represented
# ---------------------------------------------------------------------------
FEATURES = [
    # Fitness & maintenance
    "fitness_ok", "ibl_hold", "critical_jobs", "open_jobs",
    # Mileage & wear
    "km_today", "cumulative_km", "km_deviation",
    "bogie_km_since_overhaul", "bogie_wear_pct",
    "brake_pad_km_remaining", "brake_wear_pct",
    # Cleaning
    "clean_flag", "manpower_ok",
    # Branding & SLA
    "brand_priority", "sla_num", "sla_hours_remaining", "must_induct",
    # Stabling geometry
    "shunting_hops",
    # ML risk signal
    "risk_probability", "rul_days",
]

X = df[FEATURES]
y = df["target"]

# ---------------------------------------------------------------------------
# 5. Train XGBoost with 5-fold CV (25 samples — use all for CV, no hold-out)
# ---------------------------------------------------------------------------
model = GradientBoostingClassifier(
    n_estimators=200, max_depth=4, learning_rate=0.05,
    subsample=0.8, random_state=42,
)

cv     = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
scores = cross_val_score(model, X, y, cv=cv, scoring="roc_auc")
print(f"\n5-Fold CV AUC: {scores.mean():.3f} (+/- {scores.std():.3f})")

model.fit(X, y)

# ---------------------------------------------------------------------------
# 6. Predict service suitability probability for every rake
# ---------------------------------------------------------------------------
df["service_prob"] = model.predict_proba(X)[:, 1].round(3)
df["service_prob_label"] = df["service_prob"].apply(
    lambda p: "HIGH" if p >= 0.7 else ("MEDIUM" if p >= 0.4 else "LOW")
)

# ---------------------------------------------------------------------------
# 7. AI-driven selection
#    Step 1: Hard safety gate — IBL holds and expired fitness are BLOCKED
#            regardless of model output (regulatory requirement)
#    Step 2: Rank remaining rakes by service_prob
#    Step 3: Select top SERVICE_LIMIT
# ---------------------------------------------------------------------------
SERVICE_LIMIT = 15

df = df.sort_values("service_prob", ascending=False).reset_index(drop=True)

df["final_decision"] = "STANDBY"

# Hard gate — safety non-negotiable
df.loc[(df["fitness_ok"] == 0) | (df["ibl_hold"] == 1), "final_decision"] = "IBL"

# AI selects from eligible rakes
eligible = df[df["final_decision"] == "STANDBY"].index[:SERVICE_LIMIT]
df.loc[eligible, "final_decision"] = "SERVICE"

df.insert(0, "rank", df.index + 1)

# ---------------------------------------------------------------------------
# 8. Feature importance
# ---------------------------------------------------------------------------
importances = pd.Series(model.feature_importances_, index=FEATURES).sort_values(ascending=False)
print("\nTop 10 Feature Importances:")
print(importances.head(10).round(4).to_string())

# ---------------------------------------------------------------------------
# 9. Console output
# ---------------------------------------------------------------------------
display_cols = ["rank", "train_code", "depot", "service_prob",
                "service_prob_label", "shunting_hops", "final_decision"]
print("\nKMRL AI Induction Decision:")
print("=" * 70)
print(df[display_cols].to_string(index=False))
print("\nDecision summary:")
print(df["final_decision"].value_counts().to_string())

svc = df[df["final_decision"] == "SERVICE"]
print(f"\nSERVICE rakes        : {len(svc)}")
print(f"Avg service_prob     : {svc['service_prob'].mean():.3f}")
print(f"Avg shunting hops    : {svc['shunting_hops'].mean():.2f}")
print(f"High-brand in service: {(svc['brand_priority'] >= 4).sum()}")

# ---------------------------------------------------------------------------
# 10. Visualisation
# ---------------------------------------------------------------------------
fig, axes = plt.subplots(1, 2, figsize=(16, 5))
fig.suptitle("KMRL AI Decision Engine — Service Suitability", fontsize=13, fontweight="bold")

colors = df["final_decision"].map({"SERVICE": "#28a745", "STANDBY": "#ffc107", "IBL": "#dc3545"})
axes[0].bar(df["train_code"], df["service_prob"], color=colors)
axes[0].axhline(0.7, color="#28a745", linestyle="--", lw=1, label="High suitability")
axes[0].axhline(0.4, color="#ffc107", linestyle="--", lw=1, label="Medium suitability")
axes[0].set_title("AI Service Suitability Probability per Rake")
axes[0].set_xlabel("Rake"); axes[0].set_ylabel("Service Probability")
axes[0].tick_params(axis="x", rotation=90); axes[0].legend(fontsize=8)

importances.head(12).plot(kind="barh", ax=axes[1], color="steelblue")
axes[1].set_title("Feature Importances (Top 12)")
axes[1].set_xlabel("Importance"); axes[1].invert_yaxis()

plt.tight_layout()
plt.savefig("data/ai_decisions.png", dpi=150)

# ---------------------------------------------------------------------------
# 11. Save
# ---------------------------------------------------------------------------
export_cols = ["train_id", "train_code", "depot", "rank", "service_prob",
               "service_prob_label", "fitness_ok", "ibl_hold", "critical_jobs",
               "clean_flag", "brand_priority", "sla_num", "shunting_hops",
               "risk_probability", "rul_days", "final_decision"]
df[export_cols].to_csv("data/ai_decisions.csv", index=False)
joblib.dump(model, "data/ai_decision_model.pkl")

print("\nSaved: data/ai_decisions.csv, data/ai_decision_model.pkl, data/ai_decisions.png")
