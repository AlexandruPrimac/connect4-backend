"""
connect4_ai.player (Optimised)
==============================

AI player using the optimised bitboard MCTS.
"""

from __future__ import annotations

import logging
from typing import Optional, Tuple

# Use optimised board + player
from connect4_game.board_optimised import BoardOptimised as Board
from connect4_game.board_optimised import Player

# Use the fast MCTS version
from .mcts_optimised import MCTS

logger = logging.getLogger(__name__)


class AIPlayer:
    """AI player powered by the **optimised** Monte Carlo Tree Search.

    Difficulty 1–10 controls MCTS iteration count.
    """

    # Same scaling as before (quadratic)
    _DIFFICULTY_TO_ITERATIONS = {i: 50 * i * i for i in range(1, 11)}

    def __init__(self, difficulty: int = 5) -> None:
        if difficulty < 1 or difficulty > 10:
            raise ValueError("difficulty must be between 1 and 10 inclusive")

        self.difficulty = difficulty
        iterations = self._DIFFICULTY_TO_ITERATIONS[difficulty]

        # Use FAST MCTS
        self.mcts = MCTS(iterations=iterations)

        logger.info(f"[AI] Created Optimised AI (difficulty={difficulty}, iterations={iterations})")

    def choose_move(self, board: Board, player: Player) -> Optional[int]:
        """Choose the best move via optimised MCTS."""

        # No valid moves
        moves = board.get_valid_columns()
        if not moves:
            return None

        # Only one move — trivial case
        if len(moves) == 1:
            return moves[0]

        move, win_prob = self.mcts.search(board, player)
        logger.debug(f"[AI] Move={move}, estimated win_prob={win_prob:.2f}")
        return move

    def estimate_win_probability(self, board: Board, player: Player, simulations: int = 200) -> float:
        """Estimate win chance using random playouts."""
        return self.mcts.estimate_win_probability(board, player, simulations)
