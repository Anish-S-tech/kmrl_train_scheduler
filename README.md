# Kochi Metro Depot Management System

Intelligent train scheduling, readiness optimisation, and depot operations for Kochi Metro Rail (KMRL).

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Flask 3.1 + Python 3.12 |
| Database | MongoDB 7 (PyMongo) |
| Validation | Marshmallow |
| Optimisation | Google OR-Tools CP-SAT |
| Frontend | React 19 + Vite 6 + TypeScript |
| Styling | Custom CSS (dark theme) |
| Icons | Lucide React |

## Features

- **Layer 1 – Overnight Optimisation**: Readiness scoring, train-to-role assignment (service / standby / IBL), automatic cleaning scheduling, parking allocation with shunting minimisation.
- **Layer 2 – Departure Scheduling**: Departure-slot assignment using CP-SAT, Kerala holiday-aware timetable, position-priority bonuses.
- **What-If Analysis**: Swap impact analysis between scheduled and standby trains with risk assessment.
- **Fleet Management**: Train inventory with fitness certificates, job cards, mileage tracking, branding contracts.
- **Parking Management**: Visual bay map with occupancy tracking, collision detection.
- **Operator Duties**: Shift management, duty assignment, leave handling with auto-reassignment.
- **Delay Predictions**: Rule-based delay forecasting (weather, station type, mileage fatigue, peak hours).

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- MongoDB 6+ (local or Atlas)

### Backend

```bash
cd server
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
cp .env.example .env         # edit MONGO_URI if needed
python run.py
```

The API runs on `http://localhost:5000`.

### Frontend

```bash
cd client
npm install
npm run dev
```

The dev server runs on `http://localhost:5173` and proxies `/api` to the Flask backend.

### Docker (production)

```bash
docker compose up --build
```

- Frontend: http://localhost
- Backend:  http://localhost:5000
- MongoDB:  localhost:27017

### Seed Sample Data

After both services are running, click **"Seed Sample Data"** on the home page, or call:

```bash
curl -X POST http://localhost:5000/api/onboarding/seed
```

This creates 25 trains, depot layout, and 60 operators.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/` | Health check |
| GET | `/api/trains/` | List all trains |
| GET | `/api/trains/:id` | Get single train |
| POST | `/api/optimize/run` | Run Layer 1 optimisation |
| GET | `/api/optimize/results` | Latest optimisation results |
| POST | `/api/schedule/run` | Run Layer 2 scheduling |
| GET | `/api/schedule/results` | Latest schedule |
| GET | `/api/whatif/scenarios` | List swap scenarios |
| POST | `/api/whatif/analyze` | Analyze a specific swap |
| POST | `/api/onboarding/seed` | Seed sample data |
| POST | `/api/onboarding/upload` | Upload CSV/XLSX files |
| GET | `/api/nightly/parking/bays` | Parking bay layout |
| GET | `/api/nightly/parking/assignments` | Current parking |
| GET | `/api/operators/` | List all operators |
| GET | `/api/operators/:id/duty` | Operator duty details |
| POST | `/api/operators/leave` | Mark operator on leave |
| GET | `/api/predictions/rotation` | Rotation schedule |
| GET | `/api/predictions/delays` | Delay predictions |

## Project Structure

```
kochi-metro-depot/
├── docker-compose.yml
├── server/                     # Flask API
│   ├── run.py
│   ├── config.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── app/
│       ├── __init__.py         # Application factory
│       ├── models/
│       │   ├── db.py           # MongoDB helpers
│       │   └── schemas.py      # Marshmallow schemas
│       ├── routes/             # Blueprint route handlers
│       ├── services/           # Business logic
│       └── utils/              # Constants, depot graph
└── client/                     # React SPA
    ├── package.json
    ├── vite.config.ts
    ├── Dockerfile
    └── src/
        ├── App.tsx
        ├── pages/              # Page components
        ├── components/         # Shared components
        └── services/api.ts     # Axios API client
```

## License

MIT
