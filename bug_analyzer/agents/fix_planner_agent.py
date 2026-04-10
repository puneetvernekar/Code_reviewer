"""FixPlannerAgent – proposes root cause, patch plan, and optional patch code.

Uses the code_reviewer RAG pipeline (via search_repo) to find relevant source
code when a repository has been indexed.
"""

from __future__ import annotations

import logging

from ..models import DiagnosisResult, FixPlan, ReproductionResult
from ..utils import call_llm, extract_json, search_repo

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a senior software engineer proposing a fix.  You receive a diagnosis,
reproduction results, and (optionally) relevant source code retrieved from the
repository.

You MUST:
1. State a clear root-cause.
2. Provide a hypothesis explaining *why* the defect occurs.
3. Explicitly reference specific evidence (log lines, error messages, repro
   output) that supports the root cause.
4. Explicitly reference the reproduction outcome.
5. Propose step-by-step patch plan.
6. Propose validation / verification steps.
7. Optionally provide actual code changes.
8. Assess risk of the proposed fix.

Return a single JSON object – no extra text:

{
  "root_cause": "<concise root cause>",
  "hypothesis": "<detailed explanation of why this happens>",
  "referenced_evidence": [
    "Log line X shows ...",
    "Stack trace indicates ..."
  ],
  "referenced_repro_outcome": "<summary of what the reproduction script showed>",
  "patch_steps": ["step 1", "step 2"],
  "validation_steps": ["test 1", "test 2"],
  "patch_code": "<code diff or snippet, or null if not applicable>",
  "risk_assessment": "<what could go wrong with this fix>"
}
"""


class FixPlannerAgent:
    """Synthesise diagnosis + reproduction into a root-cause analysis and fix plan.

    Uses code_reviewer's search_code() (via search_repo()) to retrieve
    relevant source files as context.
    """

    def run(
        self,
        diagnosis: DiagnosisResult,
        reproduction: ReproductionResult,
    ) -> FixPlan:
        user_prompt = (
            "=== DIAGNOSIS ===\n"
            f"Title: {diagnosis.title}\n"
            f"Actual behaviour: {diagnosis.actual_behavior}\n"
            f"Failure surface: {diagnosis.failure_surface}\n"
            f"Category: {diagnosis.category}\n"
            f"Severity: {diagnosis.severity}\n"
            f"Components: {diagnosis.likely_components}\n"
            f"Error signatures: {diagnosis.error_signatures}\n"
            f"Stack traces:\n"
            + "\n---\n".join(diagnosis.stack_traces)
            + f"\nAnomalies: {diagnosis.anomalies}\n"
            f"Hypotheses:\n"
            + "\n".join(f"  - {h}" for h in diagnosis.ranked_hypotheses)
            + f"\nSummary: {diagnosis.summary}\n\n"
            "=== REPRODUCTION ===\n"
            f"Reproduced: {reproduction.reproduced}\n"
            f"Exit code: {reproduction.exit_code}\n"
            f"Stdout: {reproduction.stdout[:1500]}\n"
            f"Stderr: {reproduction.stderr[:1500]}\n"
            f"Notes: {reproduction.notes}"
        )

        # Use the RAG search pipeline to find relevant source code
        query = f"{diagnosis.failure_surface} {diagnosis.category} {' '.join(diagnosis.error_signatures[:2])}"
        code_context = search_repo(query, k=3)
        if code_context:
            user_prompt += (
                "\n\n=== RELEVANT SOURCE CODE (from repository index) ===\n"
                + code_context
            )

        try:
            raw = call_llm(SYSTEM_PROMPT, user_prompt)
            data = extract_json(raw)
        except Exception:
            logger.exception("FixPlannerAgent: LLM or JSON extraction failed")
            return FixPlan(root_cause="Fix planning failed – see logs.")

        return FixPlan(
            root_cause=data.get("root_cause", ""),
            hypothesis=data.get("hypothesis", ""),
            referenced_evidence=data.get("referenced_evidence", []),
            referenced_repro_outcome=data.get("referenced_repro_outcome", ""),
            patch_steps=data.get("patch_steps", []),
            validation_steps=data.get("validation_steps", []),
            patch_code=data.get("patch_code"),
            risk_assessment=data.get("risk_assessment", ""),
        )
