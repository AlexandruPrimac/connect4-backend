"""
Achievement Service for Connect 4 Game

This service calculates and tracks achievements based on game outcomes and player performance.
Achievements are sent to the platform-core backend via RabbitMQ messages.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from connect4_game import Game, Player, Board


class AchievementDefinition:
    """Definition of an achievement with its properties"""

    def __init__(
        self,
        achievement_id: str,
        name: str,
        description: str,
        category: str = "gameplay"
    ):
        self.achievement_id = achievement_id
        self.name = name
        self.description = description
        self.category = category


class AchievementService:
    """Service to calculate achievements based on game state"""

    # Achievement definitions
    ACHIEVEMENTS = {
        "first_win": AchievementDefinition(
            "first_win",
            "First Victory",
            "Win your first game",
            "milestone"
        ),
        "perfect_game": AchievementDefinition(
            "perfect_game",
            "Perfect Game",
            "Win in 7 moves or less",
            "skill"
        ),
        "speed_demon": AchievementDefinition(
            "speed_demon",
            "Speed Demon",
            "Win in 10 moves or less",
            "skill"
        ),
        "close_call": AchievementDefinition(
            "close_call",
            "Close Call",
            "Complete a game with 40 or more moves",
            "endurance"
        ),
        "comeback_victory": AchievementDefinition(
            "comeback_victory",
            "Comeback Victory",
            "Win after the board is more than 75% full",
            "skill"
        ),
        "center_control": AchievementDefinition(
            "center_control",
            "Center Control",
            "Win with a piece in the center column (column 3)",
            "strategy"
        ),
        "flawless_victory": AchievementDefinition(
            "flawless_victory",
            "Flawless Victory",
            "Win without opponent getting three in a row",
            "domination"
        ),
        "draw_master": AchievementDefinition(
            "draw_master",
            "Draw Master",
            "Force a draw in a game",
            "defense"
        ),
    }

    def __init__(self):
        """Initialize the achievement service"""
        pass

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

        # Determine winner
        winner_id = None
        loser_id = None
        if game.winner:
            winner_id = player_1_id if game.winner == Player.PLAYER_1 else player_2_id
            loser_id = player_2_id if game.winner == Player.PLAYER_1 else player_1_id

        # Check each achievement type
        if game.winner:
            # First Win - every win unlocks this (platform will dedupe)
            achievements.append(self._create_achievement(
                "first_win",
                winner_id,
                {"game_id": str(game.game_id), "opponent_id": loser_id}
            ))

            # Perfect Game - win in 7 moves or less
            if game.move_count <= 7:
                achievements.append(self._create_achievement(
                    "perfect_game",
                    winner_id,
                    {"moves": game.move_count, "opponent_id": loser_id}
                ))

            # Speed Demon - win in 10 moves or less
            if game.move_count <= 10:
                achievements.append(self._create_achievement(
                    "speed_demon",
                    winner_id,
                    {"moves": game.move_count, "opponent_id": loser_id}
                ))

            # Comeback Victory - win after board is 75%+ full
            if game.move_count >= 32:  # 32 out of 42 spaces = ~76%
                achievements.append(self._create_achievement(
                    "comeback_victory",
                    winner_id,
                    {"moves": game.move_count, "board_fill": f"{(game.move_count/42)*100:.1f}%"}
                ))

            # Center Control - check if winner has piece in center column
            if self._has_center_column_piece(game.board, game.winner):
                achievements.append(self._create_achievement(
                    "center_control",
                    winner_id,
                    {"winning_player": game.winner.name}
                ))

            # Flawless Victory - check if opponent never got 3 in a row
            opponent = Player.PLAYER_2 if game.winner == Player.PLAYER_1 else Player.PLAYER_1
            if not self._has_three_in_row(game.board, opponent):
                achievements.append(self._create_achievement(
                    "flawless_victory",
                    winner_id,
                    {"opponent_id": loser_id}
                ))

        # Close Call - game with 40+ moves (for both players)
        if game.move_count >= 40:
            achievements.append(self._create_achievement(
                "close_call",
                player_1_id,
                {"moves": game.move_count, "outcome": "WIN" if game.winner == Player.PLAYER_1 else "DRAW" if game.is_draw else "LOSS"}
            ))
            achievements.append(self._create_achievement(
                "close_call",
                player_2_id,
                {"moves": game.move_count, "outcome": "WIN" if game.winner == Player.PLAYER_2 else "DRAW" if game.is_draw else "LOSS"}
            ))

        # Draw Master - force a draw
        if game.is_draw:
            achievements.append(self._create_achievement(
                "draw_master",
                player_1_id,
                {"moves": game.move_count, "opponent_id": player_2_id}
            ))
            achievements.append(self._create_achievement(
                "draw_master",
                player_2_id,
                {"moves": game.move_count, "opponent_id": player_1_id}
            ))

        return achievements

    def _create_achievement(
        self,
        achievement_id: str,
        player_id: str,
        metadata: Optional[Dict[str, Any]] = None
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
        achievement = self.ACHIEVEMENTS.get(achievement_id)

        return {
            "achievementId": achievement_id,
            "achievementName": achievement.name if achievement else achievement_id,
            "playerId": player_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "metadata": metadata or {}
        }

    def _has_center_column_piece(self, board: Board, player: Player) -> bool:
        """
        Check if player has a piece in the center column (column 3)

        Args:
            board: The game board
            player: The player to check

        Returns:
            True if player has a piece in center column
        """
        matrix = board.as_matrix()
        center_col = 3  # 0-indexed, so column 3 is the center of 7 columns

        for row in range(6):
            if matrix[row][center_col] == (1 if player == Player.PLAYER_1 else 2):
                return True

        return False

    def _has_three_in_row(self, board: Board, player: Player) -> bool:
        """
        Check if player has three pieces in a row (horizontal, vertical, or diagonal)

        Args:
            board: The game board
            player: The player to check

        Returns:
            True if player has three in a row anywhere
        """
        matrix = board.as_matrix()
        player_num = 1 if player == Player.PLAYER_1 else 2

        # Check horizontal
        for row in range(6):
            for col in range(5):  # 0-4, checking col, col+1, col+2
                if (matrix[row][col] == player_num and
                    matrix[row][col + 1] == player_num and
                    matrix[row][col + 2] == player_num):
                    return True

        # Check vertical
        for row in range(4):  # 0-3, checking row, row+1, row+2
            for col in range(7):
                if (matrix[row][col] == player_num and
                    matrix[row + 1][col] == player_num and
                    matrix[row + 2][col] == player_num):
                    return True

        # Check diagonal (bottom-left to top-right)
        for row in range(3, 6):  # Start from row 3 and go down
            for col in range(5):  # Columns 0-4
                if (matrix[row][col] == player_num and
                    matrix[row - 1][col + 1] == player_num and
                    matrix[row - 2][col + 2] == player_num):
                    return True

        # Check diagonal (top-left to bottom-right)
        for row in range(4):  # Rows 0-3
            for col in range(5):  # Columns 0-4
                if (matrix[row][col] == player_num and
                    matrix[row + 1][col + 1] == player_num and
                    matrix[row + 2][col + 2] == player_num):
                    return True

        return False

    def get_achievement_info(self, achievement_id: str) -> Optional[AchievementDefinition]:
        """
        Get information about a specific achievement

        Args:
            achievement_id: The ID of the achievement

        Returns:
            AchievementDefinition or None if not found
        """
        return self.ACHIEVEMENTS.get(achievement_id)

    def list_all_achievements(self) -> List[AchievementDefinition]:
        """
        Get a list of all available achievements

        Returns:
            List of all achievement definitions
        """
        return list(self.ACHIEVEMENTS.values())
