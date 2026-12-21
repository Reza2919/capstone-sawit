# 🎯 Prompt PPT Ringkas (4 Slide) — Progres Jobdesk SC 2 (Yustianas Rombon)

Cocok untuk porsi presentasi individu dalam kelompok (padat, 1 slide = 1 gambar utama dari folder `ppt_assets_sc2/`).

---

## 🖼️ Pasangan Gambar untuk 4 Slide

| Slide | Fokus Isi Slide | Gambar dari Folder `ppt_assets_sc2/` |
| :---: | :--- | :--- |
| **Slide 1** | **Peran, Arsitektur & Algoritma Inti SC 2** | `01_arsitektur_modul_sc2.png` |
| **Slide 2** | **Dataset Dummy & Simulasi 2D Auto-Mapping Kebun Baru** | `03_simulasi_2d_auto_mapping_alur_drone.png` *(opsional tambah `02_peta_kebun_dan_kanopi_360.png`)* |
| **Slide 3** | **Hasil Evaluasi Akurasi Jarak (Kalman) & Spasial** | `05_perbandingan_akurasi_mae_rmse.png` *(opsional tambah `04_tracking_jarak_kalman_hover_lock.png`)* |
| **Slide 4** | **Integrasi Batch JSON ke RD 1 (Rafael) & Next Steps** | `06_integrasi_batch_json_ke_rafael.png` |

---

## 📋 PROMPT SIAP COPY-PASTE (4 Slide)

```text
Buatkan materi presentasi PowerPoint (PPT) yang ringkas, padat, dan visual sebanyak 4 slide saja (rasio 16:9, Bahasa Indonesia, poin-poin singkat & terukur) untuk bagian laporan progres individu dalam tim Capstone Design Project dengan detail berikut:

KONTEKS SINGKAT:
- Proyek Capstone: "Penerapan Biometrik Alamiah Tandan Buah Sawit sebagai Solusi Efektif Sistem Ketelusuran (Traceability) Berbasis Virtual RFID" (Kelompok PalmTag - Informatika Universitas Trisakti).
- Presenter: Yustianas Rombon (064002300015) — Ketua Tim & Divisi Sistem Cerdas 2 (SC 2: Spatial Positioning, Dual Ranging, & Adaptive Drone Path Planning).

SUSUN MENJADI TEPAT 4 SLIDE BERIKUT:

Slide 1 — Peran & Algoritma Inti SC 2 (Dual Ranging & Spatial Positioning)
- Identitas singkat di header: Yustianas Rombon (064002300015) — Divisi SC 2.
- 3 Algoritma Utama yang Dibangun:
  1) Dual Ranging & 2-State Kalman Filter: Menggabungkan jarak optik Pinhole Camera (dari ukuran BBox YOLO SC 1) dan sensor laser ToF VL53L1X dengan bobot dinamis (1/sigma^2) + outlier gating 3-sigma, sehingga tetap stabil dan otomatis fallback ke kamera saat laser silau matahari.
  2) Hover Lock Controller: Mengunci posisi aman pemotretan biometrik RoI 10 cm di jarak 1.5–2.5 m (stabil >= 1.0 detik) agar drone aman dari pelepah sawit.
  3) Pemetaan Koordinat Ganda (3D View-Ray & WGS84): Menghitung arah tandan pada tajuk 360 derajat (8 sektor mata angin + tinggi Z -> cartesian_id unik, misal NE-Z3.5) tanpa terpengaruh error GPS 1.5–3 m, sekaligus mencocokkan ID pohon terdekat di peta GeoJSON (Tree Re-ID).
- [Sediakan ruang gambar: 01_arsitektur_modul_sc2.png]

Slide 2 — Dataset Dummy & Simulasi 2D Auto-Mapping Kebun Baru
- Dataset Pengujian:
  - Geospasial Kebun Sawit (Tapung, Kampar, Riau — 1.98 ha, poligon EUDR, 259 pohon pola segitiga 9 m).
  - Simulator penerbangan 10 FPS (30 tandan uji, noise GPS 1.2 m, goyangan angin hover, & 3 kondisi cahaya: Indoor, Teduh, Terik Matahari).
- Inovasi Simulasi 2D Adaptive Plantation Auto-Mapping:
  - Saat pindah ke kebun baru (persegi miring, trapesium, L-shape, atau gambar poligon bebas), algoritma Rotating Calipers otomatis mendeteksi sudut baris optimal, memetakan titik pohon, menyusun rute drone pohon-ke-pohon (termasuk pemecahan Multi-Sortie baterai + RTL), serta menghasilkan file nyata (.geojson & MAVLink .waypoints).
- [Sediakan ruang gambar: 03_simulasi_2d_auto_mapping_alur_drone.png]

Slide 3 — Hasil Eksperimen & Evaluasi Akurasi Algoritma
- Tampilkan ringkasan metrik hasil benchmark secara jelas:
  - MAE Jarak Dual Fusion: 9.3 cm (Indoor) & 9.6 cm (Kanopi Teduh) -> memenuhi target akurasi < 10 cm (error saat HOVER_LOCK hanya ~6.2 cm).
  - Ketahanan Terik Matahari: Saat sensor ToF turun ke 2.8% akibat silau, sistem tidak gagal dan otomatis fallback ke Visual Pinhole (MAE 17.7 cm, Lock Rate 80%).
  - Akurasi Tree Re-ID: 100.0% tepat mencocokkan ID pohon di seluruh kondisi cuaca.
  - Akurasi Kanopi Lokal: Error sudut azimuth (theta) hanya 1.8 derajat – 1.9 derajat, error tinggi (Z) 8.6 – 10.1 cm, dan 19 Unit Tests otomatis lulus 100%.
- [Sediakan ruang gambar: 05_perbandingan_akurasi_mae_rmse.png]

Slide 4 — Integrasi Batch JSON ke RD 1 (Rafael) & Langkah Selanjutnya
- Integrasi Lintas Modul (Sudah Teruji & Terverifikasi HTTP 200 OK):
  - Selama drone memindai pohon demi pohon di kebun, paket data SC2Output (tree_id, cartesian_id, GPS WGS84, jarak fusi) disimpan ke buffer lokal (offline-first).
  - Begitu seluruh kebun selesai di-scan, seluruh data JSON dikirim secara batch melalui Wi-Fi lokal (http://172.20.10.4:8000/) langsung masuk ke database SpatiaLite/SQLite milik Rafael (RD 1 — sawit_traceability.db) untuk pembangkitan Bio-UID (UUIDv5).
- Next Steps:
  1) Integrasi model YOLO Nano (.onnx/.tflite) dari SC 1 (Reza) & visualisasi rute di PWA (Haqi/RPL).
  2) Perakitan fisik & kalibrasi sensor ToF VL53L1X + Pi Cam V2 pada Raspberry Pi 5 (mode: hardware).
- [Sediakan ruang gambar: 06_integrasi_batch_json_ke_rafael.png]
```
