# MU2 post (uv python): Blender locked render -> composite over the it422 scenery frame -> clone_measure -> numbers his | it435 | MU2
# + preview sheet; "final" also writes the Unity PNG textures (exact sRGB encoding) and the delivery sheets.
# uv run --quiet --python 3.12 --with pillow --with numpy --with scipy python -I mu2_post.py <tag> [final]
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
R = "C:/Users/josia/thanksgiving/"; OD = R + "Captures/meshy_1204/mu2/blender/"; REN = OD + "render/"; BL = R + "Tools/Blender/work/mascot_mu2/"
MS = R + "Captures/meshy_1204/mu2/measure/"; AS = R + "Assets/BubbleWashKingdom/Art/VideoRebuild_S1/Mascot_MU2/"; W, H = 1536, 864
tag = sys.argv[1] if len(sys.argv) > 1 else "MU2"; final = "final" in sys.argv[2:]
SCEN = R + "Captures/step1_1130/vr2/it396/compare_0s_scenery.png"
def ld(p):
    im = Image.open(p).convert("RGB"); return im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS)
scen = np.asarray(ld(SCEN), np.float32)
ren = np.asarray(Image.open(REN + "MU2_locked_2x.png").convert("RGBA"), np.float32) / 255.0
pm = np.concatenate([ren[..., :3] * ren[..., 3:], ren[..., 3:]], -1)       # premultiply, 2x -> 1x box filter (exact 2x2 mean)
pm = pm.reshape(H, 2, W, 2, 4).mean((1, 3)); a = pm[..., 3:]
comp = scen * (1 - a) + pm[..., :3] * 255.0
os.makedirs(OD + "measure/", exist_ok=True); cp = OD + "MU2_composite_1536.png"; Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8)).save(cp)
subprocess.run([sys.executable, "-I", MS + "clone_measure.py", cp, "--scenery", SCEN, "--name", tag, "--out", OD + "measure/"], check=True, capture_output=True)
J = {n: json.load(open(p)) for n, p in (("HIS", MS + "HIS_measure.json"), ("it435", MS + "it435_measure.json"), (tag, OD + "measure/" + tag + "_measure.json"))}
def g(d, *ks):
    for k in ks:
        if d is None: return None
        d = d.get(k) if isinstance(d, dict) else None
    return d
ROWS = [("mascot IoU", ("mascot", "iou_vs_his")), ("body IoU", ("parts", "body", "iou_vs_his")), ("body grain", ("parts", "body", "grain_hp1")),
        ("body streaks", ("parts", "body", "dark_streak_frac")), ("body L thirds", ("parts", "body", "L_by_thirds_top_mid_low")), ("body edge", ("parts", "body", "edge_sharpness")), ("body clump grain hp3", ("parts", "body", "grain_hp3")),
        ("pom IoU", ("parts", "pom", "iou_vs_his")), ("pom circle", ("parts", "pom", "circle")), ("pom crevice p5", ("parts", "pom", "crevice_L_p5")), ("pom tip p95", ("parts", "pom", "tip_L_p95")),
        ("pom median Lab", ("parts", "pom", "lab_median")), ("pom radial L", ("parts", "pom", "radial_L_0_to_R")), ("pom edge", ("parts", "pom", "edge_sharpness")), ("pom tuft contrast", ("parts", "pom", "tuft_contrast_hp3_p90_p10")),
        ("crown IoU", ("parts", "crown", "iou_vs_his")), ("crown ribs", ("parts", "crown", "rib_spectrum")), ("crown grooves", ("parts", "crown", "rib_period_px")), ("crown lit/shadow", ("parts", "crown", "L_lit_p75_95")),
        ("stripe IoU", ("parts", "stripe", "iou_vs_his")), ("stripe height", ("parts", "stripe", "height_px_x440_590")), ("stripe bbox", ("parts", "stripe", "bbox")), ("stripe ribs", ("parts", "stripe", "rib_spectrum")),
        ("cuff IoU", ("parts", "cuff", "iou_vs_his")), ("cuff ribs", ("parts", "cuff", "rib_spectrum")), ("cuff grooves", ("parts", "cuff", "rib_period_px")), ("cuff thick", ("parts", "cuff", "thickness_px_x440_590")),
        ("cuff edge", ("parts", "cuff", "edge_sharpness")), ("arm IoU", ("parts", "arm", "iou_vs_his")), ("arm centroid", ("parts", "arm", "centroid")), ("arm grain", ("parts", "arm", "grain_hp1")),
        ("tail IoU", ("parts", "tail", "iou_vs_his")), ("tail centroid", ("parts", "tail", "centroid")), ("foot IoU", ("parts", "foot", "iou_vs_his")), ("foot at his spot", ("parts", "foot", "at_his_spot", "mascot_cover"))]
lines = ["| measure | HIS | it435 | %s |" % tag, "|---|---|---|---|"]
for nm, ks in ROWS: lines.append("| %s | %s |" % (nm, " | ".join(json.dumps(g(J[k], *ks)) for k in ("HIS", "it435", tag))))
open(OD + "measure/" + tag + "_table.md", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
his = ld(R + "Captures/owner_uploads_1203/opening_only_1003/APPROVED_opening_owner_upload_1003.png"); a435 = ld(R + "Captures/step1_1130/vr2/it435/compare_0s_unity.png")
mu2 = Image.open(cp).convert("RGB")
def sheet(rows, path, maxw=1640, labels=("HIS (approved)", "it435 = MU1 in real Unity", "MU2 Blender preview over the it422 scenery")):
    out = []
    for box, s in rows:
        tiles = [im.crop(box).resize((int((box[2] - box[0]) * s), int((box[3] - box[1]) * s)), Image.LANCZOS) for im in (his, a435, mu2)]
        row = Image.new("RGB", (sum(t.width for t in tiles) + 20, tiles[0].height), (25, 25, 25)); x = 0
        for t in tiles: row.paste(t, (x, 0)); x += t.width + 10
        out.append(row)
    Wd = max(r.width for r in out); sh = Image.new("RGB", (Wd, sum(r.height for r in out) + 10 * len(out) + 18), (25, 25, 25)); y = 18
    d = ImageDraw.Draw(sh); xs = 4
    for i, l in enumerate(labels): d.text((4 + i * (out[0].width // 3), 3), l, fill=(255, 255, 0))
    for r in out: sh.paste(r, (0, y)); y += r.height + 10
    if sh.width > maxw: sh = sh.resize((maxw, int(sh.height * maxw / sh.width)), Image.LANCZOS)
    sh.save(path, quality=88); return sh.size
print("preview", sheet([((330, 195, 870, 750), 1.0), ((400, 380, 700, 600), 1.8)], OD + "preview_" + tag + ".jpg"))
if final:
    def lin2s(x): x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)
    def save(arr, name, srgb, mode):
        a_ = np.asarray(arr, np.float32)[::-1]
        if srgb: a_ = np.concatenate([lin2s(a_[..., :3]), a_[..., 3:]], -1) if a_.ndim == 3 else lin2s(a_)
        Image.fromarray(np.clip(np.round(a_ * 255), 0, 255).astype(np.uint8), mode).save(AS + name, optimize=True); print("wrote", name)
    save(np.load(BL + "tex_body_albedo_lin.npy"), "MU2_Body_albedo.png", True, "RGB"); save(np.load(BL + "tex_body_normal.npy"), "MU2_Body_normal.png", False, "RGB")
    save(np.load(BL + "tex_body_lift.npy"), "MU2_Body_lift.png", False, "L")
    save(np.load(BL + "tex_hat_albedo_lin.npy"), "MU2_Hat_albedo.png", True, "RGB"); save(np.load(BL + "tex_hat_normal.npy"), "MU2_Hat_normal.png", False, "RGB")
    save(np.load(BL + "tex_hat_ao.npy"), "MU2_Hat_ao.png", False, "L"); save(np.load(BL + "tex_fur_atlas.npy"), "MU2_Fur_atlas.png", True, "RGBA")
    print("sheet", sheet([((330, 195, 870, 750), 1.0)], OD + "MU2_vs_HIS.jpg", maxw=1700))
    print("closeups", sheet([((400, 330, 700, 600), 2.0), ((340, 200, 540, 400), 2.0), ((330, 540, 520, 745), 2.4), ((690, 470, 850, 590), 3.0), ((500, 630, 760, 730), 2.4)], OD + "MU2_CLOSEUPS.jpg", maxw=1800))
    tv = [Image.open(REN + "MU2_TURN_%s.png" % v).convert("RGB") for v in ("front", "side", "rear") if os.path.exists(REN + "MU2_TURN_%s.png" % v)]
    if tv:
        sh = Image.new("RGB", (sum(t.width for t in tv) + 10 * (len(tv) - 1), tv[0].height + 18), (25, 25, 25)); d = ImageDraw.Draw(sh); x = 0
        for t, l in zip(tv, ("front (face side)", "side", "rear (opening side)")): sh.paste(t, (x, 18)); d.text((x + 4, 3), l, fill=(255, 255, 0)); x += t.width + 10
        sh.save(OD + "MU2_TURNAROUND.jpg", quality=88); print("turnaround", sh.size)
