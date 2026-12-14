#!/usr/bin/env python3
"""
Froject Site Admin: a small LAN panel on the Pi to update, preview and deploy
the static site. Standard library only. See README.md in this folder.

Safety rules:
- Git: only fetch / status / merge --ff-only / rev-list / log / diff. Never
  reset, clean, checkout or force. Pull refuses if tracked files changed.
- One job at a time between Update and Preview/Deploy (npm ci must not run
  under a live preview or build).
- npm ci uses --no-bin-links: the T7 is exFAT and cannot hold symlinks.
- If an install fails, a marker file blocks Preview/Deploy until a
  reinstall succeeds (survives restarts of this service).
"""
import http.server
import json
import os
import signal
import subprocess
import threading
import time
from datetime import datetime

PORT = int(os.environ.get("ADMIN_PORT", "8090"))
SITE_DIR = os.environ.get("SITE_DIR", "/media/pi/T7/froject-site")
PREVIEW_URL = os.environ.get("PREVIEW_URL", "http://192.168.8.200:4321")
REMOTE, BRANCH = "origin", "main"
UPSTREAM = f"{REMOTE}/{BRANCH}"
LOG_MAX = 500
FETCH_MIN_INTERVAL = 60      # seconds between automatic GitHub checks
LOCAL_REFRESH_INTERVAL = 15  # seconds between local git status refreshes
DEPS_BROKEN_MARKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".deps-broken")

state = {
    "preview": {"proc": None, "log": [], "running": False},
    "deploy": {"proc": None, "log": [], "running": False},
    "update": {"proc": None, "log": [], "running": False},
}
git_info = {
    "head": None, "subject": None, "when": None,
    "behind": None, "ahead": None, "dirty": [],
    "last_fetch": None, "fetch_error": None, "error": None,
}
lock = threading.Lock()      # guards state + git_info
git_lock = threading.Lock()  # serialises git commands


# ---------- helpers ----------

def append_log(name, line):
    with lock:
        state[name]["log"].append(f"[{datetime.now().strftime('%H:%M:%S')}] {line}")
        if len(state[name]["log"]) > LOG_MAX:
            state[name]["log"] = state[name]["log"][-LOG_MAX:]


def git(*args, timeout=30):
    """Run a quick git command in SITE_DIR; return (code, stdout)."""
    try:
        r = subprocess.run(["git", "-C", SITE_DIR, *args], capture_output=True,
                           text=True, timeout=timeout)
        return r.returncode, (r.stdout if r.returncode == 0 else r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def deps_broken():
    return os.path.exists(DEPS_BROKEN_MARKER)


def refresh_local_git():
    """Update git_info from the local repo (no network)."""
    code, out = git("log", "-1", "--format=%h%x1f%s%x1f%cr")
    info = {}
    if code != 0:
        info["error"] = out
    else:
        info["error"] = None
        info["head"], info["subject"], info["when"] = out.split("\x1f")
        _, dirty = git("status", "--porcelain", "--untracked-files=no")
        info["dirty"] = [l for l in dirty.splitlines() if l.strip()]
        code_b, behind = git("rev-list", "--count", f"HEAD..{UPSTREAM}")
        code_a, ahead = git("rev-list", "--count", f"{UPSTREAM}..HEAD")
        info["behind"] = int(behind) if code_b == 0 else None
        info["ahead"] = int(ahead) if code_a == 0 else None
    with lock:
        git_info.update(info)


def fetch_and_refresh():
    with git_lock:
        code, out = git("fetch", "--quiet", REMOTE, timeout=60)
        with lock:
            git_info["last_fetch"] = time.time()
            git_info["fetch_error"] = None if code == 0 else (out or "git fetch failed")
        refresh_local_git()


def background_refresher():
    while True:
        time.sleep(LOCAL_REFRESH_INTERVAL)
        if git_lock.acquire(blocking=False):
            try:
                refresh_local_git()
            finally:
                git_lock.release()


def conflict_for(name):
    """Return a reason why job `name` can't start now, or None."""
    with lock:
        running = {n for n, s in state.items() if s["running"]}
    if name in running:
        return f"{name.title()} is already running"
    if name == "update" and running & {"preview", "deploy"}:
        return "Stop Preview and wait for Deploy to finish before updating"
    if name in ("preview", "deploy") and "update" in running:
        return "Wait for the update to finish"
    if name in ("preview", "deploy") and deps_broken():
        return "Dependencies are broken: use Reinstall dependencies first"
    return None


# ---------- long-running commands (preview / deploy) ----------

def stream_output(name, proc):
    for line in iter(proc.stdout.readline, ""):
        append_log(name, line.rstrip())
    proc.wait()
    append_log(name, f"--- Exited with code {proc.returncode} ---")
    with lock:
        state[name]["running"] = False
        state[name]["proc"] = None


def run_cmd(name, cmd):
    reason = conflict_for(name)
    if reason:
        return {"ok": False, "msg": reason}
    with lock:
        state[name]["log"] = []
        state[name]["running"] = True
    append_log(name, f"Starting {name}...")
    try:
        proc = subprocess.Popen(
            cmd, cwd=SITE_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1, preexec_fn=os.setsid
        )
    except OSError as e:
        append_log(name, f"Failed to start: {e}")
        with lock:
            state[name]["running"] = False
        return {"ok": False, "msg": str(e)}
    with lock:
        state[name]["proc"] = proc
    threading.Thread(target=stream_output, args=(name, proc), daemon=True).start()
    return {"ok": True, "msg": f"{name.title()} starting..."}


def stop_cmd(name):
    with lock:
        proc = state[name]["proc"]
        if not proc:
            return {"ok": False, "msg": f"{name.title()} not running"}
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except ProcessLookupError:
        pass
    append_log(name, f"Stopping {name}...")
    return {"ok": True, "msg": "Stopping..."}


def start_preview():
    return run_cmd("preview", ["node", "node_modules/astro/astro.js", "dev", "--host"])


def stop_preview():
    return stop_cmd("preview")


def start_deploy():
    return run_cmd("deploy", ["bash", os.path.join(SITE_DIR, "publish.sh")])


# ---------- update job (pull / reinstall) ----------

def sh(name, cmd, timeout=None):
    """Run cmd in SITE_DIR, streaming output to the log. Returns exit code."""
    append_log(name, "$ " + " ".join(cmd))
    try:
        proc = subprocess.Popen(cmd, cwd=SITE_DIR, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
    except OSError as e:
        append_log(name, f"Failed to start: {e}")
        return 1
    for line in iter(proc.stdout.readline, ""):
        append_log(name, "  " + line.rstrip())
    return proc.wait(timeout=timeout)


def install_deps(name):
    # npm ci deletes node_modules first, so mark broken until it succeeds.
    open(DEPS_BROKEN_MARKER, "w").close()
    code = sh(name, ["npm", "ci", "--no-bin-links", "--no-audit", "--no-fund"])
    if code == 0:
        os.remove(DEPS_BROKEN_MARKER)
        append_log(name, "Dependencies installed.")
        return True
    append_log(name, "ERROR: dependency install failed. Preview and Deploy are blocked "
                     "until 'Reinstall dependencies' succeeds.")
    return False


def pull_job(name):
    with git_lock:
        code, old = git("rev-parse", "HEAD")
        if code != 0:
            append_log(name, f"ERROR: not a git repository? {old}")
            return False
        append_log(name, f"Current commit: {old[:7]}")

        if sh(name, ["git", "fetch", REMOTE]) != 0:
            append_log(name, "ERROR: could not fetch from GitHub. Nothing changed.")
            return False
        with lock:
            git_info["last_fetch"] = time.time()
            git_info["fetch_error"] = None

        _, dirty = git("status", "--porcelain", "--untracked-files=no")
        dirty = [l for l in dirty.splitlines() if l.strip()]
        if dirty:
            append_log(name, "REFUSING to pull: these tracked files have local changes:")
            for l in dirty:
                append_log(name, "  " + l)
            append_log(name, "Commit them, or decide deliberately to discard them. Nothing changed.")
            refresh_local_git()
            return False

        _, behind = git("rev-list", "--count", f"HEAD..{UPSTREAM}")
        if behind == "0":
            append_log(name, "Already up to date with GitHub.")
            if deps_broken():
                append_log(name, "Note: dependencies are still marked broken; use Reinstall dependencies.")
            refresh_local_git()
            return True

        if sh(name, ["git", "merge", "--ff-only", UPSTREAM]) != 0:
            append_log(name, "ERROR: fast-forward failed (has the Pi got its own commits?). Nothing changed.")
            refresh_local_git()
            return False

        _, new = git("rev-parse", "HEAD")
        _, commits = git("log", "--oneline", f"{old}..{new}")
        append_log(name, f"Updated {old[:7]} -> {new[:7]}:")
        for l in commits.splitlines():
            append_log(name, "  " + l)
        append_log(name, f"(Previous commit was {old[:7]}, if a rollback is ever needed.)")
        _, changed = git("diff", "--name-only", old, new, "--", "package.json", "package-lock.json")
        refresh_local_git()

    if changed.strip():
        append_log(name, "Dependencies changed: installing...")
        return install_deps(name)
    return True


def run_job(name, label, fn):
    reason = conflict_for(name)
    if reason:
        return {"ok": False, "msg": reason}
    with lock:
        state[name]["log"] = []
        state[name]["running"] = True
    append_log(name, f"{label}...")

    def runner():
        ok = False
        try:
            ok = fn(name)
        except Exception as e:  # never leave the job stuck as "running"
            append_log(name, f"ERROR: {e}")
        append_log(name, f"--- {'Done' if ok else 'Failed'} ---")
        with lock:
            state[name]["running"] = False

    threading.Thread(target=runner, daemon=True).start()
    return {"ok": True, "msg": f"{label}..."}


def start_pull():
    return run_job("update", "Pulling latest from GitHub", pull_job)


def start_reinstall():
    return run_job("update", "Reinstalling dependencies", install_deps)


def check_github(force=False):
    with lock:
        last = git_info["last_fetch"]
    if not force and last and time.time() - last < FETCH_MIN_INTERVAL:
        return {"ok": True, "msg": "Checked recently"}
    threading.Thread(target=fetch_and_refresh, daemon=True).start()
    return {"ok": True, "msg": "Checking GitHub..."}


# ---------- web ----------

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Froject Admin</title>
<style>
  * { box-sizing: border-box; margin: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0f1115; color: #e0e0e0; padding: 1.5rem; }
  h1 { font-size: 1.4rem; margin-bottom: 1.5rem; color: #fff; }
  .panel { background: #1a1d23; border-radius: 8px; padding: 1.2rem; margin-bottom: 1.2rem; border: 1px solid #2a2d35; }
  .panel h2 { font-size: 1rem; margin-bottom: 0.8rem; color: #ccc; }
  .btns { display: flex; gap: 0.5rem; margin-bottom: 0.8rem; flex-wrap: wrap; }
  button { padding: 0.5rem 1.2rem; border: none; border-radius: 5px; font-size: 0.9rem; font-weight: 600; cursor: pointer; transition: opacity 0.15s; }
  button:hover { opacity: 0.85; }
  button:disabled { opacity: 0.4; cursor: not-allowed; }
  .btn-green { background: #2ea043; color: #fff; }
  .btn-red { background: #d73a49; color: #fff; }
  .btn-blue { background: #1f6feb; color: #fff; }
  .btn-grey { background: #444; color: #fff; }
  .status { font-size: 0.8rem; margin-bottom: 0.6rem; }
  .status .dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 5px; }
  .dot-on { background: #2ea043; }
  .dot-off { background: #666; }
  .dot-run { background: #d29922; }
  .warn { color: #d29922; font-size: 0.85rem; margin-bottom: 0.6rem; }
  .bad { color: #f85149; font-size: 0.85rem; margin-bottom: 0.6rem; }
  .info { font-size: 0.85rem; margin-bottom: 0.4rem; color: #b0b0b0; }
  code { color: #e0e0e0; }
  pre { background: #0d1117; border: 1px solid #21262d; border-radius: 6px; padding: 0.8rem; font-size: 0.8rem; line-height: 1.5; max-height: 300px; overflow-y: auto; white-space: pre-wrap; word-break: break-all; color: #b0b0b0; }
</style>
</head>
<body>
<h1>Froject Site Admin</h1>

<div class="panel">
  <h2>Update from GitHub</h2>
  <div class="info" id="git-head">Loading...</div>
  <div class="status" id="git-sync"></div>
  <div class="bad" id="deps-warn" style="display:none">Dependencies are broken: Preview and Deploy are blocked until a reinstall succeeds.</div>
  <div class="btns">
    <button class="btn-blue" id="btn-pull" onclick="action('start_pull')">Pull latest</button>
    <button class="btn-grey" onclick="action('check_github')">Check</button>
    <button class="btn-grey" onclick="action('start_reinstall')">Reinstall dependencies</button>
    <button class="btn-grey" onclick="clearLog('update')">Clear Log</button>
  </div>
  <pre id="update-log"></pre>
</div>

<div class="panel">
  <h2>Preview</h2>
  <div class="status" id="preview-status"><span class="dot dot-off"></span>Stopped</div>
  <div class="btns">
    <button class="btn-green" onclick="action('start_preview')">Start Preview</button>
    <button class="btn-red" onclick="action('stop_preview')">Stop Preview</button>
    <a href="__PREVIEW_URL__" target="_blank"><button class="btn-grey" type="button">Open Preview</button></a>
    <button class="btn-grey" onclick="clearLog('preview')">Clear Log</button>
  </div>
  <pre id="preview-log"></pre>
</div>

<div class="panel">
  <h2>Deploy to Netlify</h2>
  <div class="warn" id="deploy-warn" style="display:none"></div>
  <div class="status" id="deploy-status"><span class="dot dot-off"></span>Idle</div>
  <div class="btns">
    <button class="btn-blue" onclick="action('start_deploy')">Deploy Now</button>
    <button class="btn-grey" onclick="clearLog('deploy')">Clear Log</button>
  </div>
  <pre id="deploy-log"></pre>
</div>

<script>
function action(name) {
  fetch('/api/' + name, {method: 'POST'}).then(r => r.json()).then(d => {
    if (!d.ok) alert(d.msg);
  });
}
function clearLog(name) {
  document.getElementById(name + '-log').textContent = '';
  fetch('/api/clear/' + name, {method: 'POST'});
}
function esc(s) { return String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }
function ago(t) {
  if (!t) return 'never';
  var s = Math.round(Date.now() / 1000 - t);
  return s < 60 ? s + 's ago' : Math.round(s / 60) + 'm ago';
}
function renderGit(g, depsBroken) {
  var head = document.getElementById('git-head');
  head.innerHTML = g.error ? '<span class="bad">' + esc(g.error) + '</span>'
    : 'On <code>' + esc(g.head) + '</code> ' + esc(g.subject) + ' <span style="color:#777">(' + esc(g.when) + ')</span>';
  var sync = document.getElementById('git-sync'), msg, dot;
  if (g.fetch_error) { dot = 'dot-off'; msg = 'Could not reach GitHub: ' + esc(g.fetch_error); }
  else if (g.behind === null) { dot = 'dot-off'; msg = 'Not checked yet'; }
  else if (g.behind > 0) { dot = 'dot-run'; msg = g.behind + ' commit' + (g.behind > 1 ? 's' : '') + ' behind GitHub'; }
  else { dot = 'dot-on'; msg = 'Up to date with GitHub'; }
  if (g.ahead > 0) msg += ' · ' + g.ahead + ' local commit(s) not on GitHub';
  if (g.dirty && g.dirty.length) msg += ' · ' + g.dirty.length + ' file(s) changed locally: pull is blocked';
  sync.innerHTML = '<span class="dot ' + dot + '"></span>' + msg + ' <span style="color:#777">· checked ' + ago(g.last_fetch) + '</span>';
  document.getElementById('deps-warn').style.display = depsBroken ? '' : 'none';
  var w = document.getElementById('deploy-warn');
  if (g.behind > 0) { w.style.display = ''; w.textContent = '⚠ The Pi is ' + g.behind + ' commit(s) behind GitHub: pull first to deploy the latest code.'; }
  else { w.style.display = 'none'; }
}
function poll() {
  fetch('/api/status').then(r => r.json()).then(d => {
    ['update', 'preview', 'deploy'].forEach(name => {
      var el = document.getElementById(name + '-log');
      el.textContent = d[name].log.join('\\n');
      el.scrollTop = el.scrollHeight;
    });
    ['preview', 'deploy'].forEach(name => {
      var s = document.getElementById(name + '-status');
      if (d[name].running) {
        s.innerHTML = '<span class="dot ' + (name === 'deploy' ? 'dot-run' : 'dot-on') + '"></span>' + (name === 'preview' ? 'Running' : 'Deploying...');
      } else {
        s.innerHTML = '<span class="dot dot-off"></span>' + (name === 'preview' ? 'Stopped' : 'Idle');
      }
    });
    renderGit(d.git, d.deps_broken);
    document.getElementById('btn-pull').disabled = d.update.running;
  }).catch(() => {});
}
action('check_github');
setInterval(poll, 1000);
poll();
</script>
</body>
</html>""".replace("__PREVIEW_URL__", PREVIEW_URL)


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        if self.path == "/api/status":
            with lock:
                data = {n: {"log": list(s["log"]), "running": s["running"]} for n, s in state.items()}
                data["git"] = dict(git_info)
            data["deps_broken"] = deps_broken()
            self.json_response(data)
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(HTML.encode())

    def do_POST(self):
        actions = {
            "/api/start_preview": start_preview,
            "/api/stop_preview": stop_preview,
            "/api/start_deploy": start_deploy,
            "/api/start_pull": start_pull,
            "/api/start_reinstall": start_reinstall,
            "/api/check_github": check_github,
        }
        if self.path.startswith("/api/clear/"):
            name = self.path.split("/")[-1]
            if name in state:
                with lock:
                    state[name]["log"] = []
            self.json_response({"ok": True})
        elif self.path in actions:
            self.json_response(actions[self.path]())
        else:
            self.send_error(404)

    def json_response(self, data):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())


if __name__ == "__main__":
    refresh_local_git()
    threading.Thread(target=background_refresher, daemon=True).start()
    print(f"Froject Admin running on http://0.0.0.0:{PORT} (site: {SITE_DIR})")
    srv = http.server.HTTPServer(("0.0.0.0", PORT), Handler)
    srv.serve_forever()
