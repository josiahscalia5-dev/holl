# TR1 step G (numpy / PIL): the comparison sheet RAW_TR1_vs_HIS.jpg (plain-English labels).
#  row 1 = HIS standalone | TR1 with its Tripo textures (Blender preview) | TR1 clay (Blender preview) | MG1P in Unity (it471 sa_mg1p.png)
#  row 2 = HIS opening crop | TR1 at the locked camera (Blender preview over the Unity scenery frame) | MG1P in Unity (it471 compare_0s_unity.png)
#          | TR1 clay at the locked camera
# Run: uv run --quiet --python 3.12 --with pillow --with numpy python -I Tools/Blender/scripts/vr_s1/mascot_tr1/tr1_g_sheet.py
import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
R = "C:/Users/josia/thanksgiving/"; OUT = R + "Captures/tripo_1205/inspect/"; REN = OUT + "render/"; IT = R + "Captures/step1_1130/vr2/it471/"
def font(sz):
    try: return ImageFont.truetype("C:/Windows/Fonts/arial.ttf", sz)
    except Exception: return ImageFont.load_default()
F1, F2 = font(17), font(24)
def over(fg_path, bg):
    fg = Image.open(fg_path).convert("RGBA"); bg = bg.convert("RGBA").resize(fg.size, Image.LANCZOS); return Image.alpha_composite(bg, fg).convert("RGB")
white_sa = Image.new("RGB", (1254, 1254), (255, 255, 255))
his_sa = Image.open(R + "Captures/meshy_1205/src/APPROVED_standalone_mascot_0547.png").convert("RGB")
tr_tex = over(REN + "TR1_standalone_tex.png", white_sa); tr_clay = over(REN + "TR1_standalone_clay.png", white_sa)
mg_sa = Image.open(IT + "sa_mg1p.png").convert("RGB").resize((1254, 1254), Image.LANCZOS)
box = (300, 170, 880, 790)
his_op = Image.open(R + "Reference/approved_opening_screen_1536.png").convert("RGB").resize((1536, 864), Image.LANCZOS)
scen = Image.open(IT + "compare_0s_scenery.png").convert("RGB").resize((1536, 864), Image.LANCZOS)
unity = Image.open(IT + "compare_0s_unity.png").convert("RGB").resize((1536, 864), Image.LANCZOS)
tr_lk = over(REN + "TR1_locked_tex.png", scen); tr_lkc = over(REN + "TR1_locked_clay.png", scen)
T1, HB = 470, 46
row1 = [(his_sa, "HIS approved standalone design (design lock)"), (tr_tex, "TR1 his Tripo GLB, original Tripo textures\n(BLENDER PREVIEW, neutral studio light)"),
        (tr_clay, "TR1 untextured clay (BLENDER PREVIEW)"), (mg_sa, "MG1P = current Meshy candidate in UNITY (it471)")]
row2 = [(his_op.crop(box), "HIS approved opening (locked camera)"), (tr_lk.crop(box), "TR1 at the locked camera (BLENDER PREVIEW\nover the Unity scenery, neutral light)"),
        (unity.crop(box), "MG1P in UNITY at the locked camera (it471)"), (tr_lkc.crop(box), "TR1 clay at the locked camera (BLENDER PREVIEW)")]
h2 = int(round(T1 * (box[3] - box[1]) / (box[2] - box[0])))
W = 4 * T1 + 5 * 8; H = 60 + (HB + T1) + 8 + (HB + h2) + 40
sheet = Image.new("RGB", (W, H), (245, 245, 245)); dr = ImageDraw.Draw(sheet)
dr.text((10, 14), "His Tripo mascot (TR1) compared with his approved design and the current Meshy candidate (MG1P) - same cameras", fill=(0, 0, 0), font=F2)
y = 60
for row, th in ((row1, T1), (row2, h2)):
    for i, (im, lab) in enumerate(row):
        x = 8 + i * (T1 + 8); dr.multiline_text((x + 4, y + 2), lab, fill=(0, 0, 0), font=F1, spacing=2)
        sheet.paste(im.resize((T1, th), Image.LANCZOS), (x, y + HB))
    y += HB + th + 8
dr.text((10, H - 32), "Blender previews show shape and texture only (soft neutral light); the Unity tiles are real game renders. Row 2 crop = 1536 frame x 300-880, y 170-790.", fill=(60, 60, 60), font=F1)
sheet.save(OUT + "RAW_TR1_vs_HIS.jpg", quality=90); print("DONE sheet", sheet.size)
