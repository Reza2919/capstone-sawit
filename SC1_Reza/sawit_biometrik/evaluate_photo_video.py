"""Evaluasi identifikasi foto–video per track pada beberapa ambang cosine."""
import argparse
import json
from pathlib import Path


def evaluate(report, labels, thresholds):
    gallery = set(report["reference_bio_uids"])
    tracks = {str(track["track_id"]): track for track in report["tracks"]}
    if not tracks or tracks.keys() != labels.keys():
        raise ValueError("Label harus mencakup tepat semua track pada satu laporan video")
    if any(not isinstance(uid, str) or not uid.strip() for uid in labels.values()):
        raise ValueError("Setiap label harus berisi ID tandan fisik yang terverifikasi")
    results = []
    for threshold in thresholds:
        if not -1 <= threshold <= 1:
            raise ValueError("Ambang cosine harus berada di [-1, 1]")
        counts = dict(correct_match=0, wrong_match=0, missed_known=0,
                      correct_unknown=0, false_accept=0)
        for tid, track in tracks.items():
            actual = labels[tid]
            score = track["cosine_score"]
            predicted = track["best_reference_bio_uid"] if score is not None and score >= threshold else None
            if actual not in gallery:
                outcome = "correct_unknown" if predicted is None else "false_accept"
            elif predicted is None:
                outcome = "missed_known"
            else:
                outcome = "correct_match" if predicted == actual else "wrong_match"
            counts[outcome] += 1
        results.append({"threshold": threshold, **counts})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--matches", type=Path, required=True, help="video_photo_matches.json")
    parser.add_argument("--labels", type=Path, required=True, help="JSON track_id ke ID tandan fisik")
    parser.add_argument("--thresholds", type=float, nargs="+", required=True)
    args = parser.parse_args()
    report = json.loads(args.matches.read_text(encoding="utf-8"))
    labels = json.loads(args.labels.read_text(encoding="utf-8"))
    print(json.dumps(evaluate(report, labels, args.thresholds), indent=2))


if __name__ == "__main__":
    main()
