from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import stress

REPO_ROOT = Path(__file__).resolve().parents[1]


class StressRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)
        self.out_dir = self.dir / "stress_out"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, name: str, content: str) -> Path:
        path = self.dir / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_templates_meet_constraints(self) -> None:
        for name in ("postmortem.md", "contest-postmortem.md"):
            lines = (REPO_ROOT / "templates" / name).read_text(encoding="utf-8").splitlines()
            self.assertLessEqual(len(lines), 15, f"{name} exceeded 15 lines")

        cpp_template = REPO_ROOT / "templates" / "cpp20.cpp"
        result = subprocess.run(
            ["g++", "-std=c++20", "-O2", "-Wall", "-Wextra", "-fsyntax-only", str(cpp_template)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_py_vs_py_pass_with_whitespace_normalization(self) -> None:
        gen = self.write(
            "gen.py",
            "import sys\ns = int(sys.argv[1])\nprint(s, s + 1)\n",
        )
        brute = self.write(
            "brute.py",
            "a, b = map(int, input().split())\nprint(a + b)\n",
        )
        sol = self.write(
            "sol.py",
            "a, b = map(int, input().split())\nprint(f'   {a + b}   \\n')\n",
        )
        code = stress.main(
            [
                "--sol", str(sol),
                "--brute", str(brute),
                "--gen", str(gen),
                "--cases", "10",
                "--out-dir", str(self.out_dir),
            ]
        )
        self.assertEqual(code, 0)
        self.assertFalse((self.out_dir / "meta.json").exists())

    def test_py_vs_py_mismatch_saves_counterexample_artifacts(self) -> None:
        gen = self.write(
            "gen.py",
            "import sys\ns = int(sys.argv[1])\nprint(s, 10)\n",
        )
        brute = self.write(
            "brute.py",
            "a, b = map(int, input().split())\nprint(a + b)\n",
        )
        sol = self.write(
            "sol.py",
            "a, b = map(int, input().split())\nprint(a + b if a < 3 else a + b + 1)\n",
        )
        code = stress.main(
            [
                "--sol", str(sol),
                "--brute", str(brute),
                "--gen", str(gen),
                "--cases", "10",
                "--out-dir", str(self.out_dir),
            ]
        )
        self.assertEqual(code, 1)
        self.assertEqual((self.out_dir / "input.txt").read_text(encoding="utf-8"), "3 10\n")
        self.assertEqual((self.out_dir / "expected.txt").read_text(encoding="utf-8"), "13\n")
        self.assertEqual((self.out_dir / "actual.txt").read_text(encoding="utf-8"), "14\n")
        meta = json.loads((self.out_dir / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["verdict"], "WA")
        self.assertEqual(meta["case"], 3)
        self.assertEqual(meta["seed"], 3)

    def test_cpp_vs_py_compiles_once_and_captures_mismatch(self) -> None:
        gen = self.write(
            "gen.py",
            "import sys\ns = int(sys.argv[1])\nprint(s, s * 2)\n",
        )
        brute = self.write(
            "brute.py",
            "a, b = map(int, input().split())\nprint(a + b)\n",
        )
        sol_ok = self.write(
            "sol_ok.cpp",
            "#include <iostream>\n"
            "int main() {\n"
            "    long long a, b;\n"
            "    if (std::cin >> a >> b) std::cout << (a + b) << '\\n';\n"
            "    return 0;\n"
            "}\n",
        )
        with patch.object(stress, "compile_cpp", wraps=stress.compile_cpp) as compile_spy:
            self.assertEqual(
                stress.main(
                    [
                        "--sol", str(sol_ok),
                        "--brute", str(brute),
                        "--gen", str(gen),
                        "--cases", "5",
                        "--out-dir", str(self.out_dir),
                    ]
                ),
                0,
            )
            self.assertEqual(compile_spy.call_count, 1)

        sol_bad = self.write(
            "sol_bad.cpp",
            "#include <iostream>\n"
            "int main() {\n"
            "    long long a, b;\n"
            "    if (std::cin >> a >> b) std::cout << (a == 4 ? 0 : a + b) << '\\n';\n"
            "    return 0;\n"
            "}\n",
        )
        self.assertEqual(
            stress.main(
                [
                    "--sol", str(sol_bad),
                    "--brute", str(brute),
                    "--gen", str(gen),
                    "--cases", "6",
                    "--out-dir", str(self.out_dir),
                ]
            ),
            1,
        )
        self.assertEqual((self.out_dir / "input.txt").read_text(encoding="utf-8"), "4 8\n")
        self.assertEqual((self.out_dir / "expected.txt").read_text(encoding="utf-8"), "12\n")
        self.assertEqual((self.out_dir / "actual.txt").read_text(encoding="utf-8"), "0\n")
        meta = json.loads((self.out_dir / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["verdict"], "WA")
        self.assertEqual(meta["case"], 4)

    def test_sanitize_catches_cpp_oob_as_rte(self) -> None:
        gen = self.write("gen.py", "print(1)\n")
        brute = self.write("brute.py", "print(1)\n")
        sol_oob = self.write(
            "sol_oob.cpp",
            "#include <iostream>\n"
            "#include <vector>\n"
            "int main() {\n"
            "    int x; std::cin >> x;\n"
            "    std::vector<int> v(2, x);\n"
            "    std::cout << v[10] << '\\n';\n"
            "    return 0;\n"
            "}\n",
        )
        code = stress.main(
            [
                "--sol", str(sol_oob),
                "--brute", str(brute),
                "--gen", str(gen),
                "--cases", "3",
                "--sanitize",
                "--out-dir", str(self.out_dir),
            ]
        )
        self.assertEqual(code, 1)
        meta = json.loads((self.out_dir / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["verdict"], "RTE")
        self.assertTrue(meta["sanitize"])
        self.assertIn("AddressSanitizer", meta["sol_stderr"])

    def test_rte_and_tle_detection(self) -> None:
        gen = self.write("gen.py", "print(5)\n")
        brute = self.write("brute.py", "print(5)\n")
        sol_rte = self.write("sol_rte.py", "raise RuntimeError('boom')\n")
        code = stress.main(
            [
                "--sol", str(sol_rte),
                "--brute", str(brute),
                "--gen", str(gen),
                "--cases", "3",
                "--out-dir", str(self.out_dir),
            ]
        )
        self.assertEqual(code, 1)
        meta = json.loads((self.out_dir / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["verdict"], "RTE")
        self.assertIn("boom", meta["sol_stderr"])

        out_tle = self.dir / "stress_tle"
        sol_tle = self.write("sol_tle.py", "import time\ntime.sleep(5)\n")
        code_tle = stress.main(
            [
                "--sol", str(sol_tle),
                "--brute", str(brute),
                "--gen", str(gen),
                "--cases", "3",
                "--timeout", "0.15",
                "--out-dir", str(out_tle),
            ]
        )
        self.assertEqual(code_tle, 1)
        meta_tle = json.loads((out_tle / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta_tle["verdict"], "TLE")
        self.assertEqual((out_tle / "input.txt").read_text(encoding="utf-8"), "5\n")
        self.assertEqual((out_tle / "expected.txt").read_text(encoding="utf-8"), "5\n")

    def test_custom_checker_pass_and_fail(self) -> None:
        gen = self.write("gen.py", "import sys\nprint(int(sys.argv[1]) * 2)\n")
        brute = self.write("brute.py", "n = int(input())\nprint(1, n - 1)\n")
        sol = self.write("sol.py", "n = int(input())\nprint(n // 2, n - n // 2)\n")
        checker = self.write(
            "checker.py",
            "from pathlib import Path\n"
            "import sys\n"
            "n = int(Path(sys.argv[1]).read_text().strip())\n"
            "a, b = map(int, Path(sys.argv[3]).read_text().split())\n"
            "sys.exit(0 if a + b == n and a > 0 and b > 0 else 1)\n",
        )
        self.assertEqual(
            stress.main(
                [
                    "--sol", str(sol),
                    "--brute", str(brute),
                    "--gen", str(gen),
                    "--checker", str(checker),
                    "--cases", "5",
                    "--out-dir", str(self.out_dir),
                ]
            ),
            0,
        )

        # Checker failure captures WA
        bad_sol = self.write("bad_sol.py", "n = int(input())\nprint(0, n)\n")
        self.assertEqual(
            stress.main(
                [
                    "--sol", str(bad_sol),
                    "--brute", str(brute),
                    "--gen", str(gen),
                    "--checker", str(checker),
                    "--cases", "5",
                    "--out-dir", str(self.out_dir),
                ]
            ),
            1,
        )
        meta = json.loads((self.out_dir / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["verdict"], "WA")
        self.assertEqual(meta["checker_returncode"], 1)

    def test_checker_without_brute(self) -> None:
        gen = self.write("gen.py", "import sys\nprint(int(sys.argv[1]) * 2)\n")
        sol = self.write("sol.py", "n = int(input())\nprint(n // 2, n // 2)\n")
        checker = self.write(
            "checker.py",
            "from pathlib import Path\n"
            "import sys\n"
            "n = int(Path(sys.argv[1]).read_text().strip())\n"
            "a, b = map(int, Path(sys.argv[2]).read_text().split())\n"
            "sys.exit(0 if a + b == n else 1)\n",
        )
        self.assertEqual(
            stress.main(
                [
                    "--sol", str(sol),
                    "--gen", str(gen),
                    "--checker", str(checker),
                    "--cases", "4",
                    "--out-dir", str(self.out_dir),
                ]
            ),
            0,
        )


if __name__ == "__main__":
    unittest.main()
