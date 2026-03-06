# Kochi Metro Depot Management System – Complete Project Documentation

> This document explains **every file**, **every module/library**, and **why each is needed** in the project.  
> Written for anyone who needs to understand the full codebase from scratch.

---

## Table of Contents

1. [Project Overview](#1-project-overview)  
2. [Architecture Diagram](#2-architecture-diagram)  
3. [Root-Level Files](#3-root-level-files)  
4. [Backend – server/](#4-backend--server)  
   - 4.1 [Entry Point & Configuration](#41-entry-point--configuration)  
   - 4.2 [Application Factory](#42-application-factory)  
   - 4.3 [Models (Database Layer)](#43-models-database-layer)  
   - 4.4 [Utilities](#44-utilities)  
   - 4.5 [Services (Business Logic)](#45-services-business-logic)  
   - 4.6 [Routes (API Endpoints)](#46-routes-api-endpoints)  
5. [Frontend – client/](#5-frontend--client)  
   - 5.1 [Build & Config Files](#51-build--config-files)  
   - 5.2 [Entry Point & Layout](#52-entry-point--layout)  
   - 5.3 [Pages](#53-pages)  
   - 5.4 [Components](#54-components)  
   - 5.5 [Services](#55-services)  
6. [Python Libraries (requirements.txt)](#6-python-libraries-requirementstxt)  
7. [JavaScript Libraries (package.json)](#7-javascript-libraries-packagejson)  
8. [Docker & Deployment](#8-docker--deployment)  
9. [Data Flow – How Everything Connects](#9-data-flow--how-everything-connects)

---

## 1. Project Overview

This is a **depot management system** for **Kochi Metro Rail Limited (KMRL)**. It handles:

- **Overnight optimisation** – Deciding which of the 25 trains go into service, standby, or maintenance (IBL) the next morning.
- **Departure scheduling** – Assigning trains to specific departure time-slots.
- **What-If analysis** – Testing "what happens if we swap train A with train B?" before actually doing it.
- **Operator management** – Assigning drivers to trains, handling leave, auto-reassignment.
- **Delay prediction** – Forecasting delays based on weather, station type, maintenance issues, and peak hours.
- **Parking management** – Tracking which train is in which bay, preventing collisions.

**Tech stack:**

| Layer | Technology | Why chosen |
|-------|-----------|-----------|
| Backend | Flask (Python) | Lightweight, easy to understand, industry standard for REST APIs |
| Database | MongoDB | Document-oriented DB; trains/operators fit naturally as JSON documents |
| Optimisation | Google OR-Tools CP-SAT | Industry-grade constraint satisfaction solver for scheduling problems |
| Frontend | React + TypeScript | Component-based UI with type safety |
| Build tool | Vite | Fastest dev server and bundler for React |
| HTTP client | Axios | Promise-based HTTP requests with interceptors |
| Charts | Recharts | React-native charting library |
| Icons | Lucide React | Lightweight, tree-shakeable icon set |

---

## 2. Architecture Diagram

```
┌─────────────────────────────────┐
│         React Frontend          │
│  (Vite dev server :5173)        │
│                                 │
│  Pages → API service → Axios ───┼──── /api/* ────┐
└─────────────────────────────────┘                │
                                                   ▼
                                    ┌──────────────────────────┐
                                    │     Flask Backend         │
                                    │   (Python :5000)          │
                                    │                          │
                                    │  9 Blueprints (routes)   │
                                    │  6 Services (logic)      │
                                    │  2 Utils (constants,     │
                                    │          graph)          │
                                    │  2 Models (db, schemas)  │
                                    │           │              │
                                    │           ▼              │
                                    │     PyMongo driver       │
                                    └───────────┬──────────────┘
                                                │
                                                ▼
                                    ┌──────────────────────────┐
                                    │     MongoDB :27017       │
                                    │                          │
                                    │  Collections:            │
                                    │  - trains                │
                                    │  - depots                │
                                    │  - operators             │
                                    │  - parking_assignments   │
                                    │  - optimization_results  │
                                    │  - snapshots             │
                                    └──────────────────────────┘
```

---

## 3. Root-Level Files

### `docker-compose.yml`

**What it does:** Defines three Docker containers (MongoDB, Flask backend, React frontend) that can be started with one command (`docker compose up`).

**Why we need it:** Without Docker, every team member would need to install Python, Node.js, and MongoDB manually. Docker makes the setup one-command.

**Key sections:**
- `mongodb` service – runs MongoDB 7 with persistent storage (`mongo_data` volume)
- `backend` service – builds the Flask app, connects to MongoDB via internal Docker network
- `frontend` service – builds the React app, serves it via Nginx, proxies `/api` to Flask

### `README.md`

**What it does:** Project description, setup instructions, API endpoint reference, folder structure.

**Why we need it:** First thing anyone reads when they open the repo. Contains everything needed to get started.

---

## 4. Backend – `server/`

### 4.1 Entry Point & Configuration

#### `server/run.py`

```python
from app import create_app
app = create_app()
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
```

**What it does:** The file you execute to start the server (`python run.py`).

**Why we need it:** Every Python web app needs an entry point. It calls `create_app()` (the factory function) and starts Flask's built-in development server on port 5000.

**Key details:**
- `host="0.0.0.0"` makes the server accessible from any network interface (required for Docker)
- `debug=True` enables auto-reload when you change code

---

#### `server/config.py`

**What it does:** Stores all configuration settings (database URL, secret key, upload limits, etc.) in Python classes.

**Why we need it:** Keeps secrets and settings out of business logic. Different environments (development vs production) can have different configs.

**Modules used:**
- `os` (Python standard library) — reads environment variables
- `python-dotenv` (`dotenv`) — loads variables from a `.env` file so you don't hardcode secrets

**Key settings:**
| Setting | Purpose |
|---------|---------|
| `MONGO_URI` | MongoDB connection string (default: `localhost:27017/kochi_metro`) |
| `SECRET_KEY` | Used for signing sessions/tokens |
| `CORS_ORIGINS` | Which frontend URLs are allowed to call the API |
| `UPLOAD_FOLDER` | Where uploaded CSV/XLSX files are saved |
| `MAX_CONTENT_LENGTH` | 16 MB upload limit to prevent abuse |
| `ML_MODELS_DIR` | Future directory for trained ML models |

---

#### `server/.env.example`

**What it does:** Template showing which environment variables to set.

**Why we need it:** New developers know what to put in their `.env` file. The `.env` file itself is NOT committed to git (contains secrets).

---

#### `server/requirements.txt`

**What it does:** Lists every Python package the backend needs, with exact version numbers.

**Why we need it:** Running `pip install -r requirements.txt` installs all dependencies. Pinned versions prevent "works on my machine" problems.

*(Each library is explained in detail in Section 6.)*

---

#### `server/Dockerfile`

**What it does:** Instructions for building the Flask backend into a Docker container.

**Why we need it:** Docker needs a recipe to create the container image.

**Steps:**
1. Start from Python 3.12 slim image (small Linux + Python)
2. Copy `requirements.txt` and install packages
3. Copy all server code
4. Expose port 5000
5. Run `python run.py`

---

### 4.2 Application Factory

#### `server/app/__init__.py`

**What it does:** Contains the `create_app()` function — the central entry point that assembles the entire Flask application.

**Why we need it:** The "application factory" pattern lets us create multiple app instances (for testing, different configs, etc.) instead of using a global `app` object.

**What happens inside `create_app()`:**

1. **Create Flask instance** → `Flask(__name__)`
2. **Load config** → reads from `config.py` based on `FLASK_ENV` environment variable
3. **Initialise MongoDB** → `mongo.init_app(app)` connects PyMongo to the database
4. **Enable CORS** → allows the React frontend (different port) to call the API
5. **Create upload folder** → ensures file upload directory exists
6. **Register 9 blueprints** → each blueprint is a group of related API endpoints

**Modules used:**
- `flask.Flask` — the web framework
- `flask_cors.CORS` — Cross-Origin Resource Sharing (lets frontend on port 5173 talk to backend on port 5000)
- `flask_pymongo.PyMongo` — MongoDB integration for Flask

**Why Flask CORS is critical:** Browsers block requests from `localhost:5173` to `localhost:5000` by default (security policy). CORS headers tell the browser "it's okay, allow these requests."

---

### 4.3 Models (Database Layer)

#### `server/app/models/schemas.py`

**What it does:** Defines the *shape* of every document stored in MongoDB using Marshmallow schemas.

**Why we need it:** MongoDB is "schema-less" — it accepts any JSON. Without validation, invalid data could crash the system. Marshmallow validates incoming data before it reaches the database.

**Modules used:**
- `marshmallow.Schema` — base class for defining document shapes
- `marshmallow.fields` — defines field types (Str, Int, Float, Date, List, Dict, Nested)
- `marshmallow.validate` — validation rules (OneOf, Range)
- `enum.Enum` — Python enums for fixed-value fields

**Schemas defined:**

| Schema | Purpose |
|--------|---------|
| `FitnessCertSchema` | A single fitness certificate (department, issue/expiry dates, status) |
| `JobCardSchema` | A maintenance job card (ID, description, criticality, estimated hours) |
| `BrandingContractSchema` | Advertising contract on a train (brand name, exposure hours, deadline) |
| `MileageSchema` | Kilometre readings for bogie, brake pad, HVAC |
| `ThresholdsSchema` | Maximum km before mandatory maintenance |
| `TrainSchema` | **The main train document** – contains all above as sub-documents |
| `DepotSchema` | Physical depot layout (parking tracks, IBL bays, connections) |
| `OperatorSchema` (in code) | Operator details (name, shift, spare status, leave status) |

**Enums defined:**
- `CertStatus` — `valid` or `expired`
- `Department` — `rolling_stock`, `signalling`, `telecom`
- `Criticality` — `critical`, `high`, `medium`, `low`
- `TrainStatus` — `in_service`, `standby`, `ibl`, `cleaning`, `parking`

---

#### `server/app/models/db.py`

**What it does:** Thin wrapper functions around PyMongo for all database operations (CRUD).

**Why we need it:** Route handlers should not contain raw MongoDB queries. This file centralises database access so if we switch databases, only this file changes.

**Modules used:**
- `app.mongo` — the PyMongo instance created in `__init__.py`
- `bson.ObjectId` — MongoDB's internal ID format (needs conversion to string for JSON)
- `datetime` — timestamps for parking assignments

**Key functions:**

| Function | What It Does |
|----------|-------------|
| `_serialize(doc)` | Converts MongoDB `ObjectId` to string so it works in JSON responses |
| `get_all_trains()` | Returns every train document from the `trains` collection |
| `get_train(train_id)` | Finds one train by its `train_id` field |
| `upsert_train(doc)` | Insert if new, update if exists (keyed on `train_id`) |
| `bulk_upsert_trains(trains)` | Batch insert/update using `bulk_write` for speed |
| `get_depots()` | Returns all depot documents |
| `upsert_depot(doc)` | Insert/update depot (keyed on `name`) |
| `get_all_operators()` | Returns all operator documents |
| `bulk_upsert_operators(ops)` | Batch save operators |
| `get_parking_assignments()` | Returns active parking assignments |
| `upsert_parking(assignment)` | Save/update a parking slot for a train |
| `release_parking(train_id)` | Mark a parking slot as inactive (train left) |
| `save_optimization_result(doc)` | Saves Layer 1 or Layer 2 results to MongoDB |
| `get_latest_optimization(layer)` | Gets the most recent optimisation result |
| `save_snapshot(data)` | Creates a historical record (audit trail) |

---

### 4.4 Utilities

#### `server/app/utils/constants.py`

**What it does:** Stores every constant value used across the system — station names, weights, thresholds, fleet sizes, timetable settings.

**Why we need it:** Magic numbers and strings scattered across code are bugs waiting to happen. One central file means changing "25 trains" or "7.5 min headway" requires editing one line.

**Key constants:**

| Constant | Value | Purpose |
|----------|-------|---------|
| `STATIONS` | 25 station names | Complete Kochi Metro route (Aluva ↔ Pettah) |
| `STATION_TYPES` | terminal/major/residential/etc | Used by delay predictor (terminals get more delay) |
| `DEFAULT_THRESHOLDS` | bogie:15000, brake_pad:13000, hvac:15000 | Maximum km before forced maintenance |
| `READINESS_WEIGHTS` | fitness:0.30, jobs:0.30, mileage:0.20, branding:0.10, cleaning:0.10 | How much each factor matters in readiness score |
| `DEFAULT_FLEET_SIZE` | 25 | Number of trains in KMRL fleet |
| `DEFAULT_SERVICE_TRAINS` | 18 | How many trains run daily |
| `DEFAULT_STANDBY_TRAINS` | 4 | Backup trains ready to swap in |
| `PEAK_HEADWAY_MIN` | 7.5 | Minutes between trains during rush hour |
| `DEPARTURE_SLOTS` | 10 | Number of morning departure slots |
| `SHIFTS` | EARLY 06:00–14:00, LATE 14:00–22:00 | Operator shift times |
| `DELAY_KEYWORDS` | brake, door, traction, etc. | Words in job card descriptions that suggest delay risk |

---

#### `server/app/utils/depot_graph.py`

**What it does:** Represents the physical depot as a graph and finds shortest paths between locations (tracks, bays, exits).

**Why we need it:** When assigning trains to parking tracks, we need to know how many "shunting moves" a train needs to reach the exit. This uses BFS (Breadth-First Search) on the graph.

**Modules used:**
- `collections.deque` — efficient queue for BFS traversal
- `typing` — type hints for function signatures

**Key class: `DepotGraph`**

| Method | What It Does |
|--------|-------------|
| `shortest_path(src, dst)` | Returns (distance, path) from one location to another using BFS |
| `all_distances_from(src)` | BFS distances from one location to every reachable location |

**Example:** If a train is on track PT08 and needs to reach EXIT02, BFS tells us it takes 4 moves through PT09 → PT10 → PT11 → EXIT02.

---

### 4.5 Services (Business Logic)

Services contain the core intelligence of the system. Routes (Section 4.6) are thin — they receive HTTP requests, call services, and return results.

#### `server/app/services/layer1_service.py` (~490 lines)

**What it does:** The overnight optimisation engine. This is the **most important file** in the project.

**Why we need it:** Every night, depot managers must decide which trains run tomorrow, which stay as backup, which go into maintenance, in what order they're cleaned, and where they're parked. This automates all those decisions.

**Modules used:**
- `ortools.sat.python.cp_model` — Google OR-Tools Constraint Programming SAT solver
- `math`, `uuid`, `datetime`, `logging` — Python standard library
- `collections.defaultdict` — auto-creates missing dict keys
- `app.utils.constants` — readiness weights, fleet sizes
- `app.utils.depot_graph.DepotGraph` — shortest path for parking

**Four major functions:**

**1. `readiness_score(train)` — Calculate train readiness (0–100)**

Computes a weighted average of 5 sub-scores:

| Component (Weight) | Logic |
|---------------------|-------|
| Fitness certificates (30%) | Any expired cert → 0 points |
| Job cards (30%) | Each critical card ×0, high ×0.5, medium ×0.75, low ×0.9 |
| Mileage (20%) | How close to maintenance threshold (100% used = 0 points) |
| Branding (10%) | How urgent branding deadlines are |
| Cleaning (10%) | Days since last deep clean (loses 15 points per day) |

**2. `optimise_assignments(trains)` — Assign trains to roles using CP-SAT**

This is a **constraint satisfaction problem**:
- **Variables:** For each train, a boolean for each role (service/standby/IBL)
- **Constraints:**
  - Each train gets exactly one role
  - Trains with expired certs or critical issues MUST go to IBL
  - Exactly 18 service, 4 standby (remaining = IBL)
  - IBL capacity ≤ 5
- **Objective:** Maximise total readiness of service trains
- **Fallback:** If solver fails, uses greedy sorting (highest readiness first)

**3. `generate_cleaning_schedule(trains, crew_count)` — Plan overnight cleaning**

- Sorts trains by "days since last deep clean" (oldest first)
- Assigns to crews in round-robin (3 crews clean in parallel)
- Each crew slot records start time, end time, train ID

**4. `assign_parking(trains, assignment, depot_layout)` — Minimise shunting**

- Service trains → tracks closest to exit (leave first in morning)
- Standby trains → next closest tracks
- IBL trains → IBL maintenance bays
- Tracks `DepotGraph.shortest_path()` to find exit distance
- Counts total shunting moves needed

---

#### `server/app/services/layer2_service.py` (~210 lines)

**What it does:** Assigns service trains to specific departure time-slots.

**Why we need it:** After Layer 1 decides WHICH trains run, Layer 2 decides WHEN each one departs. Trains with higher readiness and better parking positions (front of bay) should depart first.

**Modules used:**
- `holidays` — Python library with public holiday calendars for every country/state
- `ortools.sat.python.cp_model` — CP-SAT solver for slot assignment
- `datetime`, `uuid`, `logging` — standard library

**Key functions:**

**1. `timetable_config(service_date)` — Get timetable for a date**
- Uses `holidays.India(subdiv="KL")` to check if the date is a Kerala public holiday
- Weekday: first service 07:30, peak headway 7.5 min
- Holiday: first service 06:00, relaxed headway 9.75 min
trains ─────────────────────┐
  • train_id (key)          │
  • fitness_certificates    │──→ read by Layer 1 for readiness scoring
  • job_cards               │──→ read by delay_service for delay keywords
  • current_mileage         │──→ read by delay_service for wear factor
  • branding_contracts      │
  • cleaning_records        │
                            │
operators ──────────────────┤
  • operator_id (key)       │──→ assigned to trains via departure_schedule
  • shift (EARLY/LATE)      │
  • is_spare, is_on_leave   │
                            │
parking_assignments ────────┤
  • train_id (key)          │──→ set by Layer 1, managed via nightly routes
  • bay_id, is_active       │
                            │
optimization_results ───────┤
  • layer (1 or 2)          │──→ Layer 1 feeds Layer 2; both feed What-If,
  • run_date                │    Predictions, Operators
  • readiness_scores        │
  • departure_schedule      │
                            │
depots ─────────────────────┤
  • name, parking_tracks    │──→ depot layout used by Layer 1 graph solver
  • ibl_bays, connections   │
                            │
historical_snapshots ───────┘
  • created_at, source      ──→ audit trail for seeds/uploadstrains ─────────────────────┐
  • train_id (key)          │
  • fitness_certificates    │──→ read by Layer 1 for readiness scoring
  • job_cards               │──→ read by delay_service for delay keywords
  • current_mileage         │──→ read by delay_service for wear factor
  • branding_contracts      │
  • cleaning_records        │
                            │
operators ──────────────────┤
  • operator_id (key)       │──→ assigned to trains via departure_schedule
  • shift (EARLY/LATE)      │
  • is_spare, is_on_leave   │
                            │
parking_assignments ────────┤
  • train_id (key)          │──→ set by Layer 1, managed via nightly routes
  • bay_id, is_active       │
                            │
optimization_results ───────┤
  • layer (1 or 2)          │──→ Layer 1 feeds Layer 2; both feed What-If,
  • run_date                │    Predictions, Operators
  • readiness_scores        │
  • departure_schedule      │
                            │
depots ─────────────────────┤
  • name, parking_tracks    │──→ depot layout used by Layer 1 graph solver
  • ibl_bays, connections   │
                            │
historical_snapshots ───────┘
  • created_at, source      ──→ audit trail for seeds/uploadstrains ─────────────────────┐
  • train_id (key)          │
  • fitness_certificates    │──→ read by Layer 1 for readiness scoring
  • job_cards               │──→ read by delay_service for delay keywords
  • current_mileage         │──→ read by delay_service for wear factor
  • branding_contracts      │
  • cleaning_records        │
                            │
operators ──────────────────┤
  • operator_id (key)       │──→ assigned to trains via departure_schedule
  • shift (EARLY/LATE)      │
  • is_spare, is_on_leave   │
                            │
parking_assignments ────────┤
  • train_id (key)          │──→ set by Layer 1, managed via nightly routes
  • bay_id, is_active       │
                            │
optimization_results ───────┤
  • layer (1 or 2)          │──→ Layer 1 feeds Layer 2; both feed What-If,
  • run_date                │    Predictions, Operators
  • readiness_scores        │
  • departure_schedule      │
                            │
depots ─────────────────────┤
  • name, parking_tracks    │──→ depot layout used by Layer 1 graph solver
  • ibl_bays, connections   │
                            │
historical_snapshots ───────┘
  • created_at, source      ──→ audit trail for seeds/uploads
**Why `holidays` library:** KMRL runs a different schedule on Onam, Christmas, Republic Day, etc. This library knows all Indian/Kerala holidays automatically.

**2. `schedule_departures(layer1_result)` — CP-SAT optimisation**
- **Variables:** Boolean `x[train][slot]` — train T in slot S?
- **Constraints:** Each train ≤ 1 slot, each slot ≤ 1 train
- **Objective:** Maximise `readiness × 10 + position_bonus + priority_bonus`
  - Front-of-bay trains get +1600 (they can leave without moving other trains)
  - High-readiness trains in early slots get +2000

---

#### `server/app/services/whatif_service.py` (~160 lines)

**What it does:** Evaluates "what if we swap a scheduled train with a standby train?" before actually making the change.

**Why we need it:** Depot managers may want to swap trains due to last-minute changes. This tells them the risks before they commit.

**Modules used:**
- `app.services.layer1_service.readiness_score` — re-uses readiness calculation
- `datetime`, `logging` — standard library

**Key functions:**

**1. `generate_swap_scenarios(layer1_result)` — Create all possible swaps**
- For each service train × each standby train → one scenario
- Calculates readiness delta (positive = improvement)
- Returns top 20 sorted by best improvement

**2. `analyse_swap(scheduled_train, standby_train)` — Deep risk analysis**

Checks four risk categories:
| Risk | Severity | Trigger |
|------|----------|---------|
| Safety | Critical | Standby has expired fitness certificate |
| Maintenance | Critical/High | Standby has critical/high job cards |
| Mileage | High/Medium | Standby near maintenance threshold (>95%) |
| Shunting | Info | Extra moves needed to swap positions |

**Recommendation logic:**
- Any critical risk → `REJECTED`
- Readiness improves >3 points, no critical risks → `ACCEPTED`
- Marginal change (±3 points) → `REVIEW_REQUIRED`
- Readiness drops >3 points → `REJECTED`

---

#### `server/app/services/operator_service.py` (~200 lines)

**What it does:** Manages train operators — generating staff, assigning them to trains, handling leave.

**Why we need it:** Each train needs a driver. When someone calls in sick, their train must automatically get reassigned to a spare operator.

**Modules used:**
- `random` — generates synthetic operator data (names, contacts)
- `uuid`, `datetime` — IDs and timestamps
- `app.utils.constants.SHIFTS` — shift timing definitions
- `app.utils.constants.STATIONS` — station list for trip schedules

**Key functions:**

**1. `generate_operators(count=60)` — Create synthetic operators**
- 60 operators split across 2 shifts (EARLY, LATE)
- 20% per shift are "spare" operators (backup drivers)
- Random Kerala names, phone numbers, licence expiry dates

**2. `assign_duties(operators, departure_schedule, shift)` — Match operators to trains**
- Regular (non-spare) operators assigned first
- If not enough regulars, spares fill in
- Each duty includes:
  - Train assignment
  - Trip schedule (4 rotations × forward + return)
  - Pre-departure checklist (brake test, doors, PA system, etc.)
  - Emergency contacts

**3. `handle_leave(operators, operator_id)` — Auto-reassignment**
- Marks operator as on leave
- Finds a spare in the same shift
- Transfers the train assignment to the spare
- If no spare available, returns a warning

---

#### `server/app/services/seeder.py` (~200 lines)

**What it does:** Generates realistic synthetic data for 25 trains and the depot layout.

**Why we need it:** The system needs data to work. Instead of waiting for real KMRL data, this creates realistic fake data so developers and demos can use the system immediately.

**Modules used:**
- `random` — controlled randomisation (seed=42 for reproducible data)
- `datetime`, `timedelta` — date generation
- `app.utils.constants.DEFAULT_THRESHOLDS` — mileage limits

**Key functions:**

**1. `generate_train(train_id)` — Create one train**

Generates with realistic distributions:
- Fitness certificates: 10% chance each is expired
- Job cards: 0-3 cards, 8% critical, 18% high, 34% medium, 40% low
- Branding: 45% chance of having a contract
- Mileage: random between 6000–15100 km (some near/over threshold)
- Status: auto-set to `ibl` if any safety issue, otherwise random

**2. `generate_fleet()` — Create all 25 trains (TM001–TM025)**

**3. `generate_depot_layout()` — Build Muttom depot**
- 12 parking tracks (PT01–PT12), capacity 2 each
- 5 IBL maintenance bays (IBL01–IBL05)
- 2 exit points (EXIT01, EXIT02)
- Connection graph: which tracks connect to which (used by DepotGraph for BFS)

---

#### `server/app/services/delay_service.py` (~250 lines)

**What it does:** Builds a full daily rotation timetable and predicts delays at each station.

**Why we need it:** Depot managers need to know which trains might be late and why, so they can take preventive action. This is a rule-based prediction model (ML upgrade path available).

**Modules used:**
- `random` — weather simulation, delay probability
- `math`, `datetime` — calculations and timestamps
- `app.utils.constants` — station list, station types, delay keywords

**Key functions:**

**1. `build_rotation_schedule(departure_schedule, trains)` — Create full day timetable**
- Each train does 8 rotations per day
- Each rotation = forward (Aluva→Pettah) + return (Pettah→Aluva)
- 25 stations × 2 min between stations = ~50 min each way
- 5 min turnaround at terminals
- Synthetic weather assigned to each station visit

**2. `predict_delays_for_schedule(rotation_schedule, trains)` — Predict delays**

Five delay factors:

| Factor | How It Affects Delay |
|--------|---------------------|
| Weather | Heavy rain/thunderstorm adds 0.4×severity minutes |
| Station type | Terminals and interchanges add 0.3–1.0 min (more passengers) |
| Job cards | Delay-related keywords (brake, door, etc.) add 0.3× criticality |
| Peak hours | 8-10 AM and 5-7 PM multiply delay by 1.15 |
| Mileage fatigue | Trains near threshold get up to +30% delay (worn components) |

Each station has a 15% base chance of delay, with severity:
- 66% of delays: minor (0.1–1.0 min)
- 27% of delays: moderate (1.0–3.0 min)
- 6% of delays: significant (3.0–5.0 min)
- 1% of delays: severe (5.0–8.0 min, capped at 20 min)

---

### 4.6 Routes (API Endpoints)

Routes are **thin controllers** — they receive HTTP requests, validate input, call services, and return JSON responses. All routes are grouped into Flask **Blueprints** (each blueprint is a modular group of related endpoints).

#### `server/app/routes/health.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET | Returns "API is running" (quick check) |
| `/health` | GET | Returns version, status, and list of capabilities |

**Why we need it:** Load balancers and monitoring tools ping `/health` to check if the server is alive.

---

#### `server/app/routes/trains.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/trains/` | GET | List all 25 trains with full details |
| `/api/trains/<id>` | GET | Get one train by ID (e.g., TM001) |
| `/api/trains/` | POST | Create or update a single train |
| `/api/trains/bulk` | POST | Batch insert/update multiple trains |

**Why we need it:** Basic CRUD for the train fleet — the foundation everything else works on.

---

#### `server/app/routes/optimize.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/optimize/run` | POST | Run Layer 1 optimisation (CP-SAT solver) |
| `/api/optimize/results` | GET | Get latest saved optimisation results |
| `/api/optimize/readiness/<id>` | GET | Calculate readiness for one specific train |

**Why we need it:** The core overnight decision-making. Calling `/run` triggers the full pipeline: readiness → assignment → cleaning → parking.

**Important detail:** The route also includes `_default_depot_layout()` which builds a depot graph if none exists in the database.

---

#### `server/app/routes/schedule.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/schedule/run` | POST | Run Layer 2 departure scheduling |
| `/api/schedule/results` | GET | Get latest schedule |
| `/api/schedule/timetable` | GET | Get timetable config (weekday vs holiday) |

**Why we need it:** Depends on Layer 1 results. Assigns service trains to specific departure times.

**Dependency:** `/schedule/run` requires Layer 1 to have been run first (reads from `optimization_results`).

---

#### `server/app/routes/whatif.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/whatif/standby-trains` | GET | List standby trains with readiness |
| `/api/whatif/scenarios` | GET | Generate all swap possibilities |
| `/api/whatif/analyze` | POST | Deep analysis of a specific swap |

**Why we need it:** Lets managers test swap scenarios without committing. The `/analyze` endpoint takes two train IDs and returns risks, recommendation, and fuel cost.

---

#### `server/app/routes/onboarding.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/onboarding/depot` | GET | List depots |
| `/api/onboarding/depot` | POST | Create/update a depot |
| `/api/onboarding/depot` | DELETE | Delete a depot |
| `/api/onboarding/seed` | POST | Populate DB with 25 synthetic trains |
| `/api/onboarding/upload` | POST | Upload CSV/XLSX files to import train data |

**Why we need it:** Initial system setup. Seeding is for development/demos. Upload is for production — KMRL staff upload maintenance spreadsheets.

**File upload parsing:** Uses `pandas` to read CSV/XLSX, then merges rows into unified train documents. Supports fitness certs, job cards, mileage, cleaning, and stabling data.

**Modules used in this route:**
- `werkzeug.utils.secure_filename` — prevents directory traversal attacks in filenames
- `pandas` — reads CSV and Excel files into DataFrames

---

#### `server/app/routes/nightly.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/nightly/trains` | GET | List all train IDs |
| `/api/nightly/train/<id>/fitness` | GET | Get fitness cert status with days remaining |
| `/api/nightly/department/<dept>/invalid-certificates` | GET | Find expired certs by department |
| `/api/nightly/update/train` | POST | Update a train's certificates, cleaning, position |
| `/api/nightly/parking/bays` | GET | List all parking bays (12 stabling + 5 IBL) |
| `/api/nightly/parking/assignments` | GET | Current parking assignments |
| `/api/nightly/parking/assignment` | POST | Create/update parking (with collision detection) |
| `/api/nightly/parking/release/<id>` | DELETE | Release a parking spot |

**Why we need it:** Daily operational management — updating certificates, checking which certs expire when, managing physical parking positions.

**Collision detection:** When assigning parking, the system checks if another train already occupies that bay+position. Returns HTTP 409 (Conflict) if so.

---

#### `server/app/routes/operators.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/operators/` | GET | List all operators (auto-seeds 60 if empty) |
| `/api/operators/<id>` | GET | Get one operator |
| `/api/operators/<id>/duty` | GET | Get full duty schedule for an operator |
| `/api/operators/duties` | GET | All duties for both shifts |
| `/api/operators/leave` | POST | Mark operator on leave (auto-reassign to spare) |

**Why we need it:** Links operators to trains. The leave endpoint is especially important — when someone calls in sick at 5 AM, the system automatically finds a spare.

---

#### `server/app/routes/predictions.py`

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/predictions/rotation` | GET | Full rotation timetable for all service trains |
| `/api/predictions/delays` | GET | Delay predictions for every station visit |

**Why we need it:** Proactive delay management. If the system predicts 8 minutes of delay on train TM005 during rain at Vytilla interchange, the control room can adjust.

**Dependency:** Requires Layer 2 to have been run first.

---

## 5. Frontend – `client/`

### 5.1 Build & Config Files

#### `client/package.json`

**What it does:** Lists project metadata, npm scripts, and all JavaScript dependencies.

**Key scripts:**
- `npm run dev` — starts Vite development server with hot reload
- `npm run build` — creates production bundle in `dist/`
- `npm run preview` — previews production build locally

---

#### `client/vite.config.ts`

**What it does:** Configures Vite (the build tool).

**Key settings:**
- `plugins: [react()]` — enables React JSX/TSX support
- `server.port: 5173` — development server port
- `server.proxy: { '/api': 'http://localhost:5000' }` — forwards all `/api/*` requests to Flask

**Why the proxy matters:** During development, React runs on :5173 and Flask on :5000. The proxy makes it seem like they're one server — no CORS issues, no hardcoded URLs.

---

#### `client/tsconfig.json`

**What it does:** Configures TypeScript compiler settings.

**Key settings:**
- `target: ES2020` — modern JavaScript features
- `jsx: react-jsx` — enables JSX without importing React in every file
- `strict: true` — enables all TypeScript strict checks
- `paths: { "@/*": ["src/*"] }` — allows imports like `@/components/Navbar`

---

#### `client/index.html`

**What it does:** The single HTML file that loads the entire React application.

**Why we need it:** React is a Single Page Application (SPA). This one HTML file loads the JavaScript bundle, which renders all pages dynamically.

---

#### `client/Dockerfile`

**What it does:** Multi-stage Docker build for production frontend.

**Stages:**
1. **Build stage:** Install npm packages, run `npm run build` → produces static files in `dist/`
2. **Serve stage:** Copy built files into Nginx (web server), serve on port 80

---

#### `client/nginx.conf`

**What it does:** Configures Nginx to serve the React SPA and proxy API calls.

**Key rules:**
- `try_files $uri $uri/ /index.html` — all routes go to index.html (React Router handles routing)
- `location /api/` → forwards to `http://backend:5000/api/` (Docker service name)

---

### 5.2 Entry Point & Layout

#### `client/src/main.tsx`

**What it does:** JavaScript entry point — mounts React into the DOM.

**Modules used:**
- `react-dom/client.createRoot` — React 19 rendering API
- `react-router-dom.BrowserRouter` — enables client-side routing (URL changes without page reload)

---

#### `client/src/index.css`

**What it does:** Global CSS styles — dark theme, card styles, grid layouts, badges, buttons.

**Why we need it:** Provides consistent styling across all pages. Uses CSS variables and utility classes instead of a full CSS framework.

**Key style patterns:**
- Dark background (`#0f172a`), light text (`#f8fafc`)
- `.card` — glass-morphism cards with subtle border and backdrop blur
- `.btn-primary` / `.btn-secondary` / `.btn-danger` — button variants
- `.badge-green` / `.badge-yellow` / `.badge-red` / `.badge-blue` — status indicators
- `.grid-2` / `.grid-3` / `.grid-auto` — responsive grid layouts

---

#### `client/src/App.tsx`

**What it does:** Defines all 9 routes (URL → Page mapping) and wraps them with the Navbar.

**Modules used:**
- `react-router-dom.Routes` / `Route` — maps URL paths to page components
- All 9 page components (Home, Dashboard, Layer1, etc.)
- `Navbar` component

**Routes:**

| Path | Page Component | Purpose |
|------|---------------|---------|
| `/` | Home | Landing page with feature cards |
| `/dashboard` | Dashboard | Overview with stats and readiness |
| `/layer1` | Layer1 | Run/view overnight optimisation |
| `/layer2` | Layer2 | Run/view departure scheduling |
| `/whatif` | WhatIf | Swap analysis |
| `/trains` | Trains | Fleet inventory |
| `/parking` | Parking | Bay map |
| `/operators` | Operators | Staff management |
| `/predictions` | Predictions | Delay forecasting |

---

### 5.3 Pages

Each page is a React component that:
1. Calls the API (via `api.ts`)
2. Stores response data in `useState`
3. Renders the data with interactive UI

#### `client/src/pages/Home.tsx`

**Purpose:** Landing page — project description, feature cards, "Seed Data" button.

**Key behaviour:**
- Clicking "Seed Sample Data" calls `POST /api/onboarding/seed`
- Feature cards navigate to their respective pages
- Hover animation on cards (translateY -4px)

**Modules used:** `react-router-dom.useNavigate`, `lucide-react` icons, `api.seedData`

---

#### `client/src/pages/Dashboard.tsx`

**Purpose:** Overview showing key metrics (total fleet, in-service, standby, IBL, departure slots, shunting moves) and readiness score cards.

**Key behaviour:**
- Loads 3 API calls in parallel: `getOptimizationResults`, `getScheduleResults`, `getTrains`
- Uses `Promise.allSettled` so it works even if some APIs haven't been run yet
- Colour-coded readiness scores: green ≥70, yellow ≥40, red <40

---

#### `client/src/pages/Layer1.tsx`

**Purpose:** Run and view Layer 1 overnight optimisation.

**Key behaviour:**
- "Run Optimisation" button → `POST /api/optimize/run`
- "Load Latest" button → `GET /api/optimize/results`
- Two-column layout: readiness scores (left) + cleaning schedule (right)
- Scrollable lists with role badges (service/standby/IBL)

---

#### `client/src/pages/Layer2.tsx`

**Purpose:** Run and view Layer 2 departure scheduling.

**Key behaviour:**
- Shows timetable info header (service type, first/last service, peak headway)
- Departure schedule table with clock icons, readiness scores, track/position info
- Colour-coded readiness in table cells

---

#### `client/src/pages/WhatIf.tsx`

**Purpose:** Explore and analyse train swaps.

**Key behaviour:**
- Left panel: swap scenarios list with readiness delta and "Analyze" button
- Right panel: detailed analysis result (recommendation, risks, fuel cost)
- `ACCEPTED` → green check, `REJECTED` → red X, `REVIEW_REQUIRED` → yellow warning
- Risk list colour-coded by severity

---

#### `client/src/pages/Trains.tsx`

**Purpose:** Fleet inventory with search and drill-down.

**Key behaviour:**
- Search bar filters by train ID or status
- Left panel: scrollable train cards with status badge
- Right panel (sticky): selected train's full details
  - Fitness certificates with valid/expired badges
  - Mileage progress bars (coloured by proximity to threshold)
  - Job cards with criticality badges

---

#### `client/src/pages/Parking.tsx`

**Purpose:** Visual parking bay map.

**Key behaviour:**
- Top section: 12 stabling bays (PT01–PT12) in auto grid
  - Green tint if occupied, shows train IDs and positions
  - Grey if empty
- Bottom section: 5 IBL maintenance bays (IBL01–IBL05)
  - Red tint if occupied

---

#### `client/src/pages/Operators.tsx`

**Purpose:** Operator management — list, duty details, leave.

**Key behaviour:**
- Left panel: searchable operator list with shift info, spare/leave indicators
- "Duty" button → loads per-operator duty schedule (trips, checklist, contacts)
- "Leave" button → marks on leave, triggers auto-reassignment, refreshes list
- Right panel: duty details with trip schedule (R1 UP, R1 DOWN, etc.)

---

#### `client/src/pages/Predictions.tsx`

**Purpose:** Delay prediction viewer.

**Key behaviour:**
- "Generate Predictions" → calls `GET /api/predictions/delays`
- Accordion-style cards: click to expand per-rotation details
- Summary: total delay (colour-coded), number of delayed stops
- Expanded view: table of every station visit with delay, causes, weather, cumulative delay
- Delayed rows highlighted with red tint

---

### 5.4 Components

#### `client/src/components/Navbar.tsx`

**Purpose:** Sticky navigation bar displayed on every page.

**Key behaviour:**
- Home/brand link on the left
- 8 navigation links with Lucide icons
- Active link highlighting using `useLocation()` — compares current URL to link path
- Dark theme with green accent on active items

**Modules used:**
- `react-router-dom.Link` — client-side navigation (no page reload)
- `react-router-dom.useLocation` — detect current route for active highlighting
- `lucide-react` — icons (Home, Layers, GitBranch, Train, etc.)

---

### 5.5 Services

#### `client/src/services/api.ts`

**Purpose:** Centralised HTTP client — every API call goes through this file.

**Why we need it:** Without this, every page would independently configure URLs, headers, and error handling. This single file means:
- Base URL changes in one place (`/api`)
- Auth tokens can be added to all requests via interceptors
- Error handling can be unified

**Module used:** `axios` — Promise-based HTTP client

**All endpoints covered:**

| Function | Method & URL | Used By |
|----------|-------------|---------|
| `getTrains()` | GET `/api/trains/` | Dashboard, Trains |
| `getTrain(id)` | GET `/api/trains/:id` | (detail view) |
| `runOptimization()` | POST `/api/optimize/run` | Layer1 |
| `getOptimizationResults()` | GET `/api/optimize/results` | Dashboard, Layer1 |
| `runSchedule()` | POST `/api/schedule/run` | Layer2 |
| `getScheduleResults()` | GET `/api/schedule/results` | Dashboard, Layer2 |
| `getSwapScenarios()` | GET `/api/whatif/scenarios` | WhatIf |
| `analyzeSwap()` | POST `/api/whatif/analyze` | WhatIf |
| `seedData()` | POST `/api/onboarding/seed` | Home |
| `uploadFiles()` | POST `/api/onboarding/upload` | (file upload) |
| `getParkingBays()` | GET `/api/nightly/parking/bays` | Parking |
| `getParkingAssignments()` | GET `/api/nightly/parking/assignments` | Parking |
| `getOperators()` | GET `/api/operators/` | Operators |
| `getOperatorDuty(id)` | GET `/api/operators/:id/duty` | Operators |
| `markLeave(id)` | POST `/api/operators/leave` | Operators |
| `getDelayPredictions()` | GET `/api/predictions/delays` | Predictions |

---

## 6. Python Libraries (requirements.txt)

Every library explained:

| Library | Version | What It Does | Why We Need It |
|---------|---------|-------------|----------------|
| **flask** | 3.1.0 | Web framework for building REST APIs | The backbone of the backend. Handles HTTP requests, routing, JSON responses. Chosen over FastAPI for simplicity and wider community. |
| **flask-cors** | 5.0.1 | Adds CORS headers to Flask responses | Without this, browsers block frontend (port 5173) from calling backend (port 5000). CORS tells browsers "these cross-origin requests are safe." |
| **flask-pymongo** | 2.3.0 | Integrates PyMongo with Flask | Manages the MongoDB connection lifecycle. Provides `mongo.db` object inside Flask's app context. |
| **pymongo** | 4.11.3 | Official MongoDB Python driver | The actual library that talks to MongoDB. Sends queries, inserts documents, creates indexes. |
| **python-dotenv** | 1.1.0 | Loads `.env` files into environment variables | Keeps secrets (DB password, API keys) out of code. The `.env` file is git-ignored. |
| **marshmallow** | 3.23.2 | Object/data validation and serialisation | Validates that incoming train data has the right fields and types before saving to MongoDB. Prevents garbage data. |
| **gunicorn** | 23.0.0 | Production WSGI HTTP server | Flask's built-in server is for development only. Gunicorn handles multiple concurrent requests, worker processes, and graceful restarts in production. |
| **ortools** | 9.12.4544 | Google OR-Tools (Operations Research) | The CP-SAT constraint solver. Solves the train assignment and departure scheduling problems optimally (or near-optimally). This is an industry-grade solver used by Google, FedEx, etc. |
| **pandas** | 2.2.3 | Data analysis and manipulation | Reads CSV and Excel files into DataFrames. Used in the `onboarding/upload` route to parse uploaded spreadsheets. |
| **numpy** | 2.2.3 | Numerical computing | Required by pandas and scikit-learn. Provides fast array operations. |
| **scikit-learn** | 1.6.1 | Machine learning library | Reserved for future ML-based delay prediction model. Currently the system uses rule-based prediction, but scikit-learn is ready for when we train a real model. |
| **joblib** | 1.4.2 | Serialisation for ML models | Used to save/load trained scikit-learn models to/from disk (`.pkl` files). Required by scikit-learn. |
| **holidays** | 0.65 | Public holiday detection | Knows all Indian/Kerala public holidays. Layer 2 uses this to switch between weekday and holiday timetables automatically. |
| **reportlab** | 4.3.1 | PDF generation | Reserved for generating PDF reports (duty sheets, optimisation summaries). |
| **openpyxl** | 3.1.5 | Read/write Excel (.xlsx) files | Required by pandas to read `.xlsx` uploads. Without this, `pd.read_excel()` fails. |
| **requests** | 2.32.3 | HTTP client | Used for making outbound HTTP calls (e.g., future weather API integration). |

---

## 7. JavaScript Libraries (package.json)

### Dependencies (shipped to users)

| Library | Version | What It Does | Why We Need It |
|---------|---------|-------------|----------------|
| **react** | ^19.1.0 | UI component library | The core framework. Everything on screen is a React component. Handles state management, rendering, and DOM updates. |
| **react-dom** | ^19.1.0 | React DOM renderer | Bridges React's virtual DOM to the browser's real DOM. Required to display React components in a web page. |
| **react-router-dom** | ^7.9.0 | Client-side routing | Makes the app behave like a multi-page site without actual page reloads. URL changes instantly, only the content area updates. |
| **axios** | ^1.9.0 | HTTP client | Makes API calls to the Flask backend. Chosen over `fetch()` for: automatic JSON parsing, request/response interceptors, better error handling, simpler syntax. |
| **recharts** | ^3.5.0 | Charting library | React-native charts (bar, line, pie). Used for visualising readiness scores, delay trends. Built on D3.js but with a React API. |
| **lucide-react** | ^0.544.0 | Icon library | Provides 1000+ SVG icons as React components (Train, Users, Layers, etc.). Tree-shakeable — only icons we actually use are included in the bundle. |

### Dev Dependencies (development only)

| Library | Version | What It Does | Why We Need It |
|---------|---------|-------------|----------------|
| **@types/react** | ^19.0.0 | TypeScript type definitions for React | Enables TypeScript intellisense and type checking for React APIs. Without this, TypeScript doesn't know what `useState`, `useEffect`, etc. return. |
| **@types/react-dom** | ^19.0.0 | TypeScript type definitions for ReactDOM | Same as above, for ReactDOM-specific APIs. |
| **@vitejs/plugin-react** | ^4.6.0 | Vite plugin for React | Enables Fast Refresh (instant UI updates when you save a file), JSX transform, and React-specific optimisations in Vite. |
| **typescript** | ^5.8.0 | TypeScript compiler | Adds static typing to JavaScript. Catches bugs at compile time instead of runtime. All `.tsx` files need this. |
| **vite** | ^6.3.0 | Build tool and dev server | Blazing fast dev server with hot module replacement (HMR). Builds optimised production bundles. 10-50x faster than webpack. |

---

## 8. Docker & Deployment

### `docker-compose.yml` — Services

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│   frontend   │────▶│   backend    │────▶│   mongodb    │
│  (Nginx :80) │ /api│ (Flask :5000)│     │    (:27017)  │
└─────────────┘     └──────────────┘     └──────────────┘
```

**MongoDB** starts first → **Backend** connects to it → **Frontend** proxies API calls to Backend.

Persistent volume `mongo_data` ensures database survives container restarts.

---

## 9. Data Flow – How Everything Connects

### Step 1: Seed Data
```
User clicks "Seed Data" → Home.tsx → api.seedData() → POST /api/onboarding/seed
    → seeder.generate_fleet() (25 trains)
    → seeder.generate_depot_layout()
    → db.bulk_upsert_trains() → MongoDB trains collection
    → db.upsert_depot() → MongoDB depots collection
```

### Step 2: Layer 1 Optimisation
```
User clicks "Run Optimisation" → Layer1.tsx → api.runOptimization()
    → POST /api/optimize/run
    → db.get_all_trains() (reads 25 trains from MongoDB)
    → layer1_service.run_layer1():
        1. readiness_score() for each train (weighted 0-100)
        2. optimise_assignments() via CP-SAT solver
           → 18 service, 4 standby, 3 IBL
        3. generate_cleaning_schedule() → multi-crew schedule
        4. assign_parking() → minimise shunting via DepotGraph BFS
    → db.save_optimization_result() → MongoDB
    → JSON response → Layer1.tsx displays results
```

### Step 3: Layer 2 Scheduling
```
User clicks "Run Schedule" → Layer2.tsx → api.runSchedule()
    → POST /api/schedule/run
    → db.get_latest_optimization(layer=1) (reads Layer 1 results)
    → layer2_service.schedule_departures():
        1. timetable_config() → check if holiday (holidays library)
        2. generate_departure_times() → 10 time slots
        3. CP-SAT solver assigns trains to slots
    → db.save_optimization_result(layer=2) → MongoDB
    → JSON response → Layer2.tsx displays schedule
```

### Step 4: What-If Analysis
```
User selects a swap → WhatIf.tsx → api.analyzeSwap(sched, stand)
    → POST /api/whatif/analyze { scheduled_train_id, standby_train_id }
    → db.get_train() for both trains
    → whatif_service.analyse_swap():
        1. Re-calculate readiness for both trains
        2. Check safety risks (expired certs, critical jobs, mileage)
        3. Compute shunting cost
        4. Generate recommendation (ACCEPTED/REJECTED/REVIEW)
    → JSON response → WhatIf.tsx shows risks and verdict
```

### Step 5: Delay Predictions
```
User clicks "Generate Predictions" → Predictions.tsx → api.getDelayPredictions()
    → GET /api/predictions/delays
    → db.get_latest_optimization(layer=2) (reads Layer 2 schedule)
    → db.get_all_trains()
    → delay_service.build_rotation_schedule():
        8 rotations × 25 stations × 2 directions per train
    → delay_service.predict_delays_for_schedule():
        For each station visit:
          - Roll 15% base delay probability
          - Add weather factor
          - Add station type factor
          - Add job card factor
          - Apply peak hour multiplier
          - Apply mileage fatigue multiplier
    → JSON response → Predictions.tsx shows expandable delay cards
```

---

*End of documentation.*
