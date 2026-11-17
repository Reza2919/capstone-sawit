# Diagnosis video kedua tbsyoutube

Parameter sama untuk dua model: confidence 0,30, IoU 0,28, input 640, CUDA. Seluruh 749 frame dibaca; 50 frame diperiksa setiap 15 frame. Tanpa tracking atau ground truth independen.

| Pengamatan | Lama | Baru |
|---|---:|---:|
| Kotak deteksi | 15 | 33 |
| Lolos filter geometri | 4 | 0 |

Pada frame 120 dan 240, model lama memberi kotak pada tandan yang terlihat; model baru tidak memberi kotak pada ambang ini. Pada frame 450 dan 600, model baru memberi kotak hampir sebesar gambar yang mencakup pohon dan manusia. Kotak ini bukan lokalisasi tandan yang berguna. Jumlah kotak lebih banyak tidak berarti deteksi lebih baik.

Filter luas 30% menghilangkan beberapa kotak tandan pada video pertama, tetapi juga menahan kesalahan kotak sangat besar pada video kedua. Jangan menonaktifkan atau melonggarkan filter secara menyeluruh berdasarkan contoh pertama saja. Perlu evaluasi lokalisasi dan kebijakan skala pada validasi berlabel.

Model baru tidak menggantikan best.pt lama. Rekomendasi berikutnya: audit contoh anotasi/data training yang menghasilkan kotak besar, verifikasi checkpoint dan konfigurasi inferensi, lalu tambah data kondisi pohon dengan label konsisten dan contoh negatif. Perbedaan domain data merupakan hipotesis, bukan penyebab yang sudah terbukti. Jangan langsung menambah epoch.

Video sudah pernah dipakai untuk pengembangan. Hasil bukan precision/recall, bukan akurasi biometrik, dan bukan uji akhir. Bukti visual tersimpan sebagai comparison_120.jpg, comparison_240.jpg, comparison_450.jpg, comparison_600.jpg.
