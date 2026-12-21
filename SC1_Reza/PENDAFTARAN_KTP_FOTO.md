# Pendaftaran KTP foto dan percobaan video

Foto TBS1.jpeg dan TBS2.jpeg dikonfirmasi pengguna sebagai dua tandan berbeda,
diambil dengan drone saat merekam tbsnew.mp4. Ini uji pengembangan dari sesi
pengambilan sama, bukan evaluasi final independen.

## Pendaftaran eksplisit

Jalankan dari folder sawit_biometrik menggunakan Python environment proyek:

```powershell
..\.venv\Scripts\python.exe enroll_photos.py --source output_ktp_foto_20261119/enrollment_inputs --output output_ktp_foto_20261119/photo_reference.json
..\.venv\Scripts\python.exe main.py --weights best.pt --source tbsnew.mp4 --photo-reference output_ktp_foto_20261119/photo_reference.json --out-dir output_ktp_foto_20261119/video
```

Referensi yang sudah ada sengaja tidak ditimpa. Gunakan referensi yang sudah
dibuat untuk menjalankan video selanjutnya dan pilih output video baru.
Nama file input menentukan ID yang dikonfirmasi manusia: salinan TBS1.jpeg
bernama TBS_001.jpeg, TBS2.jpeg bernama TBS_002.jpeg. Foto asli tetap utuh.

Mode enrollment ini khusus foto crop satu tandan per file, bukan foto seluruh
kebun. ROI diambil dari batas foto dengan inset 5%; ini ROI manual yang masih
mengandung latar/serabut, bukan anotasi botani atau deteksi YOLO terverifikasi.
Grade foto tidak diisi dari dugaan visual. Identitas tetap perlu benar menurut
pengamatan lapangan. Database mencatat schema, parameter fitur, hash foto,
ROI dan fingerprint. Referensi hanya kompatibel dengan konfigurasi ekstraksi
yang sama; jangan mengubah skala/bobot fitur antara pendaftaran dan pengujian.

## Arti keluaran video

HUD KTP CANDIDATE menampilkan hasil nearest-reference per observasi pada
threshold cosine default 0.80. UNKNOWN berarti tidak mencapai threshold.
Skor cosine adalah kemiripan fitur, bukan probabilitas atau akurasi.
Video tidak menambahkan tandan baru ke referensi. video_photo_matches.json
merangkum kandidat per track dari rata-rata vektor ternormalisasi; hasil ini
bisa berbeda dari HUD per frame. fingerprints.npz mencatat kandidat per frame.
Database paspor video lama pada mode ini kosong karena tidak membuat paspor
otomatis; KTP permanen tersimpan pada photo_reference.json.

Deteksi daun masih dapat cocok ke salah satu referensi; kandidat bukan identitas
terverifikasi. Dua foto dan video satu sesi belum mengukur generalisasi.
Isi label track independen sebelum memakai evaluate_photo_video.py. Jangan
menggunakan hasil kandidat sebagai ground truth. Semua data foto dan output
ini berada di folder lokal yang diabaikan Git.

## Hasil nyata 19 November 2026

Dua referensi berhasil diekstraksi dari foto asli. Pipeline CPU selesai exit 0;
seluruh 2770 frame output berhasil didekode. Dari 130 sampel yang dicatat tiap
5 frame, 108 memiliki kandidat TBS_001 dan 22 UNKNOWN. Tidak ada sampel tercatat
yang diterima sebagai TBS_002. Ini distribusi prediksi, bukan akurasi.

Agregasi per track: track 1 dan 13 kandidat TBS_001 (cosine 0.8753 dan 0.8724).
Track 15 kandidat TBS_001 dengan hanya satu observasi fitur (bukti sangat terbatas).
Track 3, 4, 5 UNKNOWN, skor terbaik ke TBS_002 sekitar 0.68-0.69, di bawah 0.80.
Track 12 tidak menghasilkan fitur valid setelah filter. Tidak ada threshold
yang diturunkan agar TBS_002 terlihat cocok. Belum ada ground truth track yang
terverifikasi; gagal mendeteksi tandan dan gagal mencocokkan harus dibedakan.

Validasi kode: 11 tes regresi existing dan 1 tes enrollment baru lulus.
Pratinjau HUD dan seluruh video hasil diperiksa melalui decoding. Tidak ada
training ulang, perubahan model, atau perubahan filter geometri pada run ini.
