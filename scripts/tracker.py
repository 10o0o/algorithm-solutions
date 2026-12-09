#!/usr/bin/env python3
"""CLI manager for TRACKER.yaml (Re-solve queue, mistake log, schema validation)."""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TRACKER_PATH = REPO_ROOT / "TRACKER.yaml"

FAILURE_CODES: tuple[str, ...] = ("OBS", "MOD", "KNOW", "IMPL", "SPEED")
FAILURE_CODE_SET = frozenset(FAILURE_CODES)
STAGES: tuple[str, ...] = ("d3", "d14", "graduated")
STAGE_SET = frozenset(STAGES)
REQUIRED_HANDLES: tuple[str, ...] = ("atcoder", "codeforces")
ALLOWED_LANGS = frozenset({"py", "cpp"})
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_valid_date_str(value: Any) -> bool:
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _is_valid_iso_timestamp_or_date(value: Any) -> bool:
    if _is_valid_date_str(value):
        return True
    if not isinstance(value, str):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def validate_tracker_data(data: Any) -> list[str]:
    """Return a list of schema validation errors for parsed TRACKER.yaml data."""
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["root must be a YAML mapping"]

    # handles
    handles = data.get("handles")
    if not isinstance(handles, dict) or not handles:
        errors.append("handles must be a non-empty mapping")
    else:
        for req in REQUIRED_HANDLES:
            if req not in handles:
                errors.append(f"handles.{req} is required")
        for key, val in handles.items():
            if not isinstance(key, str) or not key.strip():
                errors.append("handles keys must be non-empty strings")
            if not isinstance(val, str) or not val.strip():
                errors.append(f"handles.{key} must be a non-empty string")

    # phase (1..4)
    phase = data.get("phase")
    if not _is_strict_int(phase) or not (1 <= phase <= 4):
        errors.append("phase must be an integer between 1 and 4")

    # last_synced (optional, nullable)
    if "last_synced" in data and data["last_synced"] is not None:
        if not _is_valid_iso_timestamp_or_date(data["last_synced"]):
            errors.append("last_synced must be null or a valid YYYY-MM-DD / ISO-8601 string")

    # preferences (optional)
    if "preferences" in data and data["preferences"] is not None:
        prefs = data["preferences"]
        if not isinstance(prefs, dict):
            errors.append("preferences must be a mapping")
        else:
            if "primary_lang" in prefs and prefs["primary_lang"] not in ALLOWED_LANGS:
                errors.append("preferences.primary_lang must be 'py' or 'cpp'")
            if "optional_langs" in prefs:
                opt = prefs["optional_langs"]
                if not isinstance(opt, list) or any(
                    lang not in ALLOWED_LANGS for lang in opt
                ):
                    errors.append("preferences.optional_langs must be a list of 'py'/'cpp'")

    # ratings (optional)
    if "ratings" in data and data["ratings"] is not None:
        ratings = data["ratings"]
        if not isinstance(ratings, dict):
            errors.append("ratings must be a mapping")
        else:
            for platform, entry in ratings.items():
                if not isinstance(entry, dict):
                    errors.append(f"ratings.{platform} must be a mapping")
                    continue
                if entry.get("rating") is not None and not _is_strict_int(entry["rating"]):
                    errors.append(f"ratings.{platform}.rating must be an integer or null")
                if entry.get("updated") is not None and not _is_valid_date_str(
                    entry["updated"]
                ):
                    errors.append(
                        f"ratings.{platform}.updated must be null or a YYYY-MM-DD string"
                    )

    # resolve_queue
    resolve_queue = data.get("resolve_queue")
    if not isinstance(resolve_queue, list):
        errors.append("resolve_queue must be a list")
    else:
        seen_problems: set[str] = set()
        for idx, item in enumerate(resolve_queue):
            prefix = f"resolve_queue[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be a mapping")
                continue
            problem = item.get("problem")
            if not isinstance(problem, str) or not problem.strip():
                errors.append(f"{prefix}.problem must be a non-empty string")
            else:
                if problem in seen_problems:
                    errors.append(f"{prefix}.problem duplicate entry: {problem}")
                seen_problems.add(problem)

            stage = item.get("stage")
            if stage not in STAGE_SET:
                errors.append(f"{prefix}.stage must be one of {STAGES}")

            due_date = item.get("due_date")
            if stage in ("d3", "d14"):
                if not _is_valid_date_str(due_date):
                    errors.append(
                        f"{prefix}.due_date must be a YYYY-MM-DD string for stage {stage}"
                    )
            elif stage == "graduated":
                if due_date is not None and not _is_valid_date_str(due_date):
                    errors.append(
                        f"{prefix}.due_date must be null or a YYYY-MM-DD string"
                    )

            if "code" in item and item["code"] is not None:
                if item["code"] not in FAILURE_CODE_SET:
                    errors.append(f"{prefix}.code must be one of {FAILURE_CODES}")

            for date_field in ("added_date", "last_updated"):
                if date_field in item and item[date_field] is not None:
                    if not _is_valid_date_str(item[date_field]):
                        errors.append(
                            f"{prefix}.{date_field} must be a YYYY-MM-DD string"
                        )

            if "attempts" in item and item["attempts"] is not None:
                if not _is_strict_int(item["attempts"]) or item["attempts"] < 0:
                    errors.append(f"{prefix}.attempts must be a non-negative integer")

    # mistakes
    mistakes = data.get("mistakes")
    if not isinstance(mistakes, list):
        errors.append("mistakes must be a list")
    else:
        for idx, item in enumerate(mistakes):
            prefix = f"mistakes[{idx}]"
            if not isinstance(item, dict):
                errors.append(f"{prefix} must be a mapping")
                continue
            problem = item.get("problem")
            if not isinstance(problem, str) or not problem.strip():
                errors.append(f"{prefix}.problem must be a non-empty string")
            code = item.get("code")
            if code not in FAILURE_CODE_SET:
                errors.append(f"{prefix}.code must be one of {FAILURE_CODES}")
            if not _is_valid_date_str(item.get("date")):
                errors.append(f"{prefix}.date must be a YYYY-MM-DD string")

    # contests (optional)
    if "contests" in data and data["contests"] is not None:
        contests = data["contests"]
        if not isinstance(contests, list):
            errors.append("contests must be a list")
        else:
            for idx, item in enumerate(contests):
                prefix = f"contests[{idx}]"
                if not isinstance(item, dict):
                    errors.append(f"{prefix} must be a mapping")
                    continue
                if not isinstance(item.get("id"), str) or not item["id"].strip():
                    errors.append(f"{prefix}.id must be a non-empty string")
                if not isinstance(item.get("platform"), str) or not item["platform"].strip():
                    errors.append(f"{prefix}.platform must be a non-empty string")
                if not _is_valid_date_str(item.get("date")):
                    errors.append(f"{prefix}.date must be a YYYY-MM-DD string")

    return errors


def load_tracker(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Tracker file not found: {path}")
    raw = path.read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    errors = validate_tracker_data(data)
    if errors:
        joined = "\n".join(f"  - {err}" for err in errors)
        raise ValueError(f"Invalid tracker schema in {path}:\n{joined}")
    assert isinstance(data, dict)
    return data


def atomic_write_yaml(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = yaml.safe_dump(
        data,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
    )
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def _parse_today(raw: str | None) -> date:
    if raw is None:
        return date.today()
    if not _is_valid_date_str(raw):
        raise ValueError(f"Invalid --today date (expected YYYY-MM-DD): {raw}")
    return date.fromisoformat(raw)


def _find_queue_item(
    queue: list[dict[str, Any]], problem: str
) -> dict[str, Any] | None:
    for item in queue:
        if item.get("problem") == problem:
            return item
    return None


def cmd_validate(tracker_path: Path) -> int:
    try:
        load_tracker(tracker_path)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"OK: {tracker_path} is valid.")
    return 0


def cmd_enqueue(
    tracker_path: Path,
    problem: str,
    code: str,
    topic: str | None,
    note: str | None,
    today: date,
) -> int:
    data = load_tracker(tracker_path)
    today_str = today.isoformat()
    due_str = (today + timedelta(days=3)).isoformat()

    queue: list[dict[str, Any]] = data["resolve_queue"]
    existing = _find_queue_item(queue, problem)
    if existing is not None:
        existing["stage"] = "d3"
        existing["due_date"] = due_str
        existing["code"] = code
        existing["last_updated"] = today_str
        if topic is not None:
            existing["topic"] = topic
        if note is not None:
            existing["note"] = note
        action = "Refreshed"
    else:
        entry: dict[str, Any] = {
            "problem": problem,
            "stage": "d3",
            "due_date": due_str,
            "code": code,
            "added_date": today_str,
            "last_updated": today_str,
            "attempts": 0,
        }
        if topic is not None:
            entry["topic"] = topic
        if note is not None:
            entry["note"] = note
        queue.append(entry)
        action = "Enqueued"

    mistake: dict[str, Any] = {
        "problem": problem,
        "code": code,
        "date": today_str,
    }
    if topic is not None:
        mistake["topic"] = topic
    if note is not None:
        mistake["note"] = note
    data["mistakes"].append(mistake)

    atomic_write_yaml(tracker_path, data)
    print(f"{action} {problem} -> stage=d3, due_date={due_str}, code={code}")
    return 0


def cmd_pass(tracker_path: Path, problem: str, today: date) -> int:
    data = load_tracker(tracker_path)
    item = _find_queue_item(data["resolve_queue"], problem)
    if item is None:
        print(f"ERROR: problem not found in resolve_queue: {problem}", file=sys.stderr)
        return 1

    today_str = today.isoformat()
    stage = item["stage"]
    if stage == "d3":
        new_due = (today + timedelta(days=14)).isoformat()
        item["stage"] = "d14"
        item["due_date"] = new_due
        item["last_updated"] = today_str
        item["attempts"] = int(item.get("attempts", 0)) + 1
        atomic_write_yaml(tracker_path, data)
        print(f"Passed {problem}: d3 -> d14 (due_date={new_due})")
        return 0
    if stage == "d14":
        item["stage"] = "graduated"
        item["due_date"] = None
        item["last_updated"] = today_str
        item["attempts"] = int(item.get("attempts", 0)) + 1
        atomic_write_yaml(tracker_path, data)
        print(f"Passed {problem}: d14 -> graduated")
        return 0

    print(f"ERROR: problem is already graduated: {problem}", file=sys.stderr)
    return 1


def cmd_fail(
    tracker_path: Path,
    problem: str,
    code: str | None,
    topic: str | None,
    note: str | None,
    today: date,
) -> int:
    data = load_tracker(tracker_path)
    item = _find_queue_item(data["resolve_queue"], problem)
    if item is None:
        print(f"ERROR: problem not found in resolve_queue: {problem}", file=sys.stderr)
        return 1

    today_str = today.isoformat()
    due_str = (today + timedelta(days=3)).isoformat()
    prev_stage = item["stage"]
    item["stage"] = "d3"
    item["due_date"] = due_str
    item["last_updated"] = today_str
    item["attempts"] = int(item.get("attempts", 0)) + 1
    if code is not None:
        item["code"] = code
        mistake: dict[str, Any] = {
            "problem": problem,
            "code": code,
            "date": today_str,
        }
        if topic is not None:
            mistake["topic"] = topic
        if note is not None:
            mistake["note"] = note
        data["mistakes"].append(mistake)
    if topic is not None:
        item["topic"] = topic
    if note is not None:
        item["note"] = note

    atomic_write_yaml(tracker_path, data)
    print(f"Reset {problem}: {prev_stage} -> d3 (due_date={due_str})")
    return 0


def cmd_due(tracker_path: Path, today: date, show_all: bool) -> int:
    data = load_tracker(tracker_path)
    today_str = today.isoformat()
    items = [
        item
        for item in data["resolve_queue"]
        if item["stage"] in ("d3", "d14")
        and (show_all or str(item["due_date"]) <= today_str)
    ]
    items.sort(key=lambda item: (str(item["due_date"]), str(item["problem"])))

    if not items:
        print(f"No due items (as of {today_str}).")
        return 0

    print(f"Due Re-solve items (as of {today_str}):")
    for item in items:
        due_str = str(item["due_date"])
        status = "OVERDUE" if due_str < today_str else ("DUE" if due_str == today_str else "UPCOMING")
        code_str = item.get("code") or "-"
        topic_str = f" [{item['topic']}]" if item.get("topic") else ""
        print(f"  {due_str}  {status:<8}  {item['stage']:<3}  {code_str:<5}  {item['problem']}{topic_str}")
    return 0


def cmd_stats(tracker_path: Path) -> int:
    data = load_tracker(tracker_path)
    mistakes: list[dict[str, Any]] = data["mistakes"]
    counts: dict[str, int] = {code: 0 for code in FAILURE_CODES}
    know_topics: list[str] = []

    for entry in mistakes:
        code = entry["code"]
        counts[code] += 1
        if code == "KNOW" and entry.get("topic"):
            know_topics.append(str(entry["topic"]))

    total = len(mistakes)
    print(f"Failure Code Stats (total={total}):")
    print(f"  {'CODE':<6}  {'COUNT':>5}  {'SHARE':>6}")
    for code in FAILURE_CODES:
        cnt = counts[code]
        pct = (100.0 * cnt / total) if total > 0 else 0.0
        print(f"  {code:<6}  {cnt:>5}  {pct:>5.1f}%")

    if counts["KNOW"] >= 2:
        topics_suffix = f" (topics: {', '.join(know_topics)})" if know_topics else ""
        print(
            f"\nALERT: KNOW >= 2 ({counts['KNOW']}) — trigger focused topic study!{topics_suffix}"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--tracker",
        type=Path,
        default=argparse.SUPPRESS,
        help=f"Path to TRACKER.yaml (default: {DEFAULT_TRACKER_PATH})",
    )

    parser = argparse.ArgumentParser(
        description="Manage TRACKER.yaml Re-solve queue and mistake statistics."
    )
    parser.add_argument(
        "--tracker",
        type=Path,
        default=DEFAULT_TRACKER_PATH,
        help=f"Path to TRACKER.yaml (default: {DEFAULT_TRACKER_PATH})",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser(
        "validate",
        parents=[shared],
        help="Validate TRACKER.yaml schema strictly.",
    )

    p_enqueue = subparsers.add_parser(
        "enqueue",
        parents=[shared],
        help="Add or refresh a problem in resolve_queue (stage=d3, +3d) and log a mistake.",
    )
    p_enqueue.add_argument("problem", help="Problem identifier (e.g. abc350_e, cf1900_c)")
    p_enqueue.add_argument(
        "--code",
        required=True,
        choices=FAILURE_CODES,
        help="Primary failure code (OBS|MOD|KNOW|IMPL|SPEED)",
    )
    p_enqueue.add_argument("--topic", default=None, help="Optional topic tag")
    p_enqueue.add_argument("--note", default=None, help="Optional short postmortem note")
    p_enqueue.add_argument("--today", default=None, help="Override today's date (YYYY-MM-DD)")

    p_pass = subparsers.add_parser(
        "pass",
        parents=[shared],
        help="Advance a problem in resolve_queue (d3->d14 +14d, d14->graduated).",
    )
    p_pass.add_argument("problem", help="Problem identifier")
    p_pass.add_argument("--today", default=None, help="Override today's date (YYYY-MM-DD)")

    p_fail = subparsers.add_parser(
        "fail",
        parents=[shared],
        help="Reset a problem in resolve_queue back to d3 (+3d).",
    )
    p_fail.add_argument("problem", help="Problem identifier")
    p_fail.add_argument(
        "--code",
        default=None,
        choices=FAILURE_CODES,
        help="Optional failure code to update and log",
    )
    p_fail.add_argument("--topic", default=None, help="Optional topic tag")
    p_fail.add_argument("--note", default=None, help="Optional short note")
    p_fail.add_argument("--today", default=None, help="Override today's date (YYYY-MM-DD)")

    p_due = subparsers.add_parser(
        "due",
        parents=[shared],
        help="List due and overdue Re-solve items sorted by date.",
    )
    p_due.add_argument("--today", default=None, help="Override today's date (YYYY-MM-DD)")
    p_due.add_argument(
        "--all",
        action="store_true",
        dest="show_all",
        help="Include upcoming (not yet due) active items",
    )

    subparsers.add_parser(
        "stats",
        parents=[shared],
        help="Show 5-code failure frequency table and highlight KNOW >= 2 trigger.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    tracker_path: Path = args.tracker

    try:
        if args.command == "validate":
            return cmd_validate(tracker_path)
        if args.command == "enqueue":
            return cmd_enqueue(
                tracker_path,
                problem=args.problem,
                code=args.code,
                topic=args.topic,
                note=args.note,
                today=_parse_today(args.today),
            )
        if args.command == "pass":
            return cmd_pass(tracker_path, problem=args.problem, today=_parse_today(args.today))
        if args.command == "fail":
            return cmd_fail(
                tracker_path,
                problem=args.problem,
                code=args.code,
                topic=args.topic,
                note=args.note,
                today=_parse_today(args.today),
            )
        if args.command == "due":
            return cmd_due(
                tracker_path,
                today=_parse_today(args.today),
                show_all=bool(args.show_all),
            )
        if args.command == "stats":
            return cmd_stats(tracker_path)
    except (OSError, yaml.YAMLError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
