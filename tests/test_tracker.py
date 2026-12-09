from __future__ import annotations

import copy
import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from scripts import tracker


REPO_ROOT = Path(__file__).resolve().parent.parent


def make_valid_tracker() -> dict[str, Any]:
    return {
        "handles": {
            "atcoder": "10o0o",
            "codeforces": "10o0o",
            "baekjoon": "10o0o",
            "leetcode": "10o0o",
        },
        "preferences": {
            "primary_lang": "py",
            "optional_langs": ["cpp"],
            "weekly_hours": "10-15",
            "coaching_mode": "balanced_sparring",
        },
        "ratings": {
            "atcoder": {
                "rating": 1090,
                "rank": "Green",
                "contest": "abc482",
                "updated": "2026-10-31",
            },
            "codeforces": {
                "rating": None,
                "rank": "Unrated",
                "contest": None,
                "updated": None,
            },
        },
        "last_synced": None,
        "phase": 1,
        "resolve_queue": [],
        "mistakes": [],
        "contests": [
            {
                "id": "abc482",
                "platform": "atcoder",
                "date": "2026-10-31",
                "performance": 1254,
                "rating_after": 1090,
                "solved": ["A", "B", "C", "D"],
                "total_problems": 7,
                "note": "contests/abc482.md",
            }
        ],
    }


def write_yaml(path: Path, data: dict[str, Any]) -> Path:
    path.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    return path


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = tracker.main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class TrackerValidationTests(unittest.TestCase):
    def test_root_tracker_yaml_validates(self) -> None:
        code, stdout, stderr = run_cli(
            ["validate", "--tracker", str(REPO_ROOT / "TRACKER.yaml")]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("OK", stdout)

    def test_valid_data_has_no_errors(self) -> None:
        errors = tracker.validate_tracker_data(make_valid_tracker())
        self.assertEqual(errors, [])

    def test_invalid_phase_rejected(self) -> None:
        for bad_phase in (0, 5, "1", True, None):
            data = make_valid_tracker()
            data["phase"] = bad_phase
            errors = tracker.validate_tracker_data(data)
            self.assertTrue(
                any("phase" in err for err in errors),
                f"Expected phase error for {bad_phase!r}, got {errors}",
            )

    def test_invalid_handles_rejected(self) -> None:
        data = make_valid_tracker()
        data["handles"]["atcoder"] = ""
        errors = tracker.validate_tracker_data(data)
        self.assertTrue(any("handles.atcoder" in err for err in errors))

        data2 = make_valid_tracker()
        del data2["handles"]["codeforces"]
        errors2 = tracker.validate_tracker_data(data2)
        self.assertTrue(any("codeforces" in err for err in errors2))

    def test_invalid_failure_code_rejected(self) -> None:
        data = make_valid_tracker()
        data["mistakes"] = [
            {"problem": "abc100_d", "code": "GUESS", "date": "2026-12-09"}
        ]
        errors = tracker.validate_tracker_data(data)
        self.assertTrue(any("code" in err for err in errors))

    def test_invalid_dates_rejected(self) -> None:
        for bad_date in ("2026-13-01", "2026/12/09", "2026-1-5", date(2026, 12, 9)):
            data = make_valid_tracker()
            data["mistakes"] = [
                {"problem": "abc100_d", "code": "OBS", "date": bad_date}
            ]
            errors = tracker.validate_tracker_data(data)
            self.assertTrue(
                any("date" in err for err in errors),
                f"Expected date error for {bad_date!r}, got {errors}",
            )

    def test_invalid_stage_and_missing_due_date_rejected(self) -> None:
        data = make_valid_tracker()
        data["resolve_queue"] = [
            {"problem": "abc100_d", "stage": "d7", "due_date": "2026-12-12"}
        ]
        errors = tracker.validate_tracker_data(data)
        self.assertTrue(any("stage" in err for err in errors))

        data2 = make_valid_tracker()
        data2["resolve_queue"] = [
            {"problem": "abc100_d", "stage": "d3", "due_date": None}
        ]
        errors2 = tracker.validate_tracker_data(data2)
        self.assertTrue(any("due_date" in err for err in errors2))

    def test_duplicate_resolve_queue_problem_rejected(self) -> None:
        data = make_valid_tracker()
        data["resolve_queue"] = [
            {"problem": "abc100_d", "stage": "d3", "due_date": "2026-12-12"},
            {"problem": "abc100_d", "stage": "d14", "due_date": "2026-12-23"},
        ]
        errors = tracker.validate_tracker_data(data)
        self.assertTrue(any("duplicate" in err.lower() for err in errors))


class TrackerWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmpdir.name)
        self.tracker_path = write_yaml(self.tmp / "TRACKER.yaml", make_valid_tracker())

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def load(self) -> dict[str, Any]:
        return yaml.safe_load(self.tracker_path.read_text(encoding="utf-8"))

    def test_enqueue_adds_d3_item_and_logs_mistake_and_refreshes(self) -> None:
        code, stdout, stderr = run_cli(
            [
                "--tracker",
                str(self.tracker_path),
                "enqueue",
                "abc350_e",
                "--code",
                "OBS",
                "--topic",
                "expected-value",
                "--note",
                "missed self-loop expectation",
                "--today",
                "2026-12-09",
            ]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("abc350_e", stdout)

        data = self.load()
        self.assertEqual(len(data["resolve_queue"]), 1)
        item = data["resolve_queue"][0]
        self.assertEqual(item["problem"], "abc350_e")
        self.assertEqual(item["stage"], "d3")
        self.assertEqual(item["due_date"], "2026-12-12")
        self.assertEqual(item["code"], "OBS")
        self.assertEqual(len(data["mistakes"]), 1)
        self.assertEqual(data["mistakes"][0]["code"], "OBS")
        self.assertEqual(data["mistakes"][0]["date"], "2026-12-09")

        # Refresh existing item later: no duplicate in resolve_queue, due_date refreshed, second mistake logged
        code2, _, stderr2 = run_cli(
            [
                "enqueue",
                "abc350_e",
                "--code",
                "IMPL",
                "--today",
                "2026-12-15",
                "--tracker",
                str(self.tracker_path),
            ]
        )
        self.assertEqual(code2, 0, stderr2)
        data2 = self.load()
        self.assertEqual(len(data2["resolve_queue"]), 1)
        self.assertEqual(data2["resolve_queue"][0]["stage"], "d3")
        self.assertEqual(data2["resolve_queue"][0]["due_date"], "2026-12-18")
        self.assertEqual(data2["resolve_queue"][0]["code"], "IMPL")
        self.assertEqual(len(data2["mistakes"]), 2)

        # Ensure atomic write left no temp files behind
        leftover = [p for p in self.tmp.iterdir() if p.suffix == ".tmp"]
        self.assertEqual(leftover, [])

    def test_pass_transitions_d3_to_d14_to_graduated(self) -> None:
        run_cli(
            [
                "enqueue",
                "cf1900_c",
                "--code",
                "MOD",
                "--today",
                "2026-12-01",
                "--tracker",
                str(self.tracker_path),
            ]
        )

        # d3 -> d14 (+14d)
        code1, _, stderr1 = run_cli(
            [
                "pass",
                "cf1900_c",
                "--today",
                "2026-12-04",
                "--tracker",
                str(self.tracker_path),
            ]
        )
        self.assertEqual(code1, 0, stderr1)
        item = self.load()["resolve_queue"][0]
        self.assertEqual(item["stage"], "d14")
        self.assertEqual(item["due_date"], "2026-12-18")

        # d14 -> graduated
        code2, _, stderr2 = run_cli(
            [
                "pass",
                "cf1900_c",
                "--today",
                "2026-12-18",
                "--tracker",
                str(self.tracker_path),
            ]
        )
        self.assertEqual(code2, 0, stderr2)
        item2 = self.load()["resolve_queue"][0]
        self.assertEqual(item2["stage"], "graduated")
        self.assertIsNone(item2["due_date"])

        # Passing an already graduated item returns non-zero
        code3, _, stderr3 = run_cli(
            [
                "pass",
                "cf1900_c",
                "--today",
                "2026-12-19",
                "--tracker",
                str(self.tracker_path),
            ]
        )
        self.assertNotEqual(code3, 0)
        self.assertIn("graduated", stderr3.lower())

    def test_fail_resets_d14_to_d3_plus_3d(self) -> None:
        run_cli(
            [
                "enqueue",
                "arc170_b",
                "--code",
                "OBS",
                "--today",
                "2026-12-01",
                "--tracker",
                str(self.tracker_path),
            ]
        )
        run_cli(
            [
                "pass",
                "arc170_b",
                "--today",
                "2026-12-04",
                "--tracker",
                str(self.tracker_path),
            ]
        )
        code, _, stderr = run_cli(
            [
                "fail",
                "arc170_b",
                "--today",
                "2026-12-18",
                "--tracker",
                str(self.tracker_path),
            ]
        )
        self.assertEqual(code, 0, stderr)
        item = self.load()["resolve_queue"][0]
        self.assertEqual(item["stage"], "d3")
        self.assertEqual(item["due_date"], "2026-12-21")

    def test_fail_unknown_problem_returns_error(self) -> None:
        code, _, stderr = run_cli(
            ["fail", "missing_prob", "--tracker", str(self.tracker_path)]
        )
        self.assertNotEqual(code, 0)
        self.assertIn("missing_prob", stderr)

    def test_due_filters_and_sorts_by_date(self) -> None:
        data = make_valid_tracker()
        data["resolve_queue"] = [
            {"problem": "future_p", "stage": "d3", "due_date": "2026-12-15", "code": "OBS"},
            {"problem": "today_p", "stage": "d14", "due_date": "2026-12-09", "code": "MOD"},
            {"problem": "overdue_p", "stage": "d3", "due_date": "2026-12-05", "code": "KNOW"},
            {"problem": "grad_p", "stage": "graduated", "due_date": None, "code": "IMPL"},
        ]
        write_yaml(self.tracker_path, data)

        code, stdout, stderr = run_cli(
            ["due", "--today", "2026-12-09", "--tracker", str(self.tracker_path)]
        )
        self.assertEqual(code, 0, stderr)
        self.assertIn("overdue_p", stdout)
        self.assertIn("today_p", stdout)
        self.assertNotIn("future_p", stdout)
        self.assertNotIn("grad_p", stdout)
        self.assertLess(stdout.index("overdue_p"), stdout.index("today_p"))

    def test_stats_counts_codes_and_highlights_know_trigger(self) -> None:
        data = make_valid_tracker()
        data["mistakes"] = [
            {"problem": "p1", "code": "OBS", "date": "2026-12-01"},
            {"problem": "p2", "code": "KNOW", "date": "2026-12-02", "topic": "scc"},
        ]
        write_yaml(self.tracker_path, data)

        code1, stdout1, stderr1 = run_cli(
            ["stats", "--tracker", str(self.tracker_path)]
        )
        self.assertEqual(code1, 0, stderr1)
        for fc in ("OBS", "MOD", "KNOW", "IMPL", "SPEED"):
            self.assertIn(fc, stdout1)
        self.assertNotIn("KNOW >= 2", stdout1)

        # Add second KNOW mistake -> trigger highlight
        data2 = copy.deepcopy(data)
        data2["mistakes"].append(
            {"problem": "p3", "code": "KNOW", "date": "2026-12-05", "topic": "centroid"}
        )
        write_yaml(self.tracker_path, data2)

        code2, stdout2, stderr2 = run_cli(
            ["stats", "--tracker", str(self.tracker_path)]
        )
        self.assertEqual(code2, 0, stderr2)
        self.assertIn("KNOW >= 2", stdout2)
        self.assertIn("scc", stdout2)
        self.assertIn("centroid", stdout2)


if __name__ == "__main__":
    unittest.main()
