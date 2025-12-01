"""
connect4_game.game
===================

This module defines the high level `Game` class for orchestrating a
Connect Four match.  It manages player identities, turn ordering,
tracking of winner/draw conditions and provides helper methods to
advance the game state.  The implementation mirrors the legacy game
logic supplied with the assignment but is packaged to be reusable as
part of the AI and dataset generation infrastructure.

The `Game` class encapsulates a `Board` instance from
``connect4_game.board`` and exposes convenience methods for applying
moves, resetting the game and serialising the current state to a
dictionary.  Telemetry and messaging hooks are present as stub
methods; these can be implemented to integrate with RabbitMQ or other
messaging frameworks when embedding the game into the broader
platform.
"""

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
    High-level game controller with a unique ``game_id`` and player
    tracking.

    This class owns the underlying :class:`Board` and tracks turn
    information, winner/draw state, and player metadata for a single
    Connect Four game.  A ``Game`` can be serialised to a dictionary
    for transmission over a wire (e.g. as JSON) and reset to its
    initial state to start a new match.
    """

    game_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    board: Board = field(default_factory=Board)
    # Player information
    player_1_id: Optional[str] = None
    player_2_id: Optional[str] = None
    player_1_name: Optional[str] = None
    player_2_name: Optional[str] = None
    # Platform integration context (for telemetry)
    platform_game_id: Optional[str] = None
    # Game state
    current_player: Player = Player.PLAYER_1
    winner: Optional[Player] = None
    is_draw: bool = False
    last_move: Optional[Dict[str, int]] = None  # {"row": int, "col": int}
    move_count: int = 0
    start_time: Optional[str] = None  # ISO format timestamp
    # Callback for platform messaging (set by GameMessageConsumer)
    _message_consumer: Optional[any] = field(default=None, repr=False)

    # ------------------------------------------------------------------
    # Player management
    # ------------------------------------------------------------------
    def set_players(self, player_1_id: str, player_2_id: str,
                    player_1_name: str = None, player_2_name: str = None,
                    platform_game_id: str = None) -> None:
        """Set player IDs and names for the game and initialise the
        start timestamp.

        Parameters
        ----------
        player_1_id, player_2_id : str
            Unique identifiers for the two players.
        player_1_name, player_2_name : str, optional
            Human friendly names to associate with the players.
        platform_game_id : str, optional
            External platform game identifier to propagate in telemetry.
        """
        from datetime import datetime
        self.player_1_id = player_1_id
        self.player_2_id = player_2_id
        self.player_1_name = player_1_name or "Player 1"
        self.player_2_name = player_2_name or "Player 2"
        self.platform_game_id = platform_game_id
        # Record ISO8601 UTC timestamp when the first player registers
        self.start_time = datetime.utcnow().isoformat() + "Z"
        logger.info(f"Game started: {self.game_id}")
        logger.info(f"  Player 1: {self.player_1_id} ({self.player_1_name})")
        logger.info(f"  Player 2: {self.player_2_id} ({self.player_2_name})")
        if self.platform_game_id:
            logger.info(f"  Platform Game ID: {self.platform_game_id}")

    # ------------------------------------------------------------------
    # Game lifecycle
    # ------------------------------------------------------------------
    def reset(self) -> None:
        """Reset the game to its initial state."""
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
        """Get the identifier of the player whose turn it currently is."""
        return self.player_1_id if self.current_player == Player.PLAYER_1 else self.player_2_id

    # ------------------------------------------------------------------
    # Telemetry hooks
    # ------------------------------------------------------------------
    def _send_telemetry_event(self, event_type: str, event_data: Dict) -> None:
        """
        Placeholder for sending telemetry events to a message bus.

        In the context of this standalone module the method simply logs
        event information.  When integrated into the full platform
        infrastructure this method should be overridden or replaced to
        publish events to RabbitMQ or another message queue.
        """
        enriched_data = {
            **event_data,
            "session_id": self.game_id,
        }
        if self.platform_game_id:
            enriched_data["platform_game_id"] = self.platform_game_id
        logger.info(f"[Telemetry] Event: {event_type} | Data: {enriched_data}")

    def _send_game_ended_message(self) -> None:
        """
        Notify any registered message consumer that the game has ended.

        When a consumer is configured via ``_message_consumer`` it will
        receive a ``GAME_ENDED`` message.  In standalone mode this is
        simply logged.  The messaging mechanism is intentionally kept
        decoupled from the game logic to simplify testing and reuse.
        """
        if self._message_consumer is not None:
            # The consumer interface is unspecified here; downstream
            # services should implement a ``game_ended`` method.
            try:
                self._message_consumer.game_ended(self)
            except Exception as exc:  # noqa: broad-except
                logger.exception("Error sending game ended message: %s", exc)
        else:
            logger.info(f"[Telemetry] Game {self.game_id} ended.")

    # ------------------------------------------------------------------
    # Game mechanics
    # ------------------------------------------------------------------
    def apply_move(self, column: int) -> None:
        """
        Apply a move for the current player in the given column.

        Parameters
        ----------
        column : int
            The column index (0-based) where the current player wishes to
            drop their piece.

        Raises
        ------
        ValueError
            If the game is already finished or the chosen move is
            illegal (either out of bounds or into a full column).
        """
        if self.winner is not None or self.is_draw:
            raise ValueError("Game is already finished.")
        current_player_id = self._get_current_player_id()
        row = self.board.drop_piece(column, self.current_player)
        if row is None:
            raise ValueError(f"Invalid move in column {column}.")
        self.last_move = {"row": row, "col": column}
        self.move_count += 1
        # Send telemetry for the move
        self._send_telemetry_event(
            "turn_placed",
            {
                "player_id": current_player_id,
                "player_number": self.current_player.value,
                "column": column,
                "row": row,
                "move_number": self.move_count,
                "board_state": self.board.as_matrix(),
            },
        )
        # Check for winner
        if self.board.has_winner(self.current_player):
            self.winner = self.current_player
            # Telemetry for win
            self._send_telemetry_event(
                "game_won",
                {
                    "winner_player_id": current_player_id,
                    "winner_player_number": self.winner.value,
                    "total_moves": self.move_count,
                },
            )
            # Notify consumer
            self._send_game_ended_message()
            return
        # Check for draw
        if self.board.is_full():
            self.is_draw = True
            self._send_telemetry_event(
                "game_draw",
                {
                    "total_moves": self.move_count,
                },
            )
            self._send_game_ended_message()
            return
        # Otherwise continue to next player
        self._switch_turn()

    def get_valid_moves(self) -> List[int]:
        """Return a list of valid column indices for the next move."""
        return [] if self.winner is not None or self.is_draw else self.board.get_valid_columns()

    def is_finished(self) -> bool:
        """Return ``True`` if the game is over (win or draw)."""
        return self.winner is not None or self.is_draw

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------
    def _status_message(self) -> str:
        """
        Internal helper to compute a human friendly status description
        based on the current game state.
        """
        if self.winner is not None:
            return f"Player {self.winner.value} wins!"
        if self.is_draw:
            return "Draw"
        return f"Player {self.current_player.value} to move"

    def to_dict(self) -> Dict:
        """
        Serialise the current state of the game to a dictionary that can
        be easily converted to JSON and returned via an API.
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