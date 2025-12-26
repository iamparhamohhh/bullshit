"""
Configuration module for NL→SQL App.
Centralizes all configuration settings.
"""
import os
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).parent.absolute()

# Database configuration
DB_PATH = os.getenv("DB_PATH", str(PROJECT_ROOT / "store.db"))

# Hugging Face configuration (online mode only)
HF_MODEL_NAME = os.getenv("HF_MODEL_NAME", "meta-llama/Llama-3.1-70B-Instruct")
USE_ONLINE_API = True  # Always use online API (local models removed)
HF_TOKEN = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_HUB_TOKEN")

# Load .env file if it exists (optional)
def load_env_file():
    """Load environment variables from .env file if it exists."""
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        try:
            with open(env_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().strip('"').strip("'")
                        if key and value:
                            os.environ.setdefault(key, value)
        except Exception:
            pass  # Silently ignore .env file errors

# Load .env on import
load_env_file()

# Re-read after loading .env
HF_MODEL_NAME = os.getenv("HF_MODEL_NAME", "meta-llama/Llama-3.1-70B-Instruct")
USE_ONLINE_API = True  # Always use online API (local models removed)
HF_TOKEN = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_HUB_TOKEN")

