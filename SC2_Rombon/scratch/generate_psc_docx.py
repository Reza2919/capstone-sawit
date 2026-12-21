"""
Mengonversi PERANCANGAN_SISTEM_CERDAS_PALMTAG.md menjadi dokumen Microsoft Word (.docx)
dengan struktur kotak tabel, tipografi Times New Roman, margin A4, tabel bersarang,
dan penyisipan gambar resolusi tinggi yang persis mengikuti template resmi
'Perancangan Sistem Cerdas - NADI - CAPSTONE VR.docx' Universitas Trisakti.
"""
from __future__ import annotations

import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MD_PATH = ROOT / "PERANCANGAN_SISTEM_CERDAS_PALMTAG.md"
OUT_DOCX = ROOT / "PERANCANGAN_SISTEM_CERDAS_PALMTAG.docx"

# Ukuran A4: 11906 x 16838 dxa; Margin kiri/kanan 1440 dxa (1 inch) -> lebar kerja = 9026 dxa
PAGE_W_DXA = 11906
PAGE_H_DXA = 16838
MARGIN_DXA = 1440
CONTENT_W_DXA = PAGE_W_DXA - 2 * MARGIN_DXA  # 9026 dxa (~6.27 inch)
INDENT_DXA = 360                              # 0.25 inch indentasi sub-bagian
BOX_W_DXA = CONTENT_W_DXA - INDENT_DXA        # 8666 dxa (~6.02 inch)


def clean_math_and_md(text: str) -> str:
    """Membersihkan notasi LaTeX inline sederhana menjadi teks/simbol Unicode bersih untuk Word."""
    s = text
    replacements = [
        (r"\leftrightarrow", "↔"),
        (r"\rightarrow", "→"),
        (r"\ge", "≥"),
        (r"\le", "≤"),
        (r"\gg", "≫"),
        (r"\pm", "±"),
        (r"\times", "×"),
        (r"\approx", "≈"),
        (r"\sim", "~"),
        (r"\sigma", "σ"),
        (r"\theta", "θ"),
        (r"\chi^2", "χ²"),
        (r"^\circ", "°"),
        (r"^T", "ᵀ"),
        (r"^2", "²"),
        (r"\text{mAP@50}", "mAP@50"),
        (r"\text{TPR}", "TPR"),
        (r"\text{FMR}", "FMR"),
        (r"\text{FPS}", "FPS"),
        (r"\text{ cm}", " cm"),
        (r"\text{ m}", " m"),
        (r"\text{ ms}", " ms"),
        (r"\text{ px}", " px"),
        (r"\text{ KB}", " KB"),
        (r"\text{ W}", " W"),
        (r"\text{ g}", " g"),
        (r"\text{ gram}", " gram"),
        (r"\text{ Watt}", " Watt"),
        (r"\text{ detik}", " detik"),
        (r"\text{ detik/tandan}", " detik/tandan"),
        (r"\text{C}", "C"),
        (r"\%", "%"),
    ]
    for k, v in replacements:
        s = s.replace(k, v)
    # Hilangkan pembungkus $...$
    s = re.sub(r"\$([^$]+)\$", r"\1", s)
    return s


def runs_from_inline_md(text: str, size_half_pt: int = 24, default_bold: bool = False,
                        default_italic: bool = False, color: str = "000000") -> str:
    """Memecah **bold**, *italic*, dan `code` menjadi elemen <w:r> Times New Roman."""
    text = clean_math_and_md(text)
    pattern = re.compile(r"(\*\*\*[^*]+\*\*\*|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")
    tokens = pattern.split(text)
    out = []
    for tok in tokens:
        if not tok:
            continue
        b, it = default_bold, default_italic
        font = "Times New Roman"
        content = tok
        if tok.startswith("***") and tok.endswith("***") and len(tok) > 6:
            b, it = True, True
            content = tok[3:-3]
        elif tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
            b = True
            content = tok[2:-2]
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            it = True
            content = tok[1:-1]
        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
            font = "Consolas"
            content = tok[1:-1]

        sz = size_half_pt - 2 if font == "Consolas" else size_half_pt
        b_xml = "<w:b/><w:bCs/>" if b else ""
        i_xml = "<w:i/><w:iCs/>" if it else ""
        space_attr = ' xml:space="preserve"' if (content.startswith(" ") or content.endswith(" ") or "  " in content) else ""
        out.append(
            f'<w:r>'
            f'<w:rPr>'
            f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="Times New Roman"/>'
            f'{b_xml}{i_xml}'
            f'<w:color w:val="{color}"/>'
            f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>'
            f'</w:rPr>'
            f'<w:t{space_attr}>{escape(content)}</w:t>'
            f'</w:r>'
        )
    return "".join(out) if out else '<w:r><w:t></w:t></w:r>'


def make_p(text: str = "", align: str = "both", size_half_pt: int = 24,
           bold: bool = False, italic: bool = False, color: str = "000000",
           space_before: int = 0, space_after: int = 80, line_spacing: int = 276,
           left_indent: int = 0, hanging_indent: int = 0, keep_next: bool = False) -> str:
    ind_xml = ""
    if left_indent or hanging_indent:
        h_attr = f' w:hanging="{hanging_indent}"' if hanging_indent else ""
        ind_xml = f'<w:ind w:left="{left_indent}"{h_attr}/>'
    kn_xml = "<w:keepNext/>" if keep_next else ""
    runs_xml = runs_from_inline_md(text, size_half_pt, bold, italic, color) if text else ""
    return (
        f'<w:p>'
        f'<w:pPr>'
        f'{kn_xml}'
        f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="{line_spacing}" w:lineRule="auto"/>'
        f'{ind_xml}'
        f'<w:jc w:val="{align}"/>'
        f'</w:pPr>'
        f'{runs_xml}'
        f'</w:p>'
    )


class ImageRegistry:
    def __init__(self):
        self.items: list[tuple[str, Path, str]] = []  # (rId, path, media_name)
        self._doc_id = 10

    def register_and_make_p(self, img_rel_path: str, caption: str, max_width_in: float = 5.65) -> str:
        img_path = (ROOT / img_rel_path).resolve()
        if not img_path.exists():
            return make_p(f"[Gambar tidak ditemukan: {img_rel_path}]", align="center", italic=True)

        idx = len(self.items) + 1
        rId = f"rIdImg{idx}"
        media_name = f"image{idx}{img_path.suffix.lower()}"
        self.items.append((rId, img_path, media_name))

        with Image.open(img_path) as im:
            iw, ih = im.size
        aspect = ih / iw
        w_in = max_width_in
        h_in = w_in * aspect
        if h_in > 4.2:
            h_in = 4.2
            w_in = h_in / aspect

        cx = int(round(w_in * 914400))
        cy = int(round(h_in * 914400))
        doc_id = self._doc_id
        self._doc_id += 1

        drawing_p = f"""
        <w:p>
          <w:pPr>
            <w:spacing w:before="100" w:after="60"/>
            <w:jc w:val="center"/>
          </w:pPr>
          <w:r>
            <w:drawing>
              <wp:inline distT="0" distB="0" distL="0" distR="0">
                <wp:extent cx="{cx}" cy="{cy}"/>
                <wp:effectExtent l="0" t="0" r="0" b="0"/>
                <wp:docPr id="{doc_id}" name="Picture {doc_id}"/>
                <wp:cNvGraphicFramePr>
                  <a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/>
                </wp:cNvGraphicFramePr>
                <a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">
                  <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
                    <pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
                      <pic:nvPicPr>
                        <pic:cNvPr id="{doc_id}" name="{escape(media_name)}"/>
                        <pic:cNvPicPr/>
                      </pic:nvPicPr>
                      <pic:blipFill>
                        <a:blip r:embed="{rId}"/>
                        <a:stretch><a:fillRect/></a:stretch>
                      </pic:blipFill>
                      <pic:spPr>
                        <a:xfrm>
                          <a:off x="0" y="0"/>
                          <a:ext cx="{cx}" cy="{cy}"/>
                        </a:xfrm>
                        <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
                      </pic:spPr>
                    </pic:pic>
                  </a:graphicData>
                </a:graphic>
              </wp:inline>
            </w:drawing>
          </w:r>
        </w:p>"""
        cap_p = make_p(f"Gambar: {caption}", align="center", size_half_pt=21, bold=True,
                       color="1E293B", space_before=0, space_after=120)
        return drawing_p + cap_p


def make_bordered_box(inner_elements_xml: list[str], width_dxa: int = BOX_W_DXA,
                      indent_dxa: int = INDENT_DXA, fill_hex: str | None = None) -> str:
    """Membungkus jawaban ke dalam kotak tabel 1-sel bergaris hitam 0.5pt sesuai template Trisakti."""
    shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{fill_hex}"/>' if fill_hex else ""
    content = "".join(inner_elements_xml) if inner_elements_xml else make_p("")
    return f"""
    <w:tbl>
      <w:tblPr>
        <w:tblW w:w="{width_dxa}" w:type="dxa"/>
        <w:tblInd w:w="{indent_dxa}" w:type="dxa"/>
        <w:tblBorders>
          <w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>
          <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>
        </w:tblBorders>
        <w:tblCellMar>
          <w:top w:w="120" w:type="dxa"/>
          <w:left w:w="160" w:type="dxa"/>
          <w:bottom w:w="120" w:type="dxa"/>
          <w:right w:w="160" w:type="dxa"/>
        </w:tblCellMar>
      </w:tblPr>
      <w:tblGrid><w:gridCol w:w="{width_dxa}"/></w:tblGrid>
      <w:tr>
        <w:tc>
          <w:tcPr>
            <w:tcW w:w="{width_dxa}" w:type="dxa"/>
            {shd}
          </w:tcPr>
          {content}
        </w:tc>
      </w:tr>
    </w:tbl>"""


def make_structured_table(md_table_lines: list[str], total_w_dxa: int = BOX_W_DXA,
                          indent_dxa: int = INDENT_DXA) -> str:
    """Merender tabel Markdown multi-kolom dengan header berwarna abu-biru lembut & border hitam rapi."""
    rows = []
    for ln in md_table_lines:
        s = ln.strip().strip("|")
        cells = [c.strip() for c in s.split("|")]
        # Skip separator row (---)
        if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c != ""):
            continue
        rows.append(cells)
    if not rows:
        return ""

    n_cols = len(rows[0])
    # Proporsi lebar kolom cerdas berdasarkan jumlah kolom
    if n_cols == 4 and rows[0][0].lower() == "no":
        weights = [0.08, 0.34, 0.24, 0.34] if "nim" in rows[0][2].lower() else [0.07, 0.31, 0.26, 0.36]
    elif n_cols == 4:
        weights = [0.22, 0.30, 0.18, 0.30]
    elif n_cols == 3 and rows[0][0].lower() == "no":
        weights = [0.09, 0.66, 0.25]
    elif n_cols == 3:
        weights = [0.26, 0.34, 0.40]
    else:
        weights = [1.0 / n_cols] * n_cols

    col_widths = [int(round(w * total_w_dxa)) for w in weights]
    col_widths[-1] = total_w_dxa - sum(col_widths[:-1])

    grid_xml = "".join(f'<w:gridCol w:w="{cw}"/>' for cw in col_widths)
    tr_xml_list = []
    for r_idx, row in enumerate(rows):
        is_hdr = (r_idx == 0)
        hdr_prop = "<w:trPr><w:tblHeader/></w:trPr>" if is_hdr else ""
        tc_list = []
        for c_idx in range(n_cols):
            val = row[c_idx] if c_idx < len(row) else ""
            cw = col_widths[c_idx]
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="E2E8F0"/>' if is_hdr else ""
            algn = "center" if (is_hdr or (c_idx == 0 and len(val) <= 4)) else "left"
            p_cell = make_p(val, align=algn, size_half_pt=21 if n_cols >= 4 else 22,
                            bold=is_hdr, space_before=30, space_after=30, line_spacing=250)
            tc_list.append(
                f'<w:tc>'
                f'<w:tcPr><w:tcW w:w="{cw}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>'
                f'{p_cell}'
                f'</w:tc>'
            )
        tr_xml_list.append(f'<w:tr>{hdr_prop}{"".join(tc_list)}</w:tr>')

    return f"""
    <w:tbl>
      <w:tblPr>
        <w:tblW w:w="{total_w_dxa}" w:type="dxa"/>
        <w:tblInd w:w="{indent_dxa}" w:type="dxa"/>
        <w:tblBorders>
          <w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>
          <w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>
          <w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>
        </w:tblBorders>
        <w:tblCellMar>
          <w:top w:w="80" w:type="dxa"/>
          <w:left w:w="110" w:type="dxa"/>
          <w:bottom w:w="80" w:type="dxa"/>
          <w:right w:w="110" w:type="dxa"/>
        </w:tblCellMar>
      </w:tblPr>
      <w:tblGrid>{grid_xml}</w:tblGrid>
      {"".join(tr_xml_list)}
    </w:tbl>"""


def convert_markdown_to_body_xml(md_text: str, img_reg: ImageRegistry) -> str:
    lines = md_text.splitlines()
    body_parts: list[str] = []

    # Buffer untuk isi kotak jawaban saat ini
    box_items: list[str] = []
    in_answer_section = False

    def flush_box():
        nonlocal box_items
        if box_items:
            body_parts.append(make_bordered_box(box_items, BOX_W_DXA, INDENT_DXA))
            body_parts.append(make_p("", space_before=0, space_after=80))
            box_items = []

    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        stripped = raw.strip()

        if not stripped or stripped == "---":
            i += 1
            continue

        # 1. Judul Utama (# PERANCANGAN SISTEM CERDAS)
        if stripped.startswith("# "):
            flush_box()
            body_parts.append(make_p(stripped[2:].strip(), align="center", size_half_pt=32,
                                     bold=True, space_before=40, space_after=220))
            i += 1
            continue

        # 2. Header Identitas Awal: NAMA SISTEM CERDAS & TIM PERANCANG
        if stripped.startswith("**NAMA SISTEM CERDAS:**"):
            flush_box()
            body_parts.append(make_p("NAMA SISTEM CERDAS:", align="left", size_half_pt=24,
                                     bold=True, space_before=60, space_after=60, keep_next=True))
            i += 1
            if i < n and lines[i].strip():
                nama_val = lines[i].strip()
                body_parts.append(make_bordered_box(
                    [make_p(nama_val, align="left", size_half_pt=24, space_after=20)],
                    width_dxa=CONTENT_W_DXA, indent_dxa=0, fill_hex="F8FAFC"
                ))
                body_parts.append(make_p("", space_after=80))
                i += 1
            continue

        if stripped.startswith("**TIM PERANCANG:**"):
            flush_box()
            body_parts.append(make_p("TIM PERANCANG:", align="left", size_half_pt=24,
                                     bold=True, space_before=60, space_after=60, keep_next=True))
            i += 1
            while i < n and not lines[i].strip():
                i += 1
            tbl_lines = []
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            if tbl_lines:
                body_parts.append(make_structured_table(tbl_lines, total_w_dxa=CONTENT_W_DXA, indent_dxa=0))
                body_parts.append(make_p("", space_after=120))
            continue

        # 3. Heading Bagian Utama (## A. ... s/d ## F. ...)
        if stripped.startswith("## "):
            flush_box()
            in_answer_section = True
            body_parts.append(make_p(stripped[3:].strip(), align="left", size_half_pt=28,
                                     bold=True, space_before=200, space_after=80, keep_next=True))
            # Khusus bagian D (INTELLIGENCE IMPLEMENTATION) dan F (INTELLIGENCE ORCHESTRATION)
            # yang langsung punya isi sebelum ### subheading
            i += 1
            continue

        # 4. Sub-bagian (### World View, ### 1. PROBLEM FRAMING, dll.)
        if stripped.startswith("### "):
            flush_box()
            in_answer_section = True
            body_parts.append(make_p(stripped[4:].strip(), align="left", size_half_pt=26,
                                     bold=True, space_before=140, space_after=40,
                                     left_indent=INDENT_DXA, keep_next=True))
            i += 1
            # Cek apakah baris berikutnya adalah teks panduan miring template (*Isi dengan...* / *Terangkan...*)
            while i < n and not lines[i].strip():
                i += 1
            if i < n:
                nxt = lines[i].strip()
                if nxt.startswith("*") and nxt.endswith("*") and not nxt.startswith("**") and not nxt.startswith("* "):
                    body_parts.append(make_p(nxt, align="left", size_half_pt=22, italic=True,
                                             color="334155", space_before=0, space_after=60,
                                             left_indent=INDENT_DXA, keep_next=True))
                    i += 1
            continue

        # 5. Sub-sub-bagian Aktor (#### Aktor 1 : ...)
        if stripped.startswith("#### "):
            flush_box()
            in_answer_section = True
            body_parts.append(make_p(stripped[5:].strip(), align="left", size_half_pt=24,
                                     bold=True, space_before=100, space_after=40,
                                             left_indent=INDENT_DXA, keep_next=True))
            i += 1
            continue

        # 6. Teks instruksi miring langsung di bawah ## (mis. Bagian B & F)
        if not box_items and stripped.startswith("*") and stripped.endswith("*") and not stripped.startswith("**") and not stripped.startswith("* "):
            body_parts.append(make_p(stripped, align="left", size_half_pt=22, italic=True,
                                     color="334155", space_before=0, space_after=40,
                                     left_indent=INDENT_DXA, keep_next=True))
            i += 1
            # Jika diikuti daftar bernomor instruksi miring (seperti di Bagian F: 1. *Memonitor...*)
            while i < n and re.match(r"^\d+\.\s+\*.*\*$", lines[i].strip()):
                body_parts.append(make_p(lines[i].strip(), align="left", size_half_pt=22,
                                         color="334155", space_before=0, space_after=30,
                                         left_indent=INDENT_DXA + 240, hanging_indent=240, keep_next=True))
                i += 1
            continue

        # 7. Gambar Markdown ![Caption](path)
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            cap, rel_p = m_img.group(1), m_img.group(2)
            # Jika belum ada isi kotak (mis. tepat di bawah ## D. INTELLIGENCE IMPLEMENTATION),
            # taruh gambar langsung di halaman seperti ref_nadi.docx, atau di dalam kotak jika sedang di tengah kotak!
            if not box_items:
                body_parts.append(img_reg.register_and_make_p(rel_p, cap, max_width_in=5.95))
            else:
                box_items.append(img_reg.register_and_make_p(rel_p, cap, max_width_in=5.55))
            i += 1
            continue

        # 8. Tabel Markdown (| ... |)
        if stripped.startswith("|"):
            tbl_lines = []
            while i < n and lines[i].strip().startswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            if box_items:
                # Jika sebelumnya ada kalimat pengantar (seperti di DATA MASTERING), tampilkan pengantarnya lalu tabel
                flush_box()
            body_parts.append(make_structured_table(tbl_lines, total_w_dxa=BOX_W_DXA, indent_dxa=INDENT_DXA))
            body_parts.append(make_p("", space_after=90))
            continue

        # 9. Bullet List (* atau - dengan dukung indentasi sub-bullet)
        if stripped.startswith("* ") or stripped.startswith("- "):
            lead_spaces = len(raw) - len(raw.lstrip(" "))
            lvl = 1 if lead_spaces >= 2 else 0
            bullet_char = "○ " if lvl == 1 else "• "
            b_indent = 480 if lvl == 1 else 260
            box_items.append(make_p(bullet_char + stripped[2:].strip(), align="both", size_half_pt=23,
                                    space_before=20, space_after=55, line_spacing=270,
                                    left_indent=b_indent, hanging_indent=200))
            i += 1
            continue

        # 10. Paragraf Biasa di dalam Kotak Jawaban
        if in_answer_section:
            box_items.append(make_p(stripped, align="both", size_half_pt=23,
                                    space_before=20, space_after=70, line_spacing=276))
        else:
            body_parts.append(make_p(stripped, align="both", size_half_pt=24, space_after=80))
        i += 1

    flush_box()

    sect_pr = f"""
    <w:sectPr>
      <w:pgSz w:w="{PAGE_W_DXA}" w:h="{PAGE_H_DXA}"/>
      <w:pgMar w:top="{MARGIN_DXA}" w:right="{MARGIN_DXA}" w:bottom="{MARGIN_DXA}" w:left="{MARGIN_DXA}"
               w:header="708" w:footer="708" w:gutter="0"/>
      <w:cols w:space="720"/>
    </w:sectPr>"""

    return "".join(body_parts) + sect_pr


def package_docx(body_xml: str, img_reg: ImageRegistry, out_path: Path) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    document_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
            xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
            xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">
  <w:body>
    {body_xml}
  </w:body>
</w:document>"""

    img_rels = "\n".join(
        f'  <Relationship Id="{rId}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{mname}"/>'
        for rId, _, mname in img_reg.items
    )
    doc_rels_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
{img_rels}
</Relationships>"""

    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
        <w:sz w:val="24"/>
        <w:szCs w:val="24"/>
        <w:lang w:val="id-ID"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:spacing w:after="80" w:line="276" w:lineRule="auto"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
  </w:style>
</w:styles>"""

    content_types_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Default Extension="jpg" ContentType="image/jpeg"/>
  <Default Extension="jpeg" ContentType="image/jpeg"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""

    root_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

    core_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
                   xmlns:dc="http://purl.org/dc/elements/1.1/"
                   xmlns:dcterms="http://purl.org/dc/terms/"
                   xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Perancangan Sistem Cerdas - PALMTAG - Capstone Design Project</dc:title>
  <dc:creator>Yustianas Rombon, Muhammad Reza Sugiarto, Rafael Gala Herlambang, Nuzurul Haqi Fadillah</dc:creator>
  <cp:lastModifiedBy>Yustianas Rombon</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:modified>
</cp:coreProperties>"""

    app_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">
  <Application>Microsoft Office Word</Application>
  <Company>Universitas Trisakti</Company>
</Properties>"""

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("docProps/core.xml", core_xml)
        zf.writestr("docProps/app.xml", app_xml)
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/_rels/document.xml.rels", doc_rels_xml)
        zf.writestr("word/styles.xml", styles_xml)
        for _, img_p, mname in img_reg.items:
            zf.write(img_p, f"word/media/{mname}")


def main() -> None:
    md_text = MD_PATH.read_text(encoding="utf-8")
    img_reg = ImageRegistry()
    body_xml = convert_markdown_to_body_xml(md_text, img_reg)
    package_docx(body_xml, img_reg, OUT_DOCX)
    print(f"[OK] Dokumen DOCX selesai dibuat: {OUT_DOCX} ({OUT_DOCX.stat().st_size / 1024:.1f} KB)")
    print(f"     Gambar disisipkan: {[m for _, _, m in img_reg.items]}")


if __name__ == "__main__":
    main()
