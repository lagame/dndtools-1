"""Crop identified original equipment illustrations at their common native scale.

The supplied English artwork is approximately 72 dpi. Render all crops at that
same scale; never enlarge a low-resolution source to pretend it is 150 dpi.
Reassemble only the original image tiles; preserve scale and source pixels.
"""
import hashlib,json
from pathlib import Path
import re
import unicodedata
import zipfile

import fitz

from build_complete_equipment_package import OUT,BASES
from assemble_complete_equipment import variants


# Printed source page and the exact artist credit printed on that page.
CROPS={
 'arcane_crimson_coat':(143,'R. Spencer'),
 'arcane_warlocks_scepter':(145,'E. Fiegenschuh'),
 'arcane_phoenix':(149,'M. Moore'),
 'divine_fallen_leaves':(92,'W. Reynolds'),
 'divine_wintermoon':(93,'W. England'),
 'divine_champion':(93,'W. England'),
 'divine_last_breath':(94,'W. England and W. Reynolds'),
 'divine_chromatic':(94,'W. England and W. Reynolds'),
 'divine_cornucopia':(95,'R. Spencer'),
 'divine_cudgel':(96,'W. England'),
 'divine_dawnstar':(96,'W. England'),
 'divine_seed_pouch':(97,'W. England and W. Reynolds'),
 'divine_blood_lord':(97,'W. England and W. Reynolds'),
 'divine_platinum':(98,'W. England'),
 'divine_hearthfire':(98,'W. England'),
 'divine_ancestral_virtue':(99,'W. England'),
 'divine_pipes':(99,'W. England'),
 'divine_reversal':(100,'W. England and R. Spencer'),
 'divine_recluse':(100,'W. England and R. Spencer'),
 'divine_ruby':(100,'W. England and R. Spencer'),
 'divine_resolute':(101,'W. England'),
 'divine_severed':(102,'W. England and W. Reynolds'),
 'divine_retribution':(102,'W. England and W. Reynolds'),
 'divine_virtue':(103,'W. England and W. Reynolds'),
 'divine_ancient_lore':(103,'W. England and W. Reynolds'),
 'divine_stilled_tongue':(103,'W. England and W. Reynolds'),
 'divine_fauna':(104,'R. Spencer'),
 'divine_gaol':(105,'R. Spencer'),
 'divine_jetstream':(105,'R. Spencer'),
 'divine_pain':(106,'R. Spencer'),
 'divine_planar':(106,'R. Spencer'),
 'divine_storms':(106,'R. Spencer'),
}

TILES={
 'arcane_crimson_coat':[992,993,994],
 'arcane_warlocks_scepter':[1005],
 'arcane_phoenix':[1019,1018,1020],
 'divine_fallen_leaves':[454,455,456],
 'divine_wintermoon':[482,483],'divine_champion':[480,481],
 'divine_last_breath':[497,498,499,505],'divine_chromatic':[500,501,503],
 'divine_cornucopia':[518,517,519],
 'divine_cudgel':[531,532,526],'divine_dawnstar':[533,524,1482,525],
 'divine_seed_pouch':[540],'divine_blood_lord':[541,542],
 'divine_platinum':[562,563,1487,549,551],'divine_hearthfire':[559,560,561],
 'divine_ancestral_virtue':[580,578,581,582],'divine_pipes':[583,584,585],
 'divine_reversal':[594,596],'divine_recluse':[595],'divine_ruby':[597],
 'divine_resolute':[612,613,617],'divine_severed':[629,630,631],
 'divine_retribution':[632,633],
 'divine_virtue':[669,670],'divine_ancient_lore':[659,660,661],
 'divine_stilled_tongue':[666,667,668],'divine_fauna':[676,677,678],
 'divine_gaol':[694,696,699],'divine_jetstream':[689,690,691,692],
 'divine_pain':[710,711,712,713,719,723],
 'divine_planar':[714,715,716,724],
 'divine_storms':[720,721,722,723,724,725],
}


def tile_clip(key,xref,rect):
    # Three touching illustrations share flattened raster patches on CD p.106.
    # The boundaries below lie in blank paper between the separate objects.
    if xref==723:
        rect.y1=min(rect.y1,325) if key=='divine_pain' else rect.y1
        rect.y0=max(rect.y0,325) if key=='divine_storms' else rect.y0
    if xref==724:
        rect.y0=max(rect.y0,620) if key=='divine_planar' else rect.y0
        rect.y1=min(rect.y1,620) if key=='divine_storms' else rect.y1
    return rect


def extract():
    sources=json.loads((OUT/'fontes.json').read_text(encoding='utf-8'));results=[]
    for book in ['arcane','divine']:
        source=sources[book+'-en'];path=Path(source['path'])
        assert hashlib.sha256(path.read_bytes()).hexdigest()==source['sha256']
        target=OUT/'artes'/book;target.mkdir(parents=True,exist_ok=True)
        with fitz.open(path) as doc:
            for key,(printed,credit) in CROPS.items():
                if not key.startswith(book+'_'):continue
                original=doc[printed];selected=[]
                for info in original.get_image_info(xrefs=True):
                    if info['xref'] in TILES[key]:selected.append(info)
                assert {i['xref'] for i in selected}==set(TILES[key]),key
                native_min=min(min(i['width']*72/(i['bbox'][2]-i['bbox'][0]),i['height']*72/(i['bbox'][3]-i['bbox'][1])) for i in selected)
                assert native_min>=71,(key,'A source tile is below the common native scale')
                with fitz.open() as art_doc:
                    page=art_doc.new_page(width=original.rect.width,height=original.rect.height)
                    clip=fitz.Rect()
                    for info in selected:
                        bounds=fitz.Rect(info['bbox']);part=tile_clip(key,info['xref'],fitz.Rect(bounds));clip|=part
                        data=doc.extract_image(info['xref']);image_bytes=data['image']
                        if data.get('smask'):
                            image_bytes=fitz.Pixmap(fitz.Pixmap(doc,info['xref']),fitz.Pixmap(doc,data['smask'])).tobytes('png')
                        if part==bounds:
                            page.insert_image(bounds,stream=image_bytes,keep_proportion=False)
                        else:
                            with fitz.open() as tile_doc:
                                p=tile_doc.new_page(width=original.rect.width,height=original.rect.height)
                                p.insert_image(bounds,stream=image_bytes,keep_proportion=False)
                                page.show_pdf_page(part,tile_doc,0,clip=part,keep_proportion=False)
                    if key=='divine_pain':
                        # A neighbouring wooden staff/aura is flattened into the
                        # right bottom of these source tiles; the pain staff is
                        # wholly to the left of this blank-paper boundary.
                        page.draw_rect(fitz.Rect(350,310,418,510),color=None,fill=(1,1,1),overlay=True)
                        clip.y0=max(clip.y0,23);clip.y1=min(clip.y1,500)
                    if key=='divine_virtue':
                        # Preserve the tall central crossguard while excluding
                        # the unrelated page-header arch above the blade.
                        page.draw_rect(fitz.Rect(30,10,140,50),color=None,fill=(1,1,1),overlay=True)
                        page.draw_rect(fitz.Rect(210,10,535,50),color=None,fill=(1,1,1),overlay=True)
                        page.draw_rect(fitz.Rect(140,10,210,18),color=None,fill=(1,1,1),overlay=True)
                        clip.y0=18
                    # Source artwork ends above the decorative page footer.
                    if key in ('divine_planar','divine_storms','divine_stilled_tongue','divine_fauna','divine_pipes','divine_recluse'):
                        clip.y1=min(clip.y1,758)
                    clip=(clip+(-2,-2,2,2))&page.rect
                    pix=page.get_pixmap(matrix=fitz.Matrix(1,1),clip=clip,alpha=False)
                names=variants(next(b for b in BASES if b['key']==key),{})
                assert len(names)==1,(key,'Illustrated variant needs an explicit identity')
                name_en,name_pt=names[0]['en'],names[0]['pt']
                filename=re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',name_pt).encode('ascii','ignore').decode().lower()).strip('-')+'.png'
                pix.set_dpi(72,72);image=target/filename;pix.save(image)
                results.append(dict(key=key,book=book,printed_page=printed,pdf_page=printed+1,
                    name_en=name_en,name_pt_br=name_pt,source_pdf_file=path.name,source_pdf_path=str(path),
                    method='Original embedded raster tiles reassembled at their page positions and rendered without enlargement',
                    coordinate_system='PDF page points (1/72 inch), top-left origin',scale=1,
                    rect=list(clip),width=pix.width,height=pix.height,dpi=72,native_min_dpi=round(native_min,2),image_file=image.relative_to(OUT/'artes').as_posix(),
                    sha256=hashlib.sha256(image.read_bytes()).hexdigest(),source_sha256=source['sha256'],
                    source_book='Complete Arcane' if book=='arcane' else 'Complete Divine',credit=credit+' / Wizards of the Coast',
                    treatment='Original image tiles only, preserved page scale, common native 72 dpi; no upscaling',
                    source_image_xrefs=TILES[key],
                    native_images=[dict(xref=i['xref'],width=i['width'],height=i['height'],page_bbox=list(i['bbox'])) for i in selected],
                    context='Illustration depicts the item in use' if book=='arcane' else 'Original equipment illustration'))
    (OUT/'artes'/'recortes.json').write_text(json.dumps(dict(dpi=72,entries=results),ensure_ascii=False,indent=2),encoding='utf-8')
    for book in ['arcane','divine']:
        with zipfile.ZipFile(OUT/f'artes-complete-{book}-72dpi.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
            for row in results:
                if row['book']==book:z.write(OUT/'artes'/row['image_file'],Path(row['image_file']).name)
            z.writestr('creditos-e-fontes.json',json.dumps(dict(dpi=72,entries=[r for r in results if r['book']==book]),ensure_ascii=False,indent=2))
    print('Prepared',len(results),'original crops at common native 72 dpi.')


if __name__=='__main__':extract()
