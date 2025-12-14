"""Repository implementations - concrete data access strategies.

This module contains actual implementations of repository interfaces.
Each implementation uses a specific storage mechanism.
"""

from .in_memory_game_repository import InMemoryGameRepository

__all__ = ["InMemoryGameRepository"]
