"""
Menjalankan benchmark lengkap untuk 3 skenario pencahayaan:
1. indoor : Ruang uji / lab (sinar matahari minimal, jangkauan ToF 4 m, dropout 1%)
2. shade  : Kebun sawit di bawah naungan kanopi (jangkauan ToF 3 m, dropout 10%)
3. sun    : Kebun sawit terbuka / terik matahari (jangkauan ToF 1.8 m, dropout 35%)

Output:
  experiments/results/benchmark_summary.json
  experiments/results/sim_indoor_*.csv
  experiments/results/sim_shade_*.csv
  experiments/results/sim_sun_*.csv
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tools.simulate_flight import run as run_sim


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--trees", type=int, default=15, help="Jumlah pohon sampel per skenario")
    args = ap.parse_args()

    results = {}
    for amb in ["indoor", "shade", "sun"]:
        print(f"\n>>> Menjalankan benchmark: {amb.upper()} ({args.trees} pohon) <<<")
        ns = argparse.Namespace(ambient=amb, trees=args.trees, seed=100, name=f"sim_{amb}")
        res = run_sim(ns)
        results[amb] = res

    out_file = ROOT / "experiments" / "results" / "benchmark_summary.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\n[OK] Ringkasan benchmark disimpan di: {out_file}")


if __name__ == "__main__":
    main()
