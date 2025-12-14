"""Service Implementations - concrete implementations of service interfaces.

Following Dependency Inversion Principle:
- High-level modules depend on abstractions (interfaces)
- Low-level modules implement those abstractions
- This allows easy testing and swapping implementations

Usage:
    from backend.repositories.implementations import InMemoryGameRepository
    from backend.services.implementations import GameServiceImpl, AIServiceImpl
    from backend.services.ai_strategies import AIStrategyFactory

    # Assemble dependencies (Dependency Injection)
    repository = InMemoryGameRepository()
    strategy_factory = AIStrategyFactory()
    ai_service = AIServiceImpl(strategy_factory)
    game_service = GameServiceImpl(repository, ai_service)

    # Use services
    game = game_service.create_game(player_1, player_2)
    game = game_service.apply_move(game.game_id, column=3, player_id="p1")
"""

from .game_service_impl import GameServiceImpl
from .ai_service_impl import AIServiceImpl

__all__ = [
    "GameServiceImpl",
    "AIServiceImpl",
]
