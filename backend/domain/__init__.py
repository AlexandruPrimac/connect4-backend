"""Domain layer - core business entities and value objects.

This layer contains:
- Rich domain models with business behavior
- Value objects (immutable, equality by value)
- Domain events
- Business rules and validation

Domain layer should have NO dependencies on other layers.
"""

from .enums import (
    GameStatus,
    PlayerType,
    GameOutcome,
    AchievementType,
    AIStrategy,
    MessageType,
    ErrorType
)
from .move import Move
from .player_info import PlayerInfo
from .game_state import GameState

__all__ = [
    # Enums
    "GameStatus",
    "PlayerType",
    "GameOutcome",
    "AchievementType",
    "AIStrategy",
    "MessageType",
    "ErrorType",
    # Value Objects
    "Move",
    # Entities
    "PlayerInfo",
    "GameState",
]
