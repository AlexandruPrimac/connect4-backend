"""
Optimised MCTS for bitboard-based Connect4.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from connect4_game.board_optimised import BoardOptimised as Board
from connect4_game.board_optimised import Player


# -------------------------------------------------------------
# FAST NODE STRUCTURE
# -------------------------------------------------------------
@dataclass
class _Node:
    board: Board
    player_just_moved: Player
    parent: Optional["_Node"] = None
    move: Optional[int] = None

    children: Dict[int, "_Node"] = field(default_factory=dict)   # move -> node
    wins: float = 0.0
    visits: int = 0

    untried_moves: List[int] = field(default_factory=list)

    def __post_init__(self):
        self.untried_moves = self.board.get_valid_columns()

    def add_child(self, move: int, child_board: Board, player: Player) -> "_Node":
        child = _Node(board=child_board, player_just_moved=player, parent=self, move=move)
        self.children[move] = child
        self.untried_moves.remove(move)
        return child

    def uct_select_child(self, c: float) -> "_Node":
        """FAST UCT selection."""
        log_N = math.log(self.visits + 1)

        best_score = -1e100
        best_child = None

        for move, child in self.children.items():
            if child.visits == 0:
                return child  # unvisited? insta-pick
            win_rate = child.wins / child.visits
            exploit = win_rate
            explore = c * math.sqrt(log_N / child.visits)
            score = exploit + explore
            if score > best_score:
                best_score = score
                best_child = child

        return best_child


# -------------------------------------------------------------
# OPTIMISED MCTS
# -------------------------------------------------------------
class MCTS:
    def __init__(self, iterations: int = 1000, exploration_constant: float = math.sqrt(2)):
        self.iterations = iterations
        self.c = exploration_constant

    # NEW: use the fast bitboard clone
    @staticmethod
    def _clone_board(board: Board) -> Board:
        return board.clone()

    # ---------------------------------------------------------
    # TOP-LEVEL SEARCH
    # ---------------------------------------------------------
    def search(self, board: Board, player_to_move: Player) -> Tuple[int, float]:
        """Perform MCTS using bitboards."""

        # root: pretend last move was opponent, so next move is player_to_move
        root = _Node(
            board=self._clone_board(board),
            player_just_moved=player_to_move.opponent
        )

        for _ in range(self.iterations):
            node = root

            # -----------------------------------------
            # 1. SELECTION
            # -----------------------------------------
            while not node.untried_moves and node.children:
                node = node.uct_select_child(self.c)

            # -----------------------------------------
            # 2. EXPANSION
            # -----------------------------------------
            if node.untried_moves:
                move = random.choice(node.untried_moves)
                next_player = node.player_just_moved.opponent

                # fast clone + drop piece
                new_board = self._clone_board(node.board)
                new_board.drop_piece(move, next_player)

                node = node.add_child(move, new_board, next_player)

            # -----------------------------------------
            # 3. SIMULATION (ROLLOUT)
            # -----------------------------------------
            rollout_board = self._clone_board(node.board)
            current_player = node.player_just_moved.opponent

            # terminal check first
            winner = self._detect_winner_fast(rollout_board)

            if winner is None:
                # random playout until terminal
                while True:
                    moves = rollout_board.get_valid_columns()
                    if not moves:
                        break  # draw

                    move = random.choice(moves)
                    rollout_board.drop_piece(move, current_player)

                    if rollout_board.has_winner(current_player):
                        winner = current_player
                        break

                    current_player = current_player.opponent

                    if rollout_board.is_full():
                        break

            # -----------------------------------------
            # 4. BACKPROPAGATION
            # -----------------------------------------
            while node is not None:
                node.visits += 1

                # scoring identical to your old version
                if winner is None:
                    node.wins += 0.5
                elif node.player_just_moved == winner:
                    node.wins += 1.0

                node = node.parent

        # -----------------------------------------------------
        # Choose best move by highest visit count
        # -----------------------------------------------------
        if not root.children:
            return -1, 0.0

        best_move, best_child = max(root.children.items(), key=lambda x: x[1].visits)

        # Estimate win probability
        win_prob = (
            best_child.wins / best_child.visits
            if best_child.visits > 0 else 0.0
        )

        return best_move, win_prob

    # ---------------------------------------------------------
    # FAST TERMINAL CHECK (bitboard native)
    # ---------------------------------------------------------
    @staticmethod
    def _detect_winner_fast(board: Board) -> Optional[Player]:
        if board.has_winner(Player.PLAYER_1):
            return Player.PLAYER_1
        if board.has_winner(Player.PLAYER_2):
            return Player.PLAYER_2
        if board.is_full():
            return None
        return None
