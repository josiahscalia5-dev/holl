"""tunnel_structure.py - big-structure check of a tunnel render against HIS approved IMAGE2 (owner 12-08 07:50 reference-QC workflow).

Measures what the eye calls "structure": the waterway path (curvature) and width per image row, where the edges / outlines sit
(50 % overlay + edge overlay), and the colour of the big areas (mean colour swatches + CIEDE2000). Same camera / same size images
only (the IMAGE2-matched inspection camera); nothing is warped, so placement errors stay visible.

Run (packages from the local uv cache):
  uv run --quiet --python 3.12 --with numpy --with pillow --with scikit-image --with opencv-python-headless python -I \
      Tools/qc/tunnel_structure.py --ref <IMAGE2.png> --img "round 5=<r5.png>" --img "round 6a=<r6a.png>" --tag <name>
Outputs Captures/qc/<tag>/STRUCTURE.jpg (sheet), structure.json (numbers), SIDE_BY_SIDE.jpg (his | previous | improved).
"""
import argparse, json, os
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from skimage.color import rgb2lab, deltaE_ciede2000

ROOT = "C:/Users/josia/thanksgiving"
COLS = [(255, 255, 255), (255, 170, 40), (60, 255, 120), (80, 200, 255), (255, 90, 200)]


def font(sz, bold=False):
    for f in (["C:/Windows/Fonts/arialbd.ttf"] if bold else []) + ["C:/Windows/Fonts/arial.ttf"]:
        try:
            return ImageFont.truetype(f, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def water_rows(rgb, y0, y1, step):
    """Per row: (centre x, width) of the main waterway run (saturated blue / cyan incl. its white chevrons)."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0].astype(int), hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    m = (((h >= 88) & (h <= 128) & (s >= 70) & (v >= 70)) * 255).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 15)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    W = rgb.shape[1]
    out = {}
    prev_c = None
    for y in range(y0, y1, step):
        row = m[y] > 0
        runs, x = [], 0
        while x < W:
            if row[x]:
                x2 = x
                while x2 < W and row[x2]:
                    x2 += 1
                runs.append((x, x2))
                x = x2
            else:
                x += 1
        runs = [r for r in runs if r[1] - r[0] >= 12]
        if not runs:
            continue
        if prev_c is None:
            r = max(runs, key=lambda r: r[1] - r[0])
        else:   # follow the same waterway upward (nearest to the previous centre, prefer wide runs)
            r = min(runs, key=lambda r: abs((r[0] + r[1]) / 2 - prev_c) - 0.3 * (r[1] - r[0]))
        c = (r[0] + r[1]) / 2.0
        prev_c = c
        out[y] = (c, r[1] - r[0], r[0], r[1])
    return out, m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default=ROOT + "/Reference/tunnel_interior_1207/TUNNEL_INTERIOR_REFERENCE_owner_1830.png")
    ap.add_argument("--img", action="append", required=True, help='"label=path" (oldest first; the last one = the newest)')
    ap.add_argument("--regions", default=ROOT + "/Tools/qc/regions_tunnel_img2.json")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", default=ROOT + "/Captures/qc")
    ap.add_argument("--y0", type=int, default=470)
    a = ap.parse_args()
    out = os.path.join(a.out, a.tag)
    os.makedirs(out, exist_ok=True)

    ref = Image.open(a.ref).convert("RGB")
    W, H = ref.size
    imgs = []
    for s in a.img:
        lab, p = s.split("=", 1)
        im = Image.open(p).convert("RGB")
        if im.size != ref.size:
            im = im.resize(ref.size, Image.LANCZOS)
        imgs.append((lab, p, im))
    R = json.load(open(a.regions, encoding="utf-8"))
    sx, sy = W / R["space"][0], H / R["space"][1]
    F, FB, FS = font(22), font(26, True), font(18)

    # ---- waterway path per row ----
    step = 10
    ref_rows, ref_mask = water_rows(np.asarray(ref), a.y0, H, step)
    res = dict(ref=a.ref, images=[], rows=sorted(ref_rows))
    path = ref.copy()
    d = ImageDraw.Draw(path)

    def draw_rows(rows, col, wdt):
        pts = [(rows[y][0], y) for y in sorted(rows)]
        if len(pts) > 1:
            d.line(pts, fill=col, width=wdt)
        for y in sorted(rows)[::3]:
            c, w_, l, r = rows[y]
            d.line([(l, y), (l, y + 2)], fill=col, width=4)
            d.line([(r, y), (r, y + 2)], fill=col, width=4)
    draw_rows(ref_rows, COLS[0], 7)
    for k, (lab, p, im) in enumerate(imgs):
        rows, _ = water_rows(np.asarray(im), a.y0, H, step)
        draw_rows(rows, COLS[1 + k % 4], 5)
        common = [y for y in ref_rows if y in rows]
        dx = [rows[y][0] - ref_rows[y][0] for y in common]
        wr = [rows[y][1] / max(1, ref_rows[y][1]) for y in common]
        bands = {}
        for name, (ya, yb) in {"near (y 800-940)": (800, 941), "mid (y 620-800)": (620, 800), "far (y 470-620)": (470, 620)}.items():
            sel = [i for i, y in enumerate(common) if ya <= y < yb]
            if sel:
                bands[name] = dict(centre_dx_px=round(float(np.mean([dx[i] for i in sel])), 1),
                                   width_ratio=round(float(np.mean([wr[i] for i in sel])), 2))
        # curvature proxy: how far the centre moves sideways from the nearest to the farthest measured row
        def sweep(rr):
            ys = sorted(rr)
            return round(float(rr[ys[0]][0] - rr[ys[-1]][0]), 1) if len(ys) > 1 else None
        res["images"].append(dict(label=lab, path=p, rows_measured=len(common), bands=bands,
                                  sweep_far_minus_near_px=sweep(rows), ref_sweep_px=sweep(ref_rows),
                                  mean_abs_centre_dx_px=round(float(np.mean(np.abs(dx))), 1) if dx else None))
    y = 8
    for k, lab in enumerate(["HIS IMAGE2 waterway (centre + edges)"] + [i[0] for i in imgs]):
        d.rectangle([8, y, 8 + 30, y + 22], fill=COLS[k if k == 0 else 1 + (k - 1) % 4])
        d.text((46, y - 2), lab, fill=(255, 255, 255), font=F)
        y += 30

    # ---- overlays (newest image) ----
    newest = imgs[-1][2]
    ov = Image.blend(ref, newest, 0.5)
    ge = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(np.asarray(ref), cv2.COLOR_RGB2GRAY), (5, 5), 1.4), 50, 130)
    gn = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(np.asarray(newest), cv2.COLOR_RGB2GRAY), (5, 5), 1.4), 50, 130)
    eo = np.zeros((H, W, 3), np.uint8)
    eo[ge > 0] = (0, 230, 255)
    eo[gn > 0] = (255, 60, 220)
    eo[(ge > 0) & (gn > 0)] = (255, 255, 255)
    eo = Image.fromarray(eo)

    # ---- big-area colours ----
    sw = []
    for r in R["landscape"]:
        if not r["id"].startswith("S"):
            continue
        x0, y0, x1, y1 = [int(round(v)) for v in (r["box"][0] * sx, r["box"][1] * sy, r["box"][2] * sx, r["box"][3] * sy)]
        a_ = np.asarray(ref.crop((x0, y0, x1, y1))).astype(np.float32) / 255.0
        ent = dict(id=r["id"], name=r["name"], ref_mean=[round(float(v) * 255) for v in a_.reshape(-1, 3).mean(0)], images=[])
        la = rgb2lab(a_)
        for lab, p, im in imgs:
            b_ = np.asarray(im.crop((x0, y0, x1, y1))).astype(np.float32) / 255.0
            lb = rgb2lab(b_)
            ent["images"].append(dict(label=lab, mean=[round(float(v) * 255) for v in b_.reshape(-1, 3).mean(0)],
                                      dE=round(float(deltaE_ciede2000(la, lb).mean()), 1),
                                      dL=round(float(lb[..., 0].mean() - la[..., 0].mean()), 1),
                                      chroma_ratio=round(float(np.hypot(lb[..., 1], lb[..., 2]).mean() / max(1e-3, np.hypot(la[..., 1], la[..., 2]).mean())), 2)))
        sw.append(ent)
    res["areas"] = sw
    json.dump(res, open(os.path.join(out, "structure.json"), "w", encoding="utf-8"), indent=1)

    # ---- side by side (his | previous | improved) ----
    tw = 820
    th = int(tw * H / W)
    n = 1 + len(imgs)
    sbs = Image.new("RGB", (n * tw + (n + 1) * 10, th + 56), (14, 12, 20))
    ds = ImageDraw.Draw(sbs)
    for k, (lab, im) in enumerate([("HIS approved IMAGE2", ref)] + [(i[0], i[2]) for i in imgs]):
        x = 10 + k * (tw + 10)
        sbs.paste(im.resize((tw, th), Image.LANCZOS), (x, 46))
        ds.text((x, 10), lab, fill=(255, 230, 150) if k else (130, 255, 220), font=FB)
    sbs.save(os.path.join(out, "SIDE_BY_SIDE.jpg"), quality=88)

    # ---- structure sheet ----
    cw = 820
    ch = int(cw * H / W)
    sheet = Image.new("RGB", (2 * cw + 30, 2 * ch + 120 + 40 + 34 * (len(sw) + 1) + 40 + 30 * len(imgs)), (14, 12, 20))
    dd = ImageDraw.Draw(sheet)
    dd.text((10, 8), "STRUCTURE %s - HIS IMAGE2 vs %s (same camera, nothing warped)" % (a.tag, " / ".join(i[0] for i in imgs)),
            fill=(255, 255, 255), font=FB)
    tiles = [(path, "WATERWAY PATH: white = HIS, colours = renders (centre line + edge ticks)"),
             (ov, "50 %% OVERLAY: HIS + %s" % imgs[-1][0]),
             (eo, "EDGES: cyan = HIS only, magenta = %s only, white = both" % imgs[-1][0]),
             (Image.open(os.path.join(out, "SIDE_BY_SIDE.jpg")).convert("RGB"), "SIDE BY SIDE")]
    for k, (t, s) in enumerate(tiles):
        x, y = 10 + (k % 2) * (cw + 10), 44 + (k // 2) * (ch + 40)
        dd.text((x, y), s, fill=(255, 230, 150), font=FS)
        sheet.paste(t.resize((cw, ch), Image.LANCZOS) if k < 3 else t.resize((cw, int(cw * t.height / t.width)), Image.LANCZOS), (x, y + 24))
    y = 44 + 2 * (ch + 40) + 10
    dd.text((10, y), "Waterway (rows y >= %d): centre offset px (+ = right of HIS) and width ratio; sweep = how far the centre moves left from near to far" % a.y0,
            fill=(255, 255, 255), font=FS)
    y += 26
    for im in res["images"]:
        bd = "; ".join("%s dx %+.0f w x%.2f" % (k, v["centre_dx_px"], v["width_ratio"]) for k, v in im["bands"].items())
        dd.text((10, y), "%s: sweep %s px (HIS %s px) | %s" % (im["label"], im["sweep_far_minus_near_px"], im["ref_sweep_px"], bd),
                fill=(220, 220, 230), font=FS)
        y += 28
    y += 10
    dd.text((10, y), "Big areas: mean colour HIS | renders (CIEDE2000 dE, lightness dL, colourfulness x)", fill=(255, 255, 255), font=FS)
    y += 30
    for ent in sw:
        dd.rectangle([10, y, 60, y + 26], fill=tuple(ent["ref_mean"]))
        x = 70
        for im in ent["images"]:
            dd.rectangle([x, y, x + 50, y + 26], fill=tuple(im["mean"]))
            dd.text((x + 56, y + 2), "%s dE %.0f dL %+.0f x%.2f" % (im["label"][:12], im["dE"], im["dL"], im["chroma_ratio"]),
                    fill=(220, 220, 230), font=FS)
            x += 380
        dd.text((x, y + 2), ent["name"], fill=(255, 230, 150), font=FS)
        y += 34
    sheet = sheet.crop((0, 0, sheet.width, min(sheet.height, y + 10)))
    if sheet.width > 1800:
        sheet = sheet.resize((1800, int(sheet.height * 1800 / sheet.width)), Image.LANCZOS)
    sheet.save(os.path.join(out, "STRUCTURE.jpg"), quality=86)
    print(json.dumps(res["images"], indent=1))
    for ent in sw:
        print(ent["id"], ent["name"], "HIS", ent["ref_mean"], " | ".join("%s dE %.1f dL %+.1f x%.2f" % (i["label"], i["dE"], i["dL"], i["chroma_ratio"]) for i in ent["images"]))
    print("SHEET", os.path.join(out, "STRUCTURE.jpg"))


if __name__ == "__main__":
    main()
