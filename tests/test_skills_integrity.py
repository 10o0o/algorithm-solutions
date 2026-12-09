from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = REPO_ROOT / ".agents" / "skills"

LEGACY_SKILLS = (
    "study-algorithms",
    "review-algorithm-problem",
    "record-algorithm-knowledge",
    "review-algorithm-contest",
)
EXPECTED_SKILLS = (
    "cp-coach",
    "cp-stress",
    "cp-postmortem",
    "cp-library",
)

MAX_SKILL_LINES = 80
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
REPO_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])"
    r"((?:scripts|templates|lib|tests)/[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*)"
)
ROOT_FILE_RE = re.compile(
    r"(?<![A-Za-z0-9_./-])(AGENTS\.md|CURRICULUM\.md|TRACKER\.yaml|README\.md)(?![A-Za-z0-9_.-])"
)


def parse_frontmatter(text: str) -> tuple[dict[str, object], str]:
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        raise AssertionError("Missing opening YAML frontmatter delimiter '---'")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise AssertionError("Missing closing YAML frontmatter delimiter '---'")
    raw = "\n".join(lines[1:end_idx])
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        raise TypeError("YAML frontmatter must parse to a mapping")
    body = "\n".join(lines[end_idx + 1 :])
    return data, body


def strip_fenced_code_blocks(text: str) -> str:
    out: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            out.append(line)
    return "\n".join(out)


class SkillsIntegrityTests(unittest.TestCase):
    def test_legacy_skills_removed_and_only_expected_skills_exist(self) -> None:
        for name in LEGACY_SKILLS:
            self.assertFalse(
                (SKILLS_ROOT / name).exists(),
                f"Legacy skill directory still exists: {name}",
            )
        actual_dirs = sorted(p.name for p in SKILLS_ROOT.iterdir() if p.is_dir())
        self.assertEqual(actual_dirs, sorted(EXPECTED_SKILLS))

    def test_new_skills_have_valid_frontmatter_and_line_budget(self) -> None:
        for name in EXPECTED_SKILLS:
            skill_file = SKILLS_ROOT / name / "SKILL.md"
            self.assertTrue(skill_file.is_file(), f"Missing {skill_file}")
            text = skill_file.read_text(encoding="utf-8")
            line_count = len(text.splitlines())
            self.assertLessEqual(
                line_count,
                MAX_SKILL_LINES,
                f"{skill_file} has {line_count} lines (limit {MAX_SKILL_LINES})",
            )
            frontmatter, body = parse_frontmatter(text)
            self.assertEqual(frontmatter.get("name"), name)
            description = frontmatter.get("description")
            self.assertIsInstance(description, str)
            assert isinstance(description, str)
            self.assertTrue(description.strip(), f"Empty description in {skill_file}")
            self.assertTrue(body.strip(), f"Empty body in {skill_file}")

    def test_relative_links_and_script_references_resolve(self) -> None:
        for name in EXPECTED_SKILLS:
            skill_file = SKILLS_ROOT / name / "SKILL.md"
            text = skill_file.read_text(encoding="utf-8")
            prose = strip_fenced_code_blocks(text)

            for match in LINK_RE.finditer(prose):
                raw_target = match.group(1).strip().split()[0]
                if raw_target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                target_path_str = raw_target.split("#", 1)[0]
                if not target_path_str:
                    continue
                resolved = (skill_file.parent / target_path_str).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"Broken relative link in {skill_file}: {raw_target}",
                )
                self.assertTrue(
                    resolved.is_relative_to(REPO_ROOT),
                    f"Link escapes repo root in {skill_file}: {raw_target}",
                )

            for match in REPO_PATH_RE.finditer(text):
                rel_path = match.group(1).rstrip(".,:;")
                if "<" in rel_path or "*" in rel_path:
                    continue
                resolved = (REPO_ROOT / rel_path).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"Broken repo path reference in {skill_file}: {rel_path}",
                )

            for match in ROOT_FILE_RE.finditer(text):
                root_file = match.group(1)
                self.assertTrue(
                    (REPO_ROOT / root_file).exists(),
                    f"Broken root file reference in {skill_file}: {root_file}",
                )

    def test_cp_coach_and_cp_stress_enforce_sparring_guardrails(self) -> None:
        coach_text = (SKILLS_ROOT / "cp-coach" / "SKILL.md").read_text(encoding="utf-8")
        for token in ("L1", "L2", "L3", "5", "scripts/tracker.py", "scripts/sync_stats.py"):
            self.assertIn(token, coach_text, f"cp-coach missing guardrail token: {token}")
        self.assertRegex(coach_text.lower(), r"live|virtual")

        stress_text = (SKILLS_ROOT / "cp-stress" / "SKILL.md").read_text(encoding="utf-8")
        for token in ("scripts/stress.py", "templates/stress_gen.py", "--sanitize"):
            self.assertIn(token, stress_text, f"cp-stress missing token: {token}")
        self.assertRegex(stress_text.lower(), r"counterexample|반례")


if __name__ == "__main__":
    unittest.main()
