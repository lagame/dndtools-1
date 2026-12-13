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
import sys
import tarfile
from uuid import uuid4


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


def publish_local(files, command, backup):
    """Stage as the app user; copy private recovery files back as the operator."""
    backup.mkdir(mode=0o700, parents=True, exist_ok=True)
    backup.chmod(0o700)
    container = 'dndtools-news-' + uuid4().hex
    bootstrap = '''import base64,json,subprocess,sys
from pathlib import Path
data=json.load(sys.stdin)
root=Path('/tmp/dnd-news')
root.mkdir(mode=0o700)
recovery=root/'backups'
recovery.mkdir(mode=0o700)
for name,content in data['files'].items():
    path=root/name
    path.write_bytes(base64.b64decode(content))
    path.chmod(0o600)
command=data['command']
command[command.index('--file')+1]=str(root/'post.json')
if '--backup-dir' in command:
    command[command.index('--backup-dir')+1]=str(recovery)
sys.exit(subprocess.call(command))
'''
    payload = json.dumps({'files': {name: base64.b64encode(value).decode() for name, value in files.items()},
                          'command': command}).encode('utf-8')
    result = subprocess.run(['docker', 'compose', 'run', '--name', container, '--no-deps', '-T',
                             'app', 'python', '-c', bootstrap],
                            cwd=Path(__file__).resolve().parents[1], input=payload, stdout=subprocess.PIPE)
    if '--apply' in command:
        # docker cp (without --archive) gives the host copies to the operator.
        # Keep the stopped container if recovery copying fails after a database write.
        copied = subprocess.run(['docker', 'cp', container + ':/tmp/dnd-news/backups/.', str(backup)],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if copied.returncode:
            raise RuntimeError('Could not retrieve news backups. Container ' + container +
                               ' was retained; copy /tmp/dnd-news/backups before removing it.')
        if result.returncode == 0:
            published = json.loads(result.stdout)
            if published.get('backup'):
                name = Path(published['backup']).name
                published['backup'] = str(backup / name)
                receipt = backup / (name.removesuffix('.before.json') + '.receipt.json')
                receipt.write_text(json.dumps(published, ensure_ascii=False), encoding='utf-8')
                receipt.chmod(0o600)
                result.stdout = json.dumps(published, ensure_ascii=False).encode('utf-8') + b'\n'
    subprocess.run(['docker', 'rm', container], check=True, stdout=subprocess.PIPE)
    result.check_returncode()
    return result.stdout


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
        sys.stdout.buffer.write(publish_local(files, command, backup))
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
