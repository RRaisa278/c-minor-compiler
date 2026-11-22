#!/usr/bin/env python3
"""Local browser GUI for the C Minor compiler.

Place this file beside the project's cminorcc launcher, then run:
    python3 compiler_gui.py

Open http://127.0.0.1:8765 in your browser.
Uses only Python's standard library.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
COMPILER = ROOT / "cminorcc"
BUILD_ROOT = ROOT / "build" / "gui_runs"
HOST = "127.0.0.1"
PORT = int(os.environ.get("CMINOR_GUI_PORT", "8765"))
MAX_SOURCE_BYTES = 32 * 1024
COMMAND_TIMEOUT = 25
RUN_TIMEOUT = 3

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>C Minor Compiler Studio</title>
<style>

:root {
  color-scheme: light;
  --bg: #F1F3F8;
  --panel: #FFFFFF;
  --panel2: #F5F6FB;
  --line: #D8DCE8;
  --text: #26334A;
  --muted: #69758B;
  --accent: #2563EB;
  --accent2: #6D5CE7;
  --green: #0F766E;
  --green2: #14B8A6;
  --red: #DC2626;
}

* { box-sizing: border-box; }

body {
  margin: 0;
  min-height: 100vh;
  background:
    radial-gradient(ellipse at top left, #E5E7FF 0%, transparent 45%),
    #F1F3F8;
  color: var(--text);
  font: 15px system-ui, Segoe UI, Arial, sans-serif;
}

header {
  padding: 20px 26px;
  background: linear-gradient(110deg, #FFFFFF, #F0EEFF);
  border-bottom: 1px solid #D8D5F5;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  box-shadow: 0 4px 18px #29365B0D;
}

h1 {
  font-size: 23px;
  font-weight: 750;
  letter-spacing: -.5px;
  margin: 0;
  color: #34266F;
}

header p {
  margin: 5px 0 0;
  color: var(--muted);
  font-size: 13px;
}

.status {
  padding: 7px 13px;
  border-radius: 20px;
  background: #E0F2F1;
  color: #0F766E;
  font-size: 12px;
  font-weight: 750;
  border: 1px solid #B2DFDB;
}

main {
  max-width: 1480px;
  margin: 0 auto;
  padding: 22px;
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(320px, .8fr);
  gap: 20px;
}

.card {
  background: #FFFFFF;
  border: 1px solid var(--line);
  border-radius: 15px;
  overflow: hidden;
  min-width: 0;
  box-shadow: 0 8px 28px #29365B12;
}

.cardhead {
  padding: 15px 17px;
  background: #F5F6FB;
  border-bottom: 1px solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-weight: 750;
  color: #34266F;
}

.cardbody { padding: 16px; }

textarea {
  width: 100%;
  min-height: 390px;
  resize: vertical;
  background: #FFFFFF;
  color: #26334A;
  border: 1px solid #D8DCE8;
  border-radius: 11px;
  padding: 17px;
  font: 14px/1.7 Consolas, Monaco, monospace;
  tab-size: 4;
  outline: none;
  transition: border-color .2s, box-shadow .2s;
}

textarea:focus {
  border-color: var(--accent2);
  box-shadow: 0 0 0 3px #6D5CE722;
}

button, .filelabel {
  border: 1px solid #D8DCE8;
  border-radius: 9px;
  padding: 10px 15px;
  background: #E8EAF2;
  color: #26334A;
  font-weight: 700;
  cursor: pointer;
  font-size: 13px;
  transition: background .2s, transform .15s;
}

button:hover, .filelabel:hover {
  filter: brightness(.97);
  transform: translateY(-1px);
}

button.primary {
  background: var(--accent2);
  border-color: var(--accent2);
  color: #FFFFFF;
}

button:disabled {
  opacity: .55;
  cursor: wait;
  transform: none;
}

button:focus-visible, .filelabel:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 9px;
  margin-top: 13px;
}

.actions .primary { min-width: 125px; }

.actions button.primary:last-of-type {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}

input[type=file] { display: none; }

.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 13px 15px;
  border-bottom: 1px solid var(--line);
  background: #F8F9FC;
}

.tabs button {
  padding: 8px 12px;
  font-size: 12px;
}

.tabs button.active {
  background: var(--accent2);
  color: #FFFFFF;
  border-color: var(--accent2);
  box-shadow: 0 3px 12px #6D5CE722;
}

pre {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  background: #FAFBFF;
  border: 1px solid #D8DCE8;
  border-radius: 11px;
  padding: 16px;
  min-height: 300px;
  max-height: 65vh;
  overflow: auto;
  color: #26334A;
  font: 13px/1.65 Consolas, Monaco, monospace;
  margin: 0;
}

.hint {
  color: var(--muted);
  font-size: 12px;
  line-height: 1.6;
  margin: 11px 2px 0;
}

#message {
  padding: 11px 13px;
  border-radius: 9px;
  margin-bottom: 11px;
  background: #EEF1F8;
  color: #26334A;
  font-size: 13px;
  display: none;
}

#message.good {
  display: block;
  background: #E0F2F1;
  color: #0F766E;
  border: 1px solid #B2DFDB;
}

#message.bad {
  display: block;
  background: #FEF2F2;
  color: #B91C1C;
  border: 1px solid #FECACA;
}

footer {
  text-align: center;
  color: var(--muted);
  font-size: 12px;
  padding: 8px 18px 24px;
}

::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-track { background: #F1F3F8; }
::-webkit-scrollbar-thumb {
  background: #B8BDD0;
  border-radius: 10px;
}
::-webkit-scrollbar-thumb:hover { background: var(--accent2); }

::selection { background: #6D5CE733; }

@media(max-width: 850px) {
  main {
    grid-template-columns: 1fr;
    padding: 12px;
    gap: 14px;
  }
  textarea { min-height: 300px; }
  header { padding: 15px; }
  h1 { font-size: 19px; }
}

</style>
</head>
<body>
<header>
 <div><h1>⌘ C Minor Compiler Studio</h1><p>Local compiler workspace · Python standard library · Ubuntu / WSL</p></div>
 <span class="status" id="serverStatus">LOCAL SERVER</span>
</header>
<main>
 <section class="card">
  <div class="cardhead"><span>Source Code Editor</span><span id="filename" style="color:#a8b6cc;font-size:12px">untitled.cm</span></div>
  <div class="cardbody">
   <textarea id="source" spellcheck="false">int main(void) {
    int a = 10;
    int b = 20;
    return a + b;
}</textarea>
   <div class="actions">
    <label class="filelabel" for="openFile">Open .cm</label><input id="openFile" type="file" accept=".cm,.c,.txt">
    <button id="saveBtn">Save Source</button>
    <button class="primary" data-action="compile">Compile</button>
    <button class="primary" data-action="run">Run Program</button>
   </div>
   <p class="hint">The editor sends source text only to this local machine. Temporary source, assembly and executable files are stored in build/gui_runs/.</p>
  </div>
 </section>
 <section class="card">
  <div class="cardhead"><span>Compiler Output</span><span id="busy" style="color:#a8b6cc;font-size:12px">Ready</span></div>
  <div class="tabs">
   <button class="active" data-action="compile">Compile</button>
   <button data-action="check">Check</button>
   <button data-action="tokens">Tokens</button>
   <button data-action="ast">AST</button>
   <button data-action="symbols">Symbols</button>
   <button data-action="ir">Student IR</button>
   <button data-action="llvm">LLVM IR</button>
   <button data-action="assembly">Assembly</button>
   <button data-action="run">Run</button>
  </div>
  <div class="cardbody">
   <div id="message"></div>
   <pre id="output">Welcome to C Minor Compiler Studio.

1. Write or open a C Minor source file.
2. Select Compile to generate native assembly.
3. Select Run Program to compile, link with GCC and execute.
4. Select a compiler-stage tab to inspect its output.

Make sure this file is placed beside the project's cminorcc launcher.</pre>
  </div>
 </section>
</main>
<footer>Runs locally at 127.0.0.1 · No external Python packages required</footer>
<script>
const sourceBox=document.getElementById('source');
const output=document.getElementById('output');
const message=document.getElementById('message');
const busy=document.getElementById('busy');
const filename=document.getElementById('filename');
let currentName='untitled.cm';
function setMessage(text,kind='good'){message.textContent=text;message.className=kind}
function downloadText(name,text){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'text/plain'}));a.download=name;a.click();URL.revokeObjectURL(a.href)}
document.getElementById('openFile').addEventListener('change',async e=>{
 const f=e.target.files[0];if(!f)return;sourceBox.value=await f.text();currentName=f.name;filename.textContent=currentName;setMessage('Loaded '+f.name);
});
document.getElementById('saveBtn').addEventListener('click',()=>downloadText(currentName,sourceBox.value));
document.querySelectorAll('[data-action]').forEach(btn=>btn.addEventListener('click',async()=>{
 const action=btn.dataset.action;
 document.querySelectorAll('.tabs button').forEach(b=>b.classList.toggle('active',b===btn));
 document.querySelectorAll('[data-action]').forEach(b=>b.disabled=true);
 busy.textContent='Working…';message.className='';message.style.display='none';
 output.textContent='Running '+action+'…';
 try{
  const response=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({action,source:sourceBox.value,filename:currentName})});
  const data=await response.json();
  output.textContent=data.output||'(No output)';
  setMessage(data.message|| (data.ok?'Completed.':'Command failed.'),data.ok?'good':'bad');
 }catch(err){output.textContent=String(err);setMessage('Could not contact the local compiler server.','bad')}
 finally{busy.textContent='Ready';document.querySelectorAll('[data-action]').forEach(b=>b.disabled=false)}
}));
</script>
</body>
</html>
"""


def run_command(command: list[str], timeout: int = COMMAND_TIMEOUT) -> tuple[int, str]:
    try:
        result = subprocess.run(
            command,
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
        combined = (result.stdout or "")
        if result.stderr:
            combined += ("\n" if combined else "") + result.stderr
        return result.returncode, combined.strip()
    except subprocess.TimeoutExpired:
        return 124, f"Command timed out after {timeout} seconds."
    except OSError as exc:
        return 127, f"Could not start command: {exc}"


def prepare_source(source: str) -> Path:
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    stamp = f"gui_{int(time.time() * 1000)}"
    path = BUILD_ROOT / f"{stamp}.cm"
    path.write_text(source, encoding="utf-8")
    return path


def action_result(action: str, source: str) -> dict:
    if not COMPILER.is_file():
        return {
            "ok": False,
            "message": "Compiler launcher not found. Place compiler_gui.py beside cminorcc.",
            "output": f"Expected: {COMPILER}",
        }
    if len(source.encode("utf-8")) > MAX_SOURCE_BYTES:
        return {"ok": False, "message": "Source is too large.", "output": "Maximum source size is 32 KB."}

    source_path = prepare_source(source)
    stem = source_path.stem
    asm_path = BUILD_ROOT / f"{stem}.s"
    exe_path = BUILD_ROOT / stem
    llvm_path = BUILD_ROOT / f"{stem}.ll"

    stage_flags = {
        "check": "--check",
        "tokens": "--dump-tokens",
        "ast": "--dump-ast",
        "symbols": "--dump-symbols",
        "ir": "--dump-ir",
    }

    if action in stage_flags:
        code, text = run_command([str(COMPILER), stage_flags[action], str(source_path)])
        return {"ok": code == 0, "message": f"{action.upper()} {'completed' if code == 0 else 'failed'} (exit {code}).", "output": text}

    if action == "llvm":
        code, text = run_command([str(COMPILER), "--emit-backend-ir", str(source_path), "-o", str(llvm_path)])
        if llvm_path.is_file():
            text = llvm_path.read_text(encoding="utf-8", errors="replace")
        return {"ok": code == 0, "message": f"LLVM IR {'generated' if code == 0 else 'generation failed'} (exit {code}).", "output": text}

    if action in ("compile", "assembly", "run"):
        code, text = run_command([str(COMPILER), str(source_path), "-o", str(asm_path)])
        if code != 0:
            return {"ok": False, "message": f"Compilation failed (exit {code}).", "output": text}
        if not asm_path.is_file():
            return {"ok": False, "message": "Compiler returned success but assembly file was not found.", "output": text}
        if action == "assembly":
            return {"ok": True, "message": f"Assembly generated: {asm_path.relative_to(ROOT)}", "output": asm_path.read_text(encoding="utf-8", errors="replace")}
        if action == "compile":
            return {"ok": True, "message": f"Compilation successful: {asm_path.relative_to(ROOT)}", "output": (text + "\n\n" if text else "") + asm_path.read_text(encoding="utf-8", errors="replace")}

        gcc = shutil.which("gcc")
        if not gcc:
            return {"ok": False, "message": "GCC was not found in PATH.", "output": "Install or enable GCC in the Ubuntu/WSL environment, then restart this GUI."}
        link_code, link_text = run_command([gcc, "-no-pie", str(asm_path), "-o", str(exe_path)])
        if link_code != 0:
            return {"ok": False, "message": f"GCC linking failed (exit {link_code}).", "output": link_text}
        run_code, run_text = run_command([str(exe_path)], timeout=RUN_TIMEOUT)
        return {
            "ok": run_code not in (124, 127),
            "message": f"Program finished with exit status {run_code}. (A non-zero status may be the value returned by main.)",
            "output": (link_text + "\n" if link_text else "") + (run_text or "(Program produced no console output.)") + f"\n\nExit status: {run_code}",
        }

    return {"ok": False, "message": "Unknown action.", "output": action}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        print("[GUI]", fmt % args)

    def _send(self, status: int, content_type: str, body: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if urlparse(self.path).path == "/":
            self._send(200, "text/html; charset=utf-8", PAGE.encode("utf-8"))
        else:
            self._send(404, "text/plain; charset=utf-8", b"Not found")

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/action":
            self._send(404, "application/json", b'{"ok":false,"message":"Not found","output":""}')
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_SOURCE_BYTES + 4096:
                raise ValueError("Invalid request size.")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            action = str(payload.get("action", ""))
            source = str(payload.get("source", ""))
            result = action_result(action, source)
            body = json.dumps(result).encode("utf-8")
            self._send(200, "application/json; charset=utf-8", body)
        except Exception as exc:
            body = json.dumps({"ok": False, "message": "Request failed.", "output": str(exc)}).encode("utf-8")
            self._send(400, "application/json; charset=utf-8", body)


def main() -> None:
    if not COMPILER.is_file():
        print(f"WARNING: cminorcc was not found beside this file: {COMPILER}")
        print("Move compiler_gui.py into ~/compiler-project before starting.")
    BUILD_ROOT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("C Minor Compiler Studio is running.")
    print(f"Project folder: {ROOT}")
    print(f"Open in your browser: http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping C Minor Compiler Studio...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
