# Evaluation – ML Lifecycle Subsystem (Connect Four)

## 1. Overview

This document evaluates the Machine Learning subsystem developed for the Connect Four game as part of **Integration 5 – Part 2b (ML Lifecycle – Subsystem)**.

The goal of the subsystem is to train predictive models from gameplay data that:
- imitate strong gameplay behavior (policy imitation), and
- estimate the probability of winning from any game state (win probability).

All experiments were tracked using **MLflow**, and models were deployed through a FastAPI service for real-time inference.

---

## 2. Datasets

### 2.1 Dataset Generation

Four datasets were generated using **self-play between AI agents** at different difficulty levels:

| Difficulty | Dataset Size (approx.) | Description |
|-----------|------------------------|------------|
| 1 | ~174k states | Weak AI agents, high randomness |
| 3 | ~148k states | Intermediate AI agents |
| 6 | ~155k states | Strong AI agents |
| 8 | ~153k states | Very strong AI agents |

Each dataset contains:
- `flattened_board`: 42-cell board representation
- `player_to_move`
- `best_move`: move chosen by a strong agent
- `result`: final game outcome (win / draw / loss)

Datasets were stored in **Parquet format** and versioned externally.

---

## 3. Models

Two models were trained **per difficulty level**.

### 3.1 Policy Imitation Model

**Task:**  
Predict the best column (0–6) to play given the current board state.

**Model:**
- RandomForestClassifier
- 7-class classification (one per column)

**Input features:**
- 42 board cells
- player-to-move indicator

---

### 3.2 Win Probability Model

**Task:**  
Predict the probability of winning the game from a given board state.

**Target classes:**
- 0 = loss
- 1 = draw
- 2 = win

**Model:**
- RandomForestClassifier
- 3-class classification

The model is used to compute win probabilities during live gameplay.

---

## 4. Experimental Setup

- Train/test split: **80 / 20**
- Metrics:
  - Accuracy
  - Macro F1-score (to account for class imbalance)
- All experiments tracked using **MLflow**
- Models and evaluation reports stored as MLflow artifacts

---

## 5. Results

### 5.1 Cross-Difficulty Comparison

| Difficulty | Policy Accuracy | Policy F1 | WinProb Accuracy | WinProb F1 |
|-----------|----------------|-----------|------------------|------------|
| 1 | 0.48 | 0.40 | 0.68 | 0.67 |
| 3 | 0.53 | 0.51 | 0.75 | 0.72 |
| 6 | 0.63 | 0.61 | 0.75 | 0.71 |
| 8 | 0.69 | 0.69 | 0.78 | 0.73 |

---

## 6. Analysis and Interpretation

### 6.1 Policy Imitation Model

The policy model shows a **clear improvement as difficulty increases**.

- **Difficulty 1**
  - Low accuracy and macro F1
  - Indicates highly inconsistent gameplay
  - Many board states allow multiple reasonable moves

- **Difficulty 8**
  - High accuracy (~69%)
  - High macro F1 (~0.69)
  - Indicates consistent strategic patterns
  - Strong preference for central columns and tactical moves

**Key insight:**

> Higher difficulty agents make fewer mistakes and fewer ambiguous moves, making their behavior easier to imitate with supervised learning.

A random policy would achieve approximately **14% accuracy** (1 out of 7 moves).  
All trained policy models significantly outperform this baseline.

---

### 6.2 Win Probability Model

The win probability model performs **consistently across difficulties**.

- Accuracy ranges from **0.68 to 0.78**
- Macro F1 remains stable around **0.67–0.73**

**Observations:**
- Win and loss states are predicted reliably
- Draw states show:
  - Very high precision
  - Lower recall

This behavior is expected because:
- Draws are rare in Connect Four
- Early-game positions labeled as “draw” are strategically ambiguous

Despite this, the model provides **smooth and meaningful win probability estimates**, making it suitable for:
- Live UI feedback
- Post-game analysis
- Player insights

---

## 7. MLflow Experiment Tracking

MLflow was used to track the full ML lifecycle:

- Parameters:
  - dataset path
  - difficulty
  - number of samples
  - model hyperparameters
- Metrics:
  - accuracy
  - macro F1-score
- Artifacts:
  - trained models
  - classification reports

This enables:
- Reproducibility
- Cross-difficulty comparison
- Transparent model evaluation

Screenshots of MLflow UI:
![MlFlow.png](MlFlow.png)

![MlFlow2.png](MlFlow2.png)

Artifacts tab:
![MlFlowArtifacts.png](MlFlowArtifacts.png)

---

## 8. Deployment

Both models were deployed as **FastAPI endpoints**:

- `POST /policy?difficulty=X`
- `POST /win-prob?difficulty=X`

Features used during inference exactly match training features, ensuring consistency.

Models are loaded dynamically per difficulty, allowing:
- difficulty-based AI behavior
- dynamic difficulty adjustment
- real-time win probability estimation

---

## 9. Conclusion

The ML Lifecycle Subsystem successfully meets all requirements:

- Two predictive models trained and evaluated
- Difficulty-specific behavior learned from gameplay data
- Experiments tracked with MLflow
- Models deployed as REST APIs
- Results are interpretable, realistic, and scalable

The system demonstrates a complete ML pipeline from **data generation → training → evaluation → deployment**, and forms a strong foundation for further extensions such as automatic retraining or live model monitoring.

---
