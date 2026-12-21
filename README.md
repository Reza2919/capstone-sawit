# PALMTAG — Repository Kelompok Capstone

Repository bersama untuk mengumpulkan modul anggota kelompok PALMTAG.

| Folder | Anggota | Kontribusi |
| --- | --- | --- |
| [SC1_Reza](SC1_Reza/) | Muhammad Reza Sugiarto | Deteksi TBS, biometrik visual, pencocokan kandidat passport, prediksi kematangan, dan pengiriman data |
| [SC2_Rombon](SC2_Rombon/) | Yustianas Rombon | Pengukuran jarak, kalibrasi, koordinat, dan informasi pohon |
| [RD1_Rafael](RD1_Rafael/) | Rafael Gala Herlambang | Bio-UID, basis data, dan API penerima |
| [RPL_Haqi](RPL_Haqi/) | Nuzurul Haqi Fadillah | Backend, PWA, dan dashboard |

Kode SC 1 sudah tersedia. Folder anggota lain menunggu unggahan masing-masing anggota.

## Akses anggota

Pemilik repository mengundang akun GitHub anggota melalui **Settings → Collaborators → Add people**. Setiap anggota menerima undangan melalui akun masing-masing, kemudian dapat mengirim perubahan ke repository ini.

## Mengirim modul

Clone repository dan buat branch anggota. Contoh untuk Rafael:

```powershell
git clone https://github.com/Reza2919/capstone-sawit.git
cd capstone-sawit
git switch -c rd1-rafael
```

Letakkan berkas modul di `RD1_Rafael`, lalu kirim perubahan:

```powershell
git add RD1_Rafael
git commit -m "Tambahkan modul RD 1 Rafael"
git push -u origin rd1-rafael
```

Buka pull request dari branch anggota ke `main` untuk menggabungkan pekerjaan. Rombon menggunakan folder `SC2_Rombon` dan Haqi menggunakan `RPL_Haqi` dengan langkah yang sama.

## Menjalankan modul SC 1

Jalankan perintah pada dokumentasi SC 1 dari dalam folder modul:

```powershell
cd SC1_Reza
```

Lihat [panduan SC 1](SC1_Reza/README.md) untuk setup, aset model, dan pengoperasian. Bobot, foto, video, dataset, dan lingkungan Python disiapkan lokal sesuai kebutuhan modul. Sejumlah skrip eksperimen memuat lokasi Windows historis yang perlu disesuaikan pada komputer lain.

Status pengujian tiap modul dicatat pada dokumentasi anggota. Integrasi kelompok diperiksa setelah modul terkait tersedia.
