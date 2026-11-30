from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path
from psycopg.errors import UniqueViolation, ForeignKeyViolation

from app.database import pool
from app.security import require_admin

from app.schemas.branches import (
    BranchCreate,
    BranchUpdate,
    BranchResponse,
    BranchDeleteResponse
)


router = APIRouter(
    prefix="/api/branches",
    tags=["Branches"]
)

BranchId = Annotated[
    int,
    Path(gt=0, le=9223372036854775807)
]


# ==========================================
# GET - Obtener todas las sucursales
# ==========================================

@router.get(
    "",
    response_model=list[BranchResponse],
    summary="Obtener todas las sucursales"
)
def get_branches():

    with pool.connection() as conn:
        branches = conn.execute(
            "SELECT * FROM branches ORDER BY id ASC"
        ).fetchall()

    return branches


# ==========================================
# GET BY ID - Obtener una sucursal
# ==========================================

@router.get(
    "/{branch_id}",
    response_model=BranchResponse,
    summary="Obtener una sucursal por ID"
)
def get_branch_by_id(branch_id: BranchId):

    with pool.connection() as conn:
        branch = conn.execute(
            "SELECT * FROM branches WHERE id = %s",
            (branch_id,)
        ).fetchone()

    if branch is None:
        raise HTTPException(
            status_code=404,
            detail="Sucursal no encontrada"
        )

    return branch


# ==========================================
# POST - Crear una sucursal
# Solo administradores
# ==========================================

@router.post(
    "",
    response_model=BranchResponse,
    status_code=201,
    summary="Crear una sucursal"
)
def create_branch(
    data: BranchCreate,
    admin: dict = Depends(require_admin)
):

    try:
        with pool.connection() as conn:
            branch = conn.execute(
                """
                INSERT INTO branches (
                    name,
                    address,
                    city,
                    postal_code,
                    phone,
                    opening_time,
                    closing_time,
                    latitude,
                    longitude
                )
                VALUES (
                    %(name)s,
                    %(address)s,
                    %(city)s,
                    %(postal_code)s,
                    %(phone)s,
                    %(opening_time)s,
                    %(closing_time)s,
                    %(latitude)s,
                    %(longitude)s
                )
                RETURNING *
                """,
                data.model_dump()
            ).fetchone()

    except UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Ya existe una sucursal con ese nombre"
        )

    return branch


# ==========================================
# PUT - Actualizar una sucursal
# Solo administradores
# ==========================================

@router.put(
    "/{branch_id}",
    response_model=BranchResponse,
    summary="Actualizar una sucursal"
)
def update_branch(
    branch_id: BranchId,
    data: BranchUpdate,
    admin: dict = Depends(require_admin)
):

    values = data.model_dump()
    values["branch_id"] = branch_id

    try:
        with pool.connection() as conn:
            branch = conn.execute(
                """
                UPDATE branches
                SET
                    name = %(name)s,
                    address = %(address)s,
                    city = %(city)s,
                    postal_code = %(postal_code)s,
                    phone = %(phone)s,
                    opening_time = %(opening_time)s,
                    closing_time = %(closing_time)s,
                    latitude = %(latitude)s,
                    longitude = %(longitude)s
                WHERE id = %(branch_id)s
                RETURNING *
                """,
                values
            ).fetchone()

    except UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Ya existe una sucursal con ese nombre"
        )

    if branch is None:
        raise HTTPException(
            status_code=404,
            detail="Sucursal no encontrada"
        )

    return branch


# ==========================================
# DELETE - Eliminar una sucursal
# Solo administradores
# ==========================================

@router.delete(
    "/{branch_id}",
    response_model=BranchDeleteResponse,
    summary="Eliminar una sucursal"
)
def delete_branch(
    branch_id: BranchId,
    admin: dict = Depends(require_admin)
):

    try:
        with pool.connection() as conn:
            branch = conn.execute(
                """
                DELETE FROM branches
                WHERE id = %s
                RETURNING *
                """,
                (branch_id,)
            ).fetchone()

    except ForeignKeyViolation:
        raise HTTPException(
            status_code=409,
            detail=(
                "No se puede eliminar la sucursal "
                "porque tiene vehiculos o reservas asociados"
            )
        )

    if branch is None:
        raise HTTPException(
            status_code=404,
            detail="Sucursal no encontrada"
        )

    return {
        "message": "Sucursal eliminada correctamente",
        "branch": branch
    }
