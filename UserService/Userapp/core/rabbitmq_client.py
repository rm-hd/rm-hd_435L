# user-service/Userapp/core/rabbitmq_client.py
import pika
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class RabbitMQClient:
    """Each service has its OWN instance with dedicated connection"""

    def __init__(self, service_name: str):
        self.service_name = service_name
        self.connection = None
        self.channel = None
        self.is_connected = False

    def connect(self) -> bool:
        """Connect to RabbitMQ - call this once on startup"""
        try:
            # Each service connects to the SAME RabbitMQ server
            # but with its own IDENTIFIER
            parameters = pika.ConnectionParameters(
                host='rabbitmq',  # Docker service name
                port=5672,
                virtual_host='/dev',
                credentials=pika.PlainCredentials('admin', 'admin123'),
                connection_attempts=3,
                retry_delay=2,
                heartbeat=600,  # Keep connection alive
                blocked_connection_timeout=300
            )

            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()

            # Enable delivery confirmations
            self.channel.confirm_delivery()

            logger.info(f"[{self.service_name}] ✅ Connected to RabbitMQ")
            self.is_connected = True
            return True

        except Exception as e:
            logger.error(f"[{self.service_name}] ❌ Connection failed: {e}")
            self.is_connected = False
            return False

    def publish_event(self, event_name: str, payload: dict):
        """
        Publish domain event
        Example: publish_event("user.created", {"user_id": 123})
        """
        if not self.is_connected:
            raise RuntimeError("RabbitMQ not connected. Call connect() first.")

        message = {
            "event_type": event_name,
            "payload": payload,
            "timestamp": datetime.utcnow().isoformat(),
            "service": self.service_name
        }

        try:
            # Declare exchange (idempotent)
            self.channel.exchange_declare(
                exchange='domain_events',
                exchange_type='topic',
                durable=True
            )

            # Publish message
            self.channel.basic_publish(
                exchange='domain_events',
                routing_key=event_name,  # e.g., "user.created"
                body=json.dumps(message),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Persistent
                    content_type='application/json',
                    timestamp=int(datetime.utcnow().timestamp())
                )
            )

            logger.info(f"[{self.service_name}] 📤 Published {event_name}")
            return True

        except Exception as e:
            logger.error(f"[{self.service_name}] 📤 Publish failed: {e}")
            raise

    def start_consuming(self, queue_name: str, event_handlers: dict):
        """
        Start consuming events
        event_handlers = {"user.created": handler_function}
        """
        if not self.is_connected:
            raise RuntimeError("RabbitMQ not connected. Call connect() first.")

        # Declare exchange
        self.channel.exchange_declare(
            exchange='domain_events',
            exchange_type='topic',
            durable=True
        )

        # Declare queue (service-specific)
        self.channel.queue_declare(
            queue=queue_name,
            durable=True,
            arguments={
                'x-dead-letter-exchange': 'dlx_exchange',
                'x-message-ttl': 86400000  # 24 hour TTL
            }
        )

        # Bind queue to events
        for event_name in event_handlers.keys():
            self.channel.queue_bind(
                exchange='domain_events',
                queue=queue_name,
                routing_key=event_name
            )
            logger.info(f"[{self.service_name}] 🔗 Bound to {event_name}")

        def callback(ch, method, properties, body):
            try:
                message = json.loads(body)
                event_type = message['event_type']

                if event_type in event_handlers:
                    handler = event_handlers[event_type]
                    handler(message['payload'])
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                else:
                    logger.warning(f"[{self.service_name}] ⚠️ No handler for {event_type}")
                    ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

            except Exception as e:
                logger.error(f"[{self.service_name}] ❌ Message processing failed: {e}")
                # Send to dead-letter queue
                ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

        self.channel.basic_qos(prefetch_count=10)  # Fair dispatch
        self.channel.basic_consume(
            queue=queue_name,
            on_message_callback=callback
        )

        logger.info(f"[{self.service_name}] ✅ Consuming from {queue_name}")
        self.channel.start_consuming()

    def close(self):
        """Graceful shutdown"""
        if self.connection and not self.connection.is_closed:
            self.connection.close()
            logger.info(f"[{self.service_name}] ❌ Disconnected from RabbitMQ")