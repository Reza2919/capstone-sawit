"""
Worker JSON-RPC Persistent (stdin/stdout) agar server.js (Node.js) juga dapat
menjalankan OpenCV RootSIFT + RANSAC secara instan tanpa overhead cold-start Python.
"""

from __future__ import annotations

import json
import os
import sys

SERVICES_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(SERVICES_DIR)
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from services.mill_scanner import (
    execute_scan,
    list_quick_samples,
    load_scan_history,
    preview_sift,
    probe_webcam,
    review_scan_entry,
    save_webcam_demo_photos,
)


def handle_cmd(req: dict) -> dict:
    action = req.get("action")
    params = req.get("params") or {}

    if action == "samples":
        return {"samples": list_quick_samples(params.get("tbs_records") or [])}
    if action == "history":
        hist = load_scan_history()
        return {
            "scans": hist,
            "summary": {
                "total": len(hist),
                "verified": sum(1 for x in hist if x.get("keputusan") == "TERVERIFIKASI"),
                "manual": sum(1 for x in hist if x.get("keputusan") == "PERLU_CEK_MANUAL"),
                "rejected": sum(1 for x in hist if x.get("keputusan") == "TIDAK_TERVERIFIKASI"),
            },
        }
    if action == "probe":
        return probe_webcam(params.get("session_id") or "default", params["frame_base64"])
    if action == "preview_sift":
        return preview_sift(params["image_base64"])
    if action == "register_webcam":
        cover_url, extra = save_webcam_demo_photos(params["bio_uid"], params["photos"])
        return {"cover_url": cover_url, "extra_photos": extra}
    if action == "scan":
        return execute_scan(
            tbs_records=params.get("tbs_records") or [],
            frames_base64=params.get("frames_base64"),
            image_base64=params.get("image_base64"),
            sample_bio_uid=params.get("sample_bio_uid"),
            negative_test=bool(params.get("negative_test", False)),
        )
    if action == "review":
        return review_scan_entry(
            scan_id=int(params["scan_id"]),
            approve=bool(params["approve"]),
            catatan=params.get("catatan") or "",
        )
    raise ValueError(f"Unknown action: {action}")


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req_id = None
        try:
            req = json.loads(line)
            req_id = req.get("id")
            res = handle_cmd(req)
            out = {"id": req_id, "ok": True, "result": res}
        except Exception as exc:
            out = {"id": req_id, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
        sys.stdout.write(json.dumps(out) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
