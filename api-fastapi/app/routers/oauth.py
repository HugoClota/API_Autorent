
import time
import httpx

from fastapi import (
    APIRouter,
    Request,
    Depends,
    HTTPException
)

from fastapi.responses import JSONResponse

from authlib.integrations.starlette_client import (
    OAuth,
    OAuthError
)

from starlette.concurrency import run_in_threadpool

from app.config import (
    GITHUB_CLIENT_ID,
    GITHUB_CLIENT_SECRET,
    GITHUB_CALLBACK_URL
)

from app.security import (
    create_access_token,
    get_current_user
)

from app.services.oauth import (
    find_oauth_user,
    link_oauth_identity
)


router = APIRouter(
    prefix="/api/auth",
    tags=["OAuth"]
)


oauth = OAuth()


# Configurar GitHub OAuth
if GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET:

    oauth.register(
        name="github",

        client_id=GITHUB_CLIENT_ID,
        client_secret=GITHUB_CLIENT_SECRET,

        access_token_url=(
            "https://github.com/login/oauth/access_token"
        ),

        authorize_url=(
            "https://github.com/login/oauth/authorize"
        ),

        api_base_url="https://api.github.com/",

        client_kwargs={
            "scope": "read:user user:email",
            "code_challenge_method": "S256",
            "token_endpoint_auth_method": "client_secret_post"
        }
    )


# ==========================================
# GET - Iniciar sesion con GitHub
# ==========================================

@router.get(
    "/github",
    summary="Iniciar sesion con GitHub"
)
async def github_login(request: Request):

    if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET:

        raise HTTPException(
            status_code=503,
            detail="GitHub OAuth no esta configurado"
        )

    request.session.clear()

    return await oauth.github.authorize_redirect(
        request,
        GITHUB_CALLBACK_URL
    )


# ==========================================
# GET - Callback de GitHub
# ==========================================

@router.get(
    "/github/callback",
    summary="Procesar la respuesta de GitHub"
)
async def github_callback(request: Request):

    if not GITHUB_CLIENT_ID or not GITHUB_CLIENT_SECRET:

        raise HTTPException(
            status_code=503,
            detail="GitHub OAuth no esta configurado"
        )

    try:

        token = await oauth.github.authorize_access_token(
            request
        )

        # Obtener el perfil de GitHub
        profile_response = await oauth.github.get(
            "user",
            token=token
        )

        profile_response.raise_for_status()
        profile = profile_response.json()

        # Obtener los correos del usuario
        emails_response = await oauth.github.get(
            "user/emails",
            token=token
        )

        emails_response.raise_for_status()
        emails = emails_response.json()

    except OAuthError:

        request.session.clear()

        raise HTTPException(
            status_code=400,
            detail="No se ha podido completar la autenticacion"
        )

    except (httpx.HTTPError, ValueError):

        request.session.clear()

        raise HTTPException(
            status_code=502,
            detail="Error al consultar GitHub"
        )

    github_id = profile.get("id")

    if type(github_id) is not int or github_id <= 0:

        raise HTTPException(
            status_code=400,
            detail="Identidad de GitHub incorrecta"
        )

    github_id = str(github_id)

    # Obtener el correo principal verificado
    email = next(
        (
            item["email"]
            for item in emails
            if item.get("primary")
            and item.get("verified")
            and item.get("email")
        ),
        None
    )

    if not email or len(email) > 255:

        raise HTTPException(
            status_code=403,
            detail="GitHub no tiene un correo principal verificado"
        )

    # Buscar la cuenta local
    user = await run_in_threadpool(
        find_oauth_user,
        "github",
        github_id
    )

    request.session.clear()

    # Si la cuenta no esta vinculada
    if user is None:

        request.session["oauth_pending"] = {
            "provider": "github",
            "subject": github_id,
            "email": email,
            "expires_at": int(time.time()) + 600
        }

        return JSONResponse(
            content={
                "message": "Identidad de GitHub verificada",
                "linked": False,
                "email": email,
                "next_step": (
                    "Inicia sesion en AutoRent "
                    "y ejecuta POST /api/auth/oauth/link"
                )
            },
            headers={
                "Cache-Control": "no-store"
            }
        )

    # Comprobar que la cuenta esta activa
    if not user["is_active"] or user["role"] != "customer":

        raise HTTPException(
            status_code=403,
            detail="Cuenta no disponible"
        )

    # Generar nuestro propio JWT
    access_token = create_access_token(user)

    return JSONResponse(
        content={
            "message": "Inicio de sesion con GitHub correcto",
            "linked": True,
            "token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "email": user["email"],
                "role": user["role"],
                "first_name": user["first_name"],
                "last_name": user["last_name"]
            }
        },
        headers={
            "Cache-Control": "no-store"
        }
    )


# ==========================================
# POST - Vincular GitHub con AutoRent
# ==========================================

@router.post(
    "/oauth/link",
    summary="Vincular GitHub con AutoRent"
)
def link_account(
    request: Request,
    current_user: dict = Depends(get_current_user)
):

    pending = request.session.get("oauth_pending")

    if not pending or pending.get("provider") != "github":

        raise HTTPException(
            status_code=400,
            detail="Primero debes autenticarte con GitHub"
        )

    if pending["expires_at"] <= int(time.time()):

        request.session.clear()

        raise HTTPException(
            status_code=400,
            detail="La autorizacion ha expirado"
        )

    identity = link_oauth_identity(
        "github",
        pending["subject"],
        pending["email"],
        current_user
    )

    request.session.clear()

    return {
        "message": "Cuenta de GitHub vinculada correctamente",
        "provider": identity["provider"],
        "user_id": identity["user_id"]
    }
