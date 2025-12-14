"""AIServiceImpl - AI move selection service implementation.

Stateless service that coordinates AI move selection using the Strategy pattern.
"""
import logging
from typing import Optional
from connect4_game.board_optimised import BoardOptimised as Board, Player
from backend.domain import GameState
from backend.services.ai_strategies import AIStrategyFactory
from backend.infrastructure.constants import AIDifficulty

logger = logging.getLogger(__name__)


class AIServiceImpl:
    """AI move selection service implementation.

    Responsibilities:
    - Select AI moves using appropriate strategy
    - Coordinate with AIStrategyFactory
    - Convert between domain models and AI input format

    Stateless - all state comes from GameState parameter.
    """

    def __init__(self, strategy_factory: Optional[AIStrategyFactory] = None):
        """Initialize AI service.

        Args:
            strategy_factory: Factory for creating AI strategies
                             (auto-created if None)
        """
        self._strategy_factory = strategy_factory or AIStrategyFactory()
        logger.info("AIServiceImpl initialized")

    def select_move(
        self,
        game_state: GameState,
        difficulty: Optional[int] = None
    ) -> int:
        """Select best move for AI player.

        Args:
            game_state: Current game state
            difficulty: Optional difficulty override (uses game's if None)

        Returns:
            Column index (0-6) for AI move

        Raises:
            ValueError: If current player is not AI
            ValueError: If no valid moves available
        """
        # Validate current player is AI
        current_player = game_state.get_current_player()
        if not current_player.is_ai():
            raise ValueError(
                f"Current player {current_player.player_id} is not AI"
            )

        # Determine difficulty level
        ai_difficulty = difficulty or game_state.ai_difficulty or AIDifficulty.DEFAULT_DIFFICULTY

        logger.info(
            f"Selecting AI move for game {game_state.game_id}, "
            f"difficulty={ai_difficulty}"
        )

        # Reconstruct board from move history
        board = self._reconstruct_board(game_state)

        # Convert current player to Player enum
        player = self._get_player_enum(game_state.current_player_side)

        # Create strategy and select move
        strategy = self._strategy_factory.create_strategy(ai_difficulty)

        logger.info(f"Using strategy: {strategy.get_strategy_name()}")

        column = strategy.select_move(board, player)

        logger.info(
            f"AI selected column {column} for player {player.value} "
            f"(difficulty={ai_difficulty})"
        )

        return column

    def estimate_win_probability(
        self,
        game_state: GameState,
        player_id: str,
        difficulty: Optional[int] = None
    ) -> float:
        """Estimate win probability for a player.

        Args:
            game_state: Current game state
            player_id: Player to evaluate
            difficulty: AI strength to use for evaluation

        Returns:
            Win probability (0.0 to 1.0)
        """
        # Determine difficulty level
        ai_difficulty = difficulty or game_state.ai_difficulty or AIDifficulty.DEFAULT_DIFFICULTY

        # Validate player is in game
        player_info = game_state.get_player_by_id(player_id)

        # Reconstruct board from move history
        board = self._reconstruct_board(game_state)

        # Convert player to Player enum
        player = self._get_player_enum(player_info.side)

        # Create strategy and estimate
        strategy = self._strategy_factory.create_strategy(ai_difficulty)

        probability = strategy.estimate_win_probability(board, player)

        logger.debug(
            f"Estimated win probability for {player_id}: {probability:.2%}"
        )

        return probability

    def _reconstruct_board(self, game_state: GameState) -> Board:
        """Reconstruct board state from move history.

        Args:
            game_state: Game state with move history

        Returns:
            BoardOptimised with all moves applied
        """
        board = Board()

        for move in game_state.move_history:
            # Determine which player made this move based on side
            player_info = game_state.get_player_by_id(move.player_id)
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
        return f"AIServiceImpl(strategy_factory={self._strategy_factory})"
