"""
KMRL Train Induction Scheduler - FastAPI Backend
Serves the nightly induction planning data for the 21:00-23:00 IST window.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import pandas as pd

app = FastAPI(
    title="KMRL Induction Scheduler API",
    description="Kochi Metro Rail Ltd - Nightly Train Induction Planning System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Load data once at startup
# ---------------------------------------------------------------------------
_stabling = pd.read_csv("data/stabling.csv")
_ml       = pd.read_csv("data/ml_predictions.csv")[
    ["train_id", "risk_probability", "risk_label", "ml_penalty"]
]
_phase5   = pd.read_csv("data/stabling_plan.csv")
_decisions = pd.read_csv("data/rule_decisions.csv")[
    ["train_id", "conflict_alerts", "must_induct", "sla_breach_risk", "timestamp"]
]

df = (_phase5
      .merge(_stabling[["train_id", "track", "bay", "depot"]], on="train_id", how="left", suffixes=("", "_stab"))
      .merge(_ml,       on="train_id", how="left")
      .merge(_decisions, on="train_id", how="left"))

# Normalise depot column (prefer stabling source)
if "depot_stab" in df.columns:
    df["depot"] = df["depot_stab"].fillna(df.get("depot", "DepotA"))
    df.drop(columns=["depot_stab"], inplace=True)

# Simulation base
_ml_full = pd.read_csv("data/ml_predictions.csv")
_p5_cols = pd.read_csv("data/stabling_plan.csv")[
    ["train_id", "score", "adjusted_score", "slot",
     "shunting_hops", "blocker_count", "final_decision"]
]
sim_base = (_ml_full
            .merge(_p5_cols,                                    on="train_id", how="left")
            .merge(_stabling[["train_id", "track", "bay"]],    on="train_id", how="left"))

# KPI log
_kpi = pd.read_csv("data/kpi_log.csv")

# ---------------------------------------------------------------------------
# Simulation constants
# ---------------------------------------------------------------------------
SERVICE_LIMIT       = 15
SHUNTING_WEIGHT     = 3
MIN_HIGH_BRAND      = 3
MAX_MISSED_CLEANING = 2


def _apply_changes(src, changes):
    d = src.copy()
    for c in changes:
        mask = d["train_id"] == c["train_id"]
        t    = c["type"]
        if   t == "failure":         d.loc[mask, "fitness_ok"]    = 0
        elif t == "restore":         d.loc[mask, "fitness_ok"]    = 1
        elif t == "cleaning_missed": d.loc[mask, "clean_flag"]    = -1
        elif t == "cleaning_done":   d.loc[mask, "clean_flag"]    = 1
        elif t == "high_mileage":    d.loc[mask, "cumulative_km"] += 5_000
        elif t == "critical_job":    d.loc[mask, "critical_jobs"] += 1
        elif t == "job_resolved":    d.loc[mask, "critical_jobs"] = 0
        elif t == "brand_boost":     d.loc[mask, "brand_priority"] = 5
        elif t == "brand_drop":      d.loc[mask, "brand_priority"] = 1
    return d


def _recompute(d):
    d      = d.copy()
    avg_km = d["cumulative_km"].mean()
    scores = []
    for _, row in d.iterrows():
        s  = 100  if row["fitness_ok"]    == 1 else -100
        s -= 100  if row["critical_jobs"] >  0 else 0
        s += 20   if row["clean_flag"]    == 1 else (-15 if row["clean_flag"] == -1 else 0)
        s += row["brand_priority"] * 5
        s -= abs(row["cumulative_km"] - avg_km) * 0.01
        s -= float(row.get("risk_probability", 0)) * 50
        scores.append(round(s, 2))
    d["new_score"]          = scores
    d["new_adjusted_score"] = (d["new_score"] - d["shunting_hops"] * SHUNTING_WEIGHT).round(2)
    return d


def _select(d):
    d = d.copy().sort_values("new_adjusted_score", ascending=False).reset_index(drop=True)
    d["new_decision"] = "STANDBY"
    d.loc[(d["fitness_ok"] == 0) | (d["critical_jobs"] > 0), "new_decision"] = "IBL"
    eligible      = d[d["new_decision"] == "STANDBY"]
    missed_budget = MAX_MISSED_CLEANING
    selected      = []
    for idx in eligible.index:
        if len(selected) >= SERVICE_LIMIT: break
        if d.loc[idx, "clean_flag"] == -1:
            if missed_budget <= 0: continue
            missed_budget -= 1
        selected.append(idx)
    for idx in eligible[eligible["brand_priority"] >= 4].index[:MIN_HIGH_BRAND]:
        if idx not in selected and len(selected) < SERVICE_LIMIT:
            selected.append(idx)
    d.loc[selected, "new_decision"] = "SERVICE"
    return d


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/trains", summary="Full induction list with all fields")
def get_trains():
    return df.fillna("").to_dict(orient="records")


@app.get("/metrics", summary="Fleet KPI summary for dashboard header")
def get_metrics():
    svc = df[df["final_decision"] == "SERVICE"]
    ibl = df[df["final_decision"] == "IBL"]
    return {
        "total":                int(len(df)),
        "service":              int((df["final_decision"] == "SERVICE").sum()),
        "standby":              int((df["final_decision"] == "STANDBY").sum()),
        "ibl":                  int((df["final_decision"] == "IBL").sum()),
        "total_shunting_hops":  int(svc["shunting_hops"].sum()),
        "avg_score":            round(float(df["score"].mean()), 2),
        "depot_a_service":      int(svc[svc["depot"] == "DepotA"].shape[0]),
        "depot_b_service":      int(svc[svc["depot"] == "DepotB"].shape[0]),
        "conflict_alerts":      int((df["conflict_alerts"].fillna("None") != "None").sum()),
        "must_induct_blocked":  int(
            df[(df["must_induct"].fillna(False).astype(bool)) &
               (df["final_decision"] == "IBL")].shape[0]
        ),
        "kpi_30day_avg":        round(float(_kpi["punctuality_pct"].mean()), 2),
        "kpi_target":           99.5,
    }


@app.get("/depot", summary="Depot layout for heatmap visualisation")
def get_depot():
    return [
        {
            "train_code":     r["train_code"],
            "depot":          r.get("depot", "DepotA"),
            "track":          int(r["track"]),
            "bay":            int(r["bay"]),
            "final_decision": r["final_decision"],
            "shunting_hops":  int(r["shunting_hops"]),
        }
        for _, r in df.iterrows()
    ]


@app.get("/kpi", summary="30-day punctuality KPI log")
def get_kpi():
    return _kpi.to_dict(orient="records")


@app.get("/alerts", summary="Active conflict alerts for supervisor attention")
def get_alerts():
    alerts = df[df["conflict_alerts"].fillna("None") != "None"][
        ["train_id", "train_code", "final_decision", "conflict_alerts",
         "must_induct", "sla_breach_risk"]
    ]
    return alerts.fillna("").to_dict(orient="records")


@app.get("/ai-decisions", summary="AI model induction decisions")
def get_ai_decisions():
    return pd.read_csv("data/ai_decisions.csv").fillna("").to_dict(orient="records")


@app.get("/ai-explanations", summary="SHAP-based natural language explanations per rake")
def get_ai_explanations():
    exp = pd.read_csv("data/shap_explanations.csv")[
        ["train_id", "train_code", "depot", "final_decision",
         "service_prob", "summary", "positive_factors",
         "negative_factors", "top_positive", "top_negative"]
    ]
    return exp.fillna("").to_dict(orient="records")

@app.get("/ml", summary="ML failure risk predictions")
def get_ml():
    return pd.read_csv("data/ml_predictions.csv").fillna("").to_dict(orient="records")


@app.get("/ml/rul", summary="Remaining Useful Life per rake")
def get_rul():
    ml = pd.read_csv("data/ml_predictions.csv")[["train_id", "train_code",
                                                   "risk_probability", "risk_label",
                                                   "rul_days"]]
    return ml.fillna("").to_dict(orient="records")


@app.get("/ml/timeseries/{train_id}", summary="90-day risk history for a single rake")
def get_timeseries(train_id: int):
    hist = pd.read_csv("data/fleet_risk_history.csv")
    rake = hist[hist["train_id"] == train_id][["day", "date", "risk_probability",
                                                "bogie_km", "brake_km_remaining",
                                                "failure_tomorrow", "km_today"]]
    return rake.fillna(0).to_dict(orient="records")


@app.get("/ml/fleet_trend", summary="Fleet-wide average risk trend over 90 days")
def get_fleet_trend():
    hist = pd.read_csv("data/fleet_risk_history.csv")
    trend = (hist.groupby("day")["risk_probability"]
               .agg(["mean", "max", "min"])
               .reset_index()
               .rename(columns={"mean": "avg_risk", "max": "max_risk", "min": "min_risk"}))
    return trend.round(3).to_dict(orient="records")


class Change(BaseModel):
    train_id: int
    type: str


class SimRequest(BaseModel):
    changes: List[Change]


@app.post("/simulate", summary="What-if scenario simulation")
def simulate(req: SimRequest):
    changes = [c.dict() for c in req.changes]
    sim     = _apply_changes(sim_base, changes)
    sim     = _recompute(sim)
    sim     = _select(sim)

    result = []
    for _, row in sim.iterrows():
        base_row = sim_base[sim_base["train_id"] == row["train_id"]].iloc[0]
        base_dec = base_row["final_decision"]
        new_dec  = row["new_decision"]
        result.append({
            "train_id":         int(row["train_id"]),
            "train_code":       row["train_code"],
            "base_score":       round(float(base_row["score"]), 2),
            "new_score":        round(float(row["new_score"]), 2),
            "score_delta":      round(float(row["new_score"]) - float(base_row["score"]), 2),
            "base_decision":    base_dec,
            "new_decision":     new_dec,
            "changed":          base_dec != new_dec,
            "risk_label":       str(row.get("risk_label", "")),
            "risk_probability": round(float(row.get("risk_probability", 0)), 3),
        })
    result.sort(key=lambda r: r["new_score"], reverse=True)
    return result
