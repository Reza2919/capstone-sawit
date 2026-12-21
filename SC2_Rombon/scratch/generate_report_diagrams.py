"""
Generates the high-resolution diagrams specifically tailored for
PERANCANGAN SISTEM CERDAS — PALMTAG (matching the visual design of the NADI reference report):
  1. palmtag_impl_flow.png   -> Diagram Alur Implementasi Sistem Cerdas PalmTag (8-step S-curve + Feedback Loop)
  2. palmtag_stock_flow.png  -> Representasi Stock & Flow Sistem Cerdas PalmTag (Problem Framing)
"""
from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "ppt_assets_sc2"


def generate_implementation_flow(out_png: Path) -> None:
    fig, ax = plt.subplots(figsize=(14.0, 7.8), dpi=260)
    ax.set_xlim(0, 14.0)
    ax.set_ylim(0, 7.8)
    ax.axis("off")
    fig.patch.set_facecolor("#F4F7FA")
    ax.set_facecolor("#F4F7FA")

    # Subtle grid
    for gx in range(0, 15):
        ax.axvline(gx, color="#E2E8F0", lw=0.5, zorder=0)
    for gy in range(0, 9):
        ax.axhline(gy, color="#E2E8F0", lw=0.5, zorder=0)

    # Title & Subtitle pill
    ax.text(7.0, 7.35, "DIAGRAM ALUR IMPLEMENTASI SISTEM CERDAS PALMTAG",
            fontsize=17, fontweight="bold", ha="center", va="center", color="#0F2942")
    pill = patches.FancyBboxPatch((3.05, 6.72), 7.9, 0.36, boxstyle="round,pad=0.04,rounding_size=0.18",
                                  facecolor="#64748B", edgecolor="none")
    ax.add_patch(pill)
    ax.text(7.0, 6.90, "Siklus Komputasi Edge-AI, Fusi Spasial Ganda, dan Orkestrasi Ketertelusuran Biometrik",
            fontsize=10.2, fontweight="bold", ha="center", va="center", color="#FFFFFF")

    def step_card(num: int, x: float, y: float, w: float, h: float, title: str, bullets: list[str], hdr_col="#123456"):
        card = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.14",
                                      facecolor="#FFFFFF", edgecolor="#1E3A5F", lw=1.8, zorder=2)
        ax.add_patch(card)
        hdr = patches.FancyBboxPatch((x + 0.14, y + h - 0.20), w - 0.28, 0.30,
                                     boxstyle="round,pad=0.02,rounding_size=0.12",
                                     facecolor=hdr_col, edgecolor="none", zorder=3)
        ax.add_patch(hdr)
        circ = plt.Circle((x + 0.12, y + h - 0.05), 0.19, facecolor="#1D6FA5", edgecolor="#FFFFFF", lw=1.8, zorder=4)
        ax.add_patch(circ)
        ax.text(x + 0.12, y + h - 0.05, str(num), fontsize=10, fontweight="bold", ha="center", va="center", color="#FFFFFF", zorder=5)
        ax.text(x + 0.36 + (w - 0.50) / 2, y + h - 0.05, title, fontsize=8.3, fontweight="bold",
                ha="center", va="center", color="#FFFFFF", zorder=4)
        ax.text(x + 0.14, y + h - 0.34, "\n".join(bullets), fontsize=7.9, ha="left", va="top",
                color="#1E293B", linespacing=1.32, zorder=3)

    # Row 1: Steps 1 -> 2 -> 3 -> 4 (left to right)
    y1, w1, h1 = 4.55, 3.05, 1.65
    step_card(1, 0.35, y1, w1, h1, "WAHANA & AUTO-MAPPING", [
        "• Input poligon kebun baru (EUDR)",
        "• Rotating Calipers Auto-Orientation",
        "• Rute koridor & Multi-Sortie baterai",
        "• Pod: RPi 4/5 + PiCam V2 + VL53L1X"
    ])
    step_card(2, 3.75, y1, w1, h1, "DATA CAPTURING (SENSING)", [
        "• Video kanopi Full HD (1640×1232)",
        "• Jarak laser ToF VL53L1X (I2C 20Hz)",
        "• Telemetri MAVLink UART (GPS, AGL,",
        "  Heading, Pitch, Roll) real-time"
    ])
    step_card(3, 7.15, y1, w1, h1, "DUAL RANGING & KALMAN (SC 2)", [
        "• Pinhole Visual + Laser ToF Fusion",
        "• Bobot 1/σ² & Outlier Gating (3σ)",
        "• 2-State Kalman Filter [jarak d, v]",
        "• Kunci zona aman HOVER_LOCK (2m)"
    ], hdr_col="#0F5132")
    step_card(4, 10.55, y1, w1, h1, "EDGE-AI BIOMETRIK (SC 1)", [
        "• Deteksi YOLO Nano INT8 (≥10 FPS)",
        "• Klasifikasi matang (bunch_ripe)",
        "• Normalisasi Multi-RoI 10 cm",
        "• Ekstraksi GLCM, CIE-LAB & Kontur"
    ], hdr_col="#7C2D12")

    # Row 2: Step 5 (right) -> Step 6 (middle-left)
    y2, w2, h2 = 2.45, 3.55, 1.60
    step_card(5, 8.55, y2, w2, h2, "SPATIAL & BIO-UID ENGINE (SC2+RD1)", [
        "• 3D View-Ray Canopy -> cartesian_id (NE-Z3.5)",
        "• Proyeksi WGS84 & Tree Re-ID (Akurasi 100%)",
        "• Hash deterministik Virtual RFID (UUIDv5):",
        "  Geohash + cartesian_id + SHA256(Biometrik)"
    ], hdr_col="#1E3A8A")
    step_card(6, 4.35, y2, w2, h2, "OFFLINE-FIRST STORAGE & SYNC", [
        "• Buffer antrean lokal JSONL selama terbang",
        "• Batch Sync HTTP POST saat scan selesai",
        "• Basis data spasial lokal SpatiaLite (.db)",
        "• Ekspor poligon GeoJSON kepatuhan EUDR"
    ], hdr_col="#0F5132")

    # Row 3: Step 7 -> Step 8
    y3, w3, h3 = 0.55, 3.85, 1.50
    step_card(7, 3.35, y3, w3, h3, "INTELLIGENCE PRESENTATION (PWA)", [
        "• Hotspot Wi-Fi mandiri Raspberry Pi (Offline)",
        "• Peta pohon siap panen & status kesehatan",
        "• Verifikasi foto panen mandor di TPH",
        "• Pengelompokan batch pengiriman truk kebun"
    ], hdr_col="#4C1D95")
    step_card(8, 7.85, y3, w3, h3, "VERIFIKASI PKS & MODEL GROWING", [
        "• Rekam putaran sampel tandan (2–3 dtk) di PKS",
        "• Normalisasi CLAHE & Set-to-Set Cosine ≥85%",
        "• Keputusan otomatis: VERIFIED / UNRECOGNIZED",
        "• Akuisisi dataset baru untuk retraining AI"
    ], hdr_col="#831843")

    # Solid flow arrows
    akw = dict(arrowstyle="->,head_width=0.25,head_length=0.25", color="#1E3A5F", lw=2.2)
    ax.annotate("", xy=(3.72, 5.38), xytext=(3.42, 5.38), arrowprops=akw)
    ax.annotate("", xy=(7.12, 5.38), xytext=(6.82, 5.38), arrowprops=akw)
    ax.annotate("", xy=(10.52, 5.38), xytext=(10.22, 5.38), arrowprops=akw)

    # Clean orthogonal connector from right edge of Step 4 (x=13.64) down to right edge of Step 5 (x=12.14)
    ax.plot([13.64, 13.84, 13.84], [5.38, 5.38, 3.25], color="#1E3A5F", lw=2.2)
    ax.annotate("", xy=(12.14, 3.25), xytext=(13.84, 3.25), arrowprops=akw)

    # Step 5 -> Step 6
    ax.annotate("", xy=(7.94, 3.25), xytext=(8.51, 3.25), arrowprops=akw)

    # Step 6 -> Step 7
    ax.plot([4.31, 3.85, 3.85], [3.25, 3.25, 2.25], color="#1E3A5F", lw=2.2)
    ax.annotate("", xy=(3.85, 2.09), xytext=(3.85, 2.30), arrowprops=akw)

    # Step 7 -> Step 8
    ax.annotate("", xy=(7.81, 1.30), xytext=(7.24, 1.30), arrowprops=akw)

    # Dashed purple Feedback Loop from Step 7 back to Step 1
    fb_arc = patches.FancyArrowPatch(
        (3.31, 1.25), (1.35, 4.50),
        connectionstyle="arc3,rad=-0.38",
        arrowstyle="->,head_width=5,head_length=6",
        linestyle="--", lw=2.2, color="#7C3AED", zorder=3
    )
    ax.add_patch(fb_arc)
    ax.text(1.92, 2.85, "Feedback Loop:\nKalibrasi Sensor,\nDataset Baru &\nRetraining Model",
            fontsize=8.8, fontweight="bold", color="#5B21B6", ha="left", va="center")

    # Legend pill bottom
    leg = patches.FancyBboxPatch((2.1, 0.06), 9.8, 0.30, boxstyle="round,pad=0.02,rounding_size=0.12",
                                 facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=1.2)
    ax.add_patch(leg)
    ax.text(7.0, 0.21,
            "● Komputasi Real-Time Udara / Edge (Step 1–5)     ● Penyimpanan & Orkestrasi Luring (Step 6–7)     ● Verifikasi Hilir & Evolusi AI (Step 8)",
            fontsize=8.3, fontweight="bold", ha="center", va="center", color="#1E293B")

    plt.tight_layout()
    plt.savefig(out_png, dpi=260)
    plt.close()


def generate_stock_and_flow(out_png: Path) -> None:
    fig, ax = plt.subplots(figsize=(13.8, 7.4), dpi=260)
    ax.set_xlim(0, 13.8)
    ax.set_ylim(0, 7.4)
    ax.axis("off")
    fig.patch.set_facecolor("#F4F7FA")
    ax.set_facecolor("#F4F7FA")

    for gx in range(0, 15):
        ax.axvline(gx, color="#E2E8F0", lw=0.5, zorder=0)
    for gy in range(0, 8):
        ax.axhline(gy, color="#E2E8F0", lw=0.5, zorder=0)

    ax.text(6.9, 6.95, "REPRESENTASI STOCK & FLOW SISTEM CERDAS PALMTAG",
            fontsize=16.5, fontweight="bold", ha="center", va="center", color="#0F2942")
    pill = patches.FancyBboxPatch((2.65, 6.32), 8.5, 0.35, boxstyle="round,pad=0.04,rounding_size=0.17",
                                  facecolor="#64748B", edgecolor="none")
    ax.add_patch(pill)
    ax.text(6.9, 6.49, "Indeks Kepastian Ketertelusuran & Validitas Biometrik Tandan (Traceability Confidence Score: 0.00 – 1.00)",
            fontsize=9.8, fontweight="bold", ha="center", va="center", color="#FFFFFF")

    # Top feedback loop bar
    ax.text(6.9, 5.90, "Feedback Loop Kepatuhan EUDR & Kalibrasi Lapangan",
            fontsize=10.2, fontweight="bold", ha="center", va="center", color="#0F172A")
    ax.text(6.9, 5.66, "(Hover Lock Stabil + Normalisasi CLAHE -> Menekan Gangguan -> Meningkatkan Kepastian Bio-UID)",
            fontsize=8.6, ha="center", va="center", color="#475569")

    ax.plot([10.35, 10.35, 3.45, 3.45], [4.45, 5.35, 5.35, 4.55], color="#7C3AED", lw=4.0, alpha=0.8)
    ax.annotate("", xy=(3.45, 4.42), xytext=(3.45, 4.70),
                arrowprops=dict(arrowstyle="->,head_width=0.35,head_length=0.30", color="#7C3AED", lw=3.5))

    # Source Cloud (Left)
    src = patches.FancyBboxPatch((0.35, 3.35), 2.0, 1.05, boxstyle="round,pad=0.06,rounding_size=0.35",
                                 facecolor="#E0F2FE", edgecolor="#0284C7", lw=2.0)
    ax.add_patch(src)
    ax.text(1.35, 3.88, "AKUISISI SENSOR\nUDARA & SORTASI\n(Sensing Source)",
            fontsize=8.8, fontweight="bold", ha="center", va="center", color="#075985")

    # Inflow Pipe + Valve
    ax.annotate("", xy=(4.65, 3.88), xytext=(2.40, 3.88),
                arrowprops=dict(arrowstyle="->,head_width=0.42,head_length=0.38", color="#2563EB", lw=5.0))
    v1 = patches.Polygon([[3.25, 4.10], [3.65, 3.66], [3.65, 4.10], [3.25, 3.66]],
                         closed=True, facecolor="#93C5FD", edgecolor="#1E40AF", lw=1.8, zorder=5)
    ax.add_patch(v1)
    ax.text(3.45, 3.22, "INFLOW:\nAkumulasi Bukti\nSpasial & Biometrik",
            fontsize=8.8, fontweight="bold", ha="center", va="top", color="#1E3A8A")

    # Central STOCK Box
    stk_outer = patches.FancyBboxPatch((4.72, 2.95), 4.36, 1.85, boxstyle="round,pad=0.06,rounding_size=0.18",
                                       facecolor="#FEF3C7", edgecolor="#D97706", lw=2.8, zorder=4)
    ax.add_patch(stk_outer)
    ax.text(6.90, 4.42, "STOCK: INDEKS KEPASTIAN\nKETERTELUSURAN (BIO-CONFIDENCE)",
            fontsize=10.8, fontweight="bold", ha="center", va="center", color="#78350F", zorder=5)
    # Gauge bar
    g_bg = patches.FancyBboxPatch((5.35, 3.74), 3.10, 0.22, boxstyle="round,pad=0.01,rounding_size=0.10",
                                  facecolor="#FFFFFF", edgecolor="#B45309", lw=1.4, zorder=5)
    g_fg = patches.FancyBboxPatch((5.35, 3.74), 2.65, 0.22, boxstyle="round,pad=0.01,rounding_size=0.10",
                                  facecolor="#16A34A", edgecolor="none", zorder=6)
    ax.add_patch(g_bg)
    ax.add_patch(g_fg)
    ax.text(5.05, 3.85, "[0.0", fontsize=9.2, fontweight="bold", ha="center", va="center", color="#78350F", zorder=5)
    ax.text(8.75, 3.85, "1.0]", fontsize=9.2, fontweight="bold", ha="center", va="center", color="#78350F", zorder=5)
    ax.text(6.90, 3.32, "Skor Gabungan Validitas Spasial Kanopi-WGS84 &\nKemiripan Fitur Biometrik Multi-RoI 10 cm",
            fontsize=8.3, ha="center", va="center", color="#92400E", zorder=5)

    # Outflow Pipe + Valve
    ax.annotate("", xy=(11.40, 3.88), xytext=(9.15, 3.88),
                arrowprops=dict(arrowstyle="->,head_width=0.42,head_length=0.38", color="#16A34A", lw=5.0))
    v2 = patches.Polygon([[10.15, 4.10], [10.55, 3.66], [10.55, 4.10], [10.15, 3.66]],
                         closed=True, facecolor="#86EFAC", edgecolor="#166534", lw=1.8, zorder=5)
    ax.add_patch(v2)
    ax.text(10.35, 3.22, "OUTFLOW:\nKeputusan Validasi\n& Mitigasi Gangguan",
            fontsize=8.8, fontweight="bold", ha="center", va="top", color="#14532D")

    # Sink Cloud (Right)
    snk = patches.FancyBboxPatch((11.45, 3.35), 2.0, 1.05, boxstyle="round,pad=0.06,rounding_size=0.35",
                                 facecolor="#DCFCE7", edgecolor="#16A34A", lw=2.0)
    ax.add_patch(snk)
    ax.text(12.45, 3.88, "KEPUTUSAN RANTAI\nPASOK EUDR / PKS\n(Verified Sink)",
            fontsize=8.8, fontweight="bold", ha="center", va="center", color="#14532D")

    # Bottom 5 Cards: Inflow Factors | State 0 | State 1 | State 2 | Outflow / Decay Factors
    def bottom_box(x, y, w, h, hdr_txt, body_txt, hdr_bg, box_bg, border_c):
        b = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.12",
                                   facecolor=box_bg, edgecolor=border_c, lw=1.7)
        h_patch = patches.FancyBboxPatch((x, y + h - 0.42), w, 0.42, boxstyle="round,pad=0.03,rounding_size=0.12",
                                         facecolor=hdr_bg, edgecolor=border_c, lw=1.5)
        ax.add_patch(b)
        ax.add_patch(h_patch)
        ax.text(x + w / 2, y + h - 0.21, hdr_txt, fontsize=8.3, fontweight="bold", ha="center", va="center", color="#FFFFFF")
        ax.text(x + 0.12, y + h - 0.54, body_txt, fontsize=7.8, ha="left", va="top", color="#1E293B", linespacing=1.30)

    bottom_box(0.35, 0.58, 2.55, 1.65, "FAKTOR INFLOW (PENAIK)",
               "• Jarak HOVER_LOCK stabil\n  (1.5–2.5 m, σ ≤ 0.15 m)\n• Tree Re-ID cocok (< 4.5 m)\n• Ekstraksi Multi-RoI 10 cm\n  (GLCM, CIE-LAB, Kontur)\n• Cosine Similarity tinggi",
               "#1D4ED8", "#EFF6FF", "#2563EB")

    bottom_box(3.15, 0.58, 2.35, 1.65, "STATE 0: UNRECOGNIZED\n(Score: 0.00 – 0.59)",
               "• Tidak cocok dgn Bio-UID\n  kebun pengirim / di luar\n  poligon legal EUDR.\n• Aksi: Status MERAH,\n  pisahkan ke karantina\n  inspeksi manual PKS.",
               "#DC2626", "#FEF2F2", "#DC2626")

    bottom_box(5.72, 0.58, 2.35, 1.65, "STATE 1: RE-SCAN PROMPT\n(Score: 0.60 – 0.84)",
               "• Jarak belum stabil atau\n  kemiripan fitur parsial.\n• Aksi: Koreksi posisi hover\n  drone (correction_m) /\n  prompt putar ulang buah\n  2–3 dtk di kamera PWA.",
               "#D97706", "#FFFBEB", "#D97706")

    bottom_box(8.30, 0.58, 2.35, 1.65, "STATE 2: VERIFIED SAH\n(Score: 0.85 – 1.00)",
               "• Jarak & kanopi terkunci,\n  Cosine Similarity ≥ 85%.\n• Aksi: Terbit Bio-UID\n  (UUIDv5) / Status HIJAU\n  100% Legal EUDR CPO.",
               "#16A34A", "#F0FDF4", "#16A34A")

    bottom_box(10.90, 0.58, 2.55, 1.65, "GANGGUAN & MITIGASI",
               "• Silau ToF matahari ->\n  Kalman fallback Pinhole\n• Beda lampu kebun/pabrik\n  -> Normalisasi CLAHE\n• Error GPS 1.5–3 m ->\n  3D View-Ray cartesian_id",
               "#0F766E", "#F0FDFA", "#0D9488")

    # Connectors from Stock to States
    ax.annotate("", xy=(4.32, 2.26), xytext=(5.80, 2.92),
                arrowprops=dict(arrowstyle="->,head_width=0.2,head_length=0.2", color="#DC2626", lw=1.8))
    ax.annotate("", xy=(6.90, 2.26), xytext=(6.90, 2.92),
                arrowprops=dict(arrowstyle="->,head_width=0.2,head_length=0.2", color="#D97706", lw=1.8))
    ax.annotate("", xy=(9.48, 2.26), xytext=(8.00, 2.92),
                arrowprops=dict(arrowstyle="->,head_width=0.2,head_length=0.2", color="#16A34A", lw=1.8))

    # Bottom footer pill
    foot = patches.FancyBboxPatch((3.2, 0.08), 7.4, 0.30, boxstyle="round,pad=0.02,rounding_size=0.12",
                                  facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=1.2)
    ax.add_patch(foot)
    ax.text(6.9, 0.23,
            "● Skala Kepastian: 0.00 (Tidak Terverifikasi) s.d. 1.00 (Identitas Biometrik-Spasial Mutlak)   ● Ambang Validasi ≥ 0.85",
            fontsize=8.3, fontweight="bold", ha="center", va="center", color="#1E293B")

    plt.tight_layout()
    plt.savefig(out_png, dpi=260)
    plt.close()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = OUT_DIR / "07_diagram_implementasi_palmtag.png"
    p2 = OUT_DIR / "08_stock_and_flow_palmtag.png"
    generate_implementation_flow(p1)
    print(f"[OK] {p1}")
    generate_stock_and_flow(p2)
    print(f"[OK] {p2}")


if __name__ == "__main__":
    main()
