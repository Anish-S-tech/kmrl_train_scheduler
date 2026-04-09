"""
Phase 2 - Rule-Based Decision Engine
Implements KMRL induction planning rules for the 21:00-23:00 IST window.
Hard constraints map directly to the six inter-dependent variables in the
problem statement. Produces an auditable decision log with conflict alerts.
"""
import pandas as pd
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
RUN_TIMESTAMP = datetime.now(IST).strftime("%Y-%m-%d %H:%M IST")

trainsets = pd.read_csv("data/trainsets.csv")
fitness   = pd.read_csv("data/fitness.csv")
job_cards = pd.read_csv("data/job_cards.csv")
mileage   = pd.read_csv("data/mileage.csv")
cleaning  = pd.read_csv("data/cleaning.csv")
branding  = pd.read_csv("data/branding.csv")

avg_km = mileage["cumulative_km"].mean()

# ---------------------------------------------------------------------------
# Hard constraint checks (any failure -> IBL hold)
# ---------------------------------------------------------------------------

def check_fitness(train_id):
    """Rule 1: All three dept certificates must be VALID covering dawn service."""
    expired = fitness[(fitness["train_id"] == train_id) & (fitness["status"] == "EXPIRED")]
    if not expired.empty:
        depts = ", ".join(expired["department"].tolist())
        return False, f"Fitness certificate EXPIRED [{depts}] - IBL hold"
    return True, "All fitness certificates valid"

def check_ibl_hold(train_id):
    """Rule 2: Any CRITICAL+OPEN Maximo work order triggers IBL hold."""
    holds = job_cards[(job_cards["train_id"] == train_id) & (job_cards["ibl_hold"] == True)]
    if not holds.empty:
        ids   = ", ".join(holds["maximo_id"].tolist())
        types = ", ".join(holds["job_type"].tolist())
        return False, f"IBL hold - Maximo {ids} [{types}] unresolved"
    return True, "No IBL holds"

# ---------------------------------------------------------------------------
# Soft constraint checks (affect score, not hard block)
# ---------------------------------------------------------------------------

def check_cleaning(train_id):
    row = cleaning[cleaning["train_id"] == train_id]
    if row.empty: return "UNKNOWN", False
    r = row.iloc[0]
    return r["cleaning_status"], bool(r["manpower_sufficient"])

def get_mileage_deviation(train_id):
    row = mileage[mileage["train_id"] == train_id].iloc[0]
    return abs(row["cumulative_km"] - avg_km), row["cumulative_km"]

def get_branding(train_id):
    row = branding[branding["train_id"] == train_id].iloc[0]
    return int(row["brand_priority"]), row["sla_breach_risk"], bool(row["must_induct"])

def get_conflict_alerts(train_id, fit_ok, ibl_ok, clean_status, sla_risk, must_induct):
    """Generate human-readable conflict alerts for the supervisor."""
    alerts = []
    if not fit_ok:
        alerts.append("CONFLICT: Fitness certificate gap - cannot induct without clearance")
    if not ibl_ok:
        alerts.append("CONFLICT: Open Maximo work order - IBL hold active")
    if clean_status == "MISSED":
        alerts.append("ALERT: Cleaning missed - passenger experience risk")
    if sla_risk == "HIGH" and not (fit_ok and ibl_ok):
        alerts.append("ALERT: Advertiser SLA breach risk - branded rake held in IBL")
    if must_induct and not (fit_ok and ibl_ok):
        alerts.append("CRITICAL ALERT: Must-induct rake blocked - SLA penalty exposure")
    return alerts

# ---------------------------------------------------------------------------
# Decision engine
# ---------------------------------------------------------------------------
results = []

for _, train in trainsets.iterrows():
    train_id = train["train_id"]
    reasons  = []
    alerts   = []

    fit_ok,  fit_msg  = check_fitness(train_id)
    ibl_ok,  ibl_msg  = check_ibl_hold(train_id)
    clean_status, manpower_ok = check_cleaning(train_id)
    deviation, cum_km         = get_mileage_deviation(train_id)
    brand_pri, sla_risk, must_induct = get_branding(train_id)

    alerts = get_conflict_alerts(train_id, fit_ok, ibl_ok,
                                  clean_status, sla_risk, must_induct)

    if not fit_ok:
        decision = "IBL"
        reasons.append(fit_msg)
    elif not ibl_ok:
        decision = "IBL"
        reasons.append(ibl_msg)
    else:
        score = 0
        if clean_status == "COMPLETED": score += 20
        elif clean_status == "MISSED":  score -= 10
        if not manpower_ok:             score -= 5
        score += brand_pri * 5
        score -= deviation * 0.01
        decision = "SERVICE" if score > 20 else "STANDBY"
        reasons += [
            f"Score={round(score,2)}",
            f"Cleaning={clean_status}",
            f"Brand={brand_pri} SLA={sla_risk}",
            f"Mileage deviation={round(deviation,0)} km",
            f"Cumulative km={cum_km}",
        ]

    results.append({
        "train_id":        train_id,
        "train_code":      train["train_code"],
        "rake_number":     train["rake_number"],
        "depot":           train["depot"],
        "decision":        decision,
        "reason":          "; ".join(reasons),
        "conflict_alerts": " | ".join(alerts) if alerts else "None",
        "must_induct":     must_induct,
        "sla_breach_risk": sla_risk,
        "planned_by":      "Algorithm v1.0",
        "timestamp":       RUN_TIMESTAMP,
    })

decision_df = pd.DataFrame(results)
print(decision_df[["train_code", "depot", "decision", "conflict_alerts"]].to_string(index=False))
print("\nDecision summary:")
print(decision_df["decision"].value_counts().to_string())
print(f"\nConflict alerts raised: {(decision_df['conflict_alerts'] != 'None').sum()}")
print(f"Must-induct blocked  : {decision_df[decision_df['must_induct'] & (decision_df['decision']=='IBL')].shape[0]}")

decision_df.to_csv("data/rule_decisions.csv", index=False)
print("\nSaved to data/rule_decisions.csv")
