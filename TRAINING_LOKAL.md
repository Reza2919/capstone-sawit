# Training TBS pada RTX 3050

Gunakan PowerShell dari folder capstone. Environment `.venv-gpu` terpisah dari `.venv` lama.

Setup sudah diverifikasi: PyTorch 2.6.0+cu126, torchvision 0.21.0+cu126,
Ultralytics 8.4.213, NVIDIA driver 566.07, RTX 3050 Laptop GPU 4096 MiB.
Operasi CUDA dan `pip check` berhasil. Uji satu epoch pada 16 gambar train
dan 16 gambar validasi selesai, checkpoint tersimpan di
`runs_local/smoke_20261116T043757917465Z/training/weights`.
Hasil uji singkat ini tidak mewakili akurasi dataset penuh. Training penuh belum dijalankan.

Pasang laptop ke charger dan cegah sleep selama training. File `best.pt` lama tidak ditimpa.

## Cek GPU

```powershell
.\.venv-gpu\Scripts\python.exe -X utf8 -c "import torch; print(torch.__version__); print(torch.cuda.is_available())"
```

## Uji singkat

```powershell
.\.venv-gpu\Scripts\python.exe -X utf8 train_local_gpu.py --smoke
```

Uji ini memakai 16 gambar train dan 16 gambar validasi, satu epoch. Hasilnya hanya membuktikan training dapat berjalan, bukan akurasi model.

## Training penuh

```powershell
.\.venv-gpu\Scripts\python.exe -X utf8 train_local_gpu.py --epochs 50 --batch 2
```

Default resolusi 640, batch 2, workers 0, mixed precision. Jika memori GPU tidak cukup, coba `--batch 1`. Hasil disimpan ke folder unik di `runs_local`. Jangan tutup proses atau biarkan laptop sleep selama training. Checkpoint `last.pt` tersimpan setelah epoch selesai.

Untuk melanjutkan run yang terputus, gunakan path checkpoint sebenarnya:

```powershell
.\.venv-gpu\Scripts\python.exe -X utf8 train_local_gpu.py --resume "runs_local/NAMA_RUN/training/weights/last.pt"
```

Split masih sementara: sumber video disimpulkan dari nama file dan augmentasi bawaan masih dipertahankan. Data uji lapangan independen tetap dibutuhkan. Script ini belum melakukan ekspor INT8 atau pengujian biometrik.
