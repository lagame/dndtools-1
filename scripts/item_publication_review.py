"""Bind an explicit editorial review to an exact item publication packet."""
import hashlib
import json


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode('utf-8')).hexdigest()


def require_review(packet, review):
    """Validate freshness, identity and coverage; never manufacture a review."""
    if review.get('decision') != 'approved':
        raise ValueError('Final packet has not been approved.')
    author = str(packet.get('author', '')).strip()
    reviewer = str(review.get('reviewer', '')).strip()
    if not author or not reviewer or author.casefold() == reviewer.casefold():
        raise ValueError('A distinct, identified reviewer is required.')
    if review.get('packet_sha256') != digest(packet):
        raise ValueError('Packet changed after review; a new review is required.')
    items = packet['items']
    ids = [int(key) for key in items] if isinstance(items, dict) else [int(row['id']) for row in items]
    if not ids or min(ids) <= 0:
        raise ValueError('A non-empty packet with positive item IDs is required.')
    reviewed = review.get('item_ids', [])
    if len(ids) != len(set(ids)) or len(reviewed) != len(set(reviewed)) or sorted(ids) != sorted(reviewed):
        raise ValueError('Review does not cover exactly the packet items.')
    if not review.get('reviewed_at') or not review.get('evidence'):
        raise ValueError('Review time and evidence are required.')
    return True
