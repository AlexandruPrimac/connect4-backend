"""
train_winprob.py
================

This script trains a model to predict the eventual outcome of a
Connect Four game from a given board state and player to move.  The
target variable ``result`` encodes the outcome from the perspective
of the player to move: 1 for a win, 0 for a draw and -1 for a loss.
The model attempts to predict this categorical outcome and can be used
to estimate win probabilities during game play.

Usage
-----

.. code-block:: bash

    python -m training.train_winprob \
        --data-path path/to/dataset.parquet \
        --model-output models/winprob_model_1.joblib

"""

from __future__ import annotations

import argparse
import logging

import pandas as pd  # type: ignore
from sklearn.ensemble import RandomForestClassifier  # type: ignore
from sklearn.metrics import classification_report, accuracy_score
from sklearn.model_selection import train_test_split
import joblib  # type: ignore

logger = logging.getLogger(__name__)


def load_dataset(path: str) -> pd.DataFrame:
    if path.endswith(".csv"):
        return pd.read_csv(path)
    elif path.endswith(".parquet"):
        return pd.read_parquet(path)
    else:
        raise ValueError("Unsupported file extension; use .csv or .parquet")


def prepare_features(df: pd.DataFrame) -> tuple:
    # Flatten board into separate columns and include player_to_move
    board_matrix = pd.DataFrame(df["flattened_board"].tolist(), index=df.index)
    board_matrix = board_matrix.add_prefix("cell_")
    X = pd.concat([board_matrix, df[["player_to_move"]]], axis=1)
    # Shift result to {0, 1, 2} for classification: -1 -> 0, 0 -> 1, 1 -> 2
    y = df["result"].map({-1: 0, 0: 1, 1: 2})
    return X, y


def train_model(X: pd.DataFrame, y: pd.Series) -> RandomForestClassifier:
    clf = RandomForestClassifier(n_estimators=200, random_state=42)
    clf.fit(X, y)
    return clf


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a win-probability model for Connect Four")
    parser.add_argument("--data-path", required=True, help="Path to the dataset (CSV or Parquet)")
    parser.add_argument("--model-output", required=True, help="Path to save the trained model (joblib)")
    parser.add_argument("--test-size", type=float, default=0.2, help="Fraction of data to use for testing")
    parser.add_argument("--random-state", type=int, default=42, help="Random seed for train/test split")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    logger.info(f"Loading dataset from {args.data_path}")
    df = load_dataset(args.data_path)
    X, y = prepare_features(df)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=args.random_state)
    logger.info(f"Training win-probability model on {len(X_train)} samples; testing on {len(X_test)} samples")
    clf = train_model(X_train, y_train)
    # Evaluate
    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    logger.info(f"Test accuracy: {acc:.3f}")
    logger.info("Classification report:\n" + classification_report(y_test, y_pred, zero_division=0))
    joblib.dump(clf, args.model_output)
    logger.info(f"Model saved to {args.model_output}")


if __name__ == "__main__":
    main()