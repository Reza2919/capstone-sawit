"""Prepare a separate detection dataset; preserve the source archive."""
import argparse
from pathlib import Path, PurePosixPath
from zipfile import ZipFile
from collections import defaultdict, Counter
import random, re, json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", default="sawit_biometrik/oil palm.v2i.yolo26.zip")
    ap.add_argument("--out", default="datasets/oil_palm_grouped")
    args = ap.parse_args()
    out = Path(args.out)
    if out.exists():
        raise SystemExit(f"Output already exists, refusing to overwrite: {out}")
    groups = defaultdict(list)
    converted = 0
    with ZipFile(args.zip) as z:
        names = set(z.namelist())
        for name in sorted(names):
            if "/images/" not in name or PurePosixPath(name).suffix.lower() not in (".jpg", ".jpeg", ".png"):
                continue
            base = PurePosixPath(name).name
            match = re.match(r"(.+?_mp4)-\d+_jpg", base)
            # Unknown sources remain grouped by original stem before Roboflow suffix.
            group = match.group(1) if match else base.split(".rf.")[0]
            label = str(PurePosixPath(name).with_suffix(".txt")).replace("/images/", "/labels/")
            if label not in names:
                raise ValueError(f"Missing annotation: {name}")
            rows = []
            for line in z.read(label).decode().splitlines():
                if not line.strip():
                    continue
                a = line.split()
                cls = int(a[0]); v = list(map(float, a[1:]))
                if cls not in (0, 1, 2) or any(not 0 <= x <= 1 for x in v):
                    raise ValueError(f"Invalid annotation: {label}")
                if len(v) >= 6 and len(v) % 2 == 0:
                    xs, ys = v[::2], v[1::2]
                    x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
                    v = [(x1+x2)/2, (y1+y2)/2, x2-x1, y2-y1]
                    converted += 1
                if len(v) != 4 or v[2] <= 0 or v[3] <= 0:
                    raise ValueError(f"Invalid box: {label}")
                rows.append(str(cls) + " " + " ".join(f"{x:.10f}" for x in v))
            groups[group].append((name, rows))
        keys = sorted(groups)
        random.Random(42).shuffle(keys)
        n = len(keys)
        assignment = {k: "train" if i < int(.8*n) else "valid" if i < int(.9*n) else "test" for i, k in enumerate(keys)}
        counts = Counter(); manifest = []
        for k in keys:
            split = assignment[k]
            for name, rows in groups[k]:
                # Include original split to guarantee distinct filenames.
                base = name.split("/")[0] + "__" + PurePosixPath(name).name
                dest = out / split / "images" / base
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(name))
                lab = out / split / "labels" / Path(base).with_suffix(".txt")
                lab.parent.mkdir(parents=True, exist_ok=True)
                lab.write_text("\n".join(rows) + "\n", encoding="utf-8")
                counts[split] += 1
                manifest.append({"source": name, "group": k, "split": split, "image": str(dest.relative_to(out))})
    yaml = f"path: {out.resolve().as_posix()}\ntrain: train/images\nval: valid/images\ntest: test/images\nnames:\n  0: kurang masak\n  1: masak\n  2: terlalu masak\n"
    (out / "data.yaml").write_text(yaml, encoding="utf-8")
    report = {"seed": 42, "images": dict(counts), "source_groups": n, "polygons_converted": converted, "manifest": manifest,
              "limitations": ["Groups inferred from filenames, not independently verified source metadata.", "Existing augmentations retained in every split. Validation/test are provisional and should be replaced with original independent captures.", "Group ratios are 80/10/10; image counts and class ratios may differ.", "This dataset has no verified physical bunch identities for biometric evaluation."]}
    (out / "manifest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (out / "README.txt").write_text("Prepared detection dataset. See manifest.json for provenance and limitations.\nOriginal archive preserved. Retain source attribution: Roboflow rasyahakim/oil-palm-44lwi v2, CC BY 4.0.\nhttps://universe.roboflow.com/rasyahakim/oil-palm-44lwi/dataset/2\n", encoding="utf-8")
    print(json.dumps({k:v for k,v in report.items() if k != "manifest"}, indent=2))

if __name__ == "__main__":
    main()
