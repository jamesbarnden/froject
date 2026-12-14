#!/usr/bin/env python3
import http.server
import json
import subprocess
import threading
import os
import signal
from datetime import datetime

PORT = 8090
SITE_DIR = "/media/pi/T7/froject-site"
LOG_MAX = 500

state = {
    "preview": {"proc": None, "log": [], "running": False},
    "deploy": {"proc": None, "log": [], "running": False},
}
lock = threading.Lock()

def append_log(name, line):
    with lock:
        state[name]["log"].append(f"[{datetime.now().strftime('%H:%M:%S')}] {line}")
        if len(state[name]["log"]) > LOG_MAX:
            state[name]["log"] = state[name]["log"][-LOG_MAX:]

def stream_output(name, proc):
    for line in iter(proc.stdout.readline, ""):
        append_log(name, line.rstrip())
    proc.wait()
    append_log(name, f"--- Exited with code {proc.returncode} ---")
    with lock:
        state[name]["running"] = False
        state[name]["proc"] = None

def run_cmd(name, cmd):
    with lock:
        if state[name]["running"]:
            return {"ok": False, "msg": f"{name.title()} already running"}
        state[name]["log"] = []
        state[name]["running"] = True
    append_log(name, f"Starting {name}...")
    proc = subprocess.Popen(
        cmd, cwd=SITE_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1, preexec_fn=os.setsid
    )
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
  pre { background: #0d1117; border: 1px solid #21262d; border-radius: 6px; padding: 0.8rem; font-size: 0.8rem; line-height: 1.5; max-height: 300px; overflow-y: auto; white-space: pre-wrap; word-break: break-all; color: #b0b0b0; }
</style>
</head>
<body>
<h1>Froject Site Admin</h1>

<div class="panel">
  <h2>Preview</h2>
  <div class="status" id="preview-status"><span class="dot dot-off"></span>Stopped</div>
  <div class="btns">
    <button class="btn-green" onclick="action('start_preview')">Start Preview</button>
    <button class="btn-red" onclick="action('stop_preview')">Stop Preview</button>
    <a href="http://192.168.8.200:4321" target="_blank"><button class="btn-grey" type="button">Open Preview</button></a>
    <button class="btn-grey" onclick="clearLog('preview')">Clear Log</button>
  </div>
  <pre id="preview-log"></pre>
</div>

<div class="panel">
  <h2>Deploy to Netlify</h2>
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
function poll() {
  fetch('/api/status').then(r => r.json()).then(d => {
    ['preview', 'deploy'].forEach(name => {
      var el = document.getElementById(name + '-log');
      el.textContent = d[name].log.join('\\n');
      el.scrollTop = el.scrollHeight;
      var s = document.getElementById(name + '-status');
      if (d[name].running) {
        s.innerHTML = '<span class="dot ' + (name === 'deploy' ? 'dot-run' : 'dot-on') + '"></span>' + (name === 'preview' ? 'Running' : 'Deploying...');
      } else {
        s.innerHTML = '<span class="dot dot-off"></span>' + (name === 'preview' ? 'Stopped' : 'Idle');
      }
    });
  }).catch(() => {});
}
setInterval(poll, 1000);
poll();
</script>
</body>
</html>"""

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        if self.path == "/api/status":
            self.json_response({
                "preview": {"log": state["preview"]["log"], "running": state["preview"]["running"]},
                "deploy": {"log": state["deploy"]["log"], "running": state["deploy"]["running"]},
            })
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
        }
        if self.path.startswith("/api/clear/"):
            name = self.path.split("/")[-1]
            if name in state:
                with lock:
                    state[name]["log"] = []
            self.json_response({"ok": True})
        elif self.path in actions:
            result = actions[self.path]()
            self.json_response(result)
        else:
            self.send_error(404)

    def json_response(self, data):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

if __name__ == "__main__":
    print(f"Froject Admin running on http://0.0.0.0:{PORT}")
    srv = http.server.HTTPServer(("0.0.0.0", PORT), Handler)
    srv.serve_forever()
