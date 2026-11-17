# Menjalankan proyek TBS dari folder ini

Untuk melanjutkan pekerjaan di Codex Cloud saat laptop mati, baca
[CLOUD_HANDOFF.md](CLOUD_HANDOFF.md). Konteks proyek dan batas klaim pengujian
ada di sana. Setup CPU Linux tersedia melalui `bash scripts/setup_cloud.sh`.
Setup tersebut belum dijalankan di Cloud.

Input foto dengan biometrik merupakan arah pengembangan terbaru. `main.py`
yang ada saat ini masih prototipe video; dukungan foto belum diimplementasikan.
Dataset, video, bobot, dan environment lokal tidak masuk Git. Tugas Cloud yang
memerlukan inferensi nyata membutuhkan akses terpisah ke aset tersebut.

Environment ada di `.venv`, sedangkan kode ada di subfolder `sawit_biometrik`.
Perintah PowerShell berikut dijalankan dari folder yang berisi README ini.
Aktivasi environment dan perubahan execution policy tidak diperlukan.

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\sawit_biometrik\requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s .\sawit_biometrik -p test_pipeline.py -v
Set-Location .\sawit_biometrik
..\.venv\Scripts\python.exe main.py --weights best.pt --source video.mp4 --block BLOK-A1
..\.venv\Scripts\python.exe evaluate.py --make-template
# Isi output/ground_truth.csv secara manual sebelum evaluasi.
..\.venv\Scripts\python.exe evaluate.py
```

Letakkan bobot custom TBS `best.pt` dan video `video.mp4` di subfolder yang
berisi `main.py`, atau gunakan path absolut pada argumen. Bobot deteksi umum
tidak dapat menggantikan model TBS untuk pelaporan akurasi kematangan.
Ekstraktor ResNet18 membutuhkan unduhan bobot saat pertama dipakai.

Uji regresi menggunakan data sintetis dan mock, sehingga kelulusannya tidak
mengukur performa biometrik TBS. Evaluasi FAR/FRR memerlukan minimal dua TBS
berbeda serta satu TBS yang muncul pada lebih dari satu track. Identifikasi
saat ini memakai galeri semua identitas berlabel dan probe dapat berasal dari
track yang sama; ini evaluasi closed-set, bukan pengujian open-set.
