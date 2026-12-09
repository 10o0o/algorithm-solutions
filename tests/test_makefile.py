from __future__ import annotations

import os
import shutil
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def run_make(*args: str, env_overrides: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    return subprocess.run(
        ["make", *args],
        cwd=REPO_ROOT,
        env=env,
        text=True,
        capture_output=True,
        timeout=30,
        check=False,
    )


@unittest.skipUnless(shutil.which("make"), "make is required")
class MakefileTests(unittest.TestCase):
    def test_route_defaults_to_py_even_with_locale_lang_env(self) -> None:
        result = run_make("-n", "route", env_overrides={"LANG": "C.UTF-8"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--lang "py"', result.stdout)
        self.assertNotIn("C.UTF-8", result.stdout)

    def test_route_accepts_route_lang_cpp_without_colliding_with_locale(self) -> None:
        result = run_make("-n", "route", "ROUTE_LANG=cpp", env_overrides={"LANG": "C.UTF-8"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('--lang "cpp"', result.stdout)
        self.assertNotIn("C.UTF-8", result.stdout)

    def test_run_cpp_dry_run_without_san_has_no_sanitizer_or_stray_tokens(self) -> None:
        result = run_make("-n", "run", "FILE=templates/cpp20.cpp")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("-fsanitize=", result.stdout)
        self.assertNotIn("undefined", result.stdout)

    def test_run_cpp_dry_run_with_san_includes_asan_and_ubsan(self) -> None:
        result = run_make("-n", "run", "FILE=templates/cpp20.cpp", "SAN=1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("-fsanitize=address,undefined", result.stdout)
        self.assertIn("-fno-omit-frame-pointer", result.stdout)

    @unittest.skipUnless(shutil.which("g++"), "g++ is required")
    def test_run_cpp_template_compiles_and_executes_without_and_with_san(self) -> None:
        plain = run_make("run", "FILE=templates/cpp20.cpp")
        self.assertEqual(plain.returncode, 0, plain.stderr or plain.stdout)

        sanitized = run_make("run", "FILE=templates/cpp20.cpp", "SAN=1")
        self.assertEqual(sanitized.returncode, 0, sanitized.stderr or sanitized.stdout)


if __name__ == "__main__":
    unittest.main()
