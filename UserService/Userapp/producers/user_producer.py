# user-service/Userapp/producers/user_producer.py
import logging

from Userapp.rabbitmq_instance import rabbitmq_client

logger = logging.getLogger(__name__)

class UserProducer:
    """Encapsulates all user-related event publishing"""

    @staticmethod
    def user_created(user_id: int, email: str, full_name: str):
        """Publish user.created event"""
        rabbitmq_client.publish_event(
            event_name="user.created",
            payload={
                "user_id": user_id,
                "email": email,
                "full_name": full_name,
                "metadata": {"version": "1.0"}
            }
        )
        logger.info(f"Published user.created event for ID {user_id}")

    @staticmethod
    def user_updated(user_id: int, changes: dict):
        """Publish user.updated event"""
        rabbitmq_client.publish_event(
            event_name="user.updated",
            payload={
                "user_id": user_id,
                "changes": changes,
                "timestamp": "2024-01-01T12:00:00Z"
            }
        )

    @staticmethod
    def user_deleted(user_id: int):
        """Publish user.deleted event"""
        rabbitmq_client.publish_event(
            event_name="user.deleted",
            payload={"user_id": user_id}
        )

# Create singleton instance
user_producer = UserProducer()