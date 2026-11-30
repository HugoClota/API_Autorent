
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.config import (
    JWT_SECRET,
    JWT_ALGORITHM,
    JWT_EXPIRE_MINUTES
)

from app.database import pool


bearer_scheme = HTTPBearer(auto_error=False)


# Generar el hash de una contraseña
def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("La contraseña supera los 72 bytes")

    salt = bcrypt.gensalt(rounds=12)

    return bcrypt.hashpw(
        password_bytes,
        salt
    ).decode("utf-8")


# Comprobar una contraseña
def verify_password(password: str, password_hash: str) -> bool:
    try:
        if len(password.encode("utf-8")) > 72:
            return False

        return bcrypt.checkpw(
            password.encode("utf-8"),
            password_hash.encode("utf-8")
        )

    except ValueError:
        return False


# Generar un token JWT
def create_access_token(user: dict) -> str:
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user["id"]),
        "id": user["id"],
        "email": user["email"],
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(
            minutes=JWT_EXPIRE_MINUTES
        )
    }

    return jwt.encode(
        payload,
        JWT_SECRET,
        algorithm=JWT_ALGORITHM
    )


# Verificar el token y obtener el usuario actual
def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)
):
    credentials_error = HTTPException(
        status_code=401,
        detail="Token ausente, invalido o expirado",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        raise credentials_error

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "exp", "iat"]}
        )

        user_id = int(payload["sub"])

        if not 0 < user_id <= 9223372036854775807:
            raise credentials_error

    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise credentials_error

    with pool.connection() as conn:
        user = conn.execute(
            """
            SELECT id, email, role, first_name,
                   last_name, is_active
            FROM users
            WHERE id = %s
            """,
            (user_id,)
        ).fetchone()

    if user is None:
        raise credentials_error

    if not user["is_active"]:
        raise HTTPException(
            status_code=403,
            detail="Cuenta desactivada"
        )

    return user


# Comprobar permisos de administrador
def require_admin(
    user: dict = Depends(get_current_user)
):
    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Se requieren permisos de administrador"
        )

    return user
