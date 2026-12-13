"""Stage a news JSON and optional image, then run the canonical publication command.

No database credentials are read. Production uses the operator's existing SSH key.
The source files remain untouched; only temporary staged copies are removed.
"""
import argparse
import base64
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tarfile
from tempfile import TemporaryDirectory


def staged_files(path):
    payload = json.loads(path.read_text(encoding='utf-8-sig'))
    files = {}
    image = payload.get('image')
    if image is not None:
        source = Path(image['path'])
        if not source.is_absolute():
            source = path.parent / source
        if source.stat().st_size > 8 * 1024 * 1024:
            raise ValueError('The source image must be smaller than 8 MiB.')
        content = source.read_bytes()
        if not (content.startswith(b'\xff\xd8\xff') or content.startswith(b'\x89PNG\r\n\x1a\n') or
                (content.startswith(b'RIFF') and content[8:12] == b'WEBP')):
            raise ValueError('The image must be a JPEG, PNG or WebP file.')
        files['featured-image'] = content
        image['path'] = 'featured-image'
    files['post.json'] = json.dumps(payload, ensure_ascii=False).encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', type=Path, required=True)
    parser.add_argument('--target', choices=['local', 'vps'], default='local')
    parser.add_argument('--ssh-target', help='Existing SSH config alias or user@host. Required for vps.')
    parser.add_argument('--identity-file', type=Path, default=Path.home() / '.ssh/dndtools_deploy_ed25519')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--expected-sha256')
    args = parser.parse_args()
    if args.apply and not re.fullmatch(r'[a-f0-9]{64}', args.expected_sha256 or ''):
        parser.error('--apply requires the approval_sha256 from a successful preview.')
    if args.target == 'vps' and (not args.ssh_target or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.@-]*', args.ssh_target)):
        parser.error('Provide a trusted --ssh-target alias or user@host for vps.')
    files = staged_files(args.file.resolve(strict=True))
    command = ['python', 'manage.py', 'publish_news', '--file', '/news-input/post.json']
    if args.apply:
        command += ['--apply', '--expected-sha256', args.expected_sha256, '--backup-dir', '/news-backups']
    if args.target == 'local':
        backup = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / '.local/share'))) / 'dndtools-backups/news'
        backup.mkdir(mode=0o700, parents=True, exist_ok=True)
        with TemporaryDirectory(prefix='dnd-news-') as directory:
            folder = Path(directory)
            for name, content in files.items():
                (folder / name).write_bytes(content)
            subprocess.run(['docker', 'compose', 'run', '--rm', '--no-deps', '-T',
                            '-v', str(folder) + ':/news-input:ro', '-v', str(backup) + ':/news-backups',
                            'app', *command], cwd=Path(__file__).resolve().parents[1], check=True)
    else:
        archive = BytesIO()
        with tarfile.open(fileobj=archive, mode='w:gz') as bundle:
            for name, content in files.items():
                info = tarfile.TarInfo(name)
                info.size = len(content)
                info.mode = 0o644
                bundle.addfile(info, BytesIO(content))
        encoded = base64.b64encode(archive.getvalue()).decode()
        # All shell paths and archive members below are fixed or mktemp-generated.
        script = '''set -eu
stage=$(mktemp -d /tmp/dnd-news.XXXXXX)
case "$stage" in /tmp/dnd-news.*) ;; *) exit 1 ;; esac
trap 'rm -rf -- "$stage"' EXIT
chmod 755 "$stage"
base64 -d <<'DND_NEWS_INPUT' | tar -xz -C "$stage"
''' + encoded + '''
DND_NEWS_INPUT
if [ ! -d /var/lib/dndtools/news-ops ]; then
  install -d -o 10001 -g 10001 -m 700 /var/lib/dndtools/news-ops
fi
cd /opt/dndtools
docker compose run --rm --no-deps -T -v "$stage:/news-input:ro" -v /var/lib/dndtools/news-ops:/news-backups app ''' + shlex.join(command) + '\n'
        subprocess.run(['ssh', '-i', str(args.identity_file), '-o', 'BatchMode=yes',
                        '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=8',
                        # Send LF bytes unchanged when the operator runs Windows.
                        args.ssh_target, 'bash', '-s'], input=script.encode('utf-8'), check=True)


if __name__ == '__main__':
    main()
