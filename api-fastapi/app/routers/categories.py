
from fastapi import APIRouter
from pydantic import BaseModel

from app.database import pool


router = APIRouter(
    prefix="/api/categories",
    tags=["Categories"]
)


class CategoryResponse(BaseModel):
    id: int
    name: str


@router.get(
    "",
    response_model=list[CategoryResponse],
    summary="Obtener todas las categorias"
)
def get_categories():

    with pool.connection() as conn:

        categories = conn.execute(
            """
            SELECT id, name
            FROM car_categories
            ORDER BY id ASC
            """
        ).fetchall()

    return categories
