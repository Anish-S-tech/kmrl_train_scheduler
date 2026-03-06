"""
Constants for the Kochi Metro Depot system.
"""

# Kochi Metro stations in order (Aluva ↔ Tripunithura / Pettah)
STATIONS = [
    "Aluva", "Pulinchodu", "Companypady", "Ambattukavu", "Muttom",
    "Kalamassery Town", "Cochin University", "Pathadipalam", "Edappally",
    "Changampuzha Park", "Palarivattom", "JLN Stadium", "Kaloor",
    "Town Hall", "M.G Road", "Maharaja's College", "Ernakulam South",
    "Kadavanthra", "Elamkulam", "Vytilla", "Thaikoodam", "Vadakkekotta",
    "SN Junction", "Tripunithura Terminal", "Pettah",
]

STATION_TYPES = {
    "Aluva": "terminal",
    "Pettah": "terminal",
    "Tripunithura Terminal": "terminal",
    "Edappally": "major_interchange",
    "Vytilla": "major_interchange",
    "M.G Road": "major",
    "Ernakulam South": "major",
    "Kalamassery Town": "residential",
    "Palarivattom": "residential",
    "Kadavanthra": "residential",
    "Elamkulam": "residential",
    "Thaikoodam": "residential",
    "Vadakkekotta": "residential",
    "SN Junction": "residential",
    "JLN Stadium": "commercial",
    "Kaloor": "commercial",
    "Town Hall": "commercial",
    "Maharaja's College": "education",
    "Cochin University": "education",
    "Pulinchodu": "local",
    "Companypady": "local",
    "Ambattukavu": "local",
    "Muttom": "local",
    "Pathadipalam": "local",
    "Changampuzha Park": "local",
}

STATION_INDEX = {name: idx + 1 for idx, name in enumerate(STATIONS)}

# Depot layout defaults
DEFAULT_PARKING_TRACKS = 12
DEFAULT_IBL_BAYS = 5
TRACK_CAPACITY = 2

# Maintenance thresholds (km)
DEFAULT_THRESHOLDS = {"bogie": 15000, "brake_pad": 13000, "hvac": 15000}

# Readiness score weights (must sum to 1.0)
READINESS_WEIGHTS = {
    "fitness_certificates": 0.30,
    "job_cards": 0.30,
    "mileage": 0.20,
    "branding": 0.10,
    "cleaning": 0.10,
}

# Fleet sizing
DEFAULT_FLEET_SIZE = 25
DEFAULT_SERVICE_TRAINS = 18
DEFAULT_STANDBY_TRAINS = 4

# Timetable defaults
WEEKDAY_FIRST_SERVICE = "07:30"
WEEKDAY_LAST_SERVICE = "21:30"
HOLIDAY_FIRST_SERVICE = "06:00"
HOLIDAY_LAST_SERVICE = "22:30"
PEAK_HEADWAY_MIN = 7.5
OFF_PEAK_HEADWAY_MIN = 10
DEPARTURE_SLOTS = 10

# Operator shifts
SHIFTS = {
    "EARLY": {"start": "06:00", "end": "14:00"},
    "LATE": {"start": "14:00", "end": "22:00"},
}
SPARE_RATIO = 0.20  # 20 % spare operators per shift

DELAY_KEYWORDS = [
    "brake", "door", "traction", "signalling", "signal", "fault",
    "engine", "wheel", "axle", "coupler", "bogie", "bearing",
    "pantograph", "compressor", "pneumatic", "air leak", "leak",
    "vibration", "overheat", "overheating", "wheel flat", "tcms",
    "controller", "converter", "battery", "hv cable", "sensor",
]
