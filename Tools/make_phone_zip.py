# Bubble Wash Kingdom - PHONE-SIZE continuation package (< 30 MiB chat attachment limit) derived from a verified compact package.
# usage: make_phone_zip.py <compact.zip> <phone.zip>   (needs Pillow: uv run --python 3.12 --with pillow python -I ...)
# Keeps every text / script / config / scene file; the authority images stay lossless (approved 1536 PNG + the sharper twin); other large
# images are re-encoded as JPEG (quality 88, max 1800 px wide); Meshy 3D model / texture files are left out and listed with their laptop paths.
import io, os, sys, zipfile
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
KEEP_LOSSLESS = ("03_reference/approved_opening_screen_1536.png", "03_reference/APPROVED_opening_owner_upload_1003_sharper.png")
LIMIT = 30 * 1024 * 1024
dropped, recoded = [], 0
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(out + ".part", "w", zipfile.ZIP_DEFLATED, compresslevel=9, allowZip64=True) as zo:
    for info in zi.infolist():
        n = info.filename; data = zi.read(n); low = n.lower()
        if n.startswith("07_meshy/") and low.endswith((".glb", ".fbx", ".obj", ".usdz")) or (n.startswith("07_meshy/") and "texture_" in low and low.endswith(".png")):
            dropped.append(f"{n}  ({len(data) / 1e6:.1f} MB) -> laptop: C:/Users/josia/thanksgiving/Captures/meshy_1203/{n[len('07_meshy/'):]}"); continue
        if n == "MANIFEST.txt":
            continue
        if low.endswith(".png") and n not in KEEP_LOSSLESS and len(data) > 600_000:
            im = Image.open(io.BytesIO(data)).convert("RGB")
            if im.width > 1800:
                im = im.resize((1800, round(im.height * 1800 / im.width)), Image.LANCZOS)
            b = io.BytesIO(); im.save(b, "JPEG", quality=88, optimize=True); data = b.getvalue(); n = n[:-4] + ".jpg"; recoded += 1
        zo.writestr(n, data, compress_type=zipfile.ZIP_STORED if n.lower().endswith((".jpg", ".jpeg", ".png", ".mp4")) else zipfile.ZIP_DEFLATED)
    man = zi.read("MANIFEST.txt").decode("utf-8", "replace")
    zo.writestr("MANIFEST.txt", "PHONE-SIZE COPY of the compact package (same files; large non-authority PNGs re-encoded as JPEG; Meshy 3D models left out):\n"
                + "\n".join("  " + d for d in dropped) + "\nThe complete packages are on the laptop: C:/Users/josia/Downloads/BWK_CONTINUATION_2026-12-03_1450.zip "
                "(compact, 75.7 MB) and C:/Users/josia/Downloads/BWK_FULL_PROJECT_2026-12-03.zip (full Unity project), plus the 5-minute live folder "
                "C:/Users/josia/BWK_CONTINUATION_LIVE/.\n\n--- original manifest ---\n" + man)
os.replace(out + ".part", out)
with zipfile.ZipFile(out) as z:
    bad = z.testzip(); cnt = len(z.namelist())
sz = os.path.getsize(out)
print(f"WROTE {out} {sz / 1048576:.1f} MiB ({sz} bytes), entries {cnt}, testzip {'OK' if bad is None else 'BAD ' + bad}, recoded {recoded}, "
      f"dropped {len(dropped)}, under 30 MiB: {sz < LIMIT}")
