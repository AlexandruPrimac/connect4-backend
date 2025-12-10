"""
RabbitMQ Service - handles RabbitMQ connection and message publishing.
"""
import json
import logging
import pika
from datetime import datetime
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)


class RabbitMQService:
    """
    Service for RabbitMQ messaging operations.
    Handles connection management and message publishing.
    """

    def __init__(self, host: str, port: int, user: str, password: str, game_id: str):
        """
        Initialize RabbitMQ service.

        Args:
            host: RabbitMQ host
            port: RabbitMQ port
            user: RabbitMQ username
            password: RabbitMQ password
            game_id: Game ID for queue naming
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.game_id = game_id

        # Queue names
        self.inbound_queue = f"game.{game_id}.inbound"
        self.outbound_queue = "platform.inbound"

        self.connection = None
        self.channel = None

    def connect(self):
        """Establish connection to RabbitMQ"""
        try:
            credentials = pika.PlainCredentials(self.user, self.password)
            parameters = pika.ConnectionParameters(
                host=self.host,
                port=self.port,
                credentials=credentials
            )

            self.connection = pika.BlockingConnection(parameters)
            self.channel = self.connection.channel()

            # Declare queues
            self.channel.queue_declare(queue=self.inbound_queue, durable=True)
            self.channel.queue_declare(queue=self.outbound_queue, durable=True)

            logger.info(f"Connected to RabbitMQ at {self.host}:{self.port}")
            logger.info(f"Listening on queue: {self.inbound_queue}")
            logger.info(f"Publishing to queue: {self.outbound_queue}")

        except Exception as e:
            logger.error(f"Failed to connect to RabbitMQ: {e}")
            raise

    def disconnect(self):
        """Close RabbitMQ connection"""
        if self.channel:
            self.channel.stop_consuming()
        if self.connection:
            self.connection.close()
        logger.info("RabbitMQ connection closed")

    def publish_message(self, message: Dict[str, Any]):
        """
        Publish a message to the platform.

        Args:
            message: Message dictionary (will be converted to JSON)
        """
        try:
            self.channel.basic_publish(
                exchange='',
                routing_key=self.outbound_queue,
                body=json.dumps(message),
                properties=pika.BasicProperties(
                    delivery_mode=2,  # Make message persistent
                    content_type='application/json'
                )
            )
            logger.debug(f"Published message to {self.outbound_queue}: {message['type']}")

        except Exception as e:
            logger.error(f"Failed to publish message: {e}", exc_info=True)
            raise

    def send_game_ready(self, match_id: str, player_urls: List[Dict[str, str]]):
        """
        Send GAME_READY message to platform.

        Args:
            match_id: Match identifier
            player_urls: List of player URLs
        """
        message = {
            "type": "GAME_READY",
            "gameId": self.game_id,
            "playerId": None,
            "matchId": match_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "payload": {
                "gameId": self.game_id,
                "matchId": match_id,
                "status": "READY",
                "players": player_urls
            }
        }

        self.publish_message(message)
        logger.info(f"Sent GAME_READY for match {match_id}")

    def send_game_ended(
        self,
        match_id: str,
        outcome: str,
        winner: Optional[Dict[str, str]],
        stats: Dict[str, Any],
        achievements: Optional[List[Dict[str, Any]]] = None
    ):
        """
        Send GAME_ENDED message to platform.

        Args:
            match_id: Match identifier
            outcome: Game outcome ("WIN", "DRAW", "FORFEIT", etc.)
            winner: Winner data or None for draw
            stats: Game statistics
            achievements: List of unlocked achievements
        """
        message = {
            "type": "GAME_ENDED",
            "gameId": self.game_id,
            "playerId": None,
            "matchId": match_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "payload": {
                "gameId": self.game_id,
                "matchId": match_id,
                "status": "COMPLETED",
                "outcome": outcome,
                "winner": winner,
                "stats": stats,
                "achievements": achievements or []
            }
        }

        self.publish_message(message)
        logger.info(f"Sent GAME_ENDED for match {match_id}: outcome={outcome}")

    def send_game_error(self, match_id: str, error_type: str, error_message: str):
        """
        Send GAME_ERROR message to platform.

        Args:
            match_id: Match identifier
            error_type: Error type
            error_message: Detailed error message
        """
        message = {
            "type": "GAME_ERROR",
            "gameId": self.game_id,
            "playerId": None,
            "matchId": match_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "payload": {
                "gameId": self.game_id,
                "matchId": match_id,
                "error": error_type,
                "message": error_message
            }
        }

        self.publish_message(message)
        logger.error(f"Sent GAME_ERROR for match {match_id}: {error_type} - {error_message}")

    def start_consuming(self, callback):
        """
        Start consuming messages from inbound queue.

        Args:
            callback: Function to handle incoming messages
        """
        try:
            self.channel.basic_consume(
                queue=self.inbound_queue,
                on_message_callback=callback,
                auto_ack=False
            )

            logger.info(f"Waiting for messages on {self.inbound_queue}...")
            self.channel.start_consuming()

        except KeyboardInterrupt:
            logger.info("Shutting down consumer...")
            self.disconnect()
        except Exception as e:
            logger.error(f"Error while consuming messages: {e}")
            raise
