# 🧠 Logika Komputasi Modul (Payload Logic)

Semua algoritma dan logika komputasi ini berjalan secara lokal *offline* di dalam perangkat **Raspberry Pi 4 / 5** yang tertanam di dalam Modul Smart Vision & Ranging Pod. Logika ini diimplementasikan utamanya menggunakan bahasa pemrograman **Python 3**.

---

## 1. Pemrosesan Citra & Ekstraksi Biometrik (SC 1 — Muhammad Reza Sugiarto)

Model deteksi dan ekstraksi fitur dioptimasi agar mampu berjalan secara *real-time* di CPU Raspberry Pi tanpa GPU diskrit.

### A. Deteksi Kematangan & Normalisasi RoI
* **Model AI:** YOLOv8-Nano / YOLO11-Nano terkuantisasi INT8 (`.tflite` / `.onnx`).
* **Kelas:** `bunch_ripe` (matang), `bunch_underripe` (mentah), `bunch_overripe` (lewat matang).
* Begitu terdeteksi `bunch_ripe` dengan *confidence* $> 0.75$, sistem memotong area *Region of Interest* (RoI) berdiameter terstandarisasi $10\text{ cm}$ dan dinormalisasi ke ukuran $256 \times 256\text{ piksel}$.

### B. Algoritma Ekstraksi Ciri Biometrik Alamiah
```python
import cv2
import numpy as np
from skimage.feature import graycomatrix, graycoprops

def extract_biometric_features(normalized_roi):
    """
    Mengekstrak vektor ciri biometrik tandan sawit:
    1. Kerapatan brondolan (Fruitlet Packing Density)
    2. Morfologi kontur (Aspect Ratio & Circularity)
    3. Tekstur permukaan eksokarp (GLCM Contrast & Homogeneity)
    4. Gradien warna kematangan (CIE-LAB L*, a*, b*)
    """
    # 1. Analisis Warna CIE-LAB
    lab_img = cv2.cvtColor(normalized_roi, cv2.COLOR_BGR2LAB)
    mean_L, mean_a, mean_b = cv2.mean(lab_img)[:3]
    
    # 2. Analisis Tekstur GLCM (Gray-Level Co-occurrence Matrix)
    gray = cv2.cvtColor(normalized_roi, cv2.COLOR_BGR2GRAY)
    glcm = graycomatrix(gray, distances=[1], angles=[0, np.pi/4, np.pi/2], levels=256, symmetric=True, normed=True)
    contrast = graycoprops(glcm, 'contrast').mean()
    homogeneity = graycoprops(glcm, 'homogeneity').mean()
    energy = graycoprops(glcm, 'energy').mean()
    
    # 3. Kerapatan Brondolan (Segmentasi Kontur Lokal)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    fruitlet_count = len([c for c in contours if cv2.contourArea(c) > 50])
    
    # 4. Pembentukan Vektor Fitur Biometrik
    feature_vector = np.array([
        fruitlet_count, contrast, homogeneity, energy, mean_L, mean_a, mean_b
    ], dtype=np.float32)
    
    return feature_vector
```

---

## 2. Estimasi Jarak Ganda & Pemetaan Spasial (SC 2 — Yustianas Rombon)

Untuk memastikan akurasi posisi tandan pada tajuk pohon, modul menggabungkan estimasi jarak *offline* dan data telemetri *online*.

### A. Logika Estimasi Jarak Ganda (Dual Ranging)
```python
def estimate_target_distance(tof_sensor, bbox_width, focal_length_px=600, real_bunch_width_m=0.30):
    """
    Menggabungkan pembacaan sensor ToF fisik (offline) dan estimasi skala visual pinhole.
    """
    # 1. Jarak Offline via Sensor ToF VL53L1X (dalam meter)
    dist_tof_m = tof_sensor.read_distance_mm() / 1000.0
    
    # 2. Jarak Visual via Model Lubang Jarum (Pinhole Camera)
    dist_visual_m = (focal_length_px * real_bunch_width_m) / max(bbox_width, 1)
    
    # 3. Sensor Fusion (Weighted Average)
    if 1.0 <= dist_tof_m <= 3.5:
        final_distance = (0.7 * dist_tof_m) + (0.3 * dist_visual_m)
    else:
        final_distance = dist_visual_m # Fallback jika ToF out-of-range
        
    return final_distance
```

### B. Pencatatan Koordinat Ganda: GPS WGS84 & Cartesian Lokal $(X, Y, Z)$
* **Global GPS (WGS84):** Diekstrak dari telemetri MAVLink wahana (`drone_lat, drone_lon`). Ditransformasikan menjadi estimasi koordinat pohon berdasarkan *heading* drone ($\psi$) dan jarak target ($d$):
  $$\text{tree\_lat} = \text{drone\_lat} + \frac{d \cdot \cos(\psi)}{R_{\text{earth}}}, \quad \text{tree\_lon} = \text{drone\_lon} + \frac{d \cdot \sin(\psi)}{R_{\text{earth}} \cdot \cos(\text{drone\_lat})}$$
* **Cartesian Lokal $(X, Y, Z)$ Kanopi:** Memetakan posisi tandan pada lingkar tajuk $360^\circ$ pohon:
  $$x_{\text{canopy}} = r \cdot \cos(\theta), \quad y_{\text{canopy}} = r \cdot \sin(\theta), \quad z_{\text{canopy}} = h_{\text{bunch}}$$
  di mana $\theta$ adalah sudut azimuth tandan terhadap pusat batang dan $z$ adalah estimasi ketinggian pelepah.

---

## 3. Mesin Virtual RFID & Geodatabase (RD 1 — Rafael Gala Herlambang)

### A. Pembangkitan Bio-UID (UUIDv5 Kriptografis)
```python
import uuid
import hashlib
import pygeohash as pgh

NAMESPACE_PALMTAG = uuid.UUID('6ba7b810-9dad-11d1-80b4-00c04fd430c8')

def generate_bio_uid(tree_lat, tree_lon, cartesian_id, feature_vector):
    """
    Membangkitkan Virtual RFID (Bio-UID) berbasis UUIDv5 yang mengikat
    geospasial pohon, orientasi kanopi, dan vektor ciri biometrik.
    """
    geohash_str = pgh.encode(tree_lat, tree_lon, precision=9)
    feat_bytes = feature_vector.tobytes()
    feat_hash = hashlib.sha256(feat_bytes).hexdigest()[:16]
    
    unique_string = f"{geohash_str}:{cartesian_id}:{feat_hash}"
    bio_uid = str(uuid.uuid5(NAMESPACE_PALMTAG, unique_string))
    
    return bio_uid
```

### B. Skema Basis Data Spasial Lokal (SQLite / SpatiaLite)
```sql
CREATE TABLE IF NOT EXISTS trees (
    tree_id TEXT PRIMARY KEY,
    farmer_id TEXT NOT NULL,
    block_id TEXT NOT NULL,
    gps_lat REAL NOT NULL,
    gps_lon REAL NOT NULL,
    canopy_signature TEXT,
    health_status TEXT DEFAULT 'HEALTHY',
    geom POINT
);

CREATE TABLE IF NOT EXISTS bio_bunches (
    bio_uid TEXT PRIMARY KEY,
    tree_id TEXT REFERENCES trees(tree_id),
    cartesian_pos TEXT NOT NULL,
    biometric_features BLOB NOT NULL,
    ripeness TEXT NOT NULL,
    estimated_weight_kg REAL,
    status TEXT DEFAULT 'READY_TO_HARVEST',
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    harvested_at TIMESTAMP NULL
);

CREATE TABLE IF NOT EXISTS ews_alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    tree_id TEXT REFERENCES trees(tree_id),
    alert_type TEXT NOT NULL, -- 'CHLOROSIS', 'GANODERMA_SUSPECT', 'PEST_OUTBREAK'
    severity TEXT NOT NULL,   -- 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---



Setiap kali frame citra kanopi diproses:
1. **Tree Re-Identification:** Sistem mencari pohon terdekat dalam radius $3\text{ meter}$ dari koordinat GPS saat ini. Jika cocok dengan profil kanopi sebelumnya $\rightarrow$ pohon yang sama diidentifikasi (`tree_id` persisten).
2. **Evaluasi Kesehatan Kanopi:** Mengukur rasio pelepah klorosis (*yellowing index*). Jika $> 25\%$ pelepah menguning $\rightarrow$ pemicu alert rekomendasi nutrisi Nitrogen/Kalium.
3. **Prediksi Ganoderma & Ulat Api:** Jika terdeteksi pola pelepah terkulai menyerupai rok (*skirt pattern*) $\rightarrow$ pemicu peringatan `GANODERMA_SUSPECT` dan pencatatan vektor koordinat ke model penyebaran spasial.

---

## 5. Antarmuka Petani & Verifikasi TPH (RPL 1 — Nuzurul Haqi Fadillah)

1. **Aplikasi Offline PWA:** Berjalan di browser smartphone petani melalui hotspot lokal WiFi Raspberry Pi (`192.168.4.1`).
2. **Fitur Verifikasi Panen di TPH:**
   - Mandor memotret tandan sawit di Tempat Pengumpulan Hasil (TPH) menggunakan kamera HP.
   - PWA mengekstrak vektor fitur $\mathbf{F}_{\text{tph}}$ dan menghitung *Cosine Similarity* terhadap $\mathbf{F}_{\text{tree}}$ di database:
     $$\text{Similarity} = \frac{\mathbf{F}_{\text{tph}} \cdot \mathbf{F}_{\text{tree}}}{\|\mathbf{F}_{\text{tph}}\| \|\mathbf{F}_{\text{tree}}\|}$$
   - Jika $\text{Similarity} \ge 0.85$ $\rightarrow$ Status berubah menjadi `HARVEST_VERIFIED`.
3. **Penerbitan Digital Manifest QR Code:** Membundel seluruh Bio-UID tandan di dalam truk untuk diverifikasi oleh petugas jembatan timbang Pabrik Kelapa Sawit (PKS).
