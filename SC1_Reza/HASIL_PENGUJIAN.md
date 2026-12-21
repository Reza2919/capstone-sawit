# Hasil pengujian proyek TBS

Tanggal: 15 November 2026 (Asia/Jakarta).

## Input yang tersedia

Pemeriksaan folder proyek (di luar .venv) menemukan kode Python, README,
dan requirements. Bobot model TBS (.pt/.onnx), video uji, ground truth CSV,
dan fingerprint hasil pipeline belum tersedia saat pemeriksaan.

## Environment dan pengujian yang benar-benar dijalankan

- Memakai .venv yang sudah ada: Python 3.11.9; sebelumnya hanya pip/setuptools.
- Instalasi requirements berhasil, termasuk tambahan lap 0.5.14 untuk ByteTrack.
- pip check: No broken requirements found.
- Impor ultralytics, cv2, torch, torchvision, skimage, sklearn: IMPORT_OK.
- PyTorch 2.15.0+cpu: CUDA False, runtime CUDA None.
- nvidia-smi: RTX 3050 Laptop GPU, 4096 MiB, driver 566.07.
  GPU terdeteksi sistem, tetapi environment ini berjalan pada CPU.
- Tujuh uji regresi sintetis/mock: semua OK, 0.043 detik pada pengulangan terakhir.
  Satu percobaan awal gagal karena file NPZ dalam tes belum ditutup;
  setelah diperbaiki, seluruh tes lolos.
- Perintah main.py --weights best.pt --source video.mp4 --block BLOK-A1:
  exit 1, Bobot model tidak ditemukan.
- Perintah evaluate.py: exit 2, output/fingerprints.npz tidak ditemukan.

## Perbaikan

- Validasi file bobot dan video sebelum memuat model; validasi log_every.
- Fingerprint memakai salinan frame bersih sehingga HUD objek sebelumnya
  tidak mengubah fitur objek berikutnya.
- Memeriksa writer dan menutup capture/writer melalui finally.
- NPZ kosong tetap ditulis jika tidak ada deteksi, sehingga hasil lama tidak
  dipakai kembali sebagai hasil terbaru; pesan peringatan ditambahkan.
- Argumen threshold/conf/iou bernilai nol tidak lagi diabaikan.
- Evaluasi menangani indeks pasangan kosong, memeriksa input hilang,
  menolak label grade tidak dikenal, dan menutup NPZ setelah dibaca.
- Pembuatan template tidak menimpa ground truth yang sudah ada.
- Deskripsi identifikasi dikoreksi menjadi closed-set: galeri mencakup semua
  identitas berlabel, dan probe dapat berasal dari track yang sama.
- requirements-lock.txt mencatat versi paket hasil instalasi.

## Batas hasil

Belum ada inferensi YOLO/ResNet18 atau tracking ByteTrack dengan data nyata.
Bobot ResNet18 juga belum diuji unduh/muatnya. Video hasil render dan
akurasi biometrik belum dapat diverifikasi. Tes memakai mock untuk model,
ekstraktor dan video I/O; hasilnya hanya menunjukkan perilaku kode yang diuji.
Tidak ada nilai FAR, FRR, EER, AUC, atau akurasi kematangan yang dapat dilaporkan.

## Langkah berikut

Masukkan best.pt hasil training TBS dan video.mp4 ke subfolder sawit_biometrik
(yang berisi main.py). Jalankan perintah pada README.md di folder utama.
Setelah pipeline menghasilkan fingerprints.npz, buat template ground truth,
isi identitas fisik dan grade secara manual, lalu jalankan evaluasi.
Evaluasi default memerlukan minimal dua identitas fisik berbeda dan minimal
satu identitas dengan dua track berbeda. Threshold serta bobot fitur harus
ditetapkan dari validasi terpisah sebelum mengukur performa data uji.

## Pembaruan input video

Video sawit_biometrik/tbsyoutube.mp4 telah ditambahkan dan diperiksa dengan
OpenCV: 3.998.583 byte, resolusi 1024 x 576, 29,96 FPS, 749 frame,
durasi metadata 25 detik. Video dapat dibuka dan frame pertama berhasil dibaca.
Pemeriksaan ini belum memverifikasi decoding seluruh video atau inferensi.
Bobot .pt/.onnx dan ground truth CSV masih belum ditemukan di folder proyek.
Pipeline inferensi masih menunggu bobot model TBS.

## Hasil pipeline nyata setelah bobot tersedia

Pipeline berhasil selesai (exit 0) menggunakan best.pt dan tbsyoutube.mp4
pada CPU. Bobot ResNet18 berhasil diunduh dan dimuat. Ketujuh tes regresi
juga kembali lolos setelah penyesuaian label.

Kelas model: kurang masak, masak, terlalu masak. Alias untuk evaluator:
MENTAH, MATANG, OVERRIPE secara berurutan. MENTAH dalam laporan sistem ini
merupakan alias kelas kurang masak, bukan konfirmasi kondisi fisik tandan.

- Video output: output/hasil_render.mp4; seluruh 749 frame berhasil didekode.
- 1 paspor sistem: VRFID-TBS-0001.
- 11 sampel fingerprint berdimensi 515, seluruh nilai finite.
- Track yang tercatat: 4, 8, 15.
- Frame sampel: 120 sampai 290; sampling setiap 5 frame.
- Prediksi pada sampel: MENTAH 8, MATANG 2, OVERRIPE 1.
- Total vote paspor: MENTAH 41, MATANG 9, OVERRIPE 3.
- Template output/ground_truth.csv dibuat untuk 3 track dan belum diisi.
- Pratinjau output/preview.jpg diperiksa: kotak luar, core ROI, dan HUD terlihat.
- Detail mesin tersimpan di output/run_summary.json.

Percobaan evaluate.py dengan template kosong berhenti karena pasangan
genuine/impostor kosong. Belum ada angka FAR/FRR/EER/AUC atau akurasi valid.
Jumlah paspor bukan jumlah tandan fisik yang sudah diverifikasi. Ketiga track
mungkin objek sama atau berbeda; anotasi manual harus menentukan hal ini.
Hanya sedikit fingerprint tercatat dibanding durasi video, dan prediksi grade
berubah antar observasi. Ini perlu ditinjau melalui video serta ground truth;
keberhasilan eksekusi tidak membuktikan akurasi deteksi atau re-identifikasi.
Metadata BLOK-A1 adalah nilai konfigurasi contoh, bukan asal video terverifikasi.

Isi true_tbs_id dan true_grade berdasarkan pemeriksaan independen pada video.
Jangan menyalin prediksi model sebagai ground truth. Jika semua track merupakan
satu tandan fisik, video ini tidak cukup untuk FAR/EER/AUC karena tidak ada
pasangan impostor. Diperlukan data dengan minimal dua tandan fisik berbeda.

## Pengujian tbsnew.mp4 - 16 November 2026

Pipeline selesai exit 0 pada CPU dengan parameter yang sama. Input 2770 frame, 92.33 detik, 832 x 464. Seluruh 2770 frame output berhasil didekode. Waktu pemrosesan 138.17 detik.

Hasil: 2 paspor sistem, 4 track tercatat, 130 sampel fingerprint; seluruh nilai vektor finite. Detail per track dan prediksi tersimpan di sawit_biometrik/output_tbsnew/run_summary.json. Video ada di output_tbsnew/hasil_render.mp4. Hasil video sebelumnya tetap tersimpan.

Template ground truth baru dibuat di output_tbsnew/ground_truth.csv dan belum diisi. Jumlah paspor dan kelas prediksi belum diverifikasi terhadap identitas fisik atau grade sebenarnya. FAR, FRR, EER, AUC, dan akurasi belum dapat dinilai. Metadata blok masih nilai contoh BLOK-A1.

Pemeriksaan visual preview_820.jpg (sekitar detik 27,33): kotak track 4 tampak mencakup pelepah/daun dan langit, menunjukkan indikasi false positive. HUD dua track juga bertumpuk. Ini bukti keterbatasan hasil deteksi; dua paspor sistem tidak boleh dianggap dua tandan fisik terverifikasi.

## Diagnosis deteksi mentah tbsnew.mp4

Script diagnose_detection.py memeriksa setiap 15 frame, total 185 sampel.
Ditemukan 59 kotak YOLO pada conf 0.30; 47 lolos filter geometri.
Dari kotak yang sudah terdeteksi, 31 memiliki confidence >=0.50, 6 >=0.70.
Ini hitungan kotak, bukan precision atau recall, dan bukan hasil rerun tracking
pada threshold alternatif.

Inspeksi visual raw_810.jpg: daun/pelepah dilabel masak, confidence 0.472,
lolos filter geometri. raw_240.jpg menunjukkan kotak pada tandan, confidence
0.591; raw_2400.jpg juga menunjukkan tandan, confidence 0.365. Grade sebenarnya
belum diverifikasi. Menaikkan confidence ke 0.50 akan membuang kedua contoh
0.472 dan 0.365; belum bisa dianggap perbaikan akurasi.

Langkah berikut: audit dataset dan notebook training, khususnya kesesuaian
anotasi kelas, contoh negatif daun/pelepah, dan pemisahan data validasi/uji.
Gunakan label independen untuk menilai deteksi. Parameter pipeline tidak diubah
berdasarkan sampel video uji ini. Artefak tersimpan di diagnostics_tbsnew/.
