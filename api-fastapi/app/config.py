
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]
DB_NAME = os.environ["DB_NAME"]
JWT_SECRET = os.environ["JWT_SECRET"]

JWT_ALGORITHM = "HS256"

JWT_EXPIRE_MINUTES = int(
    os.getenv("JWT_EXPIRE_MINUTES", "1440")
)

if len(JWT_SECRET) < 32:
    raise ValueError("La clave JWT debe tener al menos 32 caracteres")

if JWT_EXPIRE_MINUTES <= 0:
    raise ValueError("La expiracion JWT debe ser positiva")


# ==========================================
# Configuracion de sesiones OAuth
# ==========================================

SESSION_SECRET = os.getenv("SESSION_SECRET", "")

if len(SESSION_SECRET) < 32:
    raise ValueError(
        "SESSION_SECRET debe tener al menos 32 caracteres"
    )


# ==========================================
# Configuracion de GitHub OAuth
# ==========================================

GITHUB_CLIENT_ID = os.getenv(
    "GITHUB_CLIENT_ID", ""
)

GITHUB_CLIENT_SECRET = os.getenv(
    "GITHUB_CLIENT_SECRET", ""
)

GITHUB_CALLBACK_URL = os.getenv(
    "GITHUB_CALLBACK_URL",
    "http://127.0.0.1:8000/api/auth/github/callback"
)
