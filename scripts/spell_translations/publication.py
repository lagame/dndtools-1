"""Create a manifest only from a reviewed claim and a recorded editorial approval."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/catalog_translations'))
sys.path.insert(0, str(ROOT / 'dndtools'))
from validation import fingerprint, validate  # noqa: E402
from spell_workflow.policy import PROTECTED_IDS  # noqa: E402


def manifest(packet, reservation, approval):
    if packet.get('id') in PROTECTED_IDS or packet.get('snapshot', {}).get('translation') is not None:
        raise ValueError('Only missing, unprotected records may enter this publication lane')
    if (approval.get('approved') is not True or not approval.get('approved_by')
            or not approval.get('approval_reference')
            or approval.get('candidate_digest') != fingerprint(packet['payload'])):
        raise ValueError('Recorded editorial approval for this exact candidate is required')
    evidence = packet['evidence']
    if evidence.get('unresolved') != [] or evidence.get('review', {}).get('verdict') != 'pass':
        raise ValueError('Independent review or exception resolution is pending')
    review = evidence['review']
    if (review.get('candidate_digest') != fingerprint(packet['payload'])
            or review.get('source_digest') != fingerprint(packet['snapshot']['source'])
            or not review.get('translator_run') or not review.get('reviewer_run')
            or review['translator_run'] == review['reviewer_run']):
        raise ValueError('Review is not independently bound to this candidate and source')
    if reservation['snapshot'] != packet['snapshot']:
        raise ValueError('New reservation differs from reviewed source/target snapshot')
    validate(packet['source'], packet['payload'])
    if packet.get('printed_page') is None:
        if (packet.get('printed_page_label') != 'sem numeração'
                or type(packet.get('pdf_page')) is not int or packet['pdf_page'] < 1):
            raise ValueError('Unnumbered source requires an explicit label and PDF location')
        source_reference = packet['source_filename'] + ', sem numeração; PDF p. ' + str(packet['pdf_page'])
    else:
        source_reference = packet['source_filename'] + ', p. ' + str(packet['printed_page'])
    prior = reservation['snapshot']['translation']
    return {'operation': 'publish', 'batch_id': datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S-') + uuid.uuid4().hex[:12],
        'entries': [{'resource': 'Spell', 'id': packet['id'], 'source': packet['source'],
            'source_digest': reservation['snapshot']['source']['source_digest'],
            'target_fingerprint': fingerprint(prior), 'payload': packet['payload'],
            'work_claim': reservation['claim'],
            'source_reference': source_reference,
            'review_note': '[Codex] Independent review and editorial receipt: ' + approval['approval_reference']}]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    for name in ('packet', 'reservation', 'approval', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    result = manifest(*(json.loads(path.read_text(encoding='utf8'))
                        for path in (args.packet, args.reservation, args.approval)))
    with args.output.open('x', encoding='utf8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print('Manifest prepared; no publication requested.')
