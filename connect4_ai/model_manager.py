"""
Model Manager - handles loading and managing neural network models for Connect 4 AI.
"""
import os
import logging
from pathlib import Path
from typing import Dict, Optional, Any
from enum import Enum

logger = logging.getLogger(__name__)


class ModelFormat(Enum):
    """Supported model formats"""
    JOBLIB = "joblib"  # .joblib (scikit-learn)
    UNKNOWN = "unknown"


class ModelManager:
    """
    Manages loading and caching of AI models from the models directory.

    Supports:
    - Scikit-learn (.joblib)

    Features:
    - Lazy loading (loads on first use)
    - Fallback if specific model not found
    - Model caching
    """

    def __init__(self, models_dir: str = "models"):
        """
        Initialize model manager.

        Args:
            models_dir: Directory containing model files
        """
        self.models_dir = Path(models_dir)
        self.loaded_models: Dict[str, Any] = {}
        self.available_models: Dict[str, Path] = {}

        # Scan for available models
        self._scan_models()

        logger.info(f"ModelManager initialized with {len(self.available_models)} models found")

    def _scan_models(self):
        """Scan models directory for available model files"""
        if not self.models_dir.exists():
            logger.warning(f"Models directory not found: {self.models_dir}")
            self.models_dir.mkdir(parents=True, exist_ok=True)
            return

        # Supported extensions
        extensions = {'.joblib'}

        for model_file in self.models_dir.iterdir():
            if model_file.is_file() and model_file.suffix in extensions:
                model_name = model_file.stem  # filename without extension
                self.available_models[model_name] = model_file
                logger.info(f"  Found model: {model_name} ({model_file.suffix})")

    def _detect_format(self, model_path: Path) -> ModelFormat:
        """Detect model format from file extension"""
        suffix = model_path.suffix.lower()

        if suffix == '.joblib':
            return ModelFormat.JOBLIB
        else:
            return ModelFormat.UNKNOWN

    def is_available(self, model_name: str) -> bool:
        """Check if a model is available"""
        return model_name in self.available_models

    def load_model(self, model_name: str, fallback_models: Optional[list] = None) -> Optional[Any]:
        """
        Load a model by name, with fallback options.

        Args:
            model_name: Name of the model to load (without extension)
            fallback_models: List of fallback model names to try if primary fails

        Returns:
            Loaded model object, or None if all attempts fail
        """
        # Check if already loaded
        if model_name in self.loaded_models:
            logger.debug(f"Model '{model_name}' already loaded (cached)")
            return self.loaded_models[model_name]

        # Try primary model
        model = self._try_load_model(model_name)
        if model is not None:
            return model

        # Try fallbacks
        if fallback_models:
            logger.warning(f"Model '{model_name}' not available, trying fallbacks...")
            for fallback_name in fallback_models:
                model = self._try_load_model(fallback_name)
                if model is not None:
                    logger.info(f"Using fallback model: {fallback_name}")
                    return model

        logger.error(f"Failed to load model '{model_name}' and all fallbacks")
        return None

    def _try_load_model(self, model_name: str) -> Optional[Any]:
        """
        Attempt to load a single model.

        Args:
            model_name: Name of the model to load

        Returns:
            Loaded model or None if failed
        """
        if model_name not in self.available_models:
            logger.debug(f"Model '{model_name}' not found in available models")
            return None

        model_path = self.available_models[model_name]
        model_format = self._detect_format(model_path)

        logger.info(f"Loading model: {model_name} ({model_format.value})")

        try:
            if model_format == ModelFormat.JOBLIB:
                model = self._load_joblib_model(model_path)
            else:
                logger.error(f"Unknown model format: {model_path.suffix}")
                return None

            # Cache the loaded model
            self.loaded_models[model_name] = model
            logger.info(f"✓ Successfully loaded model: {model_name}")
            return model

        except Exception as e:
            logger.error(f"Failed to load model '{model_name}': {e}", exc_info=True)
            return None

    def _load_joblib_model(self, model_path: Path) -> Any:
        """Load a scikit-learn model saved with joblib"""
        try:
            import joblib
            model = joblib.load(model_path)
            return model
        except ImportError:
            logger.error("joblib not installed. Install with: pip install joblib")
            raise

    def get_available_models(self) -> list:
        """Get list of available model names"""
        return list(self.available_models.keys())

    def unload_model(self, model_name: str):
        """Unload a model from cache"""
        if model_name in self.loaded_models:
            del self.loaded_models[model_name]
            logger.info(f"Unloaded model: {model_name}")

    def unload_all(self):
        """Unload all cached models"""
        count = len(self.loaded_models)
        self.loaded_models.clear()
        logger.info(f"Unloaded {count} models")


# Global model manager instance
_model_manager: Optional[ModelManager] = None


def get_model_manager(models_dir: str = "models") -> ModelManager:
    """
    Get the global model manager instance (singleton pattern).

    Args:
        models_dir: Directory containing models (only used on first call)

    Returns:
        ModelManager instance
    """
    global _model_manager
    if _model_manager is None:
        _model_manager = ModelManager(models_dir)
    return _model_manager
