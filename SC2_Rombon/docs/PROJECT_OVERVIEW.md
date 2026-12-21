# 📖 Deskripsi Proyek: PalmTag Smart Vision & Ranging Pod

## 1. Konteks dan Masalah di Perkebunan Sawit Indonesia
Minyak kelapa sawit (*Crude Palm Oil* / CPO) adalah komoditas ekspor andalan Indonesia. Namun, terdapat ketimpangan struktural:
* **41% Lahan Dikelola Petani Swadaya:** Dari total 16,8 juta hektar kebun sawit nasional, petani swadaya menguasai proporsi terbesar namun baru menyumbang 35–40% produksi CPO nasional (*yield gap*).
* **Ancaman Regulasi EUDR (Regulation EU 2023/1115):** Uni Eropa mewajibkan seluruh produk sawit memiliki bukti *Traceability to Plantation* (TTP) hingga titik koordinat geospasial presisi. Buah tanpa bukti asal-usul legal terancam ditolak oleh Pabrik Kelapa Sawit (PKS) besar.
* **Kelemahan Fatal Tagging Fisik Konvensional:**
  * **RFID Paku Fisik:** Membutuhkan biaya paku berulang (Rp 2.500–Rp 4.000 per tandan), modul pembaca mahal, risiko paku keras merusak mesin perontok (*thresher*) dan pelumat (*digester*) di pabrik, serta menuntut drone terbang pada jarak bahaya 5 cm dari pelepah berduri.
  * **Tag Visual (QR Code):** Rentan tertutup lumpur kebun, getah, dan lumut, serta mensyaratkan garis pandang (*line-of-sight*) tegak lurus yang sulit dipertahankan di kanopi lebat.
* **Area Blank Spot:** Perkebunan rakyat umumnya tidak memiliki akses internet seluler yang stabil, sehingga sistem komputasi harus mandiri secara lokal (*offline-first*).

---

## 2. Inovasi Solusi: PalmTag Smart Vision & Ranging Pod

Kami mengusulkan sebuah solusi terobosan Informatika: **Penerapan Biometrik Alamiah sebagai Pengganti RFID pada Sistem Ketelusuran Tandan Buah Sawit Rakyat Berbasis Edge-AI**.

Kelompok kami **tidak membuat drone dari nol** (wahana disediakan oleh kelompok eksternal). Kami berfokus merancang **Modul Payload Cerdas (*Smart Vision & Ranging Pod*)** yang ringan ($< 180\text{ gram}$), murah, dan *plug-and-play* pada bagian bawah drone.

### Bagaimana Cara Kerjanya?
1. **Inspeksi Udara Jarak Aman (1.5 – 3 Meter):** Drone berpatroli di sela baris kebun pada jarak aman. Kamera modul dan sensor jarak Time-of-Flight (ToF VL53L1X) memindai tajuk pohon tanpa risiko tabrakan dengan pelepah berduri.
2. **Deteksi Edge-AI & Standardisasi Citra:** Komputer mini Raspberry Pi menjalankan model YOLO Nano untuk mendeteksi tandan buah dan mengklasifikasikan kematangannya (*ripe/unripe*). Pada buah matang, sistem melakukan cropping normalisasi *Region of Interest* (RoI) berdiameter terstandarisasi $10\text{ cm}$.
3. **Ekstraksi Biometrik Alamiah Tandan:** Sistem mengekstrak karakteristik fisik unik tandan sawit:
   - Kerapatan brondolan tampak (*fruitlet packing density*).
   - Rasio bentuk dan kurvatur kontur tandan (*aspect ratio & circularity*).
   - Tekstur permukaan eksokarp brondolan berbasis GLCM (*Gray-Level Co-occurrence Matrix*).
4. **Estimasi Jarak Ganda & Koordinat Ganda:**
   - *Jarak Offline:* Pengukuran presisi milimeter oleh sensor ToF VL53L1X dipadukan dengan model skala visual *pinhole camera*.
   - *Jarak Online:* Data telemetri Flight Controller via protokol MAVLink (Altitude AGL & heading).
   - *Koordinat GPS (WGS84):* Titik koordinat global pohon untuk kepatuhan regulasi EUDR (GeoJSON).
   - *Koordinat Cartesian Lokal $(X, Y, Z)$:* Posisi relatif sudut tandan pada tajuk $360^\circ$ pohon dan ketinggian pelepah.
5. **Pembangkitan Virtual RFID (Bio-UID):** Sistem menghasilkan pengenal unik berbasis fungsi hash kriptografis `UUIDv5`:
   $$\text{Bio-UID} = \text{UUIDv5}\Big(\text{Namespace}, \text{Geohash} + \text{Cartesian\_ID} + \text{Hash}(\text{Biometrik})\Big)$$
   Data disimpan secara persisten ke database lokal SpatiaLite di dalam modul.
6. **Multitask Tree Health & Early Warning System (EWS):**
   - *Tree Re-Identification:* Mengenali pohon yang sama pada setiap siklus terbang untuk melacak riwayat pertumbuhan berkala.
   - *Manajemen Nutrisi:* Rekomendasi pupuk terarah berdasarkan indeks kehijauan kanopi.
   - *Prediksi Hama & Penyakit:* Deteksi dini infeksi *Ganoderma boninense* dan pemodelan kecepatan penyebaran ulat api (*Setothosea asigna*).
   - *Peringatan Dini (EWS):* Notifikasi peringatan di dashboard petani.

---

## 3. Keunggulan Nilai (Value Proposition)

* **Zero Consumable OpEx (Rp 0 per Buah):** Menghilangkan seluruh biaya pembelian paku RFID fisik, tag silikon, maupun stiker. Petani swadaya tidak dibebani biaya operasional berulang setiap kali panen.
* **100% Aman untuk Mesin Pabrik (PKS):** Tidak ada benda asing padat (logam/plastik tebal) yang masuk ke dalam mesin perontok (*thresher*) dan mesin pelumat (*digester*), mencegah risiko kerusakan mesin bernilai miliaran rupiah.
* **Keselamatan Terbang Drone (Flight Safety):** Misi inspeksi dilakukan dari jarak aman $1.5 - 3\text{ meter}$, bebas dari turbulensi angin (*propeller downwash*) dan benturan dengan pelepah berduri.
* **Native EUDR Compliance:** Data geospasial presisi (GPS WGS84 & batas poligon GeoJSON) otomatis terintegrasi sejak inisiasi data di pohon.
* **Offline-First:** Beroperasi mandiri tanpa sinyal internet seluler. Petani dan mandor dapat mengakses dashboard aplikasi via WiFi lokal yang dipancarkan oleh Raspberry Pi.
