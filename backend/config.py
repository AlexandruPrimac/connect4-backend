"""
Configuration management for the Connect 4 backend service.

Loads settings from environment variables with sensible defaults.
"""
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration"""

    PLATFORM_SYNC_ACHIEVEMENTS: bool = os.getenv("PLATFORM_SYNC_ACHIEVEMENTS", "true").lower() in ("1", "true", "yes")

    PLATFORM_BASE_URL: str = os.getenv("PLATFORM_BASE_URL", "http://localhost:8080")

    PLATFORM_ACHIEVEMENTS_BULK_PATH: str = os.getenv(
        "PLATFORM_ACHIEVEMENTS_BULK_PATH",
        "/api/game-registry/games/{game_id}/achievements/bulk"
    )

    # Keycloak / OIDC token endpoint (password grant)
    PLATFORM_TOKEN_URL: str = os.getenv("PLATFORM_TOKEN_URL", "")

    PLATFORM_CLIENT_ID: str = os.getenv("PLATFORM_CLIENT_ID", "backend-client")
    PLATFORM_CLIENT_SECRET: str = os.getenv("PLATFORM_CLIENT_SECRET", "")
    PLATFORM_USERNAME: str = os.getenv("PLATFORM_USERNAME", "")
    PLATFORM_PASSWORD: str = os.getenv("PLATFORM_PASSWORD", "")

    # FastAPI settings
    FASTAPI_HOST: str = os.getenv("FASTAPI_HOST", "0.0.0.0")
    FASTAPI_PORT: int = int(os.getenv("FASTAPI_PORT", "8000"))

    GAME_PORT: int = int(os.getenv("GAME_PORT", "8001"))

    # RabbitMQ settings
    RABBITMQ_HOST: str = os.getenv("RABBITMQ_HOST", "localhost")
    RABBITMQ_PORT: int = int(os.getenv("RABBITMQ_PORT", "5672"))
    RABBITMQ_USER: str = os.getenv("RABBITMQ_USER", "guest")
    RABBITMQ_PASSWORD: str = os.getenv("RABBITMQ_PASSWORD", "guest")

    # Game service settings
    GAME_ID: str = os.getenv("GAME_ID", "11111111-1111-1111-1111-111111111111")
    GAME_SERVER_URL: str = os.getenv("GAME_SERVER_URL", f"http://localhost:{GAME_PORT}")

    # CORS settings
    CORS_ORIGINS: list = ["*"]  # In production, restrict this

    @classmethod
    def get_rabbitmq_config(cls) -> dict:
        """Get RabbitMQ configuration as a dictionary"""
        return {
            "host": cls.RABBITMQ_HOST,
            "port": cls.RABBITMQ_PORT,
            "user": cls.RABBITMQ_USER,
            "password": cls.RABBITMQ_PASSWORD
        }

    @classmethod
    def get_fastapi_config(cls) -> dict:
        """Get FastAPI configuration as a dictionary"""
        return {
            "host": cls.FASTAPI_HOST,
            "port": cls.FASTAPI_PORT
        }

    @classmethod
    def log_config(cls, logger):
        """Log current configuration"""
        logger.info("=" * 80)
        logger.info("Configuration:")
        logger.info(f"  FastAPI: {cls.FASTAPI_HOST}:{cls.FASTAPI_PORT}")
        logger.info(f"  RabbitMQ: {cls.RABBITMQ_HOST}:{cls.RABBITMQ_PORT}")
        logger.info(f"  Game Server URL: {cls.GAME_SERVER_URL}")
        logger.info(f"  Game ID: {cls.GAME_ID}")
        logger.info("=" * 80)


# Create a global config instance
config = Config()
