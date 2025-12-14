"""Repository layer exceptions.

Custom exceptions for data access errors.
Following the principle: fail fast with meaningful errors.
"""


class RepositoryError(Exception):
    """Base exception for all repository errors."""

    def __init__(self, message: str, game_id: str = None):
        self.game_id = game_id
        super().__init__(message)


class GameNotFoundError(RepositoryError):
    """Raised when a game cannot be found in the repository."""

    def __init__(self, game_id: str):
        super().__init__(
            f"Game with ID '{game_id}' not found",
            game_id=game_id
        )


class GameAlreadyExistsError(RepositoryError):
    """Raised when attempting to create a game with an ID that already exists."""

    def __init__(self, game_id: str):
        super().__init__(
            f"Game with ID '{game_id}' already exists",
            game_id=game_id
        )


class InvalidGameStateError(RepositoryError):
    """Raised when attempting to save an invalid game state."""

    def __init__(self, game_id: str, reason: str):
        super().__init__(
            f"Invalid game state for '{game_id}': {reason}",
            game_id=game_id
        )
        self.reason = reason
