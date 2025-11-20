from fastapi import FastAPI

from app.routers import  bookings

app = FastAPI(
    title="My FastAPI Application",
    description="This is a sample FastAPI application.",
    version="1.0.0"
)
app.include_router(bookings.router)