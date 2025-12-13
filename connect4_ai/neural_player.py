"""
Scikit-learn AI Player for Connect 4.

Supports RandomForest models for move prediction and win probability estimation.
"""
import logging
import numpy as np
import pandas as pd
from typing import Optional, Any

from connect4_game.board_optimised import BoardOptimised as Board
from connect4_game.board_optimised import Player

from .model_manager import get_model_manager
from .player_optimised import AIPlayer as MCTSPlayer  # Fallback

logger = logging.getLogger(__name__)


class NeuralAIPlayer:
    """
    AI Player using scikit-learn models (.joblib).

    Features:
    - Policy model for move selection (RandomForest predicting column probabilities)
    - Optional value model for position evaluation (predicting win probability)
    - Automatic fallback to MCTS if models unavailable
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
        Initialize AI player with joblib models.

        Args:
            policy_model_name: Name of the policy model (predicts moves)
            value_model_name: Optional name of value model (evaluates positions)
            fallback_models: List of fallback policy model names if primary fails
            temperature: Sampling temperature (lower = more deterministic, 0 = greedy)
            use_mcts_fallback: If True, falls back to MCTS if models fail to load
            mcts_difficulty: Difficulty level for MCTS fallback (1-10)
        """
        self.temperature = temperature
        self.model_manager = get_model_manager()

        # Set up fallback list
        if fallback_models is None:
            fallback_models = [
                "policy_model_6",
                "policy_model_5",
                "policy_model_3",
                "policy_model_1",
                "policy_model"
            ]

        # Load policy model
        logger.info(f"Initializing NeuralAIPlayer with policy model: {policy_model_name}")
        self.policy_model = self.model_manager.load_model(policy_model_name, fallback_models)

        # Track which model was actually loaded
        self.loaded_policy_model_name = None
        if self.policy_model is not None:
            if policy_model_name in self.model_manager.loaded_models:
                self.loaded_policy_model_name = policy_model_name
            else:
                for fallback_name in fallback_models:
                    if fallback_name in self.model_manager.loaded_models:
                        self.loaded_policy_model_name = fallback_name
                        break

        # Setup MCTS fallback if needed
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
        Choose the best move.

        Args:
            board: Current board state
            player: Player to move

        Returns:
            Column number to play, or None if no valid moves
        """
        valid_moves = board.get_valid_columns()
        if not valid_moves:
            return None

        if len(valid_moves) == 1:
            return valid_moves[0]

        # Use joblib model if available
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
        """Choose move using joblib model policy."""
        # Get policy predictions
        policy = self._predict_policy(board, player)

        # Mask invalid moves
        masked_policy = np.full(7, -np.inf)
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

    def _prepare_features(self, board: Board, player: Player) -> pd.DataFrame:
        """
        Prepare 43 features for joblib model:
        - 42 board cells (6x7 flattened)
        - 1 player_to_move indicator

        Args:
            board: Current board state
            player: Player to move

        Returns:
            DataFrame with proper feature names
        """
        # Get board as matrix and flatten
        matrix = board.as_matrix()
        board_flat = np.array(matrix).flatten()  # 42 values

        # Add player indicator (1 or 2)
        player_indicator = player.value

        # Combine: 42 board cells + 1 player indicator = 43 features
        features = np.append(board_flat, player_indicator)

        # Create DataFrame with proper feature names to avoid sklearn warning
        feature_names = [f'cell_{i}' for i in range(42)] + ['player_to_move']
        return pd.DataFrame([features], columns=feature_names)

    def _predict_policy(self, board: Board, player: Player) -> np.ndarray:
        """
        Get policy predictions from joblib model.

        Args:
            board: Current board state
            player: Player to move

        Returns:
            Policy vector of shape (7,) with move probabilities
        """
        df_input = self._prepare_features(board, player)
        probabilities = self.policy_model.predict_proba(df_input)[0]
        return probabilities

    def estimate_win_probability(self, board: Board, player: Player) -> float:
        """
        Estimate win probability for current position.

        Args:
            board: Current board state
            player: Player to evaluate for

        Returns:
            Win probability (0.0 to 1.0)
        """
        if self.value_model is not None:
            try:
                df_input = self._prepare_features(board, player)
                probabilities = self.value_model.predict_proba(df_input)[0]
                # Assuming the model predicts win (1) vs loss/draw (0)
                return float(probabilities[1] if len(probabilities) > 1 else probabilities[0])
            except Exception as e:
                logger.error(f"Error in value prediction: {e}", exc_info=True)

        # Fallback to MCTS estimate
        if self.mcts_fallback:
            return self.mcts_fallback.estimate_win_probability(board, player)

        return 0.5  # Neutral if no method available
