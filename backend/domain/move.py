"""Move value object - immutable representation of a game move.

Value Object pattern:
- Immutable (frozen dataclass)
- Equality by value, not identity
- Self-validating
- No setters
"""
from dataclasses import dataclass
from typing import Optional

from backend.infrastructure.constants import BoardConfig, ValidationConfig


@dataclass(frozen=True)
class Move:
    """Represents a single move in Connect 4.

    Attributes:
        column: Column index where piece is dropped (0-6)
        player_id: ID of player making the move
        move_number: Sequential move number in game (starts at 1)

    Value object principles:
    - Immutable: Cannot be modified after creation
    - Self-validating: Validates column on creation
    - Equality: Two moves with same values are equal
    """

    column: int
    player_id: str
    move_number: int

    def __post_init__(self):
        """Validate move upon creation.

        Raises:
            ValueError: If column is out of valid range
            ValueError: If player_id is empty
            ValueError: If move_number is less than 1
        """
        # Validate column
        if not (ValidationConfig.MOVE_COLUMN_MIN <= self.column <= ValidationConfig.MOVE_COLUMN_MAX):
            raise ValueError(
                f"Column must be between {ValidationConfig.MOVE_COLUMN_MIN} "
                f"and {ValidationConfig.MOVE_COLUMN_MAX}, got {self.column}"
            )

        # Validate player_id
        if not self.player_id or not self.player_id.strip():
            raise ValueError("player_id cannot be empty")

        # Validate move_number
        if self.move_number < 1:
            raise ValueError(f"move_number must be >= 1, got {self.move_number}")

    def is_valid_for_board(self, board_columns: int = BoardConfig.COLUMNS) -> bool:
        """Check if move is valid for a board with given column count.

        Args:
            board_columns: Number of columns on the board

        Returns:
            True if move is valid for board dimensions
        """
        return 0 <= self.column < board_columns

    def to_dict(self) -> dict:
        """Convert to dictionary representation.

        Returns:
            Dictionary with move data
        """
        return {
            "column": self.column,
            "player_id": self.player_id,
            "move_number": self.move_number
        }

    @classmethod
    def create(
        cls,
        column: int,
        player_id: str,
        move_number: int
    ) -> "Move":
        """Factory method to create a validated Move.

        Args:
            column: Column index (0-6)
            player_id: ID of player making move
            move_number: Sequential move number

        Returns:
            Validated Move instance

        Raises:
            ValueError: If any parameter is invalid
        """
        return cls(
            column=column,
            player_id=player_id,
            move_number=move_number
        )

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"Move(column={self.column}, player={self.player_id}, move#{self.move_number})"

    def __repr__(self) -> str:
        """Developer-friendly string representation."""
        return (
            f"Move(column={self.column}, player_id='{self.player_id}', "
            f"move_number={self.move_number})"
        )
