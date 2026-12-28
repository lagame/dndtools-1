"""Run the regular CI scenarios on the guarded, disposable local QA database.

Spell workflow tests run separately with spell_translation_qa_settings, which
enables their reservation policy. Production settings are never modified.
"""
from spell_translation_qa_settings import *  # noqa: F403

SPELL_TRANSLATION_WORKFLOW_ENABLED = False
