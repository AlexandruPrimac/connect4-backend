"""
Connect4 Game package
This package contains the core game logic for Connect Four, including the
Board and Game classes used throughout the AI and dataset generation
modules.  These classes are adapted from the legacy Connect Four
implementation provided in the project assignment.

The Board class encapsulates a 6x7 grid (by default) and provides
methods for dropping pieces, querying valid moves, detecting wins and
draws, and serialising the state for logging or API responses.  The
Game class wraps a Board instance and manages turn ordering, player
identities, and event emission hooks for integration with the wider
platform.  Games can be reset and serialised to dictionaries to
support stateless interfaces such as HTTP APIs.

Usage:

    from connect4_game import Board, Player, Game

    game = Game()
    game.set_players("alice", "bob")
    while not game.is_finished():
        valid_moves = game.get_valid_moves()
        # choose a move somehow ...
        game.apply_move(choice)
    if game.winner is not None:
        print(f"Winner: {game.winner}")
    elif game.is_draw:
        print("Draw!")

"""

"""
Optimised Connect4 game package.

This package exposes the high performance bitboard implementation of
Connect Four.  It re-exports the optimised classes for the board and
game so that ``from connect4_game import Board, Player, Game`` will
automatically use the best available versions.  The legacy
implementations have been moved to ``archived.connect4_game``.
"""

# Import the bitboard-based optimised classes by default.  Player is
# re-exported from ``board_optimised`` for consistency with the rest
# of the codebase.
from .board_optimised import BoardOptimised as Board, Player  # noqa: F401
from .game_optimised import GameOptimised as Game            # noqa: F401

__all__ = ["Board", "Player", "Game"]