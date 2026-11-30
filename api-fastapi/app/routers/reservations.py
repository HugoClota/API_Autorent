
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    Query
)

from app.database import pool

from app.security import (
    get_current_user,
    require_admin
)

from app.schemas.reservations import (
    ReservationCreate,
    ReservationUpdate,
    ReservationStatusUpdate,
    ReservationResponse,
    ReservationDetail,
    ReservationDeleteResponse
)

from app.services.reservations import (
    reservation_transaction,
    require_reservation_owner,
    get_reservation_for_update,
    prepare_booking,
    validate_status_change
)


router = APIRouter(
    prefix="/api/reservations",
    tags=["Reservations"]
)


ReservationId = Annotated[
    int,
    Path(gt=0, le=9223372036854775807)
]


RESERVATION_SELECT = """
    SELECT
        r.*,
        u.email AS user_email,
        u.first_name,
        u.last_name,
        c.license_plate,
        m.brand,
        m.name AS model_name,
        bp.name AS pickup_branch,
        br.name AS return_branch
    FROM reservations r
    JOIN users u
        ON u.id = r.user_id
    JOIN cars c
        ON c.id = r.car_id
    JOIN car_models m
        ON m.id = c.car_model_id
    JOIN branches bp
        ON bp.id = r.pickup_branch_id
    JOIN branches br
        ON br.id = r.return_branch_id
"""


# ==========================================
# GET - Obtener reservas
# ==========================================

@router.get(
    "",
    response_model=list[ReservationDetail],
    summary="Obtener reservas"
)
def get_reservations(
    user_id: Annotated[
        int | None,
        Query(gt=0, le=9223372036854775807)
    ] = None,
    current_user: dict = Depends(get_current_user)
):

    query = RESERVATION_SELECT
    params = []

    # Los clientes solo ven sus propias reservas

    if current_user["role"] != "admin":

        if (
            user_id is not None
            and user_id != current_user["id"]
        ):

            raise HTTPException(
                status_code=403,
                detail="No puedes consultar reservas de otros usuarios"
            )

        user_id = current_user["id"]

    if user_id is not None:

        query += " WHERE r.user_id = %s"
        params.append(user_id)

    query += " ORDER BY r.pickup_at DESC"

    with pool.connection() as conn:

        reservations = conn.execute(
            query,
            params
        ).fetchall()

    return reservations


# ==========================================
# GET BY ID - Obtener una reserva
# ==========================================

@router.get(
    "/{reservation_id}",
    response_model=ReservationDetail,
    summary="Obtener una reserva por ID"
)
def get_reservation_by_id(
    reservation_id: ReservationId,
    current_user: dict = Depends(get_current_user)
):

    with pool.connection() as conn:

        reservation = conn.execute(
            RESERVATION_SELECT + " WHERE r.id = %s",
            (reservation_id,)
        ).fetchone()

    if reservation is None:

        raise HTTPException(
            status_code=404,
            detail="Reserva no encontrada"
        )

    require_reservation_owner(
        reservation,
        current_user
    )

    return reservation


# ==========================================
# POST - Crear una reserva
# ==========================================

@router.post(
    "",
    response_model=ReservationResponse,
    status_code=201,
    summary="Crear una reserva"
)
def create_reservation(
    data: ReservationCreate,
    current_user: dict = Depends(get_current_user)
):

    if current_user["role"] != "customer":

        raise HTTPException(
            status_code=403,
            detail="Solo los clientes pueden crear reservas"
        )

    values = data.model_dump()

    values["user_id"] = current_user["id"]

    with reservation_transaction() as conn:

        values["total_price"] = prepare_booking(
            conn,
            data
        )

        reservation = conn.execute(
            """
            INSERT INTO reservations (
                user_id,
                car_id,
                pickup_branch_id,
                return_branch_id,
                pickup_at,
                return_at,
                status,
                total_price
            )
            VALUES (
                %(user_id)s,
                %(car_id)s,
                %(pickup_branch_id)s,
                %(return_branch_id)s,
                %(pickup_at)s,
                %(return_at)s,
                'pending',
                %(total_price)s
            )
            RETURNING *
            """,
            values
        ).fetchone()

    return reservation


# ==========================================
# PUT - Actualizar una reserva
# ==========================================

@router.put(
    "/{reservation_id}",
    response_model=ReservationResponse,
    summary="Actualizar una reserva pendiente"
)
def update_reservation(
    reservation_id: ReservationId,
    data: ReservationUpdate,
    current_user: dict = Depends(get_current_user)
):

    with reservation_transaction() as conn:

        reservation = get_reservation_for_update(
            conn,
            reservation_id
        )

        require_reservation_owner(
            reservation,
            current_user
        )

        if reservation["status"] != "pending":

            raise HTTPException(
                status_code=409,
                detail="Solo se pueden modificar reservas pendientes"
            )

        values = data.model_dump()
        values["reservation_id"] = reservation_id

        calculated_price = prepare_booking(
            conn,
            data
        )

        # Mantener el precio acordado si el coche
        # y las fechas no han cambiado

        if (
            reservation["car_id"] == data.car_id
            and reservation["pickup_at"] == data.pickup_at
            and reservation["return_at"] == data.return_at
        ):

            values["total_price"] = reservation["total_price"]

        else:

            values["total_price"] = calculated_price

        updated_reservation = conn.execute(
            """
            UPDATE reservations
            SET
                car_id = %(car_id)s,
                pickup_branch_id = %(pickup_branch_id)s,
                return_branch_id = %(return_branch_id)s,
                pickup_at = %(pickup_at)s,
                return_at = %(return_at)s,
                total_price = %(total_price)s
            WHERE id = %(reservation_id)s
            RETURNING *
            """,
            values
        ).fetchone()

    return updated_reservation


# ==========================================
# PATCH - Cambiar estado de una reserva
# ==========================================

@router.patch(
    "/{reservation_id}/status",
    response_model=ReservationResponse,
    summary="Cambiar el estado de una reserva"
)
def update_reservation_status(
    reservation_id: ReservationId,
    data: ReservationStatusUpdate,
    current_user: dict = Depends(get_current_user)
):

    with reservation_transaction() as conn:

        reservation = get_reservation_for_update(
            conn,
            reservation_id
        )

        validate_status_change(
            reservation,
            data.status,
            current_user
        )

        updated_reservation = conn.execute(
            """
            UPDATE reservations
            SET status = %s
            WHERE id = %s
            RETURNING *
            """,
            (
                data.status,
                reservation_id
            )
        ).fetchone()

    return updated_reservation


# ==========================================
# DELETE - Eliminar una reserva
# Solo administradores
# ==========================================

@router.delete(
    "/{reservation_id}",
    response_model=ReservationDeleteResponse,
    summary="Eliminar una reserva"
)
def delete_reservation(
    reservation_id: ReservationId,
    admin: dict = Depends(require_admin)
):

    with reservation_transaction() as conn:

        reservation = get_reservation_for_update(
            conn,
            reservation_id
        )

        if reservation["status"] not in (
            "pending",
            "cancelled"
        ):

            raise HTTPException(
                status_code=409,
                detail="Solo se pueden eliminar reservas pendientes o canceladas"
            )

        deleted_reservation = conn.execute(
            """
            DELETE FROM reservations
            WHERE id = %s
            RETURNING *
            """,
            (reservation_id,)
        ).fetchone()

    return {
        "message": "Reserva eliminada correctamente",
        "reservation": deleted_reservation
    }
