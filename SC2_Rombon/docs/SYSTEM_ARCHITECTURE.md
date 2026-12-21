# 🏗️ Arsitektur Sistem: PalmTag Smart Vision & Ranging Pod

Dokumen ini menjelaskan arsitektur perangkat keras (*Hardware Architecture*) dan alur perangkat lunak (*Software Architecture*) dari **PalmTag Smart Vision & Ranging Pod**. Modul ini dirancang sebagai peranti cerdas tersemat (*embedded Edge-AI*) yang ringan, berbiaya rendah, dan *plug-and-play* pada bagian bawah wahana drone.

---

## 1. Arsitektur Perangkat Keras (Hardware Architecture)

Modul dirancang seringkas mungkin di dalam satu selongsong pelindung (*housing*) modular siap pakai berbahan ABS/Akrilik tahan cuaca tropis, dengan target bobot total $< 180\text{ gram}$.

```
┌────────────────────────────────────────────────────────────────────────┐
│               PALMTAG SMART VISION & RANGING POD                       │
│                                                                        │
│  ┌───────────────────────┐         ┌────────────────────────────────┐  │
│  │   Vision & Ranging    │         │      Edge Computing Unit       │  │
│  │                       │         │                                │  │
│  │  • Full HD Camera     │──CSI/USB│  • Raspberry Pi 4 / 5          │  │
│  │  • ToF Sensor VL53L1X │───I2C───│  • Edge-AI (YOLO Nano)         │  │
│  │    (Laser Ranging)    │         │  • SpatiaLite Embedded DB      │  │
│  └───────────────────────┘         │  • FastAPI Backend Server      │  │
│                                    │  • WiFi AP (Offline Hotspot)   │  │
│  ┌───────────────────────┐         └────────────────────────────────┘  │
│  │     Power & Telemetry │                         │                   │
│  │                       │                         │                   │
│  │  • UBEC 5V/3A StepDown│◄──Baterai Drone         │ UART Serial       │
│  │  • Anti-Vibration Mnt │                         ▼ (MAVLink)         │
│  └───────────────────────┘               ┌───────────────────┐         │
│                                          │ Flight Controller │         │
│                                          │  (Pixhawk / PX4)  │         │
│                                          └───────────────────┘         │
└────────────────────────────────────────────────────────────────────────┘
```

### A. Computing & Edge-AI Unit (Otak Modul)
* **Raspberry Pi 4 / 5:** Komputer papan tunggal (SBC) berdaya rendah yang menjalankan sistem operasi Linux embedded, inferensi model YOLO Nano (.tflite/.onnx), pemrosesan biometrik, server basis data spasial (SpatiaLite), dan pemancar WiFi Access Point mandiri.
* **Modul Step-Down UBEC 5V/3A:** Mengonversi tegangan dari baterai utama drone (3S/4S LiPo) menjadi catu daya 5V yang teregulasi stabil dan bebas gangguan interferensi.

### B. Vision & Ranging Unit (Mata dan Pengukur Jarak)
* **Kamera Optik Standar (Pi Camera v2 / USB Full HD):** Kamera sudut pandang lebar (*wide field-of-view*) yang menghadap ke depan/serong bawah untuk merekam citra kanopi dan tandan buah sawit.
* **Sensor Time-of-Flight (VL53L1X):** Sensor laser inframerah mini berbasis antarmuka I2C. Mengukur jarak fisik riil target pada rentang $1.5 - 3\text{ meter}$ dengan ketelitian orde milimeter, bekerja secara mandiri tanpa memerlukan koneksi internet (*offline ranging*).

### C. Antarmuka Telemetri Penerbangan
* **Koneksi Serial UART (MAVLink):** Pin GPIO TX/RX Raspberry Pi dihubungkan ke port telemetri Flight Controller (Pixhawk/PX4) untuk mengekstrak data navigasi wahana (GPS Latitude, Longitude, Altitude AGL, Heading, Pitch, Roll).

---

## 2. Diagram Alir Perangkat Lunak (Software Architecture Flow)

Proses komputasi di dalam Raspberry Pi berjalan secara asinkronus dan multi-threaded untuk memaksimalkan performa CPU:

```mermaid
flowchart TD
    classDef input fill:#e1f5fe,stroke:#0288d1;
    classDef process fill:#fff3e0,stroke:#ef6c00;
    classDef output fill:#e8f5e9,stroke:#2e7d32;
    classDef db fill:#eceff1,stroke:#455a64;

    Cam[Camera Feed Full HD]:::input --> YOLO(Edge-AI: YOLO Nano Detection & Ripeness):::process
    ToF[VL53L1X ToF Sensor]:::input --> DualRanging(Dual Ranging & Distance Verification):::process
    MAVLink[MAVLink Telemetry: GPS, AGL, Pitch/Yaw]:::input --> DualRanging

    YOLO -- "Ripe Bunch Detected" --> RoICrop(Standardized RoI Crop: 10cm Diameter):::process
    DualRanging -- "Distance Locked: 1.5 - 2.0 m" --> RoICrop

    RoICrop --> BioExtract(Feature Extractor: Density, Contour, GLCM):::process
    DualRanging --> SpatialPos(Spatial Positioning: GPS WGS84 + Cartesian X,Y,Z):::process

    BioExtract --> BioUID(UUIDv5 Generator: Geo-Bound Biometric Hash):::process
    SpatialPos --> BioUID

    YOLO --> MultiTask(Multitask Engine: Tree Re-ID, Nutrisi, Hama/Ganoderma):::process
    MultiTask --> EWS(Early Warning System Alerts):::process

    BioUID --> DB[(SpatiaLite / SQLite Local DB)]:::db
    SpatialPos --> DB
    EWS --> DB

    DB --> FastAPI[FastAPI REST API Server]:::process
    FastAPI --> Web[Offline Progressive Web App / PWA]:::output
    FastAPI --> QR[Digital Manifest QR Generator for Mill]:::output
```

---

## 3. Skema Antarmuka Sistem (External Interfaces)

1. **Antarmuka ke Flight Controller Drone (Autonomous / Assisted Navigation):**
   - Berkomunikasi dua arah via protokol serial MAVLink pada baudrate 57600/115200 bps.
   - Modul membaca pesan:
     - `GLOBAL_POSITION_INT`: Koordinat GPS WGS84 drone (Latitude, Longitude, Altitude).
     - `ATTITUDE`: Sudut orientasi wahana (*pitch, roll, yaw*).
     - `DISTANCE_SENSOR`: Data sensor jarak altimeter drone.
   - Modul mengirimkan pesan:
     - `STATUSTEXT`: Status inspeksi (`"SCANNING"`, `"BUNCH_IDENTIFIED"`, `"BIO_UID_GENERATED"`).
     - Menginstruksikan drone mempertahankan posisi melayang (*hover*) pada jarak aman $1.5 - 2\text{ meter}$ selama ekstraksi biometrik berlangsung (kurang dari $500\text{ ms}$).

2. **Antarmuka ke Petani & Mandor (Offline Progressive Web App):**
   - Modul memancarkan WiFi Access Point lokal mandiri (SSID: `PalmTag-Pod`, IP: `192.168.4.1`).
   - Petani/mandor menghubungkan smartphone ke WiFi tersebut dan membuka browser web (PWA).
   - Antarmuka menampilkan:
     - Peta sebaran pohon dengan tandan matang siap panen.
     - Indikator status kesehatan kanopi dan rekomendasi nutrisi per pohon.
     - Peringatan dini (*Early Warning System*) pohon terindikasi penyakit *Ganoderma* atau hama ulat api.
     - Fitur verifikasi biometrik tandan di TPH menggunakan kamera smartphone.

3. **Antarmuka ke Pabrik Kelapa Sawit (PKS Weighbridge & Sortasi):**
   - PWA mengenerate **Digital Manifest QR Code** yang dibawa supir truk.
   - Saat tiba di jembatan timbang PKS, pemindai QR PKS membaca data manifest:
     - Verifikasi data kepatuhan EUDR (ID Petani, STD-B, poligon GeoJSON lahan bebas deforestasi).
     - Verifikasi daftar Bio-UID tandan yang dimuat di truk.
     - Di stasiun sortasi, kamera sortasi pabrik mengambil foto sampel acak (spot-check) untuk mencocokkan kemiripan biometrik visual dengan Bio-UID manifest.
