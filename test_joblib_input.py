"""
Test the exact input format for joblib models
"""
import joblib
import numpy as np
import pandas as pd

# Load model
model = joblib.load("models/policy_model_5.joblib")

print("Model expects 43 features:")
print("  - 42 board cells (6x7 grid, flattened)")
print("  - 1 player_to_move indicator")
print()

# Create test input: empty board, player 1 to move
board_cells = np.zeros(42)  # Empty board
player_to_move = 1  # Player 1

# Combine into feature vector
features = np.append(board_cells, player_to_move).reshape(1, -1)

print(f"Input shape: {features.shape}")
print(f"Input: {features[0][:5]}... (first 5 values)")

# Get prediction
prediction = model.predict(features)
probabilities = model.predict_proba(features)

print(f"\nPredicted column: {prediction[0]}")
print(f"Probabilities for each column:")
for col in range(7):
    print(f"  Column {col}: {probabilities[0][col]:.4f}")

print("\n" + "="*60)
print("Testing with DataFrame (with feature names)...")
print("="*60)

# Create DataFrame with proper feature names
feature_names = [f'cell_{i}' for i in range(42)] + ['player_to_move']
df_input = pd.DataFrame([np.append(board_cells, player_to_move)], columns=feature_names)

prediction = model.predict(df_input)
probabilities = model.predict_proba(df_input)

print(f"Predicted column: {prediction[0]}")
print(f"Probabilities: {probabilities[0]}")

print("\nSuccess! The model works with 43 features.")
