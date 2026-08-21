#!/usr/bin/env python3
import shutil
import struct
from pathlib import Path

BASE = Path(__file__).parent
UNPACKED = BASE / "unpacked"
DIAGRAMS = BASE / "diagrams"

EMU_PER_INCH = 914400
MAX_W_IN = 6.5
MAX_H_IN = 7.5
DESIGN_DPI = 96  # mermaid CSS px -> inches reference used at render time

def png_size(path):
    with open(path, "rb") as f:
        data = f.read(33)
    w, h = struct.unpack(">II", data[16:24])
    return w, h

def fit_emu(px_w, px_h):
    native_w_in = px_w / DESIGN_DPI
    native_h_in = px_h / DESIGN_DPI
    scale = min(1.0, MAX_W_IN / native_w_in, MAX_H_IN / native_h_in)
    w_in = native_w_in * scale
    h_in = native_h_in * scale
    return int(round(w_in * EMU_PER_INCH)), int(round(h_in * EMU_PER_INCH))

# anchor substring -> (png filename, caption)
INSERTIONS = [
    (
        "trabajo manual de vinculación.",
        "5-modelo-datos-er.png",
        "Figura 1. Modelo de datos propuesto: Account (Intermediario) – Contact – MessagingSession – MessagingEndUser – Case.",
    ),
    (
        "Meta Business Account).",
        "1-flujo-fase1-unidireccional.png",
        "Figura 2. Flujo Fase 1 (unidireccional): Portal de Intermediarios → MuleSoft → Salesforce → Marketing Cloud → WhatsApp.",
    ),
    (
        "hasta que un agente disponible lo atiende.",
        "2-flujo-digital-engagement-actual.png",
        "Figura 3. Flujo conversacional actual de Digital Engagement (bot de “buena venta”).",
    ),
    (
        "por un bot/agente propio de este caso de uso.",
        "3-flujo-enrutamiento-palabra-clave.png",
        "Figura 4. Enrutamiento por palabra clave para habilitar el caso de uso de intermediarios sin UCP.",
    ),
    (
        "pendiente de negociación comercial.",
        "4-arquitectura-objetivo-ucp.png",
        "Figura 5. Arquitectura objetivo a mediano plazo: Unify Number (UCP) orquestando Marketing Cloud y Digital Engagement sobre una sola línea.",
    ),
]

def esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                .replace('"', "&quot;"))

def drawing_paragraph(rid, doc_pr_id, name, desc, cx, cy):
    return (
        '<w:p><w:pPr><w:spacing w:before="200" w:after="60"/><w:jc w:val="center"/></w:pPr>'
        '<w:r><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{doc_pr_id}" name="{esc(name)}" descr="{esc(desc)}"/>'
        '<wp:cNvGraphicFramePr>'
        '<a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/>'
        '</wp:cNvGraphicFramePr>'
        '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<pic:nvPicPr>'
        f'<pic:cNvPr id="{doc_pr_id}" name="{esc(name)}"/>'
        '<pic:cNvPicPr/>'
        '</pic:nvPicPr>'
        '<pic:blipFill>'
        f'<a:blip r:embed="rId{rid}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"/>'
        '<a:stretch><a:fillRect/></a:stretch>'
        '</pic:blipFill>'
        '<pic:spPr>'
        f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        '</pic:spPr>'
        '</pic:pic>'
        '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>'
    )

def caption_paragraph(text):
    return (
        '<w:p><w:pPr><w:spacing w:after="200"/><w:jc w:val="center"/>'
        '<w:rPr><w:i/><w:sz w:val="20"/><w:color w:val="595959"/></w:rPr></w:pPr>'
        f'<w:r><w:rPr><w:i/><w:sz w:val="20"/><w:color w:val="595959"/></w:rPr><w:t xml:space="preserve">{esc(text)}</w:t></w:r></w:p>'
    )

def main():
    media_dir = UNPACKED / "word" / "media"
    media_dir.mkdir(exist_ok=True)

    rels_path = UNPACKED / "word" / "_rels" / "document.xml.rels"
    rels_xml = rels_path.read_text(encoding="utf-8")
    next_rid = max(int(x) for x in __import__("re").findall(r'Id="rId(\d+)"', rels_xml)) + 1

    doc_path = UNPACKED / "word" / "document.xml"
    doc_xml = doc_path.read_text(encoding="utf-8")

    doc_pr_id = 1000
    new_rels = []

    for anchor, png_name, caption in INSERTIONS:
        idx = doc_xml.find(anchor)
        if idx == -1:
            raise RuntimeError(f"Anchor not found: {anchor!r}")
        close_idx = doc_xml.find("</w:p>", idx)
        if close_idx == -1:
            raise RuntimeError(f"No closing </w:p> after anchor: {anchor!r}")
        insert_at = close_idx + len("</w:p>")

        media_name = f"image_wa_{doc_pr_id}.png"
        shutil.copyfile(DIAGRAMS / png_name, media_dir / media_name)

        px_w, px_h = png_size(DIAGRAMS / png_name)
        cx, cy = fit_emu(px_w, px_h)

        rid = next_rid
        new_rels.append(
            f'<Relationship Id="rId{rid}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
            f'Target="media/{media_name}"/>'
        )

        para = drawing_paragraph(rid, doc_pr_id, png_name, caption, cx, cy) + caption_paragraph(caption)
        doc_xml = doc_xml[:insert_at] + para + doc_xml[insert_at:]

        next_rid += 1
        doc_pr_id += 1

    rels_xml = rels_xml.replace("</Relationships>", "".join(new_rels) + "</Relationships>")
    rels_path.write_text(rels_xml, encoding="utf-8")
    doc_path.write_text(doc_xml, encoding="utf-8")
    print("Inserted", len(INSERTIONS), "images.")

if __name__ == "__main__":
    main()
