"""
Game Service - handles game instance management and business logic.
Enhanced with TensorBoard monitoring for AI/ML performance tracking.
"""
import logging
import time
from pathlib import Path
from typing import Dict, Optional
from connect4_game import Game
from connect4_ai import AIPlayer, NeuralAIPlayer
from connect4_ai.ai_config import get_ai_config
from backend.models import CreateGameRequest, MoveRequest
from backend.repositories.implementations.in_memory_achievement_repository import InMemoryAchievementRepository
from backend.services.implementations.achievement_service_impl import AchievementServiceImpl
from backend.infrastructure.achievement_definitions import Difficulty
from monitoring.tensorboard_monitor import TensorBoardMonitor

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]  # adjust if needed
log_dir = BASE_DIR / "runs"

class GameService:
    """
    Service for managing game instances and game logic.
    Now includes TensorBoard monitoring for AI/ML performance analysis.
    """

    def __init__(self, enable_tensorboard: bool = True):
        self.games: Dict[str, Game] = {}

        # Achievement service
        achievement_repo = InMemoryAchievementRepository()
        self.achievement_service = AchievementServiceImpl(achievement_repo)

        # TensorBoard monitoring
        self.enable_tensorboard = enable_tensorboard
        self.tb_monitor = TensorBoardMonitor(log_dir=str(log_dir)) if enable_tensorboard else None

        if self.tb_monitor:
            logger.info("✅ TensorBoard monitoring enabled")

    def set_games_dict(self, games: Dict[str, Game]):
        """Set an external games dictionary for shared access."""
        self.games = games
        logger.info("Using shared games dictionary")

    def create_game(self, request: CreateGameRequest) -> Game:
        """
        Create a new game instance with TensorBoard monitoring.
        """
        logger.info(f"Creating new game: {request.player_1_id} vs {request.player_2_id}")

        # Check if game already exists
        if request.session_id and request.session_id in self.games:
            game = self.games[request.session_id]
            updated = self._update_player_info(game, request)
            if updated:
                logger.info(f"✅ Player info updated")
            return game

        # Create new game
        if request.session_id:
            game = Game(game_id=request.session_id)
        else:
            game = Game()

        game.set_players(
            request.player_1_id,
            request.player_2_id,
            request.player_1_name,
            request.player_2_name,
            request.platform_game_id
        )

        # Attach TensorBoard monitor to game
        from monitoring.tensorboard_monitor import TensorBoardMonitor

        # Create a NEW monitor per game
        monitor = TensorBoardMonitor(log_dir="runs")

        game.set_tensorboard_monitor(monitor)

        p1_type = self._get_player_type(game, is_player_1=True)
        p2_type = self._get_player_type(game, is_player_1=False)

        monitor.start_game(game.game_id, p1_type, p2_type)

        logger.info(f"📊 TensorBoard monitoring started for game {game.game_id}")

        return game

    def _update_player_info(self, game: Game, request: CreateGameRequest) -> bool:
        """Update player info in existing game if new player joins."""
        updated = False

        if request.player_1_id and not request.player_1_id.startswith('waiting-for-'):
            if game.player_1_id != request.player_1_id:
                logger.info(f"  Updating Player 1: {request.player_1_id}")
                game.player_1_id = request.player_1_id
                game.player_1_name = request.player_1_name or "Player 1"
                updated = True

        if request.player_2_id and not request.player_2_id.startswith('waiting-for-'):
            if game.player_2_id != request.player_2_id:
                logger.info(f"  Updating Player 2: {request.player_2_id}")
                game.player_2_id = request.player_2_id
                game.player_2_name = request.player_2_name or "Player 2"
                updated = True

        return updated

    def _get_player_type(self, game: Game, is_player_1: bool) -> str:
        """
        Determine player type (HUMAN, MCTS, ML_MODEL) for monitoring.

        Args:
            game: Game instance
            is_player_1: Whether checking player 1 (True) or player 2 (False)

        Returns:
            Player type string
        """
        metadata = game.player_1_metadata if is_player_1 else game.player_2_metadata

        if not metadata or not hasattr(metadata, 'player_type'):
            return "HUMAN"

        player_type = metadata.player_type.upper()

        # Map player types to monitoring categories
        if "AI" in player_type:
            if "NEURAL" in player_type or "ML" in player_type:
                return "ML_MODEL"
            else:
                return "MCTS"

        return "HUMAN"

    def get_game(self, game_id: str) -> Optional[Game]:
        """Get a game by ID."""
        return self.games.get(game_id)

    def list_games(self) -> Dict[str, Game]:
        """Get all active games."""
        return self.games

    def apply_move(self, game_id: str, move: MoveRequest) -> Game:
        """
        Apply a move to a game with TensorBoard logging.
        If next player is AI, automatically triggers AI move.
        """
        game = self.get_game(game_id)
        if not game:
            raise ValueError(f"Game {game_id} not found")

        # Track decision time for human moves
        move_start = time.time()

        # Apply the move
        game.apply_move(move.column)

        # Log to TensorBoard if enabled
        if self.tb_monitor:
            decision_time_ms = (time.time() - move_start) * 1000
            player_type = self._get_player_type(
                game,
                is_player_1=(game.current_player.value == 2)  # Previous player
            )

            self.tb_monitor.log_move(
                move_number=game.move_count,
                player_type=player_type,
                chosen_move=move.column,
                decision_time_ms=decision_time_ms,
                board_state=game.board.as_matrix()
            )

        # Auto-trigger AI move if it's AI's turn
        if not game.is_finished() and game.is_current_player_ai():
            logger.info(f"AI's turn detected - auto-triggering AI move")
            ai_column = self._get_ai_move(game)
            logger.info(f"AI chose column {ai_column}")
            game.apply_move(ai_column)

        # Check if game ended
        if game.is_finished():
            self._handle_game_completion(game)

        return game

    def _get_ai_move(self, game: Game) -> int:
        """
        Get AI move for the current player with TensorBoard logging.
        """
        # Get difficulty level
        difficulty = game.ai_difficulty if game.ai_difficulty else 5
        difficulty_name = Difficulty.get_difficulty_name(difficulty)
        ai_config = get_ai_config(difficulty_name)

        # Track AI decision time
        move_start = time.time()

        # Choose AI type and get move
        if ai_config.ai_type == "NEURAL":
            logger.info(f"Using Neural AI (model: {ai_config.policy_model_name})")
            try:
                ai_player = NeuralAIPlayer(
                    policy_model_name=ai_config.policy_model_name,
                    value_model_name=ai_config.value_model_name,
                    fallback_models=ai_config.policy_fallback_models,
                    temperature=ai_config.temperature,
                    use_mcts_fallback=ai_config.use_mcts_fallback,
                    mcts_difficulty=ai_config.mcts_difficulty
                )

                # Get move with additional metrics
                column = ai_player.choose_move(game.board, game.current_player)

                # Log to TensorBoard
                if self.tb_monitor:
                    decision_time_ms = (time.time() - move_start) * 1000

                    # Try to get win probability if available
                    win_prob = None
                    if hasattr(ai_player, 'last_win_probability'):
                        win_prob = ai_player.last_win_probability

                    self.tb_monitor.log_move(
                        move_number=game.move_count + 1,
                        player_type="ML_MODEL",
                        chosen_move=column,
                        decision_time_ms=decision_time_ms,
                        board_state=game.board.as_matrix(),
                        win_probability=win_prob
                    )

                return column

            except Exception as e:
                logger.error(f"Failed to create Neural AI: {e}", exc_info=True)
                logger.warning("Falling back to MCTS")
                ai_config.ai_type = "MCTS"  # Fallback

        # MCTS AI
        logger.info(f"Using MCTS AI (difficulty: {difficulty})")
        ai_player = AIPlayer(difficulty=ai_config.mcts_difficulty)
        column = ai_player.choose_move(game.board, game.current_player)

        # Log to TensorBoard
        if self.tb_monitor:
            decision_time_ms = (time.time() - move_start) * 1000

            # Try to get MCTS stats if available
            simulations = None
            if hasattr(ai_player, 'last_simulation_count'):
                simulations = ai_player.last_simulation_count

            self.tb_monitor.log_move(
                move_number=game.move_count + 1,
                player_type="MCTS",
                chosen_move=column,
                decision_time_ms=decision_time_ms,
                board_state=game.board.as_matrix(),
                mcts_simulations=simulations
            )

        return column

    def _handle_game_completion(self, game: Game):
        """
        Handle game completion: calculate achievements, log to TensorBoard, and notify consumer.
        """
        try:
            # Update player stats
            if game.player_1_metadata:
                game.player_1_metadata.games_played += 1
                if game.winner:
                    from connect4_game import Player
                    if game.winner == Player.PLAYER_1:
                        game.player_1_metadata.wins += 1

            if game.player_2_metadata:
                game.player_2_metadata.games_played += 1
                if game.winner:
                    from connect4_game import Player
                    if game.winner == Player.PLAYER_2:
                        game.player_2_metadata.wins += 1

            # Calculate achievements
            unlocks = self.achievement_service.calculate_unlocks(game)
            achievements = [unlock.to_dict() for unlock in unlocks]

            logger.info(f"Game {game.game_id} completed. {len(achievements)} achievements")

            # Log to TensorBoard
            if self.tb_monitor:
                from connect4_game import Player

                outcome = "draw" if game.is_draw else "win"
                winner_type = None

                if game.winner:
                    is_p1_winner = game.winner == Player.PLAYER_1
                    winner_type = self._get_player_type(game, is_player_1=is_p1_winner)

                p1_type = self._get_player_type(game, is_player_1=True)
                p2_type = self._get_player_type(game, is_player_1=False)

                duration = game.get_game_duration_seconds() or 0

                self.tb_monitor.log_game_outcome(
                    outcome=outcome,
                    winner_type=winner_type,
                    total_moves=game.move_count,
                    game_duration_seconds=duration,
                    player_1_type=p1_type,
                    player_2_type=p2_type
                )

                # Log comparative metrics every 10 games
                if self.tb_monitor.game_count % 10 == 0:
                    self.tb_monitor.log_comparative_metrics()

            # Prepare game outcome for platform
            if game.winner:
                from connect4_game import Player
                winner_id = game.player_1_id if game.winner == Player.PLAYER_1 else game.player_2_id
                winner_name = game.player_1_name if game.winner == Player.PLAYER_1 else game.player_2_name
                outcome_str = "WIN"
                winner_info = {"playerId": winner_id, "playerName": winner_name}
            else:
                outcome_str = "DRAW"
                winner_info = None

            stats = {
                "total_moves": game.move_count,
                "player_1_moves": game.player_1_moves,
                "player_2_moves": game.player_2_moves,
                "game_duration_seconds": game.get_game_duration_seconds(),
                "final_board": game.board.as_matrix()
            }

            # Notify message consumer
            if hasattr(game, '_message_consumer') and game._message_consumer:
                game._message_consumer.send_game_ended(
                    match_id=game.platform_game_id or game.game_id,
                    outcome=outcome_str,
                    winner=winner_info,
                    stats=stats,
                    achievements=achievements
                )

        except Exception as e:
            logger.error(f"Error handling game completion: {e}", exc_info=True)

    def reset_game(self, game_id: str) -> Game:
        """Reset a game to its initial state."""
        game = self.get_game(game_id)
        if not game:
            raise ValueError(f"Game {game_id} not found")

        game.reset()

        # Restart TensorBoard tracking
        if self.tb_monitor:
            p1_type = self._get_player_type(game, is_player_1=True)
            p2_type = self._get_player_type(game, is_player_1=False)
            self.tb_monitor.start_game(game.game_id, p1_type, p2_type)

        return game

    def delete_game(self, game_id: str) -> bool:
        """Delete a game instance."""
        if game_id in self.games:
            del self.games[game_id]
            logger.info(f"Deleted game: {game_id}")
            return True
        return False

    def get_game_count(self) -> int:
        """Get the number of active games."""
        return len(self.games)

    def close(self):
        """Close TensorBoard monitor and cleanup resources."""
        if self.tb_monitor:
            self.tb_monitor.close()
            logger.info("TensorBoard monitor closed")