from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
import uuid
import logging
from datetime import datetime

from .board_optimised import BoardOptimised, Player

logger = logging.getLogger(__name__)

@dataclass
class GameOptimised:
    game_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    board: BoardOptimised = field(default_factory=BoardOptimised)

    # TensorBoard monitor
    _tb_monitor: Optional[Any] = None

    player_1_id: Optional[str] = None
    player_2_id: Optional[str] = None
    player_1_name: Optional[str] = None
    player_2_name: Optional[str] = None
    platform_game_id: Optional[str] = None
    ai_difficulty: Optional[int] = None  # AI difficulty level (1-10) if playing against AI

    # Player metadata objects (from backend.models.Player)
    player_1_metadata: Optional[Any] = None
    player_2_metadata: Optional[Any] = None

    current_player: Player = Player.PLAYER_1
    winner: Optional[Player] = None
    is_draw: bool = False
    last_move: Optional[Dict[str, int]] = None
    winning_positions: Optional[List[Dict[str, int]]] = None
    move_count: int = 0

    # Game timing
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    # Individual player move tracking
    player_1_moves: int = 0
    player_2_moves: int = 0

    # Optional callback for move notifications (for telemetry/logging)
    _move_callback: Optional[Any] = None
    _message_consumer: Optional[Any] = None

    # Setters
    def set_tensorboard_monitor(self, monitor):
        self._tb_monitor = monitor

    def set_players(self, p1: str, p2: str, player_1_name=None, player_2_name=None, platform_game_id=None):
        self.player_1_id = p1
        self.player_2_id = p2
        self.player_1_name = player_1_name or "Player 1"
        self.player_2_name = player_2_name or "Player 2"
        self.platform_game_id = platform_game_id
        # Start the game timer when players are set
        if self.start_time is None:
            self.start_time = datetime.utcnow()

    def reset(self):
        self.board.reset()
        self.current_player = Player.PLAYER_1
        self.winner = None
        self.is_draw = False
        self.last_move = None
        self.winning_positions = None
        self.move_count = 0
        self.player_1_moves = 0
        self.player_2_moves = 0
        self.start_time = datetime.utcnow()
        self.end_time = None

    def apply_move(self, column: int):
        if self.is_finished():
            raise ValueError("Game already finished")

        row = self.board.drop_piece(column, self.current_player)
        if row is None:
            raise ValueError(f"Invalid move {column}")

        self.last_move = {"row": row, "col": column}
        self.move_count += 1

        if self._tb_monitor:
            self._tb_monitor.log_move(
                move_number=self.move_count,
                chosen_move=column,
                decision_time_ms=0.0,  # set by caller if needed
                win_probability=None,  # filled externally for ML players
            )

        # Track individual player moves
        if self.current_player == Player.PLAYER_1:
            self.player_1_moves += 1
        else:
            self.player_2_moves += 1

        # Notify move callback for telemetry/logging (if set)
        if self._message_consumer and hasattr(self._message_consumer, 'rabbitmq_service'):
            try:
                # Determine player info
                player_metadata = self.player_1_metadata if self.current_player == Player.PLAYER_1 else self.player_2_metadata
                if player_metadata:
                    self._message_consumer.rabbitmq_service.send_move_played(
                        match_id=self.platform_game_id or self.game_id,
                        player_id=player_metadata.player_id,
                        player_name=player_metadata.player_name,
                        player_type=player_metadata.player_type,
                        column=column,
                        row=row,
                        move_number=self.move_count,
                        board_state=self.board.as_matrix()
                    )
            except Exception as e:
                logger.warning(f"Failed to send move telemetry: {e}")

        if self.board.has_winner(self.current_player):
            self.winner = self.current_player
            positions = self.board.get_winning_positions(self.current_player)
            self.winning_positions = positions or None
            self.end_time = datetime.utcnow()
            if self._tb_monitor:
                self._tb_monitor.log_outcome("win", self.game_id)
            return

        if self.board.is_full():
            self.is_draw = True
            self.winning_positions = None
            self.end_time = datetime.utcnow()
            if self._tb_monitor:
                self._tb_monitor.log_outcome("draw", self.game_id)
            return

        self.current_player = self.current_player.opponent

    def get_valid_moves(self) -> List[int]:
        return self.board.get_valid_columns() if not self.is_finished() else []

    def is_finished(self) -> bool:
        return self.winner is not None or self.is_draw

    def get_game_duration_seconds(self) -> Optional[float]:
        """
        Calculate the game duration in seconds.

        Returns:
            Game duration in seconds, or None if game hasn't started/ended
        """
        if self.start_time is None:
            return None

        end = self.end_time if self.end_time is not None else datetime.utcnow()
        duration = (end - self.start_time).total_seconds()
        return round(duration, 2)

    def get_player_metadata(self, player_id: str) -> Optional[Any]:
        """
        Get player metadata for a given player ID.

        Args:
            player_id: The player ID to look up

        Returns:
            Player metadata object if found, None otherwise
        """
        if self.player_1_metadata and self.player_1_metadata.player_id == player_id:
            return self.player_1_metadata
        if self.player_2_metadata and self.player_2_metadata.player_id == player_id:
            return self.player_2_metadata
        return None

    def is_current_player_ai(self) -> bool:
        """
        Check if the current player is an AI.

        Returns:
            True if current player is AI, False otherwise
        """
        if self.current_player == Player.PLAYER_1:
            return self.player_1_metadata and self.player_1_metadata.is_ai()
        else:
            return self.player_2_metadata and self.player_2_metadata.is_ai()

    def to_dict(self) -> Dict:
        result = {
            "game_id": self.game_id,
            "board": self.board.as_matrix(),
            "current_player": self.current_player.value,
            "winner": None if self.winner is None else self.winner.value,
            "is_draw": self.is_draw,
            "last_move": self.last_move,
            "winning_positions": self.winning_positions,
            "valid_moves": self.get_valid_moves(),
            "move_count": self.move_count,
        }

        # Add player metadata if available
        players = []
        if self.player_1_metadata:
            players.append({
                "playerId": self.player_1_metadata.player_id,
                "playerName": self.player_1_metadata.player_name,
                "side": self.player_1_metadata.side,
                "playerType": self.player_1_metadata.player_type,
                "discriminator": self.player_1_metadata.discriminator,
                "pfpUrl": self.player_1_metadata.pfp_url,
                "wins": self.player_1_metadata.wins,
                "gamesPlayed": self.player_1_metadata.games_played,
            })
        if self.player_2_metadata:
            players.append({
                "playerId": self.player_2_metadata.player_id,
                "playerName": self.player_2_metadata.player_name,
                "side": self.player_2_metadata.side,
                "playerType": self.player_2_metadata.player_type,
                "discriminator": self.player_2_metadata.discriminator,
                "pfpUrl": self.player_2_metadata.pfp_url,
                "wins": self.player_2_metadata.wins,
                "gamesPlayed": self.player_2_metadata.games_played,
            })

        if players:
            result["players"] = players

        return result
