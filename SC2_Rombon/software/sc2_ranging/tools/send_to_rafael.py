"""
Script Pengirim Data JSON SC 2 (Yustianas) -> Server RD 1 (Rafael) via WiFi Lokal.
Tidak butuh library eksternal (murni urllib bawaan Python).

Contoh Pemakaian:
  1. Kirim 1 data tes (dari HOVER_LOCK terakhir):
     python tools/send_to_rafael.py --ip 192.168.1.15 --mode test

  2. Kirim semua data HOVER_LOCK dari hasil simulasi (last_run_output.json):
     python tools/send_to_rafael.py --ip 192.168.1.15 --mode file

  3. Simulasi kirim satu per satu (5 pohon contoh, jeda 1 detik):
     python tools/send_to_rafael.py --ip 192.168.1.15 --mode stream --delay 1.0
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_JSON = ROOT / "experiments" / "results" / "last_run_output.json"


def enrich_compat_fields(payload: dict) -> dict:
    """Tambahkan alias latitude/longitude agar kompatibel langsung dengan server Rafael."""
    rec = json.loads(json.dumps(payload))
    sp = rec.get("spatial") or {}
    lat = sp.get("tree_lat") or sp.get("bunch_lat")
    lon = sp.get("tree_lon") or sp.get("bunch_lon")
    if lat is not None and lon is not None:
        sp.setdefault("latitude", lat)
        sp.setdefault("longitude", lon)
        rec.setdefault("latitude", lat)
        rec.setdefault("longitude", lon)
        rec.setdefault("tree_id", sp.get("tree_id"))
        rec.setdefault("cartesian_id", sp.get("cartesian_id"))
    return rec


def post_json(url: str, payload: dict, timeout: float = 5.0) -> tuple[bool, str]:
    data = json.dumps(enrich_compat_fields(payload)).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return True, f"HTTP {resp.status} | {body}"
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        return False, f"HTTP Error {e.code} | {body}"
    except urllib.error.URLError as e:
        return False, f"Gagal terhubung: {e.reason}"
    except Exception as e:
        return False, f"Error: {e}"


def load_sample_records(json_path: Path) -> list[dict]:
    if not json_path.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {json_path}")
    raw = json.loads(json_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        return [raw]
    # Utamakan record yang sudah HOVER_LOCK dan punya data spatial
    locks = [r for r in raw if r.get("hover_state") == "HOVER_LOCK" and r.get("spatial")]
    return locks if locks else raw


def build_demo_stream(template: dict) -> list[dict]:
    """Membuat 5 contoh data pohon berbeda untuk uji kirim satu-per-satu."""
    samples = [
        ("KMP-TPG-001-R02-P01", 0.6010557, 101.0745711, "NE", 46.2, 3.5, "NE-Z3.5"),
        ("KMP-TPG-001-R02-P02", 0.6011370, 101.0745746, "E",  88.5, 4.0, "E-Z4.0"),
        ("KMP-TPG-001-R02-P03", 0.6012184, 101.0745782, "SE", 132.0, 2.5, "SE-Z2.5"),
        ("KMP-TPG-001-R02-P04", 0.6012997, 101.0745817, "SW", 218.4, 5.0, "SW-Z5.0"),
        ("KMP-TPG-001-R03-P05", 0.6013810, 101.0746500, "NW", 315.1, 3.0, "NW-Z3.0"),
    ]
    out = []
    for i, (tid, lat, lon, sec, theta, z, cid) in enumerate(samples, start=1):
        rec = json.loads(json.dumps(template))
        rec["timestamp"] = round(time.time() + i, 2)
        rec["hover_state"] = "HOVER_LOCK"
        rec["spatial"]["tree_id"] = tid
        rec["spatial"]["tree_lat"] = lat
        rec["spatial"]["tree_lon"] = lon
        rec["spatial"]["bunch_lat"] = round(lat - 0.000004, 7)
        rec["spatial"]["bunch_lon"] = round(lon - 0.000003, 7)
        rec["spatial"]["sector"] = sec
        rec["spatial"]["theta_deg"] = theta
        rec["spatial"]["bunch_height_m"] = z
        rec["spatial"]["z_m"] = z
        rec["spatial"]["cartesian_id"] = cid
        out.append(rec)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Kirim data JSON SC 2 ke server Rafael via WiFi lokal.")
    ap.add_argument("--ip", default="172.20.10.4", help="IP Wi-Fi laptop Rafael (cek ipconfig -> Wireless LAN adapter Wi-Fi)")
    ap.add_argument("--port", type=int, default=8000, help="Port server FastAPI Rafael (default: 8000)")
    ap.add_argument("--endpoint", default="/", help="Endpoint URL (default: /)")
    ap.add_argument("--mode", choices=["test", "stream", "file"], default="test",
                    help="test=kirim 1 data, stream=kirim 5 pohon satu-per-satu, file=kirim semua HOVER_LOCK dari JSON")
    ap.add_argument("--json-file", default=str(DEFAULT_JSON), help="Path file JSON sumber")
    ap.add_argument("--delay", type=float, default=1.0, help="Jeda antar pengiriman dalam detik (mode stream/file)")
    args = ap.parse_args()

    url = f"http://{args.ip}:{args.port}{args.endpoint}"
    print("=" * 65)
    print(f"[SC 2 -> RD 1] Target URL : {url}")
    print(f"[SC 2 -> RD 1] Mode       : {args.mode}")
    print("=" * 65)

    if args.ip == "192.168.56.1":
        print("[PERINGATAN] IP 192.168.56.1 biasanya adalah adapter VirtualBox Host-Only, BUKAN IP Wi-Fi!")
        print("             Jika gagal konek, minta Rafael cek 'Wireless LAN adapter Wi-Fi -> IPv4 Address'")
        print("             di CMD (ipconfig) lalu jalankan ulang dengan --ip <IP_WIFI_RAFAEL>.\n")

    records = load_sample_records(Path(args.json_file))
    if args.mode == "test":
        to_send = [records[0]]
    elif args.mode == "stream":
        to_send = build_demo_stream(records[0])
    else:
        to_send = records

    ok_count = 0
    for idx, payload in enumerate(to_send, start=1):
        sp = payload.get("spatial", {})
        tid = sp.get("tree_id", "-")
        cid = sp.get("cartesian_id", "-")
        print(f"[{idx}/{len(to_send)}] Mengirim {tid} ({cid}) ... ", end="", flush=True)
        ok, msg = post_json(url, payload)
        if ok:
            ok_count += 1
            print(f"BERHASIL -> {msg}")
        else:
            print(f"GAGAL -> {msg}")
            if idx == 1:
                print("\n[TIPS TROUBLESHOOTING]:")
                print("  1. Pastikan laptop Anda & Rafael ada di 1 Wi-Fi / hotspot yang sama.")
                print("  2. Pastikan IP Rafael diambil dari bagian 'Wireless LAN adapter Wi-Fi' (bukan VirtualBox 192.168.56.1).")
                print("  3. Pastikan Rafael menjalankan: uvicorn server_rafael:app --host 0.0.0.0 --port 8000")
                print("  4. Pastikan Windows Firewall di laptop Rafael mengizinkan Python / Port 8000.")
                sys.exit(1)
        if idx < len(to_send) and args.delay > 0:
            time.sleep(args.delay)

    print("-" * 65)
    print(f"[SELESAI] {ok_count}/{len(to_send)} paket JSON berhasil diterima oleh server Rafael.")


if __name__ == "__main__":
    main()
