"""PlayerInfo entity - rich domain model for game participants.

Entity pattern:
- Has identity (player_id)
- Mutable state (stats can change)
- Domain behavior (methods that express business rules)
- Self-contained validation
"""
from dataclasses import dataclass, field
from typing import Optional

from .enums import PlayerType
from backend.infrastructure.constants import PlayerConfig, ValidationConfig


@dataclass
class PlayerInfo:
    """Rich domain entity representing a game participant.

    Attributes:
        player_id: Unique identifier for player
        player_name: Display name
        side: Player position (1 or 2)
        player_type: Human or AI
        discriminator: Optional unique tag (e.g., "1234" for Alice#1234)
        pfp_url: Profile picture URL
        wins: Total wins count
        games_played: Total games participated in

    Domain behavior:
    - Validates all inputs
    - Provides AI detection
    - Formats display names
    - Manages player stats
    """

    # Identity
    player_id: str
    player_name: str
    side: int  # 1 or 2

    # Type
    player_type: PlayerType = PlayerType.HUMAN

    # Optional display attributes
    discriminator: Optional[str] = None
    pfp_url: Optional[str] = None

    # Statistics
    wins: int = 0
    games_played: int = 0

    def __post_init__(self):
        """Validate player info upon creation.

        Raises:
            ValueError: If any field fails validation
        """
        # Validate player_id
        if not self.player_id or not self.player_id.strip():
            raise ValueError("player_id cannot be empty")

        # Validate player_name
        if not self.player_name or not self.player_name.strip():
            raise ValueError("player_name cannot be empty")

        name_len = len(self.player_name.strip())
        if name_len < ValidationConfig.PLAYER_NAME_MIN_LENGTH:
            raise ValueError(
                f"player_name must be at least {ValidationConfig.PLAYER_NAME_MIN_LENGTH} "
                f"characters, got {name_len}"
            )
        if name_len > ValidationConfig.PLAYER_NAME_MAX_LENGTH:
            raise ValueError(
                f"player_name must be at most {ValidationConfig.PLAYER_NAME_MAX_LENGTH} "
                f"characters, got {name_len}"
            )

        # Validate side
        if self.side not in (PlayerConfig.PLAYER_1_VALUE, PlayerConfig.PLAYER_2_VALUE):
            raise ValueError(
                f"side must be {PlayerConfig.PLAYER_1_VALUE} or {PlayerConfig.PLAYER_2_VALUE}, "
                f"got {self.side}"
            )

        # Validate stats
        if self.wins < 0:
            raise ValueError(f"wins cannot be negative, got {self.wins}")
        if self.games_played < 0:
            raise ValueError(f"games_played cannot be negative, got {self.games_played}")
        if self.wins > self.games_played:
            raise ValueError(
                f"wins ({self.wins}) cannot exceed games_played ({self.games_played})"
            )

    # =========================================================================
    # DOMAIN BEHAVIOR - Business Logic
    # =========================================================================

    def is_ai(self) -> bool:
        """Check if this player is AI-controlled.

        Returns:
            True if player is AI, False if human
        """
        return self.player_type == PlayerType.AI

    def is_human(self) -> bool:
        """Check if this player is human-controlled.

        Returns:
            True if player is human, False if AI
        """
        return self.player_type == PlayerType.HUMAN

    def is_player_one(self) -> bool:
        """Check if this is player 1.

        Returns:
            True if side is 1
        """
        return self.side == PlayerConfig.PLAYER_1_VALUE

    def is_player_two(self) -> bool:
        """Check if this is player 2.

        Returns:
            True if side is 2
        """
        return self.side == PlayerConfig.PLAYER_2_VALUE

    def get_display_name(self) -> str:
        """Get formatted display name with discriminator if present.

        Returns:
            "PlayerName#discriminator" or "PlayerName"

        Example:
            >>> player = PlayerInfo("123", "Alice", 1, discriminator="1234")
            >>> player.get_display_name()
            "Alice#1234"
        """
        if self.discriminator:
            return f"{self.player_name}#{self.discriminator}"
        return self.player_name

    def record_game_played(self) -> None:
        """Increment games played counter.

        Business rule: Games played always increases
        """
        self.games_played += 1

    def record_win(self) -> None:
        """Record a win for this player.

        Business rule: Win also counts as game played
        """
        self.wins += 1
        self.games_played += 1

    def record_loss_or_draw(self) -> None:
        """Record a loss or draw (game played but no win).

        Business rule: Only increments games played
        """
        self.games_played += 1

    def get_win_rate(self) -> float:
        """Calculate win percentage.

        Returns:
            Win rate as float between 0.0 and 1.0
            Returns 0.0 if no games played

        Example:
            >>> player = PlayerInfo("123", "Alice", 1, wins=7, games_played=10)
            >>> player.get_win_rate()
            0.7
        """
        if self.games_played == 0:
            return 0.0
        return self.wins / self.games_played

    def get_win_percentage(self) -> int:
        """Calculate win percentage as integer.

        Returns:
            Win percentage as int (0-100)

        Example:
            >>> player = PlayerInfo("123", "Alice", 1, wins=7, games_played=10)
            >>> player.get_win_percentage()
            70
        """
        return int(self.get_win_rate() * 100)

    # =========================================================================
    # SERIALIZATION / DESERIALIZATION
    # =========================================================================

    def to_dict(self) -> dict:
        """Convert to dictionary representation.

        Returns:
            Dictionary with all player data
        """
        return {
            "player_id": self.player_id,
            "player_name": self.player_name,
            "side": str(self.side),  # Convert to string for API consistency
            "player_type": self.player_type.value,
            "discriminator": self.discriminator,
            "pfp_url": self.pfp_url,
            "wins": self.wins,
            "games_played": self.games_played,
            "win_rate": round(self.get_win_rate(), 3)
        }

    @classmethod
    def from_message(cls, player_data: dict) -> "PlayerInfo":
        """Create PlayerInfo from platform message dictionary.

        Handles both camelCase and snake_case field names for interop.

        Args:
            player_data: Dictionary with player data from platform

        Returns:
            Validated PlayerInfo instance

        Example player_data:
            {
                "playerId": "uuid",
                "playerName": "Alice",
                "side": 1,  # Can be int or string
                "playerType": "HUMAN",
                "playerDiscriminator": "1234",
                "playerPfpUrl": "https://...",
                "playerWins": 5,
                "playerGamesPlayed": 10
            }
        """
        # Parse side (handle both int and string)
        side_value = player_data.get("side", 1)
        if isinstance(side_value, str):
            side_value = int(side_value)

        # Parse player type (handle both string and enum)
        player_type_raw = player_data.get("playerType", "HUMAN")
        if isinstance(player_type_raw, str):
            player_type = PlayerType(player_type_raw)
        else:
            player_type = player_type_raw

        # Handle both camelCase and snake_case field names
        wins = player_data.get("playerWins") or player_data.get("wins", 0)
        games_played = player_data.get("playerGamesPlayed") or player_data.get("gamesPlayed", 0)
        discriminator = player_data.get("playerDiscriminator") or player_data.get("discriminator")
        pfp_url = player_data.get("playerPfpUrl") or player_data.get("pfpUrl")

        return cls(
            player_id=player_data.get("playerId", ""),
            player_name=player_data.get("playerName", "Player"),
            side=side_value,
            player_type=player_type,
            discriminator=discriminator,
            pfp_url=pfp_url,
            wins=wins if isinstance(wins, int) else 0,
            games_played=games_played if isinstance(games_played, int) else 0
        )

    @classmethod
    def create_ai_player(
        cls,
        player_id: Optional[str] = None,
        side: int = PlayerConfig.PLAYER_2_VALUE,
        difficulty: int = 5
    ) -> "PlayerInfo":
        """Factory method to create an AI player.

        Args:
            player_id: Optional custom player_id, auto-generated if None
            side: Player side (1 or 2), defaults to 2
            difficulty: AI difficulty level (1-10)

        Returns:
            PlayerInfo configured as AI player
        """
        from uuid import uuid4

        if player_id is None:
            player_id = f"{PlayerConfig.AI_PLAYER_ID_PREFIX}{uuid4()}"

        return cls(
            player_id=player_id,
            player_name=f"{PlayerConfig.AI_DEFAULT_NAME} (Lvl {difficulty})",
            side=side,
            player_type=PlayerType.AI,
            wins=0,
            games_played=0
        )

    def __str__(self) -> str:
        """Human-readable string representation."""
        return f"{self.get_display_name()} (Side {self.side}, {self.player_type.value})"

    def __repr__(self) -> str:
        """Developer-friendly string representation."""
        return (
            f"PlayerInfo(id='{self.player_id}', name='{self.get_display_name()}', "
            f"side={self.side}, type={self.player_type.value}, "
            f"record={self.wins}W-{self.games_played - self.wins}L)"
        )

    def __eq__(self, other) -> bool:
        """Entity equality based on identity (player_id).

        Two players are the same if they have the same player_id,
        regardless of other attributes (entity pattern).
        """
        if not isinstance(other, PlayerInfo):
            return False
        return self.player_id == other.player_id

    def __hash__(self) -> int:
        """Hash based on player_id for use in sets/dicts."""
        return hash(self.player_id)
