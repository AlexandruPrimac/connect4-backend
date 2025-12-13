"""
Connect 4 AI module - provides AI players using MCTS and Neural Networks.
"""
from .player_optimised import AIPlayer
from .neural_player import NeuralAIPlayer
from .model_manager import ModelManager, get_model_manager

__all__ = ["AIPlayer", "NeuralAIPlayer", "ModelManager", "get_model_manager"]
