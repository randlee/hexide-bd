"""Fixture-only collector acceptance tests: no commands, clock or network."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
spec = importlib.util.spec_from_file_location("collect", ROOT / "collect.py")
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


class Commands:
    def __init__(self, fixtures):
        self.fixtures = fixtures
        self.calls = []
        self.checkouts = {}

    def __call__(self, argv, *, cwd):
        argv = tuple(argv)
        self.calls.append(argv)
        if argv[:4] == ("git", "worktree", "add", "--detach"):
            self.checkouts[Path(argv[4])] = argv[5]
            return ""
        if argv[:4] == ("git", "worktree", "remove", "--force"):
            del self.checkouts[Path(argv[4])]
            return ""
        if argv == (
            "uvx",
            "--from",
            "sc-lint==0.8.9",
            "python",
            "-m",
            "sc_lint.lint_line_counts",
            "--json",
        ):
            return json.dumps(self.fixtures["lint"][self.checkouts[Path(cwd)]])
        if argv == ("bd", "list", "--all", "--limit", "0", "--json"):
            return json.dumps(self.fixtures["beads"])
        if argv == (
            "gh",
            "pr",
            "view",
            "42",
            "--json",
            "number,mergeCommit,additions,deletions",
        ):
            return json.dumps(self.fixtures["pr"])
        raise AssertionError(f"unexpected command: {argv}")


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)
        self.readme = self.output / "README.md"
        self.readme.write_text(
            "before\n" + collector.START + "old table\n" + collector.END + "\nafter\n"
        )
        self.fixtures = json.loads((FIXTURES / "commands.json").read_text())
        self.runner = Commands(self.fixtures)
        # Any accidental escape from the injected runner is an immediate failure.
        self.guard = patch.object(
            collector.subprocess,
            "run",
            side_effect=AssertionError("subprocess forbidden"),
        )
        self.guard.start()
        self.addCleanup(self.guard.stop)

    def collect(self):
        return collector.collect(
            self.fixtures["message"], self.output / "repo", self.output, self.runner
        )

    def test_golden_wave_and_table_and_no_bench_or_test_command(self):
        self.collect()
        actual = json.loads((self.output / "waves/wave-0.json").read_text())
        self.assertEqual(actual, json.loads((FIXTURES / "wave-0.json").read_text()))
        expected = (
            "before\n"
            + collector.START
            + (FIXTURES / "table.md").read_text()
            + collector.END
            + "\nafter\n"
        )
        self.assertEqual(self.readme.read_text(), expected)
        self.assertEqual(self.runner.checkouts, {})
        self.assertEqual(sum(call[0] == "uvx" for call in self.runner.calls), 2)
        self.assertFalse(
            any(
                "bench" in arg or arg in ("test", "pytest", "unittest")
                for call in self.runner.calls
                for arg in call
            )
        )

    def test_baseline_written_from_wave_zero_base(self):
        self.collect()
        baseline = json.loads((self.output / "waves/baseline.json").read_text())
        self.assertEqual(
            baseline,
            {
                "head": "base-sha",
                "lines": {
                    "prod": {"a": 100, "total": 100},
                    "test": {"a": 20, "total": 20},
                },
            },
        )

    def test_existing_baseline_is_never_rewritten(self):
        waves = self.output / "waves"
        waves.mkdir()
        original = b'{ "head": "original", "lines": {"prod": {"total": 200}, "test": {"total": 10}}}\n'
        baseline = waves / "baseline.json"
        baseline.write_bytes(original)
        # Opening the baseline for any write fails, even if bytes would match.
        real_open = Path.open

        def guarded_open(path, mode="r", *args, **kwargs):
            if path == baseline and any(flag in mode for flag in "wax+"):
                raise AssertionError("baseline rewrite")
            return real_open(path, mode, *args, **kwargs)

        with patch.object(Path, "open", guarded_open):
            self.collect()
        self.assertEqual(baseline.read_bytes(), original)
        self.assertIn("| baseline | original | 200 |", self.readme.read_text())

    def test_table_includes_all_saved_waves_in_numeric_order(self):
        self.collect()
        waves = self.output / "waves"
        saved = json.loads((waves / "wave-0.json").read_text())
        for number, prod in ((10, 50), (2, 60)):
            saved["wave"], saved["head"] = number, f"head-{number}"
            saved["lines"]["prod"]["total"] = prod
            (waves / f"wave-{number}.json").write_text(json.dumps(saved))
        self.collect()
        table = self.readme.read_text()
        self.assertLess(table.index("| 0 FINAL |"), table.index("| 2 FINAL |"))
        self.assertLess(table.index("| 2 FINAL |"), table.index("| 10 FINAL |"))
        self.assertIn("| 2 FINAL | head-2 | 60 | -14.3% | -40.0% |", table)
        self.assertIn("| 10 FINAL | head-10 | 50 | -16.7% | -50.0% |", table)

    def test_failed_count_cleans_checkout_without_writing_wave_or_baseline(self):
        self.fixtures["lint"]["head-sha"] = {"ok": False, "error": "controlled failure"}
        with self.assertRaisesRegex(ValueError, "sc-lint failed"):
            self.collect()
        self.assertEqual(self.runner.checkouts, {})
        self.assertFalse((self.output / "waves").exists())
        self.assertIn("old table", self.readme.read_text())

    def test_non_final_excludes_older_closed_fix_child(self):
        self.fixtures["message"]["final"] = False
        self.assertEqual(self.collect()["findings"]["fixed"], 1)


if __name__ == "__main__":
    unittest.main()
