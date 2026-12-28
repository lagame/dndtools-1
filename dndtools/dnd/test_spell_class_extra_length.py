from django.test import SimpleTestCase
from dnd.editorial import translation_form
from dnd.models import SpellClassLevel


class SpellClassExtraLengthTests(SimpleTestCase):
    def test_full_maneuver_requirement_and_boundary(self):
        obj = SpellClassLevel(extra='Four Diamond Mind maneuvers')
        form_class = translation_form(obj)
        for value in ('Quatro manobras de Mente Diamantina', 'x' * 255):
            form = form_class({'extra': value})
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(obj._meta.get_field('extra').clean(value, obj), value)
        self.assertFalse(form_class({'extra': 'x' * 256}).is_valid())
