import cv2, numpy as np
def strength(f, screen):                       # 背景の色の強さ。f は RGB
    f = cv2.GaussianBlur(f.astype(np.float32), (0, 0), 1.)
    a, b = (1, 2) if screen == "green" else (2, 1)
    return f[..., a] - np.maximum(f[..., 0], f[..., b])
def measure(frames, screen="green"):           # 動画の中の9コマほどを渡し、1度だけ測る。大アップで背景が見えないコマがあるので、コマごとに測らない
    e = [np.concatenate([d[:30].ravel(), d[:, :30].ravel(), d[:, -30:].ravel()]) for d in (strength(f, screen) for f in frames)]
    return max(90., max(np.percentile(x, 85) for x in e))
def cut(rgb, ref, screen="green"):             # 返り値: 色かぶりを除いた色、不透明度 0-255
    q = cv2.bilateralFilter(np.ascontiguousarray(rgb), 5, 14, 3)
    q = cv2.addWeighted(q, 1.7, cv2.GaussianBlur(q, (0, 0), 1.7), -.7, 0)       # 拡大した線を締める
    a = 1 - np.clip((strength(q, screen) / ref - .10) / .38, 0, 1); a = a * a * (3 - 2 * a)
    k, o = (1, 2) if screen == "green" else (2, 1)
    c = q.copy(); c[..., k] = np.minimum(q[..., k], np.maximum(q[..., 0], q[..., o]))
    a = (a * 255).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats((a > 40).astype(np.uint8))
    if n > 1:                                  # 人物から離れた小さなごみを消す
        ok = np.r_[False, st[1:, 4] >= max(60, st[1:, 4].max() * .0012)][lab].astype(np.uint8)
        a = np.where(cv2.dilate(ok, np.ones((7, 7), np.uint8)) > 0, a, 0).astype(np.uint8)
    return c, a
