"""HUD video: kartu glassmorphic dark-mode 3 baris + crosshair ROI."""
import cv2

GOLD = (0, 190, 255)     # outer box (BGR, oranye/gold)
CYAN = (255, 255, 0)     # inner core ROI
GREEN = (80, 220, 80)
FONT = cv2.FONT_HERSHEY_SIMPLEX


def draw_hud(frame, outer, core, lines, accent=GOLD):
    x1, y1, x2, y2 = outer
    cv2.rectangle(frame, (x1, y1), (x2, y2), accent, 2)
    cv2.rectangle(frame, core[:2], core[2:], CYAN, 1)

    cx, cy = (core[0] + core[2]) // 2, (core[1] + core[3]) // 2
    cv2.line(frame, (cx - 8, cy), (cx + 8, cy), CYAN, 1)
    cv2.line(frame, (cx, cy - 8), (cx, cy + 8), CYAN, 1)

    scale, thick, pad, lh = 0.45, 1, 6, 18
    width = max(cv2.getTextSize(t, FONT, scale, thick)[0][0] for t in lines) + 2 * pad
    height = lh * len(lines) + 2 * pad
    bx1 = max(0, min(x1, frame.shape[1] - width))
    by1 = y1 - height - 4
    if by1 < 0:                                   # kalau mepet atas, taruh di bawah box
        by1 = min(frame.shape[0] - height, y2 + 4)
    bx2, by2 = bx1 + width, by1 + height

    overlay = frame.copy()
    cv2.rectangle(overlay, (bx1, by1), (bx2, by2), (25, 25, 25), -1)
    cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)
    cv2.rectangle(frame, (bx1, by1), (bx2, by2), accent, 1)

    for i, t in enumerate(lines):
        cv2.putText(frame, t, (bx1 + pad, by1 + pad + lh * (i + 1) - 5),
                    FONT, scale, (240, 240, 240), thick, cv2.LINE_AA)
