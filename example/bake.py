import json, subprocess, sys
from pathlib import Path
import cv2
import numpy as np


def build_good_lookup(n_frames, bad_list):
    bad_set = set(int(x) for x in bad_list if 0 <= int(x) < n_frames)
    lookup = list(range(n_frames))
    if not bad_set:
        return lookup

    # Find contiguous bad runs and expand by +/- 7 frames, merging overlaps
    bad_sorted = sorted(bad_set)
    windows = []
    for b in bad_sorted:
        s, e = max(0, b - 7), min(n_frames - 1, b + 7)
        if windows and s <= windows[-1][1] + 1:
            windows[-1][1] = max(windows[-1][1], e)
        else:
            windows.append([s, e])

    for s, e in windows:
        good = [i for i in range(s, e + 1) if i not in bad_set]
        if not good:
            # Fallback to nearest good frame
            all_good = [i for i in range(n_frames) if i not in bad_set]
            if not all_good:
                raise SystemExit("All frames marked bad")
            for k in range(s, e + 1):
                lookup[k] = min(all_good, key=lambda g: abs(g - k))
            continue
        span = e - s + 1
        for offset in range(span):
            if span == 1 or len(good) == 1:
                lookup[s + offset] = good[0]
            else:
                pos = offset * (len(good) - 1) / (span - 1)
                lookup[s + offset] = good[int(round(pos))]
    return lookup


def interp_map(t, pts, max_idx):
    if not pts:
        return t * max_idx
    pts = sorted(pts, key=lambda p: p[0])
    if t <= pts[0][0]:
        return pts[0][1]
    if t >= pts[-1][0]:
        return pts[-1][1]
    for (t0, f0), (t1, f1) in zip(pts[:-1], pts[1:]):
        if t0 <= t <= t1:
            if t1 == t0:
                return f1
            u = (t - t0) / (t1 - t0)
            return f0 + u * (f1 - f0)
    return pts[-1][1]


def main():
    if len(sys.argv) < 4:
        raise SystemExit("Usage: bake.py <in.mp4> <out.mp4> '<json>'")
    src, dst = sys.argv[1], sys.argv[2]
    arg3 = sys.argv[3]
    cfg = json.loads(Path(arg3).read_text(encoding="utf8") if Path(arg3).exists() else arg3)
    bad = cfg.get("bad", [])
    time_map = cfg.get("map")

    cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open {src}")
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    if not frames:
        raise SystemExit(f"No frames in {src}")

    n = len(frames)
    h, w = frames[0].shape[:2]
    lookup = build_good_lookup(n, bad)

    out_count = 124
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "24", "-i", "-",
        "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv444p", dst,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for out_i in range(out_count):
        t = out_i / (out_count - 1)
        src_pos = interp_map(t, time_map, n - 1)
        src_idx = max(0, min(n - 1, int(round(src_pos))))
        picked = frames[lookup[src_idx]]
        proc.stdin.write(picked.tobytes())
    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise SystemExit(f"ffmpeg exited with {ret}")
    print(f"Baked {dst}: {out_count} frames @ 24fps (removed {len(set(bad))} bad frames)")


if __name__ == "__main__":
    main()
