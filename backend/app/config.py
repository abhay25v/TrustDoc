from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent

# Load .env from project root or backend directory if present
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BASE_DIR / ".env")

DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
PAGES_DIR = DATA_DIR / "pages"
SAMPLES_DIR = DATA_DIR / "samples"
DB_PATH = DATA_DIR / "trustdoc.db"

for _d in (DATA_DIR, UPLOADS_DIR, PAGES_DIR, SAMPLES_DIR):
    _d.mkdir(parents=True, exist_ok=True)

PATRAM_MODE = os.getenv("PATRAM_MODE", "auto").strip().lower()
PATRAM_MODEL_ID = os.getenv("PATRAM_MODEL_ID", "bharatgenai/Patram1.5-7B").strip()
PATRAM_ENDPOINT_URL = os.getenv("PATRAM_ENDPOINT_URL", "").strip()
PATRAM_API_KEY = os.getenv("PATRAM_API_KEY", "").strip()
HF_TOKEN = os.getenv("HF_TOKEN", "").strip()

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
