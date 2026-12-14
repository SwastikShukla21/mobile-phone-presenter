#!/usr/bin/env python3
"""Phone-as-clicker + live audience Q&A and feedback.

Serves a remote UI to your phone and presses keys on this computer (macOS and Windows),
and lets the audience send you questions and feedback by scanning a QR code.
Questions and feedback are saved to sessions/ as they arrive.

Run:  python3 server.py            (macOS; default port 8765)
      py server.py                 (Windows)
      python3 server.py 9000       (custom port)
Then scan the QR code on your phone (same Wi-Fi).
"""
import html
import re
import json
import secrets
import socket
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import keys
import qr

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
TOKEN = secrets.token_urlsafe(6)   # speaker only: controls slides and sees questions
HERE = Path(__file__).parent

# ---- Q&A state (in memory; cleared when the server stops) ------------------------------------
MAX_QUESTION, MAX_NAME, MAX_TOTAL = 300, 40, 500
ASK_COOLDOWN = 5.0                 # seconds between questions from the same device
_questions = []                    # [{id, name, text, time, answered}]
_last_ask = {}                     # ip -> monotonic time of last question
_next_id = 1
_lock = threading.Lock()
ASK_URL = ""                       # set at startup, e.g. http://192.168.1.3:8765/ask

MAX_COMMENT, MAX_FEEDBACK = 500, 1000
_feedback = {}                     # device id -> {rating, comment, name, time}; resubmitting replaces
_last_fb = {}
SESSION_FILE = HERE / "sessions" / time.strftime("session-%Y-%m-%d-%H%M.md")


def save_session():
    """Write questions + feedback to a Markdown file (call with _lock held)."""
    lines = [f"# Presentation session: {time.strftime('%Y-%m-%d')}", ""]
    if _feedback:
        ratings = [f["rating"] for f in _feedback.values()]
        lines += [f"## Feedback: {sum(ratings) / len(ratings):.1f}/5 from {len(ratings)} {'person' if len(ratings) == 1 else 'people'}", ""]
        for star in range(5, 0, -1):
            lines.append(f"- {star}★: {ratings.count(star)}")
        lines.append("")
        for f in _feedback.values():
            if f["comment"]:
                lines.append(f"- {'★' * f['rating']} {f['name'] or 'Anonymous'} ({f['time']}): {f['comment']}")
        lines.append("")
    if _questions:
        lines += [f"## Questions ({len(_questions)})", ""]
        for q in sorted(_questions, key=lambda q: q["id"]):
            mark = "x" if q["answered"] else " "
            lines.append(f"- [{mark}] {q['name'] or 'Anonymous'} ({q['time']}): {q['text']}")
    try:
        SESSION_FILE.parent.mkdir(exist_ok=True)
        SESSION_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except OSError as e:
        print(f"  ! could not save session file: {e}")


def clean(value, limit):
    """Untrusted audience text: drop control characters (no terminal escape injection), trim."""
    text = "".join(ch if ch.isprintable() else " " for ch in str(value or ""))
    return " ".join(text.split())[:limit]


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packets sent; just picks the LAN interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def join_page():
    page = (HERE / "join.html").read_text(encoding="utf-8")
    return (page.replace("{{QR_SVG}}", qr.svg(ASK_URL))
                .replace("{{ASK_URL}}", html.escape(ASK_URL))).encode()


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

    def _json(self, code, obj):
        self._send(code, json.dumps(obj).encode())

    # ---- GET ---------------------------------------------------------------------------------
    def do_GET(self):
        url = urlparse(self.path)
        token_ok = parse_qs(url.query).get("t", [""])[0] == TOKEN

        if url.path in ("/", "/index.html"):          # speaker remote
            if not token_ok:
                return self._send(403, b"Forbidden: scan the QR code / open the exact URL printed in the terminal.", "text/plain")
            return self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/ask":                        # audience: question form (public)
            return self._send(200, (HERE / "ask.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/join":                       # projector: big QR to the audience form (public)
            return self._send(200, join_page(), "text/html; charset=utf-8")
        if url.path == "/feedback":                   # speaker: feedback summary
            if not token_ok:
                return self._json(403, {"error": "bad token"})
            with _lock:
                ratings = [f["rating"] for f in _feedback.values()]
                return self._json(200, {
                    "count": len(ratings),
                    "average": round(sum(ratings) / len(ratings), 2) if ratings else None,
                    "distribution": [ratings.count(i) for i in range(1, 6)],
                    "comments": [f for f in sorted(_feedback.values(), key=lambda f: f["seq"], reverse=True)
                                 if f["comment"]],
                })
        if url.path == "/questions":                  # speaker: list questions
            if not token_ok:
                return self._json(403, {"error": "bad token"})
            with _lock:
                ordered = sorted(_questions, key=lambda q: (q["answered"], q["id"]))
                return self._json(200, ordered)
        self._send(404, b"Not found", "text/plain")

    # ---- POST --------------------------------------------------------------------------------
    def do_POST(self):
        # Always consume the body first so a kept-alive connection stays in sync.
        try:
            length = min(int(self.headers.get("Content-Length", 0)), 4096)
            data = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self._json(400, {"error": "bad json"})
        if not isinstance(data, dict):
            return self._json(400, {"error": "bad json"})
        path = urlparse(self.path).path

        if path == "/ask":                            # public: audience submits a question
            return self._ask(data)
        if path == "/feedback":                       # public: audience rates the talk
            return self._give_feedback(data)

        if data.get("t") != TOKEN:                    # everything below is speaker-only
            return self._json(403, {"error": "bad token"})
        if path == "/action":
            return self._action(data)
        if path == "/question":
            return self._update_question(data)
        if path == "/show-join":
            webbrowser.open(f"http://localhost:{PORT}/join")
            return self._json(200, {"ok": True})
        self._json(404, {"error": "not found"})

    def _ask(self, data):
        global _next_id
        text, name = clean(data.get("text"), MAX_QUESTION), clean(data.get("name"), MAX_NAME)
        if not text:
            return self._json(400, {"error": "Please type a question."})
        ip, now = self.client_address[0], time.monotonic()
        with _lock:
            if now - _last_ask.get(ip, -1e9) < ASK_COOLDOWN:
                return self._json(429, {"error": "Please wait a few seconds before asking again."})
            if len(_questions) >= MAX_TOTAL:
                return self._json(429, {"error": "The question box is full."})
            _last_ask[ip] = now
            _questions.append({"id": _next_id, "name": name, "text": text,
                               "time": time.strftime("%H:%M"), "answered": False})
            _next_id += 1
            save_session()
        print(f"  [Q] {name or 'Anonymous'}: {text}")
        self._json(200, {"ok": True})

    def _update_question(self, data):
        qid, op = data.get("id"), data.get("op")
        with _lock:
            q = next((q for q in _questions if q["id"] == qid), None)
            if q is None:
                return self._json(404, {"error": "no such question"})
            if op == "answered":
                q["answered"] = not q["answered"]
            elif op == "delete":
                _questions.remove(q)
            else:
                return self._json(400, {"error": "unknown op"})
            save_session()
        self._json(200, {"ok": True})

    def _give_feedback(self, data):
        rating = data.get("rating")
        if not isinstance(rating, int) or isinstance(rating, bool) or not 1 <= rating <= 5:
            return self._json(400, {"error": "Please choose 1 to 5 stars."})
        comment, name = clean(data.get("comment"), MAX_COMMENT), clean(data.get("name"), MAX_NAME)
        ip, now = self.client_address[0], time.monotonic()
        device = str(data.get("device") or "")
        if not re.fullmatch(r"[A-Za-z0-9-]{8,40}", device):
            device = "ip-" + ip          # fallback: one feedback per network address
        with _lock:
            if now - _last_fb.get(ip, -1e9) < 3:
                return self._json(429, {"error": "Please wait a few seconds."})
            if device not in _feedback and len(_feedback) >= MAX_FEEDBACK:
                return self._json(429, {"error": "Feedback is full."})
            _last_fb[ip] = now
            updated = device in _feedback
            _feedback[device] = {"rating": rating, "comment": comment, "name": name,
                                 "time": time.strftime("%H:%M"), "seq": time.monotonic_ns()}
            save_session()
        print(f"  [F] {'updated ' if updated else ''}{'*' * rating} {name or 'Anonymous'}"
              f"{': ' + comment if comment else ''}")
        self._json(200, {"ok": True, "updated": updated})

    def _action(self, data):
        action = data.get("action")
        if action not in keys.ACTIONS:
            return self._json(400, {"error": "unknown action"})
        try:
            keys.press(action)
        except keys.KeyPressError as e:
            print(f"  ! keystroke failed: {e}")
            return self._json(500, {"error": "keystroke failed - see the server terminal"})
        print(f"  {action}")
        self._json(200, {"ok": True})

    def log_message(self, *args):  # keep terminal output clean
        pass


if __name__ == "__main__":
    keys.enable_terminal_colors()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)

    ip = lan_ip()
    url = f"http://{ip}:{PORT}/?t={TOKEN}"
    ASK_URL = f"http://{ip}:{PORT}/ask"
    print("\n  Presenter remote is running.")
    print("  Scan with YOUR phone to get the remote (don't share this one):\n")
    print(qr.terminal(url))
    print(f"\n  {url}\n")
    print(f"  Audience Q&A + feedback:  open http://localhost:{PORT}/join on the projector")
    print(f"                 (or tap 'Show join QR' in the remote). Audience link: {ASK_URL}")
    print(f"                 Saved to: {SESSION_FILE.relative_to(HERE)} (once something arrives)\n")
    print("  Click into your slideshow window on this computer so it has focus. Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n  Stopped.")
