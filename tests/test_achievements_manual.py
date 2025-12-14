"""
Manual Achievement Testing Script

This script simulates a game and tests achievement calculation without RabbitMQ.
Run the FastAPI server first: python backend/main.py

Usage:
    python test_achievements_manual.py
"""
import requests
import time
import json

BASE_URL = "http://localhost:8000"


def create_game():
    """Create a new game"""
    response = requests.post(f"{BASE_URL}/games/", json={
        "player_1_id": "test-player-1",
        "player_2_id": "test-player-2",
        "player_1_name": "Alice",
        "player_2_name": "Bob"
    })
    response.raise_for_status()
    return response.json()


def make_move(game_id, column):
    """Make a move in the game"""
    response = requests.post(f"{BASE_URL}/games/{game_id}/move", json={
        "column": column
    })
    response.raise_for_status()
    return response.json()


def test_perfect_game():
    """Test perfect game achievement (win in 7 moves)"""
    print("\n" + "="*60)
    print("Test 1: Perfect Game Achievement (Win in 7 moves)")
    print("="*60)

    game = create_game()
    game_id = game["game_id"]
    print(f"Game created: {game_id}")
    print(f"Players: {game.get('player_1_name', 'P1')} vs {game.get('player_2_name', 'P2')}")

    # Moves that result in a win in 7 moves (column 3 vertical)
    moves = [3, 2, 3, 2, 3, 2, 3]
    print(f"\nPlaying moves: {moves}")

    for i, col in enumerate(moves):
        state = make_move(game_id, col)
        print(f"Move {i+1}: Column {col} -> ", end="")

        if state.get("winner"):
            print(f"WINNER! Player {state['winner']}")
            print(f"Total moves: {state.get('move_count', 0)}")
            break
        elif state.get("is_draw"):
            print("DRAW!")
            break
        else:
            print(f"Current player: {state.get('current_player', 0)}")

    print("\n✓ Perfect Game achievement should be triggered!")
    print("  Expected achievements: first_win, perfect_game, speed_demon, center_control")
    print(f"\nGame ID: {game_id}")
    return game_id


def test_comeback_victory():
    """Test comeback victory achievement"""
    print("\n" + "="*60)
    print("Test 2: Comeback Victory Achievement (Late game win)")
    print("="*60)

    game = create_game()
    game_id = game["game_id"]
    print(f"Game created: {game_id}")

    # Play many moves before winning (to simulate comeback)
    # Fill columns strategically to avoid early win
    moves = [
        0, 1, 0, 1, 0, 1,  # Fill cols 0 and 1 alternating
        2, 3, 2, 3, 2, 3,  # Fill cols 2 and 3 alternating
        4, 5, 4, 5, 4, 5,  # Fill cols 4 and 5 alternating
        6, 6, 6, 6,        # Start col 6
        0, 1, 2, 3, 4, 5,  # Fill top row
        6, 6, 6            # Win in col 6
    ]

    print(f"\nPlaying {len(moves)} moves to simulate comeback...")

    for i, col in enumerate(moves):
        try:
            state = make_move(game_id, col)

            if state.get("winner"):
                print(f"\nMove {i+1}: Column {col} -> WINNER! Player {state['winner']}")
                print(f"Total moves: {state.get('move_count', 0)}")
                break
            elif state.get("is_draw"):
                print(f"\nMove {i+1}: DRAW!")
                break
        except requests.HTTPException as e:
            print(f"Move {i+1}: Column {col} failed (column full?)")
            continue

    if state.get('move_count', 0) >= 32:
        print("\n✓ Comeback Victory achievement should be triggered!")
        print("  Expected achievements: first_win, comeback_victory, close_call")

    print(f"\nGame ID: {game_id}")
    return game_id


def test_achievements_in_game_service():
    """Test achievement calculation directly in game service"""
    print("\n" + "="*60)
    print("Test 3: Direct Achievement Service Test")
    print("="*60)

    from backend.repositories.implementations.in_memory_achievement_repository import InMemoryAchievementRepository
    from backend.services.implementations.achievement_service_impl import AchievementServiceImpl
    from connect4_game import Game, Player

    repo = InMemoryAchievementRepository()
    service = AchievementServiceImpl(repo)
    game = Game(game_id="direct-test")
    game.set_players("player1", "player2", "Alice", "Bob")

    # Quick win
    moves = [3, 2, 3, 2, 3, 2, 3]
    for col in moves:
        if not game.is_finished():
            game.apply_move(col)

    unlocks = service.calculate_unlocks(game)

    print(f"\nGame finished! Winner: {game.winner.name if game.winner else 'None'}")
    print(f"Move count: {game.move_count}")
    print(f"\nAchievements unlocked: {len(unlocks)}")

    for unlock in unlocks:
        achievement = unlock.to_dict()
        print(f"\n  - {achievement['achievementName']} ({achievement['achievementId']})")
        print(f"    Player: {achievement['playerId']}")
        print(f"    Timestamp: {achievement['timestamp']}")
        print(f"    Metadata: {json.dumps(achievement['metadata'], indent=6)}")

    return unlocks


def main():
    print("="*60)
    print("Connect 4 Achievement System - Manual Test")
    print("="*60)
    print("\nMake sure the FastAPI server is running:")
    print("  python backend/main.py")
    print("\nOR for full platform integration:")
    print("  python backend/run_with_platform.py")

    input("\nPress Enter to start tests...")

    try:
        # Test direct achievement calculation (no server needed)
        print("\n" + "="*60)
        print("PART 1: Testing Achievement Service Directly")
        print("="*60)
        test_achievements_in_game_service()

        # Test via REST API (server needed)
        print("\n" + "="*60)
        print("PART 2: Testing via REST API")
        print("="*60)

        # Check if server is running
        try:
            response = requests.get(f"{BASE_URL}/games/")
            print(f"✓ Server is running at {BASE_URL}")
        except requests.ConnectionError:
            print(f"✗ Server not running at {BASE_URL}")
            print("  Start server with: python backend/main.py")
            return

        test_perfect_game()
        time.sleep(1)

        test_comeback_victory()

        print("\n" + "="*60)
        print("All manual tests completed!")
        print("="*60)
        print("\nNote: When using run_with_platform.py, achievements are")
        print("automatically sent to platform-core via GAME_ENDED message.")

    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
    except Exception as e:
        print(f"\n\nError during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
