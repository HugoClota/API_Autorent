
from fastapi import HTTPException

from psycopg.errors import (
    UniqueViolation,
    CheckViolation
)

from app.database import pool
from app.security import hash_password
from app.schemas.users import UserWithPassword


# Campos seguros que podemos devolver
SAFE_USER_FIELDS = """
    id,
    email,
    role,
    first_name,
    last_name,
    document_type,
    document_number,
    driving_license_number,
    driving_license_expiry,
    birth_date,
    phone,
    address,
    is_active,
    created_at
"""


# Crear un usuario en PostgreSQL
def insert_user(
    data: UserWithPassword,
    role: str
):

    values = data.model_dump(
        exclude={"password", "role"}
    )

    values["password_hash"] = hash_password(
        data.password
    )

    values["role"] = role

    try:

        with pool.connection() as conn:

            user = conn.execute(
                f"""
                INSERT INTO users (
                    email,
                    password_hash,
                    role,
                    first_name,
                    last_name,
                    document_type,
                    document_number,
                    driving_license_number,
                    driving_license_expiry,
                    birth_date,
                    phone,
                    address
                )
                VALUES (
                    %(email)s,
                    %(password_hash)s,
                    %(role)s,
                    %(first_name)s,
                    %(last_name)s,
                    %(document_type)s,
                    %(document_number)s,
                    %(driving_license_number)s,
                    %(driving_license_expiry)s,
                    %(birth_date)s,
                    %(phone)s,
                    %(address)s
                )
                RETURNING {SAFE_USER_FIELDS}
                """,
                values
            ).fetchone()

    except UniqueViolation:

        raise HTTPException(
            status_code=409,
            detail="El correo o documento ya esta registrado"
        )

    except CheckViolation:

        raise HTTPException(
            status_code=422,
            detail="Los datos del usuario no son validos"
        )

    return user


# Obtener un usuario sin devolver su contraseña
def find_user(user_id: int):

    with pool.connection() as conn:

        user = conn.execute(
            f"""
            SELECT {SAFE_USER_FIELDS}
            FROM users
            WHERE id = %s
            """,
            (user_id,)
        ).fetchone()

    if user is None:

        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    return user


# Verificar que el usuario puede acceder al perfil
def require_owner_or_admin(
    current_user: dict,
    user_id: int
):

    if (
        current_user["role"] != "admin"
        and current_user["id"] != user_id
    ):

        raise HTTPException(
            status_code=403,
            detail="No tienes permiso para acceder a este usuario"
        )
