
from getpass import getpass

from app.database import pool
from app.security import hash_password


def create_admin():
    email = "admin@autorent.test"

    password = getpass("Introduce la contraseña del administrador: ")
    confirmation = getpass("Repite la contraseña: ")

    if password != confirmation:
        print("Las contraseñas no coinciden")
        return

    if len(password) < 12 or len(password.encode("utf-8")) > 72:
        print("Usa al menos 12 caracteres y un maximo de 72 bytes")
        return

    password_hash = hash_password(password)

    pool.open()

    try:
        pool.wait(timeout=10)

        with pool.connection() as conn:
            admin = conn.execute(
                """
                INSERT INTO users (
                    email,
                    password_hash,
                    role,
                    first_name,
                    last_name
                )
                VALUES (%s, %s, 'admin', %s, %s)
                ON CONFLICT (email) DO NOTHING
                RETURNING id, email, role
                """,
                (
                    email,
                    password_hash,
                    "Admin",
                    "AutoRent"
                )
            ).fetchone()

        if admin is None:
            print("Ya existe un usuario con ese correo")
        else:
            print("Administrador creado correctamente")
            print(admin)

    finally:
        pool.close()


if __name__ == "__main__":
    create_admin()
