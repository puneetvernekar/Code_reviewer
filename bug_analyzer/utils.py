"""Shared utilities: LLM wrapper, JSON extraction, and repo indexing (reuses code_reviewer)."""

from __future__ import annotations

import json
import logging
import os
import re
import time

import cohere

from .config import COHERE_API_KEY, COHERE_MODEL

logger = logging.getLogger(__name__)

_client: cohere.ClientV2 | None = None


def get_cohere_client() -> cohere.ClientV2:
    global _client
    if _client is None:
        if not COHERE_API_KEY:
            raise RuntimeError(
                "COHERE_API_KEY is not set. "
                "Export it as an environment variable or add it to a .env file."
            )
        _client = cohere.ClientV2(api_key=COHERE_API_KEY)
    return _client


def call_llm(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.3,
) -> str:
    """Send a chat request to Cohere and return the assistant text.

    Reuses the same prompt → LLM → response pattern from the old
    prompt_flow.execute_rag_flow(), but generalised for any agent.
    """
    client = get_cohere_client()
    logger.debug("LLM request (%d system chars, %d user chars)",
                 len(system_prompt), len(user_prompt))
    response = client.chat(
        model=COHERE_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
    )
    text = response.message.content[0].text
    logger.debug("LLM response: %d chars", len(text))
    return text


def extract_json(text: str) -> dict | list:
    """Best-effort extraction of a JSON object/array from LLM output."""
    # 1. Try fenced code block
    match = re.search(r"```(?:json)?\s*\n(.*?)\n```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # 2. Try outermost { … }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    # 3. Try outermost [ … ]
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    raise ValueError("No valid JSON found in LLM response")


# ── Repo indexing & search (reuses code_reviewer RAG pipeline) ────────

_IGNORE_DIRS = {
    ".git", "__pycache__", "node_modules", ".venv", "venv",
    ".tox", "dist", "build", ".mypy_cache", ".pytest_cache",
}


def index_repository(repo_path: str) -> int:
    """Walk *repo_path*, embed every .py file, and store in the FAISS index.

    This reuses code_reviewer.embeddings + code_reviewer.index – the same
    pipeline that the old main.py full_reindex() used.

    Returns the number of files successfully indexed.
    """
    import code_reviewer.config as cr_config
    from code_reviewer.embeddings import generate_embeddings
    from code_reviewer.index import add_to_index, clear_index, save_index

    # Point the code_reviewer config at the provided repo
    cr_config.WATCHED_DIR = os.path.abspath(repo_path)
    clear_index()

    count = 0
    for root, dirs, files in os.walk(repo_path):
        dirs[:] = [d for d in dirs if d not in _IGNORE_DIRS]
        for fname in sorted(files):
            if not fname.endswith(".py"):
                continue
            fpath = os.path.join(root, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    content = f.read()
                if not content.strip():
                    continue
                emb = generate_embeddings(content)
                if emb is not None:
                    add_to_index(emb, content, fname, fpath)
                    count += 1
                time.sleep(0.5)  # rate-limit Cohere API
            except Exception:
                logger.warning("Failed to index %s", fpath, exc_info=True)

    save_index()
    logger.info("Indexed %d files from %s", count, repo_path)
    return count


def search_repo(query: str, k: int = 5) -> str:
    """Search the indexed repo for code relevant to *query*.

    This reuses code_reviewer.search.search_code() – the same vector
    search from the original architecture.

    Returns a formatted string of matching code snippets, or "" if no
    index is available.
    """
    from code_reviewer.search import search_code

    results = search_code(query, k=k)
    if not results:
        return ""
    parts = []
    for r in results:
        parts.append(
            f"--- {r['filepath']} (similarity: {r['distance']:.3f}) ---\n"
            f"{r['content']}"
        )
    return "\n\n".join(parts)
