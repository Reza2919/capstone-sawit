# 🛠️ Desain Perangkat Keras Payload: Smart Vision & Ranging Pod

Fokus rekayasa perangkat keras tim PalmTag adalah menciptakan modul pintar **Smart Vision & Ranging Pod** yang ringan, berbiaya rendah, tahan terhadap kondisi cuaca perkebunan tropis, serta dapat dilepas-pasang (*plug-and-play*) di bawah wahana drone apa saja.

Karena sistem menggunakan pendekatan **Virtual RFID berbasis Biometrik Alamiah**, seluruh aktuator mekanik berat (pelontar pegas, magazine paku, atau roda gigi dispenser karet) **ditiadakan sepenuhnya**. Hal ini memangkas bobot modul secara drastis dari $\approx 350\text{ gram}$ menjadi **kurang dari $180\text{ gram}$**, memperpanjang waktu terbang drone (*endurance*), serta meningkatkan keandalan sistem karena tidak ada komponen mekanik bergerak yang aus.

---

## 1. Material & Housing (Bodi Selongsong Modul)

* **Material & Housing Siap Pakai (Modular Ready-Made Housing):** Menggunakan housing pelindung sensor ToF berfilter optik siap pakai, bracket dudukan kamera terkalibrasi, serta enclosure box modular berbahan ABS/Akrilik tahan cuaca tropis (bebas deformasi panas matahari $> 38^\circ\text{C}$) tanpa memerlukan proses pencetakan filamen 3D mandiri.
* **Geometri Enclosure:** Kotak pod aerodinamis kompak berukuran $95\text{ mm} \times 65\text{ mm} \times 40\text{ mm}$.
* **Sistem Pendinginan Aktif (Active Cooling):** Dilengkapi kisi-kisi ventilasi udara (*air vents*) dan kipas mikro $5\text{V}$ ($30\text{ mm} \times 30\text{ mm}$) berhembusan terarah menuju heatsink tembaga/aluminium pada prosesor Raspberry Pi, mencegah *thermal throttling* saat inferensi AI berlangsung di bawah terik matahari.
* **Dudukan Peredam Getaran (Anti-Vibration Mount):** Menggunakan 4 buah bola silikon peredam getaran (*rubber damping balls*) pada braket penghubung pod ke rangka drone guna mengisolasi getaran frekuensi tinggi dari motor dan baling-baling wahana (*jello effect reduction*).

---

## 2. Tata Letak Sensor & Komponen Elektronik

```
┌─────────────────────────────────────────────────────────┐
│              FRONT VIEW (Muka Depan Modul)              │
│                                                         │
│               ┌──────────────┐                          │
│               │   Kipas 5V   │                          │
│               │ (Ventilasi)  │                          │
│               └──────────────┘                          │
│                                                         │
│       ┌──────────────┐      ┌──────────────┐            │
│       │  Pi Camera   │      │ Sensor ToF   │            │
│       │  (Full HD)   │      │  (VL53L1X)   │            │
│       └──────────────┘      └──────────────┘            │
│           (Lensa)              (Laser IR)               │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

1. **Modul Kamera Optik:** Diposisikan di tengah muka pod, menghadap lurus ke depan dengan sudut kemiringan ke bawah (*downward tilt*) $15^\circ$ agar optimal membidik tajuk tandan buah dari posisi terbang melayang.
2. **Sensor Time-of-Flight (VL53L1X):** Diletakkan berdampingan secara paralel tepat di samping lensa kamera (jarak antarsumbu $< 20\text{ mm}$) guna meminimalkan kesalahan paralaks (*parallax error*) dalam mengukur jarak target yang sedang dibidik oleh kamera.
3. **Single Board Computer (Raspberry Pi 4/5):** Dipasang horizontal di bagian dalam pod dengan akses mudah ke port kartu MicroSD dan konektor USB/CSI.
4. **Unit Catu Daya (UBEC 5V/3A):** Modul penurun tegangan (*buck converter*) efisiensi tinggi ($> 90\%$) yang terhubung ke baterai utama wahana (3S/4S LiPo), dilengkapi filter kapasitor untuk meredam lonjakan tegangan (*voltage ripple*).

---

## 3. Estimasi Anggaran & Bobot Hardware Modul

| Komponen Hardware | Estimasi Bobot | Estimasi Biaya (IDR) | Fungsi Utama |
|:---|:---:|:---:|:---|
| Raspberry Pi 4 (2GB/4GB) | ~46 gram | Rp 750.000 – Rp 1.100.000 | Komputasi Edge-AI, DB, & WiFi AP |
| Modul Kamera (Pi Cam v2 / USB) | ~15 gram | Rp 150.000 – Rp 250.000 | Perekaman citra visual Full HD |
| Sensor ToF VL53L1X (I2C) | ~5 gram | Rp 45.000 – Rp 80.000 | Pengukuran jarak laser presisi |
| UBEC Step-Down 5V/3A | ~12 gram | Rp 35.000 – Rp 60.000 | Regulasi daya dari baterai drone |
| Kipas Pendingin 5V & Heatsink | ~10 gram | Rp 25.000 – Rp 40.000 | Pendinginan prosesor Raspberry Pi |
| Housing Sensor ToF, Bracket Kamera & Enclosure Modul | ~65 gram | Rp 50.000 – Rp 150.000 | Bodi pelindung, housing ToF & peredam getaran |
| Kabel & Konektor (UART/I2C/Power) | ~15 gram | Rp 20.000 – Rp 35.000 | Jalur data dan daya interkoneksi |
| **TOTAL KESELURUHAN** | **~168 gram** | **~Rp 1.075.000 – Rp 1.645.000** | **Sangat Ringan & Murah** |

> *Perbandingan:* Modul RFID fisik dengan aktuator pegas dan UHF reader membutuhkan biaya perangkat lebih dari **Rp 3.500.000** dengan bobot **> 350 gram**. Desain Smart Pod ini menghemat biaya lebih dari **55%** dan memangkas bobot lebih dari **50%**.

---

## 4. Proses Perakitan (Assembly)

Perakitan modul fisik ini merupakan **tanggung jawab kolaboratif seluruh 4 anggota tim**:
1. Pemilihan dan penyesuaian housing sensor ToF berfilter optik dan bracket mount kamera.
2. Perakitan spacer standoff kuningan/nylon M2/M3 ke dalam enclosure pelindung pod.
3. Pemasangan peredam getaran silikon (*damping balls*) dan braket universal *quick-release* untuk drone.
4. Pemasangan sensor ToF, kamera, kipas pendingin/active cooler, dan Raspberry Pi 5.
5. Pengkabelan antarmuka I2C (ToF), CSI (Kamera), UART (MAVLink), dan daya adaptor/UBEC.
