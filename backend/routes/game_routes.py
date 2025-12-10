"""
Game-related API routes.
"""
import logging
from fastapi import APIRouter, HTTPException
from backend.models import CreateGameRequest, MoveRequest, AIMoveRequest
from backend.services import GameService
from connect4_ai.player_optimised import AIPlayer

# Import the optimised AI player.  The old placeholder AI in the engine has
# been archived.  ``connect4_ai.AIPlayer`` uses a performant MCTS-based
# implementation.


logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/games", tags=["games"])

# Game service instance (will be injected)
game_service = GameService()


def set_game_service(service: GameService):
    """Set the game service instance"""
    global game_service
    game_service = service


@router.get("/")
def list_games():
    """List all active games"""
    games = game_service.list_games()
    return {
        "total_games": len(games),
        "games": [game.to_dict() for game in games.values()]
    }


@router.post("/")
def create_game(request: CreateGameRequest):
    """
    Create a new game instance.

    If session_id is provided, uses that ID (platform-controlled).
    Otherwise generates a new UUID.

    Returns the game state including game_id.
    """
    try:
        game = game_service.create_game(request)
        return game.to_dict()
    except Exception as e:
        logger.error(f"Error creating game: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{game_id}")
def get_game_state(game_id: str):
    """Get the current state of a specific game"""
    game = game_service.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found")

    return game.to_dict()


@router.post("/{game_id}/move")
def post_move(game_id: str, move: MoveRequest):
    """
    Apply a move for the current player.

    The move is logged via telemetry (RabbitMQ placeholder).
    """
    try:
        game = game_service.apply_move(game_id, move)
        return game.to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as e:
        logger.error(f"Error applying move: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{game_id}/ai-move")
def post_ai_move(game_id: str, ai_request: AIMoveRequest = None):
    """
    Let the AI make a move for the current player.

    TODO: This is a placeholder. Will be replaced with actual AI/ML model.
    """
    game = game_service.get_game(game_id)
    if not game:
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found")

    if game.is_finished():
        raise HTTPException(status_code=400, detail="Game is already finished")

    # Get difficulty from request or default
    difficulty = ai_request.difficulty if ai_request else 5

    # Store AI difficulty in game for achievement tracking
    if game.ai_difficulty is None:
        game.ai_difficulty = difficulty

    # Instantiate an optimised AI player using the requested difficulty.
    ai_player = AIPlayer(difficulty=difficulty)
    column = ai_player.choose_move(game.board, game.current_player)

    if column is None:
        raise HTTPException(status_code=400, detail="No valid moves available")

    try:
        game = game_service.apply_move(game_id, MoveRequest(column=column))
        return {
            "ai_column": column,
            "state": game.to_dict()
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{game_id}/reset")
def post_reset(game_id: str):
    """
    Reset a game to its initial state.
    Keeps the same game_id and players.
    """
    try:
        game = game_service.reset_game(game_id)
        return game.to_dict()
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/{game_id}")
def delete_game(game_id: str):
    """Delete a game instance"""
    deleted = game_service.delete_game(game_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found")

    return {"message": "Game deleted", "game_id": game_id}
