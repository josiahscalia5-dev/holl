# Owner 2026-12-04 ~06:25 ("give me the file in the chat ... of the recent chat history every 5 minutes, so if I run out of credits on this
# account I can continue on my other Claude account"): ONE compact, paste-friendly continuation file, rebuilt every 5 minutes by
# Tools/recovery_checkpoint.py (the ONE autosave loop) and sent into the chat by the lead session (cron job, SendUserFile).
#   Captures/handoff/BWK_CONTINUE_HERE_LATEST.md  (+ copy C:/Users/josia/Downloads/BWK_CONTINUE_HERE_LATEST.md)
# Contents: how to continue + a ready-to-paste first message, the two newest owner orders (from CLAUDE.md), the 3 newest lead STATE blocks,
# unfinished registered workflows (RUNS.json), and the recent chat of the newest lead session (text only, task notifications / skill dumps
# removed, e-mails already redacted by Tools/export_chat.py). Read-only on the project; never raises (the checkpoint must never break).
import glob, json, os, re, sys, time
from datetime import datetime, timezone, timedelta

ROOT = "C:/Users/josia/thanksgiving"
HAND = ROOT + "/Captures/handoff"
OUT = HAND + "/BWK_CONTINUE_HERE_LATEST.md"
DL = "C:/Users/josia/Downloads/BWK_CONTINUE_HERE_LATEST.md"
CHAT_TAIL = 42000


def write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def owner_orders(n=2):
    try:
        s = open(ROOT + "/CLAUDE.md", encoding="utf-8", errors="replace").read()
        i = s.index("## Owner standing rules")
        out, cur = [], None
        for line in s[i:].splitlines()[1:]:
            if line.startswith("- OWNER"):
                if cur:
                    out.append(cur)
                    if len(out) >= n:
                        break
                cur = line
            elif cur is not None and line.startswith("  "):
                cur += "\n" + line
            elif cur is not None:
                out.append(cur); cur = None
                if len(out) >= n:
                    break
        if cur and len(out) < n:
            out.append(cur)
        return "\n".join(out[:n])
    except Exception as e:  # noqa: BLE001
        return f"(could not read CLAUDE.md: {type(e).__name__})"


def state_blocks(n=3):
    try:
        st = open(HAND + "/NEXT_ACCOUNT_START.md", encoding="utf-8", errors="replace").read()
        idx = [m.start() for m in re.finditer(r"^## STATE ", st, re.M)]
        if not idx:
            return "(no STATE block found)"
        end = idx[n] if len(idx) > n else len(st)
        return st[idx[0]:end].rstrip()
    except Exception as e:  # noqa: BLE001
        return f"(could not read NEXT_ACCOUNT_START.md: {type(e).__name__})"


def open_runs():
    try:
        d = json.load(open(HAND + "/RUNS.json", encoding="utf-8"))
        items = d if isinstance(d, list) else d.get("runs", [])
        rows = [r for r in items if not r.get("done")][-6:]
        if not rows:
            return "- none registered as unfinished"
        return "\n".join(f"- {r.get('run_id') or r.get('run')} ({r.get('name', '')}, lead {r.get('lead', '?')}, started {r.get('started', '?')}): "
                         f"{(r.get('what') or '')[:420]}" for r in rows)
    except Exception as e:  # noqa: BLE001
        return f"(could not read RUNS.json: {type(e).__name__})"


def recent_chat():
    try:
        chats = [p for p in glob.glob(ROOT + "/ChatHistory/*.md")]
        if not chats:
            return "(no chat export yet)", ""
        p = max(chats, key=os.path.getmtime)
        txt = open(p, encoding="utf-8", errors="replace").read()
        blocks = re.split(r"(?m)^(?=### )", txt)
        keep, last_user = [], None
        for b in blocks:
            if not b.startswith("### "):
                continue
            head, _, body = b.partition("\n")
            body = body.strip()
            if head.startswith("### User"):
                if "<task-notification>" in body or body.startswith("# Workflow authoring reference") or body.startswith("<command-"):
                    continue
                if body == last_user:
                    continue
                last_user = body
            if not body:
                continue
            m = re.search(r"\((\d{4}-\d\d-\d\d) (\d\d:\d\d) UTC\)", head)
            if m:   # owner's clock = America/New_York (UTC-5 in December)
                t = datetime.strptime(m.group(1) + " " + m.group(2), "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc) - timedelta(hours=5)
                head = head[:m.start()] + f"({t:%Y-%m-%d %H:%M} local)"
            keep.append(head + "\n\n" + body + "\n")
        out = "\n".join(keep)
        if len(out) > CHAT_TAIL:
            out = out[-CHAT_TAIL:]
            k = out.find("\n### ")
            if k >= 0:
                out = "(... older messages in " + os.path.relpath(p, ROOT).replace("\\", "/") + ")\n" + out[k + 1:]
        return out, os.path.relpath(p, ROOT).replace("\\", "/")
    except Exception as e:  # noqa: BLE001
        return f"(could not read the chat export: {type(e).__name__})", ""


GENERIC_PASTE = """Continue Bubble Wash Kingdom exactly where my other Claude account stopped. First read CLAUDE.md, the newest STATE block at the top of
Captures/handoff/NEXT_ACCOUNT_START.md (just below the AUTO-STATUS block), Captures/handoff/AUTO_STATUS.md and the recent chat in
Captures/handoff/BWK_CONTINUE_HERE_LATEST.md. Work ONLY on the very beginning of my game (the opening tunnel = my IMAGE2, and the opening screen).
My newest orders are the top "OWNER" bullets in CLAUDE.md (12-08: my approved image = the EXACT blueprint; biggest differences first - the REAL
curved gameplay route tested in a protected copy of the Unity scene, proportions, glossy pink banks, water, colours, lighting - then every small
detail; measure with Tools/qc (bwk_qc.py, tunnel_structure.py, img2_route_fit.py) instead of guessing; cheap low-res previews before expensive
work; show my original | previous | improved + the measurements before more major work; mascot deferred until the scenery is right). Do not
interrupt, cancel, steer or duplicate running workflows / agents / Unity / Blender jobs (apply new rules at the next checkpoint); resume a cut
workflow ONCE with its run ID (Captures/handoff/RUNS.json). Keep exactly ONE autosave loop (it rebuilds this file every 5 minutes on the PC). Send
me this continue file and the ChatGPT zip SEPARATELY in chat ONLY at meaningful checkpoints, when he asks, or before the usage limit - owner 12-08 ~15:05 ENDED the 5-minute chat sends: create NO send cron; the local 5-minute autosave backups stay (superseded old note follows: (my 12-08 ~11:10 order: ONE session cron CronCreate '2-59/5 * * * *'
with two SendUserFile calls for C:/Users/josia/Downloads/1_FOR_MY_OTHER_CLAUDE_ACCOUNT_continue_here.md + 2_FOR_CHATGPT_catch_up.zip; CronList
first, never two; at >= 90 % of the 5-hour window one last send, then it deletes itself) without interrupting any specialist. Connectors are already set up on this PC
for every Claude account (Tools/connectors/connectors.json): never reinstall, re-add or re-verify them by hand; the SessionStart hook prints a light check
(bash Tools/connectors/verify_connectors.sh); ask me only for the /mcp sign-ins it lists."""


def connectors_status():
    """Owner 12-07 ~12:45: the newest light connector check (written by Tools/connectors/verify_connectors.sh)."""
    p = ROOT + "/Captures/handoff/connectors/STATUS_SHORT.md"
    try:  # refresh it (light: config files only, ~1-2 s, starts nothing); the stored file is the fallback
        import subprocess
        subprocess.run([sys.executable, "-I", ROOT + "/Tools/connectors/verify_connectors.py", "--hook"], capture_output=True, timeout=30)
    except Exception:
        pass
    try:
        return open(p, encoding="utf-8").read().strip()
    except Exception:
        return "(no check yet - run: bash Tools/connectors/verify_connectors.sh)"


def main():
    now = time.strftime("%Y-%m-%d %H:%M")
    chat, chat_path = recent_chat()
    _np = ROOT + "/Captures/handoff/NEXT_PASS_PROMPT.md"  # owner 12-07 ~10:15: a ready next-pass GO prompt replaces the generic paste text (one-time)
    paste = open(_np, encoding="utf-8").read().strip() if os.path.exists(_np) else GENERIC_PASTE
    text = f"""# BUBBLE WASH KINGDOM - CONTINUE HERE (auto-refreshed every 5 minutes; this copy generated {now} local)

## How to continue on your other Claude account
1. Claude desktop app -> Code -> NEW session in the folder C:\\Users\\josia\\thanksgiving (its CLAUDE.md loads every owner rule automatically).
2. Send the text between the PASTE lines below as the first message (you can also attach this file).
3. The new session checks the ONE autosave loop, reads the newest STATE block, resumes cut work ONCE and never starts over.

----- PASTE START -----
{paste}
----- PASTE END -----

## The two newest owner orders (from CLAUDE.md)
{owner_orders(2)}

## Connectors (persistent on this PC for every Claude account - nothing to reinstall; owner 12-07 ~12:45)
{connectors_status()}
Sign-ins: only you, through /mcp -> <server> -> Authenticate. Restore a missing entry: uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py --apply. Details: CLAUDE.md 'Connectors'.

## Newest lead STATE blocks (Captures/handoff/NEXT_ACCOUNT_START.md)
{state_blocks(3)}

## Unfinished registered workflows (Captures/handoff/RUNS.json)
{open_runs()}

## Recent chat - newest lead session ({chat_path}; text only, newest message last)

{chat}
"""
    write_atomic(OUT, text)
    if os.path.isdir(os.path.dirname(DL)):
        write_atomic(DL, text)
    print(f"continue_here_file {now}: {len(text) // 1024} KB -> {OUT}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001 - never break the autosave
        print("continue_here_file FAILED:", type(e).__name__, e)
        sys.exit(0)
