"""DiagnosisAgent – combines triage and log analysis in a single pass."""

from __future__ import annotations

import logging

from ..models import DiagnosisResult
from ..utils import call_llm, extract_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """\
You are a senior engineer performing bug triage AND log analysis in one step.

Given a raw bug report and raw log output:

1. Parse the bug report: extract title, description, expected vs actual behaviour,
   and environment details.
2. Analyse the logs: extract error signatures, stack traces, and anomalies.
3. Identify the most likely failure surface and affected components.
4. Rank 2-4 hypotheses from most to least likely.

Return a single JSON object – no extra text:

{
  "title": "<short descriptive title>",
  "description": "<detailed description>",
  "symptoms": ["symptom 1", "symptom 2"],
  "expected_behavior": "<what should happen>",
  "actual_behavior": "<what actually happens>",
  "environment": {"key": "value"},
  "error_signatures": ["TypeError: ...", "AttributeError: ..."],
  "stack_traces": ["full traceback 1"],
  "anomalies": ["anomaly 1", "anomaly 2"],
  "failure_surface": "<specific component / module / function>",
  "likely_components": ["component_1", "component_2"],
  "severity": "critical | high | medium | low",
  "category": "<null_reference | type_error | logic_bug | config_issue | race_condition | resource_leak | auth_failure | dependency_error | other>",
  "ranked_hypotheses": [
    "Most likely: ...",
    "Alternative 1: ...",
    "Alternative 2: ..."
  ],
  "summary": "<2-3 sentence diagnosis conclusion>"
}
"""


class DiagnosisAgent:
    """Parse raw inputs, analyse logs, and produce a unified diagnosis."""

    def run(self, bug_report_text: str, logs_text: str) -> DiagnosisResult:
        user_prompt = (
            "=== RAW BUG REPORT ===\n"
            f"{bug_report_text}\n\n"
            "=== RAW LOGS ===\n"
            f"{logs_text}"
        )

        try:
            raw = call_llm(SYSTEM_PROMPT, user_prompt)
            data = extract_json(raw)
        except Exception:
            logger.exception("DiagnosisAgent: LLM or JSON extraction failed")
            return DiagnosisResult(summary="Diagnosis failed – see logs.")

        return DiagnosisResult(
            title=data.get("title", ""),
            description=data.get("description", ""),
            symptoms=data.get("symptoms", []),
            expected_behavior=data.get("expected_behavior", ""),
            actual_behavior=data.get("actual_behavior", ""),
            environment=data.get("environment", {}),
            error_signatures=data.get("error_signatures", []),
            stack_traces=data.get("stack_traces", []),
            anomalies=data.get("anomalies", []),
            failure_surface=data.get("failure_surface", ""),
            likely_components=data.get("likely_components", []),
            severity=data.get("severity", "unknown"),
            category=data.get("category", ""),
            ranked_hypotheses=data.get("ranked_hypotheses", []),
            summary=data.get("summary", ""),
        )
