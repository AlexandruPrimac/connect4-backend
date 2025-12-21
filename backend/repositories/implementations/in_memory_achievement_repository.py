"""In-Memory Achievement Repository Implementation."""

from typing import List, Optional, Dict
from collections import defaultdict
from backend.domain.achievement import AchievementDefinition, AchievementUnlock
from backend.repositories.interfaces.achievement_repository import IAchievementRepository
from backend.infrastructure.achievement_definitions import ACHIEVEMENTS


class InMemoryAchievementRepository(IAchievementRepository):
    """In-memory implementation of achievement repository.

    Stores:
    - Achievement definitions (loaded from static config)
    - Player achievement unlocks (in-memory dict)
    """

    def __init__(self):
        """Initialize repository with achievement definitions."""
        # Load static achievement definitions
        self._definitions: Dict[str, AchievementDefinition] = ACHIEVEMENTS

        # Store player unlocks: player_id -> List[AchievementUnlock]
        self._player_unlocks: Dict[str, List[AchievementUnlock]] = defaultdict(list)

        # Track unlocked status for quick lookup: (player_id, achievement_id) -> bool
        self._unlocked_cache: Dict[tuple, bool] = {}

    def get_definition(self, achievement_id: str) -> Optional[AchievementDefinition]:
        """Get achievement definition by ID."""
        return self._definitions.get(achievement_id)

    def get_all_definitions(self) -> List[AchievementDefinition]:
        """Get all achievement definitions."""
        return list(self._definitions.values())

    def get_definitions_by_category(self, category: str) -> List[AchievementDefinition]:
        """Get all achievements in a category."""
        return [
            definition
            for definition in self._definitions.values()
            if definition.category == category
        ]

    def save_unlock(self, unlock: AchievementUnlock) -> AchievementUnlock:
        """Save an achievement unlock."""
        # Add to player's unlock list
        self._player_unlocks[unlock.player_id].append(unlock)

        # Update cache only if achievement is actually completed
        # For cumulative achievements, check metadata["completed"]
        # For binary achievements, it's always completed when unlocked
        cache_key = (unlock.player_id, unlock.achievement_id)
        if unlock.metadata and unlock.metadata.get("completed", False):
            self._unlocked_cache[cache_key] = True

        return unlock

    def get_player_unlocks(self, player_id: str) -> List[AchievementUnlock]:
        """Get all achievements unlocked by a player."""
        return self._player_unlocks.get(player_id, [])

    def has_unlocked(self, player_id: str, achievement_id: str) -> bool:
        """Check if player has unlocked an achievement."""
        cache_key = (player_id, achievement_id)
        return self._unlocked_cache.get(cache_key, False)

    def get_player_progress(self, player_id: str, achievement_id: str) -> Optional[int]:
        """Get player's current progress on a cumulative achievement."""
        # Find the most recent unlock for this achievement
        unlocks = self._player_unlocks.get(player_id, [])

        for unlock in reversed(unlocks):
            if unlock.achievement_id == achievement_id and unlock.progress is not None:
                return unlock.progress

        return None

    def clear_player_data(self, player_id: str):
        """Clear all achievement data for a player (for testing)."""
        if player_id in self._player_unlocks:
            del self._player_unlocks[player_id]

        # Clear cache entries for this player
        keys_to_remove = [
            key for key in self._unlocked_cache.keys()
            if key[0] == player_id
        ]
        for key in keys_to_remove:
            del self._unlocked_cache[key]
