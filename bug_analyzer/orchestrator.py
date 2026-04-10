"""Orchestrator – chains 3 agents into a single analysis pipeline.

Pipeline: Diagnosis → Reproduction → Fix Planner

Reuses the code_reviewer RAG pipeline (embeddings → FAISS index → search)
to give agents access to relevant source code from the repository.
"""

from __future__ import annotations

import logging
import sys
from dataclasses import asdict
from typing import Optional

from .agents.diagnosis_agent import DiagnosisAgent
from .agents.fix_planner_agent import FixPlannerAgent
from .agents.reproducer_agent import ReproducerAgent

logger = logging.getLogger(__name__)

# ── ANSI helpers (gracefully degrades on dumb terminals) ──────────────

_BOLD = "\033[1m"
_CYAN = "\033[36m"
_GREEN = "\033[32m"
_YELLOW = "\033[33m"
_RESET = "\033[0m"

_TOTAL_STEPS = 3


def _supports_colour() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def _c(code: str, text: str) -> str:
    return f"{code}{text}{_RESET}" if _supports_colour() else text


class Orchestrator:
    """Run the full 3-agent bug-analysis pipeline."""

    def __init__(self, execute_reproduction: bool = False) -> None:
        self.execute_reproduction = execute_reproduction
        self.diagnosis_agent = DiagnosisAgent()
        self.reproducer_agent = ReproducerAgent()
        self.fix_planner_agent = FixPlannerAgent()

    def run(self, bug_report_text: str, logs_text: str) -> dict:
        """Execute every agent in sequence and return a combined report dict."""
        results: dict = {}

        # ── Step 1: Diagnosis (triage + log analysis) ────────────────
        self._step_header(1, "Diagnosis Agent – triage & log analysis")
        diagnosis = self.diagnosis_agent.run(bug_report_text, logs_text)
        results["diagnosis"] = asdict(diagnosis)
        print(f"  {_c(_GREEN, '✓')} Title: {diagnosis.title}")
        print(f"  {_c(_GREEN, '✓')} Failure surface: {diagnosis.failure_surface}")
        print(f"  {_c(_GREEN, '✓')} Category: {diagnosis.category}  |  Severity: {diagnosis.severity}")
        print(f"  {_c(_GREEN, '✓')} Errors: {', '.join(diagnosis.error_signatures[:2]) or 'N/A'}")
        if diagnosis.ranked_hypotheses:
            print(f"  {_c(_GREEN, '✓')} Top hypothesis: {diagnosis.ranked_hypotheses[0]}")

        # ── Step 2: Reproduction ─────────────────────────────────────
        self._step_header(2, "Reproduction Agent – generating & running script")
        reproduction = self.reproducer_agent.run(
            diagnosis,
            execute=self.execute_reproduction,
        )
        results["reproduction"] = asdict(reproduction)
        line_count = len(reproduction.script.splitlines()) if reproduction.script else 0
        print(f"  {_c(_GREEN, '✓')} Script generated ({line_count} lines)")
        if reproduction.executed:
            status = "reproduced" if reproduction.reproduced else "not reproduced"
            print(
                f"  {_c(_GREEN, '✓')} Execution: {status} "
                f"(exit code {reproduction.exit_code})"
            )
        else:
            print(f"  {_c(_YELLOW, '–')} Execution skipped (use --execute to run)")

        # ── Step 3: Fix Plan ─────────────────────────────────────────
        self._step_header(3, "Fix Planner Agent – root cause & patch plan")
        fix_plan = self.fix_planner_agent.run(
            diagnosis,
            reproduction,
        )
        results["fix_plan"] = asdict(fix_plan)
        print(f"  {_c(_GREEN, '✓')} Root cause: {fix_plan.root_cause[:80]}...")
        print(f"  {_c(_GREEN, '✓')} {len(fix_plan.patch_steps)} patch step(s)")
        print(f"  {_c(_GREEN, '✓')} {len(fix_plan.validation_steps)} validation step(s)")
        print(f"  {_c(_GREEN, '✓')} Evidence refs: {len(fix_plan.referenced_evidence)}")

        return results

    # ── Pretty-print the final report ────────────────────────────────

    def print_report(self, report: dict) -> None:
        """Print a human-readable summary to stdout."""
        sep = "=" * 70

        print(f"\n{_c(_BOLD, sep)}")
        print(_c(_BOLD + _CYAN, "  BUG ANALYSIS REPORT"))
        print(f"{_c(_BOLD, sep)}\n")

        # Diagnosis
        d = report.get("diagnosis", {})
        self._section("DIAGNOSIS")
        print(f"  Title           : {d.get('title', 'N/A')}")
        print(f"  Failure surface : {d.get('failure_surface', 'N/A')}")
        print(f"  Category        : {d.get('category', 'N/A')}")
        print(f"  Severity        : {d.get('severity', 'N/A')}")
        print(f"  Symptoms        : {', '.join(d.get('symptoms', [])) or 'N/A'}")
        if d.get("error_signatures"):
            print(f"  Error signatures: {', '.join(d['error_signatures'])}")
        if d.get("anomalies"):
            print("  Anomalies:")
            for a in d["anomalies"]:
                print(f"    • {a}")
        if d.get("ranked_hypotheses"):
            print("  Ranked hypotheses:")
            for i, h in enumerate(d["ranked_hypotheses"], 1):
                print(f"    {i}. {h}")
        print(f"  Summary         : {d.get('summary', 'N/A')}")

        # Reproduction
        r = report.get("reproduction", {})
        self._section("REPRODUCTION SCRIPT")
        print(r.get("script", "(none)"))
        if r.get("executed"):
            print(f"\n  Exit code  : {r.get('exit_code')}")
            print(f"  Reproduced : {r.get('reproduced')}")
            if r.get("stdout"):
                print(f"  Stdout     : {r['stdout'][:500]}")
            if r.get("stderr"):
                print(f"  Stderr     : {r['stderr'][:500]}")
        if r.get("notes"):
            print(f"\n  Notes: {r['notes']}")

        # Fix Plan
        p = report.get("fix_plan", {})
        self._section("ROOT CAUSE")
        print(f"  {p.get('root_cause', 'N/A')}")
        print(f"\n  Hypothesis: {p.get('hypothesis', 'N/A')}")

        if p.get("referenced_evidence"):
            self._section("REFERENCED EVIDENCE")
            for ev in p["referenced_evidence"]:
                print(f"    ▸ {ev}")
        if p.get("referenced_repro_outcome"):
            print(f"\n  Repro outcome: {p['referenced_repro_outcome']}")

        self._section("PATCH PLAN")
        for i, step in enumerate(p.get("patch_steps", []), 1):
            print(f"  {i}. {step}")

        self._section("VALIDATION STEPS")
        for i, step in enumerate(p.get("validation_steps", []), 1):
            print(f"  {i}. {step}")

        if p.get("patch_code"):
            self._section("SUGGESTED PATCH")
            print(p["patch_code"])

        self._section("RISK ASSESSMENT")
        print(f"  {p.get('risk_assessment', 'N/A')}")

        print(f"\n{_c(_BOLD, sep)}\n")

    # ── Internal helpers ─────────────────────────────────────────────

    @staticmethod
    def _step_header(n: int, label: str) -> None:
        print(f"\n{_c(_BOLD + _CYAN, f'[{n}/{_TOTAL_STEPS}]')} {_c(_BOLD, label)}...")

    @staticmethod
    def _section(title: str) -> None:
        print(f"\n  {_c(_BOLD + _YELLOW, f'── {title} ──')}")
