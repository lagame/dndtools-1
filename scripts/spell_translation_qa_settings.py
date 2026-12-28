"""Disposable MySQL only. This module must never resolve production settings."""
import os
from django.core.exceptions import ImproperlyConfigured

expected = {'DND_SPELL_QA': '1', 'DND_DB_HOST': 'spell-db',
            'DND_DB_NAME': 'spell_workflow_qa', 'DND_DB_USER': 'root',
            'DND_DB_PASSWORD': 'fictional-qa-password', 'DND_SECRET_KEY': 'fictional-qa-secret'}
if any(os.environ.get(key) != value for key, value in expected.items()):
    raise ImproperlyConfigured('Refusing non-disposable spell workflow database.')

from dndproject.settings import *  # noqa: E402,F403

ADMINS = (('qa-editor', 'qa-editor@example.test'),)
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
EMAIL_HOST = 'invalid.example.test'
DEFAULT_FROM_EMAIL = 'qa@example.test'
SERVER_EMAIL = DEFAULT_FROM_EMAIL
EDITORIAL_NOTIFY_EMAIL = 'qa@example.test'
DATABASES['default']['TEST'] = {'NAME': 'test_spell_workflow_qa'}  # noqa: F405
SPELL_TRANSLATION_WORKFLOW_ENABLED = True
SPELL_TRANSLATION_COORDINATION_ACK = ('magias', 'catalogo')
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
