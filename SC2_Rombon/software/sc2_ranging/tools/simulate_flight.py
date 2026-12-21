"""
Simulasi penerbangan end-to-end dengan GROUND TRUTH.

Skenario per tandan:
  Drone muncul 4 m di depan tandan (di sisi pohon tempat tandan berada), menghadap tandan,
  maju 0.4 m/s sampai jarak 2.0 m, lalu hover 3 detik (dengan goyangan kecil).
  Semua sensor (ToF, GPS/MAVLink, detektor) disimulasikan dengan noise realistis.

Output:
  * Ringkasan metrik di terminal (MAE/RMSE jarak, akurasi pencocokan pohon, error theta & Z)
  * experiments/results/<nama>_frames.csv  -> data per frame (untuk grafik laporan)
  * experiments/results/<nama>_locks.csv   -> hasil spasial saat HOVER_LOCK

Contoh:
  python tools/simulate_flight.py --ambient shade --trees 20
  python tools/simulate_flight.py --ambient sun --trees 20 --name sun_test
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from palmtag_ranging.camera import CameraModel, enu_offset_to_camera_point  # noqa: E402
from palmtag_ranging.config import load_config, resolve_path  # noqa: E402
from palmtag_ranging.detector.detector import MockDetector  # noqa: E402
from palmtag_ranging.interfaces import HoverState  # noqa: E402
from palmtag_ranging.pipeline import SC2Pipeline  # noqa: E402
from palmtag_ranging.sensors.telemetry import SimulatedTelemetry  # noqa: E402
from palmtag_ranging.sensors.tof import SimulatedToF  # noqa: E402
from palmtag_ranging.spatial.canopy import sector_of  # noqa: E402
from palmtag_ranging.spatial.geo import latlon_to_offset, offset_to_latlon  # noqa: E402
from palmtag_ranging.spatial.plantation import TreeInventory  # noqa: E402


@dataclass
class Bunch:
    tree_id: str
    tree_lat: float
    tree_lon: float
    theta_deg: float
    radius_m: float
    height_m: float
    width_m: float
    length_m: float

    def enu_from_tree(self) -> np.ndarray:
        th = math.radians(self.theta_deg)
        return np.array([self.radius_m * math.sin(th), self.radius_m * math.cos(th), self.height_m])


class World:
    """Menyimpan pose asli drone pada waktu t untuk skenario tandan aktif."""

    def __init__(self, cam: CameraModel, rng: np.random.Generator):
        self.cam, self.rng = cam, rng
        self.bunch: Bunch | None = None
        self.t0 = 0.0
        self.start_dist, self.stop_dist, self.speed = 4.0, 2.0, 0.4
        self.dz = 0.0
        self.yaw_err = 0.0

    def start(self, bunch: Bunch, t0: float) -> None:
        self.bunch, self.t0 = bunch, t0
        self.dz = self.rng.uniform(-0.3, 0.3)          # kamera sedikit di atas/bawah tandan
        self.yaw_err = self.rng.normal(0, 4.0)          # drone tidak tepat menghadap tandan
        self.stop_dist = self.rng.uniform(1.8, 2.2)

    # Pose asli (frame ENU relatif terhadap pohon)
    def horizontal_dist(self, t: float) -> float:
        d = self.start_dist - self.speed * (t - self.t0)
        d = max(d, self.stop_dist)
        return d + 0.04 * math.sin(2.1 * (t - self.t0))  # goyangan hover

    def drone_enu(self, t: float) -> np.ndarray:
        b = self.bunch
        th = math.radians(b.theta_deg)
        d = self.horizontal_dist(t)
        return b.enu_from_tree() + np.array([d * math.sin(th), d * math.cos(th), self.dz])

    def heading(self, t: float) -> float:
        return (self.bunch.theta_deg + 180.0 + self.yaw_err + 1.5 * math.sin(0.7 * (t - self.t0))) % 360

    def attitude(self, t: float) -> tuple[float, float]:
        return 1.5 * math.sin(1.3 * (t - self.t0)), 1.0 * math.sin(1.7 * (t - self.t0))

    def pose(self, t: float) -> tuple:
        e, n, u = self.drone_enu(t)
        lat, lon = offset_to_latlon(self.bunch.tree_lat, self.bunch.tree_lon, e, n)
        pitch, roll = self.attitude(t)
        return lat, lon, u, self.heading(t), pitch, roll

    def bunch_p_cam(self, t: float) -> np.ndarray:
        pitch, roll = self.attitude(t)
        off = self.bunch.enu_from_tree() - self.drone_enu(t)
        return enu_offset_to_camera_point(self.cam, off, self.heading(t), pitch, roll)

    # Callback untuk sensor tiruan
    def detector_truth(self, t: float) -> list[dict]:
        return [{"p_cam": self.bunch_p_cam(t), "width_m": self.bunch.width_m,
                 "height_m": self.bunch.length_m, "class_name": "bunch_ripe", "track_id": 1}]

    def tof_truth(self, t: float) -> float | None:
        p = self.bunch_p_cam(t)
        # Apakah sumbu optik (x=0, y=0) mengenai tandan?
        if abs(p[0]) <= self.bunch.width_m / 2 and abs(p[1]) <= self.bunch.length_m / 2:
            return float(p[2] - 0.1 * self.bunch.width_m)   # permukaan depan tandan
        return float(p[2] + self.bunch.radius_m)            # meleset -> mengenai batang


def angle_diff(a: float, b: float) -> float:
    return (a - b + 180.0) % 360.0 - 180.0


def run(args: argparse.Namespace) -> dict:
    cfg = load_config(overrides={"sim": {"ambient": args.ambient, "seed": args.seed}})
    rng = np.random.default_rng(args.seed)
    cam = CameraModel.from_config(cfg)
    inv = TreeInventory.from_geojson(resolve_path(cfg["plantation"]["geojson"]))
    world = World(cam, rng)

    tof = SimulatedToF(cfg, world.tof_truth, np.random.default_rng(args.seed + 10))
    tel = SimulatedTelemetry(cfg, world.pose, np.random.default_rng(args.seed + 11))
    det = MockDetector(cfg, cam, world.detector_truth, np.random.default_rng(args.seed + 12))
    pipe = SC2Pipeline(cfg, cam, inv)

    zb = float(cfg["spatial"]["z_band_m"])
    dt = 1.0 / float(cfg["sim"]["fps"])
    trees = rng.choice(len(inv.trees), size=min(args.trees, len(inv.trees)), replace=False)
    frames, locks = [], []
    t = 0.0
    for ti in trees:
        tree = inv.trees[int(ti)]
        for _ in range(int(rng.integers(1, 4))):
            b = Bunch(tree.tree_id, tree.lat, tree.lon, theta_deg=float(rng.uniform(0, 360)),
                      radius_m=float(rng.uniform(0.5, 1.0)), height_m=float(rng.uniform(2.0, 6.0)),
                      width_m=float(rng.normal(0.40, 0.06)), length_m=float(rng.normal(0.50, 0.07)))
            world.start(b, t)
            pipe.fusion.reset()
            pipe._primary_track = None
            locked = False
            duration = (world.start_dist - world.stop_dist) / world.speed + 3.0
            t_end = t + duration
            while t < t_end:
                bboxes = det.detect(None, t)
                state, outs = pipe.process(t, bboxes, tof.read(t), tel.read(t))
                true_depth = float(world.bunch_p_cam(t)[2])
                if outs:
                    o = outs[0]
                    r = o.ranging
                    frames.append({"t": round(t, 2), "tree_id": b.tree_id, "true_depth_m": true_depth,
                                   "est_m": r.distance_m, "raw_fused_m": r.raw_fused_m, "sigma_m": r.sigma_m,
                                   "tof_m": r.tof_m, "visual_m": r.visual_m, "source": r.source.value,
                                   "tof_weight": r.tof_weight, "hover_state": state.value})
                    if state == HoverState.HOVER_LOCK and not locked and o.spatial is not None:
                        locked = True
                        s = o.spatial
                        # Ground truth posisi tandan global
                        be = b.enu_from_tree()
                        blat, blon = offset_to_latlon(b.tree_lat, b.tree_lon, be[0], be[1])
                        e_err, n_err = latlon_to_offset(blat, blon, s.bunch_lat, s.bunch_lon)
                        true_cid = f"{sector_of(b.theta_deg)}-Z{round(b.height_m / zb) * zb:.1f}"
                        locks.append({
                            "tree_id_true": b.tree_id, "tree_id_est": s.tree_id,
                            "tree_match": s.tree_id == b.tree_id,
                            "bunch_pos_err_m": math.hypot(e_err, n_err),
                            "theta_true": b.theta_deg, "theta_est": s.theta_deg,
                            "theta_err_deg": abs(angle_diff(s.theta_deg, b.theta_deg)),
                            "z_true": b.height_m, "z_est": s.z_m, "z_err_m": abs(s.z_m - b.height_m),
                            "depth_err_m": abs(o.ranging.distance_m - true_depth),
                            "cartesian_id_true": true_cid, "cartesian_id_est": s.cartesian_id,
                            "cid_match": true_cid == s.cartesian_id,
                        })
                t += dt
            if not locked:
                locks.append({"tree_id_true": b.tree_id, "tree_id_est": None, "tree_match": False,
                              "bunch_pos_err_m": float("nan"), "theta_true": b.theta_deg,
                              "theta_est": float("nan"), "theta_err_deg": float("nan"),
                              "z_true": b.height_m, "z_est": float("nan"), "z_err_m": float("nan"),
                              "depth_err_m": float("nan"), "cartesian_id_true": "", "cartesian_id_est": "",
                              "cid_match": False})
            t += 2.0  # jeda pindah pohon

    return summarize(args, frames, locks)


def _err_stats(err: np.ndarray) -> tuple[float, float]:
    return float(np.mean(np.abs(err))), float(np.sqrt(np.mean(err ** 2)))


def summarize(args, frames: list[dict], locks: list[dict]) -> dict:
    out_dir = ROOT / "experiments" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in (("frames", frames), ("locks", locks)):
        if rows:
            with open(out_dir / f"{args.name}_{name}.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)

    truth = np.array([f["true_depth_m"] for f in frames])
    est = np.array([f["est_m"] for f in frames])
    vis = np.array([np.nan if f["visual_m"] is None else f["visual_m"] for f in frames])
    tofv = np.array([np.nan if f["tof_m"] is None else f["tof_m"] for f in frames])
    near = truth <= 3.0

    res = {}
    res["fused_mae"], res["fused_rmse"] = _err_stats((est - truth)[near])
    mv = near & ~np.isnan(vis)
    res["visual_mae"], res["visual_rmse"] = _err_stats((vis - truth)[mv])
    mt = near & ~np.isnan(tofv)
    res["tof_availability"] = float(mt.sum() / max(near.sum(), 1))
    res["tof_mae"], res["tof_rmse"] = _err_stats((tofv - truth)[mt]) if mt.any() else (float("nan"),) * 2

    L = [l for l in locks if l["tree_id_est"] is not None or not math.isnan(l["theta_err_deg"])]
    res["n_bunches"] = len(locks)
    res["lock_rate"] = len(L) / max(len(locks), 1)
    if L:
        res["tree_match_rate"] = float(np.mean([l["tree_match"] for l in L]))
        res["bunch_pos_err_m"] = float(np.nanmean([l["bunch_pos_err_m"] for l in L]))
        res["theta_mae_deg"] = float(np.nanmean([l["theta_err_deg"] for l in L]))
        res["z_mae_m"] = float(np.nanmean([l["z_err_m"] for l in L]))
        res["lock_depth_mae_m"] = float(np.nanmean([l["depth_err_m"] for l in L]))
        res["cid_match_rate"] = float(np.mean([l["cid_match"] for l in L]))

    print(f"\n=== Simulasi SC 2 | ambient={args.ambient} | seed={args.seed} | "
          f"{len(set(l['tree_id_true'] for l in locks))} pohon, {res['n_bunches']} tandan ===")
    print("[Jarak, frame dgn jarak asli <= 3 m]")
    print(f"  Fusion+Kalman : MAE {res['fused_mae']*100:6.1f} cm | RMSE {res['fused_rmse']*100:6.1f} cm")
    print(f"  Visual saja   : MAE {res['visual_mae']*100:6.1f} cm | RMSE {res['visual_rmse']*100:6.1f} cm")
    print(f"  ToF saja      : MAE {res['tof_mae']*100:6.1f} cm | RMSE {res['tof_rmse']*100:6.1f} cm "
          f"| tersedia {res['tof_availability']*100:.0f}% frame")
    print("[Spasial, saat HOVER_LOCK]")
    print(f"  Lock tercapai        : {res['lock_rate']*100:5.1f}%")
    if L:
        print(f"  Pohon cocok (tree_id): {res['tree_match_rate']*100:5.1f}%")
        print(f"  Error posisi tandan  : {res['bunch_pos_err_m']:5.2f} m  (didominasi error GPS)")
        print(f"  Error sudut theta    : {res['theta_mae_deg']:5.1f} deg")
        print(f"  Error tinggi Z       : {res['z_mae_m']*100:5.1f} cm")
        print(f"  cartesian_id cocok   : {res['cid_match_rate']*100:5.1f}%")
    print(f"CSV: {out_dir}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ambient", default="shade", choices=["indoor", "shade", "sun"])
    ap.add_argument("--trees", type=int, default=20)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--name", default=None)
    a = ap.parse_args()
    a.name = a.name or f"sim_{a.ambient}"
    run(a)


if __name__ == "__main__":
    main()
