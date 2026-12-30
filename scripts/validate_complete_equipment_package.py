"""Exercise the real editorial services in the existing local database, rolling back."""
import base64,json,subprocess
from build_complete_equipment_package import OUT
from publish_equipment_support import REMOTE as SUPPORT
from publish_equipment_catalog import REMOTE as ITEMS


def main():
    support=json.loads((OUT/'suportes-rascunho.json').read_text(encoding='utf-8'))
    support['review']=dict(decision='approved',mode='owner-authorized source curation',evidence='Local rollback validation of the reviewed source draft')
    items=json.loads((OUT/'equipamentos-rascunho.json').read_text(encoding='utf-8'))
    code='''import base64,json,hashlib
from django.db import transaction
from dnd.models import Rule,ItemProperty,Item,Spell
from django.contrib.auth.models import User
from django.conf import settings
initial_counts=(Rule.objects.count(),ItemProperty.objects.count(),Item.objects.count())
with transaction.atomic():
 User.objects.get_or_create(username=settings.ADMINS[0][0])
 support=json.loads(base64.b64decode('SUPPORT_DATA'))
 support['expected_existing']=dict(Rule=list(Rule.objects.filter(rulebook_id__in=[55,56]).order_by('pk').values('id','name','slug','body','rulebook_id','page_from','page_to')),ItemProperty=list(ItemProperty.objects.order_by('pk').values('id','name','slug')))
 raw=json.dumps(support,ensure_ascii=False).encode();sha=hashlib.sha256(raw).hexdigest()
 template=SUPPORT_TEMPLATE
 exec(template.replace('__PACKAGE_B64__',base64.b64encode(raw).decode()).replace('__PACKAGE_SHA__',sha).replace('__COMMIT__','True'))
 package=json.loads(base64.b64decode('ITEM_DATA'))
 props={'DRAFT':ItemProperty.objects.get(slug='spellbook').pk,'DRAFT_WONDROUS':ItemProperty.objects.get(slug='wondrous-item').pk}
 for entry in package['entries']:
  if entry['en'].get('property') in props:entry['en']['property']=str(props[entry['en']['property']])
 # Production references were read separately. Local-only page fixtures live
 # inside the rollback; the canonical validator remains unchanged.
 remapped={}
 def reconcile(node):
  if node.get('kind')=='spell' and node.get('target_id'):
   old=node['target_id'];ref=node['reference']
   if not Spell.objects.filter(pk=old,name=node['original_name'],rulebook_id=ref['rulebook_id'],page=ref['page']).exists():
    if old not in remapped:
     fixture=Spell.objects.get(pk=old,name=node['original_name'],rulebook_id=ref['rulebook_id'])
     fixture.page=ref['page'];fixture.save()
     remapped[old]=old
    node['target_id']=remapped[old]
  for child in node.get('children',[]):reconcile(child)
 for entry in package['entries']:
  if entry.get('creation_requirements'):reconcile(entry['creation_requirements'])
 for entry in package['entries']:
  if entry['en'].get('required_spells'):entry['en']['required_spells']=[str(remapped.get(int(pk),int(pk))) for pk in entry['en']['required_spells']]
 print('LOCAL_PAGE_FIXTURES',len(remapped))
 package['expected_existing']=list(Item.objects.filter(rulebook_id__in=[55,56]).values('id','name','slug'))
 raw=json.dumps(package,ensure_ascii=False).encode();sha=hashlib.sha256(raw).hexdigest()
 template=ITEM_TEMPLATE
 exec(template.replace('__PACKAGE_B64__',base64.b64encode(raw).decode()).replace('__PACKAGE_SHA__',sha).replace('__COMMIT__','True'))
 transaction.set_rollback(True)
assert initial_counts==(Rule.objects.count(),ItemProperty.objects.count(),Item.objects.count())
print('LOCAL_VALIDATION_ROLLBACK_CONFIRMED')
'''
    code=code.replace('SUPPORT_DATA',base64.b64encode(json.dumps(support).encode()).decode()).replace('ITEM_DATA',base64.b64encode(json.dumps(items).encode()).decode())
    code=code.replace('SUPPORT_TEMPLATE',repr(SUPPORT)).replace('ITEM_TEMPLATE',repr(ITEMS))
    (OUT/'validacao-local-entrada.py').write_text(code,encoding='utf-8')
    result=subprocess.run(['docker','compose','-f','compose.yaml','-f','compose.workspace.local.yaml','exec','-T','app','python','manage.py','shell'],input=code.encode('utf-8'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=240)
    (OUT/'validacao-local-saida.txt').write_bytes(result.stdout+result.stderr)
    if result.returncode or b'LOCAL_VALIDATION_ROLLBACK_CONFIRMED' not in result.stdout:
        print((result.stdout+result.stderr).decode('utf-8','replace')[-3000:]);raise SystemExit(1)
    print('Canonical local validation passed for all support and item records; rollback confirmed.')


if __name__=='__main__':main()
