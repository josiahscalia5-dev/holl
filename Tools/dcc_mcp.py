"""Minimal stdlib client for a DCC-MCP server (dcc-mcp-blender, MCP 2025-03-26 Streamable HTTP) - lead 63f14c83 2026-11-29 (owner 21:15:
DCC MCP Blender = primary tool for mesh repair / UV / bake / render). Run with Blender's bundled Python:

  PY=C:/Users/josia/Blender/blender-5.3.0-windows-x64/5.3/python/bin/python.exe
  $PY -I Tools/dcc_mcp.py URL tools [filter]            -> tool names (+ first line of each description)
  $PY -I Tools/dcc_mcp.py URL describe TOOL              -> the tool's input schema
  $PY -I Tools/dcc_mcp.py URL call TOOL '{"k": "v"}'     -> calls the tool, prints the result text / JSON
  $PY -I Tools/dcc_mcp.py URL call TOOL @args.json       -> arguments from a file

URL = the MCP_URL printed by the headless bootstrap (blender --background --python <ext>/blender_bootstrap.py), e.g. http://127.0.0.1:58990/mcp.
The session id is cached in Captures/tools_2115/dcc_session.json per URL.
"""
import json
import os
import sys
import urllib.request

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Captures", "tools_2115", "dcc_session.json")
_id = [0]


def _post(url, payload, sid=None, timeout=900):
    _id[0] += 1
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    if sid:
        req.add_header("Mcp-Session-Id", sid)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read().decode("utf-8", "replace")
        new_sid = r.headers.get("Mcp-Session-Id") or sid
    msgs = []
    if body.lstrip().startswith("{") or body.lstrip().startswith("["):
        msgs.append(json.loads(body))
    else:  # SSE: collect every data: line
        for line in body.splitlines():
            if line.startswith("data:"):
                chunk = line[5:].strip()
                if chunk:
                    try:
                        msgs.append(json.loads(chunk))
                    except ValueError:
                        pass
    return msgs, new_sid


def session(url):
    cache = {}
    if os.path.exists(CACHE):
        try:
            cache = json.load(open(CACHE))
        except ValueError:
            cache = {}
    sid = cache.get(url)
    if sid:
        return sid
    msgs, sid = _post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
        "protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "bwk-lead", "version": "1.0"}}})
    _post(url, {"jsonrpc": "2.0", "method": "notifications/initialized"}, sid)
    cache[url] = sid
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(cache, open(CACHE, "w"))
    return sid


def rpc(url, method, params):
    sid = session(url)
    msgs, _ = _post(url, {"jsonrpc": "2.0", "id": 2, "method": method, "params": params}, sid)
    for m in msgs:
        if "result" in m or "error" in m:
            return m
    return {"raw": msgs}


def all_tools(url):
    tools, cursor = [], None
    for _ in range(50):  # follow MCP pagination (nextCursor)
        res = rpc(url, "tools/list", {"cursor": cursor} if cursor else {})
        r = res.get("result", {})
        tools += r.get("tools", [])
        cursor = r.get("nextCursor")
        if not cursor:
            break
    return tools


def main():
    url, cmd = sys.argv[1], sys.argv[2]
    if cmd == "tools":
        flt = sys.argv[3].lower() if len(sys.argv) > 3 else ""
        tools = all_tools(url)
        for t in tools:
            d = (t.get("description") or "").strip().splitlines()
            line = t["name"] + "  -  " + (d[0][:110] if d else "")
            if flt in line.lower():
                print(line)
        print(len(tools), "tools")
    elif cmd == "describe":
        for t in all_tools(url):
            if t["name"] == sys.argv[3]:
                print(json.dumps(t, indent=1)[:6000])
    elif cmd == "call":
        a = sys.argv[4] if len(sys.argv) > 4 else "{}"
        args = json.load(open(a[1:])) if a.startswith("@") else json.loads(a)
        res = rpc(url, "tools/call", {"name": sys.argv[3], "arguments": args})
        if "result" in res:
            for c in res["result"].get("content", []):
                print(c.get("text", json.dumps(c))[:20000])
            if res["result"].get("isError"):
                sys.exit(2)
        else:
            print(json.dumps(res)[:20000])
            sys.exit(2)


if __name__ == "__main__":
    main()
