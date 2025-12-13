"""
Quick script to inspect the joblib model structure
"""
import joblib
import numpy as np

# Load one of the models
print("Loading policy_model_5.joblib...")
model = joblib.load("models/policy_model_5.joblib")

print(f"\nModel type: {type(model)}")
print(f"Model class: {model.__class__.__name__}")

# Check for common attributes
if hasattr(model, 'n_features_in_'):
    print(f"Expected features: {model.n_features_in_}")

if hasattr(model, 'feature_names_in_'):
    print(f"Feature names: {model.feature_names_in_}")

if hasattr(model, 'classes_'):
    print(f"Classes: {model.classes_}")
    print(f"Number of classes: {len(model.classes_)}")

# Try to understand the model structure
print(f"\nModel attributes:")
for attr in dir(model):
    if not attr.startswith('_'):
        print(f"  - {attr}")

# Test with a dummy input to see what shape it expects
print("\n" + "="*60)
print("Testing input format...")
print("="*60)

# Connect 4 board is 6x7 = 42 cells
# Try different input shapes
test_shapes = [
    (42,),      # Flattened board
    (84,),      # Two channels (player 1, player 2)
    (126,),     # Three channels (player 1, player 2, valid moves)
    (1, 42),    # Batched flattened board
    (1, 84),    # Batched two channels
    (1, 126),   # Batched three channels
]

for shape in test_shapes:
    try:
        test_input = np.zeros(shape)
        result = model.predict(test_input.reshape(1, -1) if len(shape) == 1 else test_input)
        print(f"✓ Shape {shape} works! Output shape: {result.shape}")
        print(f"  Output: {result}")
        break
    except Exception as e:
        print(f"✗ Shape {shape} failed: {type(e).__name__}")
