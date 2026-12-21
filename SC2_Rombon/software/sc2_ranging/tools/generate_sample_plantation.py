"""
Membangkitkan GeoJSON kebun contoh: data/sample_plantation.geojson

LOKASI CONTOH:
  Sekitar Desa Tanjung Sawit, Kec. Tapung, Kab. Kampar, Riau
  (koordinat desa ~0.6017 N, 101.0752 E menurut Wikipedia). Wilayah ini adalah sentra
  sawit rakyat/plasma. Polygon di bawah ADALAH CONTOH berukuran tipikal kebun swadaya
  (~2 ha, pola tanam segitiga 9 m), BUKAN hasil survei batas bidang tertentu.

  Karena lokasinya berada di lintang/bujur yang sama dengan kebun sawit Riau/Jambi pada
  umumnya (dekat ekuator, UTM zona 47N), saat diganti dengan data kebun asli, perilaku
  dan akurasi algoritma tidak akan berubah.

CARA MENGGANTI DENGAN KEBUN ASLI:
  1. Ukur sudut-sudut kebun dengan GPS HP (mis. aplikasi "SW Maps" / "Avenza Maps") atau
     gambar polygon di geojson.io, lalu simpan sebagai GeoJSON.
  2. Jalankan:  python tools/generate_sample_plantation.py --polygon kebun_asli.geojson
                       --row-bearing <arah_baris_tanam_derajat> --out data/kebun_asli.geojson
     (atau jika titik pohon sudah disurvei, langsung pakai file tersebut).
  3. Ubah `plantation.geojson` di config/default.yaml.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from palmtag_ranging.spatial.geo import offset_to_latlon, utm_epsg_for  # noqa: E402
from palmtag_ranging.spatial.plantation import Plot, generate_triangular_grid, to_geojson  # noqa: E402

# Sudut barat-daya kebun contoh (dekat Desa Tanjung Sawit, Tapung, Kampar)
ORIGIN_LAT = 0.60100
ORIGIN_LON = 101.07450

# Bentuk kebun sedikit tidak beraturan seperti bidang kebun rakyat (meter, East/North)
SAMPLE_SHAPE_EN = [(0, 0), (138, 6), (146, 148), (4, 141), (0, 0)]


def build_sample_ring() -> list[tuple[float, float]]:
    return [offset_to_latlon(ORIGIN_LAT, ORIGIN_LON, e, n) for e, n in SAMPLE_SHAPE_EN]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--polygon", help="GeoJSON berisi polygon kebun asli (opsional)")
    ap.add_argument("--row-bearing", type=float, default=2.5, help="azimuth arah baris tanam (derajat)")
    ap.add_argument("--spacing", type=float, default=9.0, help="jarak tanam segitiga (m)")
    ap.add_argument("--plot-id", default="KMP-TPG-001")
    ap.add_argument("--farmer-id", default="PTN-0001")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parent.parent / "data" / "sample_plantation.geojson"))
    a = ap.parse_args()

    if a.polygon:
        gj = json.loads(Path(a.polygon).read_text(encoding="utf-8"))
        geom = next(f["geometry"] for f in gj["features"] if f["geometry"]["type"] == "Polygon")
        ring = [(lat, lon) for lon, lat, *_ in geom["coordinates"][0]]
        note = f"Polygon dari {Path(a.polygon).name}"
    else:
        ring = build_sample_ring()
        note = ("CONTOH: sekitar Desa Tanjung Sawit, Kec. Tapung, Kab. Kampar, Riau. "
                "Bukan batas bidang hasil survei.")

    plot = Plot(a.plot_id, ring, {"farmer_id": a.farmer_id, "commodity": "oil_palm",
                                  "planting_pattern": f"triangular_{a.spacing:g}m"})
    trees = generate_triangular_grid(ring, a.spacing, a.row_bearing, id_prefix=a.plot_id)

    # Luas polygon (shoelace pada meter lokal)
    from palmtag_ranging.spatial.geo import latlon_to_offset
    en = [latlon_to_offset(ring[0][0], ring[0][1], la, lo) for la, lo in ring]
    area_ha = abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(en[:-1], en[1:]))) / 2 / 1e4

    meta = {"crs": "EPSG:4326", "utm_epsg": utm_epsg_for(*ring[0]), "area_ha": round(area_ha, 3),
            "tree_count": len(trees), "density_per_ha": round(len(trees) / area_ha, 1), "note": note}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(to_geojson([plot], trees, meta), indent=1), encoding="utf-8")
    print(f"[OK] {out}")
    print(f"     luas {area_ha:.2f} ha | {len(trees)} pohon | {len(trees)/area_ha:.0f} pohon/ha | "
          f"UTM EPSG:{meta['utm_epsg']}")


if __name__ == "__main__":
    main()
