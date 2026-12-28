import tempfile
from pathlib import Path
import subprocess
import unittest

from check_deployed_source import differences, entry, filesystem_manifest, git_manifest


class DeployedSourceTests(unittest.TestCase):
    def test_added_uncommitted_application_is_rejected(self):
        expected = {'dndtools/manage.py': entry('manage.py', b'original')}
        actual = {**expected, 'dndtools/new_app/models.py': entry('models.py', b'new app')}
        self.assertEqual(differences(expected, actual)['unexpected'], ['dndtools/new_app/models.py'])

    def test_hot_patch_and_missing_source_are_rejected(self):
        expected = {'a.py': entry('a.py', b'original'), 'b.py': entry('b.py', b'b')}
        actual = {'a.py': entry('a.py', b'hot patch')}
        self.assertEqual(differences(expected, actual), {'changed': ['a.py'], 'missing': ['b.py'], 'unexpected': []})

    def test_line_endings_do_not_hide_binary_changes(self):
        self.assertEqual(entry('a.py', b'a\r\nb'), entry('a.py', b'a\nb'))
        self.assertNotEqual(entry('a.png', b'a\r\nb'), entry('a.png', b'a\nb'))

    def test_private_and_generated_files_are_not_read(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('dndtools/manage.py', 'dndtools/dndproject/local.py', 'dndtools/.env',
                         'dndtools/locale/pt_BR/LC_MESSAGES/django.mo', 'dndtools/__pycache__/a.pyc'):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'private-or-generated')
            self.assertEqual(set(filesystem_manifest(root)), {'dndtools/manage.py'})

    def test_git_snapshot_catches_dirty_checkout_without_changing_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ('dndtools/manage.py', 'scripts/catalog_translations/validation.py'):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'original\n')
            def git(*args):
                return subprocess.check_output(['git', '-C', folder, *args], stderr=subprocess.DEVNULL)
            git('init', '-q')
            git('add', 'dndtools', 'scripts')
            git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture')
            revision = git('rev-parse', 'HEAD').decode().strip()
            expected = git_manifest(root, revision)
            self.assertFalse(any(differences(expected, filesystem_manifest(root)).values()))
            (root / 'dndtools/manage.py').write_bytes(b'changed\n')
            status = git('status', '--porcelain')
            self.assertEqual(differences(expected, filesystem_manifest(root))['changed'], ['dndtools/manage.py'])
            self.assertEqual(git('status', '--porcelain'), status)


if __name__ == '__main__':
    unittest.main()
