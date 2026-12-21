from pathlib import Path
import json,shutil,hashlib,zipfile
root=Path.cwd(); release=root/'sawit_biometrik/output_handoff_runtime_20261206';bundle=release/'TBS_MODULE'
readme='''MODUL TBS - PAKET RUNTIME CAPSTONE (6 Desember 2026)

ISI DAN BATAS HASIL
Source runtime, bobot detektor, bobot prediksi kematangan, ResNet18,
tracker, dependensi dan contoh media disertakan. Tidak perlu menyalin .venv.
Teruji pada Windows, Python 3.11, CPU. Linux/server Haqi belum diuji.
Instalasi dependensi memerlukan internet; inference sudah diuji dengan
socket/DNS Python diblokir. Tidak ada API/backend baru dalam paket ini.

1. PERSIAPAN
Ekstrak seluruh ZIP. Buka terminal pada folder TBS_MODULE.
Gunakan Python 3.11:
  python setup_cpu.py
  .venv\\Scripts\\python.exe run_module.py --mode check
Setup membuat .venv baru dan menolak menimpa environment lama.
Jika instalasi terputus, lanjutkan instalasi pada environment yang sama:
  .venv\\Scripts\\python.exe -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
  .venv\\Scripts\\python.exe -m pip install -r requirements.txt
Pada Linux, path interpreter adalah .venv/bin/python; belum diuji di Linux.

2. PENDAFTARAN PASSPORT DARI FOTO
Satu file harus merupakan crop SATU tandan yang sudah dipastikan pengguna.
Foto tumpukan tandan tidak boleh didaftarkan sebagai satu identitas.
identities.json memetakan nama file ke ID lokal; contoh ada di examples.
  .venv\\Scripts\\python.exe run_module.py --mode register --input examples/cropped_photos --identities examples/identities.json --single-bunch-crops --output jobs/daftar
Simpan jobs/daftar/photo_reference.json sebagai galeri aktif.
Untuk menambah tandan baru, berikan folder crop baru dan mapping ID baru,
serta --reference jobs/daftar/photo_reference.json pada perintah register.
Hasilnya galeri gabungan pada job BARU. ID lama tidak boleh didaftarkan ulang.
Contoh TBS_001/TBS_002 hanya identitas lokal contoh, bukan Bio-UID produksi.

3. PENCOCOKAN FOTO ATAU VIDEO
Gunakan galeri yang sesuai, bukan otomatis galeri contoh:
  .venv\\Scripts\\python.exe run_module.py --mode match --input examples/short_video.mp4 --reference jobs/daftar/photo_reference.json --output jobs/video01
  .venv\\Scripts\\python.exe run_module.py --mode match --input examples/cropped_photos --reference jobs/daftar/photo_reference.json --output jobs/foto01
Input bisa foto, folder foto, atau video. Output harus folder job BARU.
Foto crop contoh dapat tidak terdeteksi pada mode query; registrasi crop
memakai crop yang dikonfirmasi, sedangkan query memerlukan deteksi model.
Tidak ada deteksi adalah hasil kosong yang sah, bukan bukti cocok.
Galeri tidak diubah oleh pencocokan. UNKNOWN tidak otomatis didaftarkan.
Video hasil: jobs/video01/video/result_h264.mp4 (H.264, dapat diputar).
Angka/vektor: result.json, export/manifest.json, photo_observations.json
untuk foto; video/fingerprints.npz dan display_observations.json untuk video.

4. BATAS PEMANGGILAN UNTUK HAQI
Jalankan run_module.py melalui subprocess memakai LIST argumen, bukan shell
string dari input upload. Gunakan path absolut dan nama job unik per request.
Contoh Python:
  completed = subprocess.run([python_path, launcher_path, '--mode', 'match',
      '--input', uploaded_media, '--reference', active_reference,
      '--output', new_job_dir], capture_output=True, text=True)
  result = json.loads(completed.stdout)
Exit 0 berarti proses selesai; 2 berarti FAILED, baca error_type/message.
COMPLETE tidak berarti deteksi/identitas benar atau selalu ditemukan.
stdout satu JSON; log model ada pada <nama_job>.execution.log di parent job.
Path dalam result.files relatif ke job_dir. Baca hanya file yang tersedia.
--mode check hanya memeriksa aset dan keberadaan paket, bukan akurasi model.
Backend upload, autentikasi, penyimpanan dan antrean tetap milik Haqi.

5. DATA UNTUK RAFAEL
Kirim JSON beserta manifest, jaga namespace/galeri dan versi fitur:
  tbs-resnet18-hybrid-v2-default-transform, 515 dimensi.
Jangan campur galeri atau vektor versi v1 dengan v2.
registration_performed=true hanya pada perintah register.
Pada job match, registration.json adalah SNAPSHOT galeri pendamping, bukan
permintaan pendaftaran baru. counts.registration menghitung snapshot itu.
Impor registrasi sekali/upsert ID yang sama; tambahkan matching.json sebagai
riwayat pengamatan. unknown_pending.json untuk review, jangan buat passport.
GPS dan posisi kanopi null karena belum tersedia. Final Bio-UID milik Rafael;
jangan buat UUID baru setiap observasi atau menganggap local_id sebagai UUID.
Semua match_info.verified=false. Status pengamatan BELUM_TERVERIFIKASI.
Kematangan adalah prediksi MENTAH/MATANG/OVERRIPE atau null/UNKNOWN,
bukan label lapangan terverifikasi. Confidence tersedia pada observasi foto
atau log video; skor cosine identitas bukan confidence kematangan.
Demo integration_smoke.py memakai SQLite LOKAL, bukan server Rafael.

6. BUKTI UJI DAN KETERBATASAN
Lihat TEST_RESULTS.json dan TEST_SUMMARY.txt. Registrasi dua contoh,
query foto, decoding 25 frame video, penolakan data rusak/ID duplikat,
skema tidak cocok dan model hilang sudah diuji dengan fresh CPU environment.
Paket sumber inti lolos 49 tes regresi; itu bukan 49 uji akurasi.
Contoh foto query positif berasal dari video lama yang sama: bukan test set
independen. Kemampuan pada objek/sudut/lokasi baru belum terbukti andal.
23 foto TPH sebelumnya masih banyak miss/box gabungan. Tracking dapat
berganti ID; passport kandidat tidak otomatis identitas terverifikasi.
Ground truth kematangan belum tersedia, sehingga tidak ada angka akurasinya.
GPS/kanopi dan kalibrasi skala fisik belum ada. Koneksi ke backend asli
Haqi/Rafael belum diuji karena sistem/kontrak layanan mereka belum tersedia.
Paket ini menyelesaikan kebutuhan runtime dan penyerahan lokal, bukan
menghilangkan keterbatasan model atau membuktikan seluruh capstone selesai.
'''
(bundle/'README.txt').write_text(readme,encoding='utf-8')
shutil.copy2(release/'portable_test_results.json',bundle/'TEST_RESULTS.json')
shutil.copy2(release/'regression_tests.log',bundle/'REGRESSION_TESTS.log')
summary='''HASIL UJI NYATA 6 DESEMBER 2026
Environment: Python 3.11 Windows, torch 2.6.0+cpu / torchvision 0.21.0+cpu.
Paket disalin ke folder lain yang mengandung spasi; Python socket/DNS diblokir.
Registrasi crop: 2 ID. Galeri tidak berubah setelah query.
Query foto frame contoh video: 1 kandidat diterima, 1 UNKNOWN.
Kematangan foto: satu OVERRIPE (confidence 0.7681539, belum terverifikasi),
satu tidak tersedia karena tidak ada pasangan spasial.
Video pendek: 25/25 frame H.264 terdecode; 6 observasi kandidat dan 4 UNKNOWN.
Angka observasi bukan jumlah tandan unik dan bukan akurasi.
Gambar kosong: proses selesai tanpa pengamatan.
File rusak, ID duplikat, output lama, campuran skema v1/v2, model hilang:
semuanya ditolak dengan exit 2. Bobot hilang tidak diunduh otomatis.
Demo SQLite: 2 passport menunggu metadata, 7 observasi; impor ulang paket
video yang sama tetap 7 observasi. Ini bukan pengujian server Rafael.
49 tes regresi lulus. Rincian tersedia di REGRESSION_TESTS.log.
Foto crop TBS2 pada percobaan awal tidak menghasilkan deteksi query.
Tidak ada angka akurasi independen baru dari pengujian engineering ini.
'''
(bundle/'TEST_SUMMARY.txt').write_text(summary,encoding='utf-8')
# Reproducible evidence harness (uses original project fixture paths).
shutil.copy2(root/'verify_runtime_handoff.py',release/'verification_harness.py')
files={p.relative_to(bundle).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(bundle.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
(bundle/'CHECKSUMS.json').write_text(json.dumps(files,indent=2),encoding='utf-8')
archive=release/'PAKET_MODUL_TBS_HAQI_RAFAEL.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(bundle.rglob('*')):
  if p.is_file() and '__pycache__' not in p.parts:z.write(p,Path('TBS_MODULE')/p.relative_to(bundle))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
sha=hashlib.sha256(archive.read_bytes()).hexdigest()
(release/'PAKET_MODUL_TBS_HAQI_RAFAEL.sha256.txt').write_text(sha+'  '+archive.name+'\n')
print(json.dumps(dict(archive=str(archive),bytes=archive.stat().st_size,sha256=sha,files=len(files)+1),indent=2))
