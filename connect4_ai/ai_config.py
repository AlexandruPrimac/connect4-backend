"""
AI Configuration - settings for neural network models and AI behavior.
"""
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class AIConfig:
    """Configuration for AI player"""

    # AI Type
    ai_type: str = "MCTS"  # Options: "MCTS", "NEURAL", "HYBRID"

    # MCTS Settings
    mcts_difficulty: int = 5  # 1-10

    # Neural Network Settings
    policy_model_name: str = "policy_model_7"  # Primary policy model
    value_model_name: Optional[str] = None  # Optional value model

    # Fallback models (tried in order if primary fails)
    # Excluding policy_model_8 as it's incomplete
    policy_fallback_models: List[str] = None

    # Neural AI behavior
    temperature: float = 0.1  # Lower = more deterministic (0 = greedy)
    use_mcts_fallback: bool = True  # Fall back to MCTS if neural fails

    # Model directory
    models_dir: str = "models"

    def __post_init__(self):
        """Set default fallback models if not provided"""
        if self.policy_fallback_models is None:
            self.policy_fallback_models = [
                "policy_model_7",
                "policy_model_6",
                "policy_model_5",
                "policy_model_4",
                "policy_model_3",
                "policy_model_2",
                "policy_model_1",
                "policy_model"
            ]


# Default configurations for different difficulty levels
DEFAULT_CONFIGS = {
    "EASY": AIConfig(
        ai_type="MCTS",
        mcts_difficulty=1
    ),
    "MEDIUM": AIConfig(
        ai_type="MCTS",
        mcts_difficulty=3
    ),
    "HARD": AIConfig(
        ai_type="NEURAL",
        policy_model_name="policy_model_6",
        temperature=0.2,
        mcts_difficulty=3
    ),
    "VERY_HARD": AIConfig(
        ai_type="NEURAL",
        policy_model_name="policy_model_8",
        temperature=0.05,
        mcts_difficulty=6
    )
}


def get_ai_config(difficulty_name: str = "MEDIUM") -> AIConfig:
    """
    Get AI configuration for a difficulty level.

    Args:
        difficulty_name: One of EASY, MEDIUM, HARD, VERY_HARD

    Returns:
        AIConfig for that difficulty
    """
    return DEFAULT_CONFIGS.get(difficulty_name, DEFAULT_CONFIGS["MEDIUM"])
