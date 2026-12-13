"""Decode news uploads and store a bounded, metadata-free display image."""

from io import BytesIO
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.utils.translation import gettext_lazy as _


def prepare_news_image(upload):
    if upload.size > 8 * 1024 * 1024:
        raise ValidationError(_('Choose an image smaller than 8 MiB.'))
    try:
        upload.seek(0)
        with Image.open(upload) as image:
            if image.format not in ('JPEG', 'PNG', 'WEBP') or getattr(image, 'n_frames', 1) != 1:
                raise ValidationError(_('Choose a static JPEG, PNG or WebP image.'))
            if image.width * image.height > 20_000_000:
                raise ValidationError(_('Choose an image with at most 20 million pixels.'))
            image.load()
            image = ImageOps.exif_transpose(image)
            image = image.convert('RGBA' if 'A' in image.getbands() or 'transparency' in image.info else 'RGB')
            for bounds in ((960, 640), (800, 534), (640, 427), (480, 320)):
                image.thumbnail(bounds, Image.Resampling.LANCZOS)
                for quality in (80, 65, 50):
                    output = BytesIO()
                    image.save(output, format='WEBP', quality=quality, method=4)
                    if output.tell() <= 128 * 1024:
                        result = ContentFile(output.getvalue(), name=uuid4().hex + '.webp')
                        result._news_prepared = True
                        return result
            raise ValidationError(_('This image could not be reduced to 128 KiB. Choose another image.'))
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as error:
        raise ValidationError(_('This file could not be decoded as an image.')) from error
    finally:
        upload.seek(0)


def delete_unused_news_image(name):
    """Only managed news thumbnails may be removed; never catalog artwork."""
    import re
    from dnd.models import NewsEntry
    if (re.fullmatch(r'news/\d{4}/\d{2}/[a-f0-9]{32}(?:_[A-Za-z0-9]+)?\.webp', name or '')
            and not NewsEntry.objects.filter(featured_image=name).exists()):
        NewsEntry._meta.get_field('featured_image').storage.delete(name)
