# RENCANA ANGGARAN BIAYA (RAB) RISET BPDP
## Program Lomba Riset Sawit, Kakao, dan Kelapa 2026–2027
### Fokus: Rancang Bangun Modul Cerdas (*Smart Vision & Ranging Pod*) untuk Ketertelusuran Biometrik Sawit

Anggaran biaya riset ini telah disesuaikan secara ketat dengan **Batasan Masalah Proposal (Bab 1.4)** di mana wahana drone (rangka, motor brushless, baterai propulsi, dan avionik) disediakan oleh fasilitas lab / tim eksternal. Seluruh alokasi anggaran **100% difokuskan pada rancang bangun modul cerdas yang ditempelkan ke drone, sensor pendukung, dataset biometrik sawit, dan pengujian lapangan**.

Komposisi persentase telah memenuhi batas ketetapan **Panduan Teknis Lomba Riset BPDP (BAB VI & Lampiran 7)** dengan plafon pendanaan **Rp 20.000.000**:
- **Peralatan penunjang:** 30,0% *(ketetapan: 20–30%)*
- **Bahan habis pakai:** 40,0% *(ketetapan: 30–40%)*
- **Perjalanan:** 15,0% *(ketetapan: maks. 15%)*
- **Lain-lain:** 15,0% *(ketetapan: maks. 15%)*

---

### TABEL 1. FORMAT RINGKASAN ANGGARAN BIAYA (BAB VI)

| No | Jenis Pengeluaran | Persentase Pendanaan | Estimasi Biaya (Rp) |
|:---:|:---|:---:|:---|
| 1 | **Peralatan penunjang** *(Board Edge-AI Raspberry Pi 5, modul kamera CSI resmi, sensor jarak laser ToF, GPS WGS84, adaptor resmi 27W & UBEC, antarmuka telemetri, dan instrumen kalibrasi)* | 30% | Rp 6.000.000 |
| 2 | **Bahan habis pakai** *(Sampel fisik TBS sawit, dataset citra anotasi biometrik per-image, baterai mandiri modul, peredam getaran silikon, housing & enclosure sensor pod siap pakai, dan bahan fabrikasi)* | 40% | Rp 8.000.000 |
| 3 | **Perjalanan** *(Transportasi operasional & konsumsi tim dari Jakarta ke Kebun IPB Jonggol Bogor untuk akuisisi citra & uji lapangan)* | 15% | Rp 3.000.000 |
| 4 | **Lain-lain** *(Langganan cloud GPU pelatihan AI, sewa server VPS backend PWA & database Bio-UID, administrasi laporan, publikasi ilmiah & pendaftaran HKI)* | 15% | Rp 3.000.000 |
| | **TOTAL KESELURUHAN** | **100%** | **Rp 20.000.000** |

---

### TABEL 2. FORMAT RINCIAN KEBUTUHAN DANA RISET (LAMPIRAN 7)

#### 1. Peralatan Penunjang (30%)

| Material | Justifikasi Pemakaian | Kuantitas | Harga Satuan (Rp) | Jumlah (Rp) |
|:---|:---|:---:|:---:|:---:|
| **Raspberry Pi 5 (RAM 8GB) Dev Board & Active Cooler** | Komputer mikro Edge-AI utama pada modul untuk komputasi onboard, pemrosesan citra digital, inferensi ekstraksi ciri biometrik tandan sawit, dan estimasi koordinat. | 1 unit | Rp 3.300.000 | Rp 3.300.000 |
| **Kamera Resmi Raspberry Pi Camera Module V2 (8MP IMX219)** | Sensor kamera optik digital resmi resolusi tinggi antarmuka pita CSI untuk akuisisi citra kanopi dan tandan buah sawit dari modul pod yang terpasang di drone. | 1 unit | Rp 795.000 | Rp 795.000 |
| **MicroSD High Endurance 128GB (SanDisk Extreme A2 V30)** | Media penyimpanan berkecepatan tinggi tahan guncangan (R:190MB/s W:90MB/s) untuk OS Linux, bobot model AI, database SpatiaLite, serta logging citra lapangan. | 1 unit | Rp 385.000 | Rp 385.000 |
| **Sensor Jarak Laser ToF VL53L1X (Dual Sensor)** | Sensor pengukur jarak laser Time-of-Flight ganda untuk kalibrasi visual ground-truth jarak kanopi dan normalisasi ukuran RoI biometrik tandan. | 2 unit | Rp 95.000 | Rp 190.000 |
| **Modul GPS Ublox Neo-M8N with Compass** | Sensor GNSS mandiri modul untuk akuisisi koordinat geospasial pohon sawit berstandar WGS84 secara independen (kepatuhan regulasi EUDR). | 1 unit | Rp 260.000 | Rp 260.000 |
| **Adaptor Daya Resmi 27W USB-C & Modul UBEC Step-Down 5V 5A** | Adaptor daya 27W resmi untuk kestabilan bench-test lab dan regulator UBEC 5V 5A penurun tegangan baterai drone menyuplai Raspberry Pi dan sensor. | 1 set | Rp 370.000 | Rp 370.000 |
| **Modul Interface Telemetri UART & USB-to-TTL Adapter** | Antarmuka jembatan serial UART dan konverter TTL untuk komunikasi data posisi drone ke Raspberry Pi dan pemantauan realtime ground station. | 1 set | Rp 250.000 | Rp 250.000 |
| **Digital Caliper, Lux Meter, & Target Kalibrasi Optik** | Instrumen ground-truth kalibrasi dimensi fisik tandan buah sawit (diameter), pengukur intensitas cahaya (lux), dan papan target kalibrasi distorsi optik kamera. | 1 set | Rp 300.000 | Rp 300.000 |
| **Kabel Antarmuka CSI Shielded & Kabel Interkoneksi Modul** | Kabel data pita CSI berpelindung interferensi elektromagnetik dan set kabel jumper konektor antarsensor modul pod. | 1 set | Rp 150.000 | Rp 150.000 |
| **SUB TOTAL (Rp)** | | | | **Rp 6.000.000** |

#### 2. Bahan Habis Pakai (40%)

| Material | Justifikasi Pemakaian | Kuantitas | Harga Satuan (Rp) | Jumlah (Rp) |
|:---|:---|:---:|:---:|:---:|
| **Pengadaan Sampel Fisik Tandan Buah Segar (TBS) Sawit** | Pembelian sampel tandan sawit fisik utuh (5 mentah, 5 matang, 5 lewat matang) dari pekebun mitra untuk pengujian morfologi laboratorium, uji spektral warna, dan durabilitas ciri biometrik. | 15 tandan | Rp 100.000 | Rp 1.500.000 |
| **Pengadaan Dataset Citra Biometrik TBS (Sampling Per-Image)** | Biaya kompensasi petani mitra kebun dan tenaga lapang untuk pengambilan 700 sampel citra close-range multi-sudut dan multi-pencahayaan per tandan, termasuk anotasi RoI dan label kematangan untuk AI. | 700 citra | Rp 5.000 | Rp 3.500.000 |
| **Baterai Mandiri Modul Payload (Power Bank PD 65W High-Current)** | Sumber daya mandiri khusus modul Edge-AI Raspberry Pi selama pengujian bench-test dan uji gantung (agar modul tidak membebani sistem kelistrikan avionik drone) dengan degradasi cycle pakai. | 2 unit | Rp 550.000 | Rp 1.100.000 |
| **Housing Sensor ToF, Bracket Mount Kamera, & Enclosure Pod Siap Pakai** | Komponen fisik jadi (*ready-made*) berupa housing pelindung optik sensor ToF ganda, bracket dudukan kamera, dan bodi enclosure pod siap pakai untuk melindungi sensor dan board modul dari getah/debu kebun tanpa proses cetak 3D mandiri. | 1 paket | Rp 700.000 | Rp 700.000 |
| **Damping Balls Silikon & Pelindung Kaca Lensa Kamera** | Bola karet silikon peredam getaran frekuensi tinggi dari motor drone ke kamera modul (*anti-jello damping*) dan kaca filter pelindung optik kamera dari getah sawit/debu. | 1 paket | Rp 300.000 | Rp 300.000 |
| **Bahan Penunjang Elektrikal & Fastener Perakitan Modul** | Kabel silikon AWG, timah solder, heatshrink, konektor I2C/UART, terminal board, serta set baut spacer kuningan/nylon M2 & M3 untuk perakitan mekanik modul. | 1 paket | Rp 500.000 | Rp 500.000 |
| **Paket Kuota Internet & Kartu SIM IoT Lapangan** | Akses internet seluler pada modul lapangan untuk transmisi telemetri daring, sinkronisasi data spasial cloud, dan pengujian dashboard PWA selama penelitian. | 4 paket | Rp 100.000 | Rp 400.000 |
| **SUB TOTAL (Rp)** | | | | **Rp 8.000.000** |

#### 3. Perjalanan (15%)

| Material | Justifikasi Pemakaian | Kuantitas | Harga Satuan (Rp) | Jumlah (Rp) |
|:---|:---|:---:|:---:|:---:|
| **Transportasi Operasional Lapangan (DKI Jakarta – Kab. Bogor PP)** | Sewa kendaraan operasional lapangan, BBM, dan tol dari Kampus Universitas Trisakti (Jl. Kyai Tapa No. 1, Grogol, Jakarta Barat) menuju Kebun Penelitian Kelapa Sawit (Kebun Percobaan IPB Jonggol, Jl. Terusan Jonggol, Singasari, Jonggol, Kab. Bogor 16830) untuk 4 kali kunjungan (akuisisi citra, kalibrasi sensor, uji coba modul di drone, dan validasi sistem) sesuai PMK SBM 2025. | 4 kali | Rp 500.000 | Rp 2.000.000 |
| **Konsumsi & Uang Harian Lapangan Tim Peneliti** | Dukungan konsumsi dan uang harian kegiatan lapangan bagi 4 mahasiswa peneliti selama 4 sesi pengujian modul di lokasi perkebunan sawit sesuai batas biaya masukan SBM 2025 (4 orang $\times$ 4 kunjungan). | 4 paket kunjungan | Rp 250.000 | Rp 1.000.000 |
| **SUB TOTAL (Rp)** | | | | **Rp 3.000.000** |

#### 4. Lain-lain (15%)

| Material | Justifikasi Pemakaian | Kuantitas | Harga Satuan (Rp) | Jumlah (Rp) |
|:---|:---|:---:|:---:|:---:|
| **Langganan Cloud GPU Server (Google Colab Pro / RunPod GPU)** | Komputasi cloud akselerasi GPU selama 3 bulan untuk pelatihan model deep learning YOLOv8 dan ekstraksi ciri biometrik dari ratusan dataset citra resolusi tinggi. | 3 bulan | Rp 300.000 | Rp 900.000 |
| **Sewa Cloud VPS & Domain Hosting** | Server hosting cloud untuk penyimpanan database SpatiaLite/PostgreSQL, endpoint REST API ketertelusuran, dan staging aplikasi PWA. | 4 bulan | Rp 150.000 | Rp 600.000 |
| **Administrasi, Penggandaan, Penjilidan & Materai** | Pengadaan materai legalitas surat pernyataan proposal, pencetakan logbook riset harian, form survei lapangan, serta penjilidan laporan kemajuan dan laporan akhir riset BPDP. | 1 paket | Rp 500.000 | Rp 500.000 |
| **Publikasi Artikel Ilmiah / Diseminasi Seminar & HKI** | Biaya registrasi diseminasi prosiding seminar nasional / jurnal ilmiah pascapanen sawit serta biaya pencatatan Hak Cipta perangkat lunak Virtual RFID & algoritma biometrik ke DJKI. | 1 paket | Rp 1.000.000 | Rp 1.000.000 |
| **SUB TOTAL (Rp)** | | | | **Rp 3.000.000** |

---

### TOTAL ANGGARAN KESELURUHAN (Rp): Rp 20.000.000
