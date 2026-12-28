from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'dndtools'))
from spell_workflow.checks import validate_candidate  # noqa: E402
from spell_translations.publication import manifest  # noqa: E402
from spell_translations.prepare import field_anchors  # noqa: E402


class SemanticGuardTests(unittest.TestCase):
    def test_regressions_rejected_by_new_guard(self):
        cases = [
            ('The target cannot move for 1 round.', 'O alvo pode se mover por 1 rodada.'),
            ('Gain +2 caster level and +1 save DC.', 'Receba +1 no nível de conjurador e +2 na CD.'),
            ('Deals 1d6 fire damage.', 'Causa 1d6 de dano de frio.'),
            ('Make a ranged touch attack for 1d3 electricity damage.',
             'Faça um ataque corpo a corpo que causa 1d3 de dano elétrico.'),
        ]
        for en, pt in cases:
            with self.subTest(en=en), self.assertRaises(ValueError):
                validate_candidate({'description': en}, {'description': pt})

    def test_valid_damage_and_conversion(self):
        validate_candidate({'description': 'Deals 1d6 fire damage.', 'range': 'Close (25 ft. + 5 ft./2 levels)'},
                           {'description': 'Causa 1d6 de dano de fogo.', 'range': 'Curto (7,5 m + 1,5 m/2 níveis)'})

    def test_missing_field_and_changed_die(self):
        with self.assertRaises(ValueError):
            validate_candidate({'description': 'Deals 1d6 fire damage.'}, {})
        with self.assertRaises(ValueError):
            validate_candidate({'description': 'Deals 1d6 fire damage.'}, {'description': 'Causa 2d6 de dano de fogo.'})

    def test_draft_cannot_become_publication_manifest(self):
        with self.assertRaises(ValueError):
            manifest({'payload': {'name': 'Draft'}}, {}, {'approved': False})

    def test_preparation_does_not_invent_field_comparison(self):
        entry = {'payload': {'name': 'Nome'}, 'source_file_digest': '0' * 64,
                 'printed_page': 1, 'pdf_page': 1}
        original = {'source': {'name': 'Name'}}
        self.assertEqual(field_anchors(entry, original, {})['name']['comparison'], 'pending')
        with self.assertRaises(ValueError):
            field_anchors(entry, original, {'name': {'comparison': 'match'}})

    def test_existing_and_protected_records_cannot_become_manifest(self):
        for packet in [{'id': 2930}, {'id': 1, 'snapshot': {'translation': {'payload': {}}}}]:
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                manifest(packet, {}, {})


if __name__ == '__main__':
    unittest.main()
