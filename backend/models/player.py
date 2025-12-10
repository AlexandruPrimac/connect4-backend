"""
Player Model for Connect 4 Game

This module defines the Player dataclass used throughout the game system.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Player:
    """Player model representing a game participant"""
    player_id: str
    player_name: str
    side: str  # "1" or "2"
    player_type: str  # "HUMAN" or "AI"
    discriminator: Optional[str] = None
    pfp_url: Optional[str] = None
    wins: int = 0
    games_played: int = 0

    @classmethod
    def from_message(cls, player_data: dict) -> "Player":
        """
        Create a Player instance from a message dictionary.

        Args:
            player_data: Dictionary containing player information from the message

        Returns:
            Player instance

        Example player_data (from backend):
        {
            "playerId": "uuid",
            "playerName": "Alice",
            "side": 1,  # Can be integer 1, 2 or string "1", "2"
            "playerType": "HUMAN",
            "playerDiscriminator": "1234",
            "playerPfpUrl": "https://...",
            "playerWins": 5,
            "playerGamesPlayed": 10
        }

        Also supports alternative field names:
        "discriminator", "pfpUrl", "wins", "gamesPlayed"
        """
        # Convert side to string if it's an integer
        side_value = player_data.get("side", "1")
        if isinstance(side_value, int):
            side_value = str(side_value)

        # Handle both camelCase and regular field names
        # Backend sends: playerWins, playerGamesPlayed, playerDiscriminator, playerPfpUrl
        wins = player_data.get("playerWins") or player_data.get("wins", 0)
        games_played = player_data.get("playerGamesPlayed") or player_data.get("gamesPlayed", 0)
        discriminator = player_data.get("playerDiscriminator") or player_data.get("discriminator")
        pfp_url = player_data.get("playerPfpUrl") or player_data.get("pfpUrl")

        return cls(
            player_id=player_data.get("playerId", ""),
            player_name=player_data.get("playerName", "Player"),
            side=side_value,
            player_type=player_data.get("playerType", "HUMAN"),
            discriminator=discriminator,
            pfp_url=pfp_url,
            wins=wins if isinstance(wins, int) else 0,
            games_played=games_played if isinstance(games_played, int) else 0
        )

    def is_ai(self) -> bool:
        """
        Check if this player is an AI player.

        Returns:
            True if player_type is "AI", False otherwise
        """
        return self.player_type == "AI"

    def get_display_name(self) -> str:
        """
        Get the display name for this player.

        Returns:
            "name#discriminator" if discriminator exists, otherwise just "name"
        """
        if self.discriminator:
            return f"{self.player_name}#{self.discriminator}"
        return self.player_name

    def __repr__(self) -> str:
        """String representation of the Player"""
        return f"Player({self.get_display_name()}, side={self.side}, type={self.player_type})"
