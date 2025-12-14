"""Service interfaces - contracts for business logic.

Services orchestrate domain operations and coordinate between layers.
They are stateless and rely on repositories for data access.
"""

from .game_service import IGameService
from .ai_service import IAIService

__all__ = [
    "IGameService",
    "IAIService",
]
