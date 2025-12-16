"""
train_all.py
============

Train BOTH the policy imitation model AND the win-probability model
using a single command.

Example:
    python training/train_all.py \
        --data data/processed/myset.parquet \
        --difficulty 1
"""

from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path
import ast
import numpy as np

import pandas as pd
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    f1_score,
)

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
    if path.endswith(".csv"):
        return pd.read_csv(path)
    elif path.endswith(".parquet"):
        return pd.read_parquet(path)
    else:
        raise ValueError("Dataset must be .csv or .parquet")


def parse_board_string(x):
    """
    Normalize flattened_board to a Python list[int]
    for CSV and Parquet datasets.
    """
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

    # Map result: -1 → 0 (loss), 0 → 1 (draw), 1 → 2 (win)
    y = df["result"].map({-1: 0, 0: 1, 1: 2})
    return X, y


# -------------------------------------------------------------------
# TRAINING
# -------------------------------------------------------------------

def train_rf_classifier(X, y, name: str):
    logger.info(f"Training {name} on {len(X)} samples...")

    n_estimators = 200 if "Policy" in name else 100

    clf = RandomForestClassifier(
        n_estimators=n_estimators,
        random_state=42,
        n_jobs=-1,
        max_depth=18 if "Policy" in name else 14
    )

    clf.fit(X, y)
    return clf



# -------------------------------------------------------------------
# MAIN PIPELINE
# -------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Train Policy + WinProb models")

    # Core args
    parser.add_argument("--data", required=True, help="Path to dataset (.csv or .parquet)")
    parser.add_argument("--difficulty", type=int, required=True, help="Difficulty level (1–10)")
    parser.add_argument("--test-size", type=float, default=0.2)

    # MLflow args
    parser.add_argument(
        "--mlflow-uri",
        default=os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"),
        help="MLflow tracking URI",
    )
    parser.add_argument(
        "--mlflow-exp",
        default="connect4-train-all",
        help="MLflow experiment name",
    )
    parser.add_argument(
        "--run-name",
        default=None,
        help="Optional MLflow run name",
    )

    args = parser.parse_args()

    difficulty = args.difficulty
    data_path = args.data

    # -------------------------------------------------------------------
    # MLflow setup
    # -------------------------------------------------------------------

    mlflow.set_tracking_uri(args.mlflow_uri)
    mlflow.set_experiment(args.mlflow_exp)

    run_name = args.run_name or f"train_all_diff_{difficulty}"

    logger.info(f"Starting MLflow run: {run_name}")

    # -------------------------------------------------------------------
    # LOAD DATA
    # -------------------------------------------------------------------

    logger.info(f"Loading dataset from: {data_path}")
    df = load_dataset(data_path)
    df["flattened_board"] = df["flattened_board"].apply(parse_board_string)

    # -------------------------------------------------------------------
    # MLflow RUN
    # -------------------------------------------------------------------

    with mlflow.start_run(run_name=run_name):

        # -------------------------
        # Log parameters
        # -------------------------
        mlflow.log_param("difficulty", difficulty)
        mlflow.log_param("data_path", data_path)
        mlflow.log_param("test_size", args.test_size)
        mlflow.log_param("model_type", "RandomForestClassifier")
        mlflow.log_param("n_estimators", 200)
        mlflow.log_param("n_rows", len(df))

        reports_dir = Path("reports")
        models_dir = Path("models")
        reports_dir.mkdir(exist_ok=True)
        models_dir.mkdir(exist_ok=True)

        # =========================================================
        # POLICY MODEL
        # =========================================================

        logger.info("Preparing features for Policy model...")
        Xp, yp = prepare_policy_features(df)

        Xp_train, Xp_test, yp_train, yp_test = train_test_split(
            Xp,
            yp,
            test_size=args.test_size,
            random_state=42,
        )

        policy_model = train_rf_classifier(Xp_train, yp_train, "Policy model")

        pred_p = policy_model.predict(Xp_test)
        acc_p = accuracy_score(yp_test, pred_p)
        f1_p = f1_score(yp_test, pred_p, average="macro")
        policy_report = classification_report(yp_test, pred_p, zero_division=0)

        logger.info(f"[Policy] Accuracy: {acc_p:.4f}")
        logger.info(f"[Policy] Macro F1: {f1_p:.4f}")
        logger.info("[Policy] Classification Report:\n" + policy_report)

        mlflow.log_metric("policy_accuracy", acc_p)
        mlflow.log_metric("policy_f1_macro", f1_p)

        policy_out = models_dir / f"policy_model_{difficulty}.joblib"
        joblib.dump(policy_model, policy_out)
        mlflow.log_artifact(str(policy_out), artifact_path="models")

        policy_report_path = reports_dir / f"policy_report_diff_{difficulty}.txt"
        policy_report_path.write_text(policy_report)
        mlflow.log_artifact(str(policy_report_path), artifact_path="reports")

        # =========================================================
        # WIN-PROBABILITY MODEL
        # =========================================================

        logger.info("Preparing features for WinProb model...")
        Xw, yw = prepare_winprob_features(df)

        Xw_train, Xw_test, yw_train, yw_test = train_test_split(
            Xw,
            yw,
            test_size=args.test_size,
            random_state=42,
        )

        winprob_model = train_rf_classifier(Xw_train, yw_train, "WinProb model")

        pred_w = winprob_model.predict(Xw_test)
        acc_w = accuracy_score(yw_test, pred_w)
        f1_w = f1_score(yw_test, pred_w, average="macro")
        winprob_report = classification_report(yw_test, pred_w, zero_division=0)

        logger.info(f"[WinProb] Accuracy: {acc_w:.4f}")
        logger.info(f"[WinProb] Macro F1: {f1_w:.4f}")
        logger.info("[WinProb] Classification Report:\n" + winprob_report)

        mlflow.log_metric("winprob_accuracy", acc_w)
        mlflow.log_metric("winprob_f1_macro", f1_w)

        winprob_out = models_dir / f"winprob_model_{difficulty}.joblib"
        joblib.dump(winprob_model, winprob_out)
        mlflow.log_artifact(str(winprob_out), artifact_path="models")

        winprob_report_path = reports_dir / f"winprob_report_diff_{difficulty}.txt"
        winprob_report_path.write_text(winprob_report)
        mlflow.log_artifact(str(winprob_report_path), artifact_path="reports")

        logger.info("=== ALL TRAINING COMPLETE ===")


if __name__ == "__main__":
    main()
