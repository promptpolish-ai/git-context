"""Run with python -m unittest discover -s tests in a checkout with Git installed."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class JsonOutputTest(unittest.TestCase):
    def test_both_commands(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / "sample"
            repo.mkdir()

            def git(*args):
                subprocess.run(["git", *args], check=True, cwd=repo,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)

            git("init", "-q")
            source = repo / "notes.md"
            source.write_text('café "snow"\n', encoding="utf-8")
            git("add", "notes.md")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "first | subject")
            git("remote", "add", "origin", "https://user:fake@example.invalid/demo?filter=value")
            source.write_text('café "snow"\nchanged\n', encoding="utf-8")
            (repo / "new.py").write_text("print(1)\n", encoding="utf-8")
            git("add", "new.py")

            for command in (["git-context"], ["-m", "git_context"]):
                with self.subTest(command=command):
                    def run(*args):
                        return subprocess.check_output(
                            [sys.executable, *command, "--dir", str(repo), *args],
                            cwd=ROOT, encoding="utf-8"
                        )

                    self.assertTrue(run().startswith("# git-context: sample\n"))
                    data = json.loads(run("--json"))
                    self.assertNotIn("files", data)
                    self.assertEqual(data["git"]["remote"], "https://example.invalid/demo")
                    self.assertEqual(data["git"]["commits"][0]["subject"], "first | subject")
                    self.assertTrue(data["git"]["staged"])
                    self.assertTrue(data["git"]["unstaged"])
                    dest = Path(folder) / "report.json"
                    run("--json", "--log", "0", "--files", "-o", str(dest))
                    saved = json.loads(dest.read_text(encoding="utf-8"))
                    self.assertEqual(saved["git"]["commits"], [])
                    self.assertIn('café "snow"', saved["files"])
                    dest.unlink()
