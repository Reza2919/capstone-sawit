# PERANCANGAN SISTEM CERDAS

**NAMA SISTEM CERDAS:**  
**PALMTAG** (*Smart Vision & Ranging Pod Berbasis Biometrik Alamiah Tandan Buah Sawit & Virtual RFID*)

**TIM PERANCANG:**

| No | Nama | NIM | Posisi |
| :-: | :--- | :--- | :--- |
| 1. | Yustianas Rombon *(Ketua)* | 064002300015 | SISTEM CERDAS (SC 2) |
| 2. | Muhammad Reza Sugiarto | 064002300035 | SISTEM CERDAS (SC 1) |
| 3. | Rafael Gala Herlambang | 064002300036 | REKAYASA DATA (RD 1) |
| 4. | Nuzurul Haqi Fadillah | 064002300022 | RPL |

---

## A. SOFT SYSTEM OVERVIEW

### World View
Sistem cerdas ketertelusuran kelapa sawit rakyat (*PalmTag*) dirancang di atas pandangan bahwa kepatuhan terhadap regulasi keberlanjutan global (*European Union Deforestation Regulation* / EUDR dan sertifikasi ISPO) harus bersifat inklusif, nir-kontak, serta tidak membebani petani swadaya dengan biaya bahan habis pakai (*zero consumable cost*). Sistem ini memandang bahwa setiap Tandan Buah Segar (TBS) kelapa sawit secara alami telah membawa "sidik jari" biometrik visual yang unik (kerapatan brondolan, morfologi kontur, dan mikro-tekstur eksokarp GLCM). Apabila ciri biometrik alamiah tersebut diekstraksi dari jarak terbang drone yang aman (`1,5 – 2,5 meter`) dan diikat secara matematis dengan koordinat ruang 3D kanopi pohon (`cartesian_id`) serta titik GPS kebun (WGS84) melalui kriptografi deterministik, maka akan terbentuk identitas digital mutlak (*Virtual RFID* / `Bio-UID`) yang 100% aman bagi mesin pabrik kelapa sawit (PKS) dan mampu beroperasi penuh di wilayah perkebunan tanpa sinyal internet (*offline-first*).

### Owner
* **Pemilik Operasional & Pemangku Kepentingan Rantai Pasok (Petani Sawit Swadaya, Koperasi/Kelompok Tani, dan Manajemen Pabrik Kelapa Sawit / PKS):** Pihak yang memiliki kewenangan atas lahan perkebunan, mengoperasikan pemindaian pra-panen serta verifikasi hasil panen di Tempat Pengumpulan Hasil (TPH), dan menentukan keputusan penerimaan atau penolakan muatan TBS bersertifikat di stasiun sortasi pabrik.
* **Tim Pengembang Capstone PalmTag (Divisi Sistem Cerdas SC 1 & SC 2, Rekayasa Data RD 1, dan RPL):** Perekayasa yang bertanggung jawab merancang bangun modul *Smart Vision & Ranging Pod*, melatih model *Edge-AI* deteksi tandan & ekstraksi fitur biometrik, mengembangkan algoritma fusi jarak ganda (*Dual Ranging Kalman Filter*), pemetaan spasial kanopi-WGS84, perencanaan alur terbang adaptif kebun baru (*Auto-Mapping*), mesin kriptografi `Bio-UID` (`UUIDv5`), basis data spasial lokal SpatiaLite, serta aplikasi web PWA luring.

### Actor
*Isi dengan deskripsi Aktor yang terlibat dalam penggunaan/pengoperasian sistem cerdas*

* **Petani Sawadaya / Operator Wahana Drone (Pengguna Hulu):** Aktor manusia yang memasukkan batas poligon kebun baru dan menerbangkan drone berbekal modul *PalmTag Pod* menyusuri lorong baris tanaman untuk memetakan pohon serta memindai tandan matang dari jarak aman.
* **Pemanen & Mandor Kebun di TPH (Pendamping Panen Lapangan):** Aktor manusia yang membaca peta distribusi pohon siap panen pada antarmuka aplikasi web PWA *offline*, memanen tandan, serta memotret tandan di TPH untuk validasi panen sebelum dimuat ke truk pengangkut.
* **Petugas Sortasi & Jembatan Timbang PKS (Verifikator Hilir):** Aktor manusia di pabrik kelapa sawit yang memilih ID kelompok tani pengirim pada PWA pabrik, mengambil sampel acak TBS dari truk, dan memutar tandan selama 2–3 detik di depan kamera untuk memvalidasi keaslian asal-usul buah.
* **Agen Edge-AI Vision & Spatial Ranging Pod (`SC 1 + SC 2` pada Raspberry Pi):** Aktor mesin *on-board* yang bekerja secara *real-time* (10 FPS) mendeteksi kematangan tandan via YOLO Nano INT8, memfusikan jarak Pinhole Camera dan sensor laser ToF VL53L1X melalui *2-State Kalman Filter*, mengunci posisi `HOVER_LOCK` (`1,5–2,5 m`), memotong citra terstandarisasi RoI $10\text{ cm}$, mengekstrak vektor fitur biometrik, serta memetakan koordinat ganda (`tree_id` WGS84 dan `cartesian_id` tajuk $360^\circ$).
* **Mesin Virtual RFID, Geodatabase & Set-to-Set Matching (`RD 1 + Backend FastAPI RPL`):** Aktor mesin yang menerima *batch* data pemindaian, membangkitkan identitas `Bio-UID` (`UUIDv5`), menyimpan rekaman ke basis data spasial lokal SpatiaLite (`sawit_traceability.db`), mengekspor dokumen poligon GeoJSON EUDR, serta mengeksekusi pencocokan *Cosine Similarity* multi-sudut di pabrik.

### Beneficiary
*Isi dengan deskripsi siapa saja yang diuntungkan dan keuntungannya berupa apa*

* **Petani Sawit Swadaya & Kelompok Tani:** Terbebas dari beban biaya pembelian paku RFID fisik (hemat Rp 2.500–Rp 4.000 per tandan), memperoleh panduan lokasi pohon bertandan matang secara presisi untuk mencegah panen buah mentah, serta memiliki bukti ketertelusuran geospasial EUDR/ISPO yang sah agar hasil panennya tidak diboikot atau dihargai rendah oleh pabrik.
* **Pabrik Kelapa Sawit (PKS):** Memperoleh jaminan keamanan 100% pada mesin perontok (*thresher*) dan pelumat (*digester*) karena tidak ada benda asing logam/paku di dalam tandan, memangkas waktu pemeriksaan sortasi (< 2 detik/sampel), serta melindungi kemurnian lini produksi *Segregated Certified CPO* dari tercampurnya buah ilegal.
* **Lembaga Sertifikasi & Eksportir CPO (Auditor ISPO / EUDR):** Memperoleh berkas audit poligon GeoJSON ringkas ($\le 50\text{ KB}$) beserta rantai bukti digital dari titik pohon hingga gerbang pabrik yang transparan, deterministik, dan tahan manipulasi.

### Victims
* **Oknum Pengepul / Penyelundup TBS Tanpa Legalitas (Lahan Deforestasi / Pencurian Buah):** Kehilangan celah untuk menyisipkan tandan buah sawit ilegal ke dalam truk pengiriman kelompok tani resmi karena sampel buah sisipan akan langsung ditolak dengan status `UNRECOGNIZED` oleh algoritma *Set-to-Set Matching* di stasiun sortasi PKS.
* **Operator Drone & Petugas Sortasi Lapangan (Potensi Kendala Teknis Tanpa Mitigasi):** Berisiko mengalami kegagalan pembacaan sensor laser ToF akibat interferensi cahaya matahari tropis yang terik, penyimpangan koordinat GPS di bawah tajuk sawit rapat, atau terputusnya sinkronisasi di area kebun *blank spot* sinyal apabila sistem tidak dilengkapi mekanisme *fallback* optik *pinhole*, proyeksi *3D View-Ray*, dan penyimpanan antrean luring (*offline-first buffer*).

### Environment
* **Lingkungan Fisik Perkebunan Kelapa Sawit Rakyat:** Ekosistem tropis terbuka dengan kelembapan tinggi, tanah berlumpur, pohon tinggi dengan pelepah berduri rapat, kontras pencahayaan ekstrem (bayangan kanopi teduh vs silau matahari langsung), pola tanam segitiga ~9 meter maupun pola tanam swadaya tidak beraturan, serta ketiadaan jaringan internet seluler (*blank spot area*).
* **Lingkungan Perangkat Keras Komputasi Tepi Wahana Udara (*Low-Cost Edge Payload*):** Beroperasi sebagai modul *plug-and-play* berbobot ringan ($< 185\text{ gram}$) dan berdaya rendah ($< 8,5\text{ Watt}$) berbasis Raspberry Pi 4/5 (RAM 8 GB), kamera Pi V2 (Sony IMX219 binning $1640 \times 1232$), sensor laser ToF VL53L1X (I2C `0x29`), regulator UBEC 5V/3A, dan komunikasi serial UART MAVLink ke *Flight Controller* drone.
* **Lingkungan Regulasi Perdagangan Sawit Berkelanjutan:** Tuntutan ketat *European Union Deforestation Regulation* (Regulation EU 2023/1115) serta kewajiban sertifikasi ISPO (Perpres No. 44 Tahun 2020 & Permentan No. 38 Tahun 2020) yang mensyaratkan bukti *Traceability to Plantation* (TTP) berbasis titik koordinat pohon dan batas poligon lahan bebas deforestasi pasca-2020.

---

## B. MEANINGFUL OBJECTIVES

*Terangkan tujuan dan manfaat yang diperoleh oleh:*

### ORGANISASI (Koperasi Petani Sawit Swadaya & Pabrik Kelapa Sawit / PKS)
Implementasi sistem cerdas **PalmTag** bertujuan mentransformasi tata kelola rantai pasok kelapa sawit rakyat dari pencatatan surat jalan manual yang rawan kecurangan dan pelabelan fisik berbiaya tinggi menjadi infrastruktur ketertelusuran biometrik-geospasial otomatis berbasis data. Bagi Koperasi/Kelompok Tani, sistem ini menstandardisasi inventarisasi pohon pada blok kebun lama maupun baru secara cepat, memetakan kesiapan panen per pohon, dan menerbitkan dokumen kepatuhan poligon GeoJSON EUDR secara mandiri tanpa ketergantungan sinyal internet. Bagi organisasi Pabrik Kelapa Sawit (PKS), sistem menyediakan instrumen verifikasi keaslian TBS di stasiun sortasi yang objektif, cepat, dan bebas risiko kerusakan mesin pabrik, sehingga memperkuat kemitraan rantai pasok berkelanjutan dengan petani rakyat.

### LEADING INDICATORS
*Isi apa saja yang menjadi kelebihan dari sistem cerdas yang diusulkan dibanding dengan sistem cerdas serupa yang ada, atau keuntungan apa yang diperoleh pengguna sistem cerdas yang diusulkan dibanding dengan yang tidak menggunakan sistem cerdas ini*

* **Identitas Nirkontak Nir-Fisik (*Zero Consumable Cost & 100% Mill-Safe*):** Berbeda dengan sistem *RFID Nail Tag* (paku baja berbiaya Rp 2.500–4.000/buah yang membahayakan mesin *thresher* pabrik) maupun stiker kode QR (mudah rusak oleh getah, hujan, dan lumpur), PalmTag membangkitkan *Virtual RFID* langsung dari ciri anatomi alami permukaan tandan sawit tanpa biaya konsumabel sepeser pun.
* **Fusi Jarak Ganda Adaptif dari Jarak Terbang Aman (`1,5 – 2,5 Meter`):** Dibandingkan purwarupa drone penempel label fisik yang harus bermanuver ekstrem pada jarak 5 cm dari buah, modul SC 2 menggabungkan sensor laser ToF VL53L1X dan estimasi optik *Pinhole Camera* menggunakan *2-State Kalman Filter* berbobot variansi terbalik ($1/\sigma^2$). Ketika sensor ToF mengalami kebutaan silau matahari (*dropout* hingga 97%), sistem tidak lumpuh melainkan otomatis *fallback* ke estimasi visual.
* **Sistem Koordinat Ganda Bebas Galat GPS & *Adaptive Auto-Mapping* Kebun Baru:** Mengatasi keterbatasan GPS standar (simpangan 1,5–3 m di bawah kanopi) dengan menghitung orientasi tandan pada tajuk $360^\circ$ (`cartesian_id`, misal `NE-Z3.5`) murni dari vektor sinar pandang kamera 3D (*View-Ray ENU*) dan kompas drone, ditambah kemampuan *Rotating Calipers Auto-Orientation* yang langsung memetakan pohon dan alur terbang multi-baterai (*Multi-Sortie*) saat berpindah ke poligon kebun baru.
* **Verifikasi Hilir Praktis Tanpa Modifikasi Mesin Konveyor Pabrik:** Menggunakan algoritma *Set-to-Set Matching* dengan normalisasi iluminasi CLAHE pada aplikasi web PWA standar, sehingga petugas pabrik cukup memutar sampel buah 2–3 detik di depan kamera tanpa investasi *scanner* UHF RFID atau instalasi gerbang kamera industri mahal.

### USERS OUTCOMES
*Isi apa saja yang diperoleh oleh pengguna jika menggunakan sistem cerdas ini*

* **Jaminan Kepatuhan EUDR/ISPO & Perlindungan Harga Jual TBS:** Setiap tandan panen petani terdaftar memiliki identitas `Bio-UID` unik yang terikat pada koordinat pohon dan poligon lahan sah, mengamankan penerimaan buah di PKS bersertifikat ekspor.
* **Fleksibilitas & Kecepatan Pemetaan Lahan Baru:** Pengurangan waktu survei awal dan perencanaan jalur terbang drone di kebun baru menjadi hitungan detik melalui pembangkitan otomatis peta pohon GeoJSON dan rute misi `.waypoints` MAVLink yang aman dari tabrakan batang ($\ge 1,5\text{ m}$).
* **Keputusan Sortasi Pabrik Instan & Akurat:** Waktu validasi keaslian asal-usul buah di jembatan timbang/sortasi PKS terpangkas menjadi $< 2\text{ detik per tandan}$ dengan indikator visual tegas (`VERIFIED` atau `UNRECOGNIZED`).

### MODEL PROPERTIES
*Isi propertis dari model yang dirancang misal akurasi, error rate, dll*

* **Akurasi Deteksi & Klasifikasi Kematangan (`SC 1 — YOLO Nano INT8`):** *Mean Average Precision* ($\text{mAP@50}$) $\ge 85\%$ dalam membedakan tandan matang (`bunch_ripe`), mentah (`bunch_underripe`), dan lewat matang (`bunch_overripe`).
* **Presisi Estimasi Jarak & Penguncian Hover (`SC 2 — Dual Ranging Kalman`):** *Mean Absolute Error* (MAE) jarak fusi mencapai **$9,3\text{ cm}$** (kondisi *indoor*) dan **$9,6\text{ cm}$** (kanopi teduh, memenuhi target $< 10\text{ cm}$), dengan galat jarak saat status `HOVER_LOCK` hanya **$5,8\text{–}6,2\text{ cm}$** serta tingkat keberhasilan penguncian (*Lock Rate*) **$96,7\%$** pada kanopi teduh dan **$80,0\%$** di bawah terik matahari ekstrem.
* **Ketepatan Pemetaan Spasial & Identifikasi Pohon (`SC 2 — Spatial Mapper`):** Akurasi pencocokan identitas pohon (*Tree Re-ID*) mencapai **$100,0\%$** di seluruh kondisi pencahayaan, galat sudut azimuth kanopi ($\theta$) hanya **$1,8^\circ\text{–}1,9^\circ$** (target $< 15^\circ$), galat estimasi tinggi tandan ($Z$) **$8,6\text{–}10,1\text{ cm}$**, dan simpangan horizontal GPS WGS84 $\le 2,5\text{ m}$ (rata-rata empiris simulasi $1,30\text{–}1,48\text{ m}$).
* **Performa Pengenalan Ulang Biometrik (`SC 1 + RPL — Set-to-Set Matching`):** Ambang kemiripan *Cosine Similarity* $\ge 85\%$, *True Positive Rate* ($\text{TPR}$) $\ge 90\%$, *False Match Rate* ($\text{FMR}$ / *Error Rate* salah terima buah asing) $\le 2\%$, dan waktu pencocokan $< 2\text{ detik/tandan}$.
* **Latency Komputasi Edge & Determinisme Kriptografi (`RD 1`):** Kecepatan deteksi $\ge 10\text{ FPS}$ pada CPU Raspberry Pi, ekstraksi vektor biometrik multi-RoI $\le 400\text{ ms}$, dan pembangkitan hash `Bio-UID` (`UUIDv5`) $\le 10\text{ ms}$ dengan tingkat tabrakan identitas $0\%$ (*zero collision*).

---

## C. INTELLIGENCE EXPERIENCES

### PENGGUNA/AKTOR
*Sebutkan actor/pengguna yang akan menggunakan sistem cerdas yang dirancang*

| No | Aktor | Orang/Mesin |
| :-: | :--- | :---: |
| 1 | Petani Swadaya / Operator Wahana Drone | Orang |
| 2 | Pemanen & Mandor Kebun (Verifikator TPH) | Orang |
| 3 | Petugas Sortasi & Jembatan Timbang PKS | Orang |
| 4 | Agen Edge-AI Vision & Spatial Ranging Pod (`SC 1 + SC 2`) | Mesin |
| 5 | Mesin Virtual RFID, Geodatabase & Matching Backend (`RD 1 + RPL`) | Mesin |

### INTELLIGENCE PRESENTING
*Isi dengan deskripsi bagaimana pengalaman cerdas disajikan ke actor yang terlibat, dan kategorikan pengalaman cerdas tersebut dalam Automate, Prompt, Organize, dan atau Annotate.*

#### Aktor 1 : Petani Swadaya / Operator Wahana Drone & Mandor TPH
* **Deskripsi Pengalaman:** Saat berpindah ke blok kebun baru, operator cukup memasukkan poligon batas lahan pada sistem; algoritma otomatis merancang peta titik pohon dan jalur terbang multi-baterai (`.waypoints`). Selama penerbangan, modul pod secara mandiri menjaga penguncian jarak aman `1,5–2,5 m`, memindai tandan matang, dan menyimpan antrean data luring. Setibanya di darat, petani dan mandor membuka aplikasi web PWA melalui Wi-Fi lokal Raspberry Pi untuk melihat peta pohon siap panen serta memotret tandan di TPH dengan panduan lingkaran RoI $10\text{ cm}$ di layar ponsel.
* **Kategori Pengalaman Cerdas:**
  * **Automate:** Deteksi sudut baris optimal kebun baru (*Rotating Calipers*), pembangkitan rute terbang *Multi-Sortie* + RTL, fusi jarak *Kalman Filter*, serta perekaman koordinat pohon & biometrik saat `HOVER_LOCK` berjalan otomatis tanpa hitung manual.
  * **Prompt:** Sistem memberikan saran koreksi jarak maju/mundur (`correction_m` saat `TOO_FAR` / `TOO_CLOSE`) kepada sistem navigasi drone serta menampilkan lingkaran panduan bidik RoI $10\text{ cm}$ pada layar kamera PWA mandor di TPH.
  * **Organize:** Mengelompokkan hasil pemindaian ribuan tandan ke dalam peta interaktif berbasis blok kebun, nomor baris/pohon (`tree_id`), dan pengelompokan *batch* surat jalan digital per truk pengiriman.
  * **Annotate:** Menandai setiap titik pohon dan tandan pada peta PWA dengan label kematangan (`bunch_ripe`, `bunch_underripe`), kode posisi tajuk (`NE-Z3.5`), serta status panen (`READY_TO_HARVEST` $\rightarrow$ `HARVEST_VERIFIED`).

#### Aktor 2 : Petugas Sortasi & Jembatan Timbang Pabrik Kelapa Sawit (PKS)
* **Deskripsi Pengalaman:** Saat truk TBS tiba di pabrik, petugas sortasi memilih ID kelompok tani/kebun pengirim pada tablet/PC PWA untuk mempersempit ruang pencarian secara cerdas. Petugas mengambil 2–3 sampel tandan acak, menyalakan menu kamera verifikasi PWA, dan memutar tandan perlahan selama 2–3 detik. Dalam waktu kurang dari 2 detik, layar menampilkan lencana keputusan hijau **`VERIFIED`** (beserta asal pohon & poligon EUDR) atau merah **`UNRECOGNIZED`**.
* **Kategori Pengalaman Cerdas:**
  * **Organize:** Menyaring dan memuat khusus himpunan vektor `Bio-UID` dari poligon kebun pengirim yang dipilih (*geofence batch scoping*) sehingga pencarian cepat dan bebas *false-positive* lintas kebun.
  * **Prompt:** Garis bantu pembingkaian visual pada kamera web PWA memandu petugas memosisikan dan memutar tandan pada jarak baca optimal.
  * **Automate:** Normalisasi cahaya CLAHE, ekstraksi multi-RoI dari frame video putaran buah, dan kalkulasi *Set-to-Set Cosine Similarity* dieksekusi otomatis oleh *backend*.
  * **Annotate:** Memberikan anotasi keputusan keabsahan hukum rantai pasok (`VERIFIED — 100% Legal EUDR` vs `UNRECOGNIZED — Karantina Manual`) beserta skor persentase kemiripan biometrik.

#### Aktor 3 : Agen Edge-AI Vision & Spatial Ranging Pod (`SC 1 + SC 2` — Mesin)
* **Deskripsi Pengalaman:** Berjalan pada frekuensi *real-time* 10 FPS di Raspberry Pi untuk memproses aliran frame kamera, pulsa jarak I2C VL53L1X, dan paket serial MAVLink, mengunci target tandan utama di tengah bidang pandang, lalu menghimpun paket JSON `SC2Output` beserta vektor fitur biometrik ke *buffer* lokal hingga seluruh kebun selesai dipindai.
* **Kategori Pengalaman Cerdas:**
  * **Automate:** Pemilihan *primary track*, pengecekan sinar ToF di dalam kotak deteksi (`tof_hits`), penolakan *outlier* $3\sigma$ ($\chi^2 > 9,0$), transisi *state machine* `HoverController`, transformasi matriks rotasi Euler ke koordinat ENU/WGS84, serta pengiriman *batch* JSON di akhir misi.

#### Aktor 4 : Mesin Virtual RFID, Geodatabase & Matching Backend (`RD 1 + RPL` — Mesin)
* **Deskripsi Pengalaman:** Menerima *batch* paket JSON spasial dan vektor fitur biometrik melalui jaringan lokal, membangkitkan tanda tangan kriptografis 128-bit `UUIDv5`, mengelola relasi spasial pada SQLite/SpatiaLite (`sawit_traceability.db`), serta melayani kueri GeoJSON EUDR dan pencocokan biometrik.
* **Kategori Pengalaman Cerdas:**
  * **Automate & Organize:** Enkode *Geohash* 9 karakter, *hashing* SHA-256 vektor fitur, pembentukan `Bio-UID` bebas duplikasi, serta indeksasi geospasial titik pohon dan poligon kebun ke format standar EUDR.

### ACHIEVING SYSTEM OBJECTIVES
*Terangkan bagaimana pengalaman cerdas dapat dirasakan oleh pengguna dengan nyaman sehingga menghasilkan outcome sesuai dengan yang telah ditetapkan dalam meaningful objectives di Bagian B*

* **Pencapaian Objective:** Pengalaman cerdas dirancang bekerja secara *non-intrusif* mengikuti alur kerja alami perkebunan dan pabrik. Petani tidak dibebani pemasangan paku/stiker satu per satu pada pohon tinggi, sedangkan petugas pabrik tidak perlu mengoperasikan perangkat keras rumit—cukup menggunakan browser PWA pada gawai standar di jaringan Wi-Fi lokal modul.
* **Interaksi Antar Aktor yang Menghasilkan Outcome:**
  * **Operator Drone $\leftrightarrow$ Agen Spatial & Edge-AI Pod (`SC 1 + SC 2`):** Poligon lahan dari operator diubah menjadi jalur terbang aman; selama terbang, fusi sensor menjaga drone di zona aman `1,5–2,5 m` sehingga menghasilkan citra biometrik tajam tanpa risiko benturan pelepah.
  * **Agen Pod (`SC 1 + SC 2`) $\leftrightarrow$ Mesin Virtual RFID (`RD 1`):** Begitu pemindaian satu kebun tuntas, antrean paket JSON (`tree_id`, `cartesian_id`, koordinat WGS84, dan vektor fitur RoI $10\text{ cm}$) disinkronkan secara *batch* untuk melahirkan `Bio-UID` persisten di database SpatiaLite.
  * **Geodatabase & PWA (`RD 1 + RPL`) $\leftrightarrow$ Mandor TPH & Petugas Sortasi PKS:** Peta panen memandu pemanen memotong buah yang benar-benar matang, verifikasi TPH mengikat *batch* muatan truk, dan *Set-to-Set Matching* di PKS mengonfirmasi keaslian TBS dalam $< 2\text{ detik}$, mewujudkan ketertelusuran EUDR 100% digital dengan biaya konsumabel nol.

### MINIMIZE INTELLIGENCE FLAWS
*Isi dengan kemungkinan apa saja yang dapat menyebabkan sistem cerdas melakukan kesalahan dan tetapkan cara mitigasinya*

| No | Tipe Kesalahan / Frekuensi / Penyebab | Dampak / Biaya Kesalahan | Cara Mitigasi |
| :-: | :--- | :--- | :--- |
| 1 | **Degradasi / Kebutaan Sensor ToF Akibat Silau Matahari (*ToF Dropout* & Pantulan Daun):** Sering terjadi pada penerbangan siang terik (ketersediaan ToF dapat turun hingga ~3%) atau ketika sumbu laser meleset mengenai pelepah di belakang buah. | Estimasi jarak melompat jauh (*jitter*), skala potong RoI $10\text{ cm}$ meleset, atau drone gagal mencapai `HOVER_LOCK`. | Menerapkan verifikasi geometris `tof_hits(bbox)`, *Chi-Square Outlier Gating* ($3\sigma$ / $\chi^2 > 9,0$), serta fusi *2-State Kalman Filter* berbobot $1/\sigma^2$ yang otomatis *fallback* ke *Visual Pinhole* saat ToF tidak valid. |
| 2 | **Ambiguitas / Tabrakan Identitas Tandan pada Pohon yang Sama Akibat Galat GPS (`1,5 – 3,0 m`):** Terjadi karena sinyal GPS standar terhalang tajuk sawit rapat sedangkan beberapa tandan berada hanya ~0,8 m dari batang yang sama. | Dua tandan berbeda pada satu pohon berisiko tertukar atau memiliki kode lokasi identik. | Menghitung sudut orientasi kanopi ($\theta$) dan tinggi ($Z$) dari **Sinar Pandang Kamera 3D (*View-Ray ENU*) + kompas heading**, bukan selisih GPS, menghasilkan `cartesian_id` unik 8 sektor (`NE-Z3.5`), sementara GPS hanya dipakai untuk *Tree Re-ID* (jarak tanam $9\text{ m} \gg \text{galat GPS}$). |
| 3 | ***False Rejection* di Sortasi Pabrik Akibat Disparitas Pencahayaan & Rotasi Tandan:** Perbedaan ekstrem antara cahaya matahari kebun dan lampu ruangan pabrik (200–500 lux), ditambah sudut hadap buah yang berubah saat diturunkan dari truk. | Buah sawit petani yang sebenarnya sah/legal ditolak (`UNRECOGNIZED`), memicu antrean inspeksi manual di PKS. | Mengambil sampel *multi-point* RoI $10\text{ cm}$, menormalisasi kontras pencahayaan dengan **CLAHE**, melatih *embedding* invariansi sudut via *Triplet-Loss*, dan mencocokkan himpunan *frame* video putaran 2–3 detik (*Set-to-Set Matching*). |
| 4 | ***False Match* (Salah Terima Buah Ilegal) pada Pencarian Database Besar:** Risiko kemiripan tekstur kebetulan jika 1 tandan dicocokkan terhadap jutaan data tandan seluruh wilayah. | Tercampurnya TBS dari lahan deforestasi/curian ke dalam lini CPO bersertifikat EUDR pabrik. | Penyempitan ruang pencarian berbasis *batch* ID Kelompok Tani/Poligon Kebun pengirim (*Geofence Candidate Filtering*) pada PWA pabrik serta penetapan ambang ketat *Cosine Similarity* $\ge 85\%$ ($\text{FMR} \le 2\%$). |
| 5 | **Kehilangan Data Pemindaian Akibat Area *Blank Spot* Internet atau Baterai Drone Habis:** Sangat umum di perkebunan rakyat pelosok dan lahan luas (> 2 ha). | Hilangnya rekaman spasial-biometrik pohon yang sudah dipindai di tengah misi penerbangan. | Arsitektur *Offline-First* dengan pencatatan *buffer* lokal `.jsonl` selama terbang, pengiriman *batch* otomatis setelah misi selesai via Wi-Fi lokal, serta algoritma *Battery-Aware Multi-Sortie Splitting* (cadangan baterai 20% untuk *Return-To-Launch*). |

### CREATE DATA TO GROW SYSTEM
*Ceritakan bagaimana sistem cerdas berinteraksi dengan penggunanya dan dapat mengumpulkan data selama interaksi dan data ini dapat digunakan untuk memperbaiki sistem cerdas itu sendiri.*

* **Akuisisi Multi-Modal Saat Ekspansi ke Kebun Baru:** Setiap kali operator memasukkan poligon kebun baru dan menjalankan misi penerbangan, modul pod secara otomatis merekam pasangan citra tandan pada jarak terkontrol (`1,5–2,5 m`), log fusi jarak ToF vs *Pinhole* (`sim_frames.csv` / `.jsonl`), serta koordinat kanopi & GPS pohon baru dari berbagai topografi kebun rakyat.
* **Pengumpulan Pasangan Citra Lintas-Lingkungan (*Cross-Domain Pairs*) di TPH & Pabrik:** Ketika mandor melakukan foto verifikasi di TPH dan petugas PKS merekam video putaran tandan 2–3 detik di stasiun sortasi, sistem memperoleh pasangan data *ground-truth* berlabel dari tandan fisik yang sama pada tiga fase waktu dan pencahayaan berbeda (udara $\rightarrow$ tanah/TPH $\rightarrow$ lampu sortasi pabrik).
* **Pembentukan *Reference Benchmark Dataset* Sawit Nasional:** Seluruh rekaman yang telah tervalidasi (`VERIFIED` maupun kasus batas yang dikurasi manual oleh petugas sortasi) dikonsolidasikan menjadi dataset standar multi-RoI $10\text{ cm}$ dan video putaran TBS.
* **Kalibrasi Sensor & Pelatihan Ulang Model (*Continuous Retraining*):** Log selisih `visual_m` terhadap `tof_m` dipakai untuk mengkalibrasi ulang parameter ukuran *prior* tandan (`width_m`, `height_m`) spesifik per varietas/umur tanaman sawit di tiap daerah, sedangkan kumpulan citra baru digunakan untuk *fine-tuning* bobot YOLO Nano INT8 dan jaringan *Triplet-Loss* agar akurasi deteksi serta daya tahan *matching* terhadap kotoran/lumpur pasca-panen terus meningkat.

---

## D. INTELLIGENCE IMPLEMENTATION

![Diagram Alur Implementasi Sistem Cerdas PalmTag](ppt_assets_sc2/07_diagram_implementasi_palmtag.png)

* **Data Capturing (Pengambilan Data Multi-Sensor):** Kamera Raspberry Pi V2 menangkap *stream* visual kanopi resolusi $1640 \times 1232$ piksel (mode binning $2 \times 2$, HFOV $62,2^\circ$), sensor laser inframerah VL53L1X mengakuisisi jarak fisik tengah bidang pandang pada *Long Mode* (hingga $4,0\text{ m}$, *timing budget* $50\text{ ms}$), dan *listener* `pyMAVLink` mengekstrak pesan `GLOBAL_POSITION_INT` serta `ATTITUDE` (*lat, lon, alt_agl, heading, pitch, roll*) dari *Flight Controller*.
* **Data Processing & Edge Spatial-Vision Inference:** Pada setiap siklus *frame* ($10\text{ FPS}$), model YOLO Nano terkuantisasi INT8 mendeteksi kotak pembatas (`BBox`) dan kelas kematangan tandan. Modul `SC2Pipeline` menjalankan `PinholeRanger` dan `DistanceFusion` (*2-State Kalman Filter* + *outlier gating* $3\sigma$) untuk memvalidasi jarak aman. Saat status mencapai `HOVER_LOCK` (`1,5–2,5 m` selama $\ge 1,0\text{ detik}$), `SpatialMapper` menghitung koordinat global WGS84, *Tree Re-ID*, serta `cartesian_id` tajuk $360^\circ$, bersamaan dengan pemotongan Multi-RoI $10\text{ cm}$ ($256 \times 256\text{ px}$) untuk ekstraksi tekstur GLCM, warna CIE-LAB, dan kerapatan brondolan.
* **Offline-First Local Storage & Batch Ingestion:** Selama wahana terbang menyusuri pohon demi pohon, setiap paket terverifikasi disimpan ke dalam *buffer* antrean luring (`.jsonl`). Setibanya drone dari pemindaian kebun (status `SELESAI`), seluruh antrean dikirim secara *batch* ke mesin `Bio-UID` (`RD 1`) untuk di-*hash* menggunakan `UUIDv5` dan disimpan permanen ke basis data spasial lokal SQLite/SpatiaLite (`sawit_traceability.db`).
* **Intelligence Presentation & Mill Feedback Loop:** Server backend FastAPI di Raspberry Pi menyajikan peta pohon siap panen, rute terbang `.waypoints`, berkas kepatuhan poligon GeoJSON EUDR, serta antarmuka kamera verifikasi *Set-to-Set Cosine Similarity* pada aplikasi web PWA luring bagi petani, mandor TPH, dan petugas sortasi PKS.

### Terangkan spesifikasi device:
* **Data Capturing & Edge Inference Device (*Smart Vision & Ranging Pod*):** *Single Board Computer* Raspberry Pi 4 Model B / Raspberry Pi 5 (ARM Cortex-A72/A76 Quad-Core, RAM 8 GB, MicroSD 128 GB A2 V30) + Kamera Resmi Raspberry Pi Camera V2 (Sensor Sony IMX219 8 MP) + Sensor Laser *Time-of-Flight* STMicroelectronics VL53L1X (940 nm VCSEL, FoV SPAD $15^\circ$) + Regulator Daya UBEC 5V/3A–5A dalam *enclosure* pelindung berperedam getaran silikon (total bobot $< 185\text{ gram}$, daya $< 8,5\text{ Watt}$).
* **Wahana Terbang & Navigasi (*External Flight Platform*):** Wahana *multirotor* pertanian dengan *Flight Controller* Pixhawk / ArduPilot / PX4 dan modul GPS/Kompas Ublox M8N.
* **Model Training, Simulation & Planning Environment:** Laptop/Workstation pengembang & Cloud GPU (Python 3.11/3.13, Ultralytics YOLO, ONNX Runtime / TFLite INT8, OpenCV, Scikit-Image, NumPy, Matplotlib) serta Simulator 2D Interaktif *Auto-Mapping* & *Multi-Sortie Flight Planner*.
* **Intelligence Presentation Device:** Smartphone Android/iOS milik petani dan mandor di kebun, serta Tablet/PC berkamera web standar (720p/1080p) di stasiun sortasi Pabrik Kelapa Sawit yang mengakses PWA melalui browser modern.

### Terangkan Cara Komunikasi antar device
* **Kamera Optik $\leftrightarrow$ Raspberry Pi:** Antarmuka pita paralel kecepatan tinggi **MIPI CSI-2** (*Camera Serial Interface*) langsung ke prosesor untuk akuisisi frame latensi rendah.
* **Sensor Laser ToF VL53L1X $\leftrightarrow$ Raspberry Pi:** Bus digital sinkron **I2C** (`SDA = GPIO2`, `SCL = GPIO3`, alamat `0x29`) pada frekuensi pembacaan ~20 Hz.
* **Flight Controller Drone $\leftrightarrow$ Raspberry Pi:** Komunikasi serial asinkron **UART** (`GPIO14 TX / GPIO15 RX`, baudrate `57600 / 115200 bps`) menggunakan protokol biner **MAVLink** untuk pembacaan telemetri navigasi dan pengiriman rekomendasi *hover* / unggah misi `.waypoints`.
* **Modul Spasial SC 2 $\leftrightarrow$ Server Geodatabase RD 1 / FastAPI:** Penulisan atomik ke *buffer* lokal `.jsonl` (*fail-safe*) yang dilanjutkan dengan sinkronisasi *batch* **HTTP POST JSON** (`Content-Type: application/json`) melalui jaringan Wi-Fi lokal (`172.20.10.x` / `192.168.4.1:8000`) maupun pemanggilan *in-process* pada Raspberry Pi.
* **Raspberry Pi Pod $\leftrightarrow$ Gawai Petani & Petugas PKS:** Jaringan nirkabel lokal mandiri **Wi-Fi Access Point (IEEE 802.11n/ac, Offline Hotspot)** yang menyajikan REST API FastAPI, aset *Progressive Web App* (PWA *Service Worker*), serta unduhan berkas poligon GeoJSON EUDR tanpa membutuhkan internet seluler.

---

## E. INTELLIGENCE CREATION

### 1. PROBLEM FRAMING
* **Dilema Kepatuhan EUDR vs. Risiko Tag Fisik pada Sawit Rakyat:** Petani swadaya wajib membuktikan asal-usul setiap TBS hingga titik koordinat pohon dan poligon kebun (*Traceability to Plantation*), namun pelabelan paku RFID merusak mesin pabrik dan membebani biaya petani, sedangkan stiker visual tidak tahan lumpur perkebunan.
* **Ketidakpastian Penginderaan Udara di Bawah Kanopi Tropis:** Pengambilan fitur biometrik tandan sawit dari udara menuntut jarak bidik aman yang konsisten (`1,5–2,5 m`), padahal sensor ToF rentan buta akibat silau matahari dan GPS standar memiliki galat `1,5–3,0 m` yang gagal membedakan tandan-tandan di tajuk pohon yang sama.
* **Disparitas Domain Visual Hulu-ke-Hilir:** Tandan buah yang direkam drone di pohon mengalami perubahan sudut orientasi, pencahayaan, dan kondisi permukaan saat diperiksa kembali di stasiun sortasi pabrik.

![Representasi Stock & Flow Sistem Cerdas PalmTag](ppt_assets_sc2/08_stock_and_flow_palmtag.png)

* **Pemodelan Dinamika Sistem (*Stock & Flow Representation*):**  
  Dalam sistem cerdas **PalmTag**, variabel utama yang dimodelkan sebagai **STOCK** adalah **Indeks Kepastian Ketertelusuran & Validitas Biometrik Tandan (*Traceability & Bio-Verification Confidence Score*, rentang `0,00` hingga `1,00`)** beserta pemetaannya ke tiga status keputusan diskrit sistem:
  * **`0,00 – 0,59` (State 0: `UNRECOGNIZED / REJECTED`):** Bukti spasial tidak valid (di luar poligon legal EUDR) atau skor kemiripan biometrik tandan di pabrik berada di bawah batas aman; sistem menolak klaim legalitas dan mengarahkan muatan ke karantina inspeksi manual.
  * **`0,60 – 0,84` (State 1: `AMBIGUOUS / RE-SCAN & HOVER PROMPT`):** Jarak drone belum terkunci stabil (`IN_RANGE` dengan $\sigma > 0,15\text{ m}$) atau rekaman sudut putaran buah di kamera sortasi belum cukup representatif; sistem menahan penerbitan keputusan dan memicu *prompt* koreksi posisi *hover* (`correction_m`) atau pemutaran ulang buah 2–3 detik.
  * **`0,85 – 1,00` (State 2: `VERIFIED / BIO-UID LOCKED`):** Posisi spasial pohon & kanopi terkunci presisi (`HOVER_LOCK`) serta kecocokan biometrik *Set-to-Set Cosine Similarity* mencapai $\ge 85\%$; sistem menerbitkan `Bio-UID` (`UUIDv5`) di hulu atau status hijau **`VERIFIED`** (*100% Legal EUDR*) di hilir.
  * **Inflow (Faktor Penaik Stock Kepastian Ketertelusuran):**
    * `kalman_hover_stability`: Konvergensi jarak fusi Pinhole + ToF di zona `1,5–2,5 m` selama $\ge 1,0\text{ detik}$ dengan $\sigma \le 0,15\text{ m}$.
    * `spatial_tree_reid_match`: Kecocokan proyeksi batang dengan inventaris pohon di dalam poligon resmi EUDR (jarak cocok $< 4,5\text{ m}$) beserta kejelasan sektor `cartesian_id`.
    * `multi_roi_biometric_similarity`: Konsistensi vektor fitur komposit (kerapatan brondolan, GLCM, CIE-LAB) pada pencocokan multi-sudut *Cosine Similarity*.
  * **Outflow / Gangguan & Aksi Mitigasi Sistem:**
    * Gangguan silau matahari pada ToF, galat GPS horizontal kanopi, serta perbedaan iluminasi kebun vs lampu pabrik bertindak sebagai faktor penggerus kepastian yang diredam secara aktif melalui *Kalman Visual Fallback*, perhitungan azimuth *3D View-Ray*, dan normalisasi kontras *CLAHE*.

### 2. DATA MASTERING
*Terangkan attribute data apa saja yang harus dikumpulkan untuk membangun model dan dari mana asal data tersebut*

Seluruh data dikumpulkan secara terpadu dari sensor *on-board* modul *Smart Vision & Ranging Pod*, poligon kebun EUDR, dan stasiun verifikasi PWA ke dalam skema **26 atribut inti**:

| Kelompok Atribut | Nama Variabel (26 Atribut) | Tipe & Satuan | Sumber Akuisisi Data |
| :--- | :--- | :--- | :--- |
| **1. Deteksi Visual & Biometrik (`SC 1` — 7 Variabel)** | `bbox_coords` (`x1,y1,x2,y2`), `confidence`, `ripeness_class`, `roi_crops_10cm`, `fruitlet_count`, `glcm_stats` (*contrast, homogeneity, energy*), `cielab_mean` (`L*,a*,b*`) | Float (px / skor), String, Array `float32` | Kamera Pi V2 ($1640 \times 1232$), inferensi YOLO Nano INT8, serta ekstraktor OpenCV/Scikit-Image & *Triplet-Loss* |
| **2. Estimasi Jarak Ganda & Hover (`SC 2` — 6 Variabel)** | `distance_m`, `sigma_m`, `tof_m`, `visual_m`, `ranging_source`, `hover_state` (`TOO_FAR`, `IN_RANGE`, `HOVER_LOCK`, `TOO_CLOSE`) | Float (meter), Enum String | Sensor laser I2C VL53L1X, `PinholeRanger`, `DistanceFusion` (*2-State Kalman*), & `HoverController` |
| **3. Telemetri Penerbangan (`RPL/SC 2` — 5 Variabel)** | `timestamp`, `drone_lat`, `drone_lon`, `alt_agl_m`, `attitude_euler` (`heading_deg, pitch_deg, roll_deg`) | Float (Unix s, derajat WGS84, meter, derajat) | Pesan serial UART MAVLink (`GLOBAL_POSITION_INT` & `ATTITUDE`) dari *Flight Controller* |
| **4. Geospasial Pohon & Kanopi 3D (`SC 2` — 5 Variabel)** | `tree_id`, `tree_lat_lon`, `bunch_lat_lon`, `theta_deg` & `bunch_height_m`, `cartesian_id` (misal `NE-Z3.5`) | String, Float (WGS84, derajat $0\text{–}360^\circ$, meter) | Proyeksi `SpatialMapper` (*3D View-Ray ENU*), pencocokan `TreeInventory`, & poligon GeoJSON kebun |
| **5. Kriptografi Virtual RFID & Audit PKS (`RD 1/RPL` — 3 Variabel)** | `bio_uid` (UUIDv5 128-bit), `plot_id` (Poligon EUDR), `verification_result` (`similarity_score`, `status`) | String UUID, GeoJSON ID, Float ($0\text{–}100\%$) | Mesin hash `UUIDv5` + SpatiaLite (`sawit_traceability.db`) & modul *Set-to-Set Matching* PWA pabrik |

### 3. DATA EXPLORATION
*Terangkan apa saja yang akan dieksplorasi dari data yang terkumpul*

Pada tahap eksplorasi dataset simulasi penerbangan (6.789 *frame* uji lintas cuaca pada 259 pohon) dan akuisisi citra lapangan/sortasi, eksplorasi difokuskan pada lima analisis utama:
* **Analisis Ketersediaan & Karakteristik *Noise* Sensor ToF Lintas Cuaca:** Membandingkan persentase validitas pembacaan VL53L1X pada kondisi *Indoor* ($64,6\%$), *Kanopi Teduh / Shade* ($54,5\%$), dan *Terik Matahari / Sun* ($2,8\%$) untuk membuktikan urgensi bobot adaptif dan *fallback* visual.
* **Eksplorasi Konvergensi Jarak *Kalman Filter* pada Jarak Dekat ($\le 3,0\text{ m}$):** Mengamati penurunan simpangan jarak (*jitter*) dari fase pendekatan drone ($4,0\text{ m}$) hingga fase mengunci `HOVER_LOCK` (`1,5–2,5 m`) guna memastikan diameter fisik potongan RoI $10\text{ cm}$ tidak mengalami distorsi skala.
* **Distribusi Polar Orientasi Tandan $360^\circ$ & Ketinggian Kanopi ($Z$):** Memetakan sebaran sudut tumbuh tandan pada 8 sektor mata angin (`N` s.d. `NW`) dan pita tinggi vertikal $0,5\text{ m}$ (`2,0 – 6,0 m`) untuk mengevaluasi konsistensi penamaan `cartesian_id` ketika terdapat multi-tandan dalam satu pohon.
* **Analisis Variansi Antar-Tandan vs. Intra-Tandan pada Fitur Biometrik:** Mengeksplorasi separabilitas vektor tekstur GLCM, kerapatan brondolan, dan warna CIE-LAB setelah normalisasi CLAHE antara tandan yang sama (diambil dari sudut berbeda) dibanding tandan dari pohon lain, sekaligus menguji *collision rate* pada 1.000 `Bio-UID` sintetis.
* **Eksplorasi Geometri Poligon Kebun Baru & Efisiensi Rute *Multi-Sortie*:** Mengevaluasi penghematan jarak tempuh dan jumlah belokan drone hasil *Auto-Orientation* (*Rotating Calipers*) pada bentuk lahan miring, trapesium, dan non-konveks (bentuk L).

### 4. MODEL PLANNING
*Tetapkan model cerdas yang akan digunakan dan berikan argumentasinya*

Untuk memenuhi batasan perangkat keras tepi tanpa GPU diskrit (Raspberry Pi daya $< 8,5\text{ W}$) sekaligus menjamin ketertelusuran spasial-biometrik yang akurat di kebun *offline*, ditetapkan arsitektur **Tri-Modular Hybrid Edge Intelligence**:
* **Modul 1 — Lightweight Quantized Object Detector (`YOLOv8-Nano / YOLO11-Nano INT8`):**
  * *Argumentasi:* Arsitektur YOLO Nano yang dikuantisasi ke presisi integer 8-bit (`.tflite` / `.onnx`) memangkas ukuran memori dan beban komputasi CPU secara drastis sehingga mampu mencapai kecepatan $\ge 10\text{ FPS}$ di Raspberry Pi dengan akurasi deteksi tandan dan kematangan tinggi ($\text{mAP@50} \ge 85\%$).
* **Modul 2 — Probabilistic Dual-Ranging Kalman Filter & 3D View-Ray Spatial Planner (`SC 2 Engine`):**
  * *Argumentasi:* Pendekatan probabilistik *white-box* berbasis fusi variansi terbalik ($w = 1/\sigma^2$), *2-State Linear Kalman Filter* $[d, v]^T$, dan proyeksi trigonometri *3D View-Ray ENU* tidak membutuhkan pelatihan data besar, memiliki waktu eksekusi $< 1\text{ ms}$ per *frame*, tahan terhadap hilangnya sinyal sensor ToF akibat silau matahari, mampu memetakan sektor kanopi dengan galat sudut hanya $\sim 1,8^\circ$ tanpa memerlukan RTK-GPS mahal, serta dilengkapi geometri *Rotating Calipers* untuk langsung merencanakan jalur terbang di kebun baru.
* **Modul 3 — Multi-RoI Biometric Descriptor, Set-to-Set Cosine Matcher & Deterministic UUIDv5 (`SC 1 + RD 1`):**
  * *Argumentasi:* Kombinasi fitur tekstur mikro GLCM, morfologi brondolan, dan *metric learning* (*Triplet-Loss*) yang dicocokkan menggunakan *Set-to-Set Cosine Similarity* pada himpunan *frame* video putaran buah jauh lebih ringan dan invarian terhadap rotasi dibandingkan rekonstruksi 3D LiDAR, sementara pengikatan kriptografis RFC 4122 (`UUIDv5`) menjamin identitas `Bio-UID` bersifat deterministik dan bebas tabrakan secara luring.

### 5. MODEL BUILDING AND REFINING
*Terangkan bagaimana model dibangun dan ditingkatkan kinerjanya*

* **Augmentasi Citra Kebun & Kuantisasi Model Edge (`SC 1`):** Dataset $\ge 500$ citra tandan sawit jarak $1,5\text{–}3,0\text{ m}$ diaugmentasi (rotasi $\pm 15^\circ$, *motion blur* getaran *hover*, variasi kecerahan kanopi $\pm 20\%$) menjadi $> 2.000$ citra latih, dilatih selama 120 *epoch* pada resolusi $640 \times 640$, lalu dikuantisasi ke format `INT8` dengan kalibrasi pasca-pelatihan agar cepat di Raspberry Pi.
* **Penyetelan Fusi Dinamis, *Outlier Gating* $3\sigma$, & *Edge-Clipping Filter* (`SC 2`):** Menggantikan bobot statis lama ($0,7$ ToF / $0,3$ Visual) dengan bobot variansi dinamis berbasis *sliding stability window* 5 bacaan terakhir ToF, menambahkan pembuangan dimensi *bounding box* yang terpotong tepi layar ($\le 3\text{ px}$), serta menerapkan gerbang penolakan *outlier* Chi-Square ($\chi^2 > 9,0$) dan formulasi update matriks kovariansi *Joseph Form* agar *Kalman Filter* stabil secara numerik.
* **Kalibrasi Normalisasi CLAHE & Ambang *Set-to-Set Matching* (`SC 1 + RPL`):** Menerapkan *Contrast Limited Adaptive Histogram Equalization* (CLAHE) pada ruang warna LAB sebelum ekstraksi GLCM untuk menyamakan distribusi pencahayaan kebun dengan lampu stasiun sortasi pabrik, serta menetapkan *threshold* keputusan *Cosine Similarity* $\ge 85\%$ berdasarkan kurva ROC guna menjaga $\text{TPR} \ge 90\%$ dan $\text{FMR} \le 2\%$.
* **Verifikasi Pengujian Otomatis & Simulasi Multi-Kebun:** Menguji seluruh fungsi matematis melalui **19 *Automated Unit Tests*** (`pytest` — 100% lulus), benchmark 3 kondisi cahaya, serta uji pindah poligon kebun baru pada Simulator 2D *Auto-Mapping*.

![Hasil Evaluasi Benchmark MAE & RMSE Dual Ranging SC 2](ppt_assets_sc2/05_perbandingan_akurasi_mae_rmse.png)

![Simulasi 2D Adaptive Plantation Auto-Mapping & Multi-Sortie](ppt_assets_sc2/03_simulasi_2d_auto_mapping_alur_drone.png)

### 6. COMMUNICATING
*Terangkan apa saja yang akan dikomunikasikan kepada pihak manajemen atau pemberi pekerjaan*

Hal-hal strategis yang dikomunikasikan kepada pemangku kepentingan (Dosen Pembimbing & Penguji Capstone, Pengurus Koperasi/SPKS Petani Swadaya, serta Manajemen Pabrik Kelapa Sawit):
* **Bukti Kelayakan Ekonomi & Keamanan Operasional Pabrik:** Perbandingan kuantitatif yang membuktikan penghapusan 100% biaya konsumabel tag fisik bagi petani sekaligus jaminan nol risiko kerusakan mesin *thresher/digester* PKS.
* **Bukti Kinerja Teknis & Ketahanan Lapangan (*Benchmark Report*):** Hasil pengujian empiris/simulasi yang menunjukkan MAE jarak fusi $< 10\text{ cm}$ di kanopi teduh ($9,6\text{ cm}$), ketahanan *fallback* otomatis saat terik matahari, akurasi *Tree Re-ID* $100\%$, galat orientasi kanopi $1,8^\circ$, serta kelulusan 100% pada 19 *unit test* dan uji sinkronisasi *batch* JSON ke database `sawit_traceability.db`.
* **Fleksibilitas Adaptasi Lahan Baru (*Live 2D Auto-Mapping Demo*):** Demonstrasi langsung kemampuan sistem membaca poligon kebun baru berbentuk apa pun dan dalam $< 1\text{ detik}$ menghasilkan peta inventaris pohon beserta rencana misi terbang drone multi-baterai (`.waypoints` & GeoJSON).
* **Kesiapan Audit Kepatuhan Regulasi EUDR & ISPO:** Contoh luaran berkas poligon GeoJSON ($\le 50\text{ KB}$), struktur KTP digital sawit (`Bio-UID` UUIDv5), dan transparansi jejak verifikasi dari pohon hingga jembatan timbang PKS.

### 7. DEPLOYMENT
*Terangkan bagaimana modul cerdas dipasang di sistem cerdas yang dirancang*

* **1. Perakitan Fisik *Smart Vision & Ranging Pod*:** Memasang Raspberry Pi 4/5, modul kamera Pi V2, sensor laser ToF VL53L1X berfilter optik, dan step-down UBEC 5V/3A ke dalam *enclosure* pelindung ringan ($< 185\text{ g}$) dengan dudukan peredam getaran silikon (*anti-vibration damping balls*) di bagian bawah rangka wahana drone.
* **2. Instalasi *Edge Runtime* & Layanan Otomatis (*Systemd Daemon*):** Menyiapkan lingkungan Linux pada Raspberry Pi (`onnxruntime`/`tflite-runtime`, `opencv`, `smbus2`, `vl53l1x`, `pymavlink`, `fastapi`, `spatialite`), mengubah parameter `config/default.yaml` ke `mode: hardware`, serta mengonfigurasi *systemd service* agar pipeline deteksi, *ranging*, database, dan Wi-Fi Access Point langsung menyala otomatis (*boot-to-service* $< 45\text{ detik}$) begitu baterai drone diaktifkan.
* **3. Integrasi Antarmuka Sensor & Telemetri Drone:** Menghubungkan pita CSI kamera, pin I2C (`GPIO2/GPIO3`) sensor VL53L1X, serta kabel serial UART (`GPIO14/GPIO15`) ke port `TELEM2` *Flight Controller* untuk aliran data MAVLink dua arah.
* **4. Inisialisasi Kebun Baru (*Auto-Mapping* & Unggah Misi):** Memasukkan batas poligon kebun target untuk membangkitkan `mapped_plantation.geojson` (diimpor ke tabel `trees` SpatiaLite) serta mengunggah berkas rute `mission.waypoints` ke *Flight Controller*.
* **5. Deployment PWA Lokal di Kebun & Stasiun Sortasi PKS:** Mengaktifkan portal web PWA *offline-first* melalui Wi-Fi lokal modul untuk pemetaan panen petani/mandor di TPH, serta menyinkronkan *batch* data `Bio-UID` pengiriman truk ke server PWA stasiun sortasi pabrik.
* **6. *Pre-Flight Dry Run* & Validasi Rantai Pasok *End-to-End*:** Melakukan kalibrasi jarak fisik sensor ToF-*pinhole* terhadap meteran laser ($1,0\text{–}3,0\text{ m}$), uji terbang penguncian `HOVER_LOCK`, hingga simulasi penuh pencocokan putaran tandan di sortasi PKS.

### 8. MONITORING AND TRACKING
*Terangkan bagaimana kinerja modul cerdas dapat diukur model propertisnya*

| Properti / Metrik Kinerja | Definisi Operasional | Mekanisme Monitoring & Tracking |
| :--- | :--- | :--- |
| **1. Presisi Jarak Fusi (MAE & RMSE) & *Hover Lock Rate*** | Selisih rata-rata jarak estimasi Kalman Filter terhadap jarak sebenarnya pada rentang $\le 3\text{ m}$, serta persentase keberhasilan mencapai `HOVER_LOCK`. | Pencatatan otomatis `sigma_m`, `tof_weight`, `ranging_source`, dan audit berkala terhadap alat ukur meteran laser fisik serta log `sim_frames.csv`. |
| **2. Akurasi *Tree Re-ID* & Orientasi Kanopi ($\theta, Z$)** | Ketepatan pencocokan `tree_id` ke poligon kebun dan konsistensi kode posisi tajuk `cartesian_id` (`NE-Z3.5`). | Evaluasi jarak pencocokan `tree_match_dist_m` ($< 4,5\text{ m}$) pada log `SC2Output` dan audit spasial titik pohon pada peta GeoJSON PWA. |
| **3. Akurasi Deteksi Kematangan ($\text{mAP@50}$) & Laju Inferensi Edge** | Ketepatan deteksi kotak tandan/kelas kematangan YOLO Nano INT8 dan kecepatan eksekusi per detik di Raspberry Pi. | Evaluasi matriks konfusi pada dataset validasi kebun serta pencatatan *system telemetry* FPS ($\ge 10\text{ FPS}$) dan waktu ekstraksi fitur ($\le 400\text{ ms}$). |
| **4. Performa Verifikasi Biometrik Pabrik ($\text{TPR}$, $\text{FMR}$, Latensi)** | Rasio tandan sah yang berhasil dikenali ($\ge 90\%$), rasio tandan asing yang salah diterima ($\le 2\%$), dan durasi verifikasi ($< 2\text{ detik}$). | Pencatatan skor *Cosine Similarity*, waktu respons endpoint verifikasi FastAPI, serta audit silang dengan pemeriksaan fisik mandor sortasi PKS. |
| **5. Integritas & *Zero-Collision* `Bio-UID`** | Keunikan mutlak identitas 128-bit `UUIDv5` tanpa tabrakan kunci di pangkalan data. | Kendala `PRIMARY KEY` unik pada tabel `bio_bunches` SpatiaLite dan pengujian integritas kriptografis pada setiap *batch* pemasukan data baru. |
| **6. Keandalan Sinkronisasi Luring (*Batch Sync Reliability*)** | Persentase keberhasilan transmisi seluruh paket pohon dari *buffer* `.jsonl` ke database `sawit_traceability.db` pasca-terbang. | Rekonsiliasi jumlah baris `sim2d_sent_log.jsonl` terhadap balasan `HTTP 200 OK` (`telemetry_id`) pada antarmuka sinkronisasi. |
| **7. Kesehatan Termal & Daya Perangkat Edge** | Suhu operasional CPU Raspberry Pi dan konsumsi daya listrik modul pod selama misi penerbangan penuh. | Pemantauan sensor suhu internal SoC (`vcgencmd` / *system logger*, batas aman $< 80^\circ\text{C}$) dan telemetri tegangan baterai per *sortie*. |

---

## F. INTELLIGENCE ORCHESTRATION

*Terangkan bagaimana:*
1. *Memonitor kriteria sukses yang telah ditetapkan dalam meaningful objectives*
2. *Pemeriksaan interaksi untuk memastikan pengalaman user dipenuhi dan melihat hasil dari sistem cerdasnya*
3. *Balancing the Experience: bagaimana menyeimbangkan antara kemudahan dan akurasi sistem. Misal melakukan perubahan cara interaksi.*
4. *Overriding the Intelligence: Bagaimana kesalahan yang timbul dapat dikoreksi*
5. *Creating New Intelligence: Membangun model baru jika dirasakan model semakin tidak memenuhi tujuan baik karena perubahan lingkungan, data, dan karakter pengguna.*

* **1. Monitoring Kriteria Sukses dalam Meaningful Objectives:**  
  Sistem melacak ketercapaian tujuan strategis organisasi dan pengguna melalui tiga indikator operasional terukur di dashboard PWA: (a) **100% Rasio Ketertelusuran Digital Tanpa Tag Fisik** (setiap tandan dalam *batch* pengiriman memiliki `Bio-UID`, `tree_id`, dan poligon GeoJSON EUDR valid dengan biaya konsumabel Rp 0), (b) **Tingkat Kelolosan Verifikasi Biometrik di PKS ($\ge 90\%$ TPR dalam $< 2\text{ detik/tandan}$)**, serta (c) **Nol Insiden Benda Asing & Benturan Kanopi** (seluruh akuisisi udara terkunci aman di rentang `1,5–2,5 m`).
* **2. Pemeriksaan Interaksi untuk Memastikan Pengalaman Pengguna Terpenuhi:**  
  Sistem memantau kelancaran interaksi di setiap titik sentuh manusia-mesin: di udara, log telemetri melacak berapa lama drone membutuhkan waktu untuk mencapai `HOVER_LOCK` dan seberapa sering terjadi *fallback* ToF-ke-Visual; di darat (TPH & PKS), aplikasi PWA mencatat jumlah percobaan ulang pemotretan/pemutaran buah oleh mandor atau petugas sortasi. Apabila frekuensi percobaan ulang meningkat di lokasi tertentu, sistem menandainya sebagai sinyal perlunya penyesuaian panduan visual atau kalibrasi pencahayaan kamera.
* **3. Balancing the Experience (Menyeimbangkan Kemudahan Operasional vs. Akurasi Ketat):**  
  * *Di Stasiun Sortasi Pabrik:* Memeriksa ratusan tandan satu per satu di atas truk akan menghambat antrean pabrik, sedangkan tanpa pemeriksaan visual membuka celah penyelundupan buah ilegal. PalmTag menyeimbangkannya melalui **Geofence Batch Scoping + Spot-Check Video Putaran 2–3 Detik**: petugas cukup memilih ID kebun pengirim di PWA dan memutar 2–3 tandan sampel acak di depan webcam biasa tanpa perlu mesin pemutar konveyor khusus, namun tetap memperoleh akurasi pencocokan *Set-to-Set* multi-sudut $\ge 85\%$.
  * *Saat Pindah ke Kebun Baru:* Petani tidak perlu melakukan survei GPS ratusan pohon satu per satu secara manual; cukup memasukkan batas poligon kebun (atau menjalankan mode *Online Auto-Discovery*), dan algoritma langsung menyeimbangkan efisiensi baterai dengan cakupan pemetaan melalui rute *Multi-Sortie*.
* **4. Overriding the Intelligence (Mekanisme Koreksi & Kendali Manusia / *Human-in-the-Loop*):**  
  Kecerdasan otonom sistem tetap menempatkan manusia sebagai pemegang otoritas tertinggi melalui empat mekanisme *override*:
  * *Flight Safety Override (RC Pilot & RTL):* Operator drone setiap saat dapat mengambil alih kendali dari jalur `.waypoints` otomatis atau memicu *Return-To-Launch* instan apabila muncul rintangan tak terduga di kebun.
  * *Manual Plantation & Home Editing:* Pada antarmuka perencanaan 2D, operator dapat menggambar ulang batas poligon kebun, memindahkan titik *Home/Take-Off*, atau memicu tombol **Kirim Sekarang** secara manual sebelum misi selesai.
  * *TPH & Mill Quarantine Inspection Override:* Apabila tandan sah mengalami kerusakan fisik berat saat pengangkutan sehingga skor biometrik jatuh ke area ragu (`UNRECOGNIZED` / `AMBIGUOUS`), kepala sortasi PKS berwenang melakukan inspeksi dokumen fisik STD-B/poligon kebun di area karantina dan mencatat keputusan *manual override* berstempel identitas pemeriksa ke dalam log audit.
* **5. Creating New Intelligence (Evolusi Model & Ekspansi Kecerdasan Baru):**  
  Seiring bertambahnya variasi umur tanaman sawit (tanaman muda vs. tanaman tua tinggi), perbedaan varietas bibit (*Tenera/Dura*), perubahan musim, maupun masuknya data kebun rakyat berpola tanam tidak beraturan, sistem dirancang terus berevolusi:
  * **Kalibrasi & *Retraining* Berkelanjutan:** Kumpulan citra multi-RoI dan log fusi jarak dari kebun-kebun baru diekstrak kembali untuk melatih ulang bobot YOLO Nano INT8, memperbarui ruang *embedding Triplet-Loss*, serta menyesuaikan parameter ukuran *prior* tandan (`bunch_prior`) per blok kebun.
  * **Ekspansi ke Kecerdasan Kesehatan Kanopi (*Multitask Agronomic Intelligence*):** Infrastruktur kamera udara dan pemetaan `tree_id` yang sudah terbangun langsung siap diperluas untuk mendeteksi gejala dini defisiensi unsur hara (klorosis daun kuning), serangan ulat api (*pest defoliation*), serta penyakit busuk pangkal batang (*Ganoderma*) ke dalam tabel peringatan dini (`ews_alerts`) pada pangkalan data SpatiaLite yang sama.
