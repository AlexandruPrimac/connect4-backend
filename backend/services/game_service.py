"""
Game Service - handles game instance management and business logic.
"""
import logging
from typing import Dict, Optional
# Import the optimised Game from connect4_game.  The legacy engine has
# been archived and should no longer be used.
from connect4_game import Game
from connect4_ai import AIPlayer, NeuralAIPlayer
from connect4_ai.ai_config import get_ai_config
from backend.models import CreateGameRequest, MoveRequest
from backend.repositories.implementations.in_memory_achievement_repository import InMemoryAchievementRepository
from backend.services.implementations.achievement_service_impl import AchievementServiceImpl
from backend.infrastructure.achievement_definitions import Difficulty

logger = logging.getLogger(__name__)


class GameService:
    """
    Service for managing game instances and game logic.
    Stores game instances in memory (could be Redis in production).
    """

    def __init__(self):
        self.games: Dict[str, Game] = {}
        # Use new clean architecture achievement service
        achievement_repo = InMemoryAchievementRepository()
        self.achievement_service = AchievementServiceImpl(achievement_repo)

    def set_games_dict(self, games: Dict[str, Game]):
        """
        Set an external games dictionary for shared access.
        Useful for platform integration where games dict is shared.
        """
        self.games = games
        logger.info("Using shared games dictionary")

    def create_game(self, request: CreateGameRequest) -> Game:
        """
        Create a new game instance.

        If session_id is provided, uses that ID (platform-controlled).
        Otherwise generates a new UUID.

        If game already exists and a player joins, updates their info.

        Args:
            request: CreateGameRequest with player information

        Returns:
            Game instance
        """
        logger.info(f"Creating new game: {request.player_1_id} vs {request.player_2_id}")
        if request.platform_game_id:
            logger.info(f"  Platform Game ID: {request.platform_game_id}")
        if request.session_id:
            logger.info(f"  Using platform-provided Session ID: {request.session_id}")

        # Check if game already exists (idempotent creation with player update)
        if request.session_id and request.session_id in self.games:
            logger.info(f"  Game already exists with this session ID")
            game = self.games[request.session_id]

            # Update player info if they're joining with real info
            updated = self._update_player_info(game, request)

            if updated:
                logger.info(f"  ✅ Player info updated")
            else:
                logger.info(f"  No changes needed, returning existing game")

            return game

        # Create new game
        if request.session_id:
            game = Game(game_id=request.session_id)
        else:
            game = Game()

        game.set_players(
            request.player_1_id,
            request.player_2_id,
            request.player_1_name,
            request.player_2_name,
            request.platform_game_id
        )

        # Store game
        self.games[game.game_id] = game

        logger.info(f"✅ Game created with Session ID: {game.game_id}")

        return game

    def _update_player_info(self, game: Game, request: CreateGameRequest) -> bool:
        """
        Update player info in existing game if new player joins.

        Returns:
            True if any player info was updated, False otherwise
        """
        updated = False

        if request.player_1_id and not request.player_1_id.startswith('waiting-for-'):
            if game.player_1_id != request.player_1_id:
                logger.info(f"  Updating Player 1: {request.player_1_id} ({request.player_1_name})")
                game.player_1_id = request.player_1_id
                game.player_1_name = request.player_1_name or "Player 1"
                updated = True

        if request.player_2_id and not request.player_2_id.startswith('waiting-for-'):
            if game.player_2_id != request.player_2_id:
                logger.info(f"  Updating Player 2: {request.player_2_id} ({request.player_2_name})")
                game.player_2_id = request.player_2_id
                game.player_2_name = request.player_2_name or "Player 2"
                updated = True

        return updated

    def get_game(self, game_id: str) -> Optional[Game]:
        """
        Get a game by ID.

        Args:
            game_id: Game identifier

        Returns:
            Game instance or None if not found
        """
        return self.games.get(game_id)

    def list_games(self) -> Dict[str, Game]:
        """
        Get all active games.

        Returns:
            Dictionary of game_id -> Game
        """
        return self.games

    def apply_move(self, game_id: str, move: MoveRequest) -> Game:
        """
        Apply a move to a game.
        If next player is AI, automatically triggers AI move.

        Args:
            game_id: Game identifier
            move: MoveRequest with column and optional platform context

        Returns:
            Updated Game instance

        Raises:
            ValueError: If game not found or move is invalid
        """
        game = self.get_game(game_id)
        if not game:
            raise ValueError(f"Game {game_id} not found")

        if move.platform_player_id:
            logger.info(f"Move from platform player: {move.platform_player_id}")

        game.apply_move(move.column)

        # Auto-trigger AI move if it's AI's turn
        if not game.is_finished() and game.is_current_player_ai():
            logger.info(f"AI's turn detected - auto-triggering AI move")
            ai_column = self._get_ai_move(game)
            logger.info(f"AI chose column {ai_column}")
            game.apply_move(ai_column)

        # Check if game ended and notify consumer if present
        if game.is_finished() and hasattr(game, '_message_consumer'):
            self._handle_game_completion(game)

        return game

    def _get_ai_move(self, game: Game) -> int:
        """
        Get AI move for the current player.
        Uses configuration to choose between MCTS and Neural AI.

        Args:
            game: Game instance

        Returns:
            Column number chosen by AI
        """
        # Get difficulty level
        difficulty = game.ai_difficulty if game.ai_difficulty else 5

        # Map difficulty number to name
        difficulty_name = Difficulty.get_difficulty_name(difficulty)

        # Get AI configuration for this difficulty
        ai_config = get_ai_config(difficulty_name)

        # Choose AI type based on configuration
        if ai_config.ai_type == "NEURAL":
            logger.info(f"Using Neural AI (model: {ai_config.policy_model_name})")
            try:
                ai_player = NeuralAIPlayer(
                    policy_model_name=ai_config.policy_model_name,
                    value_model_name=ai_config.value_model_name,
                    fallback_models=ai_config.policy_fallback_models,
                    temperature=ai_config.temperature,
                    use_mcts_fallback=ai_config.use_mcts_fallback,
                    mcts_difficulty=ai_config.mcts_difficulty
                )
            except Exception as e:
                logger.error(f"Failed to create Neural AI: {e}", exc_info=True)
                logger.warning("Falling back to MCTS")
                ai_player = AIPlayer(difficulty=difficulty)
        else:
            # Default to MCTS
            logger.info(f"Using MCTS AI (difficulty: {difficulty})")
            ai_player = AIPlayer(difficulty=ai_config.mcts_difficulty)

        column = ai_player.choose_move(game.board, game.current_player)
        return column

    def _handle_game_completion(self, game: Game):
        """
        Handle game completion: calculate achievements and notify consumer.

        Args:
            game: The completed game instance
        """
        try:
            # Update player stats BEFORE calculating achievements
            # This ensures achievements see the stats INCLUDING this game
            if game.player_1_metadata:
                game.player_1_metadata.games_played += 1
                if game.winner:
                    from connect4_game import Player
                    if game.winner == Player.PLAYER_1:
                        game.player_1_metadata.wins += 1

            if game.player_2_metadata:
                game.player_2_metadata.games_played += 1
                if game.winner:
                    from connect4_game import Player
                    if game.winner == Player.PLAYER_2:
                        game.player_2_metadata.wins += 1

            # Calculate achievements (now with updated stats)
            unlocks = self.achievement_service.calculate_unlocks(game)

            # Convert unlocks to dict format for messaging
            achievements = [unlock.to_dict() for unlock in unlocks]

            logger.info(f"Game {game.game_id} completed. Calculated {len(achievements)} achievements")

            # Prepare game outcome data
            if game.winner:
                from connect4_game import Player
                winner_id = game.player_1_id if game.winner == Player.PLAYER_1 else game.player_2_id
                winner_name = game.player_1_name if game.winner == Player.PLAYER_1 else game.player_2_name
                outcome = "WIN"
                winner_info = {"playerId": winner_id, "playerName": winner_name}
            else:
                outcome = "DRAW"
                winner_info = None

            # Prepare game stats
            stats = {
                "total_moves": game.move_count,
                "player_1_moves": game.player_1_moves,
                "player_2_moves": game.player_2_moves,
                "game_duration_seconds": game.get_game_duration_seconds(),
                "final_board": game.board.as_matrix()
            }

            # Notify the consumer to send GAME_ENDED message
            logger.info(f"📤 Game completion detected for {game.game_id}")
            logger.info(f"   Has _message_consumer: {hasattr(game, '_message_consumer')}")
            logger.info(f"   _message_consumer is not None: {hasattr(game, '_message_consumer') and game._message_consumer is not None}")

            if hasattr(game, '_message_consumer') and game._message_consumer:
                logger.info(f"✅ Calling send_game_ended on message consumer")
                game._message_consumer.send_game_ended(
                    match_id=game.platform_game_id or game.game_id,
                    outcome=outcome,
                    winner=winner_info,
                    stats=stats,
                    achievements=achievements
                )
                logger.info(f"✅ Successfully called send_game_ended for game {game.game_id}")
            else:
                logger.error(f"❌ No message consumer attached to game {game.game_id}! GAME_ENDED will NOT be sent!")
        except Exception as e:
            logger.error(f"Error handling game completion: {e}", exc_info=True)

    def reset_game(self, game_id: str) -> Game:
        """
        Reset a game to its initial state.

        Args:
            game_id: Game identifier

        Returns:
            Reset Game instance

        Raises:
            ValueError: If game not found
        """
        game = self.get_game(game_id)
        if not game:
            raise ValueError(f"Game {game_id} not found")

        game.reset()
        return game

    def delete_game(self, game_id: str) -> bool:
        """
        Delete a game instance.

        Args:
            game_id: Game identifier

        Returns:
            True if game was deleted, False if not found
        """
        if game_id in self.games:
            del self.games[game_id]
            logger.info(f"Deleted game: {game_id}")
            return True
        return False

    def get_game_count(self) -> int:
        """Get the number of active games"""
        return len(self.games)
