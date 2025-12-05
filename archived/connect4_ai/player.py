"""
Legacy connect4_ai.player module.

This module exposes a concrete AI player implementation for Connect
Four based on the non‑optimised Monte Carlo Tree Search (MCTS).  It
operates on the legacy Board class defined in ``archived.connect4_game``
and is retained for backwards compatibility.  The main application
uses the optimised AI found in ``connect4_ai.player_optimised``.
"""

from __future__ import annotations

import logging
from typing import Optional, Tuple

from archived.connect4_game import Board, Player  # type: ignore
from .mcts import MCTS

logger = logging.getLogger(__name__)


class AIPlayer:
    """AI player powered by Monte Carlo Tree Search.

    The ``difficulty`` parameter controls how many MCTS iterations
    (simulations) are run when choosing a move.  Higher difficulty
    values result in stronger play at the cost of computational
    overhead.  A minimum of 1 iteration is enforced.
    """

    # Map difficulty levels (1‒10) to MCTS iteration counts.  These
    # values can be tuned for desired responsiveness and strength.  The
    # mapping scales quadratically to give noticeably stronger play at
    # higher levels.
    _DIFFICULTY_TO_ITERATIONS = {i: 50 * i * i for i in range(1, 11)}

    def __init__(self, difficulty: int = 5) -> None:
        if difficulty < 1 or difficulty > 10:
            raise ValueError("difficulty must be between 1 and 10 inclusive")
        self.difficulty = difficulty
        self.mcts = MCTS(iterations=self._DIFFICULTY_TO_ITERATIONS[difficulty])
        logger.info(f"[AI] Created MCTS AI with difficulty {difficulty} (iterations={self.mcts.iterations})")

    def choose_move(self, board: Board, player: Player) -> Optional[int]:
        """Choose a move using MCTS.

        Parameters
        ----------
        board : Board
            The current board state.  It is **not** modified by this method.
        player : Player
            The player for whom to choose a move.

        Returns
        -------
        int or None
            The chosen column index, or ``None`` if no valid moves are
            available.
        """
        # No valid moves
        valid_moves = board.get_valid_columns()
        if not valid_moves:
            return None
        # If only one move available, return it directly
        if len(valid_moves) == 1:
            return valid_moves[0]
        move, win_prob = self.mcts.search(board, player)
        logger.info(f"[AI] Chose move {move} with estimated win probability {win_prob:.2f}")
        return move

    def estimate_win_probability(self, board: Board, player: Player, simulations: int = 200) -> float:
        """
        Estimate the probability of winning for ``player`` from the
        current position.

        This utilises random playouts rather than the full MCTS search
        tree and can be used to provide heuristic evaluations of a
        position (e.g. to implement dynamic difficulty adjustment).

        Parameters
        ----------
        board : Board
            The current board state.
        player : Player
            The player for whom to estimate the winning chance.
        simulations : int, optional
            Number of random playouts to perform.

        Returns
        -------
        float
            Estimated win probability in the interval [0, 1].
        """
        return self.mcts.estimate_win_probability(board, player, simulations)