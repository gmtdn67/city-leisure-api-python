from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.core.config import settings
from app.core.database import engine
from app.api.routes.venues import router as venues_router
from app.api.routes.catalog import router as catalog_router
from app.api.routes.events import router as events_router
from app.api.routes.auth import router as auth_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting City Leisure API...")
    yield
    await engine.dispose()
    print("City Leisure API stopped.")


app = FastAPI(
    title=settings.APP_NAME,
    description="API для поиска городских мероприятий",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.include_router(venues_router)
app.include_router(catalog_router)
app.include_router(events_router)
app.include_router(auth_router)

@app.get("/")
async def root():
    return {"message": "City Leisure API is running"}


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/health/database")
async def database_health_check():
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))

    return {"status": "ok", "database": "connected"}