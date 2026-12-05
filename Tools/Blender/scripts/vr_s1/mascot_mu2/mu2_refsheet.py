# MU2: reference look sheet HIS | it435 (Unity) | v4 it396 (Unity) - full mascot 1x, hat 2.5x, pom 2x, lower body 2x
import sys
from PIL import Image, ImageDraw
R = "C:/Users/josia/thanksgiving/"
def load(p):
    im = Image.open(p).convert("RGB")
    return im if im.size == (1536, 864) else im.resize((1536, 864), Image.LANCZOS)
his = load(R + "Captures/owner_uploads_1203/opening_only_1003/APPROVED_opening_owner_upload_1003.png")
a = load(R + "Captures/step1_1130/vr2/it435/compare_0s_unity.png")
b = load(R + "Captures/step1_1130/vr2/it396/compare_0s_unity.png")
rows = [((330, 195, 870, 750), 1.0), ((420, 400, 640, 560), 2.4), ((340, 200, 540, 395), 2.0), ((480, 560, 840, 740), 1.5)]
ims = []
for box, s in rows:
    tiles = [im.crop(box).resize((int((box[2]-box[0])*s), int((box[3]-box[1])*s)), Image.LANCZOS) for im in (his, a, b)]
    w = sum(t.width for t in tiles) + 20; h = tiles[0].height
    row = Image.new("RGB", (w, h), (30, 30, 30)); x = 0
    for t in tiles: row.paste(t, (x, 0)); x += t.width + 10
    ims.append(row)
W = max(r.width for r in ims); H = sum(r.height for r in ims) + 10 * len(ims)
sh = Image.new("RGB", (W, H), (30, 30, 30)); y = 0
for r in ims: sh.paste(r, (0, y)); y += r.height + 10
d = ImageDraw.Draw(sh); d.text((5, 5), "HIS", fill=(255, 255, 0)); d.text((550, 5), "it435 MU1 Unity", fill=(255, 255, 0)); d.text((1100, 5), "v4 it396 Unity", fill=(255, 255, 0))
if sh.width > 1640: sh = sh.resize((1640, int(sh.height * 1640 / sh.width)), Image.LANCZOS)
sh.save(sys.argv[1], quality=88); print(sh.size)
