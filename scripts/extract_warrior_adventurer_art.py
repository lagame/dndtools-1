"""Separate original raster illustrations; preserve proportions at a common real scale."""
import hashlib,json,re,unicodedata,zipfile
from math import floor
from pathlib import Path
import fitz
from build_warrior_adventurer_equipment import OUT

# All crops use PDF page points. Polygons exclude neighbouring objects while
# preserving the original artwork inside; no missing portions are reconstructed.
DPI=72  # Use the sharper supplied PT vial raster at the EN page scale; never upscale.
CROPS={
 'warrior_unending':(134,[202,140,416,623]),'warrior_dawn':(135,[88,322,466,483]),
 'warrior_blowgun':(155,[(73,74),(310,74),(310,97),(278,97),(274,135),(247,135),(250,99),(73,99)]),'warrior_darts':(155,[107,115,179,138]),
 'warrior_bolas':(155,[(339,60),(362,60),(410,135),(456,222),(497,292),(505,327),(479,365),(454,365),(445,330),(408,277),(372,221),(348,147)]),
 'warrior_boomerang':(155,[(190,269),(199,235),(210,198),(233,176),(262,170),(340,172),(341,194),(270,199),(239,216),(222,250),(212,275)]),
 'warrior_tortoise':(155,[81,271,205,347]),'warrior_buckler_axe':(155,[255,233,363,343]),
 'warrior_greatspear':(156,[110,76,430,115]),'warrior_dire_pick':(156,[(208,133),(337,133),(339,121),(368,121),(369,164),(355,201),(339,231),(329,228),(335,195),(341,160),(208,160)]),
 'warrior_maul':(156,[130,167,315,237]),'warrior_double_hammer':(156,[114,241,352,295]),
 'warrior_warmace':(156,[397,138,446,296]),'warrior_poleaxe':(156,[115,295,446,369]),
 'warrior_greatbow':(156,[470,64,532,369]),
 'warrior_mancatcher':(157,[71,403,485,485]),'warrior_lajatang':(157,[70,481,375,540]),
 'warrior_lightblade':(157,[115,568,289,604]),'warrior_thinblade':(157,[73,630,327,684]),
 'warrior_scourge':(157,[(397,484),(433,484),(451,512),(477,568),(473,627),(448,680),(431,712),(390,712),(358,681),(358,638),(377,580),(397,541)]),
 'adventurer_longstaff':(117,[(40,60),(83,60),(81,293),(78,343),(78,680),(89,706),(83,726),(40,726)]),
 'adventurer_longaxe':(117,[(95,70),(134,64),(157,80),(202,75),(230,65),(258,72),(265,133),(246,190),(208,205),(197,208),(203,390),(194,489),(187,563),(159,568),(148,548),(155,370),(162,204),(134,205),(105,185),(91,133)]),
 'adventurer_quickblade':(117,[(102,201),(123,200),(125,221),(151,222),(166,255),(161,296),(144,323),(129,337),(125,426),(127,529),(146,624),(168,675),(149,684),(121,638),(101,561),(90,480),(83,396),(83,343),(74,327),(77,302),(99,297),(99,245)]),
 'adventurer_broadblade':(117,[(268,162),(293,160),(299,207),(290,256),(294,275),(308,283),(313,307),(293,320),(298,391),(298,494),(289,563),(270,625),(249,610),(230,572),(222,503),(221,419),(225,347),(226,319),(210,310),(212,287),(248,273),(264,265)]),
 'adventurer_barbed_dagger':(117,[(208,390),(234,388),(239,421),(240,450),(242,478),(238,501),(240,519),(232,532),(237,565),(244,593),(260,639),(279,709),(266,722),(233,708),(214,683),(190,650),(176,617),(174,579),(179,546),(200,527),(205,504),(200,479),(204,445),(200,420)]),
 'adventurer_retainer':(120,[(73,81),(117,73),(196,73),(211,92),(209,126),(181,146),(151,149),(115,149),(99,193),(74,197),(70,177),(78,143),(94,127),(93,103)]),'adventurer_tooth':(120,[216,64,314,151]),
 'generic_weapon_capsule':(120,[103,183,154,416]),'generic_triple_weapon_capsule':(120,[165,152,219,457]),
 'adventurer_animal_kit':(123,[(40,54),(503,54),(503,93),(242,93),(240,250),(43,253)]),
 'adventurer_forgery':(123,[(39,254),(137,254),(171,291),(318,290),(453,286),(460,332),(516,333),(516,378),(317,380),(317,387),(39,387)]),
 'adventurer_longspoon_masterwork':(123,[241,91,506,289]),
 'adventurer_drum':(125,[(48,67),(126,54),(154,83),(156,128),(135,157),(70,173),(40,134),(43,88)]),
 'adventurer_fiddle':(125,[(135,155),(170,128),(194,124),(204,57),(227,52),(244,104),(293,47),(314,57),(246,151),(243,223),(220,227),(215,203),(197,221),(153,215),(130,183)]),
 'adventurer_flute':(125,[(307,94),(506,52),(512,78),(311,120)]),
 'adventurer_lute':(125,[(277,111),(312,111),(312,166),(306,209),(326,237),(331,275),(308,289),(274,288),(255,262),(256,230),(276,208)]),
 'adventurer_horn':(125,[(388,96),(468,87),(523,111),(524,248),(450,257),(393,232),(352,197),(359,143)]),
 'adventurer_harp':(125,[(40,207),(64,187),(117,188),(153,215),(158,240),(122,255),(106,279),(116,326),(92,348),(72,324),(56,277)]),
 'adventurer_lyre':(125,[133,258,246,381]),'adventurer_panpipes':(125,[250,285,378,390]),
 'adventurer_mandolin':(125,[(324,234),(343,217),(381,244),(418,263),(460,265),(494,297),(503,350),(480,383),(426,386),(382,352),(374,303),(348,267)]),
 'adventurer_beastskin':(128,[0,0,594,783]),'adventurer_leopard':(129,[0,479,373,737]),
 'adventurer_defense':(129,[392,45,540,512]),'adventurer_songblade':(130,[(67,174),(456,174),(456,413),(54,413),(54,300),(67,300)]),
 'adventurer_lockpicking':(130,[287,433,562,653]),'adventurer_lies':(134,[142,129,483,461]),
 'adventurer_spectacles':(135,[148,304,388,564]),'adventurer_gasp':(136,[216,153,405,461]),
}
CREDITS={('warrior',134):'M. Smylie',('adventurer',117):'W. England',('adventurer',120):'W. England',
 ('adventurer',123):'W. England',('adventurer',125):'W. England',('adventurer',129):'E. Cox and R. Spencer',
 ('adventurer',130):'R. Spencer',('adventurer',134):'R. Spencer',('adventurer',135):'R. Spencer',('adventurer',136):'D. Kovacs'}


def extract():
    sources=json.loads((OUT/'fontes.json').read_text(encoding='utf-8'))
    described=json.loads((OUT/'equipamentos-descritos-rascunho.json').read_text(encoding='utf-8'))['entries']
    identities={r['key']:r for r in described};results=[]
    target=OUT/'artes';target.mkdir(exist_ok=True)
    for key,(printed,region) in CROPS.items():
        book='warrior' if key.startswith('warrior_') else 'adventurer'
        language='pt' if key=='adventurer_gasp' else 'en'
        source=sources[book+'-'+language];path=Path(source['path'])
        assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256']
        item=identities.get(key)
        # A masterwork longspoon set shares the tools in the source illustration.
        assigned=item is not None
        name=item['pt_br']['name'] if item else ('Cápsula para arma - ilustração genérica' if key=='generic_weapon_capsule' else 'Cápsula tripla para arma - ilustração genérica')
        polygon=region if isinstance(region[0],tuple) else None
        clip=fitz.Rect(min(p[0] for p in polygon),min(p[1] for p in polygon),max(p[0] for p in polygon),max(p[1] for p in polygon)) if polygon else fitz.Rect(region)
        with fitz.open(path) as doc:
            original=doc[printed+(3 if language=='pt' else 0)];selected=[]
            for info in original.get_image_info(xrefs=True):
                if key=='adventurer_gasp':
                    if info['xref']!=1003:continue
                    info=dict(info,source_bbox=list(info['bbox']),bbox=[219,156,402,458])
                rect=fitz.Rect(info['bbox'])
                if (rect & clip).is_empty:continue
                is_background=rect.width>550 and rect.height>750
                if is_background and key!='adventurer_beastskin':continue
                if key=='adventurer_beastskin' and not (info['width']==601 and info['height']==802):continue
                selected.append(info)
            assert selected,key
            native_min=min(min(i['width']*72/(i['bbox'][2]-i['bbox'][0]),i['height']*72/(i['bbox'][3]-i['bbox'][1])) for i in selected)
            # PDF point bounds are fractional. Permit only the unavoidable
            # subpixel rounding at native scale, never enlargement of raster data.
            assert all(i['width']>=floor((i['bbox'][2]-i['bbox'][0])*DPI/72)
                       and i['height']>=floor((i['bbox'][3]-i['bbox'][1])*DPI/72) for i in selected),(key,native_min)
            with fitz.open() as art:
                page=art.new_page(width=original.rect.width,height=original.rect.height)
                for info in selected:
                    data=doc.extract_image(info['xref']);blob=data['image']
                    if data.get('smask'):blob=fitz.Pixmap(fitz.Pixmap(doc,info['xref']),fitz.Pixmap(doc,data['smask'])).tobytes('png')
                    page.insert_image(fitz.Rect(info['bbox']),stream=blob,keep_proportion=False)
                if polygon:
                    shape=page.new_shape();shape.draw_rect(page.rect);shape.draw_polyline([*polygon,polygon[0]])
                    shape.finish(color=None,fill=(1,1,1),even_odd=True);shape.commit()
                pix=page.get_pixmap(matrix=fitz.Matrix(DPI/72,DPI/72),clip=clip & page.rect,alpha=False)
                pix.set_dpi(DPI,DPI)
                filename=re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode().lower()).strip('-')+'.png'
                folder=target/book;folder.mkdir(exist_ok=True);dest=folder/filename;pix.save(dest)
            credit=CREDITS.get((book,printed),'Wizards of the Coast; individual artist not identified on the source page')
            results.append(dict(key=key,book=book,assigned=assigned,name_en=item['en']['name'] if item else None,name_pt_br=name,
                image_file=f'{book}/{filename}',sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),width=pix.width,height=pix.height,
                dpi=DPI,native_min_dpi=native_min,source_book='Complete '+book.title()+(' (Portuguese edition)' if language=='pt' else ''),printed_page=printed,pdf_page=printed+(4 if language=='pt' else 1),
                source_pdf_file=path.name,source_sha256=source['sha256'],credit=credit,clip=list(clip),polygon=polygon,
                native_images=[dict(xref=i['xref'],width=i['width'],height=i['height'],page_bbox=list(i['bbox']),source_bbox=i.get('source_bbox',i['bbox'])) for i in selected],
                context=('Illustration depicts equipment in use' if key in ('warrior_unending','adventurer_beastskin','adventurer_lies','adventurer_leopard') else 'Original identified equipment illustration') if assigned else 'Generic weapon capsule illustration; no reagent identified; not linked to a specific priced capsule',
                treatment='Original raster tiles, common real 72 dpi at EN page scale, proportional crop; no upscaling or reconstructed artwork'+('; sharper PT raster placed at the equivalent EN illustration bounds' if language=='pt' else '')))
    (target/'recortes.json').write_text(json.dumps(dict(dpi=DPI,entries=results),ensure_ascii=False,indent=2),encoding='utf-8')
    for book in ('warrior','adventurer'):
        rows=[r for r in results if r['book']==book]
        with zipfile.ZipFile(OUT/f'artes-complete-{book}-{DPI}dpi.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
            for row in rows:z.write(target/row['image_file'],Path(row['image_file']).name)
            z.writestr('creditos-e-fontes.json',json.dumps(dict(dpi=DPI,entries=rows),ensure_ascii=False,indent=2))
    print('Extracted',len(results),'separate original images;',sum(r['assigned'] for r in results),'identified catalog associations; DPI',DPI)


if __name__=='__main__':extract()
