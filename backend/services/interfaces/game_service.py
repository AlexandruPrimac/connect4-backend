"""IGameService interface - game orchestration contract.

Single Responsibility: Orchestrate game operations.

Does NOT:
- Store data (uses repository)
- Select AI moves (uses AI service)
- Handle HTTP requests (presentation layer does that)

DOES:
- Coordinate game lifecycle
- Apply business rules
- Orchestrate between domain and repositories
- Handle game completion logic
"""
from typing import Protocol, List, Optional
from backend.domain import GameState, Move, PlayerInfo


class IGameService(Protocol):
    """Game orchestration service interface.

    Stateless service that coordinates game operations.
    All state is managed by the repository.

    Responsibilities:
    - Create and initialize games
    - Apply moves with validation
    - Handle game completion
    - Coordinate achievement calculation
    """

    def create_game(
        self,
        player_1: PlayerInfo,
        player_2: PlayerInfo,
        game_id: Optional[str] = None,
        ai_difficulty: Optional[int] = None
    ) -> GameState:
        """Create a new game.

        Args:
            player_1: First player (side 1)
            player_2: Second player (side 2)
            game_id: Optional custom game ID
            ai_difficulty: AI difficulty if playing against AI

        Returns:
            Newly created GameState

        Raises:
            GameAlreadyExistsError: If game_id already exists
            ValueError: If player configuration is invalid
        """
        ...

    def get_game(self, game_id: str) -> GameState:
        """Retrieve a game by ID.

        Args:
            game_id: Game identifier

        Returns:
            GameState with given ID

        Raises:
            GameNotFoundError: If game doesn't exist
        """
        ...

    def get_all_games(self) -> List[GameState]:
        """Retrieve all games.

        Returns:
            List of all GameState objects
        """
        ...

    def get_active_games(self) -> List[GameState]:
        """Retrieve all active games.

        Returns:
            List of active GameState objects
        """
        ...

    def apply_move(
        self,
        game_id: str,
        column: int,
        player_id: str
    ) -> GameState:
        """Apply a move to a game.

        Business rules:
        - Validates it's player's turn
        - Validates column is valid
        - Updates game state
        - Checks for game completion
        - Triggers AI move if next player is AI

        Args:
            game_id: Game identifier
            column: Column to drop piece (0-6)
            player_id: ID of player making move

        Returns:
            Updated GameState after move (and AI response if applicable)

        Raises:
            GameNotFoundError: If game doesn't exist
            InvalidMoveError: If move is not valid
            ValueError: If not player's turn
        """
        ...

    def reset_game(self, game_id: str) -> GameState:
        """Reset a game to initial state.

        Args:
            game_id: Game identifier

        Returns:
            Reset GameState

        Raises:
            GameNotFoundError: If game doesn't exist
        """
        ...

    def delete_game(self, game_id: str) -> bool:
        """Delete a game.

        Args:
            game_id: Game identifier

        Returns:
            True if deleted, False if didn't exist
        """
        ...

    def complete_game(
        self,
        game_id: str,
        winner_id: Optional[str] = None
    ) -> GameState:
        """Mark game as completed.

        Triggers achievement calculation and notifications.

        Args:
            game_id: Game identifier
            winner_id: ID of winning player, None for draw

        Returns:
            Completed GameState

        Raises:
            GameNotFoundError: If game doesn't exist
        """
        ...
