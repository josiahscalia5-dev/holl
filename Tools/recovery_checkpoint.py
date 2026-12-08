"""Bubble Wash Kingdom - automatic 5-minute RECOVERY CHECKPOINT (owner rule 2026-11-27 18:36, verbatim private copy
Captures/agents/_shared/OWNER_RULE_1836_autosave_recovery_diagnostic.txt).

Run by the ONE autosave loop: Tools/autosave.sh -> Tools/export_chat.py (chat export) -> this script (subprocess, time-limited,
never breaks the export). It needs no tokens and never starts, stops or duplicates anything. Every run it refreshes:
  1. Captures/handoff/AUTO_STATUS.md       - full live status: autosave loops, watchers, Unity / Blender jobs, workflow runs
                                            (from Captures/handoff/RUNS.json + the live journals), builds, previews, owner sheets,
                                            modified files, chat backups, references, tools, the newest lead STATE block
  2. Captures/handoff/NEXT_ACCOUNT_START.md - the <!-- AUTO-STATUS --> block under the title (the lead's STATE blocks stay untouched)
  3. Captures/handoff/NEXT_ACCOUNT_PROMPT.md - a complete ready-to-copy prompt rendered from NEXT_ACCOUNT_PROMPT_TEMPLATE.md
     (mirrored to C:/Users/josia/Downloads/NEXT_ACCOUNT_PROMPT.md, where the owner keeps it)
Everything stays LOCAL (Captures/ is gitignored). Manual run (an extra checkpoint, e.g. on a usage warning):
  "/c/Users/josia/Blender/blender-5.3.0-windows-x64/5.3/python/bin/python.exe" -I Tools/recovery_checkpoint.py
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

ROOT = "C:/Users/josia/thanksgiving"
HOME = os.path.expanduser("~").replace("\\", "/")
PROJ = f"{HOME}/.claude/projects/C--Users-josia-thanksgiving"
HAND = f"{ROOT}/Captures/handoff"
START = f"{HAND}/NEXT_ACCOUNT_START.md"
PS = "C:/Users/josia/PortableGit/usr/bin/ps.exe"
DOWNLOADS_PROMPT = "C:/Users/josia/Downloads/NEXT_ACCOUNT_PROMPT.md"
BEGIN, END = "<!-- AUTO-STATUS:BEGIN", "<!-- AUTO-STATUS:END -->"
NOW = time.time()


def ts(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t))


def hm(t):
    return time.strftime("%H:%M", time.localtime(t))


def age(t):
    m = max(0, int((NOW - t) // 60))
    return f"{m} min ago" if m < 120 else f"{m // 60} h {m % 60} min ago"


def run(cmd, timeout=20):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=ROOT,
                              encoding="utf-8", errors="replace").stdout
    except Exception as e:  # noqa: BLE001
        return f"<{type(e).__name__}: {e}>"


def rel(p):
    p = p.replace("\\", "/")
    return p[len(ROOT) + 1:] if p.startswith(ROOT + "/") else p


def write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


# ------------------------------------------------------------------ live processes
def processes():
    rows = []
    for line in run([PS, "-ef"]).splitlines()[1:]:
        parts = line.split(None, 5)
        if len(parts) == 6:
            rows.append({"pid": parts[1], "ppid": parts[2], "start": parts[4], "cmd": parts[5].strip()})
    return rows


def top_level(rows, needle):
    # lead 8d2d815d 20:38: skip every shell COMMAND STRING (" -c "): a Claude tool shell whose command text merely mentions
    # Tools/autosave.sh was counted as a second autosave loop (false "2 loops - CHECK!"); real loops run as `bash Tools/autosave.sh 300`
    hit = [r for r in rows if needle in r["cmd"] and "grep" not in r["cmd"] and "/usr/bin/bash -c" not in r["cmd"] and " -c " not in r["cmd"]]
    pids = {r["pid"] for r in hit}
    return [r for r in hit if r["ppid"] not in pids]


def heavy_jobs():
    ps1 = ("Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^(Unity|blender)\\.exe$' } | "
           "ForEach-Object { '{0}|{1}|{2}' -f $_.ProcessId, $_.CreationDate.ToString('HH:mm'), $_.CommandLine }")
    out = run(["powershell.exe", "-NoProfile", "-Command", ps1], timeout=30)
    jobs = []
    for line in out.splitlines():
        if line.count("|") < 2:
            continue
        pid, start, cmd = line.split("|", 2)
        c = cmd.replace("\\", "/")
        if "/Editor/Unity.exe" in c:
            m = re.search(r"-logFile\s+\"?([^\" ]+)", c)
            m2 = re.search(r"-executeMethod\s+(\S+)", c)
            jobs.append(f"Unity editor (batchmode) PID {pid} since {start}: {m2.group(1) if m2 else ('tests' if '-runTests' in c else '?')}"
                        f" log {rel(m.group(1)) if m else '?'}")
        elif "blender.exe" in c.lower():
            if "--background" in c:
                m = re.search(r"--python\s+\"?([^\" ]+)", c)
                jobs.append(f"Blender headless PID {pid} since {start}: {rel(m.group(1)) if m else c[-120:]}")
            else:
                jobs.append(f"Blender GUI window PID {pid} since {start} (MCP add-on, leave it open - not a job)")
    lock = f"{ROOT}/Logs/heavy.lock"
    if os.path.isdir(lock):
        try:
            label = open(f"{lock}/label").read().strip()
        except OSError:
            label = "?"
        jobs.insert(0, f"heavy_lock HELD by '{label}' since {hm(os.path.getmtime(lock))}")
    else:
        jobs.insert(0, "heavy_lock free")
    return jobs


# ------------------------------------------------------------------ workflows
def registry():
    try:
        return json.load(open(f"{HAND}/RUNS.json", encoding="utf-8")).get("runs", [])
    except Exception:  # noqa: BLE001
        return []


def workflow_runs(hours=6):
    reg = {r.get("run"): r for r in registry()}
    out = []
    for jp in glob.glob(f"{PROJ}/*/subagents/workflows/wf_*/journal.jsonl"):
        d = os.path.dirname(jp)
        run_id = os.path.basename(d)
        agents = glob.glob(f"{d}/agent-*.jsonl")
        newest = max([os.path.getmtime(p) for p in agents] + [os.path.getmtime(jp)])
        if NOW - newest > hours * 3600 and run_id not in reg:
            continue
        started, results = {}, {}
        try:
            for line in open(jp, encoding="utf-8", errors="replace"):
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if r.get("type") == "started":
                    started[r.get("key")] = r.get("label") or r.get("agentId")
                elif r.get("type") == "result":
                    results[r.get("key")] = r.get("result")
        except OSError:
            pass
        unfinished = [lab for k, lab in started.items() if k not in results]
        notable = []
        for k, res in results.items():
            lab = started.get(k, "?")
            if isinstance(res, dict):
                if "verdict" in res and "score_new" in res:
                    notable.append(f"{lab}: {res.get('verdict')} new {res.get('score_new')}")
                elif "keep" in res and "score_after" in res:
                    notable.append(f"{lab}: {'KEEP' if res.get('keep') else 'REVERT'} {res.get('score_before')} -> {res.get('score_after')}")
        quiet = NOW - newest
        if unfinished and quiet < 15 * 60:
            state = "RUNNING"
        elif unfinished:
            state = f"CUT or STALLED (no agent activity for {int(quiet // 60)} min)"
        else:
            state = "finished (all started agents returned)" if started else "launched, no agent yet"
        entry = reg.get(run_id, {})
        if entry.get("done") and state.startswith("CUT"):
            state = "closed by the lead (superseded / resumed elsewhere)"
        out.append({"run": run_id, "session": os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(d)))),
                    "state": state, "newest": newest, "started": len(started), "results": len(results),
                    "unfinished": unfinished, "notable": notable, "reg": entry})
    out.sort(key=lambda r: -r["newest"])
    return out


# ------------------------------------------------------------------ files
def newest(pattern, n, dirs=False):
    items = [p for p in glob.glob(f"{ROOT}/{pattern}") if (os.path.isdir(p) if dirs else os.path.isfile(p))]
    items.sort(key=os.path.getmtime, reverse=True)
    return items[:n]


def newest_state_block():
    try:
        s = open(f"{HAND}/NEXT_ACCOUNT_START.md", encoding="utf-8").read()
    except OSError:
        return "", ""
    i = s.find("\n## STATE ")
    if i < 0:
        return "", ""
    j = s.find("\n## STATE ", i + 5)
    block = s[i + 1: j if j > 0 else len(s)].strip()
    return block.split("\n", 1)[0].lstrip("# ").strip(), block


def git_changes(n=25):
    out = run(["git", "-c", "core.quotepath=off", "status", "--porcelain"], timeout=40)
    paths = [line[3:].strip().strip('"') for line in out.splitlines() if len(line) > 3]
    stamped = []
    for p in paths:
        fp = f"{ROOT}/{p}"
        if os.path.exists(fp) and not os.path.isdir(fp):
            stamped.append((os.path.getmtime(fp), p))
    stamped.sort(reverse=True)
    return len(paths), stamped[:n]


def lead_chat():
    mains = [p for p in glob.glob(f"{PROJ}/*.jsonl")]
    mains.sort(key=os.path.getmtime, reverse=True)
    if not mains:
        return "?"
    sid = os.path.basename(mains[0])[:-6]
    chat = newest(f"ChatHistory/*_{sid[:8]}.md", 1)
    return (f"session {sid} (transcript ~/.claude/projects/C--Users-josia-thanksgiving/{sid}.jsonl"
            + (f", text export {rel(chat[0])}" if chat else "") + f", last activity {hm(os.path.getmtime(mains[0]))})")


# ------------------------------------------------------------------ render
def main():
    rows = processes()
    autosaves = top_level(rows, "Tools/autosave.sh")
    watchers = top_level(rows, "Tools/after_wave.sh")
    jobs = heavy_jobs()
    runs = workflow_runs()
    title, block = newest_state_block()
    n_changed, changed = git_changes()
    sheets = newest("Captures/sections/OWNER_S2_mascot_accept_*.png", 3)
    owner_sheets = newest("Captures/sections/OWNER_*.png", 5)
    builds = newest("Captures/stills_*", 3, dirs=True)
    plays = newest("Captures/playmode/run_summary_*.txt", 2)
    previews = (newest("Captures/agents/*/screen_S2_*/*", 6, dirs=True) + newest("Captures/lead/*", 6, dirs=True))
    previews.sort(key=os.path.getmtime, reverse=True)
    chats = newest("ChatHistory/*.md", 4)
    diag = f"{ROOT}/Captures/diagnostic/Bubble_Wash_Kingdom_Mascot_Diagnostic.zip"
    envz = f"{ROOT}/Captures/diagnostic/Bubble_Wash_Kingdom_S2_Environment_Diagnostic.zip"
    pushed = ""
    try:
        with open(f"{ROOT}/Logs/autosave.log", encoding="utf-8", errors="replace") as f:
            tail = f.readlines()[-400:]
        p = [l.strip() for l in tail if " pushed " in l or "PUSH FAILED" in l]
        pushed = p[-1] if p else "no push in the last 400 log lines"
    except OSError:
        pass
    gen = ts(NOW)

    def run_lines(prefix="  - "):
        lines = []
        live = [r for r in runs if (r["reg"] and not r["reg"].get("done")) or (not r["reg"] and NOW - r["newest"] < 3600)]
        for r in live:
            reg = r["reg"]
            lines.append(f"{prefix}workflow {r['run']} [{r['state']}] session {r['session'][:8]}, agents {r['results']}/{r['started']} returned"
                         + (f", last activity {age(r['newest'])}" if r['newest'] else "")
                         + (f"; script {reg['script']}" if reg.get("script") else "")
                         + (f"; {reg['purpose']}" if reg.get("purpose") else ""))
            if r["unfinished"]:
                lines.append(f"{prefix}  unfinished agents: {', '.join(r['unfinished'])}")
            if r["notable"]:
                lines.append(f"{prefix}  results: {'; '.join(r['notable'])}")
            if reg.get("watcher"):
                lines.append(f"{prefix}  watcher: {reg['watcher']}")
            if reg.get("on_cut") and r["unfinished"]:
                lines.append(f"{prefix}  if cut: {reg['on_cut']}")
        if not live:
            lines.append(f"{prefix}no workflow run active in the last 6 hours")
        for w in watchers:
            a = w["cmd"].split()
            lines.append(f"{prefix}watcher after_wave {a[4] if len(a) > 4 else '?'} (MSYS PID {w['pid']}, since {w['start']}) watching "
                         f"{os.path.basename(a[2]) if len(a) > 2 else '?'} - Logs/after_wave_{a[4] if len(a) > 4 else '?'}.log")
        if not watchers:
            lines.append(f"{prefix}no after_wave watcher running")
        lines.append(f"{prefix}autosave loops: {len(autosaves)} (" + ", ".join(f"MSYS PID {a['pid']} since {a['start']}" for a in autosaves)
                     + ") - must be exactly ONE" + (" - OK" if len(autosaves) == 1 else " - CHECK!"))
        for j in jobs:
            lines.append(f"{prefix}{j}")
        return lines

    # 1. AUTO_STATUS.md
    L = [f"# Bubble Wash Kingdom - AUTO STATUS {gen} (private, generated every 5 minutes by Tools/recovery_checkpoint.py)", "",
         "Facts only, from live processes / journals / files. Decisions, scores and the plan live in the lead's newest STATE block "
         "(Captures/handoff/NEXT_ACCOUNT_START.md, copied at the end of this file). Ready-to-paste prompt: Captures/handoff/NEXT_ACCOUNT_PROMPT.md.", "",
         "## Running now / active specialists and workflows"] + run_lines() + [
         "- older runs (HISTORY - already resumed, superseded or closed; do NOT relaunch): " + (", ".join(
             f"{r['run']} ({r['session'][:8]}, {r['results']}/{r['started']}, {hm(r['newest'])})" for r in runs
             if not ((r["reg"] and not r["reg"].get("done")) or (not r["reg"] and NOW - r["newest"] < 3600))) or "none"),
         "", "## Latest Unity builds, Play Mode, previews"]
    L += [f"- build stills {rel(b)} ({ts(os.path.getmtime(b))})" for b in builds]
    for p in plays:
        try:
            first = open(p, encoding="utf-8", errors="replace").read().strip().splitlines()[:2]
        except OSError:
            first = []
        L.append(f"- play mode {rel(p)} ({hm(os.path.getmtime(p))}): {' | '.join(first)[:220]}")
    L += [f"- preview {rel(p)} ({hm(os.path.getmtime(p))})" for p in previews[:10]]
    L += ["", "## Owner sheets, acceptance decisions, scores"]
    L += [f"- {rel(s)} ({ts(os.path.getmtime(s))})" for s in owner_sheets]
    L += ["- scores / decisions: see the lead's STATE block below (honest scores only) and the workflow results above"]
    try:  # lead c7e89796 22:22 (owner 22:20 "preserve the best version at every checkpoint"): S2 Tunnel v1 best critic score
        import importlib.util as _ilu
        _sp = _ilu.spec_from_file_location("s2v1_best", f"{ROOT}/Tools/s2v1_best.py")
        _m = _ilu.module_from_spec(_sp)
        _sp.loader.exec_module(_m)
        L += _m.update()
    except Exception as _e:
        L.append(f"- S2 Tunnel v1 best tracking failed: {type(_e).__name__} {_e}")
    L += ["", f"## Modified files ({n_changed} paths in git status; newest {len(changed)})"]
    L += [f"- {hm(t)} {p}" for t, p in changed]
    L += ["", "## Saves and backups",
          f"- autosave push: {pushed}",
          *[f"- chat export (LOCAL only) {rel(c)} ({hm(os.path.getmtime(c))}, {os.path.getsize(c) // 1024} KB)" for c in chats],
          f"- ChatGPT mascot diagnostic ZIP: " + (f"{rel(diag)} ({ts(os.path.getmtime(diag))}, {os.path.getsize(diag) / 1048576:.1f} MB; copy in "
                                                   "C:/Users/josia/Downloads)" if os.path.exists(diag) else "not built"),
          f"- ChatGPT S2 environment diagnostic ZIP: " + (f"{rel(envz)} ({ts(os.path.getmtime(envz))}, {os.path.getsize(envz) / 1048576:.1f} MB; "
                                                          "copy in C:/Users/josia/Downloads)" if os.path.exists(envz) else "not built"),
          "", "## Approved references (authoritative first)",
          "- Reference/google_flow_pack_1735/ (ORIGINAL Google Flow pack: Frames/frame_03.00s = S2, 04.00s = face / front, 07.50s = angled; Crops/)",
          "- Reference/frames4k/, Reference/frames4k_720/ (4K export of the same video); Reference/owner_sheets_1735/ (generated sheets: unseen angles only)",
          "", "## Tools and configuration (unchanged unless noted)",
          "- Tools/autosave.sh 300 (ONE loop) -> Tools/export_chat.py -> Tools/recovery_checkpoint.py; Tools/heavy_lock.sh; Tools/unity_run.sh; "
          "Tools/blender_run.sh; Tools/safe_build.sh; Tools/after_wave.sh (GATE=1 + GATE_BEFORE / GATE_VERSIONS / GATE_BLABEL); "
          "Tools/mascot_owner_sheet.py --accept; Tools/triptych.py; Tools/workflows/*.js; run registry Captures/handoff/RUNS.json",
          "", f"## Newest lead STATE block (verbatim): {title}", "", block[:12000] if block else "(none)", ""]
    write_atomic(f"{HAND}/AUTO_STATUS.md", "\n".join(L))

    # 2. AUTO-STATUS block in NEXT_ACCOUNT_START.md
    nas = f"{HAND}/NEXT_ACCOUNT_START.md"
    try:
        s = open(nas, encoding="utf-8").read()
        auto = "\n".join([f"{BEGIN} generated {gen} by Tools/recovery_checkpoint.py every 5 minutes - do not edit by hand -->",
                          f"## AUTO STATUS {gen} (live facts; full list Captures/handoff/AUTO_STATUS.md; ready-to-paste prompt "
                          "Captures/handoff/NEXT_ACCOUNT_PROMPT.md)"] + run_lines("- ")
                         + [f"- newest owner acceptance sheet: {rel(sheets[0])} ({ts(os.path.getmtime(sheets[0]))})" if sheets else "- no acceptance sheet yet",
                            f"- newest build stills: {rel(builds[0])} ({ts(os.path.getmtime(builds[0]))})" if builds else "- no build stills",
                            f"- newest lead STATE block below: {title}", END])
        if BEGIN in s and END in s:
            a, b = s.index(BEGIN), s.index(END) + len(END)
            s2 = s[:a] + auto + s[b:]
        else:
            first, _, rest = s.partition("\n")
            s2 = first + "\n\n" + auto + "\n" + rest
        if s2 != s:
            write_atomic(nas, s2)
    except OSError as e:
        print("recovery_checkpoint: NEXT_ACCOUNT_START.md not updated:", e)

    # 3. NEXT_ACCOUNT_PROMPT.md from the template
    try:
        tpl = open(f"{HAND}/NEXT_ACCOUNT_PROMPT_TEMPLATE.md", encoding="utf-8").read()
        passes = sorted(glob.glob(f"{ROOT}/Tools/workflows/bwk-s2-pass10*.js"), key=os.path.getmtime)
        hint = "e.g. bwk-s2-pass10i.js -> bwk-s2-pass10j.js"
        if passes:
            b = os.path.basename(passes[-1])
            m = re.match(r"(bwk-s2-pass\d+)([a-y])\.js$", b)
            if m:
                hint = f"newest {b} -> {m.group(1)}{chr(ord(m.group(2)) + 1)}.js"
        rep = {
            "{{GENERATED}}": gen,
            "{{NEWEST_STATE_TITLE}}": title or "(none)",
            "{{LEAD_CHAT}}": lead_chat(),
            "{{RUNNING}}": "\n".join(run_lines("   - ")),
            "{{NEXT_PASS_HINT}}": hint,
            "{{SHEETS}}": "; ".join(f"{rel(x)} ({ts(os.path.getmtime(x))})" for x in sheets) or "none yet",
            "{{DIAG_ZIP}}": ((f"{rel(diag)} ({ts(os.path.getmtime(diag))})" if os.path.exists(diag) else "mascot ZIP not built")
                             + (f"; S2 environment package {rel(envz)} ({ts(os.path.getmtime(envz))})" if os.path.exists(envz) else "")
                             + " - copies in C:\\Users\\josia\\Downloads; existing files only, < 30 MB, no credentials / chats / reference frames"),
        }
        for k, v in rep.items():
            tpl = tpl.replace(k, v)
        prompt = f"{HAND}/NEXT_ACCOUNT_PROMPT.md"
        old = open(prompt, encoding="utf-8").read() if os.path.exists(prompt) else ""
        if old and "AUTO-GENERATED" not in old.split("\n", 1)[0]:
            stamp = time.strftime("%H%M", time.localtime(os.path.getmtime(prompt)))
            keep = f"{HAND}/NEXT_ACCOUNT_PROMPT_{stamp}.md"
            if not os.path.exists(keep):
                os.replace(prompt, keep)          # keep the last hand-written prompt
        write_atomic(prompt, tpl)
        if os.path.isdir(os.path.dirname(DOWNLOADS_PROMPT)):
            write_atomic(DOWNLOADS_PROMPT, tpl)
            # owner 2026-11-29 07:35: keep the .txt he received for his other account fresh too (same content)
            write_atomic(os.path.join(os.path.dirname(DOWNLOADS_PROMPT), "BWK_PROMPT_OTHER_ACCOUNT_1129_0730.txt"), tpl)
    except OSError as e:
        print("recovery_checkpoint: prompt not updated:", e)
    # 4. owner 2026-11-30 ~06:40: per-agent handoffs (Codex / next Claude account / Google Antigravity / ChatGPT + one combined file),
    #    refreshed every 5 minutes with this checkpoint and mirrored to C:/Users/josia/Downloads/BWK_Handoffs/ (Tools/agent_handoffs.py)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import agent_handoffs
        agent_handoffs.generate()
    except Exception as e:  # noqa: BLE001 - never break the checkpoint
        print("recovery_checkpoint: agent handoffs not updated:", type(e).__name__, e)
    # 5. owner 2026-12-01 13:30 ("give me the file ... for my other Claude account ... every 5 minutes"): the lead-maintained opening-screen
    #    continuation prompt, mirrored to Downloads with a live header (time, newest STATE block, running runs) every checkpoint
    try:
        latest = f"{HAND}/BWK_CONTINUE_PROMPT_OPENING_LATEST.md"
        if os.path.exists(latest) and os.path.isdir(os.path.dirname(DOWNLOADS_PROMPT)):
            body = open(latest, encoding="utf-8").read()
            head = (f"<!-- LIVE {gen} (refreshed every 5 minutes by the ONE autosave loop): newest STATE block = {title or '(none)'}; "
                    f"running: {'; '.join(l.strip()[:150] for l in run_lines('') if '[RUNNING]' in l) or 'none'} -->\n")
            write_atomic(os.path.join(os.path.dirname(DOWNLOADS_PROMPT), "BWK_CONTINUE_PROMPT_OPENING_LATEST.md"), head + body)
    except Exception as e:  # noqa: BLE001 - never break the checkpoint
        print("recovery_checkpoint: opening prompt not mirrored:", type(e).__name__, e)
    # 6. owner 2026-12-01 ~15:15: "one file I could download with everything in it" for the other Claudia account AND ChatGPT, every
    #    5 minutes -> Downloads/BWK_EVERYTHING_ONE_FILE.md = continuation prompt + newest STATE blocks + ChatGPT handoff + all-agents handoff
    try:
        dl = os.path.dirname(DOWNLOADS_PROMPT)
        running_now = [l.strip() for l in run_lines("") if "[RUNNING]" in l]
        parts = [f"# BUBBLE WASH KINGDOM - EVERYTHING IN ONE FILE (LIVE {gen}, refreshed every 5 minutes by the ONE autosave loop)\n\n"
                 "HOW TO USE: (1) Other Claude / Claudia account: open a NEW Claude Code session in C:\\Users\\josia\\thanksgiving, attach "
                 "this file (or paste PART 1) and say: \"Continue exactly where the last account stopped - read PART 1, 1b and 2 first.\" "
                 "Claude reads PART 1 (what to do), PART 1b (the last messages of the previous lead chat = exactly where we stopped) and "
                 "PART 2 (newest STATE blocks: what was done, measured numbers, what is next) fully; PART 3-4 are reference only. "
                 "(2) ChatGPT: upload this whole file; PART 3 is written for ChatGPT.\n\n"
                 f"Newest STATE block: {title or '(none)'}\nRunning right now (live check): "
                 + ("; ".join(x[:200] for x in running_now) if running_now else "nothing") + "\n\n"]
        def sect(title, path, limit=None):
            if os.path.exists(path):
                txt = open(path, encoding="utf-8", errors="replace").read()
                parts.append(f"\n\n---\n\n# {title}\n(source: {path})\n\n" + (txt[:limit] if limit else txt))
        sect("PART 1 - CONTINUATION PROMPT FOR THE OTHER CLAUDE / CLAUDIA ACCOUNT", f"{HAND}/BWK_CONTINUE_PROMPT_OPENING_LATEST.md")
        # PART 1b (owner 2026-12-01 ~19:39, lead e95747c0: "instantly continue exactly where we left off"): the tail of the text export of
        #   the most recently active main session (= the current lead chat), starting at a message heading
        try:
            mains = sorted(glob.glob(f"{PROJ}/*.jsonl"), key=os.path.getmtime, reverse=True)
            chat = newest(f"ChatHistory/*_{os.path.basename(mains[0])[:8]}.md", 1) if mains else []
            if chat:
                txt = open(chat[0], encoding="utf-8", errors="replace").read()
                tail = txt[-30000:]
                k = tail.find("\n### ")
                if len(txt) > 30000 and k >= 0:
                    tail = tail[k + 1:]
                parts.append(f"\n\n---\n\n# PART 1b - LAST MESSAGES OF THE CURRENT LEAD CHAT (verbatim tail of {rel(chat[0])}, "
                             f"session {os.path.basename(mains[0])[:-6]}, last activity {hm(os.path.getmtime(mains[0]))})\n\n" + tail)
        except Exception as e:  # noqa: BLE001 - never break the checkpoint
            print("recovery_checkpoint: chat tail not added:", type(e).__name__, e)
        st = open(START, encoding="utf-8", errors="replace").read() if os.path.exists(START) else ""
        idx = [m.start() for m in re.finditer(r"^## STATE ", st, re.M)][:4]
        if idx:
            parts.append("\n\n---\n\n# PART 2 - NEWEST LEAD STATE BLOCKS (Captures/handoff/NEXT_ACCOUNT_START.md)\n\n" + st[idx[0]:idx[-1]])
        sect("PART 3 - HANDOFF FOR CHATGPT", f"{HAND}/agents/HANDOFF_FOR_CHATGPT.md")
        sect("PART 4 - ALL AGENTS HANDOFF (Codex / next Claude / Antigravity / ChatGPT)", f"{HAND}/agents/ALL_AGENTS_HANDOFF.md")
        if os.path.isdir(dl):
            write_atomic(os.path.join(dl, "BWK_EVERYTHING_ONE_FILE.md"), "".join(parts))
            # owner 2026-12-02 ~07:25 ("the one TEXT file for everything ... every 5 minutes ... with the chat history"): same bundle as .txt
            write_atomic(os.path.join(dl, "BWK_EVERYTHING_ONE_FILE.txt"), "".join(parts))
            write_atomic(f"{HAND}/BWK_EVERYTHING_ONE_FILE.md", "".join(parts))
    except Exception as e:  # noqa: BLE001 - never break the checkpoint
        print("recovery_checkpoint: one-file bundle not written:", type(e).__name__, e)
    # owner 2026-12-03 ~14:30: 5-minute CONTINUATION SNAPSHOTS into C:/Users/josia/BWK_CONTINUATION_LIVE/ (stable files only, read-only on the
    # project, no Unity / Blender) - Tools/continuation_snapshot.py; a failure there never breaks this checkpoint
    try:
        r = subprocess.run([sys.executable, "-I", f"{ROOT}/Tools/continuation_snapshot.py"], capture_output=True, text=True, timeout=240)
        print((r.stdout or "").strip()[-300:])
    except Exception as e:  # noqa: BLE001 - never break the checkpoint
        print("recovery_checkpoint: continuation snapshot skipped:", type(e).__name__, e)
    # owner 2026-12-04 ~06:25: ONE compact continue-here file with the recent chat (Captures/handoff/BWK_CONTINUE_HERE_LATEST.md + Downloads
    # copy), sent into the chat every 5 minutes by the lead session - Tools/continue_here_file.py; a failure there never breaks this checkpoint
    try:
        r = subprocess.run([sys.executable, "-I", f"{ROOT}/Tools/continue_here_file.py"], capture_output=True, text=True, timeout=60)
        print((r.stdout or "").strip()[-200:])
    except Exception as e:  # noqa: BLE001 - never break the checkpoint
        print("recovery_checkpoint: continue-here file skipped:", type(e).__name__, e)
    # owner 2026-12-08 ~08:50 ("save everything every 5 minutes ... the file for my other Claude account that has credits ... the chat history and
    # everything ... same for the ChatGPT, but make them 2 separate ones"): BOTH send files are rebuilt every checkpoint by
    # Captures/handoff/make_send_files.sh (1_FOR_MY_OTHER_CLAUDE_ACCOUNT_continue_here.md = continue file + full chat; 2_FOR_CHATGPT_catch_up.zip)
    # and mirrored to C:/Users/josia/Downloads (atomic replace). The lead sends them in chat at milestones / before the usage limit (owner 08:12:
    # no automatic 5-minute chat sending). Light (no Unity / Blender); a failure never breaks this checkpoint.
    try:
        import shutil
        env = dict(os.environ)
        env["PATH"] = "C:\\Users\\josia\\DevTools\\node-v26.13.1-win-x64;C:\\Users\\josia\\PortableGit\\usr\\bin;" + env.get("PATH", "")
        t0 = time.time()
        r = subprocess.run(["C:/Users/josia/PortableGit/bin/bash.exe", "Captures/handoff/make_send_files.sh"], capture_output=True, text=True,
                           timeout=240, env=env, cwd=ROOT)
        done = []
        for name in ("1_FOR_MY_OTHER_CLAUDE_ACCOUNT_continue_here.md", "2_FOR_CHATGPT_catch_up.zip"):
            src = f"{ROOT}/Captures/handoff/send_1207/{name}"
            dst = f"C:/Users/josia/Downloads/{name}"
            if os.path.exists(src) and os.path.getmtime(src) >= t0 - 5:
                try:
                    shutil.copy2(src, dst + ".part"); os.replace(dst + ".part", dst); done.append(name.split("_")[0])
                except Exception as e2:  # noqa: BLE001 - e.g. the owner has the file open
                    print("recovery_checkpoint: Downloads copy of", name, "skipped:", type(e2).__name__, e2)
        print("send files rebuilt %s -> Downloads %s (%.0f s)" % (r.returncode, "+".join(done) or "none", time.time() - t0))
    except Exception as e:  # noqa: BLE001 - never break the checkpoint
        print("recovery_checkpoint: send files skipped:", type(e).__name__, e)
    print(f"recovery_checkpoint {gen}:{len([r for r in runs if r['state'] == 'RUNNING'])} running run(s), {len(watchers)} watcher(s), "
          f"{len(autosaves)} autosave loop(s), {n_changed} changed paths")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001 - the autosave must never break
        print("recovery_checkpoint FAILED:", type(e).__name__, e)
        sys.exit(0)
