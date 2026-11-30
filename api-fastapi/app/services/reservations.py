
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import HTTPException

from psycopg.errors import (
    ExclusionViolation,
    ForeignKeyViolation,
    CheckViolation
)

from app.database import pool


# ==========================================
# Gestionar transacciones y errores
# ==========================================

@contextmanager
def reservation_transaction():

    try:

        with pool.connection() as conn:
            yield conn

    except ExclusionViolation:

        raise HTTPException(
            status_code=409,
            detail="El vehiculo ya esta reservado en esas fechas"
        )

    except ForeignKeyViolation:

        raise HTTPException(
            status_code=409,
            detail="Existe un problema con los registros relacionados"
        )

    except CheckViolation:

        raise HTTPException(
            status_code=422,
            detail="Los datos de la reserva no son validos"
        )


# ==========================================
# Comprobar el propietario de una reserva
# ==========================================

def require_reservation_owner(
    reservation: dict,
    current_user: dict
):

    if (
        current_user["role"] != "admin"
        and reservation["user_id"] != current_user["id"]
    ):

        raise HTTPException(
            status_code=403,
            detail="No tienes permiso para acceder a esta reserva"
        )


# ==========================================
# Obtener una reserva bloqueada
# ==========================================

def get_reservation_for_update(conn, reservation_id: int):

    reservation = conn.execute(
        """
        SELECT *
        FROM reservations
        WHERE id = %s
        FOR UPDATE
        """,
        (reservation_id,)
    ).fetchone()

    if reservation is None:

        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    return reservation


# ==========================================
# Calcular el precio del alquiler
# ==========================================

def calculate_price(
    daily_price: Decimal,
    pickup_at: datetime,
    return_at: datetime
):

    duration = (
        return_at.astimezone(timezone.utc)
        - pickup_at.astimezone(timezone.utc)
    )

    days = duration.days

    if duration.seconds or duration.microseconds:
        days += 1

    if days <= 0:

        raise HTTPException(
            status_code=422,
            detail="Duracion de reserva incorrecta"
        )

    total_price = (
        daily_price * days
    ).quantize(Decimal("0.01"))

    if total_price > Decimal("99999999.99"):

        raise HTTPException(
            status_code=422,
            detail="El precio supera el limite permitido"
        )

    return total_price


# ==========================================
# Comprobar el vehiculo y calcular el precio
# ==========================================

def prepare_booking(conn, data):

    car = conn.execute(
        """
        SELECT
            c.id,
            c.branch_id,
            c.is_available,
            m.daily_price
        FROM cars c
        JOIN car_models m
            ON m.id = c.car_model_id
        WHERE c.id = %s
        FOR SHARE OF c, m
        """,
        (data.car_id,)
    ).fetchone()

    if car is None:

        raise HTTPException(
            status_code=404,
            detail="Vehiculo no encontrado"
        )

    if not car["is_available"]:

        raise HTTPException(
            status_code=409,
            detail="El vehiculo no esta operativo"
        )

    if car["branch_id"] != data.pickup_branch_id:

        raise HTTPException(
            status_code=409,
            detail="El vehiculo no pertenece a la sucursal de recogida"
        )

    return_branch = conn.execute(
        """
        SELECT id
        FROM branches
        WHERE id = %s
        """,
        (data.return_branch_id,)
    ).fetchone()

    if return_branch is None:

        raise HTTPException(
            status_code=404,
            detail="Sucursal de devolucion no encontrada"
        )

    return calculate_price(
        car["daily_price"],
        data.pickup_at,
        data.return_at
    )


# ==========================================
# Transiciones de estado
# ==========================================

VALID_TRANSITIONS = {
    "pending": {"confirmed", "cancelled"},
    "confirmed": {"in_progress", "cancelled"},
    "in_progress": {"completed"},
    "completed": set(),
    "cancelled": set()
}


def validate_status_change(
    reservation: dict,
    new_status: str,
    current_user: dict
):

    require_reservation_owner(
        reservation,
        current_user
    )

    if current_user["role"] != "admin":

        if new_status != "cancelled":

            raise HTTPException(
                status_code=403,
                detail="Los clientes solo pueden cancelar reservas"
            )

    current_status = reservation["status"]

    if new_status == current_status:
        return

    if new_status not in VALID_TRANSITIONS[current_status]:

        raise HTTPException(
            status_code=409,
            detail="El cambio de estado no esta permitido"
        )
