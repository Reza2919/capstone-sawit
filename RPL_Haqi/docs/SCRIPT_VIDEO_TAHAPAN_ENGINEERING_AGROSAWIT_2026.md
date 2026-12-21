# DOKUMEN PRODUKSI & SKRIP NARASI FINAL
## VIDEO DOKUMENTER TAHAPAN ENGINEERING — AGROSAWIT (2026)

- **Nama File Output Akhir:** `AgroSawit_Video_Tahapan_Engineering_2026.mp4`
- **Target Durasi Total:** `09:55` (Maksimal `10:00`, `1920×1080` Full HD, `30 FPS`, `16:9`)
- **Tema Visual:** Hitam Graphite (`#0F172A`), Hijau Emerald (`#059669`), Putih Bersih (`#F8FAFC`)
- **Panduan Pelafalan Wajib Narator (Satu Suara Laki-Laki Dewasa, Tenang & Akademis ~115 kpm):**
  - *Rekayasa* → diucapkan: **re-ka-ya-sa**
  - *YOLO26* → diucapkan: **Yolo dua puluh enam**
  - *RFID* → diucapkan: **R-F-I-D** (huruf per huruf)
  - *Bio-UID* → diucapkan: **Bio U-I-D**
  - *EUDR / ISPO* → diucapkan: **E-U-D-R** / **I-S-P-O**
  - Nama Anggota: **Yustisnas Rombon**, **Muhammad Reza**, **Rafael Gala Herlambang**, **Nuzurul Haqi**

---

## RINGKASAN HASIL PEMERIKSAAN FAKTA PROYEK (DASAR KEAKURATAN SKRIP)

| Aspek Sistem | Fakta Implementasi Nyata di Repository Proyek | Status |
| :--- | :--- | :--- |
| **Frontend Web** | HTML5, Tailwind CSS, Vanilla JS, PWA Offline-First (`sw.js`, `manifest.json`), Peta 2D Kebun berbasis HTML5 Canvas (`Longitude × Latitude` skala meter + *Convex Hull* + garis baris `R01–R10`), Notifikasi *Toast* & *Radar Pulse* buah matang, Stasiun Webcam Live + Upload + Uji Cepat. | **Berfungsi Penuh** |
| **Backend & Bridge** | Dual-runtime: Python FastAPI (`backend/main.py`) & Node.js HTTP Server (`server.js`) di `0.0.0.0:8000` dengan *persistent JSON-RPC Python worker* (`mill_worker.py` & `mill_scanner.py`). | **Berfungsi Penuh** |
| **SC1 (Hulu / Kebun)** | Deteksi & *auto-cropping* TBS berbasis **YOLO26**, ekstraksi *feature embedding* ternormalisasi L2, pencocokan **Cosine Similarity** (ambang $\ge 0,85$ + normalisasi iluminasi CLAHE pada `matcher.py`), serta klasifikasi kematangan. | **Terintegrasi via Data & Modul** |
| **SC2 (Hilir / Pabrik)** | **OpenCV C++ SIFT** (450 *keypoints*, normalisasi **RootSIFT 128-dimensi**), pra-pemrosesan **LAB + CLAHE** kanvas `448×448`, pencocokan geometri **Affine & Homography RANSAC**, LBP tekstur *spikelet*, kontur Fourier siluet, cincin kromatisitas warna, *burst* 3-frame *Laplacian sharpness*, garis kecocokan SIFT, & *Gaussian Heatmap* (`sift_reid.py`, `biometric_cv.py`, `visualizer_v2.py`). Modul *tier-2* DINOv2 + LightGlue (`dl_reid.py`) disiapkan opsional. | **Berfungsi Penuh** |
| **RD1 (Data & Pipeline)** | Formula **Bio-UID UUIDv5 (RFC 4122)** deterministik (`Geohash 8-karakter + Posisi Kanopi + SHA-256 Biometrik`), skema 6 tabel SQLite/SpatiaLite (`schema.sql`), DB operasional `haqi_dashboard.db` (`tbs_ingested`, `tbs_stream_log`), cache JSON persisten, poligon `eudr_declaration.geojson`, & sinkronisasi LAN real-time `POST /api/ingest/tbs` (**100 data unik, 196 log stream, 85 unit pohon terpadu, 12 foto sampel TBS**). | **Berfungsi Penuh** |
| **Keterbatasan Saat Ini** | Telemetri UART MAVLink drone (`mavlink_handler.py`) berjalan dalam mode simulasi saat uji laptop; pengujian kamera pabrik masih skala prototipe/webcam jarak dekat sehingga disediakan status pengaman `PERLU_CEK_MANUAL` untuk kondisi kotor/ambigu. | **Transparan** |

---

## BAGIAN 1 — PENGENALAN PROYEK (`00:00 – 02:00`)

### Scene 01 — Opening (`00:00 – 00:20` | Durasi: 20 detik)
- **Visual (`00:00–00:20`):**
  - `00:00–00:07`: Footage udara hamparan blok perkebunan kelapa sawit dilanjutkan *close-up* tekstur duri *spikelet* dan brondolan tandan buah segar (TBS).
  - `00:07–00:14`: *Motion graphic* garis pemindaian titik biometrik hijau emerald di atas permukaan tandan sawit.
  - `00:14–00:20`: Muncul logo resmi Universitas Trisakti bersama judul utama di atas latar hitam graphite.
- **Teks Layar (Lower-Third / Title Card):**
  - `AGROSAWIT`
  - `Biometric Identification and Digital Traceability`
  - `Program Studi Informatika — Fakultas Teknologi Industri — Universitas Trisakti (2026)`
- **Narasi (00:02 – 00:17):**
  > “Perkembangan teknologi digital membuka peluang baru dalam pengelolaan industri kelapa sawit. Melalui pemanfaatan kecerdasan buatan dan identitas biometrik alamiah, AgroSawit dikembangkan sebagai solusi inovatif untuk mendukung keterlacakan tandan buah sawit secara terukur dari kebun hingga ke pabrik.”

---

### Scene 02 — Perkenalan Kelompok (`00:20 – 00:45` | Durasi: 25 detik)
- **Visual (`00:20–00:45`):**
  - Kartu profil *split-grid* 4 anggota muncul bergantian dengan aksen garis hijau emerald, menampilkan foto resmi, nama lengkap, dan sub-bidang rekayasa.
- **Teks Layar:**
  1. `Yustisnas Rombon — Sistem Cerdas (SC2)`
  2. `Muhammad Reza — Sistem Cerdas (SC1)`
  3. `Rafael Gala Herlambang — Rekayasa Data (RD1)`
  4. `Nuzurul Haqi — Rekayasa Perangkat Lunak (RPL)`
- **Narasi (00:21 – 00:43):**
  > “AgroSawit merupakan proyek Capstone Design mahasiswa Program Studi Informatika, Fakultas Teknologi Industri, Universitas Trisakti tahun dua ribu dua puluh enam. Proyek ini dikembangkan secara kolaboratif oleh Yustisnas Rombon pada bidang Sistem Cerdas dua, Muhammad Reza pada bidang Sistem Cerdas satu, Rafael Gala Herlambang pada bidang Re-ka-ya-sa Data, serta Nuzurul Haqi pada bidang Re-ka-ya-sa Perangkat Lunak.”

---

### Scene 03 — Latar Belakang Permasalahan (`00:45 – 01:20` | Durasi: 35 detik)
- **Visual (`00:45–01:20`):**
  - `00:45–01:02`: Alur visual rantai pasok sawit: pohon di blok kebun → panen → pengumpulan di TPH → angkutan truk → *loading ramp* pabrik kelapa sawit.
  - `01:02–01:20`: Ilustrasi kontras antara pencatatan surat jalan konvensional berbasis tumpukan dan mahalnya/bahayanya paku tag R-F-I-D fisik pada mesin pengolahan pabrik, disusul tuntutan kepatuhan keterlacakan lahan seperti E-U-D-R dan I-S-P-O.
- **Teks Layar:**
  - `Tantangan Rantai Pasok: Pencatatan Konvensional Belum Mengenali Tandan Secara Individual`
  - `Tag RFID Fisik Berbiaya Tinggi & Berisiko Merusak Mesin Pengolahan Pabrik`
- **Narasi (00:46 – 01:18):**
  > “Dalam rantai pasok kelapa sawit, tandan buah segar melewati tahapan panjang mulai dari pemantauan di pohon, pemanenan, pengumpulan di tempat pengumpulan hasil, pengangkutan truk, hingga sortasi di pabrik. Standar keberlanjutan menuntut kepastian asal-usul tandan hingga ke titik pohonnya. Namun, pencatatan konvensional belum mampu mengenali tandan secara individual, sementara pemasangan tag R-F-I-D fisik pada setiap tandan membutuhkan biaya habis pakai yang tinggi dan berisiko merusak mesin pabrik.”

---

### Scene 04 — Pengenalan Solusi AgroSawit (`01:20 – 02:00` | Durasi: 40 detik)
- **Visual (`01:20–02:00`):**
  - *Screen recording* asli aplikasi web AgroSawit (`http://localhost:8000`) bertema putih-emerald:
    - `01:20–01:35`: Menampilkan Peta 2D Blok Kebun Sawit dengan barisan pohon `R01–R10` dan popup foto tandan beserta kode `Bio-UID`.
    - `01:35–02:00`: Transisi ke Tab **Scan Verifikasi Pabrik**, memperlihatkan pencocokan visual garis titik unik SIFT antara foto acuan pohon dan hasil pemindaian kamera pabrik.
- **Teks Layar:**
  - `Solusi AgroSawit: Virtual RFID (Bio-UID) Berbasis Biometrik Alamiah TBS`
  - `Tanpa Tag Fisik • Terikat Koordinat Pohon • Terverifikasi di Pabrik`
- **Narasi (01:21 – 01:57):**
  > “AgroSawit menjawab permasalahan tersebut melalui konsep Virtual R-F-I-D berbasis biometrik alamiah tandan buah sawit. Pola susunan duri spikelet, kontur morfologi, warna kematangan, serta titik koordinat pohon dimanfaatkan untuk membentuk identitas digital unik bernama Bio U-I-D tanpa memasang tag fisik. Identitas ini dikirim dan dikelola secara terpusat, dipetakan pada dashboard pemeliharaan kebun dua dimensi, serta dapat dipindai ulang di stasiun pabrik untuk membuktikan keaslian pohon asalnya.”

---

## BAGIAN 2 — TAHAPAN ENGINEERING (`02:00 – 09:55`)

### Scene 05 — Identifikasi Masalah dan Analisis Kebutuhan (`02:00 – 03:00` | Durasi: 60 detik)
- **Visual (`02:00–03:00`):**
  - `02:00–02:22`: Diagram pemetaan masalah hulu-ke-hilir (variasi rotasi tandan, perbedaan cahaya matahari kebun vs lampu pabrik, duplikasi pengiriman data sensor, serta kondisi kebun minim sinyal internet).
  - `02:22–02:42`: Tampilkan **Use Case Diagram asli standar OMG UML 2.5** (`docs/usecase_diagram_uml25.drawio`) dengan 4 aktor (*Subsistem Edge-AI Lapangan, Admin/Operator Dashboard, Mandor TPH, Petugas Sortasi Pabrik*).
  - `02:42–03:00`: Tabel ringkas Kebutuhan Fungsional vs Nonfungsional.
- **Teks Layar:**
  - `Kebutuhan Fungsional: Deteksi & Biometrik TBS • Pembentukan Bio-UID • Geodatabase • Peta 2D & Re-ID Pabrik`
  - `Kebutuhan Nonfungsional: Offline-First PWA • Respons Sinkronisasi Real-Time 3 Detik • Zero-Collision UUIDv5`
- **Narasi (02:02 – 02:55):**
  > “Tahapan engineering AgroSawit diawali dengan identifikasi masalah dan analisis kebutuhan sistem yang dimodelkan mengikuti standar O-M-G U-M-L dua titik lima. Masalah teknis utama yang dirumuskan mencakup cara mengekstrak ciri visual tandan yang tahan terhadap perubahan sudut rotasi dan pencahayaan, cara membangkitkan kode identitas digital bebas benturan, serta cara menyajikan pemantauan kebun yang tetap andal di area minim sinyal.

  > Dari kajian tersebut ditetapkan kebutuhan fungsional, meliputi akuisisi dan pemrosesan citra tandan, pembangkitan Bio U-I-D geospasial, penggabungan riwayat data per pohon, notifikasi tandan matang, hingga verifikasi pemindaian ulang di pabrik. Sementara kebutuhan nonfungsional menekankan arsitektur aplikasi luring atau offline-first, kecepatan pembangkitan identitas di bawah sepuluh milidetik, serta antarmuka yang intuitif bagi operator kebun maupun petugas pabrik.”

---

### Scene 06 — Perancangan Arsitektur Sistem (`03:00 – 04:00` | Durasi: 60 detik)
- **Visual (`03:00–04:00`):**
  - `03:00–03:25`: Diagram arsitektur modular 4-subsistem sesuai implementasi nyata:
    `[SC1: Deteksi YOLO26 & Embedding Hulu]` → `[RD1: Pipeline JSON + Base64, Bio-UID UUIDv5, Geodatabase SQLite]` → `[RPL: REST API FastAPI/Node.js 0.0.0.0:8000 & PWA Peta 2D]` ↔ `[SC2: Engine OpenCV RootSIFT + RANSAC Scan Pabrik]`.
  - `03:25–04:00`: Tampilkan **Activity Diagram** (`docs/activity_diagram_uml25.drawio`) dan **Sequence Diagram** (`docs/sequence_diagram_uml25.drawio`) yang menyorot aliran `POST /api/ingest/tbs`, `GET /api/ingest/log`, dan `POST /api/mill/scan`.
- **Teks Layar:**
  - `Arsitektur Modular: SC1 (Hulu) → RD1 (Pipeline & Geodatabase) → RPL (Backend & PWA) ↔ SC2 (Verifikasi Pabrik)`
  - `Komunikasi REST API JSON & Worker Bridge Python OpenCV`
- **Narasi (03:02 – 03:54):**
  > “Berdasarkan spesifikasi kebutuhan, tim merancang arsitektur modular yang menghubungkan keempat bidang keahlian melalui kontrak antarmuka REST A-P-I berformat JSON. Di sisi hulu, komponen Sistem Cerdas satu menangani pendeteksian objek tandan dan ekstraksi ciri biometrik awal di kebun.

  > Data hasil ekstraksi beserta koordinat G-P-S dan citra tandan dikemas oleh komponen Re-ka-ya-sa Data menjadi identitas Bio U-I-D, lalu dikirim secara real-time melalui jaringan lokal menuju server backend pada komponen Re-ka-ya-sa Perangkat Lunak. Backend menyimpan data secara persisten, menyajikannya ke dashboard pemeliharaan kebun dua dimensi, sekaligus menjembatani mesin pencocokan Sistem Cerdas dua ketika tandan dipindai ulang di stasiun penerimaan pabrik.”

---

### Scene 07 — Pengembangan Sistem Cerdas SC2 (`04:00 – 05:00` | Durasi: 60 detik)
- **Penanggung Jawab:** Yustisnas Rombon
- **Visual (`04:00–05:00`):**
  - `04:00–04:18`: *Zoom-in* kode `backend/engine/sift_reid.py` (fungsi `extract_photo_features` & `match_single_photo_pair`: `CANVAS_SIZE = 448`, `CLAHE clipLimit=2.6`, `cv2.SIFT_create(nfeatures=450)`, normalisasi `RootSIFT`, dan `cv2.estimateAffinePartial2D` / `findHomography` RANSAC).
  - `04:18–04:36`: *Zoom-in* kode `backend/engine/biometric_cv.py` (ekstraksi tekstur LBP *spikelet*, kontur radial Fourier, dan fraksi warna) serta `analyze_webcam_frame` (ketajaman *Laplacian* & seleksi *burst* 3 frame).
  - `04:36–05:00`: *Screen recording* hasil `visualizer_v2.py` menampilkan kanvas garis hijau penghubung titik cocok SIFT dan *Heatmap* konsentrasi keunikan.
- **Teks Layar:**
  - `SC2 — Yustisnas Rombon: Verifikasi Ulang TBS di Pabrik`
  - `OpenCV RootSIFT (128-Dim) + LAB CLAHE + Geometric RANSAC + 4 Dimensi Biometrik`
- **Narasi (04:02 – 04:54):**
  > “Pada bidang Sistem Cerdas dua, Yustisnas Rombon mengembangkan mesin pemindaian ulang dan verifikasi keaslian tandan buah sawit saat tiba di pabrik. Tantangan utama di pabrik adalah tandan sudah terlepas dari pelepah pohon, mengalami perubahan posisi rotasi, serta disinari lampu ruang sortasi yang berbeda dari cahaya kebun.

  > Untuk mengatasinya, citra distandarkan ke kanvas empat ratus empat puluh delapan piksel dan dinormalisasi pencahayaannya menggunakan ruang warna L-A-B serta algoritma CLAHE. Mesin kemudian mengekstrak hingga empat ratus lima puluh titik kunci lokal menggunakan OpenCV SIFT yang dinormalisasi menjadi deskriptor RootSIFT seratus dua puluh delapan dimensi, dipadukan dengan analisis tekstur duri spikelet, siluet Fourier, dan pola kromatisitas warna. Kecocokan diverifikasi secara geometris menggunakan algoritma RANSAC, lengkap dengan seleksi burst frame webcam paling tajam berbasis variansi Laplacian serta visualisasi garis kecocokan dan heatmap keunikan.”

---

### Scene 08 — Pengembangan Sistem Cerdas SC1 (`05:00 – 06:00` | Durasi: 60 detik)
- **Penanggung Jawab:** Muhammad Reza
- **Visual (`05:00–06:00`):**
  - `05:00–05:22`: *Screen recording* / dokumentasi pipeline SC1: input citra TBS di kebun → deteksi *bounding box* menggunakan model **YOLO26** → proses *auto-cropping* area tandan & klasifikasi tingkat kematangan (`MATANG`, `MENGKAL`, `OVERRIPE`, `MENTAH`).
  - `05:22–05:42`: Visualisasi ekstraksi vektor *feature embedding* yang dinormalisasi L2 serta kode perhitungan **Cosine Similarity** & normalisasi CLAHE (`backend/services/matcher.py`, ambang kemiripan `0.85`).
  - `05:42–06:00`: Tampilan sampel citra tandan hasil ekstraksi (`TBS_001` s/d `TBS_012`) yang siap dikirim ke pipeline data.
- **Teks Layar:**
  - `SC1 — Muhammad Reza: Deteksi & Identifikasi Biometrik Hulu`
  - `YOLO26 Bounding Box & Auto-Crop • Normalized Feature Embedding • Cosine Similarity`
- **Narasi (05:02 – 05:54):**
  > “Pada bidang Sistem Cerdas satu, Muhammad Reza mengembangkan pipeline pendeteksian objek sekaligus ekstraksi fitur biometrik individual tandan buah sawit di sisi hulu menggunakan model Yolo dua puluh enam.

  > Proses dimulai ketika citra tandan diterima dari pemindaian kebun. Model Yolo dua puluh enam mendeteksi keberadaan tandan dan membatasi area fokus melalui bounding box, lalu melakukan pemotongan otomatis atau auto-cropping agar latar belakang daun dan tanah tidak mengganggu ekstraksi ciri, sekaligus mengklasifikasikan tingkat kematangan buah.

  > Dari area tandan yang telah terpotong, diekstraksi representasi vektor feature embedding yang dinormalisasi untuk pencocokan biometrik menggunakan metode cosine similarity. Vektor ciri visual dan status kematangan inilah yang menjadi fondasi pembentukan sidik jari digital tandan sebelum diikat ke dalam sistem Virtual R-F-I-D.”

---

### Scene 09 — Pengembangan Rekayasa Data (`06:00 – 07:00` | Durasi: 60 detik)
- **Penanggung Jawab:** Rafael Gala Herlambang
- **Visual (`06:00–07:00`):**
  - `06:00–06:20`: *Zoom-in* kode `backend/services/bio_uid.py` (fungsi `encode_geohash` presisi 8 karakter, `compute_composite_hash` SHA-256, dan `generate_bio_uid` berbasis `uuid.uuid5` RFC 4122).
  - `06:20–06:42`: Tampilkan **Class/Database Schema** dari `backend/database/schema.sql` (relasi tabel `estates`, `trees`, `tbs_records`, `harvest_manifests`, `manifest_items`, `factory_verifications`, serta tabel operasional `tbs_ingested` dan `tbs_stream_log`) bersama file poligon `data/eudr_declaration.geojson`.
  - `06:42–07:00`: *Screen recording* terminal pengiriman payload JSON + Base64 citra secara *live* dari modul Rafael ke `POST /api/ingest/tbs` (menampilkan kode pohon blok `KMP-TPG-001` baris `R01–R10`).
- **Teks Layar:**
  - `RD1 — Rafael Gala Herlambang: Arsitektur Data, Bio-UID UUIDv5, & Pipeline Sinkronisasi`
  - `SQLite / SpatiaLite Schema • Geohash Presisi 8 • GeoJSON Kepatuhan EUDR`
- **Narasi (06:02 – 06:55):**
  > “Pada bidang Re-ka-ya-sa Data, Rafael Gala Herlambang merancang arsitektur penyimpanan geospasial, pembangkitan identitas Bio U-I-D, serta pipeline sinkronisasi data lapangan. Identitas Virtual R-F-I-D dibentuk secara deterministik menggunakan standar U-U-I-D versi lima dengan menggabungkan namespace kebun, kode Geohash delapan karakter dari koordinat lintang-bujur W-G-S delapan puluh empat, posisi kanopi pohon, serta hash S-H-A dua lima enam dari fitur biometrik tandan.

  > Untuk menjamin integritas keterlacakan, dirancang skema basis data relasional SQLite dan SpatiaLite yang memetakan entitas kebun berdokumen S-T-D-B, titik pohon, rekam biometrik tandan, riwayat stream log, hingga manifes dan verifikasi pabrik, lengkap dengan dukungan format GeoJSON. Melalui pipeline sinkronisasi HTTP POST real-time, data koordinat barisan pohon dan citra tandan terenkode Base64 berhasil dialirkan langsung menuju server aplikasi.”

---

### Scene 10 — Pengembangan Rekayasa Perangkat Lunak (`07:00 – 08:00` | Durasi: 60 detik)
- **Penanggung Jawab:** Nuzurul Haqi
- **Visual (`07:00–08:00`):**
  - `07:00–07:15`: Sekilas 4 diagram perancangan **OMG UML 2.5** (`docs/*.drawio`) & kode backend dual-runtime (`backend/main.py`, `server.js`, `mill_worker.py`, serta Service Worker PWA `frontend/sw.js`).
  - `07:15–07:40`: *Screen recording* **Tab 1 (Pemeliharaan Kebun & Peta 2D)**:
    - Menunjukkan 85 titik pohon terpadu tanpa duplikat pada Peta 2D HTML5 Canvas lengkap dengan garis barisan `R01–R10`.
    - Muncul **Notifikasi Toast & Gelombang Radar Hijau** saat ada update tandan `MATANG`.
    - Klik titik pohon `KMP-TPG-001-R10-P01` → membuka modal **Timeline Log Update** & **Daftar Tandan Berfoto**.
  - `07:40–08:00`: Klik tombol **`Scan Ulang di Pabrik`** → berpindah mulus ke **Tab 2 (Scan Verifikasi Pabrik)** yang terhubung dengan webcam, upload, dan tabel buku pencatatan pabrik.
- **Teks Layar:**
  - `RPL — Nuzurul Haqi: Backend API, PWA Offline-First, Peta 2D Canvas, & Integrasi UI`
  - `Penggabungan Entitas Pohon • Timeline Log Update • Notifikasi Panen Real-Time`
- **Narasi (07:02 – 07:56):**
  > “Pada bidang Re-ka-ya-sa Perangkat Lunak, Nuzurul Haqi merancang pemodelan sistem berstandar U-M-L dua titik lima serta membangun backend dan aplikasi web utama AgroSawit berbasis Progressive Web App yang mendukung operasi offline-first.

  > Backend dikembangkan menggunakan Python FastAPI dan Node.js yang dilengkapi worker bridge menuju mesin OpenCV, penyimpanan citra terdekode, serta sinkronisasi otomatis setiap tiga detik. Pada halaman Pemeliharaan Kebun, diterapkan algoritma penggabungan entitas berbasis kode pohon sehingga kiriman data berulang tidak menimbulkan duplikasi, melainkan tersusun menjadi timeline riwayat perkembangan tandan pada masing-masing pohon.

  > Untuk menghadapi lokasi kebun minim internet, dibangun Peta dua dimensi mandiri berbasis HTML5 Canvas yang memproyeksikan koordinat G-P-S ke skala meter lengkap dengan garis barisan pohon, notifikasi real-time dan gelombang radar saat terdeteksi tandan matang, serta tab Stasiun Scan Verifikasi Pabrik yang terhubung dalam satu aplikasi terpadu.”

---

### Scene 11 — Integrasi Sistem (`08:00 – 08:45` | Durasi: 45 detik)
- **Visual (`08:00–08:45`):**
  - *Screen recording* alur *end-to-end* tanpa terputus:
    1. Laptop pengirim lapangan mengirim data & citra tandan melalui jaringan Wi-Fi lokal ke `http://10.24.8.64:8000/api/ingest/tbs`.
    2. Di aplikasi AgroSawit, notifikasi tandan matang muncul otomatis dan titik pohon menyala pada Peta 2D.
    3. Tandan tersebut dipindai ulang di Tab **Scan Verifikasi Pabrik** (via sampel terdaftar / webcam), menghasilkan keputusan **`TERVERIFIKASI`**, lalu status pada riwayat log pohon kebun otomatis berubah menjadi **`TERVERIFIKASI_PABRIK`**.
- **Teks Layar:**
  - `Integrasi End-to-End Berjalan Live: Ingest Lapangan → Peta 2D Kebun → Scan SIFT Pabrik → Update Log Pohon`
- **Narasi (08:01 – 08:41):**
  > “Tahap integrasi menyatukan seluruh modul dalam satu aliran data ujung-ke-ujung yang berjalan secara nyata. Saat pipeline lapangan mengirimkan JSON Bio U-I-D, koordinat pohon, dan citra tandan melalui jaringan lokal ke endpoint ingest, dashboard langsung memulihkan citra, memperbarui titik pohon di peta dua dimensi, serta memicu notifikasi panen apabila buah telah matang.

  > Ketika tandan dipindai ulang pada tab Scan Verifikasi Pabrik, worker OpenCV mencocokkan citra masuk terhadap basis data foto pohon kebun. Begitu terverifikasi, sistem secara otomatis mencatat hasil audit dan memperbarui status riwayat pohon asal menjadi Terverifikasi Pabrik. Adapun modul telemetri serial drone MAVLink saat ini dijalankan dalam mode simulasi perangkat lunak selama pengujian tanpa wahana terbang fisik.”

---

### Scene 12 — Pengujian dan Evaluasi (`08:45 – 09:40` | Durasi: 55 detik)
- **Visual (`08:45–09:40`):**
  - `08:45–09:05`: Tampilan metrik hasil pengujian aktual dari sistem:
    - Benchmark pembangkitan 1.000 `Bio-UID` UUIDv5: rata-rata **`0,0172 ms/tandan`** (*zero collision*).
    - Uji integrasi sinkronisasi lapangan: **`100` data TBS unik** & **`196` log stream** berhasil digabung menjadi **`85` pohon terpadu** (`R01–R10`) dan **`12` citra tandan lapangan**.
  - `09:05–09:25`: Perbandingan layar berdampingan hasil uji **Scan Verifikasi Pabrik**:
    - *Uji Positif (Rotasi 15° & variasi terang)*: **`TERVERIFIKASI` — Skor `98,5%`, `217` titik inlier SIFT, estimasi rotasi `-15,0°`**.
    - *Uji Negatif (Objek Asing Luar Kebun)*: **`TIDAK_TERVERIFIKASI` — Skor `34,07%`, `0` inlier** (serta ambang pengaman `PERLU_CEK_MANUAL` untuk skor menengah `42%–65%`).
  - `09:25–09:40`: Kartu ringkas **Evaluasi & Keterbatasan Prototipe**.
- **Teks Layar:**
  - `Bio-UID Generation: 0,0172 ms/tandan • Data Tersinkronisasi: 100 Entitas Unik (85 Pohon Terpadu)`
  - `Uji Positif Rotasi 15°: Skor 98,5% (217 Inlier SIFT) | Uji Objek Asing: Ditolak (0 Inlier)`
  - `Keterbatasan Prototipe: Skala Demo Webcam Jarak Dekat & Pengaman Review Manual untuk Tandan Tertutup Kotoran`
- **Narasi (08:46 – 09:37):**
  > “Pengujian dan evaluasi dilakukan secara terukur pada setiap komponen. Pada pengujian pembangkitan seribu identitas Bio U-I-D, waktu komputasi rata-rata tercatat hanya nol koma nol satu tujuh milidetik per tandan tanpa benturan identitas. Pada pengujian integrasi jaringan lokal, seratus entitas data dan seratus sembilan puluh enam log kiriman berhasil digabungkan secara konsisten menjadi delapan puluh lima titik pohon terpadu di peta dua dimensi.

  > Pada evaluasi pencocokan biometrik pabrik terhadap seratus kandidat berfoto, pengujian tandan terdaftar dengan rotasi lima belas derajat berhasil dikenali dengan skor sembilan puluh delapan koma lima persen dan dua ratus tujuh belas titik inlier SIFT, sedangkan sampel objek asing luar kebun ditolak dengan nol inlier geometris. Sebagai evaluasi akademis, pengujian kamera pabrik saat ini masih berskala prototipe jarak dekat; pada kondisi konveyor industri dengan lumpur tebal atau oklusi ekstrem, sistem telah dilengkapi ambang pengaman Perlu Cek Manual oleh petugas.”

---

### Scene 13 — Kesimpulan dan Closing (`09:40 – 09:55` | Durasi: 15 detik)
- **Visual (`09:40–09:55`):**
  - Montase cepat 4 detik (kode AI, Peta 2D Kebun, garis hijau pencocokan SIFT pabrik) → foto kebersamaan keempat anggota kelompok → kartu penutup resmi berlogo Universitas Trisakti dengan latar hitam graphite & aksen hijau emerald.
- **Teks Layar:**
  - `AGROSAWIT — Intelligent Biometrics for Digital Traceability`
  - `Capstone Design • Program Studi Informatika — Universitas Trisakti • 2026`
- **Narasi (09:41 – 09:53):**
  > “Melalui kolaborasi Sistem Cerdas, Re-ka-ya-sa Data, dan Re-ka-ya-sa Perangkat Lunak, AgroSawit hadir sebagai fondasi keterlacakan digital tandan buah sawit berbasis biometrik alamiah. AgroSawit, menuju masa depan perkebunan cerdas.”

---

## DAFTAR DOKUMENTASI ASLI PROYEK YANG DIGUNAKAN DALAM VIDEO

1. **Aplikasi & Antarmuka Asli (`Screen Recording 1080p`):**
   - `frontend/index.html`, `frontend/app.js`, `frontend/sw.js`, `frontend/manifest.json` (Dashboard putih-emerald 2 Tab: Peta 2D Blok Kebun `R01–R10`, Notifikasi *Toast* & *Radar* Tandan Matang, Modal *Timeline Log Update* Pohon, serta Stasiun Scan Verifikasi Pabrik + Webcam + Buku Pencatatan).
2. **Diagram Rekayasa Perangkat Lunak (OMG UML Version 2.5):**
   - `docs/usecase_diagram_uml25.drawio`
   - `docs/activity_diagram_uml25.drawio`
   - `docs/sequence_diagram_uml25.drawio`
   - `docs/class_diagram_uml25.drawio`
3. **Source Code Backend, Rekayasa Data, & Engine Biometrik:**
   - `backend/main.py` & `server.js` (REST API Ingestion, Cache, GeoJSON Export, & Mill Routes)
   - `backend/database/schema.sql`, `backend/haqi_dashboard.db`, `data/eudr_declaration.geojson`, `backend/tbs_cache.json`
   - `backend/services/bio_uid.py` & `backend/services/matcher.py`
   - `backend/engine/sift_reid.py`, `backend/engine/biometric_cv.py`, `backend/engine/visualizer_v2.py`, `backend/services/mill_scanner.py`
   - `scanning_sawit_repo/demo_samples/test_e2e.py` & `scanning_sawit_repo/engine/evaluator.py`
4. **Aset Citra & Data Lapangan Tersimpan:**
   - 100 berkas citra tandan & sampel di `backend/uploads/` (`TBS_001` s/d `TBS_012` serta data blok `KMP-TPG-001`).

---

## DAFTAR BAGIAN YANG MASIH MEMERLUKAN DOKUMENTASI TAMBAHAN DARI TIM

Agar hasil akhir video MP4 mencapai kualitas dokumenter penuh tanpa celah visual, siapkan 5 materi rekaman tambahan berikut saat proses *editing*:
1. **Foto / Video Perkenalan 4 Anggota Kelompok & Logo Resmi Universitas Trisakti resolusi tinggi (PNG transparan)** untuk *Scene 01, Scene 02,* dan *Scene 13*.
2. **Footage / Dokumentasi Lapangan Kebun Sawit** (video udara/drone atau dokumentasi kebun & fisik tandan sawit) untuk *B-roll Scene 01* dan *Scene 03*.
3. **Screen Recording Lingkungan Kerja SC1 (Muhammad Reza)** yang memperlihatkan eksekusi langsung model **YOLO26** (*bounding box*, *auto-cropping* TBS, dan dimensi layer *feature embedding* yang digunakan pada repositori lokal SC1) untuk *Scene 08*.
4. **Screen Recording Lingkungan Kerja RD1 (Rafael Gala Herlambang)** saat menjalankan skrip pengirim (`server_rafael.py` / `sync_to_haqi.py`) dari laptop Rafael menuju endpoint `POST /api/ingest/tbs` untuk *Scene 09* dan *Scene 11*.
5. **Rekaman Demo Webcam Fisik di Stasiun Pabrik (*Scene 07, 10, & 11*)**: rekaman *live* mengarahkan objek tandan sawit (atau cetakan foto TBS bertekstur) ke depan webcam pada `http://localhost:8000` (Tab *Scan Verifikasi Pabrik*) hingga muncul *Auto-Scan* dan garis kecocokan SIFT.
