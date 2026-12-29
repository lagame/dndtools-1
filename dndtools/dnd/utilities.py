# -*- coding: utf-8 -*-
import re
from decimal import Decimal
from django.utils.html import escape
import textile


def remove_special_chars(s, strict=False):
    if not strict:
        s = re.sub(r'fl +(?=[A-z])', 'fl', s)
        s = re.sub(r'fj +(?=[A-z])', 'fj', s)
        s = re.sub(r'fi +(?=[A-z])', 'fi', s)
    s = re.sub(u'ﬁ *', 'fi', s)
    s = re.sub(u'ﬂ *', 'fl', s)
    s = re.sub(u'’', "'", s)
    s = re.sub(u'[–—]', "--", s)
    s = re.sub(u'[“”]', '"', s)
    return s


def create_links(s):
    """
    Creates HTML links from format

    &quote;link title&quote;:feats/lords-of-madness--72/aberration-blood--8/
    &quote;link title&quote;:/feats/lords-of-madness--72/aberration-blood--8/
    &quote;link title&quote;:http://foo.bar/feats/lords-of-madness--72/aberration-blood--8/
    &quote;link title&quote;:https://foo.bar/feats/lords-of-madness--72/aberration-blood--8/

    The usage of "&quote;" instead of quote character itself is because text is escaped first and only then it is textilized.

    Labels can include apostrophes already escaped by Django or a typographic apostrophe.
    Relative and absolute destinations may include a single #fragment for deep links.
    """
    label = r'&quot;((?:[-\w ():/’.,+!?\[\]–—]|&#39;|&#x27;|&amp;)+)&quot;:'
    fragment = r'(?:#[-a-z0-9]+)?'
    s = re.sub(
        label + r"/?(?![-a-z0-9/]+://)([-a-z0-9/]+" + fragment + r")",
        r'<a href="/\2">\1</a>', s)
    s = re.sub(
        label + r'(https?://(?:(?:[-A-z0-9]+)\.)+(?:[-A-z0-9]+)+/(?:[-A-z0-9/?&=%.;]+)' + fragment + r')',
        r'<a href="\2">\1</a>', s)
    s = re.sub(
        r'&quot;&quot;:(https?://(?:(?:[-A-z0-9]+)\.)+(?:[-A-z0-9]+)+/(?:[-A-z0-9/?&=%.;]+)' + fragment + r')',
        r'<a href="\1">\1</a>', s)

    return s


def create_hr(s):
    """
    Replaces ----- (five or more dashes) into <hr/>
    """
    return re.sub(u'-{5,}', '<hr/>', s)


def normalize_legacy_bullet_lists(value):
    """Render legacy lines starting with a bullet as Textile lists, for display only."""
    bullet = re.compile(r'([ \t]*)\u2022[ \t]*(?=\S)')
    if not re.search(r'^[ \t]*\u2022[ \t]*\S', value, flags=re.M):
        return value
    lines = value.splitlines(keepends=True)
    output = []
    code_block = None
    table_cell = False
    index = 0
    while index < len(lines):
        line = lines[index]
        paragraph_start = index == 0 or not lines[index - 1].strip()
        block = re.match(
            r'^(bc|pre|p|h[1-6]|bq|notextile|fn\d+|###)'
            r'(?:\([^\r\n)]*\)|\{[^\r\n}]*\}|\[[^\r\n\]]*\]|[<>=()])*'
            r'(\.\.?)(?:\s|$)', line) if paragraph_start else None
        if block:
            # Textile does not parse lists inside extended blocks, quotes or footnotes.
            code_block = ('extended' if block.group(2) == '..' else
                          None if block.group(1) == 'p' or block.group(1).startswith('h') else 'single')
        elif paragraph_start and re.match(r'- .*:=', line):
            code_block = 'single'
        elif not line.strip() and code_block == 'single':
            code_block = None
        if not line.strip():
            table_cell = False
        elif line.lstrip(' \t').startswith('|') or table_cell:
            # A row without its closing pipe continues the cell on the next line.
            table_cell = not line.rstrip().endswith('|')
            output.append(line)
            index += 1
            continue
        if code_block or not bullet.match(line):
            output.append(line)
            index += 1
            continue
        if output and output[-1].strip() and not re.match(r'\*+ ', output[-1]):
            output.append('\r\n' if output[-1].endswith('\r\n') else '\n')
        margin = len(bullet.match(line).group(1))
        while index < len(lines):
            item = bullet.match(lines[index])
            if item:
                marker = '** ' if len(item.group(1)) > margin else '* '
                output.append(marker + lines[index][item.end():])
            elif not (lines[index][:1] in ' \t' and lines[index].strip()):
                break
            else:
                # Textile keeps an indented line inside the previous list item.
                output.append(lines[index])
            index += 1
        if index < len(lines) and lines[index].strip() and not re.match(r'\*+ ', lines[index]):
            output.append('\r\n' if output[-1].endswith('\r\n') else '\n')
    return ''.join(output)


def normalize_legacy_class_tables(value):
    """Close legacy Textile header rows before rendering with current Textile."""
    lines = []
    for line in value.splitlines(keepends=True):
        if line.lstrip(' \t').startswith('|'):
            line = line.lstrip(' \t')
            line = re.sub(r'[ \t]+(?=\r?$)', '', line, flags=re.M)
            line = re.sub(r'\|_\.[ \t]*(?=\r?$)', '|', line, flags=re.M)
            line = re.sub(r'\|[ \t]+(?=_\.)', '|', line)
        lines.append(line)
    return ''.join(lines)


def normalize_markdown_table_headers(value):
    """Adapt pipe tables for display, retaining prose before native headers."""
    lines = value.splitlines(keepends=True)
    output = []
    index = 0
    code_block = None

    def cells(line):
        row = line.rstrip('\r\n')
        if not row.startswith('|') or not row.endswith('|'):
            return None
        return [cell.strip() for cell in row[1:-1].split('|')]

    def matching_rows(start, width):
        for row_line in lines[start:]:
            row = cells(row_line)
            if row is None:
                break
            if len(row) != width:
                return False
        return True

    while index < len(lines):
        line = lines[index]
        paragraph_start = index == 0 or not lines[index - 1].strip()
        block = re.match(
            r'^(bc|pre|p|h[1-6]|bq|notextile)'
            r'(?:\([^\r\n)]*\)|\{[^\r\n}]*\}|\[[^\r\n\]]*\]|[<>=()])*'
            r'(\.\.?)(?:\s|$)', line) if paragraph_start else None
        if block:
            code_block = (('extended' if block.group(2) == '..' else 'single')
                          if block.group(1) in ('bc', 'pre', 'notextile') else None)
        elif not line.strip() and code_block == 'single':
            code_block = None
        at_start = index == 0 or cells(lines[index - 1]) is None
        # Textile can discard the preceding prose when a native header starts
        # in the same paragraph. Insert a display-only block boundary for an
        # unambiguous header and matching data row; leave code blocks intact.
        if at_start and not code_block and index + 1 < len(lines):
            header, first_row = cells(line), cells(lines[index + 1])
            previous = lines[index - 1].strip() if index else ''
            declaration = re.fullmatch(r'table(?:\([^)]*\)|\{[^}]*\}|\[[^]]*\]|[<>=()])*\.', previous)
            if (header and first_row and len(header) >= 2
                    and len(header) == len(first_row)
                    and all(cell.startswith('_.') for cell in header)
                    and matching_rows(index + 1, len(header))
                    and previous and not declaration):
                output.append('\r\n' if line.endswith('\r\n') else '\n')
        if at_start and not code_block and index + 2 < len(lines):
            header, separator, first_row = (cells(lines[index + offset]) for offset in range(3))
            if (header and separator and first_row and len(header) >= 2
                    and len(header) == len(separator) == len(first_row)
                    and all(cell and not cell.startswith('_.') for cell in header)
                    and all(re.fullmatch(r':?-{3,}:?', cell) for cell in separator)
                    and matching_rows(index + 2, len(header))):
                ending = '\r\n' if line.endswith('\r\n') else '\n'
                if index and lines[index - 1].strip():
                    output.append(ending)
                output.append('|' + '|'.join('_. ' + cell for cell in header) + '|' + ending)
                index += 2
                continue
        output.append(line)
        index += 1
    return ''.join(output)


def normalize_legacy_negative_penalties(value):
    """Disambiguate legacy minus signs from Textile em dashes in rule text.

    Match only an isolated numeric penalty/size modifier. Never rewrite URL
    IDs, numeric ranges (01--80), or ordinary prose dashes. Source stays intact.
    """
    return re.sub(r'(?<![\w/\-])--(?=\d+\s+(?:penalty|competence penalty|size|tamanho|de penalidade)\b)', '-', value)


def update_html_cache_attributes(object, *args, normalize_source=True):
    for attr_name in args:
        if isinstance(attr_name, tuple):
            attr_name, html_attr_name = attr_name
        else:
            html_attr_name = '%s_html' % attr_name
        value = getattr(object, attr_name)

        if normalize_source:
            # Legacy entries store the normalized Textile input.
            value = remove_special_chars(value, strict=True)
            setattr(object, attr_name, value)

        # Keep the persisted source intact; adapt only the rendering input.
        if attr_name in ('advancement', 'class_features'):
            value = normalize_legacy_class_tables(value)
        value = normalize_markdown_table_headers(value)
        value = normalize_legacy_negative_penalties(value)

        # apply textile
        value = escape(value)
        value = create_hr(value)
        value = create_links(value)

        value = normalize_legacy_bullet_lists(value)
        value = textile.textile(value)
        value = re.sub(r'\[errata\](.*?)\[new\](.*?)\[/errata\]',
                       r'<span class="errata-old">\1</span><span class="errata-new">\2</span>', value)

        # set it to '_html'
        setattr(object, html_attr_name, value)


def int_with_commas(x):
    if isinstance(x, Decimal):
        result = format(x, ',f')
        return result.rstrip('0').rstrip('.') if '.' in result else result
    if type(x) == (type(0.0)):
        x = int(x)
    if type(x) is not int:
        raise TypeError("Parameter must be an integer, got %s" % type(x).__name__)
    if x < 0:
        return '-' + int_with_commas(-x)
    result = ''
    while x >= 1000:
        x, r = divmod(x, 1000)
        result = ",%03d%s" % (r, result)
    return "%d%s" % (x, result)
