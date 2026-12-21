"""
Server Lokal Simulasi 2D SC 2 (http://127.0.0.1:8080)
Menyajikan antarmuka Simulasi 2D + Relay POST JSON ke Server Rafael (Anti-CORS).

Jalankan:
  python tools/sim2d_live_server.py
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
HTML_FILE = TOOLS_DIR / "sim2d_live.html"
BACKUP_JSONL = TOOLS_DIR.parent / "experiments" / "results" / "sim2d_sent_log.jsonl"
PORT = 8080


class Sim2DHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # rapikan log terminal

    def _send_json(self, code: int, obj: dict) -> None:
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            html = HTML_FILE.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        if self.path != "/api/relay-rafael":
            self._send_json(404, {"ok": False, "error": "Not found"})
            return
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        target_url = body.get("target_url", "http://172.20.10.4:8000/")
        payload = body.get("payload", {})

        # Simpan backup lokal .jsonl
        BACKUP_JSONL.parent.mkdir(parents=True, exist_ok=True)
        with open(BACKUP_JSONL, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload) + "\n")

        req = urllib.request.Request(
            target_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        tid = payload.get("tree_id", "-")
        cid = payload.get("cartesian_id", "-")
        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                txt = resp.read().decode("utf-8", errors="replace")
                try:
                    parsed = json.loads(txt)
                except Exception:
                    parsed = {"raw": txt}
                print(f"[RELAY -> RAFAEL OK] {tid} ({cid}) -> {parsed}")
                self._send_json(200, {"ok": True, "rafael_response": parsed})
        except Exception as e:
            print(f"[RELAY -> RAFAEL GAGAL] {tid} ({cid}) -> {e}")
            self._send_json(200, {"ok": False, "error": str(e)})


def main() -> None:
    print("=" * 64)
    print(f"  PALMTAG SC 2 — SIMULASI 2D LIVE SERVER")
    print(f"  Buka di Browser : http://127.0.0.1:{PORT}")
    print(f"  Target Rafael   : http://172.20.10.4:8000/")
    print("=" * 64)
    ThreadingHTTPServer(("127.0.0.1", PORT), Sim2DHandler).serve_forever()


if __name__ == "__main__":
    main()
