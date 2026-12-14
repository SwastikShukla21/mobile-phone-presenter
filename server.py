#!/usr/bin/env python3
"""Phone-as-clicker: serves a remote UI to your phone and presses keys on this Mac.

Run:  python3 server.py            (default port 8765)
      python3 server.py 9000       (custom port)
Then scan the QR code on your phone (same Wi-Fi).
"""
import json
import secrets
import socket
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import qr

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
TOKEN = secrets.token_urlsafe(6)
HERE = Path(__file__).parent

# Whitelisted actions -> AppleScript sent to System Events.
# Key codes: 123 left, 124 right, 115 home, 119 end, 53 escape.
ACTIONS = {
    "next":  'key code 124',
    "prev":  'key code 123',
    "first": 'key code 115',
    "last":  'key code 119',
    "black": 'keystroke "b"',   # blacks out screen in Keynote / PowerPoint
    "exit":  'key code 53',
}


def press(action: str) -> None:
    script = f'tell application "System Events" to {ACTIONS[action]}'
    subprocess.run(["osascript", "-e", script], check=True, capture_output=True, timeout=5)


def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packets sent; just picks the LAN interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # keep-alive between taps
    timeout = 60                   # drop idle connections

    def _send(self, code, body=b"", ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            if parse_qs(url.query).get("t", [""])[0] != TOKEN:
                return self._send(403, b"Forbidden: scan the QR code / open the exact URL printed in the terminal.", "text/plain")
            return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        # Always consume the body first so a kept-alive connection stays in sync.
        try:
            length = min(int(self.headers.get("Content-Length", 0)), 4096)
            data = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._send(400, b'{"error":"bad json"}')
        if not isinstance(data, dict) or data.get("t") != TOKEN:
            return self._send(403, b'{"error":"bad token"}')

        path = urlparse(self.path).path
        if path != "/action":
            return self._send(404, b'{"error":"not found"}')
        action = data.get("action")
        if action not in ACTIONS:
            return self._send(400, b'{"error":"unknown action"}')
        try:
            press(action)
        except subprocess.CalledProcessError as e:
            msg = e.stderr.decode(errors="ignore").strip()
            print(f"  ! keystroke failed: {msg}\n    -> Grant Accessibility access to your terminal app "
                  "(System Settings > Privacy & Security > Accessibility).")
            return self._send(500, json.dumps({"error": "keystroke failed - check Accessibility permission"}).encode())
        print(f"  {action}")
        self._send(200, b'{"ok":true}')

    def log_message(self, *args):  # keep terminal output clean
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)

    url = f"http://{lan_ip()}:{PORT}/?t={TOKEN}"
    print("\n  Presenter remote is running.")
    print("  Scan with your phone camera (or open the link below):\n")
    print(qr.terminal(url))
    print(f"\n  {url}\n")
    print("  Click into your slideshow window on the Mac so it has focus. Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
