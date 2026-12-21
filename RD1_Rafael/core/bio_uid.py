"""
Modul Generator Virtual RFID (Bio-UID)
Menghasilkan identitas unik deterministik untuk setiap Tandan Buah Sawit (TBS)
menggunakan standar UUIDv5 berbasis Namespace perkebunan.
"""

import uuid
import hashlib
from typing import List, Tuple

# Namespace unik perkebunan resmi
ESTATE_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_DNS, "sawit.trisakti.ac.id")

def generate_bio_uid(
    latitude: float,
    longitude: float,
    canopy_position: str,
    biometric_features: List[float]
) -> Tuple[str, str]:
    """
    Membangkitkan Virtual RFID (Bio-UID) secara deterministik.
    
    Args:
        latitude: Koordinat lintang pohon/TBS (GPS RTK)
        longitude: Koordinat bujur pohon/TBS (GPS RTK)
        canopy_position: Posisi tandan pada kanopi pohon (misal: 'POHON_01_UTARA')
        biometric_features: 5 fitur tekstur GLCM & kerapatan dari Computer Vision Reza
        
    Returns:
        Tuple (bio_uid: str, raw_payload: str)
    """
    # 1. Ringkas fitur biometrik panjang jadi hash SHA-256 (64 karakter)
    feat_str = str(biometric_features)
    fingerprint_hash = hashlib.sha256(feat_str.encode("utf-8")).hexdigest()
    
    # 2. Rangkai identitas spasial & fisik jadi string payload
    # Format: LAT,LON | POSISI_KANOPI | HASH_BIOMETRIK
    raw_payload = f"{latitude:.6f},{longitude:.6f}|{canopy_position}|{fingerprint_hash}"
    
    # 3. Cetak UUIDv5 resmi
    bio_uid = str(uuid.uuid5(ESTATE_NAMESPACE, raw_payload))
    
    return bio_uid, raw_payload


if __name__ == "__main__":
    # Test Mandiri
    uid, payload = generate_bio_uid(-6.452140, 107.012350, "POHON_01_UTARA", [0.854, 0.123, 0.945, 0.432, 0.678])
    print(f"[TEST BIO-UID] ID: {uid}")
    print(f"[TEST PAYLOAD] Payload: {payload}")
