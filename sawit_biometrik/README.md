# Identifikasi Biometrik TBS Sawit (Virtual RFID & Paspor Digital)

Pipeline: YOLO26 → ByteTrack → filter geometri → dual-box → fingerprint hybrid
`[AR, D_fruitlet, GLCM, ResNet18-512D]` → cosine matching → paspor digital (JSON) + video HUD.

## Struktur
| File | Fungsi |
|---|---|
| `config.py` | Semua parameter (conf, iou, threshold, filter, bobot fitur) |
| `geometry.py` | Filter AR/area, inset, inner core ROI |
| `fingerprint.py` | AR, D_fruitlet, GLCM, ResNet18 embedding |
| `registry.py` | Registry paspor, cosine matching, export JSON |
| `hud.py` | Overlay kartu HUD 3 baris + crosshair |
| `main.py` | Pipeline utama |
| `evaluate.py` | FAR/FRR/EER/ROC, identifikasi, confusion matrix |

## Setup (VS Code terminal)
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
```
Untuk GPU NVIDIA, pasang PyTorch CUDA dari pytorch.org dulu, baru `pip install -r requirements.txt`.
Device otomatis: CUDA jika ada, kalau tidak CPU.

## Menjalankan
```bash
python main.py --weights best.pt --source video.mp4 --block BLOK-A1
```
Output di `output/`: `hasil_render.mp4`, `database_paspor_dan_kematangan_tbs.json`, `fingerprints.npz`.

## Evaluasi
```bash
python evaluate.py --make-template     # buat output/ground_truth.csv
```
Isi `ground_truth.csv` (nonton video hasil render, lihat `[TRK #X]`):
- `true_tbs_id`: identitas FISIK tandan (mis. `TBS_A`). Beberapa track yang ternyata tandan yang sama diberi ID yang sama. Ini yang dipakai untuk menguji re-identification.
- `true_grade`: `MENTAH` / `MATANG` / `OVERRIPE`.
- `frame_start` / `frame_end` (opsional): kalau satu track ID melompat ke tandan lain di tengah video.

```bash
python evaluate.py
```
Hasil di `output/eval/`: `far_frr_summary.csv`, `threshold_sweep.csv`, `identification.csv`,
`confusion_matrix_grade.csv/.png`, `score_distribution.png`, `far_frr_curve.png`, `roc_curve.png`.

## Catatan penting
- **Skala fitur**: vektor hybrid mentah `[AR, D, GLCM, emb]` akan didominasi D dan GLCM (nilainya puluhan vs embedding bernorma 1). Di sini fitur handcrafted diskalakan (`*_scale`, `hand_weight` di `config.py`) lalu seluruh vektor di-L2-normalize. Vektor mentah tetap disimpan di `fingerprints.npz` (key `raw`) untuk ablation study.
- **Genuine pairs** default hanya dari track berbeda (menguji re-ID sungguhan). Pasangan dari track yang sama terlalu mudah dan membuat FRR tampak terlalu bagus.
- Threshold dan bobot sebaiknya dipilih dari data validasi, bukan data uji.

## Input foto

Dari root repo, gunakan bobot YOLO lokal dan pilih file foto atau folder lewat `--source`.

```bash
python sawit_biometrik/main.py --weights /path/best.pt --source /path/foto.jpg --out-dir output/foto
python sawit_biometrik/main.py --weights /path/best.pt --source /path/folder-foto --out-dir output/folder
python sawit_biometrik/main.py --weights /path/best.pt --source /path/video.mp4 --out-dir output/video
```

Folder dibaca satu tingkat dalam urutan nama file. Ekstensi yang didukung
meliputi JPG, JPEG, PNG, BMP, WEBP, TIF dan TIFF. Foto rusak dicatat dengan
status `decode_error` jika ada foto lain yang bisa diproses. Folder kosong
atau input yang seluruhnya gagal dibaca menghasilkan error.

Mode foto menyimpan `photo_observations.json` di folder output. Untuk setiap
foto yang terbaca, `annotated_image` berisi path relatif ke PNG di
`photo_renders/<run_id>/`. PNG menampilkan kotak deteksi yang lolos ekstraksi,
outer/core RoI, grade dan confidence. Foto tanpa observasi tetap punya PNG.
Foto dengan status `decode_error` memiliki `annotated_image: null`.
Jika folder output digunakan lagi, JSON menunjuk ke hasil run terbaru.

JSON versi 1
memuat nama bobot, blok asal, nama dan ukuran foto, serta observasi dengan
grade, confidence, kotak deteksi dan dual RoI dalam piksel. Setiap observasi
berisi 515 nilai fitur mentah (AR, jumlah kontur, kontras GLCM, embedding)
dan 515 nilai vektor matching (embedding, tiga fitur terukur dan dibobot).
Ukuran RoI fisik, jarak terukur, dan lokasi bernilai `null` sampai tersedia
pengukuran yang sesuai.

Setiap deteksi yang lolos filter dan ekstraksi mendapat ID observasi. Tanpa
ByteTrack, cosine similarity dan `--threshold` menentukan apakah observasi
menggunakan ulang ID sementara dari foto sebelumnya atau mendapat ID baru.
Satu ID sementara dapat dipakai sekali per foto. ID berlaku selama satu run.
Kolom `bio_uid` bernilai `null` hingga modul identitas menetapkan ID persisten.
Evaluasi re-identifikasi lintas sudut membutuhkan label ID tandan fisik yang
sudah diverifikasi. Mode video tetap memakai ByteTrack dan menghasilkan MP4,
JSON paspor, serta NPZ untuk evaluasi.
