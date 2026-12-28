"""Actual PHP validator to actual Django parser, without a database or HTTP server."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'dndtools'))
from django.conf import settings
if not settings.configured:
    settings.configure(USE_I18N=False)
from django.http import QueryDict
from dnd.tools.forge_visual_ui import EFFECTS, visual_context


class ContractTests(unittest.TestCase):
    def test_manifest_assets_and_django_models(self):
        spec = importlib.util.spec_from_file_location('sync_forge_models', Path(__file__).with_name('sync_forge_models.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        expected = module.expected()
        actual = json.loads(module.TARGET.read_text(encoding='utf-8'))
        self.assertEqual(actual, expected)
        available = {k for k, row in actual['models'].items() if row['available']}
        self.assertEqual(available, {key for key, _ in visual_context(QueryDict(''))['models']})
        registry = json.loads((module.ART / 'registry.json').read_text(encoding='utf-8'))
        self.assertEqual(set(EFFECTS), set(registry['effects']) - {'none'})

    def test_php_django_round_trip(self):
        registry = json.loads((ROOT / 'dndtools/static/images/forge-visual/registry.json').read_text(encoding='utf-8'))
        requests = []
        for key, model in registry['models'].items():
            if not model.get('available'):
                continue
            for effect in [[], ['fire', 'light', 'protection']] + [[x] for x in EFFECTS]:
                for intensity in (0, 123.5, 150):
                    requests.append({'version': 1, 'name': 'Contract fixture', 'forge_query': 'equipment=longsword&operation=new&mode=advanced&step=2',
                                     'visual': {'model': key, 'effects': effect, 'intensity': intensity, 'duration': 4, 'art_tier': 'base'}})
        for levels in ({'negative': 150, 'acid': 0, 'poison': 35.5}, {'negative': 80}):
            requests.append({'version': 1, 'name': 'Individual effects', 'forge_query': 'equipment=longsword&mode=advanced&step=2',
                             'visual': {'model': 'longsword', 'effects': ['negative', 'acid', 'poison'], 'intensity': 100,
                                        'duration': 4, 'art_tier': 'base', 'effect_intensities': levels}})
        r = subprocess.run(['docker', 'exec', '-i', 'dnd-forge-visual-forum', 'php', '/qa/forge-contract-bridge.php'],
                           input=json.dumps(requests), text=True, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        results = json.loads(r.stdout)
        self.assertEqual(len(results), len(requests))
        for original, result in zip(requests, results):
            with self.subTest(visual=original['visual']):
                self.assertEqual(result['configuration'], original)
                context = visual_context(QueryDict(urlsplit(result['url']).query))
                self.assertEqual(context['state'], original['visual'])
                self.assertEqual(context['warnings'], [])
                self.assertEqual(context['saved_id'], '123')
                self.assertEqual(context['saved_revision'], '7')
                self.assertEqual(context['mode'], 'advanced')
                self.assertEqual(context['step'], 2)
        print(json.dumps({'php_django_round_trips': len(requests)}))


if __name__ == '__main__':
    unittest.main()
