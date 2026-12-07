"""bwk_qc.py - Bubble Wash Kingdom visual QC (owner directive 2026-12-06 21:25, sections 3A / 3D / 6 / 8).

His approved frame vs an ACTUAL Unity capture: per-object region crops (Tools/qc/regions_opening.json), pixelmatch difference maps
(Tools/qc/pm_batch.mjs = mapbox/pixelmatch 8), colour difference (CIEDE2000), structure (SSIM), edge agreement (silhouette /
placement), detail (texture / flatness), lightness / chroma / hue shifts, numbered sheets, a markdown + JSON report, a history CSV and
an optional comparison with an earlier run (--prev) that flags improvements and regressions.
Numbers are SUPPORTING evidence for the eye, never an automatic art score.

Run (all packages come from the local uv cache):
  uv run --quiet --python 3.12 --with numpy --with pillow --with scikit-image --with opencv-python-headless python -I Tools/qc/bwk_qc.py \
      --his Reference/approved_opening_screen_1536.png --unity <unity_compare.png> --tag <name> [--mode landscape|phone] [--prev <tag>]
Outputs: Captures/qc/<tag>/ (QC_REPORT.md, qc.json, sheet_*.jpg, crops/, diff/), Captures/qc/history.csv.
"""
import argparse, csv, datetime, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2
from skimage.color import rgb2lab, deltaE_ciede2000
from skimage.metrics import structural_similarity

ROOT = "C:/Users/josia/thanksgiving"
QC = ROOT + "/Tools/qc"
NODE = os.environ.get("BWK_NODE", "node")


def font(sz, bold=False):
    for f in (("C:/Windows/Fonts/arialbd.ttf",) if bold else ()) + ("C:/Windows/Fonts/arial.ttf",):
        try:
            return ImageFont.truetype(f, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def sbox(b, sx, sy, w, h):
    x0, y0, x1, y1 = b
    x0, x1 = int(round(x0 * sx)), int(round(x1 * sx))
    y0, y1 = int(round(y0 * sy)), int(round(y1 * sy))
    return [max(0, x0), max(0, y0), min(w, max(x0 + 2, x1)), min(h, max(y0 + 2, y1))]


def hue_mean(rgb):
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(np.float32)
    m = hsv[:, 1] > 38  # saturation > 0.15
    if m.sum() < 20:
        return float("nan")
    a = np.deg2rad(hsv[m, 0] * 2.0)
    return float((np.rad2deg(np.arctan2(np.sin(a).mean(), np.cos(a).mean())) + 360.0) % 360.0)


def stats(rgb):
    f = rgb.astype(np.float32) / 255.0
    lab = rgb2lab(f)
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    return dict(
        mean_rgb=[round(float(v), 1) for v in rgb.reshape(-1, 3).mean(0)],
        L=float(lab[..., 0].mean()), chroma=float(np.hypot(lab[..., 1], lab[..., 2]).mean()), hue=hue_mean(rgb),
        detail=float(np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3)).mean()),
        white_pct=float(((lab[..., 0] > 92) & (np.hypot(lab[..., 1], lab[..., 2]) < 12)).mean() * 100.0),
    ), lab, g


def compare(a, b):
    """a = HIS crop, b = UNITY crop (same size uint8 RGB)."""
    sa, la, ga = stats(a)
    sb, lb, gb = stats(b)
    de = deltaE_ciede2000(la, lb)
    h, w = ga.shape
    win = 7 if min(h, w) >= 7 else max(3, (min(h, w) // 2) * 2 - 1)
    ssim = float(structural_similarity(ga, gb, data_range=255, win_size=win)) if min(h, w) >= 3 else float("nan")

    def edges(g):
        return cv2.Canny(cv2.GaussianBlur(g, (5, 5), 1.2), 40, 110) > 0
    ea, eb = edges(ga), edges(gb)
    k = np.ones((7, 7), np.uint8)
    da = cv2.dilate(ea.astype(np.uint8), k) > 0
    db = cv2.dilate(eb.astype(np.uint8), k) > 0
    prec = (eb & da).sum() / max(1, eb.sum())
    rec = (ea & db).sum() / max(1, ea.sum())
    f1 = float(2 * prec * rec / max(1e-6, prec + rec))
    dh = float("nan")
    if not (math.isnan(sa["hue"]) or math.isnan(sb["hue"])):
        dh = (sb["hue"] - sa["hue"] + 180.0) % 360.0 - 180.0
    m = dict(his=sa, unity=sb, dE_mean=float(de.mean()), dE_p90=float(np.percentile(de, 90)), ssim=ssim, edge_f1=f1,
             dL=sb["L"] - sa["L"], chroma_ratio=sb["chroma"] / max(1e-3, sa["chroma"]), dHue=dh,
             detail_ratio=sb["detail"] / max(1e-3, sa["detail"]))
    return m, de


def hints(m):
    out = []
    if m["dL"] > 6:
        out.append("paler / brighter than his (dL %+.0f)" % m["dL"])
    elif m["dL"] < -6:
        out.append("darker than his (dL %+.0f)" % m["dL"])
    if m["chroma_ratio"] < 0.85:
        out.append("less colourful (chroma x%.2f)" % m["chroma_ratio"])
    elif m["chroma_ratio"] > 1.18:
        out.append("more saturated (chroma x%.2f)" % m["chroma_ratio"])
    if not math.isnan(m["dHue"]) and abs(m["dHue"]) > 12:
        out.append("hue shifted %+.0f deg (his %.0f, Unity %.0f)" % (m["dHue"], m["his"]["hue"], m["unity"]["hue"]))
    if m["detail_ratio"] < 0.7:
        out.append("flatter, less detail (x%.2f)" % m["detail_ratio"])
    elif m["detail_ratio"] > 1.45:
        out.append("harsher / noisier detail (x%.2f)" % m["detail_ratio"])
    if m["edge_f1"] < 0.35:
        out.append("shapes / edges do not line up (edge F1 %.2f)" % m["edge_f1"])
    wd = m["unity"]["white_pct"] - m["his"]["white_pct"]
    if wd > 6:
        out.append("more white / washed-out pixels (+%.0f %%)" % wd)
    return out


def heat(de):
    v = np.clip(de / 40.0 * 255.0, 0, 255).astype(np.uint8)
    return cv2.cvtColor(cv2.applyColorMap(v, cv2.COLORMAP_TURBO), cv2.COLOR_BGR2RGB)


def fit(im, w, h, bg=(24, 22, 30)):
    t = Image.new("RGB", (w, h), bg)
    s = min(w / im.width, h / im.height)
    r = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    t.paste(r, ((w - r.width) // 2, (h - r.height) // 2))
    return t


def run_pm(jobs, jf):
    json.dump(jobs, open(jf, "w", encoding="utf-8"))
    p = subprocess.run([NODE, QC + "/pm_batch.mjs", jf], capture_output=True, text=True, cwd=QC)
    if p.returncode != 0:
        sys.exit("pixelmatch failed: " + p.stderr[-800:])
    return {r["id"]: r for r in json.loads(p.stdout)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--his", default=ROOT + "/Reference/approved_opening_screen_1536.png")
    ap.add_argument("--unity", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--mode", default="landscape", choices=["landscape", "phone"])
    ap.add_argument("--regions", default=QC + "/regions_opening.json")
    ap.add_argument("--out", default=ROOT + "/Captures/qc")
    ap.add_argument("--prev", default=None, help="tag of an earlier run to compare with (improved / regressed)")
    ap.add_argument("--label", default=None, help="label for the Unity image on the sheets")
    ap.add_argument("--threshold", type=float, default=0.1)
    ap.add_argument("--rows", type=int, default=9)
    a = ap.parse_args()

    R = json.load(open(a.regions, encoding="utf-8"))
    out = os.path.join(a.out, a.tag)
    for d in ("crops", "diff"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    his = Image.open(a.his).convert("RGB")
    uni = Image.open(a.unity).convert("RGB")
    W, H = his.size
    sx, sy = W / R["space"][0], H / R["space"][1]
    label = a.label or os.path.basename(a.unity)
    info = dict(tag=a.tag, mode=a.mode, his=a.his, unity=a.unity, his_size=[W, H], unity_size=list(uni.size),
                time=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), threshold=a.threshold)

    jobs, regs = [], []
    if a.mode == "landscape":
        ar_h, ar_u = W / H, uni.width / uni.height
        if abs(ar_h - ar_u) / ar_h > 0.01:
            sys.exit("landscape mode needs the same aspect ratio (his %.4f vs Unity %.4f); use --mode phone" % (ar_h, ar_u))
        uni_s = uni.resize((W, H), Image.LANCZOS) if uni.size != his.size else uni
        # global offset (information only - never used to warp, so placement errors stay visible)
        gh = np.float32(cv2.cvtColor(np.asarray(his), cv2.COLOR_RGB2GRAY))
        gu = np.float32(cv2.cvtColor(np.asarray(uni_s), cv2.COLOR_RGB2GRAY))
        win = cv2.createHanningWindow((W, H), cv2.CV_32F)
        (dx, dy), resp = cv2.phaseCorrelate(gh, gu, win)
        info["global_offset_px"] = [round(dx, 1), round(dy, 1)]
        info["global_offset_response"] = round(float(resp), 3)
        his.save(os.path.join(out, "his_full.png"))
        uni_s.save(os.path.join(out, "unity_full.png"))
        jobs.append(dict(id="FULL", a=os.path.join(out, "his_full.png"), b=os.path.join(out, "unity_full.png"),
                         out=os.path.join(out, "diff", "FULL_pm.png"), threshold=a.threshold))
        for r in R["landscape"]:
            b = sbox(r["box"], sx, sy, W, H)
            regs.append((r, his.crop(b), uni_s.crop(b), b, b))
        full_pair = (his, uni_s)
    else:
        PW, PH = uni.size
        px, py = PW / R["phone_space"][0], PH / R["phone_space"][1]
        for r in R["phone"]:
            bh = sbox(r["box"], sx, sy, W, H)
            bp = sbox(r["phone_box"], px, py, PW, PH)
            ch = his.crop(bh)
            cp = uni.crop(bp).resize(ch.size, Image.LANCZOS)   # different camera: resized to his crop (colour / texture comparison)
            regs.append((r, ch, cp, bh, bp))
        full_pair = None

    results = []
    for r, ch, cu, bh, bu in regs:
        fa = os.path.join(out, "crops", r["id"] + "_his.png")
        fb = os.path.join(out, "crops", r["id"] + "_unity.png")
        ch.save(fa)
        cu.save(fb)
        jobs.append(dict(id=r["id"], a=fa, b=fb, out=os.path.join(out, "diff", r["id"] + "_pm.png"), threshold=a.threshold))
    pm = run_pm(jobs, os.path.join(out, "pm_jobs.json"))

    prev = None
    if a.prev:
        pj = os.path.join(a.out, a.prev, "qc.json")
        if os.path.exists(pj):
            prev = {x["id"]: x for x in json.load(open(pj, encoding="utf-8"))["regions"]}
            info["prev"] = a.prev
        else:
            print("WARNING: --prev %s has no qc.json" % a.prev)

    for r, ch, cu, bh, bu in regs:
        A, B = np.asarray(ch), np.asarray(cu)
        m, de = compare(A, B)
        Image.fromarray(heat(de)).save(os.path.join(out, "diff", r["id"] + "_dE.png"))
        p = pm.get(r["id"], {})
        res = dict(id=r["id"], name=r["name"], unity_objects=r.get("unity", ""), box_his=bh, box_unity=bu,
                   pm_pct=p.get("pct"), dE_mean=round(m["dE_mean"], 2), dE_p90=round(m["dE_p90"], 2),
                   ssim=round(m["ssim"], 3), edge_f1=round(m["edge_f1"], 3), dL=round(m["dL"], 1),
                   chroma_ratio=round(m["chroma_ratio"], 2), dHue=None if math.isnan(m["dHue"]) else round(m["dHue"], 1),
                   detail_ratio=round(m["detail_ratio"], 2), mean_rgb_his=m["his"]["mean_rgb"], mean_rgb_unity=m["unity"]["mean_rgb"],
                   white_pct_his=round(m["his"]["white_pct"], 1), white_pct_unity=round(m["unity"]["white_pct"], 1),
                   hints=hints(m), approx=(a.mode == "phone"))
        if prev and r["id"] in prev:
            q = prev[r["id"]]
            d_de = res["dE_mean"] - q["dE_mean"]
            d_pm = (res["pm_pct"] or 0) - (q["pm_pct"] or 0)
            d_ss = res["ssim"] - q["ssim"]
            if d_de < -1.0 and d_pm < 3:
                v = "IMPROVED"
            elif d_de > 1.0 or d_pm > 3 or d_ss < -0.04:
                v = "REGRESSED?"
            else:
                v = "same"
            res["vs_prev"] = dict(verdict=v, d_dE=round(d_de, 2), d_pm=round(d_pm, 2), d_ssim=round(d_ss, 3))
        results.append(res)

    full = None
    if full_pair is not None:
        fm, fde = compare(np.asarray(full_pair[0]), np.asarray(full_pair[1]))
        Image.fromarray(heat(fde)).save(os.path.join(out, "diff", "FULL_dE.png"))
        full = dict(pm_pct=pm["FULL"]["pct"], dE_mean=round(fm["dE_mean"], 2), ssim=round(fm["ssim"], 3), edge_f1=round(fm["edge_f1"], 3),
                    dL=round(fm["dL"], 1), chroma_ratio=round(fm["chroma_ratio"], 2), hints=hints(fm))
    json.dump(dict(info=info, full=full, regions=results), open(os.path.join(out, "qc.json"), "w", encoding="utf-8"), indent=1)

    # ---- sheets ----
    F, FB, FS = font(17), font(19, True), font(14)
    pages = []
    if full_pair is not None:
        tw, th = 680, 383
        pg = Image.new("RGB", (2 * tw + 30, 2 * th + 120), (16, 14, 22))
        d = ImageDraw.Draw(pg)
        d.text((10, 8), "QC %s - HIS approved frame vs %s  (%s)" % (a.tag, label, info["time"]), fill=(255, 255, 255), font=FB)
        tiles = [(fit(full_pair[0], tw, th), "HIS approved"), (fit(full_pair[1], tw, th), "UNITY: " + label),
                 (fit(Image.open(os.path.join(out, "diff", "FULL_pm.png")).convert("RGB"), tw, th),
                  "PIXELMATCH: red = Unity paler / lighter, blue = Unity darker  (%.1f %% of pixels differ)" % full["pm_pct"]),
                 (fit(Image.open(os.path.join(out, "diff", "FULL_dE.png")).convert("RGB"), tw, th),
                  "COLOUR DIFFERENCE CIEDE2000 (blue 0 -> red 40+), mean %.1f" % full["dE_mean"])]
        for k, (t, s) in enumerate(tiles):
            x, y = 10 + (k % 2) * (tw + 10), 40 + (k // 2) * (th + 38)
            pg.paste(t, (x, y + 22))
            d.text((x, y), s, fill=(255, 230, 150), font=F)
        pages.append(pg)
    TW, TH, TXT = 230, 130, 400
    rows = a.rows
    for p0 in range(0, len(results), rows):
        chunk = results[p0:p0 + rows]
        pg = Image.new("RGB", (4 * (TW + 6) + TXT + 20, 40 + len(chunk) * (TH + 12) + 30), (16, 14, 22))
        d = ImageDraw.Draw(pg)
        d.text((10, 8), "QC %s - per object: HIS | UNITY | pixelmatch (red paler, blue darker) | colour difference  %s"
               % (a.tag, "(phone: different camera, crops resized - colour / texture only)" if a.mode == "phone" else ""),
               fill=(255, 255, 255), font=FB)
        for k, res in enumerate(chunk):
            y = 40 + k * (TH + 12)
            imgs = [os.path.join(out, "crops", res["id"] + "_his.png"), os.path.join(out, "crops", res["id"] + "_unity.png"),
                    os.path.join(out, "diff", res["id"] + "_pm.png"), os.path.join(out, "diff", res["id"] + "_dE.png")]
            for j, f in enumerate(imgs):
                pg.paste(fit(Image.open(f).convert("RGB"), TW, TH), (10 + j * (TW + 6), y))
            x = 10 + 4 * (TW + 6) + 6
            d.text((x, y), "%s  %s" % (res["id"], res["name"]), fill=(255, 230, 150), font=FB)
            line = "pixels differ %s %% | dE %.1f | SSIM %.2f | edges %.2f" % (res["pm_pct"], res["dE_mean"], res["ssim"], res["edge_f1"])
            d.text((x, y + 24), line, fill=(220, 220, 230), font=FS)
            yy = y + 42
            vp = res.get("vs_prev")
            if vp:
                col = (120, 255, 140) if vp["verdict"] == "IMPROVED" else ((255, 120, 120) if vp["verdict"].startswith("REGRESSED") else (200, 200, 200))
                d.text((x, yy), "vs %s: %s (dE %+.1f, px %+.1f)" % (a.prev, vp["verdict"], vp["d_dE"], vp["d_pm"]), fill=col, font=FS)
                yy += 18
            for h in res["hints"][:4]:
                d.text((x, yy), "- " + h, fill=(255, 190, 190), font=FS)
                yy += 17
        pages.append(pg)
    sheets = []
    for n, pg in enumerate(pages):
        f = os.path.join(out, "sheet_%02d.jpg" % n)
        if pg.width > 1400:
            pg = pg.resize((1400, int(pg.height * 1400 / pg.width)), Image.LANCZOS)
        pg.save(f, quality=86)
        sheets.append(f)

    # ---- report + history ----
    L = ["# Visual QC %s (%s)" % (a.tag, info["time"]), "",
         "HIS: `%s`  |  UNITY: `%s`  |  mode %s" % (a.his, a.unity, a.mode), "",
         "Numbers support the eye; they are not the art score. pixelmatch threshold %.2f; colour difference = CIEDE2000 (0 = identical, ~2 just visible, 10+ clearly different); SSIM 1 = same structure; edges = how well the outlines line up (1 = same)." % a.threshold, ""]
    if full:
        L += ["Full frame: %.1f %% of pixels differ, colour difference %.1f, SSIM %.2f, edges %.2f, lightness %+.1f, colourfulness x%.2f; global offset %s px (response %s). %s"
              % (full["pm_pct"], full["dE_mean"], full["ssim"], full["edge_f1"], full["dL"], full["chroma_ratio"],
                 info.get("global_offset_px"), info.get("global_offset_response"), "; ".join(full["hints"])), ""]
    L += ["| # | Object | Unity object / asset | px differ % | colour diff | SSIM | edges | what the numbers show" + (" | vs %s" % a.prev if prev else "") + " |",
          "|---|---|---|---|---|---|---|---|" + ("---|" if prev else "")]
    for res in results:
        row = "| %s | %s | %s | %s | %.1f | %.2f | %.2f | %s" % (res["id"], res["name"], res["unity_objects"], res["pm_pct"], res["dE_mean"],
                                                               res["ssim"], res["edge_f1"], "; ".join(res["hints"]) or "close in these numbers")
        if prev:
            vp = res.get("vs_prev")
            row += " | %s" % ("%s (dE %+.1f)" % (vp["verdict"], vp["d_dE"]) if vp else "-")
        L.append(row + " |")
    L += ["", "Sheets: " + ", ".join("`%s`" % s for s in sheets)]
    open(os.path.join(out, "QC_REPORT.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    hf = os.path.join(a.out, "history.csv")
    new = not os.path.exists(hf)
    with open(hf, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["time", "tag", "mode", "unity", "id", "name", "pm_pct", "dE_mean", "ssim", "edge_f1", "dL", "chroma_ratio"])
        for res in results:
            w.writerow([info["time"], a.tag, a.mode, a.unity, res["id"], res["name"], res["pm_pct"], res["dE_mean"], res["ssim"],
                        res["edge_f1"], res["dL"], res["chroma_ratio"]])
    print("QC %s: %d regions -> %s" % (a.tag, len(results), out))
    if full:
        print("FULL px %.1f %% | dE %.1f | SSIM %.2f | offset %s" % (full["pm_pct"], full["dE_mean"], full["ssim"], info.get("global_offset_px")))
    for res in sorted(results, key=lambda x: -x["dE_mean"]):
        print("%s %-42s px %5s%% dE %5.1f ssim %.2f edge %.2f %s" % (res["id"], res["name"][:42], res["pm_pct"], res["dE_mean"], res["ssim"],
                                                                 res["edge_f1"], "; ".join(res["hints"])[:150]))
    for s in sheets:
        print("SHEET", s)


if __name__ == "__main__":
    main()
