# Mobile Phone Presenter

Turn your phone into a wireless presentation clicker for your Mac — no app to install, no extra hardware, no Python packages.

Run a tiny server on your Mac, scan the QR code it prints with your phone, and tap big buttons to change slides. Works with **PDFs in Preview, Keynote, PowerPoint, Google Slides**, or anything else that uses the arrow keys.

![Remote controls: NEXT, PREV, First, Black, Last, timer, Esc](https://img.shields.io/badge/controls-next%20%7C%20prev%20%7C%20first%20%7C%20last%20%7C%20black%20%7C%20esc-2563eb)

## Features

- **Big NEXT / PREV buttons** plus swipe gestures (swipe left = next, swipe right = previous)
- **First / Last** slide, **Black** screen, and **Esc** to leave the slideshow
- **Presentation timer** on the phone
- **QR code in the terminal**: scan and go, no typing IP addresses
- **Haptic feedback** on every tap (and a double buzz if something fails)
- **Zero dependencies**: just Python's standard library and macOS built-ins
- **Token-protected**: other people on the Wi-Fi can't control your slides

## Requirements

- A Mac with **Python 3** (check with `python3 --version`; install from [python.org](https://www.python.org/downloads/) or `brew install python` if missing)
- A phone with a web browser (tested with Chrome on Android; any modern browser should work)
- The Mac and phone on the **same Wi-Fi network**

## Setup

### 1. Get the code

```bash
git clone https://github.com/SwastikShukla21/mobile-phone-presenter.git
cd mobile-phone-presenter
```

Or download the ZIP from GitHub (**Code → Download ZIP**) and unzip it.

### 2. Start the server

```bash
python3 server.py
```

You'll see a QR code and a link like `http://192.168.1.3:8765/?t=AbC123`.
Use a different port with `python3 server.py 9000`.

### 3. Allow keyboard control (one-time)

The first time you tap a button, macOS will ask to let your terminal control the computer. If it doesn't ask (or you dismissed it):

1. Open **System Settings → Privacy & Security → Accessibility**
2. Turn on the app you ran the server from (**Terminal**, **iTerm**, **VS Code**, …)
3. Restart the server

Until this is allowed, the phone shows **"✗ keystroke failed"**.

### 4. Connect your phone

Point your phone's camera at the QR code and open the link. The `?t=…` part of the link is a one-time access code — it changes every time you restart the server, so scan the new QR code each time.

### 5. Present

1. Open your presentation and start the slideshow (see below).
2. **Click once on the slideshow** so it's the focused window — the remote presses keys in whichever app is in front.
3. Tap **NEXT ▶** or swipe left.

Press `Ctrl+C` in the terminal to stop the server.

## Starting a slideshow

| App | How to start | Black works? |
|---|---|---|
| **Preview** (PDF) | **View → Slideshow** (`⌘⇧F`) | No |
| **Keynote** | **Play → Play Slideshow** (`⌥⌘P`) | Yes |
| **PowerPoint** | **Slide Show → Play from Start** (`⌘⇧↩`) | Yes |
| **Google Slides** | **Slideshow** button (`⌘↩`) | Yes |

## Controls

| Button | Key sent | Action |
|---|---|---|
| NEXT ▶ / swipe left | → | Next slide |
| ◀ PREV / swipe right | ← | Previous slide |
| ⏮ First | Home | First slide |
| Last ⏭ | End | Last slide |
| ⬛ Black | B | Black out the screen (Keynote / PowerPoint / Google Slides) |
| ✕ Esc | Esc | Exit the slideshow |
| ⏱ Timer | — | Elapsed time, shown only on your phone |

## Troubleshooting

| Problem | Fix |
|---|---|
| Phone shows **"✗ keystroke failed"** | Grant Accessibility permission (step 3), then restart the server. |
| Phone says **Forbidden** | You're using an old link. Scan the QR code from the current run. |
| Phone can't load the page at all | Make sure both devices are on the same Wi-Fi. Public / hotel / conference Wi-Fi often blocks devices from talking to each other — turn on your **phone's hotspot**, connect the Mac to it, restart the server, and scan again. Also check the macOS firewall isn't blocking Python. |
| Buttons work but slides don't change | Click on the slideshow window so it has focus. |
| Phone screen turns off mid-talk | Increase your phone's screen timeout before presenting. |
| Port already in use | Run on another port: `python3 server.py 9000`. |

## How it works

```
 Phone (browser)                     Mac
┌──────────────┐   HTTP over Wi-Fi  ┌─────────────────────────────┐
│  index.html  │ ── POST /action ─▶ │ server.py                   │
│  buttons,    │   {action, token}  │  checks token + whitelist   │
│  swipe, timer│                    │  osascript → System Events  │──▶ key press
└──────────────┘                    └─────────────────────────────┘
```

- **`server.py`**: a small `http.server` that serves the remote page and turns whitelisted actions (`next`, `prev`, …) into key presses using AppleScript's *System Events*. Requests without the random per-run token are rejected, and the phone can never send arbitrary keys or scripts.
- **`index.html`**: the phone remote — buttons, swipe detection, haptics, and the timer.
- **`qr.py`**: a minimal, dependency-free QR code encoder (byte mode, error-correction level L, versions 1–5) that renders the link in the terminal with half-block characters.

## Security note

Anyone who has the link (including its token) and is on the same network can change your slides, so don't share the link or QR code publicly. The token changes every time the server restarts. Traffic is plain HTTP on your local network.
