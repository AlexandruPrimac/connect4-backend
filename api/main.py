"""
api.main
========
FastAPI service exposing two ML models with multi-difficulty support:

POST /policy?difficulty=5
POST /win-prob?difficulty=8
"""

from __future__ import annotations

import os
import joblib
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, validator
from typing import List, Dict
import pandas as pd

app = FastAPI(title="Connect4 ML API", version="2.1.0")


# -----------------------------------------------------------------------------
# MODEL LOADING CACHE (difficulty → {policy, winprob})
# -----------------------------------------------------------------------------

_MODEL_CACHE: Dict[int, Dict[str, object]] = {}


def _load_single_model(path: str):
    """Safely load one model."""
    if not os.path.exists(path):
        print(f"[WARNING] Model missing: {path}")
        return None

    try:
        print(f"[INFO] Loading model: {path}")
        return joblib.load(path)
    except Exception as exc:
        print(f"[ERROR] Failed loading {path}: {exc}")
        return None


def load_models_for_difficulty(difficulty: int):
    """Load or reuse cached models for given difficulty."""

    if difficulty in _MODEL_CACHE:
        return _MODEL_CACHE[difficulty]

    policy_path = f"models/policy_model_{difficulty}.joblib"
    winprob_path = f"models/winprob_model_{difficulty}.joblib"

    models = {
        "policy": _load_single_model(policy_path),
        "winprob": _load_single_model(winprob_path),
    }

    _MODEL_CACHE[difficulty] = models
    return models


# -----------------------------------------------------------------------------
# STARTUP WARMUP (preload models + force a dummy prediction)
# -----------------------------------------------------------------------------

@app.on_event("startup")
def warmup_models():
    """Preload models for difficulty 1 and 3 and run a dummy prediction."""
    print("\n[INFO] === MODEL WARMUP (difficulties 1, 3 and 6) ===")

    difficulties_to_warm = [1, 3, 6]

    # Minimal dummy input
    dummy_features = {f"cell_{i}": 0 for i in range(42)}
    dummy_features["player_to_move"] = 1
    dummy_df = pd.DataFrame([dummy_features])

    def warm_single(difficulty: int, kind: str, model):
        if model is None:
            print(f"[WARN] Cannot warm difficulty {difficulty} ({kind}) — model missing.")
            return
        try:
            if kind == "policy":
                model.predict(dummy_df)
            else:
                model.predict_proba(dummy_df)
            print(f"[OK] Warmed {kind} model (difficulty {difficulty})")
        except Exception as exc:
            print(f"[ERROR] Warmup failed for {kind} difficulty {difficulty}: {exc}")

    for diff in difficulties_to_warm:
        models = load_models_for_difficulty(diff)
        warm_single(diff, "policy", models["policy"])
        warm_single(diff, "winprob", models["winprob"])

    print("[INFO] === WARMUP COMPLETE ===\n")


# -----------------------------------------------------------------------------
# REQUEST SCHEMA
# -----------------------------------------------------------------------------

class BoardState(BaseModel):
    board: List[List[int]]
    player_to_move: int

    @validator("board")
    def validate_board(cls, v):
        if len(v) != 6 or any(len(row) != 7 for row in v):
            raise ValueError("Board must be a 6×7 matrix")
        for row in v:
            for c in row:
                if c not in (0, 1, 2):
                    raise ValueError("Cells must be 0, 1, or 2")
        return v

    @validator("player_to_move")
    def validate_player(cls, v):
        if v not in (1, 2):
            raise ValueError("player_to_move must be 1 or 2")
        return v


# -----------------------------------------------------------------------------
# HELPERS
# -----------------------------------------------------------------------------

def _flatten(board: List[List[int]]) -> List[int]:
    return [c for row in board for c in row]


def _build_feature_vector(state: BoardState) -> pd.DataFrame:
    flat = _flatten(state.board)
    features = {f"cell_{i}": v for i, v in enumerate(flat)}
    features["player_to_move"] = state.player_to_move
    return pd.DataFrame([features])


# -----------------------------------------------------------------------------
# ENDPOINTS
# -----------------------------------------------------------------------------

@app.post("/policy")
def policy_endpoint(
    state: BoardState,
    difficulty: int = Query(1, ge=1, le=10, description="AI difficulty 1–10"),
):
    models = load_models_for_difficulty(difficulty)
    model = models["policy"]

    if model is None:
        raise HTTPException(503, f"No policy model for difficulty {difficulty}")

    X = _build_feature_vector(state)

    try:
        move = int(model.predict(X)[0])
    except Exception as exc:
        raise HTTPException(500, f"Prediction error: {exc}")

    return {"move": move, "difficulty_used": difficulty}


@app.post("/win-prob")
def winprob_endpoint(
    state: BoardState,
    difficulty: int = Query(1, ge=1, le=10, description="AI difficulty 1–10"),
):
    models = load_models_for_difficulty(difficulty)
    model = models["winprob"]

    if model is None:
        raise HTTPException(503, f"No win-prob model for difficulty {difficulty}")

    X = _build_feature_vector(state)

    try:
        proba = model.predict_proba(X)[0]
        classes = list(model.classes_)
        win_idx = classes.index(2) if 2 in classes else None
        win_prob = float(proba[win_idx]) if win_idx is not None else 0.5
    except Exception as exc:
        raise HTTPException(500, f"Prediction error: {exc}")

    return {"win_probability": win_prob, "difficulty_used": difficulty}
