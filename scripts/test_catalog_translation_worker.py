import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfoNotFoundError

sys.path.insert(0, str(Path(__file__).parent / 'catalog_translations'))
from validation import validate, fingerprint
from runner import schema
import runner
import host_runtime
import json


class CatalogTranslationValidationTests(unittest.TestCase):
    def test_preserves_mechanics_and_tactical_metric_conversion(self):
        validate({'description': 'Range 30 ft.; deals 2d6+3 damage; +2 AC.'},
                 {'description': 'Alcance 9 m; causa 2d6+3 de dano; +2 CA.'})

    def test_negative_bonus_cannot_turn_positive(self):
        with self.assertRaises(ValueError):
            validate({'effect': 'Ref -2'}, {'effect': 'Ref +2'})

    def test_spaces_after_penalty_sign_do_not_change_value(self):
        validate({'effect': 'A - 5 penalty; Table 8-10.'},
                 {'effect': 'Penalidade de -5; Tabela 8-10.'})
        with self.assertRaises(ValueError):
            validate({'effect': 'A - 5 penalty'}, {'effect': 'Penalidade de +5'})

    def test_spaced_range_separator_is_not_a_negative_endpoint(self):
        validate({'effect': 'Roll 1 - 6 on the table.'},
                 {'effect': 'Role de 1 a 6 na tabela.'})
        with self.assertRaises(ValueError):
            validate({'effect': 'Roll 1 - 6 on the table.'},
                     {'effect': 'Role de 1 a 5 na tabela.'})

    def test_textile_link_sentence_punctuation_is_not_part_of_route(self):
        validate({'body': 'See "Sunder":/rules/sunder--35/, then attack.'},
                 {'body': 'Veja "Separar":/pt-br/rules/sunder--35/; depois ataque.'})
        with self.assertRaises(ValueError):
            validate({'body': 'See "Sunder":/rules/sunder--35/.'},
                     {'body': 'Veja "Separar":/rules/sunder--36/.'})

    def test_square_and_cubic_feet_preserved_without_linear_conversion(self):
        for original, translated in [('200 sq. ft./level', '200 pés quadrados/nível'),
                                      ('10 cu. ft./level', '10 pés cúbicos/nível')]:
            validate({'area': original}, {'area': translated})
        with self.assertRaises(ValueError):
            validate({'area': '200 sq. ft./level'}, {'area': '60 m/nível'})
        with self.assertRaises(ValueError):
            validate({'area': '10 cu. ft./level'}, {'area': '10 pés quadrados/nível'})

    def test_portuguese_weight_units_preserve_or_convert_weight(self):
        validate({'body': '45 pounds'}, {'body': '45 libras'})
        validate({'body': '500 pounds'}, {'body': '250 quilogramas'})
        with self.assertRaises(ValueError):
            validate({'body': '45 pounds'}, {'body': '45 kg'})

    def test_swapping_dice_is_rejected(self):
        with self.assertRaises(ValueError):
            validate({'effect': '1d6'}, {'effect': '6d1'})

    def test_thousands_and_decimal_localization(self):
        validate({'price': '2,000 gp and 1.5 lb.'}, {'price': '2.000 po e 0,75 kg.'})

    def test_exact_internal_links_can_gain_language_prefix(self):
        validate({'description': 'See "Wizard":/classes/wizard--1/.'},
                 {'description': 'Veja "Mago":/pt-br/classes/wizard--1/.'})

    def test_invented_link_is_rejected(self):
        with self.assertRaises(ValueError):
            validate({'description': 'See https://example.test/a'}, {'description': 'Veja https://example.test/b'})

    def test_table_row_loss_is_rejected(self):
        with self.assertRaises(ValueError):
            validate({'body': '|one|two|\n|three|four|'}, {'body': '|um|dois|'})

    def test_advancement_cell_cannot_be_wrapped_outside_the_table(self):
        source = '|_. Level |_. BAB |_. Spells |\n| 1st | +0 | 3 |\n| 2nd | +1 | 4 |\n'
        translated = '|_. Nível |_. BBA |_. Magias |\n| 1º | +0 | 3 |\n| 2º | +1 | 4 |\n'
        validate({'advancement': source}, {'advancement': translated})
        with self.assertRaisesRegex(ValueError, 'colunas'):
            validate({'advancement': source}, {'advancement': translated.replace('| 1º | +0 | 3 |', '| 1º | +0 |\n3 |')})

    def test_untranslated_english_prose_is_rejected(self):
        original = 'The wizard and the warrior can use this book with the other characters in the party. ' * 3
        with self.assertRaises(ValueError):
            validate({'description': original}, {'description': original})

    def test_alignment_codes_cannot_be_translated(self):
        with self.assertRaises(ValueError):
            validate({'alignment': 'CE'}, {'alignment': 'CM'})

    def test_missing_extra_empty_and_long_fields_are_rejected(self):
        for payload in ({}, {'name': ''}, {'name': 'Mago', 'extra': 'extra'}, {'name': 'Mago longo'}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                validate({'name': 'Wizard'}, payload, {'name': 4})

    def test_active_html_is_rejected(self):
        with self.assertRaises(ValueError):
            validate({'body': 'A book'}, {'body': '<script>alert(1)</script>'})

    def test_fingerprint_changes_on_manual_translation_edit(self):
        self.assertNotEqual(fingerprint({'payload': {'name': 'Mago'}}), fingerprint({'payload': {'name': 'Feiticeiro'}}))

    def test_schema_requires_exact_payload_fields(self):
        payload = schema({'name': 'Book', 'description': 'Text'})['properties']['translations']['items']['properties']['payload']
        self.assertFalse(payload['additionalProperties'])
        self.assertEqual(payload['required'], ['name', 'description'])

    def test_windows_without_iana_database_keeps_brasilia_time(self):
        with patch.object(runner, 'ZoneInfo', side_effect=ZoneInfoNotFoundError):
            zone = runner.brasilia_timezone()
        self.assertEqual(datetime(2026, 12, 15, tzinfo=zone).utcoffset(), timedelta(hours=-3))

    def test_invalid_historical_output_cannot_break_progress_report(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            batch = root / 'runs' / 'old-run' / 'batch'
            batch.mkdir(parents=True)
            (batch / 'source.json').write_text('{}', encoding='utf-8')
            (batch / 'translation.json').write_text('{', encoding='utf-8')
            ledger = {'Spell:1:digest': {'reason': 'Review', 'retry_after': '2026-12-21T00:00:00-03:00'}}
            with patch.object(runner, 'STATE', root):
                result = runner.progress_snapshot({'run_id': 'test', 'status': 'running'}, ledger)
            self.assertEqual(len(result['retained']), 1)
            self.assertEqual(result['retained'][0]['candidate'], {})

    def test_progress_report_bounds_ledger_without_losing_local_records(self):
        with TemporaryDirectory() as temporary:
            ledger = {'Spell:%d:digest' % pk: {'reason': 'Review', 'retry_after': '2026-12-21T00:00:00-03:00'} for pk in range(1, 1002)}
            with patch.object(runner, 'STATE', Path(temporary)):
                result = runner.progress_snapshot({'run_id': 'test', 'status': 'running'}, ledger)
            self.assertEqual(len(result['retained']), 1000)
            self.assertEqual(result['retained_total'], 1001)
            self.assertEqual(len(ledger), 1001)

    def test_preview_conflict_is_terminal_but_transport_timeout_is_retryable(self):
        request = {'operation': 'publish', 'batch_id': '20261214T000000-abcdef123456', 'entries': []}
        with TemporaryDirectory() as temporary:
            base = Path(temporary)
            backups = base / 'backups'
            backups.mkdir()

            def mapped_path(value):
                if value == '/srv/rvn-storage/backups/dndtools':
                    return backups
                if value == '/srv/rvn-storage/backups/dndtools/catalog-translations':
                    return backups / 'catalog-translations'
                return Path(value)

            with patch.object(host_runtime, 'Path', side_effect=mapped_path), patch.object(host_runtime, 'django', side_effect=RuntimeError('Fonte alterada')):
                result = host_runtime.main(request)
                self.assertEqual(result['status'], 'rejected')
                self.assertEqual(result['records'], [])
            with patch.object(host_runtime, 'Path', side_effect=mapped_path), patch.object(host_runtime, 'django', side_effect=TimeoutError('Transport interrupted')):
                with self.assertRaises(TimeoutError):
                    host_runtime.main(request)


if __name__ == '__main__':
    unittest.main()
