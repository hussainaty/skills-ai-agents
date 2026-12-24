"""Unit tests for skill_eval.py. A fake runner stands in for `claude plugin eval`: no model calls."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import skill_eval as se  # noqa: E402


def result(with_, without, runs=3, errors=0):
    run = lambda e: {"score": 0, "error": "boom" if e else None}
    return {"costUsd": 0.01, "durationSeconds": 40, "cases": [{
        "name": "c1", "runsPerCase": runs,
        "aggregates": {"score": with_, "scoreWithout": without, "passRate": with_,
                       "passRateWithout": without, "delta": with_ - without},
        "arms": {"with": [run(i < errors) for i in range(runs)], "without": [run(False)] * runs}}]}


def fake_runner(payload):
    def _run(cmd, cwd=None, **kwargs):
        out = Path(cmd[cmd.index("--json") + 1])
        out.write_text(json.dumps(payload), encoding="utf-8")
        _run.cmd = cmd
        return subprocess.CompletedProcess(cmd, 0, "", "")
    return _run


class Verdicts(unittest.TestCase):
    def test_helps(self):
        self.assertEqual(se.verdict({"score": 1, "scoreWithout": 0}), "helps")

    def test_one_run_in_three_counts(self):
        self.assertEqual(se.verdict({"score": 2 / 3, "scoreWithout": 1 / 3}), "helps")
        self.assertEqual(se.verdict({"score": 0.5, "scoreWithout": 1 / 3}), "unclear: add runs or sharper checks")

    def test_placebo(self):
        self.assertEqual(se.verdict({"score": 0, "scoreWithout": 0}), "no measurable lift")

    def test_too_easy(self):
        self.assertTrue(se.verdict({"score": 1, "scoreWithout": 1}).startswith("too easy"))

    def test_hurts(self):
        self.assertEqual(se.verdict({"score": 0, "scoreWithout": 1}), "hurts")


class Summary(unittest.TestCase):
    def test_counts_errors_and_overall(self):
        s = se.summarize(result(1, 0, errors=1))
        self.assertTrue(s["overall"].startswith("invalid"))      # an errored run voids the number
        self.assertTrue(s["cases"][0]["verdict"].startswith("invalid"))
        self.assertEqual(s["cases"][0]["errors"], 1)
        self.assertEqual(se.summarize(result(1, 0))["overall"], "helps")

    def test_no_lift_overall(self):
        self.assertEqual(se.summarize(result(0, 0))["overall"], "no case shows lift")


class Command(unittest.TestCase):
    def _made(self):
        import glob, tempfile
        return set(glob.glob(str(Path(tempfile.gettempdir()) / "skill-eval-*")))

    def setUp(self):
        self.before = self._made()

    def tearDown(self):  # remove only the temp folders these tests created
        import shutil
        for d in self._made() - self.before:
            shutil.rmtree(d, ignore_errors=True)

    def test_safe_defaults(self):
        cmd = se.build_command(Path("."), Path("r.json"), Path("o"), "haiku", 3, 1.0, ["Write"])
        self.assertIn("--no-publish", cmd)            # reports stay local
        self.assertIn("--output-dir", cmd)            # results never land inside the repo
        self.assertIn("--max-cost-usd", cmd)
        self.assertFalse(any("dangerously" in c for c in cmd))
        self.assertNotIn("--scaffold", cmd)           # case scripts run only when asked
        self.assertIn("--scaffold", se.build_command(Path("."), Path("r"), Path("o"), "haiku", 3, None, [], True))

    def test_run_with_fake_runner(self):
        runner = fake_runner(result(1, 0))
        s = se.run(se.CALIBRATION / "cal-lift", "haiku", 3, 0.5, ["Write"], runner)
        self.assertEqual(s["overall"], "helps")
        self.assertEqual(runner.cmd[1:4], ["plugin", "eval", "."])

    def test_calibration_passes_and_fails(self):
        payloads = iter([result(1, 0), result(0, 0)])
        runner = lambda *a, **k: fake_runner(next(payloads))(*a, **k)
        self.assertTrue(se.calibrate("haiku", runner))
        payloads = iter([result(1, 0), result(1, 0)])   # placebo "helping" means the bench leaks
        self.assertFalse(se.calibrate("haiku", runner))
        payloads = iter([result(1, 0), result(0, 0, errors=3)])   # an errored placebo proves nothing
        self.assertFalse(se.calibrate("haiku", runner))
        empty = {"costUsd": 0, "durationSeconds": 0, "cases": []}
        payloads = iter([result(1, 0), empty])
        self.assertFalse(se.calibrate("haiku", runner))

    def test_no_cases_is_invalid(self):
        self.assertTrue(se.summarize({"cases": []})["overall"].startswith("invalid"))

    def test_rejects_folder_without_evals(self):
        with self.assertRaises(SystemExit):
            se.run(Path(__file__).parent, "haiku", 3, 0.5, [], fake_runner(result(1, 0)))

    def test_calibration_cases_exist(self):
        for name in ("cal-lift", "cal-placebo"):
            d = se.CALIBRATION / name
            self.assertTrue((d / "SKILL.md").is_file())
            self.assertTrue((d / "evals" / "relnotes" / "prompt.md").is_file())


if __name__ == "__main__":
    unittest.main()
