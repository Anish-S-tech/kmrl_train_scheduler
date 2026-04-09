# KMRL Train Induction Scheduler

An algorithm-driven decision-support platform for **Kochi Metro Rail Ltd (KMRL)** that automates the nightly rake induction planning process (21:00–23:00 IST window).

Replaces siloed spreadsheets and WhatsApp-based coordination with a reproducible, auditable, data-driven pipeline covering rule enforcement, LP optimisation, depot stabling, ML-based failure prediction, and what-if simulation.

---

## Problem

Every night, KMRL supervisors must decide which of 25 four-car trainsets enter revenue service at dawn, which remain on standby, and which are held in the **Inspection Bay Line (IBL)** for maintenance. The decision depends on six inter-dependent variables:

1. **Fitness Certificates** — validity windows from Rolling-Stock, Signalling, and Telecom departments
2. **Job-Card Status** — open vs closed work orders from IBM Maximo
3. **Branding Priorities** — advertiser SLA exposure-hour commitments
4. **Mileage Balancing** — km allocation to equalise bogie, brake-pad, and HVAC wear
5. **Cleaning Slots** — manpower and bay availability for interior deep-cleaning
6. **Stabling Geometry** — physical bay positions to minimise nightly shunting

---

## Architecture

```
synthetic_data.py   →  rule_engine.py  →  scoring.py  →  optimizer.py
                                                               ↓
simulator.py        ←  risk_model.py   ←  stabling.py  ←  api.py
                                                               ↓
                                                      metro-dashboard/
```

| Layer | Technology |
|---|---|
| Data generation | Python, NumPy, Pandas |
| Rule engine | Python (hard constraint checks) |
| Optimisation | OR-Tools (SCIP LP solver) |
| ML pipeline | XGBoost, Random Forest, scikit-learn |
| API | FastAPI + Uvicorn |
| Dashboard | React, Recharts |

---

## Project Structure

```
KMRL_train_scheduler/
├── backend/
│   ├── data/                   # Generated at runtime (gitignored)
│   ├── synthetic_data.py       # Fleet & 90-day time-series data generation
│   ├── rule_engine.py          # Hard constraint checks (fitness, IBL holds)
│   ├── scoring.py              # Multi-factor induction scoring
│   ├── optimizer.py            # LP optimisation (OR-Tools)
│   ├── stabling.py             # Depot shunting optimisation
│   ├── risk_model.py           # ML failure prediction + RUL estimation
│   ├── simulator.py            # What-if scenario engine
│   ├── api.py                  # FastAPI backend
│   └── requirements.txt
└── metro-dashboard/
    └── src/components/
        ├── Dashboard.js
        ├── Metrics.js
        ├── ScoreChart.js
        ├── RiskChart.js        # Failure risk + RUL + fleet trend
        ├── DepotMap.js
        ├── TrainTable.js
        └── WhatIfPanel.js
```

---

## Setup & Running

### 1. Install dependencies

```bash
# Python
cd backend
pip install -r requirements.txt

# Node
cd ../metro-dashboard
npm install
```

### 2. Generate all data

```bash
cd backend
python synthetic_data.py
python rule_engine.py
python scoring.py
python optimizer.py
python stabling.py
python risk_model.py
python simulator.py
```

### 3. Start the backend

```bash
cd backend
python -m uvicorn api:app --reload --port 8000
```

API docs available at `http://localhost:8000/docs`

### 4. Start the frontend

```bash
cd metro-dashboard
npm start
```

Dashboard opens at `http://localhost:3000`

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/trains` | Full induction list with all fields |
| GET | `/metrics` | Fleet KPI summary |
| GET | `/depot` | Depot layout for heatmap |
| GET | `/alerts` | Active conflict alerts |
| GET | `/kpi` | 30-day punctuality log |
| GET | `/ml` | ML risk predictions |
| GET | `/ml/rul` | Remaining Useful Life per rake |
| GET | `/ml/timeseries/{id}` | 90-day risk history for one rake |
| GET | `/ml/fleet_trend` | Fleet-wide average risk trend |
| POST | `/simulate` | What-if scenario simulation |

---

## ML Pipeline

- **Model**: Random Forest (AUC 0.969) vs XGBoost vs Logistic Regression
- **Data**: 90-day time-series, 25 rakes × 90 days = 2,250 rows
- **Features**: 23 features including rolling windows (3-day, 7-day), lag features, bogie/brake wear ratios
- **Split**: Temporal — train on days 0–71, test on days 72–89 (no data leakage)
- **Outputs**: Failure probability, risk label (HIGH/MEDIUM/LOW), RUL in days, ML penalty fed into LP optimiser

---

## Depots

| Depot | Location | Capacity |
|---|---|---|
| DepotA | Muttom | 15 rakes, 5 tracks × 3 bays |
| DepotB | Thiruvankulam | 10 rakes, 4 tracks × 3 bays |
