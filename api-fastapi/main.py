
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException

from starlette.middleware.sessions import (
    SessionMiddleware
)

from psycopg import Error
from psycopg_pool import PoolTimeout

from app.database import pool
from app.config import SESSION_SECRET

from app.routers import (
    branches,
    auth,
    categories,
    models,
    cars,
    users,
    reservations,
    oauth
)


@asynccontextmanager
async def lifespan(app: FastAPI):

    pool.open()

    try:

        pool.wait(timeout=10)

        with pool.connection() as conn:
            conn.execute("SELECT 1")

        print("Conectado correctamente a PostgreSQL")

        yield

    finally:

        pool.close()

        print("Conexiones a PostgreSQL cerradas")


app = FastAPI(
    title="AutoRent API",
    description="API REST para la gestion de alquiler de vehiculos",
    version="1.0.0",
    lifespan=lifespan
)


# Middleware de sesiones para OAuth
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="autorent_oauth",
    max_age=600,
    same_site="lax",
    https_only=False
)


# Registrar los routers
app.include_router(branches.router)
app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(models.router)
app.include_router(cars.router)
app.include_router(users.router)
app.include_router(reservations.router)
app.include_router(oauth.router)


@app.get("/")
def root():

    return {
        "message": "Bienvenido a AutoRent API"
    }


@app.get("/api/health", tags=["Health"])
def health():

    try:

        with pool.connection(timeout=3) as conn:
            conn.execute("SELECT 1")

    except (Error, PoolTimeout):

        raise HTTPException(
            status_code=503,
            detail="Base de datos no disponible"
        )

    return {
        "status": "OK",
        "message": "API de AutoRent funcionando",
        "database": "connected"
    }
