# 📡 Kontrak Antarmuka & Panduan Integrasi Modul SC 2 (Dual Ranging & Spatial Positioning)

**Penanggung Jawab:** Yustianas Rombon (NIM 064002300015 — SC 2)  
**Proyek:** PalmTag Smart Vision & Ranging Pod  
**Repositori Modul:** `software/sc2_ranging/`

---

## 1. Ringkasan Eksekutif Hasil Pengembangan

Modul SC 2 telah selesai dibangun secara modular, dilengkapi dengan unit tests otomatis (`19 passed`), simulasi penerbangan *end-to-end*, dataset kebun contoh di **Kecamatan Tapung, Kabupaten Kampar, Riau** (259 pohon pola tanam segitiga 9 m), serta grafik evaluasi ilmiah siap pakai untuk laporan Capstone Design.

### Hasil Uji Benchmark (3 Kondisi Pencahayaan):
| Parameter Uji | Indoor / Lab | Kanopi Teduh (Shade) | Terik Matahari (Sun) | Keterangan |
| :--- | :---: | :---: | :---: | :--- |
| **MAE Jarak Fused (cm)** | **9.3 cm** | **9.6 cm** | **17.7 cm** | Memenuhi target akurasi (< 10 cm di kanopi teduh) |
| **RMSE Jarak Fused (cm)** | 14.1 cm | 13.8 cm | 21.7 cm | Filter Kalman 2-state mereduksi jitter drastis |
| **Ketersediaan Sensor ToF** | 65% | 54% | 3% | Di bawah terik matahari, otomatis *fallback* ke Pinhole |
| **Akurasi Tree Re-ID** | **100.0%** | **100.0%** | **100.0%** | Mencocokkan pohon di database tanpa salah |
| **Error Sudut Azimuth $\theta$** | 1.8° | 1.9° | 1.8° | Target tercapai (< 15°) |
| **Error Ketinggian Kanopi $Z$** | 8.6 cm | 8.7 cm | 10.1 cm | Akurasi tinggi vertikal |
| **Kesesuaian `cartesian_id`** | 82.8% | 82.8% | 87.5% | Sektor 8 arah mata angin (N, NE, E, ...) + Band Z 0.5 m |

---

## 2. Kontrak Antarmuka dengan Anggota Tim

```mermaid
flowchart TD
    subgraph RPL ["Haqi (RPL) - Telemetri Drone"]
        TEL["TelemetryFrame: lat, lon, alt_agl, heading"]
    end

    subgraph SC1 ["Reza (SC 1) - Deteksi YOLO"]
        YOLO["BBox: x1, y1, x2, y2, confidence, class"]
    end

    subgraph SC2 ["Yustianas (SC 2) - Dual Ranging & Spatial"]
        TOF["Sensor ToF VL53L1X"]
        RNG["Dual Ranging + 2-State Kalman"]
        SPAT["Spatial Mapper (WGS84 + Canopy)"]
        HOV["Hover Controller (1.5 - 2.5m)"]
    end

    subgraph RD1 ["Rafael (RD 1) - Database SpatiaLite"]
        DB["Bio-UID Generator: tree_id, cartesian_id, GPS"]
    end

    TEL --> SPAT
    YOLO --> RNG
    TOF --> RNG
    RNG --> SPAT
    RNG --> HOV
    HOV -->|Sinyal Hover Lock| RPL
    SPAT -->|SC2Output JSON| DB
```

### A. Untuk Reza (SC 1 — Deteksi YOLO)
Reza **TIDAK PERLU** memikirkan ToF atau GPS. Reza hanya perlu menghasilkan list objek `BBox` dengan resolusi kamera yang disepakati (`1640 x 1232` pada kamera Pi V2 binning 2x2).

**Format Input yang Diterima Modul SC 2:**
```python
from palmtag_ranging.interfaces import BBox

# Contoh format output dari YOLO milik Reza:
bboxes = [
    BBox(
        x1=720.0, y1=510.0, x2=920.0, y2=750.0,  # koordinat piksel
        confidence=0.92,
        class_name="bunch_ripe",
        track_id=1  # opsional, id pelacakan objek
    )
]
```

**Cara Integrasi Model YOLO Reza saat Jadi:**
Bungkus model Reza ke subclass `BunchDetector` di `palmtag_ranging/detector/detector.py`:
```python
from palmtag_ranging.detector.detector import BunchDetector
from palmtag_ranging.interfaces import BBox

class RezaYoloDetector(BunchDetector):
    def __init__(self, weights_path="best_yolo_nano.onnx"):
        # Load model Reza (.onnx / .tflite untuk Raspberry Pi)
        pass

    def detect(self, frame, timestamp=None) -> list[BBox]:
        # Inference frame -> return list[BBox]
        return [BBox(x1, y1, x2, y2, conf, cls_name) for ...]
```

---

### B. Untuk Rafael (RD 1 — Virtual RFID & Geodatabase)
Modul SC 2 menghasilkan objek `SC2Output` (atau file JSON) yang langsung dapat dimasukkan Rafael ke tabel basis data spasial SpatiaLite (`trees` dan `bio_bunches`).

**Format Data yang Diterima Rafael (`out.to_dict()`):**
```json
{
  "timestamp": 1729160000.12,
  "hover_state": "HOVER_LOCK",
  "ranging": {
    "distance_m": 2.04,
    "sigma_m": 0.05,
    "source": "FUSED",
    "tof_m": 2.03,
    "visual_m": 2.06,
    "tof_weight": 0.65
  },
  "spatial": {
    "tree_id": "KMP-TPG-001-R02-P01",
    "tree_lat": 0.6010557,
    "tree_lon": 101.0745711,
    "tree_match_dist_m": 0.42,
    "bunch_lat": 0.6010512,
    "bunch_lon": 101.0745680,
    "bunch_height_m": 3.52,
    "theta_deg": 46.2,
    "radius_m": 0.80,
    "sector": "NE",
    "cartesian_id": "NE-Z3.5"
  }
}
```
* **Kaitan ke Formula Bio-UID Rafael:**  
  Rafael membangkitkan `Bio-UID = UUIDv5(NAMESPACE, f"{geohash}:{cartesian_id}:{feat_hash}")`.  
  Nilai `cartesian_id` (misal `"NE-Z3.5"`) dari modul SC 2 menjamin bahwa jika pada satu pohon terdapat 4 tandan pada arah atau ketinggian berbeda, masing-masing memiliki Virtual RFID yang unik dan tidak akan saling bertabrakan!

---

### C. Untuk Haqi (RPL — Antarmuka MAVLink & PWA)
* **Status Hover Drone:**  
  Modul SC 2 mengeluarkan nilai enum `HoverState`:
  - `TOO_FAR` : Drone berada di luar jarak aman (> 2.5 m). Rekomendasi: maju perlahan.
  - `TOO_CLOSE`: Drone terlalu dekat (< 1.5 m). Rekomendasi: mundur perlahan demi keselamatan baling-baling.
  - `IN_RANGE` : Drone masuk jarak aman (1.5–2.5 m), menunggu kestabilan 1 detik.
  - `HOVER_LOCK`: Jarak stabil selama $\ge 1.0\text{ detik}$ dengan $\sigma < 0.15\text{ m}$. Modul memicu sinyal untuk mengambil foto biometrik beresolusi tinggi bagi SC 1 dan memberi tahu drone untuk lanjut ke pohon berikutnya setelah selesai.
* **Koreksi Jarak (`correction_m`):**  
  Modul SC 2 menyediakan offset jarak ke titik tengah zona aman (2.0 m) sehingga Flight Controller dapat melakukan penyesuaian posisi otomatis.

---

## 3. Panduan Penggunaan untuk Yustianas (SC 2)

### A. Menjalankan Simulasi di Laptop Sekarang
Masuk ke folder `software/sc2_ranging`:
```powershell
# 1. Jalankan unit test untuk memastikan semua fungsi matematis 100% valid:
python -m pytest tests/

# 2. Jalankan simulasi penerbangan interaktif 10 detik di layar:
python main.py --duration 10 --ambient shade

# 3. Jalankan suite benchmark lengkap (indoor, shade, sun):
python tools/run_benchmarks.py --trees 15

# 4. Perbarui grafik laporan ilmiah (disimpan di experiments/results/):
python tools/plot_results.py
```

### B. Cara Mengganti dengan Koordinat Kebun Asli
Jika nanti Anda sudah memiliki titik koordinat batas kebun asli Anda:
1. Simpan polygon batas kebun dalam format GeoJSON (misal dibuat dari [geojson.io](https://geojson.io)).
2. Jalankan tool generator pola tanam:
   ```powershell
   python tools/generate_sample_plantation.py --polygon path/ke/kebun_asli.geojson --plot-id KEBUN-01 --out data/kebun_asli.geojson
   ```
3. Ubah nama file di `config/default.yaml`:
   ```yaml
   plantation:
     geojson: data/kebun_asli.geojson
   ```
Algoritma akan langsung beroperasi dengan kebun asli Anda tanpa ada kode yang perlu diubah.

### C. Cara Migrasi ke Raspberry Pi 5 saat Hardware Tiba
1. Pasang sensor **VL53L1X** ke pin I2C Raspberry Pi (SDA = GPIO2, SCL = GPIO3, 3.3V, GND).
2. Pasang kamera **Raspberry Pi Camera V2** ke port CSI (CAM).
3. Sambungkan kabel UART Flight Controller (Telem 2) ke pin UART GPIO 14 (TX) & 15 (RX).
4. Di terminal Raspberry Pi:
   ```bash
   pip install smbus2 vl53l1x pymavlink opencv-python pyyaml pyproj
   ```
5. Di `config/default.yaml`, ubah satu baris saja:
   ```yaml
   mode: hardware
   ```
6. Jalankan program:
   ```bash
   python main.py --mode hardware
   ```
Semua pipeline deteksi jarak, filter Kalman, dan pemetaan koordinat akan langsung membaca data sensor fisik secara *real-time*.
