
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path

from psycopg.errors import (
    UniqueViolation,
    ForeignKeyViolation
)

from app.database import pool
from app.security import require_admin

from app.schemas.models import (
    ModelCreate,
    ModelUpdate,
    ModelResponse,
    ModelDetail,
    ModelDeleteResponse
)


router = APIRouter(
    prefix="/api/models",
    tags=["Models"]
)


ModelId = Annotated[
    int,
    Path(gt=0, le=9223372036854775807)
]


# ==========================================
# GET - Obtener todos los modelos
# ==========================================

@router.get(
    "",
    response_model=list[ModelDetail],
    summary="Obtener todos los modelos"
)
def get_models():

    with pool.connection() as conn:

        models = conn.execute(
            """
            SELECT m.*, c.name AS category_name
            FROM car_models m
            JOIN car_categories c
                ON c.id = m.car_category_id
            ORDER BY m.id ASC
            """
        ).fetchall()

    return models


# ==========================================
# GET BY ID - Obtener un modelo
# ==========================================

@router.get(
    "/{model_id}",
    response_model=ModelDetail,
    summary="Obtener un modelo por ID"
)
def get_model_by_id(model_id: ModelId):

    with pool.connection() as conn:

        model = conn.execute(
            """
            SELECT m.*, c.name AS category_name
            FROM car_models m
            JOIN car_categories c
                ON c.id = m.car_category_id
            WHERE m.id = %s
            """,
            (model_id,)
        ).fetchone()

    if model is None:

        raise HTTPException(
            status_code=404,
            detail="Modelo no encontrado"
        )

    return model


# ==========================================
# POST - Crear un modelo
# Solo administradores
# ==========================================

@router.post(
    "",
    response_model=ModelResponse,
    status_code=201,
    summary="Crear un modelo"
)
def create_model(
    data: ModelCreate,
    admin: dict = Depends(require_admin)
):

    try:

        with pool.connection() as conn:

            model = conn.execute(
                """
                INSERT INTO car_models (
                    car_category_id,
                    brand,
                    name,
                    fuel,
                    transmission,
                    seats,
                    trunk_capacity_liters,
                    daily_price,
                    deposit_amount,
                    image_url
                )
                VALUES (
                    %(car_category_id)s,
                    %(brand)s,
                    %(name)s,
                    %(fuel)s,
                    %(transmission)s,
                    %(seats)s,
                    %(trunk_capacity_liters)s,
                    %(daily_price)s,
                    %(deposit_amount)s,
                    %(image_url)s
                )
                RETURNING *
                """,
                data.model_dump()
            ).fetchone()

    except UniqueViolation:

        raise HTTPException(
            status_code=409,
            detail="Ya existe un modelo con esa marca y nombre"
        )

    except ForeignKeyViolation:

        raise HTTPException(
            status_code=409,
            detail="La categoria indicada no existe"
        )

    return model


# ==========================================
# PUT - Actualizar un modelo
# Solo administradores
# ==========================================

@router.put(
    "/{model_id}",
    response_model=ModelResponse,
    summary="Actualizar un modelo"
)
def update_model(
    model_id: ModelId,
    data: ModelUpdate,
    admin: dict = Depends(require_admin)
):

    values = data.model_dump()
    values["model_id"] = model_id

    try:

        with pool.connection() as conn:

            model = conn.execute(
                """
                UPDATE car_models
                SET
                    car_category_id = %(car_category_id)s,
                    brand = %(brand)s,
                    name = %(name)s,
                    fuel = %(fuel)s,
                    transmission = %(transmission)s,
                    seats = %(seats)s,
                    trunk_capacity_liters =
                        %(trunk_capacity_liters)s,
                    daily_price = %(daily_price)s,
                    deposit_amount = %(deposit_amount)s,
                    image_url = %(image_url)s
                WHERE id = %(model_id)s
                RETURNING *
                """,
                values
            ).fetchone()

    except UniqueViolation:

        raise HTTPException(
            status_code=409,
            detail="Ya existe un modelo con esa marca y nombre"
        )

    except ForeignKeyViolation:

        raise HTTPException(
            status_code=409,
            detail="La categoria indicada no existe"
        )

    if model is None:

        raise HTTPException(
            status_code=404,
            detail="Modelo no encontrado"
        )

    return model


# ==========================================
# DELETE - Eliminar un modelo
# Solo administradores
# ==========================================

@router.delete(
    "/{model_id}",
    response_model=ModelDeleteResponse,
    summary="Eliminar un modelo"
)
def delete_model(
    model_id: ModelId,
    admin: dict = Depends(require_admin)
):

    try:

        with pool.connection() as conn:

            model = conn.execute(
                """
                DELETE FROM car_models
                WHERE id = %s
                RETURNING *
                """,
                (model_id,)
            ).fetchone()

    except ForeignKeyViolation:

        raise HTTPException(
            status_code=409,
            detail="El modelo tiene vehiculos asociados"
        )

    if model is None:

        raise HTTPException(
            status_code=404,
            detail="Modelo no encontrado"
        )

    return {
        "message": "Modelo eliminado correctamente",
        "model": model
    }
