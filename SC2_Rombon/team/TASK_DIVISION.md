# 👥 Pembagian Tugas Tim — PalmTag Smart Vision & Ranging Pod

> **Kelompok Capstone Design Project Informatika — Universitas Trisakti (4 Anggota)**  
> **Judul Proyek:** *Penerapan Biometrik Alamiah sebagai Pengganti RFID pada Sistem Ketelusuran Tandan Buah Sawit Rakyat Berbasis Edge-AI.*

---

## 🏛️ Struktur Tim & Fokus Pengembangan

Karena kelompok kita **tidak** bertugas merakit wahana drone dari nol (wahana disediakan oleh kelompok/mitra eksternal), seluruh anggota tim sepenuhnya difokuskan untuk merancang, merakit, dan memprogram **Modul Payload Cerdas (*Smart Vision & Ranging Pod*)**.

* **🧠 Sistem Cerdas (SC — 2 Anggota):**
  - **SC 1 (Muhammad Reza Sugiarto):** Membangun algoritma visi komputer (*Computer Vision* dengan *Triplet-Loss Technique*) khusus untuk ekstraksi ciri biometrik alamiah (kerapatan buah, tekstur GLCM, kontur bentuk) pada RoI diameter $10\text{ cm}$ sebagai fondasi *Virtual RFID* (Ketertelusuran Murni).
  - **SC 2 (Yustianas Rombon - Ketua):** Mengembangkan algoritma estimasi jarak ganda (*offline* via sensor ToF VL53L1X dan skala visual *pinhole*, serta *online* via telemetri MAVLink) dan memetakan koordinat Cartesian lokal kanopi $(X, Y, Z)$ ke koordinat GPS global WGS84.
* **📊 Rekayasa Data (RD — 1 Anggota):**
  - **RD 1 (Rafael Gala Herlambang):** Merancang mesin pembangkitan Bio-UID (UUIDv5 kriptografis), mengelola basis data relasional-spasial lokal (SQLite/SpatiaLite), format poligon GeoJSON kepatuhan EUDR.
* **⚙️ Rekayasa Perangkat Lunak (RPL — 1 Anggota):**
  - **RPL (Nuzurul Haqi Fadillah):** Membangun aplikasi web responsif *offline-first* (PWA) untuk antarmuka petani/mandor, membangun *bridge* komunikasi MAVLink dengan Flight Controller dan backend FastAPI.

> **🤝 KOLABORASI PERAKITAN ENCLOSURE & HARDWARE:**  
> Pemilihan housing sensor ToF berfilter optik, bracket dudukan kamera, bodi enclosure pod siap pakai, peredam getaran (*anti-vibration mount*), serta kegiatan perakitan fisik (pengkabelan, penyolderan, pengujian catu daya UBEC) **dikerjakan bersama-sama oleh ke-4 anggota tim** secara gotong royong.

---

## 📋 Matriks Pembagian Tugas Spesifik (4 Anggota)

| No | Nama | NIM | Divisi | Peran Spesifik dalam Proyek *Smart Pod* |
|:---:|:---|:---|:---:|:---|
| **1** | **Yustianas Rombon** *(Ketua)* | 064002300015 | Sistem Cerdas (SC 2) | **Spatial Positioning & Dual Ranging:** Mengembangkan estimasi jarak ganda (*offline* ToF VL53L1X + visual scale, dan *online* telemetri MAVLink) serta pemetaan sistem koordinat ganda (GPS WGS84 + Cartesian lokal kanopi). |
| **2** | **Muhammad Reza Sugiarto** | 064002300035 | Sistem Cerdas (SC 1) | **Edge-AI & Biometric Vision:** Membangun algoritma visi komputer (berbasis *Triplet-Loss*) pada Raspberry Pi khusus untuk ekstraksi ciri biometrik alamiah dengan standardisasi RoI $10\text{ cm}$ sebagai basis *Virtual RFID* (fokus murni pada ketertelusuran/Traceability). |
| **3** | **Rafael Gala Herlambang** | 064002300036 | Rekayasa Data (RD 1) | **Virtual RFID Engine, Geodatabase & Tree Re-ID:** Membangun pembangkitan Bio-UID (UUIDv5), mengelola database spasial SpatiaLite, skema poligon kebun GeoJSON EUDR. |
| **4** | **Nuzurul Haqi Fadillah** | 064002300022 | Rekayasa Perangkat Lunak (RPL) | **Software Engineering (Fullstack & Telemetry):** Membangun aplikasi web offline-first (PWA) untuk antarmuka petani, mengelola backend FastAPI, komunikasi MAVLink drone. |

---

## ⏱️ Alur Kerja Modul saat di Udara hingga ke Pabrik (Pipeline)

1. **(Haqi - RPL):** Drone terbang menyusuri baris tanaman. Modul membaca data telemetri navigasi (Latitude, Longitude, Altitude AGL, Heading) dari Flight Controller via serial MAVLink.
2. **(Reza - SC 1):** Kamera modul diarahkan ke tandan sawit dan mengambil citra (fokus pada *Traceability*).
3. **(Yustianas - SC 2):** Sensor ToF membaca jarak aman ($1.5 - 2.5\text{ meter}$). Modul mengirim sinyal MAVLink ke drone untuk melayang stabil (*hover*) selama 1 detik.
4. **(Reza - SC 1):** Sistem melakukan crop normalisasi RoI diameter $10\text{ cm}$ dan mengekstrak vektor ciri biometrik alamiah (tekstur GLCM, kerapatan brondolan) menggunakan algoritma *Triplet-Loss*.
5. **(Yustianas - SC 2):** Mengalkulasikan koordinat pohon WGS84 GPS dan posisi Cartesian lokal $(X, Y, Z)$ pada kanopi pohon.
6. **(Rafael - RD 1):** Mesin Virtual RFID membangkitkan `Bio-UID` via hash UUIDv5 dan menyimpan catatan ke basis data spasial lokal SpatiaLite dengan status `READY_TO_HARVEST`.
7. **(Haqi - RPL):** Sistem mengirim sinyal MAVLink ke drone: *"Pemindaian selesai, silakan lanjut ke pohon berikutnya"*.
8. **(Haqi - RPL):** Petani membuka HP (terhubung WiFi lokal modul), melihat peta panen di PWA, memanen tandan, melakukan verifikasi foto biometrik di TPH, dan menerbitkan Digital Manifest QR Code untuk supir truk menuju jembatan timbang PKS.
