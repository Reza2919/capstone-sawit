# 🔄 Rantai Nilai & Proses Bisnis Ketertelusuran (Traceability to Plantation / TTP)

Proyek **PalmTag** merevolusi sistem ketertelusuran sawit rakyat melalui penerapan **Biometrik Alamiah sebagai Pengganti RFID Fisik**. Sistem ini menjamin kepatuhan penuh terhadap standar keberlanjutan global **EUDR (European Union Deforestation Regulation / Regulation EU 2023/1115)** dan sertifikasi ISPO/RSPO tanpa memerlukan penancapan benda asing pada buah.

---

## 1. Konsep Dasar Ketertelusuran Sawit (TTP vs TTM)
* **Traceability to Mill (TTM):** Pelacakan aliran CPO dari Pabrik Pengolahan (PKS) ke fasilitas pengilangan (*refinery*). Ini sudah umum dicapai oleh perusahaan besar.
* **Traceability to Plantation (TTP):** Pelacakan mundur dari PKS hingga ke **tingkat pohon dan blok kebun petani (Plantation)**. EUDR mewajibkan data nama petani, nomor register budidaya (STD-B), titik koordinat GPS presisi, dan batas poligon kebun (GeoJSON). **Di sinilah letak inovasi Modul PalmTag.**

---

## 2. Diagram Alir Rantai Nilai Ketertelusuran (End-to-End Value Chain)

```mermaid
flowchart TD
    %% Styling Class Definitions
    classDef startEnd fill:#0f172a,stroke:#0f172a,color:#ffffff,stroke-width:2px;
    classDef droneProc fill:#f0f9ff,stroke:#0284c7,color:#0f172a,stroke-width:1.5px;
    classDef farmProc fill:#f0fdf4,stroke:#16a34a,color:#0f172a,stroke-width:1.5px;
    classDef logProc fill:#fffbeb,stroke:#d97706,color:#0f172a,stroke-width:1.5px;
    classDef millProc fill:#faf5ff,stroke:#7c3aed,color:#0f172a,stroke-width:1.5px;
    classDef decision fill:#fef9c3,stroke:#ca8a04,color:#713f12,stroke-width:1.5px;
    classDef reject fill:#fef2f2,stroke:#dc2626,color:#991b1b,stroke-width:1.5px;
    classDef db fill:#ede9fe,stroke:#6d28d9,color:#4c1d95,stroke-width:1.5px;
    classDef success fill:#15803d,stroke:#166534,color:#ffffff,stroke-width:2px;

    Start([MULAI: Misi Patroli Drone]):::startEnd --> Scan

    subgraph Phase1 ["FASE 1: Di Pohon (Inisiasi Identitas Digital)"]
        Scan[Kamera Full HD & ToF Memindai Tajuk Pohon]:::droneProc
        Scan --> CheckRipe{"Buah Matang Terdeteksi?"}:::decision
        CheckRipe -- Tidak --> NextTree[Lanjut Patroli ke Pohon Berikutnya]:::droneProc
        CheckRipe -- Ya --> Hover[Drone Hover Stabil Jarak Aman 1.5 - 2.0 m]:::droneProc
        Hover --> ExtractBio[Ekstraksi Biometrik RoI 10 cm: Kerapatan, Kontur, GLCM]:::droneProc
        ExtractBio --> DualRange[Dual Ranging ToF + GPS WGS84 & Cartesian X,Y,Z]:::droneProc
        DualRange --> GenUID[Pembangkitan Bio-UID via Hash Kriptografi UUIDv5]:::droneProc
        GenUID --> SaveDB[(Simpan ke Database SpatiaLite: Status READY_TO_HARVEST)]:::db
    end

    subgraph Phase2 ["FASE 2: Di Kebun / TPH (Verifikasi Panen Fisik)"]
        SaveDB --> Harvester[Pemanen Melihat Peta PWA & Memotong Buah Matang ke TPH]:::farmProc
        Harvester --> CaptureTPH[Mandor Foto Tandan di TPH via Kamera PWA RoI 10 cm]:::farmProc
        CaptureTPH --> VerifyBio{"Similarity Biometrik >= 85%?"}:::decision
        VerifyBio -- Tidak --> RejectFarm[TOLAK: Peringatan Buah Anomali / Tidak Sah]:::reject
        VerifyBio -- Ya --> MarkHarvest[Update Status: HARVEST_VERIFIED + Timestamp Panen]:::farmProc
    end

    subgraph Phase3 ["FASE 3: Pengangkutan Truk (Digital Manifest)"]
        MarkHarvest --> BatchTruck[Tandan Dimuat ke Bak Truk Pengangkut]:::logProc
        BatchTruck --> GenManifest[PWA Menerbitkan QR Code Manifest Batch & Poligon EUDR]:::logProc
        GenManifest --> DriverPass[Sopir Membawa QR Manifest sebagai Pas Jalan Digital]:::logProc
    end

    subgraph Phase4 ["FASE 4: Di Pabrik Kelapa Sawit (Weighbridge & Sortasi)"]
        DriverPass --> ScanGate[Jembatan Timbang PKS Scan QR Manifest Truk]:::millProc
        ScanGate --> SpotCheck[Stasiun Sortasi: Kamera PKS Foto Acak 2-3 Tandan]:::millProc
        SpotCheck --> MatchMill{"Sampel Biometrik Cocok dengan Manifest?"}:::decision
        MatchMill -- Tidak --> RejectMill[KARANTINA: TBS Ditolak / Non-EUDR]:::reject
        MatchMill -- Ya --> AcceptCPO[Diterima: Masuk Jalur Segregated Certified CPO]:::millProc
    end

    AcceptCPO --> EndProcess([SELESAI: Pengolahan CPO 100% Bebas Benda Asing]):::success

    style Phase1 fill:#f8fafc,stroke:#94a3b8,stroke-width:1.5px,stroke-dasharray: 4 4;
    style Phase2 fill:#f8fafc,stroke:#94a3b8,stroke-width:1.5px,stroke-dasharray: 4 4;
    style Phase3 fill:#f8fafc,stroke:#94a3b8,stroke-width:1.5px,stroke-dasharray: 4 4;
    style Phase4 fill:#f8fafc,stroke:#94a3b8,stroke-width:1.5px,stroke-dasharray: 4 4;
```

---

## 3. Penjelasan Rinci Proses Bisnis 4 Fase

### Fase 1: Di Pohon (Inisiasi Identitas Digital oleh Drone)
1. **Patroli Udara Jarak Aman:** Drone berpatroli pada jarak aman $1.5 - 3\text{ meter}$ dari tajuk pohon sawit.
2. **Deteksi & Standardisasi:** Model Edge-AI YOLO Nano pada Raspberry Pi mendeteksi tandan matang dan mengisolasi area tandan dengan normalisasi *Region of Interest* (RoI) diameter $10\text{ cm}$.
3. **Ekstraksi Ciri Biometrik:** Sistem mengekstrak ciri morfologis tandan: kerapatan brondolan tampak, rasio aspek kontur, dan tekstur eksokarp berbasis GLCM.
4. **Estimasi Posisi Ganda:**
   - *Offline:* Sensor Time-of-Flight (ToF VL53L1X) mengukur jarak target presisi milimeter.
   - *Online:* Telemetri MAVLink dari Flight Controller menyuplai data posisi wahana (Latitude, Longitude, Altitude AGL, Heading).
   - Sistem mencatat koordinat global **GPS WGS84** dan sistem koordinat **Cartesian lokal $(X, Y, Z)$** kanopi pohon.
5. **Pembangkitan Bio-UID:** Sistem menghasilkan identitas digital `UUIDv5` unik dan menyimpannya di SQLite/SpatiaLite lokal dengan status `READY_TO_HARVEST`.

### Fase 2: Di Kebun / TPH (Verifikasi Panen oleh Petani)
1. **Pemanduan Rute Panen:** Pemanen (*harvester*) membuka aplikasi PWA di ponsel (tersinkronisasi via WiFi lokal modul). Peta interaktif memandu pemanen menuju pohon-pohon yang memiliki buah siap panen.
2. **Pemotongan & Pengumpulan:** Tandan buah dipotong dan diletakkan di Tempat Pengumpulan Hasil (TPH).
3. **Verifikasi Foto di Darat:** Mandor membuka fitur verifikasi pada kamera PWA, memotret tandan dengan panduan *overlay* lingkaran diameter $10\text{ cm}$.
4. **Pencocokan Biometrik (*Feature Matching*):** Algoritma *cosine similarity* membandingkan vektor ciri tandan di tanah dengan Bio-UID pohon tersebut. Jika kemiripan $\ge 85\%$ dan koordinat GPS mandor berada di dalam radius kebun, status diperbarui menjadi `HARVEST_VERIFIED`.

### Fase 3: Pengangkutan (Digital Manifest Truk)
1. **Pengelompokan (Batching):** Seluruh tandan terverifikasi dimuat ke dalam truk pengangkut TBS.
2. **Penerbitan Digital Manifest:** Aplikasi PWA membundel seluruh Bio-UID tandan di dalam truk tersebut menjadi **Surat Pengantar TBS Digital (*Digital Consignment Note*)**.
3. **QR Code Batch Terenkripsi:** Sopir truk membawa manifest dalam bentuk QR Code terenkripsi di smartphone, yang memuat ringkasan ID Petani, jumlah tandan, estimasi berat, stempel waktu panen, dan tautan file poligon lahan (GeoJSON) kepatuhan EUDR.

### Fase 4: Di Pabrik Kelapa Sawit (Weighbridge & Stasiun Sortasi)
1. **Validasi di Jembatan Timbang (*Weighbridge*):** Petugas timbang memindai QR Manifest supir truk. Sistem PKS langsung memvalidasi keabsahan data TTP dan legalitas batas poligon lahan bebas deforestasi.
2. **Uji Petik Sortasi (*Spot-Check* Biometrik):** Di stasiun pembongkaran (*loading ramp*), petugas sortasi mengambil foto sampel acak (2–3 tandan) menggunakan kamera sortasi pabrik. Sistem mencocokkan biometrik visual tandan dengan *Bio-UID* di manifest.
3. **Segregasi Jalur CPO:** Buah yang lolos verifikasi dialirkan ke lini pengolahan **Segregated Certified CPO** bernilai jual tinggi. Jika terdapat buah curian atau buah dari kawasan ilegal, sistem akan menandai anomali dan menolak lot tersebut.

---

## 4. Dampak Ekonomi dan Operasional
* **Petani Swadaya:** Terhindar dari sanksi pemblokiran pasar Uni Eropa tanpa perlu membeli modul RFID fisik atau tag berulang per panen (Zero OpEx).
* **Pabrik Kelapa Sawit:** Memenuhi persyaratan audit kepatuhan regulasi EUDR secara otomatis, mempermudah segregasi CPO berkelanjutan, dan terhindar dari kerusakan mesin bernilai miliaran rupiah akibat paku keras.
