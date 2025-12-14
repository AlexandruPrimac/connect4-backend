"""Domain enums - type-safe enumeration of domain concepts.

Enums provide:
- Type safety (no magic strings/numbers)
- Explicit domain vocabulary
- IDE autocomplete support
- Validation at assignment time
"""
from enum import Enum, auto


class GameStatus(Enum):
    """Current status of a game.

    State transitions:
    NOT_STARTED → IN_PROGRESS → (COMPLETED | ABANDONED)
    """

    NOT_STARTED = auto()  # Game created but not started
    IN_PROGRESS = auto()  # Game actively being played
    COMPLETED = auto()    # Game finished (win or draw)
    ABANDONED = auto()    # Game terminated early (timeout, disconnect)

    def is_active(self) -> bool:
        """Check if game is currently playable."""
        return self in (GameStatus.NOT_STARTED, GameStatus.IN_PROGRESS)

    def is_finished(self) -> bool:
        """Check if game has ended."""
        return self in (GameStatus.COMPLETED, GameStatus.ABANDONED)


class PlayerType(Enum):
    """Type of player (human or AI).

    Used for:
    - Determining auto-play behavior
    - Achievement eligibility
    - UI customization
    """

    HUMAN = "HUMAN"
    AI = "AI"

    def is_ai(self) -> bool:
        """Check if player is AI."""
        return self == PlayerType.AI

    def is_human(self) -> bool:
        """Check if player is human."""
        return self == PlayerType.HUMAN


class GameOutcome(Enum):
    """Final outcome of a completed game.

    Represents the resolution from player perspective:
    - WIN: Player achieved victory
    - LOSS: Player was defeated
    - DRAW: Game ended in tie
    """

    WIN = "WIN"
    LOSS = "LOSS"
    DRAW = "DRAW"

    @classmethod
    def from_winner(cls, player_id: str, winner_id: str | None) -> "GameOutcome":
        """Determine outcome from perspective of a player.

        Args:
            player_id: ID of player to get outcome for
            winner_id: ID of winning player, or None for draw

        Returns:
            GameOutcome from player's perspective
        """
        if winner_id is None:
            return cls.DRAW
        elif winner_id == player_id:
            return cls.WIN
        else:
            return cls.LOSS


class AchievementType(Enum):
    """Type of achievement tracking.

    - BINARY: One-time unlock (first win, perfect game)
    - CUMULATIVE: Progress-based milestone (10 wins, 50 games)
    """

    BINARY = "binary"
    CUMULATIVE = "cumulative"

    def is_binary(self) -> bool:
        """Check if achievement is one-time unlock."""
        return self == AchievementType.BINARY

    def is_cumulative(self) -> bool:
        """Check if achievement is progress-based."""
        return self == AchievementType.CUMULATIVE


class AIStrategy(Enum):
    """AI strategy algorithm type.

    - MCTS: Monte Carlo Tree Search (deterministic, configurable depth)
    - NEURAL: Neural network policy (probabilistic, learned behavior)
    - HYBRID: Combination of MCTS and neural guidance
    """

    MCTS = "MCTS"
    NEURAL = "NEURAL"
    HYBRID = "HYBRID"


class MessageType(Enum):
    """Platform messaging protocol message types.

    Inbound:
    - GAME_SETUP: Platform requests game creation

    Outbound:
    - GAME_READY: Game created, player URLs available
    - GAME_ENDED: Game completed with results
    - GAME_ERROR: Error during game processing
    """

    # Inbound (from platform)
    GAME_SETUP = "GAME_SETUP"

    # Outbound (to platform)
    GAME_READY = "GAME_READY"
    GAME_ENDED = "GAME_ENDED"
    GAME_ERROR = "GAME_ERROR"


class ErrorType(Enum):
    """Platform error classification for GAME_ERROR messages."""

    INVALID_MESSAGE = "INVALID_MESSAGE"
    GAME_CREATION_FAILED = "GAME_CREATION_FAILED"
    PLAYER_NOT_FOUND = "PLAYER_NOT_FOUND"
    INVALID_MOVE = "INVALID_MOVE"
    UNKNOWN_ERROR = "UNKNOWN_ERROR"
