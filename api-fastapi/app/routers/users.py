
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path
)

from psycopg.errors import (
    UniqueViolation,
    ForeignKeyViolation,
    CheckViolation
)

from app.database import pool

from app.security import (
    get_current_user,
    require_admin
)

from app.schemas.users import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserDeleteResponse
)

from app.services.users import (
    SAFE_USER_FIELDS,
    insert_user,
    find_user,
    require_owner_or_admin
)


router = APIRouter(
    prefix="/api/users",
    tags=["Users"]
)


UserId = Annotated[
    int,
    Path(gt=0, le=9223372036854775807)
]


# ==========================================
# GET - Obtener todos los usuarios
# Solo administradores
# ==========================================

@router.get(
    "",
    response_model=list[UserResponse],
    summary="Obtener todos los usuarios"
)
def get_users(
    admin: dict = Depends(require_admin)
):

    with pool.connection() as conn:

        users = conn.execute(
            f"""
            SELECT {SAFE_USER_FIELDS}
            FROM users
            ORDER BY id ASC
            """
        ).fetchall()

    return users


# ==========================================
# GET BY ID - Obtener un usuario
# Administrador o propietario
# ==========================================

@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Obtener un usuario por ID"
)
def get_user_by_id(
    user_id: UserId,
    current_user: dict = Depends(get_current_user)
):

    require_owner_or_admin(
        current_user,
        user_id
    )

    return find_user(user_id)


# ==========================================
# POST - Crear un usuario
# Solo administradores
# ==========================================

@router.post(
    "",
    response_model=UserResponse,
    status_code=201,
    summary="Crear un usuario"
)
def create_user(
    data: UserCreate,
    admin: dict = Depends(require_admin)
):

    return insert_user(data, data.role)


# ==========================================
# PUT - Actualizar un usuario
# Administrador o propietario
# ==========================================

@router.put(
    "/{user_id}",
    response_model=UserResponse,
    summary="Actualizar un usuario"
)
def update_user(
    user_id: UserId,
    data: UserUpdate,
    current_user: dict = Depends(get_current_user)
):

    require_owner_or_admin(
        current_user,
        user_id
    )

    # Solo los administradores pueden
    # activar o desactivar cuentas.

    if (
        data.is_active is not None
        and current_user["role"] != "admin"
    ):

        raise HTTPException(
            status_code=403,
            detail="No puedes cambiar el estado de la cuenta"
        )

    # Evitar que un administrador
    # desactive su propia cuenta.

    if (
        current_user["id"] == user_id
        and data.is_active is False
    ):

        raise HTTPException(
            status_code=403,
            detail="No puedes desactivar tu propia cuenta"
        )

    values = data.model_dump()
    values["user_id"] = user_id

    try:

        with pool.connection() as conn:

            user = conn.execute(
                f"""
                UPDATE users
                SET
                    email = %(email)s,
                    first_name = %(first_name)s,
                    last_name = %(last_name)s,
                    document_type = %(document_type)s,
                    document_number = %(document_number)s,
                    driving_license_number =
                        %(driving_license_number)s,
                    driving_license_expiry =
                        %(driving_license_expiry)s,
                    birth_date = %(birth_date)s,
                    phone = %(phone)s,
                    address = %(address)s,
                    is_active = COALESCE(
                        %(is_active)s,
                        is_active
                    )
                WHERE id = %(user_id)s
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
            detail="Faltan datos obligatorios del cliente"
        )

    if user is None:

        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    return user


# ==========================================
# DELETE - Eliminar un usuario
# Solo administradores
# ==========================================

@router.delete(
    "/{user_id}",
    response_model=UserDeleteResponse,
    summary="Eliminar un usuario"
)
def delete_user(
    user_id: UserId,
    admin: dict = Depends(require_admin)
):

    # Evitar que un administrador
    # elimine su propia cuenta.

    if admin["id"] == user_id:

        raise HTTPException(
            status_code=403,
            detail="No puedes eliminar tu propia cuenta"
        )

    try:

        with pool.connection() as conn:

            user = conn.execute(
                f"""
                DELETE FROM users
                WHERE id = %s
                RETURNING {SAFE_USER_FIELDS}
                """,
                (user_id,)
            ).fetchone()

    except ForeignKeyViolation:

        raise HTTPException(
            status_code=409,
            detail=(
                "El usuario tiene reservas "
                "u otros registros asociados"
            )
        )

    if user is None:

        raise HTTPException(
            status_code=404,
            detail="Usuario no encontrado"
        )

    return {
        "message": "Usuario eliminado correctamente",
        "user": user
    }
