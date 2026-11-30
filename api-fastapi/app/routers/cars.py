
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query
)

from psycopg.errors import (
    UniqueViolation,
    ForeignKeyViolation
)

from app.database import pool
from app.security import require_admin

from app.schemas.cars import (
    CarCreate,
    CarUpdate,
    CarResponse,
    CarDetail,
    CarDeleteResponse
)


router = APIRouter(
    prefix="/api/cars",
    tags=["Cars"]
)


CarId = Annotated[
    int,
    Path(gt=0, le=9223372036854775807)
]


# Consulta base para obtener los datos
# del coche, su modelo y su sucursal.

CAR_SELECT = """
    SELECT
        c.*,
        m.brand,
        m.name AS model_name,
        m.daily_price,
        b.name AS branch_name
    FROM cars c
    JOIN car_models m
        ON m.id = c.car_model_id
    JOIN branches b
        ON b.id = c.branch_id
"""


# ==========================================
# GET - Obtener todos los vehiculos
# Con filtros opcionales
# ==========================================

@router.get(
    "",
    response_model=list[CarDetail],
    summary="Obtener todos los vehiculos"
)
def get_cars(
    branch_id: Annotated[
        int | None,
        Query(gt=0, le=9223372036854775807)
    ] = None,
    available: bool | None = None
):

    query = CAR_SELECT

    conditions = []
    params = []

    if branch_id is not None:

        conditions.append("c.branch_id = %s")
        params.append(branch_id)

    if available is not None:

        conditions.append("c.is_available = %s")
        params.append(available)

    if conditions:

        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY c.id ASC"

    with pool.connection() as conn:

        cars = conn.execute(
            query,
            params
        ).fetchall()

    return cars


# ==========================================
# GET BY ID - Obtener un vehiculo
# ==========================================

@router.get(
    "/{car_id}",
    response_model=CarDetail,
    summary="Obtener un vehiculo por ID"
)
def get_car_by_id(car_id: CarId):

    query = CAR_SELECT + " WHERE c.id = %s"

    with pool.connection() as conn:

        car = conn.execute(
            query,
            (car_id,)
        ).fetchone()

    if car is None:

        raise HTTPException(
            status_code=404,
            detail="Vehiculo no encontrado"
        )

    return car


# ==========================================
# POST - Crear un vehiculo
# Solo administradores
# ==========================================

@router.post(
    "",
    response_model=CarResponse,
    status_code=201,
    summary="Crear un vehiculo"
)
def create_car(
    data: CarCreate,
    admin: dict = Depends(require_admin)
):

    try:

        with pool.connection() as conn:

            car = conn.execute(
                """
                INSERT INTO cars (
                    car_model_id,
                    branch_id,
                    license_plate,
                    color,
                    year,
                    mileage_km,
                    is_available
                )
                VALUES (
                    %(car_model_id)s,
                    %(branch_id)s,
                    %(license_plate)s,
                    %(color)s,
                    %(year)s,
                    %(mileage_km)s,
                    %(is_available)s
                )
                RETURNING *
                """,
                data.model_dump()
            ).fetchone()

    except UniqueViolation:

        raise HTTPException(
            status_code=409,
            detail="Ya existe un vehiculo con esa matricula"
        )

    except ForeignKeyViolation:

        raise HTTPException(
            status_code=409,
            detail="El modelo o la sucursal no existen"
        )

    return car


# ==========================================
# PUT - Actualizar un vehiculo
# Solo administradores
# ==========================================

@router.put(
    "/{car_id}",
    response_model=CarResponse,
    summary="Actualizar un vehiculo"
)
def update_car(
    car_id: CarId,
    data: CarUpdate,
    admin: dict = Depends(require_admin)
):

    values = data.model_dump()

    values["car_id"] = car_id

    try:

        with pool.connection() as conn:

            car = conn.execute(
                """
                UPDATE cars
                SET
                    car_model_id = %(car_model_id)s,
                    branch_id = %(branch_id)s,
                    license_plate = %(license_plate)s,
                    color = %(color)s,
                    year = %(year)s,
                    mileage_km = %(mileage_km)s,
                    is_available = %(is_available)s
                WHERE id = %(car_id)s
                RETURNING *
                """,
                values
            ).fetchone()

    except UniqueViolation:

        raise HTTPException(
            status_code=409,
            detail="Ya existe un vehiculo con esa matricula"
        )

    except ForeignKeyViolation:

        raise HTTPException(
            status_code=409,
            detail="El modelo o la sucursal no existen"
        )

    if car is None:

        raise HTTPException(
            status_code=404,
            detail="Vehiculo no encontrado"
        )

    return car


# ==========================================
# DELETE - Eliminar un vehiculo
# Solo administradores
# ==========================================

@router.delete(
    "/{car_id}",
    response_model=CarDeleteResponse,
    summary="Eliminar un vehiculo"
)
def delete_car(
    car_id: CarId,
    admin: dict = Depends(require_admin)
):

    try:

        with pool.connection() as conn:

            car = conn.execute(
                """
                DELETE FROM cars
                WHERE id = %s
                RETURNING *
                """,
                (car_id,)
            ).fetchone()

    except ForeignKeyViolation:

        raise HTTPException(
            status_code=409,
            detail=(
                "No se puede eliminar el vehiculo "
                "porque tiene reservas asociadas"
            )
        )

    if car is None:

        raise HTTPException(
            status_code=404,
            detail="Vehiculo no encontrado"
        )

    return {
        "message": "Vehiculo eliminado correctamente",
        "car": car
    }
