from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Player(Enum):
    """
    Represents the two players in Connect 4.
    The value is used directly in the board matrix.
    """
    PLAYER_1 = 1
    PLAYER_2 = 2

    @property
    def opponent(self) -> "Player":
        return Player.PLAYER_1 if self is Player.PLAYER_2 else Player.PLAYER_2


@dataclass
class Board:
    """
    Represents the Connect 4 board.

    Rows are indexed from top (0) to bottom (ROWS - 1).
    Columns are indexed from left (0) to right (COLS - 1).

    Internally we store:
      0 for empty cells
      1 for Player 1
      2 for Player 2
    """
    ROWS: int = 6
    COLS: int = 7
    grid: List[List[int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.grid:
            self.grid = [[0 for _ in range(self.COLS)] for _ in range(self.ROWS)]

    def reset(self) -> None:
        """Reset the board to an empty state."""
        self.grid = [[0 for _ in range(self.COLS)] for _ in range(self.ROWS)]

    def is_valid_column(self, col: int) -> bool:
        """Return True if a piece can be dropped in the given column."""
        if col < 0 or col >= self.COLS:
            return False
        # Column is full if top cell is non-zero
        return self.grid[0][col] == 0

    def get_valid_columns(self) -> List[int]:
        """Return a list of column indices where a move is legal."""
        return [c for c in range(self.COLS) if self.is_valid_column(c)]

    def drop_piece(self, col: int, player: Player) -> Optional[int]:
        """
        Drop a piece for 'player' into 'col'.
        Returns the row index where the piece landed, or None if column is invalid/full.
        """
        if not self.is_valid_column(col):
            return None

        # Start from the bottom row and move upwards
        for row in range(self.ROWS - 1, -1, -1):
            if self.grid[row][col] == 0:
                self.grid[row][col] = player.value
                return row

        return None  # Should not happen if is_valid_column is True

    def is_full(self) -> bool:
        """Return True if the board is completely full."""
        return all(self.grid[0][c] != 0 for c in range(self.COLS))

    def _check_direction(
            self,
            start_row: int,
            start_col: int,
            delta_row: int,
            delta_col: int,
            player: Player,
    ) -> bool:
        """
        Check 4 in a row in a single direction starting from (start_row, start_col).
        """
        value = player.value
        for i in range(4):
            r = start_row + delta_row * i
            c = start_col + delta_col * i
            if (
                    r < 0
                    or r >= self.ROWS
                    or c < 0
                    or c >= self.COLS
                    or self.grid[r][c] != value
            ):
                return False
        return True

    def has_winner(self, player: Player) -> bool:
        """
        Check whether the given player has 4 in a row anywhere on the board.
        This is a straightforward (but efficient enough) scan of the board.
        """
        for row in range(self.ROWS):
            for col in range(self.COLS):
                if self.grid[row][col] != player.value:
                    continue

                # Horizontal (right)
                if self._check_direction(row, col, 0, 1, player):
                    return True
                # Vertical (down)
                if self._check_direction(row, col, 1, 0, player):
                    return True
                # Diagonal (down-right)
                if self._check_direction(row, col, 1, 1, player):
                    return True
                # Diagonal (down-left)
                if self._check_direction(row, col, 1, -1, player):
                    return True
        return False

    def as_matrix(self) -> List[List[int]]:
        """
        Return a copy of the board matrix.
        Useful for serialization to JSON.
        """
        return [row[:] for row in self.grid]