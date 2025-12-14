"""
Connect 4 Backend - Main FastAPI Application

Clean architecture implementation with domain-driven design.
"""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import config
from backend.routes import game_router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Connect 4 Web API",
    description="Connect 4 game with clean architecture - supports multiple game instances, AI play, and player tracking",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(game_router)

# Root endpoint
@app.get("/")
def read_root():
    """Root endpoint"""
    return {
        "message": "Connect 4 API",
        "version": "2.0",
        "architecture": "Clean Architecture with DDD",
        "endpoints": {
            "create_game": "POST /games",
            "get_game": "GET /games/{game_id}",
            "make_move": "POST /games/{game_id}/move",
            "ai_move": "POST /games/{game_id}/ai-move",
            "list_games": "GET /games",
            "reset_game": "POST /games/{game_id}/reset",
            "delete_game": "DELETE /games/{game_id}",
        }
    }


if __name__ == "__main__":
    logger.info("Starting Connect 4 FastAPI server...")
    config.log_config(logger)
    uvicorn.run(
        app,
        host=config.FASTAPI_HOST,
        port=config.FASTAPI_PORT
    )
