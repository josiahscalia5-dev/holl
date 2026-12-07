#!/usr/bin/env python3
"""Bubble Wash Kingdom - connector verification routine (owner request 2026-12-07 ~12:45).

Checks every connector, plugin, skill and local tool listed in Tools/connectors/connectors.json against this PC's real
Claude Code configuration, so a new session on ANY Claude account knows in seconds what works and what (if anything)
the owner has to sign in to. It never prints, copies or changes tokens, never installs anything, never opens Unity or
Blender and never spends credits.

Usage (from the project root; the .sh wrapper picks a Python):
  bash Tools/connectors/verify_connectors.sh          light check: config files only (about 1-3 s)
  bash Tools/connectors/verify_connectors.sh --live   also: unity --version / status, HTTP reachability (no credentials
                                                       sent), one MCP handshake per stdio server (one at a time), offline
                                                       OpenCV / scikit-image import, Pixelmatch import. Run it only when
                                                       no Unity / Blender job runs (it starts small processes).
  bash Tools/connectors/verify_connectors.sh --hook   compact summary for the SessionStart hook (always exits 0)
Reports: Captures/handoff/connectors/CONNECTORS_STATUS.md (full), STATUS_SHORT.md, status.json (private, gitignored).
Exit code: 0 all fine, 1 something needs a sign-in / attention, 2 a configured connector is missing (restore with
uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py --apply).
"""
import glob
import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOME = os.path.expanduser("~")
MANIFEST = os.path.join(ROOT, "Tools", "connectors", "connectors.json")
OUTDIR = os.path.join(ROOT, "Captures", "handoff", "connectors")
CLAUDE_JSON = os.path.join(HOME, ".claude.json")
CREDS = os.path.join(HOME, ".claude", ".credentials.json")
SETTINGS = os.path.join(HOME, ".claude", "settings.json")
PRECEDENCE = ["local", "project", "user"]  # Claude Code: local > project > user > plugin > claude.ai connector


def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def norm(p):
    return str(p or "").replace("\\", "/").rstrip("/").lower()


def endpoint(cfg):
    if not isinstance(cfg, dict):
        return ("?", "")
    t = cfg.get("type") or ("http" if cfg.get("url") else "stdio")
    if t in ("http", "sse", "ws"):
        return ("url", norm(cfg.get("url")))
    return ("cmd", norm(cfg.get("command")) + " " + " ".join(str(a) for a in (cfg.get("args") or [])))


def project_entry(cj):
    for k, v in (cj.get("projects") or {}).items():
        if norm(k) == norm(ROOT):
            return v or {}
    return {}


def resolve(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def user_env(name):
    val = os.environ.get(name)
    try:
        import winreg  # Windows only
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            val = winreg.QueryValueEx(k, name)[0]
    except Exception:
        pass
    return val


def unity_packages():
    m = load(os.path.join(ROOT, "Packages", "manifest.json")) or {}
    return m.get("dependencies") or {}


def check_req(req, pkgs):
    kind, _, arg = req.partition(":")
    if kind == "file":
        return os.path.isfile(resolve(arg)), arg
    if kind == "dir":
        return os.path.isdir(resolve(arg)), arg
    if kind == "unity_package":
        return arg in pkgs, "Unity package " + arg
    if kind == "env_user":
        return bool(user_env(arg)), "user environment variable " + arg
    return False, "unknown check " + req


def signed_in(creds, name):
    """True / False from the stored OAuth entry. Reads only whether tokens exist; never their values."""
    found = None
    for key, val in ((creds or {}).get("mcpOAuth") or {}).items():
        if key.split("|", 1)[0] == name and isinstance(val, dict):
            ok = bool(val.get("accessToken") or val.get("refreshToken"))
            found = ok if found is None else (found or ok)
    return found


def running_processes():
    """Which helper apps are open (information only). The Unity Editor and the Unity CLI are both called unity.exe, so the
    Editor is told apart by its install path (Hub\\Editor)."""
    ps = ("Get-CimInstance Win32_Process | ForEach-Object { if ($_.ExecutablePath -like '*\\Hub\\Editor\\*\\Unity.exe') { 'EDITOR' } "
          "elseif ($_.Name -eq 'AuraForUnity.exe') { 'AURA' } elseif ($_.Name -eq 'blender.exe') { 'BLENDER' } } | Sort-Object -Unique")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=40).stdout
        return {ln.strip() for ln in out.splitlines() if ln.strip()}
    except Exception:
        return set()


def last_push():
    path = os.path.join(ROOT, "Logs", "autosave.log")
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 400000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except Exception:
        return None, None
    pushed = next((ln for ln in reversed(lines) if " pushed " in ln), None)
    failed = next((ln for ln in reversed(lines) if "PUSH FAILED" in ln), None)
    return pushed, failed


def git(*args):
    try:
        return subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        return ""


# ---------------------------------------------------------------- live checks (only with --live)

def http_probe(url):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "bwk-connector-check", "version": "1"}}}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            ctype = (r.headers.get("Content-Type") or "").lower()
            if "json" in ctype or "event-stream" in ctype:
                return "MCP endpoint answers (HTTP %d)" % r.status
            return "NOT an MCP endpoint? HTTP %d %s (check the URL)" % (r.status, ctype.split(";")[0])
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            return "MCP endpoint OK (HTTP %d, sign-in protected)" % e.code
        return "NOT an MCP endpoint (HTTP %d) - Claude Code cannot connect; check the URL" % e.code
    except Exception as e:
        return "NOT reachable (%s)" % type(e).__name__


def stdio_handshake(cfg, timeout=90):
    env = dict(os.environ)
    env.update({k: str(v) for k, v in (cfg.get("env") or {}).items()})
    try:
        p = subprocess.Popen([cfg["command"]] + list(cfg.get("args") or []), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, env=env, cwd=ROOT)
    except Exception as e:
        return "could not start (%s)" % type(e).__name__
    lines, done = [], threading.Event()

    def reader():
        for raw in p.stdout:
            lines.append(raw.decode("utf-8", "replace"))
            if any('"id":2' in ln.replace(" ", "") for ln in lines[-3:]):
                done.set()
                return
    threading.Thread(target=reader, daemon=True).start()

    def send(obj):
        p.stdin.write((json.dumps(obj) + "\n").encode())
        p.stdin.flush()
    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "bwk-connector-check", "version": "1"}}})
        t0 = time.time()
        while time.time() - t0 < timeout and not any('"id":1' in ln.replace(" ", "") for ln in lines):
            time.sleep(0.2)
        if not any('"id":1' in ln.replace(" ", "") for ln in lines):
            return "no answer in %d s (slow start or low RAM; owner: /mcp -> Reconnect)" % timeout
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        done.wait(timeout)
        for ln in lines:
            if '"id":2' in ln.replace(" ", ""):
                try:
                    return "answers (%d tools)" % len(json.loads(ln).get("result", {}).get("tools", []))
                except Exception:
                    return "answers"
        return "initialized, tools/list timed out"
    except Exception as e:
        return "handshake error (%s)" % type(e).__name__
    finally:
        try:
            p.kill()
        except Exception:
            pass


def run(cmd, timeout=120, cwd=None):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd or ROOT)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as e:
        return -1, type(e).__name__


# ---------------------------------------------------------------- main

def main():
    args = set(sys.argv[1:])
    live, hook, as_json = "--live" in args, "--hook" in args, "--json" in args
    man = load(MANIFEST)
    if not man:
        print("BWK connectors check: manifest missing or unreadable: " + MANIFEST)
        return 0 if hook else 2
    cj = load(CLAUDE_JSON) or {}
    creds = load(CREDS) or {}
    settings = load(SETTINGS) or {}
    pe = project_entry(cj)
    mcpjson = load(os.path.join(ROOT, ".mcp.json")) or {}
    scopes = {"user": cj.get("mcpServers") or {}, "local": pe.get("mcpServers") or {}, "project": mcpjson.get("mcpServers") or {}}
    pkgs = unity_packages()
    rows, owner, lead, info = [], [], [], []
    worst = 0

    # 1 MCP servers
    for s in man.get("mcp_servers", []):
        name, want = s["name"], s["scope"]
        where = [sc for sc in PRECEDENCE if name in scopes[sc]]
        status, note = "OK", ""
        if not where:
            status, worst = "MISSING", max(worst, 2)
            note = "not configured -> lead: uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py --apply"
            lead.append("restore missing MCP entry '%s' (uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py --apply)" % name)
        else:
            active = scopes[where[0]][name]
            if endpoint(active) != endpoint(s["config"]):
                status, worst = "DIFFERS", max(worst, 1)
                note = "configured endpoint differs from the manifest (left unchanged; check which one is right)"
            elif where[0] != want:
                note = "configured in %s scope (manifest: %s) - works the same" % (where[0], want)
            if len(where) > 1:
                note += (" | " if note else "") + "also in %s scope (shadowed, precedence local > project > user)" % ", ".join(where[1:])
        auth = s.get("auth", "none")
        if auth.startswith("oauth") and where:
            si = signed_in(creds, name)
            if si:
                auth = "signed in"
            else:
                auth = "SIGN-IN NEEDED"
                worst = max(worst, 1)
                owner.append("sign in to %s once: type /mcp -> %s -> Authenticate (official %s page; machine-level, then it works on every account)"
                             % (name, name, name))
        for req in s.get("requires", []):
            ok, what = check_req(req, pkgs)
            if not ok:
                status, worst = ("PREREQ MISSING" if status == "OK" else status), max(worst, 1)
                note += (" | " if note else "") + "missing: " + what
        rows.append(("mcp", name, where[0] if where else "-", status, auth, note))

    # duplicate endpoints under different names (would show the same tools twice)
    seen = {}
    for sc in PRECEDENCE:
        for n, cfg in scopes[sc].items():
            seen.setdefault(endpoint(cfg), []).append("%s (%s)" % (n, sc))
    dups = [v for v in seen.values() if len({x.split(" (")[0] for x in v}) > 1]
    for d in dups:
        worst = max(worst, 1)
        info.append("DUPLICATE endpoint under different names: " + ", ".join(d))
    extra = sorted({n for sc in scopes.values() for n in sc} - {s["name"] for s in man.get("mcp_servers", [])}
                   - {s["name"] for s in man.get("optional_servers", [])})
    if extra:
        info.append("configured but not in the manifest (left as is): " + ", ".join(extra))
    for s in man.get("optional_servers", []):
        if any(s["name"] in sc for sc in scopes.values()):
            si = signed_in(creds, s["name"])
            rows.append(("mcp-optional", s["name"], "user", "OK", "signed in" if si else "SIGN-IN NEEDED", ""))

    # 2 plugins
    inst = ((load(os.path.join(HOME, ".claude", "plugins", "installed_plugins.json")) or {}).get("plugins")) or {}
    enabled = settings.get("enabledPlugins") or {}
    for p in man.get("user_plugins", []):
        pid = p["id"]
        ok = pid in inst and enabled.get(pid, False) is not False
        if not ok:
            worst = max(worst, 1)
        auth = ""
        if pid.startswith("worldlabs"):
            si = signed_in(creds, "plugin:worldlabs:worldlabs")
            auth = "Atlas MCP signed in" if si else "Atlas MCP not signed in (only needed for World Labs work)"
        rows.append(("plugin", pid, "user", "OK" if ok else ("NOT INSTALLED" if pid not in inst else "DISABLED"), auth, ""))

    # 3 desktop extensions
    ext = {}
    for f in glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Claude-Data", "*", "extensions-installations.json")):
        ext.update(((load(f) or {}).get("extensions")) or {})
    for e in man.get("desktop_extensions", []):
        ok = e["id"] in ext
        miss = [w for r in e.get("requires", []) for ok2, w in [check_req(r, pkgs)] if not ok2]
        st = "OK" if ok and not miss else ("NOT INSTALLED" if not ok else "PREREQ MISSING")
        if st != "OK":
            worst = max(worst, 1)
        rows.append(("desktop-ext", e["name"], "app", st, "", "; ".join("missing: " + m for m in miss)))

    # 4 Unity packages (UModeler X, Pipeline, Aura bridge)
    for pid, what in (man.get("unity_packages") or {}).items():
        ok = pid in pkgs
        if not ok:
            worst = max(worst, 1)
        rows.append(("unity-pkg", pid, "project", "OK" if ok else "MISSING", "", what.split(";")[0]))
    for req in man.get("unity_package_files", []):
        ok, what = check_req(req, pkgs)
        if not ok:
            worst = max(worst, 1)
        rows.append(("file", os.path.basename(what), "project", "OK" if ok else "MISSING", "", what))

    # 5 skills + agents
    sk = man.get("skills") or {}
    bases = {"project": os.path.join(ROOT, ".claude", "skills"), "agents_dir": os.path.join(ROOT, ".agents", "skills"),
             "user": os.path.join(HOME, ".claude", "skills")}
    for kind, names in sk.items():
        missing = [n for n in names if not os.path.isfile(os.path.join(bases[kind], n, "SKILL.md"))]
        if missing:
            worst = max(worst, 1)
        refs = {r.replace("\\", "/").split("/")[2] for r in man.get("reference_folders", []) if r.count("/") >= 3}
        new = sorted(set(os.listdir(bases[kind])) - set(names) - (refs if kind == "project" else set())) if os.path.isdir(bases[kind]) else []
        rows.append(("skills", kind, kind, "OK" if not missing else "MISSING %d" % len(missing),
                     "%d/%d" % (len(names) - len(missing), len(names)),
                     ("missing: " + ", ".join(missing) if missing else "") + (" | extra (fine): " + ", ".join(new) if new else "")))
    for req in man.get("reference_folders", []):
        ok, what = check_req(req, pkgs)
        if not ok:
            worst = max(worst, 1)
        rows.append(("reference", what, "project", "OK" if ok else "MISSING", "", "reference pack (no SKILL.md by design)"))
    ag = [a for a in man.get("project_agents", []) if not os.path.isfile(os.path.join(ROOT, ".claude", "agents", a + ".md"))]
    rows.append(("agents", "project agents", "project", "OK" if not ag else "MISSING %d" % len(ag),
                 "%d/%d" % (len(man.get("project_agents", [])) - len(ag), len(man.get("project_agents", []))), ", ".join(ag)))

    # 6 local tools
    for t in man.get("local_tools", []):
        ok, what = check_req(t["check"], pkgs)
        if not ok:
            worst = max(worst, 1)
        rows.append(("tool", t["name"], "pc", "OK" if ok else "MISSING", "", "" if ok else what))

    # 6b Python libraries the QC uses through uv (OpenCV, scikit-image, ...): present in the local uv cache = no download needed
    libs = man.get("python_libs_via_uv") or []
    if libs:
        cache = os.path.join(os.environ.get("LOCALAPPDATA", ""), "uv", "cache")
        have = set()
        for d in glob.glob(os.path.join(cache, "wheels-v*", "pypi")):
            have |= {n.lower() for n in os.listdir(d)}
        miss = [n for n in libs if n.lower() not in have]
        rows.append(("tool", "Python libs via uv cache", "pc", "OK" if not miss else "NOT CACHED",
                     "%d/%d" % (len(libs) - len(miss), len(libs)),
                     ("not cached (the next QC run downloads them): " + ", ".join(miss)) if miss else ", ".join(libs)))
        if miss:
            worst = max(worst, 1)

    # 7 settings + GitHub
    want_env = man.get("user_settings_env") or {}
    have_env = settings.get("env") or {}
    for k, v in want_env.items():
        ok = str(have_env.get(k, "")) != ""
        if not ok:
            lead.append("set %s in ~/.claude/settings.json env (uv run --quiet --python 3.12 python -I Tools/connectors/restore_connectors.py --apply)" % k)
            worst = max(worst, 1)
        rows.append(("setting", "env " + k, "user", "OK" if ok else "MISSING", str(have_env.get(k, "")), "MCP server start-up timeout (ms)"))
    gh = man.get("github") or {}
    remote = git("remote", "get-url", "origin")
    helper = git("config", "--get", "credential.helper")
    pushed, failed = last_push()
    gst = "OK" if norm(remote) == norm(gh.get("remote")) and helper else "CHECK"
    note = ("last push: " + pushed.split(" pushed")[0] if pushed else "no push found in Logs/autosave.log")
    if failed and (not pushed or failed[:19] > pushed[:19]):
        gst, note = "CHECK", note + " | newer push problem: " + failed[:120]
    if gst != "OK":
        worst = max(worst, 1)
    rows.append(("github", "origin + credential manager", "pc", gst, "", note))

    # 8 processes (information only; nothing is started)
    procs = set() if hook else running_processes()
    if not hook:
        info.append("running now: Unity Editor %s, AuraForUnity %s, Blender %s (the aura-unity bridge needs the Editor open with "
                    "MCP For Unity -> Start Session; the 'blender' server needs the Blender window with its add-on)"
                    % ("yes" if "EDITOR" in procs else "no", "yes" if "AURA" in procs else "no", "yes" if "BLENDER" in procs else "no"))
        info.append("account-level (differ per Claude account, not stored on this PC): claude.ai connectors and account plugins; "
                    "in a desktop session check them with the session_connectors_status tool")

    # 9 live checks
    live_rows = []
    if live:
        unity = man["mcp_servers"][0]["config"]["command"]
        rc, out = run([unity, "--version"], 60)
        live_rows.append(("Unity CLI version", out.splitlines()[0] if out else "rc %d" % rc))
        rc, out = run([unity, "status", "--format", "tsv", "--no-header"], 60)
        live_rows.append(("Unity CLI status (open editors)", out.replace("\t", " ")[:160] or "no editor open"))
        for s in man.get("mcp_servers", []):
            cfg = s["config"]
            if cfg.get("type") == "http":
                live_rows.append((s["name"] + " endpoint", http_probe(cfg["url"])))
        for s in man.get("mcp_servers", []):
            cfg = s["config"]
            if cfg.get("type") == "stdio":
                live_rows.append((s["name"] + " MCP handshake", stdio_handshake(cfg)))
        uv = os.path.join(HOME, "DevTools", "uv", "uv.exe")
        rc, out = run([uv, "run", "--offline", "--quiet", "--python", "3.12", "--with", "numpy", "--with", "pillow", "--with",
                       "scikit-image", "--with", "opencv-python-headless", "python", "-I", "-c",
                       "import cv2, skimage; print('OpenCV', cv2.__version__, 'scikit-image', skimage.__version__)"], 240)
        live_rows.append(("OpenCV + scikit-image (uv, offline)", out.splitlines()[-1] if rc == 0 and out else "not cached offline (next QC run downloads it): " + out[-120:]))
        node = os.path.join(HOME, "DevTools", "node-v26.13.1-win-x64", "node.exe")
        pm = "file:///" + os.path.join(ROOT, "Tools", "qc", "node_modules", "pixelmatch", "index.js").replace("\\", "/")
        rc, out = run([node, "--input-type=module", "-e", "import pm from '%s'; console.log(typeof pm === 'function' ? 'Pixelmatch import OK' : 'unexpected export')" % pm], 60)
        live_rows.append(("Pixelmatch (node)", out[-160:] if out else "rc %d" % rc))

    # ---------------------------------------------------------------- output
    stamp = time.strftime("%Y-%m-%d %H:%M")
    n_mcp = sum(1 for r in rows if r[0] == "mcp")
    n_ok = sum(1 for r in rows if r[0] == "mcp" and r[3] == "OK")
    n_si = sum(1 for r in rows if r[0] == "mcp" and r[4] == "signed in")
    n_oauth = sum(1 for r in rows if r[0] == "mcp" and r[4] in ("signed in", "SIGN-IN NEEDED"))
    problems = [r for r in rows if r[3] != "OK"]
    head = ("BWK connectors check %s (Tools/connectors/verify_connectors.sh; light, nothing started or installed): "
            "%d/%d MCP servers configured on this PC, %d/%d sign-ins present; %d other problems."
            % (stamp, n_ok, n_mcp, n_si, n_oauth, len([r for r in problems if r[0] != "mcp"])))
    short = [head]
    for r in problems:
        short.append("- %s %s: %s %s" % (r[0], r[1], r[3], ("(" + r[5] + ")") if r[5] else ""))
    for a in owner:
        short.append("- OWNER ACTION: " + a)
    for a in lead:
        short.append("- LEAD ACTION: " + a)
    for d in [i for i in info if i.startswith("DUPLICATE")]:
        short.append("- " + d)
    short.append("Connectors persist across Claude accounts on this PC: never reinstall or re-add them; only the owner signs in (/mcp). "
                 "Full check: bash Tools/connectors/verify_connectors.sh --live (only while no Unity / Blender job runs).")

    full = ["# BWK connector status %s" % stamp, "", head, "",
            "| kind | name | scope | status | auth / count | note |", "|---|---|---|---|---|---|"]
    full += ["| %s | %s | %s | %s | %s | %s |" % r for r in rows]
    if live_rows:
        full += ["", "## Live checks", ""] + ["- %s: %s" % lr for lr in live_rows]
    full += ["", "## Owner actions (sign-ins only, official provider pages)", ""] + (["- " + a for a in owner] or ["- none"])
    full += ["", "## Lead actions", ""] + (["- " + a for a in lead] or ["- none"])
    full += ["", "## Information", ""] + (["- " + i for i in info] or ["- none"])
    try:
        os.makedirs(OUTDIR, exist_ok=True)
        for fn, text in (("CONNECTORS_STATUS.md", "\n".join(full) + "\n"), ("STATUS_SHORT.md", "\n".join(short) + "\n"),
                         ("status.json", json.dumps({"generated": stamp, "rows": rows, "live": live_rows, "owner_actions": owner,
                                                     "lead_actions": lead, "info": info, "exit": worst}, indent=1))):
            tmp = os.path.join(OUTDIR, fn + ".tmp%d" % os.getpid())
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(text)
            os.replace(tmp, os.path.join(OUTDIR, fn))
    except Exception:
        pass

    if as_json:
        print(json.dumps({"rows": rows, "live": live_rows, "owner_actions": owner, "lead_actions": lead, "info": info}, indent=1))
    elif hook:
        print("\n".join(short[:14]))
    else:
        print("\n".join(full))
    return 0 if hook else worst


if __name__ == "__main__":
    sys.exit(main())
