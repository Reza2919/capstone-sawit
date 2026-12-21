# 📚 Landasan Teori & Referensi Ilmiah Lengkap (PalmTag)

Dokumen ini memuat kumpulan referensi ilmiah, jurnal internasional bereputasi (IEEE, Elsevier, MDPI, Springer), regulasi resmi, dan laporan industri yang menjadi landasan teoritis komprehensif bagi proyek **PalmTag: Penerapan Biometrik Alamiah sebagai Pengganti RFID pada Sistem Ketelusuran Tandan Buah Sawit Rakyat Berbasis Edge-AI**.

---

## 1. Problematika Petani Swadaya & Ketimpangan Produktivitas (Yield Gap)
* **Badan Pengelola Dana Perkebunan Kelapa Sawit (BPDPKS). (2023).** *Laporan Kinerja dan Statistik Kelapa Sawit Indonesia 2023*. Kementerian Keuangan Republik Indonesia, Jakarta.
  * *Relevansi:* Menyajikan data resmi bahwa petani swadaya mengelola sekitar 41% total luasan perkebunan sawit nasional namun mengalami kesenjangan produktivitas (*yield gap*) dibanding perkebunan swasta/BUMN.
* **Direktorat Jenderal Perkebunan (Ditjenbun). (2024).** *Statistik Perkebunan Unggulan Nasional 2022–2024: Kelapa Sawit*. Kementerian Pertanian Republik Indonesia, Jakarta.
  * *Relevansi:* Rujukan data luas areal, volume produksi CPO, dan sebaran perkebunan rakyat di Indonesia.
* **Jelsma, I., Schoneveld, G. C., Zoomers, A., & van Oosten, C. (2017).** *"Unpacking Indonesia's independent oil palm smallholders: An actor-network perspective."* **Forest Policy and Economics**, 81, 32–41. https://doi.org/10.1016/j.forpol.2017.05.002
  * *Relevansi:* Membedah faktor struktural rendahnya efisiensi petani swadaya akibat keterbatasan akses teknologi pemetaan, pendanaan, dan manajemen panen presisi.
* **Molenaar, J. W., et al. (2013).** *Diagnostic Study on Indonesian Oil Palm Smallholders: Developing a Better Understanding of Their Performance and Potential*. International Finance Corporation (IFC), World Bank Group.
  * *Relevansi:* Studi diagnostik mengenai kendala agronomis dan kesenjangan praktik pertanian baik (*Good Agricultural Practices* / GAP) pada petani sawit mandiri.
* **World Bank. (2023).** *Indonesia Economic Prospects: Toward a Greener and More Resilient Agriculture*. World Bank Group, Washington, D.C.
  * *Relevansi:* Dampak ekonomi komoditas kelapa sawit terhadap pengentasan kemiskinan dan urgensi adopsi teknologi hijau berbiaya rendah bagi petani kecil.

---

## 2. Regulasi Global EUDR & Ketertelusuran Rantai Pasok (TTP & TTM)
* **European Parliament and Council of the European Union. (2023).** *"Regulation (EU) 2023/1115 on the making available on the Union market and the export from the Union of certain commodities and products associated with deforestation and forest degradation (EUDR)."* **Official Journal of the European Union**, L 150, 206–247.
  * *Relevansi:* Dasar hukum regulasi EUDR yang mewajibkan bukti *Traceability to Plantation* (TTP) berupa geolokasi (titik koordinat GPS dan batas poligon) dan pelarangan deforestasi setelah 31 Desember 2020.
* **Falgenti, K., Arkeman, Y., Syamsu, K., & Hambali, E. (2025).** *"Enhancing Traceability and Sustainability in Smallholder Oil Palm Plantations Through Gap Analysis and Machine Learning."* **ASEAN Journal on Science and Technology for Development**, 43(1), Article 11. https://doi.org/10.61931/2224-9028.1637
  * *Relevansi:* Mengusulkan kerangka kerja rantai pasok *bottom-up* dan segregasi truk TBS di jembatan timbang (*weighbridge*) PKS guna menghasilkan CPO bersertifikasi keberlanjutan.
* **Republik Indonesia. (2020).** *Peraturan Presiden Republik Indonesia Nomor 44 Tahun 2020 tentang Sistem Sertifikasi Perkebunan Kelapa Sawit Berkelanjutan Indonesia (ISPO)*. Lembaran Negara Republik Indonesia Tahun 2020 Nomor 77. Jakarta.
  * *Relevansi:* Landasan hukum kewajiban sertifikasi ISPO bagi seluruh pelaku usaha perkebunan kelapa sawit di Indonesia, termasuk penetapan masa transisi wajib bagi pekebun swadaya.
* **Kementerian Pertanian Republik Indonesia. (2020).** *Peraturan Menteri Pertanian Republik Indonesia Nomor 38 Tahun 2020 tentang Penyelenggaraan Sertifikasi Perkebunan Kelapa Sawit Berkelanjutan Indonesia*. Berita Negara Republik Indonesia Tahun 2020 Nomor 1391. Jakarta.
  * *Relevansi:* Petunjuk teknis sertifikasi ISPO mengenai persyaratan legalitas lahan (STD-B), kelembagaan petani, dan ketertelusuran rantai pasok kelapa sawit nasional.
* **Koltiva. (2024).** *Traceability to Plantation (TTP) and EUDR Compliance for Indonesian Smallholders*. Koltiva Technical Whitepaper.
  * *Relevansi:* Panduan praktis pengumpulan data poligon geospasial petani swadaya untuk memenuhi standar audit uji tuntas (*due diligence*) Uni Eropa.

---

## 3. Kajian Kritis Penandaan Fisik (RFID & Tag Visual) vs Virtual RFID
* **Teoh, C. C., et al. (2021).** *"RFID-based traceability system for oil palm fresh fruit bunch supply chain."* **Computers and Electronics in Agriculture**, 184, 106085. https://doi.org/10.1016/j.compag.2021.106085
  * *Relevansi:* Membuktikan kelayakan teknologi RFID pada rantai pasok TBS sawit, namun sekaligus menggarisbawahi kendala biaya pembelian tag paku berulang (*OpEx*) dan ketergantungan pada alat pembaca UHF industri mahal.
* **Tarjan, L., et al. (2014).** *"A review of RFID and QR code in food supply chain traceability."* **Acta Technica Corviniensis - Bulletin of Engineering**, 7(2), 167–172.
  * *Relevansi:* Analisis komparasi kelebihan dan keterbatasan antara RFID fisik dan kode optik 2D dalam rantai pasok pangan.
* **Farrell, M., et al. (2020).** *"A Low-Cost, Aerial Sensor Deployment Mechanism for Environmental Monitoring."* **IEEE Robotics and Automation Letters**, 5(2), 2555–2562. https://doi.org/10.1109/LRA.2020.2972828
  * *Relevansi:* Membuktikan tingginya risiko kecelakaan drone saat melakukan kontak fisik/penembakan paku ke batang pohon pada jarak dekat ($< 10\text{ cm}$) akibat gaya tolak balik (*recoil*) dan turbulensi.
* **Yallew, T., et al. (2023).** *"Aerial Manipulation: A Review of Drone-Mounted Robotic Arms for Agricultural Applications."* **Drones (MDPI)**, 7(3), 180. https://doi.org/10.3390/drones7030180
  * *Relevansi:* Kajian komprehensif mengenai bahaya stabilitas terbang dan risiko benturan baling-baling drone saat berinteraksi fisik dengan tajuk tanaman berduri.
* **Feng, H., et al. (2021).** *"Application of QR code and smart mobile devices in agricultural product quality traceability."* **Computers and Electronics in Agriculture**, 188, 106340. https://doi.org/10.1016/j.compag.2021.106340
  * *Relevansi:* Pemanfaatan kode visual untuk keterlacakan mutu pertanian, menegaskan kelemahan kode optik jika terpapar kotoran atau lumpur basah.

---

## 4. Biometrik Tanaman, Visi Komputer, & Rekognisi Citra Sawit
* **Al-Sabaawi, A., & Hashim, U. (2023).** *"Oil Palm Ripeness Classification using CIE-LAB and CLAHE."* **E3S Web of Conferences**, 377, 01012. https://doi.org/10.1051/e3sconf/202337701012
  * *Relevansi:* Penggunaan ruang warna CIE-LAB ($L^*, a^*, b^*$) untuk segmentasi dan klasifikasi tingkat kematangan buah sawit di bawah bayangan kanopi lebat.
* **Haralick, R. M., Shanmugam, K., & Dinstein, I. (1973).** *"Textural Features for Image Classification."* **IEEE Transactions on Systems, Man, and Cybernetics**, SMC-3(6), 610–621. https://doi.org/10.1109/TSMC.1973.4309314
  * *Relevansi:* Metode fundamental ekstraksi tekstur *Gray-Level Co-occurrence Matrix* (GLCM) untuk menghitung kontras, homogenitas, dan energi pada permukaan eksokarp tandan sawit.
* **Jain, A. K., Nandakumar, K., & Ross, A. (2016).** *"50 years of biometric research: Accomplishments, challenges, and opportunities."* **Pattern Recognition Letters**, 79, 80–105. https://doi.org/10.1016/j.patrec.2015.12.013
  * *Relevansi:* Prinsip dasar ilmu biometrik dan pengenalan pola, menjadi rujukan konseptual untuk pemanfaatan ciri fisik tanaman sebagai identitas unik (*plant biometrics*).
* **Kumar, P., et al. (2021).** *"Computer vision and image processing in fruit phenotyping and recognition: A review."* **Trends in Food Science & Technology**, 114, 290–306.
  * *Relevansi:* Penerapan *fruit fingerprinting* berbasis karakteristik morfologi, kerapatan, dan tekstur untuk identifikasi entitas buah secara individual.
* **Redmon, J., et al. / Ultralytics. (2024).** *Ultralytics YOLO: Real-time Object Detection and Segmentation Model Documentation*. https://docs.ultralytics.com
  * *Relevansi:* Panduan teknis arsitektur YOLOv8n/YOLO11n untuk deteksi objek teroptimasi pada peranti tersemat (*embedded devices*).
* **Wang, Y., et al. (2022).** *"Real-time object detection for edge devices based on lightweight YOLO algorithm."* **Journal of Real-Time Image Processing**, 19(4), 785–796. https://doi.org/10.1007/s11554-022-01225-8
  * *Relevansi:* Teknik kuantisasi INT8 dan optimasi eksekusi model YOLO pada CPU Single Board Computer (Raspberry Pi).

---

## 5. Estimasi Jarak Ganda, Sensor Fusion, & Sistem Koordinat Spasial
* **Li, H., et al. (2021).** *"Performance Evaluation of Low-cost VL53L1X Time-of-Flight Sensor for Mobile Robot Navigation."* **Sensors**, 21(11), 3845. https://doi.org/10.3390/s21113845
  * *Relevansi:* Evaluasi akurasi milimeter sensor ToF VL53L1X pada rentang jarak hingga 4 meter, membuktikan keandalannya sebagai sensor pengukur jarak non-kontak murah.
* **Hartley, R., & Zisserman, A. (2004).** *Multiple View Geometry in Computer Vision* (2nd ed.). Cambridge University Press.
  * *Relevansi:* Model geometris kamera lubang jarum (*pinhole camera model*) untuk mengestimasi jarak objek berdasarkan dimensi *bounding box* dan panjang fokus lensa.
* **MAVLink Consortium. (2024).** *MAVLink Common Message Set: Micro Air Vehicle Communication Protocol*. https://mavlink.io/en/messages/common.html
  * *Relevansi:* Standar protokol komunikasi serial serial untuk mengekstrak data telemetri navigasi (`GLOBAL_POSITION_INT`, `ATTITUDE`, `DISTANCE_SENSOR`).
* **Leach, P., Mealling, M., & Salz, R. (2005).** *A Universally Unique IDentifier (UUID) URN Namespace (RFC 4122)*. Internet Engineering Task Force (IETF).
  * *Relevansi:* Standar pembangkitan `UUIDv5` berbasis hash nama kriptografis untuk pembentukan Bio-UID yang unik dan deterministik.

---


* **Santoso, H., et al. (2021).** *"Early detection of Ganoderma boninense infection in oil palm trees using UAV-based multispectral imagery and machine learning."* **Computers and Electronics in Agriculture**, 182, 106005. https://doi.org/10.1016/j.compag.2021.106005
  * *Relevansi:* Karakteristik visual dan spektral kanopi kelapa sawit yang terinfeksi penyakit busuk pangkal batang (*Ganoderma boninense*), mendasari fitur deteksi dini pada modul PalmTag.
* **Sankaran, S., et al. (2015).** *"Low-altitude, high-resolution aerial imaging systems for precision agriculture and plant phenotyping."* **Computers and Electronics in Agriculture**, 118, 125–136. https://doi.org/10.1016/j.compag.2015.08.014
  * *Relevansi:* Pemanfaatan citra udara resolusi tinggi untuk memantau defisiensi hara (klorosis Nitrogen, Fosfor, Kalium) dan penilaian kesehatan tajuk tanaman.
* **Norman, K., et al. (2019).** *"Spatial distribution and infestation dynamics of Setothosea asigna and Oryctes rhinoceros in tropical oil palm estates."* **Journal of Oil Palm Research**, 31(3), 412–424.
  * *Relevansi:* Pola sebaran spasial dan dinamika infestasi hama ulat api (*Setothosea asigna*) dan kumbang tanduk (*Oryctes rhinoceros*) untuk pemodelan prediksi kecepatan penyebaran hama pada modul EWS.
* **Idris, A. S., et al. (2020).** *"Management of Ganoderma in oil palm: Status and challenges."* **Oil Palm Bulletin**, 80, 1–15.
  * *Relevansi:* Praktik manajemen dan pentingnya sistem peringatan dini (*Early Warning System*) untuk isolasi pohon sakit sebelum menular ke blok tanaman sekitarnya.
