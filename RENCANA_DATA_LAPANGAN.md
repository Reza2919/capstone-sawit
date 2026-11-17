# Pengambilan data TBS pada pohon

Tujuan berikutnya adalah menambah representasi kondisi pohon dan membuat data identitas biometrik yang dapat diuji. Dataset dan video pengembangan yang sudah dilihat tetap disimpan sebagai pembanding, bukan pengujian independen.

## Persiapan pengambilan

- Sepakati kamera, resolusi, dan kalibrasi dengan Yustianas. Catat jarak kamera ke tandan jika terukur. Jangan mengisi perkiraan jarak sebagai hasil sensor.
- Tentukan ID kebun, pohon, tandan, dan sesi. ID tandan harus mengikuti objek fisik yang sama, bukan hasil prediksi model.
- Ambil beberapa sudut pada tandan yang sama dan beberapa tandan berbeda. Sertakan kondisi cahaya dan jarak yang mewakili pemakaian. Jangan hanya mengambil objek besar di tengah gambar.
- Ambil contoh negatif daun, pelepah, batang, dan struktur yang mirip tandan. Label negatif hanya jika yakin tidak ada TBS, termasuk pada sisi gambar.
- Rekam data sebelum dan setelah panen dari tandan fisik yang sama jika ingin menguji ketertelusuran kebun ke sortasi. Gunakan pencatatan manual untuk menjaga identitasnya.

## Nama dan struktur berkas

Contoh folder `data_lapangan/KEBUN_A/POHON_001/TBS_001/SESI_01/`.
Contoh nama gambar `TBS_001_SESI_01_0001.jpg`. Nomor ini contoh format, bukan data yang sudah dikumpulkan.
Simpan foto/video mentah. Jangan mengganti berkas mentah dengan gambar yang sudah diberi overlay atau crop.

Catatan setiap sesi: ID kebun/pohon/tandan, waktu, kamera, resolusi, jarak dan sumber pengukurannya, orientasi, kondisi cahaya, kondisi sebelum/sesudah panen, nama berkas, serta penilai kematangan jika ada. Label kematangan yang belum diverifikasi tetap kosong.

## Aturan anotasi

Gunakan satu kotak untuk satu tandan fisik, dengan batas yang konsisten. Struktur bunga, pelepah, dan bagian kering yang identitasnya meragukan memerlukan pemeriksaan lapangan. Jangan otomatis menyebut semua struktur di sekitar tandan sebagai TBS.

Jika satu frame mengandung objek yang tidak bisa dipastikan, tandai untuk pemeriksaan, jangan menjadikannya negatif atau ground truth final. Pemeriksa lapangan perlu menyepakati contoh batas tandan sebelum anotasi massal.

## Pemisahan data

Tentukan kelompok train/valid/test sebelum augmentasi. Seluruh frame dari satu video dan sesi yang sama harus tetap satu kelompok. Untuk mengurangi kebocoran deteksi, gunakan kelompok pohon/tandan jika identitas tersedia.

Untuk biometrik, identitas pelatihan dan pengujian perlu dipisahkan. Di dalam kelompok pengujian, objek yang sama boleh memiliki data pendaftaran dan probe dari sesi/sudut berbeda. Jangan menaruh frame berdekatan sebagai pendaftaran dan probe lalu menganggapnya pengujian lapangan independen.

Data pengujian akhir tidak dipakai memilih confidence, batas luas kotak, atau threshold matching. Data tambahan tidak otomatis menyelesaikan kesalahan; kualitas label dan evaluasi pada kondisi target tetap diperlukan.

## Integrasi tim

Reza menyiapkan fitur biometrik dan keluaran deteksi. Yustianas memasok kalibrasi, jarak, dan koordinat yang terukur. Rafael menerima fitur/metadata melalui kontrak data yang disepakati. Haqi menghubungkannya ke backend dan antarmuka. Jangan menganggap ID track video sebagai identitas fisik permanen tandan.
