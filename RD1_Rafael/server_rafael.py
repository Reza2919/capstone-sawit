"""
====================================================================
SERVER RAFAEL - Backend Penerima Data (Yustianas/Rombon + Reza)
& Pengelola KTP Digital Sawit (Bio-UID)
====================================================================
0 install library eksternal — langsung jalankan:
    python server_rafael.py

Endpoint:
- POST /                (atau /api/yustianas, /api/rombon, /api/spatial)
                        -> Terima JSON spasial dari Yustianas (Rombon),
                           simpan ke data_dari_yustianas.jsonl & SQLite.
- POST /api/reza        -> Terima JSON dari Reza, gabungkan otomatis
                           dengan data spasial Rombon, cetak Bio-UID.
- GET  /                (atau /api/status)
                        -> Lihat ringkasan KTP Digital & data masuk.
- GET  /api/geojson     -> Ekspor & tampilkan GeoJSON EUDR terbaru.
"""

import argparse
import json
import os
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional

from core.database import DEFAULT_DB_PATH, db_transaction, init_database
from core.exporter import export_to_geojson
from core.importer import (
    ensure_tables,
    get_system_summary,
    process_batch_entries,
    process_entry,
    record_spatial_telemetry,
)
from core.verifier import verify_bunch_against_db
from sync_to_haqi import HAQI_API_URL, kirim_ke_haqi

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
YUSTIANAS_LOG_PATH = os.path.join(BASE_DIR, "data_dari_yustianas.jsonl")
REZA_LOG_PATH = os.path.join(BASE_DIR, "data_dari_reza.jsonl")


def get_local_ip() -> str:
    """Mendeteksi IP lokal laptop agar mudah dibagikan ke Rombon/Reza."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(("8.8.8.8", 80))
        ip = sock.getsockname()[0]
        sock.close()
        return ip
    except OSError:
        return "127.0.0.1"


def push_realtime_async(haqi_payload: Dict[str, Any], haqi_url: Optional[str]) -> None:
    """Mengirim Bio-UID ke backend Haqi secara non-blocking di background thread."""
    if not haqi_url:
        return

    def _worker() -> None:
        status, resp = kirim_ke_haqi(haqi_payload, url=haqi_url)
        uid_short = str(haqi_payload.get("bio_uid", ""))[:8]
        lid = haqi_payload.get("local_id", "-")
        if status in (200, 201):
            print(f" -> [REAL-TIME -> HAQI] SUKSES HTTP {status} ✅ ({lid} | {uid_short}...) | {resp}")
        else:
            print(f" -> [REAL-TIME -> HAQI] Gagal kirim ({lid}): status={status}, info={resp}")

    threading.Thread(target=_worker, daemon=True).start()


def make_handler(db_path: str, jsonl_path: str, haqi_url: Optional[str] = None):
    """Membuat class HTTP handler yang terikat ke path DB, log, dan URL Haqi."""

    class RafaelHandler(BaseHTTPRequestHandler):
        def _send_json(self, status_code: int, data: Any) -> None:
            body = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")
            self.send_response(status_code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self) -> None:
            self._send_json(200, {"status": "OK"})

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            try:
                if path in ("/", "/api/status", "/api/ktp"):
                    summary = get_system_summary(db_path=db_path)
                    self._send_json(200, {"status": "ONLINE", **summary})
                elif path == "/api/geojson":
                    res = export_to_geojson(db_path=db_path)
                    with open(res["output_file"], "r", encoding="utf-8") as f:
                        geojson_obj = json.load(f)
                    self._send_json(200, geojson_obj)
                elif path == "/api/history":
                    with db_transaction(db_path) as (_, cur):
                        rows = cur.execute(
                            "SELECT id, bio_uid, local_id, canopy_position, old_ripeness, new_ripeness, "
                            "old_status, new_status, source_media, updated_at "
                            "FROM maintenance_history ORDER BY id DESC LIMIT 100"
                        ).fetchall()
                    history = [
                        {
                            "id": r[0],
                            "bio_uid": r[1],
                            "local_id": r[2],
                            "canopy_position": r[3],
                            "old_ripeness": r[4],
                            "new_ripeness": r[5],
                            "old_status": r[6],
                            "new_status": r[7],
                            "source_media": r[8],
                            "updated_at": r[9],
                        }
                        for r in rows
                    ]
                    self._send_json(200, {"status": "OK", "total": len(history), "history": history})
                else:
                    self._send_json(404, {"error": f"Endpoint tidak ditemukan: {path}"})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            try:
                length = int(self.headers.get("Content-Length", 0))
                if length <= 0:
                    self._send_json(400, {"error": "Body JSON kosong"})
                    return

                raw_body = self.rfile.read(length).decode("utf-8")
                payload = json.loads(raw_body)
            except (ValueError, UnicodeDecodeError) as exc:
                self._send_json(400, {"error": f"Format JSON tidak valid: {exc}"})
                return

            try:
                if path in ("/", "/api/yustianas", "/api/rombon", "/api/spatial"):
                    if not isinstance(payload, dict):
                        self._send_json(400, {"error": "Payload Yustianas harus berupa JSON object"})
                        return

                    # 1. Simpan log mentah .jsonl (sesuai protokol dari Rombon)
                    with open(jsonl_path, "a", encoding="utf-8") as f:
                        f.write(json.dumps(payload, ensure_ascii=False) + "\n")

                    # 2. Simpan ke SQLite & cetak Bio-UID otomatis + kirim real-time ke Haqi
                    result = record_spatial_telemetry(payload, db_path=db_path)
                    print(
                        f"[DITERIMA DARI YUSTIANAS] Pohon: {result['tree_id']} | "
                        f"Posisi: {result['cartesian_id']} | "
                        f"GPS: ({result['latitude']}, {result['longitude']})"
                    )
                    if "bio_uid" in result:
                        print(f" -> [BIO-UID DICETAK] {result['bio_uid']} ({result['passport_status']})")
                    if "haqi_payload" in result and haqi_url:
                        push_realtime_async(result["haqi_payload"], haqi_url)
                        result["haqi_sync"] = f"QUEUED -> {haqi_url}"

                    self._send_json(200, result)

                elif path in ("/api/reza", "/api/fusion"):
                    items = payload if isinstance(payload, list) else [payload]

                    # Simpan backup log mentah dari Reza ke data_dari_reza.jsonl (tanpa bloat base64 karena foto masuk uploads/)
                    reza_log_dir = os.path.dirname(db_path) if db_path else BASE_DIR
                    reza_jsonl = os.path.join(reza_log_dir, "data_dari_reza.jsonl")
                    with open(reza_jsonl, "a", encoding="utf-8") as f:
                        for it in items:
                            if isinstance(it, dict):
                                log_copy = {k: v for k, v in it.items() if k != "image_base64"}
                                if "image_base64" in it and it["image_base64"]:
                                    log_copy["has_image_base64"] = True
                                f.write(json.dumps(log_copy, ensure_ascii=False) + "\n")

                    results = (
                        process_batch_entries(items, db_path=db_path)
                        if len(items) > 1
                        else [process_entry(items[0], db_path=db_path, ignore_canopy_template=True)]
                    )
                    for res in results:
                        if "haqi_payload" in res and haqi_url:
                            push_realtime_async(res["haqi_payload"], haqi_url)
                    distinct_uids = len({r.get("bio_uid") for r in results if r.get("bio_uid")})
                    print(
                        f"[DITERIMA DARI REZA] {len(results)} entri diproses -> "
                        f"tersebar ke {distinct_uids} Bio-UID unik"
                    )
                    self._send_json(
                        200,
                        {
                            "status": "OK",
                            "total_processed": len(results),
                            "distinct_bio_uids_updated": distinct_uids,
                            "results": results,
                        },
                    )

                elif path == "/api/verify":
                    if not isinstance(payload, dict):
                        self._send_json(400, {"error": "Payload verifikasi harus berupa JSON object"})
                        return
                    ver_res = verify_bunch_against_db(payload, db_path=db_path)
                    print(
                        f"[VERIFIKASI PKS] Kandidat={ver_res.get('matched_local_id')} | "
                        f"Similarity={ver_res.get('similarity_pct')}% -> {ver_res.get('verification_status')}"
                    )
                    self._send_json(200, ver_res)

                else:
                    self._send_json(404, {"error": f"Endpoint POST tidak ditemukan: {path}"})
            except Exception as exc:
                self._send_json(500, {"error": str(exc)})

        def log_message(self, format: str, *args: Any) -> None:
            # Ringkas log akses HTTP agar terminal tetap bersih
            print(f"[HTTP] {self.address_string()} - {format % args}")

    return RafaelHandler


def start_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    db_path: Optional[str] = None,
    jsonl_path: Optional[str] = None,
    haqi_url: Optional[str] = HAQI_API_URL,
) -> None:
    target_db = db_path or DEFAULT_DB_PATH
    target_jsonl = jsonl_path or YUSTIANAS_LOG_PATH

    init_database(target_db)
    ensure_tables(target_db)

    handler_cls = make_handler(target_db, target_jsonl, haqi_url=haqi_url)
    server = ThreadingHTTPServer((host, port), handler_cls)
    local_ip = get_local_ip()

    print("=" * 65)
    print("  SERVER RAFAEL AKTIF — REAL-TIME BIO-UID & HAQI RELAY")
    print("=" * 65)
    print(f"  Lokal     : http://127.0.0.1:{port}")
    print(f"  Jaringan  : http://{local_ip}:{port}  <-- (Kasih IP ini ke Rombon/Reza)")
    print(f"  Relay Haqi: {haqi_url or 'NONAKTIF'}")
    print(f"  Database  : {target_db}")
    print(f"  Log Rombon: {target_jsonl}")
    print("-" * 65)
    print("  Endpoint siap:")
    print("   - POST /               (Terima Rombon -> Cetak/Update Bio-UID -> Kirim ke Haqi)")
    print("   - POST /api/reza       (Terima Reza   -> Sebar ke 86 Tandan   -> Kirim ke Haqi)")
    print("   - POST /api/verify     (Verifikasi Sortasi PKS Cosine >= 85% + Geofence EUDR)")
    print("   - GET  /               (Cek ringkasan 86 KTP, distribusi kematangan & log)")
    print("   - GET  /api/history    (Riwayat perubahan pemeliharaan kematangan kebun)")
    print("   - GET  /api/geojson    (Unduh GeoJSON EUDR Poligon Riau + Geohash 9-char)")
    print("=" * 65)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[!] Server dihentikan.")
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Server API Rafael (Bio-UID & Real-Time Relay ke Haqi)")
    parser.add_argument("--host", default="0.0.0.0", help="Host bind (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Port server (default: 8000)")
    parser.add_argument("--db", default=None, help="Path file database SQLite opsional")
    parser.add_argument(
        "--haqi-url",
        default=HAQI_API_URL,
        help=f"URL POST /api/ingest/tbs milik Haqi (default: {HAQI_API_URL})",
    )
    args = parser.parse_args()

    start_server(host=args.host, port=args.port, db_path=args.db, haqi_url=args.haqi_url)
