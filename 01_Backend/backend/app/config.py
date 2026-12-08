import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:CHANGE_ME@127.0.0.1:5432/intern_tasks",
)
JWT_SECRET = os.getenv("JWT_SECRET", "change-this-secret-key-at-least-32-chars")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))

raw_cors = os.getenv("CORS_ORIGINS", "http://127.0.0.1:5500,http://localhost:5500")
CORS_ORIGINS = [origin.strip() for origin in raw_cors.split(",") if origin.strip()]

