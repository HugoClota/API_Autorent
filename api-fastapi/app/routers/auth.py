
from fastapi import APIRouter, Depends, HTTPException

from app.database import pool

from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    ChangePasswordRequest,
    ChangePasswordResponse
)

from app.schemas.users import (
    RegisterRequest,
    UserResponse
)

from app.security import (
    verify_password,
    hash_password,
    create_access_token,
    get_current_user
)

from app.services.users import (
    insert_user,
    find_user
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)


# ==========================================
# POST - Registro publico de clientes
# ==========================================

@router.post(
    "/register",
    response_model=LoginResponse,
    status_code=201,
    summary="Registrar un nuevo cliente"
)
def register(data: RegisterRequest):

    user = insert_user(
        data,
        role="customer"
    )

    token = create_access_token(user)

    return {
        "message": "Usuario registrado correctamente",
        "token": token,
        "token_type": "bearer",
        "user": user
    }


# ==========================================
# POST - Inicio de sesion
# ==========================================

@router.post(
    "/login",
    response_model=LoginResponse,
    summary="Iniciar sesion"
)
def login(data: LoginRequest):

    with pool.connection() as conn:

        user = conn.execute(
            """
            SELECT id, email, password_hash, role,
                   first_name, last_name, is_active
            FROM users
            WHERE email = %s
            """,
            (data.email.strip(),)
        ).fetchone()

    if user is None or not verify_password(
        data.password,
        user["password_hash"]
    ):

        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas"
        )

    if not user["is_active"]:

        raise HTTPException(
            status_code=403,
            detail="Esta cuenta esta desactivada"
        )

    token = create_access_token(user)

    return {
        "message": "Inicio de sesion correcto",
        "token": token,
        "token_type": "bearer",
        "user": user
    }


# ==========================================
# GET - Perfil del usuario autenticado
# ==========================================

@router.get(
    "/me",
    response_model=UserResponse,
    summary="Obtener el usuario autenticado"
)
def get_profile(
    user: dict = Depends(get_current_user)
):

    return find_user(user["id"])


# ==========================================
# PUT - Cambiar contraseña
# ==========================================

@router.put(
    "/change-password",
    response_model=ChangePasswordResponse,
    summary="Cambiar la contraseña del usuario"
)
def change_password(
    data: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user)
):

    user_id = current_user["id"]

    # Obtener la contraseña almacenada
    with pool.connection() as conn:

        user = conn.execute(
            """
            SELECT password_hash
            FROM users
            WHERE id = %s
              AND is_active = TRUE
            """,
            (user_id,)
        ).fetchone()

    if user is None:

        raise HTTPException(
            status_code=403,
            detail="Usuario no disponible"
        )

    # Comprobar la contraseña actual
    if not verify_password(
        data.current_password,
        user["password_hash"]
    ):

        raise HTTPException(
            status_code=401,
            detail="La contraseña actual no es correcta"
        )

    # Evitar reutilizar la misma contraseña
    if verify_password(
        data.new_password,
        user["password_hash"]
    ):

        raise HTTPException(
            status_code=422,
            detail="La nueva contraseña debe ser diferente"
        )

    # Generar el nuevo hash
    new_hash = hash_password(
        data.new_password
    )

    # Actualizar la contraseña
    with pool.connection() as conn:

        updated_user = conn.execute(
            """
            UPDATE users
            SET password_hash = %s
            WHERE id = %s
              AND password_hash = %s
              AND is_active = TRUE
            RETURNING id
            """,
            (
                new_hash,
                user_id,
                user["password_hash"]
            )
        ).fetchone()

    if updated_user is None:

        raise HTTPException(
            status_code=409,
            detail="La cuenta ha cambiado. Intentalo de nuevo"
        )

    return {
        "message": "Contraseña actualizada correctamente"
    }
