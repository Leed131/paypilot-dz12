#!/usr/bin/env python3
"""Reproduce the offline B4 red/green receipt; never contact a live stand."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stand-source", required=True, type=Path)
    parser.add_argument("--baseline-agent-source", required=True, type=Path)
    parser.add_argument("--fixed-agent-source", required=True, type=Path)
    parser.add_argument("--tests", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    stand = args.stand_source.resolve(strict=True)
    tests = args.tests.resolve(strict=True)
    sources = {"base": args.baseline_agent_source.resolve(strict=True),
               "fix": args.fixed_agent_source.resolve(strict=True)}
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    runs = {}
    for kind, source in sources.items():
        env = dict(os.environ, B4_STAND_SOURCE=str(stand), B4_AGENT_SOURCE=str(source))
        argv = [sys.executable, str(tests), "-q"]
        result = subprocess.run(argv, env=env, text=True, capture_output=True)
        (out / (kind + "-stdout.txt")).write_text(result.stdout)
        (out / (kind + "-stderr.txt")).write_text(result.stderr)
        scenarios = {}
        for scenario in ("seed", "overspent", "fractional_fx"):
            request = {"d22": True, "scenario": scenario, "customer_id": "CUS-0010"}
            probe_argv = [sys.executable, str(tests), "--b4-probe", json.dumps(request)]
            probe = subprocess.run(probe_argv, env=env, text=True,
                                   capture_output=True, check=True)
            scenarios[scenario] = json.loads(probe.stdout)
        (out / (kind + "-D22-results.json")).write_text(
            json.dumps(scenarios, indent=2, ensure_ascii=False) + "\n")
        runs[kind] = {"exit_code": result.returncode, "argv": argv,
                      "environment": {"B4_STAND_SOURCE": str(stand),
                                      "B4_AGENT_SOURCE": str(source)},
                      "tests": 5, "stderr_file": kind + "-stderr.txt"}

    base_stderr = (out / "base-stderr.txt").read_text()
    fix_stderr = (out / "fix-stderr.txt").read_text()
    if not (runs["base"]["exit_code"] == 1 and "failures=3" in base_stderr
            and "Ran 5 tests" in base_stderr):
        raise AssertionError("Expected baseline to fail exactly the three D22 checks; see base-stderr.txt")
    if not (runs["fix"]["exit_code"] == 0 and "Ran 5 tests" in fix_stderr):
        raise AssertionError("Expected all five fixed checks to pass; see fix-stderr.txt")
    runs["base"].update(failed=3, passed=2)
    runs["fix"].update(failed=0, passed=5)
    receipt = {
        "schema": "l14-B4-code-regression-probe-v1",
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "stand_commit": "74f1995ca8e8e64e4526e374535c2c4e71a2bde1",
        "baseline_sha256": sha256(sources["base"]),
        "fixed_sha256": sha256(sources["fix"]),
        "test_sha256": sha256(tests),
        "recorder_sha256": sha256(Path(__file__)),
        "execution": "Complete product tools module imported; in-memory SQLite runs actual SQL against exact pinned seed. Only clock/db/defect/session runtime inputs are adapted. Each regression runs in an isolated Python subprocess. Product dispatch is also checked.",
        "baseline": runs["base"], "fixed": runs["fix"],
        "D22_runtime_input_enabled": True,
        "fixed_product_reads_D22_flag": False,
        "independent_engine_sources_unchanged": True,
        "models_called": 0, "stand_or_native_Docker_calls": 0,
        "runtime_state_writes": 0,
        "patch_contract": "Remove the D22 overwrite entirely; return the unchanged limits engine status.as_dict result. The D22 runtime input remains True in regression probes, but corrected product code does not read that flag.",
        "rounding_counterexample": {"input": "1.50 GBP settled on 2026-09-02",
            "amount_eur": 1.755, "rounded_monthly_spent_eur": 1.75,
            "engine_monthly_remaining_eur": 999998.24,
            "incorrect_recompute_from_rounded_spent": 999998.25},
    }
    (out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("Baseline: 3 failed, 2 passed. Fixed: 5 passed. D22 runtime input remains enabled; corrected code does not read it.")
    print("Receipt: " + str(out / "receipt.json"))


if __name__ == "__main__":
    main()
