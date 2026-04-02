"""
Central configuration module.
Manages all environment variables from a single location.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Find project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# Load .env file
load_dotenv(PROJECT_ROOT / ".env")


class Config:
    """Application configuration."""

    # Raspberry Pi
    PI_HOST: str = os.getenv("PI_HOST", "")
    PI_PATH: str = os.getenv("PI_PATH", "")

    # Jetson Nano
    JETSON_HOST: str = os.getenv("JETSON_HOST", "")
    JETSON_PATH: str = os.getenv("JETSON_PATH", "")
    JETSON_URL: str = os.getenv("JETSON_URL", "http://localhost:8000")

    # MAC Addresses
    PI_MAC: str = os.getenv("PI_MAC", "")
    JETSON_MAC: str = os.getenv("JETSON_MAC", "")

    # Ollama
    OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434")

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")


# Singleton instance
_config = None


def get_config():
    """Returns the config singleton."""
    global _config
    if _config is None:
        _config = Config()
    return _config
