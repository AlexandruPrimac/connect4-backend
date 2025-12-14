"""MCTS Strategy - Monte Carlo Tree Search implementation.

Wraps the existing MCTS-based AI player from connect4_ai module.
"""
import logging
from connect4_game.board_optimised import BoardOptimised as Board
from connect4_game.board_optimised import Player
from connect4_ai.player_optimised import AIPlayer as MCTSPlayer
from backend.infrastructure.constants import AIDifficulty

logger = logging.getLogger(__name__)


class MCTSStrategy:
    """Monte Carlo Tree Search AI strategy.

    Uses tree search with random playouts to evaluate moves.
    Suitable for low to medium difficulty levels.

    Attributes:
        difficulty: Difficulty level (1-10)
        iterations: Number of MCTS iterations per move
    """

    def __init__(self, difficulty: int = AIDifficulty.DEFAULT_DIFFICULTY):
        """Initialize MCTS strategy.

        Args:
            difficulty: AI difficulty level (1-10)

        Raises:
            ValueError: If difficulty out of range
        """
        if not (AIDifficulty.MIN_DIFFICULTY <= difficulty <= AIDifficulty.MAX_DIFFICULTY):
            raise ValueError(
                f"Difficulty must be between {AIDifficulty.MIN_DIFFICULTY} "
                f"and {AIDifficulty.MAX_DIFFICULTY}, got {difficulty}"
            )

        self.difficulty = difficulty
        self.iterations = AIDifficulty.calculate_mcts_iterations(difficulty)

        # Create MCTS player with calculated iterations
        self._mcts_player = MCTSPlayer(difficulty=difficulty)

        logger.info(
            f"MCTSStrategy initialized: difficulty={difficulty}, "
            f"iterations={self.iterations}"
        )

    def select_move(self, board: Board, player: Player) -> int:
        """Select best move using MCTS.

        Args:
            board: Current board state
            player: Player to move

        Returns:
            Column index (0-6)

        Raises:
            ValueError: If no valid moves available
        """
        move = self._mcts_player.choose_move(board, player)

        if move is None:
            raise ValueError("No valid moves available")

        logger.debug(
            f"MCTS selected column {move} for player {player.value} "
            f"(difficulty={self.difficulty})"
        )

        return move

    def estimate_win_probability(
        self,
        board: Board,
        player: Player
    ) -> float:
        """Estimate win probability using MCTS evaluation.

        Args:
            board: Current board state
            player: Player to evaluate

        Returns:
            Win probability (0.0 to 1.0)
        """
        return self._mcts_player.estimate_win_probability(board, player)

    def get_strategy_name(self) -> str:
        """Get strategy name.

        Returns:
            Human-readable strategy name
        """
        return f"MCTS (Difficulty {self.difficulty})"

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return (
            f"MCTSStrategy(difficulty={self.difficulty}, "
            f"iterations={self.iterations})"
        )
