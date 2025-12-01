"""
Connect 4 Platform Integration Launcher - Refactored

This script runs both the FastAPI server and RabbitMQ consumer together,
enabling full platform integration using the refactored service architecture.

Usage:
    python backend/run_with_platform.py

Environment Variables:
    See backend/config.py for full list of configuration options.
"""
import sys
import logging
import threading
import uvicorn

from backend.config import config
from backend.services import GameService, RabbitMQService
from backend.consumers import GameConsumer
import backend.main as main_module

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_fastapi_server(host: str, port: int):
    """
    Run the FastAPI server in the current thread.

    Args:
        host: Host to bind to
        port: Port to bind to
    """
    logger.info(f"Starting FastAPI server on {host}:{port}")
    uvicorn.run(
        main_module.app,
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

    # Get game service from main module (shared between FastAPI and RabbitMQ)
    game_service = main_module.get_game_service()

    # Create RabbitMQ service
    rabbitmq_service = RabbitMQService(
        host=config.RABBITMQ_HOST,
        port=config.RABBITMQ_PORT,
        user=config.RABBITMQ_USER,
        password=config.RABBITMQ_PASSWORD,
        game_id=config.GAME_ID
    )

    # Create game consumer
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
    logger.info(f"  🎮 Connect 4 Game: http://localhost:{config.FASTAPI_PORT}/")
    logger.info(f"  📡 RabbitMQ Consumer: Listening on queue 'game.{config.GAME_ID}.inbound'")
    logger.info("")
    logger.info("Ready to receive GAME_SETUP messages from platform!")
    logger.info("")

    # Run FastAPI server in the main thread (blocking)
    try:
        run_fastapi_server(config.FASTAPI_HOST, config.FASTAPI_PORT)
    except KeyboardInterrupt:
        logger.info("\nShutting down services...")
        sys.exit(0)


if __name__ == "__main__":
    main()
