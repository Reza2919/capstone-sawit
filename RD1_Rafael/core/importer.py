"""
Modul Importer JSON dari Modul Computer Vision Reza
Menghubungkan passport lokal (TBS_001, TBS_002) dan pencocokan video ke Bio-UID resmi.

Fitur Utama:
1. Registrasi Passport Baru (Foto) -> Generate Bio-UID (UUIDv5) & simpan pemetaan local_id.
2. Pencocokan Video (Matching) -> Tidak membuat Bio-UID baru (anti-duplikasi),
   mencatat riwayat pengamatan dengan similarity_score dan status "BELUM_TERVERIFIKASI".
3. Fleksibel menerima 1 objek dict atau list of dicts.
"""

import base64
import os
import re
import json
import sqlite3
import threading
import time
from typing import Dict, Any, List, Tuple, Optional
try:
    from .bio_uid import generate_bio_uid
    from .database import DEFAULT_DB_PATH, db_transaction
    from .geospatial import encode_geohash, extract_tree_id, compute_estate_polygon, point_in_polygon
except (ImportError, ValueError):
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from core.bio_uid import generate_bio_uid
    from core.database import DEFAULT_DB_PATH, db_transaction
    from core.geospatial import encode_geohash, extract_tree_id, compute_estate_polygon, point_in_polygon

BASE_PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOADS_DIR = os.path.join(BASE_PROJECT_DIR, "uploads")
IMAGES_DIR = os.path.join(BASE_PROJECT_DIR, "images")

_ROUTING_LOCK = threading.Lock()
_REZA_RR_COUNTER = 0
_LAST_BURST_LID: Optional[str] = None
_LAST_BURST_FP: Optional[str] = None
_LAST_BURST_TS: float = 0.0
_BURST_SEQ: int = 0


def reset_routing_counters() -> None:
    """Reset state counter round-robin & burst (berguna untuk pengujian deterministik)."""
    global _REZA_RR_COUNTER, _LAST_BURST_LID, _LAST_BURST_FP, _LAST_BURST_TS, _BURST_SEQ
    with _ROUTING_LOCK:
        _REZA_RR_COUNTER = 0
        _LAST_BURST_LID = None
        _LAST_BURST_FP = None
        _LAST_BURST_TS = 0.0
        _BURST_SEQ = 0

def ensure_tables(db_path: Optional[str] = None) -> None:
    """Memastikan tabel passport utama, riwayat pengamatan, dan telemetri tersedia."""
    with db_transaction(db_path) as (_, cursor):
        # 1. Tabel Master Passport Tandan Buah Sawit
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS fruit_bunches (
            bio_uid TEXT PRIMARY KEY,
            local_id TEXT UNIQUE,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            canopy_position TEXT NOT NULL,
            ripeness TEXT NOT NULL,
            status TEXT NOT NULL,
            source_media TEXT,
            fingerprint_hash TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # Migrasi kolom jika tabel lama belum punya kolom baru
        cursor.execute("PRAGMA table_info(fruit_bunches)")
        existing_cols = [col[1] for col in cursor.fetchall()]
        if "local_id" not in existing_cols:
            cursor.execute("ALTER TABLE fruit_bunches ADD COLUMN local_id TEXT")
            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_fruit_bunches_local_id ON fruit_bunches(local_id)")
        if "source_media" not in existing_cols:
            cursor.execute("ALTER TABLE fruit_bunches ADD COLUMN source_media TEXT")
        if "fingerprint_hash" not in existing_cols:
            cursor.execute("ALTER TABLE fruit_bunches ADD COLUMN fingerprint_hash TEXT")
        if "geohash" not in existing_cols:
            cursor.execute("ALTER TABLE fruit_bunches ADD COLUMN geohash TEXT")
        if "feature_vector" not in existing_cols:
            cursor.execute("ALTER TABLE fruit_bunches ADD COLUMN feature_vector TEXT")
        if "updated_at" not in existing_cols:
            cursor.execute("ALTER TABLE fruit_bunches ADD COLUMN updated_at TIMESTAMP")

        # 2. Tabel Riwayat Pengamatan / Matching Video & Verifikasi Sortasi PKS
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS fruit_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bio_uid TEXT,
            local_id TEXT,
            candidate_id TEXT,
            similarity_score REAL,
            verification_status TEXT DEFAULT 'BELUM_TERVERIFIKASI',
            source_media TEXT,
            observed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (bio_uid) REFERENCES fruit_bunches(bio_uid)
        )
        """)

        # 3. Tabel Telemetri Spasial dari Drone / Yustianas (Rombon)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS spatial_telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tree_id TEXT NOT NULL,
            cartesian_id TEXT NOT NULL,
            latitude REAL,
            longitude REAL,
            raw_payload TEXT,
            received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)

        # 4. Tabel Riwayat Pemeliharaan & Perubahan Kematangan Tandan (Audit Trail)
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS maintenance_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bio_uid TEXT NOT NULL,
            local_id TEXT NOT NULL,
            canopy_position TEXT NOT NULL,
            old_ripeness TEXT,
            new_ripeness TEXT NOT NULL,
            old_status TEXT,
            new_status TEXT NOT NULL,
            source_media TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (bio_uid) REFERENCES fruit_bunches(bio_uid)
        )
        """)


def get_bio_uid_by_local_id(local_id: str, db_path: Optional[str] = None) -> Optional[str]:
    """Mencari Bio-UID resmi berdasarkan local_id (misal: 'TBS_001')."""
    with db_transaction(db_path) as (_, cursor):
        cursor.execute("SELECT bio_uid FROM fruit_bunches WHERE local_id = ?", (local_id,))
        row = cursor.fetchone()
        return row[0] if row else None


def derive_maintenance_status(ripeness: str, explicit_status: Optional[str] = None) -> str:
    """Menentukan status tandan otomatis berdasarkan tingkat kematangan jika status tidak dikirim eksplisit."""
    if explicit_status and str(explicit_status).strip() and str(explicit_status).strip().upper() != "TERDATA_DI_POHON":
        return str(explicit_status).strip().upper()
    rip = str(ripeness or "").upper()
    is_unripe = any(k in rip for k in ("BELUM", "MENTAH", "UNRIPE", "UNDERRIPE", "MENGKAL", "KURANG"))
    if ("MATANG" in rip or "RIPE" in rip or "OVERRIPE" in rip) and not is_unripe:
        return "SIAP_PANEN"
    return str(explicit_status).strip().upper() if (explicit_status and str(explicit_status).strip()) else "TERDATA_DI_POHON"


def resolve_photo_base64(local_id: str, source_media: Optional[str], ripeness: str, incoming_b64: Optional[str] = None) -> Tuple[Optional[str], str]:
    """
    Menyimpan foto baru dari Reza (jika ada incoming_b64) ke folder uploads/,
    atau memilih foto yang sesuai untuk dikirim ke dashboard Haqi.
    """
    os.makedirs(UPLOADS_DIR, exist_ok=True)
    clean_lid = re.sub(r"[^A-Za-z0-9_-]", "_", str(local_id or "TBS"))

    if incoming_b64:
        clean_b64 = incoming_b64.split(",", 1)[-1].strip()
        fname = f"{clean_lid}.jpg"
        try:
            raw_bytes = base64.b64decode(clean_b64)
            with open(os.path.join(UPLOADS_DIR, fname), "wb") as f:
                f.write(raw_bytes)
            return clean_b64, fname
        except Exception:
            return clean_b64, source_media or fname

    # Cek apakah sudah ada foto asli tersimpan untuk tandan ini
    candidates = [os.path.join(UPLOADS_DIR, f"{clean_lid}.jpg")]
    if source_media and source_media not in ("unknown_source", "foto", "telemetry_yustianas_rombon"):
        candidates.append(os.path.join(UPLOADS_DIR, os.path.basename(source_media)))
        candidates.append(os.path.join(BASE_PROJECT_DIR, os.path.basename(source_media)))
        candidates.append(os.path.join(IMAGES_DIR, os.path.basename(source_media)))

    for p in candidates:
        if os.path.isfile(p):
            with open(p, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8"), os.path.basename(p)

    # Fallback ke foto sawit sesuai kematangan di C:\CAPSTONE\images\
    rip = str(ripeness or "").upper()
    if "MENTAH" in rip or "BELUM" in rip or "UNRIPE" in rip:
        fb_name = "sawit_mentah.jpg"
    elif "MENGKAL" in rip or "KURANG" in rip or "UNDERRIPE" in rip:
        fb_name = "sawit_mengkal.jpg"
    else:
        fb_name = "sawit_matang.jpg"

    fb_path = os.path.join(IMAGES_DIR, fb_name)
    if os.path.isfile(fb_path):
        with open(fb_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8"), fb_name

    return None, source_media or f"{clean_lid}.jpg"


def _resolve_target_local_id(entry: Dict[str, Any], forced_sequence: Optional[int] = None) -> str:
    """
    Menentukan target `local_id` secara cerdas agar kiriman batch/loop 100 data
    dari Reza TIDAK PERNAH menumpuk di 1 Bio-UID:
    1. Jika `forced_sequence` diberikan -> `TBS_{seq:03d}`.
    2. Ekstrak dari `local_id` / `id` / `tbs_id` / `passport_id` / `bunch_id`.
    3. Jika kosong/TBS_UNKNOWN (atau terjadi pengiriman beruntun <1.5 detik dengan
       ID template statis namun fitur/file berbeda), gunakan nomor dari `source_media`
       atau antrean round-robin otomatis ke seluruh tandan kebun.
    """
    global _REZA_RR_COUNTER, _LAST_BURST_LID, _LAST_BURST_FP, _LAST_BURST_TS, _BURST_SEQ

    if forced_sequence is not None and forced_sequence > 0:
        return f"TBS_{forced_sequence:03d}"

    raw_id = (
        entry.get("local_id")
        or entry.get("tbs_id")
        or entry.get("passport_id")
        or entry.get("bunch_id")
        or entry.get("id")
    )
    raw_id_str = str(raw_id).strip() if raw_id is not None else ""
    source_media = str(entry.get("source_media") or entry.get("filename") or "").strip()
    fp_sig = json.dumps(entry.get("fingerprint") or entry.get("biometric_features") or []) + "|" + source_media

    media_num: Optional[int] = None
    if source_media and source_media not in ("unknown_source", "foto", "telemetry_yustianas_rombon"):
        m_media = re.search(r"(\d+)", os.path.splitext(os.path.basename(source_media))[0])
        if m_media:
            media_num = int(m_media.group(1))

    with _ROUTING_LOCK:
        now = time.monotonic()

        # Jika local_id kosong atau placeholder, ambil dari nomor nama file atau round-robin
        if not raw_id_str or raw_id_str.upper() in ("TBS_UNKNOWN", "UNKNOWN", "NONE", "-"):
            if media_num and media_num > 0:
                return f"TBS_{media_num:03d}"
            _REZA_RR_COUNTER += 1
            return f"TBS_{_REZA_RR_COUNTER:03d}"

        # Proteksi anti-hardcoded-loop: jika pengirim mengirim ID statis yang sama berulang-ulang
        # dalam burst cepat (< 1.5 detik) tetapi isi fitur/fotonya berbeda-beda
        if (
            _LAST_BURST_LID == raw_id_str
            and _LAST_BURST_FP is not None
            and _LAST_BURST_FP != fp_sig
            and (now - _LAST_BURST_TS) < 1.5
        ):
            _LAST_BURST_TS = now
            _LAST_BURST_FP = fp_sig
            if media_num and media_num > 0 and f"TBS_{media_num:03d}" != raw_id_str:
                return f"TBS_{media_num:03d}"
            _BURST_SEQ += 1
            return f"TBS_{_BURST_SEQ:03d}"

        # Reset / inisialisasi tracker burst untuk ID baru
        m_id = re.search(r"(\d+)$", raw_id_str)
        _BURST_SEQ = int(m_id.group(1)) if m_id else 1
        _LAST_BURST_LID = raw_id_str
        _LAST_BURST_FP = fp_sig
        _LAST_BURST_TS = now
        return raw_id_str


def _find_master_bunch_row(
    cursor: sqlite3.Cursor,
    local_id: str,
    canopy_pos: Optional[str],
    explicit_canopy: bool,
    allow_canopy_fallback: bool = False,
) -> Optional[Tuple]:
    """
    Memetakan input dari Reza (TBS_001..TBS_086+) atau Rombon (canopy_position)
    ke salah satu dari 86 Bio-UID tandan master di kebun secara deterministik.
    """
    # 1. Khusus Rombon (`explicit_canopy=True`): cocokkan berdasarkan canopy_position pohon
    if explicit_canopy and canopy_pos and canopy_pos not in ("POHON_UNKNOWN", "-"):
        cursor.execute(
            "SELECT bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, source_media, feature_vector "
            "FROM fruit_bunches WHERE canopy_position = ? LIMIT 1",
            (canopy_pos,),
        )
        row = cursor.fetchone()
        if row:
            return row

    # 2. Prioritas utama Reza: cocokkan langsung local_id (TBS_001 .. TBS_086)
    if local_id:
        cursor.execute(
            "SELECT bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, source_media, feature_vector "
            "FROM fruit_bunches WHERE local_id = ? LIMIT 1",
            (local_id,),
        )
        row = cursor.fetchone()
        if row:
            return row

        # 3. Jika nomor TBS_XXX > jumlah tandan master (misal TBS_087..TBS_100 -> 86 tandan),
        #    distribusikan merata secara siklik (modulo) ke seluruh tandan master kebun
        m = re.search(r"(\d+)$", str(local_id))
        if m:
            num = int(m.group(1))
            cursor.execute("SELECT COUNT(*) FROM fruit_bunches")
            total_master = cursor.fetchone()[0]
            if total_master > 0 and num > 0:
                offset = (num - 1) % total_master
                cursor.execute(
                    "SELECT bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, source_media, feature_vector "
                    "FROM fruit_bunches ORDER BY local_id ASC, canopy_position ASC LIMIT 1 OFFSET ?",
                    (offset,),
                )
                row = cursor.fetchone()
                if row:
                    return row

    # 4. Fallback canopy_position HANYA jika diizinkan (dimatikan untuk /api/reza agar template tree_id tidak menumpuk)
    if allow_canopy_fallback and canopy_pos and canopy_pos not in ("POHON_UNKNOWN", "-"):
        cursor.execute(
            "SELECT bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, source_media, feature_vector "
            "FROM fruit_bunches WHERE canopy_position = ? LIMIT 1",
            (canopy_pos,),
        )
        return cursor.fetchone()

    return None


def register_new_passport(
    local_id: str,
    lat: float,
    lon: float,
    canopy_pos: str,
    fingerprint: List[float],
    ripeness: str = "UNKNOWN",
    source_media: str = "foto",
    db_path: Optional[str] = None,
    match_by_canopy: bool = False,
    explicit_status: Optional[str] = None,
    has_real_fingerprint: bool = True,
) -> Tuple[str, bool]:
    """
    Mendaftarkan passport baru atau meng-update tandan master yang sudah terdaftar:
    - Bio-UID, koordinat GPS, dan canopy_position bersifat TETAP (immutable).
    - Update kematangan (ripeness), status maintenance, geohash, feature_vector,
      dan source_media diterapkan ke tandan pasangannya + dicatat ke `maintenance_history`.
    Returns:
        (bio_uid, is_new: bool)
    """
    ensure_tables(db_path)
    safe_ripeness = map_ripeness(ripeness)
    feat_json = json.dumps([round(float(x), 6) for x in fingerprint]) if fingerprint else None

    with db_transaction(db_path) as (_, cursor):
        row = _find_master_bunch_row(
            cursor,
            local_id,
            canopy_pos,
            explicit_canopy=match_by_canopy,
            allow_canopy_fallback=match_by_canopy,
        )

        if row:
            (
                existing_uid,
                saved_lid,
                saved_lat,
                saved_lon,
                saved_canopy,
                old_ripeness,
                old_status,
                old_media,
                old_feat_json,
            ) = row
            new_ripeness = safe_ripeness if (safe_ripeness != "UNKNOWN" or not old_ripeness) else old_ripeness
            new_status = derive_maintenance_status(new_ripeness, explicit_status)
            new_media = old_media
            if source_media and source_media not in ("foto", "unknown_source", "telemetry_yustianas_rombon"):
                new_media = source_media
            elif not old_media or old_media in ("foto", "unknown_source"):
                new_media = source_media or old_media

            ghash = encode_geohash(float(saved_lat), float(saved_lon), precision=9)
            keep_feat = feat_json if (has_real_fingerprint and feat_json) else (old_feat_json or feat_json)

            cursor.execute(
                """
                UPDATE fruit_bunches
                SET ripeness = ?, status = ?, source_media = ?, geohash = ?,
                    feature_vector = ?, updated_at = CURRENT_TIMESTAMP
                WHERE bio_uid = ?
                """,
                (new_ripeness, new_status, new_media, ghash, keep_feat, existing_uid),
            )

            # Catat jejak audit perubahan pemeliharaan kebun
            if old_ripeness != new_ripeness or old_status != new_status or old_media != new_media:
                cursor.execute(
                    """
                    INSERT INTO maintenance_history
                    (bio_uid, local_id, canopy_position, old_ripeness, new_ripeness, old_status, new_status, source_media)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (existing_uid, saved_lid, saved_canopy, old_ripeness, new_ripeness, old_status, new_status, new_media),
                )
            return existing_uid, False

        # Jika tabel masih kosong / tandan benar-benar baru di luar master
        bio_uid, payload = generate_bio_uid(lat, lon, canopy_pos, fingerprint)
        cursor.execute("SELECT local_id FROM fruit_bunches WHERE bio_uid = ? LIMIT 1", (bio_uid,))
        collision_row = cursor.fetchone()
        if collision_row and collision_row[0] != local_id:
            bio_uid, payload = generate_bio_uid(lat, lon, f"{canopy_pos}|{local_id}", fingerprint)

        fingerprint_hash = payload.split("|")[-1] if "|" in payload else ""
        init_status = derive_maintenance_status(safe_ripeness, explicit_status)
        ghash = encode_geohash(lat, lon, precision=9)

        cursor.execute("""
        INSERT INTO fruit_bunches 
        (bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status,
         source_media, fingerprint_hash, geohash, feature_vector, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (
            bio_uid,
            local_id,
            lat,
            lon,
            canopy_pos,
            safe_ripeness,
            init_status,
            source_media,
            fingerprint_hash,
            ghash,
            feat_json,
        ))

    return bio_uid, True


def record_observation(
    candidate_id: str,
    similarity_score: float,
    source_media: str = "video",
    verification_status: str = "BELUM_TERVERIFIKASI",
    local_id: Optional[str] = None,
    db_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    Mencatat hasil pencocokan video tanpa membuat Bio-UID baru.
    """
    ensure_tables(db_path)
    target_id = candidate_id or local_id or ""

    with db_transaction(db_path) as (_, cursor):
        cursor.execute("SELECT bio_uid FROM fruit_bunches WHERE local_id = ?", (target_id,))
        row = cursor.fetchone()
        bio_uid = row[0] if row else None

        cursor.execute("""
        INSERT INTO fruit_observations 
        (bio_uid, local_id, candidate_id, similarity_score, verification_status, source_media)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (
            bio_uid,
            local_id or target_id,
            candidate_id,
            similarity_score,
            verification_status,
            source_media
        ))

    return {
        "candidate_id": candidate_id,
        "mapped_bio_uid": bio_uid,
        "similarity_score": similarity_score,
        "status": verification_status,
        "source_media": source_media
    }


def _extract_coords(data: Dict[str, Any]) -> Tuple[Optional[float], Optional[float]]:
    """Mengambil latitude dan longitude dari berbagai kemungkinan struktur JSON (Rombon & Reza)."""
    sources = [
        data.get("gps") if isinstance(data.get("gps"), dict) else {},
        data.get("spatial") if isinstance(data.get("spatial"), dict) else {},
        data,
        data.get("telemetry") if isinstance(data.get("telemetry"), dict) else {},
    ]
    lat = None
    lon = None
    for src in sources:
        if lat is None:
            for key in ("bunch_lat", "latitude", "lat", "tree_lat"):
                if src.get(key) is not None:
                    lat = float(src[key])
                    break
        if lon is None:
            for key in ("bunch_lon", "longitude", "lon", "lng", "tree_lon"):
                if src.get(key) is not None:
                    lon = float(src[key])
                    break
    return lat, lon


def map_ripeness(class_name: Optional[str]) -> str:
    """Konversi label kematangan YOLO/Reza menjadi standar (menerima UNKNOWN)."""
    if class_name is None or not str(class_name).strip():
        return "UNKNOWN"
    clean = str(class_name).strip()
    mapping = {
        "bunch_ripe": "MATANG (RIPE)",
        "bunch_unripe": "MENTAH (UNRIPE)",
        "bunch_underripe": "MENGKAL (UNDERRIPE)",
        "bunch_overripe": "TERLALU_MATANG (OVERRIPE)",
        "unknown": "UNKNOWN",
    }
    return mapping.get(clean.lower(), clean.upper())


def build_rombon_feature_vector(entry: Dict[str, Any]) -> List[float]:
    """
    Mengambil vektor fitur biometrik jika tersedia, atau signature spasial-fisik
    deterministik dari sensor Rombon agar Bio-UID langsung dapat dibentuk.
    """
    if entry.get("fingerprint"):
        return [float(x) for x in entry["fingerprint"]]
    if entry.get("biometric_features"):
        return [float(x) for x in entry["biometric_features"]]

    sp = entry.get("spatial", {}) if isinstance(entry.get("spatial"), dict) else {}
    bbox = entry.get("bbox", {}) if isinstance(entry.get("bbox"), dict) else {}
    return [
        round(float(sp.get("x_m", 0.0)), 4),
        round(float(sp.get("y_m", 0.0)), 4),
        round(float(sp.get("z_m", 0.0)), 4),
        round(float(sp.get("theta_deg", 0.0)), 4),
        round(float(bbox.get("confidence", 0.0)), 4),
    ]


def record_spatial_telemetry(
    payload: Dict[str, Any],
    db_path: Optional[str] = None,
    auto_generate_uid: bool = True,
) -> Dict[str, Any]:
    """
    Menyimpan data spasial dari modul drone Yustianas (Rombon).
    Jika koordinat GPS tersedia dan auto_generate_uid=True, otomatis mencetak
    Bio-UID & menyiapkan `haqi_payload` untuk dikirim real-time ke dashboard Haqi.
    """
    ensure_tables(db_path)

    sp = payload.get("spatial", {}) if isinstance(payload.get("spatial"), dict) else {}
    bbox = payload.get("bbox", {}) if isinstance(payload.get("bbox"), dict) else {}

    tree_id = str(sp.get("tree_id") or payload.get("tree_id") or "-")
    cartesian_id = str(
        sp.get("cartesian_id")
        or payload.get("cartesian_id")
        or payload.get("canopy_position")
        or "-"
    )
    lat, lon = _extract_coords(payload)

    with db_transaction(db_path) as (_, cursor):
        cursor.execute("""
        INSERT INTO spatial_telemetry (tree_id, cartesian_id, latitude, longitude, raw_payload)
        VALUES (?, ?, ?, ?, ?)
        """, (tree_id, cartesian_id, lat, lon, json.dumps(payload, ensure_ascii=False)))
        row_id = cursor.lastrowid

    result: Dict[str, Any] = {
        "status": "OK",
        "telemetry_id": row_id,
        "tree_id": tree_id,
        "cartesian_id": cartesian_id,
        "latitude": lat,
        "longitude": lon,
    }

    if auto_generate_uid and lat is not None and lon is not None:
        canopy = f"{tree_id}_{cartesian_id}" if tree_id != "-" and cartesian_id != "-" else cartesian_id
        track_id = bbox.get("track_id") or payload.get("track_id") or row_id
        local_id = str(payload.get("local_id") or f"{canopy}_T{track_id}")
        ripeness = map_ripeness(payload.get("ripeness") or bbox.get("class_name") or "UNKNOWN")
        features = build_rombon_feature_vector(payload)
        source_media = str(payload.get("source_media") or "telemetry_yustianas_rombon")

        bio_uid, is_new = register_new_passport(
            local_id=local_id,
            lat=float(lat),
            lon=float(lon),
            canopy_pos=canopy,
            fingerprint=features,
            ripeness=ripeness,
            source_media=source_media,
            db_path=db_path,
            match_by_canopy=True,
            explicit_status=payload.get("status"),
        )
        with db_transaction(db_path) as (_, cursor):
            cursor.execute(
                "SELECT local_id, latitude, longitude, canopy_position, ripeness, status, source_media "
                "FROM fruit_bunches WHERE bio_uid = ? LIMIT 1",
                (bio_uid,),
            )
            saved = cursor.fetchone()
        s_lid, s_lat, s_lon, s_canopy, s_ripeness, s_status, s_media = saved
        img_b64, resolved_media = resolve_photo_base64(s_lid, s_media, s_ripeness, payload.get("image_base64"))

        result["bio_uid"] = bio_uid
        result["local_id"] = s_lid
        result["passport_status"] = "PASSPORT_CREATED" if is_new else "MAINTENANCE_UPDATED"
        haqi_payload = {
            "bio_uid": bio_uid,
            "local_id": s_lid,
            "latitude": float(s_lat),
            "longitude": float(s_lon),
            "canopy_position": s_canopy,
            "ripeness": s_ripeness,
            "status": s_status,
            "source_media": resolved_media,
        }
        if img_b64:
            haqi_payload["image_base64"] = img_b64
        result["haqi_payload"] = haqi_payload

    return result


def get_latest_spatial(
    tree_id: Optional[str] = None,
    cartesian_id: Optional[str] = None,
    db_path: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Mengambil data spasial terbaru dari Rombon untuk difusikan dengan data Reza."""
    ensure_tables(db_path)
    with db_transaction(db_path) as (_, cursor):
        if tree_id and cartesian_id:
            cursor.execute(
                "SELECT tree_id, cartesian_id, latitude, longitude FROM spatial_telemetry "
                "WHERE tree_id = ? AND cartesian_id = ? ORDER BY id DESC LIMIT 1",
                (tree_id, cartesian_id),
            )
        elif tree_id:
            cursor.execute(
                "SELECT tree_id, cartesian_id, latitude, longitude FROM spatial_telemetry "
                "WHERE tree_id = ? ORDER BY id DESC LIMIT 1",
                (tree_id,),
            )
        else:
            cursor.execute(
                "SELECT tree_id, cartesian_id, latitude, longitude FROM spatial_telemetry "
                "ORDER BY id DESC LIMIT 1"
            )

        row = cursor.fetchone()

    if not row:
        return None
    return {
        "tree_id": row[0],
        "cartesian_id": row[1],
        "latitude": row[2],
        "longitude": row[3],
    }


def get_system_summary(db_path: Optional[str] = None) -> Dict[str, Any]:
    """Mengambil ringkasan seluruh data KTP Digital, telemetri Rombon, observasi Reza, & riwayat maintenance."""
    ensure_tables(db_path)
    with db_transaction(db_path) as (_, cursor):
        total_bunches = cursor.execute("SELECT COUNT(*) FROM fruit_bunches").fetchone()[0]
        total_spatial = cursor.execute("SELECT COUNT(*) FROM spatial_telemetry").fetchone()[0]
        total_obs = cursor.execute("SELECT COUNT(*) FROM fruit_observations").fetchone()[0]
        total_maint = cursor.execute("SELECT COUNT(*) FROM maintenance_history").fetchone()[0]
        ripeness_dist = dict(cursor.execute("SELECT ripeness, COUNT(*) FROM fruit_bunches GROUP BY ripeness").fetchall())
        status_dist = dict(cursor.execute("SELECT status, COUNT(*) FROM fruit_bunches GROUP BY status").fetchall())

        cursor.execute(
            "SELECT bio_uid, local_id, latitude, longitude, canopy_position, geohash, ripeness, status, source_media "
            "FROM fruit_bunches ORDER BY local_id ASC LIMIT 20"
        )
        bunches = [
            {
                "bio_uid": r[0],
                "local_id": r[1],
                "latitude": r[2],
                "longitude": r[3],
                "canopy_position": r[4],
                "tree_id": extract_tree_id(r[4]),
                "geohash": r[5] or encode_geohash(r[2], r[3], precision=9),
                "ripeness": r[6],
                "status": r[7],
                "source_media": r[8],
            }
            for r in cursor.fetchall()
        ]

        cursor.execute("SELECT id, tree_id, cartesian_id, latitude, longitude, received_at FROM spatial_telemetry ORDER BY id DESC LIMIT 10")
        spatials = [
            {
                "id": r[0],
                "tree_id": r[1],
                "cartesian_id": r[2],
                "latitude": r[3],
                "longitude": r[4],
                "received_at": r[5],
            }
            for r in cursor.fetchall()
        ]

        cursor.execute("SELECT id, bio_uid, candidate_id, similarity_score, verification_status, source_media, observed_at FROM fruit_observations ORDER BY id DESC LIMIT 10")
        observations = [
            {
                "id": r[0],
                "bio_uid": r[1],
                "candidate_id": r[2],
                "similarity_score": r[3],
                "verification_status": r[4],
                "source_media": r[5],
                "observed_at": r[6],
            }
            for r in cursor.fetchall()
        ]

        cursor.execute(
            "SELECT id, bio_uid, local_id, canopy_position, old_ripeness, new_ripeness, old_status, new_status, updated_at "
            "FROM maintenance_history ORDER BY id DESC LIMIT 15"
        )
        maint_logs = [
            {
                "id": r[0],
                "bio_uid": r[1],
                "local_id": r[2],
                "canopy_position": r[3],
                "old_ripeness": r[4],
                "new_ripeness": r[5],
                "old_status": r[6],
                "new_status": r[7],
                "updated_at": r[8],
            }
            for r in cursor.fetchall()
        ]

    return {
        "total_ktp_bio_uid": total_bunches,
        "total_telemetri_rombon": total_spatial,
        "total_observasi_reza": total_obs,
        "total_riwayat_maintenance": total_maint,
        "distribusi_kematangan": ripeness_dist,
        "distribusi_status": status_dist,
        "ktp_terbaru": bunches,
        "riwayat_maintenance_terbaru": maint_logs,
        "telemetri_rombon_terbaru": spatials,
        "observasi_reza_terbaru": observations,
    }


def process_entry(
    entry: Dict[str, Any],
    db_path: Optional[str] = None,
    ignore_canopy_template: bool = True,
    forced_sequence: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Memproses 1 entri data dari modul Reza:
    - Secara default (`ignore_canopy_template=True`), mengabaikan `tree_id`/`canopy_position`
      template statis dari loop Reza dan memprioritaskan pemetaan berdasarkan nomor urut
      `local_id` / nama file foto / antrean round-robin ke seluruh 86 Bio-UID tandan kebun.
    """
    mode = entry.get("mode", "").upper()
    local_id = _resolve_target_local_id(entry, forced_sequence=forced_sequence)

    # Parsing koordinat GPS hanya untuk fallback bila database masih kosong
    lat, lon = _extract_coords(entry)
    lat = float(lat) if lat is not None else 0.601038
    lon = float(lon) if lon is not None else 101.074535

    if ignore_canopy_template:
        canopy_pos = "POHON_UNKNOWN"
        match_by_canopy = False
    else:
        canopy_pos = entry.get("canopy_position") or "POHON_UNKNOWN"
        match_by_canopy = bool(entry.get("canopy_position") or entry.get("tree_id") or entry.get("cartesian_id"))

    raw_fp = entry.get("fingerprint") or entry.get("biometric_features")
    has_real_fp = bool(raw_fp)
    fingerprint = [float(x) for x in raw_fp] if raw_fp else [0.5, 0.5, 0.5, 0.5, 0.5]
    source_media = entry.get("source_media") or entry.get("filename") or "unknown_source"
    ripeness = map_ripeness(entry.get("ripeness") or "UNKNOWN")

    # Otomatis deteksi mode jika tidak dinyatakan eksplisit
    is_matching = (
        mode == "MATCHING" or 
        "match_info" in entry or 
        "candidate_id" in entry or 
        "similarity_score" in entry or
        "video" in str(source_media).lower()
    )

    if not is_matching:
        # A. Mode Registrasi / Update Maintenance Tandan Kebun
        bio_uid, is_new = register_new_passport(
            local_id=local_id,
            lat=lat,
            lon=lon,
            canopy_pos=canopy_pos,
            fingerprint=fingerprint,
            ripeness=ripeness,
            source_media=source_media,
            db_path=db_path,
            match_by_canopy=match_by_canopy,
            explicit_status=entry.get("status"),
            has_real_fingerprint=has_real_fp,
        )

        # Ambil koordinat GPS & Bio-UID asli tandan yang terkunci di DB + status/ripeness terbaru
        with db_transaction(db_path) as (_, cursor):
            cursor.execute(
                "SELECT local_id, latitude, longitude, canopy_position, ripeness, status, source_media, geohash "
                "FROM fruit_bunches WHERE bio_uid = ? LIMIT 1",
                (bio_uid,),
            )
            saved = cursor.fetchone()

        if saved:
            s_lid, s_lat, s_lon, s_canopy, s_ripeness, s_status, s_media, s_ghash = saved
        else:
            s_lid, s_lat, s_lon, s_canopy, s_ripeness, s_status, s_media = (
                local_id, lat, lon, canopy_pos, ripeness, derive_maintenance_status(ripeness, entry.get("status")), source_media
            )
            s_ghash = encode_geohash(float(s_lat), float(s_lon), precision=9)

        s_ghash = s_ghash or encode_geohash(float(s_lat), float(s_lon), precision=9)
        s_tree_id = extract_tree_id(s_canopy)

        # Simpan/ambil foto terbaru agar Haqi selalu menerima update foto + kematangan + status
        img_b64, resolved_media = resolve_photo_base64(
            local_id=s_lid,
            source_media=s_media,
            ripeness=s_ripeness,
            incoming_b64=entry.get("image_base64"),
        )
        if resolved_media and resolved_media != s_media:
            with db_transaction(db_path) as (_, cursor):
                cursor.execute("UPDATE fruit_bunches SET source_media = ? WHERE bio_uid = ?", (resolved_media, bio_uid))
            s_media = resolved_media

        haqi_payload = {
            "bio_uid": bio_uid,
            "local_id": s_lid,
            "tree_id": s_tree_id,
            "canopy_position": s_canopy,
            "geohash": s_ghash,
            "latitude": float(s_lat),
            "longitude": float(s_lon),
            "ripeness": s_ripeness,
            "status": s_status,
            "source_media": s_media,
        }
        if img_b64:
            haqi_payload["image_base64"] = img_b64
        if entry.get("image_url"):
            haqi_payload["image_url"] = entry["image_url"]

        return {
            "action": "REGISTER_PASSPORT" if is_new else "UPDATE_MAINTENANCE",
            "requested_id": local_id,
            "local_id": s_lid,
            "bio_uid": bio_uid,
            "tree_id": s_tree_id,
            "canopy_position": s_canopy,
            "geohash": s_ghash,
            "latitude": float(s_lat),
            "longitude": float(s_lon),
            "ripeness": s_ripeness,
            "maintenance_status": s_status,
            "status": "PASSPORT_CREATED" if is_new else "MAINTENANCE_UPDATED",
            "source_media": s_media,
            "haqi_payload": haqi_payload,
        }
    else:
        # B. Mode Pencocokan Video (Matching)
        match_info = entry.get("match_info", {})
        cand_id = match_info.get("candidate_id") or entry.get("candidate_id") or local_id
        score = match_info.get("similarity_score") or entry.get("similarity_score", 0.0)
        verif_status = "TERVERIFIKASI" if match_info.get("verified") else "BELUM_TERVERIFIKASI"

        res = record_observation(
            candidate_id=cand_id,
            similarity_score=score,
            source_media=source_media,
            verification_status=verif_status,
            local_id=local_id,
            db_path=db_path
        )
        return {
            "action": "RECORD_OBSERVATION",
            "detail": res
        }


def process_batch_entries(items: List[Dict[str, Any]], db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Memproses batch array JSON dari Reza. Jika seluruh elemen array memiliki ID statis/kosong
    yang sama (kesalahan umum loop pengirim), otomatis distribusikan urut 1..N ke seluruh tandan.
    """
    if not items:
        return []

    raw_ids = [
        str(it.get("local_id") or it.get("tbs_id") or it.get("passport_id") or it.get("bunch_id") or it.get("id") or "").strip()
        for it in items
    ]
    all_same_id = len(items) > 1 and len(set(raw_ids)) == 1

    results: List[Dict[str, Any]] = []
    for idx, item in enumerate(items, 1):
        seq = idx if all_same_id else None
        results.append(process_entry(item, db_path=db_path, ignore_canopy_template=True, forced_sequence=seq))
    return results


def import_json_file(file_path: str, db_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Membaca dan memproses file JSON kiriman Reza.
    Bisa berupa single object {} atau list of objects [{}, {}].
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File JSON tidak ditemukan: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        results = process_batch_entries(data, db_path=db_path)
    elif isinstance(data, dict):
        results = [process_entry(data, db_path=db_path)]
    else:
        raise ValueError("Format JSON harus berupa object {} atau array []")

    return {
        "source_file": file_path,
        "total_processed": len(results),
        "results": results
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        target = sys.argv[1]
        print(f"[*] Mengimpor data dari: {target}")
        laporan = import_json_file(target)
        print(json.dumps(laporan, indent=2))
    else:
        print("[*] Importer siap digunakan.")
        print("    Contoh pemanggilan: python -m core.importer path/to/reza_data.json")
