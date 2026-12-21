"""
Menghasilkan grafik visualisasi ilmiah untuk Laporan Capstone Design SC 2 (Yustianas).

Grafik yang dihasilkan (disimpan di experiments/results/):
1. fig1_ranging_error_comparison.png : Perbandingan MAE/RMSE (Fused vs Visual vs ToF) pada 3 kondisi cahaya.
2. fig2_kalman_tracking_profile.png  : Time-series tracking pendekatan drone menuju hover lock (True vs Kalman vs Raw).
3. fig3_canopy_and_plantation_map.png: Peta kebun sawit Kampar, Riau (WGS84) + distribusi polar azimuth kanopi 360 deg.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Headless rendering
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RES_DIR = ROOT / "experiments" / "results"


def plot_ranging_comparison():
    summary_file = RES_DIR / "benchmark_summary.json"
    if not summary_file.exists():
        print(f"[SKIP] {summary_file} belum ada. Jalankan run_benchmarks.py terlebih dahulu.")
        return

    data = json.loads(summary_file.read_text(encoding="utf-8"))
    envs = ["indoor", "shade", "sun"]
    env_labels = ["Indoor / Lab", "Kanopi Teduh (Shade)", "Terik Matahari (Sun)"]

    fused_mae = [data[e]["fused_mae"] * 100 for e in envs]
    visual_mae = [data[e]["visual_mae"] * 100 for e in envs]
    tof_mae = [data[e]["tof_mae"] * 100 for e in envs]

    fused_rmse = [data[e]["fused_rmse"] * 100 for e in envs]
    visual_rmse = [data[e]["visual_rmse"] * 100 for e in envs]
    tof_rmse = [data[e]["tof_rmse"] * 100 for e in envs]

    x = np.arange(len(envs))
    width = 0.25

    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), dpi=200)

    # MAE Subplot
    ax1.bar(x - width, visual_mae, width, label="Visual Pinhole Saja", color="#e67e22", alpha=0.9)
    ax1.bar(x, tof_mae, width, label="ToF VL53L1X Saja", color="#3498db", alpha=0.9)
    ax1.bar(x + width, fused_mae, width, label="SC 2 Dual Fusion (Kalman)", color="#2ecc71", alpha=0.9)
    ax1.set_title("Mean Absolute Error (MAE) Estimasi Jarak", fontsize=12, fontweight="bold")
    ax1.set_ylabel("Error (cm)", fontsize=11)
    ax1.set_xticks(x)
    ax1.set_xticklabels(env_labels, fontsize=10)
    ax1.legend(loc="upper left")
    ax1.set_ylim(0, max(visual_mae) * 1.3)
    for p in ax1.patches:
        h = p.get_height()
        if h > 0 and not np.isnan(h):
            ax1.annotate(f"{h:.1f}", (p.get_x() + p.get_width() / 2., h),
                         ha='center', va='bottom', fontsize=9, xytext=(0, 2), textcoords='offset points')

    # RMSE Subplot
    ax2.bar(x - width, visual_rmse, width, label="Visual Pinhole Saja", color="#e67e22", alpha=0.9)
    ax2.bar(x, tof_rmse, width, label="ToF VL53L1X Saja", color="#3498db", alpha=0.9)
    ax2.bar(x + width, fused_rmse, width, label="SC 2 Dual Fusion (Kalman)", color="#2ecc71", alpha=0.9)
    ax2.set_title("Root Mean Square Error (RMSE) Estimasi Jarak", fontsize=12, fontweight="bold")
    ax2.set_ylabel("Error (cm)", fontsize=11)
    ax2.set_xticks(x)
    ax2.set_xticklabels(env_labels, fontsize=10)
    ax2.legend(loc="upper left")
    ax2.set_ylim(0, max(visual_rmse) * 1.3)
    for p in ax2.patches:
        h = p.get_height()
        if h > 0 and not np.isnan(h):
            ax2.annotate(f"{h:.1f}", (p.get_x() + p.get_width() / 2., h),
                         ha='center', va='bottom', fontsize=9, xytext=(0, 2), textcoords='offset points')

    plt.tight_layout()
    out_path = RES_DIR / "fig1_ranging_error_comparison.png"
    plt.savefig(out_path)
    plt.close()
    print(f"[OK] Disimpan: {out_path}")


def plot_kalman_timeseries():
    csv_file = RES_DIR / "sim_shade_frames.csv"
    if not csv_file.exists():
        print(f"[SKIP] {csv_file} belum ada.")
        return

    with open(csv_file, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    # Ambil 1 sesi pendekatan tandan pertama (sekitar 50 frame pertama)
    first_tree = rows[0]["tree_id"]
    sub = [r for r in rows if r["tree_id"] == first_tree][:60]
    if not sub:
        return

    t = [float(r["t"]) - float(sub[0]["t"]) for r in sub]
    true_d = [float(r["true_depth_m"]) for r in sub]
    est_d = [float(r["est_m"]) for r in sub]
    raw_d = [float(r["raw_fused_m"]) for r in sub]
    vis_d = [np.nan if r["visual_m"] == "" else float(r["visual_m"]) for r in sub]
    tof_d = [np.nan if r["tof_m"] == "" else float(r["tof_m"]) for r in sub]

    plt.figure(figsize=(10, 5), dpi=200)
    plt.plot(t, true_d, "k--", label="Ground Truth Jarak (m)", linewidth=2.0)
    plt.scatter(t, vis_d, color="#e67e22", s=25, alpha=0.6, label="Visual Pinhole (Raw BBox)")
    plt.scatter(t, tof_d, color="#3498db", s=25, alpha=0.8, marker="^", label="ToF VL53L1X Reading")
    plt.plot(t, est_d, color="#2ecc71", linewidth=2.5, label="SC 2 Kalman Fused Estimate")

    # Garis batas zona aman hover (1.5 m - 2.5 m)
    plt.axhspan(1.5, 2.5, color="#27ae60", alpha=0.12, label="Zona Aman Hover (1.5 - 2.5 m)")
    plt.axhline(1.5, color="red", linestyle=":", alpha=0.5)
    plt.axhline(2.5, color="red", linestyle=":", alpha=0.5)

    plt.title("Profil Tracking Jarak Pendekatan Drone Menuju Tandan (Mode Shade)", fontsize=12, fontweight="bold")
    plt.xlabel("Waktu Relatif (detik)", fontsize=11)
    plt.ylabel("Jarak ke Tandan (meter)", fontsize=11)
    plt.legend(loc="upper right")
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()

    out_path = RES_DIR / "fig2_kalman_tracking_profile.png"
    plt.savefig(out_path)
    plt.close()
    print(f"[OK] Disimpan: {out_path}")


def plot_canopy_and_plantation_map():
    locks_file = RES_DIR / "sim_shade_locks.csv"
    plantation_file = ROOT / "data" / "sample_plantation.geojson"
    if not locks_file.exists() or not plantation_file.exists():
        print("[SKIP] File data kebun / locks belum lengkap.")
        return

    with open(locks_file, "r", encoding="utf-8") as f:
        locks = list(csv.DictReader(f))

    gj = json.loads(plantation_file.read_text(encoding="utf-8"))
    poly = next(f for f in gj["features"] if f["geometry"]["type"] == "Polygon")
    poly_coords = np.array(poly["geometry"]["coordinates"][0])

    tree_points = [f["geometry"]["coordinates"] for f in gj["features"] if f["geometry"]["type"] == "Point"]
    tree_coords = np.array(tree_points)

    fig = plt.figure(figsize=(14, 6), dpi=200)

    # Subplot 1: Peta Kebun WGS84 di Tapung, Kampar, Riau
    ax1 = fig.add_subplot(1, 2, 1)
    ax1.plot(poly_coords[:, 0], poly_coords[:, 1], "r-", linewidth=2, label="Batas Poligon Kebun EUDR")
    ax1.scatter(tree_coords[:, 0], tree_coords[:, 1], s=12, color="#27ae60", alpha=0.7, label="Inventaris 259 Pohon (Pola 9m)")
    ax1.set_title("Peta Geospasial Kebun Sawit Swadaya (Tapung, Kampar, Riau)", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Longitude (WGS84 EPSG:4326)", fontsize=10)
    ax1.set_ylabel("Latitude (WGS84 EPSG:4326)", fontsize=10)
    ax1.ticklabel_format(useOffset=False, style='plain')
    ax1.legend(loc="lower left", fontsize=9)
    ax1.grid(True, linestyle="--", alpha=0.4)

    # Subplot 2: Diagram Polar Sektor Kanopi 360 Derajat
    ax2 = fig.add_subplot(1, 2, 2, projection="polar")
    theta_true = [math.radians(float(l["theta_true"])) for l in locks if l["theta_true"] != ""]
    theta_est = [math.radians(float(l["theta_est"])) for l in locks if l["theta_est"] != ""]
    radius = [0.8 for _ in theta_true]

    ax2.set_theta_zero_location("N")
    ax2.set_theta_direction(-1)  # Searah jarum jam (0 = N, pi/2 = E)
    ax2.scatter(theta_true, radius, color="#3498db", s=50, alpha=0.8, label="Posisi Asli Tandan (Ground Truth)")
    ax2.scatter(theta_est, [0.85] * len(theta_est), color="#e74c3c", marker="x", s=50, label="Estimasi SC 2 (Arah Pandang)")

    ax2.set_title("Distribusi Orientasi Tandan pada Kanopi Pohon 360°", fontsize=11, fontweight="bold", va="bottom")
    ax2.set_ylim(0, 1.2)
    ax2.set_yticklabels([])
    ax2.legend(loc="lower right", bbox_to_anchor=(1.25, -0.1), fontsize=9)

    plt.tight_layout()
    out_path = RES_DIR / "fig3_canopy_and_plantation_map.png"
    plt.savefig(out_path)
    plt.close()
    print(f"[OK] Disimpan: {out_path}")


def main():
    RES_DIR.mkdir(parents=True, exist_ok=True)
    plot_ranging_comparison()
    plot_kalman_timeseries()
    plot_canopy_and_plantation_map()


if __name__ == "__main__":
    main()
