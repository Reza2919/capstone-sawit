"""Presentation-only video layout: unobstructed image plus ordered detail cards."""
import cv2
import numpy as np

SIZE = (1920, 1080)
PANEL_X = 1376
FONT = cv2.FONT_HERSHEY_SIMPLEX
GOLD = (65, 190, 245)
GREEN = (112, 218, 116)
CYAN = (230, 185, 75)


def card_rects(count, height=1080):
    if not count:
        return []
    top, bottom, gap = 142, height - 64, 8
    row = min(154, (bottom - top - gap * (count - 1)) / count)
    return [(PANEL_X + 24, round(top + i * (row + gap)),
             SIZE[0] - 24, round(top + i * (row + gap) + row)) for i in range(count)]


def text(image, value, origin, scale=.65, color=(230, 235, 233), max_width=None, thick=1):
    value = str(value)
    if max_width:
        width = cv2.getTextSize(value, FONT, scale, thick)[0][0]
        if width > max_width:
            scale *= max_width / width
    cv2.putText(image, value, origin, FONT, scale, color, thick, cv2.LINE_AA)


def render(frame, entries, frame_index, fps, total):
    canvas = np.full((SIZE[1], SIZE[0], 3), (20, 27, 25), np.uint8)
    cv2.rectangle(canvas, (PANEL_X, 0), SIZE, (29, 38, 34), -1)
    text(canvas, 'AGROSAWIT', (28, 43), 1.0, GREEN, thick=2)
    text(canvas, 'Passport digital tandan buah sawit', (28, 74), .63)
    seconds = frame_index / max(fps, 1)
    duration = total / max(fps, 1)
    text(canvas, f'{int(seconds)//60:02d}:{int(seconds)%60:02d} / {int(duration)//60:02d}:{int(duration)%60:02d}', (1120, 49), .77)
    text(canvas, 'TANDAN PADA FRAME INI', (PANEL_X + 24, 45), .73, thick=2)
    text(canvas, f'{len(entries)} observasi | prediksi belum diverifikasi', (PANEL_X + 24, 80), .51)
    source_h, source_w = frame.shape[:2]
    scale = min((PANEL_X - 40) / source_w, (SIZE[1] - 162) / source_h)
    width, height = round(source_w * scale), round(source_h * scale)
    left = (PANEL_X - width) // 2
    top = 100 + (SIZE[1] - 162 - height) // 2
    canvas[top:top + height, left:left + width] = cv2.resize(frame, (width, height))
    ordered = sorted(entries, key=lambda e: (e.get('track_id') is None, e.get('track_id') or 0, e.get('detection_index', 0)))
    badges = []
    for entry, rect in zip(ordered, card_rects(len(ordered))):
        pending = entry.get('track_id') is None
        label = f"P{entry.get('detection_index', 0) + 1}" if pending else str(entry['track_id'])
        accepted = entry['passport'] != 'UNKNOWN'
        accent = CYAN if pending else GREEN if accepted else GOLD
        x1, y1, x2, y2 = [round(v * scale) for v in entry['outer']]
        x1 += left; x2 += left; y1 += top; y2 += top
        cv2.rectangle(canvas, (x1, y1), (x2, y2), accent, 2)
        # Only a short badge is drawn on the image; find a free label position.
        tag = 'P' + label[1:] if pending else '#' + label
        tw = cv2.getTextSize(tag, FONT, .62, 2)[0][0] + 14
        options = [(x1, y1 - 29), (x2 - tw, y1 - 29), (x1, y2 + 3), (x2 - tw, y2 + 3)]
        options += [(left + 8, top + i * 31) for i in range(len(ordered) + 1)]
        for bx, by in options:
            bx = max(left, min(left + width - tw, bx)); by = max(top, min(top + height - 27, by))
            candidate = (bx, by, bx + tw, by + 27)
            if all(candidate[2] <= b[0] or candidate[0] >= b[2] or candidate[3] <= b[1] or candidate[1] >= b[3] for b in badges):
                break
        badges.append(candidate)
        cv2.rectangle(canvas, candidate[:2], candidate[2:], (20, 27, 25), -1)
        text(canvas, tag, (bx + 6, by + 20), .62, accent, thick=2)
        cx1, cy1, cx2, cy2 = rect
        cv2.rectangle(canvas, (cx1, cy1), (cx2, cy2), (41, 52, 46), -1)
        cv2.rectangle(canvas, (cx1, cy1), (cx1 + 4, cy2), accent, -1)
        row_height = cy2 - cy1
        step = (row_height - 12) / 5
        font = min(.64, step / 32)
        grade = {'MENTAH': 'Kurang masak', 'MATANG': 'Masak', 'OVERRIPE': 'Terlalu masak'}.get(entry['grade'], 'Belum tersedia')
        metrics = entry.get('metrics')
        details = f'AR {metrics[0]:.2f} | Kontur {metrics[1]:.0f} | Tekstur {metrics[2]:.1f}' if metrics else ''
        lines = [f"{'PENDING' if pending else 'TRACK'} {label}  |  {entry['passport'] if accepted else 'Belum dikenali'}",
                 'Kematangan: ' + grade, f"Skor identitas: {entry['score']:.3f}",
                 'Belum terverifikasi' + (' | belum ada track' if pending else ''), details]
        for i, line in enumerate(lines):
            text(canvas, line, (cx1 + 15, round(cy1 + 8 + step * (i + 1))), font,
                 accent if i == 0 else (230, 235, 233), max_width=cx2 - cx1 - 28, thick=2 if i == 0 else 1)
    if not ordered:
        text(canvas, 'Belum ada observasi pada frame ini.', (PANEL_X + 24, 165), .58)
    text(canvas, 'Kotak dan nomor: observasi video | Hijau: kandidat identitas diterima | Kuning: belum dikenali', (28, SIZE[1] - 34), .54)
    text(canvas, 'Kematangan adalah prediksi model.', (PANEL_X + 24, SIZE[1] - 30), .49)
    return canvas
