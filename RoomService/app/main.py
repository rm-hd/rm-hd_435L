from fastapi import FastAPI

from app.routers import  rooms

app = FastAPI(
    title="My FastAPI Application",
    description="This is a sample FastAPI application.",
    version="1.0.0"
)
app.include_router(rooms.router)