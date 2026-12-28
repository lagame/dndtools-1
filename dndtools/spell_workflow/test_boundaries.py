"""Missing-only policy and dependency changes, using fictional MySQL records."""
from django.core.exceptions import ValidationError
from django.test import TestCase

from dnd.editorial import approve, source_digest
from dnd.models import CharacterClass, Domain, PublishedTranslation, SpellClassLevel, SpellDomainLevel
from . import service
from .models import TranslationWorkItem
from .tests import Fixture


class BoundaryTests(Fixture, TestCase):
    def translated(self, obj, payload, digest=None):
        return PublishedTranslation.objects.create(resource=obj._meta.object_name, target_pk=obj.pk,
            locale='pt-br', payload=payload, source_digest=digest or source_digest(obj, translation=True),
            author=self.actor, reviewer=self.actor)

    def test_existing_translation_never_enters_lane(self):
        for payload, digest in [({'name': 'Existing'}, None), (self.payload, 'stale'), ({}, None)]:
            with self.subTest(payload=payload, digest=digest):
                row = self.translated(self.spell, payload, digest)
                with self.assertRaises(ValidationError):
                    service.reserve(self.spell.pk, self.actor)
                row.refresh_from_db()
                self.assertEqual(row.payload, payload)
                self.assertFalse(TranslationWorkItem.objects.exists())
                row.delete()

    def test_protected_id_without_translation_is_still_excluded(self):
        for pk in sorted(service.PROTECTED_IDS):
            with self.subTest(pk=pk):
                type(self.spell).objects.filter(pk=self.spell.pk).update(id=pk)
                self.spell.pk = pk
                with self.assertRaises(ValidationError):
                    service.reserve(pk, self.actor)
                self.assertFalse(TranslationWorkItem.objects.exists())

    def relation(self, kind):
        if kind == 'class':
            parent, _ = CharacterClass.objects.get_or_create(name='QA Class', slug='qa-class', prestige=False)
            return SpellClassLevel.objects.create(spell=self.spell, character_class=parent,
                                                   level=1, extra='Only initiates')
        parent, _ = Domain.objects.get_or_create(name='QA Domain', slug='qa-domain')
        return SpellDomainLevel.objects.create(spell=self.spell, domain=parent,
                                               level=1, extra='Only initiates')

    def test_class_and_domain_translation_changes_invalidate_approval(self):
        for kind in ('class', 'domain'):
            for mutation in ('payload', 'digest', 'create', 'delete', 'recreate'):
                with self.subTest(kind=kind, mutation=mutation):
                    relation = self.relation(kind)
                    row = None if mutation == 'create' else self.translated(relation, {'extra': 'Somente iniciados'})
                    claim = self.prepare()
                    if mutation == 'create':
                        row = self.translated(relation, {'extra': 'Somente iniciados'})
                    elif mutation == 'delete':
                        row.delete()
                    elif mutation == 'recreate':
                        row.delete()
                        row = self.translated(relation, {'extra': 'Somente iniciados'})
                    else:
                        setattr(row, 'payload' if mutation == 'payload' else 'source_digest',
                                {'extra': 'Qualquer personagem'} if mutation == 'payload' else 'changed')
                        row.save()
                    proposal = self.proposal()
                    with self.assertRaises(ValidationError):
                        approve(proposal, self.actor, work_claim=claim)
                    self.assertFalse(PublishedTranslation.objects.filter(resource='Spell').exists())
                    proposal.refresh_from_db()
                    self.assertEqual(proposal.status, 'pending')
                    self.assertEqual(TranslationWorkItem.objects.get().state, 'reviewed')
                    proposal.delete()
                    TranslationWorkItem.objects.all().delete()
                    PublishedTranslation.objects.filter(resource=relation._meta.object_name).delete()
                    relation.delete()
