# MG1 sheets (PIL): composite a 2x locked-camera RGBA render over the protected it422 scenery frame, and build the owner sheets.
#   raw   -> RAW_MG1_sheet.jpg  (his standalone | raw GLB standalone view ; his opening crop | raw GLB at the locked camera)
#   final -> MG1_vs_HIS.jpg     (+ close-ups row) and MG1_composite_1536.png (input for clone_measure)
# Run: uv run --quiet --python 3.12 --with pillow --with numpy python -I Tools/Blender/scripts/vr_s1/mascot_mg1/mg1_sheet.py raw|final [tag]
import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = "C:/Users/josia/thanksgiving/"; OUT = R + "Captures/meshy_1205/mg1/blender/"; REN = OUT + "render/"
MODE = sys.argv[1]; TAG = sys.argv[2] if len(sys.argv) > 2 else "MG1"
HIS_SA = Image.open(R + "Captures/meshy_1205/src/APPROVED_standalone_mascot_0547.png").convert("RGB")
HIS_OP = Image.open(R + "Reference/approved_opening_screen_1536.png").convert("RGB")
SCN = Image.open(R + "Captures/step1_1130/vr2/it422/compare_0s_scenery.png").convert("RGB")
BOX = (300, 170, 880, 790)                     # mascot box at 1536x864 (his bbox 338,207-834,743 + margin)
try: FONT = ImageFont.truetype("arial.ttf", 26); FS = ImageFont.truetype("arial.ttf", 20)
except Exception: FONT = FS = ImageFont.load_default()
def comp2x(rgba_path):
    scn2 = SCN.resize((3072, 1728), Image.LANCZOS).convert("RGBA"); r = Image.open(rgba_path).convert("RGBA")
    if r.size != (3072, 1728): r = r.resize((3072, 1728), Image.LANCZOS)
    scn2.alpha_composite(r); return scn2.convert("RGB")
def crop2x(im2x): return im2x.crop(tuple(v * 2 for v in BOX))
def on_white(rgba_path, size):
    r = Image.open(rgba_path).convert("RGBA"); bgw = Image.new("RGBA", r.size, (255, 255, 255, 255)); bgw.alpha_composite(r)
    return bgw.convert("RGB").resize((size, size), Image.LANCZOS)
def label(im, txt, xy=(10, 8)):
    d = ImageDraw.Draw(im); x, y = xy; w = int(d.textlength(txt, font=FONT)) + 16
    d.rectangle([x - 4, y - 2, x + w, y + 32], fill=(0, 0, 0)); d.text((x + 4, y + 1), txt, fill=(255, 255, 0), font=FONT)
def fit_h(im, h): return im.resize((int(round(im.width * h / im.height)), h), Image.LANCZOS)
def grid(rows, gap=8, bgc=(25, 25, 25)):
    W = max(sum(t.width for t in r) + gap * (len(r) + 1) for r in rows); H = sum(max(t.height for t in r) for r in rows) + gap * (len(rows) + 1)
    S = Image.new("RGB", (W, H), bgc); y = gap
    for r in rows:
        x = gap
        for t in r: S.paste(t, (x, y)); x += t.width + gap
        y += max(t.height for t in r) + gap
    return S
if MODE == "raw":
    H1 = 760
    a = fit_h(HIS_SA, H1); label(a, "HIS standalone (design lock)")
    b = fit_h(on_white(REN + "RAW_standalone.png", 900), H1); label(b, "raw Meshy GLB - same side, neutral light")
    c2 = comp2x(REN + "RAW_locked_2x.png"); c2.resize((1536, 864), Image.LANCZOS).save(OUT + "RAW_composite_1536.png")
    c = fit_h(crop2x(HIS_OP.resize((3072, 1728), Image.LANCZOS)), H1); label(c, "HIS opening (locked camera)")
    d = fit_h(crop2x(c2), H1); label(d, "raw GLB at the locked camera, it422 scenery")
    S = grid([[a, b], [c, d]]); S.save(OUT + "RAW_MG1_sheet.jpg", quality=88); print("saved", OUT + "RAW_MG1_sheet.jpg", S.size)
elif MODE == "final":
    H1 = 700
    a = fit_h(HIS_SA, H1); label(a, "HIS standalone (design lock)")
    b = fit_h(on_white(REN + TAG + "_standalone.png", 900), H1); label(b, TAG + " - same side, neutral light (Blender)")
    c2 = comp2x(REN + TAG + "_locked_2x.png"); c2.resize((1536, 864), Image.LANCZOS).save(OUT + TAG + "_composite_1536.png")
    h2 = HIS_OP.resize((3072, 1728), Image.LANCZOS)
    c = fit_h(crop2x(h2), H1); label(c, "HIS opening (locked camera)")
    d = fit_h(crop2x(c2), H1); label(d, TAG + " at the locked camera (Blender, it422 scenery)")
    # close-ups at 2x (locked camera): body fur + edge, pom, hat stripe / ribs, feet + tail
    CU = json.load(open(OUT + "closeups.json")) if len(sys.argv) > 3 else {"body edge": [760, 520, 880, 640], "pom": [340, 200, 540, 400], "stripe + ribs": [440, 380, 640, 580], "feet + tail": [480, 620, 800, 760]}
    tiles = []
    for nm, bx in CU.items():
        bb = tuple(v * 2 for v in bx); th = 300
        p = fit_h(h2.crop(bb), th); q = fit_h(c2.crop(bb), th); t = grid([[p, q]], gap=4); label(t, nm + ": HIS | " + TAG); tiles.append(t)
    rows = [[a, b], [c, d], tiles[:2], tiles[2:]]
    S = grid(rows); S.save(OUT + TAG + "_vs_HIS.jpg", quality=88); print("saved", OUT + TAG + "_vs_HIS.jpg", S.size)
