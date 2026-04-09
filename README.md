# KMRL Train Induction Scheduler — Dev Branch

> This is the **dev** branch. Active development happens here.
> Stable, tested code is merged into **master**.

---

## Branch Strategy

| Branch | Purpose |
|---|---|
| `master` | Production-ready code — always runnable |
| `dev` | Active development, new features, experiments |

Workflow:
```
feature branch  →  dev  →  master
```

---

## What's in This Branch

All source code for the KMRL nightly rake induction planning system:

```
KMRL_train_scheduler/
├── backend/
│   ├── synthetic_data.py   # Fleet + 90-day time-series data generation
│   ├── rule_engine.py      # Hard constraint checks (fitness certs, IBL holds)
│   ├── scoring.py          # Multi-factor induction scoring
│   ├── optimizer.py        # LP optimisation via OR-Tools (SCIP)
│   ├── stabling.py         # Depot shunting optimisation (BFS + LP)
│   ├── risk_model.py       # XGBoost/RF failure prediction + RUL estimation
│   ├── simulator.py        # What-if scenario engine
│   ├── api.py              # FastAPI backend
│   └── requirements.txt
└── metro-dashboard/
    └── src/components/
        ├── Dashboard.js
        ├── Metrics.js
        ├── ScoreChart.js
        ├── RiskChart.js
        ├── DepotMap.js
        ├── TrainTable.js
        └── WhatIfPanel.js
```

---

## Local Setup

### Backend

```bash
cd backend
pip install -r requirements.txt

# Generate all data (run once)
python synthetic_data.py
python rule_engine.py
python scoring.py
python optimizer.py
python stabling.py
python risk_model.py
python simulator.py

# Start API
python -m uvicorn api:app --reload --port 8000
```

### Frontend

```bash
cd metro-dashboard
npm install
npm start
```

- API: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`
- Dashboard: `http://localhost:3000`

---

## Tech Stack

| Layer | Technology |
|---|---|
| Data generation | Python, NumPy, Pandas |
| Rule engine | Python |
| Optimisation | OR-Tools (SCIP LP solver) |
| ML pipeline | XGBoost, Random Forest, scikit-learn |
| API | FastAPI + Uvicorn |
| Dashboard | React, Recharts |

---

## ML Pipeline

- 90-day time-series: 25 rakes × 90 days = 2,250 rows
- 23 engineered features: rolling windows, lag features, bogie/brake wear ratios
- Temporal train/test split (days 0–71 train, 72–89 test — no data leakage)
- Best model: Random Forest (AUC 0.969)
- Outputs: failure probability, risk label, RUL in days, ML penalty for LP

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/trains` | Full induction list |
| GET | `/metrics` | Fleet KPI summary |
| GET | `/depot` | Depot layout |
| GET | `/alerts` | Active conflict alerts |
| GET | `/kpi` | 30-day punctuality log |
| GET | `/ml` | ML risk predictions |
| GET | `/ml/rul` | Remaining Useful Life per rake |
| GET | `/ml/timeseries/{id}` | 90-day risk history |
| GET | `/ml/fleet_trend` | Fleet-wide risk trend |
| POST | `/simulate` | What-if scenario |

---

## Contributing

1. Branch off `dev` for new features
2. Keep `master` clean — only merge when tested end-to-end
3. Generated files (`data/*.csv`, `*.pkl`, `*.png`) are gitignored — never commit them
