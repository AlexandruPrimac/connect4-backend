"""
connect4_ai.mcts
================

This module provides a generic Monte Carlo Tree Search (MCTS) engine
tailored for the Connect Four game defined in ``connect4_game``.
MCTS is a powerful heuristic search algorithm commonly used for
decision making in games.  It builds a search tree by iteratively
selecting promising nodes, expanding the tree with new moves,
simulating random playouts and backpropagating the results to update
the statistics of nodes.  The implementation here follows the
classical UCT (Upper Confidence bound applied to Trees) variant.

Usage
-----
To choose a move for a given board position and player:

    from connect4_game import Board, Player
    from connect4_ai.mcts import MCTS

    board = Board()
    mcts = MCTS(iterations=1000)
    best_move, win_prob = mcts.search(board, Player.PLAYER_1)
    print(f"Best move: {best_move}, estimated win probability: {win_prob:.2f}")

The ``win_prob`` returned is an estimate of the chance that the
supplied player eventually wins assuming random play from the current
position.  It is computed as the ratio of wins to visits at the root
node and should not be taken as an exact probability, especially for
small iteration counts.

Notes
-----
* The algorithm does not account for symmetry or transposition of
  states; each node is treated as unique based on the sequence of
  moves leading to it.  While transposition tables can improve
  performance, they are omitted here for clarity.
* Draw outcomes are handled by awarding half a point to both players
  during backpropagation.
* The exploration constant ``c`` can be tuned to balance exploration
  and exploitation.  A common default is ``math.sqrt(2)``.
"""

from __future__ import annotations

import copy
import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from connect4_game import Board, Player


@dataclass
class _Node:
    """Internal node representation for the MCTS search tree.

    Each node represents a game state after a move by
    ``player_just_moved``.  Children correspond to states after a move
    by the opponent of ``player_just_moved``.  The root node uses
    ``player_just_moved=None``.
    """

    board: Board
    player_just_moved: Optional[Player]
    parent: Optional["_Node"] = None
    move: Optional[int] = None  # column index used to reach this node
    children: Dict[int, "_Node"] = field(default_factory=dict)
    wins: float = 0.0
    visits: int = 0
    untried_moves: List[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        # At creation a node has not been expanded; initialise
        # untried_moves to all valid moves for the player to move next.
        self.untried_moves = self.board.get_valid_columns()

    def uct_select_child(self, c: float = math.sqrt(2)) -> "_Node":
        """
        Select a child node using the UCT (Upper Confidence bound
        applied to Trees) formula.

        Parameters
        ----------
        c : float, optional
            Exploration constant; higher values bias towards exploring
            lesser visited nodes.

        Returns
        -------
        _Node
            The child with the maximum UCT value.
        """
        # Use a small epsilon to avoid division by zero when a child
        # hasn't been visited; those children should be selected first.
        best_value = -float("inf")
        best_nodes: List["_Node"] = []
        for move, child in self.children.items():
            if child.visits == 0:
                uct = float("inf")
            else:
                win_rate = child.wins / child.visits
                uct = win_rate + c * math.sqrt(math.log(self.visits) / child.visits)
            if uct > best_value:
                best_value = uct
                best_nodes = [child]
            elif uct == best_value:
                best_nodes.append(child)
        # Tie-break randomly among equally good children
        return random.choice(best_nodes)

    def add_child(self, move: int, board: Board, player_just_moved: Player) -> "_Node":
        """Add a new child for the given move and resulting board state."""
        child = _Node(board=board, player_just_moved=player_just_moved, parent=self, move=move)
        self.children[move] = child
        self.untried_moves.remove(move)
        return child

    def update(self, winner: Optional[Player]) -> None:
        """Update this node's statistics based on a simulation result.

        Parameters
        ----------
        winner : Player or None
            The winner of the simulated playout.  ``None`` denotes a
            draw.
        """
        self.visits += 1
        if winner is None:
            # Award a half point to both players on a draw
            self.wins += 0.5
        elif self.player_just_moved is not None and winner == self.player_just_moved:
            # If the player who just moved wins, this is good for them
            self.wins += 1.0
        # Otherwise no increment for losses


class MCTS:
    """Monte Carlo Tree Search engine for Connect Four."""

    def __init__(self, iterations: int = 1000, exploration_constant: float = math.sqrt(2)) -> None:
        """
        Initialise the MCTS searcher.

        Parameters
        ----------
        iterations : int, optional
            The number of MCTS iterations (simulations) to perform when
            searching for a move.  Larger numbers yield stronger play
            but require more computation time.
        exploration_constant : float, optional
            The constant controlling the exploration/exploitation trade
            off in the UCT formula.
        """
        self.iterations = iterations
        self.exploration_constant = exploration_constant

    @staticmethod
    def _clone_board(board: Board) -> Board:
        """Deep copy a board instance."""
        return Board(ROWS=board.ROWS, COLS=board.COLS, grid=[row[:] for row in board.grid])

    def search(self, board: Board, player_to_move: Player) -> Tuple[int, float]:
        """
        Perform MCTS search from the given board state for the specified
        player and return the best move along with an estimated win
        probability.

        Parameters
        ----------
        board : Board
            The current board state.  This board will **not** be
            modified during the search.
        player_to_move : Player
            The player whose turn it is to move.

        Returns
        -------
        tuple
            ``(best_move, win_probability)`` where ``best_move`` is the
            column index to play and ``win_probability`` is the ratio of
            simulations resulting in a win for ``player_to_move``.
        """
        # Create a root node where the last move was by the opponent of
        # ``player_to_move``.  This ensures that children represent
        # states after ``player_to_move`` makes a move.
        root = _Node(board=self._clone_board(board), player_just_moved=player_to_move.opponent)
        for _ in range(self.iterations):
            node = root
            # Selection: traverse the tree while fully expanded and non-terminal
            while node.untried_moves == [] and node.children:
                node = node.uct_select_child(self.exploration_constant)
            # Expansion: if we have untried moves, add one
            if node.untried_moves:
                move = random.choice(node.untried_moves)
                # Create a new board for the child
                new_board = self._clone_board(node.board)
                # Determine which player will make this move; since
                # node.player_just_moved was the last mover, the next
                # player to move is their opponent
                player = node.player_just_moved.opponent if node.player_just_moved is not None else player_to_move
                new_board.drop_piece(move, player)
                node = node.add_child(move=move, board=new_board, player_just_moved=player)
            # Simulation: play out a random game from this node
            current_board = self._clone_board(node.board)
            current_player = node.player_just_moved.opponent if node.player_just_moved is not None else player_to_move
            winner: Optional[Player] = None
            # Check if current board is already terminal
            # Determine winner for each player
            if current_board.has_winner(Player.PLAYER_1):
                winner = Player.PLAYER_1
            elif current_board.has_winner(Player.PLAYER_2):
                winner = Player.PLAYER_2
            elif current_board.is_full():
                winner = None
            else:
                # Random playout
                while True:
                    valid_moves = current_board.get_valid_columns()
                    if not valid_moves:
                        # Draw
                        break
                    move = random.choice(valid_moves)
                    current_board.drop_piece(move, current_player)
                    # Check for win after each move
                    if current_board.has_winner(current_player):
                        winner = current_player
                        break
                    # Switch player
                    current_player = current_player.opponent
                    # Check draw condition
                    if current_board.is_full():
                        break
            # Backpropagation: propagate result up the tree
            while node is not None:
                node.update(winner)
                node = node.parent
        # Choose the child with the highest visit count as the best move
        if not root.children:
            # No valid moves; return sentinel
            return -1, 0.0
        best_move, best_child = max(root.children.items(), key=lambda item: item[1].visits)
        # Estimate win probability for the current player from root stats
        win_prob = 0.0
        if root.visits > 0:
            # wins at root are wins for the player who just moved (i.e. opponent)
            # so to get win probability for player_to_move we need to
            # consider draws and losses accordingly.  However, we can
            # compute it from children: use the best child's win rate.
            total = best_child.visits
            if total > 0:
                win_prob = best_child.wins / total
        return best_move, win_prob

    def estimate_win_probability(self, board: Board, player_to_move: Player, simulations: int = 200) -> float:
        """
        Estimate the probability of winning for the given player from
        the current position using random playouts.

        Parameters
        ----------
        board : Board
            The current game state.
        player_to_move : Player
            The player for whom to estimate the win probability.
        simulations : int, optional
            Number of random playouts to perform.

        Returns
        -------
        float
            Estimated probability that ``player_to_move`` wins from
            this state when both players play randomly.
        """
        wins = 0.0
        for _ in range(simulations):
            current_board = self._clone_board(board)
            current_player = player_to_move
            winner: Optional[Player] = None
            # Random playout until terminal
            while True:
                valid_moves = current_board.get_valid_columns()
                if not valid_moves:
                    break
                move = random.choice(valid_moves)
                current_board.drop_piece(move, current_player)
                if current_board.has_winner(current_player):
                    winner = current_player
                    break
                if current_board.is_full():
                    break
                current_player = current_player.opponent
            if winner == player_to_move:
                wins += 1.0
            elif winner is None:
                wins += 0.5  # half credit for draws
        return wins / simulations if simulations > 0 else 0.0