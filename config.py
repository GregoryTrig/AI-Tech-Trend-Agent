"""
config.py
Manages application configuration for AI connection settings.
Stores settings in a JSON file in the user's home directory.
"""

import json
import os
import logging
from pathlib import Path
from typing import Dict

logger = logging.getLogger(__name__)

# Default values
DEFAULT_AI_ENDPOINT = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:14b"

CONFIG_DIR = Path.home() / ".ai_db_searcher"
CONFIG_FILE = CONFIG_DIR / "config.json"


def _ensure_config_dir():
    """Create config directory if it doesn't exist."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> Dict[str, str]:
    """
    Load configuration from file.
    Returns a dict with 'ai_endpoint' and 'model' keys.
    """
    _ensure_config_dir()
    
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
                # Ensure required keys exist
                if "ai_endpoint" not in config:
                    config["ai_endpoint"] = DEFAULT_AI_ENDPOINT
                if "model" not in config:
                    config["model"] = DEFAULT_MODEL
                return config
        except (json.JSONDecodeError, IOError):
            # If file is corrupted, use defaults
            pass
    
    # Return defaults if file doesn't exist
    return {
        "ai_endpoint": DEFAULT_AI_ENDPOINT,
        "model": DEFAULT_MODEL,
    }


def save_config(ai_endpoint: str, model: str) -> bool:
    """
    Save configuration to file.
    Returns True if successful, False otherwise.
    """
    _ensure_config_dir()
    
    config = {
        "ai_endpoint": ai_endpoint.strip(),
        "model": model.strip(),
    }
    
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        return True
    except IOError as e:
        logger.error("Error saving config: %s", e)
        return False


def get_ai_endpoint() -> str:
    """Get the AI endpoint URL."""
    return load_config()["ai_endpoint"]


def get_model() -> str:
    """Get the model name."""
    return load_config()["model"]
