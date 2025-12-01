"""API route handlers"""

from .game_routes import router as game_router
from .static_routes import setup_static_routes

__all__ = [
    "game_router",
    "setup_static_routes"
]
