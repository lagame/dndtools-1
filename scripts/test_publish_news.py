"""Host-side publisher transport regressions; no Docker daemon required."""
import importlib.util
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('publish_news_wrapper', Path(__file__).with_name('publish_news.py'))
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


class LocalPublisherTests(unittest.TestCase):
    def run_local(self, command, results):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        backup = Path(folder.name) / 'private'
        mocked = patch.object(publisher.subprocess, 'run', side_effect=results)
        run = mocked.start()
        self.addCleanup(mocked.stop)
        return backup, run, lambda: publisher.publish_local({'post.json': b'{"image":null}'}, command, backup)

    def test_preview_has_no_host_mount_or_user_override(self):
        _, run, invoke = self.run_local(['python', 'manage.py', 'publish_news', '--file', '/news-input/post.json'],
            [subprocess.CompletedProcess([], 0, b'{"status":"preview"}\n'), subprocess.CompletedProcess([], 0)])
        self.assertEqual(json.loads(invoke()), {'status': 'preview'})
        launch = run.call_args_list[0]
        self.assertNotIn('-v', launch.args[0])
        self.assertNotIn('--user', launch.args[0])
        self.assertNotIn('--rm', launch.args[0])
        staged = json.loads(launch.kwargs['input'])
        self.assertEqual(publisher.base64.b64decode(staged['files']['post.json']), b'{"image":null}')
        self.assertEqual(run.call_args_list[-1].args[0][:2], ['docker', 'rm'])

    def test_apply_retrieves_recovery_before_removing_container(self):
        result = {'status': 'published', 'backup': '/tmp/dnd-news/backups/test-123.before.json'}
        backup, run, invoke = self.run_local(['python', 'manage.py', 'publish_news', '--apply'],
            [subprocess.CompletedProcess([], 0, json.dumps(result).encode()),
             subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 0)])
        actual = json.loads(invoke())
        self.assertEqual(actual['backup'], str(backup / 'test-123.before.json'))
        self.assertEqual(json.loads((backup / 'test-123.receipt.json').read_text()), actual)
        self.assertEqual(run.call_args_list[1].args[0][:2], ['docker', 'cp'])
        self.assertNotIn('--archive', run.call_args_list[1].args[0])
        self.assertEqual(run.call_args_list[2].args[0][:2], ['docker', 'rm'])

    def test_copy_failure_retains_container_for_recovery(self):
        _, run, invoke = self.run_local(['python', 'manage.py', 'publish_news', '--apply'],
            [subprocess.CompletedProcess([], 0, b'{"status":"published"}'), subprocess.CompletedProcess([], 1)])
        with self.assertRaisesRegex(RuntimeError, 'retained'):
            invoke()
        self.assertEqual(run.call_count, 2)

    def test_failed_publication_still_recovers_existing_backup(self):
        _, run, invoke = self.run_local(['python', 'manage.py', 'publish_news', '--apply'],
            [subprocess.CompletedProcess([], 1, b''), subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 0)])
        with self.assertRaises(subprocess.CalledProcessError):
            invoke()
        self.assertEqual(run.call_args_list[1].args[0][:2], ['docker', 'cp'])
        self.assertEqual(run.call_args_list[2].args[0][:2], ['docker', 'rm'])


if __name__ == '__main__':
    unittest.main()
