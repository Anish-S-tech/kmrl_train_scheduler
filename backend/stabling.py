"""
Phase 5 - Stabling & Shunting Optimisation
Models DepotA (Muttom) and DepotB (Thiruvankulam) as separate graphs.
Minimises nightly shunting movements and morning turn-out time.
Excessive shunting = energy cost + track-occupancy safety risk (per problem statement).
"""
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from collections import deque
from ortools.linear_solver import pywraplp

optimized_df = pd.read_csv("data/optimized_induction.csv")
stabling     = pd.read_csv("data/stabling.csv")

SERVICE_LIMIT       = 15
SHUNTING_WEIGHT     = 3    # score penalty per hop (energy + safety risk)
MIN_HIGH_BRAND      = 3
MAX_MISSED_CLEANING = 2

# ---------------------------------------------------------------------------
# Depot graphs - ENTRY -> T1 -> T2 -> ... each track has bays B1-B3
# DepotA: 5 tracks, DepotB: 4 tracks
# ---------------------------------------------------------------------------
def build_depot_graph(num_tracks, num_bays=3):
    graph = {}
    prev  = "ENTRY"
    for t in range(1, num_tracks + 1):
        tn = f"T{t}"
        graph.setdefault(prev, []).append(tn)
        graph.setdefault(tn, [])
        for b in range(1, num_bays + 1):
            bn = f"T{t}_B{b}"
            graph[tn].append(bn)
            graph[bn] = []
        prev = tn
    return graph

DEPOT_GRAPHS = {
    "DepotA": build_depot_graph(5),
    "DepotB": build_depot_graph(4),
}

def bfs_hops(graph, start, target):
    if start == target: return 0
    visited = {start}
    queue   = deque([(start, 0)])
    while queue:
        node, depth = queue.popleft()
        for nb in graph.get(node, []):
            if nb == target: return depth + 1
            if nb not in visited:
                visited.add(nb); queue.append((nb, depth + 1))
    return 999

def get_slot(row):
    return f"T{row['track']}_B{row['bay']}"

def get_hops(row):
    graph = DEPOT_GRAPHS.get(row["depot"], DEPOT_GRAPHS["DepotA"])
    return bfs_hops(graph, "ENTRY", row["slot"])

stabling["slot"]          = stabling.apply(get_slot, axis=1)
stabling["shunting_hops"] = stabling.apply(get_hops, axis=1)

df = optimized_df.merge(stabling[["train_id", "slot", "shunting_hops"]], on="train_id")
df["adjusted_score"] = df["score"] - df["shunting_hops"] * SHUNTING_WEIGHT

def get_blockers(train_id):
    row = stabling[stabling["train_id"] == train_id].iloc[0]
    return stabling[
        (stabling["train_id"] != train_id) &
        (stabling["depot"]  == row["depot"]) &
        (stabling["track"]  == row["track"]) &
        (stabling["bay"]    <  row["bay"])
    ]["train_id"].tolist()

df["blockers"]      = df["train_id"].apply(get_blockers)
df["blocker_count"] = df["blockers"].apply(len)

# ---------------------------------------------------------------------------
# LP optimisation with shunting-aware objective
# ---------------------------------------------------------------------------
solver = pywraplp.Solver.CreateSolver("SCIP")
x      = {i: solver.IntVar(0, 1, f"x_{i}") for i in df.index}

obj = solver.Objective()
for i, row in df.iterrows():
    obj.SetCoefficient(x[i], row["adjusted_score"])
obj.SetMaximization()

solver.Add(solver.Sum(x[i] for i in x) <= SERVICE_LIMIT)
for i, row in df.iterrows():
    if row["final_decision"] == "IBL":
        solver.Add(x[i] == 0)

high_brand = df[df["brand_priority"] >= 4].index
solver.Add(solver.Sum(x[i] for i in high_brand) >= MIN_HIGH_BRAND)

missed = df[df["cleaning"] == "MISSED"].index
solver.Add(solver.Sum(x[i] for i in missed) <= MAX_MISSED_CLEANING)

min_hops = df[df["final_decision"] != "IBL"]["shunting_hops"].nsmallest(SERVICE_LIMIT).sum()
solver.Add(solver.Sum(x[i] * df.loc[i, "shunting_hops"] for i in x) <= min_hops * 2)

status = solver.Solve()
STATUS_MAP = {0: "OPTIMAL", 1: "FEASIBLE", 2: "INFEASIBLE", 3: "ABNORMAL"}
print(f"Solver status : {STATUS_MAP.get(status, 'UNKNOWN')}")

final_rows = []
for i, row in df.iterrows():
    selected = x[i].solution_value() == 1
    if selected:                                decision = "SERVICE"
    elif row["final_decision"] == "IBL":        decision = "IBL"
    else:                                       decision = "STANDBY"
    final_rows.append({
        "train_id":       row["train_id"],
        "train_code":     row["train_code"],
        "rake_number":    row.get("rake_number", ""),
        "depot":          row.get("depot", "DepotA"),
        "score":          row["score"],
        "adjusted_score": round(row["adjusted_score"], 2),
        "slot":           row["slot"],
        "shunting_hops":  row["shunting_hops"],
        "blocker_count":  row["blocker_count"],
        "brand_priority": row["brand_priority"],
        "cleaning":       row["cleaning"],
        "final_decision": decision,
    })

final_df = (pd.DataFrame(final_rows)
              .sort_values("adjusted_score", ascending=False)
              .reset_index(drop=True))
final_df.insert(0, "rank", final_df.index + 1)

cols = ["rank", "train_code", "depot", "score", "adjusted_score",
        "slot", "shunting_hops", "blocker_count", "final_decision"]
print("\nKMRL Stabling-Optimised Induction List:")
print(final_df[cols].to_string(index=False))
print("\nDecision summary:")
print(final_df["final_decision"].value_counts().to_string())

service_df = final_df[final_df["final_decision"] == "SERVICE"]
print(f"\nSERVICE rakes        : {len(service_df)}")
print(f"Total shunting hops  : {service_df['shunting_hops'].sum()} (energy + safety risk)")
print(f"Avg hops per rake    : {service_df['shunting_hops'].mean():.2f}")
print(f"High-brand in service: {(service_df['brand_priority'] >= 4).sum()}")

# Visualisation
colors = final_df["final_decision"].map({"SERVICE": "#28a745", "STANDBY": "#ffc107", "IBL": "#dc3545"})
fig, axes = plt.subplots(1, 3, figsize=(18, 5))
fig.suptitle("KMRL Stabling & Shunting Optimisation", fontsize=13, fontweight="bold")

axes[0].bar(final_df["train_code"], final_df["adjusted_score"], color=colors)
axes[0].axhline(0, color="black", linewidth=0.8, linestyle="--")
axes[0].set_title("Adjusted Score (score - shunting penalty)")
axes[0].set_xlabel("Rake"); axes[0].set_ylabel("Adjusted Score")
axes[0].tick_params(axis="x", rotation=90)
patches = [mpatches.Patch(color=c, label=l)
           for l, c in [("SERVICE","#28a745"),("STANDBY","#ffc107"),("IBL","#dc3545")]]
axes[0].legend(handles=patches, fontsize=8)

svc = final_df[final_df["final_decision"] == "SERVICE"]
axes[1].barh(svc["train_code"], svc["shunting_hops"], color="steelblue")
axes[1].set_title("Shunting Hops - SERVICE Rakes\n(lower = less energy + safety risk)")
axes[1].set_xlabel("Hops from ENTRY"); axes[1].invert_yaxis()

# Depot heatmap - DepotA only (first 15 trains)
TRACKS_A = [1, 2, 3, 4, 5]; BAYS = [1, 2, 3]
heatmap   = np.zeros((len(BAYS), len(TRACKS_A)))
cmap_val  = {"SERVICE": 2, "STANDBY": 1, "IBL": 0}
depot_a   = final_df[final_df["depot"] == "DepotA"]
for _, row in depot_a.iterrows():
    s = stabling[stabling["train_id"] == row["train_id"]].iloc[0]
    t_idx = int(s["track"]) - 1
    b_idx = int(s["bay"])   - 1
    if t_idx < len(TRACKS_A) and b_idx < len(BAYS):
        heatmap[b_idx, t_idx] = cmap_val.get(row["final_decision"], 0)

axes[2].imshow(heatmap, cmap="RdYlGn", aspect="auto", vmin=0, vmax=2)
axes[2].set_xticks(range(len(TRACKS_A))); axes[2].set_xticklabels([f"T{t}" for t in TRACKS_A])
axes[2].set_yticks(range(len(BAYS)));     axes[2].set_yticklabels([f"B{b}" for b in BAYS])
axes[2].set_title("DepotA (Muttom) Layout")
axes[2].set_xlabel("Track"); axes[2].set_ylabel("Bay")
for _, row in depot_a.iterrows():
    s = stabling[stabling["train_id"] == row["train_id"]].iloc[0]
    t_idx = int(s["track"]) - 1; b_idx = int(s["bay"]) - 1
    if t_idx < len(TRACKS_A) and b_idx < len(BAYS):
        axes[2].text(t_idx, b_idx, row["train_code"],
                     ha="center", va="center", fontsize=6, fontweight="bold")

plt.tight_layout()
plt.savefig("data/depot_layout.png", dpi=150)
final_df.to_csv("data/stabling_plan.csv", index=False)
print("\nSaved to data/stabling_plan.csv and data/depot_layout.png")
