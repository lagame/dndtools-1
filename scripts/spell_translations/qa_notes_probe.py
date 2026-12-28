"""Verify the notes schema cycle only in the disposable database."""
import os
if os.environ.get('DJANGO_SETTINGS_MODULE') != 'spell_translation_qa_settings':
    raise SystemExit('Disposable QA settings required')
import django  # noqa: E402
django.setup()
from django.db import connection  # noqa: E402
from django.db.migrations.executor import MigrationExecutor  # noqa: E402

tables = {'expert_notes_expertnote', 'expert_notes_expertnoteoperation'}
for target, present in [('0001_initial', True), (None, False), ('0001_initial', True)]:
    MigrationExecutor(connection).migrate([('expert_notes', target)])
    found = tables.intersection(connection.introspection.table_names())
    assert found == (tables if present else set())
print('[Codex] Expert notes upgrade-downgrade-upgrade verified on disposable MySQL')
