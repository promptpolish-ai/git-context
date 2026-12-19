"""Integration tests for git-context --json (stdlib only)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class JsonOutputTests(unittest.TestCase):
    entrypoint = "script"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="git-context-json-")
        self.addCleanup(self._tmp.cleanup)
        self.target = Path(self._tmp.name) / "sample-repo"
        self.target.mkdir()
        self.env = dict(
            os.environ,
            PYTHONUTF8="1",
            PYTHONDONTWRITEBYTECODE="1",
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
        )
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test Author")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "false")
        (self.target / "hello.py").write_text("print('hello')\n", encoding="utf-8")
        (self.target / "nested").mkdir()
        (self.target / "nested" / "notes.md").write_text("café\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-m", "Initial commit café")

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.target, env=self.env,
            encoding="utf-8", capture_output=True, check=True, timeout=20,
        ).stdout.strip()

    def cli(self, *args, dirs=None):
        cmd = [sys.executable, "-B"]
        if self.entrypoint == "script":
            cmd.append(str(ROOT / "git-context"))
        else:
            cmd.extend(["-m", "git_context"])
        target = dirs if dirs is not None else str(self.target)
        cmd.extend(["--dir", target, *args])
        return subprocess.run(
            cmd, cwd=ROOT, env=self.env, encoding="utf-8",
            capture_output=True, timeout=30,
        )

    def json_cli(self, *args, dirs=None):
        result = self.cli("--json", *args, dirs=dirs)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_json_output_contains_repository_context(self):
        data = self.json_cli()
        self.assertEqual(data["repo_name"], "sample-repo")
        self.assertEqual(data["path"], str(self.target))
        self.assertRegex(data["generated"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
        self.assertEqual(data["git"]["branch"], "main")
        self.assertEqual(data["git"]["remote"], "")
        self.assertEqual(data["git"]["working_tree"], "clean")
        self.assertEqual(data["git"]["staged_changes"], "")
        self.assertEqual(data["git"]["unstaged_changes"], "")
        self.assertIn("main", data["branches"])
        self.assertEqual(data["recent_commits"][0]["hash"], self.git("rev-parse", "HEAD"))
        self.assertEqual(data["recent_commits"][0]["author"], "Test Author")
        self.assertEqual(data["recent_commits"][0]["subject"], "Initial commit café")
        self.assertIn("hello.py", data["project_structure"])
        self.assertNotIn("file_contents", data)

    def test_files_and_depth_flags(self):
        data = self.json_cli("--files", "--depth", "0")
        self.assertIn("print('hello')", data["file_contents"])
        self.assertIn("café", data["file_contents"])
        self.assertIn("nested/", data["project_structure"])
        self.assertNotIn("notes.md", data["project_structure"])

    def test_json_output_file_keeps_stdout_clean(self):
        dest = Path(self._tmp.name) / "context.json"
        result = self.cli("--json", "--files", "-o", str(dest))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("Written to", result.stderr)
        data = json.loads(dest.read_bytes().decode("utf-8"))
        self.assertEqual(data["repo_name"], "sample-repo")
        self.assertIn("café", data["file_contents"])

    def test_log_limit_and_zero(self):
        (self.target / "second.txt").write_text("second\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-m", "Second commit")
        self.assertEqual(
            [c["subject"] for c in self.json_cli("--log", "1")["recent_commits"]],
            ["Second commit"],
        )
        self.assertEqual(self.json_cli("--log", "0")["recent_commits"], [])

    def test_dirty_worktree_reports_staged_and_unstaged(self):
        (self.target / "staged.py").write_text("staged = True\n", encoding="utf-8")
        self.git("add", "staged.py")
        (self.target / "hello.py").write_text("print('changed')\n", encoding="utf-8")
        data = self.json_cli()
        self.assertEqual(data["git"]["working_tree"], "dirty")
        self.assertIn("staged.py", data["git"]["staged_changes"])
        self.assertIn("hello.py", data["git"]["unstaged_changes"])

    def test_text_mode_is_unchanged(self):
        result = self.cli("--log", "0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("# git-context: sample-repo\n"))
        self.assertIn("## Project Structure", result.stdout)

    def test_invalid_target_fails_without_stdout(self):
        result = self.cli("--json", dirs=self._tmp.name)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Not a git repo", result.stderr)

    def test_empty_repository(self):
        empty = Path(self._tmp.name) / "empty-repo"
        empty.mkdir()
        subprocess.run(
            ["git", "init", "-b", "main", str(empty)],
            env=self.env, capture_output=True, check=True, timeout=20,
        )
        data = self.json_cli(dirs=str(empty))
        self.assertEqual(data["repo_name"], "empty-repo")
        self.assertEqual(data["recent_commits"], [])
        self.assertEqual(data["branches"], [])
        self.assertEqual(data["project_structure"], "")


class ModuleJsonOutputTests(JsonOutputTests):
    entrypoint = "module"


if __name__ == "__main__":
    unittest.main()
