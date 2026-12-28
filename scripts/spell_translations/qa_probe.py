"""Run only with the disposable QA settings; no production configuration accepted."""
import os

if os.environ.get('DJANGO_SETTINGS_MODULE') != 'spell_translation_qa_settings':
    raise SystemExit('Disposable QA settings required')

import django  # noqa: E402
django.setup()

from django.db import connection  # noqa: E402
from django.db.migrations.executor import MigrationExecutor  # noqa: E402
from django.test.runner import DiscoverRunner  # noqa: E402
from unittest.mock import patch  # noqa: E402

table = 'spell_workflow_translationworkitem'
for target, present in [('0001_initial', True), (None, False), ('0001_initial', True)]:
    executor = MigrationExecutor(connection)
    executor.migrate([('spell_workflow', target)])
    assert (table in connection.introspection.table_names()) is present
print('[Codex] Migration upgrade-downgrade-upgrade verified on disposable MySQL')

# The real public-path regression test must fail with the guard removed.
with patch('spell_workflow.service.guard_approval'), patch('spell_workflow.service.record_publication'):
    failures = DiscoverRunner(verbosity=1, interactive=False).run_tests([
        'spell_workflow.tests.ApprovalTests.test_canonical_approval_rejects_unclaimed_translation'])
if failures != 1:
    raise SystemExit('Fault probe did not detect the missing guard')
print('[Codex] Expected regression failure detected; fault probe passed')
