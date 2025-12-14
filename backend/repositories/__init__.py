"""Data Access Layer - Repository pattern implementation.

Repositories provide an abstraction layer between the business logic and data persistence.
They handle CRUD operations and querying without exposing the underlying storage mechanism.

Benefits:
- Separation of concerns (business logic vs data access)
- Easy to test (mock repositories)
- Easy to swap storage (in-memory → Redis → PostgreSQL)
- Consistent data access interface
"""

from .interfaces.game_repository import IGameRepository
from .implementations.in_memory_game_repository import InMemoryGameRepository
from .exceptions import (
    RepositoryError,
    GameNotFoundError,
    GameAlreadyExistsError,
    InvalidGameStateError
)

__all__ = [
    # Interfaces
    "IGameRepository",
    # Implementations
    "InMemoryGameRepository",
    # Exceptions
    "RepositoryError",
    "GameNotFoundError",
    "GameAlreadyExistsError",
    "InvalidGameStateError",
]
