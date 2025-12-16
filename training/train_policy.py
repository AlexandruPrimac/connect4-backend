"""
train_policy.py
================

Train a policy imitation model for Connect Four with MLflow tracking.

Example:
    python -m training.train_policy \
        --data-path data/processed/selfplay.parquet \
        --model-output models/policy_model_1.joblib
"""

from __future__ import annotations

import argparse
import logging
import os
import ast
from pathlib import Path
from typing import Tuple

import numpy as np
import pandas as pd
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, f1_score

import mlflow
import mlflow.sklearn


# -------------------------------------------------------------------
# LOGGING
# -------------------------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# -------------------------------------------------------------------
# DATA LOADING
# -------------------------------------------------------------------

def load_dataset(path: str) -> pd.DataFrame:
    if not Path(path).exists():
        raise FileNotFoundError(f"Dataset not found: {Path(path).resolve()}")

    if path.endswith(".csv"):
        return pd.read_csv(path)
    elif path.endswith(".parquet"):
        return pd.read_parquet(path)
    else:
        raise ValueError("Unsupported file extension; use .csv or .parquet")


def normalize_flattened_board(x):
    """Ensure flattened_board is a list[int]."""
    if isinstance(x, list):
        return x
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, str):
        return ast.literal_eval(x)
    raise TypeError(f"Unsupported flattened_board type: {type(x)}")


# -------------------------------------------------------------------
# FEATURE PREPARATION
# -------------------------------------------------------------------

def prepare_features(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    board_matrix = pd.DataFrame(df["flattened_board"].tolist(), index=df.index)
    board_matrix = board_matrix.add_prefix("cell_")
    X = pd.concat([board_matrix, df[["player_to_move"]]], axis=1)
    y = df["best_move"]
    return X, y


# -------------------------------------------------------------------
# TRAINING
# -------------------------------------------------------------------

def train_model(X: pd.DataFrame, y: pd.Series) -> RandomForestClassifier:
    clf = RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X, y)
    return clf


# -------------------------------------------------------------------
# MAIN
# -------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Train policy imitation model")
    parser.add_argument("--data-path", required=True)
    parser.add_argument("--model-output", required=True)
    parser.add_argument("--test-size", type=float, default=0.2)

    # MLflow
    parser.add_argument("--mlflow-uri", default=os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
    parser.add_argument("--mlflow-exp", default="connect4-policy")
    parser.add_argument("--run-name", default=None)

    args = parser.parse_args()

    mlflow.set_tracking_uri(args.mlflow_uri)
    mlflow.set_experiment(args.mlflow_exp)

    run_name = args.run_name or Path(args.model_output).stem

    logger.info(f"Starting MLflow run: {run_name}")

    logger.info(f"Loading dataset: {args.data_path}")
    df = load_dataset(args.data_path)
    df["flattened_board"] = df["flattened_board"].apply(normalize_flattened_board)

    X, y = prepare_features(df)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=42
    )

    with mlflow.start_run(run_name=run_name):

        # Params
        mlflow.log_param("model_type", "RandomForestClassifier")
        mlflow.log_param("n_estimators", 200)
        mlflow.log_param("test_size", args.test_size)
        mlflow.log_param("n_rows", len(df))

        clf = train_model(X_train, y_train)

        y_pred = clf.predict(X_test)
        acc = accuracy_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred, average="macro")
        report = classification_report(y_test, y_pred, zero_division=0)

        logger.info(f"Accuracy: {acc:.4f}")
        logger.info(f"Macro F1: {f1:.4f}")
        logger.info("Classification report:\n" + report)

        # Metrics
        mlflow.log_metric("accuracy", acc)
        mlflow.log_metric("f1_macro", f1)

        # Artifacts
        model_path = Path(args.model_output)
        model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(clf, model_path)
        mlflow.log_artifact(str(model_path), artifact_path="models")

        report_path = Path("reports") / f"{model_path.stem}_report.txt"
        report_path.parent.mkdir(exist_ok=True)
        report_path.write_text(report)
        mlflow.log_artifact(str(report_path), artifact_path="reports")


if __name__ == "__main__":
    main()
