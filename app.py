"""Local-only web application; no dependencies beyond Python."""

import json
import os
import shutil
import sqlite3
import subprocess
import time
import webbrowser
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Timer

from engine import ROOT, triage

DB = ROOT / "runtime" / "tickets.db"
PORT = int(os.getenv("RESOLVE_PORT", "8765"))
OCR = shutil.which("tesseract") or shutil.which(
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)
LIMIT = 3_000_000


def handle(path, body=b"", graph=False):
    if path == "/ocr":
        if not OCR:
            raise ValueError(
                "Install Tesseract with English data and restart, or type the error."
            )
        if not body.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            raise ValueError("Use a PNG or JPEG")
        try:
            result = subprocess.run(
                [OCR, "stdin", "stdout", "-l", "eng", "--psm", "6"],
                input=body,
                capture_output=True,
                timeout=20,
                check=True,
            )
            return {"text": result.stdout.decode("utf8", "replace").strip()[:3000]}
        except (OSError, subprocess.SubprocessError):
            raise ValueError("OCR failed. Check the image and English language data.")
    data = json.loads(body or b"{}")
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object")
    DB.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS decisions(
        id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
        queue TEXT, priority TEXT, action TEXT, source TEXT, mode TEXT, ms INTEGER, helpful INTEGER)""")
        if path == "/history":
            rows = db.execute("SELECT * FROM decisions ORDER BY id DESC LIMIT 20")
            return {"rows": [dict(x) for x in rows], "ocr": bool(OCR), "graph": graph}
        if path == "/rate":
            if type(data.get("helpful")) != bool or type(data.get("id")) != int:
                raise ValueError("Invalid rating")
            if not db.execute(
                "UPDATE decisions SET helpful=? WHERE id=?",
                (data["helpful"], data["id"]),
            ).rowcount:
                raise ValueError("Unknown ticket")
            return {"saved": True}
        if path != "/triage":
            raise ValueError("Unknown endpoint")
        t = time.perf_counter()
        r = triage(
            data.get("text"),
            data.get("impact", "single"),
            data.get("llm", False),
            data.get("version", "v1"),
            graph,
        )
        r["ms"] = round((time.perf_counter() - t) * 1000)
        r["id"] = db.execute(
            """INSERT INTO decisions(queue,priority,action,source,mode,ms)
        VALUES(:queue,:priority,:action,:source,:mode,:ms)""",
            r,
        ).lastrowid
        return r


class Handler(BaseHTTPRequestHandler):
    def send(self, code, data, mime="application/json"):
        content = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if self.path == "/":
            return self.send(
                200, (ROOT / "web/index.html").read_bytes(), "text/html; charset=utf-8"
            )
        self.send(404, {})

    def do_POST(self):
        if (
            self.headers.get("X-Resolve") != "1"
            or self.headers.get("Host") != f"127.0.0.1:{PORT}"
        ):
            return self.send(403, {"error": "Local requests only"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 <= n <= LIMIT:
                raise ValueError("Request exceeds 3 MB")
            self.send(200, handle(self.path, self.rfile.read(n)))
        except ValueError as e:
            self.send(400, {"error": str(e)})
        except Exception:
            self.send(
                500,
                {
                    "error": "Local processing failed. Check disk permissions and dependencies."
                },
            )


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", PORT), Handler) as server:
        url = f"http://127.0.0.1:{PORT}"
        print("ResolveAI -", url, " | Ctrl+C to stop", flush=True)
        if not os.getenv("NO_BROWSER"):
            Timer(0.6, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
