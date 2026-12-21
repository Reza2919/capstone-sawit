import re
import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import matplotlib.pyplot as plt
import matplotlib.patches as patches

def generate_flowchart_image(output_image_path):
    """
    Menghasilkan gambar diagram alir 4 fase resolusi tinggi (300 DPI)
    menggunakan matplotlib untuk disisipkan langsung ke Word.
    """
    fig, ax = plt.subplots(figsize=(10, 11), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12)
    ax.axis('off')
    
    # Warna Palet Lembut Modern
    c_drone = '#E1F5FE'
    c_drone_b = '#0288D1'
    c_petani = '#E8F5E9'
    c_petani_b = '#2E7D32'
    c_truck = '#FFF3E0'
    c_truck_b = '#EF6C00'
    c_mill = '#F3E5F5'
    c_mill_b = '#7B1FA2'
    
    boxes = [
        {
            'y': 9.2, 'h': 2.3, 'bg': c_drone, 'border': c_drone_b,
            'title': 'FASE 1: DI POHON (Inisiasi Identitas Digital oleh Drone)',
            'desc': [
                '• Drone berpatroli jarak aman 1.5 – 3 meter dari tajuk pohon.',
                '• Model Edge-AI YOLO Nano mendeteksi buah matang (bunch_ripe).',
                '• Ekstraksi Biometrik: Kerapatan brondolan, kontur, tekstur GLCM, CIE-LAB (RoI 10 cm).',
                '• Pencatatan Spasial: GPS WGS84 + Cartesian lokal (X, Y, Z) kanopi pohon.',
                '• Mesin Virtual RFID membangkitkan Bio-UID (UUIDv5) -> Disimpan ke SpatiaLite lokal.'
            ]
        },
        {
            'y': 6.2, 'h': 2.3, 'bg': c_petani, 'border': c_petani_b,
            'title': 'FASE 2: DI KEBUN / TPH (Verifikasi Panen oleh Petani)',
            'desc': [
                '• Pemanen melihat peta sebaran buah matang pada aplikasi PWA Offline via WiFi modul.',
                '• Tandan dipotong dan diletakkan di Tempat Pengumpulan Hasil (TPH).',
                '• Mandor memotret tandan via kamera smartphone (panduan lingkaran RoI 10 cm).',
                '• Pencocokan biometrik (Cosine Similarity ≥ 85%) terhadap Bio-UID pohon bersangkutan.',
                '• Status diperbarui: HARVEST_VERIFIED + Stempel waktu panen resmi.'
            ]
        },
        {
            'y': 3.5, 'h': 2.0, 'bg': c_truck, 'border': c_truck_b,
            'title': 'FASE 3: PENGANGKUTAN TBS (Logistik Pengiriman ke Pabrik)',
            'desc': [
                '• Seluruh tandan terverifikasi dimuat ke bak truk pengangkut TBS.',
                '• Data panen terikat dengan ID Petani & poligon GeoJSON lahan EUDR.',
                '• Logistik hemat biaya tanpa tag fisik maupun dokumen kertas.'
            ]
        },
        {
            'y': 0.6, 'h': 2.2, 'bg': c_mill, 'border': c_mill_b,
            'title': 'FASE 4: DI PABRIK KELAPA SAWIT (Pendeteksian Ulang Biometrik)',
            'desc': [
                '• Petugas penerimaan di pabrik memilih ID kebun pengirim pada PWA.',
                '• Kamera loading ramp merekam video putaran tandan sampel (2–3 detik).',
                '• Set-to-Set Matching mendeteksi ulang ciri biometrik (Cosine Similarity ≥ 85%).',
                '• Tandan terverifikasi dialirkan ke lini CPO bersertifikat tanpa merusak mesin.'
            ]
        }
    ]
    
    for idx, b in enumerate(boxes):
        # Box background
        rect = patches.FancyBboxPatch(
            (0.5, b['y']), 9.0, b['h'],
            boxstyle="round,pad=0.25,rounding_size=0.15",
            facecolor=b['bg'], edgecolor=b['border'], linewidth=2
        )
        ax.add_patch(rect)
        
        # Header text
        ax.text(5.0, b['y'] + b['h'] - 0.35, b['title'], 
                fontsize=11, fontweight='bold', color=b['border'], ha='center', va='center', family='sans-serif')
        
        # Divider line
        ax.plot([0.8, 9.2], [b['y'] + b['h'] - 0.6, b['y'] + b['h'] - 0.6], color=b['border'], linewidth=0.8, alpha=0.6)
        
        # Description lines
        curr_y = b['y'] + b['h'] - 0.95
        for line in b['desc']:
            ax.text(0.85, curr_y, line, fontsize=9.2, color='#222222', ha='left', va='center', family='sans-serif')
            curr_y -= 0.30
            
        # Arrow Down to next box
        if idx < len(boxes) - 1:
            arrow_y_top = b['y'] - 0.05
            arrow_y_bot = boxes[idx+1]['y'] + boxes[idx+1]['h'] + 0.15
            ax.annotate('', xy=(5.0, arrow_y_bot), xytext=(5.0, arrow_y_top),
                        arrowprops=dict(arrowstyle="simple,tail_width=0.15,head_width=0.6,head_length=0.6",
                                        color='#555555', alpha=0.8))
                        
    plt.tight_layout()
    plt.savefig(output_image_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Diagram alir berhasil dirender di: {output_image_path}")

def clean_math_text(text):
    """
    Membersihkan LaTeX inline menjadi teks biasa (Times New Roman Italic)
    tanpa merusak formatting Word.
    """
    syms = [
        (r'\\ge\b', '≥'), (r'\\geq\b', '≥'), (r'\\le\b', '≤'), (r'\\leq\b', '≤'),
        (r'\\neq\b', '≠'), (r'\\approx\b', '≈'), (r'\\equiv\b', '≡'),
        (r'\\circ\b', '°'), (r'\\times\b', '×'), (r'\\cdot\b', '·'),
        (r'\\rightarrow\b', '→'), (r'\\leftarrow\b', '←'),
        (r'\\text\{([^}]+)\}', r'\1'),
        (r'\\mathrm\{([^}]+)\}', r'\1'),
    ]
    for pat, rep in syms:
        text = re.sub(pat, rep, text)

    # Hapus escape backslash tersisa
    text = text.replace('\\', '')
    return text.strip()


def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=140, right=140):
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

def add_formatted_run(paragraph, text, bold=False, italic=False):
    """
    Menambahkan run ke paragraf dengan mendukung teks matematika §MATH§...§ENDMATH§
    di dalam teks biasa, tebal, atau miring tanpa membuat image terpisah.
    """
    if '§MATH§' in text:
        parts = re.split(r'(§MATH§.*?§ENDMATH§)', text)
        for p in parts:
            if not p:
                continue
            if p.startswith('§MATH§') and p.endswith('§ENDMATH§'):
                m_txt = p[6:-9]
                clean_m = clean_math_text(m_txt)
                r = paragraph.add_run(clean_m)
                r.font.name = 'Times New Roman'
                r.italic = True
                r.bold = bold
            else:
                r = paragraph.add_run(p)
                r.font.name = 'Times New Roman'
                r.bold = bold
                r.italic = italic
    else:
        r = paragraph.add_run(text)
        r.font.name = 'Times New Roman'
        r.bold = bold
        r.italic = italic

def parse_inline_formatting(paragraph, text):
    """
    Mem-parse teks dengan token: **bold**, *italic*, `code`, dan $math$
    serta membersihkan rumus matematika agar tampil cantik di Word.
    """
    # Bersihkan rumus math inline
    def math_repl(m):
        raw = m.group(1)
        return f"§MATH§{raw}§ENDMATH§"
        
    text = re.sub(r'\$(.*?)\$', math_repl, text)
    
    tokens = re.split(r'(\*\*.*?\*\*|\*.*?\*|`.*?`|§MATH§.*?§ENDMATH§)', text)
    for t in tokens:
        if not t:
            continue
        if t.startswith('**') and t.endswith('**'):
            add_formatted_run(paragraph, t[2:-2], bold=True)
        elif t.startswith('*') and t.endswith('*'):
            add_formatted_run(paragraph, t[1:-1], italic=True)
        elif t.startswith('`') and t.endswith('`'):
            run = paragraph.add_run(t[1:-1])
            run.font.name = 'Consolas'
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(160, 40, 40)
        elif t.startswith('§MATH§') and t.endswith('§ENDMATH§'):
            add_formatted_run(paragraph, t)
        else:
            sub_parts = t.split('<br>')
            for idx, sp in enumerate(sub_parts):
                if idx > 0:
                    paragraph.add_run("\n")
                clean_sp = re.sub(r'<.*?>', '', sp)
                add_formatted_run(paragraph, clean_sp)

def render_display_equation(doc, eq_text):
    """
    Menampilkan persamaan matematika blok ($$ ... $$) sebagai gambar (matplotlib).
    """
    import matplotlib.pyplot as plt
    import time
    
    # Preprocessing agar didukung matplotlib mathtext
    clean_eq = eq_text.strip()
    clean_eq = clean_eq.replace('\\text{', '\\mathrm{')
    clean_eq = clean_eq.replace('\\Big[', '[')
    clean_eq = clean_eq.replace('\\Big]', ']')
    clean_eq = clean_eq.replace('\\Big(', '(')
    clean_eq = clean_eq.replace('\\Big)', ')')
    clean_eq = clean_eq.replace('\\_', '_')
    clean_eq = re.sub(r'\\ge\b', r'\\geq', clean_eq)
    clean_eq = re.sub(r'\\le\b', r'\\leq', clean_eq)
    
    fig, ax = plt.subplots(figsize=(8, 1.2))
    ax.text(0.5, 0.5, f"${clean_eq}$", fontsize=16, ha='center', va='center')
    ax.axis('off')
    
    img_path = f"temp_eq_{int(time.time()*1000)}.png"
    plt.savefig(img_path, dpi=300, bbox_inches='tight')
    plt.close(fig)
    
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(12)
    run = p.add_run()
    run.add_picture(img_path, width=Cm(12))
    
    try:
        os.remove(img_path)
    except Exception:
        pass

def render_code_box(doc, code_lines):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_background(cell, "F8F9FA")
    set_cell_margins(cell, top=120, bottom=120, left=180, right=180)
    set_table_borders(table, color="D0D7DE", sz="4", val="single")
    
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(2)
    
    for idx, l in enumerate(code_lines):
        r = p.add_run(l + ("\n" if idx < len(code_lines)-1 else ""))
        r.font.name = 'Consolas'
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(36, 41, 47)
        
    doc.add_paragraph()

def render_styled_table(doc, table_lines):
    rows_data = []
    for line in table_lines:
        if re.match(r'^[\|\s\:\-\+]+$', line):
            continue
        parts = [p.strip() for p in line.split('|')[1:-1]]
        if parts:
            rows_data.append(parts)
            
    if not rows_data:
        return
        
    num_rows = len(rows_data)
    num_cols = max(len(r) for r in rows_data)
    
    table = doc.add_table(rows=num_rows, cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table, color="999999", sz="4", val="single")
    
    # Lebar total teks = 14 cm (21 cm - 4 cm kiri - 3 cm kanan)
    total_w_cm = 14.0
    
    # Tentukan proporsi kolom berdasarkan jumlah kolom
    if num_cols == 5:
        # Table Tim atau Table Komparasi atau Table 4.2 atau Table 3.1
        if "NIM" in rows_data[0]:
            col_proportions = [0.06, 0.22, 0.16, 0.16, 0.40]
        elif "Parameter" in rows_data[0][0]:
            col_proportions = [0.20, 0.20, 0.20, 0.20, 0.20]
        elif any("Permasalahan" in str(h) for h in rows_data[0]):
            col_proportions = [0.05, 0.22, 0.23, 0.28, 0.22]
        else:
            col_proportions = [0.06, 0.22, 0.16, 0.16, 0.40]
    elif num_cols == 6:
        # Table 2.1 Penelitian Terdahulu
        col_proportions = [0.05, 0.15, 0.20, 0.15, 0.22, 0.23]
    elif num_cols == 7:
        # Table 4.1 Gantt Chart
        col_proportions = [0.06, 0.44, 0.10, 0.10, 0.10, 0.10, 0.10]
    else:
        # Proporsional merata
        col_proportions = [1.0 / num_cols] * num_cols
        
    col_widths_cm = [p * total_w_cm for p in col_proportions]
    
    for r_idx, r_data in enumerate(rows_data):
        row = table.rows[r_idx]
        
        # Mencegah baris terpotong di tengah halaman
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        
        is_header = (r_idx == 0)
        if is_header:
            trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
            
        for c_idx in range(num_cols):
            cell = row.cells[c_idx]
            cell.width = Cm(col_widths_cm[c_idx])
            cell_text = r_data[c_idx] if c_idx < len(r_data) else ""
            set_cell_margins(cell, top=100, bottom=100, left=130, right=130)
            
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(2)
            
            if is_header:
                set_cell_background(cell, "EAECEF")
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(cell_text)
                run.bold = True
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (c_idx == 0 or (num_cols == 7 and c_idx >= 2)) else WD_ALIGN_PARAGRAPH.LEFT
                parse_inline_formatting(p, cell_text)
                for run in p.runs:
                    run.font.size = Pt(9.5)

def render_flowchart_box(doc):
    # Buat tabel boks proses diagram alir 4 fase yang sangat rapi di Word
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_background(cell, "F8FAFC")
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)
    set_table_borders(table, color="0284C7", sz="6", val="single")
    
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.space_after = Pt(4)
    
    r_head = p.add_run("DIAGRAM ALIR KETERTELUSURAN TBS (TRACEABILITY TO PLANTATION)\n")
    r_head.bold = True
    r_head.font.size = Pt(11)
    r_head.font.name = 'Times New Roman'
    r_head.font.color.rgb = RGBColor(15, 23, 42)
    
    r_sub = p.add_run("Alur Rantai Pasok Hulu-ke-Hilir Berbasis Virtual RFID Biometrik Alamiah\n")
    r_sub.italic = True
    r_sub.font.size = Pt(9.5)
    r_sub.font.name = 'Times New Roman'
    r_sub.font.color.rgb = RGBColor(71, 85, 105)
    
    phases = [
        ("MULAI: MISI PATROLI UDARA DRONE", [
            "Wahana drone terbang menyusuri baris tanaman kelapa sawit pada ketinggian aman."
        ]),
        ("FASE 1: DI POHON (Inisiasi Identitas Digital oleh Drone Edge-AI)", [
            "• Pemindaian Tajuk: Kamera Full HD dan Sensor ToF memindai buah dari jarak aman 1.5 – 3.0 meter.",
            "• Deteksi YOLO Nano: Klasifikasi kematangan buah (bunch_ripe). Jika belum matang -> lanjut ke pohon berikutnya.",
            "• Hover Stabil & Ekstraksi Ciri: Drone hover stabil (1.5 – 2.0 m), normalisasi crop RoI diameter 10 cm, ekstraksi fitur (kerapatan duri/brondolan, rasio kontur, tekstur GLCM, gradien CIE-LAB).",
            "• Dual Ranging & Spasial: Sensor ToF VL53L1X + visual pinhole model mengukur jarak target presisi milimeter. Koordinat ganda dicatat (GPS WGS84 untuk EUDR & Cartesian lokal kanopi X,Y,Z).",
            "• Pembangkitan Bio-UID: Hash kriptografi UUIDv5 dibangkitkan dan disimpan ke basis data lokal SpatiaLite (STATUS: READY_TO_HARVEST)."
        ]),
        ("FASE 2: DI KEBUN / TPH (Verifikasi Panen Fisik Petani & Mandor)", [
            "• Pemanduan Panen PWA: Pemanen melihat peta persebaran pohon siap panen di HP secara offline via WiFi lokal modul.",
            "• Pemotongan & Pengumpulan: Tandan matang dipotong dan dikumpulkan ke Tempat Pengumpulan Hasil (TPH).",
            "• Verifikasi Foto TPH: Mandor memotret tandan di TPH dengan overlay lingkaran RoI 10 cm via aplikasi PWA.",
            "• Pencocokan Biometrik: Algoritma cosine similarity memverifikasi keaslian (Similarity >= 85%).",
            "  - [Ya]: Status diperbarui menjadi HARVEST_VERIFIED dengan stempel waktu resmi (timestamp) & ID Petani.",
            "  - [Tidak]: Sistem membunyikan peringatan Anomali/Buah Curian (Tolak/Karantina di TPH)."
        ]),
        ("FASE 3: PENGANGKUTAN TRUK (Logistik Pengiriman TBS)", [
            "• Pemuatan Hasil Panen: Seluruh tandan buah sawit yang telah lolos verifikasi panen dimuat ke truk pengangkut TBS.",
            "• Asosiasi Data Spasial: Himpunan Bio-UID tandan terikat dengan ID Petani, stempel waktu panen, dan poligon GeoJSON lahan kebun berstandar EUDR.",
            "• Pengangkutan Efisien: Logistik berjalan mandiri dengan biaya minim tanpa ketergantungan tag fisik, kertas, maupun kode QR."
        ]),
        ("FASE 4: DI PABRIK KELAPA SAWIT / PKS (Pendeteksian Ulang Biometrik)", [
            "• Pemilihan Basis Data Kebun: Petugas di stasiun sortasi (loading ramp) membuka PWA dan memilih ID kebun/kelompok tani pengirim.",
            "• Perekaman Putaran Tandan: Kamera inspeksi merekam video putaran tandan (2–3 detik) dengan normalisasi pencahayaan CLAHE.",
            "• Pencocokan Set-to-Set Matching Langsung:",
            "  - [Cocok (≥ 85%)]: TBS divalidasi sah (VERIFIED) dan dialirkan ke lini Segregated Certified Sustainable CPO bernilai jual premium.",
            "  - [Tidak Cocok]: TBS ditandai anomali (UNRECOGNIZED) dan dipisahkan ke area karantina untuk audit legalitas fisik."
        ]),
        ("SELESAI: PENGOLAHAN CPO 100% BEBAS BENDA ASING PERUSAK MESIN", [
            "Pabrik memproduksi CPO bersertifikasi penuh tanpa risiko pisau thresher/digester rusak akibat paku RFID fisik."
        ])
    ]
    
    for phase_title, steps in phases:
        p_p = cell.add_paragraph()
        p_p.paragraph_format.space_before = Pt(6)
        p_p.paragraph_format.space_after = Pt(2)
        p_p.paragraph_format.line_spacing = 1.15
        
        r_pt = p_p.add_run(phase_title)
        r_pt.bold = True
        r_pt.font.name = 'Times New Roman'
        r_pt.font.size = Pt(10)
        if "MULAI" in phase_title or "SELESAI" in phase_title:
            r_pt.font.color.rgb = RGBColor(21, 128, 61) if "SELESAI" in phase_title else RGBColor(15, 23, 42)
        else:
            r_pt.font.color.rgb = RGBColor(2, 132, 199)
            
        for s in steps:
            p_s = cell.add_paragraph()
            p_s.paragraph_format.line_spacing = 1.15
            p_s.paragraph_format.space_after = Pt(2)
            p_s.paragraph_format.left_indent = Inches(0.2)
            r_s = p_s.add_run(s)
            r_s.font.name = 'Times New Roman'
            r_s.font.size = Pt(9.5)
            r_s.font.color.rgb = RGBColor(51, 65, 85)
            
    doc.add_paragraph() # Spacing

def render_mermaid_chart(doc, mermaid_code):
    """
    Merender diagram mermaid menjadi gambar via mermaid.ink API.
    """
    import base64
    import requests
    import time
    
    b64 = base64.b64encode(mermaid_code.encode('utf-8')).decode('utf-8')
    try:
        res = requests.get(f'https://mermaid.ink/img/{b64}')
        if res.status_code == 200:
            img_path = f"temp_mermaid_{int(time.time()*1000)}.png"
            with open(img_path, 'wb') as f:
                f.write(res.content)
            
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run()
            run.add_picture(img_path, width=Cm(15))
            
            try:
                os.remove(img_path)
            except:
                pass
            return
    except Exception as e:
        print("Gagal render mermaid via API:", e)
        
    # Fallback ke render_flowchart_box jika API gagal
    render_flowchart_box(doc)

def convert_md_to_professional_docx(md_path, docx_path):
    doc = Document()
    
    # 2. Atur Margin (Kiri 4cm, Kanan 3cm, Atas 3cm, Bawah 3cm)
    for section in doc.sections:
        section.top_margin = Cm(3)
        section.bottom_margin = Cm(3)
        section.left_margin = Cm(4)
        section.right_margin = Cm(3)
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)
    normal_style.paragraph_format.line_spacing = 1.5
    normal_style.paragraph_format.space_after = Pt(4)
    
    # --- HALAMAN JUDUL / COVER RESMI (Sesuai Standar Universitas Trisakti) ---
    
    # 1. Jenis Dokumen
    p_dok = doc.add_paragraph()
    p_dok.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dok.paragraph_format.space_before = Pt(20)
    p_dok.paragraph_format.space_after = Pt(12)
    r_dok = p_dok.add_run("PROPOSAL CAPSTONE DESIGN PROJECT")
    r_dok.bold = True
    r_dok.font.size = Pt(12)
    r_dok.font.name = 'Times New Roman'

    # 2. Judul Proposal (bold, uppercase, center, line spacing 1.3)
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(24)
    p_title.paragraph_format.line_spacing = 1.3
    r_title = p_title.add_run(
        "PENERAPAN BIOMETRIK ALAMIAH SEBAGAI PENGGANTI RFID\n"
        "PADA SISTEM KETELUSURAN TANDAN BUAH SAWIT RAKYAT\n"
        "BERBASIS EDGE-AI"
    )
    r_title.bold = True
    r_title.font.size = Pt(14)
    r_title.font.name = 'Times New Roman'

    # 3. Logo Universitas Trisakti (Cek file logo, jika belum ada sediakan placeholder rapi)
    logo_files = ['logo_trisakti.png', 'logo_trisakti.jpg', 'logo.png', 'logo.jpg']
    found_logo = None
    for lf in logo_files:
        lp = os.path.join(os.path.dirname(md_path), lf)
        if os.path.exists(lp):
            found_logo = lp
            break
            
    if found_logo:
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(14)
        p_logo.paragraph_format.space_after = Pt(24)
        run_logo = p_logo.add_run()
        run_logo.add_picture(found_logo, width=Cm(4.5))
    else:
        # Placeholder rapi untuk logo yang dapat disisipkan user nanti
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(28)
        p_logo.paragraph_format.space_after = Pt(4)
        r_ph1 = p_logo.add_run("[ TEMPAT LOGO UNIVERSITAS TRISAKTI ]")
        r_ph1.bold = True
        r_ph1.font.size = Pt(11)
        r_ph1.font.name = 'Times New Roman'
        r_ph1.font.color.rgb = RGBColor(120, 120, 120)
        
        p_subph = doc.add_paragraph()
        p_subph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_subph.paragraph_format.space_before = Pt(0)
        p_subph.paragraph_format.space_after = Pt(36)
        r_ph2 = p_subph.add_run("(Silakan tambahkan file logo_trisakti.png pada folder proyek atau sisipkan gambar logo di sini)")
        r_ph2.italic = True
        r_ph2.font.size = Pt(9.5)
        r_ph2.font.name = 'Times New Roman'
        r_ph2.font.color.rgb = RGBColor(150, 150, 150)

    # 4. "Disusun Oleh:"
    p_disusun = doc.add_paragraph()
    p_disusun.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_disusun.paragraph_format.space_before = Pt(10)
    p_disusun.paragraph_format.space_after = Pt(8)
    r_disusun = p_disusun.add_run("Disusun Oleh:")
    r_disusun.bold = True
    r_disusun.font.size = Pt(12)
    r_disusun.font.name = 'Times New Roman'

    # 5. Tabel Nama Anggota (format 3 kolom: Nama rata kiri, : rata tengah, NIM rata kiri, borderless)
    team_members = [
        ("YUSTIANAS ROMBON", "064002300015"),
        ("MUHAMMAD REZA SUGIARTO", "064002300035"),
        ("RAFAEL GALA HERLAMBANG", "064002300036"),
        ("NUZURUL HAQI FADILLAH", "064002300022"),
        ("MIFTAH RAMADHAN", "064002300028"),
    ]

    tbl_team = doc.add_table(rows=len(team_members), cols=3)
    tbl_team.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row_idx, (name, nim) in enumerate(team_members):
        row = tbl_team.rows[row_idx]
        # Kolom 1: Nama
        cell_name = row.cells[0]
        cell_name.width = Cm(7.2)
        p_n = cell_name.paragraphs[0]
        p_n.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_n.paragraph_format.space_before = Pt(1.5)
        p_n.paragraph_format.space_after = Pt(1.5)
        r_n = p_n.add_run(name)
        r_n.font.name = 'Times New Roman'
        r_n.font.size = Pt(11)
        r_n.bold = True
        
        # Kolom 2: Titik dua
        cell_sep = row.cells[1]
        cell_sep.width = Cm(0.5)
        p_s = cell_sep.paragraphs[0]
        p_s.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_s.paragraph_format.space_before = Pt(1.5)
        p_s.paragraph_format.space_after = Pt(1.5)
        r_s = p_s.add_run(":")
        r_s.font.name = 'Times New Roman'
        r_s.font.size = Pt(11)
        
        # Kolom 3: NIM
        cell_nim = row.cells[2]
        cell_nim.width = Cm(3.5)
        p_nim = cell_nim.paragraphs[0]
        p_nim.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_nim.paragraph_format.space_before = Pt(1.5)
        p_nim.paragraph_format.space_after = Pt(1.5)
        r_nim = p_nim.add_run(nim)
        r_nim.font.name = 'Times New Roman'
        r_nim.font.size = Pt(11)

    # Hapus semua border dari tabel nama
    tblPr = tbl_team._tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement('w:tblPr')
        tbl_team._tbl.insert(0, tblPr)
    no_borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '  <w:bottom w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '  <w:left w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '  <w:right w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '  <w:insideH w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '  <w:insideV w:val="none" w:sz="0" w:space="0" w:color="auto"/>'
        '</w:tblBorders>'
    )
    tblPr.append(no_borders)

    # 6. Footer: Program Studi, Fakultas, Universitas, Kota, Tahun
    p_footer = doc.add_paragraph()
    p_footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_footer.paragraph_format.space_before = Pt(36)
    p_footer.paragraph_format.line_spacing = 1.2
    lines_footer = [
        "PROGRAM STUDI INFORMATIKA",
        "FAKULTAS TEKNOLOGI INDUSTRI",
        "UNIVERSITAS TRISAKTI",
        "JAKARTA",
        "2026"
    ]
    for idx_f, line_f in enumerate(lines_footer):
        r_f = p_footer.add_run(line_f)
        r_f.bold = True
        r_f.font.size = Pt(12)
        r_f.font.name = 'Times New Roman'
        if idx_f < len(lines_footer) - 1:
            p_footer.add_run("\n")

    doc.add_page_break()

    # Baca file Markdown
    with open(md_path, 'r', encoding='utf-8') as f:
        md_text = f.read()
        
    md_text = re.sub(r'<style>.*?</style>', '', md_text, flags=re.DOTALL)
    
    lines = md_text.split('\n')
    i = 0
    table_lines = []
    body_started = False
    
    while i < len(lines):
        line = lines[i].strip()
        
        # Lewati cover duplikat dari markdown sampai konten bodi dimulai
        if not body_started:
            if line.startswith('## TIM PENGEMBANG') or line.startswith('# BAB I'):
                body_started = True
            else:
                i += 1
                continue
                
        # Tabel
        if line.startswith('|') and line.endswith('|'):
            table_lines.append(line)
            i += 1
            continue
        elif table_lines:
            render_styled_table(doc, table_lines)
            table_lines = []
            
        if not line:
            i += 1
            continue
            
        # Heading 1 (# ...)
        if line.startswith('# '):
            h_text = line[2:].strip()
            
            # Page break hanya sebelum DAFTAR PUSTAKA atau LAMPIRAN untuk menjaga batas 20 halaman
            if ('DAFTAR PUSTAKA' in h_text.upper() or 'LAMPIRAN' in h_text.upper()):
                doc.add_page_break()
                
            m_bab = re.match(r'^(BAB\s+[IVXLCDM]+)[:\s]+(.*)$', h_text, re.IGNORECASE)
            if m_bab:
                bab_num = m_bab.group(1).upper()
                bab_title = m_bab.group(2).strip().upper()
                
                p1 = doc.add_paragraph()
                p1.paragraph_format.space_before = Pt(14)
                p1.paragraph_format.space_after = Pt(4)
                p1.paragraph_format.keep_with_next = True
                p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r1 = p1.add_run(bab_num)
                r1.bold = True
                r1.font.size = Pt(14)
                r1.font.name = 'Times New Roman'
                
                p2 = doc.add_paragraph()
                p2.paragraph_format.space_before = Pt(0)
                p2.paragraph_format.space_after = Pt(18)
                p2.paragraph_format.keep_with_next = True
                p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
                r2 = p2.add_run(bab_title)
                r2.bold = True
                r2.font.size = Pt(14)
                r2.font.name = 'Times New Roman'
            else:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(14)
                p.paragraph_format.space_after = Pt(18)
                p.paragraph_format.keep_with_next = True
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(h_text.upper())
                run.bold = True
                run.font.size = Pt(14)
                run.font.name = 'Times New Roman'
            
        # Heading 2 (## ...)
        elif line.startswith('## '):
            h_text = line[3:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(h_text)
            run.bold = True
            run.font.size = Pt(12)
            run.font.name = 'Times New Roman'
            
        # Heading 3 (### ...)
        elif line.startswith('### '):
            h_text = line[4:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(h_text)
            run.bold = True
            run.font.size = Pt(12)
            run.font.name = 'Times New Roman'
            
        # Heading 4 (#### ...)
        elif line.startswith('#### '):
            h_text = line[5:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(h_text)
            run.bold = True
            run.italic = True
            run.font.size = Pt(11)
            run.font.name = 'Times New Roman'
            
        # Display Math Equation ($$ ... $$)
        elif line.startswith('$$') and line.endswith('$$') and len(line) > 4:
            eq_content = line[2:-2].strip()
            render_display_equation(doc, eq_content)
            
        # Mermaid Diagram -> Sisipkan Boks Diagram Alir Terstruktur Formal
        elif line.startswith('```mermaid'):
            # Skip baris pembuka dan seluruh isi diagram sampai penutup ```
            mermaid_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                mermaid_lines.append(lines[i])
                i += 1
            mermaid_code = "\\n".join(mermaid_lines)
            render_mermaid_chart(doc, mermaid_code)
            
            p_cap = doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_after = Pt(12)
            r_cap = p_cap.add_run("Gambar 2.1 Diagram Alir Pelacakan Rantai Pasok TBS Berbasis Biometrik Alamiah")
            r_cap.font.size = Pt(10.5)
            r_cap.bold = True
            r_cap.font.name = 'Times New Roman'
            
        # Code Block (Python / SQL)
        elif line.startswith('```'):
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith('```'):
                code_lines.append(lines[i])
                i += 1
            render_code_box(doc, code_lines)
            
        # List Item (* atau -)
        elif line.startswith('* ') or line.startswith('- '):
            p = doc.add_paragraph(style='List Bullet')
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(2)
            parse_inline_formatting(p, line[2:].strip())
            
        # Numbered List
        elif re.match(r'^\d+\.\s', line):
            m = re.match(r'^(\d+\.)\s(.*)$', line)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.left_indent = Inches(0.4)
            p.paragraph_format.first_line_indent = Inches(-0.4)
            p.paragraph_format.space_after = Pt(2)
            r_num = p.add_run(f"{m.group(1)} ")
            r_num.bold = True
            r_num.font.name = 'Times New Roman'
            parse_inline_formatting(p, m.group(2).strip())
            
        elif line == '---':
            pass
            
        else:
            # Paragraph Biasa (Justify, indent 1.25 cm, 1.15 spasi)
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_after = Pt(3)
            if not line.startswith('**Gambar') and not line.startswith('**Tabel') and not line.startswith('<div'):
                p.paragraph_format.first_line_indent = Inches(0.4)
            parse_inline_formatting(p, line)
            
        i += 1
        
    if table_lines:
        render_styled_table(doc, table_lines)
        
    doc.save(docx_path)
    print(f"File DOCX Profesional berhasil disimpan di: {docx_path}")

if __name__ == "__main__":
    md_file = r"c:\Users\yusti\.gemini\antigravity-ide\scratch\drone_project\PROPOSAL_CAPSTONE.md"
    docx_file = r"c:\Users\yusti\.gemini\antigravity-ide\scratch\drone_project\PROPOSAL_CAPSTONE.docx"
    convert_md_to_professional_docx(md_file, docx_file)
