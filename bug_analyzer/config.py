# config for the bug analyzer — all paths and settings come from .env

import os

from dotenv import load_dotenv

load_dotenv()

# grab API key from the code_reviewer config
from code_reviewer.config import COHERE_API_KEY  # noqa: E402

COHERE_MODEL = os.getenv("COHERE_MODEL", "command-r-08-2024")
REPRODUCTION_TIMEOUT = int(os.getenv("REPRODUCTION_TIMEOUT", "30"))

# input paths from .env
REPO_PATH = os.getenv("REPO_PATH", "")
BUG_REPORT_PATH = os.getenv("BUG_REPORT_PATH", "")
LOGS_PATH = os.getenv("LOGS_PATH", "")
EXECUTE_REPRODUCTION = os.getenv("EXECUTE_REPRODUCTION", "false").lower() in ("1", "true", "yes")
OUTPUT_PATH = os.getenv("OUTPUT_PATH", "")
