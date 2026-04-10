"""Data models for the 3-agent bug analysis pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class DiagnosisResult:
    """Output of the Diagnosis Agent (triage + log analysis combined)."""
    title: str = ""
    description: str = ""
    symptoms: list[str] = field(default_factory=list)
    expected_behavior: str = ""
    actual_behavior: str = ""
    environment: dict[str, str] = field(default_factory=dict)
    error_signatures: list[str] = field(default_factory=list)
    stack_traces: list[str] = field(default_factory=list)
    anomalies: list[str] = field(default_factory=list)
    failure_surface: str = ""
    likely_components: list[str] = field(default_factory=list)
    severity: str = "unknown"
    category: str = ""
    ranked_hypotheses: list[str] = field(default_factory=list)
    summary: str = ""


@dataclass
class ReproductionResult:
    """Output of the Reproduction Agent."""
    script: str = ""
    executed: bool = False
    exit_code: Optional[int] = None
    stdout: str = ""
    stderr: str = ""
    reproduced: bool = False
    notes: str = ""


@dataclass
class FixPlan:
    """Output of the Fix Planner Agent."""
    root_cause: str = ""
    hypothesis: str = ""
    referenced_evidence: list[str] = field(default_factory=list)
    referenced_repro_outcome: str = ""
    patch_steps: list[str] = field(default_factory=list)
    validation_steps: list[str] = field(default_factory=list)
    patch_code: Optional[str] = None
    risk_assessment: str = ""
