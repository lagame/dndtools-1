"""Extract the 17 identified DMG equipment illustrations from the supplied PDFs.

Prefer the higher-resolution PT-BR embedded art, preserving the illustration's
aspect ratio. Normalize the delivery to 150 dpi at the artwork's English page
scale so a different typesetting layout does not change apparent item sizes.
No generated art, reconstruction, source PDF changes, database writes or deploys.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
from io import BytesIO
import json
from pathlib import Path
import zipfile

import fitz
from PIL import Image, ImageDraw, ImageFont

from extract_phb_equipment_illustrations import digest, gallery, json_bytes, write_owned


ROOT = Path(__file__).resolve().parents[1]
PT = Path(r"C:\Users\Cris\Downloads\dd-3e-livro-do-mestre-3-5-v-alta-resolucao-biblioteca-elfica.pdf")
EN = Path(r"C:\Users\Cris\Downloads\Campanha de Forgotten Realms (Atual)\Inglês\DnD 3.5e - Dungeon Master_s Guide (Premium Edition).pdf")
DPI = 150
COLLECTION = "dmg-original-art-page-scale-150dpi"
# slug, PT name, exact EN caption, PT page/xref, EN page/xref, credited artist, category.
SPECS = [
    ("cota-de-malha-elfica", "Cota de malha élfica", "Elven chain", 224, 823, 221, 659, "Todd Lockwood", "armaduras"),
    ("vingadora-sagrada", "Vingadora sagrada", "Holy avenger", 232, 843, 227, 674, "Wayne Reynolds (assinatura; página credita David Martin e Wayne Reynolds)", "armas"),
    ("lingua-flamejante", "Língua flamejante", "Flame tongue", 232, 847, 227, 675, "David Martin e Wayne Reynolds (crédito conjunto da página)", "armas"),
    ("pocoes", "Poções (conjunto ilustrativo)", "Potions", 233, 853, 230, 682, "Wayne Reynolds", "objetos"),
    ("anel-dos-tres-desejos", "Anel dos três desejos", "Ring of three wishes", 236, 863, 234, 692, "Wayne Reynolds", "objetos"),
    ("bastoes-imoveis", "Bastões imóveis em uso", "Using multiple immovable rods", 238, 871, 236, 697, "Sam Wood", "objetos"),
    ("cajado-de-frio", "Cajado de frio", "Staff of frost", 248, 893, 245, 720, "Wayne Reynolds", "objetos"),
    ("cajado-da-terra-e-pedras", "Cajado da terra e pedras", "Staff of earth and stone", 249, 897, 245, 720, "Wayne Reynolds", "objetos"),
    ("bola-de-cristal", "Bola de cristal", "Crystal ball", 252, 907, 254, 742, "Wayne Reynolds", "objetos"),
    ("elmo-brilhante", "Elmo brilhante", "Helm of brilliance", 256, 919, 260, 756, "Wayne Reynolds", "objetos"),
    ("escaravelho-da-protecao", "Escaravelho da proteção", "Scarab of protection", 257, 925, 268, 782, "David Martin", "objetos"),
    ("manto-da-aranha", "Manto da aranha", "Cloak of arachnida", 262, 939, 253, 739, "Wayne Reynolds", "objetos"),
    ("pedras-ionicas", "Pedras iônicas", "Ioun stones", 264, 947, 262, 762, "David Martin", "objetos"),
    ("periapto-da-saude", "Periapto da saúde", "Periapt of health", 265, 953, 264, 769, "Wayne Reynolds", "objetos"),
    ("robe-dos-olhos", "Robe dos olhos", "Robe of eyes", 267, 961, 266, 776, "Wayne Reynolds", "objetos"),
    ("baralho-das-surpresas", "Baralho das surpresas", "Deck of many things", 281, 993, 279, 811, "Wayne Reynolds", "objetos"),
    ("livro-da-escuridao-perversa", "Livro da escuridão perversa", "Book of vile darkness", 283, 1001, 278, 807, "Wayne Reynolds", "objetos"),
]
# The two staff paintings are baked into EN xref 720. These placements were
# matched against the PT originals and inspected on the English page, not guessed
# from a weapon's real-world length. Values are native pixels of EN xref 720.
STAFF_REFERENCE = {
    "cajado-de-frio": [1292, 157, 1679, 861],
    "cajado-da-terra-e-pedras": [192, 1142, 661, 2186],
}
NOTES = {
    "pocoes": ["A legenda é genérica. Cores dos líquidos não identificam magias ou tipos de poção.",
                "Frascos se sobrepõem e há névoa pintada à frente; separar integralmente exigiria reconstrução."],
    "bastoes-imoveis": ["Figura contextual de vários bastões imóveis sendo usados por uma personagem; o corpo não foi removido nem reconstruído."],
    "pedras-ionicas": ["Conjunto contextual de pedras flutuando ao redor de uma cabeça, como no original; a arte não mostra individualmente todas as variantes da tabela."],
    "baralho-das-surpresas": ["Cartas e baralho se sobrepõem; o conjunto conserva todas as partes visíveis sem reconstruir cartas encobertas."],
    "cota-de-malha-elfica": ["Armadura mostrada vestida, conforme a ilustração original."],
    "elmo-brilhante": ["Elmo mostrado na cabeça, conforme o original; não reconstruir regiões encobertas."],
    "periapto-da-saude": ["Periapto mostrado em uso; não recortar uma joia incompleta nem reconstruir cabelo/cordão."],
    "robe-dos-olhos": ["Robe mostrado vestido; mantida a personagem para preservar o desenho completo."],
    "manto-da-aranha": ["Manto mostrado em uso, com partes da personagem preservadas conforme a fonte."],
}


def image_rgb(document, xref):
    native = fitz.Pixmap(document, xref)
    original_space = native.colorspace.name
    rgb = fitz.Pixmap(fitz.csRGB, native)
    return Image.frombytes("RGB", (rgb.width, rgb.height), rgb.samples), original_space


def placement(page, xref):
    # This also finds the images nested inside Forms in the Portuguese edition.
    rows = [i for i in page.get_image_info(xrefs=True) if i["xref"] == xref]
    if len(rows) != 1:
        raise ValueError(f"Identidade/posição ambígua do xref {xref} na página {page.number + 1}.")
    return fitz.Rect(rows[0]["bbox"])


def package(out, names, expected):
    data = BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name in names:
            z.write(out / name, name)
    write_owned(out / "livro-do-mestre-equipamentos-150dpi.zip", data.getvalue(), expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pt-pdf", type=Path, default=PT)
    parser.add_argument("--en-pdf", type=Path, default=EN)
    parser.add_argument("--output", type=Path, default=ROOT / "output/ilustracoes-equipamentos/dmg")
    parser.add_argument("--record-visual-review", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    manifest_path = out / "manifest.json"
    previous_raw = manifest_path.read_bytes() if manifest_path.exists() else None
    previous = json.loads(previous_raw) if previous_raw else {}
    expected = previous.get("artifact_sha256", {})
    old_entries = {e["file_name"]: e for e in previous.get("entries", [])}
    archive = out / "livro-do-mestre-equipamentos-150dpi.zip"
    archive_hash = None
    if archive.exists():
        if not previous_raw:
            raise FileExistsError("ZIP existente sem manifesto de propriedade.")
        with zipfile.ZipFile(archive) as z:
            assert set(z.namelist()) == set(previous["package_files"])
            for name in z.namelist():
                reference = digest(previous_raw) if name == "manifest.json" else expected.get(name)
                assert digest(z.read(name)) == reference, name
        archive_hash = digest(archive.read_bytes())
    if args.record_visual_review:
        assert len(old_entries) == 17
        for name, entry in old_entries.items():
            assert digest((out / name).read_bytes()) == entry["output"]["sha256"]
            entry["validation"].update(final_png_opened_and_visually_reviewed=True,
                                       checked_at_utc=datetime.now(timezone.utc).isoformat())
        previous["visual_review"] = "all_final_pngs_reviewed"
        write_owned(manifest_path, json_bytes(previous), digest(previous_raw))
        package(out, previous["package_files"], archive_hash)
        print(json.dumps({"visual_review_recorded": 17}))
        return

    artifacts, entries = {}, []
    sources = {"pt-br": {"file": str(args.pt_pdf.resolve()), "sha256": digest(args.pt_pdf.read_bytes())},
               "en": {"file": str(args.en_pdf.resolve()), "sha256": digest(args.en_pdf.read_bytes())}}
    with fitz.open(args.pt_pdf) as pt, fitz.open(args.en_pdf) as en:
        for slug, name_pt, name_en, pt_pg, pt_xref, en_pg, en_xref, artist, category in SPECS:
            original, colorspace = image_rgb(pt, pt_xref)
            native_en, _ = image_rgb(en, en_xref)
            pt_placement = placement(pt[pt_pg - 1], pt_xref)
            en_placement = placement(en[en_pg - 1], en_xref)
            canonical = en_placement
            if slug in STAFF_REFERENCE:
                x0, y0, x1, y1 = STAFF_REFERENCE[slug]
                canonical = fitz.Rect(en_placement.x0 + x0 / native_en.width * en_placement.width,
                                      en_placement.y0 + y0 / native_en.height * en_placement.height,
                                      en_placement.x0 + x1 / native_en.width * en_placement.width,
                                      en_placement.y0 + y1 / native_en.height * en_placement.height)
            scale = min(canonical.width * DPI / 72 / original.width,
                        canonical.height * DPI / 72 / original.height)
            assert scale <= 1, "Não ampliar a fonte para aparentar detalhe."
            size = (round(original.width * scale), round(original.height * scale))
            normalized = original.resize(size, Image.Resampling.LANCZOS).convert("RGBA")
            data = BytesIO()
            normalized.save(data, "PNG", dpi=(DPI, DPI))
            filename = f"padronizados/{slug}.png"
            payload = data.getvalue()
            artifacts[filename] = payload
            old = old_entries.get(filename)
            reviewed = old and old["output"]["sha256"] == digest(payload) and old["validation"]["final_png_opened_and_visually_reviewed"]
            entries.append({
                "collection_id": COLLECTION, "file_name": filename, "name_pt_br": name_pt, "name_en": name_en,
                "category": category,
                "source": {"book": "Livro do Mestre, D&D 3.5 (PDF em português fornecido pelo usuário)",
                           "pdf_file": args.pt_pdf.name, "pdf_path": str(args.pt_pdf.resolve()),
                           "pdf_sha256": sources["pt-br"]["sha256"], "printed_page": pt_pg - 4,
                           "pdf_page_1_based": pt_pg, "pdf_page_index_0_based": pt_pg - 1,
                           "embedded_image": {"xref": pt_xref, "dimensions_pixels": {"width": original.width, "height": original.height},
                                              "placement_page_points": list(pt_placement), "colorspace": colorspace},
                           "illustrator_credit": artist + " / Wizards of the Coast"},
                "canonical_reference": {"book": "Dungeon Master's Guide (Premium Edition), D&D 3.5",
                                        "pdf_file": args.en_pdf.name, "pdf_sha256": sources["en"]["sha256"],
                                        "pdf_page_1_based": en_pg, "printed_page": en_pg - 1, "xref": en_xref,
                                        "native_dimensions_pixels": {"width": native_en.width, "height": native_en.height},
                                        "art_box_page_points": list(canonical), "crop_box_native_pixels": STAFF_REFERENCE.get(slug)},
                "extraction": {"method": "higher_resolution_embedded_original_normalized_to_common_english_page_scale",
                               "crop_box_pixels": {"left": 0, "top": 0, "right": original.width, "bottom": original.height},
                               "coordinate_system": "Pixels nativos do xref PT-BR, origem superior esquerda; right/bottom exclusivos.",
                               "native_image_dimensions_pixels": {"width": original.width, "height": original.height},
                               "render_dpi": None, "render_scale": None, "output_dpi": DPI,
                               "normalization_scale": scale, "resampling": "LANCZOS (redução uniforme; sem deformação ou ampliação)",
                               "selection_reason": "Mesma ilustração identificada pela legenda EN e conferida visualmente; fonte PT-BR tem mais amostras nativas. Layouts das edições diferem; a escala de referência é a da edição EN."},
                "output": {"format": "PNG", "dimensions_pixels": {"width": normalized.width, "height": normalized.height},
                           "dpi": DPI, "color_mode": "RGBA", "bytes": len(payload), "sha256": digest(payload)},
                "validation": {"final_png_opened_and_visually_reviewed": bool(reviewed),
                               "checked_at_utc": old["validation"].get("checked_at_utc") if reviewed else None},
                "notes": NOTES.get(slug, []) + ["Arte completa, incluindo fundo/assinatura originais; nenhuma região encoberta foi reconstruída.",
                                               "Entrega de 150 DPI, mesma escala de página de referência; as dimensões gráficas não são medidas oficiais do item.",
                                               "Créditos verificados nas legendas laterais EN e no expediente do livro."]})
    view = gallery(entries).decode("utf-8")
    for old, new in {
        "Livro do Jogador": "Livro do Mestre",
        "Recortes das oito pranchas originais do": "Ilustrações originais do",
        "Player's Handbook (Premium Edition), D&D 3.5": "Dungeon Master's Guide, D&D 3.5",
        "Arte de Lars Grant-West.": "Créditos individuais de Todd Lockwood, Wayne Reynolds, David Martin e Sam Wood no manifesto.",
        "os dois detalhes de malha e escamas já são ampliações na própria fonte e ficam identificados à parte": "a fonte PT-BR foi escolhida pela imagem original mais detalhada, mantendo a escala gráfica da referência EN",
        "A fonte é raster de aproximadamente 150 DPI.": "As fontes raster das duas edições foram comparadas e os arquivos finais padronizados em 150 DPI.",
        "livro-do-jogador-equipamentos-150dpi.zip": "livro-do-mestre-equipamentos-150dpi.zip",
    }.items():
        assert old in view, old
        view = view.replace(old, new)
    artifacts["index.html"] = view.encode("utf-8")
    coverage = {"identified_equipment_illustrations": 17, "selected_source_language": "pt-br",
                "canonical_page_scale": "en", "output_dpi": DPI,
                "reviewed_en_pdf_pages": [212, 294], "reviewed_pt_pdf_pages": [215, 294],
                "source_comparison": [{"name_en": e["name_en"], "source": e["source"], "reference": e["canonical_reference"]} for e in entries],
                "excluded": ["Letras ornamentais e títulos de capítulo", "Tabelas sem ilustração de equipamento",
                             "Diagramas decorativos de construção de bastão/tesouro nas aberturas: peças se sobrepõem, têm linhas/legendas e várias estão encobertas ou cortadas."]}
    artifacts["cobertura.json"] = json_bytes(coverage)
    lines = ["# Livro do Mestre: ilustrações de equipamentos", "",
             "17 ilustrações identificadas, conferidas contra os PDFs em português e inglês fornecidos pelo usuário.",
             "A edição PT-BR contém as mesmas 17 artes em recursos raster maiores. Os arquivos de entrega usam 150 DPI e escala gráfica de referência EN comum, sem ampliar individualmente peças ou deformar proporções.", "",
             "O PDF PT-BR envolve imagens em Forms: use `get_image_info(xrefs=True)`, pois `get_images(full=True)` sozinho não lista todas as ilustrações. Os dois cajados foram encontrados no fundo EN xref 720 e comparados com os recursos PT-BR separados.", "",
             "## Imagens", "", "| PT-BR | Legenda EN | Página impressa PT / PDF PT | Página impressa EN / PDF EN |", "|---|---|---|---|"]
    for e in entries:
        s, c = e["source"], e["canonical_reference"]
        lines.append(f"| [{e['name_pt_br']}]({e['file_name']}) | {e['name_en']} | {s['printed_page']} / {s['pdf_page_1_based']} | {c['printed_page']} / {c['pdf_page_1_based']} |")
    lines += ["", "## Identificação e limites", "",
              "Os nomes foram confirmados pelas legendas do livro. Cores de poções, desenhos de joias e semelhanças com outras armas não estabelecem identidades ou propriedades mágicas.",
              "Os conjuntos e as figuras de personagens vestindo/usando os itens foram preservados quando separar exigiria reconstruir regiões ocultas. O desenho de poções é genérico; não autoriza atribuir um líquido a uma magia específica. As pedras iônicas representam uma família de variantes.",
              "Nenhuma página de regras foi incorporada como se fosse um recorte de equipamento. Letras ornamentais e diagramas decorativos incompletos não entraram como novos itens.", "",
              "## Conferência", "",
              "O manifesto registra xrefs, fontes, hashes dos PDFs, páginas impressas/PDF, tamanho nativo, coordenadas, escala, tamanho final, crédito e estado da inspeção visual por PNG.",
              "Galeria local com busca PT/EN e zoom conjunto em `index.html`. Reprodução: `python -X utf8 scripts/extract_dmg_equipment_illustrations.py`.", ""]
    artifacts["cobertura.md"] = "\n".join(lines).encode("utf-8")
    for name, data in artifacts.items():
        write_owned(out / name, data, expected.get(name))
    # Final PNGs at a common 50% review scale, never resized per cell.
    for start in range(0, len(entries), 6):
        batch = entries[start:start + 6]
        rows = [batch[i:i + 2] for i in range(0, len(batch), 2)]
        heights = [round(max(e["output"]["dimensions_pixels"]["height"] for e in row) * .5) + 56 for row in rows]
        sheet = Image.new("RGB", (1250, sum(heights)), "#e2e7ed")
        draw = ImageDraw.Draw(sheet)
        text_font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
        y = 0
        for row, height in zip(rows, heights):
            for col, e in enumerate(row):
                x = 12 + col * 625
                draw.text((x, y + 5), e["name_pt_br"] + " (50%)", fill="black", font=text_font)
                im = Image.open(out / e["file_name"]).convert("RGBA")
                im = im.resize((round(im.width * .5), round(im.height * .5)), Image.Resampling.LANCZOS)
                sheet.paste(im, (x, y + 40), im)
            y += height
        data = BytesIO()
        sheet.save(data, "PNG")
        name = f"revisao/dmg-{start // 6 + 1}.png"
        artifacts[name] = data.getvalue()
        write_owned(out / name, data.getvalue(), expected.get(name))
    names = list(artifacts) + ["manifest.json"]
    result = {"schema_version": 1, "collection_id": COLLECTION, "output_dpi": DPI, "sources": sources,
              "visual_review": "pending" if not all(e["validation"]["final_png_opened_and_visually_reviewed"] for e in entries) else "all_final_pngs_reviewed",
              "counts": dict(Counter(e["category"] for e in entries)), "entries": entries,
              "artifact_sha256": {n: digest(data) for n, data in artifacts.items()}, "package_files": names}
    write_owned(manifest_path, json_bytes(result), digest(previous_raw) if previous_raw else None)
    package(out, names, archive_hash)
    for e in entries:
        path = out / e["file_name"]
        assert digest(path.read_bytes()) == e["output"]["sha256"]
        with Image.open(path) as im:
            im.load()
            assert im.size == tuple(e["output"]["dimensions_pixels"].values())
            assert all(abs(d - DPI) < .02 for d in im.info["dpi"])
    print(json.dumps({"png_count": len(entries), "uniform_dpi": DPI, "output": str(out), "all_pngs_read_back": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
