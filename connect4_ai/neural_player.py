"""
Neural Network AI Player for Connect 4.

Supports policy networks (move prediction) and optional value networks (position evaluation).
"""
import logging
import numpy as np
from typing import Optional, Tuple, Any
from enum import Enum

from connect4_game.board_optimised import BoardOptimised as Board
from connect4_game.board_optimised import Player

from .model_manager import get_model_manager, ModelFormat
from .player_optimised import AIPlayer as MCTSPlayer  # Fallback

logger = logging.getLogger(__name__)


class ModelType(Enum):
    """Type of neural network model"""
    POLICY = "policy"  # Predicts move probabilities
    VALUE = "value"  # Predicts win probability
    COMBINED = "combined"  # Both policy and value in one model


class NeuralAIPlayer:
    """
    AI Player using neural network models.

    Features:
    - Policy network for move selection
    - Optional value network for position evaluation
    - Automatic fallback to MCTS if models unavailable
    - Support for TensorFlow, PyTorch, and ONNX models
    """

    def __init__(
        self,
        policy_model_name: str = "policy_model",
        value_model_name: Optional[str] = None,
        fallback_models: Optional[list] = None,
        temperature: float = 0.1,
        use_mcts_fallback: bool = True,
        mcts_difficulty: int = 5
    ):
        """
        Initialize neural AI player.

        Args:
            policy_model_name: Name of the policy model (predicts moves)
            value_model_name: Optional name of value model (evaluates positions)
            fallback_models: List of fallback policy model names if primary fails
            temperature: Sampling temperature (lower = more deterministic)
            use_mcts_fallback: If True, falls back to MCTS if models fail to load
            mcts_difficulty: Difficulty level for MCTS fallback
        """
        self.policy_model_name = policy_model_name
        self.value_model_name = value_model_name
        self.temperature = temperature
        self.use_mcts_fallback = use_mcts_fallback
        self.mcts_difficulty = mcts_difficulty

        # Model manager
        self.model_manager = get_model_manager()

        # Set up fallback list
        if fallback_models is None:
            # Default fallbacks (excluding policy_model_8 as mentioned)
            fallback_models = [
                "policy_model_7",
                "policy_model_6",
                "policy_model_5",
                "policy_model"
            ]

        # Load models
        logger.info(f"Initializing NeuralAIPlayer with policy model: {policy_model_name}")
        self.policy_model = self.model_manager.load_model(policy_model_name, fallback_models)

        # Track which model was actually loaded
        self.loaded_policy_model_name = None
        if self.policy_model is not None:
            # Find which model name was actually loaded (could be fallback)
            if policy_model_name in self.model_manager.loaded_models:
                self.loaded_policy_model_name = policy_model_name
            else:
                # Check fallbacks
                for fallback_name in (fallback_models or []):
                    if fallback_name in self.model_manager.loaded_models:
                        self.loaded_policy_model_name = fallback_name
                        break

        if self.policy_model is None:
            if use_mcts_fallback:
                logger.warning("No policy model available - will use MCTS fallback")
                self.mcts_fallback = MCTSPlayer(difficulty=mcts_difficulty)
            else:
                raise RuntimeError(f"Failed to load policy model '{policy_model_name}' and all fallbacks")
        else:
            self.mcts_fallback = None

        # Load optional value model
        self.value_model = None
        self.loaded_value_model_name = None
        if value_model_name:
            self.value_model = self.model_manager.load_model(value_model_name)
            if self.value_model:
                self.loaded_value_model_name = value_model_name
                logger.info(f"Loaded value model: {value_model_name}")

    def choose_move(self, board: Board, player: Player) -> Optional[int]:
        """
        Choose the best move using neural network.

        Args:
            board: Current board state
            player: Player to move

        Returns:
            Column number to play, or None if no valid moves
        """
        valid_moves = board.get_valid_columns()
        if not valid_moves:
            return None

        # Only one move available
        if len(valid_moves) == 1:
            return valid_moves[0]

        # Use neural network if available
        if self.policy_model is not None:
            try:
                return self._choose_move_neural(board, player, valid_moves)
            except Exception as e:
                logger.error(f"Error in neural move selection: {e}", exc_info=True)
                if self.mcts_fallback:
                    logger.warning("Falling back to MCTS due to error")
                else:
                    raise

        # Fallback to MCTS
        if self.mcts_fallback:
            return self.mcts_fallback.choose_move(board, player)

        raise RuntimeError("No model or fallback available")

    def _choose_move_neural(self, board: Board, player: Player, valid_moves: list) -> int:
        """
        Choose move using neural network policy.

        Args:
            board: Current board state
            player: Player to move
            valid_moves: List of valid column indices

        Returns:
            Best column to play
        """
        # Convert board to model input (format depends on model type)
        model_input = self._prepare_input(board, player)

        # Get policy predictions
        policy = self._predict_policy(model_input, board, player)

        # Mask invalid moves
        masked_policy = np.full(7, -np.inf)  # Connect 4 has 7 columns
        for col in valid_moves:
            masked_policy[col] = policy[col]

        # Apply temperature and select move
        if self.temperature > 0:
            # Sample from distribution
            exp_policy = np.exp((masked_policy - np.max(masked_policy)) / self.temperature)
            probs = exp_policy / np.sum(exp_policy)
            move = np.random.choice(7, p=probs)
        else:
            # Greedy (argmax)
            move = int(np.argmax(masked_policy))

        logger.debug(f"Neural AI chose column {move} (policy: {policy[move]:.3f})")
        return move

    def _prepare_input(self, board: Board, player: Player) -> np.ndarray:
        """
        Convert board state to neural network input format.

        Creates a 3-channel representation:
        - Channel 0: Current player's pieces
        - Channel 1: Opponent's pieces
        - Channel 2: Valid move mask

        Args:
            board: Current board state
            player: Player to move

        Returns:
            Input tensor shape (1, 6, 7, 3) for CNN or (1, 126) for MLP
        """
        # Get board matrix (6x7)
        matrix = board.as_matrix()

        # Create 3-channel representation
        player_val = player.value
        opponent_val = player.opponent.value

        current_player_channel = (np.array(matrix) == player_val).astype(np.float32)
        opponent_channel = (np.array(matrix) == opponent_val).astype(np.float32)

        # Valid moves channel (top row mask)
        valid_mask = np.zeros((6, 7), dtype=np.float32)
        for col in board.get_valid_columns():
            valid_mask[0, col] = 1.0

        # Stack channels: (6, 7, 3)
        board_input = np.stack([current_player_channel, opponent_channel, valid_mask], axis=-1)

        # Add batch dimension: (1, 6, 7, 3)
        board_input = np.expand_dims(board_input, axis=0)

        return board_input

    def _predict_policy(self, model_input: np.ndarray, board: Board = None, player: Player = None) -> np.ndarray:
        """
        Get policy predictions from joblib model.

        Args:
            model_input: Prepared board input (not used for joblib)
            board: Current board state
            player: Player to move

        Returns:
            Policy vector of shape (7,) with move probabilities
        """
        # Use joblib prediction
        return self._predict_joblib(self.policy_model, board, player)

    def _predict_joblib(self, model: Any, board: Board, player: Player) -> np.ndarray:
        """
        Run inference with joblib (scikit-learn) model.

        These models expect 43 features:
        - 42 board cells (6x7 flattened)
        - 1 player_to_move indicator

        Args:
            model: Loaded joblib model
            board: Current board state
            player: Player to move

        Returns:
            Policy vector of shape (7,) with move probabilities
        """
        import pandas as pd

        # Get board as matrix and flatten
        matrix = board.as_matrix()
        board_flat = np.array(matrix).flatten()  # 42 values

        # Add player indicator (1 or 2)
        player_indicator = player.value

        # Combine: 42 board cells + 1 player indicator = 43 features
        features = np.append(board_flat, player_indicator)

        # Create DataFrame with proper feature names to avoid sklearn warning
        feature_names = [f'cell_{i}' for i in range(42)] + ['player_to_move']
        df_input = pd.DataFrame([features], columns=feature_names)

        # Get probabilities for each column using predict_proba
        probabilities = model.predict_proba(df_input)[0]

        return probabilities

    def estimate_win_probability(self, board: Board, player: Player) -> float:
        """
        Estimate win probability for current position.

        Uses value network if available, otherwise uses MCTS.

        Args:
            board: Current board state
            player: Player to evaluate for

        Returns:
            Win probability (0.0 to 1.0)
        """
        if self.value_model is not None:
            try:
                model_input = self._prepare_input(board, player)
                value = self._predict_value(model_input, board, player)
                return float(value)
            except Exception as e:
                logger.error(f"Error in value prediction: {e}", exc_info=True)

        # Fallback to MCTS estimate
        if self.mcts_fallback:
            return self.mcts_fallback.estimate_win_probability(board, player)

        return 0.5  # Neutral if no method available

    def _predict_value(self, model_input: np.ndarray, board: Board = None, player: Player = None) -> float:
        """
        Get value prediction from joblib model.

        Args:
            model_input: Prepared board input (not used for joblib)
            board: Current board state
            player: Player to evaluate for

        Returns:
            Win probability (0.0 to 1.0)
        """
        import pandas as pd

        # Get board as matrix and flatten
        matrix = board.as_matrix()
        board_flat = np.array(matrix).flatten()  # 42 values

        # Add player indicator (1 or 2)
        player_indicator = player.value

        # Combine: 42 board cells + 1 player indicator = 43 features
        features = np.append(board_flat, player_indicator)

        # Create DataFrame with proper feature names
        feature_names = [f'cell_{i}' for i in range(42)] + ['player_to_move']
        df_input = pd.DataFrame([features], columns=feature_names)

        # Get win probability prediction
        probabilities = self.value_model.predict_proba(df_input)[0]

        # Assuming the model predicts win (1) vs loss/draw (0)
        # Return probability of win for current player
        return float(probabilities[1] if len(probabilities) > 1 else probabilities[0])
