
from fastapi import FastAPI

from app.api.routes import health, query

app = FastAPI(
    title="NEXUS API",
    description="Engineering Intelligence Platform",
    version="0.1.0"
)

app.include_router(health.router, prefix="/api/v1")
app.include_router(query.router, prefix="/api/v1")


@app.get("/")
def root():
    return {
        "message": "Welcome to NEXUS",
        "status": "running"
    }
