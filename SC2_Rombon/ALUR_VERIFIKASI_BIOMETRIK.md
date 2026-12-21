# ALUR DETAIL VERIFIKASI BIOMETRIK BUAH SAWIT (PENGGANTI QR CODE FISIK)

Dokumen ini menjelaskan alur untuk mencocokkan buah sawit yang tiba di pabrik dengan data buah yang difoto oleh drone di kebun. Metode ini murni mengandalkan aplikasi web (PWA) dan teknologi pengenalan gambar (*Set-to-Set Matching*), sehingga pabrik tidak perlu memasang mesin pemutar buah atau banyak kamera di ban berjalan.

## 1. Fase Ekstraksi Data di Kebun (Oleh Drone)
* **Perekaman Video:** Saat drone menemukan buah matang, drone tidak hanya mengambil 1 foto. Sambil melayang, drone merekam video singkat (2-3 detik) untuk menangkap berbagai sudut buah.
* **Pencatatan Ciri Fisik:** Komputer mini (Raspberry Pi) di drone akan menganalisis rekaman tersebut untuk mencatat ciri fisik unik buah (seperti kerapatan brondolan, tekstur kulit, dan bentuk luar).
* **Penyimpanan Data:** Kumpulan ciri fisik dari satu buah ini disimpan ke *database* dan diberi ID Digital khusus (Bio-UID) beserta catatan titik lokasi GPS pohonnya.

## 2. Fase Logistik (Penyempitan Ruang Pencarian)
* Untuk mempercepat komputasi dan mencegah salah deteksi (*false-positive*), sistem tidak mencocokkan 1 sampel buah pabrik dengan jutaan data buah seluruh perkebunan.
* Saat tandan dimuat ke truk, data panen diasosiasikan langsung dengan ID Petani/Kelompok Tani dan poligon GeoJSON lahan kebun melalui aplikasi PWA. Seluruh Bio-UID buah dari pengiriman tersebut terkelompokkan dalam satu *batch* pengiriman digital tanpa memerlukan cetak kertas maupun kode QR fisik.

## 3. Fase Verifikasi di Stasiun Sortasi Pabrik (Web-Cam PWA)
Petugas di stasiun *loading ramp* pabrik tidak membutuhkan alat pemindai rumit. Proses verifikasi dilakukan secara *Human-in-the-Loop* melalui *website* (PWA) di tablet atau PC.
* **Langkah 1 (Memuat Database Pengirim):** Petugas pabrik memilih ID kelompok tani/kebun pengirim pada menu PWA. Server secara otomatis memuat himpunan Bio-UID buah dari kebun bersangkutan ke dalam memori kerja (menyempitkan ruang pencarian secara terarah).
* **Langkah 2 (Pengambilan Sampel):** Petugas mengambil sampel acak (contoh: 2-3 tandan) dari bak truk.
* **Langkah 3 (Kamera PWA):** Petugas membuka menu "Pendeteksian Ulang Biometrik" di aplikasi web, yang otomatis menyalakan kamera. Layar menampilkan garis panduan agar posisi buah berada di tengah area pandang.
* **Langkah 4 (Putar Buah):** Petugas memegang buah dan **memutarnya perlahan** di depan kamera (selama 2-3 detik). Aplikasi otomatis merekam video putaran buah tersebut dari berbagai sisi.

## 4. Fase Pemrosesan Backend (Set-to-Set Matching Algorithm)
Ini adalah inti inovasi pengganti alat mekanik yang divalidasi ke dosen. Algoritma pemrosesan dieksekusi oleh *server backend*:
* **Analisis Video Pabrik:** Server menerima rekaman dari aplikasi pekerja pabrik, lalu mengekstrak vektor fitur multi-RoI (kerapatan brondolan, rasio bentuk kontur, dan matriks tekstur GLCM).
* **Pencocokan Video (Multi-Sudut):** Server secara otomatis mencocokkan ciri fisik dari rekaman pabrik secara langsung dengan set vektor biometrik rekaman drone dari kebun asal yang tersimpan di basis data.
* **Toleransi Rotasi & Pencahayaan:** Karena membandingkan kumpulan *frame* (Set-to-Set), algoritma sangat kebal terhadap rotasi buah. Normalisasi iluminasi CLAHE (*Contrast Limited Adaptive Histogram Equalization*) diaplikasikan untuk menetralkan disparitas cahaya antara sinar matahari (kebun) dan lampu neon (pabrik).
* **Validasi Kecocokan:** Jika terdapat kemiripan >85% (atau sesuai ambang batas *threshold* model) pada fitur pola/tekstur biometrik, server menyatakan buah valid.

## 5. Fase Keputusan Eksekusi
* **MATCH (Diterima):** PWA menampilkan notifikasi hijau **"VERIFIED"**. Buah tersebut terbukti secara sah berasal dari pohon terdaftar (legal EUDR). Truk diizinkan menurunkan muatan ke *loading ramp* khusus CPO Bersertifikat (*Segregated Certified CPO*).
* **NO MATCH (Ditolak):** PWA menampilkan layar merah **"UNRECOGNIZED"**. Tandan tersebut dicurigai sebagai buah tidak sah (kemungkinan sisipan hasil pencurian, salah *batch* muatan, atau dari lahan deforestasi). Muatan dipisahkan ke area karantina untuk diinspeksi manual.
