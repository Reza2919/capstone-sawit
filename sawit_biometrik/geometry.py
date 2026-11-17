"""Filter geometri (human & leaf filter) dan dual-box cropping."""


def filter_and_inset(box, frame_w, frame_h, cfg):
    """Return outer box (x1,y1,x2,y2 int) setelah filter + inset, atau None jika ditolak."""
    x1, y1, x2, y2 = [float(v) for v in box]
    w, h = x2 - x1, y2 - y1
    if w <= 0 or h <= 0:
        return None

    ar = w / h
    if not (cfg.ar_min <= ar <= cfg.ar_max):          # manusia berdiri / pelepah lebar
        return None
    if (w * h) / (frame_w * frame_h) > cfg.max_area_ratio:  # kotak raksasa
        return None

    dx, dy = w * cfg.inset, h * cfg.inset             # tight inset margin
    x1, y1, x2, y2 = x1 + dx, y1 + dy, x2 - dx, y2 - dy
    x1, x2 = max(0, x1), min(frame_w - 1, x2)
    y1, y2 = max(0, y1), min(frame_h - 1, y2)
    if x2 - x1 < 8 or y2 - y1 < 8:
        return None
    return int(x1), int(y1), int(x2), int(y2)


def core_roi(outer, margin):
    """Inner core ROI: pangkas `margin` dari tiap sisi outer box ke pusat matriks buah."""
    x1, y1, x2, y2 = outer
    mw, mh = (x2 - x1) * margin, (y2 - y1) * margin
    return int(x1 + mw), int(y1 + mh), int(x2 - mw), int(y2 - mh)
