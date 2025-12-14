"""Repository interfaces - abstract contracts for data access.

Using Protocol (PEP 544) for structural subtyping (duck typing with type checking).
This allows any class implementing these methods to satisfy the interface.
"""

from .game_repository import IGameRepository

__all__ = ["IGameRepository"]
