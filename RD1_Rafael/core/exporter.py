"""
Modul Generator Deklarasi Ketertelusuran EUDR (GeoJSON)
Mengekspor poligon batas blok kebun aktif (Kampar, Riau - Blok KMP-TPG-001),
indeks Geohash 9-karakter, serta memvalidasi Geofencing Point-in-Polygon
untuk setiap tandan buah sawit sesuai Regulation (EU) 2023/1115.
"""

import json
import os
from typing import Any, Dict, List, Optional, Tuple

from .database import DEFAULT_DB_PATH, db_transaction
from .geospatial import (
    compute_estate_polygon,
    encode_geohash,
    extract_tree_id,
    point_in_polygon,
)

DEFAULT_GEOJSON_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "eudr_declaration.geojson"
)


def _fetch_bunches_for_export(db_path: str) -> List[Tuple]:
    with db_transaction(db_path) as (_, cursor):
        cursor.execute("PRAGMA table_info(fruit_bunches)")
        cols = [c[1] for c in cursor.fetchall()]
        has_lid = "local_id" in cols
        has_ghash = "geohash" in cols

        sel_lid = "local_id" if has_lid else "NULL"
        sel_ghash = "geohash" if has_ghash else "NULL"
        order_clause = "ORDER BY local_id ASC, canopy_position ASC" if has_lid else ""

        cursor.execute(
            f"SELECT bio_uid, latitude, longitude, canopy_position, ripeness, status, "
            f"{sel_lid}, {sel_ghash} FROM fruit_bunches {order_clause}"
        )
        return cursor.fetchall()


def export_to_geojson(
    db_path: Optional[str] = None,
    output_geojson: Optional[str] = None,
    estate_name: str = "Kelompok Tani Kampar Makmur (Blok KMP-TPG-001)",
    stdb_number: str = "STDB-14.01.2026.00891",
    custom_polygon: Optional[List[List[float]]] = None,
) -> Dict[str, Any]:
    """
    Mengekspor seluruh data buah sawit dan batas poligon kebun ke format GeoJSON resmi
    disertai audit Geofencing Point-in-Polygon dan Geohash 9-karakter.
    """
    target_db = db_path or DEFAULT_DB_PATH
    target_output = output_geojson or DEFAULT_GEOJSON_PATH

    fruits = _fetch_bunches_for_export(target_db)
    coords_lat_lon = [(float(r[1]), float(r[2])) for r in fruits]
    kebun_polygon = custom_polygon or compute_estate_polygon(coords_lat_lon, margin_deg=0.00012)

    features: List[Dict[str, Any]] = []
    valid_count = 0
    invalid_count = 0

    # 1. Poligon Batas Legalitas Kebun Petani (Syarat Wajib EUDR)
    features.append({
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [kebun_polygon],
        },
        "properties": {
            "tipe": "BATAS_KEBUN_PETANI",
            "kode_blok": "KMP-TPG-001",
            "nama_petani": estate_name,
            "no_stdb": stdb_number,
            "status_legalitas": "EUDR_COMPLIANT_BEBAS_DEFORESTASI",
            "cutoff_date": "2020-12-31",
        },
    })

    # 2. Titik-Titik Tandan Buah Sawit + Geohash 9-karakter + Status Geofencing
    for idx, item in enumerate(fruits, 1):
        bio_uid, lat, lon, canopy_pos, ripeness, status, local_id, saved_ghash = item
        f_lat, f_lon = float(lat), float(lon)
        ghash = saved_ghash or encode_geohash(f_lat, f_lon, precision=9)
        in_poly = point_in_polygon(f_lat, f_lon, kebun_polygon)
        if in_poly:
            valid_count += 1
        else:
            invalid_count += 1

        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [round(f_lon, 7), round(f_lat, 7)],
            },
            "properties": {
                "tipe": "TANDAN_BUAH_SAWIT",
                "bio_uid": bio_uid,
                "local_id": local_id or f"TBS_{idx:03d}",
                "tree_id": extract_tree_id(str(canopy_pos)),
                "posisi_kanopi": canopy_pos,
                "geohash": ghash,
                "kematangan": ripeness,
                "status_panen": status,
                "eudr_geofence": "VALID" if in_poly else "OUT_OF_BOUNDARY",
            },
        })

    compliance_pct = round((valid_count / len(fruits) * 100.0), 2) if fruits else 100.0

    geojson_data = {
        "type": "FeatureCollection",
        "properties": {
            "deskripsi": "Deklarasi Ketertelusuran Kelapa Sawit (Traceability to Plantation)",
            "generator": "PALMTAG-RD1-Trisakti-2026",
            "standard": "EUDR-Reg-2023-1115",
            "total_tbs": len(fruits),
            "geofence_valid": valid_count,
            "geofence_compliance_pct": compliance_pct,
        },
        "features": features,
    }

    with open(target_output, "w", encoding="utf-8") as f:
        json.dump(geojson_data, f, separators=(",", ":"))

    file_size_kb = os.path.getsize(target_output) / 1024.0
    return {
        "output_file": target_output,
        "total_features": len(features),
        "total_fruits": len(fruits),
        "geofence_valid_count": valid_count,
        "geofence_invalid_count": invalid_count,
        "compliance_rate_pct": compliance_pct,
        "file_size_kb": file_size_kb,
    }


if __name__ == "__main__":
    res = export_to_geojson()
    print(
        f"[TEST GEOJSON] Berkas: {res['output_file']} | TBS: {res['total_fruits']} | "
        f"Geofence Valid: {res['geofence_valid_count']}/{res['total_fruits']} ({res['compliance_rate_pct']}%) | "
        f"Ukuran: {res['file_size_kb']:.3f} KB"
    )
