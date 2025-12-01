from __future__ import annotations

import logging
from typing import Dict, List, Optional
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from tqdm import tqdm

# Optional: runtime stats
try:
    import psutil  # type: ignore
except ImportError:  # psutil is optional
    psutil = None

from connect4_game.game_optimised import GameOptimised as Game
from connect4_game.board_optimised import Player
from connect4_ai.player_optimised import AIPlayer  # make sure this is the fast one

logger = logging.getLogger(__name__)

# Cache AI instances per worker
_ai_cache: Dict[int, AIPlayer] = {}


def _get_ai(difficulty: int) -> AIPlayer:
    if difficulty not in _ai_cache:
        _ai_cache[difficulty] = AIPlayer(difficulty)
    return _ai_cache[difficulty]


def _flatten_board(board) -> np.ndarray:
    """Fast SIMD-friendly flatten using bitboards."""
    return np.asarray(board.as_matrix(), dtype=np.int8).reshape(-1)


def _simulate_single_game(args) -> List[Dict]:
    (game_index, ai_d1, ai_d2, strong_d, seed) = args

    if seed is not None:
        import random
        random.seed(seed + game_index)

    ai1 = _get_ai(ai_d1)
    ai2 = _get_ai(ai_d2)
    strong_ai = _get_ai(strong_d) if strong_d is not None else None

    game = Game()
    game.set_players(f"AI1_{game_index}", f"AI2_{game_index}")

    moves_history: List[Dict] = []
    turn = 1

    while not game.is_finished():
        current_player = game.current_player

        board_snapshot = game.board.clone()

        ai = ai1 if current_player == Player.PLAYER_1 else ai2
        chosen_move = ai.choose_move(board_snapshot, current_player)
        if chosen_move is None:
            break

        best_move_label = chosen_move
        if strong_ai is not None:
            alt = strong_ai.choose_move(board_snapshot, current_player)
            if alt is not None:
                best_move_label = alt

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

        try:
            game.apply_move(chosen_move)
        except ValueError:
            break

        turn += 1

    winner = game.winner

    for record in moves_history:
        p = record["player_to_move"]
        if winner is None:
            record["result"] = 0
        elif winner.value == p:
            record["result"] = 1
        else:
            record["result"] = -1

    return moves_history


def _log_runtime_stats(completed: int, total: int) -> None:
    """Print CPU/RAM usage (if psutil is available)."""
    if psutil is None:
        return
    cpu = psutil.cpu_percent(interval=0.1)
    mem = psutil.virtual_memory()
    print(
        f"\n[STATS] {completed}/{total} games | "
        f"CPU: {cpu:.1f}% | RAM: {mem.percent:.1f}%",
        flush=True,
    )


def generate_self_play_dataset_parallel(
        num_games: int,
        ai_difficulty_player1: int = 5,
        ai_difficulty_player2: int = 5,
        strong_ai_difficulty: Optional[int] = None,
        seed: Optional[int] = None,
        num_workers: int = 8,
        checkpoint_every: int = 500,
        checkpoint_dir: Optional[Path] = None,
        stats_every: int = 200,
) -> pd.DataFrame:
    """
    Generate dataset with parallel self-play.

    checkpoint_every:
        Save a Parquet checkpoint every N games (if checkpoint_dir is set).
    checkpoint_dir:
        Directory to save checkpoint_XXXX.parquet files.
    stats_every:
        Print CPU/RAM stats every N games (requires psutil).
    """

    if checkpoint_dir is not None:
        checkpoint_dir.mkdir(parents=True, exist_ok=True)

    tasks = [
        (i, ai_difficulty_player1, ai_difficulty_player2, strong_ai_difficulty, seed)
        for i in range(num_games)
    ]

    all_records: List[Dict] = []

    with ProcessPoolExecutor(max_workers=num_workers) as pool:
        for idx, result in enumerate(
                tqdm(pool.map(_simulate_single_game, tasks), total=num_games),
                start=1,
        ):
            all_records.extend(result)

            # Runtime stats
            if stats_every and idx % stats_every == 0:
                _log_runtime_stats(idx, num_games)

            # Checkpointing
            if checkpoint_dir is not None and checkpoint_every and idx % checkpoint_every == 0:
                df_checkpoint = pd.DataFrame(all_records)
                cp_path = checkpoint_dir / f"selfplay_checkpoint_{idx}.parquet"
                df_checkpoint.to_parquet(cp_path)
                print(f"\n[CHECKPOINT] Saved {len(df_checkpoint)} rows at {cp_path}", flush=True)

    return pd.DataFrame(all_records)
