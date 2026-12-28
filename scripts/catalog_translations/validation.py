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
MEASURE = re.compile(r'(' + NUM + r')\s*[-–]?\s*(feet|foot|ft\.?|yards?|jardas?|inches|inch|polegadas?|centímetros?|centimetros?|cm|miles?|mi\.?|pounds?|lbs?\.?|libras?|quilômetros?|quilometros?|km|metros?|m|quilos?|quilogramas?|kg|pés|pé)\b', re.I)
DIMENSION = re.compile(r'(' + NUM + r')\s*[-–]?\s*((?:square|sq\.?|cubic|cu\.?)\s*[-–]?\s*(?:feet|foot|ft\.?|inches|inch|in\.?)\b|(?:feet|foot|ft\.?|pés|pé|metros?|m|centímetros?|centimetros?|cm)\s+(?:quadrados?|cúbicos?|cubicos?)\b|(?:metros?|m|centímetros?|centimetros?|cm)\s*[²³])', re.I)
TEMPERATURE = re.compile(r'(' + NUM + r')\s*(?:[°º]\s*([FC])\b|(?:degrees?|graus?)\s+(Fahrenheit|Celsius)\b)', re.I)
BOOK_REFERENCE = re.compile(r"(?<!\w)[_*]?(PHB?|DMG|(?-i:MM)|Player['’]s Handbook|Dungeon Master['’]s Guide|Monster Manual|Livro do (?:Jogador|Mestre)|Livro dos Monstros|Complete Arcane|Livro Completo do Arcano)[_*]?\s*,?\s*(?:(?:pages?|páginas?|pág\.?|pp?\.)\s*)?(\d{1,4})\b(?:(?:--|[-–])\d{1,4}\b)?", re.I)
BOOK_REFERENCE_REVERSED = re.compile(r"\b(?:pages?|páginas?|pág\.?|pp?\.)\s+(\d{1,4})(?:(?:--|[-–])\d{1,4})?\s+(?:of\s+(?:the\s+)?|do\s+)[_*]?(PHB?|DMG|(?-i:MM)|Player['’]s Handbook|Dungeon Master['’]s Guide|Monster Manual|Livro do (?:Jogador|Mestre)|Livro dos Monstros|Complete Arcane|Livro Completo do Arcano)[_*]?(?!\w)", re.I)
# Only compact page ranges qualify. Whitespace before a minus sign can begin
# a mechanical penalty and must never be swallowed as a bibliographic range.
LOCAL_PAGE_REFERENCE = re.compile(r'\b(?:pages?|páginas?)\s+(\d{1,4})\b(?:(?:--|[-–])\d{1,4}\b)?', re.I)


def visible_reference_text(text):
    """Keep Textile link labels together with their following page references.

    URLs are checked separately by links(); their numeric IDs are not rules.
    Do not discard the visible label, which may itself contain dice or damage.
    """
    text = html.unescape(text)
    text = re.sub(r'"([^"\n]+)":(?:https?://|/)[^\s<>\]"()|]+',
                  lambda match: match[1], text)
    # An entire citation can be italicized, e.g. _PH 298_. Its final
    # underscore is a word character, so ordinary numeric word boundaries
    # would miss the page. Unwrap only a complete, balanced citation; never
    # strip underscores globally or swallow adjacent mechanical quantities.
    def unmark_citation(match):
        content = match[2]
        if any(pattern.fullmatch(content) for pattern in
               (BOOK_REFERENCE, BOOK_REFERENCE_REVERSED, LOCAL_PAGE_REFERENCE)):
            return content
        return match[0]

    return re.sub(r'(?<!\w)(_{1,2}|\*{1,2})([^\n]+?)\1(?!\w)',
                  unmark_citation, text)


def bibliographic_references(text):
    """Page numbers are edition-specific references, not mechanical quantities.

    Their actual correspondence must be checked against the cited editions by
    the independent reviewer. This helper preserves book identity and count.
    """
    text = visible_reference_text(text)
    result = []
    matches = [(match.start(), match[1], match[2]) for match in BOOK_REFERENCE.finditer(text)]
    matches += [(match.start(), match[2], match[1]) for match in BOOK_REFERENCE_REVERSED.finditer(text)]
    occupied = [match.span() for pattern in (BOOK_REFERENCE, BOOK_REFERENCE_REVERSED) for match in pattern.finditer(text)]
    matches += [(match.start(), 'CURRENT_BOOK', match[1]) for match in LOCAL_PAGE_REFERENCE.finditer(text)
                if not any(start <= match.start() < end for start, end in occupied)]
    for _, raw_book, page in sorted(matches):
        book = raw_book.lower()
        identity = ('CURRENT_BOOK' if book == 'current_book' else
                    'CA' if book in ('complete arcane', 'livro completo do arcano') else
                    'MM' if book in ('mm', 'monster manual', 'livro dos monstros') else
                    'DMG' if book == 'dmg' or 'mestre' in book or book.startswith('dungeon') else 'PHB')
        result.append((identity, int(page)))
    return result


def mechanics(text, portuguese=False):
    text = html.unescape(re.sub(r'<[^>]+>', ' ', visible_reference_text(text)))
    text = text.replace('−', '-').replace('–', '-').replace('—', '-')
    # Shadow Landscape cites the Fahrenheit environmental rules explicitly.
    # Its paired changes omit the scale. Recognize only that complete cited
    # construction, not arbitrary "degrees", and preserve ordered directions.
    environmental_temperature_pairs = []
    approx_pair = r'(?:(?:approximately|about|aproximadamente|cerca de)\s+)?'
    if portuguese:
        pair = (r'\b(?:A\s+)?temperatura\s+m[eé]dia\s+aumenta\s+em\s+' + approx_pair +
                r'(?P<up>' + NUM + r')\s*°\s*C,\s+ou\s+diminui\s+em\s+' + approx_pair +
                r'(?P<down>' + NUM + r')\s*°\s*C'
                r'(?=\s+se o deserto for uma tundra\s*\(veja Perigos do Frio e do Calor, '
                r'Livro do Mestre, p[aá]ginas 302(?:--|-)303\))')
    else:
        pair = (r'\b(?:The\s+)?average\s+temperature\s+increases\s+by\s+'
                r'(?P<up>' + NUM + r')\s+degrees,\s+or\s+decreases\s+by\s+'
                r'(?P<down>' + NUM + r')\s+degrees'
                r'(?=\s+if the desert is actually a tundra\s*\(see Cold Dangers and Heat Dangers, '
                r'DMG 302(?:--|-)303\))')

    def environmental_pair(match):
        if re.search(r'\b(?:not|never|no|n[aã]o|nunca)'
                     r'(?:\s+(?:always|necessarily|does|did|will|would|sempre|necessariamente))?'
                     r'\s*$', text[:match.start()], re.I):
            raise ValueError('Negated contextual thermal pair requires review.')
        values = [number(match[key], portuguese) for key in ('up', 'down')]
        if any(value < 0 for value in values):
            raise ValueError('Signed reversal of contextual thermal change requires review.')
        if not portuguese:
            values = [value * Decimal(5) / 9 for value in values]
        environmental_temperature_pairs.append((
            ':'.join(str(value.quantize(Decimal('.1')).normalize()) for value in values),
            'celsius_delta_pair_increase_decrease'))
        return ' '

    text = re.sub(pair, environmental_pair, text, flags=re.I)
    def spaced_sign(match):
        # A dash between spaced numeric endpoints is a range, not a penalty.
        if match[1] == '-' and re.search(r'(?<![\w.])\d+(?:[.,]\d+)*\s+$', text[:match.start()]):
            return match[0]
        return match[1]

    text = re.sub(r'(?<!\w)([+-])\s+(?=\d)', spaced_sign, text)
    text = re.sub(r'https?://[^\s"<>\]|]+', ' ', text)
    text = re.sub(r'(?m)^h[1-6]\.\s+', '', text)
    text = BOOK_REFERENCE.sub(' ', text)
    text = BOOK_REFERENCE_REVERSED.sub(' ', text)
    text = LOCAL_PAGE_REFERENCE.sub(' ', text)
    # A removed page number must not make an adjacent spaced minus look like
    # a numeric range. Recheck signs against the remaining mechanical text.
    text = re.sub(r'(?<!\w)([+-])\s+(?=\d)', spaced_sign, text)
    if not portuguese:
        # The hyphens in 5-foot-by-5-foot join two positive side lengths; the
        # second separator is not a minus sign. An actual extra minus remains.
        text = re.sub(r'\b(feet|foot|ft\.?|inches|inch|yards?|miles?)-by-(?=\d)',
                      r'\1 by ', text, flags=re.I)
        # Mixed fractions and the printed abbreviation occur in size tables.
        # Only normalize quantities followed by explicit units, never penalties.
        text = re.sub(r'(?<![\w./-])(\d+)[- ](\d+)/(\d+)(?=\s*(?:ft\.?|feet|foot|inches|inch|in\.)(?!\w))',
                      lambda match: str(Decimal(match[1]) + Decimal(match[2]) / Decimal(match[3])), text, flags=re.I)
        text = re.sub(r'(?<=\d)\s+in\.(?=\s|[)/|,;]|$)', ' inches', text, flags=re.I)
        text = re.sub(r'\bone[- ]half(?=\s+miles?\b)', '1/2', text, flags=re.I)
        text = re.sub(r'\bone[- ]quarter(?=\s+miles?\b)', '1/4', text, flags=re.I)
        # Literal singular miles also occur with an indefinite article. Keep
        # this limited to linear quantities; do not consume the tail of a
        # compound fraction, multiplier, signed value or square/cubic measure.
        def article_mile(match):
            before, after = text[:match.start()], text[match.end():]
            if re.search(r'(?:\b(?:not|never|no|minus|negative|plus|positive|half|quarter|third|'
                         r'twice|double|triple|and|square|cubic|of|times)\s*|[+\-\d]\s*)$', before, re.I):
                raise ValueError('Unsupported prefix before article mile.')
            if re.match(r'\s*(?:[²³]|square\b|squared\b|cubic\b|cubed\b)', after, re.I):
                raise ValueError('Nonlinear article mile requires review.')
            return ('1/2' if match[1] else '1') + ' mile'
        text = re.sub(r'(?<![\w/-])(?:(half)\s+)?a\s+mile(?![A-Za-z0-9_-])', article_mile, text, flags=re.I)
        # The article in "a quarter mile" denotes precisely one quarter.
        # Reject compound fractions, signs and negations rather than taking a
        # recognizable suffix out of an unsupported expression.
        def article_quarter_mile(match):
            before, after = text[:match.start()], text[match.end():]
            if re.search(r'(?:\b(?:not|never|no|minus|negative|plus|positive|half|twice|double|'
                         r'triple|and|square|cubic|at least|at most|less than|more than|not up to|never up to|'
                         r'not always|not necessarily|never does|not always up to|not necessarily up to|'
                         r'(?:half|quarter|third|fraction|twice|double|triple)(?:\s+of)?|times(?:\s+of)?)\s*|'
                         r'[+\-\d]\s*)$', before, re.I):
                raise ValueError('Unsupported prefix before quarter-mile length.')
            if re.match(r'\s*(?:[²³]|square\b|squared\b|cubic\b|cubed\b)', after, re.I):
                raise ValueError('Nonlinear quarter-mile length requires review.')
            return '1/4 mile'
        text = re.sub(r'(?<![\w/-])a\s+quarter\s+mile(?![\w-])', article_quarter_mile, text, flags=re.I)
        text = re.sub(r'\bto the pound\b', 'per 1 pound', text, flags=re.I)
        text = re.sub(r'/inch\b', 'per 1 inch', text, flags=re.I)
        # A singular denominator explicitly denotes one inch (e.g. glass hit
        # points per inch of thickness). Do not infer units for bare numbers,
        # or reinterpret squared/cubed or negated denominators as lengths.
        def singular_inch(match):
            if re.search(r'\b(?:not|never|no)\s*$', text[:match.start()], re.I):
                raise ValueError('Negated implicit inch denominator requires review.')
            if re.match(r'\s*(?:[²³]|squared\b|cubed\b|square\b|cubic\b)', text[match.end():], re.I):
                raise ValueError('Nonlinear implicit inch denominator requires review.')
            return 'per 1 inch'
        text = re.sub(r'(?<![\w/-])per\s+inch(?![\w-])', singular_inch, text, flags=re.I)
        # The indefinite article in a literal singular length denotes one.
        # Do not reinterpret nonlinear units or signed/negated article phrases.
        def article_inch(match):
            if re.search(r'(?:\b(?:not|never|no|minus|negative|plus|positive|at least|at most|no less than|not less than|not more than|no more than)\s*|[+-]\s*)$', text[:match.start()], re.I):
                raise ValueError('Unsupported prefix before an inch.')
            if re.match(r'\s*(?:[²³]|squared\b|cubed\b|square\b|cubic\b)', text[match.end():], re.I):
                raise ValueError('Nonlinear article inch requires review.')
            return '1 inch'
        text = re.sub(r'(?<![\w/-])an\s+inch(?![\w-])', article_inch, text, flags=re.I)
        inch_words = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6'}
        text = re.sub(r'\b(' + '|'.join(inch_words) + r')(?=\s+inches?\b)',
                      lambda match: inch_words[match[1].lower()], text, flags=re.I)
        # Printed adjectival measures such as "three-foot-long" still carry a
        # numeric dimension. Limit word parsing to 0--99 and explicit hyphenated
        # units; do not convert ordinary words, unsupported larger numbers, or
        # a side length into the area/volume of a square/cube.
        word_units = dict(zip(
            'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(),
            range(20)))
        word_tens = dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(), range(20, 100, 10)))
        words_pattern = (r'(?:' + '|'.join(word_tens) + r')(?:-(?:one|two|three|four|five|six|seven|eight|nine))?|'
                         + '|'.join(word_units))

        def word_measure(match):
            preceding = text[:match.start()]
            unsupported_prefix = (r'\b(?:' + '|'.join(word_units) + '|' + '|'.join(word_tens) +
                                  r'|hundred|thousand|million|billion|and|half|quarter|minus|negative|plus|positive|not|never|no)\s*$')
            if re.search(unsupported_prefix, preceding, re.I) or re.search(r'\d\s*$', preceding):
                raise ValueError('Medida por extenso com prefixo não reconhecido.')
            if re.match(r'-(?:feet|foot|inches|inch|yards?|miles?)-(?:square|squared|cube|cubed|cubic)\b',
                        text[match.end():], re.I):
                raise ValueError('Dimensão por lado exige revisão explícita.')
            parts = match[0].lower().split('-')
            return str(word_tens.get(parts[0], word_units.get(parts[0], 0)) +
                       (word_units[parts[1]] if len(parts) == 2 else 0))

        text = re.sub(r'(?<![\w-])(?:' + words_pattern +
                      r')(?=-(?:(?:square|cubic)-)?(?:feet|foot|inches|inch|yards?|miles?|pounds?)\b)',
                      word_measure, text, flags=re.I)
        # Non-adjectival lengths also use spelled numbers ("five feet").
        # Keep this linear: area/volume and unsupported qualified measures
        # require review rather than interpreting only the final word.
        def spaced_word_measure(match):
            before, after = text[:match.start()], text[match.end():]
            if re.search(r'(?:\b(?:square|cubic|half|twice|double|triple|'
                         r'at least|at most|up to|more than|less than|not always|not necessarily|never does|'
                         r'(?:half|quarter|third|fraction|twice|double|triple)(?:\s+of)?|times(?:\s+of)?)\s*|'
                         r'[+\-]\s*)$', before, re.I):
                raise ValueError('Unsupported qualified spelled length.')
            if re.match(r'\s+(?:feet|foot|yards?|miles?)\b\s*(?:[²³]|square\b|squared\b|cubic\b|cube\b|cubed\b)', after, re.I):
                raise ValueError('Nonlinear spelled length requires review.')
            return word_measure(match)
        text = re.sub(r'(?<![\w-])(?:' + words_pattern + r')(?=\s+(?:feet|foot|yards?|miles?)\b)',
                      spaced_word_measure, text, flags=re.I)
    quantities = list(environmental_temperature_pairs)

    # Shared units in explicit intervals and rectangular side lists belong to
    # every endpoint/side, not just the last number. Keep their structure and
    # order: a range is not two unrelated quantities, and sides are not a volume.
    length_units = r'feet|foot|ft\.?|inches|inch|yards?|miles?|pés|pé|metros?|m|centímetros?|centimetros?|cm|quilômetros?|quilometros?|km'
    interval_units = length_units + r'|pounds?|lbs?\.?|libras?|quilogramas?|quilos?|kg'
    positive = r'\d+(?:[.,]\d+)*'

    def linear_measure(raw, raw_unit):
        value = number(raw, portuguese)
        unit = raw_unit.lower().rstrip('.')
        if unit in ('feet', 'foot', 'ft', 'pés', 'pé'):
            return value * Decimal('.3'), 'm'
        if unit in ('yard', 'yards'):
            return value * Decimal('.9'), 'm'
        if unit in ('inch', 'inches'):
            return value * Decimal('.025'), 'm'
        if unit.startswith(('centímetro', 'centimetro')) or unit == 'cm':
            return value * Decimal('.01'), 'm'
        if unit in ('mile', 'miles'):
            return value * 1600, 'm'
        if unit.startswith(('quilômetro', 'quilometro')) or unit == 'km':
            return value * 1000, 'm'
        if unit in ('pound', 'pounds', 'lb', 'lbs', 'libra', 'libras'):
            return value * Decimal('.5'), 'kg'
        if unit.startswith(('quilograma', 'quilo')) or unit == 'kg':
            return value, 'kg'
        return value, 'm'

    def structured_measure(groups, start, kind):
        if re.search(r'\b(?:not|never|no|n[aã]o|nunca|at least|at most|more than|less than|up to|'
                     r'pelo menos|no m[ií]nimo|no m[aá]ximo|mais|menos|at[eé])\s*$', text[:start], re.I):
            raise ValueError('Negação de intervalo ou dimensões não reconhecida.')
        count = 3 if kind == 'sides3' else 2
        units = [groups['u' + str(n)] for n in range(1, count + 1)]
        if not units[-1]:
            raise ValueError('Unidade final ausente em intervalo ou dimensões.')
        converted = [linear_measure(groups['n' + str(n)], units[n - 1] or units[-1])
                     for n in range(1, count + 1)]
        if len({unit for _, unit in converted}) != 1:
            raise ValueError('Unidades incompatíveis em intervalo ou dimensões.')
        if kind == 'interval' and converted[0][0] > converted[1][0]:
            raise ValueError('Extremos de intervalo em ordem decrescente.')
        quantities.append((':'.join(str(value.normalize()) for value, _ in converted),
                           converted[0][1] + '_' + kind))
        return ' '

    # English adjective syntax may share the final unit (5-by-5-by-5-foot).
    # Portuguese and fully written English sides carry an explicit final unit;
    # the two earlier units may be omitted only in English hyphenated syntax.
    for count in (3, 2):
        segments = []
        for n in range(1, count + 1):
            unit = r'(?P<u' + str(n) + r'>' + length_units + r')(?!\w|[²³])'
            optional = n < count and not portuguese
            segments.append(r'(?P<n' + str(n) + r'>' + positive + r')\s*' +
                            (r'(?:-?\s*' + unit + r')?' if optional else r'-?\s*' + unit))
        connector = r'\s+por\s*' if portuguese else r'(?:\s+by\s+|-by-)'
        prefix = r'(?:(?<![\w./+-])|(?<=\bde))' if portuguese else r'(?<![\w./+-])'
        pattern = prefix + connector.join(segments)
        text = re.sub(pattern, lambda match: structured_measure(match.groupdict(), match.start(), 'sides' + str(count)), text, flags=re.I)

    # Require either an explicit textual interval or a compact numeric dash.
    # A spaced minus may begin a penalty; it must never be consumed as a range.
    if portuguese:
        interval = (r'(?:\bentre\s+(?P<n1>' + positive + r')\s*(?P<u1>' + interval_units +
                    r')?\s+e\s+|\b(?:de\s+)?(?P<a1>' + positive + r')\s*(?P<v1>' + interval_units +
                    r')?\s+a\s+)')
    else:
        # Explicit "between ... and ..." and adjectival "20-foot to
        # 40-foot" are ordered intervals too. A unit-joining hyphen is
        # accepted only directly before a unit, never before an endpoint.
        interval = (r'(?:\b(?:anywhere\s+)?(?:from\s+)?(?P<n1>' + positive + r')\s*(?:-?(?P<u1>' + interval_units +
                    r')|-)?\s+to\s+|(?P<a1>' + positive + r')(?P<v1>)-|'
                    r'\bbetween\s+(?P<b1>' + positive + r')\s*(?:-?(?P<w1>' + interval_units + r'))?\s+and\s+)')
    interval += r'(?P<n2>' + positive + r')\s*' + ('' if portuguese else '-?') + r'(?P<u2>' + interval_units + r')(?!\w|[²³])'

    def shared_interval(match):
        # Both alternations expose the same logical fields; no global removal
        # or reinterpretation of numeric signs.
        groups = match.groupdict()
        if groups.get('b1') is not None:
            groups['n1'], groups['u1'] = groups['b1'], groups['w1']
        elif groups['n1'] is None:
            groups['n1'], groups['u1'] = groups['a1'], groups['v1'] or None
        return structured_measure(groups, match.start(), 'interval')

    text = re.sub(r'(?<![\w./+-])' + interval, shared_interval, text, flags=re.I)

    # A postfix threshold carries an inclusive bound, not an unqualified
    # distance: "5 or more feet" and "1.5 m ou mais" denote the same minimum.
    # Keep it distinct from maximum, strict comparisons and area/volume sides.
    def postfix_threshold(match):
        before = text[:match.start()]
        after = text[match.end():]
        if re.search(r'(?:\b(?:not|never|no|n[aã]o|nunca|minus|negative|plus|positive|'
                     r'menos|negativo|positivo|at least|at most|up to|at[eé]|more than|less than|'
                     r'pelo menos|no m[ií]nimo|no m[aá]ximo|mais de|menos de|'
                     r'square|cubic|half|twice|double|triple|metade|dobro|triplo)\s*|[+\-]\s*)$', before, re.I):
            raise ValueError('Unsupported prefix before postfix distance threshold.')
        if re.match(r'\s*(?:[²³]|squared\b|cubed\b|square\b|cubic\b|quadrad\w*|c[uú]bic\w*|'
                    r'(?:by|por|x)\s+(?:[+\-]?\d|one|two|three|four|five|six|seven|eight|nine|ten|'
                    r'eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|'
                    r'thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|half|'
                    r'um|uma|dois|duas|tr[eê]s|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|'
                    r'treze|quatorze|catorze|quinze|dezesseis|dezessete|dezoito|dezenove|vinte|'
                    r'trinta|quarenta|cinquenta|sessenta|setenta|oitenta|noventa|cem|mil|meio)\b|-\s*\d)', after, re.I):
            raise ValueError('Nonlinear or compound postfix distance threshold requires review.')
        value, dimension_name = linear_measure(match['amount'], match['unit'])
        bound = 'minimum' if match['bound'].lower() in ('more', 'mais') else 'maximum'
        quantities.append((str(value.normalize()), dimension_name + '_' + bound))
        return ' '

    threshold_units = (r'metros?|m|centímetros?|centimetros?|cm|quilômetros?|quilometros?|km' if portuguese else
                       r'feet|foot|ft\.?|inches|inch|yards?|miles?')
    if portuguese:
        threshold = (r'(?P<amount>' + positive + r')\s*(?P<unit>' + threshold_units +
                     r')(?!\w)\s+ou\s+(?P<bound>mais|menos)\b')
    else:
        threshold = (r'(?P<amount>' + positive + r')\s+or\s+(?P<bound>more|less)\s+'
                     r'(?P<unit>' + threshold_units + r')(?!\w)')
    text = re.sub(r'(?<![\w./+\-])' + threshold, postfix_threshold, text, flags=re.I)

    # Editorial metric conventions: one pint = 500 ml; one mass ounce = 28 g.
    # These are explicit dimensions, never a tolerance on arbitrary numbers.
    # An unqualified ounce is ambiguous: only a weighing expression or a named
    # solid establishes mass. Liquid ounces remain handled separately below.
    bound_pattern = (r'(?:n[aã]o (?:mais|menos) (?:de|que)|(?:um pouco )?menos (?:de|que)|mais (?:de|que)|'
                     r'pelo menos|no m[ií]nimo|no m[aá]ximo|at[eé])' if portuguese else
                     r'(?:not? (?:more|less|fewer) than|(?:slightly )?less than|more than|at least|at most)')
    small_units = (r'litros?|mililitros?|ml|gramas?|g' if portuguese else
                   r'pints?|ounces?|oz\.?|grams?')
    small_amount = NUM if portuguese else r'(?:' + NUM + r'|one|an?)'

    def explicit_small_quantity(match):
        # Never discard a negation immediately preceding a recognized phrase.
        # Supported negated bounds are consumed by bound_pattern itself; other
        # constructions need editorial review instead of a positive fallback.
        if re.search(r'\b(?:not|never|no|n[aã]o|nunca)\s*$', text[:match.start()], re.I):
            raise ValueError('Negação de quantidade não reconhecida.')
        unit = match['unit'].lower().rstrip('.')
        raw = match['amount'].lower()
        value = Decimal(1) if raw in ('one', 'a', 'an') else number(raw, portuguese)
        if unit.startswith('ounce') or unit == 'oz':
            before = text[max(0, match.start() - 120):match.start()]
            after = text[match.end():match.end() + 45]
            solid = r'(?:platinum|gold|silver|copper|iron|lead|salt|dust|powder)'
            weighing = re.search(r'\b(?:weighs?|weighing|weight(?: of)?)\s*$', before, re.I)
            named_solid = re.search(r'^\s+of\s+(?:powdered\s+)?' + solid + r'\b', after, re.I)
            # Parenthetical mass of the named chunk in Antidragon Aura. Keep
            # this narrow: a distant mention of metal must not classify a drink.
            chunk = re.search(r'\b(?:chunk|piece|nugget) of ' + solid +
                              r'\b[^.\n()]{0,100}\(\s*$', before, re.I)
            if not (weighing or named_solid or chunk):
                return match[0]
            value *= Decimal('.028')
            dimension_name = 'kg'
        elif unit.startswith('gram') or unit == 'g':
            value *= Decimal('.001')
            dimension_name = 'kg'
        else:
            value *= Decimal(500) if unit.startswith('pint') else Decimal(1000) if unit.startswith('litro') else Decimal(1)
            dimension_name = 'ml'
        bound = (match['bound'] or '').lower()
        if bound:
            qualifier = ('minimum' if re.search(r'at least|pelo menos|m[ií]nimo|not? (?:less|fewer) than|n[aã]o menos', bound) else
                         'maximum' if re.search(r'at most|m[aá]ximo|^at[eé]$|not? more than|n[aã]o mais', bound) else
                         'less_than' if re.search(r'less than|menos', bound) else 'more_than')
            dimension_name += '_' + qualifier
        quantities.append((str(value.normalize()), dimension_name))
        return ' '

    text = re.sub(r'(?<![\w./-])(?:(?P<bound>' + bound_pattern + r')\s+)?'
                  r'(?P<amount>' + small_amount + r')\s+(?P<unit>' + small_units + r')\b',
                  explicit_small_quantity, text, flags=re.I)

    def wind_speed(match):
        value = number(match[2], portuguese)
        if not portuguese:
            value *= Decimal('1.6')
        minimum = bool(match[1] or match[3] or match[4])
        quantities.append((str(value.normalize()), 'km_per_hour_minimum' if minimum else 'km_per_hour'))
        return ' '

    if portuguese:
        text = re.sub(r'(?:(pelo menos|no mínimo)\s+)?(' + NUM + r')(\+)?\s*(?:km\s*/\s*h|(?:km|quilômetros) por hora)(?:\s+(ou mais))?', wind_speed, text, flags=re.I)
    else:
        text = re.sub(r'(?:(at least)\s+)?(' + NUM + r')(\+)?\s*(?:mph|miles? per hour)\b(?:\s+(or more))?', wind_speed, text, flags=re.I)

    def liquid_volume(match):
        raw = match[1]
        value = Decimal(1) if raw.lower() == 'one' else number(raw, portuguese)
        if not portuguese:
            value *= Decimal(30)
        quantities.append((str(value.normalize()), 'ml'))
        return ' '

    if portuguese:
        text = re.sub(r'(' + NUM + r')\s*(?:ml|mililitros?)\b', liquid_volume, text, flags=re.I)
    else:
        # Ounces alone can denote mass. Only a named liquid or an explicit
        # swallow establishes the volume context needed for this conversion.
        text = re.sub(r'\b(one|' + NUM + r')\s+(?:fluid ounces?|fl\.?\s*oz\.?|ounces?(?=\s+of\s+(?:water|poison)\b))', liquid_volume, text, flags=re.I)
        text = re.sub(r'(?<=swallow \()(' + NUM + r')\s+ounces?(?=\))', liquid_volume, text, flags=re.I)

    def relative_weight(match):
        if portuguese:
            modifier = (match[1] or '').lower()
            factor = (Decimal(2) if 'dobro' in modifier else Decimal(3) if 'triplo' in modifier
                      else Decimal('.5') if 'metade' in modifier else Decimal('.25') if 'quarto' in modifier
                      else Decimal(1))
            value = number(match[2], True) * factor
            if re.search(r'\b(?:dobro|triplo|qu[aá]druplo|metade|ter[cç]o|quarto|quinto|fra[cç][aã]o|vezes)\s+(?:de\s+)?$', text[:match.start()], re.I):
                raise ValueError('Multiplicador de peso por nível não reconhecido.')
        else:
            modifier = (match[1] or '').strip().lower()
            factor = {'': 1, 'twice': 2, 'double': 2, 'triple': 3, 'three times': 3,
                      'half': Decimal('.5'), 'one-half': Decimal('.5'),
                      'one-quarter': Decimal('.25')}.get(modifier)
            if factor is None:
                factor = number(modifier.split()[0])
            if re.search(r'\b(?:times|thrice|twice|double|triple|half|quarter|third|fraction)\s+(?:of\s+)?$', text[:match.start()], re.I):
                raise ValueError('Unrecognized caster-level weight multiplier.')
            value = Decimal('.5') * factor
        quantities.append((str(value.normalize()), 'kg_per_caster_level'))
        return ' '

    if portuguese:
        text = re.sub(r'(?:(\b(?:(?:o|a|um)\s+)?(?:dobro|triplo|metade|quarto)\s+de)\s+)?(' + NUM + r')\s*(?:kg|quilogramas?)\s*(?:por|/)\s*(?:n[ií]vel de conjurador|NC)\b', relative_weight, text, flags=re.I)
    else:
        def numeric_weight_per_level(match):
            if re.search(r'\b(?:times|thrice|twice|double|triple|half|quarter|third|fraction)\s+(?:of\s+)?$', text[:match.start()], re.I):
                raise ValueError('Unrecognized numeric caster-level weight multiplier.')
            quantities.append((str((number(match[1]) * Decimal('.5')).normalize()), 'kg_per_caster_level'))
            return ' '
        text = re.sub(r'(' + NUM + r')\s*(?:pounds?|lbs?\.?)\s+(?:of weight\s+)?per caster level\b', numeric_weight_per_level, text, flags=re.I)
        text = re.sub(r'\b(?:(twice|double|triple|three times|half|one-half|one-quarter|\d+ times)\s+)?your caster level in pounds\b', relative_weight, text, flags=re.I)

    def dimension(match):
        unit = match[2].lower()
        power = 3 if re.search(r'cubic|cúbic|\bcu\.?|³', unit) else 2
        value = number(match[1], portuguese)
        if re.search(r'feet|foot|\bft\b|pés|pé\b', unit):
            value *= Decimal('.3') ** power
        elif re.search(r'inches|inch|\bin\b', unit):
            value *= Decimal('.025') ** power
        elif re.search(r'cent[ií]metr|cm', unit):
            value *= Decimal('.01') ** power
        quantities.append((str(value.normalize()), f'm{power}'))
        return ' '

    text = DIMENSION.sub(dimension, text)

    last_delta_direction = None

    # Absolute temperature bands explicitly introduced by temperature between
    # share a final scale. Preserve ordered endpoints as one interval; do not
    # interpret a change/increase/decrease as an absolute Celsius temperature.
    thermal_unit = r'(?:[°º]\s*[FC]\b|(?:degrees?|graus?)\s+(?:Fahrenheit|Celsius)\b)'
    approx = r'(?:(?:about|approximately|aproximadamente|cerca de)\s+)?'
    thermal_band = (r'\b(?:temperature\s+between|temperatura\s+entre)\s*' + approx +
                    r'(?P<t1>' + NUM + r')\s*(?P<tu1>' + thermal_unit + r')?\s+(?:and|e)\s*' + approx +
                    r'(?P<t2>' + NUM + r')\s*(?P<tu2>' + thermal_unit + r')')

    def absolute_temperature_band(match):
        before = text[max(0, match.start() - 180):match.start()]
        if re.search(r'\b(?:not|never|no|n[aã]o|nunca|lower(?:ing|s)?|rais(?:e|es|ing)|reduc(?:e|es|ing)|increas(?:e|es|ing)|decreas(?:e|es|ing)|change|reduction|drop|reduz(?:ir|indo)?|aument(?:ar|ando|a)|diminu(?:ir|indo|i)|varia[cç][aã]o|aumento|redu[cç][aã]o)\b[^.;!?()\n]*$', before, re.I):
            raise ValueError('Non-absolute or negated temperature interval requires review.')
        converted = []
        for raw, unit in ((match['t1'], match['tu1'] or match['tu2']), (match['t2'], match['tu2'])):
            value = number(raw, portuguese)
            if re.search(r'F(?:ahrenheit)?\b', unit, re.I):
                value = (value - 32) * Decimal(5) / 9
            converted.append(value.quantize(Decimal('.1')))
        if converted[0] > converted[1]:
            raise ValueError('Descending absolute temperature interval.')
        quantities.append((':'.join(str(value.normalize()) for value in converted), 'celsius_interval'))
        return ' '

    text = re.sub(thermal_band, absolute_temperature_band, text, flags=re.I)

    def temperature(match):
        nonlocal last_delta_direction
        value = number(match[1], portuguese)
        before = text[max(0, match.start() - 180):match.start()]
        if match[1].startswith('-') and before.endswith('-'):
            # Legacy Textile --20 has one numerical minus, not an unlabelled
            # second quantity; only remove the extra dash from context lookup.
            before = before[:-1]
        approximate = r'(?:(?:about|approximately|aproximadamente|cerca de)\s+)?'
        action = re.search(
            r'\b(lowering|lower|lowers|raising|raise|raises|reducing|reduce|reduces|increasing|increase|increases|decreasing|decrease|decreases|'
            r'reduzindo|reduz|reduzir|diminuindo|diminui|diminuir|aumentando|aumenta|aumentar|elevando|eleva|elevar)'
            r'\b[^.;!?()\n]{0,100}\b(?:temperature|temperatura)\b[^.;!?()\n]{0,65}\b(?:by|em)\s*' + approximate + r'$', before, re.I)
        if action is None:
            action = re.search(
                r'\b(?:temperature|temperatura)\b[^.;!?()\n]{0,65}\b'
                r'(drops?|falls?|rises?|decreases?|increases?|cai|sobe|diminui|aumenta)\s+(?:by|em|de)\s*' + approximate + r'$', before, re.I)
        noun = re.search(
            r'\b(?:(maximum|minimum)\s+)?(change|increase|decrease|reduction|drop|varia[cç][aã]o|aumento|redu[cç][aã]o|diminui[cç][aã]o|queda)'
            r'(?:\s+(?:de temperatura|temperature))?(?:\s+(m[aá]xima|m[ií]nima))?\s+(?:of|by|de)\s*' + approximate + r'$', before, re.I)
        marker = action or noun
        if marker and (re.search(r'\b(?:not|never|no|n[aã]o|nunca)\s*$', before[:marker.start()], re.I) or
                       re.search(r'\b(?:not|never|n[aã]o|nunca)\b', marker[0], re.I)):
            raise ValueError('Variação térmica negada não reconhecida.')
        if not marker and re.match(r'\s*(?:colder|warmer|lower|higher|mais (?:fri[oa]|quente|baix[oa]|alt[oa]))\b', text[match.end():], re.I):
            raise ValueError('Variação térmica posposta exige revisão explícita.')
        if marker:
            word = (action[1] if action else noun[2]).lower()
            direction = ('decrease' if re.match(r'lower|reduc|decreas|drop|fall|cai|reduz|redu[cç]|diminu|queda', word) else
                         'increase' if re.match(r'rais|ris|sobe|increas|aument|elev', word) else
                         last_delta_direction or 'change')
            last_delta_direction = direction
            bound = ('maximum' if noun and ((noun[1] or '').lower() == 'maximum' or re.match(r'm[aá]xima', noun[3] or '', re.I)) else
                     'minimum' if noun and ((noun[1] or '').lower() == 'minimum' or re.match(r'm[ií]nima', noun[3] or '', re.I)) else 'amount')
            if (match[2] or match[3]).upper().startswith('F'):
                value *= Decimal(5) / 9
            quantities.append((str(value.quantize(Decimal('.1')).normalize()), 'celsius_delta_' + direction + '_' + bound))
            return ' '
        if (match[2] or match[3]).upper().startswith('F'):
            value = (value - 32) * Decimal(5) / 9
        bound = ('_minimum' if re.search(r'(?:maximum low of|minimum(?: temperature)?(?: of)?|temperatura m[ií]nima(?: de)?|menos de)\s*' + approximate + r'$', before, re.I) else
                 '_maximum' if re.search(r'(?:maximum(?: temperature)?(?: of)?|temperatura m[aá]xima(?: de)?)\s*' + approximate + r'$', before, re.I) else '')
        # Published conversions use whole degrees; this tolerance is specific to
        # explicitly labelled temperatures, never generic rule numbers.
        precision = Decimal('.1') if bound else Decimal('1')
        quantities.append((str(value.quantize(precision).normalize()), 'celsius' + bound))
        return ' '

    text = TEMPERATURE.sub(temperature, text)

    def quantity(match):
        value, unit = number(match[1], portuguese), match[2].lower().rstrip('.')
        if unit in ('feet', 'foot', 'ft', 'pés', 'pé'):
            value, unit = value * Decimal('.3'), 'm'
        elif unit in ('yard', 'yards', 'jarda', 'jardas'):
            # Same editorial length convention as feet: 1 yard = 3 feet.
            value, unit = value * Decimal('.9'), 'm'
        elif unit in ('inch', 'inches', 'polegada', 'polegadas'):
            value, unit = value * Decimal('.025'), 'm'
        elif unit.startswith(('centímetro', 'centimetro')) or unit == 'cm':
            value, unit = value * Decimal('.01'), 'm'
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
    dice = collections.Counter(re.sub(r'\s+', '', x.lower()) for x in re.findall(r'\b\d+d\d+(?:\s*[+-]\s*\d+)?', text, re.I))
    return values, dice, collections.Counter(quantities)


def links(text):
    found = re.findall(r'https?://[^\s"<>\]|]+|(?<=":)/[^\s<>\]"()|]+', html.unescape(text))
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
        if (collections.Counter(book for book, _ in bibliographic_references(original)) !=
                collections.Counter(book for book, _ in bibliographic_references(translated))):
            raise ValueError('Livro ou quantidade de referências bibliográficas alterados: ' + field)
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
