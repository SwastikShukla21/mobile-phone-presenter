# Mobile Phone Presenter

Turn your phone into a wireless presentation clicker for your **Mac or Windows PC**, and let your audience **ask questions and give feedback** from their phones — no app to install, no extra hardware, no Python packages.

Run a tiny server on your computer, scan the QR code it prints with your phone, and tap big buttons to change slides. Works with **PowerPoint, Keynote, Google Slides, PDFs**, or anything else that uses the arrow keys.

![Controls](https://img.shields.io/badge/controls-next%20%7C%20prev%20%7C%20first%20%7C%20last%20%7C%20black%20%7C%20esc-2563eb)
![Platforms](https://img.shields.io/badge/platform-macOS%20%7C%20Windows-555)
![Dependencies](https://img.shields.io/badge/dependencies-none-success)

## Features

- **Big NEXT / PREV buttons** plus swipe gestures (swipe left = next, swipe right = previous)
- **First / Last** slide, **Black** screen, and **Esc** to leave the slideshow
- **Presentation timer** on the phone
- **Live audience Q&A**: the audience scans a QR code and sends questions straight to your phone
- **Audience feedback**: 1–5 star ratings and comments from the same link, with a live summary on your phone
- **Saved sessions**: questions and feedback are written to a file as they arrive, so you can read them after the talk
- **QR code in the terminal**: scan and go, no typing IP addresses
- **Haptic feedback** on every tap (and a double buzz if something fails)
- **Zero dependencies**: just Python's standard library and built-in OS features
- **Token-protected**: other people on the Wi-Fi can't control your slides

## Requirements

- **Python 3.8+** on your computer
- A phone with a web browser (tested with Chrome on Android; any modern browser should work)
- The computer and phone on the **same Wi-Fi network**

---

## Setup on macOS

### 1. Install Python (if needed)

Check with `python3 --version`. If it's missing, install it from [python.org](https://www.python.org/downloads/) or with `brew install python`.

### 2. Get the code

```bash
git clone https://github.com/SwastikShukla21/mobile-phone-presenter.git
cd mobile-phone-presenter
```

Or download the ZIP from GitHub (**Code → Download ZIP**) and unzip it.

### 3. Start the server

```bash
python3 server.py
```

You'll see a QR code and a link like `http://192.168.1.3:8765/?t=AbC123`.

### 4. Allow keyboard control (one-time)

The first time you tap a button, macOS will ask to let your terminal control the computer. If it doesn't ask (or you dismissed it):

1. Open **System Settings → Privacy & Security → Accessibility**
2. Turn on the app you ran the server from (**Terminal**, **iTerm**, **VS Code**, …)
3. Restart the server

Until this is allowed, the phone shows **"✗ keystroke failed"**.

Then continue with [Connect your phone](#connect-your-phone).

---

## Setup on Windows

### 1. Install Python (if needed)

Open **PowerShell** and run `py --version`. If it's missing, either:

- run `winget install Python.Python.3.12`, **or**
- download it from [python.org](https://www.python.org/downloads/windows/) — on the first installer screen, tick **"Add python.exe to PATH"**.

### 2. Get the code

```powershell
git clone https://github.com/SwastikShukla21/mobile-phone-presenter.git
cd mobile-phone-presenter
```

No git? On GitHub click **Code → Download ZIP**, unzip it, then open PowerShell in that folder (in File Explorer: right-click inside the folder → **Open in Terminal**).

### 3. Start the server

```powershell
py server.py
```

(`python server.py` works too.) You'll see a QR code and a link like `http://192.168.1.5:8765/?t=AbC123`.

> **Tip:** use **Windows Terminal** (the default on Windows 11) for a crisp QR code. If the QR code looks garbled in an old console, just type the link shown under it into your phone.

### 4. Allow through the firewall (one-time)

The first time you start the server, **Windows Defender Firewall** asks whether Python may communicate on networks. Tick **Private networks** and click **Allow access**.

Your Wi-Fi must be set as a **Private** network, or the phone won't be able to connect: **Settings → Network & internet → Wi-Fi → (your network) → Network profile type → Private**.

No keyboard permission is needed on Windows.

---

## Connect your phone

Point your phone's camera at the QR code and open the link. The `?t=…` part of the link is a one-time access code — it changes every time you restart the server, so scan the new QR code each time.

## Present

1. Open your presentation and start the slideshow (see below).
2. **Click once on the slideshow** so it's the focused window — the remote presses keys in whichever app is in front.
3. Tap **NEXT ▶** or swipe left.

Press `Ctrl+C` in the terminal to stop the server. Use a different port with `python3 server.py 9000` (macOS) or `py server.py 9000` (Windows).

## Audience Q&A & feedback

Your audience can send you questions and rate your talk from their own phones — they just need to be on the **same Wi-Fi** as your computer.

### 1. Show the audience QR code

Either:
- on your phone remote, tap **💬 Audience → 📺 Show audience QR on the computer screen**, or
- open **http://localhost:8765/join** in a browser on your computer.

It shows a big QR code saying *"Scan to ask a question, or rate this talk"*. Press **F11** (Windows) or **⌃⌘F** (Mac) to make it full screen. A good moment is at the start (so people can ask throughout) and again at the end.

> The audience link (`/ask`) is **different from your remote link**. It can only submit questions and feedback — it can never change your slides — so it's safe to put on the big screen.

### 2. Audience: ask or rate

Scanning opens a page with two tabs:
- **💬 Ask a question**: type a question, with an optional name.
- **⭐ Give feedback**: tap 1–5 stars and add an optional comment. Sending again **updates** their rating instead of counting twice.

### 3. You: read them on your phone

The **💬 Audience** button on your remote shows how many questions are waiting, and your phone buzzes when a new one arrives. Tap it to see:
- **Questions**: mark each as **✓ Answered** (moves it to the bottom) or **🗑 Delete** it.
- **⭐ Feedback**: your average rating, a breakdown by stars, and all comments.

Swipes don't change slides while this panel is open. Tap **✕ Close** to get back to the remote.

### 4. After the talk

Everything is saved as it arrives to `sessions/session-YYYY-MM-DD-HHMM.md` in the project folder: your rating summary, every comment, and every question (with ✓ for answered ones). The `sessions/` folder is git-ignored so audience names and comments never get committed.

> Questions and feedback shown on your phone are kept in memory; restarting the server starts a fresh session (and a new file).

## Starting a slideshow

| App | macOS | Windows | Black works? |
|---|---|---|---|
| **PowerPoint** | **Slide Show → Play from Start** (`⌘⇧↩`) | **Slide Show → From Beginning** (`F5`) | Yes |
| **Google Slides** | **Slideshow** button (`⌘↩`) | **Slideshow** button (`Ctrl+F5`) | Yes |
| **Keynote** | **Play → Play Slideshow** (`⌥⌘P`) | — | Yes |
| **PDF** | Preview: **View → Slideshow** (`⌘⇧F`) | Adobe Acrobat Reader: **View → Full Screen Mode** (`Ctrl+L`), or SumatraPDF: **F5** | No |

## Controls

| Button | Key sent | Action |
|---|---|---|
| NEXT ▶ / swipe left | → | Next slide |
| ◀ PREV / swipe right | ← | Previous slide |
| ⏮ First | Home | First slide |
| Last ⏭ | End | Last slide |
| ⬛ Black | B | Black out the screen (PowerPoint / Keynote / Google Slides) |
| ✕ Esc | Esc | Exit the slideshow |
| ⏱ Timer | — | Elapsed time, shown only on your phone |

## Troubleshooting

| Problem | Fix |
|---|---|
| Phone shows **"✗ keystroke failed"** (macOS) | Grant Accessibility permission (macOS step 4), then restart the server. |
| Phone shows **"✗ keystroke failed"** (Windows) | Your slideshow app is running as Administrator. Either start it normally, or run the server from an Administrator terminal too. |
| Phone says **Forbidden** | You're using an old link. Scan the QR code from the current run. |
| Phone can't load the page (Windows) | Make sure the Wi-Fi is a **Private** network and Python is allowed through the firewall (Windows step 4). To re-check: **Windows Security → Firewall & network protection → Allow an app through firewall → Python**. |
| Phone can't load the page (any OS) | Both devices must be on the same Wi-Fi. Public / hotel / conference Wi-Fi often blocks devices from talking to each other — turn on your **phone's hotspot**, connect the computer to it, restart the server, and scan again. |
| Buttons work but slides don't change | Click on the slideshow window so it has focus. |
| Wrong IP in the link (VPN, multiple adapters) | Disconnect the VPN, or find your Wi-Fi IP (`ipconfig` on Windows, `ipconfig getifaddr en0` on macOS) and replace the IP in the link by hand. |
| Audience can't open the Q&A page | They must be on the same Wi-Fi as your computer. If you're on your phone's hotspot, the audience can't reach it — use the venue Wi-Fi (if it allows devices to talk to each other). |
| Audience sees **"Please wait a few seconds"** | Each device can send one question every 5 seconds, to prevent spam. |
| Phone screen turns off mid-talk | Increase your phone's screen timeout before presenting. |
| Port already in use | Run on another port, e.g. `py server.py 9000`. |

## How it works

```
 Phone (browser)                       Computer
┌──────────────┐   HTTP over Wi-Fi  ┌──────────────────────────────────┐
│  index.html  │ ── POST /action ─▶ │ server.py                        │
│  buttons,    │ ◀─ GET /questions  │  checks token + whitelist        │
│  swipe, timer│                    │  keys.py:                        │──▶ key press
└──────────────┘                    │   macOS   → System Events        │
                                    │   Windows → user32 SendInput     │
                                    └──────────────────────────────────┘
 Audience phones                                    ▲
┌──────────────┐   POST /ask, /feedback (no token)  │
│  ask.html    │ ───────────────────────────────────┘  → saved to sessions/*.md
└──────────────┘
```

- **`server.py`**: a small `http.server` that serves the remote page and accepts whitelisted actions (`next`, `prev`, …). Requests without the random per-run token are rejected, and the phone can never send arbitrary keys or scripts.
- **`keys.py`**: presses the keys using only built-in OS features — AppleScript *System Events* on macOS, and the Win32 `SendInput` API (via `ctypes`) on Windows. Arrow/Home/End are sent as *extended* keys so Windows doesn't treat them as number-pad keys.
- **`index.html`**: the speaker's phone remote — buttons, swipe detection, haptics, the timer, and the Audience panel (questions + feedback summary).
- **`ask.html`**: the audience page — ask a question or give star-rating feedback.
- **`join.html`**: the projector page with a big "scan to ask" QR code (rendered as SVG).
- **`qr.py`**: a minimal, dependency-free QR code encoder (byte mode, error-correction level L, versions 1–5) that renders the link in the terminal with half-block characters, and as SVG for the projector page.

## Security note

Anyone who has **your remote link** (including its token) and is on the same network can change your slides and see questions, so don't share that link or the terminal QR code. The **audience link** (`/ask`) is public by design: it can only submit questions and feedback.

Audience input is treated as untrusted: it is length-limited, rate-limited per device, stripped of control characters before printing to your terminal, and only ever displayed as plain text (never HTML). The token changes every time the server restarts. Traffic is plain HTTP on your local network.
