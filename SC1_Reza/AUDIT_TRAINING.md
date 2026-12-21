# Audit notebook dan checkpoint TBS

Tanggal: 16 November 2026. Sumber: training.ipynb dan metadata best.pt lokal.
Training dan validasi tidak dijalankan ulang dalam audit ini.

## Temuan terverifikasi

- Notebook mengunduh dataset Roboflow workspace rasyahakim, project oil-palm-44lwi, versi 2.
- Training: YOLO26n, 50 epoch, imgsz 640, batch 16. Metadata best.pt sesuai dengan konfigurasi tersebut.
- Log validasi best.pt: 348 gambar, 658 objek. Precision 0.911, recall 0.958, mAP50 0.977, mAP50-95 0.754. Metadata checkpoint menyimpan angka sangat dekat; pembulatan/evaluasi akhir dapat berbeda.
- Angka tersebut adalah metrik deteksi pada split validasi dataset, bukan akurasi biometrik atau performa terukur pada video pengguna.
- Notebook tidak menunjukkan evaluasi terpisah pada split test.
- Notebook menyalin best.pt ke /content/drive/MyDrive/Skripsi_Capstone_Sawit/best.pt. Log sel pemeriksaan menyatakan salinan itu ada saat sel dijalankan; keberadaan saat ini belum diperiksa.
- Backup baru dilakukan setelah training selesai. Gangguan runtime sebelum tahap ini dapat menghilangkan progres yang belum disalin.
- Notebook memakai fallback YOLO11n bila pemuatan YOLO26n gagal, tetapi log dan checkpoint yang diperiksa menunjukkan run ini benar-benar memakai YOLO26n.
- Paket dipasang tanpa penguncian versi dan folder run memakai exist_ok=True; pengulangan dapat menyulitkan pelacakan versi/hasil.

## Batas audit

Gambar dataset, label YOLO, data.yaml, dan results.csv belum tersedia lokal.
Belum dapat menilai kelengkapan anotasi, contoh negatif, keseimbangan kelas train,
duplikasi/kebocoran antarsplit, atau perbedaan tampilan dataset dengan video.
Daun terdeteksi sebagai TBS pada video sudah terlihat dalam diagnosis lokal,
namun penyebabnya tidak dapat dipastikan hanya dari notebook. Perbedaan domain,
contoh negatif yang kurang, atau anotasi bermasalah masih merupakan hipotesis.
Jumlah epoch saja tidak cukup menjadi alasan untuk mengulang training.

## Berikutnya

Ekspor dataset versi 2 dalam format YOLO beserta data.yaml, train/valid/test
(images dan labels). Simpan ZIP di folder proyek. Bila ada, sertakan results.csv
serta args.yaml dari run lama. Audit gambar/label dan pemisahan data dilakukan
sebelum menentukan perubahan training. Video yang sudah dipakai untuk diagnosis
harus diperlakukan sebagai data pengembangan jika dipakai memilih parameter;
pengujian akhir memerlukan video terpisah dengan ground truth independen.

Untuk run selanjutnya, gunakan arsitektur eksplisit, catat versi paket, simpan run
ke lokasi persisten dengan nama unik, dan simpan checkpoint berkala serta
results.csv/args.yaml. Nilai confidence dipilih dari validasi berlabel, bukan
hanya dari contoh video yang terlihat lebih bagus.
