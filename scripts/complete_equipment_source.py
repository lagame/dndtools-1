"""Read the supplied Complete books without merging facing-page columns."""
import re
import unicodedata
import ast
from pathlib import Path


LIGATURES = {'ﬁ':'fi','ﬂ':'fl','ﬀ':'ff','ﬃ':'ffi','ﬄ':'ffl'}


def canonical_english(text):
    """Match the catalog normalizer without importing PDF tools or Django."""
    text = re.sub(r'(?<![\w/])[–−](?=\d)', '-', text)
    root = Path(__file__).resolve().parents[1]
    module = ast.parse((root/'dndtools/dnd/utilities.py').read_text(encoding='utf-8'))
    function = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'remove_special_chars')
    scope = {'re': re}
    exec(compile(ast.Module(body=[function], type_ignores=[]), 'canonical-source-normalization', 'exec'), scope)
    return scope['remove_special_chars'](text, strict=True)


def clean_line(spans):
    chars = [char for span in spans for char in span['chars']]
    result = []
    for index, char in enumerate(chars):
        if (char['c'] == ' ' and index and chars[index-1]['c'] in LIGATURES
                and char['bbox'][0] < chars[index-1]['bbox'][2] - .1):
            continue
        result.append(LIGATURES.get(char['c'], char['c']))
    return ''.join(result).replace('\u00ad','').strip()


def columns(path, first, last, language):
    import fitz
    result = []
    with fitz.open(path) as doc:
        for number in range(first,last+1):
            page = doc[number-1]
            rows = []
            for block in page.get_text('rawdict')['blocks']:
                for line in block.get('lines',[]):
                    spans = line['spans']
                    if not any('Celestia' in span['font'] and 7<span['size']<12 for span in spans):
                        continue
                    if line['bbox'][1]<35 or line['bbox'][3]>page.rect.height-24:
                        continue
                    text = clean_line(spans)
                    if not text:continue
                    gutter = (280 if number%2 else 312) if language=='pt' else (312 if number%2 else 280)
                    rows.append(dict(text=text,pdf_page=number,bbox=list(line['bbox']),
                        column=int(line['bbox'][0]>gutter),first_font=spans[0]['font']))
            rows.sort(key=lambda row:(row['column'],round(row['bbox'][1],1),row['bbox'][0]))
            for column in [0,1]:
                values=[row for row in rows if row['column']==column]
                margin=min((row['bbox'][0] for row in values),default=0)
                for row in values:
                    row['paragraph']=row['bbox'][0]>margin+5
                    result.append(row)
    return result


def name_key(text):
    for a,b in LIGATURES.items():text=text.replace(a,b)
    text=re.sub(r'-\s+','',text)
    text=unicodedata.normalize('NFKC',text).replace('’',"'").replace('›',"'")
    return ' '.join(text.casefold().split())


def find_header(rows, header):
    target=name_key(header)+':'
    found=[]
    for index in range(len(rows)):
        text=' '.join(row['text'] for row in rows[index:index+5])
        if name_key(text).startswith(target):found.append(index)
    if len(found)!=1:raise ValueError((header,'Expected one source heading',found))
    return found[0]


def joined(rows, compounds=()):
    paragraphs=[];text='';previous=None
    for row in rows:
        value=row['text']
        if row.get('paragraph') and text and not text.endswith('-') and previous and row['bbox'][0]>previous['bbox'][0]+5:
            paragraphs.append(text);text=''
        if text.endswith('-'):
            left=re.search(r'([\w]+)-$',text);right=re.match(r'([\w]+)',value)
            candidate=(left.group(1)+'-'+right.group(1)).casefold() if left and right else ''
            keep=bool(left and (any(c.isdigit() for c in left.group(1)) or candidate in compounds))
            text=text+value if keep else text[:-1]+value
        else:text+=(' ' if text else '')+value
        previous=row
    if text:paragraphs.append(text)
    return '\n\n'.join(re.sub(r'\s+',' ',value).strip() for value in paragraphs)
