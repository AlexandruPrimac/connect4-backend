"""
connect4_game.board
====================

This module defines the core data structures and logic for the Connect
Four board.  It is a direct adaptation of the legacy implementation
provided with the assignment but packaged in a way that makes it
importable as part of the larger machine‐learning project.  The Board
class stores the grid state and exposes utility methods for
manipulating and inspecting the board.  The Player enumeration
represents the two possible players and exposes a convenient
``opponent`` property to easily switch turns.

The default board size is 6 rows by 7 columns, matching the
traditional Connect Four game.  Alternative board sizes can be
supplied via constructor arguments for testing or experimentation.

"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Player(Enum):
    """Represents the two players in Connect 4.

    The numeric value of the enum members (1 and 2) is used directly
    in the board matrix to denote which player occupies a particular
    cell.
    """

    PLAYER_1 = 1
    PLAYER_2 = 2

    @property
    def opponent(self) -> "Player":
        """Return the opponent of this player.

        Examples
        --------
        >>> Player.PLAYER_1.opponent
        <Player.PLAYER_2: 2>
        >>> Player.PLAYER_2.opponent
        <Player.PLAYER_1: 1>
        """
        return Player.PLAYER_1 if self is Player.PLAYER_2 else Player.PLAYER_2


@dataclass
class Board:
    """
    Represents the Connect 4 board.

    Rows are indexed from top (0) to bottom (``ROWS - 1``).
    Columns are indexed from left (0) to right (``COLS - 1``).

    Internally the board stores ``0`` for empty cells, ``1`` for
    Player 1 and ``2`` for Player 2.  Custom board sizes can be
    supplied via the ``ROWS`` and ``COLS`` parameters.
    """

    ROWS: int = 6
    COLS: int = 7
    grid: List[List[int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Initialise an empty grid if none was provided."""
        if not self.grid:
            self.grid = [[0 for _ in range(self.COLS)] for _ in range(self.ROWS)]

    def reset(self) -> None:
        """Reset the board to an empty state."""
        self.grid = [[0 for _ in range(self.COLS)] for _ in range(self.ROWS)]

    def is_valid_column(self, col: int) -> bool:
        """Return ``True`` if a piece can be dropped in the given column.

        A column is valid if it falls within the board boundaries and
        the top cell is empty.
        """
        if col < 0 or col >= self.COLS:
            return False
        return self.grid[0][col] == 0

    def get_valid_columns(self) -> List[int]:
        """Return a list of column indices where a move is legal."""
        return [c for c in range(self.COLS) if self.is_valid_column(c)]

    def drop_piece(self, col: int, player: Player) -> Optional[int]:
        """
        Drop a piece for ``player`` into ``col``.

        Parameters
        ----------
        col : int
            The column into which to drop the piece.
        player : Player
            The player whose piece is to be dropped.

        Returns
        -------
        int or None
            The row index where the piece landed, or ``None`` if the
            column is invalid or full.
        """
        if not self.is_valid_column(col):
            return None
        for row in range(self.ROWS - 1, -1, -1):
            if self.grid[row][col] == 0:
                self.grid[row][col] = player.value
                return row
        return None  # Should not happen if is_valid_column is True

    def is_full(self) -> bool:
        """Return ``True`` if the board is completely full."""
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
        Check four in a row in a single direction starting from
        ``(start_row, start_col)``.

        Parameters
        ----------
        start_row, start_col : int
            Starting coordinates on the board.
        delta_row, delta_col : int
            Direction increments for rows and columns.
        player : Player
            The player to check for four in a row.

        Returns
        -------
        bool
            ``True`` if four consecutive pieces belong to ``player`` in
            the specified direction.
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
        Check whether the given player has four in a row anywhere on
        the board.  This method scans the entire grid and tests
        horizontal, vertical and diagonal lines.

        Parameters
        ----------
        player : Player
            The player to check for a winning sequence.

        Returns
        -------
        bool
            ``True`` if ``player`` has four in a row.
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
        """Return a deep copy of the board matrix."""
        return [row[:] for row in self.grid]