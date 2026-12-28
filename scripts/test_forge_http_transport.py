"""Exercise the real default Gunicorn request-line limit in the existing QA container.

Run: docker exec dnd-tools-pr73-browser python /workspace/scripts/test_forge_http_transport.py
No database writes; starts and stops one loopback-only process in this container.
"""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def main():
    if (os.environ.get('DND_SPELL_QA') != '1' or os.environ.get('DND_DB_HOST') != 'spell-db'
            or os.environ.get('DND_DB_NAME') != 'spell_workflow_qa'):
        raise SystemExit('Refusing a non-disposable environment.')
    root = Path(__file__).resolve().parents[1]
    with socket.socket() as listener, tempfile.TemporaryFile() as log:
        listener.bind(('127.0.0.1', 0))
        listener.listen()
        port = listener.getsockname()[1]
        process = subprocess.Popen(
            [sys.executable, '-m', 'gunicorn', 'dndproject.wsgi:application', '--workers', '1',
             '--bind', f'fd://{listener.fileno()}'], cwd=root / 'dndtools',
            pass_fds=(listener.fileno(),), stdout=log, stderr=log)
        base = f'http://127.0.0.1:{port}/tools/forge/'

        def request(query='', fields=None):
            body = urlencode(fields, doseq=True).encode() if fields is not None else None
            req = Request(base + query, data=body,
                          headers={'Content-Type': 'application/x-www-form-urlencoded'} if body else {})
            try:
                response = urlopen(req, timeout=10)
            except HTTPError as error:
                response = error
            with response:
                return response.status, response.headers, response.read()

        try:
            for attempt in range(30):
                if process.poll() is not None:
                    raise AssertionError('Gunicorn exited before the test.')
                try:
                    assert request('?equipment=longsword')[0] == 200
                    break
                except (URLError, TimeoutError):
                    time.sleep(.1)
            else:
                raise AssertionError('Gunicorn did not become ready.')
            description = 'Descrição ' + 'á' * 1800
            fields = {'equipment': 'longsword', 'enhancement': '1', 'name': 'Private <script>',
                      'description': description, 'export': 'json'}
            status, headers, body = request(fields=fields)
            assert status == 200, status
            assert json.loads(body)['custom']['description'] == description
            assert 'no-store' in headers['Cache-Control']
            assert headers['Referrer-Policy'] == 'no-referrer'
            # A too-long request line is still rejected by Gunicorn's default.
            long_get, _, _ = request('?' + urlencode(fields))
            assert long_get == 400, long_get
            for key in ('saved_id', 'saved_revision'):
                malformed = dict(fields, saved_id='1', saved_revision='1')
                malformed[key] = '9' * 5000
                assert request(fields=malformed)[0] == 400
            fields.pop('export')
            handoff = {'forge_query': urlencode(fields), 'saved_id': '123', 'saved_revision': '4'}
            assert request(fields=handoff)[0] == 200
            print(json.dumps({'server': 'Gunicorn default limits', 'private_post': 'passed',
                              'body_bytes': len(urlencode(fields).encode()),
                              'long_get_status': long_get, 'oversized_ids_status': 400,
                              'my_dnd_handoff': 'passed'}))
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == '__main__':
    main()
