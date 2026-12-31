import json, math, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cut as cut_mod

W, H, FPS = 1920, 1080, 48

DEFAULT_PALETTE = {
    "cream": (248, 243, 231),
    "ink": (12, 10, 24),
    "blue": (38, 24, 255),
    "red": (255, 18, 84),
    "cyan": (0, 226, 220),
    "yellow": (255, 232, 24),
    "orange": (255, 98, 32),
    "violet": (170, 40, 255),
    "white": (255, 255, 255),
}


def find_default_font():
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts/Corporate-Logo-Bold-ver3.otf",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts/NotoSansJP-Black.ttf",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts/NotoSansCJK-Black.ttc",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/Windows/Fonts/HakoberaKakuGothicA-ExtraBold.ttf",
        Path(r"C:\Windows\Fonts\BIZ-UDGothicB.ttc"),
        Path(r"C:\Windows\Fonts\YuGothB.ttc"),
        Path(r"C:\Windows\Fonts\meiryob.ttc"),
    ]
    for c in candidates:
        if c.exists():
            return str(c)
    raise SystemExit("No bold Japanese font found; specify 'font' in timeline JSON")


def parse_color(val, palette):
    if val is None:
        return None
    if isinstance(val, (list, tuple)):
        return tuple(int(x) for x in val[:3])
    if isinstance(val, str):
        if val in palette:
            v = palette[val]
            return tuple(v) if isinstance(v, (list, tuple)) else parse_color(v, palette)
        s = val.lstrip("#")
        if len(s) == 6:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    raise ValueError(f"Unknown color: {val}")


def ease_out4(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 4


def ease_overshoot(t, s=1.9):
    t = max(0.0, min(1.0, t))
    u = t - 1.0
    return u * u * ((s + 1.0) * u + s) + 1.0


def render_bg(bg_cfg, t_sec, bpm, palette, font_path):
    btype = bg_cfg.get("type", "plain")
    base_rgb = parse_color(bg_cfg.get("color", "cream"), palette)
    cols = [parse_color(c, palette) for c in bg_cfg.get("cols", ["red", "ink"])]
    if not cols:
        cols = [base_rgb]
    canvas = np.empty((H, W, 3), dtype=np.uint8)
    canvas[:] = base_rgb
    if btype == "plain":
        return canvas

    beat_sec = 60.0 / bpm
    enter = ease_out4(t_sec / max(1e-4, 1.3 * beat_sec))
    phase = t_sec / beat_sec
    bgr = canvas[..., ::-1].copy()
    bgr_cols = [c[::-1] for c in cols]
    cx = int(bg_cfg.get("cx", W // 2))
    cy = int(bg_cfg.get("cy", H // 2))

    if btype == "rings":
        radii = [220, 410, 620, 840]
        for i, r in enumerate(radii):
            col = bgr_cols[i % len(bgr_cols)]
            rad = int(r * (0.25 + 0.75 * enter))
            thick = max(8, int(34 - i * 4))
            ang0 = (phase * (28 if i % 2 == 0 else -22) + i * 47) % 360
            for seg in range(3):
                a1 = int(ang0 + seg * 120)
                cv2.ellipse(bgr, (cx, cy), (rad, rad), 0, a1, a1 + 82, col, thick, cv2.LINE_AA)
    elif btype == "rays":
        n_rays = 16
        rot = phase * 14.0
        for i in range(n_rays):
            a0 = math.radians(rot + i * (360.0 / n_rays))
            a1 = a0 + math.radians(360.0 / n_rays * (0.38 + 0.14 * enter))
            r_in = int(60 * enter)
            r_out = 1600
            pts = np.array([
                [cx + int(r_in * math.cos(a0)), cy + int(r_in * math.sin(a0))],
                [cx + int(r_out * math.cos(a0)), cy + int(r_out * math.sin(a0))],
                [cx + int(r_out * math.cos(a1)), cy + int(r_out * math.sin(a1))],
                [cx + int(r_in * math.cos(a1)), cy + int(r_in * math.sin(a1))],
            ], dtype=np.int32)
            cv2.fillConvexPoly(bgr, pts, bgr_cols[i % len(bgr_cols)], cv2.LINE_AA)
    elif btype == "speed":
        for i in range(28):
            rng = np.random.default_rng(1000 + i)
            y = int(rng.integers(20, H - 20))
            thick = int(rng.integers(6, 26))
            length = int(rng.integers(260, 920) * enter)
            spd = float(rng.uniform(1200, 2600))
            x0 = int(((rng.integers(0, W + 900) - t_sec * spd) % (W + 1000)) - 900)
            cv2.line(bgr, (x0, y), (x0 + length, y), bgr_cols[i % len(bgr_cols)], thick, cv2.LINE_AA)
    elif btype == "shards":
        for i in range(22):
            rng = np.random.default_rng(2000 + i)
            ang = rng.uniform(0, 2 * math.pi) + phase * 0.12
            dist = (120 + rng.uniform(100, 860)) * (0.15 + 0.85 * enter) + (phase * 65) % 180
            sx = int(cx + dist * math.cos(ang))
            sy = int(cy + dist * math.sin(ang))
            sz = int(rng.uniform(35, 110))
            a2 = ang + rng.uniform(0.3, 1.2)
            pts = np.array([
                [sx + int(sz * math.cos(ang)), sy + int(sz * math.sin(ang))],
                [sx + int(sz * 0.7 * math.cos(a2 + 2.1)), sy + int(sz * 0.7 * math.sin(a2 + 2.1))],
                [sx + int(sz * 0.8 * math.cos(a2 - 2.1)), sy + int(sz * 0.8 * math.sin(a2 - 2.1))],
            ], dtype=np.int32)
            cv2.fillConvexPoly(bgr, pts, bgr_cols[i % len(bgr_cols)], cv2.LINE_AA)
    elif btype == "waves":
        xs = np.linspace(0, W, 80, dtype=np.float32)
        for i in range(9):
            base_y = -60 + i * 155
            col = bgr_cols[i % len(bgr_cols)]
            amp = 38.0 * enter
            ys = base_y + amp * np.sin(xs / 170.0 + phase * 1.4 + i * 0.8)
            pts_top = np.stack([xs, ys], axis=1)
            pts_bot = np.stack([xs[::-1], (ys + 62)[::-1]], axis=1)
            poly = np.vstack([pts_top, pts_bot]).astype(np.int32)
            cv2.fillPoly(bgr, [poly], col, cv2.LINE_AA)
    elif btype == "dots":
        step = int(bg_cfg.get("dot", 64))
        col = bgr_cols[0]
        pulse = 0.85 + 0.15 * math.sin(phase * math.pi * 2)
        for yy in range(step // 2, H + step, step):
            shift = (step // 2) if ((yy // step) % 2) else 0
            for xx in range(-step + shift, W + step, step):
                grad = 0.25 + 0.75 * (yy / H)
                r = max(2, int(step * 0.34 * grad * enter * pulse))
                cv2.circle(bgr, (xx, yy), r, col, -1, cv2.LINE_AA)
    elif btype == "rows":
        word = bg_cfg.get("word", "ECHO")
        pil_im = Image.fromarray(bgr[..., ::-1])
        draw = ImageDraw.Draw(pil_im)
        fnt = ImageFont.truetype(font_path, 92)
        col = cols[0]
        txt = (word + "  ") * 10
        for row_i, yy in enumerate(range(-40, H + 120, 145)):
            dx = int((t_sec * 180 * (1 if row_i % 2 == 0 else -1)) % 420) - 420
            draw.text((dx, yy), txt, font=fnt, fill=col)
        return np.array(pil_im)
    elif btype == "calm":
        for i in range(4):
            r = int(((phase * 95 + i * 260) % 1050) * enter + 60)
            col = bgr_cols[i % len(bgr_cols)]
            cv2.circle(bgr, (cx, cy), r, col, 6, cv2.LINE_AA)
    elif btype == "sparks":
        rng = np.random.default_rng(3000)
        for i in range(32):
            base_x = rng.uniform(0, W)
            base_y = rng.uniform(0, H + 120)
            drift_x = rng.uniform(-90, 90)
            spd = rng.uniform(220, 560)
            sz_base = rng.uniform(12, 34)
            ang = rng.uniform(-0.5, 0.5)
            y = int((base_y - t_sec * spd) % (H + 120)) - 60
            x = int((base_x + math.sin(t_sec * 2.2 + i) * 35 + t_sec * drift_x) % W)
            sz = int(sz_base * (0.4 + 0.6 * enter))
            pts = np.array([
                [x, y - sz],
                [x + int(sz * 0.45 * math.cos(ang)), y],
                [x, y + sz],
                [x - int(sz * 0.45 * math.cos(ang)), y],
            ], dtype=np.int32)
            cv2.fillConvexPoly(bgr, pts, bgr_cols[i % len(bgr_cols)], cv2.LINE_AA)
    elif btype == "night_bokeh":
        # Atmospheric dark gradient + soft bokeh lights + drifting embers + vignette
        top_c = np.array(bgr_cols[0], dtype=np.float32) * 0.28
        bot_c = np.array(base_rgb[::-1], dtype=np.float32)
        grad = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
        bgr[:] = np.clip(top_c * (1.0 - grad) + bot_c * grad, 0, 255).astype(np.uint8)
        overlay = np.zeros_like(bgr, dtype=np.float32)
        rng = np.random.default_rng(4000)
        for i in range(20):
            bx0, by0 = rng.uniform(0, W), rng.uniform(0, H)
            vx, vy = rng.uniform(-35, 35), rng.uniform(18, 65)
            rad = int(rng.uniform(26, 115))
            strength = float(rng.uniform(0.22, 0.50))
            bx = int((bx0 + t_sec * vx) % W)
            by = int((by0 - t_sec * vy) % H)
            col = np.array(bgr_cols[(i + 1) % len(bgr_cols)], dtype=np.float32)
            tmp = np.zeros_like(bgr)
            cv2.circle(tmp, (bx, by), rad, tuple(int(v) for v in col), -1, cv2.LINE_AA)
            overlay += cv2.GaussianBlur(tmp.astype(np.float32), (0, 0), 16) * strength
        # Sharp foreground embers
        for i in range(26):
            ex0, ey0 = rng.uniform(0, W), rng.uniform(0, H + 80)
            espd = rng.uniform(160, 420)
            er = int(rng.uniform(3, 8))
            ex = int((ex0 + math.sin(t_sec * 1.8 + i) * 40) % W)
            ey = int((ey0 - t_sec * espd) % (H + 80)) - 40
            col = bgr_cols[(i + 1) % len(bgr_cols)]
            cv2.circle(bgr, (ex, ey), er, col, -1, cv2.LINE_AA)
        bgr = np.clip(bgr.astype(np.float32) + overlay, 0, 255).astype(np.uint8)
        yy, xx = np.ogrid[:H, :W]
        vig = 1.0 - 0.35 * (((xx - W / 2.0) / (W / 2.0)) ** 2 + ((yy - H / 2.0) / (H / 2.0)) ** 2) * 0.5
        bgr = np.clip(bgr.astype(np.float32) * vig[..., None], 0, 255).astype(np.uint8)
    elif btype == "editorial":
        # Clean minimalist graphic card with continuous sweeping accent lines & drifting dust
        acc = bgr_cols[0]
        p = ease_out4(t_sec / max(1e-4, 0.7 * beat_sec))
        bar_w = int(W * p)
        cy_line = int(bg_cfg.get("cy", H // 2))
        shift = int(t_sec * 180)
        cv2.rectangle(bgr, (0, cy_line - 3), (bar_w, cy_line + 3), acc, -1)
        if len(bgr_cols) > 1:
            x0 = (W - bar_w // 2 - shift) % (W + 400) - 400
            cv2.rectangle(bgr, (x0, 72), (x0 + 520, 82), bgr_cols[1], -1)
        rng = np.random.default_rng(5000)
        for i in range(28):
            x0, y0 = rng.uniform(0, W), rng.uniform(0, H)
            vx, vy = rng.uniform(120, 320), rng.uniform(60, 160)
            rad = int(rng.uniform(4, 10))
            dx = int((x0 + t_sec * vx) % W)
            dy = int((y0 - t_sec * vy) % H)
            cv2.circle(bgr, (dx, dy), rad, acc, -1, cv2.LINE_AA)
    elif btype in ("hud_diamond", "hud_rings", "noir_slash", "embers_dark", "z_tunnel", "z_grid"):
        bgr = render_graphic_bg(btype, bgr, base_rgb, bgr_cols, bg_cfg, t_sec, bpm, cx, cy, enter, phase)

    return bgr[..., ::-1]


def _draw_barcode(bgr, x, y, w, h, col, seed=77):
    rng = np.random.default_rng(seed)
    cx = x
    while cx < x + w:
        bw = int(rng.integers(2, 9))
        gap = int(rng.integers(2, 7))
        if cx + bw <= x + w:
            cv2.rectangle(bgr, (cx, y), (cx + bw, y + h), col, -1)
        cx += bw + gap


_HALFTONE_CACHE = {}

def _draw_halftone_corner(bgr, col, step=30):
    key = (tuple(int(x) for x in col), step)
    mask = _HALFTONE_CACHE.get(key)
    if mask is None:
        layer = np.zeros((H, W), dtype=np.uint8)
        for yy in range(step // 2, H + step, step):
            shift = (step // 2) if ((yy // step) % 2) else 0
            ny = yy / float(H)
            for xx in range(shift, W + step, step):
                nx = xx / float(W)
                d = min(math.hypot(nx, 1.0 - ny), math.hypot(1.0 - nx, ny))
                if d < 0.72:
                    r = int(max(1, (1.0 - d / 0.72) * (step * 0.36)))
                    cv2.circle(layer, (xx, yy), r, 255, -1, cv2.LINE_AA)
        mask = layer > 127
        _HALFTONE_CACHE[key] = mask
    bgr[mask] = col


def render_graphic_bg(btype, bgr, base_rgb, bgr_cols, bg_cfg, t_sec, bpm, cx, cy, enter, phase):
    """High-craft vector/halftone/HUD anime MV backgrounds (Mira-style graphic polish)."""
    beat_sec = 60.0 / bpm
    c1 = bgr_cols[0]
    c2 = bgr_cols[1] if len(bgr_cols) > 1 else c1
    c3 = bgr_cols[2] if len(bgr_cols) > 2 else c2

    if btype == "hud_diamond":
        _draw_halftone_corner(bgr, c3, step=int(bg_cfg.get("dot", 34)))
        rad = int(430 * (0.35 + 0.65 * enter) + 18 * math.sin(phase * math.pi))
        rot = math.radians(t_sec * 18.0)
        for k, scale_r, thick, col in ((0, 1.0, 10, c1), (1, 0.84, 4, c2), (2, 1.16, 2, c2)):
            pts = []
            for v in range(4):
                a = rot + v * (math.pi / 2.0) + (0.0 if k != 1 else 0.04)
                pts.append([cx + int(rad * scale_r * math.cos(a)), cy + int(rad * scale_r * math.sin(a))])
            cv2.polylines(bgr, [np.array(pts, dtype=np.int32)], True, col, thick, cv2.LINE_AA)
        # Kinetic diagonal slash lines + technical brackets
        cv2.line(bgr, (cx - 680, cy - 360), (cx - 420, cy - 360), c1, 3, cv2.LINE_AA)
        cv2.line(bgr, (cx + 420, cy + 360), (cx + 680, cy + 360), c1, 3, cv2.LINE_AA)
        _draw_barcode(bgr, 90, H - 110, 190, 38, c1, seed=101)
        _draw_barcode(bgr, W - 290, 72, 180, 32, c2, seed=202)
    elif btype == "hud_rings":
        _draw_halftone_corner(bgr, c3, step=int(bg_cfg.get("dot", 36)))
        # Multi-layered technical arcs + rotating ticks
        ang_fast = (t_sec * 64.0) % 360.0
        ang_slow = (-t_sec * 24.0) % 360.0
        for r, thickness, col, base_a, span in (
            (int(360 * enter), 18, c1, ang_fast, 110),
            (int(360 * enter), 18, c2, ang_fast + 180, 110),
            (int(440 * enter), 4, c2, ang_slow, 290),
            (int(520 * enter), 2, c1, ang_fast * 0.5, 160),
            (int(520 * enter), 2, c1, ang_fast * 0.5 + 185, 140),
        ):
            r = max(20, r)
            cv2.ellipse(bgr, (cx, cy), (r, r), 0, int(base_a), int(base_a + span), col, thickness, cv2.LINE_AA)
        # Outer tick marks
        r_tick = max(40, int(480 * enter))
        for ti in range(36):
            a = math.radians(ti * 10 + ang_slow)
            r0 = r_tick - (18 if ti % 3 == 0 else 8)
            cv2.line(
                bgr,
                (cx + int(r0 * math.cos(a)), cy + int(r0 * math.sin(a))),
                (cx + int(r_tick * math.cos(a)), cy + int(r_tick * math.sin(a))),
                c1 if ti % 3 == 0 else c2,
                3 if ti % 3 == 0 else 1,
                cv2.LINE_AA,
            )
        _draw_barcode(bgr, 84, 72, 200, 34, c2, seed=303)
        cv2.circle(bgr, (W - 140, H - 140), 42, c1, 3, cv2.LINE_AA)
        cv2.circle(bgr, (W - 140, H - 140), 14, c2, -1, cv2.LINE_AA)
    elif btype == "noir_slash":
        # High-contrast slanted graphic bands + fine speed hairlines + big geometric accent block
        p = ease_out4(t_sec / max(1e-4, 0.8 * beat_sec))
        # Diagonal bold polygon cutting across screen
        shift_x = int((1.0 - p) * -420 + math.sin(phase * 1.2) * 28)
        poly = np.array([
            [int(W * 0.52) + shift_x, 0],
            [W + 200, 0],
            [W + 200, H],
            [int(W * 0.24) + shift_x, H],
        ], dtype=np.int32)
        cv2.fillConvexPoly(bgr, poly, c1, cv2.LINE_AA)
        # Sharp secondary slash bar
        band = np.array([
            [int(W * 0.48) + shift_x, 0],
            [int(W * 0.50) + shift_x, 0],
            [int(W * 0.22) + shift_x, H],
            [int(W * 0.20) + shift_x, H],
        ], dtype=np.int32)
        cv2.fillConvexPoly(bgr, band, c2, cv2.LINE_AA)
        _draw_halftone_corner(bgr, c3, step=32)
        # Crisp thin horizontal reticle streaks
        rng = np.random.default_rng(6100)
        for i in range(14):
            y = int(rng.integers(40, H - 40))
            spd = float(rng.uniform(700, 1800))
            ln = int(rng.uniform(240, 760))
            x0 = int((rng.integers(0, W + 800) - t_sec * spd) % (W + 900)) - 800
            cv2.line(bgr, (x0, y), (x0 + ln, y), c2 if i % 3 == 0 else c3, 2, cv2.LINE_AA)
    elif btype == "embers_dark":
        # Rich deep cinematic gradient + sharp streak sparks + subtle bokeh depth (1/4-res fast bokeh pass)
        top_c = np.array(c3, dtype=np.float32) * 0.22
        bot_c = np.array(base_rgb[::-1], dtype=np.float32)
        grad = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
        bgr[:] = np.clip(top_c * (1.0 - grad) + bot_c * grad, 0, 255).astype(np.uint8)
        overlay_sm = np.zeros((H // 4, W // 4, 3), dtype=np.float32)
        rng = np.random.default_rng(7700)
        for i in range(16):
            bx0, by0 = rng.uniform(0, W), rng.uniform(0, H)
            vx, vy = rng.uniform(-50, 50), rng.uniform(25, 85)
            rad = max(4, int(rng.uniform(35, 130) / 4.0))
            bx = int(((bx0 + t_sec * vx) % W) / 4.0)
            by = int(((by0 - t_sec * vy) % H) / 4.0)
            st = float(rng.uniform(0.18, 0.42))
            col = c1 if i % 2 == 0 else c2
            cv2.circle(overlay_sm, (bx, by), rad, (col[0] * st, col[1] * st, col[2] * st), -1, cv2.LINE_AA)
        overlay_sm = cv2.GaussianBlur(overlay_sm, (0, 0), 6.0)
        overlay = cv2.resize(overlay_sm, (W, H), interpolation=cv2.INTER_LINEAR)
        bgr = np.clip(bgr.astype(np.float32) + overlay, 0, 255).astype(np.uint8)
        # Diagonal wind-swept glowing ember streaks
        for i in range(36):
            ex0, ey0 = rng.uniform(0, W + 200), rng.uniform(0, H + 120)
            spd = rng.uniform(340, 820)
            ex = int((ex0 - t_sec * spd * 0.65 + math.sin(t_sec * 3.0 + i) * 24) % (W + 200)) - 100
            ey = int((ey0 - t_sec * spd) % (H + 120)) - 60
            col = c2 if i % 3 == 0 else c1
            cv2.line(bgr, (ex, ey), (ex + int(rng.uniform(10, 28)), ey + int(rng.uniform(16, 40))), col, int(rng.integers(2, 5)), cv2.LINE_AA)
    elif btype == "z_tunnel":
        # 3D perspective tunnel rushing along Z-axis (dir: 1 = toward camera, -1 = receding into vanishing point)
        z_dir = float(bg_cfg.get("dir", 1.0))
        z_spd = float(bg_cfg.get("speed", 1.35))
        tilt_deg = float(bg_cfg.get("rot_speed", 12.0)) * t_sec
        shape = bg_cfg.get("shape", "diamond")
        # Radial Z depth beams converging at (cx, cy)
        for ri in range(16):
            ang = math.radians(ri * 22.5 + tilt_deg * 0.5)
            p_in = (cx + int(55 * math.cos(ang)), cy + int(55 * math.sin(ang)))
            p_out = (cx + int(1500 * math.cos(ang)), cy + int(1500 * math.sin(ang)))
            cv2.line(bgr, p_in, p_out, c3, 2, cv2.LINE_AA)
        # Hyperbolic 1/Z depth frames flying along Z
        n_frames = 14
        for i in range(n_frames):
            z = ((i / float(n_frames) - z_dir * t_sec * z_spd) % 1.0)
            if z < 0.03:
                continue
            rad = int(115.0 / (z + 0.045))
            if rad > 1800:
                continue
            alpha = min(1.0, max(0.15, (1.0 - z) * 1.15))
            thick = max(1, min(14, int(1.6 / (z + 0.12))))
            col_src = c1 if i % 2 == 0 else c2
            col = tuple(int(v * alpha) for v in col_src)
            if shape == "ring":
                cv2.circle(bgr, (cx, cy), rad, col, thick, cv2.LINE_AA)
            else:
                rot_f = math.radians(45.0 + tilt_deg + i * 3.0) if shape == "diamond" else math.radians(tilt_deg)
                pts = []
                for v in range(4):
                    a = rot_f + v * (math.pi / 2.0)
                    pts.append([cx + int(rad * 1.35 * math.cos(a)), cy + int(rad * 0.95 * math.sin(a))])
                cv2.polylines(bgr, [np.array(pts, dtype=np.int32)], True, col, thick, cv2.LINE_AA)
        # Radial Z speed streaks
        rng = np.random.default_rng(8800)
        for i in range(48):
            ang = rng.uniform(0, 2 * math.pi)
            z0 = ((rng.uniform(0, 1) - z_dir * t_sec * z_spd * 1.6) % 1.0) + 0.04
            r0 = 90.0 / z0
            r1 = 128.0 / z0
            if r0 > 1500:
                continue
            p0 = (cx + int(r0 * math.cos(ang)), cy + int(r0 * math.sin(ang)))
            p1 = (cx + int(r1 * math.cos(ang)), cy + int(r1 * math.sin(ang)))
            cv2.line(bgr, p0, p1, c2 if i % 3 == 0 else c1, max(1, min(5, int(0.8 / z0))), cv2.LINE_AA)
    elif btype == "z_grid":
        # Synth-anime 3D perspective floor + ceiling planes converging to (cx, cy)
        z_dir = float(bg_cfg.get("dir", 1.0))
        z_spd = float(bg_cfg.get("speed", 1.8))
        n_rays = 18
        for i in range(-n_rays, n_rays + 1):
            x_edge = cx + i * 185
            cv2.line(bgr, (cx, cy), (x_edge, H + 40), c2 if i % 3 == 0 else c3, 2, cv2.LINE_AA)
            cv2.line(bgr, (cx, cy), (x_edge, -40), c2 if i % 3 == 0 else c3, 2, cv2.LINE_AA)
        # Horizontal Z-depth grid rows accelerating in 1/Z toward top and bottom edges
        n_rows = 12
        for i in range(n_rows):
            z = ((i / float(n_rows) - z_dir * t_sec * z_spd) % 1.0) + 0.06
            dy = int(68.0 / z)
            if dy > H:
                continue
            alpha = min(1.0, (1.0 - z) * 1.25)
            col = tuple(int(v * alpha) for v in c1)
            th = max(1, min(6, int(0.75 / z)))
            if cy + dy < H:
                cv2.line(bgr, (0, cy + dy), (W, cy + dy), col, th, cv2.LINE_AA)
            if cy - dy >= 0:
                cv2.line(bgr, (0, cy - dy), (W, cy - dy), col, th, cv2.LINE_AA)
        cv2.line(bgr, (0, cy), (W, cy), c1, 3, cv2.LINE_AA)
    return bgr


def measure_text_bbox(text, font, vertical=False):
    tmp = Image.new("RGBA", (10, 10))
    d = ImageDraw.Draw(tmp)
    if not vertical:
        bb = d.textbbox((0, 0), text, font=font)
        return bb[2] - bb[0], bb[3] - bb[1], bb
    w_max, h_sum = 0, 0
    boxes = []
    for ch in text:
        bb = d.textbbox((0, 0), ch, font=font)
        cw, ch_h = max(1, bb[2] - bb[0]), max(1, bb[3] - bb[1])
        w_max = max(w_max, cw)
        boxes.append((ch, cw, ch_h, bb))
        h_sum += int(ch_h * 1.08)
    return w_max, h_sum, boxes


def draw_word_layer(frame_rgb, word_cfg, t_sec, bpm, palette, font_path, font_cache):
    at = float(word_cfg.get("at", 0.0))
    until = word_cfg.get("until")
    if t_sec < at or (until is not None and t_sec >= float(until)):
        return frame_rgb

    beat_sec = 60.0 / bpm
    anim_sec = min(0.22, 0.42 * beat_sec)
    anim = word_cfg.get("anim", "pop")
    dur_t = (t_sec - at) / max(1e-4, anim_sec)
    pop_s = 1.0
    dx_anim = 0
    alpha_mul = 1.0
    if anim == "pop":
        pop_s = ease_overshoot(dur_t, 1.9) if dur_t < 1.0 else 1.0
        if pop_s <= 0.02:
            return frame_rgb
    elif anim == "slam":
        k = ease_out4(dur_t / 0.72) if dur_t < 0.72 else 1.0
        pop_s = 1.42 - 0.42 * k
        alpha_mul = min(1.0, 0.40 + dur_t * 5.0)
    elif anim == "slide":
        k = ease_out4(dur_t / 0.90) if dur_t < 0.90 else 1.0
        dx_anim = int(round(-76 * (1.0 - k)))
        alpha_mul = 0.35 + 0.65 * k
    elif anim == "fade":
        k = ease_out4(dur_t / 1.15) if dur_t < 1.15 else 1.0
        alpha_mul = 0.25 + 0.75 * k
    if alpha_mul <= 0.01:
        return frame_rgb

    text = word_cfg["t"]
    h_px = int(word_cfg.get("h", 180))
    vertical = bool(word_cfg.get("vertical", False))
    rot = float(word_cfg.get("rot", 0.0))
    col = parse_color(word_cfg.get("color", "white"), palette)
    sh_col = parse_color(word_cfg.get("shadow"), palette) if word_cfg.get("shadow") is not None else None
    stroke_w = int(word_cfg.get("stroke_w", 0))
    stroke_col = parse_color(word_cfg.get("stroke_color"), palette) if word_cfg.get("stroke_color") is not None else None
    alpha_word = float(word_cfg.get("alpha", 1.0))

    # Cache rendered text glyph before pop-in scaling/rotation
    cache_key = (text, h_px, vertical, rot, col, sh_col, stroke_w, stroke_col)
    if cache_key not in font_cache:
        if h_px not in font_cache:
            font_cache[h_px] = ImageFont.truetype(font_path, h_px)
        fnt = font_cache[h_px]
        tw, th, meta = measure_text_bbox(text, fnt, vertical=vertical)
        pad = max(40, stroke_w + 20)
        txt_im = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(txt_im)
        fill_rgba = (0, 0, 0, 0) if (stroke_w > 0 and word_cfg.get("hollow")) else col + (255,)
        if not vertical:
            ox = pad - meta[0]
            oy = pad - meta[1]
            if sh_col is not None:
                d.text((ox + 10, oy + 10), text, font=fnt, fill=sh_col + (255,))
            d.text((ox, oy), text, font=fnt, fill=fill_rgba, stroke_width=stroke_w, stroke_fill=(stroke_col or col) + (255,) if stroke_w else None)
        else:
            cy = pad
            for ch, cw, ch_h, bb in meta:
                cx = pad + (tw - cw) // 2 - bb[0]
                if sh_col is not None:
                    d.text((cx + 10, cy - bb[1] + 10), ch, font=fnt, fill=sh_col + (255,))
                d.text((cx, cy - bb[1]), ch, font=fnt, fill=fill_rgba, stroke_width=stroke_w, stroke_fill=(stroke_col or col) + (255,) if stroke_w else None)
                cy += int(ch_h * 1.08)
        if abs(rot) > 1e-2:
            txt_im = txt_im.rotate(-rot, resample=Image.Resampling.BICUBIC, expand=True)
        font_cache[cache_key] = txt_im

    txt_im = font_cache[cache_key]
    if abs(pop_s - 1.0) > 1e-3:
        nw = max(1, int(round(txt_im.width * pop_s)))
        nh = max(1, int(round(txt_im.height * pop_s)))
        txt_im = txt_im.resize((nw, nh), Image.Resampling.BICUBIC)

    # Auto-clamp X if overflowing frame edges unless allow_overflow is True (for mega background type)
    x_center = int(word_cfg.get("x", W // 2)) + dx_anim
    y_center = int(word_cfg.get("y", H // 2))
    if not word_cfg.get("allow_overflow", False):
        half_w = txt_im.width // 2
        margin = 24
        if x_center - half_w < margin:
            x_center = margin + half_w
        if x_center + half_w > W - margin:
            x_center = W - margin - half_w

    tx0 = x_center - txt_im.width // 2
    ty0 = y_center - txt_im.height // 2
    tx1 = tx0 + txt_im.width
    ty1 = ty0 + txt_im.height
    ix0, iy0 = max(0, tx0), max(0, ty0)
    ix1, iy1 = min(W, tx1), min(H, ty1)
    if ix1 <= ix0 or iy1 <= iy0:
        return frame_rgb

    ov = np.array(txt_im)[iy0 - ty0 : iy1 - ty0, ix0 - tx0 : ix1 - tx0].astype(np.float32)
    oa = (ov[..., 3:4] / 255.0) * alpha_mul * alpha_word
    roi = frame_rgb[iy0:iy1, ix0:ix1].astype(np.float32)
    frame_rgb[iy0:iy1, ix0:ix1] = np.clip(roi * (1.0 - oa) + ov[..., :3] * oa, 0, 255).astype(np.uint8)
    return frame_rgb


def load_clip_frames(clip_path):
    p = Path(clip_path)
    if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
        rgb = cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
        return [rgb], 24.0, True
    cap = cv2.VideoCapture(str(p))
    if not cap.isOpened():
        raise SystemExit(f"Cannot open clip: {p}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    cap.release()
    if not frames:
        raise SystemExit(f"Empty clip: {p}")
    return frames, fps, False


def apply_deblush(rgb):
    """Neutralize unintended rosy/pink cheek blush on bright skin without affecting deep red eyes or hair."""
    f = rgb.astype(np.float32)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    m_r = np.clip((r - 175.0) / 22.0, 0.0, 1.0)
    m_g = np.clip((g - 118.0) / 24.0, 0.0, 1.0)
    m_b = np.clip((b - 98.0) / 24.0, 0.0, 1.0)
    m_ng = np.clip((r - g - 6.0) / 10.0, 0.0, 1.0)
    mask = m_r * m_g * m_b * m_ng
    excess = np.clip((r - g) - 19.0, 0.0, 65.0) * mask
    # Luminance-preserving de-blush: preserves shadow depth while removing rosy cheek tint
    f[..., 0] = r - excess * 0.58
    f[..., 1] = g + excess * 0.30
    f[..., 2] = b + excess * 0.25
    return np.clip(f, 0, 255).astype(np.uint8)


def apply_grade(rgb, grade):
    if not grade:
        return rgb
    f = rgb.astype(np.float32)
    if grade == "noir_red":
        # High-contrast cool monochrome while preserving deep crimson hues only (exclude bright/warm skin!)
        r, g, b = f[..., 0], f[..., 1], f[..., 2]
        non_skin = np.clip((118.0 - g) / 28.0, 0.0, 1.0) * np.clip((110.0 - b) / 28.0, 0.0, 1.0)
        redness = np.clip((r - np.maximum(g, b) - 24.0) / 52.0, 0.0, 1.0) * non_skin
        luma = 0.25 * r + 0.62 * g + 0.13 * b
        # Push contrast curve smoothly
        mono = np.clip((luma - 120.0) * 1.38 + 122.0, 12.0, 250.0)
        res = np.stack([mono * 0.96, mono * 0.98, mono * 1.04], axis=-1)
        boost_red = np.stack([np.clip(r * 1.35 + 25.0, 0, 255), g * 0.55, b * 0.60], axis=-1)
        f = res * (1.0 - redness[..., None]) + boost_red * redness[..., None]
    elif grade == "cinema_cool":
        f[..., 0] = np.clip((f[..., 0] - 115.0) * 1.15 + 112.0, 0, 255)
        f[..., 1] = np.clip((f[..., 1] - 115.0) * 1.12 + 114.0, 0, 255)
        f[..., 2] = np.clip((f[..., 2] - 115.0) * 1.18 + 124.0, 0, 255)
    elif grade == "invert_eyes":
        r, g, b = f[..., 0], f[..., 1], f[..., 2]
        non_skin = np.clip((118.0 - g) / 28.0, 0.0, 1.0) * np.clip((110.0 - b) / 28.0, 0.0, 1.0)
        redness = np.clip((r - np.maximum(g, b) - 24.0) / 52.0, 0.0, 1.0) * non_skin
        luma = 0.25 * r + 0.62 * g + 0.13 * b
        inv = np.clip((255.0 - luma - 125.0) * 1.15 + 90.0, 10.0, 205.0)
        res = np.stack([inv * 0.92, inv * 0.96, inv * 1.04], axis=-1)
        glow_red = np.stack([np.clip(r * 1.6 + 45.0, 0, 255), g * 0.35, b * 0.45], axis=-1)
        f = res * (1.0 - redness[..., None]) + glow_red * redness[..., None]
    elif grade == "heat_amber":
        f[..., 0] = np.clip((f[..., 0] - 110.0) * 1.14 + 118.0, 0, 255)
        f[..., 1] = np.clip((f[..., 1] - 110.0) * 1.12 + 114.0, 0, 255)
        f[..., 2] = np.clip((f[..., 2] - 110.0) * 1.06 + 102.0, 0, 255)
    return np.clip(f, 0, 255).astype(np.uint8)


_VIG_R2 = None

def apply_post_fx(rgb, fx_cfg, k_idx):
    if not fx_cfg:
        return rgb
    global _VIG_R2
    out = rgb.astype(np.float32)

    # Soft bloom on highlights (fast 1/4-res Gaussian)
    bloom = float(fx_cfg.get("bloom", 0.0))
    if bloom > 1e-3:
        hi = np.maximum(0.0, out - 175.0) * (255.0 / 80.0)
        hi_sm = cv2.resize(hi, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        glow_sm = cv2.GaussianBlur(hi_sm, (0, 0), max(1.0, float(fx_cfg.get("bloom_r", 14.0)) / 4.0))
        glow = cv2.resize(glow_sm, (W, H), interpolation=cv2.INTER_LINEAR)
        out = out + glow * bloom

    # Subtle edge chromatic aberration (horizontal split)
    ca = float(fx_cfg.get("ca", 0.0))
    if ca > 0.2:
        dx = int(round(ca))
        if dx >= 1:
            r_shift = np.empty_like(out[..., 0])
            b_shift = np.empty_like(out[..., 2])
            r_shift[:, dx:] = out[:, :-dx, 0]
            r_shift[:, :dx] = out[:, :dx, 0]
            b_shift[:, :-dx] = out[:, dx:, 2]
            b_shift[:, -dx:] = out[:, -dx:, 2]
            out[..., 0] = out[..., 0] * 0.45 + r_shift * 0.55
            out[..., 2] = out[..., 2] * 0.45 + b_shift * 0.55

    # Subtle film vignette
    vig = float(fx_cfg.get("vignette", 0.0))
    if vig > 1e-3:
        if _VIG_R2 is None:
            yy, xx = np.ogrid[:H, :W]
            _VIG_R2 = (((xx - W / 2.0) / (W / 2.0)) ** 2 + ((yy - H / 2.0) / (H / 2.0)) ** 2).astype(np.float32)
        mask = np.clip(1.0 - vig * 0.42 * _VIG_R2, 0.45, 1.0)
        out = out * mask[..., None]

    # Subtle fine film grain
    grain = float(fx_cfg.get("grain", 0.0))
    if grain > 0.1:
        rng = np.random.default_rng(90000 + k_idx)
        noise = rng.normal(0.0, grain, (H // 2, W // 2)).astype(np.float32)
        noise_up = cv2.resize(noise, (W, H), interpolation=cv2.INTER_NEAREST)
        out = out + noise_up[..., None]

    return np.clip(out, 0, 255).astype(np.uint8)


def apply_tone(rgb, tone_cols, palette):
    c0 = np.array(parse_color(tone_cols[0], palette), dtype=np.uint8)
    c1 = np.array(parse_color(tone_cols[1], palette), dtype=np.uint8)
    luma = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    mask = luma > 115.0
    out = np.empty_like(rgb)
    out[~mask] = c0
    out[mask] = c1
    return out


def eval_param(val, u, default, ease="smooth"):
    if val is None:
        return float(default)
    if isinstance(val, (list, tuple)) and len(val) == 2:
        a, b = float(val[0]), float(val[1])
        u = max(0.0, min(1.0, u))
        if ease == "snap":
            su = 1.0 - (1.0 - u) ** 4
        elif ease == "whip":
            su = 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0
        elif ease == "crash":
            su = u ** 2.6
        elif ease == "z_in":
            # True 1/Z approaching acceleration curve (small far away -> explodes past lens!)
            denom = (1.0 / 0.14) - 1.0
            su = (1.0 / max(0.14, 1.0 - 0.86 * u) - 1.0) / denom
        elif ease == "z_out":
            # True 1/Z receding curve (giant near lens -> plummets into far vanishing point!)
            denom = (1.0 / 0.14) - 1.0
            su = 1.0 - ((1.0 / max(0.14, 1.0 - 0.86 * (1.0 - u)) - 1.0) / denom)
        elif ease == "linear":
            su = u
        else:
            su = u * u * (3.0 - 2.0 * u)
        return a + (b - a) * su
    return float(val)


def draw_fg_z_particles(rgb, fg_z_cfg, t_sec, palette):
    """Draw near-camera foreground 3D Z-streaks flying PAST the character toward/away from lens."""
    if not fg_z_cfg:
        return rgb
    dir_z = float(fg_z_cfg.get("dir", 1.0)) if isinstance(fg_z_cfg, dict) else 1.0
    spd_z = float(fg_z_cfg.get("speed", 1.7)) if isinstance(fg_z_cfg, dict) else 1.7
    col_val = fg_z_cfg.get("color", "orange") if isinstance(fg_z_cfg, dict) else "orange"
    col2_val = fg_z_cfg.get("color2", "white") if isinstance(fg_z_cfg, dict) else "white"
    c1 = parse_color(col_val, palette)[::-1]
    c2 = parse_color(col2_val, palette)[::-1]
    cx = int(fg_z_cfg.get("cx", W // 2)) if isinstance(fg_z_cfg, dict) else W // 2
    cy = int(fg_z_cfg.get("cy", H // 2)) if isinstance(fg_z_cfg, dict) else H // 2

    bgr = rgb[..., ::-1].copy()
    rng = np.random.default_rng(9950)
    for i in range(28):
        ang = rng.uniform(0, 2 * math.pi)
        r_base = rng.uniform(0.35, 1.15)
        z = ((rng.uniform(0, 1) - dir_z * t_sec * spd_z) % 1.0) + 0.04
        if z > 0.72:
            continue
        r0 = (160.0 * r_base) / z
        r1 = (210.0 * r_base) / z
        if r0 > 1350:
            continue
        p0 = (cx + int(r0 * math.cos(ang)), cy + int(r0 * math.sin(ang)))
        p1 = (cx + int(r1 * math.cos(ang)), cy + int(r1 * math.sin(ang)))
        rad = max(2, min(14, int(1.6 / z)))
        col = c2 if i % 4 == 0 else c1
        cv2.line(bgr, p0, p1, col, rad, cv2.LINE_AA)
    return bgr[..., ::-1]


def apply_glitch_burst(rgb, seed_val, strength=1.0):
    """Mira-style horizontal scanline tear + RGB channel split."""
    out = rgb.copy()
    rng = np.random.default_rng(seed_val)
    n_slices = int(rng.integers(12, 22))
    shift_r = int(round(18 * strength))
    shift_b = int(round(18 * strength))
    # Whole-frame subtle RGB split first
    if shift_r >= 2:
        tmp = out.copy()
        tmp[:, shift_r:, 0] = out[:, :-shift_r, 0]
        tmp[:, :-shift_b, 2] = out[:, shift_b:, 2]
        out = tmp
    for _ in range(n_slices):
        y0 = int(rng.integers(0, H - 16))
        sh = int(rng.integers(10, 68))
        y1 = min(H, y0 + sh)
        dx = int(rng.integers(-int(150 * strength), int(150 * strength)))
        if abs(dx) >= 4:
            band = np.roll(out[y0:y1], dx, axis=1)
            # Extra R/B split inside displaced band
            c_dx = int(rng.integers(8, 28))
            band[..., 0] = np.roll(band[..., 0], c_dx, axis=1)
            band[..., 2] = np.roll(band[..., 2], -c_dx, axis=1)
            out[y0:y1] = band
        if rng.random() < 0.28:
            by = int(rng.integers(0, H - 6))
            bx = int(rng.integers(0, W - 260))
            bw = int(rng.integers(80, 320))
            col = (0, 230, 240) if rng.random() < 0.5 else (245, 30, 75)
            out[by : min(H, by + 4), bx : min(W, bx + bw)] = col
    return out


def apply_camera_rig(frame_rgb, cam_cfg, u, t_abs, bpm, pump=0.0, shake=0.0):
    """Apply whole-frame 2D camera dolly/tilt/whip + drum-beat pump & recoil shake."""
    beat_sec = 60.0 / bpm
    u_beat = (t_abs % beat_sec) / beat_sec
    kick = math.exp(-u_beat * 10.5)

    if cam_cfg:
        ease = cam_cfg.get("ease", "snap")
        scale = eval_param(cam_cfg.get("scale"), u, 1.0, ease)
        dx = eval_param(cam_cfg.get("x"), u, 0.0, ease)
        dy = eval_param(cam_cfg.get("y"), u, 0.0, ease)
        rot = eval_param(cam_cfg.get("rot"), u, 0.0, ease)
    else:
        scale, dx, dy, rot = 1.0, 0.0, 0.0, 0.0

    scale *= 1.0 + pump * kick
    if shake > 0.1 and kick > 0.05:
        dx += shake * kick * math.sin(u_beat * 34.0 + t_abs * 17.0)
        dy += shake * 0.65 * kick * math.cos(u_beat * 28.0 + t_abs * 13.0)

    if abs(scale - 1.0) < 1e-4 and abs(dx) < 0.2 and abs(dy) < 0.2 and abs(rot) < 1e-3:
        return frame_rgb

    # Auto-boost minimum scale when panning/rotating so BORDER_REFLECT never shows mirrored stripes
    rad = abs(math.radians(rot))
    rot_req = math.cos(rad) + (H / float(W)) * math.sin(rad)
    min_scale = max(rot_req, 1.0 + 2.0 * abs(dx) / W + 0.04, 1.0 + 2.0 * abs(dy) / H + 0.04)
    scale = max(scale, min_scale)

    M = cv2.getRotationMatrix2D((W / 2.0, H / 2.0), rot, scale)
    M[0, 2] += dx
    M[1, 2] += dy
    return cv2.warpAffine(frame_rgb, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)


def prepare_fg_layers(char_rgb, char_a, sc, u=0.0, dx_extra=0.0, scale_mul=1.0):
    ease = sc.get("ease", "smooth")
    anchor_bot = sc.get("anchor") == "bottom"
    scale = eval_param(sc.get("scale"), u, 1.1, ease) * scale_mul
    dx = eval_param(sc.get("x"), u, 0.0, ease) + dx_extra
    dy = eval_param(sc.get("y"), u, 0.0 if anchor_bot else -10.0, ease)
    rot = eval_param(sc.get("rot"), u, 0.0, ease)
    if anchor_bot:
        scale = max(scale, 1.03)
        dy = max(0.0, dy)
        pivot = (W / 2.0, float(H))
    else:
        pivot = (W / 2.0, H / 2.0)

    M = cv2.getRotationMatrix2D(pivot, rot, scale)
    M[0, 2] += dx
    M[1, 2] += dy

    fg_rgb = cv2.warpAffine(char_rgb, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    fg_a = cv2.warpAffine(char_a, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

    ol_a = None
    ol_val = sc.get("outline", "white")
    if ol_val is not None:
        kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))
        dil = cv2.dilate(fg_a, kern)
        ol_a = cv2.GaussianBlur(dil.astype(np.float32), (0, 0), 0.8) / 255.0
    return fg_rgb, fg_a, ol_a


def composite_character(bg_rgb, fg_rgb, fg_a, ol_a, sc, t_sec, bpm, palette):
    out = bg_rgb.astype(np.float32)

    # Optional chromatic tri-ghost (Mira-style flanking silhouettes)
    ghost = sc.get("tri_ghost")
    if ghost:
        g_left = np.array(parse_color(ghost[0], palette), dtype=np.float32)
        g_right = np.array(parse_color(ghost[1], palette), dtype=np.float32)
        shift = int(sc.get("ghost_shift", 190))
        beat_sec = 60.0 / bpm
        gk = ease_out4(t_sec / max(1e-4, 0.9 * beat_sec))
        sx = int(round(shift * gk))
        for dir_s, gcol in ((-sx, g_left), (sx, g_right)):
            if dir_s == 0:
                continue
            ga = np.zeros((H, W), dtype=np.float32)
            x0, x1 = max(0, dir_s), min(W, W + dir_s)
            ga[:, x0:x1] = fg_a[:, x0 - dir_s : x1 - dir_s].astype(np.float32) / 255.0
            ga *= float(sc.get("ghost_alpha", 0.92))
            out = out * (1.0 - ga[..., None]) + gcol * ga[..., None]

    # Optional atmospheric rim glow around character silhouette (fast 1/4-res blur)
    rim_col_val = sc.get("rim_glow")
    if rim_col_val is not None:
        rim_col = np.array(parse_color(rim_col_val, palette), dtype=np.float32)
        fa_sm = cv2.resize(fg_a.astype(np.float32) / 255.0, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        glow_sm = cv2.GaussianBlur(fa_sm, (0, 0), max(1.0, float(sc.get("rim_r", 16.0)) / 4.0))
        glow_a = cv2.resize(glow_sm, (W, H), interpolation=cv2.INTER_LINEAR)
        out = np.clip(out + rim_col * glow_a[..., None] * float(sc.get("rim_strength", 0.45)), 0, 255)

    # 3. Shadow (moves out to +46, +26 over 1.3 beats)
    sh_val = sc.get("shadow")
    if sh_val is not None:
        sh_col = np.array(parse_color(sh_val, palette), dtype=np.float32)
        beat_sec = 60.0 / bpm
        k = ease_out4(t_sec / max(1e-4, 1.3 * beat_sec))
        sx, sy = int(round(46.0 * k)), int(round(26.0 * k))
        if sx == 0 and sy == 0:
            sh_a = fg_a.astype(np.float32) / 255.0
        else:
            sh_a = np.zeros((H, W), dtype=np.float32)
            x0, y0 = max(0, sx), max(0, sy)
            x1, y1 = min(W, W + sx), min(H, H + sy)
            sh_a[y0:y1, x0:x1] = fg_a[y0 - sy : y1 - sy, x0 - sx : x1 - sx].astype(np.float32) / 255.0
        out = out * (1.0 - sh_a[..., None]) + sh_col * sh_a[..., None]

    # 4. Outline (11px circle dilation, 0.8px blur)
    ol_val = sc.get("outline", "white")
    if ol_val is not None and ol_a is not None:
        ol_col = np.array(parse_color(ol_val, palette), dtype=np.float32)
        out = out * (1.0 - ol_a[..., None]) + ol_col * ol_a[..., None]

    # 5. Character
    fa = fg_a.astype(np.float32)[..., None] / 255.0
    out = out * (1.0 - fa) + fg_rgb.astype(np.float32) * fa
    return np.clip(out, 0, 255).astype(np.uint8)


def render_scene_frames(idx, sc, timeline, root_dir, palette, font_path, only_indices=None):
    bpm = float(timeline.get("bpm", 120))
    bg_cfg = sc.get("bg", {"type": "plain", "color": "cream"})
    screen = sc.get("screen", "green")
    clip_val = sc.get("clip")
    has_clip = bool(clip_val)

    raw_frames, clip_fps, is_img, ref_val = None, 24.0, False, None
    if has_clip:
        clip_p = root_dir / clip_val
        raw_frames, clip_fps, is_img = load_clip_frames(clip_p)

        def get_up(j):
            f = raw_frames[j]
            return cv2.resize(f, (W, H), interpolation=cv2.INTER_LANCZOS4) if (f.shape[1], f.shape[0]) != (W, H) else f

        if screen != "none":
            sample_idxs = np.linspace(0, len(raw_frames) - 1, min(9, len(raw_frames)), dtype=int)
            ref_val = cut_mod.measure([get_up(int(j)) for j in sample_idxs], screen)

    keyed_cache = {}
    fg_cache = {}
    font_cache = {}
    n_out = max(1, int(round(float(sc["len"]) * FPS)))
    speed = float(sc.get("speed", 1.0))
    start_f = int(sc.get("from", 0))
    words = sc.get("words", [])
    tone = sc.get("tone")
    grade = sc.get("grade")
    deblush = bool(sc.get("deblush", timeline.get("deblush", False)))
    fx_cfg = sc.get("fx") or timeline.get("fx")
    silhouette = sc.get("silhouette")
    is_drift = bool(sc.get("drift"))
    is_animated = is_drift or any(isinstance(sc.get(k), (list, tuple)) for k in ("x", "y", "scale", "rot"))
    cam_cfg = sc.get("cam")
    pump = float(sc.get("pump", timeline.get("pump", 0.0)))
    shake = float(sc.get("shake", timeline.get("shake", 0.0)))
    t_abs_start = float(sc.get("_t_abs_start", 0.0))
    glitch_at = sc.get("glitch_at", [])
    flash_in = int(sc.get("flash_in", 0))
    fg_z_cfg = sc.get("fg_z")

    indices = range(n_out) if only_indices is None else only_indices
    out_frames = []
    for k in indices:
        t_sec = k / FPS
        t_abs = t_abs_start + t_sec
        u = k / max(1, n_out - 1)
        frame = render_bg(bg_cfg, t_sec, bpm, palette, font_path)
        for wd in words:
            if wd.get("front", True) is False:
                frame = draw_word_layer(frame, wd, t_sec, bpm, palette, font_path, font_cache)

        if has_clip:
            src_idx = 0 if is_img else min(len(raw_frames) - 1, max(0, int(round(start_f + t_sec * clip_fps * speed))))
            if src_idx not in keyed_cache:
                rgb = get_up(src_idx)
                if screen == "none":
                    a = np.full((H, W), 255, dtype=np.uint8)
                    c = rgb
                else:
                    c, a = cut_mod.cut(rgb, ref_val, screen)
                if deblush and silhouette is None and not tone:
                    c = apply_deblush(c)
                if silhouette is not None:
                    scol = np.array(parse_color(silhouette, palette), dtype=np.uint8)
                    c = np.empty_like(rgb)
                    c[:] = scol
                elif tone:
                    c = apply_tone(c, tone, palette)
                elif grade:
                    c = apply_grade(c, grade)
                keyed_cache[src_idx] = (c, a)
            c, a = keyed_cache[src_idx]

            if is_animated:
                dx_ex = math.sin(t_sec * 0.9) * 14.0 if is_drift else 0.0
                sc_mul = (1.0 + 0.015 * math.sin(t_sec * 0.7)) if is_drift else 1.0
                fg_rgb, fg_a, ol_a = prepare_fg_layers(c, a, sc, u=u, dx_extra=dx_ex, scale_mul=sc_mul)
            else:
                if src_idx not in fg_cache:
                    fg_cache[src_idx] = prepare_fg_layers(c, a, sc)
                fg_rgb, fg_a, ol_a = fg_cache[src_idx]
            frame = composite_character(frame, fg_rgb, fg_a, ol_a, sc, t_sec, bpm, palette)

        # Whole-frame parallax camera + beat punch BEFORE crisp foreground words (or keep words locked/cinematic)
        frame = apply_camera_rig(frame, cam_cfg, u, t_abs, bpm, pump=pump, shake=shake)
        if fg_z_cfg:
            frame = draw_fg_z_particles(frame, fg_z_cfg, t_sec, palette)

        for wd in words:
            if wd.get("front", True) is not False:
                frame = draw_word_layer(frame, wd, t_sec, bpm, palette, font_path, font_cache)

        if any(abs(t_sec - float(gt)) < 0.085 for gt in glitch_at):
            frame = apply_glitch_burst(frame, idx * 1000 + k, strength=1.0)
        if k < flash_in:
            if sc.get("flash_mode") == "invert":
                frame = 255 - frame
            else:
                frame = np.clip(frame.astype(np.float32) + 85.0 * (1.0 - k / max(1, flash_in)), 0, 255).astype(np.uint8)
        if fx_cfg:
            frame = apply_post_fx(frame, fx_cfg, idx * 500 + k)
        out_frames.append(frame)
    return out_frames


def apply_cut_transition(prev_frame, next_frame, mode, u, accent_rgb):
    # u in [0, 1] over 0.25s (12 frames)
    out = prev_frame.copy()
    if mode == "iris":
        yy, xx = np.ogrid[:H, :W]
        dist = np.sqrt((xx - W / 2.0) ** 2 + (yy - H / 2.0) ** 2)
        max_r = math.hypot(W / 2.0, H / 2.0)
        r_new = u * max_r
        r_ring = min(max_r * 1.1, r_new + 44.0)
        out[dist <= r_ring] = accent_rgb
        out[dist <= r_new] = next_frame[dist <= r_new]
    elif mode == "bar":
        yy, xx = np.ogrid[:H, :W]
        proj = xx + 0.45 * yy
        p_max = W + 0.45 * H
        edge = u * (p_max + 90.0) - 45.0
        out[(proj <= edge + 55.0) & (proj > edge)] = accent_rgb
        out[proj <= edge] = next_frame[proj <= edge]
    elif mode == "slice":
        stripes = 8
        sh = H // stripes
        for s in range(stripes):
            y0, y1 = s * sh, H if s == stripes - 1 else (s + 1) * sh
            su = max(0.0, min(1.0, u * 1.25 - (s % 3) * 0.1))
            cut_x = int(su * W)
            if s % 2 == 0:
                out[y0:y1, : min(W, cut_x + 24)] = accent_rgb
                out[y0:y1, :cut_x] = next_frame[y0:y1, :cut_x]
            else:
                x0 = W - cut_x
                out[y0:y1, max(0, x0 - 24) :] = accent_rgb
                out[y0:y1, x0:] = next_frame[y0:y1, x0:]
    elif mode == "glitch":
        mix = prev_frame if u < 0.45 else next_frame
        out = apply_glitch_burst(mix, int(u * 1000) + 77, strength=1.25 - 0.5 * abs(u - 0.5))
    elif mode == "vortex":
        yy, xx = np.ogrid[:H, :W]
        dist = np.sqrt((xx - W / 2.0) ** 2 + (yy - H / 2.0) ** 2)
        max_r = math.hypot(W / 2.0, H / 2.0)
        r_new = (u ** 0.75) * max_r
        out[dist <= r_new + 95.0] = (0, 224, 224)
        out[dist <= r_new + 55.0] = accent_rgb
        out[dist <= r_new] = next_frame[dist <= r_new]
    else:
        return next_frame
    return out


def main():
    tl_path = Path(sys.argv[1]).resolve()
    out_path = Path(sys.argv[2]).resolve()
    tl = json.loads(tl_path.read_text(encoding="utf8"))
    root_dir = tl_path.parent

    palette = dict(DEFAULT_PALETTE)
    for k, v in tl.get("palette", {}).items():
        palette[k] = parse_color(v, palette)
    font_path = str(root_dir / tl["font"]) if tl.get("font") and not Path(tl["font"]).is_absolute() else (tl.get("font") or find_default_font())

    scenes = tl["scenes"]
    t_run = 0.0
    for sc in scenes:
        sc["_t_abs_start"] = t_run
        t_run += float(sc["len"])
    if len(sys.argv) > 3 and sys.argv[3] == "still":
        s_idx = int(sys.argv[4])
        times = list(map(float, sys.argv[5:]))
        n_out = max(1, int(round(float(scenes[s_idx]["len"]) * FPS)))
        idxs = [max(0, min(n_out - 1, int(round(ts * FPS)))) for ts in times]
        strips = render_scene_frames(s_idx, scenes[s_idx], tl, root_dir, palette, font_path, only_indices=idxs)
        merged = np.hstack(strips) if len(strips) > 1 else strips[0]
        cv2.imwrite(str(out_path), cv2.cvtColor(merged, cv2.COLOR_RGB2BGR))
        print(f"Saved still {out_path}")
        return

    jobs = max(1, int(tl.get("jobs", 4)))
    with ThreadPoolExecutor(max_workers=jobs) as ex:
        scene_batches = list(ex.map(lambda args: render_scene_frames(args[0], args[1], tl, root_dir, palette, font_path), enumerate(scenes)))

    cut_cols = [parse_color(c, palette) for c in tl.get("cut_colors", ["yellow", "red", "cyan"])]
    trans_len = int(round(0.25 * FPS))  # 12 frames

    final_frames = []
    for i, batch in enumerate(scene_batches):
        cut_mode = scenes[i].get("cut")
        if i > 0 and cut_mode in ("iris", "bar", "slice", "glitch", "vortex") and final_frames:
            prev_tail = final_frames[-1]
            accent = cut_cols[i % len(cut_cols)]
            for k in range(min(trans_len, len(batch))):
                u = (k + 1) / float(trans_len)
                batch[k] = apply_cut_transition(prev_tail, batch[k], cut_mode, u, accent)
        final_frames.extend(batch)

    total_dur = len(final_frames) / FPS
    tmp_vid = out_path.with_suffix(".tmp_noaudio.mp4")
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        str(tmp_vid),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in final_frames:
        proc.stdin.write(f.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg video encode failed")

    audio = tl.get("audio")
    if audio:
        audio_p = root_dir / audio if not Path(audio).is_absolute() else Path(audio)
        a_start = float(tl.get("audio_start", 0.0))
        mux = [
            "ffmpeg", "-nostdin", "-v", "error", "-y",
            "-i", str(tmp_vid),
            "-ss", str(a_start), "-t", f"{total_dur:.6f}", "-i", str(audio_p),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            str(out_path),
        ]
        subprocess.run(mux, check=True)
        tmp_vid.unlink(missing_ok=True)
    else:
        tmp_vid.replace(out_path)
    print(f"Composed {out_path} ({len(final_frames)} frames, {total_dur:.3f}s @ {FPS}fps)")


if __name__ == "__main__":
    main()
