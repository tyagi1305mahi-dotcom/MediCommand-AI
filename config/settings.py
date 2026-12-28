from pathlib import Path

APP_NAME = "MEDICOMMAND AI"
TAGLINE = "Smarter Operations. Better Patient Flow. Intelligent Healthcare."
BASE_DIR = Path(__file__).resolve().parents[1]
DATABASE_URL = f"sqlite:///{(BASE_DIR / 'data' / 'medicommand.db').as_posix()}"
DEFAULT_OCCUPANCY_WARNING = 85
DEFAULT_OCCUPANCY_CRITICAL = 95
DEPARTMENTS = (
    "Emergency",
    "General Medicine",
    "Cardiology",
    "Orthopedics",
    "Neurology",
    "Pediatrics",
    "Surgery",
)
