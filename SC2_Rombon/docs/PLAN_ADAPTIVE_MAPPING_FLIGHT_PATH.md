# 🗺️ Plan Pengembangan: Adaptive Plantation Auto-Mapping & Autonomous Flight Path Planner (SC 2)

> **Penanggung Jawab:** Yustianas Rombon (NIM 064002300015 — Ketua & Divisi Sistem Cerdas 2 / SC 2)  
> **Modul Target:** `software/sc2_ranging/palmtag_ranging/planner/`  
> **Tujuan:** Mengubah modul SC 2 dari sistem yang hanya **mengolah data secara reaktif** menjadi sistem yang mampu **memetakan kebun baru secara otomatis (*Auto-Mapping*)** dan **menghasilkan alur terbang drone (*Autonomous Flight Path*)** yang langsung menyesuaikan saat berpindah ke kebun baru.

---

## 1. Evaluasi Sistem Saat Ini: Mengelola Data vs. Menghasilkan Data

### Kondisi Program SC 2 Saat Ini
Saat ini, modul `software/sc2_ranging/` berada di posisi **pengolah & penghasil data turunan (*reactive data processor*)**:
* **Input yang dibutuhkan:** `BBox` (Reza/SC 1) + `ToF` + `Telemetri MAVLink` (Haqi/RPL) + file peta kebun `sample_plantation.geojson` yang dibuat manual sebelumnya.
* **Data yang dihasilkan saat ini:** Paket JSON `SC2Output` (jarak fusi Kalman, `tree_id`, GPS tandan `bunch_lat/lon`, dan `cartesian_id` seperti `NE-Z3.5`) serta log eksperimen CSV/JSON.
* **Keterbatasan saat pindah ke kebun baru:**
  1. Jika pindah ke kebun baru, pengguna masih harus mengatur sudut arah baris (`--row-bearing`) secara manual di `generate_sample_plantation.py`.
  2. Jika kebun baru belum memiliki peta koordinat tiap pohon (hanya ada batas lahan poligon, atau bahkan belum ada sama sekali), drone belum punya mekanisme **pemetaan otomatis (*Auto-Mapping*)**.
  3. Sistem **belum menghasilkan data rute/alur terbang drone** (*waypoints*) yang bisa langsung dijalankan oleh *Flight Controller* drone untuk menyusuri kebun baru.

### Nilai Tambah dengan Fitur Baru Ini
Dengan menambahkan modul **Adaptive Mapping & Flight Path Planner**, program SC 2 Anda akan secara aktif **menghasilkan 3 produk data nyata** setiap kali tim berpindah ke kebun baru:
1. **`mapped_plantation.geojson`** — Peta batas poligon EUDR + inventaris titik pohon hasil pemetaan otomatis (*auto-aligned grid* atau *online tree discovery*).
2. **`mission_sortie_N.waypoints` & `.plan`** — File misi alur terbang drone standar MAVLink/QGroundControl siap unggah ke *Flight Controller*.
3. **`flight_path_preview.geojson` & Visualisasi Peta** — Data rute alur drone + estimasi jarak tempuh, durasi terbang, dan kebutuhan baterai untuk ditampilkan di aplikasi web PWA (Haqi/RPL).

---

## 2. Arsitektur Alur Kerja Saat Pindah ke Kebun Baru

```mermaid
flowchart TD
    IN["📍 Input Kebun Baru<br/>(Cukup Poligon Batas Lahan GeoJSON / KML dari HP)"]

    subgraph PHASE1 ["TAHAP 1: Adaptive Plantation Auto-Mapping"]
        A1["1. Auto-Orientation (Rotating Calipers / PCA)<br/>Deteksi arah baris tanam terpanjang secara otomatis"]
        A2["2A. Mode Poligon-Only:<br/>Auto-Generate Grid Segitiga 9m + ID Pohon"]
        A3["2B. Mode Online Survey (Jika Kebun Belum Terpetakan):<br/>Clustering Titik Pohon Riil (Spatial DBSCAN) dari Terbang Survei"]
        A1 --> A2
        A1 --> A3
    end

    subgraph PHASE2 ["TAHAP 2: Autonomous Flight Path Planning"]
        B1["3. Pemilihan Mode Rute Terbang:<br/>• Survey Path (Boustrophedon di atas kanopi 20 m)<br/>• Inspection Path (Lorong antar-baris / Standoff 2.0 m)"]
        B2["4. Optimasi Urutan Jalur (Snake / Row-Corridor)<br/>Meminimalkan belokan tajam & panjang lintasan"]
        B3["5. Geofence Check & Battery Mission Splitter<br/>Pecah otomatis jadi Sortie 1, 2, ... + Home/RTL"]
        B1 --> B2 --> B3
    end

    subgraph PHASE3 ["TAHAP 3: Output Data & Integrasi Tim"]
        C1["📄 mapped_plantation.geojson<br/>(Database Pohon -> SC 2 & RD 1 Rafael)"]
        C2["✈️ mission_sortie_*.waypoints / .plan<br/>(Rute MAVLink -> RPL Haqi & Flight Controller)"]
        C3["🗺️ flight_path.geojson + Ringkasan Misi<br/>(Visualisasi Peta -> Dashboard PWA & Laporan)"]
    end

    IN --> A1
    A2 --> B1
    A3 --> B1
    B3 --> C1
    B3 --> C2
    B3 --> C3
```

---

## 3. Rincian 3 Algoritma Utama yang Akan Dibangun

### A. Algoritma 1: Auto-Orientation & Adaptive Plantation Mapping
Agar sistem bisa langsung menyesuaikan dengan bentuk kebun baru apa pun (persegi miring, trapesium, tidak beraturan, atau berbentuk huruf L) tanpa input sudut manual:

1. **Konversi Poligon ke Meter Lokal (ENU / UTM):**
   * Memanfaatkan fungsi `latlon_to_offset()` dan `utm_epsg_for()` yang sudah ada di `palmtag_ranging/spatial/geo.py`.
2. **Deteksi Arah Baris Otomatis (*Minimum-Area Bounding Box / Rotating Calipers*):**
   * Hitung *Convex Hull* dari batas poligon kebun baru.
   * Uji sudut orientasi sejajar setiap sisi *Convex Hull* (atau gunakan *Principal Component Analysis* / PCA jika titik pohon sudah ada).
   * Pilih sudut `optimal_bearing_deg` yang menghasilkan **lebar sapuan paling sempit** (jumlah belokan drone paling sedikit = paling hemat baterai!).
3. **Dua Mode Pemetaan Pohon (*Auto-Mapping*):**
   * **Mode 1 — *Polygon-to-Grid Auto-Mapping* (Pra-Terbang):** Otomatis memanggil generator pola tanam segitiga `9 m` dengan sudut `optimal_bearing_deg`, menghasilkan titik pohon & `tree_id` sementara untuk kebun baru.
   * **Mode 2 — *Online Tree Auto-Discovery* (Saat/Pasca Terbang Survei):** Jika kebun rakyat tidak ditanam rapi 9 m (pola tanam acak/tradisional), setiap deteksi batang/tandan dari `SC2Pipeline` saat terbang survei disimpan sebagai observasi mentah `(est_lat, est_lon)`, lalu digabungkan menggunakan **Spatial Clustering (radius ~3.5 m)** untuk otomatis mendaftarkan pohon baru (`NEW-TREE-001`, `NEW-TREE-002`, ...) ke `TreeInventory` tanpa perlu peta pohon sebelumnya!

---

### B. Algoritma 2: Autonomous Flight Path Planning (Alur Terbang Drone)
Algoritma ini menghasilkan jalur terbang (*waypoints*) otomatis yang aman untuk dua jenis misi berbeda:

#### 1. Misi Fase Survei (*High-Altitude Coverage Path / Boustrophedon*)
* **Kapan dipakai:** Saat baru tiba di kebun asing untuk pemetaan cepat batas tajuk dan kepadatan pohon.
* **Cara kerja:**
  * Terbang di atas kanopi (`alt_agl = 20–25 m`, bebas hambatan pelepah).
  * Hitung jarak antar-lintasan (*swath width*) dari sudut pandang kamera (`HFOV = 62.2°` pada Pi Cam V2) dan target *side overlap* (`30%`):
    $$\text{Swath} = 2 \cdot h \cdot \tan\left(\frac{\text{HFOV}}{2}\right), \quad \Delta_{\text{line}} = \text{Swath} \cdot (1 - \text{overlap})$$
  * Potong garis lintasan sejajar `optimal_bearing_deg` dengan poligon kebun (*Line-Polygon Clipping*), lalu hubungkan secara bolak-balik (*zig-zag / Boustrophedon*) dengan *safety margin* `3 m` dari batas kebun.

#### 2. Misi Fase Inspeksi Tandan (*Low-Altitude Row-Corridor Inspection Path*)
* **Kapan dipakai:** Saat drone melakukan pemindaian biometrik tandan sawit dari jarak aman (`1.5 – 2.5 m`).
* **Cara kerja:**
  * **Pengelompokan Baris (*Row Grouping*):** Mengelompokkan pohon-pohon hasil pemetaan ke dalam baris `Row 1, Row 2, ..., Row N` sepanjang sumbu `optimal_bearing_deg`.
  * **Jalur Lorong (*Corridor Pathing*):** Menempatkan garis terbang drone di **lorong bebas antar-baris pohon** (jarak aman di tengah lorong atau *standoff* `2.0 m` dari tajuk pohon) sehingga drone tidak pernah memotong melintasi batang pohon.
  * **Titik *Hover Inspection* & *Yaw Alignment*:** Untuk setiap pohon target, algoritma membangkitkan *waypoint* berhenti (`MAV_CMD_NAV_WAYPOINT` dengan *hold time* 3 detik) lengkap dengan **arah hadap kamera (`ROI / Yaw`) menghadap tepat ke batang pohon**, sehingga modul SC 2 langsung masuk ke status `HOVER_LOCK` dan memicu SC 1 mengambil foto biometrik!
  * **Urutan *Snake/Zig-Zag*:** Baris ganjil disusuri dari ujung A $\rightarrow$ B, baris genap dari B $\rightarrow$ A, sehingga menghemat jarak terbang hingga 30–40%.

#### 3. Pemecahan Misi Berdasarkan Baterai (*Battery-Aware Multi-Sortie Splitting*)
* Drone memiliki keterbatasan waktu terbang (misal `15 menit` efektif per baterai, kecepatan jelajah `2.5 m/s`, *hover* `3 detik` per titik inspeksi).
* Algoritma menghitung estimasi waktu & konsumsi energi secara kumulatif pada setiap segmen rute:
  $$T_{\text{total}} = \sum \frac{d_{\text{segmen}}}{v_{\text{cruise}}} + N_{\text{hover}} \cdot t_{\text{hover}} + T_{\text{RTL}}(\text{jarak ke Home})$$
* Jika $T_{\text{total}}$ mendekati batas aman baterai (misal 80% kapasitas), algoritma **otomatis memotong misi**:
  * Menambahkan perintah `RETURN_TO_LAUNCH (RTL)` ke titik *Home / Take-off*.
  * Memulai file misi berikutnya (`Sortie 2`) tepat dari pohon terakhir yang belum dipindai!

---

### C. Algoritma 3: Ekspor Data Misi Standar Drone & Validasi Keamanan (*Geofence*)
Setiap rute yang dihasilkan akan melalui pemeriksaan otomatis dan diekspor ke 3 format:
1. **Validasi Keselamatan (*Safety Checker*):**
   * Pastikan tidak ada *waypoint* yang keluar dari batas poligon kebun (*Geofence Check*).
   * Pastikan jarak setiap segmen lintasan ke titik batang pohon mana pun $\ge 1.5\text{ m}$ (*Obstacle Clearance Check*).
2. **Ekspor Format Standar:**
   * **`QGC WPL 110 (.waypoints)`:** Format teks standar ArduPilot / Mission Planner / pyMAVLink (`MAV_CMD_NAV_TAKEOFF`, `MAV_CMD_NAV_WAYPOINT`, `MAV_CMD_DO_SET_ROI`, `MAV_CMD_NAV_RETURN_TO_LAUNCH`).
   * **`QGroundControl (.plan)`:** Format JSON modern untuk aplikasi *ground control station* (QGC).
   * **`GeoJSON Route (.geojson)`:** Berisi `LineString` rute per *sortie*, `Point` titik *Home* & *Hover*, serta metadata estimasi waktu terbang, panjang rute (meter), dan jumlah baterai yang dibutuhkan.

---

## 4. Rencana Struktur File Baru di Repositori

Semua pengembangan baru akan terintegrasi rapi di dalam paket `software/sc2_ranging/` tanpa merusak 19 *unit test* yang sudah lulus:

```text
software/sc2_ranging/
├── palmtag_ranging/
│   ├── spatial/
│   │   ├── plantation.py           # [Update] Tambah fungsi OnlineTreeMapper (auto-discovery pohon baru)
│   │   └── ...
│   └── planner/                    # [BARU] Paket Auto-Mapping & Flight Path Planning
│       ├── __init__.py
│       ├── orientation.py          # Rotating Calipers & PCA untuk deteksi arah baris otomatis
│       ├── coverage.py             # Algoritma Boustrophedon (Survey) & Row-Corridor (Inspeksi)
│       ├── mission_splitter.py     # Estimasi waktu terbang & pemecahan multi-sortie baterai
│       ├── safety.py               # Validasi geofence poligon & jarak bebas tabrakan batang (>= 1.5m)
│       └── exporters.py            # Ekspor ke .waypoints (MAVLink), .plan (QGC), & .geojson
├── tools/
│   ├── plan_new_plantation.py      # [BARU] CLI 1-perintah: Input poligon baru -> Output Peta + Rute + Grafik!
│   └── plot_mission.py             # [BARU] Visualisasi peta kebun baru + alur terbang per sortie (PNG)
├── tests/
│   ├── test_planner.py             # [BARU] Unit tests orientasi, clipping, safety clearance, & multi-sortie
│   └── ...
└── data/
    └── test_polygons/              # [BARU] 3 contoh poligon kebun baru (Miring, Trapesium, L-Shape)
```

---

## 5. Cara Pemakaian Saat Pindah ke Kebun Baru (Target UX)

Ketika tim Anda pindah ke kebun sawit baru (misalnya kebun IPB Jonggol atau kebun petani mitra di Riau), cukup ambil koordinat sudut lahan di HP (SW Maps / geojson.io) lalu jalankan **1 perintah**:

```powershell
# Input: Cukup poligon batas kebun baru (kebun_jonggol.geojson) dan titik takeoff (Home)
python tools/plan_new_plantation.py `
    --polygon data/test_polygons/kebun_jonggol.geojson `
    --mode inspection `
    --home -6.4721,107.0123 `
    --battery-min 15 `
    --out-dir experiments/missions/kebun_jonggol
```

**Data yang langsung dihasilkan secara otomatis:**
* `mapped_plantation.geojson` $\rightarrow$ Peta kebun & daftar titik pohon hasil *auto-alignment* siap pakai di `SC2Pipeline` & database Rafael.
* `sortie_01.waypoints`, `sortie_02.waypoints`, ... $\rightarrow$ File misi drone siap diunggah ke *Flight Controller* via Haqi (RPL).
* `mission_routes.geojson` $\rightarrow$ Peta jalur terbang untuk ditampilkan di aplikasi web PWA.
* `mission_summary.json` & `mission_map.png` $\rightarrow$ Laporan ringkas (luas lahan, sudut baris optimal, jumlah pohon, total jarak terbang, jumlah baterai, dan gambar visualisasi jalur terbang).

---

## 6. Tahapan Implementasi & Target Verifikasi

| Fase | Ruang Lingkup Pekerjaan | Kriteria Selesai (*Definition of Done*) |
| :--- | :--- | :--- |
| **Fase 1** | **Auto-Orientation & Poligon Kebun Baru** (`orientation.py` + `test_polygons/`) | Algoritma dapat mendeteksi sudut baris optimal otomatis pada 3 bentuk lahan berbeda (Persegi Miring, Trapesium, dan Non-Konveks/L-Shape) tanpa input sudut manual. |
| **Fase 2** | **Algoritma Alur Terbang & Safety Check** (`coverage.py` + `safety.py`) | Membangkitkan jalur *Survey Boustrophedon* dan *Row-Corridor Inspection* lengkap dengan sudut *Yaw* kamera; 100% *waypoint* lolos cek *geofence* dan jarak bebas batang $\ge 1.5\text{ m}$. |
| **Fase 3** | **Battery Splitter, Online Auto-Mapping, & Exporters** (`mission_splitter.py`, `exporters.py`, `OnlineTreeMapper`) | Rute panjang otomatis terpecah menjadi multi-*sortie* dengan RTL; mendukung pendaftaran pohon baru secara *online* saat terbang survei; ekspor valid ke format `.waypoints`, `.plan`, dan `.geojson`. |
| **Fase 4** | **CLI Tool, Visualisasi Grafik, & Unit Testing** (`plan_new_plantation.py`, `plot_mission.py`, `test_planner.py`) | Seluruh *unit test* lama (19 tests) + *unit test* planner baru lulus 100%, serta menghasilkan grafik visualisasi alur terbang siap masuk Laporan Capstone & PPT. |

---

## 7. Dampak bagi Nilai Proyek Capstone & Integrasi Tim

1. **Integrasi dengan Haqi (RPL — MAVLink & PWA):** File `.waypoints` / `.geojson` yang Anda hasilkan bisa langsung diunggah oleh *bridge* `pyMAVLink` milik Haqi ke *Flight Controller* dan dirender pada peta *offline* PWA.
2. **Integrasi dengan Rafael (RD 1 — Geodatabase & EUDR):** `mapped_plantation.geojson` hasil *auto-mapping* otomatis mengisi tabel `plots` dan `trees` di SpatiaLite setiap kali masuk ke kebun baru.
3. **Nilai Jual di Sidang Capstone:** Anda dapat mendemonstrasikan **skenario pindah kebun secara *live*** di depan dosen penguji — masukkan poligon kebun baru berbentuk acak, dan dalam `< 1 detik` algoritma Anda langsung memetakan pohon sekaligus merancang alur terbang drone multi-baterai yang aman!
