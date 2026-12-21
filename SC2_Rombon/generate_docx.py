import re
import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_table_borders(table, color="CCCCCC", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:insideV w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def build_proposal_docx(md_path, docx_path):
    doc = Document()
    
    # 1. Atur Margin Kertas (Standard Akademik: Top 3cm, Bottom 3cm, Left 4cm, Right 3cm)
    for section in doc.sections:
        section.top_margin = Cm(3)
        section.bottom_margin = Cm(3)
        section.left_margin = Cm(4)
        section.right_margin = Cm(3)
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7) # A4
        
    # Set default style
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(12)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)
    normal_style.paragraph_format.line_spacing = 1.5
    normal_style.paragraph_format.space_after = Pt(4)
    
    # --- HALAMAN SAMPUL (COVER) ---
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p_inst.add_run("UNIVERSITAS TRISAKTI\nFAKULTAS TEKNOLOGI INDUSTRI\nJURUSAN INFORMATIKA\n\n\n")
    r.bold = True
    r.font.size = Pt(14)
    
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("PROPOSAL CAPSTONE DESIGN PROJECT\n\n")
    r_title.bold = True
    r_title.font.size = Pt(15)
    
    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sub = p_sub.add_run("PENERAPAN BIOMETRIK ALAMIAH SEBAGAI PENGGANTI RFID PADA SISTEM KETELUSURAN TANDAN BUAH SAWIT RAKYAT BERBASIS EDGE-AI\n\n\n\n")
    r_sub.bold = True
    r_sub.font.size = Pt(14)
    
    p_author = doc.add_paragraph()
    p_author.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_auth_title = p_author.add_run("Disusun Oleh:\n\n")
    r_auth_title.bold = True
    r_auth_title.font.size = Pt(12)
    
    team_members = [
        ("YUSTIANAS ROMBON (Ketua)", "064002300015"),
        ("MUHAMMAD REZA SUGIARTO", "064002300035"),
        ("RAFAEL GALA HERLAMBANG", "064002300036"),
        ("NUZURUL HAQI FADILLAH", "064002300022"),
        ("MIFTAH RAMADHAN", "064002300028"),
    ]
    
    for name, nim in team_members:
        p_mem = doc.add_paragraph()
        p_mem.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_mem.paragraph_format.line_spacing = 1.15
        p_mem.paragraph_format.space_after = Pt(2)
        r_name = p_mem.add_run(f"{name} : {nim}")
        r_name.font.size = Pt(11.5)
        if "Ketua" in name:
            r_name.bold = True
            
    p_year = doc.add_paragraph()
    p_year.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_year.paragraph_format.space_before = Pt(80)
    r_year = p_year.add_run("JAKARTA BARAT\n2026")
    r_year.bold = True
    r_year.font.size = Pt(12)
    
    doc.add_page_break()
    
    # Baca berkas markdown
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()
        
    # Hilangkan style tag
    md_text = re.sub(r'<style>.*?</style>', '', md_text, flags=re.DOTALL)
    
    lines = md_text.split('\n')
    i = 0
    in_table = False
    table_lines = []
    
    while i < len(lines):
        line = lines[i].strip()
        
        # Cek Tabel Markdown
        if line.startswith('|') and line.endswith('|'):
            table_lines.append(line)
            i += 1
            continue
        elif table_lines:
            # Render Table
            render_markdown_table(doc, table_lines)
            table_lines = []
            
        if not line:
            i += 1
            continue
            
        # Heading 1 (# ...)
        if line.startswith('# '):
            h_text = line[2:].strip()
            # Lewati judul cover karena sudah dibuat
            if "PROPOSAL CAPSTONE DESIGN PROJECT" in h_text:
                i += 1
                continue
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(18)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_with_next = True
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(h_text)
            run.bold = True
            run.font.size = Pt(14)
            run.font.name = 'Times New Roman'
            
        # Heading 2 (## ...)
        elif line.startswith('## '):
            h_text = line[3:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(h_text)
            run.bold = True
            run.font.size = Pt(12.5)
            run.font.name = 'Times New Roman'
            
        # Heading 3 (### ...)
        elif line.startswith('### '):
            h_text = line[4:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(h_text)
            run.bold = True
            run.font.size = Pt(12)
            run.font.name = 'Times New Roman'
            
        # Mermaid Code Block
        elif line.startswith('```mermaid'):
            # Tangkap diagram mermaid
            mermaid_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                mermaid_lines.append(lines[i])
                i += 1
            render_mermaid_summary(doc, mermaid_lines)
            
        # Python Code Block
        elif line.startswith('```python') or line.startswith('```sql') or line.startswith('```'):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            render_code_block(doc, code_lines)
            
        # Horizontal Rule
        elif line == '---':
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            
        # List items (* or - or numbers)
        elif line.startswith('* ') or line.startswith('- '):
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(3)
            parse_formatted_text(p, line[2:].strip())
            
        elif re.match(r'^\d+\.\s', line):
            # Numbered list
            m = re.match(r'^(\d+\.)\s(.*)$', line)
            p = doc.add_paragraph()
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.left_indent = Inches(0.4)
            p.paragraph_format.first_line_indent = Inches(-0.4)
            p.paragraph_format.space_after = Pt(3)
            r_num = p.add_run(f"{m.group(1)} ")
            r_num.bold = True
            parse_formatted_text(p, m.group(2).strip())
            
        else:
            # Paragraph biasa (Justify, indent 1.25 cm / 0.5 inch)
            # Jangan indent jika ini teks penjelas gambar atau draf
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(4)
            if not line.startswith('**Gambar') and not line.startswith('**Tabel') and not line.startswith('<div'):
                p.paragraph_format.first_line_indent = Inches(0.4)
            parse_formatted_text(p, line)
            
        i += 1
        
    # Flush remaining table
    if table_lines:
        render_markdown_table(doc, table_lines)
        
    doc.save(docx_path)
    print(f"File DOCX berhasil disimpan di: {docx_path}")

def parse_formatted_text(paragraph, text):
    # Regex untuk bold/italic/code
    # Tokenize: **bold**, *italic*, `code`, math $...$
    tokens = re.split(r'(\*\*.*?\*\*|\*.*?\*|`.*?`|\$.*?\$)', text)
    for t in tokens:
        if not t:
            continue
        if t.startswith('**') and t.endswith('**'):
            run = paragraph.add_run(t[2:-2])
            run.bold = True
        elif t.startswith('*') and t.endswith('*'):
            run = paragraph.add_run(t[1:-1])
            run.italic = True
        elif t.startswith('`') and t.endswith('`'):
            run = paragraph.add_run(t[1:-1])
            run.font.name = 'Consolas'
            run.font.size = Pt(10.5)
            run.font.color.rgb = RGBColor(180, 50, 50)
        elif t.startswith('$') and t.endswith('$'):
            run = paragraph.add_run(t[1:-1])
            run.italic = True
            run.font.name = 'Cambria Math'
        else:
            # Regular text
            # Handle HTML breaks <br>
            sub_parts = t.split('<br>')
            for idx, sp in enumerate(sub_parts):
                if idx > 0:
                    paragraph.add_run("\n")
                # Remove any leftover simple html tags like <div>, </div>
                clean_sp = re.sub(r'<.*?>', '', sp)
                paragraph.add_run(clean_sp)

def render_code_block(doc, code_lines):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_background(cell, "F8F9FA")
    set_cell_margins(cell, top=120, bottom=120, left=180, right=180)
    set_table_borders(table, color="DDDDDD", sz="4", val="single")
    
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(2)
    
    for idx, l in enumerate(code_lines):
        r = p.add_run(l + ("\n" if idx < len(code_lines)-1 else ""))
        r.font.name = 'Consolas'
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(33, 37, 41)
        
    doc.add_paragraph() # Spacing

def render_mermaid_summary(doc, mermaid_lines):
    # Buat kotak ilustrasi proses alur kerja
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_background(cell, "EBF3FB")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    set_table_borders(table, color="007ACC", sz="8", val="single")
    
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_after = Pt(4)
    
    r_head = p.add_run("DIAGRAM ALIR KETERTELUSURAN TBS (TRACEABILITY TO PLANTATION)\n")
    r_head.bold = True
    r_head.font.size = Pt(11)
    r_head.font.color.rgb = RGBColor(0, 60, 130)
    
    flow_steps = [
        "FASE 1: DI POHON (Inisiasi Identitas oleh Drone)",
        "  • Drone berpatroli jarak aman 1.5 - 3 meter -> Deteksi buah matang (YOLO Nano).",
        "  • Ekstraksi Biometrik: kerapatan brondolan, kontur, tekstur GLCM, gradien warna CIE-LAB.",
        "  • Pencatatan Spasial: GPS WGS84 + Cartesian lokal (X, Y, Z) kanopi pohon.",
        "  • Pembangkitan Bio-UID (UUIDv5) -> Disimpan ke SpatiaLite lokal.",
        "\nFASE 2: DI KEBUN / TPH (Verifikasi Panen oleh Petani)",
        "  • Pemanen melihat peta sebaran buah matang di PWA Offline.",
        "  • Tandan dipanen dan diletakkan di Tempat Pengumpulan Hasil (TPH).",
        "  • Mandor memotret tandan via kamera PWA (RoI 10 cm) -> Pencocokan Biometrik (Similarity >= 85%).",
        "  • Status berubah: HARVEST_VERIFIED + Stempel waktu panen.",
        "\nFASE 3: PENGANGKUTAN (Digital Manifest Truk)",
        "  • Seluruh Bio-UID tandan di bak truk dibundel menjadi Digital Consignment Note.",
        "  • PWA menerbitkan QR Code Manifest Batch berisi ID Petani & batas poligon GeoJSON EUDR.",
        "\nFASE 4: DI PABRIK KELAPA SAWIT (Weighbridge & Sortasi PKS)",
        "  • Jembatan timbang PKS memindai QR Manifest truk -> Validasi legalitas kebun bebas deforestasi.",
        "  • Uji petik di stasiun sortasi: Kamera PKS memotret acak 3 tandan -> Verifikasi kemiripan biometrik.",
        "  • Tandan dialirkan ke lini pengolahan Segregated Certified Sustainable CPO."
    ]
    
    for s in flow_steps:
        r_step = p.add_run(s + "\n")
        r_step.font.size = Pt(10)
        r_step.font.name = 'Times New Roman'
        if s.startswith("FASE"):
            r_step.bold = True
            r_step.font.color.rgb = RGBColor(0, 50, 110)
            
    doc.add_paragraph()

def render_markdown_table(doc, table_lines):
    rows_data = []
    for line in table_lines:
        if re.match(r'^[\|\s\:\-\+]+$', line):
            # Baris pembatas |---|---|
            continue
        # Split by |
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if parts:
            rows_data.append(parts)
            
    if not rows_data:
        return
        
    num_rows = len(rows_data)
    num_cols = max(len(r) for r in rows_data)
    
    table = doc.add_table(rows=num_rows, cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table, color="888888", sz="4", val="single")
    
    for r_idx, r_data in enumerate(rows_data):
        row = table.rows[r_idx]
        is_header = (r_idx == 0)
        for c_idx in range(num_cols):
            cell = row.cells[c_idx]
            cell_text = r_data[c_idx] if c_idx < len(r_data) else ""
            set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
            
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(2)
            
            if is_header:
                set_cell_background(cell, "EAEAEA")
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(cell_text)
                run.bold = True
                run.font.size = Pt(10.5)
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                parse_formatted_text(p, cell_text)
                for run in p.runs:
                    run.font.size = Pt(10)
                    
    doc.add_paragraph()

if __name__ == "__main__":
    md_file = r"c:\Users\yusti\.gemini\antigravity-ide\scratch\drone_project\PROPOSAL_CAPSTONE.md"
    docx_file = r"c:\Users\yusti\.gemini\antigravity-ide\scratch\drone_project\PROPOSAL_CAPSTONE.docx"
    build_proposal_docx(md_file, docx_file)
