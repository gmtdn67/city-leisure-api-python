from fastapi import FastAPI
from contextlib import asynccontextmanager
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine
from app.api.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Starting City Leisure API...")

    yield

    await engine.dispose()   # корректное закрытие пула подключений к бд при остановке приложения

    print("City Leisure API stopped")


app = FastAPI(
    title=settings.APP_NAME,
    description="API для поиска городских мероприятий",
    version=settings.APP_VERSION,
    lifespan=lifespan   # управление жизненного цикла приложения
)

app.include_router(api_router)

@app.get("/")
async def root():
    return {
        "message": "City Leisure API is running"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "ok"
    }

@app.get("/health/database")
async def database_health_chech():
    async with engine.connect() as connection:
        await connection.execute(text('SELECT 1'))

    return {
        "status": "ok",
        "database": "connected"
    }