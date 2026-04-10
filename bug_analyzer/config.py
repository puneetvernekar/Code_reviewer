"""Centralized configuration for the bug analyzer.

All paths and settings are read from the .env file.
"""

import os

from dotenv import load_dotenv

load_dotenv()

# Re-export API key from the existing code_reviewer config
from code_reviewer.config import COHERE_API_KEY  # noqa: E402

COHERE_MODEL: str = os.getenv("COHERE_MODEL", "command-r-08-2024")
REPRODUCTION_TIMEOUT: int = int(os.getenv("REPRODUCTION_TIMEOUT", "30"))

# Input paths (all from .env)
REPO_PATH: str = os.getenv("REPO_PATH", "")
BUG_REPORT_PATH: str = os.getenv("BUG_REPORT_PATH", "")
LOGS_PATH: str = os.getenv("LOGS_PATH", "")
EXECUTE_REPRODUCTION: bool = os.getenv("EXECUTE_REPRODUCTION", "false").lower() in ("1", "true", "yes")
OUTPUT_PATH: str = os.getenv("OUTPUT_PATH", "")
