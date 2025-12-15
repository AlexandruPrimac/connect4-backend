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
from connect4_game import Game
from backend.services import GameService, RabbitMQService
from backend.infrastructure.achievement_definitions import Difficulty
from backend.models import Player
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

            # Log the full incoming message
            logger.info("=" * 80)
            logger.info("📥 RECEIVED RABBITMQ MESSAGE")
            logger.info(f"Type: {message_type}")
            logger.info(f"Full message: {json.dumps(message, indent=2)}")
            logger.info("=" * 80)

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
                    {
                        "playerId": "uuid",
                        "playerName": "Alice",
                        "side": "1",
                        "playerType": "HUMAN",
                        "discriminator": "1234",
                        "pfpUrl": "https://...",
                        "wins": 5,
                        "gamesPlayed": 10
                    },
                    {
                        "playerId": "uuid",
                        "playerName": "Bob",
                        "side": "2",
                        "playerType": "HUMAN",
                        "discriminator": "5678",
                        "pfpUrl": "https://...",
                        "wins": 3,
                        "gamesPlayed": 8
                    }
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
            logger.info(f"Full payload received: {json.dumps(payload, indent=2)}")
            logger.info(f"Number of players: {len(players)}")
            for idx, player in enumerate(players):
                logger.info(f"  Player {idx}: side={player.get('side')}, name={player.get('playerName')}, type={player.get('playerType')}")

            # Create game instance using the game service
            game_instance = self._create_game_instance(match_id, mode, players, game_config)

            # Generate player URLs
            player_urls = self._generate_player_urls(match_id, players)

            # Send GAME_READY message back to platform (operational)
            self.rabbitmq_service.send_game_ready(match_id, player_urls)

            # Send GAME_STARTED telemetry (analytics)
            ai_difficulty = game_config.get("aiDifficulty") if mode == "AI" else None
            self.rabbitmq_service.send_game_started_telemetry(
                match_id=match_id,
                player_1=players[0] if len(players) > 0 else {},
                player_2=players[1] if len(players) > 1 else game_instance.player_2_metadata.__dict__ if hasattr(game_instance, 'player_2_metadata') else {},
                game_mode=mode,
                ai_difficulty=ai_difficulty
            )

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
        logger.info(f"Creating Connect 4 game instance for match {match_id}, mode={mode}")

        # Extract player information (sides can be integers 1, 2 or strings "1", "2")
        logger.info(f"Looking for players with side=1 and side=2")
        logger.info(f"Available players sides: {[p.get('side') for p in players]}")

        # Check for both integer and string side values
        player_1_data = next((p for p in players if p.get("side") in [1, "1"]), None)
        player_2_data = next((p for p in players if p.get("side") in [2, "2"]), None)

        # Handle AI mode - create AI player if missing
        if mode == "AI" and not player_2_data:
            logger.info("AI mode detected - creating AI player")
            ai_difficulty_name = game_config.get("aiDifficulty", "MEDIUM")
            ai_difficulty = Difficulty.from_name(ai_difficulty_name)

            player_2_data = {
                "playerId": f"AI-{match_id}",
                "playerName": f"AI ({ai_difficulty_name})",
                "side": "2",
                "playerType": "AI",
                "wins": 0,
                "gamesPlayed": 0
            }
            logger.info(f"  Created AI Player: {player_2_data['playerName']} with difficulty={ai_difficulty}")

        logger.info(f"Player 1 data found: {player_1_data is not None}")
        logger.info(f"Player 2 data found: {player_2_data is not None}")

        if player_1_data:
            logger.info(f"  Player 1: {player_1_data.get('playerName')} (side={player_1_data.get('side')})")
        else:
            logger.error(f"  Player 1 NOT FOUND (looking for side=1 or '1')")

        if player_2_data:
            logger.info(f"  Player 2: {player_2_data.get('playerName')} (side={player_2_data.get('side')})")
        else:
            logger.error(f"  Player 2 NOT FOUND (looking for side=2 or '2')")

        if not player_1_data or not player_2_data:
            raise ValueError("Both player 1 and player 2 are required")

        # Parse player data into Player objects
        player_1 = Player.from_message(player_1_data)
        player_2 = Player.from_message(player_2_data)

        # Create game instance with match_id as game_id
        game = Game(game_id=match_id)

        # Set player information
        game.set_players(
            player_1.player_id,
            player_2.player_id,
            player_1.player_name,
            player_2.player_name,
            match_id,
        )

        # Store player metadata
        game.player_1_metadata = player_1
        game.player_2_metadata = player_2

        # Store AI difficulty if in AI mode
        if mode == "AI":
            ai_difficulty_name = game_config.get("aiDifficulty", "MEDIUM")
            game.ai_difficulty = Difficulty.from_name(ai_difficulty_name)
            logger.info(f"  AI difficulty set to: {game.ai_difficulty}")

        # Store reference to consumer for game-end callbacks
        game._message_consumer = self

        # Add to game service
        self.game_service.games[match_id] = game

        logger.info(
            f"Connect 4 game created: {player_1.get_display_name()} "
            f"({player_1.wins}W/{player_1.games_played}GP) vs "
            f"{player_2.get_display_name()} ({player_2.wins}W/{player_2.games_played}GP)"
        )

        # Auto-play first move if Player 1 is AI
        if game.is_current_player_ai():
            logger.info("Player 1 is AI - making first move")
            from connect4_ai import AIPlayer
            ai_player = AIPlayer(difficulty=game.ai_difficulty or 5)
            column = ai_player.choose_move(game.board, game.current_player)
            logger.info(f"AI Player 1 chose column {column}")
            game.apply_move(column)

        return game

    def _generate_player_urls(self, match_id: str, players: List[Dict]) -> List[Dict[str, str]]:
        """
        Generate unique URLs for each player to access the Connect 4 game.

        Args:
            match_id: Match identifier
            players: List of player data

        Returns:
            List of dicts with:
            - playerId: Player's unique ID
            - playerUrl: URL for the player to access the game
            - playerName: Player's display name
            - discriminator: Player's discriminator (optional)
            - pfpUrl: Player's profile picture URL (optional)
        """
        player_urls = []

        # Base URL for the game frontend
        base_url = config.GAME_SERVER_URL

        # Initialize token storage for this match
        if match_id not in self.player_tokens:
            self.player_tokens[match_id] = {}

        for player_data in players:
            # Convert player dict to Player object
            player = Player.from_message(player_data)

            # Skip AI players
            if player.is_ai() or not player.player_id:
                continue

            # Generate secure token for this player
            token = str(uuid.uuid4())
            self.player_tokens[match_id][player.player_id] = token

            # Generate clean player URL (frontend will fetch player data from backend)
            player_url = f"{base_url}/game/{match_id}/{player.side}"

            player_data = {
                "playerId": player.player_id,
                "playerUrl": player_url,
                "playerName": player.player_name,
            }

            # Add optional fields if they exist
            if player.discriminator:
                player_data["discriminator"] = player.discriminator
            if player.pfp_url:
                player_data["pfpUrl"] = player.pfp_url

            player_urls.append(player_data)

            logger.info(f"Generated URL for {player.get_display_name()} (Player {player.side}): {player_url}")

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
        # Send operational GAME_ENDED to platform.inbound (CRITICAL)
        logger.info(f"🎯 Attempting to send GAME_ENDED for match {match_id}")
        logger.info(f"   Outcome: {outcome}, Winner: {winner}")
        logger.info(f"   Stats: {stats}")
        logger.info(f"   Achievements: {achievements}")

        try:
            self.rabbitmq_service.send_game_ended(match_id, outcome, winner, stats, achievements)
            logger.info(f"✅ Successfully sent GAME_ENDED for match {match_id}")
        except Exception as e:
            logger.error(f"❌ CRITICAL: Failed to send operational GAME_ENDED: {e}", exc_info=True)
            # Re-raise to ensure caller knows this failed
            raise

        # Send analytical GAME_COMPLETED telemetry to platform.telemetry (NON-CRITICAL)
        try:
            game = self.game_service.games.get(match_id)
            if game:
                # Calculate duration
                duration_seconds = 0
                if hasattr(game, 'start_time') and hasattr(game, 'end_time') and game.end_time:
                    duration_seconds = (game.end_time - game.start_time).total_seconds()
                elif hasattr(game, 'start_time') and game.start_time:
                    from datetime import datetime
                    duration_seconds = (datetime.utcnow() - game.start_time).total_seconds()

                total_moves = game.move_count if hasattr(game, 'move_count') else 0

                self.rabbitmq_service.send_game_ended_telemetry(
                    match_id=match_id,
                    winner=winner,
                    outcome=outcome,
                    duration_seconds=duration_seconds,
                    total_moves=total_moves,
                    stats=stats
                )
        except Exception as e:
            logger.warning(f"Non-critical: Failed to send GAME_COMPLETED telemetry: {e}")

        # Clean up game instance and tokens after 60 seconds
        def cleanup():
            self.game_service.delete_game(match_id)
            if match_id in self.player_tokens:
                del self.player_tokens[match_id]
            logger.info(f"Cleaned up game instance {match_id}")

        threading.Timer(60, cleanup).start()
