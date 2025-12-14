"""AI Strategy Factory - Creates appropriate AI strategy based on difficulty.

Factory Pattern + Open/Closed Principle:
- Eliminates if-else chains
- Easy to add new strategies
- Configuration-driven strategy selection

Before (violates OCP):
    if difficulty <= 2:
        ai = MCTSPlayer(difficulty=1)
    elif difficulty <= 4:
        ai = MCTSPlayer(difficulty=3)
    elif difficulty >= 5:
        ai = NeuralAIPlayer(...)
    # Adding new strategy requires modifying this code!

After (follows OCP):
    factory = AIStrategyFactory()
    strategy = factory.create_strategy(difficulty)
    # Adding new strategy just requires:
    # 1. Implement IAIStrategy
    # 2. Update factory configuration
    # No modification of existing code!
"""
import logging
from typing import Dict, Tuple, Type
from .ai_strategy import IAIStrategy
from .mcts_strategy import MCTSStrategy
from .neural_strategy import NeuralStrategy
from backend.infrastructure.constants import AIDifficulty
from backend.domain import AIStrategy as AIStrategyEnum

logger = logging.getLogger(__name__)


class AIStrategyFactory:
    """Factory for creating AI strategies based on difficulty.

    Uses configuration to map difficulty ranges to strategies.
    Following Open/Closed Principle: open for extension, closed for modification.

    Configuration-driven approach allows adding new strategies without
    modifying existing code.
    """

    # Strategy configuration: (min_difficulty, max_difficulty) -> (StrategyClass, AIStrategyEnum)
    # This configuration makes it easy to:
    # 1. Adjust difficulty ranges
    # 2. Add new strategies
    # 3. Change which strategy is used for which difficulty
    _STRATEGY_CONFIG: Dict[Tuple[int, int], Tuple[Type, AIStrategyEnum]] = {
        # EASY: 1-2 -> MCTS with low iterations
        (1, 2): (MCTSStrategy, AIStrategyEnum.MCTS),

        # MEDIUM: 3-4 -> MCTS with medium iterations
        (3, 4): (MCTSStrategy, AIStrategyEnum.MCTS),

        # HARD: 5-7 -> Neural network (or MCTS fallback)
        (5, 7): (NeuralStrategy, AIStrategyEnum.NEURAL),

        # VERY_HARD: 8-10 -> Advanced neural network
        (8, 10): (NeuralStrategy, AIStrategyEnum.NEURAL),
    }

    def __init__(self):
        """Initialize strategy factory."""
        logger.info("AIStrategyFactory initialized")

    def create_strategy(self, difficulty: int) -> IAIStrategy:
        """Create appropriate AI strategy for given difficulty.

        Args:
            difficulty: AI difficulty level (1-10)

        Returns:
            AI strategy instance

        Raises:
            ValueError: If difficulty out of valid range

        Example:
            >>> factory = AIStrategyFactory()
            >>> strategy = factory.create_strategy(5)  # Returns NeuralStrategy
            >>> move = strategy.select_move(board, player)
        """
        # Validate difficulty
        if not (AIDifficulty.MIN_DIFFICULTY <= difficulty <= AIDifficulty.MAX_DIFFICULTY):
            raise ValueError(
                f"Difficulty must be between {AIDifficulty.MIN_DIFFICULTY} "
                f"and {AIDifficulty.MAX_DIFFICULTY}, got {difficulty}"
            )

        # Find matching strategy configuration
        strategy_class = None
        for (min_diff, max_diff), (cls, _) in self._STRATEGY_CONFIG.items():
            if min_diff <= difficulty <= max_diff:
                strategy_class = cls
                break

        if strategy_class is None:
            # Fallback to MCTS if no configuration matches
            logger.warning(
                f"No strategy configured for difficulty {difficulty}, "
                f"falling back to MCTS"
            )
            strategy_class = MCTSStrategy

        # Create and return strategy instance
        strategy = strategy_class(difficulty=difficulty)

        logger.info(
            f"Created strategy: {strategy.get_strategy_name()} "
            f"for difficulty {difficulty}"
        )

        return strategy

    def get_strategy_type(self, difficulty: int) -> AIStrategyEnum:
        """Get the strategy type enum for a given difficulty.

        Useful for logging, analytics, or UI display.

        Args:
            difficulty: AI difficulty level (1-10)

        Returns:
            AIStrategyEnum (MCTS, NEURAL, HYBRID)

        Example:
            >>> factory = AIStrategyFactory()
            >>> strategy_type = factory.get_strategy_type(5)
            >>> print(strategy_type)  # AIStrategyEnum.NEURAL
        """
        # Find matching configuration
        for (min_diff, max_diff), (_, strategy_enum) in self._STRATEGY_CONFIG.items():
            if min_diff <= difficulty <= max_diff:
                return strategy_enum

        # Default to MCTS
        return AIStrategyEnum.MCTS

    def get_supported_difficulties(self) -> list[Tuple[int, int, str]]:
        """Get list of supported difficulty ranges and their strategies.

        Returns:
            List of (min_diff, max_diff, strategy_name) tuples

        Useful for documentation or UI tooltips.

        Example:
            >>> factory = AIStrategyFactory()
            >>> for min_d, max_d, name in factory.get_supported_difficulties():
            ...     print(f"{min_d}-{max_d}: {name}")
            1-2: MCTS
            3-4: MCTS
            5-7: NEURAL
            8-10: NEURAL
        """
        result = []
        for (min_diff, max_diff), (_, strategy_enum) in self._STRATEGY_CONFIG.items():
            result.append((min_diff, max_diff, strategy_enum.value))

        return sorted(result, key=lambda x: x[0])

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        num_configs = len(self._STRATEGY_CONFIG)
        return f"AIStrategyFactory(configurations={num_configs})"
