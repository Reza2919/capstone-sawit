"""
Uji Kinerja & Audit Tabrakan (Collision Benchmark) 1.000 TBS
Evaluasi Masalah 4 Proposal Capstone Design
"""

import sys
import os
import time
import random

# Pastikan path root bisa diakses
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.bio_uid import generate_bio_uid

def run_benchmark(n_samples: int = 1000):
    print("=" * 65)
    print(f"MEMULAI SIMULASI & AUDIT {n_samples} DATA TANDAN BUAH SAWIT (TBS)...")
    print("=" * 65)

    daftar_uid = set()
    waktu_eksekusi = []

    # Koordinat acuan kebun sawit Jonggol
    base_lat = -6.452140
    base_lon = 107.012350

    start_all = time.perf_counter()

    for i in range(1, n_samples + 1):
        lat = base_lat + random.uniform(-0.005, 0.005)
        lon = base_lon + random.uniform(-0.005, 0.005)
        posisi = f"POHON_{random.randint(1, 150)}_Z{random.randint(1, 4)}"
        
        fitur = [
            round(random.uniform(0.1, 0.9), 4),
            round(random.uniform(0.1, 0.9), 4),
            round(random.uniform(0.1, 0.9), 4),
            round(random.uniform(0.1, 0.9), 4),
            round(random.uniform(0.1, 0.9), 4)
        ]

        t0 = time.perf_counter()
        uid, _ = generate_bio_uid(lat, lon, posisi, fitur)
        t_id = (time.perf_counter() - t0) * 1000
        waktu_eksekusi.append(t_id)

        daftar_uid.add(uid)

    total_waktu_detik = time.perf_counter() - start_all
    avg_waktu_ms = sum(waktu_eksekusi) / len(waktu_eksekusi)
    jumlah_unik = len(daftar_uid)
    jumlah_tabrakan = n_samples - jumlah_unik
    collision_rate = (jumlah_tabrakan / n_samples) * 100

    print("HASIL PENGUJIAN AKHIR (MASALAH 4):")
    print(f"1. Total Sampel Diuji        : {n_samples} Buah")
    print(f"2. Total Waktu Proses         : {total_waktu_detik:.4f} Detik")
    print(f"3. Rata-rata Waktu per ID     : {avg_waktu_ms:.4f} ms")
    print(f"   -> Target Proposal (<=10ms): {'TERPENUHI (PASS) ✅' if avg_waktu_ms <= 10 else 'FAIL ❌'}")
    print(f"4. Jumlah ID Unik Dihasilkan  : {jumlah_unik} / {n_samples}")
    print(f"5. Jumlah Tabrakan (Collision): {jumlah_tabrakan} Duplikasi")
    print(f"6. Tingkat Duplikasi          : {collision_rate:.2f}%")
    print(f"   -> Target Proposal (0%)    : {'ZERO COLLISION (PASS) ✅' if jumlah_tabrakan == 0 else 'ADA TABRAKAN ❌'}")
    print("=" * 65)

    return {
        "n_samples": n_samples,
        "avg_ms": avg_waktu_ms,
        "collision_count": jumlah_tabrakan,
        "pass_speed": avg_waktu_ms <= 10,
        "pass_collision": jumlah_tabrakan == 0
    }

if __name__ == "__main__":
    run_benchmark(1000)
