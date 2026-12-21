# 📡 Spesifikasi Virtual RFID & Rekognisi Biometrik Alamiah (Bio-UID)

Dokumen ini memuat detail teknis arsitektur **Virtual RFID** dan sistem identitas digital **Bio-UID** yang menggantikan penggunaan transponder RFID fisik konvensional (paku/kapsul UHF atau tag gelang karet).

---

## 1. Justifikasi Teknis: Mengapa Beralih ke Virtual RFID?

Dalam konteks perkebunan kelapa sawit rakyat dan rantai pasok industri, penggunaan RFID fisik memiliki tiga batasan kritis:
1. **Beban Biaya Konsumabel (OpEx):** Penggunaan paku RFID (Rp 2.500–Rp 4.000 per buah) atau tag silikon membebani petani swadaya yang mengelola ribuan tandan per siklus panen.
2. **Bahaya Kerusakan Mesin Pabrik (PKS):** Paku logam/plastik keras yang tertinggal di dalam tandan berisiko tinggi merusak pisau mesin perontok (*thresher*) dan mesin pelumat (*digester*) di pabrik kelapa sawit.
3. **Risiko Tabrakan Drone:** Membaca tag fisik atau menancapkan paku menuntut drone bermanuver pada jarak ekstrem (5–10 cm) di bawah kanopi lebat yang sangat rawan tabrakan.

**Solusi Virtual RFID PalmTag:**
Menggantikan peranti keras transponder fisik dengan **Identitas Digital Geospasial-Biometrik (Bio-UID)** yang dibangkitkan secara matematis oleh algoritma Edge-AI di Raspberry Pi saat drone mengamati buah dari jarak aman ($1.5 - 3\text{ meter}$).

---

## 2. Struktur Data Bio-UID (128-bit UUIDv5)

Bio-UID dirancang mengikuti standar universal **UUID Versi 5 (RFC 4122)** berbasis nama (*name-based* menggunakan algoritma hash SHA-1/SHA-256) dengan *namespace* perkebunan yang unik.

```
┌────────────────────────────────────────────────────────────────────────┐
│                     STRUKTUR PEMBENTUKAN BIO-UID                       │
│                                                                        │
│  [Namespace Kebun]  : UUID Baku (e.g. 6ba7b810-9dad-11d1-80b4-...)     │
│                                                                        │
│  [Data Masukan]     : 1. Geohash 9-Karakter (Presisi GPS ~4.8 meter)   │
│                       2. Cartesian Canopy ID (Orientasi 360° & Tinggi) │
│                       3. Hash Vektor Biometrik (SHA-256 dari F)        │
│                                                                        │
│  [Formula]          : UUIDv5(Namespace, Geohash + Cartesian + BioHash)│
│                                                                        │
│  [Output String]    : "c4b3a8e2-7d1f-5a90-b823-9e4f1a2b3c4d"           │
└────────────────────────────────────────────────────────────────────────┘
```

### Komponen Masukan Bio-UID:
1. **Geohash (9 Karakter):** Mengodekan koordinat GPS pohon (Latitude, Longitude) dengan ketelitian area sekitar $4.8\text{ meter} \times 4.8\text{ meter}$, memastikan setiap pohon memiliki penanda lokasi global yang unik.
2. **Cartesian Canopy ID:** Menandai posisi tandan pada lingkar tajuk pohon ($360^\circ$) dan ketinggian pelepah (misal: `CANOPY_AZM120_H3.2M`), membedakan beberapa tandan yang tumbuh pada pohon yang sama.
3. **Biometric Feature Hash (16 Karakter):** Representasi ringkas dari vektor ciri fisik alami tandan yang diekstraksi dari citra normalisasi RoI diameter $10\text{ cm}$:
   $$\mathbf{F} = \Big[ D_{\text{fruitlet}}, AR, \text{Circularity}, \text{GLCM}_{\text{contrast}}, \text{GLCM}_{\text{homog}}, \bar{L}^*, \bar{a}^*, \bar{b}^* \Big]$$

---

## 3. Komparasi Teknis: RFID Fisik vs Virtual RFID PalmTag

| Spesifikasi Teknis | RFID Paku UHF (ISO 18000-6C) | Virtual RFID PalmTag (Bio-UID) |
|:---|:---|:---|
| **Media Penyimpanan** | Chip silikon mikro dalam selongsong paku. | Entitas digital di basis data lokal SpatiaLite. |
| **Panjang Identitas** | 96-bit EPC / 128-bit TID. | 128-bit UUIDv5 terenkripsi. |
| **Biaya per Tandan (OpEx)** | Rp 2.500 – Rp 4.000 / tandan. | **Rp 0 (Zero Consumable).** |
| **Jarak Deteksi/Baca** | 5 – 10 cm (saat penancapan). | **1.5 – 3.0 meter (inspeksi aman udara).** |
| **Ketahanan Fisik** | Rawan copot/patah saat buah dibanting. | **Abadi (tersimpan dalam basis data).** |
| **Dampak Mesin Pabrik** | Berisiko merusak mesin *thresher/digester*. | **100% Bebas Benda Asing (Aman).** |
| **Kepatuhan EUDR** | Perlu dipetakan manual ke koordinat GPS. | **Native Terintegrasi (WGS84 & GeoJSON).** |
| **Alat Verifikasi Lapangan** | Reader UHF khusus (jutaan rupiah). | **Kamera HP Android via aplikasi PWA.** |

---

## 4. Protokol Verifikasi & Pertukaran Data

1. **Di Kebun (Verifikasi Panen TPH):**
   - Mandor memotret tandan di tanah menggunakan fitur verifikasi PWA.
   - Algoritma menghitung *Cosine Similarity* antara vektor biometrik foto TPH dengan data Bio-UID pohon di database.
   - Ambang batas penerimaan: $\text{Similarity} \ge 0.85$.
2. **Di Rantai Pasok (Digital Consignment Note / Manifest QR Code):**
   - Saat tandan dimuat ke truk, PWA membundel seluruh Bio-UID menjadi satu manifest digital.
   - Supir truk membawa manifest dalam bentuk QR Code terenkripsi.
   - PKS memindai QR Code untuk memvalidasi kepatuhan EUDR dan mencocokkan sampel acak biometrik buah di stasiun sortasi (*loading ramp*).
