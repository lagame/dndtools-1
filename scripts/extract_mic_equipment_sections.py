"""Read MIC entries in native three-column order, retaining source coordinates."""
import argparse,hashlib,json,re,unicodedata
from pathlib import Path

def normalized_heading(value):
 value=re.sub(r'\[[^]]*\]','',value)
 return ''.join(c for c in unicodedata.normalize('NFKD',value).casefold() if c.isalnum())

def source_lines(path,first,last):
 import fitz
 result=[]
 with fitz.open(path) as doc:
  for printed in range(first,last+1):
   page=doc[printed];rows=[];base=47.6 if printed%2 else 29.6
   for block_index,block in enumerate(page.get_text('dict')['blocks']):
    for line in block.get('lines',[]):
     spans=line['spans'];x0,y0,x1,y1=line['bbox']
     if abs(line.get('dir',(1,0))[0])<.95 or y0<32 or y1>742:continue
     if not any('Celestia' in s['font'] or ('Pterra' in s['font'] and s['size']>11) for s in spans):continue
     text=''.join(s['text'] for s in spans).strip()
     if not text:continue
     column=2 if x0>=base+319 else 1 if x0>=base+154 else 0
     rows.append(dict(text=text,printed_page=printed,pdf_page=printed+1,bbox=list(line['bbox']),column=column,block=block_index,
      heading=any('Pterra' in s['font'] and s['size']>11.5 for s in spans),fonts=[s['font'] for s in spans]))
   result.extend(sorted(rows,key=lambda r:(r['column'],round(r['bbox'][1],1),r['bbox'][0])))
 return result

def sections(rows):
 headings=[];i=0
 while i<len(rows):
  if not rows[i]['heading']:i+=1;continue
  begin=i;parts=[]
  while i<len(rows) and rows[i]['heading']:
   parts.append(rows[i]['text']);i+=1
  is_item=i<len(rows) and 'Price(ItemLevel):' in re.sub(r'\s+','',rows[i]['text'])
  headings.append((begin,i,' '.join(parts),is_item))
 result=[]
 for n,(begin,body_start,title,is_item) in enumerate(headings):
  if not is_item:continue
  end=headings[n+1][0] if n+1<len(headings) else len(rows)
  result.append(dict(title=title,key=normalized_heading(title),printed_page=rows[begin]['printed_page'],pdf_page=rows[begin]['pdf_page'],lines=rows[body_start:end]))
 return result

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--first',type=int,default=5);p.add_argument('--last',type=int,default=223);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
 rows=source_lines(args.source,args.first,args.last);entries=sections(rows)
 with args.output.open('x',encoding='utf-8') as f:json.dump(dict(source=str(args.source),source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),entries=entries),f,ensure_ascii=False,indent=2)
 print('Extracted',len(entries),'source headings in three-column reading order;manual source review still required.')
