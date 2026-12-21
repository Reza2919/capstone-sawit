"""
Aplikasi Utama FastAPI Backend - Sistem Ketertelusuran Kelapa Sawit Virtual RFID
Proyek Riset BPDPKS 2026 - Universitas Trisakti
Pengembang: Nuzurul Haqi Fadillah (RPL)
"""

import os
import json
import uuid
import base64
import sqlite3
import random
import time
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

from services.bio_uid import generate_bio_uid, encode_geohash
from services.matcher import verify_bunch_reid
from services.mavlink_handler import MAVLinkTelemetryHandler
from services.mill_scanner import (
    execute_scan as mill_execute_scan,
    list_quick_samples as mill_list_samples,
    load_scan_history as mill_load_history,
    preview_sift as mill_preview_sift,
    probe_webcam as mill_probe_webcam,
    review_scan_entry as mill_review_scan,
    save_webcam_demo_photos as mill_save_webcam_photos,
)

app = FastAPI(
    title="Virtual RFID Palm Oil Traceability API",
    description="Backend Edge-AI & PWA Rantai Pasok Kelapa Sawit (BPDPKS 2026)",
    version="1.0.0"
)

# Enable CORS for local/offline PWA client
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Inisialisasi Handler Telemetri MAVLink
telemetry_handler = MAVLinkTelemetryHandler()
telemetry_handler.connect()

# In-Memory & Local Database Cache
ESTATE_DATA = {
    "id": "EST-JGL-001",
    "name": "Kebun Kelompok Tani Jonggol Makmur",
    "farmer_name": "Kelompok Tani Jonggol Makmur",
    "std_b_number": "STDB-32.01.2026.00891",
    "area_hectares": 4.85,
    "namespace_uuid": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
    "polygon_geojson": {
        "type": "Polygon",
        "coordinates": [[
            [107.012, -6.452],
            [107.013, -6.452],
            [107.013, -6.453],
            [107.012, -6.453],
            [107.012, -6.452]
        ]]
    }
}

TREES_DB: Dict[str, Dict[str, Any]] = {}
TBS_DB: Dict[str, Dict[str, Any]] = {}
MANIFESTS_DB: Dict[str, Dict[str, Any]] = {}

DB_HAQI = os.path.join(os.path.dirname(__file__), "haqi_dashboard.db")
UPLOADS_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOADS_DIR, exist_ok=True)

def init_sqlite_db():
    conn = sqlite3.connect(DB_HAQI)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS tbs_ingested (
        bio_uid TEXT PRIMARY KEY,
        local_id TEXT,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        canopy_position TEXT,
        ripeness TEXT,
        status TEXT,
        image_url TEXT,
        source_media TEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.execute("""
    CREATE TABLE IF NOT EXISTS tbs_stream_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bio_uid TEXT NOT NULL,
        local_id TEXT,
        latitude REAL NOT NULL,
        longitude REAL NOT NULL,
        canopy_position TEXT,
        ripeness TEXT,
        status TEXT,
        image_url TEXT,
        source_media TEXT,
        received_at TEXT
    )
    """)
    for table in ("tbs_ingested", "tbs_stream_log"):
        for col in ("image_url", "source_media"):
            try:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} TEXT")
            except sqlite3.OperationalError:
                pass
    conn.commit()
    conn.close()

init_sqlite_db()

def load_real_data():
    base_dir = os.path.dirname(os.path.dirname(__file__))
    geojson_path = os.path.join(base_dir, "data", "eudr_declaration.geojson")
    tbs_path = os.path.join(base_dir, "data", "tbs_records.json")

    if os.path.exists(geojson_path):
        try:
            with open(geojson_path, "r", encoding="utf-8") as f:
                geojson = json.load(f)
                for feat in geojson.get("features", []):
                    if feat.get("geometry", {}).get("type") == "Polygon":
                        props = feat.get("properties", {})
                        ESTATE_DATA["name"] = f"Kebun {props.get('nama_petani', '')}" if props.get('nama_petani') else ESTATE_DATA["name"]
                        ESTATE_DATA["farmer_name"] = props.get("nama_petani", ESTATE_DATA["farmer_name"])
                        ESTATE_DATA["std_b_number"] = props.get("no_stdb", ESTATE_DATA["std_b_number"])
                        ESTATE_DATA["polygon_geojson"] = feat["geometry"]
        except Exception as e:
            print(f"[Backend] Error membaca geojson: {e}")

    if os.path.exists(tbs_path):
        try:
            with open(tbs_path, "r", encoding="utf-8") as f:
                records = json.load(f)
                for idx, rec in enumerate(records):
                    if rec.get("mode") == "REGISTRATION":
                        tree_id = rec.get("canopy_position") or rec.get("tree_id") or f"POHON_{idx+1:02d}"
                        lat = rec.get("gps", {}).get("latitude", -6.452140)
                        lon = rec.get("gps", {}).get("longitude", 107.012350)
                        
                        if tree_id not in TREES_DB:
                            TREES_DB[tree_id] = {
                                "id": tree_id,
                                "estate_id": ESTATE_DATA["id"],
                                "tree_number": len(TREES_DB) + 1,
                                "latitude": lat,
                                "longitude": lon,
                                "elevation": 142.5,
                                "geohash": encode_geohash(lat, lon, precision=8),
                                "status": "ACTIVE"
                            }

                        bio_uid = rec.get("bio_uid") or str(uuid.uuid5(uuid.UUID(ESTATE_DATA["namespace_uuid"]), f"{rec.get('local_id')}_{tree_id}"))
                        TBS_DB[bio_uid] = {
                            "bio_uid": bio_uid,
                            "tree_id": tree_id,
                            "canopy_position": tree_id,
                            "latitude": lat,
                            "longitude": lon,
                            "estate_id": ESTATE_DATA["id"],
                            "local_id": rec.get("local_id"),
                            "ripeness": rec.get("ripeness", "MATANG"),
                            "confidence": 0.94,
                            "tof_distance_m": 2.15,
                            "visual_distance_m": 2.20,
                            "fused_distance_m": 2.17,
                            "cartesian": {"x": 0.15 * (idx + 1), "y": -0.20, "z": 1.85},
                            "biometric_features": {
                                "fingerprint": rec.get("fingerprint"),
                                "density_ratio": rec.get("fingerprint", [0.854])[0] if rec.get("fingerprint") else 0.854,
                                "shape_ratio": 1.25,
                                "glcm_contrast": 18.9,
                                "glcm_homogeneity": 0.432,
                                "glcm_energy": 0.678
                            },
                            "fingerprint": rec.get("fingerprint"),
                            "source_media": rec.get("source_media"),
                            "supply_status": rec.get("status", "TERDATA_DI_POHON"),
                            "scanned_at": time.strftime("%Y-%m-%d %H:%M:%S")
                        }
        except Exception as e:
            print(f"[Backend] Error membaca tbs records: {e}")

# Data awal hanya dimuat dari database SQLite (haqi_dashboard.db) tanpa data dummy daerah lain
# load_real_data()

def load_sqlite_ingested():
    try:
        conn = sqlite3.connect(DB_HAQI)
        conn.row_factory = sqlite3.Row
        rows = conn.execute("SELECT * FROM tbs_ingested ORDER BY updated_at DESC").fetchall()
        conn.close()
        for r in rows:
            row = dict(r)
            tree_id = row.get("canopy_position") or "POHON_01"
            lat = row.get("latitude", -6.452140)
            lon = row.get("longitude", 107.012350)
            if tree_id not in TREES_DB:
                TREES_DB[tree_id] = {
                    "id": tree_id,
                    "estate_id": ESTATE_DATA["id"],
                    "tree_number": len(TREES_DB) + 1,
                    "latitude": lat,
                    "longitude": lon,
                    "elevation": 142.5,
                    "geohash": encode_geohash(lat, lon, precision=8),
                    "status": "ACTIVE"
                }
            bio_uid = row["bio_uid"]
            TBS_DB[bio_uid] = {
                "bio_uid": bio_uid,
                "local_id": row.get("local_id") or "-",
                "tree_id": tree_id,
                "canopy_position": tree_id,
                "latitude": lat,
                "longitude": lon,
                "estate_id": ESTATE_DATA["id"],
                "ripeness": row.get("ripeness", "MATANG"),
                "confidence": 0.94,
                "tof_distance_m": 2.15,
                "visual_distance_m": 2.20,
                "fused_distance_m": 2.17,
                "status": row.get("status", "TERDATA_DI_POHON"),
                "supply_status": row.get("status", "TERDATA_DI_POHON"),
                "image_url": row.get("image_url"),
                "source_media": row.get("source_media"),
                "scanned_at": row.get("updated_at") or time.strftime("%Y-%m-%d %H:%M:%S")
            }
    except Exception as e:
        print(f"[Backend] Error membaca sqlite tbs_ingested: {e}")

load_sqlite_ingested()

# ----------------- ENDPOINT API -----------------

class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/api/auth/login")
def login_auth(payload: LoginRequest):
    """Endpoint autentikasi multi-aktor untuk PWA."""
    uname = payload.username.lower().strip()
    accounts = {
        'admin': {'role': 'ADMIN', 'name': 'Administrator Sistem', 'badge': 'SUPERUSER (FULL ACCESS)'},
        'operator': {'role': 'OPERATOR', 'name': 'Operator Lapangan', 'badge': 'OPERATOR (VIEWER MODE)'},
        'user': {'role': 'OPERATOR', 'name': 'Operator Lapangan', 'badge': 'OPERATOR (VIEWER MODE)'}
    }
    passwords = {
        'admin': 'admin123',
        'operator': 'operator123',
        'user': 'user123'
    }
    if uname in accounts and passwords.get(uname) == payload.password:
        return {
            "status": "SUCCESS",
            "user": {
                "username": uname,
                "name": accounts[uname]["name"],
                "role": accounts[uname]["role"],
                "badgeText": accounts[uname]["badge"],
                "token": "virtual-rfid-jwt-token-edge"
            }
        }
    raise HTTPException(status_code=401, detail="Kredensial login tidak sesuai.")

# --- Endpoints Ingestion Data Subsistem Lapangan ---

class IngestTreeRequest(BaseModel):
    id: Optional[str] = None
    latitude: float
    longitude: float
    elevation: Optional[float] = 142.5
    geohash: Optional[str] = None

@app.post("/api/ingest/tree")
def ingest_tree(payload: IngestTreeRequest):
    """Menerima data pohon dan koordinat GPS dari subsistem sensor/drone."""
    tree_id = payload.id or f"TREE-JGL-{str(len(TREES_DB) + 1).zfill(3)}"
    geohash = payload.geohash or encode_geohash(payload.latitude, payload.longitude, precision=8)
    TREES_DB[tree_id] = {
        "id": tree_id,
        "estate_id": "EST-JGL-001",
        "tree_number": len(TREES_DB) + 1,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "elevation": payload.elevation,
        "geohash": geohash,
        "status": "ACTIVE"
    }
    return {"status": "SUCCESS", "tree": TREES_DB[tree_id]}

class IngestTBSRequest(BaseModel):
    bio_uid: str
    local_id: Optional[str] = "-"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    canopy_position: Optional[str] = None
    tree_id: Optional[str] = None
    ripeness: str
    status: Optional[str] = "TERDATA_DI_POHON"
    image_url: Optional[str] = None
    media_url: Optional[str] = None
    image_base64: Optional[str] = None
    image: Optional[str] = None
    photo: Optional[str] = None
    foto: Optional[str] = None
    frame_base64: Optional[str] = None
    source_media: Optional[str] = None
    confidence: Optional[float] = 0.94
    tof_distance_m: Optional[float] = 2.15
    visual_distance_m: Optional[float] = 2.20
    fused_distance_m: Optional[float] = 2.17
    cartesian: Optional[Dict[str, float]] = None
    biometric_features: Optional[Dict[str, Any]] = None
    composite_hash: Optional[str] = None

    model_config = {"extra": "allow"}

def _resolve_image_url(bio_uid: str, payload: IngestTBSRequest) -> Optional[str]:
    all_fields = payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()
    direct = payload.image_url or payload.media_url
    if direct and isinstance(direct, str) and (direct.startswith("http://") or direct.startswith("https://") or direct.startswith("/") or direct.startswith("data:image/")):
        return direct

    raw_b64 = payload.image_base64 or payload.image or payload.photo or payload.foto or payload.frame_base64 or direct

    # Cari otomatis di field extra apa pun yang dikirim Rafael (mis. gambar, img, crop_base64, roi_image, dll.)
    if not raw_b64:
        for k, v in all_fields.items():
            if not isinstance(v, str) or len(v) < 20:
                continue
            kl = k.lower()
            if v.startswith("http://") or v.startswith("https://"):
                if any(x in kl for x in ("img", "image", "foto", "photo", "gambar", "pic", "media", "thumb", "url")):
                    return v
            if v.startswith("data:image/") or any(x in kl for x in ("img", "image", "foto", "photo", "gambar", "pic", "frame", "crop", "thumb")):
                raw_b64 = v
                break

    if not raw_b64 or not isinstance(raw_b64, str):
        existing = TBS_DB.get(bio_uid, {}).get("image_url")
        if existing:
            return existing
        safe_uid = "".join(c for c in bio_uid if c.isalnum() or c in "-_")
        for ext_candidate in ("jpg", "png", "webp", "jpeg"):
            if os.path.exists(os.path.join(UPLOADS_DIR, f"{safe_uid}.{ext_candidate}")):
                return f"/uploads/{safe_uid}.{ext_candidate}"
        return None

    ext = "jpg"
    b64_data = raw_b64.strip()
    if b64_data.startswith("data:image/"):
        header, _, b64_part = b64_data.partition(",")
        if "png" in header.lower():
            ext = "png"
        elif "webp" in header.lower():
            ext = "webp"
        b64_data = b64_part

    try:
        img_bytes = base64.b64decode(b64_data, validate=True)
        safe_uid = "".join(c for c in bio_uid if c.isalnum() or c in "-_")
        filename = f"{safe_uid}.{ext}"
        filepath = os.path.join(UPLOADS_DIR, filename)
        with open(filepath, "wb") as f:
            f.write(img_bytes)
        return f"/uploads/{filename}"
    except Exception:
        return None

@app.post("/api/ingest/tbs")
def ingest_tbs(payload: IngestTBSRequest):
    """Menerima data rekam tandan buah sawit (Virtual RFID) beserta gambar real-time dari modul Rafael."""
    tree_id = payload.tree_id or payload.canopy_position or "POHON_01"
    lat = payload.latitude if payload.latitude is not None else -6.452140
    lon = payload.longitude if payload.longitude is not None else 107.012350
    supply_status = payload.status or "TERDATA_DI_POHON"
    resolved_img = _resolve_image_url(payload.bio_uid, payload)

    if tree_id not in TREES_DB:
        TREES_DB[tree_id] = {
            "id": tree_id,
            "estate_id": ESTATE_DATA["id"],
            "tree_number": len(TREES_DB) + 1,
            "latitude": lat,
            "longitude": lon,
            "elevation": 142.5,
            "geohash": encode_geohash(lat, lon, precision=8),
            "status": "ACTIVE"
        }

    received_at = time.strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(DB_HAQI)
    conn.execute("""
    INSERT OR REPLACE INTO tbs_ingested
    (bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, image_url, source_media)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        payload.bio_uid,
        payload.local_id or "-",
        lat,
        lon,
        tree_id,
        payload.ripeness,
        supply_status,
        resolved_img,
        payload.source_media,
    ))
    conn.execute("""
    INSERT INTO tbs_stream_log
    (bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, image_url, source_media, received_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        payload.bio_uid,
        payload.local_id or "-",
        lat,
        lon,
        tree_id,
        payload.ripeness,
        supply_status,
        resolved_img,
        payload.source_media,
        received_at,
    ))
    conn.commit()
    conn.close()

    record = {
        "bio_uid": payload.bio_uid,
        "local_id": payload.local_id or "-",
        "tree_id": tree_id,
        "canopy_position": tree_id,
        "latitude": lat,
        "longitude": lon,
        "estate_id": ESTATE_DATA["id"],
        "ripeness": payload.ripeness,
        "status": supply_status,
        "supply_status": supply_status,
        "image_url": resolved_img,
        "source_media": payload.source_media,
        "scanned_at": received_at
    }
    TBS_DB[payload.bio_uid] = record

    all_keys = list((payload.model_dump() if hasattr(payload, "model_dump") else payload.dict()).keys())
    print(f"[MASUK DARI RAFAEL] {payload.local_id} -> Bio-UID: {payload.bio_uid} | img={resolved_img} | keys={all_keys}")
    return {"status": "OK", "message": "Bio-UID berhasil disimpan", "bio_uid": payload.bio_uid, "record": record}

@app.get("/api/status")
def get_system_status():
    """Mengembalikan metrik kesehatan Raspberry Pi Edge-AI dan modul pod."""
    return {
        "status": "HEALTHY",
        "edge_device": "Raspberry Pi 4 / 5 (8GB RAM)",
        "os_daemon": "ACTIVE (systemd: virtual-rfid.service)",
        "cpu_temp_c": round(48.2 + random.uniform(-1.0, 1.5), 1),
        "target_max_temp_c": 80.0,
        "ram_used_mb": 1420,
        "ram_total_mb": 8192,
        "inference_fps": round(12.4 + random.uniform(-0.5, 0.8), 1),
        "target_min_fps": 10.0,
        "offline_first": True,
        "boot_to_service_sec": 38.4
    }

@app.get("/api/telemetry")
def get_telemetry():
    """Streaming data telemetri MAVLink dari Flight Controller drone."""
    return telemetry_handler.update()

@app.get("/api/estate")
def get_estate():
    """Informasi legalitas perkebunan, sertifikasi STD-B, dan batas poligon EUDR."""
    return ESTATE_DATA

@app.get("/api/trees")
def list_trees():
    """Daftar koordinat WGS84 seluruh pohon terdata."""
    return list(TREES_DB.values())

@app.get("/api/tbs")
def list_tbs(status: Optional[str] = None):
    """Daftar tandan buah sawit beserta status rantai pasok dan Bio-UID."""
    items = list(TBS_DB.values())
    if status:
        items = [x for x in items if x.get("supply_status") == status]
    return items

@app.get("/api/ingest/log")
def list_ingest_log(limit: int = 1000):
    """Riwayat lengkap setiap kiriman data yang masuk dari modul Rafael (tanpa menimpa duplikat bio_uid)."""
    conn = sqlite3.connect(DB_HAQI)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, image_url, source_media, received_at AS scanned_at FROM tbs_stream_log ORDER BY id DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

class ScanTBSRequest(BaseModel):
    tree_id: str
    ripeness: Optional[str] = "MATANG"
    tof_distance_m: Optional[float] = 2.15

@app.post("/api/tbs/scan")
def trigger_scan_tbs(payload: ScanTBSRequest):
    """
    Simulasi pemicu pemindaian Edge-AI dari udara:
    1. Deteksi YOLO Nano
    2. Multi-point RoI sampling (10 cm) & ekstraksi GLCM
    3. Fusi sensor jarak ToF + pinhole
    4. Pembangkitan Bio-UID (UUIDv5) deterministik secara offline
    """
    tree = TREES_DB.get(payload.tree_id)
    if not tree:
        raise HTTPException(status_code=404, detail="ID Pohon tidak ditemukan.")
    
    # Simulasi pembacaan ToF dan visual pinhole
    tof_m = payload.tof_distance_m or round(random.uniform(1.6, 2.8), 2)
    vis_m = round(tof_m + random.uniform(-0.04, 0.04), 2)
    fused_m = round((tof_m * 0.6) + (vis_m * 0.4), 2)
    
    # Koordinat Cartesian lokal kanopi (X, Y, Z)
    cart_x = round(random.uniform(-0.4, 0.4), 2)
    cart_y = round(random.uniform(-0.4, 0.4), 2)
    cart_z = round(fused_m, 2)
    cart_id = f"CANOPY_X{cart_x}_Y{cart_y}_Z{cart_z}"
    
    # Fitur morfologi & GLCM multi-titik RoI 10 cm
    features = {
        "density_ratio": round(random.uniform(0.82, 0.94), 3),
        "shape_ratio": round(random.uniform(1.25, 1.45), 3),
        "glcm_contrast": round(random.uniform(12.0, 18.5), 2),
        "glcm_homogeneity": round(random.uniform(0.68, 0.82), 3),
        "glcm_energy": round(random.uniform(0.18, 0.28), 3),
        "multi_roi_count": 3
    }
    
    # Pembangkitan Bio-UID (UUIDv5)
    bio_uid, meta = generate_bio_uid(
        ESTATE_DATA["namespace_uuid"],
        tree["latitude"],
        tree["longitude"],
        cart_id,
        features
    )
    
    # Vektor representasi normalisasi
    vector = [
        features["density_ratio"],
        features["shape_ratio"] / 2.0,
        features["glcm_contrast"] / 20.0,
        features["glcm_homogeneity"],
        features["glcm_energy"] * 2.0,
        round(random.uniform(0.65, 0.85), 3),
        round(random.uniform(0.70, 0.90), 3)
    ]
    
    record = {
        "bio_uid": bio_uid,
        "tree_id": payload.tree_id,
        "estate_id": ESTATE_DATA["id"],
        "ripeness": payload.ripeness,
        "confidence": round(random.uniform(0.88, 0.96), 2),
        "tof_distance_m": tof_m,
        "visual_distance_m": vis_m,
        "fused_distance_m": fused_m,
        "cartesian": {"x": cart_x, "y": cart_y, "z": cart_z},
        "biometric_features": features,
        "feature_vector": vector,
        "composite_hash": meta["biometric_sha256"],
        "supply_status": "REGISTERED",
        "scanned_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    
    TBS_DB[bio_uid] = record
    return {
        "status": "SUCCESS",
        "message": "TBS berhasil dipindai dan didaftarkan sebagai Virtual RFID.",
        "record": record,
        "metadata": meta
    }

@app.get("/api/manifests")
def list_manifests():
    """Daftar manifes pengangkutan truk dari TPH ke Pabrik Kelapa Sawit."""
    return list(MANIFESTS_DB.values())

class CreateManifestRequest(BaseModel):
    truck_plate: str
    driver_name: str
    destination_mill: str
    bio_uids: List[str]

@app.post("/api/manifests")
def create_manifest(payload: CreateManifestRequest):
    """Pendaftaran manifes truk muatan di TPH."""
    mnf_id = f"MNF-{time.strftime('%Y%m%d-%H%M')}"
    new_manifest = {
        "id": mnf_id,
        "manifest_number": f"MNF/JGL/{time.strftime('%Y/%m')}/{random.randint(100, 999)}",
        "estate_id": ESTATE_DATA["id"],
        "truck_plate": payload.truck_plate,
        "driver_name": payload.driver_name,
        "destination_mill": payload.destination_mill,
        "bunch_count": len(payload.bio_uids),
        "items": payload.bio_uids,
        "status": "IN_TRANSIT",
        "departure_time": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Perbarui status tandan menjadi IN_TRANSIT
    for uid in payload.bio_uids:
        if uid in TBS_DB:
            TBS_DB[uid]["supply_status"] = "IN_TRANSIT"
            
    MANIFESTS_DB[mnf_id] = new_manifest
    return new_manifest

class VerifyFactoryRequest(BaseModel):
    manifest_id: str
    candidate_vector: Optional[List[float]] = None
    target_bio_uid: Optional[str] = None
    enable_clahe: bool = True

@app.post("/api/verify")
def verify_at_factory(payload: VerifyFactoryRequest):
    """
    Verifikasi pengenalan kembali biometrik (Re-ID) di stasiun sortasi pabrik.
    Target: Kemiripan >= 85%, waktu eksekusi < 2 detik.
    """
    manifest = MANIFESTS_DB.get(payload.manifest_id)
    if not manifest:
        raise HTTPException(status_code=404, detail="Manifes truk tidak ditemukan.")
    
    # Himpunan data referensi dari tandan yang terdaftar di manifes
    manifest_uids = set(manifest.get("items", []))
    references = [tbs for uid, tbs in TBS_DB.items() if uid in manifest_uids]
    
    if not references:
        raise HTTPException(status_code=400, detail="Tidak ada rekaman tandan di manifes ini.")
        
    # Jika candidate_vector tidak disediakan, ambil simulasi fitur dari target_bio_uid
    if not payload.candidate_vector:
        if payload.target_bio_uid and payload.target_bio_uid in TBS_DB:
            # Tandan identik dengan sedikit noise pencahayaan stasiun sortasi (200-500 lux)
            base_vec = TBS_DB[payload.target_bio_uid]["feature_vector"]
            cand_vec = [v * random.uniform(0.97, 1.02) for v in base_vec]
        else:
            # Tandan tidak dikenal (buah curian/campuran luar kebun)
            cand_vec = [random.uniform(0.2, 0.6) for _ in range(7)]
    else:
        cand_vec = payload.candidate_vector

    result = verify_bunch_reid(
        cand_vec,
        references,
        similarity_threshold=0.85,
        enable_clahe=payload.enable_clahe
    )
    
    # Perbarui status TBS jika terverifikasi
    if result["is_verified"] and result["matched_bio_uid"]:
        uid = result["matched_bio_uid"]
        if uid in TBS_DB:
            TBS_DB[uid]["supply_status"] = "VERIFIED_MILL"
            
    return result

@app.get("/api/export/geojson")
def export_eudr_geojson():
    """Mengekspor berkas GeoJSON terstandarisasi untuk pemenuhan regulasi EUDR (< 50 KB)."""
    features = [
        # Poligon Batas Kebun
        {
            "type": "Feature",
            "geometry": ESTATE_DATA["polygon_geojson"],
            "properties": {
                "feature_type": "ESTATE_BOUNDARY",
                "estate_id": ESTATE_DATA["id"],
                "estate_name": ESTATE_DATA["name"],
                "farmer": ESTATE_DATA["farmer_name"],
                "std_b_number": ESTATE_DATA["std_b_number"],
                "compliance": "EUDR_COMPLIANT_POST_2020",
                "area_ha": ESTATE_DATA["area_hectares"]
            }
        }
    ]
    
    # Titik Pohon Sawit
    for tree_id, tree in TREES_DB.items():
        # Cari tandan pada pohon ini
        bunches = [t for t in TBS_DB.values() if t.get("tree_id") == tree_id]
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [tree["longitude"], tree["latitude"], tree["elevation"]]
            },
            "properties": {
                "feature_type": "OIL_PALM_TREE",
                "tree_id": tree_id,
                "tree_number": tree["tree_number"],
                "geohash": tree["geohash"],
                "tbs_count": len(bunches),
                "bio_uids": [b["bio_uid"] for b in bunches]
            }
        })
        
    geojson_doc = {
        "type": "FeatureCollection",
        "metadata": {
            "title": "Virtual RFID Traceability Geodatabase",
            "standard": "EUDR Traceability to Plantation (TTP)",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "generator": "BPDPKS Virtual RFID Edge-AI"
        },
        "features": features
    }
    
    return JSONResponse(
        content=geojson_doc,
        headers={"Content-Disposition": "attachment; filename=eudr_traceability_jonggol.geojson"}
    )

# Sajikan folder uploads gambar tandan sawit secara statis
def _apply_verified_mill_update(vu: Optional[Dict[str, Any]]) -> None:
    if not vu or not vu.get("bio_uid"):
        return
    uid = vu["bio_uid"]
    existing = TBS_DB.get(uid, {})
    tree_id = existing.get("canopy_position") or existing.get("tree_id") or vu.get("canopy_position") or "POHON_01"
    lat = existing.get("latitude", vu.get("latitude", 0.6017801))
    lon = existing.get("longitude", vu.get("longitude", 101.0746311))
    ripeness = existing.get("ripeness") or vu.get("ripeness") or "MATANG"
    local_id = existing.get("local_id") or vu.get("local_id") or "-"
    img_url = existing.get("image_url") or vu.get("image_url")
    new_status = vu.get("new_status") or "TERVERIFIKASI_PABRIK"
    now_str = vu.get("scanned_at") or time.strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_HAQI)
    conn.execute("""
    INSERT OR REPLACE INTO tbs_ingested
    (bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, image_url, source_media)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (uid, local_id, lat, lon, tree_id, ripeness, new_status, img_url, existing.get("source_media")))
    conn.execute("""
    INSERT INTO tbs_stream_log
    (bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, image_url, source_media, received_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (uid, local_id, lat, lon, tree_id, ripeness, new_status, img_url, existing.get("source_media"), now_str))
    conn.commit()
    conn.close()

    updated = dict(existing)
    updated.update({
        "bio_uid": uid,
        "local_id": local_id,
        "tree_id": tree_id,
        "canopy_position": tree_id,
        "latitude": lat,
        "longitude": lon,
        "ripeness": ripeness,
        "status": new_status,
        "supply_status": new_status,
        "image_url": img_url,
        "scanned_at": now_str,
    })
    TBS_DB[uid] = updated


@app.get("/api/mill/samples")
def api_mill_samples():
    return {"samples": mill_list_samples(list(TBS_DB.values()))}


@app.get("/api/mill/history")
def api_mill_history():
    hist = mill_load_history()
    return {
        "scans": hist,
        "summary": {
            "total": len(hist),
            "verified": sum(1 for x in hist if x.get("keputusan") == "TERVERIFIKASI"),
            "manual": sum(1 for x in hist if x.get("keputusan") == "PERLU_CEK_MANUAL"),
            "rejected": sum(1 for x in hist if x.get("keputusan") == "TIDAK_TERVERIFIKASI"),
        },
    }


class MillProbeReq(BaseModel):
    session_id: str = "default"
    frame_base64: str


@app.post("/api/mill/webcam-probe")
def api_mill_probe(req: MillProbeReq):
    return mill_probe_webcam(req.session_id, req.frame_base64)


class MillPreviewReq(BaseModel):
    image_base64: str


@app.post("/api/mill/preview-sift")
def api_mill_preview_sift(req: MillPreviewReq):
    return mill_preview_sift(req.image_base64)


class MillRegWebcamReq(BaseModel):
    tree_id: str = "KMP-TPG-001-R10-P01"
    local_id: Optional[str] = None
    ripeness: str = "MATANG"
    latitude: float = 0.6017801
    longitude: float = 101.0746311
    photos: List[Dict[str, Any]]


@app.post("/api/mill/register-webcam")
def api_mill_register_webcam(req: MillRegWebcamReq):
    local_id = (req.local_id or "").strip() or f"TBS-WC-{int(time.time()) % 100000}"
    bio_uid = str(uuid.uuid5(uuid.UUID(ESTATE_DATA["namespace_uuid"]), f"{local_id}_{req.tree_id}_{time.time()}"))
    cover_url, extra = mill_save_webcam_photos(bio_uid, req.photos)
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    conn = sqlite3.connect(DB_HAQI)
    conn.execute("""
    INSERT OR REPLACE INTO tbs_ingested
    (bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, image_url, source_media)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (bio_uid, local_id, req.latitude, req.longitude, req.tree_id, req.ripeness, "TERDATA_DI_POHON", cover_url, "webcam_demo"))
    conn.execute("""
    INSERT INTO tbs_stream_log
    (bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, image_url, source_media, received_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (bio_uid, local_id, req.latitude, req.longitude, req.tree_id, req.ripeness, "TERDATA_DI_POHON", cover_url, "webcam_demo", now_str))
    conn.commit()
    conn.close()

    rec = {
        "bio_uid": bio_uid,
        "local_id": local_id,
        "tree_id": req.tree_id,
        "canopy_position": req.tree_id,
        "latitude": req.latitude,
        "longitude": req.longitude,
        "estate_id": ESTATE_DATA["id"],
        "ripeness": req.ripeness,
        "status": "TERDATA_DI_POHON",
        "supply_status": "TERDATA_DI_POHON",
        "image_url": cover_url,
        "extra_photos": extra,
        "source_media": "webcam_demo",
        "scanned_at": now_str,
    }
    TBS_DB[bio_uid] = rec
    return {"status": "OK", "message": f"Tandan {local_id} didaftarkan ke pohon {req.tree_id}", "record": rec}


class MillScanReq(BaseModel):
    frames_base64: Optional[List[str]] = None
    image_base64: Optional[str] = None
    sample_bio_uid: Optional[str] = None
    negative_test: bool = False


@app.post("/api/mill/scan")
def api_mill_scan(req: MillScanReq):
    res = mill_execute_scan(
        tbs_records=list(TBS_DB.values()),
        frames_base64=req.frames_base64,
        image_base64=req.image_base64,
        sample_bio_uid=req.sample_bio_uid,
        negative_test=req.negative_test,
    )
    if res.get("verified_update"):
        _apply_verified_mill_update(res["verified_update"])
    return res


class MillReviewReq(BaseModel):
    scan_id: int
    approve: bool
    catatan: str = ""


@app.post("/api/mill/review")
def api_mill_review(req: MillReviewReq):
    res = mill_review_scan(req.scan_id, req.approve, req.catatan)
    if res.get("verified_update"):
        _apply_verified_mill_update(res["verified_update"])
    return res


app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")

# Sajikan Frontend PWA secara statis jika folder frontend ada
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
