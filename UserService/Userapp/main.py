import threading
from contextlib import asynccontextmanager

from Userapp.consumers.user_events_consumer import start_payment_consumer

from Userapp.core.rabbitmq_client import logger
from Userapp.rabbitmq_instance import rabbitmq_client
from Userapp.routers import users
from fastapi import FastAPI



@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Connect to RabbitMQ and start consumers
    if rabbitmq_client.connect():
        # Start consumer in background thread
        consumer_thread = threading.Thread(
            target=start_payment_consumer,
            daemon=True  # Auto-cleanup on shutdown
        )
        consumer_thread.start()
        logger.info("🚀 Payment consumer started in background")

    yield 

    # Shutdown: Clean up
    rabbitmq_client.close()

app = FastAPI(lifespan= lifespan)
app.include_router(users.router)