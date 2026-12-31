import sys
from pathlib import Path
import cv2
import numpy as np


def parse_box(args):
    for i, a in enumerate(args):
        if a == "--box" and i + 1 < len(args):
            return tuple(map(int, args[i + 1].split(",")))
    return None


def main():
    args = [a for a in sys.argv[1:]]
    box = parse_box(args)
    clean = []
    skip = False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "--box":
            skip = True
            continue
        clean.append(a)

    vid, out = clean[0], clean[1]
    start, end, step, cols = map(int, clean[2:6])

    cap = cv2.VideoCapture(vid)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open {vid}")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    end = min(end, total - 1)

    cells = []
    cell_w = 440
    for idx in range(start, end + 1, step):
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok:
            break
        if box:
            bx, by, bw, bh = box
            h, w = frame.shape[:2]
            x0, y0 = max(0, bx), max(0, by)
            x1, y1 = min(w, bx + bw), min(h, by + bh)
            frame = frame[y0:y1, x0:x1]
        fh, fw = frame.shape[:2]
        cell_h = max(1, int(round(fh * (cell_w / fw))))
        tile = cv2.resize(frame, (cell_w, cell_h), interpolation=cv2.INTER_AREA)
        cv2.rectangle(tile, (4, 4), (78, 34), (0, 0, 0), -1)
        cv2.putText(tile, str(idx), (10, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2, cv2.LINE_AA)
        cells.append(tile)
    cap.release()

    if not cells:
        raise SystemExit("No frames read")

    ch, cw = cells[0].shape[:2]
    rows = (len(cells) + cols - 1) // cols
    sheet = np.zeros((rows * ch, cols * cw, 3), dtype=np.uint8)
    for k, tile in enumerate(cells):
        r, c = divmod(k, cols)
        sheet[r * ch : (r + 1) * ch, c * cw : (c + 1) * cw] = tile

    Path(out).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(out, sheet)
    print(f"Saved {out} ({len(cells)} frames, {sheet.shape[1]}x{sheet.shape[0]})")


if __name__ == "__main__":
    main()
