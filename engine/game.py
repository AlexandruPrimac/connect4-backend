from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import uuid
import logging

from .board import Board, Player

logger = logging.getLogger(__name__)


@dataclass
class Game:
    """
    High-level game controller with game_id and player tracking.

    This class owns the Board and tracks turn information, winner, draw state,
    and player information for a single Connect 4 game.
    """

    game_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    board: Board = field(default_factory=Board)

    # Player information
    player_1_id: Optional[str] = None
    player_2_id: Optional[str] = None
    player_1_name: Optional[str] = None
    player_2_name: Optional[str] = None

    # Platform integration context (for telemetry)
    platform_game_id: Optional[str] = None  # Platform's game ID

    # Game state
    current_player: Player = Player.PLAYER_1
    winner: Optional[Player] = None
    is_draw: bool = False
    last_move: Optional[Dict[str, int]] = None  # {"row": int, "col": int}
    move_count: int = 0
    start_time: Optional[str] = None  # ISO format timestamp

    # Callback for platform messaging (set by GameMessageConsumer)
    _message_consumer: Optional[any] = field(default=None, repr=False)

    def set_players(self, player_1_id: str, player_2_id: str,
                    player_1_name: str = None, player_2_name: str = None,
                    platform_game_id: str = None) -> None:
        """Set player IDs and names for the game"""
        from datetime import datetime

        self.player_1_id = player_1_id
        self.player_2_id = player_2_id
        self.player_1_name = player_1_name or f"Player 1"
        self.player_2_name = player_2_name or f"Player 2"
        self.platform_game_id = platform_game_id
        self.start_time = datetime.utcnow().isoformat() + "Z"

        logger.info(f"Game started: {self.game_id}")
        logger.info(f"  Player 1: {self.player_1_id} ({self.player_1_name})")
        logger.info(f"  Player 2: {self.player_2_id} ({self.player_2_name})")
        if self.platform_game_id:
            logger.info(f"  Platform Game ID: {self.platform_game_id}")

    def reset(self) -> None:
        """Reset the game to the initial state."""
        self.board.reset()
        self.current_player = Player.PLAYER_1
        self.winner = None
        self.is_draw = False
        self.last_move = None
        self.move_count = 0

    def _switch_turn(self) -> None:
        """Switch turns between Player 1 and Player 2."""
        self.current_player = self.current_player.opponent

    def _get_current_player_id(self) -> Optional[str]:
        """Get the ID of the current player"""
        if self.current_player == Player.PLAYER_1:
            return self.player_1_id
        return self.player_2_id

    def _send_telemetry_event(self, event_type: str, event_data: Dict) -> None:
        """
        Placeholder for sending telemetry events to RabbitMQ.

        This will be replaced with actual RabbitMQ publishing later.
        For now, it just logs the event.
        """
        # Add platform context to all telemetry events
        enriched_data = {
            **event_data,
            "session_id": self.game_id,  # Connect4 game session ID
        }

        if self.platform_game_id:
            enriched_data["platform_game_id"] = self.platform_game_id

        logger.info(f"[RabbitMQ Placeholder] Event: {event_type}")
        logger.info(f"  Session ID: {self.game_id}")
        if self.platform_game_id:
            logger.info(f"  Platform Game ID: {self.platform_game_id}")
        logger.info(f"  Data: {enriched_data}")

    def apply_move(self, column: int) -> None:
        """
        Apply a move for the current player in the given column.

        Raises:
            ValueError: if the move is illegal (invalid column or full column).
        """
        if self.winner is not None or self.is_draw:
            raise ValueError("Game is already finished.")

        current_player_id = self._get_current_player_id()

        row = self.board.drop_piece(column, self.current_player)
        if row is None:
            raise ValueError(f"Invalid move in column {column}.")

        self.last_move = {"row": row, "col": column}
        self.move_count += 1

        # TODO: PLACEHOLDER - Send turn placed event to RabbitMQ
        self._send_telemetry_event("turn_placed", {
            "player_id": current_player_id,
            "player_number": self.current_player.value,
            "column": column,
            "row": row,
            "move_number": self.move_count,
            "board_state": self.board.as_matrix(),
        })

        # Check for winner
        if self.board.has_winner(self.current_player):
            self.winner = self.current_player

            # Send game won event to RabbitMQ
            winner_id = current_player_id
            self._send_telemetry_event("game_won", {
                "winner_player_id": winner_id,
                "winner_player_number": self.winner.value,
                "total_moves": self.move_count,
            })

            # Send GAME_ENDED message to platform if consumer is available
            self._send_game_ended_message()
            return

        # Check for draw
        if self.board.is_full():
            self.is_draw = True

            # Send game draw event to RabbitMQ
            self._send_telemetry_event("game_draw", {
                "total_moves": self.move_count,
            })

            # Send GAME_ENDED message to platform if consumer is available
            self._send_game_ended_message()
            return

        # Otherwise, continue game with the other player
        self._switch_turn()

    def get_valid_moves(self) -> List[int]:
        """Return a list of valid column indices for the next move."""
        if self.winner is not None or self.is_draw:
            return []
        return self.board.get_valid_columns()

    def is_finished(self) -> bool:
        """Return True if the game is over (win or draw)."""
        return self.winner is not None or self.is_draw

    def to_dict(self) -> Dict:
        """
        Serialize the current state of the game to a dictionary that can
        be returned as JSON by the web API.
        """
        return {
            "game_id": self.game_id,
            "board": self.board.as_matrix(),
            "current_player": self.current_player.value,
            "winner": None if self.winner is None else self.winner.value,
            "is_draw": self.is_draw,
            "last_move": self.last_move,
            "valid_moves": self.get_valid_moves(),
            "status": self._status_message(),
            "move_count": self.move_count,
            "player_1": {
                "id": self.player_1_id,
                "name": self.player_1_name,
            },
            "player_2": {
                "id": self.player_2_id,
                "name": self.player_2_name,
            },
        }

    def _status_message(self) -> str:
        """Human-readable status used by the frontend."""
        if self.winner is not None:
            winner_name = self.player_1_name if self.winner == Player.PLAYER_1 else self.player_2_name
            return f"{winner_name} wins!"
        if self.is_draw:
            return "It's a draw!"

        current_name = self.player_1_name if self.current_player == Player.PLAYER_1 else self.player_2_name
        return f"{current_name}'s turn"

    def _send_game_ended_message(self) -> None:
        """
        Send GAME_ENDED message to platform via the message consumer.

        This is called automatically when the game finishes (win or draw).
        """
        if not self._message_consumer:
            logger.debug("No message consumer attached, skipping GAME_ENDED message")
            return

        from datetime import datetime
        import json
        end_time = datetime.utcnow().isoformat() + "Z"

        # Calculate game duration in seconds
        duration = 0
        if self.start_time:
            try:
                from datetime import datetime
                start = datetime.fromisoformat(self.start_time.replace("Z", "+00:00"))
                end = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
                duration = int((end - start).total_seconds())
            except Exception as e:
                logger.warning(f"Could not calculate game duration: {e}")

        # Determine outcome and winner
        if self.is_draw:
            outcome = "DRAW"
            winner = None
        else:
            outcome = "WIN"
            winner = {
                "playerId": self.player_1_id if self.winner == Player.PLAYER_1 else self.player_2_id,
                "side": "P1" if self.winner == Player.PLAYER_1 else "P2"
            }

        # Prepare stats with finalBoard
        stats = {
            "duration": duration,
            "moves": self.move_count,
            "startTime": self.start_time,
            "endTime": end_time,
            "finalBoard": json.dumps(self.board.as_matrix())  # Convert board to JSON string
        }

        try:
            self._message_consumer.send_game_ended(
                match_id=self.game_id,
                outcome=outcome,
                winner=winner,
                stats=stats
            )
            logger.info(f"✅ Sent GAME_ENDED message for game {self.game_id}")
        except Exception as e:
            logger.error(f"Failed to send GAME_ENDED message: {e}")