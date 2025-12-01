from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional
import uuid
import logging

from .board_optimised import BoardOptimised, Player

logger = logging.getLogger(__name__)

@dataclass
class GameOptimised:
    game_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    board: BoardOptimised = field(default_factory=BoardOptimised)

    player_1_id: Optional[str] = None
    player_2_id: Optional[str] = None
    player_1_name: Optional[str] = None
    player_2_name: Optional[str] = None
    platform_game_id: Optional[str] = None

    current_player: Player = Player.PLAYER_1
    winner: Optional[Player] = None
    is_draw: bool = False
    last_move: Optional[Dict[str, int]] = None
    move_count: int = 0

    def set_players(self, p1: str, p2: str, player_1_name=None, player_2_name=None, platform_game_id=None):
        self.player_1_id = p1
        self.player_2_id = p2
        self.player_1_name = player_1_name or "Player 1"
        self.player_2_name = player_2_name or "Player 2"
        self.platform_game_id = platform_game_id

    def reset(self):
        self.board.reset()
        self.current_player = Player.PLAYER_1
        self.winner = None
        self.is_draw = False
        self.last_move = None
        self.move_count = 0

    def apply_move(self, column: int):
        if self.is_finished():
            raise ValueError("Game already finished")

        row = self.board.drop_piece(column, self.current_player)
        if row is None:
            raise ValueError(f"Invalid move {column}")

        self.last_move = {"row": row, "col": column}
        self.move_count += 1

        if self.board.has_winner(self.current_player):
            self.winner = self.current_player
            return

        if self.board.is_full():
            self.is_draw = True
            return

        self.current_player = self.current_player.opponent

    def get_valid_moves(self) -> List[int]:
        return self.board.get_valid_columns() if not self.is_finished() else []

    def is_finished(self) -> bool:
        return self.winner is not None or self.is_draw

    def to_dict(self) -> Dict:
        return {
            "game_id": self.game_id,
            "board": self.board.as_matrix(),
            "current_player": self.current_player.value,
            "winner": None if self.winner is None else self.winner.value,
            "is_draw": self.is_draw,
            "last_move": self.last_move,
            "valid_moves": self.get_valid_moves(),
            "move_count": self.move_count,
        }
