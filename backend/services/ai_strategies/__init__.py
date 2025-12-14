"""AI Strategy Pattern - Open/Closed Principle implementation.

Strategy Pattern Benefits:
- Eliminates if-else chains
- Easy to add new AI strategies
- Open for extension, closed for modification
- Clear separation of algorithms

Usage:
    factory = AIStrategyFactory()
    strategy = factory.create_strategy(difficulty=5)
    move = strategy.select_move(board, player)
"""

from .ai_strategy import IAIStrategy
from .mcts_strategy import MCTSStrategy
from .neural_strategy import NeuralStrategy
from .ai_strategy_factory import AIStrategyFactory

__all__ = [
    "IAIStrategy",
    "MCTSStrategy",
    "NeuralStrategy",
    "AIStrategyFactory",
]
