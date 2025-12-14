"""Achievement domain entity - clean architecture."""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass(frozen=True)
class AchievementDefinition:
    """Immutable achievement definition (metadata about an achievement).

    This represents the "template" for an achievement - what it is, how to unlock it, etc.
    """
    achievement_id: str
    name: str
    description: str
    achievement_type: str  # "binary" or "cumulative"
    category: str
    target_value: Optional[int] = None  # For cumulative achievements
    icon_url: Optional[str] = None
    points: int = 10

    def is_cumulative(self) -> bool:
        """Check if this is a cumulative achievement."""
        return self.achievement_type == "cumulative"

    def is_binary(self) -> bool:
        """Check if this is a binary (one-time) achievement."""
        return self.achievement_type == "binary"

    def __post_init__(self):
        """Validate achievement definition."""
        if self.achievement_type not in ["binary", "cumulative"]:
            raise ValueError(f"Invalid achievement type: {self.achievement_type}")

        if self.achievement_type == "cumulative" and self.target_value is None:
            raise ValueError(f"Cumulative achievement {self.achievement_id} must have target_value")

        if self.points < 0:
            raise ValueError(f"Achievement points must be non-negative: {self.points}")


@dataclass
class AchievementUnlock:
    """Represents a player unlocking an achievement (domain event).

    This is created when a player satisfies the conditions for an achievement.
    """
    achievement_id: str
    achievement_name: str
    player_id: str
    unlocked_at: datetime
    progress: Optional[int] = None  # For cumulative achievements
    metadata: Optional[dict] = None

    def to_dict(self) -> dict:
        """Convert to dictionary format for API/messaging."""
        result = {
            "achievementId": self.achievement_id,
            "achievementName": self.achievement_name,
            "playerId": self.player_id,
            "timestamp": self.unlocked_at.isoformat() + "Z",
            "metadata": self.metadata or {}
        }

        if self.progress is not None:
            result["progress"] = self.progress

        return result

    @staticmethod
    def create(
        achievement_def: AchievementDefinition,
        player_id: str,
        progress: Optional[int] = None,
        metadata: Optional[dict] = None
    ) -> "AchievementUnlock":
        """Factory method to create an achievement unlock."""
        return AchievementUnlock(
            achievement_id=achievement_def.achievement_id,
            achievement_name=achievement_def.name,
            player_id=player_id,
            unlocked_at=datetime.utcnow(),
            progress=progress,
            metadata=metadata
        )
