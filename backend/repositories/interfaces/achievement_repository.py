"""Achievement Repository Interface - clean architecture."""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict
from backend.domain.achievement import AchievementDefinition, AchievementUnlock


class IAchievementRepository(ABC):
    """Repository interface for achievement data access.

    Responsibilities:
    - Store and retrieve achievement definitions
    - Store and retrieve player achievement unlocks
    - Query player progress on achievements
    """

    @abstractmethod
    def get_definition(self, achievement_id: str) -> Optional[AchievementDefinition]:
        """Get achievement definition by ID.

        Args:
            achievement_id: Achievement identifier

        Returns:
            AchievementDefinition or None if not found
        """
        pass

    @abstractmethod
    def get_all_definitions(self) -> List[AchievementDefinition]:
        """Get all achievement definitions.

        Returns:
            List of all available achievement definitions
        """
        pass

    @abstractmethod
    def get_definitions_by_category(self, category: str) -> List[AchievementDefinition]:
        """Get all achievements in a category.

        Args:
            category: Achievement category (e.g., 'skill', 'milestone')

        Returns:
            List of achievement definitions in that category
        """
        pass

    @abstractmethod
    def save_unlock(self, unlock: AchievementUnlock) -> AchievementUnlock:
        """Save an achievement unlock.

        Args:
            unlock: Achievement unlock to save

        Returns:
            Saved achievement unlock
        """
        pass

    @abstractmethod
    def get_player_unlocks(self, player_id: str) -> List[AchievementUnlock]:
        """Get all achievements unlocked by a player.

        Args:
            player_id: Player identifier

        Returns:
            List of achievement unlocks for the player
        """
        pass

    @abstractmethod
    def has_unlocked(self, player_id: str, achievement_id: str) -> bool:
        """Check if player has unlocked an achievement.

        Args:
            player_id: Player identifier
            achievement_id: Achievement identifier

        Returns:
            True if player has unlocked the achievement
        """
        pass

    @abstractmethod
    def get_player_progress(self, player_id: str, achievement_id: str) -> Optional[int]:
        """Get player's current progress on a cumulative achievement.

        Args:
            player_id: Player identifier
            achievement_id: Achievement identifier

        Returns:
            Current progress value, or None if not found
        """
        pass
