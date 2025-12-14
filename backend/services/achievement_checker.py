"""
Achievement Checker for Connect 4 Game

This module contains the logic for checking if achievements have been unlocked.
Each achievement has its own dedicated checker method.

This is a utility module used by both legacy and new achievement services.
"""
from typing import Callable, Dict, List, Any
from connect4_game import Game, Player, Board
from backend.infrastructure.achievement_definitions import Difficulty


class AchievementChecker:
    """
    Class containing all achievement checking logic.
    Each method checks a specific achievement condition.
    """

    @staticmethod
    def check_first_win(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won their first game (wins == 1)"""
        if game.winner != player:
            return False
        player_metadata = kwargs.get('player_metadata')
        if not player_metadata:
            return False
        # Check if this is their first win
        return player_metadata.wins == 1

    @staticmethod
    def check_perfect_game(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won in 7 moves or less"""
        return game.winner == player and game.move_count <= 7

    @staticmethod
    def check_speed_demon(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won in 10 moves or less"""
        return game.winner == player and game.move_count <= 10

    @staticmethod
    def check_close_call(game: Game, player: Player, **kwargs) -> bool:
        """Check if game had 40+ moves (for any player)"""
        return game.move_count >= 40

    @staticmethod
    def check_comeback_victory(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won after board is 75%+ full"""
        return game.winner == player and game.move_count >= 32  # 32/42 = ~76%

    @staticmethod
    def check_center_control(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won with a piece in center column"""
        if game.winner != player:
            return False
        return AchievementChecker._has_center_column_piece(game.board, player)

    @staticmethod
    def check_flawless_victory(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won without opponent getting 3 in a row"""
        if game.winner != player:
            return False
        opponent = Player.PLAYER_2 if player == Player.PLAYER_1 else Player.PLAYER_1
        return not AchievementChecker._has_three_in_row(game.board, opponent)

    @staticmethod
    def check_draw_master(game: Game, player: Player, **kwargs) -> bool:
        """Check if game ended in a draw"""
        return game.is_draw

    # Cumulative achievement checkers (based on player stats, not game state)
    # Note: These check for exact milestones (e.g., wins == 5) to ensure the achievement
    # is only awarded once when the player first reaches the milestone.

    @staticmethod
    def check_games_win_5(game: Game, player: Player, **kwargs) -> bool:
        """Check if player just won their 5th game"""
        player_metadata = kwargs.get('player_metadata')
        if not player_metadata:
            return False
        # Only trigger when player reaches exactly 5 wins (first time)
        return player_metadata.wins == 5 and game.winner == player

    @staticmethod
    def check_games_win_10(game: Game, player: Player, **kwargs) -> bool:
        """Check if player just won their 10th game"""
        player_metadata = kwargs.get('player_metadata')
        if not player_metadata:
            return False
        # Only trigger when player reaches exactly 10 wins (first time)
        return player_metadata.wins == 10 and game.winner == player

    @staticmethod
    def check_games_win_25(game: Game, player: Player, **kwargs) -> bool:
        """Check if player just won their 25th game"""
        player_metadata = kwargs.get('player_metadata')
        if not player_metadata:
            return False
        # Only trigger when player reaches exactly 25 wins (first time)
        return player_metadata.wins == 25 and game.winner == player

    @staticmethod
    def check_games_win_50(game: Game, player: Player, **kwargs) -> bool:
        """Check if player just won their 50th game"""
        player_metadata = kwargs.get('player_metadata')
        if not player_metadata:
            return False
        # Only trigger when player reaches exactly 50 wins (first time)
        return player_metadata.wins == 50 and game.winner == player

    @staticmethod
    def check_games_played_10(game: Game, player: Player, **kwargs) -> bool:
        """Check if player just completed their 10th game"""
        player_metadata = kwargs.get('player_metadata')
        if not player_metadata:
            return False
        # Only trigger when player reaches exactly 10 games (first time)
        return player_metadata.games_played == 10

    @staticmethod
    def check_games_played_25(game: Game, player: Player, **kwargs) -> bool:
        """Check if player just completed their 25th game"""
        player_metadata = kwargs.get('player_metadata')
        if not player_metadata:
            return False
        # Only trigger when player reaches exactly 25 games (first time)
        return player_metadata.games_played == 25

    @staticmethod
    def check_games_played_50(game: Game, player: Player, **kwargs) -> bool:
        """Check if player just completed their 50th game"""
        player_metadata = kwargs.get('player_metadata')
        if not player_metadata:
            return False
        # Only trigger when player reaches exactly 50 games (first time)
        return player_metadata.games_played == 50

    @staticmethod
    def check_ai_easy_victory(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won against AI on Easy difficulty (1)"""
        ai_difficulty = kwargs.get('ai_difficulty')
        if ai_difficulty is None or game.winner != player:
            return False
        return ai_difficulty == Difficulty.EASY

    @staticmethod
    def check_ai_medium_victory(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won against AI on Medium difficulty (3)"""
        ai_difficulty = kwargs.get('ai_difficulty')
        if ai_difficulty is None or game.winner != player:
            return False
        return ai_difficulty == Difficulty.MEDIUM

    @staticmethod
    def check_ai_hard_victory(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won against AI on Hard difficulty (5)"""
        ai_difficulty = kwargs.get('ai_difficulty')
        if ai_difficulty is None or game.winner != player:
            return False
        return ai_difficulty == Difficulty.HARD

    @staticmethod
    def check_ai_very_hard_victory(game: Game, player: Player, **kwargs) -> bool:
        """Check if player won against AI on Very Hard difficulty (8)"""
        ai_difficulty = kwargs.get('ai_difficulty')
        if ai_difficulty is None or game.winner != player:
            return False
        return ai_difficulty == Difficulty.VERY_HARD

    # Helper methods

    @staticmethod
    def _has_center_column_piece(board: Board, player: Player) -> bool:
        """
        Check if player has a piece in the center column (column 3)

        Args:
            board: The game board
            player: The player to check

        Returns:
            True if player has a piece in center column
        """
        matrix = board.as_matrix()
        center_col = 3

        for row in range(6):
            if matrix[row][center_col] == (1 if player == Player.PLAYER_1 else 2):
                return True

        return False

    @staticmethod
    def _has_three_in_row(board: Board, player: Player) -> bool:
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


# Registry mapping achievement IDs to their checker functions
ACHIEVEMENT_CHECKERS: Dict[str, Callable] = {
    # Binary achievements
    "first_win": AchievementChecker.check_first_win,
    "perfect_game": AchievementChecker.check_perfect_game,
    "speed_demon": AchievementChecker.check_speed_demon,
    "close_call": AchievementChecker.check_close_call,
    "comeback_victory": AchievementChecker.check_comeback_victory,
    "center_control": AchievementChecker.check_center_control,
    "flawless_victory": AchievementChecker.check_flawless_victory,
    "draw_master": AchievementChecker.check_draw_master,
    "ai_easy_victory": AchievementChecker.check_ai_easy_victory,
    "ai_medium_victory": AchievementChecker.check_ai_medium_victory,
    "ai_hard_victory": AchievementChecker.check_ai_hard_victory,
    "ai_very_hard_victory": AchievementChecker.check_ai_very_hard_victory,

    # Cumulative achievements
    "games_win_5": AchievementChecker.check_games_win_5,
    "games_win_10": AchievementChecker.check_games_win_10,
    "games_win_25": AchievementChecker.check_games_win_25,
    "games_win_50": AchievementChecker.check_games_win_50,
    "games_played_10": AchievementChecker.check_games_played_10,
    "games_played_25": AchievementChecker.check_games_played_25,
    "games_played_50": AchievementChecker.check_games_played_50,
}
