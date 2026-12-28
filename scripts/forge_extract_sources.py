"""Reproducible PDF text/heading extraction and visual audit page preparation.

Extraction is evidence discovery, never an automatic editorial approval.
"""
import hashlib,json,re
from pathlib import Path
import fitz
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dndtools/dnd/tools/forge_data'
EVIDENCE=ROOT/'_artefatos-agentes/forge-data'
LIB=Path('C:/Users/Cris/Downloads/Campanha de Forgotten Realms (Atual)/Inglês')
SOURCES={
 'mic':(73,LIB/'DnD 3.5e - Magic Item Compendium (Premium Edition).pdf',1,list(range(5,16))+list(range(28,47))+[225,233,234,235]),
 'dmg':(4,Path('C:/Users/Cris/Desktop/impressao grafica/_arquivo-projetos/originais-em-ingles/DnD 3.5e - Dungeon Master_s Guide (Premium Edition).pdf'),1,list(range(217,227))),
 'xph':(65,LIB/'DnD 3.5e - Expanded Psionics Handbook.pdf',1,list(range(161,168))),
 'boed':(52,LIB/'DnD 3.5e - Book of Exalted Deeds.pdf',1,[112,113,114]),
 'pgf':(22,LIB/"DnD 3.5e - Player's Guide to Faerun.pdf",1,[120]),
}
def clean(s):
 return re.sub(r'(?<=\w)-\n(?=\w)','',s).replace('\ufb01','fi').replace('\ufb02','fl')
def main():
 EVIDENCE.mkdir(parents=True,exist_ok=True);manifest={};mic=[];entry=None
 for key,(book,path,offset,pages) in SOURCES.items():
  doc=fitz.open(path);sha=hashlib.sha256(path.read_bytes()).hexdigest();texts={}
  for page in pages:
   pdf=page+offset;p=doc[pdf-1];texts[str(page)]=clean(p.get_text())
   image=EVIDENCE/f'{key}-{page}.png'
   if not image.exists():p.get_pixmap(matrix=fitz.Matrix(1.6,1.6)).save(str(image))
   if key=='mic' and page<47:
    for block in p.get_text('dict')['blocks']:
     if 'lines' not in block:continue
     spans=[s for l in block['lines'] for s in l['spans']]
     if not spans:continue
     text=clean('\n'.join(''.join(s['text'] for s in l['spans']) for l in block['lines'])).strip()
     heading=any('Pterra' in s['font'] and 13<s['size']<15 for s in spans)
     if heading:
      if entry:mic.append(entry)
      entry={'heading':re.sub(r'\s+',' ',text),'page':page,'pdf_page':pdf,'text':'','pages':[page]}
     elif entry and any('Celestia' in s['font'] for s in spans):
      entry['text']+='\n'+text
      if page not in entry['pages']:entry['pages'].append(page)
  (EVIDENCE/f'{key}-pages.json').write_text(json.dumps(texts,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
  manifest[key]={'book_id':book,'filename':path.name,'sha256':sha,'printed_to_pdf_offset':offset,'pages_extracted':pages,'visual_reviewed_pages':[],'publisher':'Wizards of the Coast','edition':'D&D 3.5','extraction_is_review':False}
 if entry:mic.append(entry)
 (EVIDENCE/'mic-entries.json').write_text(json.dumps(mic,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 (OUT/'sources.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print({key:len(v['pages_extracted']) for key,v in manifest.items()});print('MIC headings',len(mic))
if __name__=='__main__':main()
