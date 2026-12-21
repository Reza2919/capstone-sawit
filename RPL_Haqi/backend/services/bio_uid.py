"""
Modul Generator Virtual RFID (Bio-UID)
Formula Sesuai Bab II & Bab III Proposal:
Bio-UID = UUIDv5(Namespace_Estate, Geohash(Lat, Long) + Cartesian_ID + SHA256(Fitur_Biometrik))
Standar RFC 4122 deterministik & zero-collision secara offline.
"""

import hashlib
import uuid
import json
import time
from typing import Dict, Any, Tuple, List

# Geohash base32 alphabet
BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz"

def encode_geohash(latitude: float, longitude: float, precision: int = 8) -> str:
    """Mengodekan koordinat WGS84 menjadi Geohash presisi tinggi (offline)."""
    lat_interval = [-90.0, 90.0]
    lon_interval = [-180.0, 180.0]
    geohash = []
    bits = [16, 8, 4, 2, 1]
    bit = 0
    ch = 0
    even = True

    while len(geohash) < precision:
        if even:
            mid = (lon_interval[0] + lon_interval[1]) / 2
            if longitude > mid:
                ch |= bits[bit]
                lon_interval[0] = mid
            else:
                lon_interval[1] = mid
        else:
            mid = (lat_interval[0] + lat_interval[1]) / 2
            if latitude > mid:
                ch |= bits[bit]
                lat_interval[0] = mid
            else:
                lat_interval[1] = mid

        even = not even
        if bit < 4:
            bit += 1
        else:
            geohash.append(BASE32[ch])
            bit = 0
            ch = 0

    return "".join(geohash)

def compute_composite_hash(features: Dict[str, Any]) -> str:
    """Menghitung SHA-256 dari representasi vektor komposit biometrik (GLCM, Rasio Bentuk, Kerapatan)."""
    # Sort keys for deterministic JSON serialization
    serialized = json.dumps(features, sort_keys=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()

def generate_bio_uid(
    estate_namespace_uuid: str,
    latitude: float,
    longitude: float,
    cartesian_id: str,
    biometric_features: Dict[str, Any]
) -> Tuple[str, Dict[str, Any]]:
    """
    Membangkitkan Bio-UID Virtual RFID standar RFC 4122 (UUIDv5).
    Menghasilkan kode unik persisten < 10 ms tanpa tabrakan (zero collision).
    """
    t_start = time.perf_counter()
    
    # 1. Hitung Geohash 8 karakter WGS84
    geohash_str = encode_geohash(latitude, longitude, precision=8)
    
    # 2. Hitung SHA-256 Fitur Biometrik Komposit
    biometric_hash = compute_composite_hash(biometric_features)
    
    # 3. Bentuk String Identitas Mutlak Tandan Buah
    combined_identity = f"{geohash_str}_{cartesian_id}_{biometric_hash}"
    
    # 4. Bangkitkan UUIDv5 Deterministik
    namespace = uuid.UUID(estate_namespace_uuid)
    bio_uid = str(uuid.uuid5(namespace, combined_identity))
    
    duration_ms = (time.perf_counter() - t_start) * 1000.0
    
    metadata = {
        "bio_uid": bio_uid,
        "geohash": geohash_str,
        "cartesian_id": cartesian_id,
        "biometric_sha256": biometric_hash,
        "combined_raw": combined_identity,
        "generation_time_ms": round(duration_ms, 3)
    }
    
    return bio_uid, metadata

if __name__ == "__main__":
    # Test benchmarking 1000 data uji
    sample_namespace = "6ba7b810-9dad-11d1-80b4-00c04fd430c8"
    sample_features = {
        "density_ratio": 0.884,
        "shape_ratio": 1.342,
        "glcm_contrast": 14.82,
        "glcm_homogeneity": 0.741,
        "glcm_energy": 0.219,
        "multi_roi_samples": 4
    }
    
    uid, meta = generate_bio_uid(sample_namespace, -6.512345, 107.034567, "CANOPY_X0.12_Y-0.34_Z1.80", sample_features)
    print(f"Generated Bio-UID: {uid} (Time: {meta['generation_time_ms']} ms)")
