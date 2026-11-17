# Anotasi data pengembangan deteksi TBS

1. Buka `annotate.html` di Chrome atau Edge dengan klik dua kali.
2. Pada setiap frame, seret mouse dari sudut kiri atas ke kanan bawah untuk memberi kotak pada setiap tandan yang terlihat. Gambar disediakan tanpa kotak prediksi.
3. Kotak mengikuti batas tandan yang terlihat, termasuk tandan yang tampak sebagian. Jangan memberi kotak pada daun, pelepah, atau seluruh pohon. Jika objek meragukan, lewati frame dahulu.
4. Klik **Tandai selesai** setelah memeriksa semua objek. Jika benar-benar tidak ada tandan, tandai selesai dengan nol kotak.
5. Klik **Berikutnya**. Ada 22 frame. Kotak hijau bisa dihapus dengan **Hapus kotak terakhir**. Mengubah kotak membatalkan status selesai.
6. Unduh JSON secara berkala dan pada akhir pekerjaan. Pindahkan `annotations_tbsnew.json` dari Downloads ke folder ini. Untuk meneruskan pekerjaan, impor kembali JSON yang sudah disimpan.

Kematangan dan identitas biometrik tidak dilabel pada tahap ini. Sampel video sudah dipakai untuk diagnosis dan tetap dianggap data pengembangan. Anotasi perlu konsisten dan sebaiknya diperiksa ulang.

Jalankan dari folder capstone setelah JSON tersedia:

```powershell
.\.venv-gpu\Scripts\python.exe -X utf8 evaluate_video_annotations.py --annotations audit_dataset/video_annotation/annotations_tbsnew.json
```

Evaluasi menghitung pencocokan kotak tanpa membedakan kelas kematangan pada IoU 0,50 dan confidence detektor 0,30. Model lama dan baru dibandingkan sebelum serta setelah filter geometri. Frame belum selesai tidak dihitung. Angka ini bukan mAP, akurasi biometrik, atau hasil uji lapangan independen.

Perhitungan IoU, pencocokan satu-ke-satu, dan penolakan filter sudah diperiksa dengan contoh sintetis. Interaksi halaman di browser belum diuji otomatis.
