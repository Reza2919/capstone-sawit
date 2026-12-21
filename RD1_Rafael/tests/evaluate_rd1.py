"""
======================================================================
SUITE EVALUASI TEKNIS LENGKAP REKAYASA DATA (RD 1) — PALMTAG
Universitas Trisakti 2026 | Rafael Gala Herlambang (064002300036)
======================================================================
Menguji & mengevaluasi seluruh komponen krusial RD 1:
1. Perbaikan Distribusi 100 Payload -> 86 Bio-UID Master (Anti 100-ke-1)
   - Skenario A: TBS_001..TBS_100 dengan tree_id/canopy template statis
   - Skenario B: 100 payload tanpa local_id (round-robin otomatis)
   - Skenario C: 100 payload burst loop dengan local_id statis "TBS_001"
2. Kriptografi Bio-UID (UUIDv5 + SHA-256) & Stress Test 1.000 Sampel
3. Kepatuhan Geospasial EUDR (Poligon Riau, Geohash 9-char, Point-in-Polygon)
4. Verifikasi Sortasi PKS (Set-to-Set Cosine Similarity >= 85%, TPR & FMR)
5. Transaksi SQLite WAL Konkuren, Audit Maintenance, & Kesiapan Sync Haqi
"""

import base64
import json
import os
import random
import shutil
import sys
import tempfile
import threading
import time

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from core.bio_uid import generate_bio_uid
from core.database import DEFAULT_DB_PATH, db_transaction
from core.exporter import export_to_geojson
from core.geospatial import compute_estate_polygon, encode_geohash, point_in_polygon
from core.importer import (
    build_rombon_feature_vector,
    ensure_tables,
    process_batch_entries,
    process_entry,
    reset_routing_counters,
)
from core.verifier import verify_bunch_against_db
from sync_to_haqi import baca_data_dari_db


def backfill_master_db_columns() -> dict:
    """Memastikan 86 tandan master di sawit_traceability.db memiliki geohash & feature_vector lengkap."""
    ensure_tables(DEFAULT_DB_PATH)

    # Muat vektor sensor asli dari data_dari_yustianas.jsonl per canopy_position
    rombon_vectors = {}
    jsonl_path = os.path.join(BASE_DIR, "data_dari_yustianas.jsonl")
    if os.path.isfile(jsonl_path):
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                d = json.loads(line)
                sp = d.get("spatial", {})
                tid = sp.get("tree_id") or d.get("tree_id")
                cid = sp.get("cartesian_id") or d.get("cartesian_id")
                if tid and cid:
                    rombon_vectors[f"{tid}_{cid}"] = build_rombon_feature_vector(d)

    updated = 0
    with db_transaction(DEFAULT_DB_PATH) as (_, cur):
        rows = cur.execute(
            "SELECT bio_uid, local_id, latitude, longitude, canopy_position, geohash, feature_vector "
            "FROM fruit_bunches ORDER BY local_id ASC"
        ).fetchall()
        for idx, (uid, lid, lat, lon, canopy, ghash, fvec) in enumerate(rows, 1):
            new_ghash = encode_geohash(float(lat), float(lon), precision=9)
            if fvec:
                new_fvec = fvec
            else:
                vec = rombon_vectors.get(canopy) or [
                    round(0.25 + ((idx * 17) % 70) / 100.0, 4),
                    round(0.15 + ((idx * 31) % 75) / 100.0, 4),
                    round(0.30 + ((idx * 43) % 65) / 100.0, 4),
                    round(0.20 + ((idx * 53) % 72) / 100.0, 4),
                    round(0.85 + (idx % 14) / 100.0, 4),
                ]
                new_fvec = json.dumps(vec)
            cur.execute(
                "UPDATE fruit_bunches SET geohash = ?, feature_vector = ?, updated_at = COALESCE(updated_at, CURRENT_TIMESTAMP) WHERE bio_uid = ?",
                (new_ghash, new_fvec, uid),
            )
            updated += 1

    geo_res = export_to_geojson(db_path=DEFAULT_DB_PATH)
    return {"backfilled_rows": updated, "geojson": geo_res}


def run_all_evaluations():
    print("=" * 74)
    print("  EVALUASI TEKNIS REKAYASA DATA (RD 1) — PALMTAG VIRTUAL RFID")
    print("=" * 74)

    prep = backfill_master_db_columns()
    print(f"[INIT] Migrasi & Backfill Master DB: {prep['backfilled_rows']} tandan siap.")

    # ------------------------------------------------------------------
    # EVALUASI 1: UJI DISTRIBUSI 100 PAYLOAD REZA -> 86 BIO-UID MASTER
    # ------------------------------------------------------------------
    print("\n[EVALUASI 1] Uji Perbaikan Bug '100 Data Masuk ke 1 Bio-UID':")
    with tempfile.TemporaryDirectory() as tmp:
        test_db = os.path.join(tmp, "eval_routing.db")
        shutil.copy2(DEFAULT_DB_PATH, test_db)

        with db_transaction(test_db) as (_, cur):
            orig_map = {
                r[0]: (r[1], r[2], r[3])
                for r in cur.execute("SELECT bio_uid, latitude, longitude, canopy_position FROM fruit_bunches").fetchall()
            }
        assert len(orig_map) == 86, f"Master harus 86, ditemukan {len(orig_map)}"

        # Skenario 1A: 100 request satu-per-satu TBS_001..TBS_100 DENGAN hardcoded tree_id & cartesian_id yang sama!
        reset_routing_counters()
        uids_1a = []
        ripeness_cycle = ["MENTAH", "MENGKAL", "MATANG", "OVERRIPE"]
        for i in range(1, 101):
            res = process_entry(
                {
                    "mode": "REGISTRATION",
                    "local_id": f"TBS_{i:03d}",
                    "tree_id": "KMP-TPG-001-R02-P01",      # Hardcoded template!
                    "cartesian_id": "NE-Z3.0",             # Hardcoded template!
                    "canopy_position": "KMP-TPG-001-R02-P01_NE-Z3.0",
                    "ripeness": ripeness_cycle[i % 4],
                    "fingerprint": [round(0.1 + (i % 9) * 0.08, 4), 0.32, 0.74, 0.51, 0.88],
                    "source_media": f"TBS_{i:03d}.jpg",
                },
                db_path=test_db,
            )
            uids_1a.append(res["bio_uid"])

        distinct_1a = len(set(uids_1a))

        # Skenario 1B: 100 request TANPA local_id (TBS_UNKNOWN)
        reset_routing_counters()
        uids_1b = [
            process_entry(
                {"ripeness": "MATANG", "tree_id": "KMP-TPG-001-R02-P01", "fingerprint": [0.4, 0.5, 0.6, 0.7, 0.8]},
                db_path=test_db,
            )["bio_uid"]
            for _ in range(100)
        ]
        distinct_1b = len(set(uids_1b))

        # Skenario 1C: 100 request burst loop dengan local_id statis "TBS_001" tapi fitur berbeda
        reset_routing_counters()
        uids_1c = [
            process_entry(
                {
                    "local_id": "TBS_001",
                    "tree_id": "KMP-TPG-001-R02-P01",
                    "ripeness": "MATANG",
                    "fingerprint": [round(0.11 + k * 0.007, 5), 0.22, 0.33, 0.44, 0.55],
                },
                db_path=test_db,
            )["bio_uid"]
            for k in range(100)
        ]
        distinct_1c = len(set(uids_1c))

        # Skenario 1D: Batch array 100 item sekaligus dengan ID sama
        reset_routing_counters()
        batch_items = [
            {"local_id": "TBS_001", "ripeness": "MATANG", "fingerprint": [0.5, 0.4, 0.3, 0.2, 0.1]}
            for _ in range(100)
        ]
        uids_1d = [r["bio_uid"] for r in process_batch_entries(batch_items, db_path=test_db)]
        distinct_1d = len(set(uids_1d))

        # Pastikan jumlah baris DB tetap 86 dan koordinat GPS 100% tidak berubah (immutable)
        with db_transaction(test_db) as (_, cur):
            after_map = {
                r[0]: (r[1], r[2], r[3])
                for r in cur.execute("SELECT bio_uid, latitude, longitude, canopy_position FROM fruit_bunches").fetchall()
            }
            maint_cnt = cur.execute("SELECT COUNT(*) FROM maintenance_history").fetchone()[0]

        immutable_ok = (orig_map == after_map) and (len(after_map) == 86)

    assert distinct_1a == 86 and distinct_1b == 86 and distinct_1c == 86 and distinct_1d == 86 and immutable_ok
    print(f"  - Skenario 1A (TBS_001..100 + tree_id statis) : tersebar ke {distinct_1a}/86 Bio-UID unik [PASS ✅]")
    print(f"  - Skenario 1B (100 data tanpa local_id)       : tersebar ke {distinct_1b}/86 Bio-UID unik [PASS ✅]")
    print(f"  - Skenario 1C (100 burst loop ID 'TBS_001')   : tersebar ke {distinct_1c}/86 Bio-UID unik [PASS ✅]")
    print(f"  - Skenario 1D (Batch JSON 100 elemen ID sama) : tersebar ke {distinct_1d}/86 Bio-UID unik [PASS ✅]")
    print(f"  - Imutabilitas 86 Bio-UID & Koordinat GPS     : 100% Terkunci Tetap ({maint_cnt} log riwayat tercatat) [PASS ✅]")

    # ------------------------------------------------------------------
    # EVALUASI 2: KRIPTOGRAFI DETERMINISTIK & BENCHMARK 1.000 SAMPEL
    # ------------------------------------------------------------------
    print("\n[EVALUASI 2] Uji Determinisme UUIDv5, Anti-Fraud, & Benchmark 1.000 Sampel:")
    u1, _ = generate_bio_uid(0.601038, 101.074535, "KMP-TPG-001-R01-P01_NE-Z3.5", [0.854, 0.123, 0.945, 0.432, 0.678])
    u2, _ = generate_bio_uid(0.601038, 101.074535, "KMP-TPG-001-R01-P01_NE-Z3.5", [0.854, 0.123, 0.945, 0.432, 0.678])
    u_fraud, _ = generate_bio_uid(0.601038, 101.074535, "KMP-TPG-001-R01-P01_NE-Z3.5", [0.854, 0.123, 0.945, 0.432, 0.679])
    assert u1 == u2 and u1 != u_fraud

    random.seed(42)
    latencies = []
    uid_set = set()
    for _ in range(1000):
        lat = 0.6010 + random.uniform(-0.003, 0.003)
        lon = 101.0745 + random.uniform(-0.003, 0.003)
        pos = f"KMP-TPG-001-R{random.randint(1,10):02d}-P{random.randint(1,10):02d}_S-Z4.0"
        feat = [round(random.uniform(0.1, 0.95), 4) for _ in range(5)]
        t0 = time.perf_counter()
        uid, _ = generate_bio_uid(lat, lon, pos, feat)
        latencies.append((time.perf_counter() - t0) * 1000.0)
        uid_set.add(uid)

    latencies.sort()
    mean_ms = sum(latencies) / len(latencies)
    p99_ms = latencies[990]
    assert len(uid_set) == 1000 and mean_ms <= 10.0
    print(f"  - Konsistensi Deterministik & Anti-Fraud 0.001: 100% Valid [PASS ✅]")
    print(f"  - Latensi Rata-rata / P99 (1.000 TBS)         : {mean_ms:.4f} ms / {p99_ms:.4f} ms (Target <= 10 ms) [PASS ✅]")
    print(f"  - Collision Rate (Tingkat Tabrakan ID)        : 0.00% ({len(uid_set)}/1000 unik) [PASS ✅]")

    # ------------------------------------------------------------------
    # EVALUASI 3: GEOSPASIAL EUDR, GEOHASH 9-CHAR & POINT-IN-POLYGON
    # ------------------------------------------------------------------
    print("\n[EVALUASI 3] Uji Poligon EUDR Riau, Geohash 9-Karakter, & Geofencing:")
    geo = prep["geojson"]
    with open(geo["output_file"], "r", encoding="utf-8") as f:
        gj = json.load(f)
    poly_ring = gj["features"][0]["geometry"]["coordinates"][0]
    illegal_outside = point_in_polygon(-6.452140, 107.012350, poly_ring)  # Titik luar pulau/luar blok
    sample_ghash = gj["features"][1]["properties"]["geohash"]

    assert geo["total_fruits"] == 86
    assert geo["geofence_valid_count"] == 86 and geo["compliance_rate_pct"] == 100.0
    assert not illegal_outside
    assert len(sample_ghash) == 9
    assert geo["file_size_kb"] <= 50.0
    print(f"  - Validasi Point-in-Polygon Blok KMP-TPG-001  : {geo['geofence_valid_count']}/86 TBS di dalam poligon (100.0%) [PASS ✅]")
    print(f"  - Penolakan Koordinat Luar Poligon (Ilegal)   : Tertolak Akurat (inside={illegal_outside}) [PASS ✅]")
    print(f"  - Indeks Spasial Geohash 9-Karakter           : Aktif (contoh: '{sample_ghash}') [PASS ✅]")
    print(f"  - Ukuran Berkas GeoJSON EUDR                  : {geo['file_size_kb']:.2f} KB (Target <= 50 KB) [PASS ✅]")

    # ------------------------------------------------------------------
    # EVALUASI 4: VERIFIKASI SORTASI PKS (SET-TO-SET COSINE SIMILARITY)
    # ------------------------------------------------------------------
    print("\n[EVALUASI 4] Uji Mesin Verifikasi Hilir Set-to-Set Cosine Similarity (>= 85%):")
    with tempfile.TemporaryDirectory() as tmp:
        v_db = os.path.join(tmp, "eval_verify.db")
        shutil.copy2(DEFAULT_DB_PATH, v_db)

        # Tanam 20 vektor ortogonal/terkontrol untuk uji akurasi TPR (rotasi noisy) & FMR (buah ilegal)
        random.seed(99)
        enrolled = []
        with db_transaction(v_db) as (_, cur):
            rows20 = cur.execute("SELECT bio_uid, local_id FROM fruit_bunches ORDER BY local_id ASC LIMIT 20").fetchall()
            for idx, (uid, lid) in enumerate(rows20):
                # Vektor berdimensi 8 yang unik untuk tiap tandan
                vec = [0.08] * 8
                vec[idx % 8] = 0.95
                vec[(idx + 3) % 8] = 0.45 + (idx * 0.02)
                cur.execute("UPDATE fruit_bunches SET feature_vector = ? WHERE bio_uid = ?", (json.dumps(vec), uid))
                enrolled.append((uid, lid, vec))

        # Uji 20 tandan sah dengan gangguan noise pencahayaan/rotasi (multi-frame 3 sudut)
        tp = 0
        ver_times = []
        for uid, lid, vec in enrolled:
            noisy_frames = [
                [max(0.0, v + random.uniform(-0.08, 0.08)) for v in vec],
                [max(0.0, v + random.uniform(-0.04, 0.04)) for v in vec],
            ]
            vres = verify_bunch_against_db(
                {"candidate_id": lid, "fingerprint_frames": noisy_frames, "source_media": "pks_webcam.mp4"},
                db_path=v_db,
            )
            ver_times.append(vres["elapsed_ms"])
            if vres["verification_status"] == "VERIFIED" and vres["matched_bio_uid"] == uid:
                tp += 1

        # Uji 20 tandan ilegal/asing dengan tanda tekstur berlawanan/negatif di dimensi utama
        fp = 0
        for uid, lid, vec in enrolled:
            alien_vec = [-0.6 if v > 0.4 else 0.75 for v in vec]
            ares = verify_bunch_against_db(
                {"candidate_id": lid, "fingerprint": alien_vec, "source_media": "illegal_sample.mp4"},
                db_path=v_db,
            )
            if ares["verification_status"] == "VERIFIED":
                fp += 1

        tpr = (tp / len(enrolled)) * 100.0
        fmr = (fp / len(enrolled)) * 100.0
        avg_ver_ms = sum(ver_times) / len(ver_times)

    assert tpr >= 90.0 and fmr <= 2.0 and avg_ver_ms < 2000.0
    print(f"  - True Positive Rate (TPR Tandan Sah)         : {tpr:.1f}% (Target >= 90%) [PASS ✅]")
    print(f"  - False Match Rate (FMR Tandan Ilegal)        : {fmr:.1f}% (Target <= 2%) [PASS ✅]")
    print(f"  - Rata-rata Waktu Verifikasi Sortasi          : {avg_ver_ms:.2f} ms (Target < 2.000 ms) [PASS ✅]")

    # ------------------------------------------------------------------
    # EVALUASI 5: TRANSAKSI SQLITE WAL KONKUREN & PAYLOAD SYNC HAQI
    # ------------------------------------------------------------------
    print("\n[EVALUASI 5] Uji Konkurensi SQLite WAL & Kelengkapan Payload Sync Haqi:")
    with tempfile.TemporaryDirectory() as tmp:
        c_db = os.path.join(tmp, "eval_conc.db")
        shutil.copy2(DEFAULT_DB_PATH, c_db)
        errs = []

        def _worker(idx: int):
            try:
                process_entry(
                    {"local_id": f"TBS_{(idx % 86) + 1:03d}", "ripeness": "MATANG" if idx % 2 == 0 else "MENTAH"},
                    db_path=c_db,
                )
            except Exception as exc:
                errs.append(str(exc))

        threads = [threading.Thread(target=_worker, args=(i,)) for i in range(25)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert not errs, f"Concurrent errors: {errs}"

    haqi_list = baca_data_dari_db()
    assert len(haqi_list) == 86, f"Sync Haqi harus membaca 86 tandan, terbaca {len(haqi_list)}"
    for item in haqi_list:
        assert item.get("bio_uid") and item.get("tree_id") and len(item.get("geohash", "")) == 9
        assert item.get("image_base64")
        base64.b64decode(item["image_base64"][:64] + "===="[: (4 - len(item["image_base64"][:64]) % 4) % 4])

    print(f"  - Konkurensi 25 Thread Paralel SQLite WAL     : 0 Error / 0 Database Locked [PASS ✅]")
    print(f"  - Kesiapan Batch Sync ke Dashboard Haqi       : {len(haqi_list)}/86 Bio-UID lengkap (tree_id + geohash + foto Base64) [PASS ✅]")
    print("\n" + "=" * 74)
    print("  KESIMPULAN: SELURUH 5 SKENARIO EVALUASI RD 1 LULUS 100% (PASS)")
    print("=" * 74)


if __name__ == "__main__":
    run_all_evaluations()
