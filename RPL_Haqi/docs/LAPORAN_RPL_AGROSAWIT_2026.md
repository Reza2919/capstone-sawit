# PERANCANGAN REKAYASA PERANGKAT LUNAK (RPL)

**NAMA SISTEM:** AGROSAWIT / PALMTAG (*Biometric Identification, 2D Plantation Maintenance & Digital Traceability*)  
**INSTITUSI:** Program Studi Informatika, Fakultas Teknologi Industri, Universitas Trisakti (2026)  
**TIM PERANCANG:**

| No | Nama | NIM | Posisi |
| :-: | :--- | :--- | :--- |
| 1 | Yustisnas Rombon *(Ketua)* | 064002300015 | Sistem Cerdas (SC 2) |
| 2 | Muhammad Reza Sugiarto | 064002300035 | Sistem Cerdas (SC 1) |
| 3 | Rafael Gala Herlambang | 064002300036 | Rekayasa Data (RD 1) |
| 4 | Nuzurul Haqi Fadillah | 064002300022 | **Rekayasa Perangkat Lunak (RPL)** |

---

## B. TAHAPAN PEKERJAAN RPL

Adapun tahapan pekerjaan Rekayasa Perangkat Lunak (RPL) adalah sebagai berikut:
1. Penetapan Kebutuhan Fungsional dan Interaksi Pengguna *(Intelligence Experience — UI/UX)*
2. Penetapan Model Perangkat Lunak *(Intelligence Implementation — Modeling)*
3. Penetapan Implementasi *(Intelligence Implementation — Implementation)*
4. Penetapan UAT *(Intelligence Orchestration — VnV & UAT)*

---

## 1. PENETAPAN KEBUTUHAN FUNGSIONAL DAN INTERAKSI PENGGUNA *(INTELLIGENCE EXPERIENCE — UI/UX)*

### 1.1 Pengguna / Aktor Perangkat Lunak
| No | Aktor | Orang / Mesin | Peran pada Antarmuka & Sistem RPL |
| :-: | :--- | :---: | :--- |
| 1 | **Admin / Operator Kebun & Mandor TPH** | Orang | Memantau Peta 2D blok kebun, melihat penggabungan data per pohon, membaca notifikasi tandan `MATANG`, serta memeriksa timeline riwayat perkembangan tandan dan foto. |
| 2 | **Petugas Sortasi Pabrik (PKS)** | Orang | Mengoperasikan Tab *Scan Verifikasi Pabrik* melalui webcam atau unggah foto untuk memverifikasi keaslian tandan dan melakukan *review manual* jika diperlukan. |
| 3 | **Subsistem Edge-AI & Rekayasa Data (SC1 + RD1)** | Mesin | Mengirimkan payload JSON (`bio_uid`, `local_id`, `latitude`, `longitude`, `canopy_position`, `ripeness`, `status`, dan `image_base64`) secara *real-time* ke endpoint `POST /api/ingest/tbs`. |
| 4 | **Mesin Verifikasi Biometrik Pabrik (SC2 Worker)** | Mesin | Menerima citra scan dari antarmuka PWA, menjalankan pencocokan OpenCV RootSIFT + RANSAC, menghasilkan bukti visual garis & *heatmap*, serta mengembalikan keputusan ke aplikasi. |

### 1.2 Kebutuhan Fungsional Sistem (RPL)
1. **Layanan Ingest Data & Citra Lintas Perangkat:** Menerima kiriman data biometrik dan koordinat GPS secara *real-time* di jaringan lokal (`0.0.0.0:8000`), mendekode citra `Base64` menjadi berkas statis `/uploads/{bio_uid}.jpg`, serta memulihkan tautan foto eksisting jika sinkronisasi ulang hanya mengirim metadata.
2. **Penggabungan Entitas Pohon & Timeline Log (*Tree-Centric Maintenance*):** Mengelompokkan kiriman berulang dari sektor kanopi pada pohon yang sama (`KMP-TPG-001-R02-P03`) menjadi satu entitas pohon terpadu tanpa duplikasi, serta menyusun *Timeline Log Update* kronologis per tandan.
3. **Visualisasi Peta 2D Blok Kebun Mandiri (Offline-First):** Memproyeksikan koordinat `Longitude × Latitude` ke skala meter pada HTML5 Canvas lengkap dengan batas poligon kebun (*Convex Hull*), garis barisan tanaman (`R01–R10`), dan indikator warna kematangan (`Belum Matang`, `Matang`, `Mengkal`, `Terlalu Matang`).
4. **Notifikasi Panen Real-Time:** Mendeteksi masuknya data atau perubahan status kematangan menjadi `MATANG`, lalu menampilkan notifikasi *Toast*, bunyi peringatan, badge lonceng, dan animasi gelombang radar hijau pada Peta 2D.
5. **Stasiun Scan Verifikasi Pabrik & Buku Pencatatan:** Memungkinkan petugas pabrik memindai ulang tandan terdaftar (via *Live Webcam + Auto-Scan*, *Upload Foto*, atau *Uji Cepat*), menampilkan bukti kecocokan SIFT + *Heatmap*, dan otomatis memperbarui status tandan pada log pohon menjadi `TERVERIFIKASI_PABRIK`.
6. **Ekspor Kepatuhan EUDR:** Menyediakan keluaran berkas geospasial standar GeoJSON melalui `/api/export/geojson`.

### 1.3 Intelligence Presenting (Pengalaman Cerdas pada UI/UX)

#### Aktor 1: Admin / Operator Kebun & Mandor TPH
- **Deskripsi Pengalaman:** Operator mengakses dashboard web bertema putih-emerald yang ringan melalui browser (mendukung mode luring PWA). Tanpa perlu menyortir ratusan baris log mentah, operator langsung melihat gambaran utuh 85 titik pohon pada Peta 2D dan kartu ringkasan per pohon, serta menerima peringatan instan ketika buah berubah status menjadi `MATANG`.
- **Kategori Pengalaman Cerdas:**
  - **Organize:** Menggabungkan ratusan kiriman log (`tbs_stream_log`) menjadi 1 kartu & 1 titik per pohon, menyusun barisan `R01–R10` di Peta 2D, serta menyediakan switch tampilan *Semua Pohon* vs *Ada Foto / Multi-Log*.
  - **Annotate:** Menandai setiap titik pohon dan pil ringkasan dengan warna kematangan yang akurat (`Belum Matang` biru, `Matang` hijau, `Mengkal` kuning, `Terlalu Matang` merah), lencana jumlah tandan, serta catatan perubahan (*delta*) pada *Timeline Log Update*.
  - **Prompt:** Memunculkan *Toast* notifikasi pop-up, bunyi *chime*, dan gelombang radar hijau berlabel `MATANG BARU` di Peta 2D beserta tombol pintas `Lihat di Peta 2D` saat tandan siap panen terdeteksi.

#### Aktor 2: Petugas Sortasi Pabrik (PKS)
- **Deskripsi Pengalaman:** Petugas membuka Tab *Scan Verifikasi Pabrik*, mengarahkan kamera webcam ke tandan sawit (atau mengunggah foto/uji cepat), lalu dalam hitungan detik memperoleh keputusan `TERVERIFIKASI`, `PERLU_CEK_MANUAL`, atau `TIDAK_TERVERIFIKASI` beserta bukti visual titik kecocokan dan informasi pohon asalnya.
- **Kategori Pengalaman Cerdas:**
  - **Prompt:** Kotak bidik (*reticle*) di tengah layar webcam dan indikator ketajaman (*Laplacian Sharpness*) memandu petugas hingga posisi tandan stabil dan fokus.
  - **Automate:** Ketika mode *Auto-Scan* aktif, sistem otomatis mengambil *burst* 3 frame terbaik, mengekstrak RootSIFT, mencocokkan terhadap seluruh kandidat kebun, dan menulis status `TERVERIFIKASI_PABRIK` ke log pohon asal.
  - **Annotate:** Menyajikan skor persentase 4 dimensi biometrik, kanvas garis kecocokan SIFT (Foto Pohon vs Foto Pabrik), *Heatmap* zona keunikan, dan *Buku Pencatatan Verifikasi Pabrik*.

### 1.4 Minimize Intelligence Flaws (Mitigasi Kelemahan UI/UX)
| No | Potensi Kelemahan / Kesalahan UI/UX | Dampak Jika Tidak Dimitigasi | Cara Mitigasi pada RPL |
| :-: | :--- | :--- | :--- |
| 1 | **Kegagalan Peta Online di Area Kebun *Blank Spot*** | Peta Leaflet/Google Maps gagal memuat *tile* saat tidak ada internet. | Mengimplementasikan **PWA Service Worker** (`sw.js`) dan **Peta 2D HTML5 Canvas** lokal yang memproyeksikan GPS langsung tanpa butuh internet. |
| 2 | **Kesalahan Klasifikasi Label Substring (`BELUM MATANG` / `TERLALU MATANG`)** | Semua buah terbaca `MATANG` karena ketiga label mengandung kata `"MATANG"`. | Memperbaiki urutan parser `normalizeRipenessCategory()` agar memeriksa `TERLALU` dan `BELUM` terlebih dahulu sebelum `MATANG`. |
| 3 | **Duplikasi Kartu & Hilangnya Foto Saat Sinkronisasi Ulang** | Daftar UI dipenuhi data kembar dan foto hilang ketika kiriman ulang tidak membawa `image_base64`. | Menerapkan penggabungan berbasis `baseTreeId` + `Bio-UID` serta pemulihan otomatis file `/uploads/{bio_uid}.jpg` dari disk. |
| 4 | **Titik Outlier Skala Jauh Merusak Tampilan Peta 2D** | Titik kebun utama menumpuk menjadi 1 titik jika ada 1 data uji dari daerah lain. | Menambahkan filter klaster median (`±0.05°`) di `render2DMap()` agar skala peta selalu fokus pada blok kebun utama. |

### 1.5 Create Data to Grow System (Pengumpulan Data untuk Evolusi Sistem)
- **Pencatatan Pasangan Lintas-Domain (Kebun → Pabrik):** Setiap hasil pemindaian di stasiun pabrik tersimpan pada `mill_scans_history.json` lengkap dengan citra scan (`uploads/mill_scans/`), skor kemiripan, dan jumlah *inlier* SIFT sebagai data evaluasi kalibrasi ambang.
- **Registrasi Objek Multi-Sisi via Webcam:** Fitur opsional *Daftarkan Objek Fisik Demo via Webcam* memperkaya dataset acuan pohon secara langsung dan otomatis mengindeks fitur RootSIFT ke `sift_features_cache.json`.

---

## 2. PENETAPAN MODEL PERANGKAT LUNAK *(INTELLIGENCE IMPLEMENTATION — MODELING)*

Pemodelan perangkat lunak dirancang mengikuti spesifikasi resmi **OMG Unified Modeling Language (UML) Version 2.5** dengan arsitektur **Entity–Control–Boundary (ECB)** yang tersimpan pada direktori `docs/`:

1. **Use Case Diagram (`docs/usecase_diagram_uml25.drawio`):** Memodelkan batas sistem *Virtual RFID Sawit Traceability System* dengan 4 aktor eksternal (*Subsistem Edge-AI Lapangan*, *Admin/Operator Dashboard*, *Mandor TPH*, dan *Petugas Sortasi Pabrik*) beserta relasi wajib `«include»` dan relasi kondisional `«extend»`.
2. **Activity Diagram (`docs/activity_diagram_uml25.drawio`):** Membagi alur kerja ke dalam 3 *Swimlane* (*Subsistem Edge-AI*, *Backend REST API & Geodatabase*, dan *Frontend PWA*) lengkap dengan *Decision/Merge Node* penanganan citra `Base64` dan *Fork/Join Bar* untuk *rendering* paralel Peta 2D Canvas serta Grid Kartu Pohon.
3. **Sequence Diagram (`docs/sequence_diagram_uml25.drawio`):** Memodelkan interaksi berbasis waktu antar 6 *lifeline* (`Operator`, `edgeAI`, `pwa`, `api`, `imgSvc`, `db`) dengan *Combined Fragments*: `alt` (dekode citra vs pemulihan disk), `loop` (*Live Sync* tiap 3 detik), dan `opt` (interaksi klik titik pada Peta 2D).
4. **Class Diagram (`docs/class_diagram_uml25.drawio`):** Memisahkan kelas menjadi 3 lapisan:
   - **«boundary»:** `PWADashboardView`, `Canvas2DPlantationMap` (komposisi `1:1`).
   - **«control»:** `IngestAPIController`, `ImageStorageService`, `BioUIDAndMatcherService`.
   - **«entity» & «enumeration»:** `Estate`, `Tree`, `TbsRecord`, `TbsStreamLog`, `HarvestManifest`, `ManifestItem`, `FactoryVerification`, `RipenessStatus`, dan `SupplyStatus`.

---

## 3. PENETAPAN IMPLEMENTASI *(INTELLIGENCE IMPLEMENTATION — IMPLEMENTATION)*

### 3.1 Alur Implementasi Perangkat Lunak (*End-to-End Pipeline*)
1. **Data Capturing & Ingestion (`POST /api/ingest/tbs`):** Backend menerima payload JSON dari subsistem SC1/RD1, memvalidasi field (`bio_uid`, `local_id`, `latitude`, `longitude`, `canopy_position`, `ripeness`, `status`), dan mengekstrak citra `Base64` ke folder `backend/uploads/`.
2. **Penyimpanan Persisten & Sinkronisasi Luring:** Data disimpan ke basis data SQLite (`haqi_dashboard.db` pada tabel `tbs_ingested` dan `tbs_stream_log`) serta cache JSON persisten (`tbs_cache.json` dan `tbs_log_cache.json`) agar data dan histori tidak hilang saat server dimulai ulang.
3. **Pemrosesan Antarmuka & Pemetaan 2D (`frontend/app.js`):** PWA mengambil data dari `/api/ingest/log` dan `/api/tbs` setiap 3 detik, menggabungkan data per pohon (`buildMergedTrees`), memicu notifikasi panen untuk tandan `MATANG`, serta menggambar Peta 2D blok kebun (`render2DMap`).
4. **Orkestrasi Verifikasi Pabrik (`mill_worker.py` & `mill_scanner.py`):** Ketika pengguna memindai ulang tandan di Tab *Scan Verifikasi Pabrik*, server meneruskan citra ke *persistent Python worker* OpenCV RootSIFT + RANSAC, merender bukti garis & *heatmap*, mencatat ke `mill_scans_history.json`, dan menyuntikkan pembaruan status `TERVERIFIKASI_PABRIK` ke riwayat log pohon terkait.

### 3.2 Spesifikasi Perangkat & Teknologi Implementasi
- **Backend Server (Dual-Runtime):** Node.js HTTP Server (`server.js`) dan Python FastAPI + Uvicorn (`backend/main.py`) berjalan pada `0.0.0.0:8000` dengan dukungan CORS penuh.
- **Vision Worker Bridge:** Python 3.11 (`opencv-python-headless`, `numpy`, `Pillow`) berjalan sebagai *persistent worker* (`mill_worker.py`) melalui aliran `stdin/stdout` JSON-RPC dari `server.js` (atau pemanggilan *in-process* pada FastAPI).
- **Frontend PWA Client:** HTML5, Tailwind CSS, Lucide Icons, dan Vanilla JS (`index.html`, `app.js`, `sw.js`, `manifest.json`) yang berjalan di browser desktop maupun gawai mobile melalui `http://localhost:8000` atau IP Wi-Fi lokal (`10.24.8.64:8000`).

### 3.3 Mekanisme Komunikasi Antar Komponen
- **RD1 / Modul Lapangan ↔ Backend RPL:** HTTP `POST /api/ingest/tbs` (`Content-Type: application/json`) melalui jaringan Wi-Fi lokal membawa metadata tandan dan citra `image_base64`.
- **Backend Node.js ↔ Engine Python SC2:** Protokol JSON-RPC per baris melalui `stdin/stdout` (`child_process.spawn`) sehingga proses OpenCV tidak perlu *cold-start* berulang kali setiap kali memindai tandan.
- **Backend RPL ↔ Frontend PWA:** Polling REST API `GET /api/ingest/log` & `GET /api/tbs` setiap 3 detik, pemanggilan `POST /api/mill/scan` untuk verifikasi pabrik, serta penyajian aset citra statis melalui `/uploads/*`.

---

## 4. PENETAPAN UAT *(INTELLIGENCE ORCHESTRATION — VnV & UAT)*

### 4.1 Lima Pilar Intelligence Orchestration pada Sistem RPL
1. **Monitoring Kriteria Sukses:** Dashboard menampilkan secara langsung metrik keberhasilan operasional meliputi *Total Pohon Sawit* (`85` pohon terpadu), *Siap / Perlu Panen*, *Tandan Unik (Bio-UID)* beserta jumlah foto, *Total Log Update*, serta ringkasan status *Scan Verifikasi Pabrik* (`Terverifikasi`, `Perlu Cek Manual`, `Tidak Terverifikasi`).
2. **Pemeriksaan Interaksi (*Interaction Inspection*):** Memastikan alur interaksi pengguna berjalan lancar melalui indikator *Live Sync 3s*, tampilan waktu update terakhir, indikator ketajaman *Laplacian* pada bidikan webcam, serta tombol `Lihat di Peta` dan `Scan Ulang di Pabrik` yang saling terhubung antar-tab.
3. **Balancing the Experience:** Menyeimbangkan ketelitian verifikasi dengan kemudahan operasional—operator kebun tidak dibebani duplikasi log karena sistem menggabungkan data per pohon, sementara petugas pabrik dapat memilih mode *Auto-Scan Webcam*, *Upload Foto*, atau *Uji Cepat 1-Klik*.
4. **Overriding the Intelligence (*Human-in-the-Loop*):** Jika hasil pencocokan SIFT berada pada zona abu-abu (`42% – 65%` / `PERLU_CEK_MANUAL`), sistem menahan keputusan otomatis dan memberi kendali penuh kepada petugas sortasi pabrik melalui tombol **`Setujui`** atau **`Tolak`** pada Buku Pencatatan Verifikasi Pabrik (`/api/mill/review`) sebelum mengubah status pohon.
5. **Creating New Intelligence:** Hasil validasi dan registrasi citra baru secara otomatis memperbarui `sift_features_cache.json` dan `tbs_log_cache.json`, memperkaya basis pengetahuan visual kebun untuk proses pencocokan selanjutnya.

### 4.2 Hasil Pengujian Verification, Validation (VnV) & User Acceptance Testing (UAT)
| No | Skenario Uji (VnV / UAT) | Prosedur Pengujian | Hasil yang Diharapkan | Hasil Aktual & Status |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **Sinkronisasi Ingest Real-Time (RD1 → RPL)** | Mengirimkan batch data dari modul Rafael ke `POST /api/ingest/tbs` via jaringan Wi-Fi lokal. | Data dan citra `Base64` tersimpan di `/uploads/`, `tbs_cache.json`, dan `tbs_stream_log`. | **Lulus** (77 data terbaru dengan 3 kategori: 47 `BELUM MATANG`, 14 `MATANG`, 16 `TERLALU MATANG` diterima utuh). |
| 2 | **Validasi Akurasi Label Kematangan UI (UAT)** | Membandingkan label `TBS_014` (`BELUM MATANG`) pada API dan tampilan kartu/peta dashboard. | Dashboard membedakan warna & label `Belum Matang`, `Matang`, dan `Terlalu Matang` secara tepat. | **Lulus** (`TBS_014` tampil sebagai *Belum Matang* berwarna biru; bug substring `"MATANG"` teratasi). |
| 3 | **Penggabungan Pohon & Peta 2D Offline** | Membuka `http://localhost:8000` pada Tab Pemeliharaan Kebun. | Data se-pohon digabung menjadi 1 titik & 1 kartu dengan garis barisan `R01–R10` dan modal timeline. | **Lulus** (Seluruh titik pohon & riwayat update tergabung rapi tanpa duplikat). |
| 4 | **Notifikasi Panen & Radar Peta 2D** | Menerima data baru / perubahan status menjadi `MATANG`. | Muncul *Toast* pop-up, suara chime, badge lonceng, dan gelombang radar hijau di Peta 2D. | **Lulus** (Notifikasi dan sorotan titik aktif otomatis). |
| 5 | **Scan Verifikasi Pabrik Positif (SIFT)** | Memindai sampel tandan terdaftar dengan simulasi rotasi `15°` pada Tab Scan Verifikasi Pabrik. | Keputusan `TERVERIFIKASI`, tampil garis SIFT & *Heatmap*, log pohon berubah ke `TERVERIFIKASI_PABRIK`. | **Lulus** (Skor **98,5%**, **217** titik inlier SIFT, rotasi `-15,0°`). |
| 6 | **Penolakan Objek Asing & Override Manual** | Menguji citra objek asing luar kebun serta tombol `Setujui`/`Tolak` pada review manual. | Objek asing ditolak (`TIDAK_TERVERIFIKASI`); review manual memperbarui buku pencatatan dan log pohon. | **Lulus** (Skor objek asing **34,07%** dengan **0** inlier SIFT; review manual berfungsi). |
