from django.conf import settings
from django.contrib.auth.models import User
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase,override_settings
from django.utils import timezone

from dnd.editorial import approve,editable_form,source_digest
from dnd.models import DndEdition,EditorialProposal,PublishedTranslation,Rulebook,Spell,SpellDescriptor,SpellSchool


class EditorialSourcePreservationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner=User.objects.create_superuser(settings.ADMINS[0][0],settings.ADMINS[0][1])
        edition=DndEdition.objects.create(name='Core 3.5',slug='core-35',system='DnD 3.5',core=True)
        book=Rulebook.objects.create(name='Source',slug='source',abbr='SRC',dnd_edition=edition)
        school=SpellSchool.objects.create(name='Evocation',slug='evocation')
        cls.spell=Spell.objects.create(name='Existing rule',slug='existing-rule',rulebook=book,school=school,
            description='  A sourced rule with its original formatting.\n\n',area='',effect='',extra_components='',
            verbal_component=False,somatic_component=False,material_component=False,arcane_focus_component=False,
            divine_focus_component=False,xp_component=False,meta_breath_component=False,true_name_component=False)
        descriptor=SpellDescriptor.objects.create(name='Electricity',slug='electricity')
        cls.spell.descriptors.add(descriptor)
        cls.translation=PublishedTranslation.objects.create(resource='Spell',target_pk=cls.spell.pk,locale='pt-br',
            payload={'name':'Regra existente','description':'Texto aprovado em português.'},
            source_digest=source_digest(cls.spell,translation=True),author=cls.owner,reviewer=cls.owner)

    def snapshot(self):
        data={}
        for name in editable_form('Spell').base_fields:
            field=Spell._meta.get_field(name);value=field.value_from_object(self.spell)
            data[name]=[v.pk for v in value] if field.many_to_many else value
        return data

    def publish(self,payload):
        form=editable_form('Spell')(payload,instance=self.spell)
        self.assertTrue(form.is_valid(),form.errors)
        self.spell.refresh_from_db()
        proposal=EditorialProposal.objects.create(resource='Spell',action='correct',target_pk=self.spell.pk,
            payload=payload,source_digest=source_digest(self.spell),author=self.owner,source_reference='Source p. 182')
        approve(proposal,self.owner)
        self.spell.refresh_from_db()

    def test_page_edit_keeps_existing_text_empty_values_relations_and_translation(self):
        before=self.snapshot();translation_before=PublishedTranslation.objects.get(pk=self.translation.pk)
        self.publish(dict(before,page=182))
        self.assertEqual(self.snapshot(),dict(before,page=182))
        self.translation.refresh_from_db()
        self.assertEqual(self.translation.payload,translation_before.payload)
        self.assertEqual(self.translation.source_digest,source_digest(self.spell,translation=True))

    def test_intentional_rule_change_is_saved(self):
        self.publish(dict(self.snapshot(),description='A corrected source rule.',page=183))
        self.assertEqual(self.spell.description,'A corrected source rule.')
        self.assertNotEqual(self.translation.source_digest,source_digest(self.spell,translation=True))

    def test_intentional_clear_of_a_nonempty_optional_field_is_saved(self):
        self.spell.effect='A gust of wind';self.spell.save()
        self.publish(dict(self.snapshot(),effect=''))
        self.assertIsNone(self.spell.effect)

    @override_settings(SPELL_TRANSLATION_WORKFLOW_ENABLED=True,
                       SPELL_TRANSLATION_COORDINATION_ACK=('magias','catalogo'))
    def test_page_correction_respects_an_existing_translation_claim(self):
        from spell_workflow.models import TranslationWorkItem
        TranslationWorkItem.objects.create(resource='Spell',target_pk=self.spell.pk,lane='translation',
            expires_at=timezone.now()+timedelta(hours=1),state='reserved')
        with self.assertRaisesMessage(ValidationError,'Release the translation claim'):
            self.publish(dict(self.snapshot(),page=182))
        self.spell.refresh_from_db()
        self.assertIsNone(self.spell.page)
