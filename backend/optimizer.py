"""
Phase 4 - Multi-Objective LP Optimisation
Replaces heuristic ranking with mathematically optimal induction selection.
Constraints enforce KMRL operational rules:
  - Service limit (fleet requirement)
  - IBL holds (hard block)
  - Advertiser SLA guarantee (must-induct rakes)
  - Cleaning quality cap (passenger experience)
  - Mileage balance (lifecycle cost)
"""
import pandas as pd
from ortools.linear_solver import pywraplp

ranked_df = pd.read_csv("data/induction_list.csv")
branding  = pd.read_csv("data/branding.csv")[["train_id", "must_induct", "sla_breach_risk"]]
ranked_df = ranked_df.merge(branding, on="train_id", how="left")

SERVICE_LIMIT        = 15
MIN_HIGH_BRAND       = 3    # advertiser SLA: at least 3 high-priority branded rakes
MAX_MISSED_CLEANING  = 2    # passenger experience: cap dirty rakes in service
MILEAGE_BALANCE_TOL  = 3000 # km: max deviation from fleet avg for selected set

solver = pywraplp.Solver.CreateSolver("SCIP")
x = {i: solver.IntVar(0, 1, f"x_{i}") for i in ranked_df.index}

# Objective: maximise total induction score
objective = solver.Objective()
for i, row in ranked_df.iterrows():
    objective.SetCoefficient(x[i], row["score"])
objective.SetMaximization()

# C1: service limit
solver.Add(solver.Sum(x[i] for i in x) <= SERVICE_LIMIT)

# C2: IBL holds cannot be inducted
for i, row in ranked_df.iterrows():
    if not (row["fit_ok"] and row["job_ok"]):
        solver.Add(x[i] == 0)

# C3: advertiser SLA - at least MIN_HIGH_BRAND high-priority branded rakes
high_brand_idx = ranked_df[ranked_df["brand_priority"] >= 4].index
solver.Add(solver.Sum(x[i] for i in high_brand_idx) >= MIN_HIGH_BRAND)

# C4: cleaning quality cap
missed_idx = ranked_df[ranked_df["cleaning"] == "MISSED"].index
solver.Add(solver.Sum(x[i] for i in missed_idx) <= MAX_MISSED_CLEANING)

# C5: mileage balance - lifecycle cost control
fleet_avg = ranked_df["mileage_penalty"].mean()
solver.Add(
    solver.Sum(x[i] * ranked_df.loc[i, "mileage_penalty"] for i in x)
    <= SERVICE_LIMIT * (fleet_avg + MILEAGE_BALANCE_TOL)
)

# C6: must-induct rakes (SLA breach risk HIGH + brand priority >= 4)
must_induct_idx = ranked_df[
    ranked_df["must_induct"].fillna(False).astype(bool) &
    ranked_df["fit_ok"] & ranked_df["job_ok"]
].index
if len(must_induct_idx) > 0:
    solver.Add(solver.Sum(x[i] for i in must_induct_idx) >= min(len(must_induct_idx), SERVICE_LIMIT))

status = solver.Solve()
STATUS_MAP = {0: "OPTIMAL", 1: "FEASIBLE", 2: "INFEASIBLE", 3: "ABNORMAL"}
print(f"Solver status  : {STATUS_MAP.get(status, 'UNKNOWN')}")
print(f"Objective value: {round(solver.Objective().Value(), 2)}")

results = []
for i, row in ranked_df.iterrows():
    selected = x[i].solution_value() == 1
    if selected:
        final = "SERVICE"
    elif not (row["fit_ok"] and row["job_ok"]):
        final = "IBL"
    else:
        final = "STANDBY"
    results.append({
        "train_id":        row["train_id"],
        "train_code":      row["train_code"],
        "rake_number":     row["rake_number"],
        "depot":           row["depot"],
        "score":           row["score"],
        "brand_priority":  row["brand_priority"],
        "sla_breach_risk": row.get("sla_breach_risk", ""),
        "must_induct":     row.get("must_induct", False),
        "cleaning":        row["cleaning"],
        "mileage_penalty": row["mileage_penalty"],
        "final_decision":  final,
        "reason":          row["reason"],
    })

optimized_df = pd.DataFrame(results).sort_values("score", ascending=False).reset_index(drop=True)
optimized_df.insert(0, "rank", optimized_df.index + 1)

display_cols = ["rank", "train_code", "depot", "score", "final_decision",
                "brand_priority", "sla_breach_risk", "cleaning", "mileage_penalty"]
print("\nKMRL Optimised Induction List:")
print(optimized_df[display_cols].to_string(index=False))
print("\nDecision summary:")
print(optimized_df["final_decision"].value_counts().to_string())

service_df = optimized_df[optimized_df["final_decision"] == "SERVICE"]
print(f"\nSERVICE rakes          : {len(service_df)}")
print(f"High-brand in service  : {(service_df['brand_priority'] >= 4).sum()} (min required: {MIN_HIGH_BRAND})")
print(f"MISSED cleaning        : {(service_df['cleaning'] == 'MISSED').sum()} (max allowed: {MAX_MISSED_CLEANING})")
print(f"Avg mileage deviation  : {service_df['mileage_penalty'].mean():.0f} km")

optimized_df.to_csv("data/optimized_induction.csv", index=False)
print("\nSaved to data/optimized_induction.csv")
