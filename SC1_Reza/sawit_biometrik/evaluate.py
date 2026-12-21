"""Evaluasi biometrik: FAR, FRR, EER, ROC, identifikasi, confusion matrix kematangan.

Langkah:
  1) python evaluate.py --make-template        -> buat output/ground_truth.csv (isi manual)
  2) isi kolom true_tbs_id (identitas fisik TBS) dan true_grade per track_id
  3) python evaluate.py                        -> tabel + grafik di output/eval/
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score

GRADES = ["MENTAH", "MATANG", "OVERRIPE"]


def load_data(npz_path, gt_path):
    d = np.load(npz_path, allow_pickle=False)
    df = pd.DataFrame({"frame": d["frame"], "track_id": d["track_id"],
                       "pred_grade": d["grade"], "passport": d["passport"]})
    vecs = d["vec"].astype(np.float32)
    d.close()

    gt = pd.read_csv(gt_path)
    df["true_id"] = None
    df["true_grade"] = None
    for _, r in gt.iterrows():
        m = df["track_id"] == r["track_id"]
        if "frame_start" in gt.columns and pd.notna(r.get("frame_start")):
            m &= df["frame"] >= r["frame_start"]
        if "frame_end" in gt.columns and pd.notna(r.get("frame_end")):
            m &= df["frame"] <= r["frame_end"]
        if pd.notna(r.get("true_tbs_id")):
            df.loc[m, "true_id"] = str(r["true_tbs_id"])
        if pd.notna(r.get("true_grade")):
            df.loc[m, "true_grade"] = str(r["true_grade"]).upper()
    return df, vecs


def make_template(npz_path, out_csv):
    if os.path.exists(out_csv):
        raise FileExistsError(f"Ground truth sudah ada, tidak ditimpa: {out_csv}")
    os.makedirs(os.path.dirname(os.path.abspath(out_csv)), exist_ok=True)
    d = np.load(npz_path, allow_pickle=False)
    tids = sorted(set(d["track_id"].tolist()))
    d.close()
    pd.DataFrame({"track_id": tids, "true_tbs_id": "", "true_grade": "",
                  "frame_start": "", "frame_end": ""}).to_csv(out_csv, index=False)
    print(f"[OK] template ground truth: {out_csv}  ({len(tids)} track)")


def pair_scores(df, vecs, max_per_id, cross_track_only, seed=42):
    rng = np.random.default_rng(seed)
    keep = []
    for _, g in df[df["true_id"].notna()].groupby("true_id"):
        idx = g.index.to_numpy()
        keep.extend(rng.choice(idx, min(len(idx), max_per_id), replace=False))
    keep = np.array(sorted(keep), dtype=np.int64)
    sub = df.loc[keep]
    V = vecs[keep]
    ids = sub["true_id"].to_numpy()
    trk = sub["track_id"].to_numpy()

    S = V @ V.T
    i, j = np.triu_indices(len(keep), k=1)
    same = ids[i] == ids[j]
    s = S[i, j]
    gen_mask = same & (trk[i] != trk[j]) if cross_track_only else same
    return s[gen_mask], s[~same]


def far_frr(gen, imp, thresholds):
    far = np.array([(imp >= t).mean() for t in thresholds])
    frr = np.array([(gen < t).mean() for t in thresholds])
    return far, frr


def identification(df, vecs, thr):
    """Closed-set: galeri tiap TBS berlabel; probe lain dapat berasal dari track sama."""
    lab = df[df["true_id"].notna()]
    gal_idx = lab.sort_values("frame").groupby("true_id").head(1).index
    gal_ids = lab.loc[gal_idx, "true_id"].to_numpy()
    G = vecs[gal_idx]
    probes = lab.drop(index=gal_idx)
    if probes.empty:
        return {}
    sims = vecs[probes.index] @ G.T
    best = sims.argmax(1)
    best_s = sims.max(1)
    true = probes["true_id"].to_numpy()
    pred = gal_ids[best]
    accepted = best_s >= thr
    correct = accepted & (pred == true)
    return {
        "threshold": thr,
        "n_probe": len(probes),
        "true_accept_rate": correct.mean(),
        "false_accept_wrong_id": (accepted & (pred != true)).mean(),
        "false_reject": (~accepted).mean(),
        "rank1_acc_no_threshold": (pred == true).mean(),
    }


def plot_all(gen, imp, thresholds, far, frr, eer_t, out_dir):
    plt.figure(figsize=(6, 4))
    plt.hist(imp, bins=60, alpha=0.6, density=True, label="Impostor")
    plt.hist(gen, bins=60, alpha=0.6, density=True, label="Genuine")
    plt.axvline(eer_t, color="k", ls="--", label=f"EER thr={eer_t:.2f}")
    plt.xlabel("Cosine similarity"); plt.ylabel("Densitas"); plt.legend()
    plt.title("Distribusi Skor Genuine vs Impostor"); plt.tight_layout()
    plt.savefig(f"{out_dir}/score_distribution.png", dpi=200); plt.close()

    plt.figure(figsize=(6, 4))
    plt.plot(thresholds, far, label="FAR"); plt.plot(thresholds, frr, label="FRR")
    plt.axvline(eer_t, color="k", ls="--")
    plt.xlabel("Threshold"); plt.ylabel("Rate"); plt.legend(); plt.grid(alpha=0.3)
    plt.title("FAR & FRR terhadap Threshold"); plt.tight_layout()
    plt.savefig(f"{out_dir}/far_frr_curve.png", dpi=200); plt.close()

    plt.figure(figsize=(5, 5))
    plt.plot(far, 1 - frr); plt.plot([0, 1], [0, 1], "k:")
    plt.xlabel("FAR"); plt.ylabel("TAR (1 - FRR)"); plt.grid(alpha=0.3)
    plt.title("Kurva ROC"); plt.tight_layout()
    plt.savefig(f"{out_dir}/roc_curve.png", dpi=200); plt.close()


def grading_eval(df, out_dir):
    g = df[df["true_grade"].notna()]
    if g.empty:
        print("[SKIP] true_grade kosong -> confusion matrix kematangan dilewati")
        return
    y, p = g["true_grade"], g["pred_grade"]
    unknown = (set(y) | set(p)) - set(GRADES)
    if unknown:
        raise ValueError(f"Label kematangan tidak dikenal: {sorted(unknown)}")
    cm = confusion_matrix(y, p, labels=GRADES)
    pd.DataFrame(cm, index=[f"true_{c}" for c in GRADES],
                 columns=[f"pred_{c}" for c in GRADES]).to_csv(f"{out_dir}/confusion_matrix_grade.csv")
    pd.DataFrame(classification_report(y, p, labels=GRADES, output_dict=True,
                                       zero_division=0)).T.to_csv(f"{out_dir}/classification_report_grade.csv")

    plt.figure(figsize=(5, 4))
    plt.imshow(cm, cmap="Blues")
    for a in range(len(GRADES)):
        for b in range(len(GRADES)):
            plt.text(b, a, cm[a, b], ha="center", va="center")
    plt.xticks(range(3), GRADES); plt.yticks(range(3), GRADES)
    plt.xlabel("Prediksi"); plt.ylabel("Aktual"); plt.title("Confusion Matrix Kematangan")
    plt.tight_layout(); plt.savefig(f"{out_dir}/confusion_matrix_grade.png", dpi=200); plt.close()
    print(f"[OK] akurasi kematangan = {(y == p).mean() * 100:.2f}% (n={len(g)})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", default="output/fingerprints.npz")
    ap.add_argument("--gt", default="output/ground_truth.csv")
    ap.add_argument("--out", default="output/eval")
    ap.add_argument("--max-per-id", type=int, default=60, help="sampel maks per TBS asli")
    ap.add_argument("--same-track-genuine", action="store_true",
                    help="izinkan pasangan genuine dari track yang sama (default: antar-track saja)")
    ap.add_argument("--thresholds", type=float, nargs="+", default=[0.78, 0.80, 0.82])
    ap.add_argument("--make-template", action="store_true")
    a = ap.parse_args()

    if not os.path.isfile(a.npz):
        ap.error(f"Fingerprint tidak ditemukan: {a.npz}. Jalankan pipeline dengan bobot dan video nyata terlebih dahulu.")
    if not a.make_template and not os.path.isfile(a.gt):
        ap.error(f"Ground truth tidak ditemukan: {a.gt}. Buat template lalu isi anotasi manual.")
    if a.max_per_id < 1:
        ap.error("--max-per-id harus >= 1")

    if a.make_template:
        make_template(a.npz, a.gt)
        return

    os.makedirs(a.out, exist_ok=True)
    df, vecs = load_data(a.npz, a.gt)
    n_lab = df["true_id"].notna().sum()
    print(f"[INFO] {len(df)} deteksi, {n_lab} berlabel, {df['true_id'].nunique()} TBS asli")

    gen, imp = pair_scores(df, vecs, a.max_per_id, not a.same_track_genuine)
    if len(gen) == 0 or len(imp) == 0:
        raise SystemExit("Pasangan genuine/impostor kosong. Pastikan ada TBS dengan >1 track "
                         "(atau pakai --same-track-genuine) dan minimal 2 TBS berbeda.")

    thr = np.linspace(0, 1, 1001)
    far, frr = far_frr(gen, imp, thr)
    k = int(np.argmin(np.abs(far - frr)))
    eer, eer_t = (far[k] + frr[k]) / 2, thr[k]
    auc = roc_auc_score(np.r_[np.ones(len(gen)), np.zeros(len(imp))], np.r_[gen, imp])

    rows = [{"threshold": round(eer_t, 3), "FAR": far[k], "FRR": frr[k], "note": "EER point"}]
    for t in a.thresholds:
        i = int(np.argmin(np.abs(thr - t)))
        rows.append({"threshold": t, "FAR": far[i], "FRR": frr[i], "note": "operating point"})
    summary = pd.DataFrame(rows)
    summary["TAR"] = 1 - summary["FRR"]
    summary.to_csv(f"{a.out}/far_frr_summary.csv", index=False)
    pd.DataFrame({"threshold": thr, "FAR": far, "FRR": frr}).to_csv(
        f"{a.out}/threshold_sweep.csv", index=False)

    ident = pd.DataFrame([identification(df, vecs, t) for t in a.thresholds])
    ident.to_csv(f"{a.out}/identification.csv", index=False)

    plot_all(gen, imp, thr, far, frr, eer_t, a.out)
    grading_eval(df, a.out)

    print(f"[OK] genuine={len(gen)}  impostor={len(imp)}  AUC={auc:.4f}")
    print(f"[OK] EER = {eer * 100:.2f}% @ threshold {eer_t:.3f}")
    print(summary.to_string(index=False))
    print(ident.to_string(index=False))
    print(f"[DONE] hasil di {a.out}/")


if __name__ == "__main__":
    main()
