"""
Test script to verify AI auto-play functionality.
"""
from connect4_game import Game
from backend.services.game_service import GameService
from backend.models import Player, MoveRequest

def test_ai_autoplay():
    """Test that AI automatically plays when it's their turn"""

    # Create a game with Player 2 as AI
    game = Game()

    # Create mock player metadata
    player1 = Player(
        player_id="human-123",
        player_name="Human Player",
        side="1",
        player_type="HUMAN"
    )

    player2 = Player(
        player_id="AI-456",
        player_name="AI (HARD)",
        side="2",
        player_type="AI"
    )

    game.set_players("human-123", "AI-456", "Human Player", "AI (HARD)")
    game.player_1_metadata = player1
    game.player_2_metadata = player2
    game.ai_difficulty = 5

    # Create game service and add game
    game_service = GameService()
    game_service.games[game.game_id] = game

    print(f"Initial state:")
    print(f"  Current player: {game.current_player.value}")
    print(f"  Move count: {game.move_count}")
    print(f"  Is current player AI: {game.is_current_player_ai()}")

    # Make a human move (column 3)
    print(f"\nHuman makes move in column 3...")
    game_service.apply_move(game.game_id, MoveRequest(column=3))

    print(f"\nAfter human move:")
    print(f"  Current player: {game.current_player.value}")
    print(f"  Move count: {game.move_count}")
    print(f"  Is current player AI: {game.is_current_player_ai()}")

    # Check that AI automatically played
    if game.move_count == 2:
        print(f"\n[SUCCESS] AI automatically played after human move")
        print(f"          Move count is now 2 (human + AI)")
    else:
        print(f"\n[FAILED] Move count is {game.move_count}, expected 2")

    # Verify it's back to human's turn
    if not game.is_current_player_ai():
        print(f"[SUCCESS] Current player is back to human")
    else:
        print(f"[FAILED] Current player is still AI")

    # Print board
    print(f"\nBoard state:")
    board = game.board.as_matrix()
    for row in board:
        print(f"  {row}")

if __name__ == "__main__":
    test_ai_autoplay()
