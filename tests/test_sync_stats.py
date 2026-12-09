from __future__ import annotations

import gzip
import io
import json
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any, Self
from unittest.mock import patch

from scripts import sync_stats, tracker


def make_tracker_data() -> dict[str, Any]:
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
        "resolve_queue": [
            {
                "problem": "abc350_e",
                "stage": "d3",
                "due_date": "2026-12-12",
                "code": "MOD",
                "added_date": "2026-12-09",
                "last_updated": "2026-12-09",
                "attempts": 0,
            }
        ],
        "mistakes": [
            {
                "problem": "abc350_e",
                "code": "MOD",
                "date": "2026-12-09",
                "topic": "expected-value-dp",
            }
        ],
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


class FakeHTTPResponse:
    def __init__(self, payload: Any, *, compress_gzip: bool = False) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self._body = gzip.compress(raw) if compress_gzip else raw
        self.headers = {"Content-Encoding": "gzip"} if compress_gzip else {}

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        return None


def make_urlopen_router(routes: dict[str, FakeHTTPResponse | Exception]):
    def fake_urlopen(req: Any, timeout: float | None = None) -> FakeHTTPResponse:
        assert timeout is not None and timeout > 0, "HTTP requests must specify a positive timeout"
        url = req.full_url if hasattr(req, "full_url") else str(req)
        if url not in routes:
            raise AssertionError(f"Unexpected URL requested: {url}")
        target = routes[url]
        if isinstance(target, Exception):
            raise target
        return target

    return fake_urlopen


class SyncStatsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_dir = Path(self._tmp.name)
        self.tracker_path = self.tmp_dir / "TRACKER.yaml"
        self.cache_dir = self.tmp_dir / "cache"
        self.base_tracker = make_tracker_data()
        tracker.atomic_write_yaml(self.tracker_path, self.base_tracker)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = sync_stats.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_sync_all_updates_ratings_and_preserves_queue_and_mistakes(self) -> None:
        routes = {
            "https://codeforces.com/api/user.info?handles=10o0o": FakeHTTPResponse(
                {
                    "status": "OK",
                    "result": [
                        {"handle": "10o0o", "rating": 1450, "rank": "specialist"}
                    ],
                }
            ),
            "https://codeforces.com/api/user.status?handle=10o0o": FakeHTTPResponse(
                {
                    "status": "OK",
                    "result": [
                        {
                            "verdict": "OK",
                            "problem": {"contestId": 1900, "index": "C"},
                        },
                        {
                            "verdict": "WRONG_ANSWER",
                            "problem": {"contestId": 1900, "index": "D"},
                        },
                    ],
                }
            ),
            "https://codeforces.com/api/problemset.problems": FakeHTTPResponse(
                {
                    "status": "OK",
                    "result": {
                        "problems": [
                            {
                                "contestId": 1900,
                                "index": "C",
                                "name": "Anji's Binary Tree",
                                "rating": 1300,
                                "tags": ["dfs and similar", "dp", "trees"],
                            },
                            {
                                "contestId": 1900,
                                "index": "D",
                                "name": "Small GCD",
                                "rating": 1650,
                                "tags": ["math", "number theory"],
                            },
                        ]
                    },
                }
            ),
            "https://atcoder.jp/users/10o0o/history/json": FakeHTTPResponse(
                [
                    {
                        "IsRated": True,
                        "NewRating": 1090,
                        "ContestScreenName": "abc482.contest.atcoder.jp",
                        "EndTime": "2026-10-31T22:40:00+09:00",
                    },
                    {
                        "IsRated": False,
                        "NewRating": 1090,
                        "ContestScreenName": "ahc099.contest.atcoder.jp",
                        "EndTime": "2026-11-05T23:00:00+09:00",
                    },
                    {
                        "IsRated": True,
                        "NewRating": 1245,
                        "ContestScreenName": "abc483.contest.atcoder.jp",
                        "EndTime": "2026-11-07T22:40:00+09:00",
                    },
                ]
            ),
            "https://kenkoooo.com/atcoder/resources/problems.json": FakeHTTPResponse(
                [
                    {
                        "id": "abc350_d",
                        "contest_id": "abc350",
                        "problem_index": "D",
                        "name": "New Friends",
                    },
                    {
                        "id": "abc350_e",
                        "contest_id": "abc350",
                        "problem_index": "E",
                        "name": "Toward 0",
                    },
                ]
            ),
            "https://kenkoooo.com/atcoder/resources/problem-models.json": FakeHTTPResponse(
                {
                    "abc350_d": {"difficulty": 900},
                    "abc350_e": {"difficulty": 1440},
                }
            ),
            "https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions?user=10o0o&from_second=0": FakeHTTPResponse(
                [
                    {"problem_id": "abc350_d", "result": "AC", "epoch_second": 1700000100},
                    {"problem_id": "abc350_e", "result": "WA", "epoch_second": 1700000200},
                ]
            ),
        }

        with patch("urllib.request.urlopen", side_effect=make_urlopen_router(routes)):
            rc, out, err = self._run_cli(
                [
                    "sync",
                    "--tracker",
                    str(self.tracker_path),
                    "--cache-dir",
                    str(self.cache_dir),
                ]
            )

        self.assertEqual(rc, 0, msg=err)
        self.assertIn("Synced", out)

        updated = tracker.load_tracker(self.tracker_path)
        self.assertEqual(updated["ratings"]["atcoder"]["rating"], 1245)
        self.assertEqual(updated["ratings"]["atcoder"]["rank"], "Cyan")
        self.assertEqual(updated["ratings"]["atcoder"]["contest"], "abc483")
        self.assertEqual(updated["ratings"]["atcoder"]["updated"], "2026-11-07")

        self.assertEqual(updated["ratings"]["codeforces"]["rating"], 1450)
        self.assertEqual(updated["ratings"]["codeforces"]["rank"], "Specialist")
        self.assertIsNotNone(updated["last_synced"])

        # resolve_queue, mistakes, contests must be untouched
        self.assertEqual(updated["resolve_queue"], self.base_tracker["resolve_queue"])
        self.assertEqual(updated["mistakes"], self.base_tracker["mistakes"])
        self.assertEqual(updated["contests"], self.base_tracker["contests"])

        # Cache files must exist and reflect AC-only solved sets
        cf_solved = json.loads((self.cache_dir / "cf_solved_10o0o.json").read_text(encoding="utf-8"))
        self.assertEqual(cf_solved["solved"], ["1900C"])
        ac_solved = json.loads((self.cache_dir / "ac_solved_10o0o.json").read_text(encoding="utf-8"))
        self.assertEqual(ac_solved["solved"], ["abc350_d"])

    def test_sync_codeforces_unrated_user(self) -> None:
        routes = {
            "https://codeforces.com/api/user.info?handles=10o0o": FakeHTTPResponse(
                {"status": "OK", "result": [{"handle": "10o0o"}]}
            ),
            "https://codeforces.com/api/user.status?handle=10o0o": FakeHTTPResponse(
                {"status": "OK", "result": []}
            ),
            "https://codeforces.com/api/problemset.problems": FakeHTTPResponse(
                {"status": "OK", "result": {"problems": []}}
            ),
        }

        with patch("urllib.request.urlopen", side_effect=make_urlopen_router(routes)):
            rc, _out, err = self._run_cli(
                [
                    "sync",
                    "--platform",
                    "codeforces",
                    "--tracker",
                    str(self.tracker_path),
                    "--cache-dir",
                    str(self.cache_dir),
                ]
            )

        self.assertEqual(rc, 0, msg=err)
        updated = tracker.load_tracker(self.tracker_path)
        self.assertIsNone(updated["ratings"]["codeforces"]["rating"])
        self.assertEqual(updated["ratings"]["codeforces"]["rank"], "Unrated")
        self.assertIsNone(updated["ratings"]["codeforces"]["updated"])
        # AtCoder rating untouched when syncing only codeforces
        self.assertEqual(updated["ratings"]["atcoder"], self.base_tracker["ratings"]["atcoder"])

    def test_sync_atcoder_handles_gzip_and_submission_pagination(self) -> None:
        page1 = [
            {
                "problem_id": f"abc100_{i}",
                "result": "AC" if i == 0 else "WA",
                "epoch_second": 1000 + i,
            }
            for i in range(500)
        ]
        page2 = [
            {"problem_id": "abc200_c", "result": "AC", "epoch_second": 2000},
        ]
        routes = {
            "https://atcoder.jp/users/10o0o/history/json": FakeHTTPResponse([]),
            "https://kenkoooo.com/atcoder/resources/problems.json": FakeHTTPResponse(
                [
                    {
                        "id": "abc100_0",
                        "contest_id": "abc100",
                        "problem_index": "A",
                        "name": "Easy",
                    },
                    {
                        "id": "abc200_c",
                        "contest_id": "abc200",
                        "problem_index": "C",
                        "name": "Ringo's Favorite Numbers 2",
                    },
                ],
                compress_gzip=True,
            ),
            "https://kenkoooo.com/atcoder/resources/problem-models.json": FakeHTTPResponse(
                {
                    "abc100_0": {"difficulty": -200},
                    "abc200_c": {"difficulty": 450},
                },
                compress_gzip=True,
            ),
            "https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions?user=10o0o&from_second=0": FakeHTTPResponse(
                page1, compress_gzip=True
            ),
            "https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions?user=10o0o&from_second=1500": FakeHTTPResponse(
                page2, compress_gzip=True
            ),
        }

        with patch("urllib.request.urlopen", side_effect=make_urlopen_router(routes)):
            rc, _out, err = self._run_cli(
                [
                    "sync",
                    "--platform",
                    "atcoder",
                    "--tracker",
                    str(self.tracker_path),
                    "--cache-dir",
                    str(self.cache_dir),
                ]
            )

        self.assertEqual(rc, 0, msg=err)
        ac_solved = json.loads((self.cache_dir / "ac_solved_10o0o.json").read_text(encoding="utf-8"))
        self.assertEqual(ac_solved["solved"], ["abc100_0", "abc200_c"])

        ac_problems = json.loads((self.cache_dir / "ac_problems.json").read_text(encoding="utf-8"))
        by_id = {p["id"]: p for p in ac_problems["problems"]}
        self.assertGreater(by_id["abc100_0"]["rating"], 0)
        self.assertEqual(by_id["abc200_c"]["rating"], 450)

    def test_sync_network_error_does_not_corrupt_tracker(self) -> None:
        original_bytes = self.tracker_path.read_bytes()
        routes = {
            "https://codeforces.com/api/user.info?handles=10o0o": urllib.error.URLError(
                "Name or service not known"
            ),
        }

        with patch("urllib.request.urlopen", side_effect=make_urlopen_router(routes)):
            rc, _out, err = self._run_cli(
                [
                    "sync",
                    "--platform",
                    "codeforces",
                    "--tracker",
                    str(self.tracker_path),
                    "--cache-dir",
                    str(self.cache_dir),
                ]
            )

        self.assertNotEqual(rc, 0)
        self.assertIn("ERROR", err)
        self.assertEqual(self.tracker_path.read_bytes(), original_bytes)

    def test_sync_partial_failure_does_not_write_tracker(self) -> None:
        original_bytes = self.tracker_path.read_bytes()
        routes = {
            "https://atcoder.jp/users/10o0o/history/json": FakeHTTPResponse(
                [
                    {
                        "IsRated": True,
                        "NewRating": 1300,
                        "ContestScreenName": "abc484.contest.atcoder.jp",
                        "EndTime": "2026-11-14T22:40:00+09:00",
                    }
                ]
            ),
            "https://kenkoooo.com/atcoder/resources/problems.json": FakeHTTPResponse([]),
            "https://kenkoooo.com/atcoder/resources/problem-models.json": FakeHTTPResponse({}),
            "https://kenkoooo.com/atcoder/atcoder-api/v3/user/submissions?user=10o0o&from_second=0": FakeHTTPResponse(
                []
            ),
            "https://codeforces.com/api/user.info?handles=10o0o": TimeoutError("timed out"),
        }

        with patch("urllib.request.urlopen", side_effect=make_urlopen_router(routes)):
            rc, _out, err = self._run_cli(
                [
                    "sync",
                    "--platform",
                    "all",
                    "--tracker",
                    str(self.tracker_path),
                    "--cache-dir",
                    str(self.cache_dir),
                ]
            )

        self.assertNotEqual(rc, 0)
        self.assertIn("ERROR", err)
        self.assertEqual(self.tracker_path.read_bytes(), original_bytes)

    def test_blocks_cloudflare_solved_ac_and_non_https_urls(self) -> None:
        with patch("urllib.request.urlopen") as mock_open:
            with self.assertRaises(ValueError):
                sync_stats.fetch_json("https://solved.ac/api/v3/user/show?handle=10o0o")
            with self.assertRaises(ValueError):
                sync_stats.fetch_json("https://api.solved.ac/v3/problem/show?problemId=1000")
            with self.assertRaises(ValueError):
                sync_stats.fetch_json("http://codeforces.com/api/problemset.problems")
            mock_open.assert_not_called()

    def _seed_cf_cache(self) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        problems = [
            {
                "id": "1901A",
                "contest_id": 1901,
                "index": "A",
                "name": "Too Easy",
                "rating": 1200,
                "tags": ["implementation"],
                "url": "https://codeforces.com/problemset/problem/1901/A",
            },
            {
                "id": "1901B",
                "contest_id": 1901,
                "index": "B",
                "name": "Already Solved Target",
                "rating": 1400,
                "tags": ["greedy"],
                "url": "https://codeforces.com/problemset/problem/1901/B",
            },
            {
                "id": "1901C",
                "contest_id": 1901,
                "index": "C",
                "name": "Blind Target Problem",
                "rating": 1400,
                "tags": ["dp", "bitmasks", "spoiler-unique-tag"],
                "url": "https://codeforces.com/problemset/problem/1901/C",
            },
            {
                "id": "1901D",
                "contest_id": 1901,
                "index": "D",
                "name": "Too Hard",
                "rating": 1600,
                "tags": ["graphs"],
                "url": "https://codeforces.com/problemset/problem/1901/D",
            },
        ]
        (self.cache_dir / "cf_problemset.json").write_text(
            json.dumps({"fetched_at": "2026-12-09T00:00:00Z", "problems": problems}),
            encoding="utf-8",
        )
        (self.cache_dir / "cf_solved_10o0o.json").write_text(
            json.dumps({"handle": "10o0o", "solved": ["1901B"]}),
            encoding="utf-8",
        )

    def test_pick_cf_unrated_fallback_1200_hides_tags_by_default(self) -> None:
        self._seed_cf_cache()
        rc, out, err = self._run_cli(
            [
                "pick",
                "--platform",
                "codeforces",
                "--offset",
                "200",
                "--band",
                "150",
                "--count",
                "1",
                "--seed",
                "7",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )

        self.assertEqual(rc, 0, msg=err)
        # Unrated CF defaults to base=1200 -> target=1400 -> [1325, 1475]
        # 1901B is AC so only 1901C is eligible
        self.assertIn("1901C", out)
        self.assertIn("Blind Target Problem", out)
        self.assertIn("1400", out)
        self.assertIn("https://codeforces.com/problemset/problem/1901/C", out)
        self.assertNotIn("1901B", out)
        # Tags MUST NOT leak by default
        self.assertNotIn("dp", out.lower())
        self.assertNotIn("bitmasks", out.lower())
        self.assertNotIn("spoiler-unique-tag", out.lower())
        self.assertNotIn("tags", out.lower())

    def test_pick_cf_show_tags_opt_in_reveals_tags(self) -> None:
        self._seed_cf_cache()
        rc, out, err = self._run_cli(
            [
                "pick",
                "--platform",
                "codeforces",
                "--offset",
                "200",
                "--band",
                "150",
                "--count",
                "1",
                "--seed",
                "7",
                "--show-tags",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )

        self.assertEqual(rc, 0, msg=err)
        self.assertIn("1901C", out)
        self.assertIn("dp", out)
        self.assertIn("bitmasks", out)
        self.assertIn("spoiler-unique-tag", out)

    def test_pick_atcoder_band_ac_exclusion_seed_and_base_override(self) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        problems = [
            {
                "id": "abc300_c",
                "contest_id": "abc300",
                "name": "Below Band",
                "rating": 1100,
                "tags": [],
                "url": "https://atcoder.jp/contests/abc300/tasks/abc300_c",
            },
            {
                "id": "abc301_d",
                "contest_id": "abc301",
                "name": "Solved In Band",
                "rating": 1250,
                "tags": [],
                "url": "https://atcoder.jp/contests/abc301/tasks/abc301_d",
            },
            {
                "id": "abc302_d",
                "contest_id": "abc302",
                "name": "Eligible One",
                "rating": 1260,
                "tags": [],
                "url": "https://atcoder.jp/contests/abc302/tasks/abc302_d",
            },
            {
                "id": "abc303_e",
                "contest_id": "abc303",
                "name": "Eligible Two",
                "rating": 1350,
                "tags": [],
                "url": "https://atcoder.jp/contests/abc303/tasks/abc303_e",
            },
            {
                "id": "abc304_f",
                "contest_id": "abc304",
                "name": "Higher Band",
                "rating": 1500,
                "tags": [],
                "url": "https://atcoder.jp/contests/abc304/tasks/abc304_f",
            },
        ]
        (self.cache_dir / "ac_problems.json").write_text(
            json.dumps({"fetched_at": "2026-12-09T00:00:00Z", "problems": problems}),
            encoding="utf-8",
        )
        (self.cache_dir / "ac_solved_10o0o.json").write_text(
            json.dumps({"handle": "10o0o", "solved": ["abc301_d"]}),
            encoding="utf-8",
        )

        # Base=1090 (from TRACKER.yaml), offset=200, band=150 -> [1215, 1365]
        rc1, out1, err1 = self._run_cli(
            [
                "pick",
                "--platform",
                "atcoder",
                "--offset",
                "200",
                "--band",
                "150",
                "--count",
                "1",
                "--seed",
                "42",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )
        rc2, out2, err2 = self._run_cli(
            [
                "pick",
                "--platform",
                "atcoder",
                "--offset",
                "200",
                "--band",
                "150",
                "--count",
                "1",
                "--seed",
                "42",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )
        self.assertEqual(rc1, 0, msg=err1)
        self.assertEqual(rc2, 0, msg=err2)
        self.assertEqual(out1, out2)
        self.assertTrue("abc302_d" in out1 or "abc303_e" in out1)
        self.assertNotIn("abc301_d", out1)
        self.assertNotIn("abc300_c", out1)
        self.assertNotIn("abc304_f", out1)

        # --count 2 picks both eligible problems
        rc3, out3, err3 = self._run_cli(
            [
                "pick",
                "--platform",
                "atcoder",
                "--count",
                "2",
                "--seed",
                "1",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )
        self.assertEqual(rc3, 0, msg=err3)
        self.assertIn("abc302_d", out3)
        self.assertIn("abc303_e", out3)

        # --base override shifts target window to 1500
        rc4, out4, err4 = self._run_cli(
            [
                "pick",
                "--platform",
                "atcoder",
                "--base",
                "1300",
                "--offset",
                "200",
                "--band",
                "100",
                "--seed",
                "1",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )
        self.assertEqual(rc4, 0, msg=err4)
        self.assertIn("abc304_f", out4)

    def test_pick_missing_cache_fails_cleanly(self) -> None:
        rc, _out, err = self._run_cli(
            [
                "pick",
                "--platform",
                "codeforces",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )
        self.assertNotEqual(rc, 0)
        self.assertIn("sync", err.lower())

    def test_pick_empty_candidates_fails_cleanly(self) -> None:
        self._seed_cf_cache()
        rc, _out, err = self._run_cli(
            [
                "pick",
                "--platform",
                "codeforces",
                "--base",
                "3000",
                "--offset",
                "200",
                "--band",
                "100",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )
        self.assertNotEqual(rc, 0)
        self.assertIn("No unsolved", err)

    def test_sync_then_pick_end_to_end_and_cf_api_error_safety(self) -> None:
        routes = {
            "https://codeforces.com/api/user.info?handles=10o0o": FakeHTTPResponse(
                {"status": "OK", "result": [{"handle": "10o0o"}]}
            ),
            "https://codeforces.com/api/user.status?handle=10o0o": FakeHTTPResponse(
                {
                    "status": "OK",
                    "result": [
                        {
                            "verdict": "OK",
                            "problem": {"contestId": 1950, "index": "E"},
                        }
                    ],
                }
            ),
            "https://codeforces.com/api/problemset.problems": FakeHTTPResponse(
                {
                    "status": "OK",
                    "result": {
                        "problems": [
                            {
                                "contestId": 1950,
                                "index": "E",
                                "name": "Solved One",
                                "rating": 1400,
                                "tags": ["strings"],
                            },
                            {
                                "contestId": 1950,
                                "index": "F",
                                "name": "Unsolved Tree",
                                "rating": 1400,
                                "tags": ["trees", "hidden-algo-tag"],
                            },
                        ]
                    },
                }
            ),
        }

        with patch("urllib.request.urlopen", side_effect=make_urlopen_router(routes)):
            rc_sync, _out_sync, err_sync = self._run_cli(
                [
                    "sync",
                    "--platform",
                    "codeforces",
                    "--tracker",
                    str(self.tracker_path),
                    "--cache-dir",
                    str(self.cache_dir),
                ]
            )
        self.assertEqual(rc_sync, 0, msg=err_sync)

        rc_pick, out_pick, err_pick = self._run_cli(
            [
                "pick",
                "--platform",
                "codeforces",
                "--seed",
                "123",
                "--tracker",
                str(self.tracker_path),
                "--cache-dir",
                str(self.cache_dir),
            ]
        )
        self.assertEqual(rc_pick, 0, msg=err_pick)
        self.assertIn("1950F", out_pick)
        self.assertNotIn("1950E", out_pick)
        self.assertNotIn("hidden-algo-tag", out_pick)

        # Now verify CF status=FAILED leaves TRACKER.yaml completely intact
        before_bytes = self.tracker_path.read_bytes()
        fail_routes = {
            "https://codeforces.com/api/user.info?handles=10o0o": FakeHTTPResponse(
                {"status": "FAILED", "comment": "handles: User not found"}
            ),
        }
        with patch("urllib.request.urlopen", side_effect=make_urlopen_router(fail_routes)):
            rc_fail, _out_fail, err_fail = self._run_cli(
                [
                    "sync",
                    "--platform",
                    "codeforces",
                    "--tracker",
                    str(self.tracker_path),
                    "--cache-dir",
                    str(self.cache_dir),
                ]
            )
        self.assertNotEqual(rc_fail, 0)
        self.assertIn("User not found", err_fail)
        self.assertEqual(self.tracker_path.read_bytes(), before_bytes)


if __name__ == "__main__":
    unittest.main()
