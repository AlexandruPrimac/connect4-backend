"""IAIStrategy interface - AI algorithm contract.

Strategy Pattern: Defines family of algorithms, encapsulates each one,
and makes them interchangeable.

This eliminates if-else chains:

Before (violates OCP):
    if difficulty <= 2:
        return easy_ai_move()
    elif difficulty <= 4:
        return medium_ai_move()
    else:
        return hard_ai_move()

After (follows OCP):
    strategy = factory.create_strategy(difficulty)
    return strategy.select_move(board, player)
"""
from typing import Protocol
from connect4_game.board_optimised import BoardOptimised as Board
from connect4_game.board_optimised import Player


class IAIStrategy(Protocol):
    """AI strategy interface.

    Each concrete strategy implements a different AI algorithm:
    - MCTSStrategy: Monte Carlo Tree Search
    - NeuralStrategy: Neural network policy
    - HybridStrategy: Combination of MCTS + Neural
    """

    def select_move(self, board: Board, player: Player) -> int:
        """Select best move for given board state.

        Args:
            board: Current board state
            player: Player to move

        Returns:
            Column index (0-6)

        Raises:
            ValueError: If no valid moves available
        """
        ...

    def estimate_win_probability(
        self,
        board: Board,
        player: Player
    ) -> float:
        """Estimate win probability for player.

        Args:
            board: Current board state
            player: Player to evaluate

        Returns:
            Win probability (0.0 to 1.0)
        """
        ...

    def get_strategy_name(self) -> str:
        """Get name of this strategy.

        Returns:
            Human-readable strategy name
        """
        ...
