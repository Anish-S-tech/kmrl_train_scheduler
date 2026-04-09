import pandas as pd
import numpy as np

base_df  = pd.read_csv("data/ml_predictions.csv")
stabling = pd.read_csv("data/stabling.csv")
plan     = pd.read_csv("data/stabling_plan.csv")[
    ["train_id", "score", "adjusted_score", "slot",
     "shunting_hops", "blocker_count", "final_decision"]
]

base_df = (base_df
           .merge(plan,     on="train_id", how="left")
           .merge(stabling[["train_id", "track", "bay"]], on="train_id", how="left"))

SERVICE_LIMIT       = 15
SHUNTING_WEIGHT     = 3
MIN_HIGH_BRAND      = 3
MAX_MISSED_CLEANING = 2


def apply_changes(df, changes):
    df = df.copy()
    for c in changes:
        mask = df["train_id"] == c["train_id"]
        t    = c["type"]
        if   t == "failure":         df.loc[mask, "fitness_ok"]    = 0
        elif t == "restore":         df.loc[mask, "fitness_ok"]    = 1
        elif t == "cleaning_missed": df.loc[mask, "clean_flag"]    = -1
        elif t == "cleaning_done":   df.loc[mask, "clean_flag"]    = 1
        elif t == "high_mileage":    df.loc[mask, "cumulative_km"] += 5_000
        elif t == "critical_job":    df.loc[mask, "critical_jobs"] += 1
        elif t == "job_resolved":    df.loc[mask, "critical_jobs"] = 0
        elif t == "brand_boost":     df.loc[mask, "brand_priority"] = 5
        elif t == "brand_drop":      df.loc[mask, "brand_priority"] = 1
    return df


def recompute_scores(df):
    df     = df.copy()
    avg_km = df["cumulative_km"].mean()
    scores = []
    for _, row in df.iterrows():
        s  = 100  if row["fitness_ok"]    == 1 else -100
        s -= 100  if row["critical_jobs"] >  0 else 0
        s += 20   if row["clean_flag"]    == 1 else (-15 if row["clean_flag"] == -1 else 0)
        s += row["brand_priority"] * 5
        s -= abs(row["cumulative_km"] - avg_km) * 0.01
        s -= row.get("risk_probability", 0) * 50
        scores.append(round(s, 2))
    df["new_score"]          = scores
    df["new_adjusted_score"] = (df["new_score"] - df["shunting_hops"] * SHUNTING_WEIGHT).round(2)
    return df


def select_service(df):
    df = df.copy().sort_values("new_adjusted_score", ascending=False).reset_index(drop=True)
    df["new_decision"] = "STANDBY"
    df.loc[(df["fitness_ok"] == 0) | (df["critical_jobs"] > 0), "new_decision"] = "IBL"
    eligible      = df[df["new_decision"] == "STANDBY"]
    missed_budget = MAX_MISSED_CLEANING
    selected      = []
    for idx in eligible.index:
        if len(selected) >= SERVICE_LIMIT: break
        if df.loc[idx, "clean_flag"] == -1:
            if missed_budget <= 0: continue
            missed_budget -= 1
        selected.append(idx)
    for idx in eligible[eligible["brand_priority"] >= 4].index[:MIN_HIGH_BRAND]:
        if idx not in selected and len(selected) < SERVICE_LIMIT:
            selected.append(idx)
    df.loc[selected, "new_decision"] = "SERVICE"
    return df


def compare(base, sim):
    left  = base[["train_id", "train_code", "score", "final_decision"]].rename(
        columns={"score": "base_score", "final_decision": "base_decision"})
    right = sim[["train_id", "new_score", "new_decision"]].rename(
        columns={"new_score": "sim_score", "new_decision": "sim_decision"})
    cmp = left.merge(right, on="train_id")
    cmp["score_delta"] = (cmp["sim_score"] - cmp["base_score"]).round(2)
    cmp["changed"]     = cmp["base_decision"] != cmp["sim_decision"]
    return cmp.sort_values("sim_score", ascending=False).reset_index(drop=True)


scenarios = [
    {
        "name": "Scenario A - TS19 fitness failure + TS08 cleaning missed",
        "changes": [{"train_id": 19, "type": "failure"},
                    {"train_id": 8,  "type": "cleaning_missed"}],
    },
    {
        "name": "Scenario B - TS18 restored (fitness + cleaning)",
        "changes": [{"train_id": 18, "type": "restore"},
                    {"train_id": 18, "type": "cleaning_done"},
                    {"train_id": 18, "type": "job_resolved"}],
    },
    {
        "name": "Scenario C - High mileage stress on top 3 service trains",
        "changes": [{"train_id": 25, "type": "high_mileage"},
                    {"train_id": 6,  "type": "high_mileage"},
                    {"train_id": 8,  "type": "high_mileage"}],
    },
]

all_results = {}
for scenario in scenarios:
    print(f"\n{'='*60}")
    print(scenario["name"])
    print("=" * 60)
    sim_df = apply_changes(base_df, scenario["changes"])
    sim_df = recompute_scores(sim_df)
    sim_df = select_service(sim_df)
    cmp_df = compare(base_df, sim_df)
    changed = cmp_df[cmp_df["changed"]]
    print(f"Trains with changed decision: {len(changed)}")
    if not changed.empty:
        print(changed[["train_code", "base_decision", "sim_decision",
                        "base_score", "sim_score", "score_delta"]].to_string(index=False))
    service_before = set(base_df[base_df["final_decision"] == "SERVICE"]["train_id"])
    service_after  = set(sim_df[sim_df["new_decision"]     == "SERVICE"]["train_id"])
    dropped  = service_before - service_after
    promoted = service_after  - service_before
    if dropped:
        print(f"  Dropped from SERVICE : {base_df[base_df['train_id'].isin(dropped)]['train_code'].tolist()}")
    if promoted:
        print(f"  Promoted to SERVICE  : {base_df[base_df['train_id'].isin(promoted)]['train_code'].tolist()}")
    all_results[scenario["name"]] = {"sim_df": sim_df, "cmp_df": cmp_df}

for name, res in all_results.items():
    label = name.split("-")[0].strip().replace(" ", "_").lower()
    res["cmp_df"].to_csv(f"data/sim_{label}.csv", index=False)

print("\nSaved scenario CSVs to data/")
