"""
Line-icon set for Bayan Pro.

Every icon is a list of polylines on a 24 x 24 grid (y grows downward, like SVG).
Each polyline is (closed: bool, [(x, y), ...]).  No external fonts or images are needed:
the app draws them with Kivy `Line`, so they follow the theme colour and scale crisply.
"""
import math


def _circle(cx, cy, r, n=40):
    return (True, [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n))
                   for i in range(n)])


def _arc(cx, cy, r, a0, a1, n=24):
    """Angles in degrees, 0 = 3 o'clock, increasing clockwise (y-down grid)."""
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return (False, pts)


def _rrect(x, y, w, h, r=2.0, n=6):
    r = min(r, w / 2, h / 2)
    pts = []
    corners = ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180))
    for cx, cy, a0 in corners:
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return (True, pts)


def _ellipse(cx, cy, rx, ry, n=40):
    return (True, [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n))
                   for i in range(n)])


def _crescent():
    """Moon: big circle arc + inner arc, both through the same two end points."""
    p1, p2, r_in = (21.0, 12.79), (11.21, 3.0), 7.0
    a_out1 = math.degrees(math.atan2(p2[1] - 12, p2[0] - 12))
    a_out2 = math.degrees(math.atan2(p1[1] - 12, p1[0] - 12))
    if a_out1 < 0:
        a_out1 += 360
    if a_out2 < 0:
        a_out2 += 360
    d_out = ((a_out2 - a_out1) % 360) - 360          # long way round, counter-clockwise
    outer = [(12 + 9 * math.cos(math.radians(a_out1 + d_out * i / 40)),
              12 + 9 * math.sin(math.radians(a_out1 + d_out * i / 40))) for i in range(41)]
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    d = math.hypot(dx, dy)
    h = math.sqrt(max(r_in * r_in - (d / 2) ** 2, 0))
    nx, ny = -dy / d, dx / d
    cands = [(mx + nx * h, my + ny * h), (mx - nx * h, my - ny * h)]
    cx, cy = max(cands, key=lambda c: math.hypot(c[0] - 12, c[1] - 12))   # centre on the far side
    a1 = math.degrees(math.atan2(p1[1] - cy, p1[0] - cx))
    a2 = math.degrees(math.atan2(p2[1] - cy, p2[0] - cx))
    best = None
    for delta in ((a2 - a1) % 360, -((a1 - a2) % 360)):
        pts = [(cx + r_in * math.cos(math.radians(a1 + delta * i / 24)),
                cy + r_in * math.sin(math.radians(a1 + delta * i / 24))) for i in range(25)]
        m = pts[12]
        score = math.hypot(m[0] - 12, m[1] - 12)
        if best is None or score < best[0]:
            best = (score, pts)
    return (True, outer + best[1][1:-1])


def _l(*pts):
    return (False, list(pts))


def _g(*pts):
    return (True, list(pts))


ICONS = {
    "logo": [_rrect(3.5, 3.5, 17, 17, 5), _l((8, 9.5), (16, 9.5)), _l((8, 14.5), (16, 14.5))],
    "calc": [_rrect(5, 3, 14, 18, 2.6), _rrect(8, 6.2, 8, 3.6, 0.9),
             _l((9, 13.8), (9.01, 13.8)), _l((12, 13.8), (12.01, 13.8)), _l((15, 13.8), (15.01, 13.8)),
             _l((9, 17.2), (9.01, 17.2)), _l((12, 17.2), (12.01, 17.2)), _l((15, 17.2), (15.01, 17.2))],
    "sigma": [_l((18, 5), (6, 5), (12, 12), (6, 19), (18, 19))],
    "code": [_l((8, 7), (3, 12), (8, 17)), _l((16, 7), (21, 12), (16, 17)), _l((13.5, 5), (10.5, 19))],
    "swap": [_l((4, 8), (20, 8)), _l((16, 4), (20, 8), (16, 12)),
             _l((20, 16), (4, 16)), _l((8, 12), (4, 16), (8, 20))],
    "clock": [_circle(12, 12, 8.5), _l((12, 7), (12, 12), (15.5, 14))],
    "contrast": [_circle(12, 12, 8.5), _l((12, 3.5), (12, 20.5)),
                 _l((12, 7.5), (17.8, 7.5)), _l((12, 12), (20.5, 12)), _l((12, 16.5), (17.8, 16.5))],
    "sliders": [_l((4, 7), (6.8, 7)), _l((11.2, 7), (20, 7)), _circle(9, 7, 2.2),
                _l((4, 17), (12.8, 17)), _l((17.2, 17), (20, 17)), _circle(15, 17, 2.2)],
    "search": [_circle(10.5, 10.5, 6.5), _l((15.3, 15.3), (20, 20))],
    "x": [_l((6, 6), (18, 18)), _l((18, 6), (6, 18))],
    "copy": [_rrect(9, 9, 11, 11, 2.2),
             _l((9, 15), (6.8, 15), (5, 13.2), (5, 6.8), (6.8, 5), (13.2, 5), (15, 6.8), (15, 9))],
    "export": [_l((12, 4), (12, 15)), _l((7.5, 10.5), (12, 15), (16.5, 10.5)),
               _l((4, 17), (4, 20), (20, 20), (20, 17))],
    "import": [_l((12, 15), (12, 4)), _l((7.5, 8.5), (12, 4), (16.5, 8.5)),
               _l((4, 17), (4, 20), (20, 20), (20, 17))],
    "plus": [_l((12, 5), (12, 19)), _l((5, 12), (19, 12))],
    "check": [_l((5, 12.5), (10, 17.5), (19, 7))],
    "chevron": [_l((9, 5), (16, 12), (9, 19))],
    "arrow_l": [_l((19, 12), (5, 12)), _l((11, 6), (5, 12), (11, 18))],
    "arrow_r": [_l((5, 12), (19, 12)), _l((13, 6), (19, 12), (13, 18))],
    "book": [_l((12, 6), (12, 20)),
             _l((12, 6), (9, 4.6), (4, 4.6), (4, 18), (9, 18), (12, 20)),
             _l((12, 6), (15, 4.6), (20, 4.6), (20, 18), (15, 18), (12, 20))],
    "edit": [_g((4, 20), (5, 15.5), (16, 4.5), (19.5, 8), (8.5, 19)), _l((13.8, 6.8), (17.2, 10.2))],
    "ledger": [_rrect(4, 4, 16, 16, 2.4), _l((4, 9.5), (20, 9.5)), _l((4, 14.8), (20, 14.8)), _l((10, 9.5), (10, 20))],
    "tree": [_rrect(3.5, 3.5, 6, 5, 1.2), _rrect(14, 9.5, 6.5, 5, 1.2), _rrect(14, 15.5, 6.5, 5, 1.2),
             _l((6.5, 8.5), (6.5, 18), (14, 18)), _l((6.5, 12), (14, 12))],
    "doc": [_g((6, 3), (14, 3), (19, 8), (19, 21), (6, 21)), _l((14, 3), (14, 8), (19, 8)),
            _l((9, 13), (16, 13)), _l((9, 17), (14, 17))],
    "box": [_l((12, 3), (20, 7.5), (20, 16.5), (12, 21), (4, 16.5), (4, 7.5), (12, 3)),
            _l((4, 7.5), (12, 12), (20, 7.5)), _l((12, 12), (12, 21))],
    "trend_up": [_l((3, 17), (9, 11), (13, 15), (21, 6)), _l((15.5, 6), (21, 6), (21, 11.5))],
    "trend_down": [_l((3, 7), (9, 13), (13, 9), (21, 18)), _l((15.5, 18), (21, 18), (21, 12.5))],
    "target": [_circle(12, 12, 9), _circle(12, 12, 5), _circle(12, 12, 1.1)],
    "receipt": [_l((6, 3), (18, 3), (18, 21), (15, 19), (12, 21), (9, 19), (6, 21), (6, 3)),
                _l((9, 8), (15, 8)), _l((9, 12), (15, 12))],
    "list": [_l((9.5, 6), (20, 6)), _l((9.5, 12), (20, 12)), _l((9.5, 18), (20, 18)),
             _l((4.5, 6), (4.51, 6)), _l((4.5, 12), (4.51, 12)), _l((4.5, 18), (4.51, 18))],
    "type": [_l((5, 7), (5, 4.5), (19, 4.5), (19, 7)), _l((12, 4.5), (12, 19.5)), _l((9, 19.5), (15, 19.5))],
    "percent": [_circle(7.2, 7.2, 2.6), _circle(16.8, 16.8, 2.6), _l((19, 5), (5, 19))],
    "scale": [_l((12, 4), (12, 20)), _l((7, 20), (17, 20)), _l((4.5, 7), (19.5, 7)),
              _l((4.5, 7), (2.5, 13.5), (6.5, 13.5), (4.5, 7)), _l((19.5, 7), (17.5, 13.5), (21.5, 13.5), (19.5, 7))],
    "equal": [_circle(12, 12, 9), _l((8, 10), (16, 10)), _l((8, 14), (16, 14))],
    "pie": [_circle(12, 12, 9), _l((12, 12), (12, 3)), _l((12, 12), (19.8, 16.5))],
    "bank": [_l((3, 9), (12, 4), (21, 9), (3, 9)), _l((5, 20), (19, 20)),
             _l((6.5, 11.5), (6.5, 17.5)), _l((10.2, 11.5), (10.2, 17.5)),
             _l((13.8, 11.5), (13.8, 17.5)), _l((17.5, 11.5), (17.5, 17.5))],
    "coins": [_circle(9, 9, 5.5), _circle(15, 15, 5.5)],
    "bars": [_l((5, 20), (5, 12)), _l((12, 20), (12, 5)), _l((19, 20), (19, 9)), _l((3, 21), (21, 21))],
    "wallet": [_rrect(3, 6, 18, 14, 2.8), _l((3, 10), (21, 10)), _circle(16.5, 15, 1.1)],
    "calendar": [_rrect(4, 5, 16, 15, 2.6), _l((4, 10.2), (20, 10.2)), _l((8.5, 3), (8.5, 7)), _l((15.5, 3), (15.5, 7))],
    "pulse": [_l((3, 12), (7, 12), (10, 5), (14, 19), (17, 12), (21, 12))],
    "folder": [_l((3, 7), (3, 18), (4.5, 19.5), (19.5, 19.5), (21, 18), (21, 9.5), (19.5, 8), (11.5, 8),
                  (9.5, 5), (4.5, 5), (3, 7))],
    "message": [_rrect(3.5, 4.5, 17, 12.5, 3), _l((8.5, 17), (8.5, 21), (13.2, 17))],
    "keyboard": [_rrect(2.5, 6, 19, 12, 2.6), _l((6.5, 10), (6.51, 10)), _l((10, 10), (10.01, 10)),
                 _l((14, 10), (14.01, 10)), _l((17.5, 10), (17.51, 10)), _l((7, 14.5), (17, 14.5))],
    "camera": [_rrect(3, 7, 18, 13, 2.6), _l((8, 7), (9.5, 4.5), (14.5, 4.5), (16, 7)), _circle(12, 13.5, 3.6)],
    "trash": [_l((4, 7), (20, 7)), _l((9, 7), (9, 4), (15, 4), (15, 7)), _g((6, 7), (7, 20), (17, 20), (18, 7))],
    "globe": [_circle(12, 12, 9), _l((3, 12), (21, 12)), _ellipse(12, 12, 4.2, 9)],
    "moon": [_crescent()],
}

# accounting tool key -> icon
TOOL_ICONS = {
    "BANKAK": "message", "JRN": "edit", "JBK": "book", "LDG": "ledger", "COA": "tree", "FS": "doc",
    "INV": "box", "INC": "trend_up", "BEP": "target", "INV_C": "receipt", "DEBT": "swap", "FX": "coins",
    "TAPE": "list", "WORDS": "type", "ROUND": "equal", "VAT": "percent", "MARGIN": "percent",
    "DISC": "percent", "PCT": "trend_up", "EQ": "equal", "TB": "scale", "RATIO": "pie", "DEP": "trend_down",
    "LOAN": "bank", "SI": "coins", "CI": "trend_up", "TVM": "clock", "NPV": "bars", "ZAKAT": "moon",
    "PAY": "wallet", "AGING": "calendar", "BANK": "bank", "CF": "pulse", "IMP_EXP": "import",
    "EXP_HUB": "folder", "SCAN": "camera",
}

MODE_ICONS = {"standard": "calc", "scientific": "sigma", "programmer": "code", "converter": "swap",
              "accounting": "book"}


def paths(name):
    return ICONS.get(name) or ICONS["logo"]
