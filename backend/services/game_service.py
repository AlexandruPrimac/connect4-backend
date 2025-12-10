"""
Game Service - handles game instance management and business logic.
"""
import logging
from typing import Dict, Optional
# Import the optimised Game from connect4_game.  The legacy engine has
# been archived and should no longer be used.
from connect4_game import Game
from backend.models import CreateGameRequest, MoveRequest
from backend.services.achievement_service import AchievementService

logger = logging.getLogger(__name__)


class GameService:
    """
    Service for managing game instances and game logic.
    Stores game instances in memory (could be Redis in production).
    """

    def __init__(self):
        self.games: Dict[str, Game] = {}
        self.achievement_service = AchievementService()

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

        # Check if game ended and notify consumer if present
        if game.is_finished() and hasattr(game, '_message_consumer'):
            self._handle_game_completion(game)

        return game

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
            achievements = self.achievement_service.calculate_achievements(game)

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
            if hasattr(game, '_message_consumer') and game._message_consumer:
                game._message_consumer.send_game_ended(
                    match_id=game.platform_game_id or game.game_id,
                    outcome=outcome,
                    winner=winner_info,
                    stats=stats,
                    achievements=achievements
                )
                logger.info(f"Sent GAME_ENDED message for game {game.game_id}")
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
