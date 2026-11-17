# Audit label training dan inferensi model TBS

Audit 17 November 2026. Label dan bobot tidak diubah. Tidak ada training ulang atau perubahan filter/confidence pada pipeline utama.

## Hasil utama

Tidak ditemukan kerusakan format label atau kesalahan konversi numerik poligon ke bounding box. Validasi ulang checkpoint menghasilkan mAP@50 95,49% pada split validasi yang sama. Ini mendukung bahwa checkpoint dapat dimuat dan dipakai dengan benar pada distribusi dataset tersebut. Hasil tidak membuktikan kinerja lapangan.

Perubahan pemrosesan video saja belum menyelesaikan kotak sangat besar. Bukti saat ini lebih konsisten dengan keterbatasan generalisasi pada kondisi pohon dibanding kegagalan sederhana membaca bobot atau label. Ini interpretasi, bukan pembuktian satu penyebab tunggal.

## Pemeriksaan seluruh label

| Split | Gambar | Objek | Label poligon yang dikonversi | Kotak >90% gambar |
|---|---:|---:|---:|---:|
| Train | 3335 | 6216 | 89 | 31 |
| Validasi | 441 | 773 | 9 | 2 |
| Test | 418 | 765 | 13 | 0 |

Sebanyak 4194 pasangan label diperiksa terhadap anotasi ZIP sumber. Semua baris lokal memiliki kelas 0–2, empat koordinat valid, dan ukuran positif. Tidak ada perbedaan konversi di luar toleransi pembulatan 1e-8. Sebanyak 111 poligon menjadi bounding box sesuai min/max koordinat sumber.

Tidak ada label kosong. Ini berarti tidak ada gambar yang ditandai sebagai contoh negatif murni; tetap ada piksel latar di gambar berobjek. Kekurangan contoh negatif relevan dengan risiko false positive, tetapi audit ini tidak membuktikannya sebagai penyebab tunggal.

Kotak besar tidak otomatis salah. Dua belas contoh yang diperiksa pada large_label_examples.jpg menunjukkan tandan yang memang memenuhi hampir seluruh gambar, termasuk crop dekat. Jangan membuang semua label besar secara otomatis. Pemeriksaan numerik tidak menjamin kelas kematangan atau batas objek benar pada semua gambar.

Sekitar 49% objek train memiliki luas kotak lebih dari 30% gambar (3049/6216). Ini menunjukkan batas luas tetap 30% tidak cocok untuk semua skala objek yang tersedia. Namun melonggarkan filter secara menyeluruh juga membiarkan kotak seluruh adegan pada video kedua.

## Konfigurasi dan eksperimen inferensi

Checkpoint: runs_local/train_20261116T045532388228Z/training/weights/best.pt. Nama kelas sesuai urutan dataset. Versi checkpoint dan runtime Ultralytics sama, 8.4.213. Runtime PyTorch 2.6.0+cu126 berjalan pada RTX 3050. Epoch checkpoint tersimpan -1 setelah optimizer dihapus saat finalisasi; ini bukan bukti bahwa training gagal.

Training memakai imgsz 640 dan batch 2. Dataset Roboflow sebelumnya sudah diubah ke gambar persegi dengan resize stretch. Implementasi predict() Ultralytics secara default menggunakan rect=True dan padding letterbox. Uji terkendali membandingkan:

1. Letterbox persegi panjang default.
2. Letterbox persegi 640 (rect=False).
3. Resize stretch ke 640x640 sebelum predict, sebagai eksperimen diagnosis.

Ketiganya memakai checkpoint, confidence 0,30 dan IoU 0,28 yang sama pada enam frame: tbsnew 240/2475, tbsyoutube 120/240/450/600. Pada frame 450 video kedua, kotak hampir seluruh adegan tetap muncul pada ketiga mode. Pada frame 600, kotak besar muncul pada mode rect, sedangkan dua mode lain tidak menghasilkan deteksi pada ambang yang sama. Stretch memunculkan dua prediksi kelas berbeda yang bertumpang tindih pada frame 120. Karena itu tidak ada mode yang dipromosikan sebagai perbaikan akurasi.

Jumlah kotak bukan precision/recall. Eksperimen enam frame ini bukan evaluasi independen dan tidak cukup memilih konfigurasi produksi.

## Reproduksi validasi checkpoint

Seluruh 441 gambar dan 773 objek validasi dievaluasi kembali pada GPU lokal:

| Metrik | Hasil |
|---|---:|
| Precision | 85,35% |
| Recall | 92,64% |
| mAP@50 | 95,49% |
| mAP@50–95 | 74,00% |

Checkpoint menyimpan mAP@50 95,479% dan mAP@50–95 74,003%, sangat dekat dengan hasil reproduksi. Selisih kecil tidak mengubah kesimpulan. Split ini tetap sementara: sumber disimpulkan dari nama file dan augmentasi bawaan masih tersedia. Ini bukan pengujian lapangan baru atau akurasi biometrik.

## Keputusan berikutnya

- Pertahankan model lama dan baru sebagai pembanding; model baru belum menggantikan pipeline yang ada.
- Jangan menambah epoch atau mengubah confidence/filter hanya agar contoh video tampak lebih baik.
- Prioritaskan data berlabel dari kondisi pohon: ukuran kecil/besar, oklusi pelepah, jarak, cahaya, dan contoh negatif yang diverifikasi. Sepakati batas TBS dengan pemeriksa lapangan; struktur bunga/ujung kering yang belum pasti tidak menjadi label final.
- Pertahankan data video yang sudah diperiksa sebagai data pengembangan. Sediakan video independen untuk evaluasi akhir.
- Setelah data tambahan tersedia, bandingkan model lama, model saat ini, dan model hasil perbaikan dengan protokol yang sama. Evaluasi filter geometri terpisah dari detektor.

Bukti mesin: labels_audit.json, checkpoint_metadata.json, checkpoint_validation.json, preprocessing_observations.json, preprocessing_summary.json. Bukti visual: large_label_examples.jpg dan preprocessing_*.jpg. Script audit: audit_training_inputs.py.
