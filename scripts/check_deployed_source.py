"""Refuse deployment when live application source differs from its Git commit.

Read-only: compare Git, the VPS source tree and the running app. Generated
bytecode/translations and private settings are excluded, never printed.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import tarfile

SOURCE_ROOT = 'dndtools'
EXTRA_FILES = ('scripts/catalog_translations/validation.py',)
TEXT_SUFFIXES = {'.py', '.html', '.htm', '.css', '.js', '.json', '.po', '.txt',
                 '.md', '.svg', '.xml', '.yml', '.yaml', '.csv', '.ini', '.conf', '.rst'}


def ignored(name):
    path = PurePosixPath(name)
    return (name == 'dndtools/dndproject/local.py' or path.name == '.env'
            or '__pycache__' in path.parts or path.suffix in {'.pyc', '.mo'}
            or '.sqlite' in path.name)


def entry(name, data, kind='file'):
    if kind == 'file' and PurePosixPath(name).suffix in TEXT_SUFFIXES:
        data = data.replace(b'\r\n', b'\n')
    return {'kind': kind, 'sha256': hashlib.sha256(data).hexdigest()}


def filesystem_manifest(root):
    root = Path(root)
    files = {}
    paths = list((root / SOURCE_ROOT).rglob('*')) + [root / name for name in EXTRA_FILES]
    for path in paths:
        name = path.relative_to(root).as_posix()
        if ignored(name):
            continue
        if path.is_symlink():
            files[name] = entry(name, str(path.readlink()).encode(), 'symlink')
        elif path.is_file():
            files[name] = entry(name, path.read_bytes())
    return files


def git_manifest(repo, revision):
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Use the full installed commit SHA.')
    archive = subprocess.check_output(['git', '-C', str(repo), 'archive', revision, SOURCE_ROOT, *EXTRA_FILES])
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        for member in source:
            if ignored(member.name) or member.isdir():
                continue
            if member.issym():
                files[member.name] = entry(member.name, member.linkname.encode(), 'symlink')
            elif member.isfile():
                files[member.name] = entry(member.name, source.extractfile(member).read())
            else:
                raise ValueError('Unsupported source archive entry: ' + member.name)
    if not files or 'dndtools/manage.py' not in files:
        raise ValueError('Incomplete Git source manifest.')
    return files


def differences(expected, actual):
    return {
        'missing': sorted(expected.keys() - actual.keys()),
        'unexpected': sorted(actual.keys() - expected.keys()),
        'changed': sorted(name for name in expected.keys() & actual.keys() if expected[name] != actual[name]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path('.'))
    parser.add_argument('--revision')
    parser.add_argument('--manifest-root', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.manifest_root:
        print(json.dumps(filesystem_manifest(args.manifest_root), sort_keys=True))
        return
    repo = args.repo.resolve()
    revision = args.revision or subprocess.check_output(['git', '-C', str(repo), 'rev-parse', 'HEAD']).decode().strip()
    expected = git_manifest(repo, revision)
    host_diff = differences(expected, filesystem_manifest(repo))
    command = ['docker', 'compose', '-f', 'compose.yaml', '-f', 'compose.tunnel.yaml',
               '-f', 'compose.forum.prod.yaml', 'exec', '-T', 'app', 'python', '-', '--manifest-root', '/app']
    result = subprocess.run(command, cwd=repo, input=Path(__file__).read_bytes(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True, timeout=120)
    live = json.loads(result.stdout)
    live_diff = differences(expected, live)
    report = {'revision': revision, 'expected_files': len(expected), 'checkout': host_diff, 'container': live_diff}
    print(json.dumps(report, sort_keys=True))
    if any(host_diff.values()) or any(live_diff.values()):
        raise SystemExit('Source drift detected. Preserve and reconcile the differing files before deploying.')
    print('Installed application source matches the verified Git commit.')


if __name__ == '__main__':
    main()
