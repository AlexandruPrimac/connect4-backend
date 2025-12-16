"""
Quick test script to verify TensorBoard logging works.
Run this to troubleshoot file creation issues.
"""
import time
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from tensorboard_monitor import TensorBoardMonitor

logger = logging.getLogger(__name__)


def test_basic_logging():
    """Test basic TensorBoard functionality."""
    print("\n" + "=" * 60)
    print("TESTING TENSORBOARD LOGGING")
    print("=" * 60)

    # Create monitor
    monitor = TensorBoardMonitor(log_dir="runs/test_tb")

    print("\n1. Starting game...")
    monitor.start_game("test_game_1", "HUMAN", "MCTS")

    print("2. Logging some moves...")
    for i in range(5):
        monitor.log_move(
            move_number=i + 1,
            player_type="HUMAN" if i % 2 == 0 else "MCTS",
            chosen_move=i % 7,
            decision_time_ms=100.0 + i * 50,
            win_probability=0.5 if i % 2 == 0 else None
        )
        print(f"   Logged move {i + 1}")

    print("3. Logging game outcome...")
    monitor.log_game_outcome(
        outcome="win",
        winner_type="MCTS",
        total_moves=5,
        game_duration_seconds=10.5,
        player_1_type="HUMAN",
        player_2_type="MCTS"
    )

    print("4. Checking files...")
    monitor.debug_check_files()

    print("5. Closing monitor...")
    monitor.close()

    # Check if files exist
    log_dir = Path("runs/test_tb")
    if log_dir.exists():
        sessions = list(log_dir.iterdir())
        if sessions:
            session = sessions[0]
            files = list(session.iterdir())

            print("\n" + "=" * 60)
            print("RESULTS")
            print("=" * 60)
            print(f"✅ Session directory created: {session.name}")
            print(f"✅ Files created: {len(files)}")

            for f in files:
                size = f.stat().st_size
                print(f"   - {f.name} ({size:,} bytes)")

            if files and all(f.stat().st_size > 0 for f in files):
                print("\n✅ SUCCESS! TensorBoard logging is working!")
                print("\nTo view results:")
                print(f"  tensorboard --logdir={log_dir}")
                print("  Then open: http://localhost:6006")
            else:
                print("\n⚠️  Files created but some are empty!")
        else:
            print("\n❌ ERROR: No session directory created!")
    else:
        print("\n❌ ERROR: Log directory not created!")

    print("=" * 60 + "\n")


if __name__ == "__main__":
    test_basic_logging()