# Bubble Wash Kingdom - 5-minute CONTINUATION SNAPSHOT (owner 2026-12-03 ~14:30: "enable automatic progress saving every five minutes ...
# separate, clearly named backup or handoff folder ... do not overwrite protected checkpoints, modify files while specialists are writing to
# them, trigger expensive Unity operations, or interfere with any active process").
# Called by Tools/recovery_checkpoint.py in every cycle of the ONE autosave loop (Tools/autosave.sh 300) - never start it as its own loop.
# READ-ONLY on the project: it only copies files that have not changed for STABLE_S seconds into C:/Users/josia/BWK_CONTINUATION_LIVE/,
# incrementally (same size + mtime -> skipped), and writes CURRENT_STATUS_LIVE.md + SNAPSHOT_LOG.md there. Stdlib only (runs under any Python).
# Never copies credentials: auth logs, raw Meshy task JSON / logs (signed download URLs), .env, *.key, ~/.claude.json, ~/.config/meshy are skipped.
import glob, os, re, shutil, sys, time

ROOT = "C:/Users/josia/thanksgiving"
DEST = "C:/Users/josia/BWK_CONTINUATION_LIVE"
MEM = "C:/Users/josia/.claude/projects/C--Users-josia-thanksgiving/memory"
STABLE_S = 120
MAX_FILE = 400 * 1024 * 1024
T0 = time.time(); BUDGET_S = 150
SKIP = re.compile(r"(auth_login\.log|credential|\.env$|\.key$|token|secret|create\.log$|task\.json$|meta\.json$|dl\.json$|list_.*\.json$|thumb_list\.tsv$)", re.I)
copied, bytes_copied, skipped_busy = [], 0, []


def stable(p):
    try:
        age = T0 - os.path.getmtime(p)
        return age >= STABLE_S or age < -60   # future-dated (unzipped with UTC stamps) = not being written
    except OSError:
        return False


def put(src, rel):
    """copy one file if stable and changed; rel = destination path relative to DEST"""
    global bytes_copied
    if time.time() - T0 > BUDGET_S or not os.path.isfile(src) or SKIP.search(os.path.basename(src)):
        return
    try:
        if os.path.getsize(src) > MAX_FILE:
            return
        if not stable(src):
            skipped_busy.append(rel); return
        dst = os.path.join(DEST, rel)
        if os.path.exists(dst) and os.path.getsize(dst) == os.path.getsize(src) and abs(os.path.getmtime(dst) - os.path.getmtime(src)) < 2:
            return
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        tmp = dst + ".part"
        shutil.copy2(src, tmp); os.replace(tmp, dst)
        copied.append(rel); bytes_copied += os.path.getsize(dst)
    except OSError:
        pass


def put_tree(src_dir, rel_dir, pattern="**/*"):
    for p in glob.glob(os.path.join(src_dir, pattern), recursive=True):
        if os.path.isfile(p):
            put(p, os.path.join(rel_dir, os.path.relpath(p, src_dir)))


def newest_state(path):
    try:
        s = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""
    i = s.find("\n## STATE ")
    if i < 0:
        return ""
    j = s.find("\n## STATE ", i + 5)
    return s[i + 1:j if j > 0 else i + 6000].strip()


def main():
    os.makedirs(DEST, exist_ok=True)
    R = ROOT
    # 00 start here
    for f in ("Captures/handoff/CONTINUATION_GUIDE_CURRENT.md", "Captures/handoff/NEXT_ACCOUNT_START.md", "Captures/handoff/AUTO_STATUS.md",
              "Captures/handoff/NEXT_ACCOUNT_PROMPT.md", "Captures/handoff/RUNS.json", "Captures/handoff/BWK_HANDOFF_1325_continue_here.md", "CLAUDE.md"):
        put(f"{R}/{f}", "00_START_HERE/" + os.path.basename(f))
    # 01 conversation (local chat exports, refreshed by the same autosave)
    for p in sorted(glob.glob(f"{R}/ChatHistory/2026-12-0[2-9]_*.md")):
        put(p, "01_conversation/" + os.path.basename(p))
    # 02 owner orders of the last two days (verbatim files)
    for p in glob.glob(f"{R}/Captures/agents/_shared/OWNER_*"):
        if T0 - os.path.getmtime(p) < 3 * 86400:
            put(p, "02_owner_orders/" + os.path.basename(p))
    # 03 references (small, once)
    put(f"{R}/Reference/approved_opening_screen_1536.png", "03_reference/approved_opening_screen_1536.png")
    put(f"{R}/Captures/owner_uploads_1203/opening_only_1003/APPROVED_opening_owner_upload_1003.png", "03_reference/APPROVED_opening_owner_upload_1003.png")
    put_tree(f"{R}/Captures/owner_uploads_1203/meshy_brief_1338/zip", "03_reference/owner_sheets_1338")
    put_tree(f"{R}/Captures/owner_uploads_1203/annotated_1200", "03_reference/owner_sheets_1200")
    # 04 progress, assessments, proofs, sheets of the opening-8fix chain
    put_tree(f"{R}/Captures/vr_s1/opening_8fix", "04_progress/opening_8fix", "*.md")
    for d in glob.glob(f"{R}/Captures/vr_s1/opening_8fix/proof_it*"):
        put_tree(d, "04_progress/opening_8fix/" + os.path.basename(d))
    for p in glob.glob(f"{R}/Captures/vr_s1/opening_8fix/scenery/*.jpg") + glob.glob(f"{R}/Captures/vr_s1/opening_8fix/assess/*.jpg"):
        put(p, "04_progress/opening_8fix/" + os.path.relpath(p, f"{R}/Captures/vr_s1/opening_8fix"))
    # 05 pipeline (scripts + config; stable copies only)
    b = f"{R}/Captures/step1_1130/build"
    for p in glob.glob(f"{b}/make_vr2_it2[2-9]*.py") + glob.glob(f"{b}/run_*.sh") + [f"{b}/vr2_assemble.cs", f"{b}/vr2_config.json"]:
        put(p, "05_pipeline/build/" + os.path.basename(p))
    put_tree(f"{R}/Captures/handoff/workflows_e9ee", "05_pipeline/workflows_e9ee")
    put_tree(f"{R}/Captures/handoff/workflows_5969", "05_pipeline/workflows_5969")
    # 06 newest quick test renders (unsaved) - the 3 newest tags only
    tags = sorted(glob.glob(f"{R}/Captures/step1_1130/vr2/it2[5-9][0-9]"), key=os.path.getmtime)[-3:]
    for d in tags:
        for f in ("compare_0s_unity.png", "report.txt"):
            put(os.path.join(d, f), f"06_test_renders_unsaved/{os.path.basename(d)}/{f}")
    # 07 saved checkpoint backups (protected copies made by the stages; copied once)
    for d in glob.glob(f"{R}/Captures/backups/vr_s1/PROTECTED_it2[4-9][0-9]"):
        put_tree(d, "07_saved_checkpoints/" + os.path.basename(d))
    # 08 Meshy (models, textures, inputs, evaluations, notes; no logs / raw task JSON with signed URLs / auth files)
    put_tree(f"{R}/Captures/meshy_1203", "08_meshy")
    # 09 Claude memory of this project
    put_tree(MEM, "09_memory", "*.md")
    # live status
    live_runs = ""
    try:
        a = open(f"{R}/Captures/handoff/AUTO_STATUS.md", encoding="utf-8", errors="replace").read()
        i = a.find("## Running now"); j = a.find("\n## ", i + 5)
        live_runs = "\n".join(l for l in a[i:j].splitlines() if "wf_" not in l or "RUNNING" in l or "e9ee6041" in l)[:4000]
    except OSError:
        pass
    saved = sorted(glob.glob(f"{R}/Captures/playmode/vr_s1_entrance_it2*_summary.txt"), key=os.path.getmtime)
    newest_saved = os.path.basename(saved[-1]).split("_")[3] if saved else "?"
    newest_test = os.path.basename(tags[-1]) if tags else "?"
    cand = ""
    try:
        c = open(f"{R}/Captures/meshy_1203/series/CANDIDATES.md", encoding="utf-8", errors="replace").read()
        k = c.find("## Generations"); cand = c[k:k + 3500] if k >= 0 else ""
    except OSError:
        pass
    gen = time.strftime("%Y-%m-%d %H:%M", time.localtime(T0))
    status = (f"# BWK CURRENT STATUS (LIVE) - {gen} - refreshed every 5 minutes by the ONE autosave loop (Tools/continuation_snapshot.py)\n\n"
              f"Read first: 00_START_HERE/CONTINUATION_GUIDE_CURRENT.md (lead-written guide), then this file.\n\n"
              f"- Newest SAVED Unity checkpoint (has an opening Play Mode summary): **{newest_saved}** (scene Assets/BubbleWashKingdom/Scenes/Private/"
              f"BWK_VideoRebuild_S1.unity; protected copies in 07_saved_checkpoints/ and C:/Users/josia/thanksgiving/Captures/backups/vr_s1/).\n"
              f"- Newest UNSAVED test render: {newest_test} (06_test_renders_unsaved/) - a test only, never a checkpoint.\n"
              f"- Files copied this cycle: {len(copied)} ({bytes_copied / 1e6:.1f} MB); still being written (skipped, next cycle): {len(skipped_busy)}.\n\n"
              f"## Running workflows / jobs (from AUTO_STATUS.md)\n{live_runs}\n\n## Newest lead STATE block\n{newest_state(f'{R}/Captures/handoff/NEXT_ACCOUNT_START.md')}\n\n"
              f"## Meshy candidates (Captures/meshy_1203/series/CANDIDATES.md)\n{cand}\n")
    tmp = os.path.join(DEST, "CURRENT_STATUS_LIVE.md.part")
    open(tmp, "w", encoding="utf-8").write(status); os.replace(tmp, os.path.join(DEST, "CURRENT_STATUS_LIVE.md"))
    with open(os.path.join(DEST, "SNAPSHOT_LOG.md"), "a", encoding="utf-8") as lg:
        lg.write(f"- {gen}: copied {len(copied)} files ({bytes_copied / 1e6:.1f} MB), busy-skipped {len(skipped_busy)}, newest saved {newest_saved}, newest test {newest_test}\n")
    print(f"continuation_snapshot {gen}: copied {len(copied)} ({bytes_copied / 1e6:.1f} MB), busy {len(skipped_busy)}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001 - never break the autosave
        print("continuation_snapshot FAILED:", type(e).__name__, e)
    sys.exit(0)
