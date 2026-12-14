"""Deterministic guards shared by the operator and the translation publisher."""
import collections
from decimal import Decimal
import hashlib
import html
import json
import re


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':'), default=str).encode('utf-8')).hexdigest()


def number(value, portuguese=False):
    if '/' in value:
        a, b = value.split('/')
        return number(a, portuguese) / number(b, portuguese)
    if portuguese:
        if ',' in value:
            value = value.replace('.', '').replace(',', '.')
        elif re.fullmatch(r'\d{1,3}(?:\.\d{3})+', value):
            value = value.replace('.', '')
    else:
        value = value.replace(',', '')
    return Decimal(value)


NUM = r'[+-]?\d+(?:[.,]\d+)*(?:/\d+)?'
MEASURE = re.compile(r'(' + NUM + r')\s*[-–]?\s*(feet|foot|ft\.?|miles?|mi\.?|pounds?|lbs?\.?|libras?|quilômetros?|quilometros?|km|metros?|m|quilos?|quilogramas?|kg|pés|pé)\b', re.I)
DIMENSION = re.compile(r'(' + NUM + r')\s*[-–]?\s*(?:(square|sq\.?|cubic|cu\.?)\s*(?:feet|foot|ft\.?)\b|(?:feet|foot|ft\.?|pés|pé)\s+(quadrados?|cúbicos?|cubicos?)\b)', re.I)


def mechanics(text, portuguese=False):
    text = html.unescape(re.sub(r'<[^>]+>', ' ', text))
    text = text.replace('−', '-').replace('–', '-').replace('—', '-')
    def spaced_sign(match):
        # A dash between spaced numeric endpoints is a range, not a penalty.
        if match[1] == '-' and re.search(r'(?<![\w.])\d+(?:[.,]\d+)*\s+$', text[:match.start()]):
            return match[0]
        return match[1]

    text = re.sub(r'(?<!\w)([+-])\s+(?=\d)', spaced_sign, text)
    text = re.sub(r'https?://[^\s"<>\]]+', ' ', text)
    text = re.sub(r'(?m)^h[1-6]\.\s+', '', text)
    quantities = []

    def dimension(match):
        unit = (match[2] or match[3]).lower()
        unit = 'ft2' if unit.startswith(('sq', 'quad')) else 'ft3'
        quantities.append((str(number(match[1], portuguese).normalize()), unit))
        return ' '

    text = DIMENSION.sub(dimension, text)

    def quantity(match):
        value, unit = number(match[1], portuguese), match[2].lower().rstrip('.')
        if unit in ('feet', 'foot', 'ft', 'pés', 'pé'):
            value, unit = value * Decimal('.3'), 'm'
        elif unit in ('mile', 'miles', 'mi'):
            value, unit = value * 1600, 'm'
        elif unit in ('pound', 'pounds', 'lb', 'lbs', 'libra', 'libras'):
            value, unit = value * Decimal('.5'), 'kg'
        elif unit.startswith(('quilômetro', 'quilometro')) or unit == 'km':
            value, unit = value * 1000, 'm'
        elif unit.startswith('metro'):
            unit = 'm'
        elif unit.startswith(('quilo', 'quilograma')):
            unit = 'kg'
        quantities.append((str(value.normalize()), unit))
        return ' '

    rest = MEASURE.sub(quantity, text)
    values = collections.Counter(str(number(x, portuguese).normalize()) for x in re.findall(NUM, rest))
    dice = collections.Counter(x.lower() for x in re.findall(r'\b\d+d\d+(?:\s*[+-]\s*\d+)?', text, re.I))
    return values, dice, collections.Counter(quantities)


def links(text):
    found = re.findall(r'https?://[^\s"<>\]]+|(?<=":)/[^\s<>\]]+', html.unescape(text))
    return collections.Counter(re.sub(r'(?<=/)[,.;:!?]+$', '', x).replace('/pt-br/', '/') for x in found)


def validate(source, payload, limits=None):
    if set(source) != set(payload):
        raise ValueError('Campos ausentes ou adicionais na tradução.')
    for field, original in source.items():
        translated = payload[field]
        if not isinstance(translated, str) or not translated.strip():
            raise ValueError('Campo vazio: ' + field)
        if limits and limits.get(field) and len(translated) > limits[field]:
            raise ValueError('Limite de caracteres: ' + field)
        if field == 'alignment' and re.fullmatch(r'[A-Z]{1,3}', original) and translated != original:
            raise ValueError('Código mecânico de tendência alterado.')
        if re.search(r'<\s*(?:script|iframe|object|embed)\b|\bon\w+\s*=|(?:javascript|vbscript):', translated, re.I):
            raise ValueError('Marcação insegura: ' + field)
        if links(original) != links(translated):
            raise ValueError('Referências/URLs alteradas: ' + field)
        if mechanics(original) != mechanics(translated, portuguese=True):
            raise ValueError('Números, dados ou medidas divergentes: ' + field)
        for pattern in (r'<tr\b', r'(?m)^\s*\|'):
            if len(re.findall(pattern, original, re.I)) != len(re.findall(pattern, translated, re.I)):
                raise ValueError('Estrutura de tabela alterada: ' + field)
        if field == 'advancement':
            source_columns = [line.count('|') for line in original.splitlines() if line.lstrip().startswith('|')]
            target_columns = [line.count('|') for line in translated.splitlines() if line.lstrip().startswith('|')]
            if source_columns != target_columns:
                raise ValueError('Estrutura de colunas da tabela alterada: ' + field)
        if len(original) >= 100 and original.strip() == translated.strip() and len(re.findall(r'\b(the|and|your|you|with|this|that|from)\b', original, re.I)) >= 3:
            raise ValueError('Texto longo mantido em inglês: ' + field)
