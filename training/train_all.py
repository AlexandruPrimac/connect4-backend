"""
train_all.py
============

Train BOTH the policy imitation model AND the win-probability model
using a single command:

Example:
    python training/train_all.py --data data/processed/myset.parquet --difficulty 1
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pandas as pd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


import ast

# -------------------------------------------------------------------
# DATA LOADING
# -------------------------------------------------------------------

def load_dataset(path: str) -> pd.DataFrame:
    if path.endswith(".csv"):
        return pd.read_csv(path)
    elif path.endswith(".parquet"):
        return pd.read_parquet(path)
    else:
        raise ValueError("Dataset must be .csv or .parquet")


# -------------------------------------------------------------------
# FEATURE PREPARATION
# -------------------------------------------------------------------

def prepare_policy_features(df: pd.DataFrame):
    board_matrix = pd.DataFrame(df["flattened_board"].tolist(), index=df.index)
    board_matrix = board_matrix.add_prefix("cell_")
    X = pd.concat([board_matrix, df[["player_to_move"]]], axis=1)
    y = df["best_move"]
    return X, y


def prepare_winprob_features(df: pd.DataFrame):
    board_matrix = pd.DataFrame(df["flattened_board"].tolist(), index=df.index)
    board_matrix = board_matrix.add_prefix("cell_")
    X = pd.concat([board_matrix, df[["player_to_move"]]], axis=1)

    # -1 → 0, 0 → 1, 1 → 2
    y = df["result"].map({-1: 0, 0: 1, 1: 2})
    return X, y


# -------------------------------------------------------------------
# TRAINING FUNCTIONS
# -------------------------------------------------------------------

def train_rf_classifier(X, y, name: str):
    logger.info(f"Training {name} on {len(X)} samples...")
    clf = RandomForestClassifier(n_estimators=200, random_state=42)
    clf.fit(X, y)
    return clf


def parse_board_string(x):
    if isinstance(x, list):  # parquet or already parsed
        return x
    return ast.literal_eval(x)  # safely convert string → list


# -------------------------------------------------------------------
# MAIN PIPELINE
# -------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Train both Policy + WinProb models")
    parser.add_argument("--data", required=True, help="Path to the dataset (.parquet)")
    parser.add_argument("--difficulty", type=int, required=True, help="Difficulty level (1–10)")
    parser.add_argument("--test-size", type=float, default=0.2)
    args = parser.parse_args()

    difficulty = args.difficulty
    data_path = args.data

    logger.info(f"Loading dataset from: {data_path}")
    df = load_dataset(data_path)
    df["flattened_board"] = df["flattened_board"].apply(parse_board_string)

    # ---------------------------------------------------------
    # POLICY MODEL
    # ---------------------------------------------------------
    logger.info("Preparing features for Policy model...")
    Xp, yp = prepare_policy_features(df)
    Xp_train, Xp_test, yp_train, yp_test = train_test_split(
        Xp, yp, test_size=args.test_size, random_state=42
    )

    policy_model = train_rf_classifier(Xp_train, yp_train, "Policy model")

    pred_p = policy_model.predict(Xp_test)
    acc_p = accuracy_score(yp_test, pred_p)
    logger.info(f"[Policy] Test Accuracy: {acc_p:.3f}")
    logger.info("[Policy] Classification Report:\n" +
                classification_report(yp_test, pred_p, zero_division=0))

    policy_out = Path(f"models/policy_model_{difficulty}.joblib")
    policy_out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(policy_model, policy_out)
    logger.info(f"[Policy] Saved → {policy_out}")

    # ---------------------------------------------------------
    # WIN-PROBABILITY MODEL
    # ---------------------------------------------------------
    logger.info("Preparing features for WinProb model...")
    Xw, yw = prepare_winprob_features(df)
    Xw_train, Xw_test, yw_train, yw_test = train_test_split(
        Xw, yw, test_size=args.test_size, random_state=42
    )

    winprob_model = train_rf_classifier(Xw_train, yw_train, "WinProb model")

    pred_w = winprob_model.predict(Xw_test)
    acc_w = accuracy_score(yw_test, pred_w)
    logger.info(f"[WinProb] Test Accuracy: {acc_w:.3f}")
    logger.info("[WinProb] Classification Report:\n" +
                classification_report(yw_test, pred_w, zero_division=0))

    winprob_out = Path(f"models/winprob_model_{difficulty}.joblib")
    joblib.dump(winprob_model, winprob_out)
    logger.info(f"[WinProb] Saved → {winprob_out}")

    logger.info("=== ALL TRAINING COMPLETE ===")


if __name__ == "__main__":
    main()
