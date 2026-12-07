#!/usr/bin/env python3
"""Bubble Wash Kingdom - restore missing connector entries from Tools/connectors/connectors.json (owner request 2026-12-07 ~12:45).

Safe by design:
- dry run unless --apply; with --apply it first backs up ~/.claude.json and ~/.claude/settings.json (timestamped copies next to
  them and in Captures/handoff/connectors/backups/<stamp>/);
- adds ONLY entries that are missing: an existing entry with the same name is never changed, and an endpoint that is already
  configured under another name is never added twice (no duplicate connectors);
- adds MCP servers only through Claude Code's own command (claude mcp add-json ... --scope user|local);
- no secrets: the manifest holds names, commands and URLs only; OAuth sign-ins stay with the owner (/mcp -> <server> ->
  Authenticate) and are never copied between accounts or machines;
- installs nothing, opens nothing, spends nothing.

Usage (project root):
  uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py                 show what is missing (dry run)
  uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py --apply         add the missing manifest entries + missing settings env
  uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py --add huggingface --apply   also add an optional server from the manifest
Any Python 3.8+ works, e.g. the Blender one: /c/Users/josia/Blender/blender-5.3.0-windows-x64/5.3/python/bin/python.exe -I ...
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verify_connectors import (CLAUDE_JSON, HOME, MANIFEST, OUTDIR, PRECEDENCE, ROOT, SETTINGS, endpoint, load,  # noqa: E402
                               project_entry)


def find_claude():
    cands = [os.environ.get("CLAUDE_CODE_EXECPATH", ""), shutil.which("claude") or ""]
    cands += sorted(glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data", "*", "claude-code", "*", "*", "claude.exe")),
                    key=os.path.getmtime, reverse=True)
    cands += [os.path.join(HOME, ".local", "bin", "claude.exe"), os.path.join(os.environ.get("APPDATA", ""), "npm", "claude.cmd")]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


def plan(man, extra_names):
    cj = load(CLAUDE_JSON) or {}
    scopes = {"user": cj.get("mcpServers") or {}, "local": project_entry(cj).get("mcpServers") or {},
              "project": (load(os.path.join(ROOT, ".mcp.json")) or {}).get("mcpServers") or {}}
    by_ep = {}
    for sc in PRECEDENCE:
        for n, cfg in scopes[sc].items():
            by_ep.setdefault(endpoint(cfg), []).append("%s (%s scope)" % (n, sc))
    entries = list(man.get("mcp_servers", [])) + [s for s in man.get("optional_servers", []) if s["name"] in extra_names]
    unknown = sorted(set(extra_names) - {s["name"] for s in man.get("optional_servers", [])})
    todo, skipped = [], []
    for s in entries:
        name = s["name"]
        where = [sc for sc in PRECEDENCE if name in scopes[sc]]
        if where:
            skipped.append("%s: already configured (%s scope) - left unchanged" % (name, where[0]))
        elif endpoint(s["config"]) in by_ep:
            skipped.append("%s: same endpoint already configured as %s - not added (no duplicates)" % (name, ", ".join(by_ep[endpoint(s["config"])])))
        else:
            todo.append(s)
    settings = load(SETTINGS) or {}
    env_todo = {k: v for k, v in (man.get("user_settings_env") or {}).items() if str((settings.get("env") or {}).get(k, "")) == ""}
    return todo, skipped, env_todo, unknown


def backup(stamp):
    bdir = os.path.join(OUTDIR, "backups", stamp)
    os.makedirs(bdir, exist_ok=True)
    for src, name in ((CLAUDE_JSON, "claude.json"), (SETTINGS, "user_settings.json")):
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(bdir, name))
            shutil.copy2(src, src + ".bak_connectors_" + stamp)
    return bdir


def main():
    args = sys.argv[1:]
    apply = "--apply" in args
    extra = [args[i + 1] for i, a in enumerate(args) if a == "--add" and i + 1 < len(args)]
    man = load(MANIFEST)
    if not man:
        print("manifest missing: " + MANIFEST)
        return 2
    todo, skipped, env_todo, unknown = plan(man, extra)
    for u in unknown:
        print("unknown optional server '%s' (see optional_servers in the manifest)" % u)
    for s in skipped:
        print("keep  " + s)
    for s in todo:
        print("ADD   %s (%s scope): %s" % (s["name"], s["scope"], json.dumps(s["config"])))
    for k, v in env_todo.items():
        print("SET   ~/.claude/settings.json env %s=%s" % (k, v))
    if not todo and not env_todo:
        print("Nothing to restore: every manifest entry is configured.")
        return 0
    if not apply:
        print("\nDry run. Run again with --apply to make these changes (backups are made first).")
        return 1
    stamp = time.strftime("%Y%m%d_%H%M%S")
    print("backup: " + backup(stamp))
    claude = find_claude()
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    failed = 0
    for s in todo:
        if not claude:
            print("FAILED %s: Claude Code command not found - nothing changed for it" % s["name"])
            failed += 1
            continue
        cmd = [claude, "mcp", "add-json", s["name"], json.dumps(s["config"]), "--scope", s["scope"]]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=ROOT, env=env)
        out = (r.stdout + r.stderr).strip().splitlines()
        print("%s %s: %s" % ("added " if r.returncode == 0 else "FAILED", s["name"], out[-1] if out else "rc %d" % r.returncode))
        failed += r.returncode != 0
    if env_todo:
        st = load(SETTINGS)
        if st is None:
            print("FAILED: ~/.claude/settings.json unreadable - env not changed")
            failed += 1
        else:
            st.setdefault("env", {}).update(env_todo)
            tmp = SETTINGS + ".tmp_connectors"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(st, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp, SETTINGS)
            print("set    settings env: " + ", ".join("%s=%s" % kv for kv in env_todo.items()))
    todo2, _, env2, _ = plan(man, extra)
    print("check: %d MCP entries and %d settings still missing" % (len(todo2), len(env2)))
    print("Next: bash Tools/connectors/verify_connectors.sh (it lists any sign-in the owner has to do through /mcp).")
    return 1 if failed or todo2 or env2 else 0


if __name__ == "__main__":
    sys.exit(main())
