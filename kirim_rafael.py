"""Kirim registrasi Rafael: ID, foto dan prediksi kematangan saja.

Tanpa --send, hanya siapkan JSON lokal. Koordinat dipasangkan oleh Rombon.
Fingerprint tetap tersimpan pada referensi biometrik lokal.
"""
import argparse
import base64
import json
from pathlib import Path
import urllib.error
import urllib.request


BASE = Path(__file__).resolve().parent / "sawit_biometrik"
DEMO = BASE / "output_web_demo_20261208"


def canonical_ripeness(value):
    aliases = {
        "MATANG": "matang", "MASAK": "matang", "RIPE": "matang",
        "UNRIPE": "belum matang", "UNDERRIPE": "belum matang",
        "MENTAH": "belum matang", "BELUM MATANG": "belum matang",
        "BELUM_MATANG": "belum matang", "KURANG MASAK": "belum matang",
        "OVERRIPE": "terlalu matang", "TERLALU MATANG": "terlalu matang",
        "TERLALU_MATANG": "terlalu matang", "TERLALU MASAK": "terlalu matang",
    }
    key = value.strip().upper() if isinstance(value, str) else ""
    if key not in aliases:
        raise ValueError("Prediksi kematangan belum tersedia; tinjau foto sebelum dikirim")
    return aliases[key]


def prepare_payloads(sources=None):
    sources = sources if sources is not None else [
        (BASE / "output_handoff_runtime_20261206/portable check location v2/jobs/register/export/registration.json",
         BASE / "foto_pendaftaran"),
        (DEMO / "registration_api_TBS_003_012.json", DEMO / "cropped_photos"),
    ]
    payloads, seen = [], set()
    for source, photo_dir in sources:
        for row in json.loads(source.read_text(encoding="utf-8")):
            uid = row["local_id"]
            if not isinstance(uid, str) or not uid.strip() or uid in seen:
                raise ValueError("ID kosong atau duplikat: " + str(uid))
            media = Path(row["source_media"])
            if media.name != row["source_media"]:
                raise ValueError("source_media harus nama file lokal")
            ripeness = canonical_ripeness(row.get("ripeness"))
            image = (photo_dir / media).read_bytes()
            if not image:
                raise ValueError("Foto kosong: " + str(media))
            payloads.append({
                "mode": "REGISTRATION",
                "local_id": uid,
                "image_base64": base64.b64encode(image).decode("ascii"),
                "ripeness": ripeness,
            })
            seen.add(uid)
    return payloads


def validate_registration_response(body, local_id, seen_uids):
    """HTTP 200 saja belum membuktikan pemetaan passport benar."""
    if not isinstance(body, dict) or body.get("status") != "OK":
        raise ValueError("API tidak mengonfirmasi status OK")
    rows = body.get("results", [])
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError("Satu registrasi harus mendapat tepat satu hasil")
    row = rows[0]
    if row.get("local_id") != local_id:
        raise ValueError("ID atau jenis hasil API berbeda dari registrasi yang dikirim")
    allowed = {
        "REGISTER_PASSPORT": {"PASSPORT_CREATED", "EXISTING_REUSED"},
        "UPDATE_MAINTENANCE": {"MAINTENANCE_UPDATED"},
    }
    if row.get("status") not in allowed.get(row.get("action"), set()):
        raise ValueError("Registrasi belum dikonfirmasi API")
    if row.get("action") == "UPDATE_MAINTENANCE" and row.get("requested_id") != local_id:
        raise ValueError("requested_id hasil maintenance berbeda dari ID yang dikirim")
    uid = row.get("bio_uid")
    if not isinstance(uid, str) or not uid.strip():
        raise ValueError("Bio-UID tidak tersedia pada respons registrasi")
    previous = seen_uids.get(uid)
    if previous is not None and previous != local_id:
        raise ValueError(f"Bio-UID collision: {local_id} dan {previous} mendapat {uid}")
    haqi = row.get("haqi_payload", {})
    if haqi and (haqi.get("local_id") != local_id or haqi.get("bio_uid") != uid):
        raise ValueError("Identitas haqi_payload berbeda dari hasil registrasi")
    seen_uids[uid] = local_id
    return uid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", help="Endpoint Rafael saat ini; wajib bersama --send")
    parser.add_argument("--send", action="store_true", help="Kirim satu objek per POST")
    parser.add_argument("--batch", type=Path, help="JSON registrasi lokal; kirim hanya batch ini")
    parser.add_argument("--photos", type=Path, help="Folder foto batch; default cropped_photos di sebelah JSON")
    parser.add_argument("--output", type=Path, required=True, help="Folder hasil baru")
    args = parser.parse_args()
    if args.send and not args.url:
        parser.error("--send memerlukan --url")
    if args.photos and not args.batch:
        parser.error("--photos memerlukan --batch")
    sources = [(args.batch, args.photos or args.batch.parent / "cropped_photos")] if args.batch else None
    payloads = prepare_payloads(sources)  # Validasi seluruh foto sebelum mengirim apa pun.
    if not payloads:
        parser.error("Batch registrasi kosong")
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "registration.json").write_text(
        json.dumps(payloads, indent=2, allow_nan=False), encoding="utf-8")
    summary = {"mode": "SEND" if args.send else "PREPARE_ONLY", "prepared": len(payloads),
               "fields": list(payloads[0]), "results": [],
               "note": "Foto web merupakan demo internet; asal foto dicatat terpisah. Kematangan adalah prediksi. Koordinat dari Rombon."}
    failed = False
    seen_uids = {}
    if args.send:
        for payload in payloads:
            uid = payload["local_id"]
            request = urllib.request.Request(args.url, data=json.dumps(payload).encode("utf-8"),
                                             headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    status, body = response.status, response.read().decode("utf-8")
                result = {"local_id": uid, "http_status": status, "body": body}
                try:
                    result["bio_uid"] = validate_registration_response(json.loads(body), uid, seen_uids)
                    result["registration_confirmed"] = True
                except (ValueError, TypeError, KeyError, AttributeError) as error:
                    result["registration_confirmed"] = False
                    result["validation_error"] = str(error)
                    failed = True
            except urllib.error.HTTPError as error:
                result = {"local_id": uid, "http_status": error.code,
                          "body": error.read().decode("utf-8", errors="replace")}
                failed = True
            except Exception as error:
                result = {"local_id": uid, "http_status": None, "error": str(error),
                          "delivery": "UNKNOWN; periksa server sebelum mengulang"}
                failed = True
            (args.output / (uid + "_response.json")).write_text(json.dumps(result, indent=2), encoding="utf-8")
            summary["results"].append({k: v for k, v in result.items() if k != "body"})
            print(uid, "HTTP", result["http_status"], flush=True)
            if result.get("validation_error"):
                print("STOP:", result["validation_error"], flush=True)
            if failed:
                break  # Jangan ulang otomatis atau teruskan setelah gagal.
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Disiapkan:", len(payloads), "| Folder:", args.output.resolve())
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
