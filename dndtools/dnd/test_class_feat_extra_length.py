from django.test import SimpleTestCase
from dnd.editorial import translation_form
from dnd.models import CharacterClassVariantRequiresFeat


class ClassFeatExtraLengthTests(SimpleTestCase):
    def test_full_requirement_and_boundary(self):
        obj = CharacterClassVariantRequiresFeat(extra='Mark of Passage--dimension leap')
        form_class = translation_form(obj)
        for value in ('Marca da Passagem — salto dimensional', 'x' * 255):
            form = form_class({'extra': value})
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.cleaned_data['extra'], value)
            field = obj._meta.get_field('extra')
            self.assertEqual(field.clean(value, obj), value)
        form = form_class({'extra': 'x' * 256})
        self.assertFalse(form.is_valid())
        self.assertIn('extra', form.errors)
