"""Achievement Service Interface - clean architecture."""

from abc import ABC, abstractmethod
from typing import List, Optional
from backend.domain.achievement import AchievementDefinition, AchievementUnlock
from backend.domain.game_state import GameState


class IAchievementService(ABC):
    """Service interface for achievement business logic.

    Responsibilities:
    - Calculate which achievements were unlocked in a game
    - Check achievement conditions
    - Build achievement unlock events with metadata
    """

    @abstractmethod
    def calculate_unlocks(self, game: GameState) -> List[AchievementUnlock]:
        """Calculate all achievements unlocked in a completed game.

        Args:
            game: Completed game state

        Returns:
            List of achievement unlocks for all players
        """
        pass

    @abstractmethod
    def get_definition(self, achievement_id: str) -> Optional[AchievementDefinition]:
        """Get achievement definition.

        Args:
            achievement_id: Achievement identifier

        Returns:
            Achievement definition or None
        """
        pass

    @abstractmethod
    def list_all_achievements(self) -> List[AchievementDefinition]:
        """Get list of all available achievements.

        Returns:
            List of all achievement definitions
        """
        pass

    @abstractmethod
    def get_player_achievements(self, player_id: str) -> List[AchievementUnlock]:
        """Get all achievements unlocked by a player.

        Args:
            player_id: Player identifier

        Returns:
            List of player's achievement unlocks
        """
        pass
