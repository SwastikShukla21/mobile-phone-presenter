"""Minimal dependency-free QR encoder for short strings (byte mode, ECC level L, versions 1-5).

Enough for a URL up to 106 bytes. Usage: print(qr.terminal("http://..."))
"""

# Per version (index = version): data codewords, EC codewords, alignment pattern centre (or None).
_SPEC = {1: (19, 7, None), 2: (34, 10, 18), 3: (55, 15, 22), 4: (80, 20, 26), 5: (108, 26, 30)}

# ---- GF(256) Reed-Solomon ------------------------------------------------------------------
_EXP, _LOG = [0] * 512, [0] * 256
_v = 1
for _i in range(255):
    _EXP[_i], _LOG[_v] = _v, _i
    _v <<= 1
    if _v & 0x100:
        _v ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _mul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _rs_remainder(data, n):
    gen = [1]
    for i in range(n):  # gen *= (x - alpha^i)
        gen = [a ^ _mul(b, _EXP[i]) for a, b in zip(gen + [0], [0] + gen)]
    rem = [0] * n
    for byte in data:
        factor = byte ^ rem[0]
        rem = rem[1:] + [0]
        for j in range(n):
            rem[j] ^= _mul(gen[j + 1], factor)
    return rem


# ---- Encoding --------------------------------------------------------------------------------
def _codewords(payload: bytes):
    for ver, (ndata, nec, _) in _SPEC.items():
        if len(payload) + 2 <= ndata:  # 4-bit mode + 8-bit count fits in 2 bytes of overhead
            break
    else:
        raise ValueError("text too long for this tiny QR encoder")
    bits = "0100" + format(len(payload), "08b") + "".join(format(b, "08b") for b in payload)
    bits += "0" * min(4, ndata * 8 - len(bits))
    bits += "0" * (-len(bits) % 8)
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    pad = [0xEC, 0x11]
    while len(data) < ndata:
        data.append(pad[(len(data) - len(bits) // 8) % 2])
    return ver, data + _rs_remainder(data, nec)


_MASKS = [
    lambda x, y: (x + y) % 2 == 0,
    lambda x, y: y % 2 == 0,
    lambda x, y: x % 3 == 0,
    lambda x, y: (x + y) % 3 == 0,
    lambda x, y: (x // 3 + y // 2) % 2 == 0,
    lambda x, y: x * y % 2 + x * y % 3 == 0,
    lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
]


def _build(ver, codewords, mask):
    size = ver * 4 + 17
    mod = [[False] * size for _ in range(size)]
    fn = [[False] * size for _ in range(size)]

    def put(x, y, dark):
        mod[y][x], fn[y][x] = dark, True

    for i in range(size):  # timing patterns
        put(6, i, i % 2 == 0)
        put(i, 6, i % 2 == 0)
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):  # finders + separators
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x, y = cx + dx, cy + dy
                if 0 <= x < size and 0 <= y < size:
                    put(x, y, max(abs(dx), abs(dy)) not in (2, 4))
    align = _SPEC[ver][2]
    if align:
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                put(align + dx, align + dy, max(abs(dx), abs(dy)) != 1)

    # format info (ECC level L = 01)
    data = (1 << 3) | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    fmt = ((data << 10) | rem) ^ 0x5412
    bit = lambda i: (fmt >> i) & 1 == 1
    for i in range(6):
        put(8, i, bit(i))
    put(8, 7, bit(6)); put(8, 8, bit(7)); put(7, 8, bit(8))
    for i in range(9, 15):
        put(14 - i, 8, bit(i))
    for i in range(8):
        put(size - 1 - i, 8, bit(i))
    for i in range(8, 15):
        put(8, size - 15 + i, bit(i))
    put(8, size - 8, True)  # dark module

    # zig-zag data placement
    i, total = 0, len(codewords) * 8
    right = size - 1
    while right >= 1:
        if right == 6:
            right = 5
        for vert in range(size):
            for j in range(2):
                x = right - j
                y = size - 1 - vert if ((right + 1) & 2) == 0 else vert
                if not fn[y][x] and i < total:
                    mod[y][x] = (codewords[i >> 3] >> (7 - (i & 7))) & 1 == 1
                    i += 1
        right -= 2

    m = _MASKS[mask]
    for y in range(size):
        for x in range(size):
            if not fn[y][x] and m(x, y):
                mod[y][x] = not mod[y][x]
    return mod


def _penalty(mod):
    size, score = len(mod), 0
    lines = ["".join("1" if c else "0" for c in row) for row in mod]
    lines += ["".join(lines[y][x] for y in range(size)) for x in range(size)]
    for line in lines:
        run = 1
        for a, b in zip(line, line[1:]):
            if a == b:
                run += 1
            else:
                score += run - 2 if run >= 5 else 0
                run = 1
        score += run - 2 if run >= 5 else 0
        padded = "0000" + line + "0000"
        score += 40 * (padded.count("10111010000") + padded.count("00001011101"))
    for y in range(size - 1):
        for x in range(size - 1):
            if mod[y][x] == mod[y][x + 1] == mod[y + 1][x] == mod[y + 1][x + 1]:
                score += 3
    dark = sum(map(sum, mod))
    score += 10 * (abs(dark * 20 - size * size * 10) // (size * size))
    return score


def matrix(text: str):
    ver, cw = _codewords(text.encode())
    return min((_build(ver, cw, m) for m in range(8)), key=_penalty)


def svg(text: str, quiet: int = 4) -> str:
    """Scalable SVG (one path, crisp edges): ideal for showing big on a projector."""
    mod = matrix(text)
    n = len(mod) + 2 * quiet
    path = "".join(f"M{x + quiet},{y + quiet}h1v1h-1z"
                   for y, row in enumerate(mod) for x, dark in enumerate(row) if dark)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" shape-rendering="crispEdges">'
            f'<rect width="{n}" height="{n}" fill="#fff"/><path d="{path}" fill="#000"/></svg>')


def terminal(text: str, quiet: int = 2) -> str:
    """Render as black-on-white half-block characters (2 modules per character row)."""
    mod = matrix(text)
    size = len(mod) + 2 * quiet
    get = lambda x, y: 0 <= y - quiet < len(mod) and 0 <= x - quiet < len(mod) and mod[y - quiet][x - quiet]
    out = []
    for y in range(0, size, 2):
        row = "".join(" ▀▄█"[get(x, y) + 2 * get(x, y + 1)] for x in range(size))
        out.append("  \033[30;107m" + row + "\033[0m")
    return "\n".join(out)
