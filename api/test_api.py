import requests
import json

BASE = "http://127.0.0.1:8000"

# Difficulties to test: add/remove as you want
#DIFFICULTIES = [1, 3, 6, 8]
DIFFICULTIES = [1, 3, 6]

def print_header(title: str):
    print("\n" + "=" * 60)
    print(f"=== {title} ===")
    print("=" * 60)


def send(endpoint: str, payload: dict, difficulty: int):
    """Send request and print formatted result."""
    url = f"{BASE}{endpoint}?difficulty={difficulty}"
    try:
        r = requests.post(url, json=payload, timeout=3)
        print(f"[{endpoint}?difficulty={difficulty}] Status: {r.status_code}")
        print("Response:", r.json())
        return r.status_code, r.json()
    except Exception as exc:
        print(f"ERROR calling {endpoint}: {exc}")
        return None, None


def run_tests_for_difficulty(diff: int):
    print_header(f"TESTING DIFFICULTY {diff}")

    # ------------------------------------------------------------
    # 1. Basic test position (midgame)
    # ------------------------------------------------------------
    board1 = {
        "board": [
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,0,2,0,0,0,0],
            [0,0,2,1,0,0,0],
            [1,1,2,1,0,0,0],
            [2,1,1,2,0,0,0]
        ],
        "player_to_move": 2
    }
    print_header("TEST 1: Midgame board")
    send("/policy", board1, diff)
    send("/win-prob", board1, diff)

    # ------------------------------------------------------------
    # 2. Position where player 1 is one move from winning
    # ------------------------------------------------------------
    board2 = {
        "board": [
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,1,1,1,0,0,0],
            [2,2,2,0,0,0,0],
            [1,2,1,2,0,0,0]
        ],
        "player_to_move": 1
    }
    print_header("TEST 2: Player 1 immediate win threat")
    send("/policy", board2, diff)
    send("/win-prob", board2, diff)

    # ------------------------------------------------------------
    # 3. Player 2 winning position
    # ------------------------------------------------------------
    board3 = {
        "board": [
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,0,0,2,0,0,0],
            [0,0,1,2,0,0,0],
            [1,2,1,1,0,0,0],
            [2,1,2,2,0,0,0]
        ],
        "player_to_move": 1
    }
    print_header("TEST 3: Player 2 winning position")
    send("/policy", board3, diff)
    send("/win-prob", board3, diff)

    # ------------------------------------------------------------
    # 4. Empty board
    # ------------------------------------------------------------
    board4 = {
        "board": [[0]*7 for _ in range(6)],
        "player_to_move": 1
    }
    print_header("TEST 4: Empty board")
    send("/policy", board4, diff)
    send("/win-prob", board4, diff)

    # ------------------------------------------------------------
    # 5. Illegal board size
    # ------------------------------------------------------------
    bad1 = {
        "board": [[0]*7 for _ in range(5)],  # only 5 rows
        "player_to_move": 1
    }
    print_header("TEST 5: Illegal board (wrong number of rows)")
    send("/policy", bad1, diff)

    # ------------------------------------------------------------
    # 6. Illegal cell
    # ------------------------------------------------------------
    bad2 = {
        "board": [
            [0,0,0,0,0,0,0],
            [0,0,0,0,0,0,0],
            [0,0,9,0,0,0,0],   # illegal 9
            [0,0,2,1,0,0,0],
            [1,1,2,1,0,0,0],
            [2,1,1,2,0,0,0]
        ],
        "player_to_move": 1
    }
    print_header("TEST 6: Illegal board (invalid cell)")
    send("/policy", bad2, diff)

    # ------------------------------------------------------------
    # 7. Illegal player
    # ------------------------------------------------------------
    bad3 = {
        "board": board1["board"],
        "player_to_move": 5
    }
    print_header("TEST 7: Illegal player")
    send("/win-prob", bad3, diff)

    print_header(f"FINISHED TESTING DIFFICULTY {diff}")


def main():
    print_header("CONNECT4 ML API — MULTI-DIFFICULTY TEST SUITE")

    for diff in DIFFICULTIES:
        run_tests_for_difficulty(diff)

    print_header("ALL TESTS COMPLETE")


if __name__ == "__main__":
    main()
