"""Run with python -m unittest test_json."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
COMMANDS = (['git-context'], ['-m', 'git_context'])


class JsonCliTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / 'demo'
        self.repo.mkdir()
        self.git('init', '-q')

    def git(self, *args):
        subprocess.run(['git', *args], cwd=self.repo, check=True, capture_output=True)

    def cli(self, cmd, *args, check=True):
        return subprocess.run([sys.executable, '-X', 'utf8', *cmd, '--dir', str(self.repo), *args],
                              cwd=ROOT, encoding='utf-8', capture_output=True, check=check)

    def test_unborn_and_untracked(self):
        (self.repo / 'note.md').write_text('hello')
        for cmd in COMMANDS:
            data = json.loads(self.cli(cmd, '--json').stdout)
            self.assertIsNone(data['head'])
            self.assertTrue(data['dirty'])
            self.assertEqual(data['commits'], [])
            self.assertNotIn('files', data)
            self.assertIn('# git-context:', self.cli(cmd).stdout)

    def test_detached_and_file_output(self):
        subject = 'fix | "quoted" — 示例'
        (self.repo / 'note.md').write_text(subject, encoding='utf-8')
        self.git('add', 'note.md')
        self.git('-c', 'user.name=Example', '-c', 'user.email=example@example.org',
                 'commit', '--no-gpg-sign', '-m', subject)
        self.git('checkout', '--detach')
        self.git('remote', 'add', 'origin', 'https://example.invalid/unique-remote')
        for cmd in COMMANDS:
            output = self.repo.parent / 'report.json'
            result = self.cli(cmd, '--json', '--files', '--log', '1', '-o', str(output))
            self.assertEqual(result.stdout, '')
            raw = output.read_text(encoding='utf-8')
            self.assertNotIn('unique-remote', raw)
            data = json.loads(raw)
            self.assertFalse(data['dirty'])
            self.assertIsNone(data['branch'])
            self.assertEqual(data['commits'][0]['subject'], subject)
            self.assertIn(subject, data['files'])
            self.assertEqual(json.loads(self.cli(cmd, '--json', '--log', '0').stdout)['commits'], [])

    def test_non_repository(self):
        self.repo = self.repo.parent
        for cmd in COMMANDS:
            result = self.cli(cmd, '--json', check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, '')
            self.assertIn('Not a git repo', result.stderr)
