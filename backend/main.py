"""
Connect 4 Backend - Main FastAPI Application

This is the simplified main application file that uses the refactored
structure with services and routes.
"""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import config
from backend.services import GameService
from backend.routes import game_router, setup_static_routes
import backend.routes.game_routes as game_routes_module

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Connect 4 Web API - Multi-Game Support",
    description="Connect 4 game with multiple game instances, player tracking, and telemetry",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize game service
game_service = GameService()

# Inject game service into routes
game_routes_module.set_game_service(game_service)

# Include routers
app.include_router(game_router)

# Root endpoint
@app.get("/")
def read_root():
    """Root endpoint"""
    return {
        "message": "Connect 4 API - Multi-Game Support",
        "active_games": game_service.get_game_count(),
        "endpoints": {
            "create_game": "POST /games",
            "get_game": "GET /games/{game_id}",
            "make_move": "POST /games/{game_id}/move",
            "ai_move": "POST /games/{game_id}/ai-move",
            "list_games": "GET /games",
        }
    }

# Setup static file serving (must be last)
setup_static_routes(app)


def get_game_service() -> GameService:
    """Get the game service instance (for platform integration)"""
    return game_service


if __name__ == "__main__":
    logger.info("Starting Connect 4 FastAPI server...")
    config.log_config(logger)
    uvicorn.run(
        app,
        host=config.FASTAPI_HOST,
        port=config.FASTAPI_PORT
    )
