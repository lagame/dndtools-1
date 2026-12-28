from django.contrib.auth.models import User
from django.test import TestCase

from dnd.editorial import source_digest
from dnd.models import (CharacterClass, DndEdition, Feat, FeatSpecialFeatPrerequisite,
                        PublishedTranslation, Rulebook, SpecialFeatPrerequisite,
                        Spell, SpellClassLevel, SpellDescriptor, SpellSchool,
                        TextFeatPrerequisite)


class TranslationRelationshipValuesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('relationship-reviewer')
        edition = DndEdition.objects.create(name='Core', slug='core', core=True, system='DnD 3.5')
        cls.book = Rulebook.objects.create(name='Test Book', slug='test-book', dnd_edition=edition)

    def publish(self, obj, payload):
        return PublishedTranslation.objects.create(resource=obj._meta.object_name, target_pk=obj.pk,
            locale='pt-br', payload=payload, source_digest=source_digest(obj, translation=True),
            author=self.user, reviewer=self.user)

    def test_weapon_argument_is_translated_on_desktop_and_mobile(self):
        feat = Feat.objects.create(name='Weapon requirement', slug='weapon-requirement', rulebook=self.book)
        definition = SpecialFeatPrerequisite.objects.create(name='Special Weapon', print_format='Weapon: %s')
        req = FeatSpecialFeatPrerequisite.objects.create(feat=feat, special_feat_prerequisite=definition,
                                                        value_1='Greataxe')
        self.publish(req, {'value_1': 'Machado Grande'})
        for route in [feat.get_absolute_url(), feat.get_absolute_url_mobile()]:
            self.assertContains(self.client.get('/pt-br' + route, follow=True), 'Weapon: Machado Grande')
            self.assertContains(self.client.get(route, follow=True), 'Weapon: Greataxe')
        req.refresh_from_db()
        self.assertEqual(req.value_1, 'Greataxe')

    def test_text_requirement_uses_current_translation_on_desktop_and_mobile(self):
        feat = Feat.objects.create(name='Text requirement', slug='text-requirement', rulebook=self.book)
        req = TextFeatPrerequisite.objects.create(feat=feat, text='Two martial maneuvers')
        self.publish(req, {'text': 'Duas manobras marciais'})
        for route in [feat.get_absolute_url(), feat.get_absolute_url_mobile()]:
            pt = self.client.get('/pt-br' + route, follow=True)
            self.assertContains(pt, 'Duas manobras marciais')
            self.assertNotContains(pt, 'Two martial maneuvers')
            self.assertContains(self.client.get(route, follow=True), 'Two martial maneuvers')
        req.text = 'Three martial maneuvers'
        req.save()
        for route in [feat.get_absolute_url(), feat.get_absolute_url_mobile()]:
            pt = self.client.get('/pt-br' + route, follow=True)
            self.assertContains(pt, 'Three martial maneuvers')
            self.assertNotContains(pt, 'Duas manobras marciais')

    def test_stale_arguments_fall_back_and_both_numeric_values_remain(self):
        feat = Feat.objects.create(name='Numeric requirement', slug='numeric-requirement', rulebook=self.book)
        definition = SpecialFeatPrerequisite.objects.create(name='Skirmish', print_format='Skirmish +%sd6/+%s AC')
        req = FeatSpecialFeatPrerequisite.objects.create(feat=feat, special_feat_prerequisite=definition,
                                                        value_1='3', value_2='2')
        self.publish(req, {'value_1': '3', 'value_2': '2'})
        self.assertContains(self.client.get('/pt-br' + feat.get_absolute_url(), follow=True), 'Escaramuça +3d6/+2 na CA')
        req.value_1='4';req.save()
        self.assertContains(self.client.get('/pt-br' + feat.get_absolute_url(), follow=True), 'Escaramuça +4d6/+2 na CA')

    def test_spell_extra_and_descriptor_use_published_values_without_changing_level(self):
        school = SpellSchool.objects.create(name='Abjuration', slug='abjuration')
        spell = Spell.objects.create(name='Test spell', slug='test-spell', rulebook=self.book,
            school=school, description='Effect', verbal_component=False, somatic_component=False,
            material_component=False, arcane_focus_component=False, divine_focus_component=False,
            xp_component=False, meta_breath_component=False, true_name_component=False)
        character_class = CharacterClass.objects.create(name='Wizard', slug='wizard', prestige=False)
        link=SpellClassLevel.objects.create(spell=spell,character_class=character_class,level=3,extra='Arcane')
        desc=SpellDescriptor.objects.create(name='Cold',slug='cold');spell.descriptors.add(desc)
        self.publish(link,{'extra':'Arcana'});self.publish(desc,{'name':'Frio'})
        for route in [spell.get_absolute_url(),spell.get_absolute_url_mobile()]:
            pt=self.client.get('/pt-br'+route,follow=True)
            self.assertContains(pt,'Wizard 3')
            self.assertContains(pt,'(Arcana)')
            self.assertContains(pt,'Frio')
            en=self.client.get(route,follow=True)
            self.assertContains(en,'(Arcane)')
            self.assertContains(en,'Cold')
