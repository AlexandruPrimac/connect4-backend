"""IGameRepository interface - contract for game data access.

Using Protocol for structural subtyping (PEP 544).
Any class implementing these methods satisfies this interface.

Follows Repository pattern:
- Abstract away storage details
- Provide collection-like interface
- Enable easy testing with mocks
- Support multiple implementations (in-memory, Redis, PostgreSQL, etc.)
"""
from typing import Protocol, Optional, List
from backend.domain import GameState


class IGameRepository(Protocol):
    """Repository interface for game persistence and retrieval.

    This interface defines all operations for managing game state persistence.
    Implementations can use any storage mechanism (in-memory, database, cache, etc.).

    Design principles:
    - Interface Segregation: Only game-related operations
    - Dependency Inversion: Business logic depends on this abstraction
    - Single Responsibility: Only data access, no business logic
    """

    def save(self, game: GameState) -> GameState:
        """Save or update a game.

        If game_id exists, updates the existing game.
        If game_id doesn't exist, creates a new game.

        Args:
            game: GameState to persist

        Returns:
            The saved GameState

        Raises:
            InvalidGameStateError: If game state is invalid
            RepositoryError: If save operation fails
        """
        ...

    def get_by_id(self, game_id: str) -> GameState:
        """Retrieve a game by its ID.

        Args:
            game_id: Unique identifier of the game

        Returns:
            GameState with the given ID

        Raises:
            GameNotFoundError: If game_id doesn't exist
            RepositoryError: If retrieval fails
        """
        ...

    def get_by_id_or_none(self, game_id: str) -> Optional[GameState]:
        """Retrieve a game by its ID, returning None if not found.

        Non-throwing variant of get_by_id for cases where absence is expected.

        Args:
            game_id: Unique identifier of the game

        Returns:
            GameState if found, None otherwise

        Raises:
            RepositoryError: If retrieval fails (not for missing games)
        """
        ...

    def exists(self, game_id: str) -> bool:
        """Check if a game exists.

        Args:
            game_id: Unique identifier to check

        Returns:
            True if game exists, False otherwise

        Raises:
            RepositoryError: If check operation fails
        """
        ...

    def delete(self, game_id: str) -> bool:
        """Delete a game from the repository.

        Args:
            game_id: Unique identifier of game to delete

        Returns:
            True if game was deleted, False if game didn't exist

        Raises:
            RepositoryError: If delete operation fails
        """
        ...

    def get_all(self) -> List[GameState]:
        """Retrieve all games.

        Returns:
            List of all GameState objects (empty list if none exist)

        Raises:
            RepositoryError: If retrieval fails

        Note:
            For production with large datasets, consider pagination.
            This method is suitable for in-memory storage or small datasets.
        """
        ...

    def get_active_games(self) -> List[GameState]:
        """Retrieve all active (in-progress or not started) games.

        Returns:
            List of GameState objects that are currently playable

        Raises:
            RepositoryError: If retrieval fails
        """
        ...

    def get_completed_games(self) -> List[GameState]:
        """Retrieve all completed games.

        Returns:
            List of GameState objects that have finished

        Raises:
            RepositoryError: If retrieval fails
        """
        ...

    def get_games_by_player(self, player_id: str) -> List[GameState]:
        """Retrieve all games involving a specific player.

        Args:
            player_id: Player identifier to search for

        Returns:
            List of GameState objects where player is participant

        Raises:
            RepositoryError: If retrieval fails
        """
        ...

    def count(self) -> int:
        """Get total number of games in repository.

        Returns:
            Count of all games

        Raises:
            RepositoryError: If count operation fails
        """
        ...

    def count_active(self) -> int:
        """Get count of active games.

        Returns:
            Count of games that are currently playable

        Raises:
            RepositoryError: If count operation fails
        """
        ...

    def clear(self) -> int:
        """Remove all games from repository.

        WARNING: This is a destructive operation. Use with caution.
        Primarily for testing or administrative cleanup.

        Returns:
            Number of games that were removed

        Raises:
            RepositoryError: If clear operation fails
        """
        ...
