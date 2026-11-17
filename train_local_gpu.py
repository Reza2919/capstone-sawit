"""Training lokal TBS pada GPU NVIDIA. Jalankan dari environment .venv-gpu."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--batch', type=int, default=2)
    parser.add_argument('--imgsz', type=int, default=640)
    parser.add_argument('--smoke', action='store_true', help='Uji 1 epoch pada 16 gambar, bukan evaluasi akurasi')
    parser.add_argument('--resume', type=Path, help='Path last.pt dari run yang terputus')
    args = parser.parse_args()
    if min(args.epochs, args.batch, args.imgsz) < 1:
        parser.error('epochs, batch, dan imgsz harus positif')

    import torch
    import yaml
    from ultralytics import YOLO

    if not torch.cuda.is_available():
        raise SystemExit('GPU tidak terdeteksi. Gunakan .venv-gpu/Scripts/python.exe')
    root = Path(__file__).resolve().parent
    print('GPU:', torch.cuda.get_device_name(0), 'Torch:', torch.__version__)
    if args.resume:
        if not args.resume.is_file():
            raise FileNotFoundError(args.resume)
        YOLO(str(args.resume.resolve())).train(resume=True, device=0, workers=0)
        return

    data_root = root / 'datasets' / 'oil_palm_grouped'
    manifest = json.loads((data_root / 'manifest.json').read_text(encoding='utf-8'))
    groups = {}
    for row in manifest['manifest']:
        previous = groups.setdefault(row['group'], row['split'])
        if previous != row['split']:
            raise ValueError('Kelompok sumber melintasi split')

    kind = 'smoke' if args.smoke else 'train'
    run = root / 'runs_local' / (kind + '_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    run.mkdir(parents=True, exist_ok=False)
    cfg = yaml.safe_load((data_root / 'data.yaml').read_text(encoding='utf-8'))
    cfg['path'] = data_root.as_posix()
    if args.smoke:
        # Hanya train/valid, tanpa menyentuh test. Berkas daftar menghindari salinan gambar.
        for split, key in [('train', 'train'), ('valid', 'val')]:
            images = [data_root / row['image'] for row in manifest['manifest'] if row['split'] == split][:16]
            listing = run / (split + '.txt')
            listing.write_text('\n'.join(p.as_posix() for p in images) + '\n', encoding='utf-8')
            cfg[key] = listing.as_posix()
        cfg.pop('test', None)
    data_file = run / 'data.yaml'
    data_file.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding='utf-8')
    (run / 'requirements.txt').write_text(subprocess.check_output([sys.executable, '-m', 'pip', 'freeze'], text=True), encoding='utf-8')
    (run / 'run_info.json').write_text(json.dumps({
        'device': torch.cuda.get_device_name(0), 'torch': torch.__version__,
        'smoke': args.smoke, 'source_manifest': str(data_root / 'manifest.json'),
        'limitations': manifest['limitations'],
    }, indent=2), encoding='utf-8')
    print('Folder hasil:', run)
    # Bobot COCO generik. best.pt lama tetap utuh dan tidak dipakai memulai training.
    model = YOLO(str(root / 'yolo26n.pt'))
    model.train(data=str(data_file), epochs=1 if args.smoke else args.epochs,
                batch=args.batch, imgsz=args.imgsz, device=0, workers=0,
                cache=False, amp=True, seed=42, deterministic=True,
                project=str(run), name='training', exist_ok=False,
                save=True, save_period=5, patience=15, plots=not args.smoke,
                close_mosaic=0 if args.smoke else 10)
    print('Selesai. Bobot:', run / 'training' / 'weights' / 'best.pt')


if __name__ == '__main__':
    main()
