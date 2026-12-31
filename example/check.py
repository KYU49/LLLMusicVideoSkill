import json, subprocess, sys, re
from pathlib import Path
import cv2
import numpy as np


def check_flicker(vid):
    cap = cv2.VideoCapture(vid)
    fps = cap.get(cv2.CAP_PROP_FPS) or 48.0
    lumas = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        s = cv2.resize(f, (64, 36), interpolation=cv2.INTER_AREA)
        # BT.709 luma in [0, 1]
        y = (0.0722 * s[..., 0] + 0.7152 * s[..., 1] + 0.2126 * s[..., 2]) / 255.0
        lumas.append(float(y.mean()))
    cap.release()
    if len(lumas) < 3:
        return 0, []

    # Find significant extrema (swing >= 0.05) to count direction reversals
    reversals = []
    last_ext = lumas[0]
    direction = 0  # +1 up, -1 down
    for i, val in enumerate(lumas[1:], 1):
        diff = val - last_ext
        if direction >= 0 and diff <= -0.05:
            if direction == 1:
                reversals.append(i / fps)
            direction = -1
            last_ext = val
        elif direction <= 0 and diff >= 0.05:
            if direction == -1:
                reversals.append(i / fps)
            direction = 1
            last_ext = val
        elif (direction == 1 and val > last_ext) or (direction == -1 and val < last_ext) or direction == 0:
            if direction == 0 and abs(diff) >= 0.05:
                direction = 1 if diff > 0 else -1
            last_ext = val

    win = max(1, int(round(fps)))
    max_rev = 0
    bad_secs = []
    # Count reversals in 1-second sliding windows
    j = 0
    for i, t in enumerate(reversals):
        while j < len(reversals) and reversals[j] <= t + 1.0:
            j += 1
        cnt = j - i
        if cnt > max_rev:
            max_rev = cnt
        if cnt >= 6:  # 6 reversals = 3 round trips
            bad_secs.append(round(t, 2))
    return max_rev / 2.0, bad_secs


def check_ffmpeg_events(vid):
    p = subprocess.run(
        ["ffmpeg", "-nostdin", "-i", vid, "-vf", "blackdetect=d=0.1,freezedetect=n=-60dB:d=0.5", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    txt = p.stderr
    blacks = re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)\s+black_duration:([0-9.]+)", txt)
    freezes = re.findall(r"freezedetect.*?freeze_start:\s*([0-9.]+).*?freeze_end:\s*([0-9.]+).*?freeze_duration:\s*([0-9.]+)", txt, re.S)
    # Simpler freeze parse line-by-line
    f_starts = re.findall(r"lavfi\.freezedetect\.freeze_start:\s*([0-9.]+)", txt)
    f_durs = re.findall(r"lavfi\.freezedetect\.freeze_duration:\s*([0-9.]+)", txt)
    return blacks, list(zip(f_starts, f_durs))


def read_mono_16k(path, start=0.0, dur=None):
    cmd = ["ffmpeg", "-nostdin", "-v", "error"]
    if start > 0:
        cmd += ["-ss", str(start)]
    if dur is not None:
        cmd += ["-t", str(dur)]
    cmd += ["-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"]
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode != 0 or not p.stdout:
        return np.zeros(0, dtype=np.float32)
    return np.frombuffer(p.stdout, dtype=np.float32)


def check_audio_sync(vid, ref_audio, audio_start=0.0):
    dur_v = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", vid]).decode().strip())
    dur_a = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", ref_audio]).decode().strip())
    sr = 16000
    lags = {}
    for label, t in [("start", 0.0), ("mid", max(0.0, dur_v / 2.0 - 2.5)), ("end", max(0.0, dur_v - 5.0))]:
        v_sig = read_mono_16k(vid, t, 5.0)
        a_sig = read_mono_16k(ref_audio, audio_start + max(0.0, t - 0.5), 6.0)
        if len(v_sig) < sr or len(a_sig) < sr:
            lags[label] = None
            continue
        v_n = v_sig - v_sig.mean()
        a_n = a_sig - a_sig.mean()
        # Cross-correlate using FFT
        nfft = 1 << int(np.ceil(np.log2(len(v_n) + len(a_n))))
        cc = np.fft.irfft(np.fft.rfft(a_n, nfft) * np.conj(np.fft.rfft(v_n, nfft)), nfft)
        # Lag relative to t - 0.5
        best = int(np.argmax(cc[: len(a_n) - len(v_n) + 1]))
        offset_s = (best / sr) - (0.5 if t > 0.5 else t)
        lags[label] = round(offset_s * 1000.0, 1)
    return dur_v, dur_a, lags


def check_diff(vid, prev):
    c1, c2 = cv2.VideoCapture(vid), cv2.VideoCapture(prev)
    fps = c1.get(cv2.CAP_PROP_FPS) or 48.0
    diff_secs = set()
    idx = 0
    while True:
        ok1, f1 = c1.read()
        ok2, f2 = c2.read()
        if not ok1 or not ok2:
            break
        s1 = cv2.resize(f1, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)
        s2 = cv2.resize(f2, (96, 54), interpolation=cv2.INTER_AREA).astype(np.float32)
        if float(np.abs(s1 - s2).mean()) > 0.5:
            diff_secs.add(int(idx / fps))
        idx += 1
    c1.release()
    c2.release()
    return sorted(diff_secs)


def main():
    args = sys.argv[1:]
    vid = args[0]
    prev = None
    audio = None
    audio_start = 0.0
    i = 1
    while i < len(args):
        if args[i] == "--audio":
            audio = args[i + 1]
            i += 2
        elif args[i] == "--audio-start":
            audio_start = float(args[i + 1])
            i += 2
        else:
            prev = args[i]
            i += 1

    max_rt, flicker_ts = check_flicker(vid)
    blacks, freezes = check_ffmpeg_events(vid)
    print(f"Flicker max round-trips/s: {max_rt:.2f} (limit < 3.0) | triggers: {flicker_ts[:10]}")
    print(f"Blacks (>=0.1s): {blacks}")
    print(f"Freezes (>=0.5s): {freezes}")
    if audio:
        dv, da, lags = check_audio_sync(vid, audio, audio_start)
        print(f"Audio duration: video={dv:.3f}s, ref={da:.3f}s (start={audio_start}s) | sync lag ms={lags}")
    if prev:
        ds = check_diff(vid, prev)
        print(f"Changed seconds vs {prev}: {ds}")


if __name__ == "__main__":
    main()
