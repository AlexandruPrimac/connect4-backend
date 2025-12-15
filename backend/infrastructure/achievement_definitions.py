"""
Achievement Definitions for Connect 4 Game

This module defines all available achievements, their properties, and difficulty mappings.

Part of Infrastructure layer - static configuration data.
"""
from typing import Dict
from backend.domain.achievement import AchievementDefinition


class Difficulty:
    """AI difficulty level mappings"""
    EASY = 1
    MEDIUM = 3
    HARD = 5
    VERY_HARD = 8

    @staticmethod
    def get_difficulty_name(difficulty_level: int) -> str:
        """Get the difficulty name for a given level"""
        if difficulty_level == Difficulty.EASY:
            return "EASY"
        elif difficulty_level == Difficulty.MEDIUM:
            return "MEDIUM"
        elif difficulty_level == Difficulty.HARD:
            return "HARD"
        elif difficulty_level == Difficulty.VERY_HARD:
            return "VERY_HARD"
        return "UNKNOWN"

    @staticmethod
    def from_name(difficulty_name: str) -> int:
        """Convert difficulty name to numeric level"""
        difficulty_map = {
            "EASY": Difficulty.EASY,
            "MEDIUM": Difficulty.MEDIUM,
            "HARD": Difficulty.HARD,
            "VERY_HARD": Difficulty.VERY_HARD,
        }
        return difficulty_map.get(difficulty_name, Difficulty.MEDIUM)


# All achievement definitions
ACHIEVEMENTS: Dict[str, AchievementDefinition] = {
    # Binary - Milestone achievements
    "first_win": AchievementDefinition(
        achievement_id="first_win",
        name="First Victory",
        description="Win your first game",
        achievement_type="binary",
        category="milestone",
        target_value=None,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/trophy_1f3c6.png",
        points=10
    ),

    # Cumulative - Win milestones
    "games_win_5": AchievementDefinition(
        achievement_id="games_win_5",
        name="Winner",
        description="Win 5 games",
        achievement_type="cumulative",
        category="milestone",
        target_value=5,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/medal_1f3c5.png",
        points=25
    ),
    "games_win_10": AchievementDefinition(
        achievement_id="games_win_10",
        name="Veteran",
        description="Win 10 games",
        achievement_type="cumulative",
        category="milestone",
        target_value=10,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/military-medal_1f396-fe0f.png",
        points=50
    ),
    "games_win_25": AchievementDefinition(
        achievement_id="games_win_25",
        name="Champion",
        description="Win 25 games",
        achievement_type="cumulative",
        category="milestone",
        target_value=25,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/crown_1f451.png",
        points=100
    ),
    "games_win_50": AchievementDefinition(
        achievement_id="games_win_50",
        name="Legend",
        description="Win 50 games",
        achievement_type="cumulative",
        category="milestone",
        target_value=50,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/gem-stone_1f48e.png",
        points=200
    ),

    # Cumulative - Games played milestones
    "games_played_10": AchievementDefinition(
        achievement_id="games_played_10",
        name="Experienced",
        description="Play 10 games",
        achievement_type="cumulative",
        category="participation",
        target_value=10,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/video-game_1f3ae.png",
        points=20
    ),
    "games_played_25": AchievementDefinition(
        achievement_id="games_played_25",
        name="Regular",
        description="Play 25 games",
        achievement_type="cumulative",
        category="participation",
        target_value=25,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/joystick_1f579-fe0f.png",
        points=40
    ),
    "games_played_50": AchievementDefinition(
        achievement_id="games_played_50",
        name="Dedicated",
        description="Play 50 games",
        achievement_type="cumulative",
        category="participation",
        target_value=50,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/fire_1f525.png",
        points=75
    ),

    # Binary - Skill achievements
    "perfect_game": AchievementDefinition(
        achievement_id="perfect_game",
        name="Perfect Game",
        description="Win in exactly 7 moves",
        achievement_type="binary",
        category="skill",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/sparkles_2728.png",
        points=50
    ),
    "speed_demon": AchievementDefinition(
        achievement_id="speed_demon",
        name="Speed Demon",
        description="Win in 10 moves or less",
        achievement_type="binary",
        category="skill",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/high-voltage_26a1.png",
        points=30
    ),
    "comeback_victory": AchievementDefinition(
        achievement_id="comeback_victory",
        name="Comeback Victory",
        description="Win after the board is more than 75% full",
        achievement_type="binary",
        category="skill",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/flexed-biceps_1f4aa.png",
        points=40
    ),

    # Binary - Strategy achievements
    "center_control": AchievementDefinition(
        achievement_id="center_control",
        name="Center Control",
        description="Win by controlling center column",
        achievement_type="binary",
        category="strategy",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/bullseye_1f3af.png",
        points=20
    ),

    # Binary - Domination achievements
    "flawless_victory": AchievementDefinition(
        achievement_id="flawless_victory",
        name="Flawless Victory",
        description="Win without opponent getting three in a row",
        achievement_type="binary",
        category="domination",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/star_2b50.png",
        points=60
    ),

    # Binary - Endurance achievements
    "close_call": AchievementDefinition(
        achievement_id="close_call",
        name="Close Call",
        description="Complete a game with 40 or more moves",
        achievement_type="binary",
        category="endurance",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/hourglass-done_231b.png",
        points=25
    ),

    # Binary - Defense achievements
    "draw_master": AchievementDefinition(
        achievement_id="draw_master",
        name="Draw Master",
        description="Force a draw in a game",
        achievement_type="binary",
        category="defense",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/handshake_1f91d.png",
        points=30
    ),

    # Binary - AI difficulty achievements
    "ai_easy_victory": AchievementDefinition(
        achievement_id="ai_easy_victory",
        name="Easy Start",
        description="Win against AI on Easy difficulty (level 1)",
        achievement_type="binary",
        category="ai_challenge",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/chequered-flag_1f3c1.png",
        points=15
    ),
    "ai_medium_victory": AchievementDefinition(
        achievement_id="ai_medium_victory",
        name="AI Conqueror",
        description="Win against AI on Medium difficulty (level 3)",
        achievement_type="binary",
        category="ai_challenge",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/crossed-swords_2694-fe0f.png",
        points=40
    ),
    "ai_hard_victory": AchievementDefinition(
        achievement_id="ai_hard_victory",
        name="Skilled Player",
        description="Win against AI on Hard difficulty (level 5)",
        achievement_type="binary",
        category="ai_challenge",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/shield_1f6e1-fe0f.png",
        points=75
    ),
    "ai_very_hard_victory": AchievementDefinition(
        achievement_id="ai_very_hard_victory",
        name="Master of Connect 4",
        description="Win against AI on Very Hard difficulty (level 8)",
        achievement_type="binary",
        category="ai_challenge",
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/glowing-star_1f31f.png",
        points=150
    ),
    "diagonal_wins_10": AchievementDefinition(
        achievement_id="diagonal_wins_10",
        name="Diagonal Specialist",
        description="Win 10 games using a diagonal connect four",
        achievement_type="cumulative",
        category="strategy",
        target_value=10,
        icon_url="https://em-content.zobj.net/thumbs/160/twitter/376/straight-ruler_1f4cf.png",
        points=70
    ),
}
