"""
Modul Verifikasi Hilir Biometrik Tandan Sawit (Set-to-Set Cosine Similarity)
Selaras dengan arsitektur PALMTAG (Ambang keputusan >= 85% VERIFIED, < 2 detik).
0 ketergantungan pustaka eksternal.
"""

import json
import math
import time
from typing import Any, Dict, List, Optional, Sequence, Union

from .database import db_transaction
from .geospatial import compute_estate_polygon, encode_geohash, point_in_polygon

VERIFIED_THRESHOLD = 0.85
AMBIGUOUS_THRESHOLD = 0.60


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Menghitung Cosine Similarity terstandarisasi pada rentang [0.0, 1.0]."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0

    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for a, b in zip(vec_a, vec_b):
        fa, fb = float(a), float(b)
        dot += fa * fb
        norm_a += fa * fa
        norm_b += fb * fb

    denom = math.sqrt(norm_a) * math.sqrt(norm_b)
    if denom <= 1e-12:
        return 0.0
    score = dot / denom
    return max(0.0, min(1.0, score))


def _normalize_vector_set(raw: Union[Sequence[float], Sequence[Sequence[float]]]) -> List[List[float]]:
    """Mengubah input vektor tunggal [f1..fn] atau multi-sudut [[f1..fn], ...] menjadi himpunan vektor."""
    if not raw:
        return []
    first = raw[0]
    if isinstance(first, (list, tuple)):
        return [[float(x) for x in v] for v in raw if v]  # type: ignore[arg-type]
    return [[float(x) for x in raw]]  # type: ignore[arg-type]


def set_to_set_similarity(
    query_set: Union[Sequence[float], Sequence[Sequence[float]]],
    gallery_set: Union[Sequence[float], Sequence[Sequence[float]]],
) -> float:
    """
    Menghitung Set-to-Set Cosine Similarity maksimum antar-frame putaran tandan
    agar invarian terhadap perubahan sudut rotasi di stasiun sortasi PKS.
    """
    q_vecs = _normalize_vector_set(query_set)
    g_vecs = _normalize_vector_set(gallery_set)
    if not q_vecs or not g_vecs:
        return 0.0

    best = 0.0
    for q in q_vecs:
        for g in g_vecs:
            sim = cosine_similarity(q, g)
            if sim > best:
                best = sim
    return round(best, 6)


def classify_verification(
    similarity_score: float,
    geofence_valid: bool = True,
    threshold: float = VERIFIED_THRESHOLD,
    ambiguous_floor: float = AMBIGUOUS_THRESHOLD,
) -> Dict[str, str]:
    """
    Memetakan skor kemiripan & validitas poligon EUDR ke 3 State Stock & Flow PALMTAG:
    - >= 0.85 (& di dalam poligon) -> VERIFIED (100% Legal EUDR)
    - 0.60 .. 0.84                 -> AMBIGUOUS (Re-Scan / Putar Ulang 2-3 Detik)
    - < 0.60 atau luar poligon     -> UNRECOGNIZED (Karantina Manual)
    """
    if not geofence_valid:
        return {
            "verification_status": "UNRECOGNIZED",
            "decision": "REJECTED_OUT_OF_EUDR_POLYGON",
        }
    if similarity_score >= threshold:
        return {
            "verification_status": "VERIFIED",
            "decision": "LEGAL_EUDR_APPROVED",
        }
    if similarity_score >= ambiguous_floor:
        return {
            "verification_status": "AMBIGUOUS",
            "decision": "RESCAN_ROTATION_PROMPT",
        }
    return {
        "verification_status": "UNRECOGNIZED",
        "decision": "QUARANTINE_MANUAL_INSPECTION",
    }


def verify_bunch_against_db(
    payload: Dict[str, Any],
    db_path: Optional[str] = None,
    threshold: float = VERIFIED_THRESHOLD,
) -> Dict[str, Any]:
    """
    Memverifikasi sampel tandan di TPH / Stasiun Sortasi PKS terhadap pangkalan data Bio-UID
    menggunakan Geofence Candidate Filtering + Set-to-Set Cosine Similarity, lalu mencatatnya
    ke tabel `fruit_observations` tanpa membuat identitas ganda.
    """
    t0 = time.perf_counter()
    raw_query = (
        payload.get("fingerprint_frames")
        or payload.get("fingerprint")
        or payload.get("biometric_features")
    )
    if not raw_query:
        raise ValueError("Payload verifikasi wajib menyertakan 'fingerprint' atau 'fingerprint_frames'.")

    candidate_id = payload.get("candidate_id") or payload.get("local_id")
    candidate_uid = payload.get("bio_uid")
    source_media = str(payload.get("source_media") or "sortasi_pks_stream")

    with db_transaction(db_path) as (_, cursor):
        cursor.execute(
            "SELECT bio_uid, local_id, latitude, longitude, canopy_position, ripeness, status, feature_vector "
            "FROM fruit_bunches ORDER BY local_id ASC"
        )
        all_rows = cursor.fetchall()

    if not all_rows:
        return {
            "verification_status": "UNRECOGNIZED",
            "decision": "EMPTY_DATABASE",
            "similarity_score": 0.0,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    estate_poly = compute_estate_polygon([(r[2], r[3]) for r in all_rows])

    # Geofence / Candidate Scoping jika petugas memilih kandidat tertentu
    scoped_rows = all_rows
    if candidate_uid:
        filtered = [r for r in all_rows if r[0] == candidate_uid]
        if filtered:
            scoped_rows = filtered
    elif candidate_id:
        filtered = [r for r in all_rows if r[1] == candidate_id]
        if filtered:
            scoped_rows = filtered

    best_row = None
    best_score = -1.0
    for row in scoped_rows:
        feat_json = row[7]
        if not feat_json:
            continue
        try:
            stored_vec = json.loads(feat_json)
        except (ValueError, TypeError):
            continue
        score = set_to_set_similarity(raw_query, stored_vec)
        if score > best_score:
            best_score = score
            best_row = row

    best_score = max(0.0, best_score)
    if best_row is not None:
        m_uid, m_lid, m_lat, m_lon, m_canopy, m_rip, m_status, _ = best_row
        in_poly = point_in_polygon(m_lat, m_lon, estate_poly)
        verdict = classify_verification(best_score, geofence_valid=in_poly, threshold=threshold)
        matched_uid = m_uid if verdict["verification_status"] == "VERIFIED" else m_uid
        ghash = encode_geohash(m_lat, m_lon, precision=9)
    else:
        m_uid = m_lid = m_canopy = m_rip = m_status = ghash = None
        in_poly = False
        verdict = classify_verification(0.0, geofence_valid=False, threshold=threshold)
        matched_uid = None

    # Catat ke riwayat pengamatan (fruit_observations)
    with db_transaction(db_path) as (_, cursor):
        cursor.execute(
            """
            INSERT INTO fruit_observations
            (bio_uid, local_id, candidate_id, similarity_score, verification_status, source_media)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                matched_uid,
                str(candidate_id or m_lid or "SAMPLE_PKS"),
                str(m_lid or candidate_id or "-"),
                round(best_score, 4),
                verdict["verification_status"],
                source_media,
            ),
        )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    return {
        "verification_status": verdict["verification_status"],
        "decision": verdict["decision"],
        "similarity_score": round(best_score, 4),
        "similarity_pct": round(best_score * 100.0, 2),
        "threshold": threshold,
        "geofence_valid": in_poly,
        "matched_bio_uid": m_uid,
        "matched_local_id": m_lid,
        "canopy_position": m_canopy,
        "geohash": ghash,
        "ripeness": m_rip,
        "status": m_status,
        "candidates_checked": len(scoped_rows),
        "elapsed_ms": elapsed_ms,
    }
