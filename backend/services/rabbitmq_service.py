"""
RabbitMQ Service - handles RabbitMQ connection and message publishing.
"""
import json
import logging
import pika
import threading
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
        self.telemetry_queue = "platform.telemetry"

        # Separate connections for consuming and publishing
        # This is necessary because BlockingConnection is not thread-safe
        # and the consumer blocks while other threads need to publish
        self.consume_connection = None
        self.consume_channel = None
        self.publish_connection = None
        self.publish_channel = None

        # Thread lock for thread-safe access to publish connection/channel
        # Consumer runs in its own thread and doesn't need locking
        self._publish_lock = threading.RLock()

    def _create_connection(self):
        """Create a RabbitMQ connection with standard parameters"""
        credentials = pika.PlainCredentials(self.user, self.password)
        parameters = pika.ConnectionParameters(
            host=self.host,
            port=self.port,
            credentials=credentials,
            heartbeat=600,  # Keep connection alive with 10-minute heartbeat
            blocked_connection_timeout=300  # Timeout for blocked connections
        )
        return pika.BlockingConnection(parameters)

    def connect(self):
        """Establish consumer connection to RabbitMQ"""
        try:
            self.consume_connection = self._create_connection()
            self.consume_channel = self.consume_connection.channel()

            # Declare critical queues (MUST succeed)
            self.consume_channel.queue_declare(queue=self.inbound_queue, durable=True)
            self.consume_channel.queue_declare(queue=self.outbound_queue, durable=True)

            # Declare telemetry queue (optional - don't block if unavailable)
            try:
                self.consume_channel.queue_declare(queue=self.telemetry_queue, durable=True)
            except Exception as e:
                logger.warning(f"Telemetry queue '{self.telemetry_queue}' unavailable during consumer setup: {e}")

            logger.info(f"Consumer connected to RabbitMQ at {self.host}:{self.port}")
            logger.info(f"Listening on queue: {self.inbound_queue}")

        except Exception as e:
            logger.error(f"Failed to connect consumer to RabbitMQ: {e}")
            raise

    def _ensure_publish_connection(self):
        """Ensure publish connection is open (must be called with lock held)"""
        try:
            is_open = (
                self.publish_connection is not None
                and self.publish_connection.is_open
                and self.publish_channel is not None
                and self.publish_channel.is_open
            )
        except Exception:
            is_open = False

        if not is_open:
            logger.info("Establishing publish connection to RabbitMQ...")
            try:
                if self.publish_connection:
                    self.publish_connection.close()
            except Exception:
                pass

            self.publish_connection = self._create_connection()
            self.publish_channel = self.publish_connection.channel()

            # Declare critical queues (MUST succeed)
            self.publish_channel.queue_declare(queue=self.inbound_queue, durable=True)
            self.publish_channel.queue_declare(queue=self.outbound_queue, durable=True)

            # Declare telemetry queue (optional - don't block if unavailable)
            try:
                self.publish_channel.queue_declare(queue=self.telemetry_queue, durable=True)
                logger.info(f"Telemetry queue '{self.telemetry_queue}' is available")
            except Exception as e:
                logger.warning(f"Telemetry queue '{self.telemetry_queue}' unavailable: {e}")
                logger.warning("Telemetry messages will fail, but operational messages will continue")

            logger.info(f"Publisher connected to RabbitMQ at {self.host}:{self.port}")

    def disconnect(self):
        """Close RabbitMQ connections"""
        # Close consumer connection
        if self.consume_channel:
            try:
                self.consume_channel.stop_consuming()
            except Exception:
                pass
        if self.consume_connection:
            try:
                self.consume_connection.close()
            except Exception:
                pass

        # Close publisher connection
        with self._publish_lock:
            if self.publish_channel:
                try:
                    self.publish_channel.close()
                except Exception:
                    pass
            if self.publish_connection:
                try:
                    self.publish_connection.close()
                except Exception:
                    pass

        logger.info("RabbitMQ connections closed")

    def publish_message(self, message: Dict[str, Any], queue: str = None):
        """
        Publish a message to the platform (thread-safe).
        Automatically reconnects if connection is closed.
        Uses a separate publish connection to avoid conflicts with consumer.

        Args:
            message: Message dictionary (will be converted to JSON)
            queue: Optional queue name (defaults to outbound_queue)
        """
        target_queue = queue or self.outbound_queue

        with self._publish_lock:
            try:
                # Ensure publish connection is alive
                self._ensure_publish_connection()

                # Log the full outgoing message
                logger.info("=" * 80)
                logger.info("📤 SENDING RABBITMQ MESSAGE")
                logger.info(f"Type: {message.get('type')}")
                logger.info(f"Queue: {target_queue}")
                #
                logger.info(f"Full message: {json.dumps(message, indent=2)}")
                logger.info("=" * 80)

                self.publish_channel.basic_publish(
                    exchange='',
                    routing_key=target_queue,
                    body=json.dumps(message),
                    properties=pika.BasicProperties(
                        delivery_mode=2,  # Make message persistent
                        content_type='application/json'
                    )
                )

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

    def send_move_played(
        self,
        match_id: str,
        player_id: str,
        player_name: str,
        player_type: str,
        column: int,
        row: int,
        move_number: int,
        board_state: List[List[int]]
    ):
        """
        Send MOVE_PLAYED message to platform for telemetry tracking.
        Routes to dedicated telemetry queue for fault isolation.

        Args:
            match_id: Match identifier
            player_id: Player who made the move
            player_name: Player's display name
            player_type: Player type (HUMAN or AI)
            column: Column where piece was dropped (0-6)
            row: Row where piece landed (0-5)
            move_number: Sequential move number in the game
            board_state: Current board state after the move
        """
        message = {
            "type": "MOVE_PLAYED",
            "gameId": self.game_id,
            "playerId": player_id,
            "matchId": match_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "payload": {
                "gameId": self.game_id,
                "matchId": match_id,
                "playerId": player_id,
                "playerName": player_name,
                "playerType": player_type,
                "column": column,
                "row": row,
                "moveNumber": move_number,
                "boardState": board_state
            }
        }

        # Route to telemetry queue instead of main outbound queue
        self.publish_message(message, queue=self.telemetry_queue)
        logger.debug(f"Sent MOVE_PLAYED telemetry for match {match_id}: player={player_name}, column={column}, move={move_number}")

    def send_game_started_telemetry(
        self,
        match_id: str,
        player_1: Dict[str, Any],
        player_2: Dict[str, Any],
        game_mode: str,
        ai_difficulty: Optional[str] = None
    ):
        """
        Send GAME_STARTED telemetry event.
        Routes to telemetry queue for analytics.

        Args:
            match_id: Match identifier
            player_1: Player 1 data (playerId, playerName, playerType, etc.)
            player_2: Player 2 data (playerId, playerName, playerType, etc.)
            game_mode: Game mode (MULTIPLAYER, AI, etc.)
            ai_difficulty: AI difficulty if applicable
        """
        message = {
            "type": "GAME_STARTED",
            "gameId": self.game_id,
            "playerId": None,
            "matchId": match_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "payload": {
                "gameId": self.game_id,
                "matchId": match_id,
                "gameMode": game_mode,
                "player1": player_1,
                "player2": player_2,
                "aiDifficulty": ai_difficulty,
                "startedAt": datetime.utcnow().isoformat() + "Z"
            }
        }

        self.publish_message(message, queue=self.telemetry_queue)
        logger.info(f"Sent GAME_STARTED telemetry for match {match_id}")

    def send_game_ended_telemetry(
        self,
        match_id: str,
        winner: Optional[Dict[str, str]],
        outcome: str,
        duration_seconds: float,
        total_moves: int,
        stats: Dict[str, Any]
    ):
        """
        Send GAME_COMPLETED telemetry event.
        Routes to telemetry queue for analytics (separate from operational GAME_ENDED).

        Args:
            match_id: Match identifier
            winner: Winner data or None for draw
            outcome: Game outcome (WIN, DRAW, FORFEIT)
            duration_seconds: Game duration in seconds
            total_moves: Total number of moves played
            stats: Additional game statistics
        """
        message = {
            "type": "GAME_COMPLETED",
            "gameId": self.game_id,
            "playerId": None,
            "matchId": match_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "payload": {
                "gameId": self.game_id,
                "matchId": match_id,
                "outcome": outcome,
                "winner": winner,
                "durationSeconds": duration_seconds,
                "totalMoves": total_moves,
                "stats": stats,
                "endedAt": datetime.utcnow().isoformat() + "Z"
            }
        }

        self.publish_message(message, queue=self.telemetry_queue)
        logger.info(f"Sent GAME_COMPLETED telemetry for match {match_id}: outcome={outcome}, moves={total_moves}")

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
        Automatically reconnects if connection is lost.
        Uses dedicated consumer connection separate from publisher.

        Args:
            callback: Function to handle incoming messages
        """
        while True:
            try:
                # Check and reconnect consumer connection if needed
                try:
                    is_open = (
                        self.consume_connection is not None
                        and self.consume_connection.is_open
                        and self.consume_channel is not None
                        and self.consume_channel.is_open
                    )
                except Exception:
                    is_open = False

                if not is_open:
                    logger.warning("Consumer connection closed. Reconnecting...")
                    try:
                        if self.consume_connection:
                            self.consume_connection.close()
                    except Exception:
                        pass

                    self.consume_connection = self._create_connection()
                    self.consume_channel = self.consume_connection.channel()

                    # Declare critical queues (MUST succeed)
                    self.consume_channel.queue_declare(queue=self.inbound_queue, durable=True)
                    self.consume_channel.queue_declare(queue=self.outbound_queue, durable=True)

                    # Declare telemetry queue (optional - don't block if unavailable)
                    try:
                        self.consume_channel.queue_declare(queue=self.telemetry_queue, durable=True)
                    except Exception as e:
                        logger.warning(f"Telemetry queue '{self.telemetry_queue}' unavailable during reconnect: {e}")

                    logger.info("Consumer reconnected to RabbitMQ")

                self.consume_channel.basic_consume(
                    queue=self.inbound_queue,
                    on_message_callback=callback,
                    auto_ack=False
                )

                logger.info(f"Waiting for messages on {self.inbound_queue}...")
                self.consume_channel.start_consuming()

            except KeyboardInterrupt:
                logger.info("Shutting down consumer...")
                self.disconnect()
                break
            except Exception as e:
                logger.error(f"Error while consuming messages: {e}")
                logger.info("Will attempt to reconnect in 5 seconds...")
                try:
                    if self.consume_channel:
                        try:
                            self.consume_channel.stop_consuming()
                        except Exception:
                            pass
                    if self.consume_connection:
                        try:
                            self.consume_connection.close()
                        except Exception:
                            pass
                except Exception:
                    pass
                import time
                time.sleep(5)
