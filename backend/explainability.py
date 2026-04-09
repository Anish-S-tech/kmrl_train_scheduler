"""
Explainable AI (XAI) — KMRL Induction Planner
Uses SHAP TreeExplainer to explain why each rake was selected or rejected.
Produces:
  - Global feature importance (summary plot)
  - Per-rake waterfall explanations
  - Human-readable natural language reasons
  - data/shap_explanations.csv  (consumed by /ai-explanations API)
  - data/shap_summary.png       (global importance chart)
  - data/shap_waterfall.png     (top 6 rakes individual charts)
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import joblib
import shap
import warnings
warnings.filterwarnings("ignore")

from collections import deque

# ---------------------------------------------------------------------------
# 1. Rebuild the same feature table used in ai_decision_engine.py
# ---------------------------------------------------------------------------
trainsets = pd.read_csv("data/trainsets.csv")
fitness   = pd.read_csv("data/fitness.csv")
job_cards = pd.read_csv("data/job_cards.csv")
mileage   = pd.read_csv("data/mileage.csv")
cleaning  = pd.read_csv("data/cleaning.csv")
branding  = pd.read_csv("data/branding.csv")
stabling  = pd.read_csv("data/stabling.csv")
ml_preds  = pd.read_csv("data/ml_predictions.csv")[["train_id", "risk_probability", "rul_days"]]
ai_dec    = pd.read_csv("data/ai_decisions.csv")[["train_id", "service_prob", "final_decision"]]

fitness_ok = (
    fitness.groupby("train_id")["status"]
    .apply(lambda x: 0 if "EXPIRED" in x.values else 1)
    .reset_index(name="fitness_ok")
)
ibl_hold = (
    job_cards.groupby("train_id")["ibl_hold"]
    .any().astype(int).reset_index(name="ibl_hold")
)
crit_jobs = (
    job_cards[(job_cards["priority"] == "CRITICAL") & (job_cards["status"] == "OPEN")]
    .groupby("train_id").size().reset_index(name="critical_jobs")
)
open_jobs = (
    job_cards[job_cards["status"] == "OPEN"]
    .groupby("train_id").size().reset_index(name="open_jobs")
)
cleaning["clean_flag"] = cleaning["cleaning_status"].map(
    {"COMPLETED": 1, "SCHEDULED": 0, "MISSED": -1}
)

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
      .merge(ai_dec,                                             on="train_id", how="left")
      .fillna(0))

df["sla_num"]        = df["sla_breach_risk"].map({"LOW": 0, "MEDIUM": 1, "HIGH": 2}).fillna(0)
df["manpower_ok"]    = df["manpower_sufficient"].astype(int)
df["km_deviation"]   = (df["cumulative_km"] - df["cumulative_km"].mean()).abs()
df["bogie_wear_pct"] = (df["bogie_km_since_overhaul"] / 10000).clip(0, 1)
df["brake_wear_pct"] = (1 - df["brake_pad_km_remaining"] / 4000).clip(0, 1)

FEATURES = [
    "fitness_ok", "ibl_hold", "critical_jobs", "open_jobs",
    "km_today", "cumulative_km", "km_deviation",
    "bogie_km_since_overhaul", "bogie_wear_pct",
    "brake_pad_km_remaining", "brake_wear_pct",
    "clean_flag", "manpower_ok",
    "brand_priority", "sla_num", "sla_hours_remaining", "must_induct",
    "shunting_hops",
    "risk_probability", "rul_days",
]

X = df[FEATURES]

# ---------------------------------------------------------------------------
# 2. Load trained model and compute SHAP values
# ---------------------------------------------------------------------------
model = joblib.load("data/ai_decision_model.pkl")

explainer   = shap.TreeExplainer(model)
shap_values = explainer(X)          # shape: (25 rakes, 20 features)
sv_matrix   = shap_values.values    # raw SHAP values array

print(f"SHAP values computed: {sv_matrix.shape} (rakes x features)")
base_val = explainer.expected_value
if hasattr(base_val, '__len__'):
    base_val = float(base_val[1]) if len(base_val) > 1 else float(base_val[0])
print(f"Base value (expected model output): {base_val:.3f}")

# ---------------------------------------------------------------------------
# 3. Human-readable explanation generator
# ---------------------------------------------------------------------------

# Maps each feature to a plain-English positive/negative message
FEATURE_MESSAGES = {
    "fitness_ok":              ("All fitness certificates valid",          "Fitness certificate expired"),
    "ibl_hold":                ("No IBL hold active",                      "IBL hold blocking induction"),
    "critical_jobs":           ("No critical Maximo jobs open",            "Critical Maximo job pending"),
    "open_jobs":               ("No open work orders",                     "Open work orders present"),
    "km_today":                ("Normal daily mileage",                    "High daily mileage today"),
    "cumulative_km":           ("Cumulative mileage within range",         "High cumulative mileage - wear risk"),
    "km_deviation":            ("Mileage balanced with fleet",             "Mileage imbalanced vs fleet average"),
    "bogie_km_since_overhaul": ("Bogie within service interval",           "Bogie approaching overhaul threshold"),
    "bogie_wear_pct":          ("Bogie wear acceptable",                   "Bogie wear high - overhaul due soon"),
    "brake_pad_km_remaining":  ("Brake pads have sufficient life",         "Brake pads near replacement threshold"),
    "brake_wear_pct":          ("Brake wear acceptable",                   "Brake wear high - replacement due"),
    "clean_flag":              ("Interior cleaning completed",             "Cleaning missed - passenger experience risk"),
    "manpower_ok":             ("Sufficient cleaning manpower assigned",   "Cleaning manpower insufficient"),
    "brand_priority":          ("High advertiser branding priority",       "Low branding priority"),
    "sla_num":                 ("Advertiser SLA in good standing",         "Advertiser SLA breach risk"),
    "sla_hours_remaining":     ("SLA exposure hours on track",             "SLA exposure hours behind target"),
    "must_induct":             ("Must-induct SLA commitment met",          "Must-induct rake - SLA penalty risk"),
    "shunting_hops":           ("Close to depot exit - easy dispatch",     "Deep in depot - high shunting cost"),
    "risk_probability":        ("ML failure risk low",                     "ML model flags elevated failure risk"),
    "rul_days":                ("Remaining useful life adequate",          "Remaining useful life critically low"),
}

THRESHOLD = 0.02   # only report features with |SHAP| > this


def generate_explanation(shap_row, feature_values, decision):
    """Return structured explanation dict for one rake."""
    positive = []   # features pushing toward SERVICE
    negative = []   # features pushing away from SERVICE

    for feat, sv in zip(FEATURES, shap_row):
        if abs(sv) < THRESHOLD:
            continue
        pos_msg, neg_msg = FEATURE_MESSAGES.get(feat, (feat, feat))
        if sv > 0:
            positive.append({"feature": feat, "shap": round(float(sv), 4), "reason": pos_msg})
        else:
            negative.append({"feature": feat, "shap": round(float(sv), 4), "reason": neg_msg})

    # Sort by absolute SHAP impact
    positive.sort(key=lambda x: -x["shap"])
    negative.sort(key=lambda x:  x["shap"])

    summary = _build_summary(decision, positive, negative)

    return {
        "positive_factors": positive,
        "negative_factors": negative,
        "summary":          summary,
    }


def _build_summary(decision, positive, negative):
    top_pos = [p["reason"] for p in positive[:3]]
    top_neg = [n["reason"] for n in negative[:2]]

    if decision == "SERVICE":
        base = "Selected for service"
        if top_pos:
            base += ": " + "; ".join(top_pos)
        if top_neg:
            base += ". Note: " + "; ".join(top_neg)
    elif decision == "IBL":
        base = "Held in IBL (Inspection Bay Line)"
        if top_neg:
            base += ": " + "; ".join(top_neg)
    else:
        base = "On standby"
        if top_neg:
            base += ": " + "; ".join(top_neg)
        elif top_pos:
            base += " (eligible but not required today)"

    return base


# Apply to all rakes
explanations = []
for i, row in df.iterrows():
    exp = generate_explanation(sv_matrix[i], X.iloc[i], row["final_decision"])
    explanations.append({
        "train_id":         int(row["train_id"]),
        "train_code":       row["train_code"],
        "depot":            row["depot"],
        "final_decision":   row["final_decision"],
        "service_prob":     round(float(row["service_prob"]), 3),
        "summary":          exp["summary"],
        "positive_factors": str([p["reason"] for p in exp["positive_factors"]]),
        "negative_factors": str([n["reason"] for n in exp["negative_factors"]]),
        "top_positive":     exp["positive_factors"][0]["reason"] if exp["positive_factors"] else "",
        "top_negative":     exp["negative_factors"][0]["reason"] if exp["negative_factors"] else "",
        "shap_json":        str(exp),
    })

exp_df = pd.DataFrame(explanations)

print("\n--- SHAP Explanations ---")
for _, row in exp_df.iterrows():
    print(f"\n{row['train_code']} [{row['final_decision']}]  prob={row['service_prob']}")
    print(f"  {row['summary']}")

# ---------------------------------------------------------------------------
# 4. Visualisations
# ---------------------------------------------------------------------------

# Plot 1: Global SHAP summary (beeswarm)
fig1, ax1 = plt.subplots(figsize=(10, 7))
shap.summary_plot(shap_values, X, plot_type="bar", show=False,
                  color="#1a1a2e", max_display=15)
plt.title("SHAP Feature Importance — AI Decision Engine", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.savefig("data/shap_summary.png", dpi=150, bbox_inches="tight")
plt.close()
print("\nSaved: data/shap_summary.png")

# Plot 2: Waterfall plots for top 6 rakes by |service_prob - 0.5|
df_sorted = df.copy()
df_sorted["prob_dist"] = (df_sorted["service_prob"] - 0.5).abs()
top6_idx  = df_sorted.nlargest(6, "prob_dist").index.tolist()

fig2, axes2 = plt.subplots(2, 3, figsize=(18, 10))
fig2.suptitle("SHAP Waterfall — Individual Rake Explanations", fontsize=13, fontweight="bold")

for ax, idx in zip(axes2.flatten(), top6_idx):
    row      = df.loc[idx]
    sv_row   = shap_values[idx]
    decision = row["final_decision"]
    color    = "#28a745" if decision == "SERVICE" else ("#dc3545" if decision == "IBL" else "#ffc107")

    # Manual waterfall bar chart (shap.plots.waterfall requires interactive backend)
    feat_sv  = sorted(zip(FEATURES, sv_row.values), key=lambda x: abs(x[1]), reverse=True)[:8]
    feats    = [f for f, _ in feat_sv]
    vals     = [v for _, v in feat_sv]
    bar_colors = ["#28a745" if v > 0 else "#dc3545" for v in vals]

    ax.barh(feats, vals, color=bar_colors)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_title(f"{row['train_code']} [{decision}]  p={row['service_prob']:.2f}",
                 fontsize=10, color=color, fontweight="bold")
    ax.set_xlabel("SHAP value", fontsize=8)
    ax.tick_params(axis="y", labelsize=7)

plt.tight_layout()
plt.savefig("data/shap_waterfall.png", dpi=150, bbox_inches="tight")
plt.close()
print("Saved: data/shap_waterfall.png")

# ---------------------------------------------------------------------------
# 5. Save
# ---------------------------------------------------------------------------
exp_df.to_csv("data/shap_explanations.csv", index=False)
print("Saved: data/shap_explanations.csv")
