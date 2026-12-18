from fastapi import FastAPI

app = FastAPI(
    title="City Leisure API",
    description="API для поиска городских мероприятий",
    version="1.0.0"
)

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