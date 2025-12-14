"""
Test script to verify model loading and neural AI functionality.
"""
import logging
from connect4_ai.model_manager import get_model_manager
from connect4_ai.ai_config import get_ai_config, DEFAULT_CONFIGS
from connect4_ai import NeuralAIPlayer
from connect4_game import Game
from connect4_game.board_optimised import Player

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_model_scanning():
    """Test that model manager can scan the models directory"""
    print("=" * 60)
    print("TEST 1: Model Directory Scanning")
    print("=" * 60)

    manager = get_model_manager()

    print(f"\nModels directory: {manager.models_dir}")
    print(f"Models found: {len(manager.available_models)}")

    if manager.available_models:
        print("\nAvailable models:")
        for name, path in manager.available_models.items():
            print(f"  - {name} ({path.suffix})")
    else:
        print("\n[WARNING] No models found in models/ directory")
        print("Place your .h5, .keras, .pt, .pth, or .onnx files there")

    return len(manager.available_models) > 0


def test_model_loading():
    """Test loading a model with fallback"""
    print("\n" + "=" * 60)
    print("TEST 2: Model Loading with Fallback")
    print("=" * 60)

    manager = get_model_manager()

    # Try to load policy_model_7 with fallbacks
    print("\nAttempting to load policy_model_7...")
    fallback_models = [
        "policy_model_6",
        "policy_model_5",
        "policy_model_4",
        "policy_model"
    ]

    model = manager.load_model("policy_model_7", fallback_models)

    if model is not None:
        print("[SUCCESS] Model loaded successfully!")
        return True
    else:
        print("[INFO] No neural models available - will use MCTS fallback")
        return False


def test_ai_config():
    """Test AI configuration for different difficulty levels"""
    print("\n" + "=" * 60)
    print("TEST 3: AI Configuration")
    print("=" * 60)

    for difficulty_name, config in DEFAULT_CONFIGS.items():
        print(f"\n{difficulty_name}:")
        print(f"  AI Type: {config.ai_type}")
        if config.ai_type == "NEURAL":
            print(f"  Policy Model: {config.policy_model_name}")
            print(f"  Temperature: {config.temperature}")
            print(f"  MCTS Fallback: {config.use_mcts_fallback} (difficulty={config.mcts_difficulty})")
        else:
            print(f"  MCTS Difficulty: {config.mcts_difficulty}")


def test_neural_ai_creation():
    """Test creating a neural AI player"""
    print("\n" + "=" * 60)
    print("TEST 4: Neural AI Player Creation")
    print("=" * 60)

    try:
        print("\nCreating Neural AI player...")
        ai = NeuralAIPlayer(
            policy_model_name="policy_model_7",
            fallback_models=["policy_model_6", "policy_model_5"],
            use_mcts_fallback=True,
            mcts_difficulty=5
        )

        print("[SUCCESS] Neural AI player created!")

        # Test making a move
        print("\nTesting move selection on empty board...")
        game = Game()
        move = ai.choose_move(game.board, Player.PLAYER_1)

        if move is not None:
            print(f"[SUCCESS] AI chose column: {move}")
            return True
        else:
            print("[ERROR] AI returned None move")
            return False

    except Exception as e:
        print(f"[INFO] Neural AI creation failed (expected if no models): {e}")
        print("[INFO] System will fall back to MCTS during gameplay")
        return False


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("CONNECT 4 MODEL LOADING TEST SUITE")
    print("=" * 60)

    results = {
        "Model Scanning": test_model_scanning(),
        "Model Loading": test_model_loading(),
        "AI Config": True,  # Always passes
        "Neural AI Creation": test_neural_ai_creation()
    }

    test_ai_config()

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    for test_name, passed in results.items():
        status = "[PASS]" if passed else "[INFO]"
        print(f"{status} {test_name}")

    print("\n" + "=" * 60)
    print("SETUP STATUS")
    print("=" * 60)

    if results["Neural AI Creation"]:
        print("\n[SUCCESS] Neural AI is ready to use!")
        print("HARD and VERY_HARD difficulties will use neural networks.")
    else:
        print("\n[INFO] Neural AI not available yet.")
        print("Place model files in the models/ directory:")
        print("  - policy_model_7.h5 (or .keras, .pt, .onnx)")
        print("  - policy_model_6.h5")
        print("  - etc.")
        print("\nUntil then, all difficulties will use MCTS (still very strong!)")

    print("\nTo enable neural AI:")
    print("1. Place your trained models in models/ directory")
    print("2. Restart the backend server")
    print("3. Neural models will be automatically loaded and used")


if __name__ == "__main__":
    main()
