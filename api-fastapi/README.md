
# AutoRent API - FastAPI

API REST para la gestion de una plataforma de alquiler de vehiculos.

Proyecto desarrollado para la Practica 3 del modulo M12 del
Ciclo Superior de Desarrollo de Aplicaciones Web de Monlau.

## 1. Descripcion

AutoRent permite gestionar las sucursales, modelos de vehiculos,
vehiculos, usuarios y reservas de una empresa de alquiler.

La API esta desarrollada con FastAPI y utiliza PostgreSQL como
sistema gestor de bases de datos.

Incluye autenticacion mediante JWT, control de acceso basado
en roles e inicio de sesion mediante GitHub OAuth.

## 2. Tecnologias utilizadas

- Python 3.13
- FastAPI
- Uvicorn
- PostgreSQL 16
- Docker y Docker Compose
- Psycopg 3
- Pydantic
- PyJWT
- bcrypt
- Authlib
- HTTPX
- Python-dotenv
- Swagger UI y OpenAPI
- Git y GitHub

## 3. Estructura del proyecto

```text
api-fastapi/
├── app/
│   ├── routers/
│   ├── schemas/
│   ├── services/
│   ├── config.py
│   ├── database.py
│   └── security.py
├── migrations/
│   └── 03_oauth_identities.sql
├── .env.example
├── .gitignore
├── create_admin.py
├── main.py
├── requirements.txt
└── README.md
```

### Responsabilidades

- routers: definicion de endpoints HTTP.
- schemas: validacion de peticiones y respuestas.
- services: logica de negocio reutilizable.
- config.py: configuracion mediante variables de entorno.
- database.py: pool de conexiones con PostgreSQL.
- security.py: contrasenas, JWT y autorizacion.
- migrations: cambios adicionales de la base de datos.
- main.py: configuracion principal de FastAPI.

## 4. Requisitos previos

- Python 3.13.
- Docker Desktop.
- Docker Compose.
- Git.
- Una cuenta de GitHub para configurar OAuth.

## 5. Instalacion

Desde la carpeta principal AutoRent:

```powershell
cd database
docker compose up -d
docker compose ps
cd ../api-fastapi
```

Crear el entorno virtual:

```powershell
py -3.13 -m venv .venv313
```

Activar el entorno virtual en Windows:

```powershell
.\.venv313\Scripts\Activate.ps1
```

Si PowerShell bloquea la activacion:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

Instalar las dependencias:

```powershell
python -m pip install -r requirements.txt
```

## 6. Variables de entorno

Copiar la plantilla de configuracion:

```powershell
Copy-Item .env.example .env
```

Configurar el archivo .env con los siguientes campos:

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_USER=admin
DB_PASSWORD=CONTRASENA_DE_POSTGRESQL
DB_NAME=autorent

JWT_SECRET=CLAVE_JWT_PRIVADA
JWT_EXPIRE_MINUTES=1440

SESSION_SECRET=CLAVE_DE_SESION_PRIVADA

GITHUB_CLIENT_ID=CLIENT_ID
GITHUB_CLIENT_SECRET=CLIENT_SECRET
GITHUB_CALLBACK_URL=http://127.0.0.1:8000/api/auth/github/callback
```

La contrasena de PostgreSQL debe coincidir con la configuracion
de database/docker-compose.yml.

Generar las claves JWT y SESSION_SECRET de manera independiente:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Ejecutar el comando dos veces y utilizar una clave diferente
para cada variable.

El archivo .env no debe publicarse en GitHub.

## 7. Migracion de la base de datos

Ejecutar desde api-fastapi:

```powershell
Get-Content -Raw .\migrations\03_oauth_identities.sql | docker exec -i rentacar_postgres psql -v ON_ERROR_STOP=1 -U admin -d autorent
```

Esta migracion crea la tabla oauth_identities, que permite
relacionar usuarios locales con proveedores externos.

Comprobar las tablas:

```powershell
docker exec rentacar_postgres psql -U admin -d autorent -c '\dt'
```

## 8. Crear un administrador

```powershell
python create_admin.py
```

El script permite introducir una contrasena de forma segura.

Correo del administrador:

admin@autorent.test

La contrasena debe contener al menos 12 caracteres y no superar
los 72 bytes.

Si el administrador ya existe, el script no lo modifica.

## 9. Ejecutar la API

```powershell
python -m uvicorn main:app --reload
```

Direcciones disponibles:

- API: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI: http://127.0.0.1:8000/openapi.json
- Health: http://127.0.0.1:8000/api/health

## 10. Endpoints

### Sucursales

| Metodo | Endpoint | Permisos |
|---|---|---|
| GET | /api/branches | Publico |
| GET | /api/branches/{branch_id} | Publico |
| POST | /api/branches | Admin |
| PUT | /api/branches/{branch_id} | Admin |
| DELETE | /api/branches/{branch_id} | Admin |

### Categorias

| Metodo | Endpoint | Permisos |
|---|---|---|
| GET | /api/categories | Publico |

### Modelos

| Metodo | Endpoint | Permisos |
|---|---|---|
| GET | /api/models | Publico |
| GET | /api/models/{model_id} | Publico |
| POST | /api/models | Admin |
| PUT | /api/models/{model_id} | Admin |
| DELETE | /api/models/{model_id} | Admin |

### Vehiculos

| Metodo | Endpoint | Permisos |
|---|---|---|
| GET | /api/cars | Publico |
| GET | /api/cars/{car_id} | Publico |
| POST | /api/cars | Admin |
| PUT | /api/cars/{car_id} | Admin |
| DELETE | /api/cars/{car_id} | Admin |

El listado de vehiculos admite filtros:

- branch_id: filtrar por sucursal.
- available: filtrar por disponibilidad operativa.

### Usuarios

| Metodo | Endpoint | Permisos |
|---|---|---|
| GET | /api/users | Admin |
| GET | /api/users/{user_id} | Propietario o admin |
| POST | /api/users | Admin |
| PUT | /api/users/{user_id} | Propietario o admin |
| DELETE | /api/users/{user_id} | Admin |

### Reservas

| Metodo | Endpoint | Permisos |
|---|---|---|
| GET | /api/reservations | Usuario autenticado |
| GET | /api/reservations/{reservation_id} | Propietario o admin |
| POST | /api/reservations | Cliente |
| PUT | /api/reservations/{reservation_id} | Propietario o admin |
| DELETE | /api/reservations/{reservation_id} | Admin |
| PATCH | /api/reservations/{reservation_id}/status | Segun rol y estado |

Los clientes solo pueden consultar sus propias reservas.

Los administradores pueden consultar todas las reservas.

### Autenticacion

| Metodo | Endpoint | Permisos |
|---|---|---|
| POST | /api/auth/register | Publico |
| POST | /api/auth/login | Publico |
| GET | /api/auth/me | Usuario autenticado |
| PUT | /api/auth/change-password | Usuario autenticado |

### OAuth

| Metodo | Endpoint | Permisos |
|---|---|---|
| GET | /api/auth/github | Publico |
| GET | /api/auth/github/callback | Publico |
| POST | /api/auth/oauth/link | Cliente autenticado |

### Sistema

| Metodo | Endpoint | Permisos |
|---|---|---|
| GET | / | Publico |
| GET | /api/health | Publico |

La API contiene 36 operaciones HTTP, incluyendo 25 operaciones
CRUD correspondientes a cinco recursos principales.

## 11. Seguridad

La API incorpora las siguientes medidas:

### JWT

El usuario recibe un token JWT despues de iniciar sesion.

Las peticiones protegidas utilizan la cabecera:

```http
Authorization: Bearer TOKEN
```

El servidor valida la firma y expiracion del token y comprueba
que el usuario sigue activo en PostgreSQL.

### bcrypt

Las contrasenas se almacenan mediante hashes bcrypt.

No se almacenan contrasenas en texto plano.

### Control de roles

Existen dos roles:

- admin: gestion administrativa de los recursos.
- customer: acceso a las funcionalidades de cliente.

### Control de propiedad

Los clientes no pueden consultar o modificar perfiles ni
reservas pertenecientes a otros usuarios.

### Validacion

Pydantic comprueba tipos de datos, campos obligatorios,
longitudes, fechas y valores permitidos.

### Inyeccion SQL

Las consultas utilizan parametros separados de las
instrucciones SQL mediante Psycopg.

### Proteccion de credenciales

Las claves privadas se almacenan en variables de entorno
y el archivo .env se excluye del repositorio mediante .gitignore.

## 12. GitHub OAuth

La API utiliza GitHub OAuth 2.0 mediante Authlib.

Para configurar el proveedor:

1. Acceder a los ajustes de desarrollador de GitHub.
2. Crear una OAuth App.
3. Configurar como Homepage URL:

   http://127.0.0.1:8000

4. Configurar como Redirect URI:

   http://127.0.0.1:8000/api/auth/github/callback

5. Generar Client ID y Client Secret.
6. Introducir las credenciales en .env.

La cuenta local debe estar registrada con el correo
principal verificado de GitHub.

### Primera vinculacion

1. Registrar un cliente en AutoRent.
2. Iniciar sesion en AutoRent y obtener un JWT.
3. Autorizar el acceso mediante /api/auth/github.
4. Ejecutar POST /api/auth/oauth/link con el JWT,
   utilizando el mismo navegador.

### Inicio de sesion posterior

Acceder a:

http://127.0.0.1:8000/api/auth/github

Si la identidad esta vinculada, AutoRent genera su propio JWT.

El sistema utiliza el identificador de GitHub para reconocer
al usuario, sin vincular cuentas automaticamente por correo.

No se solicita acceso a repositorios privados.

## 13. Logica de reservas

El servidor comprueba:

- Existencia del vehiculo.
- Disponibilidad operativa.
- Sucursal de recogida.
- Existencia de la sucursal de devolucion.
- Validez de las fechas.
- Identidad del cliente autenticado.

El precio se calcula automaticamente utilizando la tarifa
diaria del modelo y los bloques de 24 horas iniciados.

PostgreSQL dispone de una restriccion de exclusion para
evitar reservas solapadas del mismo vehiculo.

Estados disponibles:

- pending
- confirmed
- in_progress
- completed
- cancelled

Los clientes pueden cancelar reservas cuando su estado lo permite.

Los administradores pueden gestionar las transiciones permitidas.

## 14. Codigos HTTP

| Codigo | Significado |
|---|---|
| 200 | Operacion realizada correctamente |
| 201 | Recurso creado |
| 302 | Redireccion OAuth |
| 400 | Solicitud incorrecta |
| 401 | Autenticacion ausente o invalida |
| 403 | Permisos insuficientes |
| 404 | Recurso no encontrado |
| 409 | Conflicto con los datos existentes |
| 422 | Error de validacion |
| 502 | Error al consultar el proveedor OAuth |
| 503 | Servicio no disponible |

## 15. Base de datos

La API utiliza PostgreSQL con las siguientes tablas:

- users
- branches
- car_categories
- car_models
- cars
- reservations
- payments
- email_logs
- oauth_identities

El esquema original pertenece al proyecto AutoRent.

La tabla oauth_identities se incorpora mediante una migracion.

Las tablas payments y email_logs existen en la base de datos,
pero no disponen de CRUD propios en esta version de FastAPI.

## 16. Pruebas

Los endpoints pueden probarse mediante Swagger UI.

Las operaciones protegidas requieren iniciar sesion y utilizar
el boton Authorize con un JWT valido.

Se deben verificar las operaciones CRUD, la validacion,
los permisos de usuario y el flujo completo de OAuth.

## 17. Limitaciones

Esta version esta destinada a un entorno academico de desarrollo.

Para desplegarla en produccion seria necesario incorporar
HTTPS, reforzar la gestion de sesiones, controlar los intentos
de autenticacion y gestionar la revocacion de tokens.

## 18. Proyecto

AutoRent - Practica 3
Desarrollo de Aplicaciones Web
Monlau Centre d'Estudis
