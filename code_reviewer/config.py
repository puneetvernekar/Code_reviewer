import os

from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# === Environment Variables ===
# Cohere API key and model settings (loaded from .env)
COHERE_API_KEY = os.getenv("COHERE_API_KEY")
COHERE_EMBEDDING_MODEL = os.getenv(
    "COHERE_EMBEDDING_MODEL", "embed-english-v3.0"
)  # Default Cohere model

# Embedding provider selection
EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "cohere").lower()  # "cohere"

# Embedding dimension (auto-detected based on provider/model)
if EMBEDDING_PROVIDER == "cohere":
    if COHERE_EMBEDDING_MODEL == "embed-english-v3.0":
        EMBEDDING_DIM = 1024
    else:
        EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", 1024))
else:
    EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", 1024))

# Project directory (from .env)
WATCHED_DIR = os.getenv("WATCHED_DIR", os.getcwd())

# Path to FAISS index (from .env or fallback)
FAISS_INDEX_FILE = os.getenv(
    "FAISS_INDEX_FILE", os.path.join(WATCHED_DIR, "code_reviewer_index.faiss")
)

# === Project-Specific Configuration ===
# Define the root directory of the project
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# Additional directories to ignore during indexing (these can remain static)
IGNORE_PATHS = [
    os.path.join(WATCHED_DIR, ".venv"),
    os.path.join(WATCHED_DIR, "node_modules"),
    os.path.join(WATCHED_DIR, "__pycache__"),
    os.path.join(WATCHED_DIR, ".git"),
    os.path.join(WATCHED_DIR, "tests"),
]
