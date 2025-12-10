"""
Achievement Service for Connect 4 Game

This service calculates and tracks achievements based on game outcomes and player performance.
Achievements are sent to the platform-core backend via RabbitMQ messages.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from connect4_game import Game, Player
from .achievement_definitions import ACHIEVEMENTS, AchievementDefinition
from .achievement_checker import ACHIEVEMENT_CHECKERS


class AchievementService:
    """Service to calculate achievements based on game state"""

    def __init__(self):
        """Initialize the achievement service"""
        self.achievements = ACHIEVEMENTS
        self.checkers = ACHIEVEMENT_CHECKERS

    def calculate_achievements(self, game: Game) -> List[Dict[str, Any]]:
        """
        Calculate all unlocked achievements for a completed game

        Args:
            game: The completed Game instance

        Returns:
            List of achievement dictionaries to send to platform
        """
        achievements = []

        if not game.is_finished():
            return achievements

        # Get player IDs
        player_1_id = game.player_1_id
        player_2_id = game.player_2_id

        # Determine winner and loser
        winner_id = None
        loser_id = None
        if game.winner:
            winner_id = player_1_id if game.winner == Player.PLAYER_1 else player_2_id
            loser_id = player_2_id if game.winner == Player.PLAYER_1 else player_1_id

        # Check achievements for each player
        for player, player_id in [(Player.PLAYER_1, player_1_id), (Player.PLAYER_2, player_2_id)]:
            # Get player metadata for cumulative achievements
            player_metadata = game.get_player_metadata(player_id)

            # Additional context for achievement checks
            context = {
                'ai_difficulty': game.ai_difficulty,
                'player_metadata': player_metadata
            }

            for achievement_id, checker_func in self.checkers.items():
                achievement_def = self.achievements.get(achievement_id)

                # For cumulative achievements, only send if progress was updated this game
                if achievement_def and achievement_def.achievement_type == "cumulative":
                    if player_metadata:
                        progress = self._calculate_cumulative_progress(
                            achievement_id,
                            achievement_def,
                            player_metadata
                        )

                        if progress is not None:
                            # Determine if this achievement was updated this game
                            was_updated = self._was_achievement_updated(
                                achievement_id,
                                game,
                                player,
                                progress
                            )

                            # Only send if the achievement was actually updated
                            if was_updated:
                                # Check if milestone is reached using checker function
                                is_unlocked = checker_func(game, player, **context)

                                # Send cumulative achievement with current progress
                                metadata = self._build_metadata(
                                    achievement_id,
                                    game,
                                    player,
                                    player_id,
                                    player_1_id if player_id == player_2_id else player_2_id,
                                    achievement_def,
                                    progress,
                                    is_unlocked  # Pass whether it's unlocked
                                )
                                achievements.append(self._create_achievement(
                                    achievement_id,
                                    player_id,
                                    metadata,
                                    progress
                                ))
                else:
                    # For binary achievements, only send when unlocked
                    if checker_func(game, player, **context):
                        metadata = self._build_metadata(
                            achievement_id,
                            game,
                            player,
                            player_id,
                            player_1_id if player_id == player_2_id else player_2_id,
                            achievement_def
                        )
                        achievements.append(self._create_achievement(
                            achievement_id,
                            player_id,
                            metadata
                        ))

        return achievements

    def _was_achievement_updated(
        self,
        achievement_id: str,
        game: Game,
        player: Player,
        current_progress: int
    ) -> bool:
        """
        Determine if an achievement's progress was updated this game.

        Args:
            achievement_id: Achievement ID
            game: The game instance
            player: The player
            current_progress: Current progress value

        Returns:
            True if the achievement was updated this game
        """
        # Games played achievements: always updated (everyone played)
        if "games_played" in achievement_id:
            return True

        # Games win achievements: only updated if player won this game
        if "games_win" in achievement_id:
            return game.winner == player

        # For any other cumulative achievements, check if progress > 0
        return current_progress > 0

    def _calculate_cumulative_progress(
        self,
        achievement_id: str,
        achievement_def: Any,
        player_metadata: Any
    ) -> Optional[int]:
        """
        Calculate progress for cumulative achievements

        Args:
            achievement_id: Achievement ID
            achievement_def: Achievement definition
            player_metadata: Player metadata with stats

        Returns:
            Current progress value or None
        """
        if "games_win" in achievement_id:
            return player_metadata.wins
        elif "games_played" in achievement_id:
            return player_metadata.games_played
        return None

    def _build_metadata(
        self,
        achievement_id: str,
        game: Game,
        player: Player,
        player_id: str,
        opponent_id: str,
        achievement_def: Any = None,
        progress: Optional[int] = None,
        is_unlocked: bool = False
    ) -> Dict[str, Any]:
        """
        Build metadata for an achievement based on its type

        Args:
            achievement_id: The achievement ID
            game: The game instance
            player: The player who unlocked the achievement
            player_id: Player's ID
            opponent_id: Opponent's ID
            achievement_def: Achievement definition
            progress: Current progress (for cumulative achievements)
            is_unlocked: Whether the achievement was just unlocked

        Returns:
            Metadata dictionary
        """
        metadata = {}

        # Common metadata for all achievements
        if game.winner:
            metadata["opponent_id"] = opponent_id

        # Achievement-specific metadata
        if achievement_id in ["first_win"]:
            metadata["game_id"] = str(game.game_id)

        if achievement_id in ["perfect_game", "speed_demon", "comeback_victory", "close_call", "draw_master"]:
            metadata["moves"] = game.move_count

        if achievement_id == "comeback_victory":
            metadata["board_fill"] = f"{(game.move_count/42)*100:.1f}%"

        if achievement_id == "center_control":
            metadata["winning_player"] = player.name

        if achievement_id == "close_call":
            if game.winner == player:
                metadata["outcome"] = "WIN"
            elif game.is_draw:
                metadata["outcome"] = "DRAW"
            else:
                metadata["outcome"] = "LOSS"

        # AI difficulty achievements metadata
        if achievement_id.startswith("ai_") and game.ai_difficulty:
            metadata["ai_difficulty"] = game.ai_difficulty
            from .achievement_definitions import Difficulty
            metadata["difficulty_name"] = Difficulty.get_difficulty_name(game.ai_difficulty)

        # Cumulative achievements metadata
        if achievement_def and achievement_def.achievement_type == "cumulative":
            if progress is not None and achievement_def.target_value:
                metadata["progress"] = progress
                metadata["target"] = achievement_def.target_value
                # Use is_unlocked to determine if milestone was just reached
                metadata["completed"] = is_unlocked
                metadata["percentage"] = min(100, int((progress / achievement_def.target_value) * 100))

        # Add achievement properties
        if achievement_def:
            metadata["achievement_type"] = achievement_def.achievement_type
            metadata["category"] = achievement_def.category
            metadata["points"] = achievement_def.points
            if achievement_def.icon_url:
                metadata["icon_url"] = achievement_def.icon_url
            # For binary achievements, they're always completed when sent
            if achievement_def.achievement_type == "binary":
                metadata["completed"] = True

        return metadata

    def _create_achievement(
        self,
        achievement_id: str,
        player_id: str,
        metadata: Optional[Dict[str, Any]] = None,
        progress: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Create an achievement dictionary in the format expected by platform

        Args:
            achievement_id: The ID of the achievement
            player_id: The player who unlocked the achievement
            metadata: Additional metadata about the achievement unlock

        Returns:
            Achievement dictionary
        """
        achievement = self.achievements.get(achievement_id)

        result = {
            "achievementId": achievement_id,
            "achievementName": achievement.name if achievement else achievement_id,
            "playerId": player_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "metadata": metadata or {}
        }

        # Add progress field for cumulative achievements
        if progress is not None:
            result["progress"] = progress

        return result

    def get_achievement_info(self, achievement_id: str) -> Optional[AchievementDefinition]:
        """
        Get information about a specific achievement

        Args:
            achievement_id: The ID of the achievement

        Returns:
            AchievementDefinition or None if not found
        """
        return self.achievements.get(achievement_id)

    def list_all_achievements(self) -> List[AchievementDefinition]:
        """
        Get a list of all available achievements

        Returns:
            List of all achievement definitions
        """
        return list(self.achievements.values())
