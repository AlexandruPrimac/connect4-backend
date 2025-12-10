from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Dict


# ---------------------------------------------------------
# Player enum — unchanged
# ---------------------------------------------------------
class Player(Enum):
    PLAYER_1 = 1
    PLAYER_2 = 2

    @property
    def opponent(self) -> "Player":
        return Player.PLAYER_1 if self is Player.PLAYER_2 else Player.PLAYER_2

# ---------------------------------------------------------
# Bitboard-based Board class (drop-in replacement)
# ---------------------------------------------------------
@dataclass
class BoardOptimised:
    ROWS: int = 6
    COLS: int = 7

    p1_bits: int = 0
    p2_bits: int = 0
    heights: List[int] = field(default_factory=lambda: [0] * 7)
    move_count: int = 0

    # -----------------------------------------------------
    # Helpers
    # -----------------------------------------------------
    def _bit_position(self, row: int, col: int) -> int:
        # Each column uses ROWS+1 bits (the classic Connect4 bitboard layout)
        return row + col * (self.ROWS + 1)

    # -----------------------------------------------------
    # Basic functionality
    # -----------------------------------------------------
    def reset(self) -> None:
        self.p1_bits = 0
        self.p2_bits = 0
        self.heights = [0] * self.COLS
        self.move_count = 0

    def is_valid_column(self, col: int) -> bool:
        if col < 0 or col >= self.COLS:
            return False
        return self.heights[col] < self.ROWS

    def get_valid_columns(self) -> List[int]:
        return [c for c in range(self.COLS) if self.is_valid_column(c)]

    def drop_piece(self, col: int, player: Player) -> Optional[int]:
        if not self.is_valid_column(col):
            return None

        row = self.heights[col]
        bit = 1 << self._bit_position(row, col)

        if player == Player.PLAYER_1:
            self.p1_bits |= bit
        else:
            self.p2_bits |= bit

        self.heights[col] += 1
        self.move_count += 1
        return row

    def is_full(self) -> bool:
        return all(h >= self.ROWS for h in self.heights)

    # -----------------------------------------------------
    # Win detection (super fast)
    # -----------------------------------------------------
    def has_winner(self, player: Player) -> bool:
        bb = self.p1_bits if player == Player.PLAYER_1 else self.p2_bits

        # Horizontal
        m = bb & (bb >> (self.ROWS + 1))
        if m & (m >> (2 * (self.ROWS + 1))):
            return True

        # Diagonal /
        m = bb & (bb >> self.ROWS)
        if m & (m >> (2 * self.ROWS)):
            return True

        # Diagonal \
        m = bb & (bb >> (self.ROWS + 2))
        if m & (m >> (2 * (self.ROWS + 2))):
            return True

        # Vertical
        m = bb & (bb >> 1)
        if m & (m >> 2):
            return True

        return False

    # -----------------------------------------------------
    # Get winning positions
    # -----------------------------------------------------
    def get_winning_positions(self, player: Player) -> Optional[List[Dict[str, int]]]:
        """
        Return the list of 4 (row, col) positions that form a winning line
        for the given player, or None if no winning line exists.

        The returned row indices use the same bottom-based coordinate system
        as drop_piece() / last_move (row 0 = bottom row).
        """
        grid = self.as_matrix()  # grid[row_from_top][col]
        rows = self.ROWS
        cols = self.COLS

        directions = [
            (0, 1),   # horizontal →
            (1, 0),   # vertical ↑
            (1, 1),   # diagonal ↗
            (1, -1),  # diagonal ↖
        ]

        target = player.value

        for r in range(rows):
            for c in range(cols):
                if grid[r][c] != target:
                    continue

                for dr, dc in directions:
                    cells = []
                    rr, cc = r, c

                    for _ in range(4):
                        if not (0 <= rr < rows and 0 <= cc < cols):
                            cells = []
                            break
                        if grid[rr][cc] != target:
                            cells = []
                            break
                        cells.append((rr, cc))
                        rr += dr
                        cc += dc

                    if len(cells) == 4:
                        # Convert from top-based grid index to bottom-based row index
                        result: List[Dict[str, int]] = []
                        for r_top, c_idx in cells:
                            r_bottom = rows - 1 - r_top
                            result.append({"row": r_bottom, "col": c_idx})
                        return result

        return None


    # -----------------------------------------------------
    # Matrix support (compatibility with old Board)
    # -----------------------------------------------------
    def as_matrix(self) -> List[List[int]]:
        grid = [[0 for _ in range(self.COLS)] for _ in range(self.ROWS)]

        for col in range(self.COLS):
            for row in range(self.ROWS):
                bit = 1 << self._bit_position(row, col)

                if self.p1_bits & bit:
                    grid[self.ROWS - 1 - row][col] = 1
                elif self.p2_bits & bit:
                    grid[self.ROWS - 1 - row][col] = 2

        return grid

    @property
    def grid(self) -> List[List[int]]:
        """Compatibility layer: behave like old Board.grid"""
        return self.as_matrix()

    # -----------------------------------------------------
    # Fast clone (used in MCTS)
    # -----------------------------------------------------
    def clone(self) -> "BoardOptimised":
        new = BoardOptimised(self.ROWS, self.COLS)
        new.p1_bits = self.p1_bits
        new.p2_bits = self.p2_bits
        new.heights = self.heights.copy()
        new.move_count = self.move_count
        return new
