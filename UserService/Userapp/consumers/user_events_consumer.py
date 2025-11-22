# user-service/Userapp/consumers/payment_consumer.py
import logging
from Userapp.database import get_db
from Userapp.models import User

from Userapp.rabbitmq_instance import rabbitmq_client

logger = logging.getLogger(__name__)

def handle_payment_succeeded(payload: dict):
    """
    Handle payment.succeeded event from payment-service
    """
    user_id = payload['user_id']
    subscription_type = payload['subscription_type']

    # Get DB session for consumer
    db = next(get_db())

    try:
        # Update user subscription
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.subscription_type = subscription_type
            user.is_active = True
            db.commit()
            logger.info(f"✅ User {user_id} upgraded to {subscription_type}")
        else:
            logger.error(f"❌ User {user_id} not found")

    except Exception as e:
        logger.error(f"❌ Failed to update user subscription: {e}")
        db.rollback()
    finally:
        db.close()

def handle_payment_failed(payload: dict):
    """Handle payment.failed event"""
    user_id = payload['user_id']
    reason = payload['reason']

    db = next(get_db())
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.subscription_status = "payment_failed"
            db.commit()
            logger.warning(f"⚠️ User {user_id} payment failed: {reason}")
    finally:
        db.close()

# Dictionary mapping events to handlers
PAYMENT_EVENT_HANDLERS = {
    "payment.succeeded": handle_payment_succeeded,
    "payment.failed": handle_payment_failed,
    
}

def handle_payment_refunded(payload: dict):
    """Handle payment.refunded event"""
    logger.info(f"Refund processed: {payload}")

def start_payment_consumer():
    """Start consuming payment events"""
    rabbitmq_client.start_consuming(
        queue_name="user_service_payment_queue",
        event_handlers=PAYMENT_EVENT_HANDLERS
    )