# Salinan anotasi hasil perapihan visual

Sumber asli `annotations_tbsnew (1).json` tetap utuh. Salinan baru:
`annotations_tbsnew_curated.json`. Riwayat sebelum/sesudah dan alasan per frame
tersimpan di `curation_changes.json`. Pratinjau ada di `curated_preview.jpg`.

Enam frame dekat (150, 240, 300, 2400, 2475, 2700) memakai dua kotak per frame.
Kotak mengikuti batas luar kelompok tandan yang terlihat secara visual, dengan
bagian atas/badan digabung sebagai konvensi kerja. Identitas botani struktur
gelap dan bagian atas belum diverifikasi ahli, sehingga label ini masih sementara.
Enam belas frame lainnya ditandai belum selesai karena jauh, blur, tertutup,
atau batas objek belum pasti. Kotak asli pada frame tersebut tetap tersimpan
tetapi tidak ikut evaluasi.

Pada subset enam frame ini, model lama mendeteksi 6 dari 12 kotak tanpa filter
dan 5 setelah filter. Model baru mendeteksi 2 tanpa filter dan 0 setelah filter.
Kedua model tidak menghasilkan kotak tidak cocok pada subset kecil ini, tetapi
ini tidak membuktikan precision sempurna di video penuh.

Angka tidak sebanding langsung dengan evaluasi 22 frame sebelumnya karena
label dan subset berubah. Frame sulit serta contoh daun tidak tercakup pada
subset ini. Ini bukan peningkatan model, bukan mAP, bukan akurasi biometrik,
dan bukan hasil pengujian independen. Bobot dan parameter model tidak berubah.

Selanjutnya: pertahankan subset ini untuk diagnosis, kumpulkan video baru
dengan tandan lebih jelas dan identitas fisik yang diketahui, lalu buat label
deteksi dan data negatif dengan aturan batas yang konsisten sebelum training
berikutnya. Jangan memasukkan subset evaluasi ini ke training lalu mengujinya
kembali sebagai data independen.
