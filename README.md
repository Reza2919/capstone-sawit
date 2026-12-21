# Menjalankan proyek TBS dari folder ini

Permintaan kematangan terbaru: hanya `matang`, `belum matang`, `terlalu matang`.
Sender mengubah nama kelas model yang tersedia ke tiga nama tersebut; nilai
UNKNOWN/kosong ditolak untuk ditinjau, bukan dipaksa menjadi salah satu kelas.
Gunakan batch yang sudah memiliki prediksi, bukan batch historis berisi UNKNOWN.
Folder `sawit_biometrik/output_web_demo_to_100_20261217/three_ripeness_categories`
berisi 89 data berprediksi, 11 menunggu review, serta bukti 77 data yang berhasil
diperbarui ke API. Dua belas data berprediksi lainnya masih menunggu mapping.
Pengujian respons mengonfirmasi 77 kelas dan gambar sesuai; dashboard belum
diperiksa langsung untuk pembaruan ini. Prediksi ini bukan ground truth baru.

Kontrak registrasi Rafael diperbarui 17 Desember 2026: gunakan `kirim_rafael.py`.
Payload hanya `mode: REGISTRATION`, `local_id`, `image_base64`, dan `ripeness`.
Koordinat berasal dari modul Rombon; fingerprint tetap ada pada referensi lokal.
Script memakai dua registrasi foto pengguna dan sepuluh crop demo yang sudah
tersimpan. `TBS_003–TBS_012` tetap data demo internet, bukan data uji lapangan.
Batch foto web tambahan `TBS_013–TBS_032` tersedia pada
`sawit_biometrik/output_web_demo_20261217`: 20 crop dari 9 foto sumber.
Gunakan `--batch sawit_biometrik/output_web_demo_20261217/registration_records.json`
untuk menyiapkan/mengirim hanya batch tersebut; `--photos` opsional jika gambar
berada di luar folder `cropped_photos` di sebelah JSON batch.
Prediksi kematangan, sumber, preview dan bukti pemeriksaan tersedia di folder itu.
Batch baru belum dikirim ke API dan tidak otomatis ditambahkan ke galeri biometrik.
Paket gabungan 100 gambar tersedia di
`sawit_biometrik/output_web_demo_to_100_20261217/paket_100_foto`:
2 foto pengguna dan 98 crop demo internet. Tambahan terakhir ialah
`TBS_033–TBS_100` (68 crop dari 34 foto sumber, sebagian sumber lama dengan
tandan berbeda yang belum dipakai). Jumlah ini bukan 100 identitas tandan
fisik terverifikasi. Sebagian crop kecil atau tertutup pelepah; lihat preview
dan `VERIFICATION.json`. Tidak ada augmentasi untuk menggandakan jumlah gambar.
Gunakan `--batch` ke `registration_records.json` pada paket gabungan untuk
menyiapkan/mengirim 100 gambar. JSON siap kirim ada di `api_ready/registration.json`.
Pada saat paket dibuat, 88 gambar tambahan belum dikirim dan galeri fingerprint
tidak ditambah otomatis. Riwayat pengiriman 12 ID sebelumnya tetap berlaku.
Ekspor lama yang memuat fingerprint adalah artefak historis, bukan payload
registrasi minimal yang diminta Rafael sekarang.

Dari PowerShell pada folder proyek, siapkan JSON tanpa mengirim:

```powershell
.\.venv-handoff-check\Scripts\python.exe .\kirim_rafael.py --output .\sawit_biometrik\output_rafael_baru
```

Untuk mengirim, gunakan folder output baru dan endpoint Rafael yang sedang aktif:

```powershell
.\.venv-handoff-check\Scripts\python.exe .\kirim_rafael.py --send --url http://172.20.10.4:8000/api/reza --output .\sawit_biometrik\output_rafael_kirim_baru
```

Alamat tersebut adalah alamat terakhir yang diuji, bukan jaminan IP server tetap.
Tanpa `--send`, tidak ada request HTTP. Prediksi kematangan kosong dikirim sebagai
`UNKNOWN`. Respons disimpan per ID, dan pengiriman berhenti pada kegagalan tanpa
retry otomatis. JSON lokal berisi array; HTTP mengirim satu objek per request.

Untuk melanjutkan pekerjaan di Codex Cloud saat laptop mati, baca
[CLOUD_HANDOFF.md](CLOUD_HANDOFF.md). Konteks proyek dan batas klaim pengujian
ada di sana. Setup CPU Linux tersedia melalui `bash scripts/setup_cloud.sh`.
Setup tersebut belum dijalankan di Cloud.

## Capstone lokal (3 Desember 2026)

Pendaftaran foto crop satu tandan dan pencocokan video sudah tersedia.
Metode tetap fingerprint hybrid ResNet18 + handcrafted. Pengujian eksternal
Haqi/Rafael ditunda; kode ini tidak mengirim data ke jaringan.

Dari terminal PowerShell di folder capstone, jalankan:

```powershell
.\.venv\Scripts\python.exe sawit_biometrik/capstone_local.py --photos sawit_biometrik/foto_pendaftaran --identities sawit_biometrik/foto_pendaftaran/identities.json --video sawit_biometrik/tbsnew.mp4 --weights sawit_biometrik/best.pt --out sawit_biometrik/output_percobaan_baru --device cpu
```

Folder output wajib baru. Jika sudah ada, gunakan nama lain. Alternatif launcher
PowerShell dengan output otomatis bertanggal: `& .\scripts\run_capstone.ps1`.
Tidak perlu mengubah execution policy; jika launcher diblokir, pakai perintah Python.

Setiap file foto merupakan crop satu tandan fisik yang dikonfirmasi manusia.
File identities.json berisi objek pemetaan nama file ke ID, contohnya
`{"TBS1.jpeg":"TBS_001","TBS2.jpeg":"TBS_002"}`. Semua nama foto harus tercakup.
Tanpa --identities, nama file tanpa ekstensi menjadi ID. Dua foto dari tandan
yang sama tidak boleh diperlakukan sebagai dua identitas berbeda. Enrollment
saat ini satu referensi foto per ID; bukan penggabungan multi-angle otomatis.
Prediksi kematangan foto otomatis hanya jika tepat satu deteksi, selain itu null.
Confidence bukan akurasi. ROI enrollment adalah crop manual + inset, bukan
klaim deteksi otomatis atau ROI fisik. Semua kematangan belum terverifikasi.

Untuk video berikutnya gunakan passport yang sama, jangan daftarkan ulang:

```powershell
.\.venv\Scripts\python.exe sawit_biometrik/capstone_local.py --reference sawit_biometrik/output_percobaan_baru/photo_reference.json --video PATH_VIDEO_BARU --weights sawit_biometrik/best.pt --out sawit_biometrik/output_video_berikutnya --device cpu
```

Hasil utama: `laporan.html`, `photo_reference.json`, `video/hasil_render.mp4`,
`video/fingerprints.npz`, `video/video_photo_matches.json`,
`video/processing_summary.json`, `run_status.json`, dan `paket_lokal.zip`.
Status COMPLETE_LOCAL hanya setelah semua frame output berhasil didekode dan
JSON ekspor dibuat. FAILED menyimpan pesan kesalahan; hasil parsial jangan
dipakai sebagai run selesai. Video mp4v dapat dibuka lewat VLC/Media Player
jika browser tidak mendukung codec. Audio sumber tidak disalin ke output.

Passport lokal disimpan di photo_reference.json. JSON database paspor video
legacy kosong pada mode referensi karena tidak membuat identitas baru. UNKNOWN
berarti tidak memenuhi threshold, bukan kepastian objek bukan TBS. Kandidat
juga belum identitas terverifikasi. Ringkasan per-track memakai agregasi vektor;
HUD dan ekspor sampled frame memakai pencocokan per observasi dan dapat berbeda.

GPS/kanopi null dan asal blok BELUM_DIISI. Nilai hilang tidak diganti koordinat
contoh. Integrasi database/API, ukuran fisik ROI, akurasi lapangan dan deployment
drone belum divalidasi. Dua foto dan video sesi sama adalah uji pengembangan.
Paket ekspor lokal menggunakan format usulan Rafael dan status belum terverifikasi.
Tidak ada klaim kompatibilitas importer eksternal sebelum pengujian bersama.

Tes kode:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s sawit_biometrik -p "test_*.py" -v
```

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

## Pencocokan foto atau frame ke passport yang sudah terdaftar

Untuk input foto/folder tanpa ByteTrack:

```powershell
.\.venv\Scripts\python.exe sawit_biometrik/main.py --source PATH_FOTO_ATAU_FOLDER --weights sawit_biometrik/best.pt --photo-reference PATH_PHOTO_REFERENCE_JSON --out-dir sawit_biometrik/output_query_baru
```

Gunakan foto adegan asli untuk deteksi otomatis. Crop close-up yang memenuhi
foto dapat ditolak filter luas default; enrollment crop manual adalah mode
berbeda. Jangan menurunkan filter hanya untuk memaksa kecocokan.
photo_observations.json memisahkan candidate_local_id dari bio_uid final yang
masih null; unknown tidak otomatis didaftarkan. Skor terbaik yang ditolak tetap
tersimpan untuk review. Referensi tidak diubah. Output anotasi ada di photo_renders.

Diagnosis 3 Desember: pada frame 2370 tbsnew, deteksi langsung menemukan kandidat
TBS_002 (cosine 0.8044), tetapi replay ByteTrack tidak meneruskan kotak kiri itu.
Artinya ketiadaan TBS_002 pada hasil video terdahulu bukan bukti bahwa fingerprint
selalu tidak cocok. Hasil foto-query di output_photo_query_20261203/hasil_foto.html;
detail diagnosis di diagnostics_passport_20261203. Ini data pengembangan satu
sesi; bukan evaluasi final. Jalur tracking video tetap tersedia dan belum
menjamin pengenalan kedua tandan secara konsisten.

## Evaluasi akurasi berlabel

Setiap run capstone_local baru otomatis membuat review/review.html dan
labels_template.json. Tidak ada label prediksi yang disalin menjadi kunci jawaban.
review.html dapat dibuka offline untuk mengisi identitas, objek bukan TBS,
kematangan opsional, nama pemeriksa, dan tanda sudah ditinjau. Simpan JSON hasil
review lalu jalankan dari folder capstone:

```powershell
.\.venv\Scripts\python.exe sawit_biometrik/evaluate_reviewed.py --npz RUN/video/fingerprints.npz --reference RUN/photo_reference.json --labels PATH_labels_reviewed.json --out RUN/evaluasi_reviewed.json
```

Ganti RUN dan PATH dengan lokasi sebenarnya. Output baru diperlukan agar bukti
lama tidak ditimpa. Label terikat hash log dan referensi; label dari run lain
akan ditolak. Jika ada sampel belum ditinjau/tidak yakin, status NEEDS_REVIEW
menghasilkan metrics=null, bukan angka akurasi buatan. Label kematangan kosong
tidak menghalangi evaluasi identitas; akurasi kematangan tetap null sampai tersedia.

Laporan memisahkan Rank-1 pada tandan terdaftar, identifikasi benar setelah
threshold, unknown TBS, dan bukan TBS. FAR/FRR adalah perbandingan probe terhadap
galeri; FAR tersebut berbeda dari false-accept rate open-set pada identitas yang
tidak terdaftar. EER menggunakan titik ROC empiris terdekat, sehingga diberi
nama EER_approx; threshold EER bukan threshold yang otomatis disarankan untuk
produksi atau dipilih dari data uji final. Confusion matrix kematangan hanya
mencakup sampel yang punya grade dan pemeriksa yang dicatat.

Semua metrik ini bersyarat pada observasi yang berhasil dideteksi, dilacak, dan
dicatat; bukan akurasi end-to-end. Tandan yang gagal dideteksi/tracking tidak masuk
denominator. Dua identitas, sampel video berkorelasi, dan sesi pengambilan sama
belum membuktikan generalisasi lapangan. Klaim verifikasi perangkat lunak hanya
memeriksa kelengkapan label; tidak mengesahkan kompetensi/kebenaran pemeriksanya.

Per 3 Desember 2026, pengguna menyatakan belum ada catatan/pemeriksa lapangan.
Status aktual tetap NEEDS_REVIEW; akurasi identitas dan kematangan belum tersedia.
Tes sintetis memeriksa rumus/kasus gagal, bukan pengganti pengujian data nyata.

## Retensi deteksi yang belum menjadi track

capstone_local.py sekarang mengaktifkan retain_untracked. Satu inferensi detektor
per frame diteruskan ke ByteTrack, sambil menyimpan deteksi yang belum dikonfirmasi
tracker. Parameter YOLO, ByteTrack, filter geometri dan threshold cosine tetap.
Jalur main.py biasa tetap dapat memakai perilaku lama; tambahkan
--retain-untracked untuk mode video + referensi passport.

Deteksi belum dikonfirmasi ditandai UNTRACKED CANDIDATE pada video, tidak diberi
track ID palsu, dan tidak didaftarkan menjadi passport baru. Sampel disimpan di
video/untracked_observations.json, terpisah dari fingerprints.npz ber-track.
Paket lokal menyertakan sidecar tersebut untuk review, bukan memasukkannya ke
riwayat terverifikasi. Detector false positive juga dapat tersimpan di sidecar;
retensi ini memperbaiki observabilitas, tidak membuktikan akurasi meningkat.

Status NEEDS_REVIEW tetap berlaku karena tidak ada pemeriksa/ground truth.
Reviewer harus mempertimbangkan observasi untracked secara terpisah; evaluator
sampled tracked tidak diam-diam menggabungkannya ke denominator. Impor ke backend
akan perlu kesepakatan status PENDING_TRACK, candidate_local_id dan verified=false.

## Paket setelah identitas direview pengguna

Label identitas run output_capstone_tracking_20261203 sudah dikonfirmasi Reza
melalui chat: track 1/13 TBS_001, track 3/4 bukan TBS, observasi pending 1 TBS_001,
2/3 bukan TBS, 4 TBS_002. Ini review pengguna atas data pengembangan satu sesi;
bukan verifikasi kematangan, bukan track stabil untuk observasi pending.

Finalisasi dapat dihitung ulang tanpa menjalankan inferensi/training lagi:

```powershell
.\.venv\Scripts\python.exe sawit_biometrik/finalize_local.py --run sawit_biometrik/output_capstone_tracking_20261203 --tracked-labels sawit_biometrik/output_capstone_tracking_20261203/reviewed_identity_20261203/labels_reviewed.json --pending-labels sawit_biometrik/output_capstone_tracking_20261203/reviewed_pending_20261203/labels_reviewed.json --out sawit_biometrik/output_handoff_baru
```

Output harus baru. Finalizer menolak label salah sumber, label belum ditinjau,
dan prediksi pending yang tidak cocok dengan referensi/threshold. Laporan,
JSON ekspor, label dan hasil evaluasi masuk paket_handoff.zip. verified prediksi
tidak diubah menjadi true hanya karena label identitas pengguna tersedia.

Hasil aktual: 134 sampel direview; dari 117 sampel tandan terdaftar, 109 diterima
benar (93,16%), 8 ditolak; 17 bukan TBS ditolak matching. Ini bukan akurasi
end-to-end: banyak deteksi yang hilang tidak masuk denominator. TBS_002 hanya
satu sampel positif; performa kematangan dan lintas sesi belum tersedia. Koneksi
Haqi/Rafael tetap ditunda. Jangan mengubah threshold memakai hasil ini untuk
mengklaim kinerja test independen.

## Konsistensi kematangan dan audit operasional

Ekspor otomatis menyertakan ripeness_consistency.json. Foto/video yang memberi
kelas berbeda ditandai REVIEW_REQUIRED_CONFLICT; konsisten tetap belum verified.
Hitungan video pada sidecar ini hanya kandidat ber-track yang diterima, tidak
mencampurkan observasi PENDING_TRACK. Data historis prediksi tidak diganti dengan
kelas mayoritas atau label foto. Akurasi kematangan menunggu label pemeriksa.

Audit run CPU tersimpan: 2770 frame / 128,40 detik, sekitar 21,57 FPS pada fase
pemrosesan; belum mengimbangi sumber 30 FPS. Pengukuran ini bukan benchmark ulang,
tidak termasuk pemuatan model/enrollment/verifikasi setelah pemrosesan, dan bukan
throughput drone. MOTA/IDF1 tidak diisi karena belum ada lintasan ground truth
per-frame. Dua ID track pada objek yang sama tidak otomatis merupakan ID switch.

## Titik masuk rilis lokal dan profil performa (3 Desember 2026)

Hasil yang telah diperiksa: sawit_biometrik/output_release_local_20261203/MULAI_DI_SINI.html.
Paket data CPU beserta review pengguna: paket_serah_lokal.zip di folder tersebut.
Ini rilis fungsi lokal dengan keterbatasan, bukan pengesahan akurasi lapangan.

29 tes kode lolos pada environment CPU dan GPU; GPU pip check juga lolos.
Satu run penuh per profil pada video sama: CPU default 21,57 FPS; CPU 4 threads
22,64 FPS; GPU RTX3050 45,37 FPS. Seluruh video output 2770 frame didekode ulang.
Waktu hanya fase pemrosesan, bukan benchmark berulang, latensi live camera atau
throughput komputer drone. Semua versi runtime dan perbandingan tersimpan pada
artefak performance_profiles.json dan run_status.json masing-masing run.

CPU 4 threads menghasilkan semua array NPZ dan JSON pending persis sama dengan
baseline yang direview. Label dipakai ulang setelah pemeriksaan sumber dan hasil
persis sama, dengan provenance transfer tersimpan. GPU menghasilkan 131 sampel
ber-track, bukan 130; skor review CPU tidak dipindahkan ke GPU. Default CPU tetap
tersedia. Pengaturan threads opsional, tidak memodifikasi bobot/filter/threshold.

```powershell
& .\scripts\run_capstone.ps1 -Device cpu -CpuThreads 4
& .\scripts\run_capstone.ps1 -Device cuda
```

Launcher memilih .venv untuk CPU, .venv-gpu untuk CUDA. Jika environment atau CUDA
tidak tersedia, proses memberi pesan gagal, bukan mengarang inferensi.
Untuk passport yang sudah ada, sertakan -Reference PATH_photo_reference.json.
Foto dan video default launcher adalah data pengembangan lokal, bukan data uji
baru. Tetap gunakan label baru yang sesuai ketika data sumber atau observasi berubah.

Belum tersedia: ground truth kematangan, uji sesi independen dan tandan tidak
terdaftar, lintasan objek lengkap untuk MOTA/IDF1, serta pengujian Haqi/Rafael.
Jangan memperluas klaim 93,16% pada sampel review menjadi akurasi keseluruhan.

## Peninjauan kotak tracking dari video lama

Halaman lokal output_tracking_boxes_20261203/review_kotak.html berisi lima frame
2368?2372 dan dua target yang identitasnya dikonfirmasi pengguna. Kotak awal
merupakan draf manual asisten, bukan ground truth dari detektor; seluruh reviewed
masih false. Pengguna memilih ID, memperbaiki kotak dengan drag, memeriksa
visibilitas dan menandai setiap frame setelah ditinjau. Unduh
tracking_boxes_reviewed.json. Jangan menandai selesai jika batas objek tidak yakin.

```powershell
.\.venv\Scripts\python.exe sawit_biometrik/evaluate_target_tracking.py --predictions sawit_biometrik/output_tracking_boxes_20261203/predictions.json --truth PATH_tracking_boxes_reviewed.json --out sawit_biometrik/output_tracking_boxes_20261203/evaluation_reviewed.json
```

Tanpa review, metrics=null dan status NEEDS_BOX_REVIEW. Evaluasi hanya coverage
track untuk dua target dan perubahan ID pada sampel frame yang sangat pendek;
bukan MOTA/IDF1 seluruh adegan, bukan konsistensi jangka panjang. Objek lain belum
dianotasi menyeluruh. Prediksi memakai replay ByteTrack CPU yang sudah disimpan,
bukan hasil menyesuaikan detektor pada kotak ground truth. Data pengembangan
satu sesi tetap tidak menjadi uji lapangan independen.


## Kandidat fitur v2 (pengembangan lokal)

Baseline tetap memakai `legacy_resize224` dan skema `tbs-resnet18-hybrid-v1`.
Opsi `resnet_default` memakai transform bawaan bobot ResNet18 pada foto dan query,
dengan skema terpisah `tbs-resnet18-hybrid-v2-default-transform`. Referensi harus
didaftarkan ulang dari foto asli; pencampuran skema log/referensi ditolak.
Ini perubahan preprocessing capstone, bukan penggantian metode menjadi embedding YOLO untuk TA.

Jalankan kandidat Windows dari root proyek:

```powershell
.\scripts\run_candidate_v2.ps1 -Device cuda
```

Gunakan `-Weights`, `-Video`, `-Photos`, `-Identities` atau `-Reference` untuk path lain.
Bobot dan data tetap lokal dan tidak ikut Git. Referensi `-Reference` harus v2.
Launcher ini memakai konfigurasi tracker kandidat terpisah dan crop dari deteksi
aktual, sambil mempertahankan ID ByteTrack; baseline `run_capstone.ps1` tidak berubah.
Output baru dibuat setiap run. Model satu kelas TBS tidak menyediakan kematangan:
video diekspor dengan `ripeness: null`, seluruh kandidat tetap `verified: false`.

Eksperimen tracker pada deteksi yang sama menaikkan kecocokan target dari 5/10
menjadi 7/10 kemunculan pada lima frame berlabel, tetapi salah track pada delapan
frame pengembangan naik dari 2 menjadi 3. Uji preprocessing awal menerima benar
5/6 crop positif dibanding 3/6 untuk resize lama; dua crop negatif ditolak oleh
keduanya. Angka ini berasal dari video pengembangan yang juga digunakan dalam
pelatihan, bukan uji independen atau akurasi keseluruhan sistem. TBS_002 masih
belum lolos pencocokan secara andal. GPS/kanopi dan pengujian backend rekan tim
belum tersedia. Jangan menganggap profil kandidat sebagai model produksi yang
sudah tervalidasi.


### Prediksi kematangan dengan model pendamping

```powershell
.\scripts\run_candidate_v2.ps1 -Device cuda -RipenessWeights .\sawit_biometrik\best.pt
```

Detektor kandidat satu kelas tetap menentukan lokasi TBS. Bobot tiga kelas lama
memprediksi kematangan pada frame asli. Prediksi hanya dipasangkan bila tepat satu
kotak model kematangan cocok dengan tepat satu target pada IoU minimal 0,50.
Ketidakcocokan atau ambiguitas tetap `UNKNOWN` pada HUD dan `null` pada payload.
File `video/ripeness_observations.json` menyimpan kelas, confidence, IoU asosiasi,
dan `verified: false`. Confidence model bukan hasil verifikasi lapangan.
`MENTAH` merupakan alias teknis kelas model `kurang masak`; `MATANG` dari `masak`,
`OVERRIPE` dari `terlalu masak`. Akurasi kematangan belum dihitung karena tidak ada
label lapangan. Jangan menyimpulkan kematangan sebenarnya dari warna/grade model.


### Tampilan video dekat objek dan panel samping

Video memakai kanvas 1920x1080. Default `overlay` menempatkan kartu ringkas
identitas/kematangan/skor dekat objek, menghindari kartu lain, dan menggunakan
garis penghubung ketika digeser. Detail diagnostik AR/kontur/tekstur tidak ditampilkan pada layout utama.
Pilihan `--hud-layout sidebar` atau launcher `-HudLayout sidebar` mempertahankan
gambar utuh di kiri dan seluruh detail pada panel kanan. Gambar sumber
tidak dipotong. Core ROI tetap dipakai untuk fitur, tetapi tidak digambar agar
objek lebih mudah dilihat. Perubahan ini hanya presentasi.

Setiap run video menyimpan `video/display_observations.json`. Layout dapat dirender
ulang tanpa model atau ekstraksi fitur menggunakan utilitas opsional H.264:

```powershell
.\.venv-gpu\Scripts\python.exe sawit_biometrik\render_dashboard.py --source sawit_biometrik\tbsnew.mp4 --observations PATH_RUN\video\display_observations.json --output hasil_dashboard_h264.mp4 --layout overlay
```

Utilitas memerlukan `imageio-ffmpeg` selain OpenCV/NumPy; tersedia pada environment
GPU lokal. Output harus file baru. Hash video sumber dan urutan frame diperiksa
agar informasi dari rekaman lain tidak ditempel ke video yang salah.


## Batas pekerjaan terbaru

Tidak ada penambahan fitur di luar scope proposal yang disepakati. Eksperimen
sebelumnya tetap disimpan sebagai bukti pengembangan, bukan otomatis fitur wajib.
File `proposal new.pdf` yang diberikan memuat metode TA YOLO26 `.embed()` pada
halaman PDF 2 dan 6. Implementasi ResNet18 hybrid saat ini adalah prototipe yang
berbeda; belum boleh dinyatakan sesuai metode TA. Pengguna sudah memastikan acuan aktif adalah proposal capstone tim yang berbeda.
Dokumen tim tersebut perlu tersedia sebelum penilaian kesesuaian atau perubahan metode. Tampilan utama sekarang
cukup track/passport, prediksi kematangan yang tersedia, dan skor identitas.
