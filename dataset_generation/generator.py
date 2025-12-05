"""
dataset_generation.generator
============================

This module provides a function to generate training data for
machine-learning models by playing games of Connect Four between AI
players of configurable difficulty.  For each move in each game the
current board state, the player to move, the move chosen by the AI and
the eventual outcome of the game are recorded.  Optionally a
stronger AI can be used to label the best move in each position for
policy imitation.

The generated data is returned as a pandas DataFrame and can be
exported to CSV or Parquet for downstream training.

Example
-------
>>> from dataset_generation.generator import generate_self_play_dataset
>>> df = generate_self_play_dataset(num_games=10, ai_difficulty_player1=3,
...                                 ai_difficulty_player2=3,
...                                 strong_ai_difficulty=7)
>>> df.head()

Dependencies
------------
This module requires pandas for tabular data handling and relies on
the MCTS implementation provided in :mod:`connect4_ai`.
"""

from __future__ import annotations

import logging
from typing import List, Dict, Optional

import pandas as pd  # type: ignore

# Use the optimised game and board implementations by default
from connect4_game.game_optimised import GameOptimised as Game
from connect4_game.board_optimised import BoardOptimised as Board, Player
from connect4_ai import AIPlayer

logger = logging.getLogger(__name__)


def _flatten_board(board: Board) -> List[int]:
    """Flatten a 2D board grid into a 1D list of ints."""
    return [cell for row in board.grid for cell in row]


def _print_progress_bar(current: int, total: int, bar_length: int = 30) -> None:
    """
    Print a progress bar for tracking dataset generation.

    Parameters
    ----------
    current : int
        The current progress count.
    total : int
        Total number of games.
    bar_length : int, optional
        Length of the visual progress bar (default = 30).
    """
    if total <= 0:
        return

    ratio = current / total
    filled = int(bar_length * ratio)
    bar = "█" * filled + "-" * (bar_length - filled)

    print(f"\rProgress: |{bar}| {current}/{total} games", end="", flush=True)

    if current >= total:
        print()  # move to next line when done


def generate_self_play_dataset(
        num_games: int,
        ai_difficulty_player1: int = 5,
        ai_difficulty_player2: int = 5,
        strong_ai_difficulty: Optional[int] = None,
        seed: Optional[int] = None,
) -> pd.DataFrame:
    """
    Generate a dataset by having two AI agents play against each other.

    Parameters
    ----------
    num_games : int
        The number of games to simulate.
    ai_difficulty_player1, ai_difficulty_player2 : int, optional
        Difficulty levels (1–10) for the two self-play agents.
    strong_ai_difficulty : int, optional
        If provided, a separate, stronger AI (with a higher difficulty
        level) will be used to compute the best move label for each
        state.  When ``None``, the label will be the move actually
        chosen by the playing AI.
    seed : int, optional
        Random seed for reproducibility.

    Returns
    -------
    pandas.DataFrame
        A dataset with one row per move including:
        game_id, turn, board state, chosen move, best move, and result.
    """
    if seed is not None:
        import random
        random.seed(seed)

    data: List[Dict] = []

    # Instantiate self-play AIs using the optimised implementation
    ai1 = AIPlayer(ai_difficulty_player1)
    ai2 = AIPlayer(ai_difficulty_player2)
    strong_ai: Optional[AIPlayer] = None
    if strong_ai_difficulty is not None:
        strong_ai = AIPlayer(strong_ai_difficulty)

    for game_index in range(num_games):
        game = Game()
        # Initialise the players.  GameOptimised expects positional
        # identifiers (p1, p2) rather than keyword arguments.
        game.set_players(
            f"AI1_{game_index}",
            f"AI2_{game_index}",
        )
        turn = 1
        moves_history: List[Dict] = []

        while not game.is_finished():
            current_player = game.current_player

            # Clone the board state for computing features.  The optimised
            # bitboard implementation supports fast cloning via ``clone``.
            board_snapshot = game.board.clone()

            # Select appropriate AI
            ai = ai1 if current_player == Player.PLAYER_1 else ai2
            chosen_move = ai.choose_move(board_snapshot, current_player)
            if chosen_move is None:
                break

            # Stronger AI label (if enabled)
            best_move_label = chosen_move
            if strong_ai is not None:
                alt_move = strong_ai.choose_move(board_snapshot, current_player)
                if alt_move is not None:
                    best_move_label = alt_move

            # Record game state
            moves_history.append(
                {
                    "game_id": game.game_id,
                    "turn": turn,
                    "player_to_move": current_player.value,
                    "flattened_board": _flatten_board(board_snapshot),
                    "chosen_move": chosen_move,
                    "best_move": best_move_label,
                }
            )

            # Apply chosen move
            try:
                game.apply_move(chosen_move)
            except ValueError:
                logger.exception(
                    f"Invalid move {chosen_move} on turn {turn} in game {game.game_id}"
                )
                break

            turn += 1

        # Determine winner and assign results
        winner = game.winner
        for record in moves_history:
            player_value = record["player_to_move"]
            if winner is None:
                outcome = 0
            elif winner.value == player_value:
                outcome = 1
            else:
                outcome = -1
            record["result"] = outcome
            data.append(record)

        # Logging + Progress bar update
        logger.info(f"Generated data for game {game_index + 1}/{num_games}")
        _print_progress_bar(game_index + 1, num_games)

    return pd.DataFrame(data)
