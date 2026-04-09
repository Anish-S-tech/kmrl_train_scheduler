"""
Phase 3 - Smart Scoring & Ranking System
Produces the ranked induction list for KMRL supervisors.
Scoring model reflects the six inter-dependent variables from the problem statement.
Output: ranked_trains.csv = the nightly induction list with explainable reasoning.
"""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

trainsets = pd.read_csv("data/trainsets.csv")
fitness   = pd.read_csv("data/fitness.csv")
job_cards = pd.read_csv("data/job_cards.csv")
mileage   = pd.read_csv("data/mileage.csv")
cleaning  = pd.read_csv("data/cleaning.csv")
branding  = pd.read_csv("data/branding.csv")

avg_km        = mileage["cumulative_km"].mean()
SERVICE_LIMIT = 15   # trains required for full revenue service

# ---------------------------------------------------------------------------
# Scoring weights - calibrated to KMRL operational priorities
# ---------------------------------------------------------------------------
W_FITNESS      =  100   # dominates: missing cert = 99.5% KPI risk
W_IBL_HOLD     = -100   # Maximo CRITICAL+OPEN = hard block
W_CLEAN_OK     =   20   # passenger experience
W_CLEAN_MISS   =  -15   # passenger experience penalty
W_BRAND_UNIT   =    5   # per priority point - advertiser SLA revenue
W_SLA_HIGH     =   15   # bonus for HIGH SLA breach risk (must run)
W_MILEAGE      =  -0.01 # per km deviation - wear balancing
W_BOGIE_RISK   =  -20   # bogie km > 8000 since overhaul
W_BRAKE_RISK   =  -15   # brake pad km remaining < 800

def check_fitness(train_id):
    expired = fitness[(fitness["train_id"] == train_id) & (fitness["status"] == "EXPIRED")]
    if not expired.empty:
        return False, f"Fitness EXPIRED [{', '.join(expired['department'].tolist())}]"
    return True, "Fitness OK"

def check_ibl(train_id):
    holds = job_cards[(job_cards["train_id"] == train_id) & (job_cards["ibl_hold"] == True)]
    if not holds.empty:
        return False, f"IBL hold [{', '.join(holds['maximo_id'].tolist())}]"
    return True, "No IBL hold"

def get_cleaning(train_id):
    row = cleaning[cleaning["train_id"] == train_id]
    return row.iloc[0]["cleaning_status"] if not row.empty else "UNKNOWN"

def get_brand(train_id):
    row = branding[branding["train_id"] == train_id].iloc[0]
    return int(row["brand_priority"]), row["sla_breach_risk"]

def get_mileage_data(train_id):
    row = mileage[mileage["train_id"] == train_id].iloc[0]
    return (abs(row["cumulative_km"] - avg_km),
            row["bogie_km_since_overhaul"],
            row["brake_pad_km_remaining"])

scored_trains = []
for _, train in trainsets.iterrows():
    train_id = train["train_id"]
    score    = 0
    reasons  = []

    fit_ok, fit_msg = check_fitness(train_id)
    ibl_ok, ibl_msg = check_ibl(train_id)

    if fit_ok:
        score += W_FITNESS;  reasons.append("Fitness=OK(+100)")
    else:
        score += W_FITNESS * -1; reasons.append(fit_msg)

    if not ibl_ok:
        score += W_IBL_HOLD; reasons.append(ibl_msg)

    clean = get_cleaning(train_id)
    if clean == "COMPLETED": score += W_CLEAN_OK;   reasons.append(f"Cleaning=COMPLETED(+{W_CLEAN_OK})")
    elif clean == "MISSED":  score += W_CLEAN_MISS;  reasons.append(f"Cleaning=MISSED({W_CLEAN_MISS})")
    else:                                             reasons.append(f"Cleaning={clean}(+0)")

    brand_pri, sla_risk = get_brand(train_id)
    brand_pts = brand_pri * W_BRAND_UNIT
    score += brand_pts; reasons.append(f"Brand={brand_pri}(+{brand_pts})")
    if sla_risk == "HIGH":
        score += W_SLA_HIGH; reasons.append(f"SLA=HIGH(+{W_SLA_HIGH})")

    deviation, bogie_km, brake_km = get_mileage_data(train_id)
    mile_pts = round(deviation * W_MILEAGE, 2)
    score += mile_pts; reasons.append(f"MileageDev={round(deviation,0)}km({mile_pts})")

    if bogie_km > 8000:
        score += W_BOGIE_RISK; reasons.append(f"BogieRisk({W_BOGIE_RISK})")
    if brake_km < 800:
        score += W_BRAKE_RISK; reasons.append(f"BrakeRisk({W_BRAKE_RISK})")

    scored_trains.append({
        "train_id":       train_id,
        "train_code":     train["train_code"],
        "rake_number":    train["rake_number"],
        "depot":          train["depot"],
        "score":          round(score, 2),
        "fit_ok":         fit_ok,
        "job_ok":         ibl_ok,
        "cleaning":       clean,
        "brand_priority": brand_pri,
        "sla_breach_risk": sla_risk,
        "mileage_penalty": round(deviation, 2),
        "reason":         "; ".join(reasons),
    })

scored_df = pd.DataFrame(scored_trains)
ranked_df = scored_df.sort_values("score", ascending=False).reset_index(drop=True)
ranked_df.insert(0, "rank", ranked_df.index + 1)

ranked_df["final_decision"] = "STANDBY"
ranked_df.loc[~(ranked_df["fit_ok"] & ranked_df["job_ok"]), "final_decision"] = "IBL"
eligible_idx = ranked_df[ranked_df["final_decision"] == "STANDBY"].index[:SERVICE_LIMIT]
ranked_df.loc[eligible_idx, "final_decision"] = "SERVICE"

display_cols = ["rank", "train_code", "depot", "score", "final_decision",
                "cleaning", "brand_priority", "sla_breach_risk", "mileage_penalty"]
print("KMRL Nightly Induction List")
print("=" * 80)
print(ranked_df[display_cols].to_string(index=False))
print("\nInduction summary:")
print(ranked_df["final_decision"].value_counts().to_string())

ranked_df.to_csv("data/induction_list.csv", index=False)

# Visualisation
colors = ranked_df["final_decision"].map({"SERVICE": "#28a745", "STANDBY": "#ffc107", "IBL": "#dc3545"})
fig, axes = plt.subplots(1, 2, figsize=(16, 5))
fig.suptitle("KMRL Nightly Induction Scoring", fontsize=13, fontweight="bold")

axes[0].bar(ranked_df["train_code"], ranked_df["score"], color=colors)
axes[0].axhline(0, color="black", linewidth=0.8, linestyle="--")
axes[0].set_title("Induction Score by Rake")
axes[0].set_xlabel("Rake Code"); axes[0].set_ylabel("Score")
axes[0].tick_params(axis="x", rotation=90)

from matplotlib.patches import Patch
legend = [Patch(color="#28a745", label="SERVICE"),
          Patch(color="#ffc107", label="STANDBY"),
          Patch(color="#dc3545", label="IBL (Inspection Bay)")]
axes[0].legend(handles=legend, fontsize=9)

axes[1].hist(ranked_df["score"], bins=10, color="steelblue", edgecolor="white")
axes[1].set_title("Score Distribution")
axes[1].set_xlabel("Score"); axes[1].set_ylabel("Count")

plt.tight_layout()
plt.savefig("data/induction_scores.png", dpi=150)
print("Saved to data/induction_list.csv and data/induction_scores.png")
