"""
Program Utama Modul SC 2 — PalmTag Dual Ranging & Spatial Positioning.

Penggunaan:
  1. Mode Simulasi (Default, di laptop tanpa hardware):
     python main.py --mode sim --ambient shade --duration 20

  2. Mode Kamera / Video (uji coba visual dengan webcam laptop atau video rekaman):
     python main.py --mode camera --source 0
     python main.py --mode camera --source path/to/video.mp4

  3. Mode Hardware (di Raspberry Pi 5 terpasang di drone):
     python main.py --mode hardware --config config/default.yaml
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from palmtag_ranging.camera import CameraModel
from palmtag_ranging.config import load_config, resolve_path
from palmtag_ranging.detector.detector import MockDetector
from palmtag_ranging.interfaces import BBox, HoverState, SC2Output, TelemetryFrame, ToFReading
from palmtag_ranging.pipeline import SC2Pipeline
from palmtag_ranging.sensors.telemetry import SimulatedTelemetry
from palmtag_ranging.sensors.tof import SimulatedToF
from palmtag_ranging.spatial.plantation import TreeInventory


def _post_to_rafael(url: str, payload: dict) -> tuple[bool, str]:
    rec = json.loads(json.dumps(payload))
    sp = rec.get("spatial") or {}
    lat = sp.get("tree_lat") or sp.get("bunch_lat")
    lon = sp.get("tree_lon") or sp.get("bunch_lon")
    if lat is not None and lon is not None:
        sp.setdefault("latitude", lat)
        sp.setdefault("longitude", lon)
        rec.setdefault("latitude", lat)
        rec.setdefault("longitude", lon)
        rec.setdefault("tree_id", sp.get("tree_id"))
        rec.setdefault("cartesian_id", sp.get("cartesian_id"))
    req = urllib.request.Request(
        url,
        data=json.dumps(rec).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=3.0) as resp:
            return True, resp.read().decode("utf-8", errors="replace").strip()
    except Exception as e:
        return False, str(e)


def run_simulation(cfg: dict, duration_s: float = 15.0, out_json: str | None = None,
                   rafael_url: str | None = None) -> None:
    """Menjalankan simulasi drone mendekati pohon sawit virtual di kebun Kampar, Riau."""
    print("=" * 70)
    print("[PalmTag SC 2] Mode Simulasi (Laptop / Edge-AI Simulation)")
    if rafael_url:
        print(f"[LIVE SYNC]    Auto-kirim HOVER_LOCK -> {rafael_url}")
    print("=" * 70)

    cam = CameraModel.from_config(cfg)
    inv = TreeInventory.from_geojson(resolve_path(cfg["plantation"]["geojson"]))
    pipeline = SC2Pipeline(cfg, cam, inv)

    target_tree = inv.trees[0]
    print(f"Pohon target : {target_tree.tree_id} (Baris {target_tree.row}, Kolom {target_tree.col})")
    print(f"Koordinat GPS: {target_tree.lat:.7f} N, {target_tree.lon:.7f} E (Tapung, Kampar, Riau)")
    print(f"Status kanopi: Tandan berada di sektor NE (sudut 45 deg), tinggi Z = 3.5 m")
    print("-" * 70)

    # Lintasan drone: mendekat dari jarak 3.8 m ke 2.0 m dengan kecepatan 0.35 m/s
    t0 = time.time()
    fps = cfg["sim"]["fps"]
    dt = 1.0 / fps
    total_steps = int(duration_s * fps)

    # Buat callback simulator
    def get_pose(t: float):
        progress = min(1.0, (t - t0) / 6.0)
        dist = 3.8 - progress * 1.8 + 0.03 * math.sin(2.0 * (t - t0))
        heading = 45.0 + 180.0 + 0.5 * math.sin(t - t0)  # Menghadap tandan di sisi NE
        alt_agl = 3.5 + 0.05 * math.sin(1.5 * (t - t0))
        return target_tree.lat, target_tree.lon, alt_agl, heading, 0.0, 0.0

    def get_tof(t: float):
        progress = min(1.0, (t - t0) / 6.0)
        return 3.8 - progress * 1.8 + 0.03 * math.sin(2.0 * (t - t0))

    def get_detections(t: float):
        progress = min(1.0, (t - t0) / 6.0)
        d = 3.8 - progress * 1.8 + 0.03 * math.sin(2.0 * (t - t0))
        return [{"p_cam": [0.0, 0.0, d], "width_m": 0.40, "height_m": 0.50,
                 "class_name": "bunch_ripe", "track_id": 1}]

    tof_sensor = SimulatedToF(cfg, get_tof)
    tel_sensor = SimulatedTelemetry(cfg, get_pose)
    detector = MockDetector(cfg, cam, get_detections)

    records = []
    print(f"{'Time':<6} | {'True (m)':<8} | {'Fused (m)':<9} | {'ToF (m)':<7} | {'Visual':<7} | {'Hover State':<12} | {'Cartesian ID'}")
    print("-" * 70)

    sent_keys: set[str] = set()
    pending_to_rafael: list[tuple[str, dict]] = []
    sim_time = 0.0
    for _ in range(total_steps):
        t_curr = t0 + sim_time
        true_d = get_tof(t_curr)

        bboxes = detector.detect(None, t_curr)
        tof_read = tof_sensor.read(t_curr)
        tel_read = tel_sensor.read(t_curr)

        state, outputs = pipeline.process(sim_time, bboxes, tof_read, tel_read)

        if outputs:
            out = outputs[0]
            r = out.ranging
            s = out.spatial
            cid = s.cartesian_id if s else "-"
            tof_str = f"{r.tof_m:.2f}" if r.tof_m else "FAIL"
            vis_str = f"{r.visual_m:.2f}" if r.visual_m else "-"

            print(f"{sim_time:5.1f}s | {true_d:7.2f}m | {r.distance_m:7.2f}m  | {tof_str:<7} | {vis_str:<7} | {state.value:<12} | {cid}")

            d_out = out.to_dict()
            records.append(d_out)

            # Simpan dulu 1x per (tree_id, cartesian_id) saat HOVER_LOCK — dikirim di akhir scan
            if rafael_url and state == HoverState.HOVER_LOCK and s is not None:
                key = f"{s.tree_id}:{s.cartesian_id}"
                if key not in sent_keys:
                    sent_keys.add(key)
                    pending_to_rafael.append((key, d_out))

        sim_time += dt

    print("-" * 70)
    print(f"[SELESAI] Total {len(records)} frame diproses.")

    if rafael_url and pending_to_rafael:
        print(f"\n[BATCH SYNC] Mengirim {len(pending_to_rafael)} pohon hasil scan ke {rafael_url}...")
        for key, payload in pending_to_rafael:
            ok, msg = _post_to_rafael(rafael_url, payload)
            tag = "TERKIRIM" if ok else "GAGAL"
            print(f"  -> [{tag}] {key} | {msg}")

    if out_json:
        out_p = Path(out_json)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(records, indent=2), encoding="utf-8")
        print(f"[EXPORT] Log disimpan ke: {out_p}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["sim", "camera", "hardware"], default="sim")
    ap.add_argument("--config", default=None, help="Path ke custom config YAML")
    ap.add_argument("--ambient", choices=["indoor", "shade", "sun"], default="shade")
    ap.add_argument("--duration", type=float, default=10.0, help="Durasi simulasi (detik)")
    ap.add_argument("--out-json", default="experiments/results/last_run_output.json")
    ap.add_argument("--rafael-url", default=None,
                    help="URL server Rafael untuk auto-kirim saat HOVER_LOCK (misal: http://172.20.10.4:8000/)")
    args = ap.parse_args()

    cfg = load_config(args.config, overrides={"sim": {"ambient": args.ambient}})

    if args.mode == "sim":
        run_simulation(cfg, duration_s=args.duration, out_json=args.out_json, rafael_url=args.rafael_url)
    elif args.mode == "hardware":
        print("Mode hardware: Menghubungkan ke I2C VL53L1X dan MAVLink serial...")
        try:
            from palmtag_ranging.sensors.tof import VL53L1XSensor
            from palmtag_ranging.sensors.telemetry import MavlinkTelemetry
            tof = VL53L1XSensor(cfg)
            tel = MavlinkTelemetry(cfg)
            print("Hardware sensors initialized successfully!")
        except Exception as e:
            print(f"[ERROR Hardware]: {e}")
            print("Pastikan script ini dijalankan di Raspberry Pi dengan sensor I2C dan UART terpasang.")
    else:
        print(f"Mode {args.mode} siap. Hubungkan camera stream OpenCV.")


if __name__ == "__main__":
    main()
