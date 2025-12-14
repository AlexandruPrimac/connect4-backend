"""In-memory implementation of IGameRepository.

Uses Python dictionary for storage with thread-safe operations.
Suitable for:
- Development and testing
- Single-server deployments
- Low to medium traffic
- Scenarios where persistence across restarts is not required

For production with multiple servers or persistence requirements,
consider Redis or PostgreSQL implementations.
"""
import logging
from threading import RLock
from typing import Dict, List, Optional
from copy import deepcopy

from backend.domain import GameState
from ..exceptions import (
    GameNotFoundError,
    GameAlreadyExistsError,
    InvalidGameStateError,
    RepositoryError
)

logger = logging.getLogger(__name__)


class InMemoryGameRepository:
    """Thread-safe in-memory repository for game state.

    Features:
    - Thread-safe operations using RLock
    - Deep copying to prevent external mutation
    - Efficient lookups with dictionary storage
    - Query methods for filtering games

    Thread Safety:
    All public methods are protected by a reentrant lock (RLock),
    ensuring safe concurrent access from multiple threads/coroutines.

    Storage:
    Games are stored in a dictionary: {game_id: GameState}
    Deep copies are returned to prevent external modification.
    """

    def __init__(self):
        """Initialize empty in-memory repository."""
        self._games: Dict[str, GameState] = {}
        self._lock = RLock()  # Reentrant lock for thread safety
        logger.info("InMemoryGameRepository initialized")

    # =========================================================================
    # CORE CRUD OPERATIONS
    # =========================================================================

    def save(self, game: GameState) -> GameState:
        """Save or update a game.

        Thread-safe operation with validation.

        Args:
            game: GameState to persist

        Returns:
            The saved GameState (deep copy)

        Raises:
            InvalidGameStateError: If game state is invalid
            RepositoryError: If save operation fails
        """
        if not game or not game.game_id:
            raise InvalidGameStateError(
                game_id=game.game_id if game else "unknown",
                reason="Game or game_id is None"
            )

        try:
            with self._lock:
                # Store deep copy to prevent external mutation
                self._games[game.game_id] = deepcopy(game)
                logger.debug(f"Saved game: {game.game_id}")
                return deepcopy(game)
        except Exception as e:
            logger.error(f"Failed to save game {game.game_id}: {e}")
            raise RepositoryError(f"Save operation failed: {e}", game_id=game.game_id)

    def get_by_id(self, game_id: str) -> GameState:
        """Retrieve a game by its ID.

        Args:
            game_id: Unique identifier of the game

        Returns:
            GameState with the given ID (deep copy)

        Raises:
            GameNotFoundError: If game_id doesn't exist
            RepositoryError: If retrieval fails
        """
        if not game_id:
            raise ValueError("game_id cannot be empty")

        try:
            with self._lock:
                if game_id not in self._games:
                    raise GameNotFoundError(game_id)

                # Return deep copy to prevent external mutation
                game = deepcopy(self._games[game_id])
                logger.debug(f"Retrieved game: {game_id}")
                return game
        except GameNotFoundError:
            raise  # Re-raise expected errors
        except Exception as e:
            logger.error(f"Failed to retrieve game {game_id}: {e}")
            raise RepositoryError(f"Get operation failed: {e}", game_id=game_id)

    def get_by_id_or_none(self, game_id: str) -> Optional[GameState]:
        """Retrieve a game by its ID, returning None if not found.

        Args:
            game_id: Unique identifier of the game

        Returns:
            GameState if found (deep copy), None otherwise

        Raises:
            RepositoryError: If retrieval fails
        """
        try:
            return self.get_by_id(game_id)
        except GameNotFoundError:
            return None

    def exists(self, game_id: str) -> bool:
        """Check if a game exists.

        Args:
            game_id: Unique identifier to check

        Returns:
            True if game exists, False otherwise

        Raises:
            RepositoryError: If check operation fails
        """
        if not game_id:
            return False

        try:
            with self._lock:
                return game_id in self._games
        except Exception as e:
            logger.error(f"Failed to check existence of game {game_id}: {e}")
            raise RepositoryError(f"Exists check failed: {e}", game_id=game_id)

    def delete(self, game_id: str) -> bool:
        """Delete a game from the repository.

        Args:
            game_id: Unique identifier of game to delete

        Returns:
            True if game was deleted, False if game didn't exist

        Raises:
            RepositoryError: If delete operation fails
        """
        if not game_id:
            return False

        try:
            with self._lock:
                if game_id in self._games:
                    del self._games[game_id]
                    logger.info(f"Deleted game: {game_id}")
                    return True
                else:
                    logger.debug(f"Game not found for deletion: {game_id}")
                    return False
        except Exception as e:
            logger.error(f"Failed to delete game {game_id}: {e}")
            raise RepositoryError(f"Delete operation failed: {e}", game_id=game_id)

    # =========================================================================
    # QUERY OPERATIONS
    # =========================================================================

    def get_all(self) -> List[GameState]:
        """Retrieve all games.

        Returns:
            List of all GameState objects (deep copies)

        Raises:
            RepositoryError: If retrieval fails
        """
        try:
            with self._lock:
                games = [deepcopy(game) for game in self._games.values()]
                logger.debug(f"Retrieved {len(games)} games")
                return games
        except Exception as e:
            logger.error(f"Failed to retrieve all games: {e}")
            raise RepositoryError(f"Get all operation failed: {e}")

    def get_active_games(self) -> List[GameState]:
        """Retrieve all active (in-progress or not started) games.

        Returns:
            List of GameState objects that are currently playable

        Raises:
            RepositoryError: If retrieval fails
        """
        try:
            with self._lock:
                active_games = [
                    deepcopy(game)
                    for game in self._games.values()
                    if game.is_active()
                ]
                logger.debug(f"Retrieved {len(active_games)} active games")
                return active_games
        except Exception as e:
            logger.error(f"Failed to retrieve active games: {e}")
            raise RepositoryError(f"Get active games failed: {e}")

    def get_completed_games(self) -> List[GameState]:
        """Retrieve all completed games.

        Returns:
            List of GameState objects that have finished

        Raises:
            RepositoryError: If retrieval fails
        """
        try:
            with self._lock:
                completed_games = [
                    deepcopy(game)
                    for game in self._games.values()
                    if game.is_finished()
                ]
                logger.debug(f"Retrieved {len(completed_games)} completed games")
                return completed_games
        except Exception as e:
            logger.error(f"Failed to retrieve completed games: {e}")
            raise RepositoryError(f"Get completed games failed: {e}")

    def get_games_by_player(self, player_id: str) -> List[GameState]:
        """Retrieve all games involving a specific player.

        Args:
            player_id: Player identifier to search for

        Returns:
            List of GameState objects where player is participant

        Raises:
            RepositoryError: If retrieval fails
        """
        if not player_id:
            return []

        try:
            with self._lock:
                player_games = [
                    deepcopy(game)
                    for game in self._games.values()
                    if game.player_1.player_id == player_id
                    or game.player_2.player_id == player_id
                ]
                logger.debug(f"Retrieved {len(player_games)} games for player {player_id}")
                return player_games
        except Exception as e:
            logger.error(f"Failed to retrieve games for player {player_id}: {e}")
            raise RepositoryError(f"Get games by player failed: {e}")

    # =========================================================================
    # AGGREGATE OPERATIONS
    # =========================================================================

    def count(self) -> int:
        """Get total number of games in repository.

        Returns:
            Count of all games

        Raises:
            RepositoryError: If count operation fails
        """
        try:
            with self._lock:
                return len(self._games)
        except Exception as e:
            logger.error(f"Failed to count games: {e}")
            raise RepositoryError(f"Count operation failed: {e}")

    def count_active(self) -> int:
        """Get count of active games.

        Returns:
            Count of games that are currently playable

        Raises:
            RepositoryError: If count operation fails
        """
        try:
            with self._lock:
                return sum(1 for game in self._games.values() if game.is_active())
        except Exception as e:
            logger.error(f"Failed to count active games: {e}")
            raise RepositoryError(f"Count active operation failed: {e}")

    # =========================================================================
    # ADMINISTRATIVE OPERATIONS
    # =========================================================================

    def clear(self) -> int:
        """Remove all games from repository.

        WARNING: Destructive operation. Use with caution.

        Returns:
            Number of games that were removed

        Raises:
            RepositoryError: If clear operation fails
        """
        try:
            with self._lock:
                count = len(self._games)
                self._games.clear()
                logger.warning(f"Cleared {count} games from repository")
                return count
        except Exception as e:
            logger.error(f"Failed to clear repository: {e}")
            raise RepositoryError(f"Clear operation failed: {e}")

    # =========================================================================
    # UTILITY METHODS
    # =========================================================================

    def __len__(self) -> int:
        """Support len() function."""
        return self.count()

    def __contains__(self, game_id: str) -> bool:
        """Support 'in' operator."""
        return self.exists(game_id)

    def __repr__(self) -> str:
        """Developer-friendly representation."""
        with self._lock:
            active_count = sum(1 for game in self._games.values() if game.is_active())
            return (
                f"InMemoryGameRepository("
                f"total={len(self._games)}, "
                f"active={active_count})"
            )
