"""Press presentation keys on macOS or Windows using only built-in OS facilities.

macOS:   AppleScript via `osascript` -> System Events (needs Accessibility permission).
Windows: user32 SendInput via ctypes (no permission needed).
"""
import ctypes
import subprocess
import sys

ACTIONS = ("next", "prev", "first", "last", "black", "exit")


class KeyPressError(Exception):
    """Raised with a human-readable hint when the OS refuses the key press."""


# ---------------------------------------------------------------------------------------------
# macOS
# ---------------------------------------------------------------------------------------------
# Key codes: 123 left, 124 right, 115 home, 119 end, 53 escape.
_MAC = {
    "next":  'key code 124',
    "prev":  'key code 123',
    "first": 'key code 115',
    "last":  'key code 119',
    "black": 'keystroke "b"',
    "exit":  'key code 53',
}


def _press_mac(action):
    script = f'tell application "System Events" to {_MAC[action]}'
    try:
        subprocess.run(["osascript", "-e", script], check=True, capture_output=True, timeout=5)
    except subprocess.CalledProcessError as e:
        raise KeyPressError(
            f"{e.stderr.decode(errors='ignore').strip()}\n"
            "    -> Grant Accessibility access to your terminal app "
            "(System Settings > Privacy & Security > Accessibility), then restart the server."
        ) from None


# ---------------------------------------------------------------------------------------------
# Windows
# ---------------------------------------------------------------------------------------------
# (virtual-key code, is_extended). Arrows/Home/End MUST be flagged as extended keys, or Windows
# treats them as numpad keys (which type digits when Num Lock is on).
_WIN = {
    "next":  (0x27, True),   # VK_RIGHT
    "prev":  (0x25, True),   # VK_LEFT
    "first": (0x24, True),   # VK_HOME
    "last":  (0x23, True),   # VK_END
    "black": (0x42, False),  # 'B'
    "exit":  (0x1B, False),  # VK_ESCAPE
}

# Explicit fixed-width types so the struct layout matches Windows x64/x86 exactly.
_ULONG_PTR = ctypes.c_size_t


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_uint16), ("wScan", ctypes.c_uint16), ("dwFlags", ctypes.c_uint32),
                ("time", ctypes.c_uint32), ("dwExtraInfo", _ULONG_PTR)]


class _MOUSEINPUT(ctypes.Structure):  # only here so the union has the right (largest) size
    _fields_ = [("dx", ctypes.c_int32), ("dy", ctypes.c_int32), ("mouseData", ctypes.c_uint32),
                ("dwFlags", ctypes.c_uint32), ("time", ctypes.c_uint32), ("dwExtraInfo", _ULONG_PTR)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", _KEYBDINPUT), ("mi", _MOUSEINPUT)]


class _INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_uint32), ("u", _INPUTUNION)]


_INPUT_KEYBOARD, _KEYEVENTF_EXTENDEDKEY, _KEYEVENTF_KEYUP = 1, 0x0001, 0x0002


def _press_windows(action):
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    vk, extended = _WIN[action]
    scan = user32.MapVirtualKeyW(vk, 0)  # MAPVK_VK_TO_VSC: some apps read scan codes
    base = _KEYEVENTF_EXTENDEDKEY if extended else 0
    events = (_INPUT * 2)()
    for i, flags in enumerate((base, base | _KEYEVENTF_KEYUP)):  # key down, key up
        events[i].type = _INPUT_KEYBOARD
        events[i].u.ki = _KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags)
    sent = user32.SendInput(2, events, ctypes.sizeof(_INPUT))
    if sent != 2:
        raise KeyPressError(
            f"SendInput delivered {sent}/2 events (error {ctypes.get_last_error()}).\n"
            "    -> If your slideshow app runs as Administrator, run this server as Administrator too."
        )


# ---------------------------------------------------------------------------------------------
def press(action: str) -> None:
    if action not in ACTIONS:
        raise ValueError(action)
    if sys.platform == "darwin":
        _press_mac(action)
    elif sys.platform == "win32":
        _press_windows(action)
    else:
        raise KeyPressError(f"Unsupported OS: {sys.platform} (macOS and Windows only).")


def enable_terminal_colors() -> None:
    """Make the QR code render on Windows consoles (ANSI colours + UTF-8 block characters)."""
    if sys.platform != "win32":
        return
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        k32 = ctypes.WinDLL("kernel32")
        handle = k32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if k32.GetConsoleMode(handle, ctypes.byref(mode)):
            k32.SetConsoleMode(handle, mode.value | 0x0004)  # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except (AttributeError, OSError):
        pass
