"""Export only public item catalog data through a read-only DB transaction."""
import argparse,hashlib,json,subprocess
from pathlib import Path

PROGRAM = r'''
import os,json,re
re._MAXCACHE=10000
os.environ.setdefault('DJANGO_SETTINGS_MODULE','dndproject.settings')
import django;django.setup()
from django.db import connection,transaction
from dnd.models import Item,PublishedTranslation
from datetime import datetime,timezone
with connection.cursor() as cur:cur.execute('SET SESSION TRANSACTION READ ONLY')
with transaction.atomic():
 items=list(Item.objects.filter(type__in=['ENH','MUN']).select_related('rulebook','property','body_slot','activation','aura').prefetch_related('required_feats','required_spells','aura_schools').order_by('id'))
 translations={r.target_pk:r.payload for r in PublishedTranslation.objects.filter(resource='Item',locale='pt-br',target_pk__in=[i.pk for i in items])}
 rows=[]
 for i in items:
  fields={f.attname:getattr(i,f.attname) for f in Item._meta.concrete_fields if f.name!='description_html'}
  fields.update(url=i.get_absolute_url(),rulebook={'id':i.rulebook_id,'name':i.rulebook.name,'slug':i.rulebook.slug},translation=translations.get(i.pk),
    property_name=str(i.property) if i.property_id else None,property_slug=i.property.slug if i.property_id else None,
    body_slot_name=str(i.body_slot) if i.body_slot_id else None,body_slot_slug=i.body_slot.slug if i.body_slot_id else None,
    required_feats=[{'id':f.pk,'name':f.name,'url':f.get_absolute_url()} for f in i.required_feats.all()],
    required_spells=[{'id':s.pk,'name':s.name,'rulebook_id':s.rulebook_id,'page':s.page,'url':s.get_absolute_url()} for s in i.required_spells.all()])
  try:
   cr=i.creation_requirements;fields['reviewed_creation_requirements']={'requirements':cr.requirements,'source':cr.source,'source_digest':cr.source_digest}
  except Item.creation_requirements.RelatedObjectDoesNotExist:pass
  rows.append(fields)
 result={'captured_utc':datetime.now(timezone.utc).isoformat(),'read_only':True,'public_fields_only':True,'items':rows}
print('RESULT='+json.dumps(result,ensure_ascii=False,default=str))
'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--output',default='dndtools/dnd/tools/forge_data/catalog_snapshot.json');args=p.parse_args()
 compose=['docker','compose','-p','dndtools']
 for f in ('compose.yaml','compose.tunnel.yaml','compose.forum.prod.yaml'):compose+=['-f','/opt/dndtools/'+f]
 program='import subprocess\np=subprocess.run('+repr(compose+['exec','-T','app','python','-B','-'])+',input='+repr(PROGRAM)+',text=True,capture_output=True,cwd="/opt/dndtools",timeout=580)\nprint(p.stdout,end="")\nif p.returncode:raise RuntimeError(p.stderr[-3000:])\n'
 result=subprocess.run(['ssh','-i',str(Path.home()/'.ssh/dndtools_deploy_ed25519'),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','root@157.180.79.239','python3','-B','-'],input=program,text=True,encoding='utf8',capture_output=True,timeout=600)
 if result.returncode:raise RuntimeError(result.stderr[-3000:])
 data=json.loads(result.stdout.rsplit('RESULT=',1)[1]);out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'counts':{t:sum(x['type']==t for x in data['items']) for t in ('ENH','MUN')},'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'path':str(out)}))
if __name__=='__main__':main()
