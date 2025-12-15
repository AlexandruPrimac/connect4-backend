"""
Application constants - eliminates magic numbers throughout the codebase.

Following clean architecture principles:
- All hard-coded values are centralized here
- Makes configuration changes easy
- Improves code readability
"""
from typing import Final


# ============================================================================
# GAME BOARD CONSTANTS
# ============================================================================

class BoardConfig:
    """Connect 4 board dimensions and rules."""

    ROWS: Final[int] = 6
    COLUMNS: Final[int] = 7
    CONNECT_LENGTH: Final[int] = 4  # Number of pieces needed to win

    # Board validation
    MIN_COLUMN: Final[int] = 0
    MAX_COLUMN: Final[int] = COLUMNS - 1


# ============================================================================
# PLAYER CONSTANTS
# ============================================================================

class PlayerConfig:
    """Player configuration."""

    PLAYER_1_VALUE: Final[int] = 1
    PLAYER_2_VALUE: Final[int] = 2
    EMPTY_CELL_VALUE: Final[int] = 0

    # AI player identifiers
    AI_PLAYER_ID_PREFIX: Final[str] = "AI-"
    AI_DEFAULT_NAME: Final[str] = "AI Player"


# ============================================================================
# AI DIFFICULTY CONSTANTS
# ============================================================================

class AIDifficulty:
    """AI difficulty levels mapped to MCTS iterations and model selection.

    Levels 1-10 where:
    - 1-2: Easy (MCTS with low iterations)
    - 3-4: Medium (MCTS with medium iterations)
    - 5-7: Hard (Neural network with fallback to MCTS)
    - 8-10: Very Hard (Advanced neural network)
    """

    # Difficulty level thresholds
    MIN_DIFFICULTY: Final[int] = 1
    MAX_DIFFICULTY: Final[int] = 10
    DEFAULT_DIFFICULTY: Final[int] = 5

    # Predefined difficulty levels (used in achievement system)
    EASY: Final[int] = 1
    MEDIUM: Final[int] = 3
    HARD: Final[int] = 5
    VERY_HARD: Final[int] = 8

    # MCTS iteration counts per difficulty
    MCTS_ITERATIONS_BASE: Final[int] = 250
    MCTS_ITERATIONS_MULTIPLIER: Final[int] = 250

    @staticmethod
    def calculate_mcts_iterations(difficulty: int) -> int:
        """Calculate MCTS iterations based on difficulty level."""
        return AIDifficulty.MCTS_ITERATIONS_BASE + (
            difficulty * AIDifficulty.MCTS_ITERATIONS_MULTIPLIER
        )


# ============================================================================
# NEURAL NETWORK AI CONSTANTS
# ============================================================================

class NeuralAIConfig:
    """Neural network AI model configuration."""

    # Model names (prioritized fallback order)
    POLICY_MODEL_PRIMARY: Final[str] = "policy_model_8"
    POLICY_MODEL_FALLBACKS: Final[list[str]] = [
        "policy_model_6",
        "policy_model_5",
        "policy_model_3",
        "policy_model_1",
        "policy_model"
    ]

    VALUE_MODEL_PRIMARY: Final[str] = "winprob_model_8"

    # Model input dimensions
    MODEL_INPUT_FEATURES: Final[int] = 43  # 42 board cells + 1 player indicator
    MODEL_OUTPUT_COLUMNS: Final[int] = 7   # Probability for each column

    # Temperature for move selection (lower = more deterministic)
    TEMPERATURE_GREEDY: Final[float] = 0.0
    TEMPERATURE_HARD: Final[float] = 0.2
    TEMPERATURE_VERY_HARD: Final[float] = 0.05

    # Fallback to MCTS if neural models unavailable
    USE_MCTS_FALLBACK: Final[bool] = True


# ============================================================================
# GAME LIFECYCLE CONSTANTS
# ============================================================================

class GameLifecycleConfig:
    """Game lifecycle and cleanup settings."""

    # Cleanup timing (seconds)
    CLEANUP_DELAY_AFTER_COMPLETION: Final[int] = 60

    # Game state timeouts
    MAX_GAME_DURATION_MINUTES: Final[int] = 60
    MOVE_TIMEOUT_SECONDS: Final[int] = 30


# ============================================================================
# ACHIEVEMENT CONSTANTS
# ============================================================================

class AchievementConfig:
    """Achievement system configuration."""

    # Achievement types
    ACHIEVEMENT_TYPE_BINARY: Final[str] = "binary"      # One-time unlock
    ACHIEVEMENT_TYPE_CUMULATIVE: Final[str] = "cumulative"  # Progress-based

    # Speed achievement thresholds
    SPEED_DEMON_MAX_MOVES: Final[int] = 10  # Win in 10 moves or less

    # Win streak thresholds
    CUMULATIVE_WINS_TIER_1: Final[int] = 5
    CUMULATIVE_WINS_TIER_2: Final[int] = 10
    CUMULATIVE_WINS_TIER_3: Final[int] = 25
    CUMULATIVE_WINS_TIER_4: Final[int] = 50

    # Games played thresholds
    CUMULATIVE_GAMES_TIER_1: Final[int] = 10
    CUMULATIVE_GAMES_TIER_2: Final[int] = 25
    CUMULATIVE_GAMES_TIER_3: Final[int] = 50

    # Board analysis thresholds
    CENTER_CONTROL_MIN_PIECES: Final[int] = 3  # Center column dominance
    THREE_IN_A_ROW_COUNT: Final[int] = 3       # Multiple three-in-a-rows


# ============================================================================
# RABBITMQ / MESSAGING CONSTANTS
# ============================================================================

class MessagingConfig:
    """RabbitMQ and platform messaging configuration."""

    # Queue naming patterns
    INBOUND_QUEUE_PATTERN: Final[str] = "game.{game_id}.inbound"
    OUTBOUND_QUEUE: Final[str] = "platform.inbound"

    # Message types (platform protocol)
    MESSAGE_TYPE_GAME_SETUP: Final[str] = "GAME_SETUP"
    MESSAGE_TYPE_GAME_READY: Final[str] = "GAME_READY"
    MESSAGE_TYPE_MOVE_PLAYED: Final[str] = "MOVE_PLAYED"
    MESSAGE_TYPE_GAME_ENDED: Final[str] = "GAME_ENDED"
    MESSAGE_TYPE_GAME_ERROR: Final[str] = "GAME_ERROR"

    # Error types
    ERROR_TYPE_INVALID_MESSAGE: Final[str] = "INVALID_MESSAGE"
    ERROR_TYPE_GAME_CREATION_FAILED: Final[str] = "GAME_CREATION_FAILED"
    ERROR_TYPE_UNKNOWN: Final[str] = "UNKNOWN_ERROR"

    # Connection settings
    RABBITMQ_RECONNECT_DELAY_SECONDS: Final[int] = 5
    RABBITMQ_CONNECTION_TIMEOUT_SECONDS: Final[int] = 10


# ============================================================================
# API / HTTP CONSTANTS
# ============================================================================

class APIConfig:
    """REST API configuration."""

    # CORS settings
    CORS_ALLOW_ORIGINS: Final[list[str]] = ["*"]
    CORS_ALLOW_CREDENTIALS: Final[bool] = True
    CORS_ALLOW_METHODS: Final[list[str]] = ["*"]
    CORS_ALLOW_HEADERS: Final[list[str]] = ["*"]

    # Route prefixes
    GAMES_ROUTE_PREFIX: Final[str] = "/games"
    HEALTH_CHECK_ROUTE: Final[str] = "/"

    # Response codes
    HTTP_OK: Final[int] = 200
    HTTP_CREATED: Final[int] = 201
    HTTP_BAD_REQUEST: Final[int] = 400
    HTTP_NOT_FOUND: Final[int] = 404
    HTTP_INTERNAL_ERROR: Final[int] = 500


# ============================================================================
# URL / TOKEN GENERATION
# ============================================================================

class URLConfig:
    """URL and token generation settings."""

    # Token security
    TOKEN_LENGTH_BYTES: Final[int] = 32  # 256-bit tokens

    # URL patterns
    PLAYER_URL_PATTERN: Final[str] = "{base_url}?token={token}&gameId={game_id}&side={side}"


# ============================================================================
# VALIDATION CONSTANTS
# ============================================================================

class ValidationConfig:
    """Input validation thresholds."""

    # Player name validation
    PLAYER_NAME_MIN_LENGTH: Final[int] = 1
    PLAYER_NAME_MAX_LENGTH: Final[int] = 50

    # Game ID validation
    GAME_ID_MIN_LENGTH: Final[int] = 1
    GAME_ID_MAX_LENGTH: Final[int] = 100

    # Move validation
    MOVE_COLUMN_MIN: Final[int] = BoardConfig.MIN_COLUMN
    MOVE_COLUMN_MAX: Final[int] = BoardConfig.MAX_COLUMN
