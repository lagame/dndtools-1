"""Versioned, source-audited Forge data. No database or network access on import."""
import json
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
DATA = json.loads((_ROOT / 'abilities.json').read_text(encoding='utf8'))
ABILITIES = DATA['abilities']
SOURCES = json.loads((_ROOT / 'sources.json').read_text(encoding='utf8'))

def get_abilities():
    """Return a fresh mapping so one calculation cannot mutate shared rules."""
    return json.loads(json.dumps(ABILITIES, ensure_ascii=False))
