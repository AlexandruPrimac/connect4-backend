"""IAIService interface - AI move selection contract.

Single Responsibility: Select AI moves.

Does NOT:
- Store game state
- Apply moves to games
- Handle HTTP requests

DOES:
- Select best move for AI
- Choose appropriate AI strategy
- Coordinate with AI strategies
"""
from typing import Protocol, Optional
from backend.domain import GameState


class IAIService(Protocol):
    """AI move selection service interface.

    Stateless service that selects AI moves using appropriate strategies.

    Responsibilities:
    - Select AI move for given game state
    - Choose appropriate AI strategy based on difficulty
    - Coordinate between different AI implementations
    """

    def select_move(
        self,
        game_state: GameState,
        difficulty: Optional[int] = None
    ) -> int:
        """Select best move for AI player.

        Args:
            game_state: Current game state
            difficulty: Optional difficulty override (uses game's if None)

        Returns:
            Column index (0-6) for AI move

        Raises:
            ValueError: If current player is not AI
            ValueError: If no valid moves available
        """
        ...

    def estimate_win_probability(
        self,
        game_state: GameState,
        player_id: str,
        difficulty: Optional[int] = None
    ) -> float:
        """Estimate win probability for a player.

        Args:
            game_state: Current game state
            player_id: Player to evaluate
            difficulty: AI strength to use for evaluation

        Returns:
            Win probability (0.0 to 1.0)
        """
        ...
