"""
Game Message Consumer - refactored version using services.

Handles RabbitMQ messaging between the Connect 4 game service
and the Spring Boot platform.
"""
import json
import logging
import uuid
import threading
from typing import Dict, List, Any
# Use the optimised Game implementation; the legacy engine has been archived.
from connect4_game import Game  # type: ignore
from backend.services import GameService, RabbitMQService
from backend.config import config

logger = logging.getLogger(__name__)


class GameConsumer:
    """
    Handles RabbitMQ messaging between Python game service and Spring Boot platform.
    Delegates to GameService and RabbitMQService for specific operations.
    """

    def __init__(self, game_service: GameService, rabbitmq_service: RabbitMQService):
        """
        Initialize the game consumer.

        Args:
            game_service: GameService instance for game management
            rabbitmq_service: RabbitMQService instance for messaging
        """
        self.game_service = game_service
        self.rabbitmq_service = rabbitmq_service
        self.player_tokens: Dict[str, Dict[str, str]] = {}

    def connect(self):
        """Establish connection to RabbitMQ"""
        self.rabbitmq_service.connect()

    def start_consuming(self):
        """Start listening for messages from the platform"""
        self.rabbitmq_service.start_consuming(self._on_message)

    def stop_consuming(self):
        """Stop consuming messages and close connection"""
        self.rabbitmq_service.disconnect()

    def _on_message(self, channel, method, properties, body):
        """
        Handle incoming messages from the platform.

        Args:
            channel: Pika channel
            method: Delivery method
            properties: Message properties
            body: Message body (JSON)
        """
        try:
            # Parse message
            message = json.loads(body)
            message_type = message.get("type")

            logger.info(f"Received message: type={message_type}, gameId={message.get('gameId')}")

            # Route to appropriate handler
            if message_type == "GAME_SETUP":
                self._handle_game_setup(message)
            else:
                logger.warning(f"Unknown message type: {message_type}")

            # Acknowledge message
            channel.basic_ack(delivery_tag=method.delivery_tag)

        except Exception as e:
            logger.error(f"Error processing message: {e}", exc_info=True)
            # Reject message and don't requeue
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    def _handle_game_setup(self, message: Dict[str, Any]):
        """
        Handle GAME_SETUP message from platform.

        Expected payload:
        {
            "gameId": "uuid",
            "type": "GAME_SETUP",
            "timestamp": "2024-01-20T10:30:00Z",
            "payload": {
                "matchId": "uuid",
                "mode": "MULTIPLAYER",
                "players": [
                    {"playerId": "uuid", "playerName": "Alice", "side": "P1", "playerType": "HUMAN"},
                    {"playerId": "uuid", "playerName": "Bob", "side": "P2", "playerType": "HUMAN"}
                ],
                "gameConfig": {}
            }
        }
        """
        try:
            payload = message.get("payload", {})
            match_id = payload.get("matchId")
            mode = payload.get("mode")
            players = payload.get("players", [])
            game_config = payload.get("gameConfig", {})

            logger.info(f"Setting up game: matchId={match_id}, mode={mode}")

            # Create game instance using the game service
            game_instance = self._create_game_instance(match_id, mode, players, game_config)

            # Generate player URLs
            player_urls = self._generate_player_urls(match_id, players)

            # Send GAME_READY message back to platform
            self.rabbitmq_service.send_game_ready(match_id, player_urls)

        except Exception as e:
            logger.error(f"Failed to setup game: {e}", exc_info=True)
            # Send error message to platform
            self.rabbitmq_service.send_game_error(
                match_id=message.get("payload", {}).get("matchId"),
                error_type="SETUP_FAILED",
                error_message=str(e)
            )

    def _create_game_instance(
        self,
        match_id: str,
        mode: str,
        players: List[Dict],
        game_config: Dict
    ) -> Game:
        """
        Create a new Connect 4 game instance using the game service.

        Args:
            match_id: Unique match identifier
            mode: Game mode (MULTIPLAYER, AI, etc.)
            players: List of player data
            game_config: Game configuration

        Returns:
            Game instance
        """
        logger.info(f"Creating Connect 4 game instance for match {match_id}")

        # Extract player information
        player_1_data = next((p for p in players if p.get("side") == "P1"), None)
        player_2_data = next((p for p in players if p.get("side") == "P2"), None)

        if not player_1_data or not player_2_data:
            raise ValueError("Both P1 and P2 players are required")

        # Create game instance with match_id as game_id
        game = Game(game_id=match_id)

        # Set player information
        game.set_players(
            player_1_id=player_1_data.get("playerId"),
            player_2_id=player_2_data.get("playerId"),
            player_1_name=player_1_data.get("playerName", "Player 1"),
            player_2_name=player_2_data.get("playerName", "Player 2"),
            platform_game_id=match_id
        )

        # Store reference to consumer for game-end callbacks
        game._message_consumer = self

        # Add to game service
        self.game_service.games[match_id] = game

        logger.info(f"✅ Connect 4 game created: {player_1_data['playerName']} vs {player_2_data['playerName']}")

        return game

    def _generate_player_urls(self, match_id: str, players: List[Dict]) -> List[Dict[str, str]]:
        """
        Generate unique URLs for each player to access the Connect 4 game.

        Args:
            match_id: Match identifier
            players: List of player data

        Returns:
            List of dicts with playerId and playerUrl
        """
        player_urls = []

        # Base URL for the game frontend
        base_url = config.GAME_SERVER_URL

        # Initialize token storage for this match
        if match_id not in self.player_tokens:
            self.player_tokens[match_id] = {}

        for player in players:
            player_id = player.get("playerId")
            player_name = player.get("playerName", "Player")
            side = player.get("side")  # P1 or P2
            player_type = player.get("playerType")

            # Skip AI players
            if player_type == "AI" or player_id is None:
                continue

            # Generate secure token for this player
            token = str(uuid.uuid4())
            self.player_tokens[match_id][player_id] = token

            # Generate player URL matching spec format
            player_url = (
                f"{base_url}/play/{match_id}"
                f"?playerId={player_id}"
                f"&side={side}"
                f"&token={token}"
            )

            player_urls.append({
                "playerId": player_id,
                "playerUrl": player_url
            })

            logger.info(f"Generated URL for {player_name} ({side}): {player_url}")

        return player_urls

    def send_game_ended(
        self,
        match_id: str,
        outcome: str,
        winner: Dict[str, str],
        stats: Dict[str, Any],
        achievements: List[Dict[str, Any]] = None
    ):
        """
        Send GAME_ENDED message to platform and cleanup.

        Args:
            match_id: Match identifier
            outcome: Game outcome
            winner: Winner data
            stats: Game statistics
            achievements: List of unlocked achievements
        """
        self.rabbitmq_service.send_game_ended(match_id, outcome, winner, stats, achievements)

        # Clean up game instance and tokens after 60 seconds
        def cleanup():
            self.game_service.delete_game(match_id)
            if match_id in self.player_tokens:
                del self.player_tokens[match_id]
            logger.info(f"Cleaned up game instance {match_id}")

        threading.Timer(60, cleanup).start()
