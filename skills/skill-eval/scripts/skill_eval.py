#!/usr/bin/env python3
"""Measure whether a skill helps: run its eval cases with and without it, then report the lift.

Thin layer over `claude plugin eval`, which already runs every case twice (with the skill, and a
no-skill baseline) in a throwaway home, so personal skills, CLAUDE.md, hooks and MCP servers never
leak into either arm. This script adds safe defaults, keeps results out of the repo, checks the bench
with a lift and a placebo skill, and turns the JSON into a verdict.

    python skill_eval.py run <skill-dir> [--model haiku] [--runs 3] [--max-cost 1.00] [--allow-tools Write Bash] [--scaffold] [--case <glob>]
    python skill_eval.py calibrate [--model haiku]
    python skill_eval.py summarize <result.json>

Standard library only. The unit tests use a fake runner, so CI never calls a model.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
CALIBRATION = HERE / "calibration"

# A skill "helps" when it adds at least one passing run in three over the baseline.
HELPS = 0.33
NOISE = 0.10


def build_command(skill_dir: Path, out_json: Path, out_dir: Path, model: str, runs: int,
                  max_cost: float | None, allow_tools: list[str], scaffold: bool = False, case: str | None = None) -> list[str]:
    cmd = ["claude", "plugin", "eval", ".", "--trust-plugin", "--no-publish",
           "--model", model, "--runs", str(runs), "--threshold", "0",
           "--json", str(out_json), "--output-dir", str(out_dir)]
    if max_cost is not None:
        cmd += ["--max-cost-usd", f"{max_cost:.2f}"]
    if allow_tools:
        cmd += ["--allow-tools", *allow_tools]
    if case:
        cmd += ["--case", case]
    if scaffold:   # runs the case's own scaffold_script (bash); only for cases you wrote
        cmd.append("--scaffold")
    return cmd


def verdict(a: dict) -> str:
    with_, without = a.get("score", 0) or 0, a.get("scoreWithout", 0) or 0
    delta = with_ - without
    if without >= 0.999 and with_ >= 0.999:
        return "too easy: passes without the skill, the case measures nothing"
    if delta >= HELPS:
        return "helps"
    if delta <= -HELPS:
        return "hurts"
    if abs(delta) <= NOISE:
        return "no measurable lift"
    return "unclear: add runs or sharper checks"


def summarize(result: dict) -> dict:
    rows = []
    for case in result.get("cases", []):
        a = case.get("aggregates", {})
        arms = case.get("arms", {})
        errors = sum(1 for runs in arms.values() for r in runs if r.get("error"))
        rows.append({
            "case": case.get("name"),
            "with": a.get("score"), "without": a.get("scoreWithout"),
            "pass_with": a.get("passRate"), "pass_without": a.get("passRateWithout"),
            "delta": a.get("delta"), "runs": case.get("runsPerCase"),
            "errors": errors,
            "verdict": f"invalid: {errors} run(s) errored, see result.json" if errors else verdict(a),
        })
    if not rows:
        overall = "invalid: no cases ran"
    elif any(r["errors"] for r in rows):
        overall = "invalid: fix the errored runs before reading any number"
    else:
        overall = "helps" if rows and all(r["verdict"] == "helps" for r in rows) else (
            "no case shows lift" if rows and not any(r["verdict"] == "helps" for r in rows) else "mixed")
    return {"cost_usd": round(result.get("costUsd") or 0, 4),
            "seconds": result.get("durationSeconds"), "cases": rows, "overall": overall}


def print_summary(s: dict) -> None:
    print(f"{'case':28} {'with':>5} {'w/o':>5} {'delta':>6}  verdict")
    for r in s["cases"]:
        print(f"{str(r['case'])[:28]:28} {r['with'] or 0:5.2f} {r['without'] or 0:5.2f} "
              f"{r['delta'] or 0:+6.2f}  {r['verdict']}")
    print(f"overall: {s['overall']}   cost ${s['cost_usd']}   {s['seconds']} s")


def run(skill_dir: Path, model: str, runs: int, max_cost: float | None, allow_tools: list[str],
        runner=subprocess.run, scaffold: bool = False, case: str | None = None) -> dict:
    skill_dir = skill_dir.resolve()
    if not (skill_dir / "SKILL.md").is_file() or not (skill_dir / "evals").is_dir():
        raise SystemExit(f"{skill_dir} needs SKILL.md and an evals/ folder")
    work = Path(tempfile.mkdtemp(prefix="skill-eval-"))
    out_json = work / "result.json"
    cmd = build_command(skill_dir, out_json, work / "results", model, runs, max_cost, allow_tools, scaffold, case)
    cmd[0] = shutil.which(cmd[0]) or cmd[0]   # claude.cmd / claude.exe on Windows
    proc = runner(cmd, cwd=str(skill_dir), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not out_json.is_file():
        sys.stderr.write(proc.stdout[-2000:] + proc.stderr[-2000:])
        raise SystemExit(f"eval produced no result (exit {proc.returncode})")
    result = json.loads(out_json.read_text(encoding="utf-8"))
    print(f"full result: {out_json}")
    return summarize(result)


def calibrate(model: str, runner=subprocess.run) -> bool:
    """The bench is trusted only if a skill holding an unknowable fact shows lift and a placebo shows none."""
    lift = run(CALIBRATION / "cal-lift", model, 3, 0.50, ["Write"], runner)
    placebo = run(CALIBRATION / "cal-placebo", model, 3, 0.50, ["Write"], runner)
    ok = (lift["overall"] == "helps"
          and placebo["cases"] and not placebo["overall"].startswith("invalid")
          and all(r["delta"] is not None and abs(r["delta"]) <= NOISE for r in placebo["cases"]))
    print("lift skill:");    print_summary(lift)
    print("placebo skill:"); print_summary(placebo)
    print("bench OK" if ok else "bench NOT trustworthy: fix graders or isolation before measuring real skills")
    return ok


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("skill_dir", type=Path)
    for q in (r, sub.add_parser("calibrate")):
        q.add_argument("--model", default="haiku")
    r.add_argument("--runs", type=int, default=3)
    r.add_argument("--max-cost", type=float, default=1.00)
    r.add_argument("--allow-tools", nargs="*", default=[])
    r.add_argument("--case", help="only cases whose name matches this glob")
    r.add_argument("--scaffold", action="store_true", help="run each case's scaffold_script (cases you wrote only)")
    sm = sub.add_parser("summarize"); sm.add_argument("result", type=Path)
    a = p.parse_args(argv)
    if a.cmd != "summarize" and not shutil.which("claude"):
        raise SystemExit("claude CLI not found")
    if a.cmd == "run":
        print_summary(run(a.skill_dir, a.model, a.runs, a.max_cost, a.allow_tools, scaffold=a.scaffold, case=a.case)); return 0
    if a.cmd == "calibrate":
        return 0 if calibrate(a.model) else 1
    print_summary(summarize(json.loads(a.result.read_text(encoding="utf-8")))); return 0


if __name__ == "__main__":
    sys.exit(main())
