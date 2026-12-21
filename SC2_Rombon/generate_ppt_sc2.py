"""
Generator Presentasi PowerPoint (.pptx) Progres Modul SC 2 (Yustianas Rombon)
Membangun file OpenXML .pptx standar (16:9 Widescreen) lengkap dengan:
- Elemen shape & text box native PowerPoint (100% dapat diedit di MS PowerPoint)
- Gambar diagram alir arsitektur SC 2 & grafik hasil eksperimen resolusi tinggi (300 DPI)
"""
from __future__ import annotations

import json
import os
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image

ROOT = Path(__file__).resolve().parent
SC2_DIR = ROOT / "software" / "sc2_ranging"
RES_DIR = SC2_DIR / "experiments" / "results"
OUT_PPTX = ROOT / "PROGRES_SC2_YUSTIANAS_ROMBON.pptx"

# Ukuran Slide Widescreen 16:9 dalam EMU (1 inch = 914400 EMU)
# 13.333 inch x 7.5 inch = 12192000 x 6858000 EMU
SLIDE_W = 12192000
SLIDE_H = 6858000


def inch(val: float) -> int:
    return int(round(val * 914400))


def pt(val: float) -> int:
    return int(round(val * 100))


def generate_architecture_diagram(out_png: Path) -> None:
    """Membuat diagram blok alur algoritma & integrasi SC 2 resolusi tinggi."""
    fig, ax = plt.subplots(figsize=(12.0, 5.0), dpi=250)
    ax.set_xlim(0, 12.0)
    ax.set_ylim(0, 5.0)
    ax.axis("off")

    def draw_box(x, y, w, h, title, lines, bg, border, title_color="#0F172A", font_sz=8.4):
        rect = patches.FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.04,rounding_size=0.12",
            facecolor=bg, edgecolor=border, linewidth=2.0
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.22, title, fontsize=10.0, fontweight="bold",
                ha="center", va="center", color=title_color)
        ax.plot([x + 0.12, x + w - 0.12], [y + h - 0.40, y + h - 0.40], color=border, linewidth=1.0, alpha=0.6)
        txt = "\n".join(lines)
        ax.text(x + 0.14, y + h - 0.50, txt, fontsize=font_sz, ha="left", va="top",
                color="#1E293B", linespacing=1.30)

    # Input boxes (Kiri)
    draw_box(0.15, 3.40, 2.55, 1.35, "INPUT 1: SC 1 (Reza)",
             ["• Deteksi YOLO Nano", "• BBox: (x1, y1, x2, y2)", "• Resolusi 1640 x 1232 px", "• Kelas: bunch_ripe"],
             "#FEF3C7", "#D97706", "#92400E")
    draw_box(0.15, 1.80, 2.55, 1.35, "INPUT 2: Sensor ToF",
             ["• Laser VL53L1X (I2C)", "• Long Mode (0.04 - 4.0 m)", "• FoV Dipersempit 15°", "• Jarak Tengah & Status"],
             "#E0F2FE", "#0284C7", "#075985")
    draw_box(0.15, 0.20, 2.55, 1.35, "INPUT 3: RPL (Haqi)",
             ["• Telemetri MAVLink UART", "• GPS: Lat, Lon (WGS84)", "• Altitude AGL (meter)", "• Heading, Pitch, Roll"],
             "#EDE9FE", "#7C3AED", "#5B21B6")

    # Core SC 2 container (Tengah)
    core_bg = patches.FancyBboxPatch(
        (3.15, 0.15), 5.45, 4.65,
        boxstyle="round,pad=0.05,rounding_size=0.18",
        facecolor="#F0FDF4", edgecolor="#16A34A", linewidth=2.5, linestyle="--"
    )
    ax.add_patch(core_bg)
    ax.text(5.875, 4.62, "MODUL INTI SC 2 — YUSTIANAS ROMBON", fontsize=11.5,
            fontweight="bold", ha="center", va="center", color="#15803D")

    draw_box(3.35, 3.20, 2.35, 1.22, "1. Pinhole Ranger",
             ["• d = f_px * W / w_bbox", "• Filter tepi terpotong", "• Gabung lebar & tinggi", "• Estimasi (d_vis, σ_vis)"],
             "#FFFFFF", "#22C55E", "#166534")
    draw_box(6.05, 3.20, 2.35, 1.22, "2. 2-State Kalman",
             ["• Bobot 1/σ² otomatis", "• Outlier gating (3σ)", "• State: [jarak d, laju v]", "• Fallback saat silau"],
             "#FFFFFF", "#22C55E", "#166534")
    draw_box(3.35, 1.72, 5.05, 1.18, "3. Hover Lock Controller (Zona Aman)",
             ["• Status: TOO_FAR (>2.5m) | IN_RANGE (1.5–2.5m) | TOO_CLOSE (<1.5m)",
              "• HOVER_LOCK: Stabil di 1.5–2.5 m selama ≥ 1.0 dtk (σ < 0.15 m)",
              "• Hitung koreksi jarak maju/mundur (correction_m) ke drone"],
             "#FFFFFF", "#15803D", "#14532D", font_sz=8.2)
    draw_box(3.35, 0.30, 5.05, 1.15, "4. Spatial & Canopy Mapper (3D Ray + WGS84)",
             ["• Azimuth θ dari Sinar Pandang Kamera (bebas error GPS 1.5–3m)",
              "• Sektor 8 Arah Mata Angin + Tinggi Z -> cartesian_id (NE-Z3.5)",
              "• Proyeksi Batang & Pencocokan Pohon GeoJSON (Tree Re-ID)"],
             "#FFFFFF", "#0D9488", "#115E59", font_sz=8.2)

    # Output boxes (Kanan)
    draw_box(9.05, 2.60, 2.75, 2.05, "OUTPUT 1: RD 1 (Rafael)",
             ["• Paket JSON SC2Output", "• tree_id (Pohon Terdekat)", "• cartesian_id (NE-Z3.5)",
              "• GPS Tandan & Pohon", "• Input Hash Bio-UID", "  (UUIDv5 SpatiaLite)"],
             "#FCE7F3", "#DB2777", "#9D174D")
    draw_box(9.05, 0.25, 2.75, 2.05, "OUTPUT 2: SC 1 & RPL",
             ["• Sinyal HOVER_LOCK", "  picu capture RoI 10cm", "• Offset correction_m",
              "  tahan posisi drone", "• Status telemetri live", "  ke Dashboard PWA"],
             "#FFEDD5", "#EA580C", "#9A3412")

    # Panah penghubung yang rapi tanpa memotong teks
    arrow_kw = dict(arrowstyle="->,head_width=0.22,head_length=0.22", color="#334155", lw=2.0)
    # Input 1 -> Pinhole Ranger
    ax.annotate("", xy=(3.32, 3.85), xytext=(2.73, 4.05), arrowprops=arrow_kw)
    # Pinhole Ranger -> 2-State Kalman
    ax.annotate("", xy=(6.02, 3.81), xytext=(5.73, 3.81), arrowprops=arrow_kw)
    # Input 2 (ToF) -> lewat koridor kosong (x=2.94, lalu y=3.05) menuju bawah 2-State Kalman
    ax.plot([2.74, 2.94, 2.94, 6.60], [2.48, 2.48, 3.05, 3.05], color="#0284C7", lw=2.0)
    ax.annotate("", xy=(6.60, 3.18), xytext=(6.60, 3.02),
                arrowprops=dict(arrowstyle="->,head_width=0.22,head_length=0.22", color="#0284C7", lw=2.0))
    # 2-State Kalman -> Hover Lock Controller
    ax.annotate("", xy=(7.20, 2.93), xytext=(7.20, 3.18), arrowprops=arrow_kw)
    # Hover Lock Controller -> Spatial Mapper
    ax.annotate("", xy=(5.875, 1.48), xytext=(5.875, 1.70), arrowprops=arrow_kw)
    # Input 3 (MAVLink) -> Spatial Mapper
    ax.annotate("", xy=(3.32, 0.85), xytext=(2.73, 0.85), arrowprops=arrow_kw)
    # Hover Lock -> Output 2 (SC1 & RPL)
    ax.annotate("", xy=(9.02, 1.55), xytext=(8.43, 2.25), arrowprops=arrow_kw)
    # Spatial Mapper -> Output 1 (RD1)
    ax.annotate("", xy=(9.02, 3.55), xytext=(8.43, 0.95), arrowprops=arrow_kw)

    plt.tight_layout()
    plt.savefig(out_png, dpi=250)
    plt.close()


# ==============================================================================
# Helper Pembangun XML Slide PowerPoint (OpenXML Native Shapes & Pictures)
# ==============================================================================
class SlideBuilder:
    def __init__(self):
        self.shapes: list[str] = []
        self.rels: list[tuple[str, str, str]] = []  # (rId, type, target)
        self._id_counter = 2

    def _next_id(self) -> int:
        val = self._id_counter
        self._id_counter += 1
        return val

    def add_rect(self, x: float, y: float, w: float, h: float,
                 fill_hex: str, line_hex: str | None = None,
                 line_w_pt: float = 1.0, rounded: bool = False) -> None:
        sid = self._next_id()
        geom = "roundRect" if rounded else "rect"
        av = '<a:avLst><a:gd name="adj" fmla="val 6000"/></a:avLst>' if rounded else '<a:avLst/>'
        line_xml = ""
        if line_hex:
            line_xml = f'<a:ln w="{int(line_w_pt * 12700)}"><a:solidFill><a:srgbClr val="{line_hex}"/></a:solidFill></a:ln>'
        else:
            line_xml = '<a:ln><a:noFill/></a:ln>'

        self.shapes.append(f"""
        <p:sp>
          <p:nvSpPr>
            <p:cNvPr id="{sid}" name="Rect {sid}"/>
            <p:cNvSpPr/>
            <p:nvPr/>
          </p:nvSpPr>
          <p:spPr>
            <a:xfrm>
              <a:off x="{inch(x)}" y="{inch(y)}"/>
              <a:ext cx="{inch(w)}" cy="{inch(h)}"/>
            </a:xfrm>
            <a:prstGeom prst="{geom}">{av}</a:prstGeom>
            <a:solidFill><a:srgbClr val="{fill_hex}"/></a:solidFill>
            {line_xml}
          </p:spPr>
          <p:txBody>
            <a:bodyPr/>
            <a:lstStyle/>
            <a:p/>
          </p:txBody>
        </p:sp>""")

    def add_textbox(self, x: float, y: float, w: float, h: float,
                    paragraphs: list[dict],
                    fill_hex: str | None = None,
                    line_hex: str | None = None,
                    line_w_pt: float = 1.0,
                    rounded: bool = False,
                    anchor: str = "t",
                    pad_in: float = 0.12) -> None:
        """
        paragraphs: list of dict:
          - text: str (atau runs: list of dict {text, bold, italic, color, size, font})
          - size: float (pt, default 14)
          - bold: bool
          - italic: bool
          - color: str (hex, default '1E293B')
          - align: 'l' | 'ctr' | 'r'
          - space_after: float (pt, default 4)
          - space_before: float (pt, default 0)
          - font: str (default 'Segoe UI')
        """
        sid = self._next_id()
        geom = "roundRect" if rounded else "rect"
        av = '<a:avLst><a:gd name="adj" fmla="val 5000"/></a:avLst>' if rounded else '<a:avLst/>'
        fill_xml = f'<a:solidFill><a:srgbClr val="{fill_hex}"/></a:solidFill>' if fill_hex else '<a:noFill/>'
        line_xml = (f'<a:ln w="{int(line_w_pt * 12700)}"><a:solidFill><a:srgbClr val="{line_hex}"/></a:solidFill></a:ln>'
                    if line_hex else '<a:ln><a:noFill/></a:ln>')

        p_xml_list = []
        for p in paragraphs:
            align = p.get("align", "l")
            spc_bef = int(p.get("space_before", 0) * 100)
            spc_aft = int(p.get("space_after", 4) * 100)
            ln_spc = int(p.get("line_spacing_pct", 118) * 1000)
            pPr = (f'<a:pPr algn="{align}">'
                   f'<a:lnSpc><a:spcPct val="{ln_spc}"/></a:lnSpc>'
                   f'<a:spcBef><a:spcPts val="{spc_bef}"/></a:spcBef>'
                   f'<a:spcAft><a:spcPts val="{spc_aft}"/></a:spcAft>'
                   f'</a:pPr>')

            runs = p.get("runs")
            if not runs:
                runs = [{
                    "text": p.get("text", ""),
                    "size": p.get("size", 13),
                    "bold": p.get("bold", False),
                    "italic": p.get("italic", False),
                    "color": p.get("color", "1E293B"),
                    "font": p.get("font", "Segoe UI"),
                }]

            r_xml_list = []
            for r in runs:
                sz = pt(r.get("size", p.get("size", 13)))
                b = ' b="1"' if r.get("bold", p.get("bold", False)) else ''
                i = ' i="1"' if r.get("italic", p.get("italic", False)) else ''
                col = r.get("color", p.get("color", "1E293B"))
                fnt = r.get("font", p.get("font", "Segoe UI"))
                txt = escape(str(r.get("text", "")))
                r_xml_list.append(
                    f'<a:r>'
                    f'<a:rPr lang="id-ID" sz="{sz}"{b}{i} dirty="0">'
                    f'<a:solidFill><a:srgbClr val="{col}"/></a:solidFill>'
                    f'<a:latin typeface="{fnt}"/>'
                    f'<a:cs typeface="{fnt}"/>'
                    f'</a:rPr>'
                    f'<a:t>{txt}</a:t>'
                    f'</a:r>'
                )
            p_xml_list.append(f'<a:p>{pPr}{"".join(r_xml_list)}</a:p>')

        pad = inch(pad_in)
        self.shapes.append(f"""
        <p:sp>
          <p:nvSpPr>
            <p:cNvPr id="{sid}" name="TextBox {sid}"/>
            <p:cNvSpPr txBox="1"/>
            <p:nvPr/>
          </p:nvSpPr>
          <p:spPr>
            <a:xfrm>
              <a:off x="{inch(x)}" y="{inch(y)}"/>
              <a:ext cx="{inch(w)}" cy="{inch(h)}"/>
            </a:xfrm>
            <a:prstGeom prst="{geom}">{av}</a:prstGeom>
            {fill_xml}
            {line_xml}
          </p:spPr>
          <p:txBody>
            <a:bodyPr wrap="square" lIns="{pad}" tIns="{pad}" rIns="{pad}" bIns="{pad}" anchor="{anchor}"/>
            <a:lstStyle/>
            {"".join(p_xml_list)}
          </p:txBody>
        </p:sp>""")

    def add_image(self, img_path: Path, media_name: str, x: float, y: float,
                  max_w: float, max_h: float) -> None:
        """Menyisipkan gambar dengan menjaga aspect ratio asli di dalam kotak (max_w, max_h)."""
        with Image.open(img_path) as im:
            iw, ih = im.size
        aspect = iw / ih
        w = max_w
        h = w / aspect
        if h > max_h:
            h = max_h
            w = h * aspect
        # Center image inside bounding box
        cx = x + (max_w - w) / 2.0
        cy = y + (max_h - h) / 2.0

        sid = self._next_id()
        rId = f"rIdImg{len(self.rels) + 2}"
        self.rels.append((rId, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image", f"../media/{media_name}"))

        self.shapes.append(f"""
        <p:pic>
          <p:nvPicPr>
            <p:cNvPr id="{sid}" name="Picture {sid}"/>
            <p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr>
            <p:nvPr/>
          </p:nvPicPr>
          <p:blipFill>
            <a:blip r:embed="{rId}"/>
            <a:stretch><a:fillRect/></a:stretch>
          </p:blipFill>
          <p:spPr>
            <a:xfrm>
              <a:off x="{inch(cx)}" y="{inch(cy)}"/>
              <a:ext cx="{inch(w)}" cy="{inch(h)}"/>
            </a:xfrm>
            <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
          </p:spPr>
        </p:pic>""")

    def add_header(self, slide_num: int, total_slides: int, category: str, title: str, subtitle: str = "") -> None:
        # Background putih bersih
        self.add_rect(0, 0, 13.333, 7.5, "F8FAFC")
        # Top banner navy-emerald
        self.add_rect(0, 0, 13.333, 0.98, "0F172A")
        self.add_rect(0, 0.98, 13.333, 0.06, "10B981")

        # Badge kategori
        self.add_textbox(0.45, 0.14, 9.5, 0.30, [{
            "text": f"PALMTAG CAPSTONE PROJECT  |  DIVISI SISTEM CERDAS 2 (SC 2) — {category.upper()}",
            "size": 10, "bold": True, "color": "34D399"
        }], pad_in=0.02)

        # Judul Slide
        self.add_textbox(0.45, 0.38, 11.2, 0.52, [{
            "text": title,
            "size": 21, "bold": True, "color": "FFFFFF"
        }], pad_in=0.02)

        # Nomor slide di kanan atas
        self.add_textbox(11.7, 0.25, 1.2, 0.45, [{
            "text": f"{slide_num} / {total_slides}",
            "size": 13, "bold": True, "color": "94A3B8", "align": "r"
        }], fill_hex="1E293B", line_hex="334155", rounded=True, anchor="ctr", pad_in=0.04)

        # Footer
        self.add_rect(0, 7.18, 13.333, 0.32, "E2E8F0")
        self.add_textbox(0.45, 7.20, 8.5, 0.28, [{
            "text": "Yustianas Rombon (064002300015) — Spatial Positioning & Dual Ranging (SC 2) | Informatika Universitas Trisakti",
            "size": 9.5, "color": "475569"
        }], pad_in=0.02)
        if subtitle:
            self.add_textbox(8.5, 7.20, 4.4, 0.28, [{
                "text": subtitle,
                "size": 9.5, "bold": True, "color": "0F766E", "align": "r"
            }], pad_in=0.02)

    def to_xml(self) -> str:
        return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm>
          <a:off x="0" y="0"/>
          <a:ext cx="0" cy="0"/>
          <a:chOff x="0" y="0"/>
          <a:chExt cx="0" cy="0"/>
        </a:xfrm>
      </p:grpSpPr>
      {"".join(self.shapes)}
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sld>"""

    def rels_xml(self) -> str:
        items = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>'
        ]
        for rId, rType, target in self.rels:
            items.append(f'<Relationship Id="{rId}" Type="{rType}" Target="{target}"/>')
        return f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  {"".join(items)}
</Relationships>"""


# ==============================================================================
# Pembangunan 10 Slide Presentasi Progres SC 2
# ==============================================================================
def build_slides(arch_png: Path) -> tuple[list[SlideBuilder], dict[str, Path]]:
    slides: list[SlideBuilder] = []
    media_files: dict[str, Path] = {
        "arch_sc2.png": arch_png,
        "fig1_ranging.png": RES_DIR / "fig1_ranging_error_comparison.png",
        "fig2_kalman.png": RES_DIR / "fig2_kalman_tracking_profile.png",
        "fig3_canopy.png": RES_DIR / "fig3_canopy_and_plantation_map.png",
    }
    TOTAL = 10

    # --------------------------------------------------------------------------
    # SLIDE 1: COVER / JUDUL
    # --------------------------------------------------------------------------
    s1 = SlideBuilder()
    s1.add_rect(0, 0, 13.333, 7.5, "0F172A")
    s1.add_rect(0, 0, 0.35, 7.5, "10B981")
    s1.add_rect(0.35, 0, 0.08, 7.5, "0284C7")

    s1.add_textbox(0.9, 0.75, 11.5, 0.55, [{
        "text": "LAPORAN PROGRES CAPSTONE DESIGN PROJECT — KELOMPOK PALMTAG",
        "size": 13, "bold": True, "color": "34D399"
    }], fill_hex="1E293B", line_hex="10B981", rounded=True, anchor="ctr")

    s1.add_textbox(0.9, 1.55, 11.5, 1.6, [
        {"text": "Pengembangan Algoritma Spatial Positioning & Dual Ranging (SC 2)", "size": 30, "bold": True, "color": "FFFFFF", "space_after": 10},
        {"text": "Penerapan Biometrik Alamiah Tandan Buah Sawit sebagai Solusi Efektif Sistem Ketelusuran (Traceability) Berbasis Virtual RFID", "size": 16, "color": "94A3B8"}
    ])

    # 3 Highlight Cards di Cover
    s1.add_textbox(0.9, 3.45, 3.65, 1.75, [
        {"text": "1. ALGORITMA INTI", "size": 12, "bold": True, "color": "38BDF8", "space_after": 6},
        {"text": "• Dual Ranging (ToF VL53L1X + Visual Pinhole Camera Model)\n• 2-State Kalman Filter & Outlier Gating\n• View-Ray 3D Canopy & WGS84 Mapper", "size": 11.5, "color": "E2E8F0"}
    ], fill_hex="1E293B", line_hex="0284C7", line_w_pt=1.5, rounded=True)

    s1.add_textbox(4.82, 3.45, 3.65, 1.75, [
        {"text": "2. DATASET DUMMY & SIMULATOR", "size": 12, "bold": True, "color": "FBBF24", "space_after": 6},
        {"text": "• GeoJSON Kebun Sawit 259 Pohon (Tapung, Kampar, Riau — Pola 9 m)\n• Simulator Drone 10 FPS + Ground Truth\n• 3 Profil Cuaca (Indoor, Shade, Sun)", "size": 11.5, "color": "E2E8F0"}
    ], fill_hex="1E293B", line_hex="D97706", line_w_pt=1.5, rounded=True)

    s1.add_textbox(8.75, 3.45, 3.65, 1.75, [
        {"text": "3. HASIL & CAPAIAN", "size": 12, "bold": True, "color": "34D399", "space_after": 6},
        {"text": "• MAE Jarak: 9.3 cm (Lab) & 9.6 cm (Teduh)\n• Akurasi Tree Re-ID: 100.0%\n• Error Azimuth Kanopi θ: 1.8°\n• 19 Unit Tests Lulus 100% (Siap RPi 5)", "size": 11.5, "color": "E2E8F0"}
    ], fill_hex="1E293B", line_hex="10B981", line_w_pt=1.5, rounded=True)

    # Identitas Box bawah
    s1.add_textbox(0.9, 5.55, 11.5, 1.35, [
        {"runs": [
            {"text": "Disusun Oleh:  ", "size": 13, "color": "94A3B8"},
            {"text": "YUSTIANAS ROMBON  (NIM: 064002300015)", "size": 15, "bold": True, "color": "FFFFFF"},
            {"text": "   —   Ketua Tim & Divisi Sistem Cerdas 2 (SC 2)", "size": 13, "bold": True, "color": "34D399"}
        ], "space_after": 6},
        {"text": "Program Studi Informatika • Fakultas Teknologi Industri • Universitas Trisakti • Jakarta • 2026", "size": 12, "color": "CBD5E1"}
    ], fill_hex="1E293B", line_hex="334155", rounded=True, anchor="ctr")
    slides.append(s1)

    # --------------------------------------------------------------------------
    # SLIDE 2: PERAN & ARSITEKTUR MODUL SC 2
    # --------------------------------------------------------------------------
    s2 = SlideBuilder()
    s2.add_header(2, TOTAL, "Konteks & Arsitektur", "Peran Modul SC 2 dalam Sistem Smart Vision & Ranging Pod", "Repositori: software/sc2_ranging/")

    s2.add_textbox(0.45, 1.18, 12.43, 1.15, [
        {"text": "Tantangan Teknis yang Diselesaikan oleh Jobdesk SC 2 (Masalah 1 & Masalah 3 Proposal):", "size": 13, "bold": True, "color": "0F172A", "space_after": 4},
        {"text": "1. Menjaga drone melakukan pemindaian nirkontak dari jarak terbang aman (1.5 – 2.5 meter) agar baling-baling tidak menabrak pelepah sawit berduri, sekaligus menstabilkan skala pengambilan foto biometrik RoI 10 cm walaupun sensor laser ToF silau oleh matahari.", "size": 11.5, "color": "334155", "space_after": 2},
        {"text": "2. Memetakan setiap tandan ke koordinat lokal tajuk pohon 360° (cartesian_id) dan GPS global (WGS84) untuk mengatasi keterbatasan GPS standar (error 1.5–3 m di bawah kanopi) sehingga 3–4 tandan di satu pohon yang sama tetap memiliki Virtual RFID (Bio-UID) unik.", "size": 11.5, "color": "334155"}
    ], fill_hex="EFF6FF", line_hex="3B82F6", line_w_pt=1.2, rounded=True)

    s2.add_image(arch_png, "arch_sc2.png", 0.45, 2.42, 12.43, 4.65)
    slides.append(s2)

    # --------------------------------------------------------------------------
    # SLIDE 3: ALGORITMA BAGIAN 1 — DUAL RANGING (PINHOLE + TOF)
    # --------------------------------------------------------------------------
    s3 = SlideBuilder()
    s3.add_header(3, TOTAL, "Bagian 1: Algoritma", "Algoritma Estimasi Jarak Ganda (Visual Pinhole + Sensor ToF)", "palmtag_ranging/ranging/pinhole.py & sensors/tof.py")

    # Kolom Kiri: Visual Pinhole
    s3.add_textbox(0.45, 1.20, 6.05, 5.75, [
        {"text": "A. Estimasi Jarak Visual (Pinhole Camera Model)", "size": 15, "bold": True, "color": "9A3412", "space_after": 8},
        {"text": "Memanfaatkan ukuran kotak deteksi (Bounding Box) tandan sawit dari model YOLO Nano (SC 1) pada kamera Raspberry Pi Cam V2 (Sony IMX219, mode binning 1640×1232 px, fx = fy = 1357 px):", "size": 12, "color": "1E293B", "space_after": 10},
        {"text": "Rumus Kedalaman Optik (Sepanjang Sumbu Z Kamera):\n   • Dari Lebar BBox :  d_w = (fx × W_prior) / w_bbox\n   • Dari Tinggi BBox :  d_h = (fy × H_prior) / h_bbox\n   dengan ukuran prior TBS matang: W = 0.40 m, H = 0.50 m (±15%)", "size": 11.5, "bold": True, "color": "7C2D12", "font": "Consolas", "space_after": 10},
        {"text": "Inovasi & Penanganan Kasus Tepi (Edge-Clipping):", "size": 12.5, "bold": True, "color": "9A3412", "space_after": 4},
        {"text": "• Deteksi Tepi Terpotong: Jika tepi BBox menyentuh batas frame (≤ 3 px dari tepi layar), dimensi tersebut otomatis dibuang karena tidak mewakili ukuran utuh tandan.", "size": 11.5, "color": "334155", "space_after": 4},
        {"text": "• Propagasi Ketidakpastian (σ_vis): Menghitung standar deviasi jarak dari gabungan variasi ukuran alami tandan (15%) dan ketidakpastian piksel BBox YOLO (±4 px):", "size": 11.5, "color": "334155", "space_after": 4},
        {"text": "  σ_vis = d × √( σ_rel² + (σ_pix / √(w² + h²))² )", "size": 11.5, "bold": True, "color": "7C2D12", "font": "Consolas", "space_after": 4},
        {"text": "• Penggabungan Optimal: d_w dan d_h digabung dengan rata-rata berbobot inverse-variance (w_i = 1 / σ_i²).", "size": 11.5, "color": "334155"}
    ], fill_hex="FFF7ED", line_hex="EA580C", line_w_pt=1.5, rounded=True)

    # Kolom Kanan: Sensor ToF VL53L1X
    s3.add_textbox(6.80, 1.20, 6.08, 5.75, [
        {"text": "B. Sensor Laser Time-of-Flight (ToF VL53L1X)", "size": 15, "bold": True, "color": "075985", "space_after": 8},
        {"text": "Mengukur jarak absolut berbasis waktu pantul pulsa foton inframerah 940 nm melalui bus I2C (alamat 0x29) pada Raspberry Pi:", "size": 12, "color": "1E293B", "space_after": 10},
        {"text": "Konfigurasi & Pemodelan Ketidakpastian Adaptif:\n   • Mode Jarak : Long Mode (jangkauan 0.04 m – 4.00 m)\n   • Timing Budget : 50 ms (~20 Hz), SPAD RoI FoV = 15°\n   • Model Sigma : σ_model(d) = 0.015 m + 0.010 × d", "size": 11.5, "bold": True, "color": "0C4A6E", "font": "Consolas", "space_after": 10},
        {"text": "Mekanisme Verifikasi Target & Stabilitas (Anti-Salah Tembak):", "size": 12.5, "bold": True, "color": "075985", "space_after": 4},
        {"text": "• Ray-In-BBox Check (_tof_hits_bbox): Sinar laser ToF berada di pusat optik kamera (cx, cy). Modul SC 2 memverifikasi apakah titik pusat (cx, cy) benar-benar berada di dalam kotak BBox tandan sebelum memakai bacaan ToF.", "size": 11.5, "color": "334155", "space_after": 4},
        {"text": "• Sliding Stability Window (5 Bacaan Terakhir): Menghitung standar deviasi riil dari 5 bacaan terakhir untuk mendeteksi jitter akibat silau matahari atau pantulan daun:", "size": 11.5, "color": "334155", "space_after": 4},
        {"text": "  σ_ToF = √( σ_model(d)² + Var(hist_5) )", "size": 11.5, "bold": True, "color": "0C4A6E", "font": "Consolas", "space_after": 4},
        {"text": "• Jika sinar ToF meleset dari tandan (mengenai batang di belakang), bacaan ToF diabaikan agar tidak merusak estimasi jarak.", "size": 11.5, "color": "334155"}
    ], fill_hex="F0F9FF", line_hex="0284C7", line_w_pt=1.5, rounded=True)
    slides.append(s3)

    # --------------------------------------------------------------------------
    # SLIDE 4: ALGORITMA BAGIAN 2 — KALMAN FILTER & HOVER LOCK
    # --------------------------------------------------------------------------
    s4 = SlideBuilder()
    s4.add_header(4, TOTAL, "Bagian 1: Algoritma", "Fusi Sensor Dinamis (2-State Kalman Filter) & Hover Lock Controller", "palmtag_ranging/ranging/fusion.py & hover_logic.py")

    # Box Atas Kiri: Fusi Inverse Variance
    s4.add_textbox(0.45, 1.20, 6.05, 2.75, [
        {"text": "1. Fusi Instan Berbobot Variansi Terbalik (Inverse-Variance)", "size": 14, "bold": True, "color": "166534", "space_after": 6},
        {"text": "Menggantikan bobot statis (0.7 ToF / 0.3 Visual) dengan bobot dinamis otomatis berdasarkan tingkat kepercayaan (1/σ²) masing-masing sensor pada setiap frame:", "size": 11.5, "color": "1E293B", "space_after": 6},
        {"text": "w_ToF = (1/σ_ToF²) / (1/σ_ToF² + 1/σ_vis²)\nz_raw = w_ToF · z_ToF + (1 - w_ToF) · z_vis", "size": 11.5, "bold": True, "color": "14532D", "font": "Consolas", "space_after": 6},
        {"text": "• Outlier Gating (Chi-Square χ² > 9.0 / 3σ): Jika selisih |z_ToF - z_vis| > 3σ gabungan, ToF dianggap meleset ke latar belakang dan otomatis ditolak.", "size": 11, "color": "334155"}
    ], fill_hex="F0FDF4", line_hex="16A34A", line_w_pt=1.5, rounded=True)

    # Box Bawah Kiri: 2-State Kalman Filter
    s4.add_textbox(0.45, 4.10, 6.05, 2.85, [
        {"text": "2. Tracking Temporal dengan 2-State Kalman Filter", "size": 14, "bold": True, "color": "166534", "space_after": 6},
        {"text": "Melacak vektor state x = [d, v]ᵀ (jarak d dan kecepatan mendekat drone v = dd/dt):", "size": 11.5, "color": "1E293B", "space_after": 6},
        {"text": "• Prediksi : d_k|k-1 = d_k-1 + v_k-1 · Δt  ;  P = F P Fᵀ + Q(σ_a)\n• Inovasi  : y = z_raw - d_k|k-1          ;  S = P_00 + σ_raw²\n• Gating   : Tolak update jika y² / S > 9.0 (3σ gate)\n• Update   : x = x + K · y                (Formulasi Joseph Stabil)", "size": 11, "bold": True, "color": "14532D", "font": "Consolas", "space_after": 6},
        {"text": "Hasil: Jarak antar-frame sangat halus dan tahan terhadap dropout sensor ToF di bawah terik matahari.", "size": 11, "color": "334155"}
    ], fill_hex="F0FDF4", line_hex="16A34A", line_w_pt=1.5, rounded=True)

    # Box Kanan: Hover Lock State Machine
    s4.add_textbox(6.80, 1.20, 6.08, 5.75, [
        {"text": "3. State Machine Hover Lock Controller (Jarak Aman)", "size": 14, "bold": True, "color": "1E3A8A", "space_after": 8},
        {"text": "Mengatur keselamatan jarak terbang drone terhadap tajuk pohon sawit serta menentukan momen pengambilan citra biometrik:", "size": 11.5, "color": "1E293B", "space_after": 8},
        {"text": "• NO_TARGET : Tidak ada tandan terdeteksi di frame kamera.\n• TOO_FAR   : Jarak d > 2.50 m (saran maju menuju titik ideal 2.0 m).\n• TOO_CLOSE : Jarak d < 1.50 m (bahaya pelepah! Saran mundur segera).\n• IN_RANGE  : Jarak masuk zona aman 1.50 m ≤ d ≤ 2.50 m, menunggu stabil.\n• HOVER_LOCK: Jarak bertahan di dalam [1.50, 2.50] m secara kontinu\n              selama ≥ 1.0 detik dengan ketidakpastian σ ≤ 0.15 m.", "size": 11, "bold": True, "color": "1E3A8A", "font": "Consolas", "space_after": 10},
        {"text": "Fungsi Kontrol Koreksi Posisi (correction_m):", "size": 12.5, "bold": True, "color": "1E3A8A", "space_after": 4},
        {"text": "  Δd_corr = d_kalman - 2.00 m   (dikirim ke bridge MAVLink RPL)", "size": 11.5, "bold": True, "color": "1D4ED8", "font": "Consolas", "space_after": 8},
        {"text": "Saat status mencapai HOVER_LOCK:\n1) Memicu modul SC 1 (Reza) melakukan crop RoI 10 cm & ekstraksi GLCM.\n2) Memicu SpatialMapper menghitung koordinat pohon & cartesian_id.\n3) Mengirim paket JSON SC2Output ke database SpatiaLite RD 1 (Rafael).", "size": 11.5, "color": "334155"}
    ], fill_hex="EFF6FF", line_hex="2563EB", line_w_pt=1.5, rounded=True)
    slides.append(s4)

    # --------------------------------------------------------------------------
    # SLIDE 5: ALGORITMA BAGIAN 3 — SPATIAL POSITIONING (CANOPY + WGS84)
    # --------------------------------------------------------------------------
    s5 = SlideBuilder()
    s5.add_header(5, TOTAL, "Bagian 1: Algoritma", "Algoritma Pemetaan Spasial Ganda (Kanopi Lokal 3D & GPS WGS84)", "palmtag_ranging/spatial/canopy.py & geo.py")

    s5.add_textbox(0.45, 1.18, 12.43, 0.95, [
        {"text": "Mengapa Posisi Tandan pada Kanopi TIDAK Dihitung dari Selisih Koordinat GPS?", "size": 13, "bold": True, "color": "991B1B", "space_after": 2},
        {"text": "Akurasi GPS standar (Ublox M8N) di bawah tajuk sawit memiliki simpangan 1.5 – 3.0 meter, sedangkan jarak tandan dari batang hanya ~0.8 meter. Oleh karena itu, modul SC 2 menghitung orientasi kanopi (θ, Z) murni dari Vektor Sinar Pandang Kamera 3D (View-Ray ENU) dan kompas drone (bebas dari error GPS horizontal!).", "size": 11.5, "color": "7F1D1D"}
    ], fill_hex="FEF2F2", line_hex="DC2626", line_w_pt=1.2, rounded=True)

    # 3 Langkah Spasial
    s5.add_textbox(0.45, 2.28, 4.0, 4.70, [
        {"text": "Langkah 1: Back-Projection 3D & Transformasi ENU", "size": 13.5, "bold": True, "color": "0F766E", "space_after": 6},
        {"text": "Titik pusat BBox (cx, cy) dan kedalaman Kalman (d) diproyeksikan ke koordinat 3D kamera, lalu dirotasi ke kerangka East-North-Up (ENU) menggunakan matriks rotasi Euler dari telemetri MAVLink (heading ψ, pitch θ, roll φ):", "size": 11, "color": "1E293B", "space_after": 8},
        {"text": "p_cam = [ (u-cx)·d/fx, (v-cy)·d/fy, d ]ᵀ\n\nΔENU = R_body→ENU(ψ,θ,φ) ·\n       (R_mount · p_cam + t_offset)", "size": 10.5, "bold": True, "color": "115E59", "font": "Consolas", "space_after": 8},
        {"text": "• Memperhitungkan offset fisik pemasangan lensa kamera terhadap antena GPS drone (+10 cm depan, -8 cm bawah).", "size": 11, "color": "334155"}
    ], fill_hex="F0FDFA", line_hex="0D9488", line_w_pt=1.5, rounded=True)

    s5.add_textbox(4.66, 2.28, 4.0, 4.70, [
        {"text": "Langkah 2: Koordinat Kanopi & cartesian_id Unik", "size": 13.5, "bold": True, "color": "1D4ED8", "space_after": 6},
        {"text": "Karena tandan yang terlihat kamera pasti menghadap ke arah drone, sudut azimuth tandan pada batang pohon (θ) berlawanan arah dengan sinar pandang (ray_bearing):", "size": 11, "color": "1E293B", "space_after": 8},
        {"text": "θ = (azimuth(r_ENU) + 180°) mod 360°\nZ = alt_AGL + ΔU_ENU\nX = r·sin(θ),  Y = r·cos(θ)  (r = 0.8m)", "size": 10.5, "bold": True, "color": "1E3A8A", "font": "Consolas", "space_after": 8},
        {"text": "• Sudut θ dibagi menjadi 8 Sektor Mata Angin (N, NE, E, SE, S, SW, W, NW).\n• Tinggi Z dibulatkan ke pita 0.5 m.\n• Menghasilkan cartesian_id (contoh: NE-Z3.5) sebagai pembeda tandan di pohon yang sama.", "size": 11, "color": "334155"}
    ], fill_hex="EFF6FF", line_hex="2563EB", line_w_pt=1.5, rounded=True)

    s5.add_textbox(8.88, 2.28, 4.0, 4.70, [
        {"text": "Langkah 3: Proyeksi WGS84 & Tree Re-Identification", "size": 13.5, "bold": True, "color": "6D28D9", "space_after": 6},
        {"text": "Menentukan koordinat GPS global tandan dan mencocokkannya dengan database pohon kebun (GeoJSON) menggunakan proyeksi akurat pyproj UTM Zona 47N (EPSG:32647):", "size": 11, "color": "1E293B", "space_after": 8},
        {"text": "1) GPS Tandan : (lat_b, lon_b) dari ΔE, ΔN\n2) Estimasi Batang : 0.8 m di belakang\n   tandan sepanjang sinar pandang\n3) Nearest Tree Search : radius ≤ 4.5 m", "size": 10.5, "bold": True, "color": "4C1D95", "font": "Consolas", "space_after": 8},
        {"text": "• Karena jarak tanam sawit 9.0 meter (radius pencarian 4.5 m >> error GPS 1.5 m), algoritma mampu mengenali ID pohon (tree_id) secara konsisten.", "size": 11, "color": "334155"}
    ], fill_hex="F5F3FF", line_hex="7C3AED", line_w_pt=1.5, rounded=True)
    slides.append(s5)

    # --------------------------------------------------------------------------
    # SLIDE 6: DATA DUMMY BAGIAN 1 — GEOSPASIAL KEBUN SAWIT
    # --------------------------------------------------------------------------
    s6 = SlideBuilder()
    s6.add_header(6, TOTAL, "Bagian 2: Dataset Dummy", "Dataset Dummy 1: Geospasial Kebun Sawit Rakyat (GeoJSON EUDR)", "data/sample_plantation.geojson (259 Pohon)")

    s6.add_textbox(0.45, 1.20, 4.55, 5.75, [
        {"text": "Spesifikasi Dataset Kebun Contoh", "size": 15, "bold": True, "color": "166534", "space_after": 8},
        {"text": "Dibangkitkan menggunakan script tools/generate_sample_plantation.py dengan mengacu pada karakteristik riil perkebunan sawit rakyat:", "size": 11.5, "color": "1E293B", "space_after": 8},
        {"text": "• Lokasi Referensi:\n  Desa Tanjung Sawit, Kec. Tapung,\n  Kab. Kampar, Riau (Sentra Sawit Rakyat)\n• Titik Origin (Barat Daya):\n  0.60100° N, 101.07450° E (UTM 47N)\n• Atribut Kepatuhan EUDR:\n  - plot_id   : KMP-TPG-001\n  - farmer_id : PTN-0001\n  - Luas Lahan: 1.98 Hektare (19.800 m²)\n• Pola Tanam & Populasi:\n  - Pola Segitiga Sama Sisi 9.0 meter\n  - Jarak antar-baris: 9 × sin(60°) = 7.79 m\n  - Azimuth baris tanam: 2.5°\n  - Total Populasi: 259 Pohon (~131 pohon/ha)\n• Penomoran ID Pohon:\n  KMP-TPG-001-R02-P01 s/d R18-P16", "size": 11, "bold": True, "color": "14532D", "font": "Consolas", "space_after": 8},
        {"text": "Siap diganti dengan poligon GPS kebun asli kapan saja tanpa mengubah kode algoritma.", "size": 11, "italic": True, "color": "334155"}
    ], fill_hex="F0FDF4", line_hex="16A34A", line_w_pt=1.5, rounded=True)

    s6.add_image(RES_DIR / "fig3_canopy_and_plantation_map.png", "fig3_canopy.png", 5.15, 1.20, 7.73, 5.75)
    slides.append(s6)

    # --------------------------------------------------------------------------
    # SLIDE 7: DATA DUMMY BAGIAN 2 — SIMULATOR PENERBANGAN & NOISE SENSOR
    # --------------------------------------------------------------------------
    s7 = SlideBuilder()
    s7.add_header(7, TOTAL, "Bagian 2: Dataset Dummy", "Dataset Dummy 2: Simulator Penerbangan End-to-End & Noise Sensor", "tools/simulate_flight.py & experiments/results/*.csv")

    s7.add_textbox(0.45, 1.20, 6.05, 5.75, [
        {"text": "A. Skenario Penerbangan & Ground Truth Tandan", "size": 14.5, "bold": True, "color": "0F172A", "space_after": 6},
        {"text": "Simulator membangkitkan dunia virtual 3D (class World) pada 15 pohon sampel (total 30 tandan buah segar) dengan frekuensi 10 FPS (~2.263 frame per kondisi cuaca):", "size": 11.5, "color": "334155", "space_after": 8},
        {"text": "1. Parameter Ground Truth Tandan (Bunch):\n   • Jumlah per pohon : 1 – 3 tandan acak\n   • Sudut Azimuth θ  : Uniform(0°, 360°)\n   • Radius dari batang: Uniform(0.5 m, 1.0 m)\n   • Tinggi Tandan Z  : Uniform(2.0 m, 6.0 m)\n   • Dimensi Fisik TBS: Lebar N(0.40, 0.06m), Panjang N(0.50, 0.07m)", "size": 11, "bold": True, "color": "1E293B", "font": "Consolas", "space_after": 8},
        {"text": "2. Profil Manuver Pendekatan Drone:\n   • Muncul pada jarak 4.0 m di depan sisi pohon tempat tandan berada.\n   • Terbang maju dengan kecepatan 0.4 m/s hingga jarak berhenti ~2.0 m.\n   • Melakukan hover selama 3.0 detik dengan gangguan osilasi angin:\n     - Goyangan jarak maju-mundur : ±4 cm (sinusoidal)\n     - Error arah hadap (yaw)     : N(0°, 4.0°) + osilasi ±1.5°\n     - Goyangan pitch & roll      : ±1.5° dan ±1.0°", "size": 11, "color": "334155"}
    ], fill_hex="FFFFFF", line_hex="94A3B8", line_w_pt=1.5, rounded=True)

    s7.add_textbox(6.80, 1.20, 6.08, 5.75, [
        {"text": "B. Pemodelan Noise Sensor & 3 Profil Pencahayaan", "size": 14.5, "bold": True, "color": "0F172A", "space_after": 6},
        {"text": "Seluruh sensor disimulasikan dengan karakteristik error perangkat keras asli:", "size": 11.5, "color": "334155", "space_after": 6},
        {"text": "• MockDetector (Pengganti YOLO SC 1):\n  Noise koordinat piksel BBox σ = 3.0 px + gagal deteksi (dropout) 5%.\n• SimulatedTelemetry (MAVLink & GPS Ublox M8N):\n  Drift bias GPS lambat (random walk) σ = 1.2 m + noise cepat 0.3 m;\n  Noise kompas heading σ = 2.0°; Noise altimeter AGL σ = 10 cm.", "size": 11, "color": "1E293B", "space_after": 8},
        {"text": "• SimulatedToF (3 Profil Gangguan Cahaya Matahari):", "size": 12, "bold": True, "color": "075985", "space_after": 4},
        {"text": "  1) INDOOR (Laboratorium):\n     Jarak maks = 4.0 m | Dropout =  1% | Skala Noise = 1.0x\n  2) SHADE (Di Bawah Kanopi Teduh Kebun):\n     Jarak maks = 3.0 m | Dropout = 10% | Skala Noise = 1.5x\n  3) SUN (Terik Matahari Langsung / Silau Inframerah):\n     Jarak maks = 1.8 m | Dropout = 35% | Skala Noise = 3.0x", "size": 10.8, "bold": True, "color": "0C4A6E", "font": "Consolas", "space_after": 8},
        {"text": "Dataset Output CSV yang Dihasilkan (experiments/results/):\n• sim_{indoor,shade,sun}_frames.csv (6.789 total baris log frame)\n• sim_{indoor,shade,sun}_locks.csv  (90 baris evaluasi HOVER_LOCK)", "size": 11, "bold": True, "color": "166534"}
    ], fill_hex="F8FAFC", line_hex="0284C7", line_w_pt=1.5, rounded=True)
    slides.append(s7)

    # --------------------------------------------------------------------------
    # SLIDE 8: HASIL EKSPERIMEN 1 — AKURASI ESTIMASI JARAK (MAE & RMSE)
    # --------------------------------------------------------------------------
    s8 = SlideBuilder()
    s8.add_header(8, TOTAL, "Bagian 3: Hasil & Evaluasi", "Hasil Eksperimen 1: Perbandingan Error Estimasi Jarak (MAE & RMSE)", "fig1_ranging_error_comparison.png")

    s8.add_image(RES_DIR / "fig1_ranging_error_comparison.png", "fig1_ranging.png", 0.45, 1.15, 12.43, 3.85)

    # 3 Analisis Cards di Bawah Grafik
    s8.add_textbox(0.45, 5.10, 4.0, 1.90, [
        {"text": "1. Kondisi Indoor / Lab", "size": 13, "bold": True, "color": "166534", "space_after": 4},
        {"text": "• MAE Dual Fusion : 9.3 cm (Target <10 cm)\n• MAE Visual Saja : 17.7 cm\n• Ketersediaan ToF: 64.6% frame\n• Fusi Kalman menurunkan error sebesar 47.5% dibanding visual pinhole murni.", "size": 11, "color": "1E293B"}
    ], fill_hex="F0FDF4", line_hex="16A34A", line_w_pt=1.4, rounded=True)

    s8.add_textbox(4.66, 5.10, 4.0, 1.90, [
        {"text": "2. Kondisi Kanopi Teduh (Shade)", "size": 13, "bold": True, "color": "075985", "space_after": 4},
        {"text": "• MAE Dual Fusion : 9.6 cm (Target <10 cm)\n• RMSE Dual Fusion: 13.8 cm\n• Saat HOVER_LOCK, rata-rata error jarak ke tandan hanya 6.2 cm (sangat presisi untuk normalisasi RoI 10 cm).", "size": 11, "color": "1E293B"}
    ], fill_hex="F0F9FF", line_hex="0284C7", line_w_pt=1.4, rounded=True)

    s8.add_textbox(8.88, 5.10, 4.0, 1.90, [
        {"text": "3. Ketahanan Terik Matahari (Sun)", "size": 13, "bold": True, "color": "9A3412", "space_after": 4},
        {"text": "• Ketersediaan ToF anjlok ke 2.8% frame karena silau matahari (batas range 1.8m).\n• Sistem TIDAK GAGAL: Kalman Filter otomatis fallback ke Visual Pinhole (MAE 17.7 cm, Lock Rate 80%).", "size": 11, "color": "1E293B"}
    ], fill_hex="FFF7ED", line_hex="EA580C", line_w_pt=1.4, rounded=True)
    slides.append(s8)

    # --------------------------------------------------------------------------
    # SLIDE 9: HASIL EKSPERIMEN 2 — PROFIL TRACKING KALMAN & METRIK SPASIAL
    # --------------------------------------------------------------------------
    s9 = SlideBuilder()
    s9.add_header(9, TOTAL, "Bagian 3: Hasil & Evaluasi", "Hasil Eksperimen 2: Tracking Kalman Filter & Akurasi Pemetaan Spasial", "fig2_kalman_tracking_profile.png & benchmark_summary.json")

    s9.add_image(RES_DIR / "fig2_kalman_tracking_profile.png", "fig2_kalman.png", 0.45, 1.20, 6.85, 5.75)

    s9.add_textbox(7.45, 1.20, 5.43, 5.75, [
        {"text": "Rekapitulasi Akurasi Spasial Saat HOVER_LOCK", "size": 14.5, "bold": True, "color": "0F172A", "space_after": 6},
        {"text": "Hasil evaluasi terhadap Ground Truth pada 30 tandan uji di 3 kondisi pencahayaan:", "size": 11.5, "color": "334155", "space_after": 8},
        {"text": "--------------------------------------------------------\nParameter Uji          Indoor     Shade      Sun\n--------------------------------------------------------\nMAE Jarak Fused        9.3 cm     9.6 cm     17.7 cm\nError Jarak saat Lock  5.8 cm     6.2 cm     14.6 cm\nHover Lock Tercapai    96.7%      96.7%      80.0%\nAkurasi Tree Re-ID     100.0%     100.0%     100.0%\nError Azimuth Kanopi θ 1.8°       1.9°       1.8°\nError Tinggi Kanopi Z  8.6 cm     8.7 cm     10.1 cm\ncartesian_id Exact     82.8%      82.8%      87.5%\nError GPS Horizontal   1.37 m     1.48 m     1.30 m\n--------------------------------------------------------", "size": 10.2, "bold": True, "color": "0F172A", "font": "Consolas", "space_after": 8},
        {"text": "Temuan Kunci:", "size": 12.5, "bold": True, "color": "166534", "space_after": 4},
        {"text": "1. Tree Re-ID Mencapai 100%: Walaupun GPS drone meleset ~1.4 m, pencocokan pohon ke GeoJSON kebun tetap 100% akurat karena jarak tanam sawit 9 m (radius cocok 4.5 m).\n2. Sudut Kanopi θ Sangat Presisi (~1.8°): Karena dihitung dari sinar pandang kamera + kompas (bukan selisih GPS), sektor arah tandan (N, NE, E, dst.) terpetakan hampir tanpa meleset.", "size": 11, "color": "334155"}
    ], fill_hex="FFFFFF", line_hex="10B981", line_w_pt=1.5, rounded=True)
    slides.append(s9)

    # --------------------------------------------------------------------------
    # SLIDE 10: KONTRAK INTEGRASI TIM, KESIMPULAN & NEXT STEPS
    # --------------------------------------------------------------------------
    s10 = SlideBuilder()
    s10.add_header(10, TOTAL, "Integrasi & Kesimpulan", "Kontrak Output JSON Tim, Status Pengujian, & Langkah Selanjutnya", "docs/SC2_INTERFACE_CONTRACT.md")

    # Kiri: Contoh JSON Output
    s10.add_textbox(0.45, 1.20, 5.95, 5.75, [
        {"text": "Paket Output JSON Modul SC 2 (SC2Output)", "size": 14.5, "bold": True, "color": "075985", "space_after": 4},
        {"text": "Format data standar yang dikirimkan modul SC 2 ke modul RD 1 (Rafael) untuk di-hash menjadi Virtual RFID (Bio-UID UUIDv5):", "size": 11, "color": "334155", "space_after": 6},
        {"text": "{\n  \"timestamp\": 1729160000.12,\n  \"hover_state\": \"HOVER_LOCK\",\n  \"ranging\": {\n    \"distance_m\": 2.04,\n    \"sigma_m\": 0.05,\n    \"source\": \"FUSED\",\n    \"tof_m\": 2.03,\n    \"visual_m\": 2.06,\n    \"tof_weight\": 0.65\n  },\n  \"spatial\": {\n    \"tree_id\": \"KMP-TPG-001-R02-P01\",\n    \"tree_lat\": 0.6010557,\n    \"tree_lon\": 101.0745711,\n    \"tree_match_dist_m\": 0.42,\n    \"bunch_lat\": 0.6010512,\n    \"bunch_lon\": 101.0745680,\n    \"bunch_height_m\": 3.52,\n    \"theta_deg\": 46.2,\n    \"sector\": \"NE\",\n    \"cartesian_id\": \"NE-Z3.5\"\n  }\n}", "size": 9.8, "bold": True, "color": "0C4A6E", "font": "Consolas"}
    ], fill_hex="F0F9FF", line_hex="0284C7", line_w_pt=1.5, rounded=True)

    # Kanan Atas: Status Kesiapan Software SC 2
    s10.add_textbox(6.65, 1.20, 6.23, 2.75, [
        {"text": "Status Kesiapan Modul SC 2 Saat Ini (100% Selesai)", "size": 14.5, "bold": True, "color": "166534", "space_after": 6},
        {"text": "✅ Algoritma Modular Lengkap: Pinhole Ranger, ToF Driver, 2-State Kalman Filter, Hover Lock Controller, Canopy & WGS84 Spatial Mapper.\n✅ 19 Automated Unit Tests Lulus 100% (tests/test_ranging.py & test_geo.py).\n✅ Kontrak Integrasi Tim Terkunci: Siap menerima BBox dari SC 1 (Reza), TelemetryFrame dari RPL (Haqi), dan menyuplai SC2Output ke RD 1 (Rafael).\n✅ Arsitektur Dual-Mode: Mendukung mode 'sim' (simulasi laptop) dan 'hardware' (Raspberry Pi 5 via I2C VL53L1X & UART MAVLink).", "size": 11.2, "color": "1E293B"}
    ], fill_hex="F0FDF4", line_hex="16A34A", line_w_pt=1.5, rounded=True)

    # Kanan Bawah: Next Steps
    s10.add_textbox(6.65, 4.15, 6.23, 2.80, [
        {"text": "Langkah Selanjutnya (Next Steps menuju Integrasi Fisik)", "size": 14.5, "bold": True, "color": "9A3412", "space_after": 6},
        {"text": "1. Integrasi Model YOLO Nano (SC 1): Memasukkan model .onnx/.tflite dari Reza ke subclass BunchDetector pada detector.py.\n2. Integrasi Bio-UID & SpatiaLite (RD 1) & FastAPI PWA (RPL): Menghubungkan output JSON SC 2 langsung ke pipeline database lokal.\n3. Perakitan & Kalibrasi Hardware Pod: Memasang sensor ToF VL53L1X & Pi Cam V2 ke Raspberry Pi, mengubah config/default.yaml ke 'mode: hardware', serta melakukan uji kalibrasi jarak fisik terhadap meteran laser (1.0 – 3.0 m).", "size": 11.2, "color": "1E293B"}
    ], fill_hex="FFF7ED", line_hex="EA580C", line_w_pt=1.5, rounded=True)
    slides.append(s10)

    return slides, media_files


# ==============================================================================
# Pemaket Arsip OpenXML (.pptx) Standar ECMA-376
# ==============================================================================
def package_pptx(slides: list[SlideBuilder], media_files: dict[str, Path], out_path: Path) -> None:
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    n_slides = len(slides)

    # 1. [Content_Types].xml
    slide_ct = "\n".join(
        f'  <Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, n_slides + 1)
    )
    content_types_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Default Extension="png" ContentType="image/png"/>
  <Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
  <Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
  <Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
  <Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
  <Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>
  <Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>
  <Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
{slide_ct}
</Types>"""

    # 2. _rels/.rels
    root_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

    # 3. docProps/core.xml & app.xml
    core_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
                   xmlns:dc="http://purl.org/dc/elements/1.1/"
                   xmlns:dcterms="http://purl.org/dc/terms/"
                   xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>Progres Modul SC 2 - Spatial Positioning &amp; Dual Ranging (Yustianas Rombon)</dc:title>
  <dc:creator>Yustianas Rombon (064002300015)</dc:creator>
  <cp:lastModifiedBy>Yustianas Rombon</cp:lastModifiedBy>
  <dcterms:created xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:modified>
</cp:coreProperties>"""

    app_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
            xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Office PowerPoint</Application>
  <PresentationFormat>Widescreen</PresentationFormat>
  <Slides>{n_slides}</Slides>
  <Notes>0</Notes>
  <HiddenSlides>0</HiddenSlides>
  <MMClips>0</MMClips>
  <ScaleCrop>false</ScaleCrop>
  <Company>Universitas Trisakti</Company>
  <LinksUpToDate>false</LinksUpToDate>
  <SharedDoc>false</SharedDoc>
  <HyperlinksChanged>false</HyperlinksChanged>
  <AppVersion>16.0000</AppVersion>
</Properties>"""

    # 4. ppt/presentation.xml & ppt/_rels/presentation.xml.rels
    sld_id_entries = "\n".join(
        f'    <p:sldId id="{256 + i}" r:id="rIdSlide{i}"/>'
        for i in range(1, n_slides + 1)
    )
    presentation_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
                xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
                xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
                saveSubsetFonts="1">
  <p:sldMasterIdLst>
    <p:sldMasterId id="2147483648" r:id="rIdMaster1"/>
  </p:sldMasterIdLst>
  <p:sldIdLst>
{sld_id_entries}
  </p:sldIdLst>
  <p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/>
  <p:notesSz cx="{SLIDE_H}" cy="{SLIDE_W}"/>
</p:presentation>"""

    pres_rels_entries = "\n".join(
        f'  <Relationship Id="rIdSlide{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i}.xml"/>'
        for i in range(1, n_slides + 1)
    )
    presentation_rels_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdMaster1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
  <Relationship Id="rIdPresProps" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps" Target="presProps.xml"/>
  <Relationship Id="rIdViewProps" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps" Target="viewProps.xml"/>
  <Relationship Id="rIdTheme1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>
  <Relationship Id="rIdTableStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles" Target="tableStyles.xml"/>
{pres_rels_entries}
</Relationships>"""

    # 5. Supporting XMLs (presProps, viewProps, tableStyles, slideLayout, slideMaster, theme)
    pres_props_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presProps xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>"""

    view_props_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:viewProps xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"/>"""

    table_styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:tblStyleLst xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" def="{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}"/>"""

    slide_layout_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
             type="blank" preserve="1">
  <p:cSld name="Blank">
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm>
          <a:off x="0" y="0"/>
          <a:ext cx="0" cy="0"/>
          <a:chOff x="0" y="0"/>
          <a:chExt cx="0" cy="0"/>
        </a:xfrm>
      </p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>"""

    slide_layout_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

    slide_master_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
             xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
             xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
  <p:cSld>
    <p:bg>
      <p:bgRef idx="1001">
        <a:schemeClr val="bg1"/>
      </p:bgRef>
    </p:bg>
    <p:spTree>
      <p:nvGrpSpPr>
        <p:cNvPr id="1" name=""/>
        <p:cNvGrpSpPr/>
        <p:nvPr/>
      </p:nvGrpSpPr>
      <p:grpSpPr>
        <a:xfrm>
          <a:off x="0" y="0"/>
          <a:ext cx="0" cy="0"/>
          <a:chOff x="0" y="0"/>
          <a:chExt cx="0" cy="0"/>
        </a:xfrm>
      </p:grpSpPr>
    </p:spTree>
  </p:cSld>
  <p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
  <p:sldLayoutIdLst>
    <p:sldLayoutId id="2147483649" r:id="rId1"/>
  </p:sldLayoutIdLst>
</p:sldMaster>"""

    slide_master_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

    theme_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="PalmTagTheme">
  <a:themeElements>
    <a:clrScheme name="PalmTag">
      <a:dk1><a:srgbClr val="0F172A"/></a:dk1>
      <a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>
      <a:dk2><a:srgbClr val="1E293B"/></a:dk2>
      <a:lt2><a:srgbClr val="F8FAFC"/></a:lt2>
      <a:accent1><a:srgbClr val="10B981"/></a:accent1>
      <a:accent2><a:srgbClr val="0284C7"/></a:accent2>
      <a:accent3><a:srgbClr val="D97706"/></a:accent3>
      <a:accent4><a:srgbClr val="7C3AED"/></a:accent4>
      <a:accent5><a:srgbClr val="DB2777"/></a:accent5>
      <a:accent6><a:srgbClr val="EA580C"/></a:accent6>
      <a:hlink><a:srgbClr val="0284C7"/></a:hlink>
      <a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink>
    </a:clrScheme>
    <a:fontScheme name="PalmTagFonts">
      <a:majorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
      <a:minorFont><a:latin typeface="Segoe UI"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
    </a:fontScheme>
    <a:fmtScheme name="PalmTagFmt">
      <a:fillStyleLst>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
      </a:fillStyleLst>
      <a:lnStyleLst>
        <a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
        <a:ln w="25400"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
        <a:ln w="38100"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>
      </a:lnStyleLst>
      <a:effectStyleLst>
        <a:effectStyle><a:effectLst/></a:effectStyle>
        <a:effectStyle><a:effectLst/></a:effectStyle>
        <a:effectStyle><a:effectLst/></a:effectStyle>
      </a:effectStyleLst>
      <a:bgFillStyleLst>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
        <a:solidFill><a:schemeClr val="phClr"/></a:solidFill>
      </a:bgFillStyleLst>
    </a:fmtScheme>
  </a:themeElements>
</a:theme>"""

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("docProps/core.xml", core_xml)
        zf.writestr("docProps/app.xml", app_xml)
        zf.writestr("ppt/presentation.xml", presentation_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", presentation_rels_xml)
        zf.writestr("ppt/presProps.xml", pres_props_xml)
        zf.writestr("ppt/viewProps.xml", view_props_xml)
        zf.writestr("ppt/tableStyles.xml", table_styles_xml)
        zf.writestr("ppt/slideLayouts/slideLayout1.xml", slide_layout_xml)
        zf.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", slide_layout_rels_xml)
        zf.writestr("ppt/slideMasters/slideMaster1.xml", slide_master_xml)
        zf.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", slide_master_rels_xml)
        zf.writestr("ppt/theme/theme1.xml", theme_xml)

        for idx, s in enumerate(slides, start=1):
            zf.writestr(f"ppt/slides/slide{idx}.xml", s.to_xml())
            zf.writestr(f"ppt/slides/_rels/slide{idx}.xml.rels", s.rels_xml())

        for media_name, file_path in media_files.items():
            if file_path.exists():
                zf.write(file_path, f"ppt/media/{media_name}")


def main() -> None:
    arch_png = RES_DIR / "fig0_sc2_architecture.png"
    RES_DIR.mkdir(parents=True, exist_ok=True)
    generate_architecture_diagram(arch_png)
    print(f"[OK] Diagram arsitektur dibuat: {arch_png}")

    slides, media_files = build_slides(arch_png)
    package_pptx(slides, media_files, OUT_PPTX)
    print(f"[OK] File PPTX berhasil dibuat: {OUT_PPTX} ({OUT_PPTX.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
