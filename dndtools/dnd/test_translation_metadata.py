from django.conf import settings
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from dnd.editorial import approve, serialize_form, source_digest, translatable_fields, translation_form
from dnd.models import (DndEdition, EditorialProposal, Monster, MonsterType,
                        PublishedTranslation, Rulebook, Spell, SpellSchool)


class TranslationMetadataTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(settings.ADMINS[0][0], settings.ADMINS[0][1], 'test-only-password')
        edition = DndEdition.objects.create(name='Test 3.5', slug='test-35', system='DnD 3.5', core=True)
        cls.book = Rulebook.objects.create(name='Source', slug='source', abbr='SRC', dnd_edition=edition)
        school = SpellSchool.objects.create(name='Abjuration', slug='abjuration')
        cls.spell = Spell.objects.create(name='Test spell', slug='test-spell', rulebook=cls.book,
                                        school=school, description='Original description.', page=101,
                                        verbal_component=False, somatic_component=False, material_component=False,
                                        arcane_focus_component=False, divine_focus_component=False,
                                        xp_component=False, meta_breath_component=False, true_name_component=False)

    def publish(self, obj, **extra):
        payload = {k: 'Tradução de ' + str(v) for k, v in translatable_fields(obj).items()}
        payload.update(extra)
        return PublishedTranslation.objects.create(resource=obj._meta.object_name, target_pk=obj.pk,
            locale='pt-br', payload=payload, source_digest=source_digest(obj, translation=True),
            author=self.owner, reviewer=self.owner)

    def proposal(self, obj, payload):
        return EditorialProposal.objects.create(resource=obj._meta.object_name, target_pk=obj.pk,
            action='translate', locale='pt-br', payload=payload,
            source_digest=source_digest(obj, translation=True), author=self.owner,
            source_reference='Test source, translated edition p. 204')

    def test_form_submission_and_approval_keep_translated_page(self):
        row = self.publish(self.spell, page=204)
        self.client.force_login(self.owner)
        url = reverse('editorial_translate', args=('Spell', self.spell.pk))
        response = self.client.get(url)
        self.assertEqual(response.context['form']['page'].value(), 204)
        data = dict(row.payload, description='Descrição corrigida.', source_reference='Fonte p. 204')
        self.assertEqual(self.client.post(url, data).status_code, 302)
        proposal = EditorialProposal.objects.get()
        self.assertEqual(proposal.payload['page'], 204)
        approve(proposal, self.owner)
        row.refresh_from_db()
        self.assertEqual(row.payload['page'], 204)
        self.assertEqual(row.payload['description'], 'Descrição corrigida.')
        self.spell.refresh_from_db()
        self.assertEqual(self.spell.page, 101)

    def test_pending_legacy_proposal_without_metadata_keeps_latest_page(self):
        row = self.publish(self.spell, page=204)
        payload = {k: v for k, v in row.payload.items() if k != 'page'}
        proposal = self.proposal(self.spell, payload)
        row.payload['page'] = 205
        row.save(update_fields=['payload'])
        approve(proposal, self.owner)
        row.refresh_from_db()
        self.assertEqual(row.payload['page'], 205)

    def test_explicit_page_correction_and_removal(self):
        row = self.publish(self.spell, page=204)
        for submitted, expected in [('206', 206), ('', None)]:
            payload = dict(row.payload, page=submitted)
            approve(self.proposal(self.spell, payload), self.owner)
            row.refresh_from_db()
            self.assertEqual(row.payload['page'], expected)

    def test_invalid_page_and_missing_required_translation_rejected(self):
        row = self.publish(self.spell, page=204)
        self.assertFalse(translation_form(self.spell)(dict(row.payload, page=-1)).is_valid())
        payload = dict(row.payload)
        payload.pop('description')
        self.assertFalse(translation_form(self.spell)(payload).is_valid())

    def test_translated_attack_with_empty_original_survives_approval(self):
        monster_type = MonsterType.objects.create(name='Test type', slug='test-type')
        monster = Monster.objects.create(rulebook=self.book, name='Test monster', slug='test-monster',
            type=monster_type, hit_dice='1d8 (4 hp)', initiative=0, armor_class='10', base_attack=0,
            grapple=0, attack='Claw +0 (1d4)', full_attack='Claw +0 (1d4)', space=5, reach=5,
            fort_save=0, reflex_save=0, will_save=0, str=10, dex=10, con=10, int=10, wis=10,
            cha=10, challenge_rating=1, special_attacks='')
        row = self.publish(monster, special_attacks='Ataque furtivo +2d6')
        self.assertIn('special_attacks', translation_form(monster).base_fields)
        payload = {k: v for k, v in row.payload.items() if k != 'special_attacks'}
        approve(self.proposal(monster, payload), self.owner)
        row.refresh_from_db()
        self.assertEqual(row.payload['special_attacks'], 'Ataque furtivo +2d6')

    def test_unknown_keys_are_not_preserved(self):
        row = self.publish(self.spell, page=204, slug='untrusted', unknown='untrusted')
        form = translation_form(self.spell)(row.payload)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertNotIn('slug', serialize_form(form))
        self.assertNotIn('unknown', serialize_form(form))
