from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware

from app.api.dependencies import DbSession
from app.api.exception_handlers import register_exception_handlers
from app.api.routers import (
    adoption_applications,
    dashboard,
    favourites,
    health,
    pets,
    photos,
    users,
)
from app.infrastructure.config import get_settings
from app.infrastructure.persistence.database import database_is_available
from app.infrastructure.persistence.mapping import start_mappers

start_mappers()

app = FastAPI(title="Pet Adoption API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
register_exception_handlers(app)
app.include_router(users.router)
app.include_router(pets.router)
app.include_router(health.router)
app.include_router(photos.router)
app.include_router(favourites.router)
app.include_router(adoption_applications.router)
app.include_router(dashboard.router)


@app.get("/health")
def health(db: DbSession) -> dict[str, str]:
    if not database_is_available(db):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Database unavailable")
    return {"status": "ok", "database": "ok"}
