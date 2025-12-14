"""
Unit tests for Achievement Service

Run with: python -m pytest backend/services/test_achievement_service.py -v
"""
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from connect4_game import Game
from connect4_game.board_optimised import Player
from backend.repositories.implementations.in_memory_achievement_repository import InMemoryAchievementRepository
from backend.services.implementations.achievement_service_impl import AchievementServiceImpl


def test_achievement_service_initialization():
    """Test that achievement service initializes correctly"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    assert service is not None
    assert len(service.list_all_achievements()) > 0


def test_first_win_achievement():
    """Test that first win achievement is awarded"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-1")
    game.set_players("player1", "player2", "Alice", "Bob")

    # Simulate a quick win for player 1
    # Column moves: [3, 2, 3, 2, 3, 2, 3]
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    # Calculate achievements
    achievements = service.calculate_unlocks(game)

    # Should have at least first_win achievement
    achievement_ids = [a["achievementId"] for a in achievements]
    assert "first_win" in achievement_ids

    # Find the first_win achievement
    first_win = next(a for a in achievements if a["achievementId"] == "first_win")
    assert first_win["playerId"] == "player1"  # Player 1 won
    assert "timestamp" in first_win


def test_perfect_game_achievement():
    """Test perfect game achievement (win in 7 moves or less)"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-2")
    game.set_players("player1", "player2", "Alice", "Bob")

    # Simulate a perfect win in 7 moves
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    achievements = service.calculate_unlocks(game)
    achievement_ids = [a["achievementId"] for a in achievements]

    assert "perfect_game" in achievement_ids
    assert game.move_count <= 7


def test_draw_achievement():
    """Test draw master achievement"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-3")
    game.set_players("player1", "player2", "Alice", "Bob")

    # Simulate a draw by filling the board without winning
    # This is a known draw pattern
    draw_moves = [
        0, 1, 0, 1, 0, 1,  # Col 0 and 1 alternating
        2, 3, 2, 3, 2, 3,  # Col 2 and 3 alternating
        4, 5, 4, 5, 4, 5,  # Col 4 and 5 alternating
        6, 6, 6, 6, 6, 6,  # Col 6 filled
        1, 0, 1, 0, 1, 0,  # Fill remaining in 0 and 1
        3, 2, 3, 2, 3, 2,  # Fill remaining in 2 and 3
        5, 4, 5, 4, 5, 4   # Fill remaining in 4 and 5
    ]

    for col in draw_moves[:42]:  # Board has 42 spaces
        if not game.is_finished():
            try:
                game.apply_move(col)
            except ValueError:
                # Column might be full, skip
                continue

    # Only test if we actually got a draw
    if game.is_draw:
        achievements = service.calculate_unlocks(game)
        achievement_ids = [a["achievementId"] for a in achievements]
        assert "draw_master" in achievement_ids

        # Both players should get draw achievement
        draw_achievements = [a for a in achievements if a["achievementId"] == "draw_master"]
        player_ids = [a["playerId"] for a in draw_achievements]
        assert "player1" in player_ids
        assert "player2" in player_ids


def test_center_control_achievement():
    """Test center control achievement"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-4")
    game.set_players("player1", "player2", "Alice", "Bob")

    # Win with center column (column 3)
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    achievements = service.calculate_unlocks(game)
    achievement_ids = [a["achievementId"] for a in achievements]

    assert "center_control" in achievement_ids


def test_close_call_achievement():
    """Test close call achievement (40+ moves)"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-5")
    game.set_players("player1", "player2", "Alice", "Bob")

    # Manually set move count to simulate a long game
    game.move_count = 40
    game.winner = Player.PLAYER_1

    achievements = service.calculate_unlocks(game)
    achievement_ids = [a["achievementId"] for a in achievements]

    assert "close_call" in achievement_ids
    # Both players should get this achievement
    close_call_achievements = [a for a in achievements if a["achievementId"] == "close_call"]
    assert len(close_call_achievements) == 2


def test_ai_easy_victory_achievement():
    """Test AI Easy victory achievement"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-ai-1")
    game.set_players("player1", "ai-player", "Alice", "AI")
    game.ai_difficulty = 1  # Easy difficulty

    # Simulate a quick win for player 1
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    achievements = service.calculate_unlocks(game)
    achievement_ids = [a["achievementId"] for a in achievements]

    assert "ai_easy_victory" in achievement_ids

    # Find the ai_easy_victory achievement
    ai_achievement = next(a for a in achievements if a["achievementId"] == "ai_easy_victory")
    assert ai_achievement["playerId"] == "player1"
    assert ai_achievement["metadata"]["ai_difficulty"] == 1
    assert ai_achievement["metadata"]["difficulty_name"] == "EASY"


def test_ai_medium_victory_achievement():
    """Test AI Medium victory achievement"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-ai-2")
    game.set_players("player1", "ai-player", "Alice", "AI")
    game.ai_difficulty = 3  # Medium difficulty

    # Simulate a win for player 1
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    achievements = service.calculate_unlocks(game)
    achievement_ids = [a["achievementId"] for a in achievements]

    assert "ai_medium_victory" in achievement_ids

    ai_achievement = next(a for a in achievements if a["achievementId"] == "ai_medium_victory")
    assert ai_achievement["metadata"]["ai_difficulty"] == 3
    assert ai_achievement["metadata"]["difficulty_name"] == "MEDIUM"


def test_ai_hard_victory_achievement():
    """Test AI Hard victory achievement"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-ai-3")
    game.set_players("player1", "ai-player", "Alice", "AI")
    game.ai_difficulty = 5  # Hard difficulty

    # Simulate a win for player 1
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    achievements = service.calculate_unlocks(game)
    achievement_ids = [a["achievementId"] for a in achievements]

    assert "ai_hard_victory" in achievement_ids

    ai_achievement = next(a for a in achievements if a["achievementId"] == "ai_hard_victory")
    assert ai_achievement["metadata"]["ai_difficulty"] == 5
    assert ai_achievement["metadata"]["difficulty_name"] == "HARD"


def test_ai_very_hard_victory_achievement():
    """Test AI Very Hard victory achievement"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-ai-4")
    game.set_players("player1", "ai-player", "Alice", "AI")
    game.ai_difficulty = 8  # Very Hard difficulty

    # Simulate a win for player 1
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    achievements = service.calculate_unlocks(game)
    achievement_ids = [a["achievementId"] for a in achievements]

    assert "ai_very_hard_victory" in achievement_ids

    ai_achievement = next(a for a in achievements if a["achievementId"] == "ai_very_hard_victory")
    assert ai_achievement["metadata"]["ai_difficulty"] == 8
    assert ai_achievement["metadata"]["difficulty_name"] == "VERY_HARD"


def test_no_ai_achievement_for_wrong_difficulty():
    """Test that AI achievements are not awarded for non-matching difficulties"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-ai-5")
    game.set_players("player1", "ai-player", "Alice", "AI")
    game.ai_difficulty = 2  # Not an exact match for any achievement

    # Simulate a win for player 1
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    achievements = service.calculate_unlocks(game)
    achievement_ids = [a["achievementId"] for a in achievements]

    # Should not get any AI-specific achievements
    assert "ai_easy_victory" not in achievement_ids
    assert "ai_medium_victory" not in achievement_ids
    assert "ai_hard_victory" not in achievement_ids
    assert "ai_very_hard_victory" not in achievement_ids

    # But should still get first_win and other achievements
    assert "first_win" in achievement_ids


def test_no_achievements_for_unfinished_game():
    """Test that no achievements are awarded for unfinished games"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-6")
    game.set_players("player1", "player2", "Alice", "Bob")

    # Make just one move
    game.apply_move(3)

    achievements = service.calculate_unlocks(game)
    assert len(achievements) == 0


def test_achievement_metadata():
    """Test that achievements have proper metadata"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="test-game-7")
    game.set_players("player1", "player2", "Alice", "Bob")

    # Quick win
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    achievements = service.calculate_unlocks(game)

    for achievement in achievements:
        # Check required fields
        assert "achievementId" in achievement
        assert "achievementName" in achievement
        assert "playerId" in achievement
        assert "timestamp" in achievement
        assert "metadata" in achievement

        # Check timestamp format (ISO 8601 with Z)
        assert achievement["timestamp"].endswith("Z")
        assert "T" in achievement["timestamp"]


def test_get_achievement_info():
    """Test getting achievement information"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)

    info = service.get_achievement_info("first_win")
    assert info is not None
    assert info.achievement_id == "first_win"
    assert info.name == "First Victory"
    assert info.description is not None


def test_list_all_achievements():
    """Test listing all available achievements"""
    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)

    all_achievements = service.list_all_achievements()
    assert len(all_achievements) > 0
    assert all(hasattr(a, 'achievement_id') for a in all_achievements)
    assert all(hasattr(a, 'name') for a in all_achievements)


if __name__ == "__main__":
    # Run tests manually
    print("Running Achievement Service Tests...")

    test_achievement_service_initialization()
    print("[PASS] Initialization test passed")

    test_first_win_achievement()
    print("[PASS] First win test passed")

    test_perfect_game_achievement()
    print("[PASS] Perfect game test passed")

    test_center_control_achievement()
    print("[PASS] Center control test passed")

    test_close_call_achievement()
    print("[PASS] Close call test passed")

    test_ai_easy_victory_achievement()
    print("[PASS] AI Easy victory test passed")

    test_ai_medium_victory_achievement()
    print("[PASS] AI Medium victory test passed")

    test_ai_hard_victory_achievement()
    print("[PASS] AI Hard victory test passed")

    test_ai_very_hard_victory_achievement()
    print("[PASS] AI Very Hard victory test passed")

    test_no_ai_achievement_for_wrong_difficulty()
    print("[PASS] No AI achievement for wrong difficulty test passed")

    test_no_achievements_for_unfinished_game()
    print("[PASS] Unfinished game test passed")

    test_achievement_metadata()
    print("[PASS] Achievement metadata test passed")

    test_get_achievement_info()
    print("[PASS] Get achievement info test passed")

    test_list_all_achievements()
    print("[PASS] List all achievements test passed")

    print("\n[SUCCESS] All tests passed!")
