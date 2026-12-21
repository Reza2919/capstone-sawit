"""
Membangun paket lengkap aset gambar resolusi tinggi (250-300 DPI) untuk PPT Progres SC 2
dan mengumpulkannya dalam satu folder rapi: ppt_assets_sc2/
"""
from __future__ import annotations

import math
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RES_DIR = ROOT / "software" / "sc2_ranging" / "experiments" / "results"
OUT_DIR = ROOT / "ppt_assets_sc2"


def _point_in_poly(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def _min_edge_dist(x: float, y: float, poly: list[tuple[float, float]]) -> float:
    best = 1e9
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy + 1e-12)))
        best = min(best, math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)))
    return best


def _plan_poly_subplot(ax, poly, home, angle_deg, title_str):
    ang = math.radians(angle_deg)
    ux, uy = math.cos(ang), math.sin(ang)
    vx, vy = -uy, ux

    us = [p[0] * ux + p[1] * uy for p in poly]
    vs = [p[0] * vx + p[1] * vy for p in poly]
    min_u, max_u = min(us), max(us)
    min_v, max_v = min(vs), max(vs)

    spacing = 12.0
    row_gap = spacing * math.sin(math.pi / 3)
    trees = []
    rows = []
    r = 0
    v = min_v + 4.5
    while v <= max_v - 4.5:
        off = 0.5 * spacing if r % 2 == 1 else 0.0
        u = min_u + 4.5 + off
        row_pts = []
        while u <= max_u - 4.5:
            x = u * ux + v * vx
            y = u * uy + v * vy
            if _point_in_poly(x, y, poly) and _min_edge_dist(x, y, poly) >= 3.0:
                trees.append((x, y))
                row_pts.append((u, x, y))
            u += spacing
        if row_pts:
            row_pts.sort(key=lambda item: item[0], reverse=(len(rows) % 2 == 1))
            rows.append(row_pts)
            r += 1
        v += row_gap

    # Waypoints (standoff 2.1m)
    wps = []
    for row_pts in rows:
        for _, tx, ty in row_pts:
            wx, wy = tx - vx * 2.1, ty - vy * 2.1
            if not _point_in_poly(wx, wy, poly):
                wx, wy = tx + vx * 2.1, ty + vy * 2.1
            wps.append((wx, wy, tx, ty))

    # Split into 2 sorties for visual clarity
    mid = max(1, len(wps) // 2)
    s1 = [(home[0], home[1])] + [(w[0], w[1]) for w in wps[:mid]] + [(home[0], home[1])]
    s2 = [(home[0], home[1])] + [(w[0], w[1]) for w in wps[mid:]] + [(home[0], home[1])]

    ax.set_facecolor("#0B1220")
    # Polygon
    poly_closed = np.array(poly + [poly[0]])
    ax.fill(poly_closed[:, 0], poly_closed[:, 1], color="#22C55E", alpha=0.12)
    ax.plot(poly_closed[:, 0], poly_closed[:, 1], color="#22C55E", lw=2.2, label="Batas Poligon Kebun (EUDR)")

    # Sortie paths
    s1_arr = np.array(s1)
    s2_arr = np.array(s2)
    ax.plot(s1_arr[:, 0], s1_arr[:, 1], "--", color="#38BDF8", lw=1.8, alpha=0.9, label="Alur Drone Sortie 1 (Baterai 1)")
    ax.plot(s2_arr[:, 0], s2_arr[:, 1], "--", color="#C084FC", lw=1.6, alpha=0.75, label="Alur Drone Sortie 2 (Baterai 2)")

    # Trees (first half scanned green, active yellow, second half gray)
    active_idx = min(len(wps) - 1, max(2, mid - 3))
    for idx, (_, _, tx, ty) in enumerate(wps):
        if idx < active_idx:
            c_fill, c_edge = "#22C55E", "#4ADE80"
        elif idx == active_idx:
            c_fill, c_edge = "#F59E0B", "#FDE047"
        else:
            c_fill, c_edge = "#64748B", "#94A3B8"
        circ = plt.Circle((tx, ty), 2.3, facecolor=c_fill, edgecolor=c_edge, alpha=0.32, lw=1.3)
        ax.add_patch(circ)
        ax.scatter([tx], [ty], color=c_fill, s=26, zorder=4)

    # Active drone + FoV cone + ToF laser
    if wps:
        dx, dy, atx, aty = wps[active_idx]
        yaw = math.atan2(aty - dy, atx - dx)
        fov_r = 7.5
        wedge = patches.Wedge((dx, dy), fov_r, math.degrees(yaw) - 31, math.degrees(yaw) + 31,
                              facecolor="#22C55E", alpha=0.30, edgecolor="none", zorder=5)
        ax.add_patch(wedge)
        ax.plot([dx, atx], [dy, aty], color="#EF4444", lw=2.2, zorder=6, label="Laser ToF (HOVER_LOCK 2.0m)")
        ax.scatter([dx], [dy], color="#38BDF8", edgecolor="#FFFFFF", s=95, marker="D", zorder=7, label="Posisi Drone Aktif")

    # Home
    ax.scatter([home[0]], [home[1]], color="#D97706", edgecolor="#FFFFFF", s=150, zorder=8)
    ax.text(home[0], home[1], "H", color="#FFFFFF", fontsize=9, fontweight="bold", ha="center", va="center", zorder=9)

    ax.set_title(title_str, fontsize=10.5, fontweight="bold", color="#0F172A", pad=8)
    ax.set_xlabel("Timur / East (meter)", fontsize=9.5)
    ax.set_ylabel("Utara / North (meter)", fontsize=9.5)
    ax.grid(True, color="#334155", linestyle=":", alpha=0.45)
    ax.set_aspect("equal", adjustable="box")


def generate_fig_sim2d_auto_mapping(out_png: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.8), dpi=260)

    poly1 = [(0, 0), (92, 5), (98, 95), (4, 90)]
    _plan_poly_subplot(ax1, poly1, (-10, -8), 3.1,
                       "A. Kebun Standar (Kampar, Riau) — Auto-Orientation 86.9°")

    poly2 = [(8, 6), (88, 60), (54, 110), (-4, 64)]
    _plan_poly_subplot(ax2, poly2, (-12, 10), 34.0,
                       "B. Pindah Kebun Baru (Trapesium Miring) — Auto-Orientation 56.0°")

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, fontsize=9, frameon=True,
               facecolor="#F8FAFC", edgecolor="#CBD5E1", bbox_to_anchor=(0.5, 0.01))
    plt.tight_layout(rect=[0, 0.07, 1, 1])
    plt.savefig(out_png, dpi=260)
    plt.close()


def generate_fig_batch_sync_rafael(out_png: Path) -> None:
    fig, ax = plt.subplots(figsize=(12.2, 4.6), dpi=260)
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    def box(x, y, w, h, title, lines, bg, border, tcol):
        r = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.14",
                                   facecolor=bg, edgecolor=border, lw=2.2)
        ax.add_patch(r)
        ax.text(x + w / 2, y + h - 0.25, title, fontsize=10.2, fontweight="bold", ha="center", va="center", color=tcol)
        ax.plot([x + 0.14, x + w - 0.14], [y + h - 0.44, y + h - 0.44], color=border, lw=1.0, alpha=0.6)
        ax.text(x + 0.16, y + h - 0.56, "\n".join(lines), fontsize=8.6, ha="left", va="top",
                color="#1E293B", linespacing=1.35, family="monospace" if "{" in "".join(lines) else "sans-serif")

    ax.text(6.1, 4.35, "ALUR PENGUMPULAN & PENGIRIMAN DATA BATCH JSON SC 2 (YUSTIANAS) -> RD 1 (RAFAEL)",
            fontsize=11.5, fontweight="bold", ha="center", va="center", color="#0F172A")

    box(0.2, 0.45, 2.75, 3.55, "1. Pemindaian Kebun (SC 2)",
        ["• Drone terbang pohon-ke-pohon",
         "  mengikuti alur koridor aman.",
         "• Tiap pohon mencapai status",
         "  HOVER_LOCK (1.5 - 2.5 m):",
         "  - Hitung jarak Kalman Filter",
         "  - Petakan tree_id & GPS",
         "  - Hitung cartesian_id (NE-Z3.5)",
         "• Data DISIMPAN ke buffer lokal",
         "  (Offline-First Queue) hingga",
         "  seluruh kebun selesai di-scan."],
        "#F0FDF4", "#16A34A", "#166534")

    box(3.35, 0.45, 2.95, 3.55, "2. Paket JSON SC2Output",
        ["{",
         '  "hover_state": "HOVER_LOCK",',
         '  "tree_id": "KMP-TPG-001-R02-P01",',
         '  "cartesian_id": "NE-Z3.5",',
         '  "latitude": 0.6010557,',
         '  "longitude": 101.0745711,',
         '  "ranging": {',
         '    "distance_m": 2.04,',
         '    "source": "FUSED"',
         "  },",
         '  "spatial": { "sector": "NE" }',
         "}"],
        "#F0F9FF", "#0284C7", "#075985")

    box(6.70, 0.45, 2.45, 3.55, "3. Batch Sync WiFi Lokal",
        ["• Pemicu: Seluruh Sortie",
         "  mencapai status SELESAI",
         "  (Drone kembali ke Home).",
         "",
         "• Protokol Pengiriman:",
         "  HTTP POST JSON via WiFi",
         "  Hotspot / LAN Lokal:",
         "  http://172.20.10.4:8000/",
         "",
         "• Backup anti-hilang:",
         "  sim2d_sent_log.jsonl"],
        "#FFF7ED", "#EA580C", "#9A3412")

    box(9.55, 0.45, 2.45, 3.55, "4. Server RD 1 (Rafael)",
        ["• Menerima batch pohon &",
         "  menyimpan ke SQLite/",
         "  SpatiaLite:",
         "  sawit_traceability.db",
         "",
         "• Membangkitkan KTP Sawit:",
         "  Bio-UID (UUIDv5)",
         "",
         "• Balasan Verifikasi HTTP 200:",
         "  status: OK",
         "  telemetry_id: #1..#N",
         "• Ekspor GeoJSON EUDR"],
        "#FCE7F3", "#DB2777", "#9D174D")

    akw = dict(arrowstyle="->,head_width=0.24,head_length=0.24", color="#334155", lw=2.2)
    ax.annotate("", xy=(3.32, 2.22), xytext=(2.98, 2.22), arrowprops=akw)
    ax.annotate("", xy=(6.67, 2.22), xytext=(6.33, 2.22), arrowprops=akw)
    ax.annotate("", xy=(9.52, 2.22), xytext=(9.18, 2.22), arrowprops=akw)

    plt.tight_layout()
    plt.savefig(out_png, dpi=260)
    plt.close()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Copy 4 existing core charts with clean numbered names
    mapping = [
        (RES_DIR / "fig0_sc2_architecture.png", OUT_DIR / "01_arsitektur_modul_sc2.png"),
        (RES_DIR / "fig3_canopy_and_plantation_map.png", OUT_DIR / "02_peta_kebun_dan_kanopi_360.png"),
        (RES_DIR / "fig2_kalman_tracking_profile.png", OUT_DIR / "04_tracking_jarak_kalman_hover_lock.png"),
        (RES_DIR / "fig1_ranging_error_comparison.png", OUT_DIR / "05_perbandingan_akurasi_mae_rmse.png"),
    ]
    for src, dst in mapping:
        if src.exists():
            shutil.copy2(src, dst)
            print(f"[COPY] {dst.name}")

    # Generate 2 new figures for 2D Auto-Mapping & Batch Sync to Rafael
    fig3 = OUT_DIR / "03_simulasi_2d_auto_mapping_alur_drone.png"
    generate_fig_sim2d_auto_mapping(fig3)
    print(f"[NEW]  {fig3.name}")

    fig6 = OUT_DIR / "06_integrasi_batch_json_ke_rafael.png"
    generate_fig_batch_sync_rafael(fig6)
    print(f"[NEW]  {fig6.name}")


if __name__ == "__main__":
    main()
