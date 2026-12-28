"""Canonical owner-only, transactional publication of attributed editorial notes."""
import hashlib
import json
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from uuid import UUID

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import transaction

from dnd.editorial import model_for, owner, source_digest
from .models import ExpertNote, ExpertNoteOperation


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def safe_url(value, asset=False):
    if not isinstance(value, str) or any(c.isspace() for c in value) or '\\' in value:
        raise ValidationError('Invalid note URL.')
    if value.startswith('/') and not value.startswith('//'):
        parsed = urlsplit(value)
        if '%' in parsed.path or '..' in PurePosixPath(parsed.path).parts:
            raise ValidationError('Invalid asset path.')
        if asset and (not parsed.path.startswith(('/media/', '/static/')) or parsed.query or parsed.fragment):
            raise ValidationError('Use a locally served media asset.')
        return value
    if asset:
        raise ValidationError('Embedded media must be served locally.')
    URLValidator(schemes=['https'])(value)
    if urlsplit(value).username or urlsplit(value).password:
        raise ValidationError('Credentials are not allowed in note URLs.')
    return value


def validate_content(content):
    required = {'title', 'body', 'byline', 'kind', 'applied', 'sources', 'media', 'change'}
    if not isinstance(content, dict) or set(content) not in (required, required | {'summary'}):
        raise ValidationError('Invalid expert note fields.')
    if 'summary' in content and (not isinstance(content['summary'], str)
            or not content['summary'].strip() or len(content['summary']) > 320):
        raise ValidationError('Note summary must contain between 1 and 320 characters.')
    for key in ('title', 'byline', 'body'):
        if not isinstance(content[key], str) or not content[key].strip():
            raise ValidationError('Title, body and authorship are required.')
    if len(content['body']) > 20000 or len(content['title']) > 200 or len(content['byline']) > 200:
        raise ValidationError('Expert note is too long.')
    if content['kind'] not in ('context', 'official_erratum', 'independent_review', 'interpretation'):
        raise ValidationError('Unknown note type.')
    if not isinstance(content['sources'], list) or not content['sources']:
        raise ValidationError('At least one bibliographic source is required.')
    for source in content['sources']:
        if not isinstance(source, dict) or set(source) != {'label', 'url'} or not isinstance(source['label'], str) or not source['label'].strip():
            raise ValidationError('Invalid bibliographic source.')
        if source['url']:
            safe_url(source['url'])
    if not isinstance(content['media'], list) or len(content['media']) > 10:
        raise ValidationError('Invalid media list.')
    for item in content['media']:
        if (not isinstance(item, dict) or set(item) != {'kind', 'url', 'caption', 'alt', 'source'}
                or not all(isinstance(v, str) for v in item.values()) or not item['source'].strip()):
            raise ValidationError('Media needs a caption/alternative and attribution.')
        kind = item['kind']
        if kind == 'video_link':
            safe_url(item['url'])
        elif kind in ('image', 'video'):
            safe_url(item['url'], asset=True)
            allowed = ('.png', '.jpg', '.jpeg', '.webp', '.gif') if kind == 'image' else ('.mp4', '.webm', '.ogv')
            if PurePosixPath(item['url']).suffix.lower() not in allowed:
                raise ValidationError('Unsupported media type.')
            if kind == 'image' and not item['alt'].strip():
                raise ValidationError('Image alternative text required.')
        else:
            raise ValidationError('Unknown media type.')
    if content['kind'] in ('official_erratum', 'independent_review'):
        if (not isinstance(content['applied'], bool) or not isinstance(content['change'], dict)
                or set(content['change']) != {'before', 'after', 'reason'}
                or not all(isinstance(v, str) and v.strip() for v in content['change'].values())):
            raise ValidationError('Corrections require before, after, reason and application status.')
    elif content['applied'] is not None or content['change'] is not None:
        raise ValidationError('Context is not a catalog correction.')
    return content


@transaction.atomic
def save_note(actor, request):
    if not owner(actor):
        raise PermissionError('Editorial owner required.')
    operation_id = UUID(request['operation_id'])
    target = model_for(request['resource']).objects.select_for_update().get(pk=request['target_pk'])
    digest = fingerprint(request)
    previous = ExpertNoteOperation.objects.filter(pk=operation_id).first()
    if previous:
        if previous.request_digest != digest or previous.actor_id != actor.pk:
            raise ValidationError('Operation identity reused with different content.')
        return previous.after
    if request['source_digest'] != source_digest(target):
        raise ValidationError('Catalog source changed; review note references again.')
    if request.get('status') not in ('draft', 'published', 'withdrawn') or request.get('locale') not in ('pt-br', 'en'):
        raise ValidationError('Invalid note state or locale.')
    if not isinstance(request.get('actor'), str) or not request['actor'].strip() or len(request['actor']) > 64:
        raise ValidationError('Operational authorship required.')
    content = validate_content(request['content'])
    before = None
    if request.get('id') is not None:
        note = ExpertNote.objects.select_for_update().get(pk=request['id'], resource=request['resource'],
                                                       target_pk=target.pk, locale=request['locale'])
        if request.get('expected_revision') != note.revision:
            raise ValidationError('Expert note changed since review.')
        before = {'revision': note.revision, 'content': note.content, 'status': note.status,
                  'source_digest': note.source_digest}
        note.revision += 1
    else:
        if request.get('expected_revision') != 0:
            raise ValidationError('New note requires revision zero.')
        note = ExpertNote(resource=request['resource'], target_pk=target.pk, locale=request['locale'])
    note.content, note.status, note.source_digest = content, request['status'], request['source_digest']
    note.full_clean()
    note.save()
    after = {'id': note.pk, 'revision': note.revision, 'content': note.content,
             'status': note.status, 'source_digest': note.source_digest}
    ExpertNoteOperation.objects.create(id=operation_id, note=note, actor_id=actor.pk,
        actor=request['actor'], request_digest=digest, before=before, after=after)
    return after
