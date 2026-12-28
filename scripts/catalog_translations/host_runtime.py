"""Fixed SSH-side controller. Translation text is JSON data, never executable code."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def django(data):
    program = "import os\nos.environ.setdefault('DJANGO_SETTINGS_MODULE','dndproject.settings')\nimport django\ndjango.setup()\n"
    program += VALIDATION_SOURCE + '\n' + DJANGO_SOURCE
    program += '\nprint("CATALOG_RESULT="+json.dumps(main(json.loads(' + repr(json.dumps(data, ensure_ascii=False)) + ')),ensure_ascii=False))\n'
    result = subprocess.run(['docker', 'compose', 'exec', '-T', 'app', 'python', '-'],
                            cwd='/opt/dndtools', input=program, text=True, encoding='utf-8',
                            capture_output=True, timeout=600)
    if result.returncode:
        raise RuntimeError('Django recusou o lote: ' + (result.stderr + result.stdout)[-1800:])
    marker = 'CATALOG_RESULT='
    if marker not in result.stdout:
        raise RuntimeError('Resposta do publicador ausente.')
    return json.loads(result.stdout.rsplit(marker, 1)[1])


def write_private(path, value):
    data = json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8')
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with gzip.open(temporary, 'wb') as stream:
            stream.write(data)
        os.chmod(temporary, 0o600)
        with gzip.open(temporary, 'rb') as verification:
            restored = verification.read()
            if (hashlib.sha256(restored).digest() != hashlib.sha256(data).digest()
                    or json.loads(restored) != json.loads(data)):
                raise RuntimeError('Backup read-back verification failed.')
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def main(data):
    if data['operation'] in ('inventory', 'report'):
        return django(data)
    batch_id = data['batch_id']
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}-[a-f0-9]{12}', batch_id):
        raise ValueError('Identificador de lote inválido.')
    root = Path('/srv/rvn-storage/backups/dndtools/catalog-translations')
    if not Path('/srv/rvn-storage/backups/dndtools').is_dir():
        raise RuntimeError('Volume de backups indisponível.')
    root.mkdir(mode=0o700, exist_ok=True)
    folder = root / batch_id
    if data['operation'] == 'restore':
        with gzip.open(folder / 'before.json.gz', 'rt', encoding='utf-8') as stream:
            before = json.load(stream)
        with gzip.open(folder / 'receipt.json.gz', 'rt', encoding='utf-8') as stream:
            receipt = json.load(stream)
        result = django({'operation': 'restore', 'before': before, 'receipt': receipt,
                         'work_claims': data.get('work_claims', {})})
        write_private(folder / 'restored.json.gz', result)
        return result
    if data['operation'] != 'publish':
        raise ValueError('Operação de host não permitida.')
    manifest_hash = hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()
    if (folder / 'manifest.json.gz').is_file():
        with gzip.open(folder / 'manifest.json.gz', 'rt', encoding='utf-8') as stream:
            prior = json.load(stream)
        if prior['manifest_hash'] != manifest_hash:
            raise RuntimeError('Identificador já utilizado para outro lote.')
        if (folder / 'receipt.json.gz').is_file():
            with gzip.open(folder / 'receipt.json.gz', 'rt', encoding='utf-8') as stream:
                return json.load(stream)
    else:
        if min(shutil.disk_usage(root).free, shutil.disk_usage('/').free) < 256 * 1024 ** 2:
            raise RuntimeError('Espaço insuficiente para uma publicação segura.')
        folder.mkdir(mode=0o700, exist_ok=True)
        try:
            before = django({'operation': 'preview', 'entries': data['entries']})
        except RuntimeError as error:
            result = {'status': 'rejected', 'error': str(error), 'records': []}
            write_private(folder / 'rejected.json.gz', result)
            return result
        write_private(folder / 'before.json.gz', before)
        write_private(folder / 'manifest.json.gz', {'manifest_hash': manifest_hash, 'request': data})
    # Replay after a lost response is idempotent in Django, including source/target guards.
    try:
        result = django(data)
    except RuntimeError as error:
        # A nonzero Django exit rolls back its atomic publication. SSH timeouts
        # remain exceptions so the operator retains the pending manifest.
        result = {'status': 'rejected', 'error': str(error), 'records': []}
        write_private(folder / 'rejected.json.gz', result)
        return result
    result['backup'] = str(folder)
    result['manifest_sha256'] = manifest_hash
    write_private(folder / 'receipt.json.gz', result)
    return result
