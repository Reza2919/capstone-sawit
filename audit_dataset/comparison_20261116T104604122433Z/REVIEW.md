# Perbandingan detektor pada video pengembangan tbsnew

Kedua model memakai input 640, confidence 0,30, IoU 0,28, CUDA, dan frame yang sama setiap 15 frame. Seluruh 2.770 frame dibaca, 185 frame dianalisis. Bobot lama dan baru tidak diubah. Ini diagnosis tanpa tracking dan tanpa ground truth independen.

| Pengamatan | Lama | Baru |
|---|---:|---:|
| Kotak deteksi | 59 | 14 |
| Frame dengan deteksi | 57 | 14 |
| Kotak lolos filter geometri saat ini | 47 | 0 |

Inspeksi visual:

- Frame 810: model lama memberi kotak pada daun/pelepah. Model baru tidak memberi kotak di frame ini.
- Frame 240 dan 2400: model lama memberi kotak pada tandan yang tampak. Model baru tidak mendeteksinya pada ambang 0,30.
- Frame 2475: kotak model baru tampak mencakup tandan. Luas kotak sekitar 33% frame, melewati batas maksimum konfigurasi 30%, sehingga ditolak filter.
- Frame 2700: kotak model baru juga mencakup tandan yang tampak, dengan kotak lebih longgar. Luas sekitar 48% frame dan ditolak filter.
- Seluruh 14 kotak baru memiliki luas sekitar 31–48% frame. Rasio aspek sekitar 0,60–0,89 berada dalam rentang filter, sehingga penolakan terjadi pada batas luas.

Kesimpulan: model baru belum terbukti lebih baik untuk kondisi pohon pada video ini. Hilangnya satu false positive juga disertai tandan yang terlewat. Filter luas tetap 30% menghilangkan deteksi tandan pada beberapa contoh jarak dekat. Jangan langsung mengganti bobot produksi atau mengklaim precision/recall dari hitungan ini.

Langkah lanjut: anotasi bounding box pada data pengembangan dengan latar pohon dan contoh negatif, lalu evaluasi detektor mentah terpisah dari filter. Pilih confidence dan kebijakan luas dengan data validasi berlabel. Pertahankan video ini sebagai data pengembangan; pengujian akhir perlu video baru independen. Kelas kematangan belum diverifikasi.

Bukti: detections.csv, summary.json, comparison_810.jpg, comparison_240.jpg, comparison_2400.jpg, new_2475.jpg, dan new_2700.jpg dalam folder ini.
