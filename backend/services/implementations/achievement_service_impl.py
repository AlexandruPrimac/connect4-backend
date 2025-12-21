"""Achievement Service Implementation - clean architecture.

Note: Currently works with legacy Game class from connect4_game for compatibility
with existing platform integration. Will be refactored when platform is migrated
to use new GameState domain entity.
"""

import logging
from typing import List, Optional
from connect4_game import Game, Player
from backend.domain.achievement import AchievementDefinition, AchievementUnlock
from backend.repositories.interfaces.achievement_repository import IAchievementRepository
from backend.services.achievement_checker import ACHIEVEMENT_CHECKERS
from backend.infrastructure.achievement_definitions import Difficulty

logger = logging.getLogger(__name__)


class AchievementServiceImpl:
    """Achievement service implementation with clean architecture.

    Responsibilities:
    - Calculate which achievements were unlocked
    - Build achievement unlock events with proper metadata
    - Delegate storage to repository
    """

    def __init__(self, achievement_repository: IAchievementRepository):
        """Initialize achievement service.

        Args:
            achievement_repository: Repository for achievement data access
        """
        self._repository = achievement_repository
        self._checkers = ACHIEVEMENT_CHECKERS
        logger.info("AchievementServiceImpl initialized")

    def calculate_unlocks(self, game: Game) -> List[AchievementUnlock]:
        """Calculate all achievements unlocked in a completed game.

        Args:
            game: Completed Game instance (legacy connect4_game.Game)

        Returns:
            List of achievement unlocks
        """
        unlocks = []

        if not game.is_finished():
            logger.warning(f"calculate_unlocks called on unfinished game {game.game_id}")
            return unlocks

        # Get player IDs
        player_1_id = game.player_1_id
        player_2_id = game.player_2_id

        # Check achievements for each player
        for player, player_id in [(Player.PLAYER_1, player_1_id), (Player.PLAYER_2, player_2_id)]:
            # Get player metadata for cumulative achievements
            player_metadata = game.get_player_metadata(player_id)

            # Additional context for achievement checks
            context = {
                'ai_difficulty': game.ai_difficulty,
                'player_metadata': player_metadata
            }

            # Check each achievement
            for achievement_id, checker_func in self._checkers.items():
                achievement_def = self._repository.get_definition(achievement_id)

                if not achievement_def:
                    continue

                # Handle cumulative achievements
                if achievement_def.is_cumulative():
                    unlock = self._check_cumulative_achievement(
                        achievement_id,
                        achievement_def,
                        game,
                        player,
                        player_id,
                        player_metadata,
                        checker_func,
                        context
                    )
                    if unlock:
                        unlocks.append(unlock)

                # Handle binary achievements
                else:
                    if checker_func(game, player, **context):
                        metadata = self._build_metadata(
                            achievement_id,
                            achievement_def,
                            game,
                            player,
                            player_id
                        )
                        unlock = AchievementUnlock.create(
                            achievement_def,
                            player_id,
                            metadata=metadata
                        )
                        unlocks.append(unlock)
                        logger.info(
                            f"Player {player_id} unlocked achievement: "
                            f"{achievement_def.name}"
                        )

        return unlocks

    def _check_cumulative_achievement(
        self,
        achievement_id: str,
        achievement_def: AchievementDefinition,
        game: Game,
        player: Player,
        player_id: str,
        player_metadata,
        checker_func,
        context: dict
    ) -> Optional[AchievementUnlock]:
        """Check and create unlock for cumulative achievement."""
        if not player_metadata:
            return None

        # Check if this achievement is already unlocked - if so, skip it
        if self._repository.has_unlocked(player_id, achievement_id):
            return None

        # Calculate current progress
        progress = self._calculate_cumulative_progress(
            achievement_id,
            player_metadata
        )

        if progress is None:
            return None

        # Check if this achievement was updated this game
        was_updated = self._was_achievement_updated(
            achievement_id,
            game,
            player,
            progress
        )

        if not was_updated:
            return None

        # Check if milestone was reached
        is_unlocked = checker_func(game, player, **context)

        # Build metadata with progress info
        metadata = self._build_metadata(
            achievement_id,
            achievement_def,
            game,
            player,
            player_id,
            progress=progress,
            is_unlocked=is_unlocked
        )

        unlock = AchievementUnlock.create(
            achievement_def,
            player_id,
            progress=progress,
            metadata=metadata
        )

        logger.info(
            f"Player {player_id} progress on {achievement_def.name}: "
            f"{progress}/{achievement_def.target_value} "
            f"(unlocked={is_unlocked})"
        )

        return unlock

    def _was_achievement_updated(
        self,
        achievement_id: str,
        game: Game,
        player: Player,
        current_progress: int
    ) -> bool:
        """Determine if achievement progress was updated this game."""
        # Games played achievements: always updated
        if "games_played" in achievement_id:
            return True

        # Games win achievements: only updated if player won
        if "games_win" in achievement_id:
            return game.winner == player

        # Default: check if progress > 0
        return current_progress > 0

    def _calculate_cumulative_progress(
        self,
        achievement_id: str,
        player_metadata
    ) -> Optional[int]:
        """Calculate current progress for cumulative achievement."""
        if "games_win" in achievement_id:
            return player_metadata.wins
        elif "games_played" in achievement_id:
            return player_metadata.games_played
        return None

    def _build_metadata(
        self,
        achievement_id: str,
        achievement_def: AchievementDefinition,
        game: Game,
        player: Player,
        player_id: str,
        progress: Optional[int] = None,
        is_unlocked: bool = False
    ) -> dict:
        """Build metadata dictionary for achievement unlock."""
        metadata = {}

        # Add achievement properties
        metadata["achievement_type"] = achievement_def.achievement_type
        metadata["category"] = achievement_def.category
        metadata["points"] = achievement_def.points

        if achievement_def.icon_url:
            metadata["icon_url"] = achievement_def.icon_url

        # Common metadata
        if game.winner:
            opponent_id = game.player_2_id if player == Player.PLAYER_1 else game.player_1_id
            metadata["opponent_id"] = opponent_id

        # Achievement-specific metadata
        if achievement_id in ["first_win"]:
            metadata["game_id"] = str(game.game_id)

        if achievement_id in ["perfect_game", "speed_demon", "comeback_victory", "close_call", "draw_master"]:
            metadata["moves"] = game.move_count

        if achievement_id == "comeback_victory":
            metadata["board_fill"] = f"{(game.move_count/42)*100:.1f}%"

        if achievement_id == "close_call":
            if game.winner == player:
                metadata["outcome"] = "WIN"
            elif game.is_draw:
                metadata["outcome"] = "DRAW"
            else:
                metadata["outcome"] = "LOSS"

        # AI difficulty metadata
        if achievement_id.startswith("ai_") and game.ai_difficulty:
            metadata["ai_difficulty"] = game.ai_difficulty
            metadata["difficulty_name"] = Difficulty.get_difficulty_name(game.ai_difficulty)

        # Cumulative achievement metadata
        if achievement_def.is_cumulative() and progress is not None:
            metadata["progress"] = progress
            metadata["target"] = achievement_def.target_value
            metadata["completed"] = is_unlocked
            metadata["percentage"] = min(100, int((progress / achievement_def.target_value) * 100))
        elif achievement_def.is_binary():
            metadata["completed"] = True

        return metadata

    def get_definition(self, achievement_id: str) -> Optional[AchievementDefinition]:
        """Get achievement definition."""
        return self._repository.get_definition(achievement_id)

    def list_all_achievements(self) -> List[AchievementDefinition]:
        """Get list of all available achievements."""
        return self._repository.get_all_definitions()

    def get_player_achievements(self, player_id: str) -> List[AchievementUnlock]:
        """Get all achievements unlocked by a player."""
        return self._repository.get_player_unlocks(player_id)

    def save_unlock(self, unlock: AchievementUnlock) -> AchievementUnlock:
        """Save an achievement unlock."""
        return self._repository.save_unlock(unlock)
