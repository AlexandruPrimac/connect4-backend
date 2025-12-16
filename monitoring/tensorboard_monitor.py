"""
TensorBoard Monitor for Connect Four AI & ML Performance Tracking
Logs gameplay metrics, player decisions, and model performance for analysis.
"""
import logging
import time
from pathlib import Path
from typing import Optional, Dict, List, Any
from datetime import datetime
from torch.utils.tensorboard import SummaryWriter

logger = logging.getLogger(__name__)


class TensorBoardMonitor:
    """
    Monitors and logs game performance metrics to TensorBoard.
    Tracks different player types separately for comparative analysis.
    """

    def __init__(self, log_dir: str = "runs/connect4"):
        """
        Initialize TensorBoard monitor.

        Args:
            log_dir: Base directory for TensorBoard logs
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

        # Create timestamped run directory
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_dir = self.log_dir / f"session_{timestamp}"

        self.writer = SummaryWriter(str(run_dir))
        logger.info(f"TensorBoard logging to: {run_dir}")
        logger.info(f"Full path: {run_dir.absolute()}")

        # Verify directory was created
        if not run_dir.exists():
            logger.error(f"Failed to create log directory: {run_dir}")
        else:
            logger.info(f"✅ Log directory exists")

        # Tracking counters
        self.game_count = 0
        self.move_count = 0

        # Per-player-type statistics
        self.player_stats = {
            "HUMAN": {"moves": [], "decision_times": [], "games": 0, "wins": 0},
            "MCTS": {"moves": [], "decision_times": [], "games": 0, "wins": 0},
            "ML_MODEL": {"moves": [], "decision_times": [], "games": 0, "wins": 0},
        }

        # Current game tracking
        self.current_game_moves = []
        self.current_game_start = None

    def start_game(self, game_id: str, player_1_type: str, player_2_type: str):
        """
        Log the start of a new game.

        Args:
            game_id: Unique game identifier
            player_1_type: Type of player 1 (HUMAN/MCTS/ML_MODEL)
            player_2_type: Type of player 2 (HUMAN/MCTS/ML_MODEL)
        """
        self.game_count += 1
        self.current_game_moves = []
        self.current_game_start = time.time()

        self.writer.add_text(
            "Games/Info",
            f"Game {self.game_count}: {player_1_type} vs {player_2_type}",
            self.game_count
        )

        # Flush to disk immediately
        self.writer.flush()

        logger.info(f"Started tracking game {game_id} ({player_1_type} vs {player_2_type})")

    def log_move(
        self,
        move_number: int,
        player_type: str,
        chosen_move: int,
        decision_time_ms: float,
        board_state: Optional[List[List[int]]] = None,
        win_probability: Optional[float] = None,
        mcts_simulations: Optional[int] = None,
        top_moves: Optional[Dict[int, float]] = None
    ):
        """
        Log a single move with all relevant metrics.

        Args:
            move_number: The move number in the game
            player_type: HUMAN, MCTS, or ML_MODEL
            chosen_move: The column chosen (0-6)
            decision_time_ms: Time taken to make decision in milliseconds
            board_state: Current board state (optional, for visualization)
            win_probability: Predicted win probability (for ML models)
            mcts_simulations: Number of MCTS simulations run (for MCTS players)
            top_moves: Distribution of top move choices {column: score/probability}
        """
        self.move_count += 1

        # Log decision time
        self.writer.add_scalar(
            f"Decision_Time/{player_type}",
            decision_time_ms,
            self.move_count
        )

        # Log move distribution
        self.writer.add_scalar(
            f"Moves/Column_Chosen_{player_type}",
            chosen_move,
            self.move_count
        )

        # Track for statistics
        if player_type in self.player_stats:
            self.player_stats[player_type]["moves"].append(chosen_move)
            self.player_stats[player_type]["decision_times"].append(decision_time_ms)

        # Log ML-specific metrics
        if win_probability is not None:
            self.writer.add_scalar(
                f"ML_Metrics/Win_Probability",
                win_probability,
                self.move_count
            )

        # Log MCTS-specific metrics
        if mcts_simulations is not None:
            self.writer.add_scalar(
                f"MCTS_Metrics/Simulations",
                mcts_simulations,
                self.move_count
            )

        # Log top moves distribution
        if top_moves:
            for col, score in top_moves.items():
                self.writer.add_scalar(
                    f"Move_Distribution/{player_type}/Column_{col}",
                    score,
                    self.move_count
                )

        # Store move for game-level analysis
        self.current_game_moves.append({
            "move_number": move_number,
            "player_type": player_type,
            "column": chosen_move,
            "decision_time_ms": decision_time_ms,
            "win_probability": win_probability
        })

        # Flush every few moves to ensure data is written
        if self.move_count % 5 == 0:
            self.writer.flush()

    def log_game_outcome(
        self,
        outcome: str,
        winner_type: Optional[str],
        total_moves: int,
        game_duration_seconds: float,
        player_1_type: str,
        player_2_type: str
    ):
        """
        Log the outcome of a completed game.

        Args:
            outcome: "win" or "draw"
            winner_type: Type of winning player (HUMAN/MCTS/ML_MODEL) or None for draw
            total_moves: Total number of moves in the game
            game_duration_seconds: Total game duration
            player_1_type: Type of player 1
            player_2_type: Type of player 2
        """
        # Log game duration
        self.writer.add_scalar(
            "Game_Stats/Duration_Seconds",
            game_duration_seconds,
            self.game_count
        )

        # Log total moves
        self.writer.add_scalar(
            "Game_Stats/Total_Moves",
            total_moves,
            self.game_count
        )

        # Log outcome by player type
        if outcome == "win" and winner_type:
            self.writer.add_scalar(
                f"Outcomes/{winner_type}_Wins",
                1,
                self.game_count
            )

            if winner_type in self.player_stats:
                self.player_stats[winner_type]["wins"] += 1
                self.player_stats[winner_type]["games"] += 1
        else:
            self.writer.add_scalar(
                "Outcomes/Draws",
                1,
                self.game_count
            )

        # Update games played for both players
        for ptype in [player_1_type, player_2_type]:
            if ptype in self.player_stats:
                self.player_stats[ptype]["games"] += 1

        # Log matchup-specific outcome
        matchup = f"{player_1_type}_vs_{player_2_type}"
        self.writer.add_scalar(
            f"Matchups/{matchup}/Games",
            1,
            self.game_count
        )

        if outcome == "win" and winner_type:
            self.writer.add_scalar(
                f"Matchups/{matchup}/{winner_type}_Wins",
                1,
                self.game_count
            )

        # CRITICAL: Flush after every game completion
        self.writer.flush()

        logger.info(f"Game {self.game_count} ended: {outcome} ({winner_type})")

    def log_comparative_metrics(self):
        """
        Log comparative statistics across player types.
        Should be called periodically or at end of session.
        """
        for player_type, stats in self.player_stats.items():
            if stats["games"] > 0:
                # Win rate
                win_rate = stats["wins"] / stats["games"]
                self.writer.add_scalar(
                    f"Comparative/Win_Rate/{player_type}",
                    win_rate,
                    self.game_count
                )

                # Average decision time
                if stats["decision_times"]:
                    avg_time = sum(stats["decision_times"]) / len(stats["decision_times"])
                    self.writer.add_scalar(
                        f"Comparative/Avg_Decision_Time/{player_type}",
                        avg_time,
                        self.game_count
                    )

                # Move distribution statistics
                if stats["moves"]:
                    # Most common column
                    from collections import Counter
                    move_counts = Counter(stats["moves"])
                    most_common = move_counts.most_common(1)[0][0]

                    self.writer.add_scalar(
                        f"Comparative/Favorite_Column/{player_type}",
                        most_common,
                        self.game_count
                    )

        # Flush after logging comparative metrics
        self.writer.flush()

    def create_comparison_report(self) -> Dict[str, Any]:
        """
        Generate a comprehensive comparison report.

        Returns:
            Dictionary with comparative statistics
        """
        report = {
            "total_games": self.game_count,
            "total_moves": self.move_count,
            "player_comparisons": {}
        }

        for player_type, stats in self.player_stats.items():
            if stats["games"] > 0:
                report["player_comparisons"][player_type] = {
                    "games_played": stats["games"],
                    "wins": stats["wins"],
                    "win_rate": stats["wins"] / stats["games"],
                    "avg_decision_time_ms": (
                        sum(stats["decision_times"]) / len(stats["decision_times"])
                        if stats["decision_times"] else 0
                    ),
                    "total_moves": len(stats["moves"])
                }

        return report

    def debug_check_files(self):
        """Debug method to check if event files are being created."""
        import os

        logger.info("Checking TensorBoard files...")
        logger.info(f"Base log dir: {self.log_dir.absolute()}")

        if not self.log_dir.exists():
            logger.error("❌ Log directory does not exist!")
            return

        # Find session directories
        sessions = [d for d in self.log_dir.iterdir() if d.is_dir()]
        logger.info(f"Found {len(sessions)} session(s)")

        for session in sessions:
            logger.info(f"  Session: {session.name}")
            files = list(session.iterdir())
            logger.info(f"    Files: {len(files)}")
            for f in files:
                size = f.stat().st_size
                logger.info(f"      {f.name} ({size} bytes)")

        # Force flush
        self.writer.flush()
        logger.info("✅ Flushed writer")

    def close(self):
        """Close the TensorBoard writer and log final statistics."""
        # Log final comparative metrics
        self.log_comparative_metrics()

        # Generate and log comparison report
        report = self.create_comparison_report()
        report_text = "\n".join([
            f"{k}: {v}" for k, v in report.items()
        ])
        self.writer.add_text("Final_Report", report_text, self.game_count)

        self.writer.close()
        logger.info("TensorBoard monitor closed")