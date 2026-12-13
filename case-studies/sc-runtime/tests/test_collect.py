"""Fixture-only collector acceptance tests: no commands, clock or network."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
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
        if argv[:5] == ("bd", "--readonly", "list", "-l", "phase-sc"):
            assert argv[5:] == (
                "--exclude-label",
                "anchor",
                "--all",
                "-n",
                "0",
                "--json",
            )
            return json.dumps(
                [b for b in self.fixtures["beads"] if "phase-sc" in b["labels"]]
            )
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

    def test_line_limit_exit_one_is_tolerated_only_for_pinned_counter(self):
        payload = json.dumps(self.fixtures["lint"]["head-sha"])
        response = SimpleNamespace(
            returncode=1, stdout=payload, stderr="line limit exceeded"
        )
        with patch.object(collector.subprocess, "run", return_value=response):
            self.assertEqual(
                collector.run(list(collector.LINT), cwd=self.output), payload
            )
            with self.assertRaisesRegex(RuntimeError, "line limit exceeded"):
                collector.run(["bd", "list"], cwd=self.output)
        response.returncode = 3
        with (
            patch.object(collector.subprocess, "run", return_value=response),
            self.assertRaises(RuntimeError),
        ):
            collector.run(list(collector.LINT), cwd=self.output)

    def test_later_wave_without_baseline_has_clear_error_before_commands(self):
        self.fixtures["message"]["wave"] = 1
        with self.assertRaisesRegex(ValueError, "collect wave 0 first"):
            self.collect()
        self.assertEqual(self.runner.calls, [])

    def test_unmerged_pr_names_the_pr_and_writes_no_metrics(self):
        self.fixtures["pr"]["mergeCommit"] = None
        with self.assertRaisesRegex(ValueError, "PR #42 is not merged"):
            self.collect()
        self.assertFalse((self.output / "waves").exists())

    def test_related_findings_without_dev_role_fail_loudly(self):
        for bead in self.fixtures["beads"]:
            bead["labels"] = [
                label
                for label in bead["labels"]
                if label not in ("stage:dev", "stage:fix")
            ]
        with self.assertRaisesRegex(ValueError, "unknown dev roles:.*dev1"):
            self.collect()
        self.assertFalse((self.output / "waves").exists())

    def test_repeat_and_qa_links_with_unrelated_dev_record_zero_fixes(self):
        self.fixtures["beads"] = [
            b
            for b in self.fixtures["beads"]
            if any(label.startswith("class:") for label in b["labels"])
            or b["id"] == "qa-related"
        ]
        self.fixtures["beads"].append(
            {
                "id": "unrelated-dev",
                "labels": ["phase-sc", "wave:0", "stage:dev"],
                "status": "open",
            }
        )
        counts = self.collect()["findings"]
        self.assertEqual(counts["fixed"], 0)
        self.assertEqual(counts["churn_reached_dev"], 0)

    def test_unstaged_link_is_named_even_beside_staged_dev(self):
        self.fixtures["beads"].append(
            {
                "id": "unknown-dev",
                "labels": ["phase-sc", "wave:0"],
                "status": "closed",
                "dependencies": [{"depends_on_id": "f1", "type": "related"}],
            }
        )
        with self.assertRaisesRegex(ValueError, "unknown dev roles: unknown-dev"):
            self.collect()
        self.assertFalse((self.output / "waves").exists())

    def test_wave_without_any_matching_bead_fails_loudly(self):
        for bead in self.fixtures["beads"]:
            bead["labels"] = [label for label in bead["labels"] if label != "wave:0"]
        with self.assertRaisesRegex(ValueError, "no bead carries wave:0"):
            self.collect()
        self.assertFalse((self.output / "waves").exists())

    def test_only_the_phase_beads_are_read_from_a_shared_database(self):
        # ANC-143: 10k closed beads of other phases, some with matching wave and class labels.
        self.fixtures["beads"] += [
            {
                "id": f"other-{n}",
                "labels": [
                    f"phase-o{n % 7}",
                    "wave:0",
                    "class:real-bug",
                    "reviewer:hexide",
                ],
                "status": "closed",
            }
            for n in range(10000)
        ]
        counts = self.collect()["findings"]
        self.assertEqual(counts["hexide"]["real-bug"], 1)
        bd_calls = [c for c in self.runner.calls if c[0] == "bd"]
        self.assertEqual(
            bd_calls,
            [
                (
                    "bd",
                    "--readonly",
                    "list",
                    "-l",
                    "phase-sc",
                    "--exclude-label",
                    "anchor",
                    "--all",
                    "-n",
                    "0",
                    "--json",
                )
            ],
        )

    def test_non_final_excludes_fix_children(self):
        self.fixtures["message"]["final"] = False
        self.assertEqual(self.collect()["findings"]["fixed"], 1)

    def test_class_bug_and_named_reviewers_map_to_approved_buckets(self):
        self.fixtures["beads"] = [
            {
                "id": name,
                "labels": ["phase-sc", "wave:0", "class:bug", f"reviewer:{name}"],
            }
            for name in ("run-qa", "apyr", "pyr-trace", "runs-independent")
        ]
        # Alias and canonical labels on the same finding still count once.
        self.fixtures["beads"][1]["labels"] += ["class:real-bug", "reviewer:hexide"]
        counts = self.collect()["findings"]
        self.assertEqual(counts["quality-mgr"]["real-bug"], 1)
        self.assertEqual(counts["hexide"]["real-bug"], 3)

    def test_unattributed_findings_are_excluded_even_with_old_labels(self):
        self.fixtures["beads"].append(
            {
                "id": "run-ql2j.2.1",
                "labels": ["wave:0", "class:spec-gap", "reviewer:pyr-trace"],
            }
        )
        counts = self.collect()["findings"]
        self.assertEqual(counts["hexide"]["spec-gap"], 0)

    def test_original_wave_and_reviewer_labels_control_attribution(self):
        beads = [
            {
                "id": "run-0m42.8",
                "labels": ["wave:0", "class:bug", "reviewer:run-qa"],
                "created_by": "apyr",
            },
            {"id": "wave-one", "labels": ["wave:1"]},
        ]
        wave0 = collector.finding_counts(beads, 0, False)
        wave1 = collector.finding_counts(beads, 1, False)
        self.assertEqual(wave0["quality-mgr"]["real-bug"], 1)
        self.assertEqual(wave0["hexide"]["real-bug"], 0)
        self.assertEqual(wave1["quality-mgr"]["real-bug"], 0)


if __name__ == "__main__":
    unittest.main()
