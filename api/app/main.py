from fastapi import FastAPI
from starlette.middleware.sessions import SessionMiddleware

from app.auth.cookies import is_https
from app.core.logging import configure_logging
from app.core.settings import get_settings
from app.routers import (
    assets,
    auth,
    categories,
    findings,
    github,
    health,
    hubs,
    overview,
    scopes,
    sweeps,
)

settings = get_settings()
if settings.session_secret is None:
    raise RuntimeError("SESSION_SECRET is not set in .env")

configure_logging()
app = FastAPI(title="Attackfold")
# Holds state, nonce and the PKCE verifier during the Google round trip only.
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret.get_secret_value(),
    session_cookie="attackfold_oauth",
    max_age=600,
    path="/api/v1/auth",
    same_site="lax",
    https_only=is_https(settings),
)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(hubs.router)
app.include_router(scopes.router)
app.include_router(assets.router)
app.include_router(categories.router)
app.include_router(sweeps.router)
app.include_router(github.router)
app.include_router(findings.router)
app.include_router(overview.router)
