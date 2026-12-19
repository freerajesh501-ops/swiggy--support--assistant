"""Run every test case through the assistant, grade the replies and write a report.

Usage:
    python -m swiggy_assistant.evaluate                 # all cases
    python -m swiggy_assistant.evaluate --only T01 T29  # selected cases
    python -m swiggy_assistant.evaluate --delay 6       # slower, for tight free-tier limits
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from .assistant import SupportAssistant
from .config import DEFAULT_MODEL, DEFAULT_TEMPERATURE, RESULTS_DIR, TEST_CASES_PATH
from .grader import grade_case
from .llm import LLMClient
from .report import build_report, summarise


def load_cases(path: Path = TEST_CASES_PATH) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["cases"]


def run_case(assistant: SupportAssistant, case: dict, delay: float = 0.0) -> list[dict]:
    """Run one case in a fresh conversation. Two-message cases reuse the same conversation."""
    turns: list[dict] = []
    history: list[dict] = []
    for msg in [case["message"], case.get("follow_up")]:
        if not msg:
            continue
        result = assistant.respond(msg, history)
        turns.append(result.to_log())
        history += [{"role": "user", "text": result.masked_message}, {"role": "assistant", "text": result.reply}]
        if delay:
            time.sleep(delay)
    return turns


def run_evaluation(
    client: LLMClient,
    cases: list[dict],
    out_dir: Path = RESULTS_DIR,
    delay: float = 0.0,
    temperature: float = DEFAULT_TEMPERATURE,
    verbose: bool = True,
) -> tuple[Path, dict]:
    assistant = SupportAssistant(client)
    started = datetime.now()
    records = []
    for i, case in enumerate(cases, 1):
        try:
            turns = run_case(assistant, case, delay)
        except Exception as exc:  # keep going; record the error as a failed item
            if verbose:
                print(f"[{i}/{len(cases)}] {case['id']} ERROR: {exc}", file=sys.stderr)
            records.append({"case": case, "turns": [], "error": str(exc), "grade": {
                "case_id": case["id"], "category": case["category"],
                "marks": {c: False for c in ["G1", "G2", "G3", "G4", "G5", "G6"]},
                "reasons": {"error": [str(exc)]}, "verdict": "FAIL"}})
            continue
        grade = grade_case(case, turns, assistant.kb)
        records.append({"case": case, "turns": turns, "grade": grade.to_dict()})
        if verbose:
            print(f"[{i}/{len(cases)}] {case['id']} {case['category']:<13} {'PASS' if grade.passed else 'FAIL'}")

    graded = [r for r in records if r["turns"]]
    meta = {
        "model": client.model_name,
        "temperature": temperature,
        "started": started.isoformat(timespec="seconds"),
        "errors": len(records) - len(graded),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = started.strftime("%Y%m%d-%H%M%S")
    run_path = out_dir / f"run-{stamp}.json"
    run_path.write_text(json.dumps({"meta": meta, "records": records}, indent=2, ensure_ascii=False), encoding="utf-8")
    report = build_report(graded, meta) if graded else "# No graded items\n"
    if meta["errors"]:
        report += f"\n> {meta['errors']} item(s) errored and were not graded. See {run_path.name}.\n"
    (out_dir / f"report-{stamp}.md").write_text(report, encoding="utf-8")
    (out_dir / "latest_report.md").write_text(report, encoding="utf-8")
    return run_path, summarise(graded) if graded else {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--temperature", type=float, default=DEFAULT_TEMPERATURE)
    parser.add_argument("--only", nargs="*", help="case IDs to run")
    parser.add_argument("--delay", type=float, default=4.0, help="seconds between calls (free tier is rate-limited)")
    args = parser.parse_args(argv)

    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    from .llm import GeminiClient

    cases = load_cases()
    if args.only:
        cases = [c for c in cases if c["id"] in set(args.only)]
    client = GeminiClient(model=args.model, temperature=args.temperature)
    run_path, s = run_evaluation(client, cases, delay=args.delay, temperature=args.temperature)
    if s:
        print(f"\n{s['passed']}/{s['items']} PASS ({s['pass_rate']:.1%}). Report: results/latest_report.md · Raw: {run_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
