"""ReproducerAgent – generates (and optionally runs) a minimal reproduction script.

Uses the code_reviewer RAG pipeline (via search_repo) to find relevant source
code when a repository has been indexed.
"""

from __future__ import annotations

import logging
import os
import subprocess
import tempfile

from ..config import REPRODUCTION_TIMEOUT
from ..models import DiagnosisResult, ReproductionResult
from ..utils import call_llm, extract_json, search_repo

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a software engineer who writes minimal reproduction scripts.
Given a diagnosis and (optionally) relevant source code from the repository,
generate a short, self-contained Python script that demonstrates the described
failure.

Guidelines:
- The script must be runnable with `python repro.py` (no extra dependencies
  beyond the standard library unless strictly necessary).
- Mock or stub external services (databases, HTTP APIs) so the script is
  self-contained.
- The script should exit with code 1 and print a clear message when the bug
  is reproduced, or exit 0 with a message if it cannot reproduce.
- Include brief comments explaining each section.

Return a single JSON object – no extra text:

{
  "script": "<full Python script as a string>",
  "notes": "<explanation of assumptions and what the script demonstrates>"
}
"""


class ReproducerAgent:
    """Generate a reproduction script and optionally execute it.

    Uses code_reviewer's search_code() (via search_repo()) to retrieve
    relevant source files as context for the LLM.
    """

    def run(
        self,
        diagnosis: DiagnosisResult,
        execute: bool = False,
    ) -> ReproductionResult:
        user_prompt = (
            "=== DIAGNOSIS ===\n"
            f"Title: {diagnosis.title}\n"
            f"Description: {diagnosis.description}\n"
            f"Expected: {diagnosis.expected_behavior}\n"
            f"Actual: {diagnosis.actual_behavior}\n"
            f"Failure surface: {diagnosis.failure_surface}\n"
            f"Category: {diagnosis.category}\n"
            f"Components: {diagnosis.likely_components}\n"
            f"Error signatures: {diagnosis.error_signatures}\n"
            f"Stack traces:\n"
            + "\n---\n".join(diagnosis.stack_traces)
            + f"\nHypotheses:\n"
            + "\n".join(f"  - {h}" for h in diagnosis.ranked_hypotheses)
            + f"\nSummary: {diagnosis.summary}\n"
        )

        # Use the RAG search pipeline to find relevant source code
        query = f"{diagnosis.failure_surface} {' '.join(diagnosis.error_signatures[:2])}"
        code_context = search_repo(query, k=5)
        if code_context:
            user_prompt += (
                "\n=== RELEVANT SOURCE CODE (from repository index) ===\n"
                + code_context + "\n"
            )

        try:
            raw = call_llm(SYSTEM_PROMPT, user_prompt)
            data = extract_json(raw)
        except Exception:
            logger.exception("ReproducerAgent: LLM or JSON extraction failed")
            return ReproductionResult(notes="Script generation failed – see logs.")

        script = data.get("script", "")
        notes = data.get("notes", "")

        result = ReproductionResult(script=script, notes=notes)

        if execute and script:
            result = self._execute_script(result)

        return result

    @staticmethod
    def _execute_script(result: ReproductionResult) -> ReproductionResult:
        """Run the reproduction script in a temporary directory."""
        try:
            with tempfile.TemporaryDirectory(prefix="bug_repro_") as tmpdir:
                script_path = os.path.join(tmpdir, "repro.py")
                with open(script_path, "w", encoding="utf-8") as f:
                    f.write(result.script)

                proc = subprocess.run(
                    ["python", script_path],
                    capture_output=True,
                    text=True,
                    timeout=REPRODUCTION_TIMEOUT,
                    cwd=tmpdir,
                )
                result.executed = True
                result.exit_code = proc.returncode
                result.stdout = proc.stdout[:4000]
                result.stderr = proc.stderr[:4000]
                result.reproduced = proc.returncode != 0
        except subprocess.TimeoutExpired:
            result.executed = True
            result.exit_code = -1
            result.stderr = f"Script timed out after {REPRODUCTION_TIMEOUT}s"
            result.reproduced = False
        except Exception as exc:
            logger.exception("ReproducerAgent: execution failed")
            result.executed = False
            result.stderr = str(exc)

        return result
