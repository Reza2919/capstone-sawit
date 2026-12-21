# Virtual RFID Sawit - Sistem Ketertelusuran Berbasis Biometrik Alamiah & Edge-AI

> **Proyek Riset Capstone & Lomba Riset Mahasiswa BPDPKS 2026**  
> **Institusi:** Universitas Trisakti, Jakarta  
> **Bidang Riset:** Pasca Panen & Pengolahan  
> **Penanggung Jawab RPL & Integrasi:** Nuzurul Haqi Fadillah (NIM: 064002300022)

---

## 🌴 Gambaran Umum Proyek
Sistem ini merupakan solusi inovatif untuk memenuhi regulasi ketat **European Union Deforestation Regulation (EUDR)** dan sertifikasi **Indonesian Sustainable Palm Oil (ISPO)** tanpa menggunakan label fisik/RFID paku baja yang mahal dan merusak mesin pabrik (*Zero Consumable Cost*).

Sistem bekerja dengan memindai tandan buah segar (TBS) sawit dari wahana drone pada jarak terbang aman ($1.5 - 3.0\text{ meter}$), mengekstrak karakteristik fisik bawaan (kerapatan brondolan, rasio bentuk, dan tekstur eksokarp via GLCM multi-titik RoI 10 cm), lalu mengikatnya dengan titik koordinat WGS84 menjadi identitas digital deterministik **Virtual RFID (Bio-UID)** berbasis standar RFC 4122 (UUIDv5) secara luring (*offline-first*).

---

## 🚀 Fitur Utama Sesuai Proposal

### 1. Progressive Web App (PWA) Offline-First
* **Berjalan 100% Luring:** Dilengkapi *Service Worker* dan *local cache*, aplikasi dapat dimuat dalam waktu $< 2$ detik di perkebunan tanpa sinyal seluler (*blank spot area*).
* **3 Portal Pengguna Terintegrasi:**
  1. **Portal Kebun & Drone:** Visualisasi peta spasial EPSG:4326 (WGS84), poligon batas kebun EUDR, titik koordinat pohon, telemetri drone (MAVLink), simulasi kamera cerdas Edge-AI YOLO Nano INT8, fusi jarak laser ToF vs visual pinhole, dan pembangkitan Bio-UID.
  2. **Portal Mandor TPH:** Pencatatan tandan yang dipanen di Tempat Pengumpulan Hasil, verifikasi nomor STD-B petani swadaya, dan penerbitan manifes logistik truk angkut.
  3. **Portal Sortasi Pabrik (PKS):** Verifikasi keaslian buah di stasiun penerimaan menggunakan algoritma *Set-to-Set Matching* berbasis *Cosine Similarity* ($\ge 85\%$) dengan normalisasi iluminasi CLAHE (kebal lampu pabrik 200–500 lux) dalam durasi $< 2$ detik per tandan.

### 2. Backend FastAPI (Edge-AI Raspberry Pi 4/5)
* Menyediakan REST API lokal berkinerja tinggi (waktu respons $< 200\text{ ms}$).
* Integrasi telemetri MAVLink UART (`GLOBAL_POSITION_INT` & `ATTITUDE`).
* Modul kriptografi UUIDv5 (Bio-UID) dengan waktu pembangkitan $< 10\text{ ms}$ (*zero collision*).
* Ekspor basis data geospasial terstandarisasi format GeoJSON ($\le 50\text{ KB}$) untuk audit kepatuhan EUDR.

### 3. Autostart Systemd Daemon
* Berkas unit `virtual-rfid.service` untuk konfigurasi autostart otomatis di Linux begitu daya drone/Raspberry Pi aktif (*boot-to-service* $< 45$ detik).

### 4. Laman Autentikasi Multi-Aktor (Role-Based Access Control)
* Dilengkapi laman login aman yang mendukung mode **luring (offline-first)**.
* Tersedia tombol **1-Click Demo Login** dan autentikasi form:
  * **Admin Sistem** (`admin` / `admin123`): Akses penuh ke seluruh portal, database, telemetri, dan ekspor GeoJSON.
  * **User: Operator Kebun & Drone** (`user_kebun` / `kebun123`): Fokus pada Portal 1 (peta, telemetri drone, pemindaian TBS, Bio-UID).
  * **User: Mandor TPH** (`user_tph` / `tph123`): Fokus pada Portal 2 (inventarisasi TBS, nomor STD-B, penerbitan manifes truk).
  * **User: Petugas Sortasi Pabrik** (`user_pabrik` / `pabrik123`): Fokus pada Portal 3 (verifikasi Set-to-Set Re-ID & filter CLAHE).
  * **User: Petani Swadaya** (`user` / `user123`): Tampilan monitoring data pohon dan kebun.
* Fitur logout, profil chip pengguna, dan persistensi sesi aman di `localStorage`.

---

## 📂 Struktur Direktori Proyek

```
virtual-rfid-sawit/
├── server.js                      # Server runner mandiri (Node.js) untuk pengujian instan di Windows
├── README.md                      # Dokumentasi teknis & panduan operasional
├── frontend/                      # Progressive Web App (Offline-First)
│   ├── index.html                 # Antarmuka responsif Tailwind CSS & 3 Portal
│   ├── app.js                     # Logika peta Leaflet, telemetri, inspeksi, dan Re-ID
│   ├── sw.js                      # Service Worker untuk caching aset luring
│   └── manifest.json              # Web App Manifest untuk instalasi mobile/tablet
└── backend/                       # Layanan Backend FastAPI untuk Raspberry Pi
    ├── main.py                    # Aplikasi utama FastAPI & rute endpoint REST API
    ├── requirements.txt           # Dependensi Python
    ├── database/
    │   └── schema.sql             # Skema basis data SpatiaLite / SQLite
    ├── services/
    │   ├── bio_uid.py             # Generator Bio-UID UUIDv5 RFC 4122 deterministik
    │   ├── matcher.py             # Set-to-Set Cosine Similarity & normalisasi CLAHE
    │   └── mavlink_handler.py     # Parser telemetri serial MAVLink UART
    └── systemd/
        └── virtual-rfid.service   # Konfigurasi autostart Linux daemon
```

---

## 💻 Cara Menjalankan Aplikasi

### Opsi A: Pengujian Cepat di Laptop / Windows (Node.js)
Karena Node.js sudah tersedia di sistem operasi Anda, jalankan server pengujian mandiri:
```powershell
cd C:\Users\araakie\.gemini\antigravity\scratch\virtual-rfid-sawit
node server.js
```
Buka peramban (*browser*) Anda di:
👉 **`http://localhost:8000`**

### Opsi B: Penerapan di Komputer Tepi Drone (Raspberry Pi 4 / 5)
1. Salin folder proyek ke Raspberry Pi:
   ```bash
   cd /home/pi/virtual-rfid-sawit/backend
   pip3 install -r requirements.txt
   ```
2. Jalankan server FastAPI:
   ```bash
   python3 -m uvicorn main:app --host 0.0.0.0 --port 8000
   ```
3. Pasang layanan autostart otomatis:
   ```bash
   sudo cp systemd/virtual-rfid.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable virtual-rfid.service
   sudo systemctl start virtual-rfid.service
   ```

---

## 🎯 Hubungan dengan Rumusan Masalah Riset

| Masalah | Deskripsi Kebutuhan | Implementasi dalam Aplikasi ini |
| :---: | :--- | :--- |
| **Masalah 1** | Modul kamera cerdas hemat daya & autostart | Service autostart `virtual-rfid.service`, UI monitoring kesehatan CPU ($< 80^\circ\text{C}$), FPS $\ge 10$. |
| **Masalah 2** | Ekstraksi biometrik multi-titik RoI 10 cm & GLCM | Tampilan viewfinder kamera cerdas, RoI apikal/median/basal, ekstraksi fitur tekstur GLCM. |
| **Masalah 3** | Fusi sensor jarak ToF, visual pinhole, & MAVLink WGS84 | Tampilan HUD MAVLink online, kalkulasi jarak Kalman Filter, koordinat Cartesian kanopi lokal. |
| **Masalah 4** | Virtual RFID (Bio-UID UUIDv5) & SpatiaLite GeoJSON | Generator UUIDv5 instan ($< 10\text{ ms}$), skema SpatiaLite, dan tombol ekspor GeoJSON EUDR ($< 50\text{ KB}$). |
| **Masalah 5** | Verifikasi Re-ID di Pabrik PKS ($< 2$ detik, $\ge 85\%$) | Portal Sortasi Pabrik PKS dengan Set-to-Set Matching, filter CLAHE, dan badge keputusan otomatis. |
