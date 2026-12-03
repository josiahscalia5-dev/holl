# Bubble Wash Kingdom - continuation ZIP packages (owner 2026-12-03 ~14:30 handoff request). Read-only on the project; stdlib only.
# usage: make_handoff_zip.py compact|full <out.zip>
#  compact = the downloadable handoff (guide, conversation, owner orders, references, comparisons, pipeline scripts, saved checkpoint it244 backup,
#            Meshy candidates small enough to attach; big Meshy high-res models listed with local paths)
#  full    = compact + the reopenable Unity project (Assets incl. .meta, Packages, ProjectSettings, UserSettings) + all protected backups + all Meshy
#            outputs + genuine-view reference frames + tools scripts; excludes regenerable caches (Library, Temp, Logs, obj, Builds) and big old captures.
# Files changed during the last STABLE_S seconds (still being written by a running specialist) are skipped and listed in MANIFEST.txt.
# Never packs credentials (auth logs, raw Meshy task JSON / logs with signed URLs, .env, keys, tokens).
import glob, os, re, sys, time, zipfile

ROOT = "C:/Users/josia/thanksgiving"
HOME = "C:/Users/josia"
MEM = f"{HOME}/.claude/projects/C--Users-josia-thanksgiving/memory"
STABLE_S = 120
T0 = time.time()
SKIP = re.compile(r"(auth_login\.log|credential|\.env$|\.key$|token|secret|password|create\.log$|(^|/)task\.json$|(^|/)meta\.json$|dl\.json$|list_.*\.json$|thumb_list\.tsv$|\.part$)", re.I)
STORED_EXT = {".png", ".jpg", ".jpeg", ".mp4", ".zip", ".webp", ".gz", ".7z"}
mode, out = sys.argv[1], sys.argv[2]
entries, skipped_busy, skipped_secret = {}, [], []


def add(src, arc):
    if not os.path.isfile(src):
        return
    n = src.replace("\\", "/")
    if SKIP.search(n):
        skipped_secret.append(n); return
    age = T0 - os.path.getmtime(src)
    if 0 <= age < STABLE_S:   # future-dated files (e.g. unzipped with UTC stamps) are not being written
        skipped_busy.append(n); return
    entries[arc.replace("\\", "/")] = src


def add_tree(src_dir, arc_dir, pattern="**/*", exclude=None):
    for p in glob.glob(os.path.join(src_dir, pattern), recursive=True):
        if os.path.isfile(p) and not (exclude and exclude.search(p.replace("\\", "/"))):
            add(p, os.path.join(arc_dir, os.path.relpath(p, src_dir)))


R = ROOT
# ---------------- compact part (also inside full)
for f in ("Captures/handoff/CONTINUATION_GUIDE_CURRENT.md", "Captures/handoff/NEXT_ACCOUNT_START.md", "Captures/handoff/AUTO_STATUS.md",
          "Captures/handoff/NEXT_ACCOUNT_PROMPT.md", "Captures/handoff/RUNS.json", "Captures/handoff/BWK_HANDOFF_1325_continue_here.md", "CLAUDE.md"):
    add(f"{R}/{f}", "00_START_HERE/" + os.path.basename(f))
add(f"{HOME}/BWK_CONTINUATION_LIVE/CURRENT_STATUS_LIVE.md", "00_START_HERE/CURRENT_STATUS_LIVE.md")
for p in sorted(glob.glob(f"{R}/ChatHistory/2026-12-0[23]_*.md")):
    add(p, "01_conversation/" + os.path.basename(p))
for f in ("lsldsk.md", "beele.md"):
    add(f"{HOME}/Downloads/{f}", "01_conversation/owner_uploaded_previous_export_" + f)
for p in glob.glob(f"{R}/Captures/agents/_shared/OWNER_*"):
    if T0 - os.path.getmtime(p) < 3 * 86400:
        add(p, "02_owner_orders/" + os.path.basename(p))
add(f"{R}/Reference/approved_opening_screen_1536.png", "03_reference/approved_opening_screen_1536.png")
add(f"{R}/Reference/approved_opening_scenery_nomascot.png", "03_reference/approved_opening_scenery_nomascot.png")
add(f"{R}/Captures/owner_uploads_1203/opening_only_1003/APPROVED_opening_owner_upload_1003.png", "03_reference/APPROVED_opening_owner_upload_1003_sharper.png")
add_tree(f"{R}/Captures/owner_uploads_1203/meshy_brief_1338/zip", "03_reference/owner_sheets_1338")
add_tree(f"{R}/Captures/owner_uploads_1203/annotated_1200", "03_reference/owner_sheets_1200")
O8 = f"{R}/Captures/vr_s1/opening_8fix"
add_tree(O8, "04_comparisons_and_progress/opening_8fix", "*.md")
add_tree(f"{O8}/proof_it244", "04_comparisons_and_progress/proof_it244_SAVED")
for d in glob.glob(f"{O8}/proof_it2[5-9]*"):
    add_tree(d, "04_comparisons_and_progress/" + os.path.basename(d))
for p in glob.glob(f"{O8}/scenery/*.jpg") + glob.glob(f"{O8}/assess/*.jpg") + glob.glob(f"{O8}/assess/*.png"):
    add(p, "04_comparisons_and_progress/sheets/" + os.path.basename(p))
TESTS = sorted(glob.glob(f"{R}/Captures/step1_1130/vr2/it2[4-9][0-9]"), key=os.path.getmtime)
for d in TESTS if mode == "full" else [t for t in TESTS if t.endswith("it244")] + TESTS[-2:]:
    add(f"{d}/compare_0s_unity.png", f"04_comparisons_and_progress/test_renders_unsaved_except_it244/{os.path.basename(d)}_compare_0s_unity.png")
b = f"{R}/Captures/step1_1130/build"
for p in glob.glob(f"{b}/make_vr2_it2*.py") + glob.glob(f"{b}/run_*.sh") + glob.glob(f"{b}/*.cs") + [f"{b}/vr2_config.json"]:
    add(p, "05_pipeline/build/" + os.path.basename(p))
add_tree(f"{R}/Captures/handoff/workflows_e9ee", "05_pipeline/workflows_e9ee")
add_tree(f"{R}/Captures/handoff/workflows_5969", "05_pipeline/workflows_5969")
for p in glob.glob(f"{O8}/*.py") + glob.glob(f"{O8}/scenery/*.py") + glob.glob(f"{O8}/scenery/*.cs") + glob.glob(f"{O8}/assess/*.py"):
    add(p, "05_pipeline/opening_8fix_tools/" + os.path.relpath(p, O8))
for p in ("Tools/continuation_snapshot.py", "Tools/make_handoff_zip.py", "Tools/recovery_checkpoint.py", "Tools/autosave.sh", "Tools/heavy_lock.sh", "Tools/blender_run.sh"):
    add(f"{R}/{p}", "05_pipeline/tools/" + os.path.basename(p))
add_tree(f"{R}/Captures/backups/vr_s1/PROTECTED_it244", "06_saved_checkpoint_it244")
MY = f"{R}/Captures/meshy_1203"
BIG = re.compile(r"/series/g0[2-9][^/]*/(model\.(glb|fbx|obj|usdz)|texture_.*\.png)$|/o3/export/.*_hi", re.I)
for p in glob.glob(f"{MY}/**/*", recursive=True):
    if os.path.isfile(p):
        n = p.replace("\\", "/")
        if mode == "compact" and (BIG.search(n) or (os.path.getsize(p) > 25e6)):
            continue
        if mode == "compact" and re.search(r"/(crop_[^/]*|view_az[^/]*|parts_az[^/]*|fitted_[^/]*)\.png$|/candidate_mascot_t25/model\.fbx$", n, re.I):
            continue
        add(p, "07_meshy/" + os.path.relpath(p, MY))
add_tree(MEM, "08_claude_memory", "*.md")

# ---------------- full part
if mode == "full":
    EX = re.compile(r"/(Library|Temp|Logs|obj|Builds|Build|MemoryCaptures|\.vs|\.git)/", re.I)
    add_tree(f"{R}/Assets", "unity_project/Assets", exclude=EX)
    add_tree(f"{R}/Packages", "unity_project/Packages")
    add_tree(f"{R}/ProjectSettings", "unity_project/ProjectSettings")
    add_tree(f"{R}/UserSettings", "unity_project/UserSettings")
    for f in (".gitignore", ".gitattributes", "CLAUDE.md"):
        add(f"{R}/{f}", "unity_project/" + f)
    add_tree(f"{R}/Captures/step1_1130/build", "unity_project/Captures/step1_1130/build")
    for d in glob.glob(f"{R}/Captures/backups/vr_s1/PROTECTED_it2*"):
        add_tree(d, "09_all_protected_checkpoints/" + os.path.basename(d))
    add_tree(f"{R}/Tools", "unity_project/Tools", exclude=re.compile(r"/Tools/Blender/work/|__pycache__", re.I))
    add_tree(f"{R}/Reference/frames4k_shot0", "03_reference/original_video_frames_0-3.25s_4k")
    add_tree(f"{R}/Reference/frames4k", "03_reference/original_video_frames_1s_4k")
    for p in glob.glob(f"{R}/Captures/playmode/vr_s1_entrance_it2[4-9]*"):
        add(p, "04_comparisons_and_progress/playmode/" + os.path.basename(p))

# ---------------- write
man = [f"BWK continuation package ({mode}) built {time.strftime('%Y-%m-%d %H:%M', time.localtime(T0))} by Tools/make_handoff_zip.py",
       f"files: {len(entries)}", "skipped because they were being written (< 120 s old; the 5-minute live folder picks them up later):"]
man += ["  " + s for s in skipped_busy] or ["  (none)"]
man += ["skipped as possible credentials / signed URLs:"] + (["  " + s for s in skipped_secret] or ["  (none)"])
if mode == "compact":
    man += ["big Meshy high-res files NOT in the compact package (local paths on the laptop; also in the full package + C:/Users/josia/BWK_CONTINUATION_LIVE/08_meshy):"]
    for p in glob.glob(f"{MY}/**/*", recursive=True):
        if os.path.isfile(p) and (BIG.search(p.replace('\\', '/')) or os.path.getsize(p) > 25e6):
            man.append(f"  {p.replace(chr(92), '/')}  {os.path.getsize(p) / 1e6:.1f} MB")
man += ["", "contents:"] + [f"  {a}  {os.path.getsize(s) / 1e6:.2f} MB" for a, s in sorted(entries.items())]
tmp = out + ".part"
with zipfile.ZipFile(tmp, "w", allowZip64=True) as z:
    z.writestr("MANIFEST.txt", "\n".join(man))
    for arc, src in sorted(entries.items()):
        ext = os.path.splitext(src)[1].lower()
        z.write(src, arc, compress_type=zipfile.ZIP_STORED if ext in STORED_EXT else zipfile.ZIP_DEFLATED, compresslevel=None if ext in STORED_EXT else 1)
os.replace(tmp, out)
# ---------------- verify
with zipfile.ZipFile(out) as z:
    bad = z.testzip(); names = z.namelist()
must = ["MANIFEST.txt", "00_START_HERE/CONTINUATION_GUIDE_CURRENT.md", "03_reference/approved_opening_screen_1536.png", "06_saved_checkpoint_it244/README.md"]
print(f"WROTE {out} {os.path.getsize(out) / 1e6:.1f} MB, entries {len(names)}, testzip {'OK' if bad is None else 'BAD ' + bad}, "
      f"busy-skipped {len(skipped_busy)}, secret-skipped {len(skipped_secret)}")
for m in must:
    print("  has", m, any(n == m or n.startswith(m.rsplit('/', 1)[0] + '/') and n.endswith(m.rsplit('/', 1)[1]) for n in names))
