"""Send an exactly reviewed item packet through the transactional publisher.

No remote temporary file is shared. Dry-run is the default. The publication
template is also fingerprinted by the review. Receipts are never overwritten.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess

import item_publication_review
from item_publication_review import require_review


def remote_script(packet, review, template, *, commit=False):
    require_review(packet, review)
    if packet.get('publisher_sha256') != hashlib.sha256(template.encode('utf-8')).hexdigest():
        raise ValueError('Publisher changed after packet review.')
    encode = lambda value: base64.b64encode(json.dumps(value, ensure_ascii=False).encode()).decode()
    encoded_packet, encoded_review = encode(packet), encode(review)
    # Repeat the same gate in the receiving process, before the template runs.
    gate = Path(item_publication_review.__file__).read_text(encoding='utf-8')
    gate += "\nimport base64\nrequire_review(json.loads(base64.b64decode('%s')), json.loads(base64.b64decode('%s')))\n" % (encoded_packet, encoded_review)
    if '__DRY_RUN__' not in template or '__CHANGES__' not in template:
        raise ValueError('Unsupported publisher template.')
    return gate + '\n' + template.replace('__DRY_RUN__', str(not commit)).replace('__CHANGES__', encoded_packet)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('packet', 'review', 'template'):
        parser.add_argument(field, type=Path)
    parser.add_argument('--host', required=True)
    parser.add_argument('--identity', required=True, type=Path)
    parser.add_argument('--receipt', required=True, type=Path)
    parser.add_argument('--commit', action='store_true')
    args = parser.parse_args()
    script = remote_script(json.loads(args.packet.read_text(encoding='utf-8')),
                           json.loads(args.review.read_text(encoding='utf-8')),
                           args.template.read_text(encoding='utf-8'), commit=args.commit)
    command = ['ssh', '-i', str(args.identity), '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes',
               '-o', 'StrictHostKeyChecking=yes', args.host,
               'cd /opt/dndtools && docker compose -f compose.yaml -f compose.tunnel.yaml '
               '-f compose.forum.prod.yaml exec -T app python manage.py shell']
    # Reserve the result path before any remote action; preserve raw output on
    # failure so a network interruption is not mistaken for a rollback.
    with args.receipt.open('x', encoding='utf-8') as receipt:
        result = subprocess.run(command, input=script.encode('utf-8'), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
        output = result.stdout.decode('utf-8')
        if result.returncode or 'JSON_START\n' not in output:
            receipt.write(json.dumps({'status': 'unconfirmed', 'returncode': result.returncode,
                                     'stdout': output, 'stderr': result.stderr.decode('utf-8')}, ensure_ascii=False))
            raise SystemExit('Remote result unconfirmed. Inspect the receipt and database before retrying.')
        receipt.write(output.split('JSON_START\n', 1)[1])
    result = json.loads(args.receipt.read_text(encoding='utf-8'))
    expected = 'committed' if args.commit else 'dry_run_rolled_back'
    if result.get('status') != expected:
        raise SystemExit('Unexpected receipt status; inspect before proceeding.')
    print(json.dumps({'status': result['status'], 'items': len(result['journal']), 'receipt': str(args.receipt)}))


if __name__ == '__main__':
    main()
