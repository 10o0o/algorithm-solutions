#!/usr/bin/env python3
"""Universal stress-test runner supporting Python and C++20 targets/brutes."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CPP_SUFFIXES = {".cpp", ".cc", ".cxx"}
CPP_BASE_FLAGS = ("-std=c++20", "-O2", "-Wall", "-Wextra")
CPP_SANITIZE_FLAGS = ("-fsanitize=address,undefined", "-fno-omit-frame-pointer", "-g")


class StressError(RuntimeError):
    """Setup, argument, or compilation error."""


@dataclass(frozen=True)
class RunResult:
    status: str  # "OK" | "RTE" | "TLE"
    stdout: str
    stderr: str
    returncode: int | None
    elapsed_ms: float


def _coerce_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def compile_cpp(source: Path, output: Path, sanitize: bool = False) -> list[str]:
    cmd = ["g++", *CPP_BASE_FLAGS]
    if sanitize:
        cmd.extend(CPP_SANITIZE_FLAGS)
    cmd.extend([str(source), "-o", str(output)])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    except OSError as exc:
        raise StressError(f"Failed to invoke g++ for {source}: {exc}") from exc
    if proc.returncode != 0:
        details = (proc.stderr or proc.stdout).strip()
        raise StressError(f"Compilation failed for {source}:\n{details}")
    return [str(output)]


def prepare_command(
    path: Path,
    role: str,
    build_dir: Path,
    *,
    sanitize: bool = False,
) -> list[str]:
    resolved = path.resolve()
    if not resolved.is_file():
        raise StressError(f"{role} file not found: {path}")
    suffix = resolved.suffix.lower()
    if suffix == ".py":
        return [sys.executable, str(resolved)]
    if suffix in CPP_SUFFIXES:
        binary = build_dir / f"{role}_{resolved.stem}.out"
        return compile_cpp(resolved, binary, sanitize=sanitize)
    if os.access(resolved, os.X_OK):
        return [str(resolved)]
    raise StressError(
        f"Unsupported {role} file type: {path} (expected .py, .cpp, or executable)"
    )


def run_process(
    cmd: list[str],
    *,
    input_text: str | None = None,
    timeout: float = 2.0,
) -> RunResult:
    started = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            input=input_text,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        return RunResult(
            status="TLE",
            stdout=_coerce_text(exc.stdout),
            stderr=_coerce_text(exc.stderr),
            returncode=None,
            elapsed_ms=elapsed_ms,
        )
    except OSError as exc:
        elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
        return RunResult(
            status="RTE",
            stdout="",
            stderr=str(exc),
            returncode=-1,
            elapsed_ms=elapsed_ms,
        )
    elapsed_ms = round((time.monotonic() - started) * 1000.0, 2)
    status = "OK" if proc.returncode == 0 else "RTE"
    return RunResult(
        status=status,
        stdout=proc.stdout,
        stderr=proc.stderr,
        returncode=proc.returncode,
        elapsed_ms=elapsed_ms,
    )


def outputs_match(expected: str, actual: str) -> bool:
    return expected.split() == actual.split()


def save_artifacts(
    out_dir: Path,
    *,
    input_text: str,
    expected_text: str,
    actual_text: str,
    meta: dict[str, Any],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "input.txt").write_text(input_text, encoding="utf-8")
    (out_dir / "expected.txt").write_text(expected_text, encoding="utf-8")
    (out_dir / "actual.txt").write_text(actual_text, encoding="utf-8")
    (out_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def run_stress(
    *,
    sol: Path,
    brute: Path | None,
    gen: Path,
    cases: int = 100,
    timeout: float = 2.0,
    out_dir: Path = Path(".local/stress"),
    checker: Path | None = None,
    sanitize: bool = False,
    seed: int = 1,
) -> tuple[bool, dict[str, Any]]:
    if brute is None and checker is None:
        raise StressError("At least one of --brute or --checker must be provided")
    if cases < 1:
        raise StressError("--cases must be >= 1")
    if timeout <= 0:
        raise StressError("--timeout must be > 0")

    with tempfile.TemporaryDirectory(prefix="cp-stress-build-") as tmp_name:
        build_dir = Path(tmp_name)
        sol_cmd = prepare_command(sol, "sol", build_dir, sanitize=sanitize)
        brute_cmd = (
            prepare_command(brute, "brute", build_dir, sanitize=sanitize)
            if brute is not None
            else None
        )
        gen_cmd = prepare_command(gen, "gen", build_dir, sanitize=False)
        checker_cmd = (
            prepare_command(checker, "checker", build_dir, sanitize=False)
            if checker is not None
            else None
        )
        scratch_dir = build_dir / "scratch"
        if checker_cmd is not None:
            scratch_dir.mkdir(parents=True, exist_ok=True)

        for case_idx in range(1, cases + 1):
            case_seed = seed + case_idx - 1
            base_meta: dict[str, Any] = {
                "verdict": "PASS",
                "case": case_idx,
                "cases_total": cases,
                "seed": case_seed,
                "timeout": timeout,
                "sol": str(sol),
                "brute": str(brute) if brute is not None else None,
                "gen": str(gen),
                "checker": str(checker) if checker is not None else None,
                "sanitize": sanitize,
                "sol_returncode": None,
                "sol_stderr": "",
                "brute_returncode": None,
                "brute_stderr": "",
                "checker_returncode": None,
                "checker_stderr": "",
                "elapsed_ms": 0.0,
            }

            gen_res = run_process([*gen_cmd, str(case_seed)], timeout=timeout)
            if gen_res.status != "OK":
                base_meta["verdict"] = f"GEN_{gen_res.status}"
                base_meta["elapsed_ms"] = gen_res.elapsed_ms
                save_artifacts(
                    out_dir,
                    input_text=gen_res.stdout,
                    expected_text="",
                    actual_text="",
                    meta=base_meta,
                )
                return False, base_meta
            input_text = gen_res.stdout

            expected_text = ""
            if brute_cmd is not None:
                brute_res = run_process(brute_cmd, input_text=input_text, timeout=timeout)
                base_meta["brute_returncode"] = brute_res.returncode
                base_meta["brute_stderr"] = brute_res.stderr
                if brute_res.status != "OK":
                    base_meta["verdict"] = f"BRUTE_{brute_res.status}"
                    base_meta["elapsed_ms"] = brute_res.elapsed_ms
                    save_artifacts(
                        out_dir,
                        input_text=input_text,
                        expected_text=brute_res.stdout,
                        actual_text="",
                        meta=base_meta,
                    )
                    return False, base_meta
                expected_text = brute_res.stdout

            sol_res = run_process(sol_cmd, input_text=input_text, timeout=timeout)
            base_meta["sol_returncode"] = sol_res.returncode
            base_meta["sol_stderr"] = sol_res.stderr
            base_meta["elapsed_ms"] = sol_res.elapsed_ms
            if sol_res.status != "OK":
                base_meta["verdict"] = sol_res.status
                save_artifacts(
                    out_dir,
                    input_text=input_text,
                    expected_text=expected_text,
                    actual_text=sol_res.stdout,
                    meta=base_meta,
                )
                return False, base_meta
            actual_text = sol_res.stdout

            if checker_cmd is not None:
                in_file = scratch_dir / "input.txt"
                exp_file = scratch_dir / "expected.txt"
                act_file = scratch_dir / "actual.txt"
                in_file.write_text(input_text, encoding="utf-8")
                act_file.write_text(actual_text, encoding="utf-8")
                if brute_cmd is not None:
                    exp_file.write_text(expected_text, encoding="utf-8")
                    check_args = [*checker_cmd, str(in_file), str(exp_file), str(act_file)]
                else:
                    check_args = [*checker_cmd, str(in_file), str(act_file)]
                check_res = run_process(check_args, timeout=timeout)
                base_meta["checker_returncode"] = check_res.returncode
                base_meta["checker_stderr"] = check_res.stderr
                if check_res.status == "TLE":
                    base_meta["verdict"] = "CHECKER_TLE"
                    save_artifacts(
                        out_dir,
                        input_text=input_text,
                        expected_text=expected_text,
                        actual_text=actual_text,
                        meta=base_meta,
                    )
                    return False, base_meta
                if check_res.returncode != 0:
                    base_meta["verdict"] = "WA"
                    save_artifacts(
                        out_dir,
                        input_text=input_text,
                        expected_text=expected_text,
                        actual_text=actual_text,
                        meta=base_meta,
                    )
                    return False, base_meta
            elif not outputs_match(expected_text, actual_text):
                base_meta["verdict"] = "WA"
                save_artifacts(
                    out_dir,
                    input_text=input_text,
                    expected_text=expected_text,
                    actual_text=actual_text,
                    meta=base_meta,
                )
                return False, base_meta

    return True, {"verdict": "PASS", "cases_passed": cases, "cases_total": cases}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Universal CP stress-test runner. Auto-detects .py and .cpp files, "
            "compiles C++20 once, and saves counterexample artifacts on first failure. "
            "Custom checker protocol: <checker> <input> <expected> <actual> when --brute "
            "is set, or <checker> <input> <actual> when --brute is omitted (exit 0 = pass)."
        )
    )
    parser.add_argument("--sol", type=Path, required=True, help="Solution source (.py or .cpp)")
    parser.add_argument("--brute", type=Path, default=None, help="Brute-force oracle (.py or .cpp)")
    parser.add_argument("--gen", type=Path, required=True, help="Test generator (.py or .cpp)")
    parser.add_argument("--cases", type=int, default=100, help="Number of test cases (default: 100)")
    parser.add_argument(
        "--timeout",
        type=float,
        default=2.0,
        help="Per-run timeout in seconds (default: 2.0)",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(".local/stress"),
        help="Directory for failing artifacts (default: .local/stress)",
    )
    parser.add_argument(
        "--checker",
        type=Path,
        default=None,
        help="Optional custom checker (.py, .cpp, or executable)",
    )
    parser.add_argument(
        "--sanitize",
        action="store_true",
        help="Enable ASan/UBSan when compiling .cpp targets/brutes",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=1,
        help="Initial seed passed to generator as argv[1] (default: 1)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        passed, summary = run_stress(
            sol=args.sol,
            brute=args.brute,
            gen=args.gen,
            cases=args.cases,
            timeout=args.timeout,
            out_dir=args.out_dir,
            checker=args.checker,
            sanitize=args.sanitize,
            seed=args.seed,
        )
    except StressError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if passed:
        print(f"PASS: {summary['cases_passed']}/{summary['cases_total']} cases passed.")
        return 0

    print(
        f"FAIL [{summary['verdict']}] on case {summary['case']}/{summary['cases_total']} "
        f"(seed={summary['seed']}) — artifacts saved to {args.out_dir}",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
