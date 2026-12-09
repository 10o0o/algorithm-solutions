#!/usr/bin/env python3
"""Sync public AtCoder/Codeforces stats and pick tag-hidden +200 problems."""

from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import random
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
if __package__ in (None, "") and str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.tracker import (
    DEFAULT_TRACKER_PATH,
    atomic_write_yaml,
    load_tracker,
    validate_tracker_data,
)

DEFAULT_CACHE_DIR = REPO_ROOT / ".local" / "cache"
DEFAULT_TIMEOUT = 15.0
DEFAULT_UNRATED_BASE = 1200
USER_AGENT = "algorithm-solutions-sync/1.0 (+https://github.com/10o0o/algorithm-solutions)"

ALLOWED_HOSTS = frozenset({"codeforces.com", "atcoder.jp", "kenkoooo.com"})
BLOCKED_DOMAIN_SUFFIXES = ("solved.ac",)

CF_API_BASE = "https://codeforces.com/api"
ATCODER_BASE = "https://atcoder.jp"
KENKOOOO_BASE = "https://kenkoooo.com/atcoder"
KENKOOOO_PAGE_LIMIT = 500
KENKOOOO_MAX_PAGES = 200

SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9_.-]+")


class SyncError(RuntimeError):
    """Raised when syncing public API data or reading cache fails."""


def _is_strict_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _safe_handle_slug(handle: str) -> str:
    slug = SAFE_FILENAME_RE.sub("_", handle.strip())
    if not slug or slug in (".", ".."):
        raise SyncError(f"Invalid handle for cache path: {handle!r}")
    return slug


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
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


def validate_public_url(url: str) -> None:
    """Enforce HTTPS and allowlisted public CP API hosts (never solved.ac)."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise ValueError(f"Only HTTPS public API URLs are allowed: {url}")
    host = (parsed.hostname or "").lower()
    if not host:
        raise ValueError(f"Missing hostname in URL: {url}")
    for blocked in BLOCKED_DOMAIN_SUFFIXES:
        if host == blocked or host.endswith(f".{blocked}"):
            raise ValueError(f"Access to Cloudflare-protected host is forbidden: {host}")
    if host not in ALLOWED_HOSTS:
        raise ValueError(f"Host not in public API allowlist ({sorted(ALLOWED_HOSTS)}): {host}")


def fetch_json(url: str, *, timeout: float = DEFAULT_TIMEOUT) -> Any:
    """Fetch and parse JSON from an allowlisted HTTPS public API endpoint."""
    validate_public_url(url)
    if timeout <= 0:
        raise ValueError("timeout must be positive")

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Accept-Encoding": "gzip",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            headers = getattr(resp, "headers", None)
            content_encoding = ""
            if headers is not None and hasattr(headers, "get"):
                content_encoding = str(headers.get("Content-Encoding", "") or "").lower()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SyncError(f"Network error fetching {url}: {exc}") from exc

    try:
        if "gzip" in content_encoding or raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
        return json.loads(raw.decode("utf-8"))
    except (gzip.BadGzipFile, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SyncError(f"Invalid JSON payload from {url}: {exc}") from exc


def _atcoder_rank_for_rating(rating: int) -> str:
    if rating < 400:
        return "Gray"
    if rating < 800:
        return "Brown"
    if rating < 1200:
        return "Green"
    if rating < 1600:
        return "Cyan"
    if rating < 2000:
        return "Blue"
    if rating < 2400:
        return "Yellow"
    if rating < 2800:
        return "Orange"
    return "Red"


def _cf_rank_for_rating(rating: int) -> str:
    if rating < 1200:
        return "Newbie"
    if rating < 1400:
        return "Pupil"
    if rating < 1600:
        return "Specialist"
    if rating < 1900:
        return "Expert"
    if rating < 2100:
        return "Candidate Master"
    if rating < 2300:
        return "Master"
    if rating < 2400:
        return "International Master"
    if rating < 2600:
        return "Grandmaster"
    if rating < 3000:
        return "International Grandmaster"
    return "Legendary Grandmaster"


def _calibrate_atcoder_difficulty(raw: Any) -> int | None:
    if not isinstance(raw, (int, float)) or isinstance(raw, bool):
        return None
    if math.isnan(raw) or math.isinf(raw):
        return None
    if raw >= 400:
        return round(raw)
    return round(400.0 / math.exp((400.0 - raw) / 400.0))


def _parse_iso_date_prefix(raw: Any) -> str | None:
    if not isinstance(raw, str) or len(raw) < 10:
        return None
    candidate = raw[:10]
    try:
        date.fromisoformat(candidate)
    except ValueError:
        return None
    return candidate


def _check_cf_response(payload: Any, endpoint: str) -> Any:
    if not isinstance(payload, dict) or payload.get("status") != "OK":
        comment = payload.get("comment") if isinstance(payload, dict) else "unexpected response"
        raise SyncError(f"Codeforces API {endpoint} failed: {comment}")
    return payload.get("result")


def fetch_codeforces_snapshot(
    handle: str,
    existing_rating: dict[str, Any] | None,
    *,
    timeout: float,
    now_utc: datetime,
) -> dict[str, Any]:
    """Fetch CF user rating, solved problems, and problemset catalog."""
    quoted = urllib.parse.quote(handle, safe="")

    user_payload = fetch_json(f"{CF_API_BASE}/user.info?handles={quoted}", timeout=timeout)
    users = _check_cf_response(user_payload, "user.info")
    if not isinstance(users, list) or not users or not isinstance(users[0], dict):
        raise SyncError(f"Codeforces user.info returned empty result for {handle}")
    user = users[0]

    raw_rating = user.get("rating")
    if _is_strict_int(raw_rating):
        raw_rank = user.get("rank")
        rank = (
            str(raw_rank).title()
            if isinstance(raw_rank, str) and raw_rank.strip()
            else _cf_rank_for_rating(raw_rating)
        )
        rating_entry: dict[str, Any] = {
            "rating": raw_rating,
            "rank": rank,
            "contest": existing_rating.get("contest") if isinstance(existing_rating, dict) else None,
            "updated": now_utc.strftime("%Y-%m-%d"),
        }
    else:
        rating_entry = {
            "rating": None,
            "rank": "Unrated",
            "contest": None,
            "updated": None,
        }

    status_payload = fetch_json(f"{CF_API_BASE}/user.status?handle={quoted}", timeout=timeout)
    submissions = _check_cf_response(status_payload, "user.status")
    if not isinstance(submissions, list):
        raise SyncError("Codeforces user.status result must be a list")

    solved: set[str] = set()
    for sub in submissions:
        if not isinstance(sub, dict) or sub.get("verdict") != "OK":
            continue
        prob = sub.get("problem")
        if not isinstance(prob, dict):
            continue
        cid = prob.get("contestId")
        idx = prob.get("index")
        if cid is not None and isinstance(idx, str) and idx.strip():
            solved.add(f"{cid}{idx}")

    ps_payload = fetch_json(f"{CF_API_BASE}/problemset.problems", timeout=timeout)
    ps_result = _check_cf_response(ps_payload, "problemset.problems")
    if not isinstance(ps_result, dict) or not isinstance(ps_result.get("problems"), list):
        raise SyncError("Codeforces problemset.problems result must contain problems list")

    problems: list[dict[str, Any]] = []
    for prob in ps_result["problems"]:
        if not isinstance(prob, dict):
            continue
        cid = prob.get("contestId")
        idx = prob.get("index")
        if cid is None or not isinstance(idx, str) or not idx.strip():
            continue
        prob_rating = prob.get("rating")
        tags_raw = prob.get("tags")
        tags = [str(t) for t in tags_raw if isinstance(t, str)] if isinstance(tags_raw, list) else []
        problems.append(
            {
                "id": f"{cid}{idx}",
                "contest_id": cid,
                "index": idx,
                "name": str(prob.get("name", f"{cid}{idx}")),
                "rating": prob_rating if _is_strict_int(prob_rating) else None,
                "tags": tags,
                "url": f"https://codeforces.com/problemset/problem/{cid}/{idx}",
            }
        )

    return {
        "rating_entry": rating_entry,
        "solved": sorted(solved),
        "problems": problems,
    }


def fetch_atcoder_snapshot(
    handle: str,
    *,
    timeout: float,
) -> dict[str, Any]:
    """Fetch AtCoder rating history and Kenkoooo problems/models/submissions."""
    quoted = urllib.parse.quote(handle, safe="")

    history = fetch_json(f"{ATCODER_BASE}/users/{quoted}/history/json", timeout=timeout)
    if not isinstance(history, list):
        raise SyncError("AtCoder history/json response must be a list")

    rated_entries = [
        entry
        for entry in history
        if isinstance(entry, dict)
        and entry.get("IsRated") is True
        and _is_strict_int(entry.get("NewRating"))
    ]
    if rated_entries:
        latest = rated_entries[-1]
        rating_val = int(latest["NewRating"])
        screen_name = latest.get("ContestScreenName")
        contest_id = (
            screen_name.split(".")[0]
            if isinstance(screen_name, str) and screen_name.strip()
            else None
        )
        rating_entry: dict[str, Any] = {
            "rating": rating_val,
            "rank": _atcoder_rank_for_rating(rating_val),
            "contest": contest_id,
            "updated": _parse_iso_date_prefix(latest.get("EndTime")),
        }
    else:
        rating_entry = {
            "rating": None,
            "rank": "Unrated",
            "contest": None,
            "updated": None,
        }

    raw_problems = fetch_json(f"{KENKOOOO_BASE}/resources/problems.json", timeout=timeout)
    if not isinstance(raw_problems, list):
        raise SyncError("Kenkoooo problems.json response must be a list")

    raw_models = fetch_json(f"{KENKOOOO_BASE}/resources/problem-models.json", timeout=timeout)
    if not isinstance(raw_models, dict):
        raise SyncError("Kenkoooo problem-models.json response must be a mapping")

    solved: set[str] = set()
    from_second = 0
    max_epoch = 0
    for _ in range(KENKOOOO_MAX_PAGES):
        url = (
            f"{KENKOOOO_BASE}/atcoder-api/v3/user/submissions"
            f"?user={quoted}&from_second={from_second}"
        )
        batch = fetch_json(url, timeout=timeout)
        if not isinstance(batch, list):
            raise SyncError("Kenkoooo user submissions response must be a list")
        if not batch:
            break
        batch_max = from_second - 1
        for sub in batch:
            if not isinstance(sub, dict):
                continue
            epoch = sub.get("epoch_second")
            if _is_strict_int(epoch) and epoch > batch_max:
                batch_max = epoch
            if sub.get("result") == "AC":
                pid = sub.get("problem_id")
                if isinstance(pid, str) and pid.strip():
                    solved.add(pid)
        max_epoch = max(max_epoch, batch_max)
        if len(batch) < KENKOOOO_PAGE_LIMIT:
            break
        next_second = batch_max + 1
        if next_second <= from_second:
            break
        from_second = next_second

    problems: list[dict[str, Any]] = []
    for prob in raw_problems:
        if not isinstance(prob, dict):
            continue
        pid = prob.get("id")
        cid = prob.get("contest_id")
        if not isinstance(pid, str) or not pid.strip() or not isinstance(cid, str) or not cid.strip():
            continue
        model = raw_models.get(pid)
        raw_diff = model.get("difficulty") if isinstance(model, dict) else None
        difficulty = _calibrate_atcoder_difficulty(raw_diff)
        name = prob.get("name") or prob.get("title") or pid
        problems.append(
            {
                "id": pid,
                "contest_id": cid,
                "name": str(name),
                "rating": difficulty,
                "tags": [],
                "url": f"https://atcoder.jp/contests/{cid}/tasks/{pid}",
            }
        )

    return {
        "rating_entry": rating_entry,
        "solved": sorted(solved),
        "last_epoch_second": max_epoch,
        "problems": problems,
        "models": raw_models,
    }


def cmd_sync(
    tracker_path: Path,
    cache_dir: Path,
    platform: str,
    timeout: float,
) -> int:
    data = load_tracker(tracker_path)
    handles: dict[str, str] = data["handles"]
    existing_ratings: dict[str, Any] = data.get("ratings") if isinstance(data.get("ratings"), dict) else {}

    targets = ["atcoder", "codeforces"] if platform == "all" else [platform]
    now_utc = datetime.now(UTC)
    fetched_at = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Fetch everything BEFORE mutating TRACKER.yaml or writing cache
    results: dict[str, dict[str, Any]] = {}
    for plat in targets:
        handle = handles.get(plat)
        if not isinstance(handle, str) or not handle.strip():
            raise SyncError(f"Missing handle for platform '{plat}' in {tracker_path}")
        if plat == "atcoder":
            results["atcoder"] = fetch_atcoder_snapshot(handle, timeout=timeout)
        elif plat == "codeforces":
            results["codeforces"] = fetch_codeforces_snapshot(
                handle,
                existing_ratings.get("codeforces"),
                timeout=timeout,
                now_utc=now_utc,
            )

    # Persist cache files atomically
    cache_dir.mkdir(parents=True, exist_ok=True)
    if "atcoder" in results:
        ac = results["atcoder"]
        slug = _safe_handle_slug(handles["atcoder"])
        _atomic_write_json(
            cache_dir / "ac_problems.json",
            {"fetched_at": fetched_at, "problems": ac["problems"]},
        )
        _atomic_write_json(cache_dir / "ac_problem_models.json", ac["models"])
        _atomic_write_json(
            cache_dir / f"ac_solved_{slug}.json",
            {
                "handle": handles["atcoder"],
                "fetched_at": fetched_at,
                "last_epoch_second": ac["last_epoch_second"],
                "solved": ac["solved"],
            },
        )
    if "codeforces" in results:
        cf = results["codeforces"]
        slug = _safe_handle_slug(handles["codeforces"])
        _atomic_write_json(
            cache_dir / "cf_problemset.json",
            {"fetched_at": fetched_at, "problems": cf["problems"]},
        )
        _atomic_write_json(
            cache_dir / f"cf_solved_{slug}.json",
            {
                "handle": handles["codeforces"],
                "fetched_at": fetched_at,
                "solved": cf["solved"],
            },
        )

    # Atomically update ONLY ratings and last_synced in TRACKER.yaml
    updated_ratings = dict(existing_ratings)
    for plat, snapshot in results.items():
        updated_ratings[plat] = snapshot["rating_entry"]
    data["ratings"] = updated_ratings
    data["last_synced"] = fetched_at

    errors = validate_tracker_data(data)
    if errors:
        joined = "\n".join(f"  - {e}" for e in errors)
        raise SyncError(f"Updated tracker failed schema validation:\n{joined}")

    atomic_write_yaml(tracker_path, data)

    summary_parts: list[str] = []
    for plat in targets:
        snap = results[plat]
        entry = snap["rating_entry"]
        rating_str = str(entry["rating"]) if entry["rating"] is not None else "Unrated"
        summary_parts.append(
            f"{plat}={rating_str} ({entry['rank']}, solved={len(snap['solved'])}, catalog={len(snap['problems'])})"
        )
    print(f"Synced {', '.join(summary_parts)} at {fetched_at}")
    return 0


def _load_platform_cache(
    cache_dir: Path,
    platform: str,
    handle: str,
) -> tuple[list[dict[str, Any]], set[str]]:
    slug = _safe_handle_slug(handle)
    if platform == "atcoder":
        catalog_path = cache_dir / "ac_problems.json"
        solved_path = cache_dir / f"ac_solved_{slug}.json"
    elif platform == "codeforces":
        catalog_path = cache_dir / "cf_problemset.json"
        solved_path = cache_dir / f"cf_solved_{slug}.json"
    else:
        raise SyncError(f"Unsupported platform: {platform}")

    if not catalog_path.exists() or not solved_path.exists():
        raise SyncError(
            f"Cache not found for {platform} in {cache_dir}. "
            f"Run 'scripts/sync_stats.py sync --platform {platform}' first."
        )

    try:
        catalog_payload = json.loads(catalog_path.read_text(encoding="utf-8"))
        solved_payload = json.loads(solved_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SyncError(f"Failed reading cache for {platform}: {exc}") from exc

    problems = catalog_payload.get("problems")
    solved_list = solved_payload.get("solved")
    if not isinstance(problems, list) or not isinstance(solved_list, list):
        raise SyncError(f"Corrupted cache format for {platform} in {cache_dir}")

    solved_set = {str(pid) for pid in solved_list if isinstance(pid, str)}
    return problems, solved_set


def cmd_pick(
    tracker_path: Path,
    cache_dir: Path,
    platform: str,
    offset: int,
    band: int,
    count: int,
    seed: int | None,
    base: int | None,
    show_tags: bool,
) -> int:
    if band < 0:
        raise ValueError("--band must be non-negative")
    if count < 1:
        raise ValueError("--count must be at least 1")

    data = load_tracker(tracker_path)
    handle = data["handles"].get(platform)
    if not isinstance(handle, str) or not handle.strip():
        raise SyncError(f"Missing handle for platform '{platform}' in {tracker_path}")

    if base is not None:
        base_rating = base
    else:
        plat_rating = (data.get("ratings") or {}).get(platform, {}).get("rating")
        base_rating = plat_rating if _is_strict_int(plat_rating) else DEFAULT_UNRATED_BASE

    target = base_rating + offset
    low = target - band / 2.0
    high = target + band / 2.0

    problems, solved_set = _load_platform_cache(cache_dir, platform, handle)

    candidates: list[dict[str, Any]] = []
    for prob in problems:
        if not isinstance(prob, dict):
            continue
        pid = prob.get("id")
        rating = prob.get("rating")
        if not isinstance(pid, str) or pid in solved_set:
            continue
        if not _is_strict_int(rating):
            continue
        if low <= rating <= high:
            candidates.append(prob)

    candidates.sort(key=lambda item: (int(item["rating"]), str(item["id"])))

    low_disp = int(low) if low.is_integer() else low
    high_disp = int(high) if high.is_integer() else high

    if not candidates:
        print(
            f"ERROR: No unsolved {platform} problems found in range [{low_disp}, {high_disp}] "
            f"(base={base_rating}, offset={offset}, band={band}).",
            file=sys.stderr,
        )
        return 1

    rng = random.Random(seed)
    k = min(count, len(candidates))
    chosen = rng.sample(candidates, k)

    print(
        f"Picked {len(chosen)} unsolved {platform} problem(s) "
        f"(base={base_rating}, target={target}, range=[{low_disp}, {high_disp}]):"
    )
    for prob in chosen:
        line = (
            f"  - {prob['id']} | {prob.get('name', '')} | "
            f"rating={prob['rating']} | {prob.get('url', '')}"
        )
        if show_tags:
            raw_tags = prob.get("tags")
            tag_list = [str(t) for t in raw_tags] if isinstance(raw_tags, list) else []
            tag_str = ", ".join(tag_list) if tag_list else "none"
            line = f"{line} | tags={tag_str}"
        print(line)

    return 0


def build_parser() -> argparse.ArgumentParser:
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--tracker",
        type=Path,
        default=argparse.SUPPRESS,
        help=f"Path to TRACKER.yaml (default: {DEFAULT_TRACKER_PATH})",
    )
    shared.add_argument(
        "--cache-dir",
        type=Path,
        default=argparse.SUPPRESS,
        help=f"Cache directory (default: {DEFAULT_CACHE_DIR})",
    )

    parser = argparse.ArgumentParser(
        description="Sync public AtCoder/Codeforces stats and pick blind +200 problems."
    )
    parser.add_argument(
        "--tracker",
        type=Path,
        default=DEFAULT_TRACKER_PATH,
        help=f"Path to TRACKER.yaml (default: {DEFAULT_TRACKER_PATH})",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=DEFAULT_CACHE_DIR,
        help=f"Cache directory (default: {DEFAULT_CACHE_DIR})",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    p_sync = subparsers.add_parser(
        "sync",
        parents=[shared],
        help="Fetch public AtCoder/Codeforces APIs and update ratings + cache.",
    )
    p_sync.add_argument(
        "--platform",
        choices=("all", "atcoder", "codeforces"),
        default="all",
        help="Platform to sync (default: all)",
    )
    p_sync.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"HTTP request timeout in seconds (default: {DEFAULT_TIMEOUT})",
    )

    p_pick = subparsers.add_parser(
        "pick",
        parents=[shared],
        help="Pick unsolved +200 problems from cache with tags hidden by default.",
    )
    p_pick.add_argument(
        "--platform",
        choices=("atcoder", "codeforces"),
        default="atcoder",
        help="Platform to pick from (default: atcoder)",
    )
    p_pick.add_argument("--offset", type=int, default=200, help="Rating offset above base (default: 200)")
    p_pick.add_argument("--band", type=int, default=150, help="Total rating window width (default: 150)")
    p_pick.add_argument("--count", type=int, default=1, help="Number of problems to pick (default: 1)")
    p_pick.add_argument("--seed", type=int, default=None, help="Optional RNG seed for deterministic picks")
    p_pick.add_argument("--base", type=int, default=None, help="Manual base rating override")
    p_pick.add_argument(
        "--show-tags",
        action="store_true",
        default=False,
        help="Explicitly reveal algorithm tags (hidden by default)",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "sync":
            return cmd_sync(
                tracker_path=args.tracker,
                cache_dir=args.cache_dir,
                platform=args.platform,
                timeout=args.timeout,
            )
        if args.command == "pick":
            return cmd_pick(
                tracker_path=args.tracker,
                cache_dir=args.cache_dir,
                platform=args.platform,
                offset=args.offset,
                band=args.band,
                count=args.count,
                seed=args.seed,
                base=args.base,
                show_tags=bool(args.show_tags),
            )
    except (SyncError, OSError, yaml.YAMLError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
