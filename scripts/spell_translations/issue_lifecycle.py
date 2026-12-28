"""Reconcile editorial questions without treating reviewer silence as closure."""
from copy import deepcopy
import hashlib
import json


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode('utf8')).hexdigest()


def issue_id(spell_id, text):
    return f"Spell:{spell_id}:issue:{digest(text)[:20]}"


def reconcile(spell_id, original, blockers, events, payload, snapshot):
    """Return current questions plus a reproducible, evidence-linked history.

    Events are editorial attestations, not automatic semantic verification.
    An event applies only to its exact candidate and full local source snapshot.
    Inputs are never mutated. No event means no closure.
    """
    records = {issue_id(spell_id, text): {
        'id': issue_id(spell_id, text), 'original_text': text,
        'text': text, 'state': 'open', 'resolutions': [],
    } for text in original}
    stale = []
    seen = set()
    for event in events:
        if event['spell_id'] != spell_id:
            continue
        event_id = event['id']
        if event_id in seen:
            raise ValueError(f'Duplicate resolution event: {event_id}')
        seen.add(event_id)
        if not all(event.get(key) for key in ('actor', 'reason', 'evidence_references')):
            raise ValueError(f'Resolution without evidence or authorship: {event_id}')
        if (event.get('payload_sha256') != digest(payload)
                or event.get('snapshot_sha256') != digest(snapshot)):
            stale.append(event_id)
            continue
        key = event['issue_id']
        if key not in records:
            raise ValueError(f'Resolution references an unknown issue: {key}')
        record = records[key]
        if record['state'] != 'open':
            raise ValueError(f'Multiple resolutions of the same issue: {key}')
        remaining = event['remaining_issue']
        if remaining is not None and (not isinstance(remaining, str) or not remaining.strip()):
            raise ValueError(f'Invalid residual issue: {event_id}')
        record.update(text=remaining, state='partial' if remaining else 'resolved')
        record['resolutions'].append(deepcopy(event))
    for text in blockers:
        # A new reviewer finding cannot erase a different unresolved question.
        if not any(r['text'] == text for r in records.values()):
            key = issue_id(spell_id, text)
            if key in records:
                records[key].update(text=text, state='open', origin='reviewer_reopened')
            else:
                records[key] = {'id': key, 'original_text': text, 'text': text,
                                'state': 'open', 'resolutions': [], 'origin': 'reviewer'}
    return {
        'issues': list(dict.fromkeys(r['text'] for r in records.values() if r['text'])),
        'issue_records': list(records.values()),
        'stale_resolution_events': stale,
    }
