# orchestrator — chains Diagnosis -> Reproduction -> Fix Planner

from __future__ import annotations
import sys, logging
from dataclasses import asdict
from .agents.diagnosis_agent import DiagnosisAgent
from .agents.fix_planner_agent import FixPlannerAgent
from .agents.reproducer_agent import ReproducerAgent

log = logging.getLogger(__name__)

# ansi color codes
BOLD, CYAN, GREEN, YELLOW, RST = "\033[1m", "\033[36m", "\033[32m", "\033[33m", "\033[0m"
STEPS = 3

def _color(code, txt):
    if hasattr(sys.stdout, "isatty") and sys.stdout.isatty():
        return f"{code}{txt}{RST}"
    return txt

def _ok(msg):   print(f"  {_color(GREEN, '✓')} {msg}")
def _skip(msg): print(f"  {_color(YELLOW, '–')} {msg}")


class Orchestrator:

    def __init__(self, execute_reproduction=False):
        self.execute_reproduction = execute_reproduction
        self.diag = DiagnosisAgent()
        self.repro = ReproducerAgent()
        self.fixer = FixPlannerAgent()

    # ---- pipeline ----

    def run(self, bug_report_text, logs_text):
        results = {}

        # 1) diagnosis
        self._header(1, "Diagnosis Agent – triage & log analysis")
        dx = self.diag.run(bug_report_text, logs_text)
        results["diagnosis"] = asdict(dx)
        _ok(f"Title: {dx.title}")
        _ok(f"Failure surface: {dx.failure_surface}")
        _ok(f"Category: {dx.category}  |  Severity: {dx.severity}")
        _ok(f"Errors: {', '.join(dx.error_signatures[:2]) or 'N/A'}")
        if dx.ranked_hypotheses:
            _ok(f"Top hypothesis: {dx.ranked_hypotheses[0]}")

        # 2) reproduction
        self._header(2, "Reproduction Agent – generating & running script")
        rp = self.repro.run(dx, execute=self.execute_reproduction)
        results["reproduction"] = asdict(rp)
        lines = len(rp.script.splitlines()) if rp.script else 0
        _ok(f"Script generated ({lines} lines)")
        if rp.executed:
            tag = "reproduced" if rp.reproduced else "not reproduced"
            _ok(f"Execution: {tag} (exit code {rp.exit_code})")
        else:
            _skip("Execution skipped (use --execute-reproduction to run)")

        # 3) fix plan
        self._header(3, "Fix Planner Agent – root cause & patch plan")
        fp = self.fixer.run(dx, rp)
        results["fix_plan"] = asdict(fp)
        _ok(f"Root cause: {fp.root_cause[:80]}...")
        _ok(f"{len(fp.patch_steps)} patch step(s)")
        _ok(f"{len(fp.validation_steps)} validation step(s)")
        _ok(f"Evidence refs: {len(fp.referenced_evidence)}")

        return results

    # ---- report printer ----

    def print_report(self, report):
        sep = "=" * 70
        print(f"\n{_color(BOLD, sep)}")
        print(_color(BOLD + CYAN, "  BUG ANALYSIS REPORT"))
        print(f"{_color(BOLD, sep)}\n")

        d = report.get("diagnosis", {})
        self._sec("DIAGNOSIS")
        for label, key in [("Title", "title"), ("Failure surface", "failure_surface"),
                           ("Category", "category"), ("Severity", "severity")]:
            print(f"  {label:18s}: {d.get(key, 'N/A')}")
        print(f"  {'Symptoms':18s}: {', '.join(d.get('symptoms', [])) or 'N/A'}")
        if d.get("error_signatures"):
            print(f"  {'Error signatures':18s}: {', '.join(d['error_signatures'])}")
        if d.get("anomalies"):
            print("  Anomalies:")
            for a in d["anomalies"]:      print(f"    • {a}")
        if d.get("ranked_hypotheses"):
            print("  Ranked hypotheses:")
            for i, h in enumerate(d["ranked_hypotheses"], 1): print(f"    {i}. {h}")
        print(f"  {'Summary':18s}: {d.get('summary', 'N/A')}")

        r = report.get("reproduction", {})
        self._sec("REPRODUCTION SCRIPT")
        print(r.get("script", "(none)"))
        if r.get("executed"):
            print(f"\n  Exit code  : {r.get('exit_code')}")
            print(f"  Reproduced : {r.get('reproduced')}")
            if r.get("stdout"): print(f"  Stdout     : {r['stdout'][:500]}")
            if r.get("stderr"): print(f"  Stderr     : {r['stderr'][:500]}")
        if r.get("notes"):
            print(f"\n  Notes: {r['notes']}")

        p = report.get("fix_plan", {})
        self._sec("ROOT CAUSE")
        print(f"  {p.get('root_cause', 'N/A')}")
        print(f"\n  Hypothesis: {p.get('hypothesis', 'N/A')}")

        if p.get("referenced_evidence"):
            self._sec("REFERENCED EVIDENCE")
            for ev in p["referenced_evidence"]: print(f"    ▸ {ev}")
        if p.get("referenced_repro_outcome"):
            print(f"\n  Repro outcome: {p['referenced_repro_outcome']}")

        self._sec("PATCH PLAN")
        for i, s in enumerate(p.get("patch_steps", []), 1):      print(f"  {i}. {s}")
        self._sec("VALIDATION STEPS")
        for i, s in enumerate(p.get("validation_steps", []), 1): print(f"  {i}. {s}")

        if p.get("patch_code"):
            self._sec("SUGGESTED PATCH")
            print(p["patch_code"])

        self._sec("RISK ASSESSMENT")
        print(f"  {p.get('risk_assessment', 'N/A')}")
        print(f"\n{_color(BOLD, sep)}\n")

    # ---- helpers ----

    @staticmethod
    def _header(n, label):
        print(f"\n{_color(BOLD + CYAN, f'[{n}/{STEPS}]')} {_color(BOLD, label)}...")

    @staticmethod
    def _sec(title):
        print(f"\n  {_color(BOLD + YELLOW, f'── {title} ──')}")
