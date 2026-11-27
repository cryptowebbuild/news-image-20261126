import math
import os
import random
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024

BG = (247, 243, 234)
INK = (22, 22, 24)
MUTED = (88, 84, 78)
RULE = (205, 198, 185)
DARK_RULE = (38, 36, 34)
CRIMSON = (178, 34, 34)
BLUE_OFF = (24, 80, 146)
GREEN_CONF = (22, 118, 66)
GRAY_REP = (92, 92, 96)
AMBER_CLAIM = (168, 92, 16)
GOLD = (214, 154, 42)
WHITE = (255, 255, 255)

REGION_COLORS = {
    "EUROPE": (26, 68, 134),
    "MIDDLE EAST": (196, 104, 24),
    "AFRICA": (118, 48, 128),
    "SOUTH ASIA": (22, 130, 88),
    "EAST ASIA": (182, 42, 42),
    "SE ASIA": (42, 136, 124),
    "OCEANIA": (22, 118, 68),
    "N. AMERICA": (24, 108, 164),
    "LATIN AMERICA": (164, 76, 38),
}


def _find_font(candidates):
    for p in candidates:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"None of fonts found: {candidates}")


SERIF_BOLD_PATH = _find_font([
    "C:/Windows/Fonts/georgiab.ttf",
    "C:/Windows/Fonts/timesbd.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
])
SERIF_ITAL_PATH = _find_font([
    "C:/Windows/Fonts/georgiai.ttf",
    "C:/Windows/Fonts/timesi.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
])
SANS_REG_PATH = _find_font([
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
])
SANS_BOLD_PATH = _find_font([
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
])

_FONT_CACHE = {}


def F(path, size):
    k = (path, size)
    if k not in _FONT_CACHE:
        _FONT_CACHE[k] = ImageFont.truetype(path, size)
    return _FONT_CACHE[k]


def _tw(draw, text, font):
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0]


def _th(draw, text, font):
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[3] - bb[1]


def _wrap(draw, text, font, max_w, max_lines=3):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        test = w if not cur else f"{cur} {w}"
        if _tw(draw, test, font) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and _tw(draw, last + "...", font) > max_w:
            last = " ".join(last.split()[:-1]) if " " in last else last[:-1]
        lines[-1] = (last + "...") if last else "..."
    return lines


def _draw_lines(draw, x, y, text, font, color, max_w, line_h, max_lines=3):
    lines = _wrap(draw, text, font, max_w, max_lines)
    for i, ln in enumerate(lines):
        draw.text((x, y + i * line_h), ln, font=font, fill=color)
    return y + len(lines) * line_h


def _grad_v(draw, x0, y0, x1, y1, c_top, c_bot):
    h = max(1, y1 - y0)
    for dy in range(h):
        t = dy / max(1, h - 1)
        r = int(c_top[0] * (1 - t) + c_bot[0] * t)
        g = int(c_top[1] * (1 - t) + c_bot[1] * t)
        b = int(c_top[2] * (1 - t) + c_bot[2] * t)
        draw.line([(x0, y0 + dy), (x1 - 1, y0 + dy)], fill=(r, g, b))


def _stipple(draw, x0, y0, x1, y1, seed, count, colors, size=1):
    rng = random.Random(seed)
    for _ in range(count):
        px = rng.randint(x0, x1 - 1)
        py = rng.randint(y0, y1 - 1)
        c = colors[rng.randint(0, len(colors) - 1)]
        if size <= 1:
            draw.point((px, py), fill=c)
        else:
            draw.ellipse([px, py, px + size, py + size], fill=c)


def _cert_badge(draw, x_right, y, cert):
    styles = {
        "OFFICIAL": ((236, 243, 253), BLUE_OFF, BLUE_OFF),
        "CONFIRMED": ((232, 246, 238), GREEN_CONF, GREEN_CONF),
        "REPORTED": ((242, 242, 244), GRAY_REP, GRAY_REP),
        "CLAIM": ((254, 244, 232), AMBER_CLAIM, AMBER_CLAIM),
    }
    bg, fg, bd = styles[cert]
    fnt = F(SANS_BOLD_PATH, 7)
    bw = _tw(draw, cert, fnt) + 8
    bh = 12
    draw.rounded_rectangle([x_right - bw, y, x_right, y + bh], radius=2, fill=bg, outline=bd, width=1)
    draw.text((x_right - bw + 4, y + 2), cert, font=fnt, fill=fg)


def _pin(draw, cx, cy, num, bg=CRIMSON, r=8, ring=WHITE):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=bg, outline=ring, width=1)
    fnt = F(SANS_BOLD_PATH, 8 if r >= 7 else 7)
    s = str(num)
    tw = _tw(draw, s, fnt)
    th = _th(draw, s, fnt)
    draw.text((cx - tw // 2, cy - th // 2 - 1), s, font=fnt, fill=WHITE)


def _ribbon(draw, x0, y0, text, bg=(18, 24, 34), fg=WHITE):
    fnt = F(SANS_BOLD_PATH, 8)
    bw = _tw(draw, text, fnt) + 10
    draw.rectangle([x0, y0, x0 + bw, y0 + 14], fill=bg)
    draw.text((x0 + 5, y0 + 2), text, font=fnt, fill=fg)


def _draw_parchment_grain(img):
    px = img.load()
    rng = random.Random(20261126)
    for y in range(0, H, 2):
        for x in range(0, W, 2):
            d = rng.randint(-3, 3)
            r, g, b = px[x, y]
            px[x, y] = (
                max(0, min(255, r + d)),
                max(0, min(255, g + d)),
                max(0, min(255, b + d)),
            )


def _pip(x, y, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-9) + x1):
            inside = not inside
    return inside


def _draw_dot_world_map(draw, x0, y0, x1, y1):
    # Clean crisp parchment-ocean dot-matrix world map
    draw.rectangle([x0, y0, x1, y1], fill=(238, 234, 224), outline=RULE, width=1)
    mw, mh = x1 - x0, y1 - y0
    land_polys = [
        # N. America + Greenland
        [(-168, 66), (-140, 71), (-96, 70), (-62, 54), (-52, 47), (-66, 44), (-74, 40), (-82, 26), (-92, 28), (-98, 22), (-90, 21), (-86, 15), (-80, 9), (-84, 8), (-94, 15), (-106, 20), (-115, 32), (-125, 48), (-138, 59)],
        [(-54, 82), (-22, 81), (-20, 70), (-44, 60), (-56, 68)],
        # S. America
        [(-79, 11), (-62, 10), (-35, -6), (-38, -16), (-42, -23), (-52, -33), (-65, -44), (-68, -55), (-75, -52), (-73, -36), (-71, -18), (-81, -5)],
        # Europe + UK + Scandinavia
        [(-10, 36), (-9, 43), (-3, 44), (-5, 48), (2, 51), (8, 54), (10, 58), (6, 60), (14, 68), (28, 71), (42, 68), (44, 44), (36, 46), (26, 40), (22, 37), (16, 40), (12, 44), (6, 43), (2, 39), (-5, 36)],
        [(-10, 51), (-6, 58), (2, 53), (-2, 50)],
        # Africa + Madagascar
        [(-17, 15), (-12, 28), (-5, 36), (11, 37), (25, 32), (33, 31), (40, 20), (44, 12), (51, 12), (42, -2), (40, -14), (34, -26), (26, -34), (18, -35), (14, -22), (12, -10), (9, 4), (-7, 5)],
        [(44, -12), (50, -14), (47, -25), (43, -23)],
        # Asia (Arabia, India, SE Asia, China, Siberia) + Japan + Indonesia
        [(35, 31), (36, 44), (48, 46), (52, 72), (105, 76), (175, 67), (165, 58), (144, 54), (138, 42), (129, 35), (123, 38), (121, 31), (116, 22), (108, 21), (109, 12), (104, 2), (100, 5), (98, 16), (91, 22), (85, 19), (78, 8), (72, 20), (67, 25), (56, 26), (48, 30), (50, 24), (58, 22), (52, 15), (44, 13), (36, 24)],
        [(130, 31), (135, 34), (141, 41), (145, 44), (141, 45), (136, 37), (130, 33)],
        [(96, 5), (106, -5), (115, -8), (118, 0), (104, 2)],
        # Australia + NZ
        [(114, -22), (130, -12), (143, -12), (153, -24), (149, -37), (138, -35), (126, -33), (115, -34)],
        [(166, -46), (173, -43), (178, -37), (174, -36), (170, -42)],
    ]

    step_x, step_y = 6, 6
    for gy in range(y0 + 5, y1 - 4, step_y):
        lat = 82.0 - ((gy - y0) / mh) * 144.0
        for gx in range(x0 + 5, x1 - 4, step_x):
            lon = -176.0 + ((gx - x0) / mw) * 352.0
            if any(_pip(lon, lat, poly) for poly in land_polys):
                draw.ellipse([gx - 2, gy - 2, gx + 2, gy + 2], fill=(154, 148, 136))

    def ll(lon, lat):
        px = x0 + int((lon + 176.0) / 352.0 * mw)
        py = y0 + int((82.0 - lat) / 144.0 * mh)
        return px, py

    pins = [
        (1, -74, 41, "N. AMERICA"),    # NY / East Coast Storm
        (2, 48, 29, "MIDDLE EAST"),    # Kuwait drones
        (3, 4, 51, "EUROPE"),          # Brussels EU summit
        (4, 31, 50, "EUROPE"),         # Kyiv/Odesa
        (5, 126, 39, "EAST ASIA"),     # Pyongyang
        (6, -96, 39, "N. AMERICA"),    # US tariff partners (offset west of NY)
        (7, 29, 1, "AFRICA"),          # E. DR Congo Ebola
        (8, 37, -1, "AFRICA"),         # Nairobi Kenya court
        (9, 100, 14, "SE ASIA"),       # Bangkok refinery
        (10, 114, 22, "EAST ASIA"),    # Hong Kong Tai Po 168
        (11, 148, -40, "OCEANIA"),     # Flinders Is Tasmania
        (12, 35, 31, "MIDDLE EAST"),   # Gaza / Israel Katz
        (13, 127, 37, "EAST ASIA"),    # Seoul BoK 3.25%
    ]
    for num, lon, lat, reg in pins:
        px, py = ll(lon, lat)
        _pin(draw, px, py, num, bg=REGION_COLORS[reg], r=6)


def _draw_hero1(draw, x0, y0, x1, y1):
    # Thanksgiving storm cuts power to ~1M US homes; Macy's 100th parade -> Sat 28 Nov
    _grad_v(draw, x0, y0, x1, y1, (24, 38, 62), (44, 62, 92))
    # Darkened city skyline windows (mostly unlit blackout!)
    rng = random.Random(1126)
    for bx in range(x0 + 12, x1 - 12, 22):
        bh = rng.randint(30, 56)
        draw.rectangle([bx, y1 - 18 - bh, bx + 18, y1 - 18], fill=(20, 28, 42))
        if bx % 44 == 0:
            draw.rectangle([bx + 4, y1 - 18 - bh + 8, bx + 7, y1 - 18 - bh + 12], fill=(242, 198, 72))
    # Wind-blown parade balloon tilted by gusts
    draw.ellipse([x0 + 150, y0 + 22, x0 + 226, y0 + 54], fill=CRIMSON, outline=WHITE)
    draw.line([(x0 + 180, y0 + 54), (x0 + 162, y1 - 18)], fill=WHITE, width=1)
    draw.line([(x0 + 206, y0 + 54), (x0 + 190, y1 - 18)], fill=WHITE, width=1)
    # Rain / gale streaks
    for rx in range(x0 + 18, x1 - 10, 26):
        draw.line([(rx, y0 + 14), (rx - 14, y0 + 48)], fill=(140, 178, 224), width=1)
    draw.rectangle([x0, y1 - 18, x1, y1], fill=(16, 22, 34))
    _ribbon(draw, x0 + 8, y0 + 6, "TOP STORY · ~1M POWER OUT", bg=CRIMSON)
    draw.text((x0 + 26, y1 - 15), "100TH MACY'S PARADE -> SAT 28 NOV", font=F(SANS_BOLD_PATH, 8), fill=GOLD)
    _pin(draw, x0 + 13, y1 - 11, 1, bg=REGION_COLORS["N. AMERICA"])


def _draw_hero2(draw, x0, y0, x1, y1):
    # Gulf war spillover map (Kuwait 2 Italians killed, Riyadh, Jazan Aramco 1 dead)
    _grad_v(draw, x0, y0, x1, y1, (206, 222, 232), (186, 206, 222))
    # Land shapes: Arabian Peninsula + Iran northeast + Red Sea + Persian Gulf
    draw.polygon([(x0, y0), (x1 - 45, y0), (x1 - 10, y0 + 45), (x1 - 55, y1), (x0 + 68, y1), (x0 + 16, y0 + 38)], fill=(232, 214, 172), outline=(176, 158, 120))
    draw.polygon([(x1 - 60, y0), (x1, y0), (x1, y0 + 55), (x1 - 24, y0 + 44)], fill=(214, 194, 152), outline=(176, 158, 120))
    draw.polygon([(x0, y0 + 30), (x0 + 16, y0 + 38), (x0 + 68, y1), (x0, y1)], fill=(224, 206, 166))
    # Flight/drone trajectory + blast in Kuwait & Jazan
    draw.line([(x1 - 30, y0 + 22), (x0 + 148, y0 + 24)], fill=CRIMSON, width=2)
    draw.ellipse([x0 + 142, y0 + 18, x0 + 154, y0 + 30], fill=CRIMSON)
    draw.ellipse([x0 + 74, y0 + 76, x0 + 84, y0 + 86], fill=(238, 118, 22))
    draw.text((x0 + 158, y0 + 18), "KUWAIT", font=F(SANS_BOLD_PATH, 8), fill=INK)
    draw.text((x0 + 114, y0 + 42), "RIYADH", font=F(SANS_BOLD_PATH, 7), fill=MUTED)
    draw.text((x0 + 88, y0 + 63), "JAZAN", font=F(SANS_BOLD_PATH, 8), fill=INK)
    _ribbon(draw, x0 + 8, y0 + 6, "KUWAIT: 2 KILLED", bg=CRIMSON)
    _ribbon(draw, x0 + 26, y1 - 17, "AIR-DEFENCE & JAZAN HITS", bg=(18, 24, 34))
    _pin(draw, x0 + 13, y1 - 11, 2, bg=REGION_COLORS["MIDDLE EAST"])


def _draw_hero3(draw, x0, y0, x1, y1):
    # EU 12-hr summit no budget deal (€1.6tn / ECB De Cos)
    _grad_v(draw, x0, y0, x1, y1, (226, 234, 244), (208, 220, 236))
    # EU ring of stars left
    cx, cy = x0 + 62, y0 + 50
    draw.ellipse([cx - 32, cy - 32, cx + 32, cy + 32], fill=(22, 58, 134), outline=WHITE)
    for a in range(0, 360, 30):
        rad = math.radians(a)
        sx, sy = int(cx + 21 * math.cos(rad)), int(cy + 21 * math.sin(rad))
        draw.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=GOLD)
    # 12-hour stalemate clock center
    kx, ky = x0 + 162, y0 + 48
    draw.ellipse([kx - 28, ky - 28, kx + 28, ky + 28], fill=WHITE, outline=DARK_RULE, width=2)
    draw.line([(kx, ky), (kx, ky - 18)], fill=CRIMSON, width=2)
    draw.line([(kx, ky), (kx + 12, ky + 8)], fill=INK, width=2)
    # ECB -> De Cos pill & €1.6tn badge
    _ribbon(draw, x1 - 92, y0 + 6, "ECB -> DE COS", bg=BLUE_OFF)
    _ribbon(draw, x0 + 28, y1 - 17, "€1.6TN BUDGET · NO DEAL", bg=CRIMSON)
    _pin(draw, x0 + 13, y1 - 11, 3, bg=REGION_COLORS["EUROPE"])


def _draw_mid_art(draw, num, reg, x0, y0, x1, y1):
    if num == 4:
        # Ukraine strikes & 2 grain ships hit near Odesa
        _grad_v(draw, x0, y0, x1, y1, (222, 234, 244), (58, 92, 128))
        draw.rectangle([x0, y0 + 36, x1, y1], fill=(38, 78, 118))
        for tx in (x0 + 50, x0 + 122):
            draw.polygon([(tx - 24, y0 + 34), (tx + 24, y0 + 34), (tx + 18, y0 + 44), (tx - 18, y0 + 44)], fill=(48, 52, 60))
            draw.ellipse([tx - 6, y0 + 14, tx + 10, y0 + 32], fill=(238, 96, 22))
        _ribbon(draw, x0, y0, "2 GRAIN SHIPS · 100KT", bg=DARK_RULE)
    elif num == 5:
        # Kim calls for tactical nukes
        _grad_v(draw, x0, y0, x1, y1, (30, 34, 48), (64, 42, 48))
        draw.line([(x0 + 28, y1 - 10), (x0 + 116, y0 + 22)], fill=(236, 238, 242), width=6)
        draw.ellipse([x0 + 112, y0 + 18, x0 + 122, y0 + 26], fill=CRIMSON)
        draw.ellipse([x0 + 140, y0 + 20, x0 + 168, y0 + 48], outline=(248, 182, 42), width=2)
        _ribbon(draw, x0, y0, "TACTICAL NUKES", bg=CRIMSON)
    elif num == 6:
        # US 14-economy tariff pushback
        _grad_v(draw, x0, y0, x1, y1, (230, 238, 246), (210, 224, 238))
        draw.rectangle([x0 + 18, y0 + 32, x0 + 72, y1 - 10], fill=BLUE_OFF)
        draw.rectangle([x0 + 22, y0 + 22, x0 + 42, y0 + 32], fill=CRIMSON)
        draw.rectangle([x0 + 46, y0 + 22, x0 + 68, y0 + 32], fill=GOLD)
        draw.text((x0 + 88, y0 + 18), "CHINA · BRAZIL", font=F(SANS_BOLD_PATH, 8), fill=CRIMSON)
        draw.text((x0 + 88, y0 + 32), "JAPAN REJECT", font=F(SANS_BOLD_PATH, 8), fill=INK)
        _ribbon(draw, x0, y0, "14 ECONOMIES PUSH BACK", bg=DARK_RULE)
    elif num == 7:
        # DR Congo Ebola passes 12,000
        _grad_v(draw, x0, y0, x1, y1, (238, 246, 240), (222, 236, 226))
        draw.polygon([(x0 + 18, y1 - 10), (x0 + 42, y0 + 22), (x0 + 66, y1 - 10)], fill=WHITE, outline=MUTED)
        draw.rectangle([x0 + 39, y0 + 34, x0 + 45, y0 + 46], fill=CRIMSON)
        draw.rectangle([x0 + 36, y0 + 37, x0 + 48, y0 + 43], fill=CRIMSON)
        draw.text((x0 + 76, y0 + 18), "12,021", font=F(SERIF_BOLD_PATH, 19), fill=CRIMSON)
        draw.text((x0 + 76, y0 + 41), "5,904 DEAD", font=F(SANS_BOLD_PATH, 8), fill=INK)
        _ribbon(draw, x0, y0, "EBOLA CASES", bg=REGION_COLORS["AFRICA"])
    elif num == 8:
        # Kenyan court halts US-backed Ebola site
        _grad_v(draw, x0, y0, x1, y1, (242, 238, 230), (228, 222, 212))
        draw.polygon([(x0 + 46, y0 + 18), (x0 + 18, y0 + 34), (x0 + 74, y0 + 34)], fill=BLUE_OFF)
        draw.rectangle([x0 + 24, y0 + 34, x0 + 68, y1 - 10], fill=WHITE, outline=INK)
        draw.rounded_rectangle([x0 + 84, y0 + 24, x1 - 12, y0 + 46], radius=2, fill=CRIMSON)
        draw.text((x0 + 94, y0 + 29), "HALTED", font=F(SANS_BOLD_PATH, 10), fill=WHITE)
        _ribbon(draw, x0, y0, "HIGH COURT RULING", bg=REGION_COLORS["AFRICA"])
    elif num == 9:
        # Bangkok Bangchak refinery blast
        _grad_v(draw, x0, y0, x1, y1, (44, 34, 34), (78, 44, 34))
        draw.rectangle([x0 + 24, y0 + 28, x0 + 42, y1 - 8], fill=(96, 102, 112))
        draw.rectangle([x0 + 48, y0 + 24, x0 + 64, y1 - 8], fill=(96, 102, 112))
        draw.ellipse([x0 + 56, y0 + 18, x0 + 92, y0 + 52], fill=(238, 92, 22))
        draw.ellipse([x0 + 64, y0 + 26, x0 + 84, y0 + 46], fill=(255, 214, 64))
        draw.text((x0 + 102, y0 + 22), "9 HURT", font=F(SERIF_BOLD_PATH, 15), fill=WHITE)
        draw.text((x0 + 102, y0 + 41), "4 UNITS SHUT", font=F(SANS_BOLD_PATH, 7), fill=GOLD)
        _ribbon(draw, x0, y0, "BANGCHAK BLAST", bg=CRIMSON)
    elif num == 10:
        # Hong Kong remembers 168 in Tai Po fire
        _grad_v(draw, x0, y0, x1, y1, (28, 32, 44), (48, 52, 66))
        for bx in (x0 + 26, x0 + 56):
            draw.rectangle([bx, y0 + 18, bx + 20, y1 - 8], fill=(70, 74, 86))
        draw.ellipse([x0 + 36, y1 - 20, x0 + 64, y1 - 6], fill=(252, 218, 92))
        draw.text((x0 + 94, y0 + 18), "168", font=F(SERIF_BOLD_PATH, 22), fill=WHITE)
        draw.text((x0 + 94, y0 + 43), "1-YR VIGIL", font=F(SANS_BOLD_PATH, 8), fill=GOLD)
        _ribbon(draw, x0, y0, "TAI PO FIRE MEMORIAL", bg=DARK_RULE)
    elif num == 11:
        # Flinders Island bushfire 14,000+ ha
        _grad_v(draw, x0, y0, x1, y1, (246, 232, 206), (232, 186, 130))
        for fx in range(x0 + 18, x0 + 150, 22):
            draw.polygon([(fx, y1 - 8), (fx + 9, y0 + 30), (fx + 18, y1 - 8)], fill=(224, 82, 20))
        draw.rounded_rectangle([x1 - 74, y0 + 4, x1 - 6, y0 + 19], radius=2, fill=CRIMSON)
        draw.text((x1 - 69, y0 + 7), "14,000+ HA", font=F(SANS_BOLD_PATH, 8), fill=WHITE)
        _ribbon(draw, x0, y0, "FLINDERS IS. FIRE", bg=REGION_COLORS["OCEANIA"])
    elif num == 12:
        # Katz warns 1M Gaza displacement
        _grad_v(draw, x0, y0, x1, y1, (244, 236, 224), (226, 212, 194))
        draw.text((x0 + 12, y0 + 18), "1,000,000", font=F(SERIF_BOLD_PATH, 18), fill=CRIMSON)
        draw.text((x0 + 12, y0 + 40), "AT RISK IF NO DISARM", font=F(SANS_BOLD_PATH, 8), fill=INK)
        _ribbon(draw, x0, y0, "KATZ WARNING · GAZA", bg=AMBER_CLAIM)
    elif num == 13:
        # Bank of Korea rate hike to 3.25%
        _grad_v(draw, x0, y0, x1, y1, (236, 242, 248), (220, 230, 242))
        for i, h_val in enumerate([16, 22, 30, 40]):
            bx0 = x0 + 22 + i * 16
            col = CRIMSON if i == 3 else BLUE_OFF
            draw.rectangle([bx0, y1 - 10 - h_val, bx0 + 11, y1 - 10], fill=col)
        draw.text((x0 + 96, y0 + 18), "3.25%", font=F(SERIF_BOLD_PATH, 20), fill=BLUE_OFF)
        draw.text((x0 + 96, y0 + 42), "+25 BPS · 5–2", font=F(SANS_BOLD_PATH, 8), fill=INK)
        _ribbon(draw, x0, y0, "BANK OF KOREA", bg=BLUE_OFF)

    _pin(draw, x1 - 13, y1 - 12, num, bg=REGION_COLORS[reg], r=7)


def main():
    img = Image.new("RGB", (W, H), BG)
    _draw_parchment_grain(img)
    draw = ImageDraw.Draw(img)

    # Top bar
    draw.text((14, 10), "THE WORLD IN ONE DAY", font=F(SANS_BOLD_PATH, 9), fill=MUTED)
    tr = "41 STORIES · 9 REGIONS · ALL FROM THURSDAY 26 NOVEMBER 2026"
    draw.text((1010 - _tw(draw, tr, F(SANS_BOLD_PATH, 9)), 10), tr, font=F(SANS_BOLD_PATH, 9), fill=CRIMSON)
    draw.line([(14, 24), (1010, 24)], fill=DARK_RULE, width=2)

    # Masthead
    m_txt = "Thursday 26 November 2026"
    m_f = F(SERIF_BOLD_PATH, 45)
    draw.text(((W - _tw(draw, m_txt, m_f)) // 2, 27), m_txt, font=m_f, fill=INK)
    sub = "Storm cuts power to ~1m Americans & delays Macy's · Drones kill two Italians in Kuwait · EU summit ends with no deal"
    sub_f = F(SERIF_ITAL_PATH, 12)
    draw.text(((W - _tw(draw, sub, sub_f)) // 2, 79), sub, font=sub_f, fill=MUTED)

    # 6 KPI metrics
    kpis = [
        ("~1m", "US homes lose power; Macy's -> Sat (1)", CRIMSON),
        ("2", "Italian technicians killed in Kuwait (2)", CRIMSON),
        ("€1.6tn", "EU summit ends without budget deal (3)", BLUE_OFF),
        ("12,021", "DR Congo Ebola cases; 5,904 dead (7)", CRIMSON),
        ("3.25%", "Bank of Korea raises rate +25 bps (13)", BLUE_OFF),
        ("77,000", "UK net migration falls to 29-yr low (14)", GREEN_CONF),
    ]
    tot_w = 996
    kw = tot_w / 6.0
    for i, (num_s, desc, col) in enumerate(kpis):
        kx = int(14 + i * kw)
        if i > 0:
            draw.line([(kx - 6, 98), (kx - 6, 134)], fill=RULE, width=1)
        draw.text((kx, 97), num_s, font=F(SERIF_BOLD_PATH, 18), fill=col)
        _draw_lines(draw, kx, 118, desc, F(SANS_REG_PATH, 8), MUTED, int(kw - 10), 9, 2)

    # Briefs (#14..#41 -> 28 concise briefs -> 41 stories total)
    briefs = [
        (14, "EUROPE", "London:", "UK net migration falls 62% to 77,000, lowest since 1997 (ONS)"),
        (15, "EUROPE", "Paris:", "Appeal court orders Gerard Depardieu trial over 2018 case (CBS)"),
        (16, "EUROPE", "Paris:", "Surprise Eurostar walkout cancels cross-Channel trains (DW)"),
        (17, "EUROPE", "Brussels:", "Eldridge consortium signs ~$10bn swap for Lukoil foreign assets (CNN)"),
        (18, "AFRICA", "Giza:", "Driver detained after Cairo tanker blaze that killed 31 (Sky)"),
        (19, "MIDDLE EAST", "Jazan:", "Projectile strikes Saudi Aramco refinery, killing 1 Nepalese (SPA)"),
        (20, "MIDDLE EAST", "Ankara:", "Erdogan ratifies Pakistan–Saudi–Turkey joint defense pact (AP)"),
        (21, "LATIN AMERICA", "Caracas:", "Venezuela discloses $237.5bn public debt ahead of restructuring (FT)"),
        (22, "AFRICA", "Edo:", "Gunfire erupts near Peter Obi campaign convoy in Benin City (Channels)"),
        (23, "SOUTH ASIA", "Dhaka:", "Police fire tear gas at protests; 400+ RMG closures noted (Dhaka Trib.)"),
        (24, "N. AMERICA", "Washington:", "US lawmakers challenge Eldridge Lukoil swap structure (AP)"),
        (25, "EAST ASIA", "Beijing:", "China warns of 'necessary measures' over US 14-econ tariffs (SCMP)"),
        (26, "LATIN AMERICA", "Brasília:", "Brazil rejects US excess-capacity tariff premise (Reuters)"),
        (27, "EAST ASIA", "Tokyo:", "Japan protests proposed Section 301 auto/chip duties (JT)"),
        (28, "AFRICA", "Bissau:", "Military junta postpones national elections until 2028 (AFP)"),
        (29, "N. AMERICA", "New York:", "1,300+ US Thanksgiving holiday flights delayed or cancelled (FAA)"),
        (30, "SE ASIA", "Singapore:", "Officials probe AI server diversion across 4 SE Asian states (FT)"),
        (31, "OCEANIA", "Canberra:", "Australia faces warnings it will miss 2035 emissions goal (ABC)"),
        (32, "SOUTH ASIA", "New Delhi:", "India marks 18th anniversary of 26/11 Mumbai attacks (Hindu)"),
        (33, "LATIN AMERICA", "Buenos Aires:", "Argentina enters technical recession as output shrinks (MercoPress)"),
        (34, "EUROPE", "Ibiza:", "Diesel cargo vessel sinks off coast; one crewman killed (EFE)"),
        (35, "AFRICA", "Conakry:", "Guinea authorities launch emergency waste-clearance drive (Reuters)"),
        (36, "SE ASIA", "Bogor:", "West Java mine flood recovery reaches 13 dead, 13 missing (Basarnas)"),
        (37, "SOUTH ASIA", "Kathmandu:", "Nepal moves to declare 4,000 missing flood victims dead (AP)"),
        (38, "AFRICA", "Nairobi:", "Kenyan court convicts cult leader over terrorism charges (Nation)"),
        (39, "MIDDLE EAST", "Duhok:", "Thousands protest Baghdad oil export arrangement (Rudaw)"),
        (40, "EAST ASIA", "Seoul:", "Kospi rebounds +0.4% after Bank of Korea rate clarity (Yonhap)"),
        (41, "EUROPE", "Frankfurt:", "ECB pick Hernandez de Cos pledges price stability focus (Reuters)"),
    ]

    counts = {k: 0 for k in REGION_COLORS}
    hero_regs = ["N. AMERICA", "MIDDLE EAST", "EUROPE"]
    card_regs = [
        "EUROPE", "EAST ASIA", "N. AMERICA", "AFRICA", "AFRICA",
        "SE ASIA", "EAST ASIA", "OCEANIA", "MIDDLE EAST", "EAST ASIA",
    ]
    for r in hero_regs + card_regs:
        counts[r] += 1
    for _, r, _, _ in briefs:
        counts[r] += 1

    segs = [(k, counts[k], REGION_COLORS[k]) for k in REGION_COLORS if counts[k] > 0]
    ry0, ry1 = 140, 154
    cur_x = 14
    f_seg = F(SANS_BOLD_PATH, 8)
    short_map = {
        "EUROPE": "EUROPE",
        "MIDDLE EAST": "M. EAST",
        "AFRICA": "AFRICA",
        "SOUTH ASIA": "S.ASIA",
        "EAST ASIA": "E.ASIA",
        "SE ASIA": "SEA",
        "OCEANIA": "OCE",
        "N. AMERICA": "N.AMER",
        "LATIN AMERICA": "LAT.AM",
    }
    for idx, (lbl, cnt, col) in enumerate(segs):
        sw = int(round(tot_w * (cnt / 41.0))) if idx < len(segs) - 1 else (1010 - cur_x)
        draw.rectangle([cur_x, ry0, cur_x + sw - 1, ry1], fill=col)
        s_txt = f"{lbl} {cnt}" if sw > 90 else f"{short_map.get(lbl, lbl)} {cnt}"
        tw = _tw(draw, s_txt, f_seg)
        if tw + 2 < sw:
            draw.text((cur_x + (sw - tw) // 2, ry0 + 2), s_txt, font=f_seg, fill=WHITE)
        cur_x += sw

    # THE DAY IN UTC ribbon
    draw.rectangle([14, 158, 108, 173], fill=INK)
    draw.text((21, 160), "THE DAY IN UTC", font=F(SANS_BOLD_PATH, 8), fill=GOLD)
    draw.rectangle([108, 158, 1010, 173], fill=(238, 232, 220), outline=RULE)
    ticks = [
        ("00:51", "BoK hikes 3.25%"),
        ("05:01", "Kim nuke call"),
        ("07:46", "Ebola >12k"),
        ("10:51", "Odesa ships hit"),
        ("13:23", "Katz Gaza threat"),
        ("15:19", "Kuwait 2 killed"),
        ("23:35", "EU no deal"),
    ]
    tx = 116
    for tm, ev in ticks:
        draw.text((tx, 160), tm, font=F(SANS_BOLD_PATH, 8), fill=CRIMSON)
        tx += _tw(draw, tm, F(SANS_BOLD_PATH, 8)) + 3
        draw.text((tx, 160), ev, font=F(SANS_REG_PATH, 8), fill=INK)
        tx += _tw(draw, ev, F(SANS_REG_PATH, 8)) + 12

    # Top 3 Heroes with WHY IT MATTERS
    heroes = [
        (
            1, _draw_hero1, "N. AMERICA", "NEW YORK · WEATHER", "CONFIRMED",
            "Thanksgiving storm hits ~1m homes; Macy's delayed",
            "Floods & gales lash both coasts; 100th NYC parade postponed for 1st time to Sat Nov 28. BBC · CBS",
            "Over 1,300 US holiday flights cancelled or snared.",
        ),
        (
            2, _draw_hero2, "MIDDLE EAST", "KUWAIT · IRAN WAR", "CONFIRMED",
            "Drone attack kills two Italian technicians in Kuwait",
            "Rheinmetall radar staff killed at Kuwait site; Iran denies role. Jazan Aramco hit kills 1. BBC · Esteri",
            "Conflict spills directly onto Gulf Western contractors.",
        ),
        (
            3, _draw_hero3, "EUROPE", "BRUSSELS · EU SUMMIT", "OFFICIAL",
            "EU leaders end 12-hr summit with no budget deal",
            "Talks stall on €1.6tn 2028–34 budget & Ukraine loan; Spain's Hernandez de Cos picked for ECB. Reuters",
            "Deep German–net-recipient split freezes EU spending.",
        ),
    ]
    hc_w = 324
    hc_gap = 12
    hy0 = 179
    art_h = 98
    for idx, (num, fn, reg, loc, cert, hd, dk, wim) in enumerate(heroes):
        hx = 14 + idx * (hc_w + hc_gap)
        fn(draw, hx, hy0, hx + hc_w, hy0 + art_h)
        my = hy0 + art_h + 4
        draw.text((hx, my), loc, font=F(SANS_BOLD_PATH, 8), fill=REGION_COLORS[reg])
        _cert_badge(draw, hx + hc_w, my - 1, cert)
        ny = _draw_lines(draw, hx, my + 12, hd, F(SERIF_BOLD_PATH, 14), INK, hc_w, 16, 2)
        _draw_lines(draw, hx, ny + 2, dk, F(SANS_REG_PATH, 8), MUTED, hc_w, 10, 2)
        draw.text((hx, hy0 + art_h + 74), "WHY IT MATTERS", font=F(SANS_BOLD_PATH, 7), fill=CRIMSON)
        draw.text((hx + 72, hy0 + art_h + 74), wim, font=F(SANS_REG_PATH, 8), fill=INK)

    # 10 Mid Cards (2 x 5 -> #4..#13)
    draw.line([(14, 369), (1010, 369)], fill=DARK_RULE, width=1)
    cards = [
        (4, "EUROPE", "KYIV · ODESA", "CONFIRMED", "Russian strikes hit Kyiv & two grain ships", "Hits across 7 oblasts & 100kt grain ships. Pravda"),
        (5, "EAST ASIA", "PYONGYANG", "OFFICIAL", "Kim calls for wider tactical nuke rollout", "Denying nuclear status is 'war declaration'. KCNA"),
        (6, "N. AMERICA", "WASHINGTON · TRADE", "CONFIRMED", "Partners push back at US 14-econ tariff plan", "China, Japan & Brazil reject Section 301. Guardian"),
        (7, "AFRICA", "EASTERN DR CONGO", "OFFICIAL", "DR Congo Ebola cases pass 12,000", "12,021 confirmed & 5,904 dead; staff flee. Reuters"),
        (8, "AFRICA", "NAIROBI · KENYA", "OFFICIAL", "Kenyan court halts US-backed quarantine site", "Judges rule Ebola site breaches charter. Reuters"),
        (9, "SE ASIA", "BANGKOK · ENERGY", "CONFIRMED", "Blast & fire rock Bangchak refinery; 9 hurt", "Heat exchanger bursts; 4 units shut. Bangkok Post"),
        (10, "EAST ASIA", "HONG KONG", "CONFIRMED", "Hong Kong marks 1 yr since Tai Po fire", "Flowers laid for 168 Wang Fuk Court dead. SCMP"),
        (11, "OCEANIA", "TASMANIA · FIRE", "CONFIRMED", "Bushfire razes homes on Flinders Island", "14,000+ ha burned; 10m flames evacuate. ABC"),
        (12, "MIDDLE EAST", "GAZA · CONFLICT", "OFFICIAL", "Israel threatens to displace 1m Gazans", "Katz warns offensive unless Hamas disarms. F24"),
        (13, "EAST ASIA", "SEOUL · ECONOMY", "OFFICIAL", "Bank of Korea raises base rate to 3.25%", "+25-bp hike on AI boom; 2026 forecast 3.9%. BOK"),
    ]
    cw = 191
    c_gap = 10
    c_art_h = 54
    row_ys = [374, 496]
    for idx, (num, reg, loc, cert, hd, dk) in enumerate(cards):
        r_idx = idx // 5
        c_idx = idx % 5
        cx = 14 + c_idx * (cw + c_gap)
        cy = row_ys[r_idx]
        _draw_mid_art(draw, num, reg, cx, cy, cx + cw, cy + c_art_h)
        ty = cy + c_art_h + 4
        draw.text((cx, ty), loc, font=F(SANS_BOLD_PATH, 7), fill=REGION_COLORS[reg])
        _cert_badge(draw, cx + cw, ty - 1, cert)
        ny = _draw_lines(draw, cx, ty + 10, hd, F(SERIF_BOLD_PATH, 11), INK, cw, 12, 2)
        _draw_lines(draw, cx, ny + 2, dk, F(SANS_REG_PATH, 8), MUTED, cw, 10, 2)

    # Bottom section: Dot-matrix map + 28 concise sourced briefs (#14..#41)
    by0 = 620
    draw.line([(14, by0 - 4), (1010, by0 - 4)], fill=DARK_RULE, width=1)
    draw.text((14, by0 + 1), "WHERE IT HAPPENED · PINS 1–13 BY REGION", font=F(SANS_BOLD_PATH, 9), fill=INK)
    _draw_dot_world_map(draw, 14, by0 + 16, 332, 858)

    # Region legend 3x3 neatly under map
    for idx, (lbl, cnt, col) in enumerate(segs):
        lx = 14 + (idx % 3) * 107
        ly = 865 + (idx // 3) * 14
        draw.rectangle([lx, ly + 1, lx + 8, ly + 9], fill=col)
        short = lbl.replace("MIDDLE EAST", "M. EAST").replace("LATIN AMERICA", "LAT. AM.").replace("SOUTH ASIA", "S. ASIA").replace("EAST ASIA", "E. ASIA").replace("N. AMERICA", "N. AMER.")
        draw.text((lx + 11, ly), f"{short} {cnt}", font=F(SANS_BOLD_PATH, 7), fill=INK)

    # Right 28 Briefs (#14..#41 -> 14 per col)
    draw.text((344, by0 + 1), "ALSO ON THURSDAY 26 NOVEMBER — 28 MORE SOURCED STORIES", font=F(SANS_BOLD_PATH, 9), fill=INK)
    col_x = [344, 682]
    f_num = F(SANS_BOLD_PATH, 7)
    f_loc = F(SANS_BOLD_PATH, 8)
    f_txt = F(SANS_REG_PATH, 8)
    for idx, (num, reg, loc, txt) in enumerate(briefs):
        col_i = 0 if idx < 14 else 1
        row_i = idx if idx < 14 else idx - 14
        bx = col_x[col_i]
        by = by0 + 18 + row_i * 20
        draw.rectangle([bx, by + 1, bx + 14, by + 13], fill=REGION_COLORS[reg])
        ns = str(num)
        draw.text((bx + (14 - _tw(draw, ns, f_num)) // 2, by + 2), ns, font=f_num, fill=WHITE)
        draw.text((bx + 18, by + 2), loc, font=f_loc, fill=INK)
        lw = _tw(draw, loc, f_loc)
        _draw_lines(draw, bx + 22 + lw, by + 2, txt, f_txt, MUTED, 304 - lw, 10, 1)

    # DATE CHECK & HOW SURE footer
    dc_y0, dc_y1 = 916, 962
    draw.rectangle([14, dc_y0, 1010, dc_y1], fill=(241, 234, 224), outline=RULE)
    draw.rectangle([14, dc_y0, 19, dc_y1], fill=CRIMSON)
    draw.text((26, dc_y0 + 5), "DATE CHECK:", font=F(SANS_BOLD_PATH, 8), fill=CRIMSON)
    dc_body = (
        "Every story above broke or stepped forward on Thursday 26 Nov 2026 (UTC). Prior-day context only where noted: "
        "Macy's weather storm escalated Thu (parade shifted to Sat 28); US 301 plan (25 Nov) drew Thu foreign pushback; Giza crash (25 Nov) saw Thu driver arrest; Bogor mine flood (23 Nov) rescue reached 13 dead Thu."
    )
    _draw_lines(draw, 94, dc_y0 + 5, dc_body, F(SANS_REG_PATH, 8), INK, 906, 11, 3)

    lx = 14
    draw.text((lx, 967), "HOW SURE:", font=F(SANS_BOLD_PATH, 8), fill=INK)
    lx += _tw(draw, "HOW SURE:", F(SANS_BOLD_PATH, 8)) + 6
    for cert, desc, bd_c in [
        ("OFFICIAL", "government, court or central bank", BLUE_OFF),
        ("CONFIRMED", "2+ major news outlets", GREEN_CONF),
        ("REPORTED", "single outlet", GRAY_REP),
        ("CLAIM", "one-sided account", AMBER_CLAIM),
    ]:
        draw.text((lx, 967), cert, font=F(SANS_BOLD_PATH, 8), fill=bd_c)
        lx += _tw(draw, cert, F(SANS_BOLD_PATH, 8)) + 4
        draw.text((lx, 967), desc + "   ", font=F(SANS_REG_PATH, 8), fill=MUTED)
        lx += _tw(draw, desc + "   ", F(SANS_REG_PATH, 8)) + 4

    draw.text((14, 982), "SOURCES: REUTERS · AP · BBC · CBS · AFP · DW · ABC · SCMP · BOK · ONS · KCNA · BANGKOK POST · PRAVDA · CHANNELS · SPA", font=F(SANS_BOLD_PATH, 7), fill=MUTED)
    rt = "Original vector code art & dot-matrix map · no photos"
    draw.text((1010 - _tw(draw, rt, F(SANS_REG_PATH, 7)), 982), rt, font=F(SANS_REG_PATH, 7), fill=MUTED)

    draw.rectangle([0, 998, W, H], fill=INK)
    draw.text((14, 1005), "THE WORLD IN ONE DAY · BUILT FOR MAKE.FUN", font=F(SANS_BOLD_PATH, 8), fill=WHITE)
    fr = "THURSDAY 26 NOVEMBER 2026 · ONE DAY, ONE PAGE"
    draw.text((1010 - _tw(draw, fr, F(SANS_BOLD_PATH, 8)), 1005), fr, font=F(SANS_BOLD_PATH, 8), fill=GOLD)

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img.save(out_path, format="PNG", optimize=True)
    print(f"Generated news-26 v1 {out_path}: {os.path.getsize(out_path)} bytes")


if __name__ == "__main__":
    main()
