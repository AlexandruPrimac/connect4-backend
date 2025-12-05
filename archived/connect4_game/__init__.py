"""
Legacy Connect4 game package.

This package contains the original (non-optimised) Board and Game
classes.  These implementations have been superseded by the
optimised versions in the top‑level ``connect4_game`` package and
remain here solely for historical reference.
"""

from .board import Board, Player  # noqa: F401
from .game import Game            # noqa: F401

__all__ = ["Board", "Player", "Game"]