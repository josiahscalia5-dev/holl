# blender:mu1-build sheets (PIL, no Blender): MU1 locked-camera render over the it396 scenery-only frame -> work/MU1_composite_1536.png,
# MU1_vs_APPROVED.jpg (APPROVED | protected v4 it396 | raw Meshy | MU1: full mascot + 2x close-ups), MU1_TURNAROUND.jpg, work/MU1_measure.json.
# Run: uv run --quiet --python 3.12 --with pillow --with numpy python -I Tools/Blender/scripts/vr_s1/mascot_mu1/mu1_sheet.py
import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = "C:/Users/josia/thanksgiving/"; U = R + "Captures/meshy_1204/ultra_fluffy/"; WK = U + "work/"; REN = U + "render/"; LK = U + "look/"
def font(sz):
    try: return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", sz)
    except Exception: return ImageFont.load_default()
F1, F2 = font(26), font(19)
def L(p, size=(1536, 864)): im = Image.open(p).convert("RGB"); return im if im.size == size else im.resize(size, Image.LANCZOS)
scen = L(WK + "it396_scenery_1536.png"); appr = L(R + "Reference/approved_opening_screen_1536.png"); v4 = L(WK + "it396_unity_1536.png")
def comp2x(render):
    rg = Image.open(render).convert("RGBA"); bg2 = scen.resize((3072, 1728), Image.LANCZOS).convert("RGBA"); bg2.alpha_composite(rg); return bg2.convert("RGB"), rg
mu2, mu_rgba = comp2x(REN + "MU1_locked_2x.png"); raw2, raw_rgba = comp2x(LK + "render/RAW_locked_2x.png"); nc2, _ = comp2x(REN + "MU1_locked_2x_nocards.png")
mu1 = mu2.resize((1536, 864), Image.LANCZOS); mu1.save(WK + "MU1_composite_1536.png")
# measure: alpha mask vs HIS cutout mask
A = np.asarray(mu_rgba.resize((1536, 864), Image.LANCZOS))[..., 3] > 110; Ar = np.asarray(raw_rgba.resize((1536, 864), Image.LANCZOS))[..., 3] > 110
M = np.asarray(Image.open(WK + "mask_approved.png").convert("L")) > 127
def iou(a, b): return float((a & b).sum() / max(1, (a | b).sum()))
def bbox(a): ys, xs = np.where(a); return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
meas = {"iou_mu1": round(iou(A, M), 4), "iou_raw": round(iou(Ar, M), 4), "bbox_his": bbox(M), "bbox_mu1": bbox(A), "bbox_raw": bbox(Ar),
        "area_his": int(M.sum()), "area_mu1": int(A.sum()), "note": "MU1 mask = render alpha > 110/255 (fur-card tips are partly transparent)"}
json.dump(meas, open(WK + "MU1_measure.json", "w"), indent=1); print(meas)
appr2, v42 = appr.resize((3072, 1728), Image.LANCZOS), v4.resize((3072, 1728), Image.LANCZOS)
cols = [("1 APPROVED (his picture)", appr2), ("2 protected v4 (Unity it396)", v42), ("3 RAW Meshy (Blender)", raw2), ("4 MU1 design (Blender preview)", mu2)]
def crop2(im, box): x0, y0, x1, y1 = box; return im.crop((x0 * 2, y0 * 2, x1 * 2, y1 * 2))
TW = 560
rows = [("full mascot", (300, 180, 890, 800)), ("body fur / silhouette (left + lower edge) 2x", (360, 520, 590, 760)),
        ("hat ribs + stripe 2x", (430, 380, 680, 560)), ("pom 2x", (370, 200, 600, 420)), ("arm (right) 2x", (700, 440, 860, 600)),
        ("tail + foot 2x", (480, 610, 790, 780))]
tiles = []
for lab, box in rows:
    r = []
    for _, im in cols:
        c = crop2(im, box); c = c.resize((TW, int(TW * c.height / c.width)), Image.LANCZOS); r.append(c)
    tiles.append((lab, r))
H = sum(r[0].height + 34 for _, r in tiles) + 60; S = Image.new("RGB", (TW * 4 + 30, H), (18, 18, 24)); d = ImageDraw.Draw(S)
d.text((10, 12), "MU1 mascot (owner's Meshy -> Blender game parts) vs his approved picture - LOCKED opening camera, BLENDER PREVIEW (not Unity proof)   IoU his: raw %.3f  MU1 %.3f" % (meas["iou_raw"], meas["iou_mu1"]), fill=(255, 230, 120), font=F2)
y = 50
for lab, r in tiles:
    for i, c in enumerate(r):
        d.text((10 + i * (TW + 10), y + 4), cols[i][0] + "  |  " + lab, fill=(255, 235, 150), font=F2); S.paste(c, (10 + i * (TW + 10), y + 30))
    y += r[0].height + 34
S.save(U + "MU1_vs_APPROVED.jpg", quality=90)
# turnaround + locked cores-only vs with cards
tv = [("front", "MU1_TURN_front.png"), ("side", "MU1_TURN_side.png"), ("rear (gameplay)", "MU1_TURN_rear.png"), ("his rear 3/4", "MU1_TURN_his_rear34.png")]
ims = [Image.open(REN + f).convert("RGB").resize((560, 560), Image.LANCZOS) for _, f in tv]
nc = crop2(nc2, (300, 180, 890, 800)).resize((560, 588), Image.LANCZOS); wc = crop2(mu2, (300, 180, 890, 800)).resize((560, 588), Image.LANCZOS)
T = Image.new("RGB", (4 * 570 + 10, 560 + 588 + 110), (18, 18, 24)); d = ImageDraw.Draw(T)
d.text((10, 10), "MU1 turnaround (neutral studio light) + locked camera: game meshes only vs with fur cards / rebuilt pom / tail", fill=(255, 230, 120), font=F2)
for i, (lab, _) in enumerate(tv): T.paste(ims[i], (10 + i * 570, 40)); d.text((16 + i * 570, 44), lab, fill=(255, 255, 255), font=F1)
T.paste(nc, (10, 640)); T.paste(wc, (580, 640)); d.text((16, 644), "locked: game meshes only (no cards)", fill=(255, 255, 255), font=F2)
d.text((586, 644), "locked: + fur cards / pom / tail", fill=(255, 255, 255), font=F2)
T.save(U + "MU1_TURNAROUND.jpg", quality=90); print("DONE sheets")
