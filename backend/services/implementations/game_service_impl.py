"""GameServiceImpl - game orchestration service implementation.

Stateless service that coordinates game operations using dependency injection.
"""
import logging
from typing import List, Optional
from datetime import datetime
from connect4_game.board_optimised import BoardOptimised as Board, Player
from backend.domain import GameState, PlayerInfo, Move, GameStatus
from backend.repositories.exceptions import GameNotFoundError, GameAlreadyExistsError
from backend.infrastructure.constants import BoardConfig, PlayerConfig

logger = logging.getLogger(__name__)


class GameServiceImpl:
    """Game orchestration service implementation.

    Responsibilities:
    - Coordinate game lifecycle (create, move, complete)
    - Apply business rules and validation
    - Orchestrate between domain and repositories
    - Delegate AI moves to AI service

    Stateless - all dependencies injected, all state via repository.
    """

    def __init__(self, game_repository, ai_service=None):
        """Initialize game service.

        Args:
            game_repository: IGameRepository for game persistence
            ai_service: Optional IAIService for AI moves
        """
        self._game_repository = game_repository
        self._ai_service = ai_service
        logger.info("GameServiceImpl initialized")

    def create_game(
        self,
        player_1: PlayerInfo,
        player_2: PlayerInfo,
        game_id: Optional[str] = None,
        ai_difficulty: Optional[int] = None
    ) -> GameState:
        """Create a new game.

        Args:
            player_1: First player (side 1)
            player_2: Second player (side 2)
            game_id: Optional custom game ID
            ai_difficulty: AI difficulty if playing against AI

        Returns:
            Newly created GameState

        Raises:
            GameAlreadyExistsError: If game_id already exists
            ValueError: If player configuration is invalid
        """
        logger.info(
            f"Creating new game: {player_1.player_id} vs {player_2.player_id}"
        )

        # Check if game already exists (if game_id provided)
        if game_id:
            try:
                existing = self._game_repository.get_by_id(game_id)
                raise GameAlreadyExistsError(game_id)
            except GameNotFoundError:
                pass  # Game doesn't exist, continue

        # Create new game using factory method
        game = GameState.create_new_game(
            player_1=player_1,
            player_2=player_2,
            game_id=game_id,
            ai_difficulty=ai_difficulty
        )

        # Start the game
        game.status = GameStatus.IN_PROGRESS

        # Save to repository
        saved_game = self._game_repository.save(game)

        logger.info(f"Game created with ID: {saved_game.game_id}")

        return saved_game

    def get_game(self, game_id: str) -> GameState:
        """Retrieve a game by ID.

        Args:
            game_id: Game identifier

        Returns:
            GameState with given ID

        Raises:
            GameNotFoundError: If game doesn't exist
        """
        return self._game_repository.get_by_id(game_id)

    def get_all_games(self) -> List[GameState]:
        """Retrieve all games.

        Returns:
            List of all GameState objects
        """
        return self._game_repository.get_all()

    def get_active_games(self) -> List[GameState]:
        """Retrieve all active games.

        Returns:
            List of active GameState objects
        """
        return self._game_repository.get_active_games()

    def apply_move(
        self,
        game_id: str,
        column: int,
        player_id: str
    ) -> GameState:
        """Apply a move to a game.

        Business rules:
        - Validates it's player's turn
        - Validates column is valid
        - Updates game state
        - Checks for game completion
        - Triggers AI move if next player is AI

        Args:
            game_id: Game identifier
            column: Column to drop piece (0-6)
            player_id: ID of player making move

        Returns:
            Updated GameState after move (and AI response if applicable)

        Raises:
            GameNotFoundError: If game doesn't exist
            ValueError: If move is not valid or not player's turn
        """
        # Get game from repository
        game = self._game_repository.get_by_id(game_id)

        logger.info(
            f"Applying move: game={game_id}, column={column}, "
            f"player={player_id}"
        )

        # Validate game is active
        if not game.is_active():
            raise ValueError(f"Game {game_id} is not active (status: {game.status})")

        # Validate it's player's turn
        current_player = game.get_current_player()
        if current_player.player_id != player_id:
            raise ValueError(
                f"Not {player_id}'s turn (current player: {current_player.player_id})"
            )

        # Validate and apply move
        game = self._apply_move_internal(game, column, player_id)

        # Save updated game
        game = self._game_repository.save(game)

        # Auto-trigger AI move if next player is AI and game not finished
        if not game.is_finished() and game.is_current_player_ai():
            logger.info("AI's turn detected - auto-triggering AI move")
            game = self._trigger_ai_move(game)

        return game

    def reset_game(self, game_id: str) -> GameState:
        """Reset a game to initial state.

        Args:
            game_id: Game identifier

        Returns:
            Reset GameState

        Raises:
            GameNotFoundError: If game doesn't exist
        """
        # Get game from repository
        game = self._game_repository.get_by_id(game_id)

        logger.info(f"Resetting game: {game_id}")

        # Create new game with same players
        reset_game = GameState.create_new_game(
            player_1=game.player_1,
            player_2=game.player_2,
            game_id=game.game_id,
            ai_difficulty=game.ai_difficulty
        )

        reset_game.status = GameStatus.IN_PROGRESS

        # Save reset game
        saved_game = self._game_repository.save(reset_game)

        logger.info(f"Game reset: {game_id}")

        return saved_game

    def delete_game(self, game_id: str) -> bool:
        """Delete a game.

        Args:
            game_id: Game identifier

        Returns:
            True if deleted, False if didn't exist
        """
        try:
            result = self._game_repository.delete(game_id)
            if result:
                logger.info(f"Game deleted: {game_id}")
            return result
        except GameNotFoundError:
            return False

    def complete_game(
        self,
        game_id: str,
        winner_id: Optional[str] = None
    ) -> GameState:
        """Mark game as completed.

        Triggers achievement calculation and notifications.

        Args:
            game_id: Game identifier
            winner_id: ID of winning player, None for draw

        Returns:
            Completed GameState

        Raises:
            GameNotFoundError: If game doesn't exist
        """
        # Get game from repository
        game = self._game_repository.get_by_id(game_id)

        logger.info(f"Completing game: {game_id}, winner={winner_id}")

        # Mark as completed
        game.mark_completed(winner_id)

        # Update player statistics
        if winner_id:
            winner = game.get_player_by_id(winner_id)
            winner.record_win()

            loser_id = (game.player_1.player_id
                       if winner_id == game.player_2.player_id
                       else game.player_2.player_id)
            loser = game.get_player_by_id(loser_id)
            loser.record_loss_or_draw()
        else:
            # Draw - both players record a loss/draw
            game.player_1.record_loss_or_draw()
            game.player_2.record_loss_or_draw()

        # Save completed game
        saved_game = self._game_repository.save(game)

        logger.info(f"Game completed: {game_id}")

        # TODO: Trigger achievement calculation
        # TODO: Send notifications via message consumer

        return saved_game

    # =========================================================================
    # INTERNAL HELPERS
    # =========================================================================

    def _apply_move_internal(
        self,
        game: GameState,
        column: int,
        player_id: str
    ) -> GameState:
        """Apply a move to game state with validation.

        Args:
            game: Game state to update
            column: Column to drop piece
            player_id: Player making move

        Returns:
            Updated game state

        Raises:
            ValueError: If move is invalid
        """
        # Validate column range
        if not (0 <= column < BoardConfig.COLUMNS):
            raise ValueError(
                f"Invalid column {column}, must be 0-{BoardConfig.COLUMNS - 1}"
            )

        # Reconstruct board to validate move
        board = self._reconstruct_board(game)

        # Get current player info
        player_info = game.get_player_by_id(player_id)
        player = self._get_player_enum(player_info.side)

        # Validate column not full
        if not board.is_valid_column(column):
            raise ValueError(f"Column {column} is full")

        # Apply move to board (to check if it creates a win)
        row = board.drop_piece(column, player)

        # Create Move value object
        move_number = len(game.move_history) + 1
        move = Move(
            column=column,
            player_id=player_id,
            move_number=move_number
        )

        # Add move to history
        game.move_history.append(move)

        # Check for winner
        if board.has_winner(player):
            logger.info(f"Player {player_id} wins!")
            game.mark_completed(winner_id=player_id)
            return game

        # Check for draw (board full)
        if board.is_full():
            logger.info("Game ended in draw")
            game.mark_completed(winner_id=None)
            return game

        # Switch to next player
        game.current_player_side = 2 if game.current_player_side == 1 else 1

        return game

    def _trigger_ai_move(self, game: GameState) -> GameState:
        """Trigger AI move for current player.

        Args:
            game: Game state where it's AI's turn

        Returns:
            Updated game state after AI move

        Raises:
            ValueError: If AI service not configured
        """
        if self._ai_service is None:
            raise ValueError("AI service not configured")

        # Get AI move
        ai_column = self._ai_service.select_move(game)

        logger.info(f"AI selected column {ai_column}")

        # Apply AI move
        current_player = game.get_current_player()
        game = self._apply_move_internal(game, ai_column, current_player.player_id)

        # Save after AI move
        game = self._game_repository.save(game)

        return game

    def _reconstruct_board(self, game: GameState) -> Board:
        """Reconstruct board state from move history.

        Args:
            game: Game state with move history

        Returns:
            BoardOptimised with all moves applied
        """
        board = Board()

        for move in game.move_history:
            # Determine which player made this move
            player_info = game.get_player_by_id(move.player_id)
            player = self._get_player_enum(player_info.side)

            # Apply move to board
            board.drop_piece(move.column, player)

        return board

    def _get_player_enum(self, side: int) -> Player:
        """Convert player side to Player enum.

        Args:
            side: Player side (1 or 2)

        Returns:
            Player.PLAYER_1 or Player.PLAYER_2
        """
        return Player.PLAYER_1 if side == 1 else Player.PLAYER_2

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return (
            f"GameServiceImpl("
            f"repository={type(self._game_repository).__name__}, "
            f"ai_service={type(self._ai_service).__name__ if self._ai_service else None})"
        )
