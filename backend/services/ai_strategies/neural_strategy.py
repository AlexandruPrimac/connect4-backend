"""Neural Strategy - Neural network-based AI implementation.

Wraps the existing neural network AI player from connect4_ai module.
"""
import logging
from typing import Optional
from connect4_game.board_optimised import BoardOptimised as Board
from connect4_game.board_optimised import Player
from connect4_ai import NeuralAIPlayer
from backend.infrastructure.constants import AIDifficulty, NeuralAIConfig

logger = logging.getLogger(__name__)


class NeuralStrategy:
    """Neural network AI strategy.

    Uses trained neural network models for move selection.
    Falls back to MCTS if neural models unavailable.

    Suitable for high difficulty levels (HARD, VERY_HARD).

    Attributes:
        difficulty: Difficulty level (1-10)
        temperature: Sampling temperature for move selection
        use_mcts_fallback: Whether to fall back to MCTS if neural fails
    """

    def __init__(
        self,
        difficulty: int = AIDifficulty.HARD,
        temperature: Optional[float] = None,
        use_mcts_fallback: bool = True
    ):
        """Initialize Neural strategy.

        Args:
            difficulty: AI difficulty level (1-10)
            temperature: Move sampling temperature (lower = more deterministic)
            use_mcts_fallback: Fall back to MCTS if neural unavailable

        Raises:
            ValueError: If difficulty out of range
        """
        if not (AIDifficulty.MIN_DIFFICULTY <= difficulty <= AIDifficulty.MAX_DIFFICULTY):
            raise ValueError(
                f"Difficulty must be between {AIDifficulty.MIN_DIFFICULTY} "
                f"and {AIDifficulty.MAX_DIFFICULTY}, got {difficulty}"
            )

        self.difficulty = difficulty
        self.use_mcts_fallback = use_mcts_fallback

        # Select temperature based on difficulty if not provided
        if temperature is None:
            if difficulty >= AIDifficulty.VERY_HARD:
                temperature = NeuralAIConfig.TEMPERATURE_VERY_HARD
            else:
                temperature = NeuralAIConfig.TEMPERATURE_HARD

        self.temperature = temperature

        # Determine which model to use
        if difficulty >= AIDifficulty.VERY_HARD:
            policy_model = NeuralAIConfig.POLICY_MODEL_PRIMARY
        else:
            policy_model = NeuralAIConfig.POLICY_MODEL_FALLBACKS[0]

        # Create neural AI player
        try:
            self._neural_player = NeuralAIPlayer(
                policy_model_name=policy_model,
                fallback_models=NeuralAIConfig.POLICY_MODEL_FALLBACKS,
                temperature=temperature,
                use_mcts_fallback=use_mcts_fallback,
                mcts_difficulty=difficulty
            )

            logger.info(
                f"NeuralStrategy initialized: difficulty={difficulty}, "
                f"model={policy_model}, temperature={temperature}"
            )

        except Exception as e:
            logger.error(f"Failed to initialize NeuralStrategy: {e}")
            raise

    def select_move(self, board: Board, player: Player) -> int:
        """Select best move using neural network.

        Args:
            board: Current board state
            player: Player to move

        Returns:
            Column index (0-6)

        Raises:
            ValueError: If no valid moves available
        """
        move = self._neural_player.choose_move(board, player)

        if move is None:
            raise ValueError("No valid moves available")

        logger.debug(
            f"Neural AI selected column {move} for player {player.value} "
            f"(difficulty={self.difficulty}, temperature={self.temperature})"
        )

        return move

    def estimate_win_probability(
        self,
        board: Board,
        player: Player
    ) -> float:
        """Estimate win probability using neural value network.

        Args:
            board: Current board state
            player: Player to evaluate

        Returns:
            Win probability (0.0 to 1.0)
        """
        return self._neural_player.estimate_win_probability(board, player)

    def get_strategy_name(self) -> str:
        """Get strategy name.

        Returns:
            Human-readable strategy name
        """
        return f"Neural Network (Difficulty {self.difficulty})"

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        return (
            f"NeuralStrategy(difficulty={self.difficulty}, "
            f"temperature={self.temperature}, "
            f"mcts_fallback={self.use_mcts_fallback})"
        )
