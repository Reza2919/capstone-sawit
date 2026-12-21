# 📌 Spesifikasi Teknis: Sistem Penanda Visual (QR Code & ArUco Marker) — Dokumen Pembanding

> **Catatan Dokumen:** *Dokumen ini merupakan spesifikasi teknis metode alternatif penandaan visual (QR Code / ArUco Marker) yang digunakan sebagai acuan komparasi terhadap sistem utama **Virtual RFID Berbasis Biometrik Alamiah** pada proyek PalmTag.*

---

## 1. Latar Belakang & Peran dalam Studi Komparasi

Pada studi perbandingan metode pelabelan tandan kelapa sawit, sistem penanda visual dievaluasi sebagai salah satu alternatif berbiaya rendah (*low-cost*):
* **Pemasangan di Darat (Semi-Manual):** Petani/mandor memasang label visual tahan cuaca (berupa pelat plastik dengan QR Code + ArUco Marker) pada pelepah dekat tandan sawit saat perawatan rutin.
* **Inspeksi dari Udara (Otomatis):** Drone berpatroli pada jarak aman 1–2 meter untuk mendeteksi marker visual, menilai kematangan buah dengan AI (*YOLO*), dan memperbarui data panen ke sistem pangkalan data (*SQLite*).

---

## 2. Arsitektur Data: Konsep *Static Pointer vs. Dynamic Database*

Prinsip kerja metode visual marker mengandalkan pemisahan antara **Identitas Fisik (Statis)** dan **Catatan Sistem (Dinamis)**:

```
[ Fisik QR Code di Pohon ]
          │
          └── Mengandung teks pendek: "UID: PLM-BLK03-T0142"
                      │
                      ▼ (Kamera Drone / HP Petani memindai UID)
[ Database Lokal SQLite / Cloud Server ]
          │
          ├── Metadata Statis : Lokasi GPS, Pemilik Kebun, Blok
          └── Riwayat Dinamis : Status Kematangan (YOLO), Tanggal Cek, Estimasi Panen, Status Logistik
```

---

## 3. Struktur Skema Data (Data Schema)

### A. Data Statis
| Field | Tipe Data | Keterangan |
| :--- | :--- | :--- |
| `tag_uid` | VARCHAR (PK) | Kode unik tercetak di QR Code |
| `farmer_id` | VARCHAR | Nomor anggota petani / STD-B |
| `latitude` | FLOAT | Koordinat GPS (Wajib EUDR) |
| `longitude` | FLOAT | Koordinat GPS (Wajib EUDR) |
| `block_id` | VARCHAR | Identitas zona perkebunan |

### B. Data Dinamis
| Field | Tipe Data | Keterangan |
| :--- | :--- | :--- |
| `last_scanned_at` | TIMESTAMP | Waktu pemindaian drone terakhir |
| `ripeness_status` | ENUM | Hasil klasifikasi model YOLO |
| `confidence_score`| FLOAT | Tingkat kepastian deteksi AI |
| `flight_id` | VARCHAR | ID log misi drone |

---

## 4. Evaluasi Keterbatasan Metode Visual dibanding Biometrik Alamiah

Kendati metode visual marker ini jauh lebih murah daripada RFID fisik dan aman bagi mesin pabrik, penelitian proyek ini membuktikan kelemahan inheren metode visual di lingkungan perkebunan tropis:
1. **Rentan Terhadap Kotoran Kebun:** Cipratan lumpur tanah, getah sawit yang mengering, dan lapisan lumut/jamur pada permukaan label dapat merusak keterbacaan matriks QR Code secara permanen.
2. **Ketergantungan Line-of-Sight:** Drone wajib memiliki sudut pandang tegak lurus ke arah marker. Pelepah daun yang tumbuh lebat sering kali menutupi marker, menyebabkan kegagalan pemindaian dari udara.
3. **Biaya Konsumabel Tetap Ada:** Walaupun murah (Rp 200 – Rp 500 per stiker), metode ini tetap membutuhkan biaya konsumabel fisik berulang, berbeda dengan metode **Virtual RFID Biometrik Alamiah** yang murni memiliki biaya konsumabel **Rp 0 (Zero OpEx)**.
