<style>
  body {
    font-family: "Times New Roman", Times, serif;
    line-height: 1.5;
    text-align: justify;
    color: #333;
    max-width: 800px;
    margin: 0 auto;
    padding: 20px;
  }
  h1, h2, h3, h4 {
    text-align: center;
    color: #000;
  }
  h1 {
    font-size: 16pt;
    text-transform: uppercase;
    margin-top: 2em;
    margin-bottom: 1em;
  }
  h2 {
    font-size: 14pt;
    text-align: left;
    margin-top: 1.5em;
  }
  h3 {
    font-size: 12pt;
    text-align: left;
    font-weight: bold;
  }
  h4 {
    font-size: 11pt;
    text-align: left;
    font-weight: bold;
    font-style: italic;
  }
  p {
    text-indent: 1.5cm;
    margin-bottom: 1em;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 20px 0;
  }
  th, td {
    border: 1px solid #000;
    padding: 8px;
    text-align: left;
    font-size: 10.5pt;
  }
  th {
    background-color: #f2f2f2;
    text-align: center;
  }
  .team-section p {
    text-indent: 0;
  }
  ul, ol {
    margin-bottom: 1em;
    padding-left: 2cm;
  }
</style>

# PROPOSAL CAPSTONE DESIGN PROJECT

<div style="text-align: center; margin-bottom: 1em;">
  <strong>PENERAPAN BIOMETRIK ALAMIAH TANDAN BUAH SAWIT SEBAGAI SOLUSI EFEKTIF SISTEM KETELUSURAN (TRACEABILITY) BERBASIS VIRTUAL RFID</strong>
</div>

<div style="text-align: center; margin-bottom: 2em;">
  <strong>BIDANG RISET: PASCA PANEN & PENGOLAHAN</strong>
</div>

<div style="text-align: center; margin-bottom: 2.5em;">
  <em>[ Tempat Logo Universitas Trisakti ]</em>
</div>

<div style="text-align: center; margin-bottom: 2em; font-size: 11pt;">
  <strong>Disusun Oleh:</strong><br><br>
  <table style="margin: 0 auto; border: none; width: auto;">
    <tr style="border: none;"><td style="border: none; padding: 2px 10px; text-align: left;">YUSTIANAS ROMBON</td><td style="border: none; padding: 2px 5px;">:</td><td style="border: none; padding: 2px 10px; text-align: left;">064002300015</td></tr>
    <tr style="border: none;"><td style="border: none; padding: 2px 10px; text-align: left;">MUHAMMAD REZA SUGIARTO</td><td style="border: none; padding: 2px 5px;">:</td><td style="border: none; padding: 2px 10px; text-align: left;">064002300035</td></tr>
    <tr style="border: none;"><td style="border: none; padding: 2px 10px; text-align: left;">RAFAEL GALA HERLAMBANG</td><td style="border: none; padding: 2px 5px;">:</td><td style="border: none; padding: 2px 10px; text-align: left;">064002300036</td></tr>
    <tr style="border: none;"><td style="border: none; padding: 2px 10px; text-align: left;">NUZURUL HAQI FADILLAH</td><td style="border: none; padding: 2px 5px;">:</td><td style="border: none; padding: 2px 10px; text-align: left;">064002300022</td></tr>
  </table>
  <br>
  <strong>PROGRAM STUDI INFORMATIKA<br>
  FAKULTAS TEKNOLOGI INDUSTRI<br>
  UNIVERSITAS TRISAKTI<br>
  JAKARTA<br>
  2026</strong>
</div>

---

## TIM PENGEMBANG (KELOMPOK PALMTAG)

Proyek ini dikembangkan secara kolaboratif oleh 4 anggota tim Jurusan Informatika dengan pembagian peran terstruktur, serta bergotong-royong dalam perakitan fisik modul *Smart Vision & Ranging Pod*.

| No | Nama Lengkap | NIM | Divisi | Peran Spesifik dalam Proyek Capstone |
|:---|:---|:---|:---|:---|
| 1 | **Yustianas Rombon** *(Ketua)* | 064002300015 | Sistem Cerdas (SC 2) | **Spatial Positioning & Dual Ranging:** Mengembangkan algoritma estimasi jarak ganda (*offline* ToF VL53L1X + skala visual pinhole, dan *online* telemetri MAVLink) serta memetakan proyeksi koordinat Cartesian lokal $(X, Y, Z)$ kanopi pohon ke WGS84 GPS. |
| 2 | **Muhammad Reza Sugiarto** | 064002300035 | Sistem Cerdas (SC 1) | **Edge-AI & Biometric Vision Model:** Melatih dan mengoptimasi model YOLO Nano (.tflite/.onnx) pada Raspberry Pi untuk deteksi tandan sawit, klasifikasi kematangan (*ripe/unripe*), serta ekstraksi ciri biometrik alamiah (kerapatan buah, kontur, tekstur GLCM, dan normalisasi crop RoI diameter 10 cm). |
| 3 | **Rafael Gala Herlambang** | 064002300036 | Rekayasa Data (RD 1) | **Virtual RFID Engine, Geodatabase & Tree Re-ID:** Merancang arsitektur pembentukan Bio-UID (berbasis UUIDv5/Geohash kriptografis), mengelola basis data spasial lokal SQLite/SpatiaLite, skema poligon GeoJSON kepatuhan EUDR, serta pelacakan pohon persisten (*Tree Re-Identification*). |
| 4 | **Nuzurul Haqi Fadillah** | 064002300022 | Rekayasa Perangkat Lunak (RPL) | **Software Engineering (Fullstack & Telemetry):** Membangun aplikasi web responsif (*offline-first*) PWA untuk petani, *bridge* komunikasi MAVLink (pyMAVLink) antara Flight Controller dengan backend FastAPI, serta orkestrasi pipeline multitasking pemantauan nutrisi dan penyebaran hama/penyakit. |

---

**ABSTRAK**

Ancaman regulasi *European Union Deforestation Regulation* (EUDR) mewajibkan industri kelapa sawit rakyat menerapkan sistem ketertelusuran geospasial presisi (*Traceability to Plantation*). Mengingat pelabelan fisik konvensional membebani biaya operasional petani dan berisiko merusak mesin pabrik, penelitian ini bertujuan mengembangkan purwarupa modul kamera cerdas nirkontak berbasis *Edge-AI* pada wahana drone. Sistem ini dirancang untuk membangkitkan ketertelusuran digital (*Virtual RFID*) dengan biaya operasional yang minim dan hemat dari jarak terbang aman. Menggunakan metode *prototyping*, sistem mendeteksi tandan sawit secara otomatis, mengekstrak karakteristik fisik bawaan buah sebagai "sidik jari" biometrik, lalu mengikatnya dengan titik koordinat lokasi menggunakan algoritma sandi kriptografi. Keseluruhan data spasial ini dikelola secara terpusat pada pangkalan data lokal dan dapat diakses petani melalui aplikasi web responsif tanpa memerlukan koneksi internet. Melalui integrasi perangkat keras dan algoritma digital ini, inovasi diharapkan mampu memvalidasi dan mendeteksi ulang asal-usul buah sawit secara praktis dan akurat saat tiba di pabrik, demi melindungi akses pasar petani swadaya di ranah global.

**Kata Kunci:** Ketertelusuran, Kelapa Sawit, *Edge-AI*, *Virtual RFID*, Biometrik Tanaman, EUDR.

---

**ABSTRACT**

*The regulatory threat of the European Union Deforestation Regulation (EUDR) requires the smallholder oil palm industry to implement a precise geospatial traceability system (Traceability to Plantation). Considering that conventional physical labeling burdens farmers with operational costs and risks damaging mill machinery, this research aims to develop a prototype of a contactless smart camera module based on Edge-AI on a drone platform. This system is designed to generate digital traceability (Virtual RFID) with minimal and cost-effective operational expenses from a safe flying distance. Using the prototyping method, the system automatically detects oil palm bunches, extracts the innate physical characteristics of the fruit as a biometric "fingerprint," and binds it to the location's coordinate points using a cryptographic cipher algorithm. The entire spatial data is managed centrally in a local database and can be accessed by farmers through a responsive web application without requiring an internet connection. Through the integration of this hardware and digital algorithm, the innovation is expected to practically and accurately validate and re-detect the origin of oil palm fruit upon arrival at the mill, safeguarding the market access of smallholder farmers in the global sphere.*

**Keywords:** *Traceability, Oil Palm, Edge-AI, Virtual RFID, Plant Biometrics, EUDR.*

---

# BAB I PENDAHULUAN

## 1.1 Latar Belakang dan Urgensi (Keutamaan)

Minyak kelapa sawit (*Crude Palm Oil* / CPO) merupakan komoditas ekspor strategis penopang perekonomian nasional. Meskipun petani swadaya mengelola sekitar 41% dari total luasan perkebunan kelapa sawit nasional, kontribusi panen mereka baru mencapai kisaran 35–40% (BPDPKS, 2023). Ketimpangan produktivitas ini salah satunya dipicu oleh kesulitan memantau kematangan tandan buah segar (TBS) pada pohon yang tinggi, yang kerap mengakibatkan pemanenan buah mentah berlemak rendah atau buah lewat matang yang merusak mutu asam lemak bebas (Al-Sabaawi & Hashim, 2023).

Selain kendala teknis panen, industri sawit nasional menghadapi tuntutan ketat regulasi ketertelusuran (*traceability*). Regulasi *European Union Deforestation Regulation* (EUDR) melarang impor sawit dari lahan deforestasi pasca-2020 (European Parliament & Council of the European Union, 2023), yang diperkuat mandatori sertifikasi *Indonesian Sustainable Palm Oil* (ISPO) bagi seluruh rantai pasok (Peraturan Presiden No. 44 Tahun 2020; Peraturan Menteri Pertanian No. 38 Tahun 2020). Kedua regulasi ini mewajibkan pembuktian *Traceability to Plantation* (TTP) berbasis koordinat geospasial presisi dan batas poligon lahan (Koltiva, 2024). Tanpa sistem verifikasi yang valid, hasil panen petani swadaya berisiko besar ditolak oleh pabrik kelapa sawit yang terikat komitmen keberlanjutan global (Falgenti et al., 2025; Jelsma et al., 2017).

Upaya penelusuran fisik konvensional menggunakan *RFID Nail Tag* (tag paku baja) membebani petani dengan biaya bahan habis pakai yang mahal (Rp 2.500–Rp 4.000 per paku) serta berisiko fatal merusak mesin perontok (*thresher*) di pabrik jika paku tertinggal di dalam buah (Teoh et al., 2021). Sementara itu, metode label stiker visual maupun kode batang mudah rusak, kotor, dan terlepas akibat lumpur serta kelembapan tinggi perkebunan (Tarjan et al., 2014; Feng et al., 2021).

Menjawab kelemahan tersebut, riset Capstone ini mengusulkan **Penerapan Biometrik Alamiah Tandan Buah Sawit sebagai Solusi Efektif Sistem Ketelusuran Berbasis Virtual RFID**. Metode ini dirancang sebagai inovasi digitalisasi nirkontak otomatis yang menghilangkan biaya bahan habis pakai (*zero consumable cost*) sekaligus menjaga integritas mesin pengolahan pabrik (Tarjan et al., 2014; Wang et al., 2022).

Sistem ini bekerja dengan mengekstrak karakteristik fisik bawaan buah—seperti kerapatan brondolan, rasio bentuk geometri, dan tekstur permukaan eksokarp—sebagai "sidik jari" biometrik unik alami tandan (Haralick et al., 1973; Laimek et al., 2023). Modul cerdas pada drone memindai buah dari jarak terbang aman (1,5–3 meter), lalu mengikat fitur biometrik tersebut dengan koordinat GPS pohon menjadi identitas digital (*Virtual RFID*) persisten secara luring (*offline-first*), sekaligus menyediakan data pendukung pemantauan kanopi perkebunan secara presisi (Sankaran et al., 2015).

## 1.2 Permasalahan yang Diteliti

Berdasarkan latar belakang di atas, permasalahan yang akan diteliti dirumuskan sebagai berikut:
1. Bagaimana merancang bangun purwarupa modul kamera cerdas non-kontak berbasis *Single Board Computer* (SBC) yang ringan dan berbiaya rendah pada wahana drone untuk melakukan inspeksi dari jarak aman 1,5 – 3 meter?
2. Bagaimana mengekstraksi dan menstandarisasi variabel biometrik alamiah fisik tandan sawit (kerapatan brondolan, rasio bentuk morfologi, dan analisis tekstur eksokarp GLCM) melalui teknik pengambilan sampel multi-titik (*multi-point sampling*) berbasis *Region of Interest* (RoI) berdiameter 10 cm pada beberapa titik permukaan buah guna memaksimalkan representasi fitur unik dan persentase keberhasilan pengenalan (*matching rate*) sebagai pengganti label RFID fisik?
3. Bagaimana merancang sistem penetapan koordinat secara luring (*offline*) menggunakan sensor *Time-of-Flight* (ToF) dan model skala visual *pinhole* untuk memetakan koordinat tandan ke dalam sistem Cartesian lokal kanopi pohon, serta mengintegrasikannya dengan koordinat geospasial global GPS WGS84?
4. Bagaimana mekanisme pembangkitan identitas digital (*Virtual RFID* / Bio-UID) berbasis *hash* kriptografis UUIDv5 yang mengikat vektor fitur biometrik multi-titik dengan data geospasial presisi secara mandiri (*offline-first*)?
5. Bagaimana merancang sistem dan algoritma pengenalan kembali biometrik (*biometric re-identification / matching algorithm*) pada fasilitas penerimaan pabrik kelapa sawit untuk memverifikasi dan mencocokkan secara akurat apakah tandan buah segar yang tiba di pabrik identik dengan data biometrik yang tercatat di lahan perkebunan di tengah variasi pencahayaan, sudut orientasi, dan perubahan fisik pasca-panen?

## 1.3 Tujuan dan Target Penelitian

### 1.3.1 Tujuan Penelitian

Penelitian ini bertujuan merancang dan mengembangkan purwarupa sistem ketertelusuran digital nirkontak (*Virtual RFID*) berbasis biometrik alamiah tandan sawit dan *Edge-AI* pada wahana drone secara luring (*offline-first*). Secara khusus, penelitian ini bertujuan mengintegrasikan modul kamera cerdas ringan untuk inspeksi kanopi dari jarak aman 1,5–3 meter, mengekstraksi ciri unik fisik buah (kerapatan, rasio bentuk, dan tekstur) sebagai identitas digital alami pengganti label fisik, memetakan koordinat pohon ke GPS WGS84, serta membangkitkan identitas deterministik Bio-UID (UUIDv5) yang tersimpan pada basis data lokal dan dapat diverifikasi di pabrik kelapa sawit via aplikasi web PWA demi memenuhi standar regulasi EUDR dan sertifikasi ISPO secara hemat biaya.

### 1.3.2 Target Capaian Penelitian

Target capaian penelitian ditetapkan secara terukur mengikuti lima indikator kinerja bertahap:
1. **Purwarupa Pod Drone:** Bobot total < 185 gram, dimensi fisik ≤ 12 x 8 x 5 cm, dan konsumsi daya < 8,5 Watt pada rentang terbang aman 1,5–3,0 meter.
2. **Model Edge-AI Biometrik:** Akurasi deteksi kematangan (mAP@50) ≥ 85%, kecepatan inferensi ≥ 10 FPS pada Raspberry Pi 4, dan durasi ekstraksi ciri biometrik komposit ≤ 400 milidetik.
3. **Fusi Spasial & GPS:** Galat estimasi jarak kanopi lokal ≤ 5 cm dan simpangan horizontal koordinat GPS WGS84 ≤ 2,5 meter.
4. **Pembangkitan Bio-UID:** Waktu pembuatan identitas digital ≤ 10 milidetik tanpa duplikasi data (*zero collision* pada 1.000 data uji) dan kapasitas berkas GeoJSON lahan ≤ 50 KB.
5. **Aplikasi Web PWA:** Waktu pemuatan antarmuka luring < 2 detik serta durasi validasi pencocokan keaslian buah di stasiun sortasi pabrik < 2 detik per tandan dengan tingkat kemiripan minimal 85%.

## 1.4 Batasan Masalah

Untuk menjaga fokus, kedalaman, dan kelayakan implementasi proyek Capstone ini, batasan masalah ditetapkan sebagai berikut:
1. **Fokus Modul Payload Cerdas (Bukan Wahana Drone):** Penelitian ini HANYA berfokus pada rancang bangun modul cerdas (*Smart Vision & Ranging Pod*). Desain mekanik rangka drone, motor penggerak, sistem avionik otonom, dan baterai propulsi disediakan oleh tim/wahana drone eksternal.
2. **Metode Penandaan Non-Kontak (Nir-Fisik):** Sistem penandaan sepenuhnya berbasis digital (*Virtual RFID*) memanfaatkan biometrik visual tandan dan koordinat spasial. Tidak ada aktuator mekanik pelontar paku atau penempel stiker yang digunakan. Jarak operasional pemindaian visual dibatasi pada rentang aman $1.5$ hingga $3\text{ meter}$ dari kanopi pohon.
3. **Keterbatasan Perangkat Keras (Low-Cost Edge Hardware):** Komputasi cerdas utama dibatasi menggunakan Single Board Computer berdaya rendah (Raspberry Pi 4/5), sensor kamera optik standar (Pi Camera / Webcam USB resolusi Full HD), sensor jarak Time-of-Flight (ToF VL53L1X), serta antarmuka serial UART untuk komunikasi telemetri MAVLink dengan Flight Controller. Penelitian ini tidak menggunakan sensor industri mahal seperti LiDAR 3D atau kamera multispektral.
4. **Arsitektur Sistem Mandiri (Offline-First):** Mengingat area perkebunan rakyat sering kali merupakan kawasan blank spot tanpa sinyal internet seluler, seluruh pemrosesan inferensi Edge-AI, penyimpanan basis data spasial (SQLite/SpatiaLite), dan Progressive Web App (PWA) dirancang berjalan mandiri secara lokal melalui WiFi Access Point yang dipancarkan oleh Raspberry Pi.
5. **Lingkup Kepatuhan Regulasi EUDR:** Atribut data pelacakan dibatasi pada pemenuhan syarat kunci *Traceability to Plantation* (TTP), mencakup: ID Petani, Bio-UID tandan, titik koordinat GPS pohon (WGS84), batas poligon kebun (format GeoJSON), stempel waktu (*timestamp*), serta estimasi klasifikasi kematangan buah (*ripe/unripe*).

## 1.5 Manfaat Penelitian

Inovasi sistem ketertelusuran berbasis *Virtual RFID* dan biometrik alami buah ini memberikan nilai manfaat nyata bagi rantai pasok kelapa sawit, yang terbagi ke dalam aspek manfaat sosial dan dampak ekonomi:

### 1.5.1 Manfaat Sosial
1. **Bagi Petani Swadaya dan Koperasi:** Pembangkitan identitas digital *Virtual RFID* berbasis biometrik buah memberikan bukti asal-usul panen yang sah dan transparan, sehingga melindungi akses pasar petani dari risiko penolakan regulasi ketertelusuran (EUDR dan ISPO) serta memperkuat rasa saling percaya dalam kelembagaan petani.
2. **Bagi Pabrik Kelapa Sawit (PKS):** Mempermudah verifikasi keabsahan rantai pasok buah secara objektif dan terpercaya, sehingga memperkuat kemitraan inklusif dengan petani swadaya sekaligus menjaga integritas audit keberlanjutan pabrik di pasar global.

### 1.5.2 Dampak Ekonomi
1. **Bagi Petani Swadaya:** Menekan pengeluaran pendataan ketertelusuran karena identitas *Virtual RFID* dibangkitkan langsung dari ciri alami buah dengan biaya yang minim dan terjangkau, serta mengamankan nilai jual panen dari risiko penolakan buah di pabrik.
2. **Bagi Pabrik Kelapa Sawit (PKS):** Verifikasi cepat berbasis biometrik dan *Virtual RFID* memangkas waktu serta biaya operasional pemeriksaan buah di jembatan timbang, sekaligus mencegah kerugian finansial akibat tercampurnya buah tanpa legalitas ke dalam pasokan minyak sawit bersertifikasi.

---

# BAB II TINJAUAN PUSTAKA

Kajian pustaka ini diuraikan melalui studi acuan primer jurnal ilmiah terbaru yang melandasi ide penelitian, disajikan secara sistematis dari tinjauan makro (*traceability*) hingga mikro-teknis (algoritma komputasi). Pada setiap uraian, disertakan pula perbandingan ide terdahulu dengan gagasan kebaruan (*novelty*) dari proyek Capstone ini.

**Ketertelusuran Kelapa Sawit (*Traceability to Plantation*) dan Kebijakan EUDR**  
Penerapan sistem ketertelusuran hingga ke tingkat perkebunan (*Traceability to Plantation* / TTP) telah menjadi kewajiban mutlak bagi industri kelapa sawit rakyat. Regulasi *European Union Deforestation Regulation* (EUDR) secara spesifik mewajibkan disertakannya poligon dan titik koordinat geospasial presisi untuk memastikan asal-usul buah terbebas dari lahan deforestasi pasca-2020 (European Parliament, 2023). Falgenti et al. (2025) dalam studinya menekankan bahwa segregasi Tandan Buah Segar (TBS) di tingkat pabrik tidak akan berjalan lancar tanpa adanya instrumen hulu pengumpul data geospasial yang presisi di tingkat pekebun.
**Keterkaitan dengan Gagasan Penelitian:** Teori kepatuhan regulasi ini menjadi landasan dasar arsitektur penelitian. Berbeda dengan penelitian sebelumnya yang hanya berfokus pada sistem pabrik (hilir), riset ini secara proaktif merancang instrumen hulu berupa aplikasi *Progressive Web App* (PWA) bertenaga basis data lokal (SpatiaLite). Sistem ini difokuskan untuk mengelola titik poligon GeoJSON dan identitas Bio-UID pohon guna mendukung proses pendeteksian ulang dan validasi asal-usul buah di pabrik secara mandiri.

**Pelabelan Fisik (RFID & Barcode) dan Keterbatasannya**  
Pendekatan konvensional untuk merekam titik panen umumnya bertumpu pada penandaan tag fisik. Tinjauan sistematis oleh Tarjan et al. (2014) menunjukkan adopsi kode QR visual dalam rantai pasok pangan. Di sisi lain, wacana mekanisasi pelacakan logistik berat (seperti kayu dan sawit) sering mengusulkan adopsi *RFID Nail Tag* (tag RFID berwujud paku baja) yang ditancapkan secara fisik ke objek. Namun, implementasi pelabelan fisik semacam ini memiliki kelemahan empiris yang fatal: (1) paku RFID menimbulkan biaya operasional berulang (*consumable cost*) yang mahal (sekitar Rp 2.500–4.000 per paku), (2) paku baja menghadirkan risiko kerusakan parah pada mesin perontok (*thresher*) di pabrik jika tertinggal di dalam tandan buah, dan (3) stiker/kode QR rentan terkelupas akibat cuaca dan kelembaban kebun.
**Perbandingan dan Kebaruan (Novelty):** Penelitian ini membuang sepenuhnya kebutuhan komponen pelabelan fisik mekanik tersebut (sebagaimana dirangkum pada Tabel 1). Sebagai gantinya, penelitian mengusulkan identitas nirkontak yang menghadirkan kebaruan berupa biaya operasional yang sangat minim dan hemat (*low-cost OpEx*) tanpa beban pengeluaran tag fisik berulang, serta jaminan keamanan 100% pada fasilitas mesin pabrik.

**Tabel 1 Evaluasi Komparatif Metode Fisik vs. Penelitian Ini**

| Parameter Evaluasi | RFID Paku Fisik (*Nail Tag*) | Tag Visual Stiker (Tarjan et al., 2014) | Virtual RFID Biometrik (Gagasan Baru) |
|:---|:---|:---|:---|
| **Wujud Fisik Penanda** | Paku logam ditancapkan ke buah | Stiker laminasi menempel di buah | **Nir-Fisik (Identitas Komputasional)** |
| **Metode Penandaan** | Manual (kontak fisik langsung) | Manual (ditempel satu per satu) | **Otomatis via Edge-AI dari udara** |
| **Biaya Konsumabel (OpEx)** | Sangat Tinggi (Beban petani) | Rendah namun tetap ada biaya cetak | **Sangat Hemat / Minim (Nir-Tag Fisik)** |
| **Kebutuhan Hardware Khusus** | Pemindai UHF RFID mahal | Pemindai QR (*Barcode Scanner*) | **Kamera RGB Standar & Sensor ToF** |
| **Keamanan Mesin Pabrik** | Sangat berbahaya (*thresher rusak*) | Aman (kertas hancur di digester) | **100% Aman (Tidak ada material asing)** |
| **Jarak Pemindaian (Akurasi)** | Sangat dekat (0.1 - 0.5 meter) | Jarak dekat (0.5 - 1.0 meter) | **Jarak tembak aman (1.5 - 3.0 meter)** |
| **Ketahanan di Lapangan** | Persisten (namun sulit dicabut) | Rentan rusak/hilang (lumpur & hujan) | **Mutlak/Persisten (Bawaan fisik buah)** |

**Transisi menuju Identitas Digital (*Virtual RFID*)**  
Sebagai antitesis dari tag fisik, konsep *Virtual RFID* mengikatkan identitas digital secara matematis dengan fitur intrinsik objek (Tarjan et al., 2014). Dalam arsitektur riset ini, identitas digital nirkontak (*Bio-UID*) dibangkitkan menggunakan algoritma hash kriptografis standar UUIDv5 (RFC 4122).
**Keterkaitan dengan Gagasan Penelitian:** Identitas dibangkitkan secara *offline-first* dengan formula matematis yang menggabungkan *namespace* kebun, enkripsi spasio-temporal, dan tanda tangan biometrik (SHA256). Formulasi kebaruan yang diusulkan adalah:
`Bio-UID = UUIDv5(Namespace_Estate, Geohash(Lat, Lon) + Cartesian_ID + SHA256(Fitur_Biometrik))`
Formula ini mengatasi celah penelitian pelacakan konvensional dengan memastikan setiap buah memiliki identitas mutlak yang dihasilkan secara luring (tanpa internet) langsung dari kebun (*blank spot area*).

**Biometrik Alamiah Tandan Buah (*Fruit Fingerprinting*)**  
Mekanisme pengunci untuk *Virtual RFID* pada riset ini digerakkan oleh biometrik alamiah (karakteristik fisik bawaan objek). Konsep *fruit fingerprinting* ini dilandasi oleh studi Payne et al. (2013) yang berhasil mengidentifikasi komoditas mangga individual melalui pemetaan titik bintik lentisel (*lenticel*) di kulit buahnya. 
**Perbandingan dan Kebaruan (Novelty):** Mengingat kelapa sawit tidak memiliki lentisel yang kontras seperti mangga, riset ini merumuskan model "sidik jari" baru khusus untuk tandan sawit. Fitur ini dibangun atas tiga variabel anatomi: (1) Kerapatan brondolan buah (D-fruitlet), (2) Morfologi rasio aspek (AR), dan (3) Ekstraksi matriks tekstur *Gray-Level Co-occurrence Matrix* / GLCM (Haralick et al., 1973). Seluruh ekstraksi dinormalisasi menggunakan teknik pengambilan sampel multi-titik (*multi-point sampling*) berbasis *Region of Interest* (RoI) berdiameter 10 cm pada beberapa titik permukaan tandan guna membentuk vektor fitur numerik komposit yang unik, representatif, dan tahan terhadap variasi rotasi.

**Implementasi Ekstraksi Biometrik via *Edge-AI* pada Wahana Drone**  
Penelitian terdahulu mengenai klasifikasi kematangan sawit oleh Al-Sabaawi & Hashim (2023) masih terbatas pada pengolahan statis citra di lingkungan laboratorium terkontrol. Sebaliknya, Wang et al. (2022) telah membuktikan bahwa algoritma ringan seperti keluarga YOLO sangat mumpuni berjalan pada peranti terbatas (*Edge device*).
**Keterkaitan dengan Gagasan Penelitian:** Riset ini mengawinkan kedua landasan teori tersebut dengan menanamkan model YOLO Nano terkuantisasi INT8 pada *Single Board Computer* (Raspberry Pi) di atas wahana drone. Guna menjamin kestabilan skala biometrik dari udara secara empiris, riset ini mengimplementasikan kebaruan fusi sensor (Li et al., 2021) antara modul *Time-of-Flight* (VL53L1X), estimasi lensa *pinhole* (Z_visual = f * W_riil / w_bbox), dan telemetri MAVLink. Integrasi ini memungkinkan pembacaan biometrik sawit secara *real-time* dari jarak tembak aman (1.5 - 3 meter), memproyeksikan sistem koordinat ganda (Cartesian lokal dan GPS WGS84 global), serta menghilangkan sepenuhnya risiko drone menabrak pelepah berduri.



# BAB III METODE RISET

Metode riset mengadopsi pendekatan purwarupa (*prototyping*) terapan dalam tiga siklus kecerdasan: *Intelligence Experiences* (akuisisi data empiris), *Intelligence Implementation* (pengembangan model dan algoritma), serta *Intelligence Creation* (integrasi fisik, perangkat lunak, dan validasi *end-to-end*).

## 3.1 Problem Framing

Tahap ini memetakan lima rumusan masalah teknis, metode rekayasa bertahap, dan target capaian terukur pada Tabel 3.1.

**Tabel 3.1 Pemetaan Permasalahan, Kajian Pustaka, Cara Pembuatan, dan Target Capaian**

| No | Permasalahan | Ringkasan Pustaka & Celah | Cara Pembuatan / Langkah Rekayasa | Target Terukur |
|:---:|:---|:---|:---|:---|
| 1 | Modul kamera cerdas nirkontak ringan & murah pada drone (jarak 1,5–3 m). | Belum tersedia modul inspeksi nirkontak ringan berbasis komputer mini untuk sawit rakyat tanpa risiko benturan tajuk (Wang et al., 2022; Farrell et al., 2020). | 1. Rancang *enclosure* 3D PETG dengan peredam getaran silikon.<br>2. Integrasikan Raspberry Pi 4 (8 GB), kamera Pi V2, sensor ToF VL53L1X, dan UBEC 5V 3A.<br>3. Konfigurasi Linux *systemd daemon* untuk *autostart* otomatis saat daya drone aktif. | Bobot < 185 g, dimensi ≤ 12×8×5 cm, daya < 8,5 W, stabil di jarak 1,5–3,0 m. |
| 2 | Ekstraksi ciri biometrik alami tandan sawit via *multi-point sampling* (RoI 10 cm). | Belum ada eksplorasi ekstraksi tekstur mikro GLCM (Haralick et al., 1973) dengan *multi-point sampling* untuk mengatasi variasi sudut dan rotasi tandan di kebun. | 1. Latih model YOLO Nano INT8 (.tflite/.onnx) pada Raspberry Pi untuk deteksi tandan.<br>2. Ekstrak 3–5 area lingkaran RoI 10 cm (zona apikal, median, basal).<br>3. Hitung kerapatan brondolan, rasio bentuk, dan tekstur GLCM (kontras, homogenitas, energi).<br>4. Gabungkan menjadi vektor fitur komposit via normalisasi *triplet-loss*. | mAP@50 ≥ 85%, inferensi ≥ 10 FPS, durasi ekstraksi ≤ 400 ms. |
| 3 | Penentuan koordinat luring lokal kanopi (*pinhole* + ToF) dan integrasi GPS WGS84. | Belum ada fusi sensor ToF-*pinhole* dan telemetri drone untuk pemetaan posisi buah ke koordinat lokal pohon dan WGS84 (Hartley & Zisserman, 2004; Li et al., 2021). | 1. Hitung estimasi jarak visual lubang jarum (*pinhole*) dari lebar kotak deteksi.<br>2. Fusikan jarak visual dengan pembacaan sensor ToF via *Kalman Filter*.<br>3. Konversi posisi piksel dan jarak ke koordinat Cartesian kanopi (X, Y, Z).<br>4. Translasi ke GPS WGS84 via parser pesan telemetri MAVLink UART. | Galat jarak ≤ 5 cm, resolusi lokal kanopi ≤ 10 cm, simpangan GPS ≤ 2,5 m. |
| 4 | Pembangkitan identitas digital (*Virtual RFID* / Bio-UID) deterministik *offline-first*. | Belum ada identitas digital deterministik nirkontak berbasis standar RFC 4122 langsung dari kebun (*blank spot*) untuk pemenuhan regulasi EUDR (Tarjan et al., 2014). | 1. Formulasikan hash RFC 4122 deterministik: UUIDv5 dari gabungan ID kebun, Geohash WGS84, ID kanopi, dan SHA-256 biometrik.<br>2. Simpan record data ke basis data spasial lokal SpatiaLite secara *offline-first*.<br>3. Bangun modul ekspor otomatis batas kebun dan pohon ke GeoJSON ringkas. | Durasi ID ≤ 10 ms, zero collision pada 1.000 data, tulis SpatiaLite ≤ 50 ms, GeoJSON ≤ 50 KB. |
| 5 | Pengenalan kembali (*re-identification*) biometrik tandan di stasiun sortasi pabrik. | Belum ada algoritma verifikasi visual nirkontak (*set-to-set matching*) berbobot ringan untuk mencocokkan fisik tandan langsung ke basis data kebun asal (Falgenti et al., 2025). | 1. Pilih ID kebun pengirim pada antarmuka web PWA di stasiun sortasi pabrik.<br>2. Rekam video putaran tandan (2–3 detik) dan normalisasi iluminasi via CLAHE.<br>3. Ekstrak fitur multi-RoI dan jalankan *Set-to-Set Matching* dengan *Cosine Similarity* terhadap basis data kebun asal.<br>4. Validasi keputusan otomatis: status VERIFIED jika skor kemiripan ≥ 85%, atau UNRECOGNIZED jika tidak cocok. | Waktu verifikasi ≤ 2 detik/tandan, skor kemiripan ≥ 85%, TPR ≥ 90%, FMR ≤ 2%. |

## 3.2 Metodologi Penelitian

### 3.2.1 Pendekatan Penelitian
Riset dijalankan dalam tiga fase terpadu: eksplorasi empiris (*Experiences*), perancangan algoritma (*Implementation*), dan perakitan purwarupa serta validasi (*Creation*) sebagaimana dipetakan pada Tabel 3.2.

**Tabel 3.2 Fase Penelitian dan Pemetaan Masalah**

| Fase | Fokus Kegiatan | Masalah | Luaran Utama |
|:---|:---|:---:|:---|
| **Intelligence Experiences** (3.3) | Pengadaan komponen fisik dan akuisisi data multi-modal lapangan. | 1–5 | Dataset citra multi-RoI, video sortasi, kalibrasi sensor, skema EUDR. |
| **Intelligence Implementation** (3.4) | Pelatihan AI, algoritma fusi sensor, mesin Bio-UID, dan pencocokan. | 2–5 | Model YOLO Nano INT8, fungsi fusi ToF-*pinhole*, UUIDv5, *Set-to-Set*. |
| **Intelligence Creation** (3.5) | Perakitan modul pod, aplikasi web PWA *offline*, dan uji rantai pasok. | 1–5 | Purwarupa *Vision Pod*, aplikasi PWA kebun & pabrik, laporan validasi. |

### 3.2.2 Teknik Pengumpulan Data
1. **Perekaman Visual:** Pengambilan 500 citra tandan di kebun (jarak 1,5–3,0 m) dan 50 rekaman video putaran buah (2–3 detik) di sortasi pabrik.
2. **Wawancara Terstruktur:** Wawancara petani mitra dan petugas sortasi terkait tata kelola panen, STD-B, batas lahan, dan alur TBS.
3. **Pengukuran Terkontrol (*Benchmarking*):** Uji kalibrasi sensor ToF dan visual terhadap meteran laser (1,0–3,0 m), serta penimbangan massa dan konsumsi daya modul.
4. **Pencatatan Otomatis (*System Logging*):** Pencatatan log MAVLink, kecepatan FPS, durasi pembuatan Bio-UID, waktu pencocokan, dan suhu CPU.

### 3.2.3 Teknik Analisis Data
Evaluasi performa mengacu pada perbandingan data terukur terhadap ambang batas pada Tabel 3.3.

**Tabel 3.3 Indikator dan Teknik Analisis Data**

| Masalah | Parameter yang Diukur | Metode / Teknik Analisis |
|:---:|:---|:---|
| 1 | Massa (g), dimensi (cm), daya (W), suhu CPU (°C). | Pengukuran jangka sorong, timbangan digital, wattmeter, dan log suhu CPU 60 menit (< 80°C). |
| 2 | mAP@50, laju FPS, durasi ekstraksi ciri komposit. | Evaluasi matriks konfusi deteksi dan *benchmarking* eksekusi OpenCV/GLCM pada Raspberry Pi. |
| 3 | Galat jarak (cm), resolusi lokal, simpangan GPS (m). | Kalkulasi MAE jarak sensor vs laser dan jarak Euclidean koordinat GPS terhadap patokan riil. |
| 4 | Durasi Bio-UID (ms), *collision rate*, ukuran GeoJSON. | Uji simulasi 1.000 data sintesis, validasi kunci SpatiaLite, dan audit kapasitas berkas. |
| 5 | Durasi verifikasi (s), *Cosine Similarity*, TPR, FMR. | Pengujian *set-to-set matching* video sortasi vs drone dan analisis kurva ROC (ambang ≥ 85%). |

### 3.2.4 Pelaksana Penelitian
- **Yustianas Rombon (Ketua / SC 2):** Fusi sensor jarak (ToF + *pinhole*), transformasi koordinat lokal ke GPS WGS84, dan integrasi fisik (Masalah 1 & 3).
- **Muhammad Reza Sugiarto (SC 1):** Pelatihan YOLO Nano INT8, standardisasi *multi-point* RoI 10 cm, ekstraksi biometrik, dan *Set-to-Set Matching* (Masalah 2 & 5).
- **Rafael Gala Herlambang (RD):** Pangkalan data SpatiaLite, skema EUDR, mesin Bio-UID UUIDv5, dan GeoJSON (Masalah 4).
- **Nuzurul Haqi Fadillah (RPL):** Aplikasi PWA *offline*, backend FastAPI, komunikasi MAVLink UART, dan mekanik pod (Masalah 1, 5, & integrasi).

## 3.3 Intelligence Experiences

Fase ini mengumpulkan instrumen fisik dan dataset empiris sebagai bahan baku perancangan:
1. **Modul Pod (Masalah 1):** Seleksi komponen hemat daya, pengadaan Raspberry Pi 4 (8 GB), kamera Pi V2, sensor ToF VL53L1X, dan UBEC 5V 3A, serta uji kestabilan 2 jam.
2. **Biometrik Tandan (Masalah 2):** Pengambilan ≥ 500 citra tandan di kebun pada jarak 1,5–3,0 m, anotasi Roboflow (*unripe, ripe, overripe*), dan pemotongan multi-titik RoI 10 cm (apikal, median, basal).
3. **Koordinat & GPS (Masalah 3):** Kalibrasi kamera dan sensor ToF pada 5 titik jarak (1,0–3,0 m) terhadap laser, serta perekaman telemetri MAVLink dari *flight controller*.
4. **Data Legalitas EUDR (Masalah 4):** Analisis ketentuan EUDR/ISPO, identifikasi format STD-B dan batas lahan kebun sampel, serta penyusunan kamus data SpatiaLite.
5. **Citra Sortasi Pabrik (Masalah 5):** Perekaman video putaran buah (2–3 detik) pada 50 sampel di stasiun sortasi (200–500 lux) dengan variasi sudut dan kematangan.

Kegiatan dan pembagian tugas fase *Experiences* disajikan pada Tabel 3.4.

**Tabel 3.4 Ringkasan Kegiatan Intelligence Experiences**

| No | Kegiatan Utama | Luaran Data / Perangkat | Penanggung Jawab |
|:---:|:---|:---|:---|
| 1 | Pengadaan komponen pod & uji ketahanan daya. | Perangkat komputasi tepi teruji. | Seluruh Tim |
| 2 | Akuisisi citra kebun & anotasi multi-RoI 10 cm. | Dataset 500 citra beranotasi. | Reza (SC 1) |
| 3 | Kalibrasi ToF-*pinhole* & akuisisi log MAVLink. | Tabel kalibrasi jarak & log telemetri. | Yustianas (SC 2) & Haqi (RPL) |
| 4 | Studi regulasi EUDR/STD-B & skema basis data. | Skema pangkalan data SpatiaLite. | Rafael (RD) |
| 5 | Perekaman video inspeksi putaran buah di pabrik. | Dataset video 50 sampel sortasi. | Reza (SC 1) & Haqi (RPL) |

## 3.4 Intelligence Implementation

Fase ini membangun model kecerdasan buatan, algoritma spasial, dan sistem kriptografi:
1. **Ekstraksi Biometrik Multi-Titik (Masalah 2):** Pelatihan YOLO Nano INT8 (.tflite/.onnx). Setiap deteksi tandan diambil 3–5 RoI diameter 10 cm untuk mengekstrak kerapatan brondolan, rasio bentuk, dan tekstur GLCM (kontras, homogenitas, energi), lalu dipadukan menjadi vektor fitur komposit via normalisasi *triplet-loss* (Target: mAP@50 ≥ 85%, ≥ 10 FPS, ekstraksi ≤ 400 ms).
2. **Fusi Koordinat Spasial (Masalah 3):** Estimasi jarak optik *pinhole* difusikan dengan sensor ToF via *Kalman Filter*. Posisi piksel dan jarak dikonversi ke koordinat Cartesian kanopi (X, Y, Z), lalu ditranslasikan ke GPS WGS84 global via telemetri MAVLink (`GLOBAL_POSITION_INT` & `ATTITUDE`) (Target: galat jarak ≤ 5 cm, simpangan GPS ≤ 2,5 m).
3. **Mesin Kriptografi Bio-UID (Masalah 4):** Pembangkitan identitas deterministik standar RFC 4122 (UUIDv5) dari gabungan ID kebun (*Namespace*), enkripsi geospasial (*Geohash* WGS84 presisi 8 karakter), ID posisi kanopi, dan *hash* SHA-256 biometrik. Data disimpan luring ke SpatiaLite dan diekspor ke GeoJSON untuk audit EUDR (Target: durasi ≤ 10 ms, zero collision pada 1.000 uji, GeoJSON ≤ 50 KB).
4. **Verifikasi Pabrik (Masalah 5):** Validasi buah di stasiun sortasi melalui filter ID kebun pengirim via web PWA, normalisasi pencahayaan via CLAHE, dan pencocokan multi-sudut *Cosine Similarity* terhadap basis data kebun asal dengan status **VERIFIED** jika kemiripan ≥ 85% (Target: verifikasi ≤ 2 detik/tandan, TPR ≥ 90%, FMR ≤ 2%).

Kegiatan dan pembagian tugas fase *Implementation* disajikan pada Tabel 3.5.

**Tabel 3.5 Ringkasan Kegiatan Intelligence Implementation**

| No | Modul Algoritma / Rekayasa | Fokus Implementasi | Penanggung Jawab |
|:---:|:---|:---|:---|
| 1 | YOLO Nano & Ekstraksi Multi-RoI | Kuantisasi INT8, fitur komposit GLCM/bentuk, *triplet-loss*. | Reza (SC 1) |
| 2 | Fusi ToF-*Pinhole* & MAVLink | *Kalman Filter* jarak, Cartesian kanopi, translasi WGS84. | Yustianas (SC 2) & Haqi (RPL) |
| 3 | Mesin Bio-UID & SpatiaLite | Hash deterministik UUIDv5, SpatiaLite *offline*, GeoJSON. | Rafael (RD) |
| 4 | Verifikasi *Set-to-Set Matching* | Filter kandidat, pra-pemrosesan CLAHE, *Cosine Similarity*. | Reza (SC 1) & Haqi (RPL) |

## 3.5 Intelligence Creation

Fase ini mengintegrasikan seluruh perangkat keras, perangkat lunak, dan validasi lapangan:
1. **Purwarupa Smart Vision Pod (Masalah 1):** Fabrikasi *enclosure* 3D PETG dengan peredam getaran silikon, instalasi modul daya UBEC 5V 3A, dan otomatisasi *systemd daemon autostart* (Target: bobot ≤ 185 g, dimensi ≤ 12×8×5 cm, daya < 8,5 W, boot-to-service < 45 s).
2. **Aplikasi Web PWA Offline-First (Integrasi 2–5):** Pengembangan antarmuka PWA berbasis backend FastAPI pada Raspberry Pi via WiFi *Access Point* mandiri, menyediakan portal pemetaan kebun petani, verifikasi panen mandor di TPH, dan verifikasi sortasi pabrik (Target: respons API < 200 ms, muat luring < 2 s).
3. **Uji Rantai Pasok End-to-End (Evaluasi 1–5):** Simulasi operasional penuh melintasi 4 tahap: pemindaian drone di kebun, verifikasi panen di TPH, pengangkutan TBS, dan verifikasi biometrik di pabrik (Target: TPR ≥ 90%, validasi ketertelusuran 100% digital tanpa tag fisik).

Kegiatan dan pembagian tugas fase *Creation* disajikan pada Tabel 3.6.

**Tabel 3.6 Ringkasan Kegiatan Intelligence Creation**

| No | Kegiatan Integrasi | Luaran Sistem | Penanggung Jawab |
|:---:|:---|:---|:---|
| 1 | Perakitan fisik *Smart Vision Pod*. | Purwarupa pod terpasang pada wahana drone. | Seluruh Tim |
| 2 | Konfigurasi sistem operasi & *autostart*. | Layanan *daemon* siap pakai otomatis. | Haqi (RPL) & Yustianas (Ketua) |
| 3 | Pembangunan web PWA & SpatiaLite. | Aplikasi PWA *offline* (Kebun, TPH, Pabrik). | Haqi (RPL), Rafael (RD), Reza (SC 1) |
| 4 | Uji coba rantai pasok *end-to-end*. | Laporan validasi ketertelusuran rantai pasok. | Seluruh Tim (Dikoordinasi Ketua) |

---

# BAB IV LUARAN RISET

Luaran yang ditargetkan dari pelaksanaan riset Capstone ini mencakup tiga luaran utama yang terukur dan aplikatif:

1. **Purwarupa Teknologi (*Working Prototype*)**
   - **Perangkat Keras (*Smart Vision & Ranging Pod*):** Modul kamera cerdas nirkontak berbasis *Edge-AI* (Raspberry Pi 4, kamera Pi V2, dan sensor ToF VL53L1X) pada drone yang mampu mendeteksi kematangan tandan, mengukur jarak terbang aman (1,5–3 m), serta memetakan posisi buah ke GPS WGS84 secara luring.
   - **Perangkat Lunak (Aplikasi Web PWA *Offline-First*):** Sistem aplikasi web responsif terpadu untuk pemetaan pohon di kebun, verifikasi panen mandor di TPH, dan modul pencocokan biometrik (*Set-to-Set Matching*) di stasiun sortasi pabrik.
   - **Fungsi / Kegunaan:** Menghadirkan sistem ketertelusuran digital mandiri (*Virtual RFID*) tanpa biaya tag/stiker fisik (*zero consumable cost*), membuktikan kepatuhan regulasi EUDR dan sertifikasi ISPO, serta mencegah kerusakan mesin perontok (*thresher*) pabrik akibat paku/benda asing.

2. **Dataset Acuan Pengembangan (*Reference Benchmark Dataset*)**
   - **Dataset Citra Tandan Kebun (Multi-RoI):** Koleksi ≥ 500 citra resolusi tinggi tandan buah sawit di kebun rakyat yang telah dianotasi kotak pembatas dan potongan multi-titik (*Region of Interest* 10 cm) pada zona apikal, median, dan basal dalam berbagai kondisi pencahayaan alami.
   - **Dataset Video Inspeksi Sortasi Pabrik:** Rekaman sekuens video putaran tandan (50 sampel) di stasiun sortasi pabrik kelapa sawit di bawah pencahayaan lampu ruangan (200–500 lux).
   - **Fungsi / Kegunaan:** Menjadi basis data acuan terstandarisasi (*benchmark*) bagi akademisi, peneliti, dan industri untuk pengembangan riset kecerdasan buatan, visi komputer, dan pemodelan biometrik tanaman perkebunan di masa mendatang.

3. **Kekayaan Intelektual (Hak Cipta dan Paten Sederhana)**
   - **Paten Sederhana:** Pendaftaran invensi terapan untuk *"Sistem dan Metode Pembangkitan Identitas Digital Biometrik Alamiah Tandan Buah Sawit Berbasis Fusi Sensor Spasial dan Algoritma Pencocokan Citra Luring"*.
   - **Hak Cipta Program Komputer:** Pencatatan ciptaan resmi atas seluruh kode program (*source code*) sistem cerdas terintegrasi, meliputi model inferensi *Edge-AI* YOLO Nano INT8, mesin kriptografi Bio-UID (UUIDv5), backend FastAPI, dan antarmuka aplikasi PWA *offline*.
   - **Luaran Publikasi:** Publikasi artikel ilmiah pada jurnal nasional terakreditasi / konferensi internasional bereputasi, serta dokumen laporan akhir penelitian lengkap.

Visualisasi struktur luaran riset disajikan pada diagram alir berikut:

```mermaid
graph TD
    classDef center fill:#1a365d,stroke:#ed8936,stroke-width:3px,color:#ffffff,font-size:14px,font-weight:bold;
    classDef node fill:#ebf8ff,stroke:#2b6cb0,stroke-width:2px,color:#2c5282,font-size:12px,font-weight:bold,rx:6px,ry:6px;
    classDef detail fill:#ffffff,stroke:#a0aec0,stroke-width:1px,stroke-dasharray: 3 3,color:#4a5568,font-size:11px,rx:4px,ry:4px;

    MAIN(("🎯 TARGET<br/>LUARAN RISET")):::center

    N1["🛠️ 1. Purwarupa Teknologi"]:::node
    D1["• Pod Cerdas Drone (Hardware)<br/>• Aplikasi Web PWA Offline (Software)<br/>• Ketertelusuran EUDR/ISPO (Virtual RFID)"]:::detail

    N2["📊 2. Dataset Acuan Riset"]:::node
    D2["• ≥500 Citra Kebun Multi-RoI 10 cm<br/>• 50 Video Sortasi Putaran TBS<br/>• Benchmark Visi Komputer Sawit"]:::detail

    N3["📜 3. Kekayaan Intelektual (KI)"]:::node
    D3["• Paten Sederhana Biometrik Virtual RFID<br/>• Hak Cipta Source Code Software<br/>• Publikasi Ilmiah & Laporan Akhir"]:::detail

    MAIN ==> N1 -.-> D1
    MAIN ==> N2 -.-> D2
    MAIN ==> N3 -.-> D3
```

---

# BAB V JADWAL KEGIATAN

Rencana jadwal kegiatan penelitian dan pembuatan purwarupa Capstone ini akan dilaksanakan selama 8 (delapan) bulan. Proses ini dimulai dari tahapan observasi lapangan, proses rekayasa sistem (*engineering*), iterasi pelatihan AI, hingga penyusunan laporan akhir dan publikasi. 

Rincian jadwal kegiatan disajikan dalam bentuk *bar chart* yang telah disesuaikan dengan format panduan teknis pada Tabel 5.1 berikut:

**Tabel 5.1 Rencana Jadwal Kegiatan Penelitian**

| No | Jenis Kegiatan | Bulan 1 | Bulan 2 | Bulan 3 | Bulan 4 | Bulan 5 | Bulan 6 | Bulan 7 | Bulan 8 |
|:---|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | Observasi Lapangan & Studi Pustaka Mendalam | ██ | ██ | | | | | | |
| 2 | Analisis Kebutuhan & Desain Arsitektur Sistem | ██ | ██ | | | | | | |
| 3 | Pengumpulan Dataset & Standardisasi Anotasi | | | ██ | ██ | | | | |
| 4 | Pembuatan Desain CAD 3D & Perakitan Modul | | | ██ | ██ | | | | |
| 5 | Pelatihan Model YOLO & Ekstraksi Fitur Biometrik | | | | ██ | ██ | | | |
| 6 | Pemrograman Database & Pembangkitan Bio-UID | | | | | ██ | ██ | | |
| 7 | Pengembangan Aplikasi Dashboard Offline PWA | | | | | | ██ | ██ | |
| 8 | Integrasi Menyeluruh Hardware, Software & MAVLink | | | | | | ██ | ██ | |
| 9 | Uji Coba Lapangan Terpadu (*Flight Test*) | | | | | | | ██ | ██ |
| 10 | Evaluasi, Penyusunan Laporan Akhir & Publikasi | | | | | | | ██ | ██ |

## 5.1 Matriks Pembagian Peran Anggota Tim

Untuk mengeksekusi jadwal di atas, keempat mahasiswa Jurusan Informatika berkolaborasi secara sinergis dengan rincian pembagian peran lintas-kompetensi (*cross-functional*) sebagaimana disajikan pada Tabel 5.2.

**Tabel 5.2 Matriks Pembagian Tugas Tim Pengembang (4 Anggota)**

| No | Nama Anggota | NIM | Divisi | Tanggung Jawab Utama dalam Kegiatan |
|:---|:---|:---|:---|:---|
| 1 | **Yustianas Rombon** *(Ketua)* | 064002300015 | Sistem Cerdas (SC 2) | **Spatial Positioning & Dual Ranging:**<br>● Mengembangkan algoritma estimasi jarak ganda (*offline* via ToF VL53L1X dan skala visual *pinhole camera*, serta *online* via telemetri MAVLink).<br>● Merancang pemetaan koordinat Cartesian lokal kanopi pohon dan proyeksinya ke koordinat GPS global WGS84. |
| 2 | **Muhammad Reza Sugiarto** | 064002300035 | Sistem Cerdas (SC 1) | **Edge-AI & Biometric Vision Model:**<br>● Membangun algoritma visi komputer khusus untuk ekstraksi ciri biometrik alamiah (kerapatan buah, tekstur GLCM, bentuk kontur).<br>● Mengimplementasikan modul normalisasi *Region of Interest* (RoI) $10\text{ cm}$ sebagai basis input ketertelusuran murni. |
| 3 | **Rafael Gala Herlambang** | 064002300036 | Rekayasa Data (RD 1) | **Virtual RFID Engine, Geodatabase & Kepatuhan:**<br>● Merancang mesin pembangkitan Bio-UID berbasis hash kriptografis UUIDv5.<br>● Mengelola basis data spasial lokal (SQLite/SpatiaLite) terdistribusi (*offline-first*).<br>● Membangun skema ekspor poligon GeoJSON sesuai regulasi EUDR. |
| 4 | **Nuzurul Haqi Fadillah** | 064002300022 | Rekayasa Perangkat Lunak (RPL) | **Software Engineering (Fullstack & Telemetry):**<br>● Membangun antarmuka aplikasi PWA yang responsif untuk operasional petani.<br>● Membangun *bridge* komunikasi protokol MAVLink dengan *Flight Controller* drone.<br>● Mengembangkan arsitektur backend REST API via FastAPI di Raspberry Pi. |

---

# DAFTAR PUSTAKA

Al-Sabaawi, A., & Hashim, U. (2023). Oil Palm Ripeness Classification using CIE-LAB and CLAHE. *E3S Web of Conferences*, 377, 01012. https://doi.org/10.1051/e3sconf/202337701012

Laimek, P., Kongprawechnon, W., Phatrapornnant, T., & Isshiki, T. (2023). High-Value Fruit Biometric Identification via Triplet-Loss Technique. *2023 8th International Conference on Control and Robotics Engineering (ICCRE)*, 1-6. https://doi.org/10.1109/ICCRE57112.2023.10155611

Badan Pengelola Dana Perkebunan Kelapa Sawit (BPDPKS). (2023). *Laporan Kinerja dan Statistik Kelapa Sawit Indonesia 2023*. Kementerian Keuangan Republik Indonesia, Jakarta.

Direktorat Jenderal Perkebunan (Ditjenbun). (2024). *Statistik Perkebunan Unggulan Nasional 2022–2024: Kelapa Sawit*. Kementerian Pertanian Republik Indonesia, Jakarta.

European Parliament and Council of the European Union. (2023). Regulation (EU) 2023/1115 on the making available on the Union market and the export from the Union of certain commodities and products associated with deforestation and forest degradation (EUDR). *Official Journal of the European Union*, L 150, 206–247.

Falgenti, K., Arkeman, Y., Syamsu, K., & Hambali, E. (2025). Enhancing Traceability and Sustainability in Smallholder Oil Palm Plantations Through Gap Analysis and Machine Learning. *ASEAN Journal on Science and Technology for Development*, 43(1), Article 11. https://doi.org/10.61931/2224-9028.1637

Farrell, M., et al. (2020). A Low-Cost, Aerial Sensor Deployment Mechanism for Environmental Monitoring. *IEEE Robotics and Automation Letters*, 5(2), 2555–2562. https://doi.org/10.1109/LRA.2020.2972828

Feng, H., et al. (2021). Application of QR code and smart mobile devices in agricultural product quality traceability. *Computers and Electronics in Agriculture*, 188, 106340. https://doi.org/10.1016/j.compag.2021.106340

Haralick, R. M., Shanmugam, K., & Dinstein, I. (1973). Textural Features for Image Classification. *IEEE Transactions on Systems, Man, and Cybernetics*, SMC-3(6), 610–621. https://doi.org/10.1109/TSMC.1973.4309314

Hartley, R., & Zisserman, A. (2004). *Multiple View Geometry in Computer Vision* (2nd ed.). Cambridge University Press.

Jain, A. K., Nandakumar, K., & Ross, A. (2016). 50 years of biometric research: Accomplishments, challenges, and opportunities. *Pattern Recognition Letters*, 79, 80–105. https://doi.org/10.1016/j.patrec.2015.12.013

Jelsma, I., Schoneveld, G. C., Zoomers, A., & van Oosten, C. (2017). Unpacking Indonesia's independent oil palm smallholders: An actor-network perspective. *Forest Policy and Economics*, 81, 32–41. https://doi.org/10.1016/j.forpol.2017.05.002

Kementerian Pertanian Republik Indonesia. (2020). *Peraturan Menteri Pertanian Republik Indonesia Nomor 38 Tahun 2020 tentang Penyelenggaraan Sertifikasi Perkebunan Kelapa Sawit Berkelanjutan Indonesia*. Berita Negara Republik Indonesia Tahun 2020 Nomor 1391. Jakarta.

Koltiva. (2024). *Traceability to Plantation (TTP) and EUDR Compliance for Indonesian Smallholders*. Koltiva Technical Whitepaper.

Li, H., et al. (2021). Performance Evaluation of Low-cost VL53L1X Time-of-Flight Sensor for Mobile Robot Navigation. *Sensors*, 21(11), 3845. https://doi.org/10.3390/s21113845

MAVLink Consortium. (2024). *MAVLink Common Message Set: Micro Air Vehicle Communication Protocol*. https://mavlink.io/en/messages/common.html

Molenaar, J. W., et al. (2013). *Diagnostic Study on Indonesian Oil palm Smallholders: Developing a Better Understanding of Their Performance and Potential*. International Finance Corporation (IFC), World Bank Group.

Norman, K., et al. (2019). Spatial distribution and infestation dynamics of *Setothosea asigna* and *Oryctes rhinoceros* in tropical oil palm estates. *Journal of Oil Palm Research*, 31(3), 412–424.

Redmon, J., et al. / Ultralytics. (2024). *Ultralytics YOLO: Real-time Object Detection and Segmentation Model Documentation*. https://docs.ultralytics.com

Republik Indonesia. (2020). *Peraturan Presiden Republik Indonesia Nomor 44 Tahun 2020 tentang Sistem Sertifikasi Perkebunan Kelapa Sawit Berkelanjutan Indonesia*. Lembaran Negara Republik Indonesia Tahun 2020 Nomor 77. Jakarta.

Sankaran, S., et al. (2015). Low-altitude, high-resolution aerial imaging systems for precision agriculture and plant phenotyping. *Computers and Electronics in Agriculture*, 118, 125–136. https://doi.org/10.1016/j.compag.2015.08.014


Tarjan, L., et al. (2014). A review of RFID and QR code in food supply chain traceability. *Acta Technica Corviniensis - Bulletin of Engineering*, 7(2), 167–172.

Teoh, C. C., et al. (2021). RFID-based traceability system for oil palm fresh fruit bunch supply chain. *Computers and Electronics in Agriculture*, 184, 106085. https://doi.org/10.1016/j.compag.2021.106085

Wang, Y., et al. (2022). Real-time object detection for edge devices based on lightweight YOLO algorithm. *Journal of Real-Time Image Processing*, 19(4), 785–796. https://doi.org/10.1007/s11554-022-01225-8

World Bank. (2023). *Indonesia Economic Prospects: Toward a Greener and More Resilient Agriculture*. World Bank Group, Washington, D.C.

Yallew, T., et al. (2023). Aerial Manipulation: A Review of Drone-Mounted Robotic Arms for Agricultural Applications. *Drones (MDPI)*, 7(3), 180. https://doi.org/10.3390/drones7030180

---

# LAMPIRAN

## Lampiran 1: Draf Instrumen Observasi Biometrik Tandan Buah Sawit
1. **Perekaman Dimensi & Morfologi:** Pengukuran rasio aspek ($L/W$) dan diameter tandan terstandarisasi ($cm$).
2. **Kerapatan Brondolan:** Penghitungan jumlah brondolan tampak pada luas bidang RoI diameter $10\text{ cm}$.
3. **Perekaman Ruang Warna:** Pengukuran rata-rata nilai $L^*, a^*, b^*$ pada permukaan tandan mentah, matang, dan lewat matang.
4. **Validasi Sensor Jarak:** Pengujian pembacaan sensor ToF VL53L1X vs meteran fisik laser pada jarak $1.0\text{ m}$, $1.5\text{ m}$, $2.0\text{ m}$, $2.5\text{ m}$, dan $3.0\text{ m}$.

## Lampiran 2: Draf Pedoman Wawancara (SPKS / Petani Sawit Swadaya)
1. Bagaimana prosedur administrasi dan pencatatan asal usul buah sawit yang saat ini Bapak/Ibu lakukan sebelum buah diangkut ke pengepul atau pabrik?
2. Apakah Bapak/Ibu telah memiliki Surat Tanda Daftar Budidaya (STD-B) dan peta poligon kebun untuk persiapan kepatuhan regulasi EUDR?
3. Kendala apa yang paling sering dihadapi dalam mengidentifikasi pohon dengan buah matang yang tersembunyi di sela pelepah tinggi?
4. Bagaimana ketersediaan sinyal seluler di area kebun, dan apakah sistem berbasis aplikasi web *offline* (PWA) dapat dengan mudah dioperasikan di lapangan?

## Lampiran 3: Draf Pedoman Wawancara Sortasi Pabrik Kelapa Sawit (PKS)
1. Bagaimana mekanisme segregasi Tandan Buah Segar (TBS) di jembatan timbang (*weighbridge*) antara buah bersertifikat dan buah swadaya non-sertifikat?
2. Apa dampak operasional apabila terdapat benda asing keras (seperti paku logam atau plastik tebal RFID) yang masuk ke dalam mesin perontok (*thresher*) atau mesin pelumat (*digester*)?
3. Apakah sistem pendeteksian ulang biometrik secara langsung (*biometric re-detection*) dan verifikasi kesesuaian fisik tandan di stasiun sortasi dapat diintegrasikan dengan alur sistem informasi penerimaan pabrik yang ada saat ini?
