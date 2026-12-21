"""
====================================================================
SYNC TO HAQI - Pengirim Data Bio-UID TBS ke Backend FastAPI Haqi
Capstone Project Universitas Trisakti 2026
====================================================================
Endpoint Target: POST http://localhost:8000/api/ingest/tbs
Fungsi:
1. Membaca data tandan sawit dari database lokal (sawit_traceability.db)
2. Mengirim data ke PWA Dashboard & SpatiaLite milik Haqi
3. Menggunakan library bawaan Python (urllib), tanpa perlu install modul tambahan
"""

import base64
import json
import os
import random
import sqlite3
import sys
import urllib.error
import urllib.request

from core.geospatial import encode_geohash, extract_tree_id

# Konfigurasi URL Haqi
HAQI_API_URL = "http://172.20.10.7:8000/api/ingest/tbs"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "sawit_traceability.db")
IMAGE_EXTS = (".jpg", ".jpeg", ".png")


def _collect_available_images():
    """Mengumpulkan semua file gambar (.jpg/.jpeg/.png) yang tersedia di folder proyek."""
    found = []
    for folder in (BASE_DIR, os.path.join(BASE_DIR, "uploads"), os.path.join(BASE_DIR, "images"), os.path.join(BASE_DIR, "foto")):
        if os.path.isdir(folder):
            for name in os.listdir(folder):
                if name.lower().endswith(IMAGE_EXTS):
                    found.append(os.path.join(folder, name))
    return found


def cari_atau_random_foto(source_media: str, available_images: list, ripeness: str = "", local_id: str = ""):
    """
    1. Prioritaskan foto asli tandan dari Reza di folder uploads/ jika sudah tersedia.
    2. Jika belum ada foto spesifik, pasangkan otomatis foto sawit sesuai tingkat kematangan
       (matang/mengkal/mentah) dari C:\\CAPSTONE\\images\\.
    Returns: (img_b64_or_None, resolved_source_media)
    """
    # Prioritas 1: Foto asli kiriman Reza di uploads/
    real_candidates = []
    if local_id:
        real_candidates.append(os.path.join(BASE_DIR, "uploads", f"{local_id}.jpg"))
    if source_media and source_media not in ("telemetry_yustianas_rombon", "unknown_source", "foto",
                                             "sawit_matang.jpg", "sawit_mengkal.jpg", "sawit_mentah.jpg"):
        real_candidates.extend([
            source_media if os.path.isabs(source_media) else os.path.join(BASE_DIR, source_media),
            os.path.join(BASE_DIR, "uploads", os.path.basename(source_media)),
            os.path.join(BASE_DIR, "foto", os.path.basename(source_media)),
        ])
    for path_foto in real_candidates:
        if os.path.isfile(path_foto):
            with open(path_foto, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8"), os.path.basename(path_foto)

    # Prioritas 2: Foto sawit sesuai kematangan
    rip_upper = str(ripeness or "").upper()
    target_name = None
    if "MENTAH" in rip_upper or "BELUM" in rip_upper or "UNRIPE" in rip_upper:
        target_name = "sawit_mentah.jpg"
    elif "MENGKAL" in rip_upper or "KURANG" in rip_upper or "UNDERRIPE" in rip_upper:
        target_name = "sawit_mengkal.jpg"
    elif "MATANG" in rip_upper or "RIPE" in rip_upper or "OVERRIPE" in rip_upper:
        target_name = "sawit_matang.jpg"

    if target_name:
        target_path = os.path.join(BASE_DIR, "images", target_name)
        if os.path.isfile(target_path):
            with open(target_path, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8"), target_name

    if available_images:
        chosen = random.choice(available_images)
        with open(chosen, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8"), os.path.basename(chosen)

    return None, source_media or None

def baca_data_dari_db():
    """Mengambil semua data buah dari tabel fruit_bunches di database lokal."""
    if not os.path.exists(DB_PATH):
        print(f"[!] Database belum ditemukan di {DB_PATH}")
        return []

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Periksa kolom yang tersedia
    cursor.execute("PRAGMA table_info(fruit_bunches)")
    cols = [col[1] for col in cursor.fetchall()]
    
    query = "SELECT bio_uid, latitude, longitude, canopy_position, ripeness, status"
    if "local_id" in cols:
        query += ", local_id"
    else:
        query += ", 'TBS_001' as local_id"
    if "source_media" in cols:
        query += ", source_media FROM fruit_bunches ORDER BY local_id ASC, canopy_position ASC"
    else:
        query += ", NULL as source_media FROM fruit_bunches ORDER BY canopy_position ASC"

    try:
        cursor.execute(query)
        rows = cursor.fetchall()
    except Exception as e:
        print(f"[!] Gagal membaca database: {e}")
        rows = []
    finally:
        conn.close()

    available_images = _collect_available_images()
    if not available_images:
        print(f"[!] PERINGATAN: Belum ada file foto (.jpg/.jpeg/.png) di {BASE_DIR} atau subfolder images/uploads/foto!")
        print("    Taruh foto-foto sawit dari Reza ke folder tersebut agar otomatis dipilihkan random.\n")

    data_list = []
    for i, row in enumerate(rows, 1):
        raw_local_id = row[6] if len(row) > 6 else None
        local_id = raw_local_id if (raw_local_id and str(raw_local_id).strip() not in ["None", ""]) else f"TBS_{i:03d}"
        source_media = row[7] if len(row) > 7 and row[7] else None
        img_b64, resolved_media = cari_atau_random_foto(
            str(source_media) if source_media else "",
            available_images,
            ripeness=str(row[4]),
            local_id=local_id,
        )
        lat_val, lon_val = float(row[1]), float(row[2])
        canopy_val = str(row[3])

        payload = {
            "bio_uid": row[0],
            "local_id": local_id,
            "tree_id": extract_tree_id(canopy_val),
            "canopy_position": canopy_val,
            "geohash": encode_geohash(lat_val, lon_val, precision=9),
            "latitude": lat_val,
            "longitude": lon_val,
            "ripeness": str(row[4]),
            "status": str(row[5]),
        }
        if resolved_media:
            payload["source_media"] = resolved_media
        if img_b64:
            payload["image_base64"] = img_b64
        data_list.append(payload)
    return data_list


def kirim_ke_haqi(payload, url=HAQI_API_URL):
    """Mengirim payload JSON via HTTP POST ke endpoint FastAPI Haqi."""
    json_bytes = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=json_bytes,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Rafael-BioUID-Client/1.0"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            status_code = response.getcode()
            response_body = response.read().decode("utf-8")
            return status_code, response_body
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8") if e.fp else ""
        return e.code, err_body
    except urllib.error.URLError as e:
        return None, str(e.reason)
    except Exception as e:
        return None, str(e)


def main(target_url=HAQI_API_URL):
    print("=" * 65)
    print("  MENGIRIM DATA BIO-UID KE DASHBOARD & SPATIALITE HAQI")
    print("=" * 65)
    print(f"Target URL: {target_url}\n")

    # 1. Ambil data dari database lokal
    data_tbs = baca_data_dari_db()

    # 2. Jika database kosong, siapkan data sample cadangan
    if not data_tbs:
        print("[i] Database lokal kosong, menggunakan data sample uji coba:")
        data_tbs = [
            {
                "bio_uid": "0047cddc-73a4-5fc6-8776-6a207fd14cdc",
                "local_id": "TBS_001",
                "latitude": -6.452140,
                "longitude": 107.012350,
                "canopy_position": "POHON_01_UTARA",
                "ripeness": "MATANG (RIPE)",
                "status": "TERDATA_DI_POHON"
            },
            {
                "bio_uid": "2f80a39f-23ac-5a36-a60c-62d1c289c638",
                "local_id": "TBS_002",
                "latitude": -6.452280,
                "longitude": 107.012490,
                "canopy_position": "POHON_01_SELATAN",
                "ripeness": "MENGKAL",
                "status": "TERDATA_DI_POHON"
            }
        ]

    print(f"[*] Total data yang siap dikirim: {len(data_tbs)} buah\n")

    # 3. Kirim per butir data TBS
    sukses = 0
    gagal = 0

    for i, item in enumerate(data_tbs, 1):
        print(f"[{i}/{len(data_tbs)}] Mengirim {item['local_id']} (Bio-UID: {item['bio_uid'][:8]}...)...")
        status, resp = kirim_ke_haqi(item, url=target_url)

        if status in [200, 201]:
            print(f"    -> SUKSES (HTTP {status}) ✅ Response: {resp}")
            sukses += 1
        elif status is None:
            print(f"    -> GAGAL KONEKSI ❌")
            print(f"       Alasan: {resp}")
            print(f"       [TIPS] Pastikan backend FastAPI Haqi sudah nyala di {target_url}!")
            gagal += 1
            break  # Jika server belum nyala, stop loop
        else:
            print(f"    -> DITOLAK (HTTP {status}) ❌ Response: {resp}")
            gagal += 1

    print("\n" + "=" * 65)
    print(f"HASIL AKHIR: {sukses} Berhasil Dikirim | {gagal} Gagal")
    if sukses > 0:
        print("Data sudah masuk ke database SpatiaLite Haqi dan bisa dilihat di Dashboard!")
    print("=" * 65)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Kirim data Bio-UID ke backend Haqi")
    parser.add_argument("--url", default=HAQI_API_URL, help="Endpoint POST /api/ingest/tbs milik Haqi")
    args = parser.parse_args()
    main(target_url=args.url)
