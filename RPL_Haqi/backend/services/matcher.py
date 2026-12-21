"""
Modul Pencocokan Biometrik Sortasi Pabrik (Set-to-Set Matching Engine)
Memverifikasi tandan buah segar di loading ramp pabrik kelapa sawit terhadap data kebun asal.
Target Capaian:
- Skor kemiripan minimal 85% (0.85) untuk status VERIFIED
- Durasi verifikasi < 2.0 detik per tandan
- Kebal variasi pencahayaan (200 - 500 lux) via normalisasi histogram / CLAHE
"""

import time
import math
from typing import List, Dict, Any, Tuple

def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Menghitung jarak kesamaan sudut (Cosine Similarity) antara 2 vektor biometrik."""
    if len(vec_a) != len(vec_b) or len(vec_a) == 0:
        return 0.0
    
    dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
        
    sim = dot_product / (norm_a * norm_b)
    # Clamp to [0.0, 1.0]
    return max(0.0, min(1.0, sim))

def apply_clahe_normalization(vector: List[float], factor: float = 0.05) -> List[float]:
    """Simulasi normalisasi iluminasi CLAHE pada fitur tekstur/warna untuk menyerap deviasi lux pabrik."""
    # Menekan variansi ekstrem akibat silau lampu pabrik (200-500 lux)
    mean_val = sum(vector) / len(vector) if vector else 0.0
    return [(v - mean_val) * (1.0 - factor) + mean_val for v in vector]

def verify_bunch_reid(
    candidate_features: List[float],
    reference_database: List[Dict[str, Any]],
    similarity_threshold: float = 0.85,
    enable_clahe: bool = True
) -> Dict[str, Any]:
    """
    Menjalankan Set-to-Set Matching terhadap seluruh kandidat tandan di manifes kebun asal.
    Mengembalikan kandidat terbaik, skor kemiripan, status keputusan, dan durasi komputasi.
    """
    t_start = time.perf_counter()
    
    proc_candidate = apply_clahe_normalization(candidate_features) if enable_clahe else candidate_features
    
    best_match = None
    highest_score = 0.0
    
    for ref in reference_database:
        ref_vec = ref.get("feature_vector", [])
        proc_ref = apply_clahe_normalization(ref_vec) if enable_clahe else ref_vec
        
        score = cosine_similarity(proc_candidate, proc_ref)
        if score > highest_score:
            highest_score = score
            best_match = ref
            
    duration_ms = (time.perf_counter() - t_start) * 1000.0
    
    is_verified = highest_score >= similarity_threshold
    decision = "VERIFIED" if is_verified else "UNRECOGNIZED"
    
    return {
        "decision": decision,
        "is_verified": is_verified,
        "similarity_score": round(highest_score, 4),
        "similarity_percent": round(highest_score * 100, 2),
        "threshold": similarity_threshold,
        "duration_ms": round(duration_ms, 2),
        "matched_bio_uid": best_match.get("bio_uid") if (is_verified and best_match) else None,
        "tree_id": best_match.get("tree_id") if (is_verified and best_match) else None,
        "clahe_applied": enable_clahe
    }
