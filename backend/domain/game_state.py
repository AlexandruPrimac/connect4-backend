"""GameState entity - rich domain model for game state and behavior.

Entity pattern:
- Has identity (game_id)
- Encapsulates game state and rules
- Provides domain behavior (apply moves, check winner, etc.)
- Self-validating business logic

Note: This is a Phase 1 domain model that works alongside the existing
connect4_game.Game class. In future phases, we'll fully migrate to this model.
"""
from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from uuid import uuid4

from .enums import GameStatus, GameOutcome
from .move import Move
from .player_info import PlayerInfo
from backend.infrastructure.constants import (
    BoardConfig,
    PlayerConfig,
    ValidationConfig,
    AIDifficulty
)


@dataclass
class GameState:
    """Rich domain entity representing the complete state of a game.

    Attributes:
        game_id: Unique identifier
        player_1: First player (side 1)
        player_2: Second player (side 2)
        status: Current game status
        current_player_side: Which player's turn (1 or 2)
        move_history: Ordered list of all moves made
        winner_id: ID of winning player (None if not finished or draw)
        ai_difficulty: AI difficulty level if playing against AI
        created_at: Timestamp when game was created
        completed_at: Timestamp when game finished (None if ongoing)

    Domain behavior:
    - Apply moves with validation
    - Determine game completion
    - Calculate winners
    - Track move history
    """

    # Identity
    game_id: str

    # Players (entities)
    player_1: PlayerInfo
    player_2: PlayerInfo

    # Game state
    status: GameStatus = GameStatus.NOT_STARTED
    current_player_side: int = PlayerConfig.PLAYER_1_VALUE
    move_history: List[Move] = field(default_factory=list)

    # Outcome
    winner_id: Optional[str] = None

    # Configuration
    ai_difficulty: Optional[int] = None

    # Timestamps
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    def __post_init__(self):
        """Validate game state upon creation."""
        # Validate game_id
        if not self.game_id or not self.game_id.strip():
            raise ValueError("game_id cannot be empty")

        # Validate players are different
        if self.player_1.player_id == self.player_2.player_id:
            raise ValueError("player_1 and player_2 must be different players")

        # Validate player sides
        if not self.player_1.is_player_one():
            raise ValueError(f"player_1 must have side=1, got {self.player_1.side}")
        if not self.player_2.is_player_two():
            raise ValueError(f"player_2 must have side=2, got {self.player_2.side}")

        # Validate AI difficulty if present
        if self.ai_difficulty is not None:
            if not (AIDifficulty.MIN_DIFFICULTY <= self.ai_difficulty <= AIDifficulty.MAX_DIFFICULTY):
                raise ValueError(
                    f"ai_difficulty must be between {AIDifficulty.MIN_DIFFICULTY} "
                    f"and {AIDifficulty.MAX_DIFFICULTY}, got {self.ai_difficulty}"
                )

    # =========================================================================
    # FACTORY METHODS
    # =========================================================================

    @classmethod
    def create_new_game(
        cls,
        player_1: PlayerInfo,
        player_2: PlayerInfo,
        game_id: Optional[str] = None,
        ai_difficulty: Optional[int] = None
    ) -> "GameState":
        """Factory method to create a new game.

        Args:
            player_1: First player (side 1)
            player_2: Second player (side 2)
            game_id: Optional custom game_id, auto-generated if None
            ai_difficulty: AI difficulty if playing against AI

        Returns:
            New GameState ready to play
        """
        if game_id is None:
            game_id = str(uuid4())

        return cls(
            game_id=game_id,
            player_1=player_1,
            player_2=player_2,
            status=GameStatus.NOT_STARTED,
            current_player_side=PlayerConfig.PLAYER_1_VALUE,
            ai_difficulty=ai_difficulty,
            move_history=[],
            winner_id=None,
            created_at=datetime.now(),
            completed_at=None
        )

    # =========================================================================
    # DOMAIN BEHAVIOR - Game State Queries
    # =========================================================================

    def get_current_player(self) -> PlayerInfo:
        """Get the player whose turn it is.

        Returns:
            PlayerInfo for current player
        """
        return self.player_1 if self.current_player_side == 1 else self.player_2

    def get_opponent(self, player_id: str) -> PlayerInfo:
        """Get the opponent of a given player.

        Args:
            player_id: ID of player to get opponent for

        Returns:
            PlayerInfo for opponent

        Raises:
            ValueError: If player_id doesn't match either player
        """
        if self.player_1.player_id == player_id:
            return self.player_2
        elif self.player_2.player_id == player_id:
            return self.player_1
        else:
            raise ValueError(f"Player {player_id} not in this game")

    def get_player_by_id(self, player_id: str) -> PlayerInfo:
        """Get player by their ID.

        Args:
            player_id: Player identifier

        Returns:
            PlayerInfo for the player

        Raises:
            ValueError: If player_id doesn't match either player
        """
        if self.player_1.player_id == player_id:
            return self.player_1
        elif self.player_2.player_id == player_id:
            return self.player_2
        else:
            raise ValueError(f"Player {player_id} not in this game")

    def get_player_by_side(self, side: int) -> PlayerInfo:
        """Get player by their side number.

        Args:
            side: Player side (1 or 2)

        Returns:
            PlayerInfo for the player

        Raises:
            ValueError: If side is not 1 or 2
        """
        if side == 1:
            return self.player_1
        elif side == 2:
            return self.player_2
        else:
            raise ValueError(f"Invalid side: {side}, must be 1 or 2")

    def is_active(self) -> bool:
        """Check if game is currently playable.

        Returns:
            True if game is in progress or not started
        """
        return self.status.is_active()

    def is_finished(self) -> bool:
        """Check if game has ended.

        Returns:
            True if game is completed or abandoned
        """
        return self.status.is_finished()

    def has_winner(self) -> bool:
        """Check if game has a winner (not a draw).

        Returns:
            True if winner_id is set
        """
        return self.winner_id is not None

    def is_draw(self) -> bool:
        """Check if game ended in a draw.

        Returns:
            True if game completed with no winner
        """
        return self.status == GameStatus.COMPLETED and self.winner_id is None

    def get_winner(self) -> Optional[PlayerInfo]:
        """Get the winning player if game has winner.

        Returns:
            PlayerInfo of winner, or None if no winner (draw or ongoing)
        """
        if self.winner_id is None:
            return None
        return self.get_player_by_id(self.winner_id)

    def get_move_count(self) -> int:
        """Get total number of moves made.

        Returns:
            Count of moves in history
        """
        return len(self.move_history)

    def get_last_move(self) -> Optional[Move]:
        """Get the most recent move.

        Returns:
            Last move made, or None if no moves yet
        """
        return self.move_history[-1] if self.move_history else None

    def is_ai_game(self) -> bool:
        """Check if this is a game against AI.

        Returns:
            True if either player is AI
        """
        return self.player_1.is_ai() or self.player_2.is_ai()

    def is_current_player_ai(self) -> bool:
        """Check if current player is AI.

        Returns:
            True if it's AI's turn
        """
        return self.get_current_player().is_ai()

    # =========================================================================
    # DOMAIN BEHAVIOR - Game Outcome
    # =========================================================================

    def get_outcome_for_player(self, player_id: str) -> GameOutcome:
        """Get game outcome from perspective of a specific player.

        Args:
            player_id: ID of player to get outcome for

        Returns:
            GameOutcome (WIN, LOSS, or DRAW)

        Raises:
            ValueError: If game not finished or player not in game
        """
        if not self.is_finished():
            raise ValueError("Cannot get outcome for unfinished game")

        return GameOutcome.from_winner(player_id, self.winner_id)

    def mark_completed(self, winner_id: Optional[str] = None) -> None:
        """Mark game as completed with optional winner.

        Args:
            winner_id: ID of winning player, or None for draw

        Raises:
            ValueError: If winner_id provided but not a valid player
        """
        if winner_id is not None:
            # Validate winner is a player in this game
            self.get_player_by_id(winner_id)  # Will raise ValueError if invalid

        self.status = GameStatus.COMPLETED
        self.winner_id = winner_id
        self.completed_at = datetime.now()

    def mark_abandoned(self) -> None:
        """Mark game as abandoned (timeout, disconnect, etc.)."""
        self.status = GameStatus.ABANDONED
        self.completed_at = datetime.now()

    # =========================================================================
    # SERIALIZATION
    # =========================================================================

    def to_dict(self) -> dict:
        """Convert to dictionary representation.

        Returns:
            Dictionary with complete game state
        """
        return {
            "game_id": self.game_id,
            "player_1": self.player_1.to_dict(),
            "player_2": self.player_2.to_dict(),
            "status": self.status.name,
            "current_player_side": self.current_player_side,
            "move_count": self.get_move_count(),
            "move_history": [move.to_dict() for move in self.move_history],
            "winner_id": self.winner_id,
            "ai_difficulty": self.ai_difficulty,
            "is_finished": self.is_finished(),
            "has_winner": self.has_winner(),
            "is_draw": self.is_draw(),
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }

    def __str__(self) -> str:
        """Human-readable string representation."""
        status_str = self.status.name
        if self.is_finished() and self.has_winner():
            winner = self.get_winner()
            status_str = f"{status_str} - Winner: {winner.get_display_name()}"
        elif self.is_draw():
            status_str = f"{status_str} - Draw"

        return f"Game {self.game_id[:8]}... ({status_str})"

    def __repr__(self) -> str:
        """Developer-friendly string representation."""
        return (
            f"GameState(id='{self.game_id}', "
            f"p1={self.player_1.player_id}, p2={self.player_2.player_id}, "
            f"status={self.status.name}, moves={self.get_move_count()})"
        )
