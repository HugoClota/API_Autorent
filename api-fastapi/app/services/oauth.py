from fastapi import HTTPException
from psycopg.errors import UniqueViolation

from app.database import pool


# Buscar un usuario mediante una identidad externa
def find_oauth_user(
    provider: str,
    provider_subject: str
):

    with pool.connection() as conn:

        user = conn.execute(
            """
            SELECT
                u.id,
                u.email,
                u.role,
                u.first_name,
                u.last_name,
                u.is_active
            FROM oauth_identities o
            JOIN users u
                ON u.id = o.user_id
            WHERE o.provider = %s
              AND o.provider_subject = %s
            """,
            (provider, provider_subject)
        ).fetchone()

    return user


# Vincular GitHub con un usuario de AutoRent
def link_oauth_identity(
    provider: str,
    provider_subject: str,
    verified_email: str,
    current_user: dict
):

    if current_user["role"] != "customer":

        raise HTTPException(
            status_code=403,
            detail="OAuth solo esta habilitado para clientes"
        )

    if current_user["email"] != verified_email:

        raise HTTPException(
            status_code=403,
            detail="El correo de GitHub no coincide con tu cuenta"
        )

    try:

        with pool.connection() as conn:

            identity = conn.execute(
                """
                INSERT INTO oauth_identities (
                    provider,
                    provider_subject,
                    user_id
                )
                SELECT %s, %s, id
                FROM users
                WHERE id = %s
                  AND email = %s
                  AND role = 'customer'
                  AND is_active = TRUE
                RETURNING provider, user_id
                """,
                (
                    provider,
                    provider_subject,
                    current_user["id"],
                    verified_email
                )
            ).fetchone()

    except UniqueViolation:

        raise HTTPException(
            status_code=409,
            detail="La cuenta ya esta vinculada"
        )

    if identity is None:

        raise HTTPException(
            status_code=403,
            detail="No se ha podido vincular la cuenta"
        )

    return identity