"""
Connect 4 Platform Integration Launcher

This script runs both the FastAPI server and RabbitMQ consumer together,
enabling full platform integration.

IMPORTANT: When running via this script, both the REST API and RabbitMQ consumer
share the same GameService instance and storage, so games created via platform
will be visible in the REST API.

Usage:
    python backend/run_with_platform.py

Environment Variables:
    See backend/config.py for full list of configuration options.
"""
import sys
import logging
import threading
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import config
from backend.services import GameService, RabbitMQService
from backend.consumers import GameConsumer
from backend.infrastructure.platform_achievement_sync import sync_achievements_to_platform


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_platform_app(game_service: GameService) -> FastAPI:
    """Create FastAPI app for platform integration with shared GameService.

    Args:
        game_service: Shared GameService instance used by RabbitMQ consumer

    Returns:
        FastAPI app configured for platform integration
    """
    from fastapi import APIRouter, HTTPException
    from backend.models import CreateGameRequest, MoveRequest

    app = FastAPI(
        title="Connect 4 Platform API",
        description="Platform-integrated Connect 4 API with shared game storage"
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    router = APIRouter(prefix="/games", tags=["games"])

    @router.get("/")
    def list_games():
        """List all active games"""
        games = game_service.list_games()
        return {
            "total_games": len(games),
            "games": [game.to_dict() for game in games.values()]
        }

    @router.get("/{game_id}")
    def get_game_state(game_id: str):
        """Get the current state of a specific game"""
        game = game_service.get_game(game_id)
        if not game:
            raise HTTPException(status_code=404, detail=f"Game {game_id} not found")
        return game.to_dict()

    @router.post("/{game_id}/move")
    def post_move(game_id: str, move: MoveRequest):
        """Apply a move for the current player"""
        try:
            game = game_service.apply_move(game_id, move)
            return game.to_dict()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    app.include_router(router)

    @app.get("/")
    def read_root():
        """Root endpoint"""
        return {
            "message": "Connect 4 Platform API",
            "mode": "platform_integration",
            "active_games": game_service.get_game_count(),
            "endpoints": {
                "list_games": "GET /games",
                "get_game": "GET /games/{game_id}",
                "make_move": "POST /games/{game_id}/move",
            }
        }

    return app


def run_fastapi_server(app: FastAPI, host: str, port: int):
    """
    Run the FastAPI server in the current thread.

    Args:
        app: FastAPI application instance
        host: Host to bind to
        port: Port to bind to
    """
    logger.info(f"Starting FastAPI server on {host}:{port}")
    uvicorn.run(
        app,
        host=host,
        port=port,
        log_level="info"
    )


def run_rabbitmq_consumer(consumer: GameConsumer):
    """
    Run the RabbitMQ consumer in a separate thread.

    Args:
        consumer: GameConsumer instance
    """
    try:
        logger.info("Starting RabbitMQ consumer...")
        consumer.connect()
        logger.info("✅ RabbitMQ consumer connected and ready")
        consumer.start_consuming()
    except KeyboardInterrupt:
        logger.info("RabbitMQ consumer shutting down...")
        consumer.stop_consuming()
    except Exception as e:
        logger.error(f"RabbitMQ consumer error: {e}", exc_info=True)


def main():
    """
    Main entry point for the integrated Connect 4 service.
    """
    logger.info("=" * 80)
    logger.info("Connect 4 Platform Integration Service")
    logger.info("=" * 80)

    # Log configuration
    config.log_config(logger)

    # 1) Sync achievements to the platform before starting services
    try:
        sync_achievements_to_platform()
    except Exception as exc:
        logger.error("Failed to sync achievements to platform: %s", exc, exc_info=True)
        raise

    # Create SHARED game service for platform integration
    # This instance is used by BOTH RabbitMQ consumer AND REST API
    game_service = GameService()
    logger.info("Created shared GameService instance for platform integration")

    # Create FastAPI app with shared game service
    app = create_platform_app(game_service)
    logger.info("Created FastAPI app with shared game storage")

    # Create RabbitMQ service
    rabbitmq_service = RabbitMQService(
        host=config.RABBITMQ_HOST,
        port=config.RABBITMQ_PORT,
        user=config.RABBITMQ_USER,
        password=config.RABBITMQ_PASSWORD,
        game_id=config.GAME_ID
    )

    # Create game consumer (uses same game_service instance as REST API)
    consumer = GameConsumer(
        game_service=game_service,
        rabbitmq_service=rabbitmq_service
    )

    # Start RabbitMQ consumer in a separate thread
    consumer_thread = threading.Thread(
        target=run_rabbitmq_consumer,
        args=(consumer,),
        daemon=True  # Daemon thread will exit when main thread exits
    )
    consumer_thread.start()

    logger.info("=" * 80)
    logger.info("✅ All services started successfully!")
    logger.info("=" * 80)
    logger.info("")
    logger.info("Services:")
    logger.info(f"  🎮 Connect 4 Game API: http://localhost:{config.FASTAPI_PORT}/")
    logger.info(f"  📋 List games: http://localhost:{config.FASTAPI_PORT}/games/")
    logger.info(f"  📡 RabbitMQ Consumer: Listening on queue 'game.{config.GAME_ID}.inbound'")
    logger.info("")
    logger.info("✓ REST API and RabbitMQ share the same game storage")
    logger.info("✓ Games created via platform will appear in /games/ endpoint")
    logger.info("")
    logger.info("Ready to receive GAME_SETUP messages from platform!")
    logger.info("")

    # Run FastAPI server in the main thread (blocking)
    try:
        run_fastapi_server(app, config.FASTAPI_HOST, config.FASTAPI_PORT)
    except KeyboardInterrupt:
        logger.info("\nShutting down services...")
        sys.exit(0)


if __name__ == "__main__":
    main()
