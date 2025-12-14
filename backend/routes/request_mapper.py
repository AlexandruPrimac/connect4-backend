"""Request Mapper - converts API requests to domain entities.

Translates HTTP request models to rich domain entities that
encapsulate business logic.
"""
from backend.models import CreateGameRequest
from backend.domain import PlayerInfo
from backend.domain.enums import PlayerType


class RequestMapper:
    """Maps API requests to domain entities.

    Responsible for translating between presentation layer
    (HTTP requests) and domain layer (rich entities).
    """

    @staticmethod
    def create_game_request_to_players(
        request: CreateGameRequest
    ) -> tuple[PlayerInfo, PlayerInfo]:
        """Convert CreateGameRequest to PlayerInfo entities.

        Args:
            request: API request with player information

        Returns:
            Tuple of (player_1, player_2) PlayerInfo entities

        Note:
            Currently assumes human players unless AI difficulty is set.
            In future, could check player_type field in request.
        """
        # Determine player types
        # If ai_difficulty is set, assume player 2 is AI
        player_1_type = PlayerType.HUMAN
        player_2_type = PlayerType.AI if request.ai_difficulty else PlayerType.HUMAN

        # Create player entities
        player_1 = PlayerInfo(
            player_id=request.player_1_id or "player-1",
            player_name=request.player_1_name or "Player 1",
            side=1,
            player_type=player_1_type
        )

        player_2 = PlayerInfo(
            player_id=request.player_2_id or "ai-player",
            player_name=request.player_2_name or ("AI" if player_2_type == PlayerType.AI else "Player 2"),
            side=2,
            player_type=player_2_type
        )

        return player_1, player_2
