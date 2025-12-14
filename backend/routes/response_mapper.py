"""Response Mapper - converts domain entities to API response format.

Provides backwards compatibility with legacy API format while using
new domain models internally.
"""
from typing import Dict, List, Optional, Any
from connect4_game.board_optimised import BoardOptimised as Board, Player
from backend.domain import GameState, Move


class ResponseMapper:
    """Maps domain entities to legacy API response format.

    Provides backwards compatibility during transition from legacy
    Game class to new GameState domain model.
    """

    @staticmethod
    def game_state_to_dict(game_state: GameState) -> Dict[str, Any]:
        """Convert GameState to legacy Game.to_dict() format.

        This maintains backwards compatibility with existing API clients
        while using the new domain model internally.

        Args:
            game_state: Domain model to convert

        Returns:
            Dictionary in legacy Game format
        """
        # Reconstruct board from move history
        board = ResponseMapper._reconstruct_board(game_state)

        # Get last move info
        last_move = None
        if game_state.move_history:
            last_move_obj = game_state.move_history[-1]
            # Reconstruct row from board state
            row = ResponseMapper._find_move_row(
                board, last_move_obj.column, len(game_state.move_history)
            )
            last_move = {"row": row, "col": last_move_obj.column}

        # Determine current player (1 or 2)
        current_player = game_state.current_player_side

        # Determine winner (1, 2, or None)
        winner = None
        if game_state.winner_id:
            winner_info = game_state.get_player_by_id(game_state.winner_id)
            winner = winner_info.side

        # Check if draw
        is_draw = game_state.is_draw()

        # Get winning positions if there's a winner
        winning_positions = None
        if winner:
            player_enum = Player.PLAYER_1 if winner == 1 else Player.PLAYER_2
            positions = board.get_winning_positions(player_enum)
            if positions:
                winning_positions = positions

        # Build legacy format
        return {
            "game_id": game_state.game_id,
            "board": board.as_matrix(),
            "player_1_id": game_state.player_1.player_id,
            "player_2_id": game_state.player_2.player_id,
            "player_1_name": game_state.player_1.player_name,
            "player_2_name": game_state.player_2.player_name,
            "platform_game_id": None,  # Not stored in GameState yet
            "ai_difficulty": game_state.ai_difficulty,
            "current_player": current_player,
            "winner": winner,
            "is_draw": is_draw,
            "last_move": last_move,
            "winning_positions": winning_positions,
            "move_count": len(game_state.move_history),
            "player_1_moves": ResponseMapper._count_player_moves(game_state, game_state.player_1.player_id),
            "player_2_moves": ResponseMapper._count_player_moves(game_state, game_state.player_2.player_id),
            "start_time": game_state.created_at.isoformat() if game_state.created_at else None,
            "end_time": game_state.completed_at.isoformat() if game_state.completed_at else None,
        }

    @staticmethod
    def _reconstruct_board(game_state: GameState) -> Board:
        """Reconstruct board from move history.

        Args:
            game_state: Game state with move history

        Returns:
            Reconstructed board
        """
        board = Board()

        for move in game_state.move_history:
            # Determine which player made this move
            player_info = game_state.get_player_by_id(move.player_id)
            player = Player.PLAYER_1 if player_info.side == 1 else Player.PLAYER_2

            # Apply move
            board.drop_piece(move.column, player)

        return board

    @staticmethod
    def _find_move_row(board: Board, column: int, total_moves: int) -> int:
        """Find the row where a piece was placed in a column.

        Args:
            board: Current board state
            column: Column index
            total_moves: Total number of moves (for validation)

        Returns:
            Row index where piece was placed
        """
        # Count pieces in column (from bottom)
        matrix = board.as_matrix()
        row = 5  # Start from bottom (row 5 in 6-row board)

        for r in range(5, -1, -1):  # 5, 4, 3, 2, 1, 0
            if matrix[r][column] != 0:
                return r

        # Default to bottom row if column appears empty
        return 5

    @staticmethod
    def _count_player_moves(game_state: GameState, player_id: str) -> int:
        """Count moves made by a specific player.

        Args:
            game_state: Game state
            player_id: Player identifier

        Returns:
            Number of moves made by player
        """
        return sum(1 for move in game_state.move_history if move.player_id == player_id)
