# 🚁 Antarmuka Modul & Drone (Flight Communication) — *Oleh RPL 2 (Miftah Ramadhan)*

Modul **PalmTag Smart Vision & Ranging Pod** berkomunikasi dua arah dengan sistem kendali wahana (*Flight Controller*, misal: Pixhawk / PX4 / ArduPilot) menggunakan protokol standar **MAVLink** melalui antarmuka serial UART.

---

## 1. Konfigurasi Protokol MAVLink over Serial (UART)

* **Jalur Fisik:** Kabel serial 3 pin (TX, RX, GND) dihubungkan dari pin GPIO 14 (TXD) dan GPIO 15 (RXD) Raspberry Pi ke port `TELEM 2` pada Flight Controller.
* **Kecepatan (Baudrate):** 57600 atau 115200 bps.
* **Pustaka Python:** `pymavlink` (berjalan secara asinkronus dalam thread terpisah pada modul backend FastAPI).

---

## 2. Pesan MAVLink yang Diekstrak dari Flight Controller

Modul secara kontinu mendengarkan dan mengurai pesan telemetri navigasi dari drone:

| Pesan MAVLink | Parameter Kunci | Fungsi dalam Modul PalmTag |
|:---|:---|:---|
| `#33 GLOBAL_POSITION_INT` | `lat`, `lon`, `alt`, `relative_alt`, `hdg` | Menentukan posisi geospasial WGS84 drone, elevasi di atas tanah (AGL), dan arah hadap (*heading*) untuk kalkulasi georeferensi titik pohon. |
| `#30 ATTITUDE` | `roll`, `pitch`, `yaw` | Mengompensasi sudut kemiringan kamera modul terhadap bidang horizontal guna menghitung proyeksi koordinat Cartesian kanopi. |
| `#132 DISTANCE_SENSOR` | `current_distance`, `orientation` | Membaca sensor altimeter wahana sebagai validasi silang terhadap pembacaan sensor ToF modul. |
| `#253 STATUSTEXT` | `text`, `severity` | Menerima notifikasi status navigasi misi otonom dari wahana (misal: `"WAYPOINT_REACHED"`). |

---

## 3. Skema State Machine Interaksi Penerbangan (Flight State Machine)

```
      ┌────────────────────────────────────────────────────────┐
      │                      PATROL MODE                       │
      │  Drone terbang menyusuri baris pohon pada jarak aman   │
      └───────────────────────────┬────────────────────────────┘
                                  │
                                  ▼
      ┌────────────────────────────────────────────────────────┐
      │                   BUNCH DETECTED                       │
      │   YOLO mendeteksi tandan matang & ToF membaca 1.5-2.5m │
      └───────────────────────────┬────────────────────────────┘
                                  │ Modul kirim:
                                  │ MAV_CMD_DO_SET_MODE -> LOITER / HOLD
                                  ▼
      ┌────────────────────────────────────────────────────────┐
      │                   SAFE HOVER & SCAN                    │
      │   Drone melayang stabil pada jarak 1.5 - 2.0 meter     │
      │   Modul ekstrak biometrik & kalkulasi Bio-UID (300 ms) │
      └───────────────────────────┬────────────────────────────┘
                                  │ Modul kirim:
                                  │ STATUSTEXT: "BIO_UID_GENERATED"
                                  │ MAV_CMD_DO_SET_MODE -> AUTO / RESUME
                                  ▼
      ┌────────────────────────────────────────────────────────┐
      │                   RESUME PATROL                        │
      │       Drone melanjutkan rute ke pohon berikutnya       │
      └────────────────────────────────────────────────────────┘
```

### Skenario 1: Deteksi Tandan & Penguncian Jarak Aman
1. Drone terbang menyusuri baris tanaman sawit pada kecepatan rendah ($1 - 2\text{ m/s}$).
2. Kamera modul mendeteksi tandan sawit matang (`bunch_ripe`).
3. Sensor ToF membaca jarak pohon berada dalam rentang aman ($1.5 - 2.5\text{ meter}$).
4. Modul mengirim sinyal MAVLink `SET_MODE` ke Flight Controller untuk masuk ke mode `LOITER` / *Position Hold* selama 1 detik.

### Skenario 2: Ekstraksi Biometrik & Pengikatan Geospasial
1. Selama drone melayang stabil di jarak aman, modul melakukan pemotretan terstandarisasi, mengekstrak vektor ciri biometrik $\mathbf{F}$, mengombinasikan data GPS dan koordinat Cartesian kanopi $(X, Y, Z)$, serta membangkitkan `Bio-UID`.
2. Setelah data berhasil tersimpan di basis data lokal SpatiaLite (membutuhkan waktu $\approx 300\text{ ms}$):
   - Modul mengirim pesan `STATUSTEXT`: `"BIO_UID_SAVED: <uid_string>"`.
   - Modul mengembalikan mode terbang drone ke `AUTO` untuk melanjutkan misi survei baris tanaman berikutnya.

---

## 4. Aspek Keamanan Penerbangan (Flight Safety & Failsafe)

* **Proximity Collision Prevention (Pencegahan Benturan Duri):**
  Jika sensor ToF membaca jarak target tiba-tiba $< 1.0\text{ meter}$ (misal terdorong hembusan angin kencang mendekati pelepah berduri), modul seketika mengirimkan perintah darurat `SET_POSITION_TARGET_LOCAL_NED` untuk melakukan manuver mundur darurat (*evasive reverse* $1\text{ meter}$ ke belakang).
* **Serial Heartbeat Failsafe:**
  Modul dan Flight Controller saling mengirim pesan *Heartbeat* setiap 1 detik. Jika komunikasi serial terputus selama $> 3\text{ detik}$, Flight Controller otomatis mengabaikan perintah payload dan melanjutkan rute terprogram atau menjalankan *Return-to-Launch* (RTL).
* **Tanpa Gaya Tolak Balik (Zero Recoil):**
  Karena sistem menggunakan penandaan virtual nir-kontak tanpa penembakan paku mekanik, tidak ada gaya tolak balik (*recoil*) yang dapat mengganggu kestabilan sistem kendali wahana (*attitude control*).
