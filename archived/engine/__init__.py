"""
Legacy engine package.

This module contains the original unoptimised game and board classes as
well as a very simple AI.  It has been archived because the project
now uses the optimised implementations found in the ``connect4_game``
and ``connect4_ai`` packages.  These files are retained for reference
only and are no longer imported by the application.
"""

from .board import Board, Player  # noqa: F401
from .game import Game            # noqa: F401

__all__ = ["Board", "Player", "Game"]