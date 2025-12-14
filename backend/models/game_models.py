"""
Pydantic models for game-related requests and responses.
"""
from pydantic import BaseModel
from typing import Optional


class CreateGameRequest(BaseModel):
    """Request to create a new game"""
    player_1_id: str
    player_2_id: str
    player_1_name: Optional[str] = None
    player_2_name: Optional[str] = None
    # AI configuration
    ai_difficulty: Optional[int] = None  # Optional: AI difficulty (1-10) if playing against AI
    # Platform integration fields (optional)
    platform_game_id: Optional[str] = None  # Platform's game ID for telemetry
    session_id: Optional[str] = None  # Optional: Platform-provided session ID


class MoveRequest(BaseModel):
    """Request to make a move"""
    column: int
    # Platform context (optional)
    platform_game_id: Optional[str] = None
    platform_player_id: Optional[str] = None


class AIMoveRequest(BaseModel):
    """Request for AI to make a move"""
    difficulty: Optional[int] = 5  # 1-10
