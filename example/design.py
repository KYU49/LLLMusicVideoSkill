import json, os, sys, time, uuid, mimetypes, urllib.request, urllib.error
from pathlib import Path
import numpy as np
from PIL import Image

B = os.environ.get("H3_URL", "http://127.0.0.1:8700")
WAIT = ("queued", "running", "waiting", "pending", "preparing")
COLORS = {"green": (60, 240, 40), "blue": (40, 72, 240)}


def req(m, p, body=None, ct="application/json"):
    try:
        return json.load(
            urllib.request.urlopen(
                urllib.request.Request(B + p, method=m, data=body, headers={"Content-Type": ct} if body else {}),
                timeout=120,
            )
        )
    except urllib.error.HTTPError as e:
        raise SystemExit(f"{e.code} {e.read().decode('utf-8', 'replace')[:600]}")
    except urllib.error.URLError as e:
        raise SystemExit(f"{B} につながらない ({e.reason})")


def upload(p):
    p = Path(p)
    bd = uuid.uuid4().hex
    h = f'--{bd}\r\nContent-Disposition: form-data; name="files"; filename="{p.name}"\r\nContent-Type: {mimetypes.guess_type(p.name)[0] or "image/png"}\r\n\r\n'
    r = req("POST", "/api/uploads", h.encode("utf-8") + p.read_bytes() + f"\r\n--{bd}--\r\n".encode(), f"multipart/form-data; boundary={bd}")
    return (r[0] if isinstance(r, list) else r["items"][0])["id"]


def submit(tab, kind, params):
    return req("POST", "/api/jobs", json.dumps({"tab": tab, "kind": kind, "params": params}).encode())["id"]


def fetch(j, out):
    while (q := req("GET", f"/api/jobs/{j}"))["status"] in WAIT:
        time.sleep(2)
    g = [x for x in req("GET", "/api/gallery?limit=80") if x.get("job_id") == j]
    if not g:
        return str(q.get("error") or q["status"])[:300]
    u = g[0]["url"]
    Path(out).write_bytes(urllib.request.urlopen(u if u.startswith("http") else B + u, timeout=120).read())
    return None


def composite_on_paper(src_path, dst_path, screen="green", crop=None, out_size=None, margin=24):
    bg_rgb = COLORS[screen]
    im = Image.open(src_path).convert("RGBA")
    if crop:
        x, y, w, h = crop
        im = im.crop((x, y, x + w, y + h))
    else:
        alpha = np.array(im)[..., 3]
        ys, xs = np.where(alpha > 16)
        if len(xs):
            im = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    arr = np.array(im).astype(np.float32)
    a = arr[..., 3:4] / 255.0
    # Un-premultiply/harden near-opaque edge slightly to suppress dark fringe artifacts
    a_clean = np.clip((a - 0.08) / 0.92, 0.0, 1.0)
    rgb = arr[..., :3] * a_clean + np.array(bg_rgb, dtype=np.float32) * (1.0 - a_clean)
    fg = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")

    if out_size:
        ow, oh = out_size
        canvas = Image.new("RGB", (ow, oh), bg_rgb)
        scale = min((ow - 2 * margin) / fg.width, (oh - 2 * margin) / fg.height)
        nw, nh = max(1, int(round(fg.width * scale))), max(1, int(round(fg.height * scale)))
        fg_r = fg.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas.paste(fg_r, ((ow - nw) // 2, oh - margin - nh))
        canvas.save(dst_path)
    else:
        fg.save(dst_path)


def make_direct_sheet(front_path, back_path, dst_path, screen="green"):
    bg_rgb = COLORS[screen]
    ow, oh = 1088, 704
    canvas = Image.new("RGB", (ow, oh), bg_rgb)
    for idx, p in enumerate((front_path, back_path)):
        im = Image.open(p).convert("RGBA")
        alpha = np.array(im)[..., 3]
        ys, xs = np.where(alpha > 16)
        im = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
        arr = np.array(im).astype(np.float32)
        a = np.clip((arr[..., 3:4] / 255.0 - 0.08) / 0.92, 0.0, 1.0)
        rgb = arr[..., :3] * a + np.array(bg_rgb, dtype=np.float32) * (1.0 - a)
        fg = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
        box_w, box_h = ow // 2 - 20, oh - 40
        scale = min(box_w / fg.width, box_h / fg.height)
        nw, nh = int(round(fg.width * scale)), int(round(fg.height * scale))
        fg_r = fg.resize((nw, nh), Image.Resampling.LANCZOS)
        cx = idx * (ow // 2) + (ow // 2 - nw) // 2
        cy = (oh - nh) // 2
        canvas.paste(fg_r, (cx, cy))
    canvas.save(dst_path)


def main():
    cmd = sys.argv[1]
    if cmd == "paper":
        src, dst, screen = sys.argv[2], sys.argv[3], sys.argv[4]
        crop = tuple(map(int, sys.argv[5].split(","))) if len(sys.argv) > 5 and sys.argv[5] != "-" else None
        size = tuple(map(int, sys.argv[6].split("x"))) if len(sys.argv) > 6 else (704, 704)
        margin = int(sys.argv[7]) if len(sys.argv) > 7 else 24
        composite_on_paper(src, dst, screen, crop=crop, out_size=size, margin=margin)
    elif cmd == "direct_sheet":
        make_direct_sheet(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "green")
    elif cmd == "sheet":
        # design.py sheet <who.txt_or_json> <seeds> <front.png> <back.png> <out_dir>
        cfg_p = Path(sys.argv[2])
        who = json.loads(cfg_p.read_text(encoding="utf8"))["who"] if cfg_p.suffix == ".json" else cfg_p.read_text(encoding="utf8").strip()
        seeds = list(map(int, sys.argv[3].split(",")))
        front_p, back_p, out_dir = Path(sys.argv[4]), Path(sys.argv[5]), Path(sys.argv[6])
        out_dir.mkdir(parents=True, exist_ok=True)
        blank = out_dir / "_blank_1088x704.png"
        Image.new("RGB", (1088, 704), COLORS["green"]).save(blank)
        f_g = out_dir / "_ref_front.png"
        b_g = out_dir / "_ref_back.png"
        composite_on_paper(front_p, f_g, "green", out_size=(768, 768))
        composite_on_paper(back_p, b_g, "green", out_size=(768, 768))
        refs = [upload(blank), upload(f_g), upload(b_g)]
        prompt = (
            f"Image 1 is an empty sheet of paper. Draw a character design sheet on it: the same single character twice, side by side, "
            f"full body from head to shoes, standing straight with relaxed arms slightly away from the body (not T-pose). "
            f"On the left seen from the front, on the right seen exactly from behind. Same height, both completely inside the picture. "
            f"The character is {who}. "
            f"Image 2 is the finished front view: copy its face, hair, clothes, colors, proportions and mole exactly. "
            f"Image 3 shows how the hair and the clothes look from behind; draw the back view in the clothes of image 2. "
            f"The background is one flat sheet of vivid light green (#3CF028), the same color everywhere: no shadow, no floor, no gradient, no outline glow. "
            f"Hand-drawn 2D anime character design, crisp thin line art, two-tone cel shading. No text, no color swatches, no extra heads."
        )
        jobs = [(s, submit("image", "h3image.edit", {"prompt": prompt, "width": 1088, "height": 704, "seed": s, "steps": 16, "references": refs, "style": "none", "angle": "none"})) for s in seeds]
        for s, j in jobs:
            e = fetch(j, out_dir / f"sheet_{s}.png")
            print("sheet", s, "ERR:" + e if e else "OK", flush=True)
    elif cmd == "face":
        cfg_p = Path(sys.argv[2])
        who = json.loads(cfg_p.read_text(encoding="utf8"))["who"] if cfg_p.suffix == ".json" else cfg_p.read_text(encoding="utf8").strip()
        seeds = list(map(int, sys.argv[3].split(",")))
        sheet_p, out_dir = Path(sys.argv[4]), Path(sys.argv[5])
        out_dir.mkdir(parents=True, exist_ok=True)
        refs = [upload(sheet_p)]
        if len(sys.argv) > 6:
            fg = out_dir / "_ref_face_src.png"
            composite_on_paper(sys.argv[6], fg, "green", out_size=(704, 704))
            refs.append(upload(fg))
        prompt = (
            f"Draw a front-facing bust-up portrait from the top of the head to the upper chest of the character in image 1 ({who}), "
            f"calm expression with closed mouth, looking straight forward. "
            f"Copy the face, mole, eyes, hair, red inner streak, necklace and collar from image 1{' and image 2' if len(refs) > 1 else ''} exactly. "
            f"Background is one flat sheet of vivid light green (#3CF028), no shadow, no gradient, no text."
        )
        jobs = [(s, submit("image", "h3image.edit", {"prompt": prompt, "width": 704, "height": 704, "seed": s, "steps": 16, "references": refs, "style": "none", "angle": "none"})) for s in seeds]
        for s, j in jobs:
            e = fetch(j, out_dir / f"face_{s}.png")
            print("face", s, "ERR:" + e if e else "OK", flush=True)
    else:
        raise SystemExit("Usage: design.py paper|direct_sheet|sheet|face ...")


if __name__ == "__main__":
    main()
