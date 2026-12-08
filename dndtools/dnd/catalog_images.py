# -*- coding: utf-8 -*-
"""Shared catalog portrait helpers: original-art archive and display preference."""
import os
import shutil
from pathlib import PurePosixPath
from urllib import parse as urlparse

from django.db import transaction
from PIL import Image

import dndproject.settings

PREFER_ORIGINAL_COOKIE = 'dnd_prefer_original_art'


def prefer_original_art(request):
    return request.COOKIES.get(PREFER_ORIGINAL_COOKIE) == '1'


def catalog_image_url(image):
    """Return a public media URL when the file is present on disk."""
    if not image:
        return ''
    name = image.name.removeprefix('media/').lstrip('/')
    path = PurePosixPath(name)
    if not name or '..' in path.parts or not os.path.isfile(
            os.path.join(dndproject.settings.MEDIA_ROOT, *path.parts)):
        return ''
    return dndproject.settings.MEDIA_URL + urlparse.quote(path.as_posix())


def preferred_catalog_image_url(obj, prefer_original=False):
    """Pick improved art by default; fall back to original when preferred/available."""
    image = getattr(obj, 'image', None)
    original = getattr(obj, 'image_original', None)
    if prefer_original:
        url = catalog_image_url(original)
        if url:
            return url
    url = catalog_image_url(image)
    if url:
        return url
    return catalog_image_url(original)


def _subdir_for(instance):
    model = instance.__class__.__name__
    if model == 'Monster':
        return 'monster'
    if model == 'Race':
        return 'race'
    if model == 'CharacterClass':
        return 'character_class'
    raise ValueError('Unsupported catalog portrait model: %s' % model)


def _previous_image_path(instance):
    if not instance.pk:
        return None, None
    previous = type(instance).objects.filter(pk=instance.pk).only(
        'image', 'image_original').first()
    if not previous or not previous.image:
        return None, previous
    try:
        source = previous.image.path
    except (NotImplementedError, ValueError):
        return None, previous
    if not source or not os.path.isfile(source):
        return None, previous
    return source, previous


def _archive_current_image(instance):
    """Copy the committed image into image_original before a replace overwrites it."""
    if getattr(instance, 'image_original', None):
        return False
    source, previous = _previous_image_path(instance)
    if previous is None:
        return False
    if not source or previous.image_original:
        return False
    relative = '%s/%d_original.jpg' % (_subdir_for(instance), instance.pk)
    destination = os.path.join(dndproject.settings.MEDIA_ROOT, *PurePosixPath(relative).parts)
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    if os.path.abspath(source) != os.path.abspath(destination):
        shutil.copy2(source, destination)
    instance.image_original.name = relative
    return True


def _free_replaced_image_path(instance):
    """Remove the previous file so upload_to can reuse monster/N.jpg without a suffix."""
    source, _previous = _previous_image_path(instance)
    if source and os.path.isfile(source):
        os.remove(source)


# Display portraits may be large enough for the catalog lightbox; list/CSS still
# constrain the inline thumbnail. Book originals are archived without downscaling.
DISPLAY_IMAGE_MAX_SIZE = (1600, 1600)


def _resize_field(image_field, max_size=DISPLAY_IMAGE_MAX_SIZE):
    if not image_field:
        return
    filename = image_field.path
    with Image.open(filename) as image:
        if image.size[0] <= max_size[0] and image.size[1] <= max_size[1]:
            # Still normalize to JPEG when the upload path expects it.
            if filename.lower().endswith(('.jpg', '.jpeg')):
                image.save(filename)
            return
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        image.save(filename)


def save_with_catalog_portrait(
        instance, model_save, *args, max_size=DISPLAY_IMAGE_MAX_SIZE, **kwargs):
    """
    Persist image/image_original with first-replace archival.

    Improved display art is capped at DISPLAY_IMAGE_MAX_SIZE so lightbox can use
    near-viewport media. image_original is kept at full source resolution.
    """
    resize_image = bool(instance.image and not instance.image._committed)
    pending_image = (
        instance.image
        if instance.image and not instance.pk and not instance.image._committed
        else None)
    archive_original = False
    if resize_image and instance.pk:
        archive_original = _archive_current_image(instance)
        _free_replaced_image_path(instance)

    with transaction.atomic():
        if pending_image:
            instance.image = None
        model_save(instance, *args, **kwargs)
        update_fields = []
        if pending_image:
            instance.image = pending_image
            update_fields.append('image')
        if archive_original:
            update_fields.append('image_original')
        if update_fields:
            model_save(instance, update_fields=update_fields)
        if resize_image:
            _resize_field(instance.image, max_size=max_size)
        # Intentionally do not downscale image_original uploads.
