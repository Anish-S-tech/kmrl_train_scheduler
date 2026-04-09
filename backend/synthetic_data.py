"""
Synthetic Data Engine
Simulates KMRL nightly induction planning data (21:00-23:00 IST window).
25 trainsets across two depots (DepotA: Muttom, DepotB: Thiruvankulam).
Data sources modelled: IBM Maximo job cards, fitness certificates,
branding SLA contracts, mileage logs, cleaning bay slots, stabling geometry.
Also generates 90-day time-series history for ML training.
"""
import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta, timezone

random.seed(42)
np.random.seed(42)

NUM_TRAINS   = 25
DEPOT_A_SIZE = 15   # Muttom depot
DEPOT_B_SIZE = 10   # Thiruvankulam depot (future expansion site)

# Induction planning window: 21:00 IST tonight
IST          = timezone(timedelta(hours=5, minutes=30))
now          = datetime.now(IST).replace(hour=21, minute=0, second=0, microsecond=0)
DAWN_SERVICE = now + timedelta(hours=9)   # 06:00 next morning

# ---------------------------------------------------------------------------
# Trainsets - 25 four-car rakes, Alstom Metropolis
# ---------------------------------------------------------------------------
trainsets = pd.DataFrame({
    "train_id":        range(1, NUM_TRAINS + 1),
    "train_code":      [f"KM{str(i).zfill(2)}" for i in range(1, NUM_TRAINS + 1)],
    "rake_number":     [f"KMRL/RS/{str(i).zfill(3)}" for i in range(1, NUM_TRAINS + 1)],
    "model":           ["Alstom Metropolis 3000"] * NUM_TRAINS,
    "cars_per_rake":   [4] * NUM_TRAINS,
    "depot":           (["DepotA"] * DEPOT_A_SIZE) + (["DepotB"] * DEPOT_B_SIZE),
    "commissioned":    pd.date_range("2017-06-17", periods=NUM_TRAINS, freq="45D").strftime("%Y-%m-%d"),
    "status":          ["ACTIVE"] * NUM_TRAINS,
    "planning_date":   [now.strftime("%Y-%m-%d")] * NUM_TRAINS,
    "planning_window": ["21:00-23:00 IST"] * NUM_TRAINS,
})

# ---------------------------------------------------------------------------
# Fitness Certificates - issued by Rolling-Stock, Signalling, Telecom depts
# Validity window: -6h (already expired) to +18h (valid through dawn service)
# ---------------------------------------------------------------------------
departments  = ["Rolling Stock", "Signalling", "Telecom"]
fitness_data = []
# Realistic split: ~8 trains fully fit, rest have at least one expired cert
# Mirrors real KMRL scenario where ~30% fleet is in IBL on any given night
fully_fit_trains = random.sample(list(trainsets["train_id"]), 8)

for train_id in trainsets["train_id"]:
    for dept in departments:
        if train_id in fully_fit_trains:
            valid_hours = random.randint(10, 18)   # comfortably covers dawn
        else:
            # 40% chance each cert is expired for non-fit trains
            valid_hours = random.randint(-6, 18) if random.random() > 0.4 else random.randint(-6, 0)
        expires_at  = now + timedelta(hours=valid_hours)
        covers_dawn = expires_at >= DAWN_SERVICE
        fitness_data.append({
            "train_id":        train_id,
            "department":      dept,
            "cert_ref":        f"FIT/{dept[:2].upper()}/{train_id:03d}/{now.strftime('%Y%m%d')}",
            "issued_by":       f"{dept} Dept",
            "valid_from":      now.isoformat(),
            "valid_to":        expires_at.isoformat(),
            "covers_dawn":     covers_dawn,
            "status":          "VALID" if covers_dawn else "EXPIRED",
            "source":          "IoT Sensor" if dept == "Rolling Stock" else "Manual Entry",
        })
fitness = pd.DataFrame(fitness_data)

# ---------------------------------------------------------------------------
# Job Cards - IBM Maximo work orders
# CRITICAL+OPEN = IBL hold (Inspection Bay Line)
# ---------------------------------------------------------------------------
job_types  = ["Brake System", "HVAC", "Door Mechanism", "Electrical", "Bogie", "Pantograph"]
priorities = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
statuses   = ["OPEN", "IN_PROGRESS", "CLOSED"]
job_data   = []
maximo_seq = 10000

for train_id in trainsets["train_id"]:
    num_jobs = random.randint(0, 3)
    for _ in range(num_jobs):
        maximo_seq += random.randint(1, 50)
        priority    = random.choice(priorities)
        status      = random.choice(statuses)
        job_data.append({
            "train_id":       train_id,
            "maximo_id":      f"WO-{maximo_seq}",
            "job_type":       random.choice(job_types),
            "priority":       priority,
            "status":         status,
            "ibl_hold":       priority == "CRITICAL" and status == "OPEN",
            "raised_by":      random.choice(["Rolling Stock", "Depot Supervisor", "Driver Report"]),
            "estimated_hours": random.randint(1, 8),
        })
job_cards = pd.DataFrame(job_data)

# ---------------------------------------------------------------------------
# Mileage - bogie/brake-pad/HVAC wear balancing
# Fleet target: equalise cumulative km across all rakes
# ---------------------------------------------------------------------------
fleet_target_km = 14000   # target cumulative km for balanced wear
mileage = pd.DataFrame({
    "train_id":         trainsets["train_id"],
    "km_today":         np.random.randint(80, 320, NUM_TRAINS),
    "cumulative_km":    np.random.randint(7000, 22000, NUM_TRAINS),
    "bogie_km_since_overhaul":  np.random.randint(2000, 9000, NUM_TRAINS),
    "brake_pad_km_remaining":   np.random.randint(500, 4000, NUM_TRAINS),
    "hvac_service_km_remaining": np.random.randint(300, 3000, NUM_TRAINS),
    "fleet_target_km":  [fleet_target_km] * NUM_TRAINS,
})
mileage["km_deviation"] = (mileage["cumulative_km"] - fleet_target_km).abs()

# ---------------------------------------------------------------------------
# Cleaning & Detailing - bay occupancy and manpower constraints
# MISSED cleaning = passenger experience risk, not IBL hold
# ---------------------------------------------------------------------------
cleaning = pd.DataFrame({
    "train_id":          trainsets["train_id"],
    "cleaning_status":   np.random.choice(["SCHEDULED", "COMPLETED", "MISSED"], NUM_TRAINS,
                                           p=[0.3, 0.5, 0.2]),
    "cleaning_type":     np.random.choice(["Interior Deep-Clean", "Exterior Wash", "Quick Turnaround"],
                                           NUM_TRAINS),
    "bay_assigned":      np.random.randint(1, 5, NUM_TRAINS),
    "manpower_assigned": np.random.randint(1, 6, NUM_TRAINS),
    "manpower_required": np.random.randint(2, 5, NUM_TRAINS),
    "scheduled_start":   [(now + timedelta(hours=random.uniform(0, 4))).strftime("%H:%M") for _ in range(NUM_TRAINS)],
})
cleaning["manpower_sufficient"] = cleaning["manpower_assigned"] >= cleaning["manpower_required"]

# ---------------------------------------------------------------------------
# Branding Contracts - advertiser SLA exposure hours
# Breach risk if high-priority branded train is not inducted
# ---------------------------------------------------------------------------
advertisers = ["Malabar Gold", "KSRTC", "Kerala Tourism", "Lulu Mall", "Federal Bank",
               "SBI", "Reliance Jio", "BPCL", "Cochin Shipyard", "None"]
branding = pd.DataFrame({
    "train_id":              trainsets["train_id"],
    "advertiser":            np.random.choice(advertisers, NUM_TRAINS),
    "brand_priority":        np.random.randint(1, 6, NUM_TRAINS),
    "contracted_hours_day":  np.random.randint(4, 16, NUM_TRAINS),
    "hours_delivered_today": np.random.randint(0, 10, NUM_TRAINS),
    "sla_hours_remaining":   np.random.randint(0, 8, NUM_TRAINS),
    "sla_breach_risk":       np.random.choice(["LOW", "MEDIUM", "HIGH"], NUM_TRAINS, p=[0.5, 0.3, 0.2]),
    "contract_value_lakh":   np.random.randint(5, 50, NUM_TRAINS),
})
# High priority + high breach risk = must induct
branding["must_induct"] = (
    (branding["brand_priority"] >= 4) & (branding["sla_breach_risk"] == "HIGH")
)

# ---------------------------------------------------------------------------
# Stabling Geometry - two depots, physical bay positions
# Minimise nightly shunting and morning turn-out time
# DepotA (Muttom): 5 tracks x 3 bays
# DepotB (Thiruvankulam): 4 tracks x 3 bays
# ---------------------------------------------------------------------------
stabling_rows = []
for _, train in trainsets.iterrows():
    depot = train["depot"]
    if depot == "DepotA":
        track = random.randint(1, 5)
        bay   = random.randint(1, 3)
    else:
        track = random.randint(1, 4)
        bay   = random.randint(1, 3)
    stabling_rows.append({
        "train_id":          train["train_id"],
        "depot":             depot,
        "track":             track,
        "bay":               bay,
        "slot_id":           f"{depot}-T{track}-B{bay}",
        "track_access_type": "DIRECT" if bay == 1 else "BLOCKED",
        "shunting_required": bay > 1,
    })
stabling = pd.DataFrame(stabling_rows)

# ---------------------------------------------------------------------------
# Punctuality KPI log - 30-day rolling history
# Target: 99.5% on-time departure
# ---------------------------------------------------------------------------
kpi_rows = []
for i in range(30):
    date       = (now - timedelta(days=30 - i)).strftime("%Y-%m-%d")
    trains_run = random.randint(20, 25)
    on_time    = random.randint(int(trains_run * 0.97), trains_run)
    kpi_rows.append({
        "date":             date,
        "trains_inducted":  trains_run,
        "on_time_departures": on_time,
        "punctuality_pct":  round(on_time / trains_run * 100, 2),
        "target_pct":       99.5,
        "kpi_met":          (on_time / trains_run * 100) >= 99.5,
    })
kpi_log = pd.DataFrame(kpi_rows)

# ---------------------------------------------------------------------------
# Save all datasets
# ---------------------------------------------------------------------------
trainsets.to_csv("data/trainsets.csv",   index=False)
fitness.to_csv("data/fitness.csv",       index=False)
job_cards.to_csv("data/job_cards.csv",   index=False)
mileage.to_csv("data/mileage.csv",       index=False)
cleaning.to_csv("data/cleaning.csv",     index=False)
branding.to_csv("data/branding.csv",     index=False)
stabling.to_csv("data/stabling.csv",     index=False)
kpi_log.to_csv("data/kpi_log.csv",       index=False)

print(f"Trainsets       : {len(trainsets)} rakes ({DEPOT_A_SIZE} DepotA / {DEPOT_B_SIZE} DepotB)")
print(f"Fitness records : {len(fitness)} | Expired: {(fitness['status']=='EXPIRED').sum()}")
print(f"Maximo job cards: {len(job_cards)} | IBL holds: {job_cards['ibl_hold'].sum()}")
print(f"SLA breach risk : HIGH={branding['sla_breach_risk'].eq('HIGH').sum()} trains")
print(f"Must-induct     : {branding['must_induct'].sum()} trains (brand priority + SLA)")
print(f"KPI (30-day avg): {kpi_log['punctuality_pct'].mean():.2f}% (target 99.5%)")

# ---------------------------------------------------------------------------
# 90-day time-series history for ML training
# Each row = one rake on one day. Simulates realistic degradation patterns:
#   - Mileage accumulates daily with variance
#   - Fitness degrades probabilistically (older rakes fail more)
#   - Job cards spike after high-mileage days
#   - Cleaning quality varies with manpower availability
# ---------------------------------------------------------------------------
HISTORY_DAYS  = 90
NUM_TRAINS_TS = 25
BASE_KM       = {i: random.randint(5000, 12000) for i in range(1, NUM_TRAINS_TS + 1)}
DEPOT_MAP     = {i: ("DepotA" if i <= 15 else "DepotB") for i in range(1, NUM_TRAINS_TS + 1)}

ts_rows = []
for train_id in range(1, NUM_TRAINS_TS + 1):
    cum_km      = BASE_KM[train_id]
    bogie_km    = random.randint(1000, 5000)
    brake_km    = random.randint(1500, 4000)
    open_jobs   = 0

    for day in range(HISTORY_DAYS):
        # Daily km: realistic metro operation ~150-250 km/day
        km_today  = random.randint(120, 250)
        cum_km   += km_today
        bogie_km += km_today
        brake_km  = max(0, brake_km - km_today * 0.08)  # slower wear

        # Simulate maintenance reset every ~45 days (bogie overhaul)
        if bogie_km > 9500:
            bogie_km = random.randint(200, 800)   # reset after overhaul
        if brake_km < 200:
            brake_km = random.randint(2000, 4000) # brake pad replaced

        # Fitness degrades with bogie stress, not raw mileage
        fit_fail_prob = min(0.45, (bogie_km / 10000) * 0.4 + (0.05 if open_jobs > 0 else 0))
        fitness_ok    = 0 if random.random() < fit_fail_prob else 1

        # Critical jobs: low base rate, spikes near overhaul threshold
        job_prob      = 0.04 + (0.12 if bogie_km > 7500 else 0) + (0.08 if brake_km < 600 else 0)
        critical_jobs = 1 if random.random() < job_prob else 0
        open_jobs     = min(3, open_jobs + critical_jobs - random.randint(0, 1))
        open_jobs     = max(0, open_jobs)

        # Cleaning quality
        clean_flag = random.choices([1, 0, -1], weights=[0.5, 0.3, 0.2])[0]

        # Brand priority (stable per rake)
        brand_priority = ((train_id - 1) % 5) + 1

        # Failure label: IBL needed tomorrow — requires multiple conditions
        failure_tomorrow = int(
            (fitness_ok == 0 and critical_jobs > 0) or
            (bogie_km > 8500) or
            (brake_km < 300) or
            (fitness_ok == 0 and clean_flag == -1 and open_jobs > 1)
        )

        ts_rows.append({
            "train_id":           train_id,
            "train_code":         f"KM{str(train_id).zfill(2)}",
            "depot":              DEPOT_MAP[train_id],
            "day":                day,
            "date":               (now - timedelta(days=HISTORY_DAYS - day)).strftime("%Y-%m-%d"),
            "km_today":           km_today,
            "cumulative_km":      cum_km,
            "bogie_km":           bogie_km,
            "brake_km_remaining": round(brake_km, 1),
            "fitness_ok":         fitness_ok,
            "critical_jobs":      critical_jobs,
            "open_jobs":          open_jobs,
            "clean_flag":         clean_flag,
            "brand_priority":     brand_priority,
            "failure_tomorrow":   failure_tomorrow,
        })

ts_df = pd.DataFrame(ts_rows)
ts_df.to_csv("data/fleet_history.csv", index=False)
print(f"Fleet history   : {len(ts_df)} rows ({HISTORY_DAYS} days x {NUM_TRAINS_TS} rakes)")
print(f"Failure rate    : {ts_df['failure_tomorrow'].mean():.1%}")
print("Synthetic data complete - all CSVs saved to data/")
