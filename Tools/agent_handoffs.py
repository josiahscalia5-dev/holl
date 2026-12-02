"""Per-agent handoff files, refreshed every 5 minutes by the ONE autosave loop (Tools/autosave.sh 300 -> export_chat.py ->
recovery_checkpoint.py -> agent_handoffs.generate()). Owner 2026-11-30 ~06:40: "save everything ... for Codex, Claudia, my other Claude account
that has credits, and Google Antigravity (and maybe ChatGPT) ... every 5 minutes ... all in one file or each one separate ... download".

Writes (text only, no images / reference frames / credentials / chat transcripts):
  Captures/handoff/agents/HANDOFF_FOR_CODEX.md
  Captures/handoff/agents/HANDOFF_FOR_CLAUDE_NEXT_ACCOUNT.md   (short start + the full NEXT_ACCOUNT_PROMPT.md)
  Captures/handoff/agents/HANDOFF_FOR_ANTIGRAVITY.md
  Captures/handoff/agents/HANDOFF_FOR_CHATGPT.md               (no local paths needed; for advice / review)
  Captures/handoff/agents/ALL_AGENTS_HANDOFF.md                (all four in one file)
and mirrors them to C:/Users/josia/Downloads/BWK_Handoffs/ + C:/Users/josia/Downloads/BWK_ALL_AGENTS_HANDOFF.md.
Run alone:  "C:/Users/josia/Blender/blender-5.3.0-windows-x64/5.3/python/bin/python.exe" -I Tools/agent_handoffs.py
"""
import io
import os
import re
import time

ROOT = "C:/Users/josia/thanksgiving"
HAND = ROOT + "/Captures/handoff"
OUTDIR = HAND + "/agents"
DL = "C:/Users/josia/Downloads"
DL_DIR = DL + "/BWK_Handoffs"


def _read(path, limit=None):
    try:
        t = io.open(path, encoding="utf-8", errors="replace").read()
        return t if limit is None else t[:limit]
    except OSError:
        return ""


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    io.open(tmp, "w", encoding="utf-8", newline="\n").write(text)
    os.replace(tmp, path)


def owner_rules(n=14, width=420):
    """Newest-first owner decisions from CLAUDE.md 'Owner standing rules' (first sentence(s) of each bullet)."""
    t = _read(ROOT + "/CLAUDE.md")
    m = re.search(r"## Owner standing rules[^\n]*\n(.*?)\n## ", t, re.S)
    if not m:
        return []
    bullets, cur = [], None
    for line in m.group(1).splitlines():
        if line.startswith("- "):
            if cur:
                bullets.append(cur)
            cur = line[2:].strip()
        elif cur is not None and line.startswith("  "):
            cur += " " + line.strip()
    if cur:
        bullets.append(cur)
    out = []
    for b in bullets[:n]:
        b = re.sub(r"\(verbatim[^)]*\)", "", b)
        b = re.sub(r"\s+", " ", b).strip()
        out.append(b if len(b) <= width else b[:width].rsplit(" ", 1)[0] + " ...")
    return out


def state_blocks(n=3, width=2600):
    t = _read(HAND + "/NEXT_ACCOUNT_START.md")
    i = t.find("<!-- AUTO-STATUS:END -->")
    body = t[i:] if i >= 0 else t
    blocks = re.split(r"\n(?=## STATE )", body)
    blocks = [b.strip() for b in blocks if b.strip().startswith("## STATE ")]
    return [b if len(b) <= width else b[:width] + " ..." for b in blocks[:n]]


def running_now():
    t = _read(HAND + "/AUTO_STATUS.md")
    m = re.search(r"## Running now[^\n]*\n(.*?)\n## ", t, re.S)
    if not m:
        return []
    lines = [l.rstrip() for l in m.group(1).splitlines() if l.strip()]
    keep = []
    for l in lines:
        if l.lstrip().startswith("- older runs"):
            continue
        keep.append(l if len(l) <= 300 else l[:300] + " ...")
    return keep[:14]


def exists(rel):
    return os.path.exists(os.path.join(ROOT, rel))


GOAL = """## The project in one paragraph
Bubble Wash Kingdom is a Unity 6 (URP) mobile water-slide runner: a fluffy hot-pink plush mascot in a purple knit beanie slides, seated on
his bottom, through the inside of a giant magical washing machine (purple perforated drum tunnel, gold rings with warm bulbs, neon stars,
glossy pink rails, turquoise water with cyan chevrons, foam, bubbles, gold paw coins). The OWNER's approved Google Flow video (15 s, 4K) is the
final design; his approved screen is the 3.00 s rear view entering the tunnel. Goal: the real, playable game must look as close as possible to
that video ("almost twins"), at least 8.5/10, 10/10 = the approved screen. Honest status 2026-11-30 06:10: about 7/10 (two versions: Codex's scene
with a close video-like camera, and Claude's test scene with better water / tunnel). Biggest gaps: the mascot's long soft plush fur + knit hat +
fluffy silhouette, video-matched glow / colour (bulbs, stars, soft bloom, saturated pink / cyan / violet, no washed-out pastel), big milky
splash sheets at both feet, wide glossy pink rails."""

TARGETS = """## The owner's six approved target screens (2026-11-30 06:20) - make the real game look like THESE (>= 8.5/10, visual polish first)
Files: Captures/agents/_shared/owner_screens_1130/screen_1..6.jpg (4K), owner text: Captures/agents/_shared/OWNER_BRIEF_0620_six_screens_visual_only.txt
- screen_6 = 0.00 s opening hall (pink console with shirt screen left, striped pink / sky-blue / white roller brush, gold door, paw pillar right)
- screen_5 = 1.50 s hall (roller, coins, purple gem, glossy rainbow-pink rails, blue water with cyan chevrons, foam banks)
- screen_3 = 3.00 s tunnel entrance, rear view (THE hero gameplay screen: perforated purple drum, gold bulb rings, neon stars, milky splash)
- screen_4 = 4.00 s drum, mascot facing the camera (big glossy eyes, open smile, blush; beanie with a YELLOW STAR PATCH)
- screen_2 = 7.50 s laundry window = THE character reference (3/4 front) + rainbow porthole with socks, clear glass tube with pink liquid
- screen_1 = 14.00 s golden finish (gold bulb ring with star burst, rainbow sock porthole left, milky crown splash, neon stars)
OWNER PRIORITY ORDER: (1) the pink character as in screen_2 (fur, face, knit beanie with star patch, pom-pom), (2) neon stars, (3) water,
(4) socks / rainbow porthole, (5) the machine on the left (porthole machine, pink console), (6) the glass tubes in the corner, (7) the purple
machine, (8) water + white foam banks, (9) the glossy pink rails. "Don't worry about the technical part - only how polished the screens are"
(laptop safety rules below still apply)."""

RULES = """## Shared rules on this laptop (Intel N150, 8 GB RAM, integrated graphics)
- CONTROLLING OWNER DECISION 2026-11-30 ~18:50 (old-scene lockout; full rule = the first owner bullet in CLAUDE.md): the original 15 s video
  is the ONLY visual source. bezi01 (S2v1_Test_bezi01.unity + copies) and the old auto-built Hall_00 / Slide_00 / Tunnel_00 / MouthWall /
  corridor are REJECTED as a visual source (read-only references + backups only). "Preserve / reuse" = working gameplay and assets that pass a
  direct crop comparison against the video ONLY. New visual work ONLY in Scenes/Private/BWK_VideoRebuild_S1.unity (empty scene + gameplay
  allow-list + deny-list guard); never run cl2_entrance / cl3_curve / cl4_pass1 / fv1_* / SceneBuilder.BuildAllBatch / S2ArtPass for it.
- ONE agent drives the Unity project at a time. Owner 2026-11-30 15:20: the Claudia (Claude) session drives Unity; the Codex app was
  uninstalled 2026-11-30 ~16:20 at the owner's request. Other agents do NOT open Unity, run Unity batch jobs or edit scenes while it works.
- One heavy Unity or Blender process at a time (Unity via Tools/heavy_lock.sh -> Logs/heavy.lock; Blender via Captures/studio_1128/with_lock.sh;
  Claude's asset jobs wait while any Unity Editor runs). Never open the project in two Unity instances.
- Exactly ONE autosave loop: Tools/autosave.sh 300 (every 5 min: chat export, recovery files, these handoffs, a push of the working tree to the
  owner's PUBLIC GitHub repo). Never start a second one. Keep reference frames, private art (Reference/, Captures/, Art/Projected/,
  Scenes/Private/) and credentials out of tracked files.
- Protected test scenes only; no merge into the main game scene Level01_RainbowRush.unity without the owner's approval; no rebuild of the
  project; genuine editable 3D only (no flat images / video / Gaussian splats as scenery); the mascot stays an independently animated
  character; gameplay (lanes, jumps, coins, collisions, follow camera) and Android compatibility preserved.
- No real-money spending, paid APIs or subscriptions. Honest scores from real Unity renders next to the approved frames - never inflated."""

PATHS = """## Key paths (C:/Users/josia/thanksgiving)
- Approved video: Reference/video4k/Bubble_Wash_Kingdom_4K.mp4 (= Downloads/Bubble_Wash_Kingdom_4K_Claude.mp4, identical) and
  Downloads/25982.mp4 (720p); approved screen frame: Reference/frames4k_720/f_03.00s.png; crops: Reference/google_flow_pack_1735/Crops/.
- Codex scene: Assets/BubbleWashKingdom/Scenes/Private/BubbleWash_PortraitReview.unity (+ PortraitReviewArt/); renders + build:
  Captures/CodexPortraitReview/, Builds/CodexPortraitReview/.
- Claude / Antigravity test scene: Assets/BubbleWashKingdom/Scenes/Private/S2v1_Test_bezi01.unity (Uber water, DCC-repaired Splat2Mesh machinery,
  colour pass v4, splash fans v5k, Antigravity passes v1-v3; installers + exact undo in Captures/water_2115/, tools_2115/, look_1129/, fx_1129/v5/,
  s1_pass_1129/).
- Live state: Captures/handoff/NEXT_ACCOUNT_START.md (newest STATE blocks on top), Captures/handoff/AUTO_STATUS.md, run registry
  Captures/handoff/RUNS.json. Project rules: CLAUDE.md (owner rules newest first).
- Notes for Codex: Captures/handoff/FOR_CODEX_FROM_CLAUDE_1130.md (Downloads/FOR_CODEX_FROM_CLAUDE.md); mascot assets:
  Captures/assets_1130/ (+ FOR_CODEX_MASCOT_ASSETS_1130.md when the asset run finishes).
- Tools: DCC MCP Blender 0.2.30 (Blender 5.3 extension; client Tools/dcc_mcp.py), Uber Stylized Water (Assets/Shaders/Uber Stylized Water/),
  Blender 5.3 portable C:/Users/josia/Blender/blender-5.3.0-windows-x64/blender.exe, Unity 6000.3.29f1 + Unity CLI 1.1.0."""


def section(title, intro, extra=""):
    return "\n".join([f"# {title}", "", intro.strip(), "", GOAL, "", TARGETS, "", RULES, "", PATHS, "", extra.strip(), ""])


def common_status():
    parts = ["## Newest state (lead STATE blocks, newest first)"]
    sb = state_blocks()
    parts += sb if sb else ["(no STATE block found)"]
    rn = running_now()
    if rn:
        parts += ["", "## Running right now (auto status)"] + rn
    rules = owner_rules()
    if rules:
        parts += ["", "## Owner decisions, newest first (condensed from CLAUDE.md)"] + ["- " + r for r in rules]
    return "\n".join(parts)


def generate():
    now = time.strftime("%Y-%m-%d %H:%M")
    head = f"<!-- AUTO-GENERATED {now} by Tools/agent_handoffs.py (refreshed every 5 minutes by the ONE autosave loop) - do not edit by hand -->\n"
    status = common_status()
    mascot_note = "Captures/assets_1130/FOR_CODEX_MASCOT_ASSETS_1130.md" if exists("Captures/assets_1130/FOR_CODEX_MASCOT_ASSETS_1130.md") \
        else "Captures/assets_1130/fur/NOTES.md, knit/NOTES.md and face/NOTES.md (asset run wf_5d1c1ea6-86e still in progress; the integration note appears as Captures/assets_1130/FOR_CODEX_MASCOT_ASSETS_1130.md)"

    codex = head + section(
        "Handoff for CODEX (you drive the Unity project)",
        f"""You are Codex, continuing the Bubble Wash Kingdom game in C:/Users/josia/thanksgiving. The owner chose **you to drive Unity**
(2026-11-30 06:15). Claude and Google Antigravity stay out of Unity; Claude prepares assets outside Unity and keeps the recovery files.
Start by reading: Captures/handoff/FOR_CODEX_FROM_CLAUDE_1130.md (reusable finished work in Claude's test scene: Uber water, repaired
Splat2Mesh machinery, colour pass, splash fans - each with an installer + exact undo) and {mascot_note} (new mascot fur / paw soles / knit hat / star patch / pom-pom / face assets
made in Blender for YOUR materials Rose plush / RosePile.shader, Lavender pom, Knit 5-7). Then continue your visual pass in your scene toward the
approved 3.00 s screen, biggest gaps first, with real Unity side-by-sides against Reference/frames4k_720/f_03.00s.png.""",
        status)

    claude_prompt = _read(HAND + "/NEXT_ACCOUNT_PROMPT.md")
    claude = head + section(
        "Handoff for the NEXT CLAUDE account (Claudia)",
        """You are Claude (the owner calls you Claudia), taking over as lead in a new Code session opened in C:/Users/josia/thanksgiving.
FIRST: verify exactly ONE `Tools/autosave.sh 300` loop runs (start one only if none runs: PowerShell Start-Process bash Tools/autosave.sh 300,
hidden), write a new STATE block at the top of Captures/handoff/NEXT_ACCOUNT_START.md, run Tools/export_chat.py once. CURRENT ROLE: the owner
gave the Unity turn to Claudia (2026-11-30 15:20; the Codex app was uninstalled ~16:20). Follow the 18:50 OLD-SCENE LOCKOUT (first owner bullet
in CLAUDE.md): new visual work only in Scenes/Private/BWK_VideoRebuild_S1.unity, never bezi01 as a visual source. One agent edits the project
at a time (check the newest STATE block and Logs/heavy.lock first); keep the recovery files and these handoffs current, give honest answers. The complete
ready-to-paste prompt (every owner rule + full history) follows below this status.""",
        status + "\n\n---\n\n# FULL READY-TO-PASTE CLAUDE PROMPT (auto-rendered)\n\n" + claude_prompt)

    antigravity = head + section(
        "Handoff for GOOGLE ANTIGRAVITY",
        """You are Google Antigravity, helping on the Bubble Wash Kingdom game in C:/Users/josia/thanksgiving. On 2026-11-29 18:42-20:43 you
made S1 passes v1-v3 in the test scene S2v1_Test_bezi01.unity (water bed, rails, foam, door, glassy splash material, mascot material clones,
bubbles, coins, local post profile; installers + exact undo in Captures/s1_pass_1129/). Since 2026-11-30 15:20 the owner has the **Claudia (Claude)
session driving Unity** (the Codex app was uninstalled ~16:20): do NOT open Unity, run Unity batch jobs or edit scenes / assets unless the owner
tells you otherwise. CONTROLLING 18:50 OLD-SCENE LOCKOUT: bezi01 and the old auto-built hall / slide / tunnel are REJECTED as a visual source;
new visual work only in Scenes/Private/BWK_VideoRebuild_S1.unity. Useful work for you now: review Claudia's newest renders against the
approved video and give honest, concrete fixes; plan or prepare non-Unity material only when asked. When you write a status, add a "## STATE <time> (Antigravity ...)" block at the top of
Captures/handoff/NEXT_ACCOUNT_START.md (below the AUTO-STATUS block) so every agent sees it, and give honest scores (no inflation).""",
        status)

    # owner 2026-12-02 ~09:12: "one file just for ChatGPT" -> current status first (Captures/handoff/CHATGPT_LATEST_SUMMARY.md, written by
    # the lead after every finished task), the newest images to attach, the lead's newest STATE block; also Downloads/BWK_FOR_CHATGPT.md
    import glob as _glob
    latest = _read(f"{HAND}/CHATGPT_LATEST_SUMMARY.md") or "(no summary written yet)"
    newest_state = ""
    try:
        nas = open(f"{HAND}/NEXT_ACCOUNT_START.md", encoding="utf-8").read()
        i = nas.find("## STATE", max(0, nas.find("<!-- AUTO-STATUS:END -->")))
        j = nas.find("\n## STATE", i + 10)
        newest_state = nas[i:(j if j > 0 else i + 4000)].strip() if i >= 0 else ""
    except Exception:
        pass
    imgs = []
    for pat, what in (("Captures/vr_s1/lead_09a3/EVIDENCE_it*.png", "evidence sheet: approved original | approved scenery-only | Unity scenery-only | 50 % overlay | Unity with mascot | previous"),
                      ("Captures/vr_s1/lead_5400/PROOF_regions_*.png", "region close-ups: approved | before | now (door + tunnel, roller + back wall, waterway)"),
                      ("Captures/vr_s1/lead_5400/PLAYMODE_*_jump_frames.png", "real Play Mode frames (portrait gameplay camera) with jumps"),
                      ("Captures/playmode/vr_s1_entrance_it*_9x16.mp4", "real Play Mode gameplay video")):
        fs = sorted(_glob.glob(os.path.join(ROOT, pat)), key=os.path.getmtime)
        if fs:
            imgs.append(f"- {os.path.basename(fs[-1])} = {what}")
    chatgpt = head + "\n".join([
        "# Bubble Wash Kingdom - HANDOFF FOR CHATGPT (one file, refreshed every 5 minutes)",
        "",
        """You are advising the owner of a Unity mobile game (a fluffy hot-pink mascot slides through the inside of a giant magical washing
machine). Claude (the lead, also called Claudia) builds the real 3D assets and drives the Unity project on the owner's laptop; you cannot
see the files - ask the owner to attach the images listed below. The owner's APPROVED ORIGINAL screen is the final artistic authority.
Give honest, concrete visual feedback: what still differs most from the approved original, ordered by visual impact, and what to fix next.
Never inflate scores; never suggest flat images, video or 2D backgrounds instead of real editable 3D; gameplay must keep working.""",
        "",
        "## LATEST STATUS (written by the lead after each finished task)",
        "",
        latest.strip(),
        "",
        "## Newest images to attach (ask the owner for these)",
    ] + (imgs or ["- (none found)"]) + [
        "",
        "## Lead's newest technical state block (detail; file paths are on the owner's laptop)",
        "",
        newest_state,
        "",
        "## Standing rules the owner set (condensed)",
        "- Approved original WITH the mascot is the final authority; the same recognizable entrance as real editable 3D, not an alternative world.",
        "- Order: door + tunnel -> roller -> continuous waterway + both pink rails + integrated arrows -> thick cyan arch, rounded pink console +",
        "  towels, right housing -> foam / bubbles / coins / gems / light. Each pass fixes the THREE largest gaps; a fix that does not improve the",
        "  comparison is reverted.",
        "- Proof per checkpoint: approved vs Unity scenery-only + with mascot, side-by-side + 50 % overlay at the locked camera, a second 3D angle,",
        "  a real Play Mode video (honest pass / fail, errors, jump clearance). No 8.5/10 claim without convincing evidence and the owner's approval.",
        "- One agent drives Unity at a time; asset builders work separately in Blender; one 5-minute autosave; no spending; protected scenes / backups.",
        "",
        "## Owner decisions, newest first (condensed)",
    ] + ["- " + r for r in owner_rules(10, 300)] + [""])

    files = {
        "HANDOFF_FOR_CODEX.md": codex,
        "HANDOFF_FOR_CLAUDE_NEXT_ACCOUNT.md": claude,
        "HANDOFF_FOR_ANTIGRAVITY.md": antigravity,
        "HANDOFF_FOR_CHATGPT.md": chatgpt,
    }
    allin = head + "# ALL AGENTS HANDOFF - Bubble Wash Kingdom (one file: Codex, Claude, Google Antigravity, ChatGPT)\n\n" + \
        "Each agent: read YOUR section. Sections are separated by lines of '='.\n\n" + \
        ("\n\n" + "=" * 100 + "\n\n").join([codex, antigravity, chatgpt, claude])
    files["ALL_AGENTS_HANDOFF.md"] = allin
    for name, text in files.items():
        _write(f"{OUTDIR}/{name}", text)
        if os.path.isdir(DL):
            _write(f"{DL_DIR}/{name}", text)
    if os.path.isdir(DL):
        _write(f"{DL}/BWK_ALL_AGENTS_HANDOFF.md", allin)
        _write(f"{DL}/BWK_FOR_CHATGPT.md", chatgpt)
    return {k: len(v) for k, v in files.items()}


if __name__ == "__main__":
    print(generate())
