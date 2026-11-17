# Pemeriksaan ulang anotasi

Evaluasi sebelumnya masih sementara karena ada anotasi yang perlu diperiksa ulang. Kotak asli tidak diubah. Salinan revisi mempertahankan semua kotak dan menandai 9 frame sebagai belum selesai.

1. Buka annotate.html di browser.
2. Pada bagian Lanjutkan dari JSON, pilih annotations_tbsnew_review.json.
3. Periksa frame yang belum selesai. Satu kotak harus mencakup satu tandan fisik yang terlihat, jangan memisahkan badan dan ujung jika masih tandan yang sama. Jika benar-benar tandan berbeda, beri kotak terpisah. Periksa juga tandan yang tampak sebagian.
4. Frame 1500: ada tandan terlihat di tengah gambar, tetapi label asli kosong.
5. Frame 2100 dan 2250: periksa tandan parsial pada sisi kiri atas.
6. Frame 150, 240, 300, 450, 2550, dan 2700: periksa apakah kotak atas adalah bagian tandan utama atau objek berbeda. Ketika ragu, biarkan belum selesai.
7. Setelah koreksi, unduh JSON. Simpan sebagai annotations_tbsnew_v2.json di folder ini agar versi pertama tetap tersimpan.

Anotasi kematangan belum diperlukan. Kotak harus berdasarkan objek di gambar, bukan mengikuti prediksi model. Dataset evaluasi ini tidak akan dimasukkan ke training dalam tahap ini.
