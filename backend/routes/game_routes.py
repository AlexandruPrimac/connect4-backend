"""Game Routes (Refactored) - thin presentation layer following clean architecture.

Responsibilities (ONLY):
- HTTP request/response handling
- Input validation
- Delegate to services
- Convert between API models and domain entities

Does NOT contain:
- Business logic (delegated to services)
- Data access (delegated to repositories via services)
- AI logic (delegated to AI service)
"""
import logging
from fastapi import APIRouter, HTTPException, Depends
from backend.models import CreateGameRequest, MoveRequest, AIMoveRequest
from backend.services.implementations import GameServiceImpl, AIServiceImpl
from backend.services.ai_strategies import AIStrategyFactory
from backend.repositories.implementations import InMemoryGameRepository
from backend.repositories.exceptions import GameNotFoundError, GameAlreadyExistsError
from backend.routes.request_mapper import RequestMapper
from backend.routes.response_mapper import ResponseMapper

logger = logging.getLogger(__name__)

# Create router
router = APIRouter(prefix="/games", tags=["games"])

# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================
# In production, these would be injected via dependency injection container
# For now, we'll create singletons

_repository = InMemoryGameRepository()
_strategy_factory = AIStrategyFactory()
_ai_service = AIServiceImpl(_strategy_factory)
_game_service = GameServiceImpl(_repository, _ai_service)


def get_game_service() -> GameServiceImpl:
    """Dependency injection for game service."""
    return _game_service


def get_ai_service() -> AIServiceImpl:
    """Dependency injection for AI service."""
    return _ai_service


# ============================================================================
# ROUTES - Thin controllers that delegate to services
# ============================================================================


@router.get("/")
def list_games(game_service: GameServiceImpl = Depends(get_game_service)):
    """List all active games.

    Thin controller: just fetches from service and returns.
    """
    try:
        games = game_service.get_all_games()
        return {
            "total_games": len(games),
            "games": [ResponseMapper.game_state_to_dict(game) for game in games]
        }
    except Exception as e:
        logger.error(f"Error listing games: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/")
def create_game(
    request: CreateGameRequest,
    game_service: GameServiceImpl = Depends(get_game_service)
):
    """Create a new game instance.

    Thin controller:
    1. Validate input (FastAPI does this via Pydantic)
    2. Convert request to domain entities
    3. Delegate to service
    4. Convert response
    """
    try:
        # Convert request to domain entities
        player_1, player_2 = RequestMapper.create_game_request_to_players(request)

        # Delegate to service
        game = game_service.create_game(
            player_1=player_1,
            player_2=player_2,
            game_id=request.session_id,
            ai_difficulty=request.ai_difficulty
        )

        # Convert to response format
        return ResponseMapper.game_state_to_dict(game)

    except GameAlreadyExistsError as e:
        raise HTTPException(status_code=409, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating game: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{game_id}")
def get_game_state(
    game_id: str,
    game_service: GameServiceImpl = Depends(get_game_service)
):
    """Get the current state of a specific game.

    Thin controller: fetch from service and return.
    """
    try:
        game = game_service.get_game(game_id)
        return ResponseMapper.game_state_to_dict(game)

    except GameNotFoundError:
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found")
    except Exception as e:
        logger.error(f"Error getting game: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{game_id}/move")
def post_move(
    game_id: str,
    move: MoveRequest,
    game_service: GameServiceImpl = Depends(get_game_service)
):
    """Apply a move for a player.

    Thin controller:
    1. Validate input
    2. Delegate to service (which handles AI auto-response)
    3. Return result
    """
    try:
        # Validate column
        if not (0 <= move.column <= 6):
            raise HTTPException(
                status_code=400,
                detail=f"Invalid column {move.column}, must be 0-6"
            )

        # Get current game to determine player
        game = game_service.get_game(game_id)
        current_player = game.get_current_player()

        # Apply move (service will auto-trigger AI if needed)
        updated_game = game_service.apply_move(
            game_id=game_id,
            column=move.column,
            player_id=current_player.player_id
        )

        return ResponseMapper.game_state_to_dict(updated_game)

    except GameNotFoundError:
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error applying move: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{game_id}/ai-move")
def post_ai_move(
    game_id: str,
    ai_request: AIMoveRequest = None,
    game_service: GameServiceImpl = Depends(get_game_service),
    ai_service: AIServiceImpl = Depends(get_ai_service)
):
    """Request AI to make a move.

    Thin controller:
    1. Validate game state
    2. Delegate to AI service for move selection
    3. Delegate to game service to apply move
    4. Return result

    Note: This endpoint is mainly for testing. In normal gameplay,
    AI moves are automatically triggered by the apply_move endpoint.
    """
    try:
        # Get game
        game = game_service.get_game(game_id)

        # Validate game not finished
        if game.is_finished():
            raise HTTPException(status_code=400, detail="Game is already finished")

        # Get difficulty
        difficulty = ai_request.difficulty if ai_request else None

        # Select AI move (delegates to AI service)
        column = ai_service.select_move(game, difficulty)

        # Apply move (delegates to game service)
        current_player = game.get_current_player()
        updated_game = game_service.apply_move(
            game_id=game_id,
            column=column,
            player_id=current_player.player_id
        )

        return {
            "ai_column": column,
            "state": ResponseMapper.game_state_to_dict(updated_game)
        }

    except GameNotFoundError:
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error applying AI move: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{game_id}/reset")
def post_reset(
    game_id: str,
    game_service: GameServiceImpl = Depends(get_game_service)
):
    """Reset a game to its initial state.

    Thin controller: delegate to service.
    """
    try:
        game = game_service.reset_game(game_id)
        return ResponseMapper.game_state_to_dict(game)

    except GameNotFoundError:
        raise HTTPException(status_code=404, detail=f"Game {game_id} not found")
    except Exception as e:
        logger.error(f"Error resetting game: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{game_id}")
def delete_game(
    game_id: str,
    game_service: GameServiceImpl = Depends(get_game_service)
):
    """Delete a game instance.

    Thin controller: delegate to service.
    """
    try:
        deleted = game_service.delete_game(game_id)
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Game {game_id} not found")

        return {"message": "Game deleted", "game_id": game_id}

    except Exception as e:
        logger.error(f"Error deleting game: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
