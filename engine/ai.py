# engine/ai.py
"""
AI module - Placeholder for future AI model integration

This module will eventually contain:
- AI opponent implementation (MCTS or ML-based)
- Different difficulty levels
- Integration with ML models

For now, it's just a placeholder showing where AI logic will go.
"""
from __future__ import annotations

import random
import logging
from typing import Optional

from .board import Board, Player

logger = logging.getLogger(__name__)


class AIPlayer:
    """
    Placeholder for AI player.

    TODO: Replace with actual AI implementation (MCTS or ML model)
    """

    def __init__(self, difficulty: int = 5):
        """
        Initialize AI player.

        Args:
            difficulty: AI difficulty level (1-10), higher is stronger
        """
        self.difficulty = difficulty
        logger.info(f"[AI Placeholder] Created AI with difficulty {difficulty}")

    def choose_move(self, board: Board, player: Player) -> Optional[int]:
        """
        Choose a move for the AI player.

        TODO: Implement actual AI logic here

        Args:
            board: Current board state
            player: Player to move for

        Returns:
            Column index to play, or None if no valid moves
        """
        valid_moves = board.get_valid_columns()
        if not valid_moves:
            return None

        # For now, just pick a random move
        # TODO: Replace with MCTS or ML model prediction
        column = random.choice(valid_moves)

        logger.info(f"[AI Placeholder] AI chose column {column}")
        return column


# Placeholder for future integrations
class MLModelAI:
    """
    Placeholder for ML model-based AI.

    This will be implemented later to:
    - Load trained ML models
    - Make predictions based on board state
    - Integrate with MLflow/model serving
    """

    def __init__(self, model_path: str = None):
        self.model_path = model_path
        logger.info("[ML Model Placeholder] ML model AI will be integrated here")

    def choose_move(self, board: Board, player: Player) -> Optional[int]:
        """
        TODO: Implement ML model prediction

        This should:
        1. Convert board state to model input format
        2. Call ML model API or loaded model
        3. Return predicted best move
        """
        raise NotImplementedError("ML model integration coming soon")