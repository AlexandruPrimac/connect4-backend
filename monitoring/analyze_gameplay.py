"""
Analysis script for generating comparative insights from TensorBoard logs.
Run this to generate a comprehensive analysis report.
"""
import json
import argparse
from pathlib import Path
from typing import Dict, List
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator


class GameplayAnalyzer:
    """Analyzes TensorBoard event logs to generate comparative insights."""

    def __init__(self, log_dir: str):
        """
        Initialize analyzer with TensorBoard log directory.

        Args:
            log_dir: Path to TensorBoard logs directory
        """
        self.log_dir = Path(log_dir)
        self.sessions = self._find_sessions()

    def _find_sessions(self) -> List[Path]:
        """Find all session directories in log_dir."""
        if not self.log_dir.exists():
            return []
        return [d for d in self.log_dir.iterdir() if d.is_dir()]

    def analyze_latest_session(self) -> Dict:
        """
        Analyze the most recent session.

        Returns:
            Dictionary with analysis results
        """
        if not self.sessions:
            return {"error": "No sessions found"}

        latest = max(self.sessions, key=lambda p: p.stat().st_mtime)
        print(f"Analyzing session: {latest.name}")

        ea = EventAccumulator(str(latest))
        ea.Reload()

        analysis = {
            "session": latest.name,
            "player_comparisons": self._analyze_player_types(ea),
            "matchup_analysis": self._analyze_matchups(ea),
            "speed_comparison": self._analyze_decision_times(ea),
            "move_patterns": self._analyze_move_patterns(ea),
        }

        return analysis

    def _analyze_player_types(self, ea: EventAccumulator) -> Dict:
        """Compare performance across player types."""
        player_types = ["HUMAN", "MCTS", "ML_MODEL"]
        results = {}

        for ptype in player_types:
            try:
                # Win rate
                win_rate_tag = f"Comparative/Win_Rate/{ptype}"
                if win_rate_tag in ea.Tags()["scalars"]:
                    events = ea.Scalars(win_rate_tag)
                    win_rate = events[-1].value if events else 0

                    # Decision time
                    time_tag = f"Comparative/Avg_Decision_Time/{ptype}"
                    avg_time = 0
                    if time_tag in ea.Tags()["scalars"]:
                        time_events = ea.Scalars(time_tag)
                        avg_time = time_events[-1].value if time_events else 0

                    results[ptype] = {
                        "win_rate": round(win_rate, 3),
                        "avg_decision_time_ms": round(avg_time, 2)
                    }
            except Exception as e:
                print(f"Error analyzing {ptype}: {e}")

        return results

    def _analyze_matchups(self, ea: EventAccumulator) -> Dict:
        """Analyze specific matchup results."""
        matchups = {}

        # Look for matchup tags
        scalar_tags = ea.Tags().get("scalars", [])
        matchup_tags = [t for t in scalar_tags if t.startswith("Matchups/")]

        for tag in matchup_tags:
            events = ea.Scalars(tag)
            if events:
                matchups[tag] = events[-1].value

        return matchups

    def _analyze_decision_times(self, ea: EventAccumulator) -> Dict:
        """Compare decision speeds across player types."""
        speed_data = {}

        for ptype in ["HUMAN", "MCTS", "ML_MODEL"]:
            tag = f"Decision_Time/{ptype}"
            if tag in ea.Tags().get("scalars", []):
                events = ea.Scalars(tag)
                if events:
                    times = [e.value for e in events]
                    speed_data[ptype] = {
                        "min_ms": round(min(times), 2),
                        "max_ms": round(max(times), 2),
                        "avg_ms": round(sum(times) / len(times), 2),
                        "total_moves": len(times)
                    }

        return speed_data

    def _analyze_move_patterns(self, ea: EventAccumulator) -> Dict:
        """Analyze move distribution patterns."""
        patterns = {}

        for ptype in ["HUMAN", "MCTS", "ML_MODEL"]:
            # Look for favorite column
            tag = f"Comparative/Favorite_Column/{ptype}"
            if tag in ea.Tags().get("scalars", []):
                events = ea.Scalars(tag)
                if events:
                    patterns[ptype] = {
                        "favorite_column": int(events[-1].value)
                    }

        return patterns

    def generate_report(self, output_file: str = "analysis_report.json"):
        """
        Generate and save comprehensive analysis report.

        Args:
            output_file: Output filename for JSON report
        """
        analysis = self.analyze_latest_session()

        # Save JSON report
        output_path = Path(output_file)
        with open(output_path, 'w') as f:
            json.dump(analysis, f, indent=2)

        print(f"\n✅ Analysis report saved to: {output_path}")

        # Print summary
        self._print_summary(analysis)

        return analysis

    def _print_summary(self, analysis: Dict):
        """Print human-readable summary of analysis."""
        print("\n" + "=" * 60)
        print("GAMEPLAY ANALYSIS SUMMARY")
        print("=" * 60)

        # Player comparisons
        if "player_comparisons" in analysis:
            print("\n📊 PLAYER TYPE COMPARISON:")
            for ptype, data in analysis["player_comparisons"].items():
                print(f"\n  {ptype}:")
                print(f"    Win Rate: {data.get('win_rate', 0) * 100:.1f}%")
                print(f"    Avg Decision Time: {data.get('avg_decision_time_ms', 0):.2f}ms")

        # Speed comparison
        if "speed_comparison" in analysis:
            print("\n⚡ SPEED COMPARISON:")
            for ptype, data in analysis["speed_comparison"].items():
                print(f"\n  {ptype}:")
                print(f"    Fastest: {data['min_ms']:.2f}ms")
                print(f"    Slowest: {data['max_ms']:.2f}ms")
                print(f"    Average: {data['avg_ms']:.2f}ms")
                print(f"    Total Moves: {data['total_moves']}")

        # Move patterns
        if "move_patterns" in analysis:
            print("\n🎯 MOVE PATTERNS:")
            for ptype, data in analysis["move_patterns"].items():
                print(f"  {ptype} favorite column: {data.get('favorite_column', 'N/A')}")

        print("\n" + "=" * 60)


def main():
    parser = argparse.ArgumentParser(description="Analyze Connect Four gameplay from TensorBoard logs")
    parser.add_argument(
        "--log-dir",
        default="runs/connect4",
        help="Path to TensorBoard log directory"
    )
    parser.add_argument(
        "--output",
        default="analysis_report.json",
        help="Output file for analysis report"
    )

    args = parser.parse_args()

    analyzer = GameplayAnalyzer(args.log_dir)
    analyzer.generate_report(args.output)


if __name__ == "__main__":
    main()