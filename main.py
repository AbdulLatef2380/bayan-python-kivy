"""
Bayan Pro  v3  (Kivy)  +  Accounting
Modes : Standard / Scientific / Programmer / Converter / Accounting
Extras: 10 themes + picker, EN/AR interface (RTL, shaped Arabic, Arabic-Indic digits),
        rich motion (ripples, shockwaves, count-up result, scale-in keys, glow pulse,
        breathing title, staggered lists), sparkles, 2nd-function key, settings panel,
        memory, history, live preview, DEG/RAD, implicit multiplication, smart percent,
        swipe-to-delete, double-tap copy, haptics, optional emoji, auto-save.
Accounting tab (ACC / محاسبة): journal book with permanent chart of accounts, ledger & trial
        balance, financial statements, inventory valuation (FIFO / LIFO / weighted average),
        accounting equation, trial balance, financial ratios,
        depreciation (SL / DDB / SYD / UOP + schedule), break-even, VAT, markup & margin,
        discount, % change, simple & compound interest, loan payment, time value of money,
        NPV / IRR / payback, zakat. Currency selector, copy-all, bilingual.
Run   : pip install kivy  &&  python main.py

Arabic: works out of the box (built-in letter shaping + RTL ordering, and the Arabic-capable
        DejaVuSans font that ships with Kivy). Drop NotoNaskhArabic-Regular.ttf next to the
        script for a nicer look. The AR/EN button in the header switches language instantly.
Emoji : needs an emoji .ttf (NotoEmoji-Regular.ttf next to the script). Falls back to plain text.
"""
import ast
import datetime
import hashlib
import hmac
import json
import locale
import math
import operator
import os
import random
import re
import time as _time
import tempfile

from kivy.config import Config
Config.set("kivy", "exit_on_escape", "0")      # Esc / Back are handled by the app itself
Config.set("input", "mouse", "mouse,disable_multitouch")   # no red right-click dots on desktop

from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp as _kivy_sp
from kivy.properties import ListProperty, NumericProperty, StringProperty
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.textinput import TextInput
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.widget import Widget
import subprocess, sys as _sys, webbrowser
from kivy.utils import get_color_from_hex, platform

from icons import MODE_ICONS, TOOL_ICONS, paths as icon_paths

FONT_SCALES = {"small": 0.9, "normal": 1.0, "large": 1.15}
_FSCALE = [1.0]


def sp(value):
    """Scaled pixels, multiplied by the user's font-size setting (Settings > Appearance)."""
    return _kivy_sp(value) * _FSCALE[0]

try:  # optional haptics
    from plyer import vibrator
except Exception:
    vibrator = None

try:  # optional camera (receipt / document capture)
    from plyer import camera as _plyer_camera
except Exception:
    _plyer_camera = None

try:  # optional runtime permission requests (Android 6+)
    from android.permissions import request_permissions, Permission, check_permission
except Exception:
    request_permissions = Permission = check_permission = None

if platform not in ("android", "ios"):
    Window.size = (420, 800)


# ==========================================
# EMOJI SUPPORT (graceful fallback)
# ==========================================
def _font_ok(path, check_ar=False):
    """True only if the font file loads and (if check_ar) has Arabic glyphs."""
    try:
        from kivy.core.text import Label as CoreLabel
        lab_ = CoreLabel(text="A", font_name=path)
        lab_.refresh()
        if check_ar:
            ar_l = CoreLabel(text="\uFE91\uFECB", font_name=path)
            ar_l.refresh()
            if ar_l.texture is None or ar_l.texture.width <= 2:
                return False
        return True
    except Exception:
        return False


def _find_emoji_font():
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, "NotoEmoji-Regular.ttf"),
              os.path.join(here, "fonts", "NotoEmoji-Regular.ttf"),
              "C:/Windows/Fonts/seguiemj.ttf",
              "/usr/share/fonts/truetype/noto/NotoEmoji-Regular.ttf",
              "/usr/share/fonts/noto/NotoEmoji-Regular.ttf",
              "/System/Library/Fonts/Apple Color Emoji.ttc",
              "/system/fonts/NotoColorEmoji.ttf"):
        if os.path.exists(p) and _font_ok(p):
            return p.replace("\\", "/")
    return None


EMOJI_FONT = _find_emoji_font()


def _kivy_font(name):
    try:
        import kivy
        p = os.path.join(kivy.kivy_data_dir, "fonts", name).replace("\\", "/")
        return p if os.path.exists(p) and _font_ok(p) else None
    except Exception:
        return None


def _find_ar_font():
    """Prefer modern Arabic fonts if bundled/installed; fallback to DejaVuSans shipped with Kivy."""
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (
        os.path.join(here, "Cairo-Regular.ttf"),
        os.path.join(here, "Tajawal-Regular.ttf"),
        os.path.join(here, "NotoNaskhArabic-Regular.ttf"),
        os.path.join(here, "NotoSansArabic-Regular.ttf"),
        os.path.join(here, "fonts", "Cairo-Regular.ttf"),
        os.path.join(here, "fonts", "Tajawal-Regular.ttf"),
        os.path.join(here, "fonts", "NotoSansArabic-Regular.ttf"),
        os.path.join(here, "fonts", "NotoNaskhArabic-Regular.ttf"),
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ):
        if os.path.exists(p) and _font_ok(p, check_ar=True):
            return p.replace("\\", "/")
    f = _kivy_font("DejaVuSans.ttf")
    if f:
        return f
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",):
        if os.path.exists(p) and _font_ok(p, check_ar=True):
            return p
    return None


AR_FONT = _find_ar_font()
SYM_FONT = _kivy_font("DejaVuSans.ttf") or AR_FONT
ROBOTO_MISSING = set("⌫→⁻")
AR_OK = bool(AR_FONT)
DEF_FONT = "Roboto"
PRECS = (6, 8, 10, 12, 15)
def _default_lang():
    try:
        loc = (locale.getdefaultlocale()[0] or "").lower()
    except Exception:
        loc = ""
    return "en" if loc and not loc.startswith("ar") else "ar"


STATE = {"theme": "carbon", "sparkle": False, "haptic": True, "emoji": False, "prec": 12,
         "lang": _default_lang() if AR_OK else "en", "adigits": False, "motion": True, "tax_rate": 15.0}
# Settings added by the sectioned Settings page (see open_settings)
SETTING_DEFAULTS = {"theme_auto": False, "fs": "normal", "dir": "auto", "sep": "none", "motion_lvl": "full",
                    "sound": False, "datefmt": "iso", "fy": 1,
                    "company": {"name": "", "tax_id": "", "logo": ""}}
STATE.update({k: (dict(v) if isinstance(v, dict) else v) for k, v in SETTING_DEFAULTS.items()})
# First-run flags live OUTSIDE SETTING_DEFAULTS on purpose: "Reset settings" must not replay the welcome tour.
STATE.update(onboarded=False, tips_seen=[], terms_ok=False, auto_bk=True, last_auto="")
# Launcher icon choice (see "APP ICON" block); outside SETTING_DEFAULTS so "Reset settings" keeps it in step with the phone.
STATE["app_icon"] = "black"

TIP = "Tip: swipe the display to delete  -  double-tap to copy"
AR = {
    "BAYAN PRO": "بيان برو",
    "STD": "عادي", "SCI": "علمي", "PRG": "مبرمج", "CNV": "محوّل",
    "HIST": "السجل", "THEME": "الثيم", "SET": "إعدادات",
    "STANDARD": "عادية", "SCIENTIFIC": "علمية", "PROGRAMMER": "المبرمج", "CONVERTER": "المحوّل",
    TIP: "نصيحة: اسحب على الشاشة للحذف، وانقر مرتين للنسخ",
    "Theme: {}": "الثيم: {}", "Copied: {}": "تم النسخ: {}",
    "Memory cleared": "تم مسح الذاكرة", "Memory: {}": "الذاكرة: {}", "Cannot store value": "تعذّر حفظ القيمة",
    "2nd functions: {}": "الدوال الثانية: {}",
    "Settings": "الإعدادات", "Themes": "الثيمات", "History ({})": "السجل ({})",
    "No history yet": "لا يوجد سجل بعد", "Clear all": "مسح الكل", "Close": "إغلاق", "Copy": "نسخ", "Done": "تم",
    "Sparkles: {}": "الشرارات: {}", "Haptics: {}": "الاهتزاز: {}", "Emoji: {}": "الإيموجي: {}",
    "Motion: {}": "الحركات: {}", "Precision: {} digits": "الدقة: {} خانة", "Angle: {}": "الزاوية: {}",
    "Language: {}": "اللغة: {}", "Arabic digits: {}": "الأرقام العربية: {}", "Clear memory": "مسح الذاكرة",
    "ON": "مفعّل", "OFF": "معطّل", "DEG": "درجات", "RAD": "راديان", "Arabic": "العربية",
    "Cannot divide by zero": "لا يمكن القسمة على صفر", "Number too large": "الرقم كبير جداً",
    "Invalid expression": "تعبير غير صالح", "Undefined": "غير معرّف", "Invalid factorial": "مضروب غير صالح",
    "Invalid logarithm": "لوغاريتم غير صالح", "Square root of negative": "جذر عدد سالب",
    "Invalid result": "نتيجة غير صالحة", "Complex result": "نتيجة مركّبة", "Invalid number": "رقم غير صالح",
    "Unknown name": "اسم غير معروف", "Invalid operator": "عامل غير صالح", "Invalid operation": "عملية غير صالحة",
    "Integers only": "أعداد صحيحة فقط", "Invalid shift": "إزاحة غير صالحة", "Exponent too large": "الأس كبير جداً",
    "Invalid digit for base": "رقم غير صالح للنظام", "Out of 64-bit range": "خارج نطاق 64 بت",
    "math domain error": "خارج مجال الدالة",
    "Length": "الطول", "Weight": "الوزن", "Temperature": "الحرارة", "Area": "المساحة", "Volume": "الحجم",
    "Data": "البيانات", "Time": "الزمن", "Speed": "السرعة", "Pressure": "الضغط", "Energy": "الطاقة",
    "Power": "القدرة", "Angle": "الزاوية",
    "Dark": "داكن", "Light": "فاتح", "Amoled": "أموليد", "Neon": "نيون", "Ocean": "محيط", "Sunset": "غروب",
    "Forest": "غابة", "Rose": "وردي", "Aurora": "شفق", "Candy": "حلوى",
}
_DIG = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
A2E = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")


def fnt(text):
    """Roboto normally; the symbol font only when the text needs a glyph Roboto does not have."""
    if SYM_FONT and any(c in ROBOTO_MISSING for c in text):
        return SYM_FONT
    return DEF_FONT


def is_ar():
    return STATE["lang"] == "ar" and AR_OK


def rtl():
    """Layout direction of the app chrome (header, tabs, bottom bar, page headers).
    Follows the language unless the user forced a direction in Settings > Language & numbers."""
    d = STATE.get("dir", "auto")
    if d == "rtl":
        return True
    if d == "ltr":
        return False
    return is_ar()


def set_font_scale(key):
    STATE["fs"] = key if key in FONT_SCALES else "normal"
    _FSCALE[0] = FONT_SCALES[STATE["fs"]]


def group_digits(text):
    """Thousands separator for DISPLAY only (the expression itself is never changed)."""
    sep = {"comma": ",", "space": "\u2009"}.get(STATE.get("sep", "none"))
    if not sep or not text:
        return text

    def one(m):
        ip, fp = m.group(1), m.group(2) or ""
        if len(ip) < 4:
            return m.group(0)
        return f"{int(ip):,}".replace(",", sep) + fp
    return re.sub(r"(?<![\w.])(\d+)(\.\d*)?", one, text)


def fdate(iso):
    """Show an ISO date (stored form) in the user's chosen format."""
    f = STATE.get("datefmt", "iso")
    try:
        d = datetime.date.fromisoformat(str(iso))
    except ValueError:
        return str(iso)
    return {"dmy": d.strftime("%d/%m/%Y"), "mdy": d.strftime("%m/%d/%Y")}.get(f, d.isoformat())


def parse_date(text):
    """Accept the chosen format AND ISO; return an ISO string or raise ValueError."""
    t = (text or "").translate(A2E).strip()
    try:
        return datetime.date.fromisoformat(t).isoformat()
    except ValueError:
        pass
    parts = re.split(r"[/.\-]", t)
    if len(parts) == 3 and all(p.isdigit() for p in parts):
        a, b, c = (int(x) for x in parts)
        f = STATE.get("datefmt", "iso")
        try:
            return (datetime.date(c, a, b) if f == "mdy" else datetime.date(c, b, a)).isoformat()
        except ValueError:
            pass
    raise ValueError("Invalid date")


def fiscal_start(today=None):
    """First day of the current fiscal year (Settings > Accounting > Fiscal year starts)."""
    today = today or datetime.date.today()
    m = int(STATE.get("fy", 1))
    y = today.year if today.month >= m else today.year - 1
    return datetime.date(y, m, 1)


_SOUND = {"snd": None}


def tick():
    """Soft key click (generated once as a tiny WAV; no asset file needed)."""
    if not STATE.get("sound"):
        return
    try:
        if _SOUND["snd"] is None:
            import struct
            import tempfile
            import wave
            from kivy.core.audio import SoundLoader
            path = os.path.join(tempfile.gettempdir(), "bayan_tick.wav")
            if not os.path.exists(path):
                rate, n = 22050, 480
                frames = b"".join(struct.pack("<h", int(9000 * math.sin(2 * math.pi * 1500 * i / rate)
                                                         * (1 - i / n) ** 2)) for i in range(n))
                with wave.open(path, "wb") as w:
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(rate)
                    w.writeframes(frames)
            _SOUND["snd"] = SoundLoader.load(path) or False
        if _SOUND["snd"]:
            _SOUND["snd"].stop()
            _SOUND["snd"].play()
    except Exception:
        _SOUND["snd"] = False


def emx(e):
    """Emoji markup (no spacing), or '' when no emoji font / disabled."""
    if STATE["emoji"] and EMOJI_FONT:
        return f"[font={EMOJI_FONT}]{e}[/font]"
    return ""


def em(e):
    x = emx(e)
    return x + " " if x else ""


_ARF = {  # letter: (isolated, final, initial, medial) presentation forms
    "ء": (0xFE80,), "آ": (0xFE81, 0xFE82), "أ": (0xFE83, 0xFE84), "ؤ": (0xFE85, 0xFE86),
    "إ": (0xFE87, 0xFE88), "ئ": (0xFE89, 0xFE8A, 0xFE8B, 0xFE8C), "ا": (0xFE8D, 0xFE8E),
    "ب": (0xFE8F, 0xFE90, 0xFE91, 0xFE92), "ة": (0xFE93, 0xFE94),
    "ت": (0xFE95, 0xFE96, 0xFE97, 0xFE98), "ث": (0xFE99, 0xFE9A, 0xFE9B, 0xFE9C),
    "ج": (0xFE9D, 0xFE9E, 0xFE9F, 0xFEA0), "ح": (0xFEA1, 0xFEA2, 0xFEA3, 0xFEA4),
    "خ": (0xFEA5, 0xFEA6, 0xFEA7, 0xFEA8), "د": (0xFEA9, 0xFEAA), "ذ": (0xFEAB, 0xFEAC),
    "ر": (0xFEAD, 0xFEAE), "ز": (0xFEAF, 0xFEB0),
    "س": (0xFEB1, 0xFEB2, 0xFEB3, 0xFEB4), "ش": (0xFEB5, 0xFEB6, 0xFEB7, 0xFEB8),
    "ص": (0xFEB9, 0xFEBA, 0xFEBB, 0xFEBC), "ض": (0xFEBD, 0xFEBE, 0xFEBF, 0xFEC0),
    "ط": (0xFEC1, 0xFEC2, 0xFEC3, 0xFEC4), "ظ": (0xFEC5, 0xFEC6, 0xFEC7, 0xFEC8),
    "ع": (0xFEC9, 0xFECA, 0xFECB, 0xFECC), "غ": (0xFECD, 0xFECE, 0xFECF, 0xFED0),
    "ف": (0xFED1, 0xFED2, 0xFED3, 0xFED4), "ق": (0xFED5, 0xFED6, 0xFED7, 0xFED8),
    "ك": (0xFED9, 0xFEDA, 0xFEDB, 0xFEDC), "ل": (0xFEDD, 0xFEDE, 0xFEDF, 0xFEE0),
    "م": (0xFEE1, 0xFEE2, 0xFEE3, 0xFEE4), "ن": (0xFEE5, 0xFEE6, 0xFEE7, 0xFEE8),
    "ه": (0xFEE9, 0xFEEA, 0xFEEB, 0xFEEC), "و": (0xFEED, 0xFEEE), "ى": (0xFEEF, 0xFEF0),
    "ي": (0xFEF1, 0xFEF2, 0xFEF3, 0xFEF4),
}
_ARF = {k: tuple(chr(c) for c in v) for k, v in _ARF.items()}
_LAM_ALEF = {"آ": ("\uFEF5", "\uFEF6"), "أ": ("\uFEF7", "\uFEF8"),
             "إ": ("\uFEF9", "\uFEFA"), "ا": ("\uFEFB", "\uFEFC")}
_MARKS = {chr(c) for c in range(0x064B, 0x0653)} | {"\u0670"}


def _ar_shape(text):
    """Join Arabic letters (initial/medial/final forms + lam-alef ligatures)."""
    text = "".join(c for c in text if c not in _MARKS)  # drop diacritics (fonts draw them badly)
    out, i, n, prev_joins = [], 0, len(text), False
    while i < n:
        ch = text[i]
        f = _ARF.get(ch)
        if ch in _MARKS:
            out.append(ch)
            i += 1
            continue
        if not f:
            out.append(ch)
            prev_joins = False
            i += 1
            continue
        j = i + 1
        while j < n and text[j] in _MARKS:
            j += 1
        nxt = text[j] if j < n else ""
        if ch == "ل" and nxt in _LAM_ALEF:
            iso, fin = _LAM_ALEF[nxt]
            out.append(fin if prev_joins else iso)
            out.extend(text[i + 1:j])
            i, prev_joins = j + 1, False
            continue
        nf = _ARF.get(nxt)
        connect_next = len(f) == 4 and bool(nf) and len(nf) >= 2
        if prev_joins and connect_next:
            form = f[3]
        elif prev_joins and len(f) >= 2:
            form = f[1]
        elif connect_next:
            form = f[2]
        else:
            form = f[0]
        out.append(form)
        prev_joins = connect_next
        i += 1
    return "".join(out)


def _ar_visual(text):
    """Logical -> visual order for a right-to-left line (Latin/digit words stay LTR)."""
    def clusters(w):
        cl = []
        for c in w:
            if c in _MARKS and cl:
                cl[-1] += c
            else:
                cl.append(c)
        return cl
    words = []
    for w in text.split(" "):
        latin = any(c.isascii() and c.isalnum() for c in w)
        words.append(w if latin else "".join(clusters(w)[::-1]))
    return " ".join(words[::-1])


def _shape(text):
    return _ar_visual(_ar_shape(text))


def _shape_multiline(text, width=30):
    """Wrap logical Arabic text first, then shape & reverse each visual line."""
    import textwrap
    out = []
    for para in str(text).splitlines():
        lines = textwrap.wrap(para, width=width, break_long_words=False, break_on_hyphens=False) or [""]
        for ln in lines:
            out.append(_shape(ln) if has_ar(ln) else ln)
    return "\n".join(out)


def tr(key, *args):
    """Translate (+format) and shape Arabic for plain Kivy labels."""
    if is_ar():
        args = [AR.get(a, a) if isinstance(a, str) else a for a in args]
        t = AR.get(key, key)
        t = t.format(*args) if args else t
        return _shape(t)
    return key.format(*args) if args else key


def trm(key, *args):
    """Like tr() but wrapped in a [font] tag for markup labels."""
    t = tr(key, *args)
    return f"[font={AR_FONT}]{t}[/font]" if is_ar() else t


def lab(e, key, *args):
    """Emoji + translated text, emoji on the reading-start side."""
    t, x = trm(key, *args), emx(e)
    if not x:
        return t
    return f"{t} {x}" if is_ar() else f"{x} {t}"


def dig(s):
    return s.translate(_DIG) if STATE["adigits"] else s


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def buzz(sec=0.012):
    tick()
    if STATE["haptic"] and vibrator:
        try:
            vibrator.vibrate(sec)
        except Exception:
            pass


# ==========================================
# THEMES
# ==========================================
THEMES = {
    # Instrument-panel family: matte body, one LCD-tinted display panel, ONE accent per theme.
    # No gradients, no glow, no violet.  Every text/background pair is >= 4.5:1 (WCAG AA).
    "carbon": dict(dark=True,  background="#131312", panel="#1B1B19", lcd="#0C0D0A", number="#2F2F2C",
                   func="#252523", special="#34231E", operator="#FF7A4D", on_operator="#150802",
                   text="#EEECE5", secondary="#9A978E", on_special="#F0A98F", line="#33332F", lcdtext="#EEECE5"),
    "paper":  dict(dark=False, background="#E3E2DC", panel="#EFEEE9", lcd="#CDD5BA", number="#FBFAF7",
                   func="#D0CFC7", special="#CBC9C1", operator="#A63108", on_operator="#FFFFFF",
                   text="#171715", secondary="#54534D", on_special="#7E2A10", line="#C5C3B9", lcdtext="#1B1F14"),
    "night":  dict(dark=True,  background="#0E1411", panel="#161E1A", lcd="#09100D", number="#27322C",
                   func="#1E2823", special="#2D2622", operator="#5FD0A3", on_operator="#04150E",
                   text="#E6EEE9", secondary="#8E9C94", on_special="#EBAA90", line="#2B3731", lcdtext="#E6EEE9"),
    "ledger": dict(dark=False, background="#E6E8DF", panel="#F1F2EB", lcd="#D2DCCB", number="#FCFDF9",
                   func="#D1D5C8", special="#CFCBC0", operator="#0E6248", on_operator="#FFFFFF",
                   text="#151A16", secondary="#505A52", on_special="#7A3220", line="#C6CABD", lcdtext="#10201A"),
    "oled":   dict(dark=True,  background="#000000", panel="#0C0C0C", lcd="#000000", number="#252525",
                   func="#161616", special="#2A1A16", operator="#F5C84B", on_operator="#1A1300",
                   text="#FFFFFF", secondary="#8A8A8A", on_special="#F2A58A", line="#262626", lcdtext="#FFFFFF"),
    "steel":  dict(dark=False, background="#E2E6E9", panel="#EEF1F3", lcd="#CCD7DE", number="#FBFCFD",
                   func="#CCD3D9", special="#D5CFCB", operator="#1F5A94", on_operator="#FFFFFF",
                   text="#12181D", secondary="#4D5B67", on_special="#7B3322", line="#C2CAD1", lcdtext="#0F1A22"),
}
DEFAULT_THEME = "carbon"
THEME_NAMES = {"carbon": "Carbon", "paper": "Paper", "night": "Night", "ledger": "Ledger",
               "oled": "OLED", "steel": "Steel"}
THEME_PAIR = {"carbon": "paper", "paper": "carbon", "night": "ledger", "ledger": "night",
              "oled": "steel", "steel": "oled"}      # light <-> dark counterpart (Ctrl+D)
_THEME_ALIAS = {"ink": "carbon", "mono": "oled", "slate": "steel", "moss": "night", "clay": "carbon",
                "sand": "paper", "mist": "steel"}   # saves from the previous design keep working


def theme_name(n):
    return THEME_NAMES.get(n, str(n).title())


def col(name):
    """Theme colour. A '_p' suffix gives the pressed variant."""
    t = THEMES.get(STATE["theme"]) or THEMES[DEFAULT_THEME]
    if name.endswith("_p"):
        base = get_color_from_hex(t[name[:-2]])
        target = 1 if t["dark"] else 0
        return tuple(c + (target - c) * 0.14 for c in base[:3]) + (1,)
    return tuple(get_color_from_hex(t.get(name) or t["panel"]))


def hx(name):
    """Theme colour as a 6-digit hex string (for [color=#...] markup)."""
    return "%02x%02x%02x" % tuple(int(max(0.0, min(1.0, v)) * 255) for v in col(name)[:3])


# ==========================================
# SAFE MATH ENGINE   (ENGINE START)
# ==========================================
class CalculatorEngine:
    MAX = 1e100
    PREC = 12
    OPS = {
        ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
        ast.FloorDiv: operator.floordiv, ast.BitAnd: operator.and_, ast.BitOr: operator.or_,
        ast.BitXor: operator.xor, ast.LShift: operator.lshift, ast.RShift: operator.rshift,
    }
    BITOPS = (ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift)
    UNARY = {ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Invert: operator.invert}
    CONSTS = {"pi": math.pi, "e": math.e}

    @staticmethod
    def _funcs(angle):
        deg = angle == "DEG"

        def tri(f, name):
            def g(x):
                if deg:
                    if name == "tan" and x % 180 == 90:
                        raise ValueError("Undefined")
                    x = math.radians(x)
                r = f(x)
                return 0 if abs(r) < 1e-12 else r
            return g

        def inv(f):
            def g(x):
                r = f(x)
                return math.degrees(r) if deg else r
            return g

        def fact(x):
            if x != int(x) or x < 0 or x > 170:
                raise ValueError("Invalid factorial")
            return math.factorial(int(x))

        def ln(x):
            if x <= 0:
                raise ValueError("Invalid logarithm")
            return math.log(x)

        def log(x):
            if x <= 0:
                raise ValueError("Invalid logarithm")
            return math.log10(x)

        def sqrt(x):
            if x < 0:
                raise ValueError("Square root of negative")
            return math.sqrt(x)

        return {
            "sin": tri(math.sin, "sin"), "cos": tri(math.cos, "cos"), "tan": tri(math.tan, "tan"),
            "asin": inv(math.asin), "acos": inv(math.acos), "atan": inv(math.atan),
            "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh, "exp": math.exp,
            "ln": ln, "log": log, "sqrt": sqrt, "fact": fact, "abs": abs,
            "cbrt": lambda x: math.copysign(abs(x) ** (1 / 3), x),
        }

    @classmethod
    def prepare(cls, expr, ans="0"):
        s = (expr.replace("×", "*").replace("÷", "/").replace("−", "-")
             .replace("π", "pi").replace("√", "sqrt").replace("^", "**"))
        s = s.replace("Ans", f"({ans})").replace(" mod ", "§")
        # "200+10%"  ->  200 + 10% of 200
        s = re.sub(r"^(\d+\.?\d*)([+\-])(\d+\.?\d*)%$", r"\1\2(\1*\3/100)", s)
        s = s.replace("%", "/100").replace("§", "%")
        s = re.sub(r"(\d+(?:\.\d+)?)!", r"fact(\1)", s)
        s = re.sub(r"(\d+\.?\d*)[eE]([+-]?\d+)", r"(\1*10**(\2))", s)   # 1e-5 literals
        s = re.sub(r"(?<![\d.])0+(?=\d)", "", s)                         # 007 -> 7
        s = re.sub(r"(?<![a-z])(pi|e)(?!xp\()(?=[\d(a-z])", r"\1*", s)   # pi2, e(  (but not exp()
        s = re.sub(r"(?<=[\d)])(?=[a-z(])", "*", s)                      # 2sin(, 3(4)
        s = re.sub(r"\)(?=\d)", ")*", s)                                 # (2)3
        return s + ")" * max(0, s.count("(") - s.count(")"))             # auto-close

    @classmethod
    def calculate(cls, expr, angle="DEG", ans="0"):
        tree = ast.parse(cls.prepare(expr, ans), mode="eval")
        return cls.format(cls._eval(tree.body, cls._funcs(angle)))

    @classmethod
    def calculate_prog(cls, expr, base):
        s = expr.replace("÷", "//").replace("×", "*").replace("−", "-")
        try:
            s = re.sub(r"[0-9A-F]+", lambda m: str(int(m.group(), base)), s)
        except ValueError:
            raise ValueError("Invalid digit for base")
        r = cls._eval(ast.parse(s, mode="eval").body, {})
        if not isinstance(r, int) or abs(r) >= 2 ** 64:
            raise ValueError("Out of 64-bit range")
        return r

    @staticmethod
    def to_base(n, base):
        return format(n, {10: "d", 16: "X", 8: "o", 2: "b"}[base])

    @classmethod
    def _chk(cls, x):
        if isinstance(x, complex):
            raise ValueError("Complex result")
        if not math.isfinite(x):
            raise ValueError("Invalid result")
        if abs(x) > cls.MAX:
            raise ValueError("Number too large")
        return x

    @classmethod
    def _eval(cls, n, f):
        if isinstance(n, ast.Constant):
            if type(n.value) not in (int, float):
                raise ValueError("Invalid number")
            return cls._chk(n.value)
        if isinstance(n, ast.Name):
            if n.id in cls.CONSTS:
                return cls.CONSTS[n.id]
            raise ValueError("Unknown name")
        if isinstance(n, ast.BinOp):
            op = type(n.op)
            if op not in cls.OPS:
                raise ValueError("Invalid operator")
            a, b = cls._eval(n.left, f), cls._eval(n.right, f)
            if op is ast.Pow and abs(b) > 1000:
                raise ValueError("Exponent too large")
            if op in cls.BITOPS and not (isinstance(a, int) and isinstance(b, int)):
                raise ValueError("Integers only")
            if op in (ast.LShift, ast.RShift) and not 0 <= b <= 64:
                raise ValueError("Invalid shift")
            return cls._chk(cls.OPS[op](a, b))
        if isinstance(n, ast.UnaryOp):
            op = type(n.op)
            if op not in cls.UNARY:
                raise ValueError("Invalid operation")
            return cls._chk(cls.UNARY[op](cls._eval(n.operand, f)))
        if isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name) and n.func.id in f and len(n.args) == 1 and not n.keywords:
                return cls._chk(f[n.func.id](cls._eval(n.args[0], f)))
        raise ValueError("Invalid expression")

    @classmethod
    def format(cls, x):
        if isinstance(x, float):
            if x.is_integer() and abs(x) < 1e15:
                return str(int(x))
            return f"{x:.{cls.PREC}g}"
        return str(x) if abs(x) < 10 ** 15 else f"{x:.{cls.PREC}g}"
# (ENGINE END)


# ==========================================
# UNIT CONVERTER DATA
# ==========================================
UNITS = {
    "Length": {"m": 1, "km": 1000, "cm": 0.01, "mm": 0.001, "mi": 1609.344, "yd": 0.9144, "ft": 0.3048, "in": 0.0254},
    "Weight": {"kg": 1, "g": 0.001, "mg": 1e-6, "t": 1000, "lb": 0.45359237, "oz": 0.028349523125},
    "Temperature": {"°C": 0, "°F": 0, "K": 0},
    "Area": {"m2": 1, "km2": 1e6, "ha": 1e4, "ft2": 0.09290304, "acre": 4046.8564224},
    "Volume": {"L": 1, "mL": 0.001, "m3": 1000, "gal": 3.785411784, "qt": 0.946352946,
               "cup": 0.2365882365, "fl oz": 0.0295735295625},
    "Data": {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4},
    "Time": {"s": 1, "min": 60, "h": 3600, "day": 86400, "week": 604800},
    "Speed": {"m/s": 1, "km/h": 1 / 3.6, "mph": 0.44704, "knot": 0.514444},
    "Pressure": {"Pa": 1, "kPa": 1000, "bar": 1e5, "atm": 101325, "psi": 6894.757293168, "mmHg": 133.322387415},
    "Energy": {"J": 1, "kJ": 1000, "cal": 4.184, "kcal": 4184, "Wh": 3600, "kWh": 3.6e6},
    "Power": {"W": 1, "kW": 1000, "hp": 745.69987158227},
    "Angle": {"deg": 1, "rad": 180 / math.pi, "grad": 0.9},
}


def convert(cat, value, a, b):
    if cat == "Temperature":
        c = value if a == "°C" else (value - 32) * 5 / 9 if a == "°F" else value - 273.15
        return c if b == "°C" else c * 9 / 5 + 32 if b == "°F" else c + 273.15
    return value * UNITS[cat][a] / UNITS[cat][b]


# ==========================================
# LAYOUTS
# ==========================================
LAYOUTS = {
    "standard": [["TAX+", "TAX-", "TAX%", "TAPE"], ["MC", "MR", "M+", "M−"], ["C", "⌫", "(", ")"], ["√", "x²", "%", "÷"],
                 ["7", "8", "9", "×"], ["4", "5", "6", "−"], ["1", "2", "3", "+"], ["±", "0", ".", "="]],
    "scientific": [["MC", "MR", "M+", "M−", "DEG"], ["sin", "cos", "tan", "ln", "log"],
                   ["asin", "acos", "atan", "√", "x²"], ["π", "e", "x^y", "n!", "mod"],
                   ["C", "⌫", "(", ")", "÷"], ["7", "8", "9", "%", "×"], ["4", "5", "6", "1/x", "−"],
                   ["1", "2", "3", "±", "+"], ["Ans", "2nd", "0", ".", "="]],
    "programmer": [["DEC", "HEX", "OCT", "BIN", "AC"], ["A", "B", "C", "D", "⌫"], ["E", "F", "(", ")", "÷"],
                   ["7", "8", "9", "&", "×"], ["4", "5", "6", "|", "−"], ["1", "2", "3", "^", "+"],
                   ["0", "<<", ">>", "~", "="]],
    "converter": [["7", "8", "9"], ["4", "5", "6"], ["1", "2", "3"], [".", "0", "⌫"], ["C", "±", "SWAP"]],
}
MODE_TABS = [("STD", "standard"), ("SCI", "scientific"), ("PRG", "programmer"), ("CNV", "converter")]
MODE_NAMES = {"standard": "STANDARD", "scientific": "SCIENTIFIC", "programmer": "PROGRAMMER", "converter": "CONVERTER"}
MODE_EMOJI = {"standard": "🧮", "scientific": "🔬", "programmer": "💻", "converter": "🔄"}
HEAD_BTNS = [("search", "PALETTE"), ("clock", "HIST"), ("contrast", "THEME"), ("sliders", "SET"), ("", "")]
BASES = {"DEC": 10, "HEX": 16, "OCT": 8, "BIN": 2}
VALID = {2: "01", 8: "01234567", 10: "0123456789", 16: "0123456789ABCDEF"}
INSERT = {"sin": "sin(", "cos": "cos(", "tan": "tan(", "asin": "asin(", "acos": "acos(", "atan": "atan(",
          "ln": "ln(", "log": "log(", "√": "√(", "x²": "^2", "x^y": "^", "n!": "!", "mod": " mod ",
          # 2nd functions
          "sinh": "sinh(", "cosh": "cosh(", "tanh": "tanh(", "e^x": "exp(", "10^x": "10^(",
          "x³": "^3", "³√": "cbrt(", "|x|": "abs("}
SECOND = {"sin": "sinh", "cos": "cosh", "tan": "tanh", "ln": "e^x", "log": "10^x",
          "asin": "x³", "acos": "³√", "atan": "|x|"}
OPERATORS = ("+", "×", "÷", "−", "x^y", "mod", "&", "|", "<<", ">>", "^")
POSTFIX = ("%", "x²", "x³", "n!")
OPERATOR_RE = r"( mod |<<|>>|[+×÷−^&|\-])$"
KINDS = {  # kind: (normal, pressed, text colour)
    "num": ("number", "number_p", "text"),
    "func": ("func", "func_p", "text"),
    "op": ("operator", "operator_p", "on_operator"),          # the single solid accent key (=)
    "opsoft": ("func", "func_p", "operator"),                 # + - x /  : quiet fill, accent glyph
    "special": ("special", "special_p", "on_special"),
    "ghost": ("background", "func", "secondary"),             # borderless icon buttons (transparent at rest)
    "tab": ("background", "func", "secondary"), "tab_on": ("background", "func", "text"),
    "chip": ("number", "number_p", "secondary"), "chip_on": ("text", "text", "background"),
}
BORDERED = {"chip"}                                          # keys are tonal fills; only chips get a hairline
CLEAR_KINDS = {"ghost", "tab", "tab_on"}                     # no fill until pressed
KEY_AR = {"TAX+": "ضريبة +", "TAX-": "ضريبة −", "TAX%": "نسبة", "TAPE": "الشريط", "SWAP": "تبديل"}
BOLD_KINDS = {"op", "special", "tab_on", "chip_on"}


def fill_rgba(kind, pressed=False):
    """Resting / pressed fill of a key kind (transparent for ghost + tab kinds at rest)."""
    n, p, _t = KINDS[kind]
    if kind in CLEAR_KINDS and not pressed:
        c = col("func")
        return (c[0], c[1], c[2], 0)
    return col(p if pressed else n)


def tween(obj, animate, d=0.35, **props):
    try:
        if animate and STATE.get("motion_lvl") != "off":
            Animation(d=d, **props).start(obj)
            return
    except Exception:
        pass
    for k, v in props.items():
        setattr(obj, k, v)


# ==========================================
# WIDGETS
# ==========================================
class RoundedButton(Button):
    """Flat key: tonal fill, short press-in. No ripple blobs and no key borders (cheap to draw, calmer to read)."""
    inset = NumericProperty(0)
    RADIUS = 10

    def __init__(self, kind="num", **kw):
        super().__init__(**kw)
        self.kind = kind
        self.background_normal = self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bold = kind in BOLD_KINDS
        with self.canvas.before:
            self._c = Color(*fill_rgba(kind))
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(self.RADIUS)])
            self._lc = Color(*self._line_rgba())
            self._ln = Line(rounded_rectangle=(self.x, self.y, 1, 1, 1), width=dp(1))
        self.bind(pos=self._upd, size=self._upd, inset=self._upd, state=self._state)
        self.color = col(KINDS[kind][2])

    def _line_rgba(self):
        return col("line") if self.kind in BORDERED else (0, 0, 0, 0)

    def _upd(self, *_):
        i = max(self.inset, 0)
        w, h = max(self.width - 2 * i, 0), max(self.height - 2 * i, 0)
        r = max(min(dp(self.RADIUS), w / 2, h / 2), 0.5)
        self._r.pos = (self.x + i, self.y + i)
        self._r.size = (w, h)
        self._r.radius = [r]
        self._ln.rounded_rectangle = (self.x + i, self.y + i, max(w, 1), max(h, 1), r)

    def _state(self, _, st):
        Animation.cancel_all(self, "inset")
        Animation.cancel_all(self._c, "rgba")
        if st == "down":
            Animation(inset=dp(2), d=0.05).start(self)
            Animation(rgba=fill_rgba(self.kind, True), d=0.05).start(self._c)
        else:
            Animation(inset=0, d=0.16, t="out_cubic").start(self)
            Animation(rgba=fill_rgba(self.kind), d=0.2).start(self._c)

    def ripple(self):
        """Kept for compatibility: the redesigned keys have no ripple."""
        return

    def restyle(self, animate=True):
        _n, _p, t = KINDS[self.kind]
        self.bold = self.kind in BOLD_KINDS
        Animation.cancel_all(self._c, "rgba")
        tween(self._c, animate, rgba=fill_rgba(self.kind))
        tween(self, animate, color=col(t))
        tween(self._lc, animate, rgba=self._line_rgba())


class LineIcon(Widget):
    """Outline icon drawn with canvas lines (see icons.py). Follows the theme colour, scales crisply."""
    name = StringProperty("logo")
    color = ListProperty([1, 1, 1, 1])
    weight = NumericProperty(1.7)

    def __init__(self, name="logo", **kw):
        kw.setdefault("size_hint", (None, None))
        kw.setdefault("size", (dp(20), dp(20)))
        super().__init__(**kw)
        self._lines = []
        self.name = name
        self.bind(name=self._build, pos=self._layout, size=self._layout, color=self._tint, weight=self._thick)
        self._build()

    def _build(self, *_):
        self.canvas.clear()
        with self.canvas:
            self._col = Color(*self.color)
            self._lines = [Line(width=dp(self.weight), cap="round", joint="round", close=closed)
                           for closed, _pts in icon_paths(self.name)]
        self._layout()

    def _tint(self, _w, v):
        self._col.rgba = v

    def _thick(self, _w, v):
        for ln in self._lines:
            ln.width = dp(v)

    def _layout(self, *_):
        w, h = self.size
        s = min(w, h) / 24.0
        ox = self.x + (w - 24 * s) / 2
        top = self.y + h - (h - 24 * s) / 2
        for ln, (_closed, pts) in zip(self._lines, icon_paths(self.name)):
            flat = []
            for px, py in pts:
                flat += [ox + px * s, top - py * s]
            ln.points = flat


class IconBtn(RoundedButton):
    """Square icon-only button."""

    def __init__(self, icon, kind="ghost", size_px=20, **kw):
        super().__init__(kind, **kw)
        self.icon = LineIcon(icon, size=(dp(size_px), dp(size_px)), color=list(col(KINDS[kind][2])))
        self.add_widget(self.icon)
        self.bind(pos=self._lay_icon, size=self._lay_icon)
        self._lay_icon()

    def _lay_icon(self, *_):
        self.icon.center = self.center

    def restyle(self, animate=True):
        super().restyle(animate)
        tween(self.icon, animate, color=col(KINDS[self.kind][2]))


class IconRow(RoundedButton):
    """Full-width list row: leading icon + text (command palette, menus)."""

    def __init__(self, icon, kind="ghost", **kw):
        super().__init__(kind, markup=True, **kw)
        self.rtl = rtl()
        self.icon = LineIcon(icon, size=(dp(20), dp(20)), color=list(col("operator")))
        self.add_widget(self.icon)
        self.halign = "right" if self.rtl else "left"
        self.valign = "middle"
        self.padding_x = dp(52)
        self.bind(size=lambda o, v: setattr(o, "text_size", v))
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *_):
        x = self.right - dp(16) - self.icon.width if self.rtl else self.x + dp(16)
        self.icon.pos = (x, self.center_y - self.icon.height / 2)

    def restyle(self, animate=True):
        super().restyle(animate)
        tween(self.icon, animate, color=col("operator"))


class ToolTile(RoundedButton):
    """Accounting tool card: icon on top, title and hint at the bottom."""

    def __init__(self, icon, kind="func", **kw):
        super().__init__(kind, markup=True, **kw)
        self.rtl = rtl()
        self.icon = LineIcon(icon, size=(dp(24), dp(24)), color=list(col("operator")), weight=1.6)
        self.add_widget(self.icon)
        self.halign = "right" if self.rtl else "left"
        self.valign = "bottom"
        self.padding = (dp(14), dp(12))
        self.bind(size=lambda o, v: setattr(o, "text_size", (max(v[0], 1), max(v[1], 1))))
        self.bind(pos=self._lay, size=self._lay)

    def _lay(self, *_):
        x = self.right - dp(14) - self.icon.width if self.rtl else self.x + dp(14)
        self.icon.pos = (x, self.top - dp(14) - self.icon.height)

    def restyle(self, animate=True):
        super().restyle(animate)
        tween(self.icon, animate, color=col("operator"))


class Pill(Widget):
    """Rounded rectangle that can be animated (x / y / width / height): sliding highlights, indicators."""

    def __init__(self, fill="number", line="line", radius=8, **kw):
        super().__init__(size_hint=(None, None), **kw)
        self.fill_key, self.line_key, self.radius = fill, line, radius
        with self.canvas:
            self._c = Color(*col(fill))
            self._r = RoundedRectangle(radius=[dp(radius)])
            self._lc = Color(*(col(line) if line else (0, 0, 0, 0)))
            self._l = Line(width=dp(1))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *_):
        r = max(min(dp(self.radius), self.width / 2, self.height / 2), 0.5)
        self._r.pos, self._r.size, self._r.radius = self.pos, self.size, [r]
        self._l.rounded_rectangle = (self.x, self.y, max(self.width, 1), max(self.height, 1), r)

    def restyle(self, animate=True):
        tween(self._c, animate, rgba=col(self.fill_key))
        if self.line_key:
            tween(self._lc, animate, rgba=col(self.line_key))


class NavItem(Button):
    """Bottom-bar destination: line icon over a short label."""

    def __init__(self, icon, **kw):
        super().__init__(**kw)
        self.background_normal = self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.icon = LineIcon(icon, size=(dp(22), dp(22)), color=list(col("secondary")), weight=1.7)
        self.lbl = Label(markup=True, size_hint=(None, None), font_size=sp(11.5), color=col("secondary"))
        self.lbl.bind(texture_size=self._fit)
        self.add_widget(self.icon)
        self.add_widget(self.lbl)
        self.bind(pos=self._lay, size=self._lay)

    def _fit(self, lbl, size):
        lbl.size = size
        self._lay()

    def set_text(self, text):
        self.lbl.font_name = AR_FONT if (is_ar() and AR_FONT) else DEF_FONT
        self.lbl.text = text

    def _lay(self, *_):
        gap = dp(3)
        total = self.icon.height + gap + self.lbl.height
        top = self.center_y + total / 2
        self.icon.pos = (self.center_x - self.icon.width / 2, top - self.icon.height)
        self.lbl.pos = (self.center_x - self.lbl.width / 2, top - self.icon.height - gap - self.lbl.height)

    def tone(self, on, animate=True):
        c = col("text" if on else "secondary")
        tween(self.icon, animate, color=c)
        tween(self.lbl, animate, color=c)


class WorkspaceSwitch(FloatLayout):
    """Bottom navigation (Calculator | Accounting). A short accent bar slides along the top edge."""
    H = 58

    def __init__(self, on_pick, **kw):
        super().__init__(size_hint_y=None, height=dp(self.H), **kw)
        self.on_pick, self.active, self._anim = on_pick, "calc", False
        with self.canvas.before:
            self._bg_c = Color(*col("panel"))
            self._bg = Rectangle()
            self._bl_c = Color(*col("line"))
            self._bl = Rectangle()
        self.row = BoxLayout(size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        self.add_widget(self.row)
        self.bar = Pill("operator", None, 2)
        self.add_widget(self.bar)
        self.seg = {"calc": NavItem("calc"), "acc": NavItem("book")}
        for k, s in self.seg.items():
            s.bind(on_release=lambda _s, k=k: self.on_pick(k), pos=self._snap, size=self._snap)
        self.bind(pos=self._frame, size=self._frame)
        self.relabel()

    def _frame(self, *_):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._bl.pos, self._bl.size = (self.x, self.top - dp(1)), (self.width, dp(1))
        self._snap()

    def _target(self, key):
        s = self.seg[key]
        w = min(s.width * 0.34, dp(56))
        return s.center_x - w / 2, self.top - dp(3), w, dp(3)

    def _snap(self, *_):
        if not self._anim:
            x, y, w, h = self._target(self.active)
            self.bar.pos, self.bar.size = (x, y), (w, h)

    def select(self, key, animate=True):
        self.active = key
        for n, s in self.seg.items():
            s.tone(n == key, animate)
        x, y, w, h = self._target(key)
        Animation.cancel_all(self.bar)
        if animate and STATE["motion"]:
            self._anim = True
            a = Animation(x=x, y=y, width=w, height=h, d=0.3, t="out_expo")
            a.bind(on_complete=lambda *_: setattr(self, "_anim", False))
            a.start(self.bar)
        else:
            self._anim = False
            self.bar.pos, self.bar.size = (x, y), (w, h)

    def relabel(self):
        rtl_ = rtl()
        self.seg["calc"].set_text(trm("Calculator"))
        self.seg["acc"].set_text(trm("Accounting"))
        self.row.clear_widgets()
        for k in (["acc", "calc"] if rtl_ else ["calc", "acc"]):
            self.row.add_widget(self.seg[k])
        Clock.schedule_once(lambda _dt: self.select(self.active, False), 0)

    def restyle(self, animate=True):
        tween(self._bg_c, animate, rgba=col("panel"))
        tween(self._bl_c, animate, rgba=col("line"))
        self.bar.restyle(animate)
        for n, s in self.seg.items():
            s.tone(n == self.active, animate)


class KeyCap(Label):
    """Small keyboard-key chip for the shortcuts sheet."""

    def __init__(self, **kw):
        super().__init__(size_hint=(None, None), font_size=sp(12), bold=True, color=col("text"), **kw)
        with self.canvas.before:
            self._c = Color(*col("number"))
            self._r = RoundedRectangle(radius=[dp(6)])
            self._lc = Color(*col("line"))
            self._l = Line(width=dp(1))
        self.bind(pos=self._u, size=self._u, texture_size=self._fit)

    def _fit(self, *_):
        self.size = (self.texture_size[0] + dp(22), dp(28))

    def _u(self, *_):
        self._r.pos, self._r.size = self.pos, self.size
        self._l.rounded_rectangle = (self.x, self.y, max(self.width, 1), max(self.height, 1), dp(6))


class Swatch(Button):
    """Theme preview tile: shows the theme's own background and accent colours."""

    def __init__(self, name, active, **kw):
        super().__init__(**kw)
        t = THEMES[name]
        self.background_normal = self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.bold = True
        self.font_size = sp(14)
        self.color = get_color_from_hex(t["text"])
        if is_ar():
            self.font_name = AR_FONT
        self.text = tr(theme_name(name)) + ("   ✓" if active else "")
        self.halign, self.valign = ("right" if is_ar() else "left"), "bottom"
        self.padding = (dp(12), dp(10))
        with self.canvas.before:
            Color(*get_color_from_hex(t["background"]))
            self._bg = RoundedRectangle(radius=[dp(12)])
            Color(*get_color_from_hex(t["lcd"]))
            self._strip = RoundedRectangle(radius=[dp(8)])
            Color(*get_color_from_hex(t["operator"]))
            self._a = Ellipse()
            Color(*get_color_from_hex(t["special"]))
            self._b = Ellipse()
            Color(*get_color_from_hex(t["number"]))
            self._c = Ellipse()
        self.bind(pos=self._u, size=lambda *_: (self._u(), setattr(self, "text_size", self.size)))

    def _u(self, *_):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._strip.pos = (self.x + dp(8), self.top - dp(34))
        self._strip.size = (max(self.width - dp(16), 0), dp(26))
        d = dp(16)
        for i, e in enumerate((self._a, self._b, self._c)):
            e.size = (d, d)
            e.pos = (self.x + dp(14) + i * (d + dp(6)), self.top - dp(29))


class Particle(Widget):
    def __init__(self, color, r, **kw):
        super().__init__(size_hint=(None, None), size=(r, r), **kw)
        with self.canvas:
            Color(*color)
            self._e = Ellipse(pos=self.pos, size=self.size)
        self.bind(pos=lambda *_: setattr(self._e, "pos", self.pos),
                  size=lambda *_: setattr(self._e, "size", self.size))


class Roller(Widget):
    """Invisible animation target for the result count-up."""
    value = NumericProperty(0)


class ThemedOption(SpinnerOption):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.font_name = AR_FONT if is_ar() else DEF_FONT
        self.background_normal = self.background_down = ""
        self.background_color = col("func")
        self.color = col("text")


class Toast(Label):
    """Inverted snackbar: light pill on dark themes, dark pill on light themes."""

    def __init__(self, **kw):
        super().__init__(size_hint=(None, None), opacity=0, font_size=sp(13.5), markup=True,
                         pos_hint={"center_x": 0.5, "y": 0.13}, **kw)
        with self.canvas.before:
            self._c = Color(*col("text"))
            self._r = RoundedRectangle(radius=[dp(10)])
        self.bind(pos=self._u, size=self._u, texture_size=self._fit)

    def _fit(self, *_):
        self.size = (self.texture_size[0] + dp(40), self.texture_size[1] + dp(24))

    def _u(self, *_):
        self._r.pos, self._r.size = self.pos, self.size

    def show(self, msg):
        self.text = msg
        self.font_name = AR_FONT if (is_ar() and AR_FONT) else DEF_FONT
        self._c.rgba, self.color = col("text"), col("background")
        Animation.cancel_all(self)
        (Animation(opacity=1, d=0.16, t="out_cubic") + Animation(opacity=1, d=1.2)
         + Animation(opacity=0, d=0.3)).start(self)


class Sheet(ModalView):
    """Navigation surface for every tool / list / settings screen.
    Tall requests become full-screen PAGES (back header, slide in from the trailing edge);
    short requests become small centred DIALOGS.  Same title / title_font / title_align API the Popup had."""
    title = StringProperty("")
    title_font = StringProperty("Roboto")
    title_align = StringProperty("left")
    title_color = ListProperty([1, 1, 1, 1])

    def __init__(self, title="", content=None, size_hint=(0.92, 0.8), title_font=None, title_color=None, **kw):
        page = size_hint[1] >= 0.7
        kw.update(background="", background_color=(0, 0, 0, 0), auto_dismiss=True,
                  size_hint=(1, 1) if page else size_hint)
        super().__init__(**kw)
        self.is_page = page
        if hasattr(self, "overlay_color"):
            self.overlay_color = (0, 0, 0, 0.5)
        self.stage = FloatLayout()
        self.add_widget(self.stage)
        self.panel = BoxLayout(orientation="vertical", size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        self.stage.add_widget(self.panel)
        with self.panel.canvas.before:
            self._bgc = Color(*col("background" if page else "panel"))
            self._bg = Rectangle() if page else RoundedRectangle(radius=[dp(16)])
            self._lc = Color(*(col("line") if not page else (0, 0, 0, 0)))
            self._bl = Line(width=dp(1))
        self.panel.bind(pos=self._u, size=self._u)
        self.head = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(2),
                              padding=[dp(6), 0, dp(10), 0] if page else [dp(18), 0, dp(18), 0])
        with self.head.canvas.after:
            self._hrc = Color(*col("line"))
            self._hr = Rectangle()
        self.head.bind(pos=self._u, size=self._u)
        self.back = IconBtn("arrow_l", "ghost", size_px=20, size_hint_x=None, width=dp(44))
        self.back.bind(on_release=lambda *_: self.dismiss())
        self.ttl = Label(font_size=sp(17), bold=True, halign="left", valign="middle", color=col("text"))
        self.ttl.bind(size=lambda o, v: setattr(o, "text_size", v))
        self.panel.add_widget(self.head)
        self.content = content
        if content is not None:
            self.panel.add_widget(content)
        self.bind(title=self._head, title_font=self._head, title_align=self._head)
        self.title_font = title_font or DEF_FONT
        self.title = title
        self._head()

    def restyle(self):
        """Re-colour an open page after a live theme change."""
        self._bgc.rgba = col("background" if self.is_page else "panel")
        if not self.is_page:
            self._lc.rgba = col("line")
        self._hrc.rgba = col("line")
        self.ttl.color = col("text")
        self.back.restyle(False)

    def _u(self, *_):
        p = self.panel
        self._bg.pos, self._bg.size = p.pos, p.size
        if not self.is_page:
            self._bl.rounded_rectangle = (p.x, p.y, max(p.width, 1), max(p.height, 1), dp(16))
        if getattr(self, "_hr", None) is not None:
            self._hr.pos, self._hr.size = (self.head.x, self.head.y), (self.head.width, dp(1))

    def _head(self, *_):
        rtl = self.title_align == "right"
        self.head.clear_widgets()
        order = [self.ttl]
        if self.is_page:
            self.back.icon.name = "arrow_r" if rtl else "arrow_l"
            order = [self.ttl, self.back] if rtl else [self.back, self.ttl]
        for w in order:
            self.head.add_widget(w)
        self.ttl.text, self.ttl.font_name, self.ttl.halign = self.title, self.title_font, self.title_align

    def open(self, *a, **k):
        self.opacity = 0
        slide = self.is_page and STATE["motion"]
        if slide:
            self.panel.pos_hint = {"x": -0.12 if rtl() else 0.12, "y": 0}
        super().open(*a, **k)
        if slide:
            Animation(pos_hint={"x": 0, "y": 0}, d=0.28, t="out_cubic").start(self.panel)
        if STATE.get("motion_lvl") == "off":
            self.opacity = 1
        else:
            Animation(opacity=1, d=0.2, t="out_cubic").start(self)


# ==========================================
# APP
# ==========================================
class CalculatorApp(App):

    # ---------- build ----------
    def build(self):
        self.title = "Bayan Pro"
        self.mode, self.angle, self.memory = "standard", "DEG", 0.0
        self.base, self.expression, self.ans = 10, "", "0"
        self.last_result, self.popup, self.second = False, None, False
        self.msg = TIP
        self._rolling, self._roll_res, self._raw = False, "0", "0"
        self.roller = Roller()
        self.roller.bind(value=self._on_roll)
        self.history_items = []
        self.tape_items = []
        self.conv_cat, self.conv_text = "Length", ""
        self.load()
        CalculatorEngine.PREC = STATE["prec"]

        self.root_w = FloatLayout(opacity=0)
        main = BoxLayout(orientation="vertical")                      # body + full-bleed bottom navigation
        self.root_w.add_widget(main)
        body = BoxLayout(orientation="vertical", padding=[dp(16), dp(8), dp(16), dp(8)], spacing=dp(8))
        main.add_widget(body)

        self.workspace = "calc"
        self._switching = False

        # header: brand mark + wordmark on the left, quiet icon buttons on the right
        header = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(2))
        self.brand = AnchorLayout(size_hint_x=None, width=dp(34))
        self.brand_icon = LineIcon("logo", size=(dp(26), dp(26)), color=list(col("operator")), weight=1.6)
        self.brand.add_widget(self.brand_icon)
        self.title_lbl = Label(markup=True, font_size=sp(18), halign="left", valign="middle")
        self.title_lbl.bind(size=lambda o, v: setattr(o, "text_size", v))
        self.head_btns = []
        for (icon, _t), cb in zip(HEAD_BTNS, (self.show_palette, self.show_history, self.show_themes,
                                              self.show_settings, self.toggle_lang)):
            if icon:
                b = IconBtn(icon, "ghost", size_hint_x=None, width=dp(42))
            else:  # language switch is a letter, not an icon
                b = RoundedButton("ghost", markup=True, size_hint_x=None, width=dp(42), font_size=sp(13))
            b.bind(on_release=cb)
            self.head_btns.append(b)
        self.header = header
        for w in [self.brand, self.title_lbl] + self.head_btns:
            header.add_widget(w)
        body.add_widget(header)

        # workspace stage (holds Calculator layer & Accounting Studio layer for animated switching)
        self.workspace_stage = FloatLayout()
        body.add_widget(self.workspace_stage)

        # bottom navigation: Calculator | Accounting (thumb reach, sliding accent bar)
        self.ws_switch = WorkspaceSwitch(self.goto_workspace)
        main.add_widget(self.ws_switch)

        self.calc_layer = BoxLayout(orientation="vertical", spacing=dp(10), size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        self.workspace_stage.add_widget(self.calc_layer)

        # mode tabs: text tabs on a hairline, with a sliding accent indicator
        self.tabs_wrap = FloatLayout(size_hint_y=None, height=dp(40))
        tabs = BoxLayout(spacing=dp(4), size_hint=(1, None), height=dp(34), pos_hint={"x": 0, "y": 0.12})
        self.tab_btns = {}
        for _label, mode in MODE_TABS:
            b = RoundedButton("tab_on" if mode == self.mode else "tab", markup=True, font_size=sp(13))
            b.bind(on_release=lambda _b, m=mode: self.set_mode(m))
            self.tab_btns[mode] = b
            tabs.add_widget(b)
        self.tabs = tabs
        with self.tabs_wrap.canvas.before:
            self._tabrule_c = Color(*col("line"))
            self._tabrule = Rectangle()
        self.tabs_wrap.bind(pos=lambda o, v: setattr(self._tabrule, "pos", v),
                            size=lambda o, v: setattr(self._tabrule, "size", (v[0], dp(1))))
        self.tabs_wrap.add_widget(tabs)
        self.tab_ind = Pill("operator", None, 2)
        self.tabs_wrap.add_widget(self.tab_ind)
        self._tab_anim = False
        for b in self.tab_btns.values():
            b.bind(pos=self._snap_tab, size=self._snap_tab)
        self.calc_layer.add_widget(self.tabs_wrap)

        # display
        self.display = BoxLayout(orientation="vertical", padding=[dp(16), dp(12), dp(16), dp(10)], spacing=dp(2),
                                 size_hint_y=0.3)
        with self.display.canvas.before:
            self.display_color = Color(*col("lcd"))
            self.display_bg = RoundedRectangle(pos=self.display.pos, size=self.display.size, radius=[dp(12)])
            self._display_line_c = Color(*col("line"))
            self._display_line = Line(width=dp(1))
        self.display.bind(pos=lambda o, v: setattr(self.display_bg, "pos", v),
                          size=lambda o, v: setattr(self.display_bg, "size", v),
                          on_touch_down=self.on_display_touch,
                          on_touch_up=self.on_display_up)
        def _dline(*_):
            d = self.display
            self._display_line.rounded_rectangle = (d.x, d.y, max(d.width, 1), max(d.height, 1), dp(12))
        self.display.bind(pos=_dline, size=_dline)
        self.status = Label(font_size=sp(11), bold=True, markup=True, halign="left", valign="middle",
                            size_hint_y=0.18)
        self.history = Label(font_size=sp(14), halign="right", valign="middle", size_hint_y=0.3,
                             shorten=True, shorten_from="left", max_lines=2)
        self.screen = Label(text="0", font_size=sp(44), halign="right", valign="middle", size_hint_y=0.52,
                            shorten=True, shorten_from="left")
        for lb in (self.status, self.history, self.screen):
            lb.bind(size=lambda o, v: (setattr(o, "text_size", v), self.fit()))
            self.display.add_widget(lb)
        self.calc_layer.add_widget(self.display)

        # converter panel (visible only in converter mode)
        self.conv_panel = BoxLayout(size_hint_y=None, height=0, opacity=0, spacing=dp(8), disabled=True)
        self.cat_spin = Spinner(text=self.conv_cat, values=list(UNITS), option_cls=ThemedOption)
        names = list(UNITS[self.conv_cat])
        self.from_spin = Spinner(text=names[0], values=names, option_cls=ThemedOption)
        self.to_spin = Spinner(text=names[1], values=names, option_cls=ThemedOption)
        self._cat_lock, self._cat_map = False, {}
        self.cat_spin.bind(text=self.on_cat)
        self.from_spin.bind(text=lambda *_: self.refresh())
        self.to_spin.bind(text=lambda *_: self.refresh())
        for s in (self.cat_spin, self.from_spin, self.to_spin):
            self.conv_panel.add_widget(s)
        self.calc_layer.add_widget(self.conv_panel)

        # keypad
        self.keypad = GridLayout(spacing=dp(8), size_hint_y=0.7)
        self.calc_layer.add_widget(self.keypad)

        # accounting studio layer (hidden at startup, revealed with animated portal transition)
        self.acc_layer = BoxLayout(orientation="vertical", spacing=dp(8), size_hint=(1, 1),
                                   pos_hint={"x": 1.15, "y": 0}, opacity=0, disabled=True)
        self.workspace_stage.add_widget(self.acc_layer)
        build_accounting_studio(self)

        self.toast_w = Toast()
        self.root_w.add_widget(self.toast_w)

        self.build_keypad()
        self.relabel()
        self.apply_theme(False)
        self.show_conv_panel(self.mode == "converter")
        self.refresh()
        Window.bind(on_key_down=self.on_key_down, on_keyboard=self._on_back)
        return self.root_w

    lock_cfg = {}

    def on_start(self):
        self.lock_cfg = lock_load(self)
        if self.lock_cfg:
            secure_window(True)
            self.lock_now()
        Clock.schedule_once(lambda _dt: auto_backup(self), 3)
        Clock.schedule_once(lambda _dt: sync_app_icon(), 2)
        Animation(opacity=1, d=0.5).start(self.root_w)
        self.apply_auto_theme(False)
        Clock.schedule_once(lambda _dt: self.maybe_terms(), 0.5)

    def maybe_terms(self):
        """First launch: the terms must be accepted before anything else; then the welcome tour."""
        if getattr(self, "_lock", None):                # never show anything on top of the lock screen
            return Clock.schedule_once(lambda _dt: self.maybe_terms(), 0.5)
        if STATE.get("terms_ok"):
            return self.maybe_welcome()
        if getattr(self, "_terms", None):
            return
        self._terms = TermsGate(self)
        self._terms.open()

    def maybe_welcome(self, force=False):
        """Show the 3-screen welcome tour once (or again on request from Settings / Help)."""
        if getattr(self, "_welcome", None) or (STATE.get("onboarded") and not force):
            return
        self._welcome = Welcome(self)
        self._welcome.open()

    def lock_now(self):
        if not lock_enabled(self) or getattr(self, "_lock", None):
            return
        self._lock = LockScreen(self)
        self._lock.open()

    def on_pause(self):
        self._paused_at = _time.time()
        self.save()
        auto_backup(self)
        return True

    def on_resume(self):
        if _SKIP_LOCK[0]:                                # we ourselves opened a system screen (device unlock)
            _SKIP_LOCK[0] = False
        elif lock_enabled(self) and _time.time() - getattr(self, "_paused_at", 0) >= self.lock_cfg.get("grace", 60):
            self.lock_now()
        self.apply_auto_theme(True)
        return True

    def apply_auto_theme(self, animate=True):
        """Theme 'Automatic': follow the system light/dark mode by switching to the paired theme."""
        if not STATE["theme_auto"]:
            return False
        dark = system_is_dark()
        if dark is None:
            return False
        if THEMES[STATE["theme"]]["dark"] != dark:
            STATE["theme"] = THEME_PAIR.get(STATE["theme"], DEFAULT_THEME)
            self.apply_theme(animate)
            self.save()
        return True

    def apply_font_scale(self):
        """Re-apply the font-size setting to the main screen (pages opened later pick it up by themselves)."""
        self.status.font_size, self.history.font_size = sp(11), sp(14)
        self.title_lbl.font_size = sp(18)
        for b in self.tab_btns.values():
            b.font_size = sp(13)
        for b in self.head_btns:
            if type(b) is RoundedButton:
                b.font_size = sp(13)
        for k in self.ws_switch.seg.values():
            k.lbl.font_size = sp(11.5)
        self.build_keypad()
        self.relabel()
        self.refresh()
        self.fit()

    def on_stop(self):
        self.save()
        auto_backup(self)

    # ---------- persistence ----------
    @property
    def store_path(self):
        return os.path.join(self.user_data_dir, "bayan_pro.json")

    def load(self):
        try:
            with open(self.store_path, encoding="utf-8") as f:
                d = json.load(f)
            _th = _THEME_ALIAS.get(d.get("theme"), d.get("theme"))
            if _th in THEMES:
                STATE["theme"] = _th
            if d.get("mode") in ("standard", "scientific", "programmer", "converter"):
                self.mode = d["mode"]
            if d.get("angle") in ("DEG", "RAD"):
                self.angle = d["angle"]
            for k in ("sparkle", "haptic"):
                if isinstance(d.get(k), bool):
                    STATE[k] = d[k]
            if isinstance(d.get("emoji"), bool):
                STATE["emoji"] = d["emoji"] and bool(EMOJI_FONT)
            if d.get("ui_v", 1) < 2:      # first launch of the redesigned UI: calm defaults
                STATE["sparkle"], STATE["emoji"] = False, False
            if d.get("ui_lang") in ("ar", "en") and (d["ui_lang"] == "en" or AR_OK):
                STATE["lang"] = d["ui_lang"]
            if isinstance(d.get("adigits"), bool):
                STATE["adigits"] = d["adigits"] and bool(AR_FONT)
            if isinstance(d.get("motion"), bool):
                STATE["motion"] = d["motion"]
                STATE["motion_lvl"] = "full" if d["motion"] else "reduced"
            for k, ok in (("dir", ("auto", "rtl", "ltr")), ("sep", ("none", "comma", "space")),
                          ("datefmt", ("iso", "dmy", "mdy")), ("motion_lvl", ("full", "reduced", "off"))):
                if d.get(k) in ok:
                    STATE[k] = d[k]
            STATE["motion"] = STATE["motion_lvl"] == "full"
            for k in ("theme_auto", "sound"):
                if isinstance(d.get(k), bool):
                    STATE[k] = d[k]
            if isinstance(d.get("fy"), int) and 1 <= d["fy"] <= 12:
                STATE["fy"] = d["fy"]
            if isinstance(d.get("company"), dict):
                STATE["company"] = {k: str(d["company"].get(k, ""))[:200] for k in ("name", "tax_id", "logo")}
            if d.get("fs") in FONT_SCALES:
                set_font_scale(d["fs"])
            if d.get("prec") in PRECS:
                STATE["prec"] = d["prec"]
            if d.get("cur") in CURRENCIES:
                STATE["cur"] = d["cur"]
            if isinstance(d.get("tax_rate"), (int, float)) and 0 <= d["tax_rate"] <= 100:
                STATE["tax_rate"] = float(d["tax_rate"])
            if isinstance(d.get("tape"), list):
                self.tape_items = [x for x in d["tape"] if isinstance(x, dict)][-100:]
            bk = d.get("books")
            if isinstance(bk, dict) and isinstance(bk.get("accounts"), list) and isinstance(bk.get("entries"), list):
                BOOKS.update(accounts=bk["accounts"], entries=bk["entries"],
                             seq=int(bk.get("seq", len(bk["entries"]) + 1)),
                             debts=bk.get("debts", []) if isinstance(bk.get("debts"), list) else [],
                             debts_seq=int(bk.get("debts_seq", len(bk.get("debts", [])) + 1)),
                             fx_rates=bk.get("fx_rates", {}) if isinstance(bk.get("fx_rates"), dict) else {},
                             invoices=bk.get("invoices", []) if isinstance(bk.get("invoices"), list) else [],
                             inv_seq=int(bk.get("inv_seq", len(bk.get("invoices", [])) + 1)),
                             bank_notices=bk.get("bank_notices", []) if isinstance(bk.get("bank_notices"), list) else [],
                             bn_seq=int(bk.get("bn_seq", len(bk.get("bank_notices", [])) + 1)),
                             receipts=bk.get("receipts", []) if isinstance(bk.get("receipts"), list) else [])
            if isinstance(d.get("onboarded"), bool):
                STATE["onboarded"] = d["onboarded"]
            if isinstance(d.get("auto_bk"), bool):
                STATE["auto_bk"] = d["auto_bk"]
            if d.get("app_icon") in ("black", "wallet", "alu", "crown", "base"):
                STATE["app_icon"] = d["app_icon"]
            if isinstance(d.get("last_auto"), str):
                STATE["last_auto"] = d["last_auto"][:10]
            if isinstance(d.get("terms_ok"), bool):
                STATE["terms_ok"] = d["terms_ok"] or STATE["terms_ok"]
            if isinstance(d.get("tips_seen"), list):
                STATE["tips_seen"] = [str(k)[:20] for k in d["tips_seen"]][:80]
            self.memory = float(d.get("memory", 0))
            self.history_items = [tuple(x) for x in d.get("history", [])][-100:]
        except Exception:
            pass

    def snapshot(self):
        """Everything that is persisted (also the content of a full backup)."""
        return {"ui_v": 2, "theme": STATE["theme"], "mode": self.mode, "angle": self.angle,
                "sparkle": STATE["sparkle"], "haptic": STATE["haptic"],
                "emoji": STATE["emoji"], "prec": STATE["prec"],
                "ui_lang": STATE["lang"], "adigits": STATE["adigits"], "motion": STATE["motion"],
                "cur": STATE["cur"], "tax_rate": STATE["tax_rate"], "books": BOOKS,
                "theme_auto": STATE["theme_auto"], "fs": STATE["fs"], "dir": STATE["dir"],
                "sep": STATE["sep"], "motion_lvl": STATE["motion_lvl"], "sound": STATE["sound"],
                "datefmt": STATE["datefmt"], "fy": STATE["fy"], "company": STATE["company"],
                "onboarded": STATE["onboarded"], "tips_seen": STATE["tips_seen"],
                "terms_ok": STATE["terms_ok"], "auto_bk": STATE["auto_bk"], "last_auto": STATE["last_auto"],
                "app_icon": STATE["app_icon"],
                "memory": self.memory, "history": self.history_items[-100:],
                "tape": self.tape_items[-100:]}

    def save(self):
        try:
            _atomic_json_write(self.store_path, self.snapshot())
        except Exception:
            # Keep autosave failures from crashing the UI; retain a diagnostic for logs.
            import traceback
            traceback.print_exc()

    def after_data_change(self, full=False):
        """Bring the running UI in line after data was erased or restored from a backup."""
        CalculatorEngine.PREC = STATE["prec"]
        if full:
            sync_app_icon()
            self.apply_theme(False)
            for m, b in self.tab_btns.items():
                b.kind = "tab_on" if m == self.mode else "tab"
                b.restyle(False)
            self.show_conv_panel(self.mode == "converter")
            self.apply_font_scale()          # rebuilds keys, relabels, refreshes
            self.move_tab_ind(False)
        else:
            self.refresh()
        refresh_accounting_studio(self)

    # ---------- labels (emoji aware) ----------
    def relabel(self):
        self._set_title()
        for b, (icon, _t) in zip(self.head_btns, HEAD_BTNS):
            if not icon:  # language switch shows the language you would switch TO
                b.text = "EN" if is_ar() else (f"[font={AR_FONT}]ع[/font]" if AR_FONT else "AR")
        for label, mode in MODE_TABS:
            self.tab_btns[mode].text = trm(label)
        self.ws_switch.relabel()
        self.relabel_keys()
        if hasattr(self, "acc_layer"):
            refresh_accounting_studio(self)
        self.apply_direction()
        self.refresh_cat_spinner()
        if self.mode == "accounting" and getattr(self, "buttons", None):
            _label_keys(self)
        self.update_status()

    def _set_title(self):
        """Header title = where you are (Calculator / Accounting)."""
        name = "Accounting" if getattr(self, "workspace", "calc") == "acc" else "Calculator"
        self.title_lbl.text = "[b]%s[/b]" % trm(name)

    def toggle_lang(self, *_):
        STATE["lang"] = "en" if is_ar() else "ar"
        if STATE["lang"] == "ar" and not AR_OK:
            STATE["lang"] = "en"
            self.toast("No Arabic font found")
            return
        self.relabel()
        self.refresh()
        self.shockwave(self.title_lbl)
        if self.popup:  # settings popup open: retitle it
            self.popup.title = tr("Settings")
            self.popup.title_font = AR_FONT if is_ar() else DEF_FONT
            self.popup.title_align = "right" if rtl() else "left"
        self.save()

    def apply_direction(self):
        """Mirror header + tabs for RTL (the keypad stays LTR, like every calculator)."""
        rtl_ = rtl()
        items = [self.brand, self.title_lbl] + self.head_btns
        tabs = list(self.tab_btns.values())
        if rtl_:
            items, tabs = items[::-1], tabs[::-1]
        self.header.clear_widgets()
        for w in items:
            self.header.add_widget(w)
        self.tabs.clear_widgets()
        for w in tabs:
            self.tabs.add_widget(w)
        self.title_lbl.halign = self.status.halign = "right" if rtl_ else "left"
        Clock.schedule_once(lambda _dt: self.move_tab_ind(False), 0)

    # ---------- sliding tab indicator ----------
    def _tab_target(self):
        b = self.tab_btns[self.mode]
        w = max(b.width * 0.46, dp(20))
        return b.center_x - w / 2, self.tabs_wrap.y + dp(1), w, dp(3)

    def _snap_tab(self, *_):
        if not getattr(self, "_tab_anim", False):
            x, y, w, h = self._tab_target()
            self.tab_ind.pos, self.tab_ind.size = (x, y), (w, h)

    def move_tab_ind(self, animate=True):
        x, y, w, h = self._tab_target()
        Animation.cancel_all(self.tab_ind)
        if animate and STATE["motion"]:
            self._tab_anim = True
            a = Animation(x=x, y=y, width=w, height=h, d=0.3, t="out_expo")
            a.bind(on_complete=lambda *_: setattr(self, "_tab_anim", False))
            a.start(self.tab_ind)
        else:
            self._tab_anim = False
            self._snap_tab()

    # ---------- theming ----------
    def all_buttons(self):
        return self.head_btns + list(self.tab_btns.values()) + self.buttons + getattr(self, "acc_studio_btns", [])

    def style_spinner(self, s):
        s.background_normal = s.background_down = ""
        s.background_color = col("number")
        s.color = col("text")
        s.font_size = sp(13)

    def apply_theme(self, animate=True):
        tween(Window, animate, clearcolor=col("background"))
        tween(self.display_color, animate, rgba=col("lcd"))
        tween(self._display_line_c, animate, rgba=col("line"))
        tween(self._tabrule_c, animate, rgba=col("line"))
        tween(self.screen, animate, color=col("lcdtext"))
        self.start_idle()
        self._set_title()
        tween(self.brand_icon, animate, color=col("operator"))
        tween(self.history, animate, color=col("secondary"))
        tween(self.status, animate, color=col("operator"))
        for b in self.all_buttons():
            b.restyle(animate)
        self.ws_switch.restyle(animate)
        self.tab_ind.restyle(animate)
        for s in (self.cat_spin, self.from_spin, self.to_spin):
            self.style_spinner(s)
        if hasattr(self, "acc_layer"):
            restyle_accounting_studio(self, animate)

    def set_theme(self, name):
        if STATE["theme_auto"]:        # automatic: the pick is the family; light/dark follows the system
            dk = system_is_dark()
            if dk is not None and THEMES[name]["dark"] != dk:
                name = THEME_PAIR.get(name, name)
        STATE["theme"] = name
        self.apply_theme(True)
        self.toast(trm("Theme: {}", theme_name(name)))
        self.pulse_display()
        self.save()

    def cycle_theme(self, *_):
        """Light <-> dark counterpart of the current theme (Ctrl+D)."""
        self.set_theme(THEME_PAIR.get(STATE["theme"], DEFAULT_THEME))

    def toast(self, msg):
        self.toast_w.show(msg)

    # ---------- display helpers ----------
    def set_screen(self, text):
        self._raw = text
        num = STATE["adigits"] and self.mode != "programmer"
        shown = text if self.mode == "programmer" else group_digits(text)
        self.screen.text = dig(shown) if num else shown
        fn = SYM_FONT if (SYM_FONT and (num or fnt(shown) != DEF_FONT)) else DEF_FONT
        if self.screen.font_name != fn:
            self.screen.font_name = fn

    def set_hist(self, text):
        if text in AR:  # a translatable message
            out = tr(text)
            fn = AR_FONT if is_ar() else DEF_FONT
        else:
            num = STATE["adigits"] and self.mode != "programmer"
            out = dig(text) if num else text
            fn = SYM_FONT if (SYM_FONT and (num or fnt(text) != DEF_FONT)) else DEF_FONT
        self.history.text = out
        if self.history.font_name != fn:
            self.history.font_name = fn

    # ---------- motion ----------
    def start_idle(self):
        """Wordmark stays still: calm by default."""
        Animation.cancel_all(self.title_lbl, "color")
        self.title_lbl.color = col("text")

    def shockwave(self, src):
        """Kept for compatibility; the redesigned UI no longer flashes full-screen rings."""
        return

    def pulse_display(self):
        if not STATE["motion"]:
            return
        Animation.cancel_all(self.display_color, "rgba")
        (Animation(rgba=mix(col("lcd"), col("operator"), 0.22), d=0.12)
         + Animation(rgba=col("lcd"), d=0.6)).start(self.display_color)

    def start_roll(self, res):
        """Odometer-style count-up of the numeric result."""
        self.stop_roll()
        if not STATE["motion"] or self.mode == "programmer":
            return
        try:
            target = float(res)
        except ValueError:
            return
        if abs(target) >= 1e12 or "e" in res.lower():
            return
        self._roll_res, self._rolling = res, True
        self.roller.value = 0
        anim = Animation(value=target, d=0.3, t="out_cubic")
        anim.bind(on_complete=self._roll_done)
        anim.start(self.roller)

    def stop_roll(self):
        Animation.cancel_all(self.roller)
        self._rolling = False

    def _on_roll(self, _inst, v):
        if self._rolling:
            dec = len(self._roll_res.split(".")[1]) if "." in self._roll_res else 0
            self.set_screen(f"{v:.{dec}f}")

    def _roll_done(self, *_):
        self._rolling = False
        self.set_screen(self._roll_res)
        self.fit()

    def stagger(self, widgets, step=0.03):
        if not STATE["motion"]:
            return
        for i, w in enumerate(widgets):
            w.opacity = 0
            Clock.schedule_once(lambda dt, w=w: Animation(opacity=1, d=0.25).start(w), 0.05 + step * min(i, 10))

    # ---------- effects ----------
    def sparkle(self, src, n=7, big=False):
        if not STATE["sparkle"] or STATE["motion_lvl"] != "full":
            return
        cx, cy = src.center
        palette = [col("operator"), col("special"), col("text")]
        for _ in range(n):
            r = dp(random.uniform(3, 9 if big else 6))
            p = Particle(random.choice(palette), r)
            p.pos = (cx - r / 2, cy - r / 2)
            self.root_w.add_widget(p)
            ang = random.uniform(0, 2 * math.pi)
            dist = dp(random.uniform(25, 140 if big else 60))
            a = Animation(x=p.x + math.cos(ang) * dist, y=p.y + math.sin(ang) * dist, opacity=0,
                          d=random.uniform(0.35, 0.65), t="out_quad")
            a.bind(on_complete=lambda _a, w: self.root_w.remove_widget(w))
            a.start(p)

    def pop_in(self):
        """Keys settle in on a soft diagonal wave."""
        if not STATE["motion"]:
            for b in self.buttons:
                b.opacity = 0.3 if b.disabled else 1
            return
        cols = max(self.keypad.cols, 1)
        for i, b in enumerate(self.buttons):
            b.opacity = 0
            b.inset = dp(10)
            target = 0.3 if b.disabled else 1
            wave = (i // cols) + (i % cols) * 0.5

            def go(dt, b=b, o=target):
                Animation(opacity=o, d=0.2, t="out_quad").start(b)
                Animation(inset=0, d=0.3, t="out_cubic").start(b)
            Clock.schedule_once(go, 0.02 * wave)

    # ---------- modes / keypad ----------
    def kind_of(self, t):
        if t == "=":
            return "op"
        if t in ("÷", "×", "−", "+"):
            return "opsoft"
        if t in ("TAX+", "TAX-", "TAX%", "TAPE"):
            return "func"
        if self.mode == "programmer" and t in "ABCDEF":
            return "func"
        if t in ("C", "AC", "⌫", "(", ")", "%", "±", "SWAP"):
            return "special"
        if t in BASES:
            return "func"
        if t.isdigit() or t == ".":
            return "num"
        return "func"

    def build_keypad(self):
        rows = LAYOUTS[self.mode]
        self.keypad.clear_widgets()
        self.keypad.cols = len(rows[0])
        self.buttons = []
        self.second = False
        fs = sp(22) if self.mode in ("standard", "converter") else sp(16)
        for row in rows:
            for t in row:
                kfs = sp(14) if t in ("TAX+", "TAX-", "TAX%", "TAPE", "SWAP") else fs
                b = RoundedButton(self.kind_of(t), font_size=kfs)
                b.key = t
                self.cap(b)
                b.bind(on_release=self.on_key)
                self.buttons.append(b)
                self.keypad.add_widget(b)
        if self.mode == "accounting":
            _label_keys(self)
        self.style_keys()
        self.pop_in()

    def cap(self, b):
        """Caption + font of a key from its id (b.key): Arabic captions and digits follow the UI settings."""
        k = b.key
        if is_ar() and k in KEY_AR:
            b.text, b.font_name = _shape(KEY_AR[k]), AR_FONT
        elif STATE["adigits"] and k.isdigit() and self.mode != "programmer" and (SYM_FONT or AR_FONT):
            b.text, b.font_name = dig(k), (SYM_FONT or AR_FONT)
        else:
            b.text, b.font_name = k, fnt(k)

    def relabel_keys(self):
        for b in getattr(self, "buttons", []):
            if hasattr(b, "key"):
                self.cap(b)

    def style_keys(self):
        valid = VALID[self.base]
        for b in self.buttons:
            k = getattr(b, "key", b.text)
            if k in BASES:
                b.kind = "op" if BASES[k] == self.base else "func"
                b.restyle(True)
            elif k in ("DEG", "RAD"):
                b.key = self.angle
                self.cap(b)
            elif self.mode == "programmer" and len(k) == 1 and k.isalnum():
                b.disabled = k not in valid
                b.opacity = 0.3 if b.disabled else 1

    def toggle_second(self):
        self.second = not self.second
        mp = SECOND if self.second else {v: k for k, v in SECOND.items()}
        for b in self.buttons:
            k = getattr(b, "key", b.text)
            if k in mp:
                b.key = mp[k]
                self.cap(b)
            elif k == "2nd":
                b.kind = "op" if self.second else "func"
                b.restyle(True)
        self.toast(lab("🔁", "2nd functions: {}", "ON" if self.second else "OFF"))

    def show_conv_panel(self, show):
        self.conv_panel.height = dp(42) if show else 0
        self.conv_panel.opacity = 1 if show else 0
        self.conv_panel.disabled = not show

    def toggle_workspace(self, *_):
        self.goto_workspace("calc" if self.workspace == "acc" else "acc")

    def goto_workspace(self, target):
        """Calculator <-> Accounting: a short parallax slide with a cross-fade, then a soft stagger."""
        if getattr(self, "_switching", False) or target == self.workspace:
            return
        self._switching = True
        to_acc = target == "acc"
        self.workspace = target
        self._set_title()
        buzz(0.015)
        out_w = self.calc_layer if to_acc else self.acc_layer
        in_w = self.acc_layer if to_acc else self.calc_layer
        out_dir = -0.16 if to_acc else 0.16
        in_start = 0.16 if to_acc else -0.16
        self.ws_switch.select(target)
        if to_acc:
            refresh_accounting_studio(self, rebuild=False)
        Animation.cancel_all(out_w)
        Animation.cancel_all(in_w)
        out_w.disabled = True
        in_w.disabled = False
        in_w.pos_hint = {"x": in_start, "y": 0}
        in_w.opacity = 0
        Animation(pos_hint={"x": out_dir, "y": 0}, opacity=0, d=0.2, t="in_cubic").start(out_w)

        def bring_in(_dt):
            a_in = Animation(pos_hint={"x": 0, "y": 0}, opacity=1, d=0.36, t="out_expo")

            def done(*_):
                self._switching = False
            a_in.bind(on_complete=done)
            a_in.start(in_w)
            if to_acc:
                self.stagger(self.acc_grid.children[::-1], 0.02)
            else:
                self.pop_in()
        Clock.schedule_once(bring_in, 0.1)

    def set_mode(self, mode, *_):
        if mode == self.mode:
            return
        old, self.mode = self.mode, mode
        for m, b in self.tab_btns.items():
            b.kind = "tab_on" if m == mode else "tab"
            b.restyle(True)

        def rebuild(*_a):
            if not {old, mode} <= {"standard", "scientific"}:
                self.expression, self.last_result, self.msg = "", False, ""
            self.keypad.opacity = 1
            self.build_keypad()
            self.apply_theme(False)
            self.show_conv_panel(mode == "converter")
            self.refresh()

        self.move_tab_ind(True)
        anim = Animation(opacity=0, d=0.1)
        anim.bind(on_complete=lambda *_a: rebuild())
        anim.start(self.keypad)
        self.save()

    def set_base(self, name):
        new = BASES[name]
        if self.expression or self.last_result:
            try:
                v = CalculatorEngine.calculate_prog(self.expression, self.base) if self.expression else None
                self.expression = CalculatorEngine.to_base(v, new) if v is not None else ""
            except Exception:
                self.expression = ""
        self.base = new
        self.last_result = False
        self.style_keys()
        self.refresh()

    # ---------- display ----------
    def fit(self, *_):
        n = max(len(self.screen.text), 1)
        w = max(self.screen.width - dp(16), 1)
        self.screen.font_size = max(sp(18), min(sp(54), w / (0.6 * n)))

    def refresh(self):
        if hasattr(self, "acc_res_lbl"):
            title = getattr(self, "acc_title", "")
            val = getattr(self, "acc_last", "") or "0"
            self.acc_res_lbl.text = f"{tr(title)}: {val}" if title else tr("Tap a tool to begin")
            self.acc_res_lbl.font_name = AR_FONT if is_ar() else DEF_FONT
        if self.mode == "accounting":
            return
        if self.mode == "converter":
            self.update_conv()
        else:
            self.set_screen(self.expression or "0")
            self.update_preview()
        self.fit()
        self.update_status()

    def update_status(self):
        parts = [lab(MODE_EMOJI[self.mode], MODE_NAMES[self.mode])]
        if self.mode == "scientific":
            parts.append((trm(self.angle) if is_ar() else self.angle) + (" · 2nd" if self.second else ""))
        if self.mode == "programmer":
            parts.append({v: k for k, v in BASES.items()}[self.base])
        if self.mode == "converter":
            parts.append(trm(self.conv_cat) if is_ar() else self.conv_cat.upper())
        if self.memory and self.mode in ("standard", "scientific"):
            parts.append(em("💾") + "M")
        if self.mode == "accounting":
            parts.append(STATE["cur"])
        self.status.text = "  •  ".join(parts)

    def update_preview(self):
        if self.msg:
            self.set_hist(self.msg)
            return
        if self.last_result:
            return
        txt = ""
        if self.expression:
            try:
                if self.mode == "programmer":
                    v = CalculatorEngine.calculate_prog(self.expression, self.base)
                    f = CalculatorEngine.to_base
                    txt = f"DEC {f(v, 10)}   HEX {f(v, 16)}\nOCT {f(v, 8)}   BIN {f(v, 2)}"
                else:
                    r = CalculatorEngine.calculate(self.expression, self.angle, self.ans)
                    if r != self.expression:
                        txt = "= " + r
            except Exception:
                pass
        self.set_hist(txt)

    def flash(self):
        if not STATE["motion"]:
            return
        Animation.cancel_all(self.screen, "opacity")
        self.screen.opacity = 0.35
        Animation(opacity=1, d=0.22, t="out_cubic").start(self.screen)

    def error(self, msg):
        self.msg, self.expression, self.last_result = msg, "", False
        Animation.cancel_all(self.display_color, "rgba")
        (Animation(rgba=col("special"), d=0.1) + Animation(rgba=col("lcd"), d=0.5)).start(self.display_color)
        seq = None
        for _ in range(3):
            step = Animation(padding_x=dp(12), d=0.05) + Animation(padding_x=0, d=0.05)
            seq = step if seq is None else seq + step
        seq.start(self.screen)
        buzz(0.06)
        self.refresh()

    def on_display_touch(self, widget, touch):
        if widget.collide_point(*touch.pos):
            touch.ud["swipe_x"] = touch.x
            if touch.is_double_tap:
                Clipboard.copy(self._raw)
                self.toast(lab("📋", "Copied: {}", self._raw))
                self.sparkle(self.screen, 8)
        return False

    def on_display_up(self, widget, touch):
        sx = touch.ud.get("swipe_x")
        if sx is not None and abs(touch.x - sx) > dp(70) and abs(touch.y - touch.oy) < dp(50):
            buzz()
            self.handle("⌫")
        return False

    # ---------- input ----------
    def on_key(self, inst):
        self.sparkle(inst)
        buzz()
        k = getattr(inst, "key", inst.text)
        if self.mode == "accounting":
            return open_tool(self, k)
        self.handle(k)

    def handle(self, t):
        self.stop_roll()
        self.msg = ""
        if self.mode == "accounting":      # swipe / backspace / Esc clear the last result
            if t in ("⌫", "C", "AC"):
                self.acc_last, self.acc_title = "", ""
                self.refresh()
            return
        if t in BASES:
            return self.set_base(t)
        if self.mode == "converter":
            return self.handle_conv(t)
        if t == "AC" or (t == "C" and self.mode != "programmer"):
            self.expression, self.last_result = "", False
        elif t == "⌫":
            self.last_result = False
            self.expression = re.sub(r"(?:[a-z]+\(|√\(| mod |Ans|.)$", "", self.expression, flags=re.S)
        elif t == "=":
            return self.calculate()
        elif t == "±":
            self.toggle_sign()
        elif t == "2nd":
            self.toggle_second()
        elif t == "1/x":
            if not self.expression:
                return
            self.expression, self.last_result = "1÷(" + self.expression + ")", False
        elif t in ("MC", "MR", "M+", "M−"):
            self.memory_op(t)
            return
        elif t == "TAX+":
            return self.apply_tax(True)
        elif t == "TAX-":
            return self.apply_tax(False)
        elif t == "TAX%":
            return self.show_tax_popup()
        elif t == "TAPE":
            return show_tape(self)
        elif t in ("DEG", "RAD"):
            self.angle = "RAD" if self.angle == "DEG" else "DEG"
            self.style_keys()
            self.save()
        else:
            self.append(t)
        self.refresh()

    def append(self, t):
        ins = INSERT.get(t, t)
        e = self.expression
        if self.last_result:
            if not (t in OPERATORS or t in POSTFIX):
                e = ""
            self.last_result = False
        if len(e) > 80:
            return
        if self.mode == "programmer" and (t.isalnum()) and any(c not in VALID[self.base] for c in t):
            return
        if t == ")" and e.count("(") <= e.count(")"):
            return
        if t == ".":
            if "." in re.split(r"[^\d.]", e)[-1]:
                return
            if not re.search(r"\d$", e):
                ins = "0."
        elif t in POSTFIX:
            if not re.search(r"[\d)πe]$|Ans$", e):
                return
        elif t in OPERATORS:
            if e.endswith("("):
                if t != "−":
                    return
            elif not e:
                if t != "−":
                    e = "0"
            else:
                m = re.search(OPERATOR_RE, e)
                if m and not (t == "−" and m.group(0) in ("×", "÷", "^")):
                    e = e[:m.start()] or "0"
        self.expression = e + ins

    def toggle_sign(self):
        e = self.expression
        if not e:
            return
        try:
            if self.mode == "programmer":
                r = CalculatorEngine.to_base(-CalculatorEngine.calculate_prog(e, self.base), self.base)
            else:
                r = CalculatorEngine.calculate(e, self.angle, self.ans)
                r = r[1:] if r.startswith("-") else "-" + r
            self.expression = r
        except Exception:
            self.expression = "−(" + e + ")"
        self.last_result = False

    def memory_op(self, t):
        try:
            if t == "MC":
                self.memory = 0.0
                self.toast(lab("🧹", "Memory cleared"))
            elif t == "MR":
                s = CalculatorEngine.format(self.memory)
                self.msg = ""
                if self.last_result:
                    self.expression, self.last_result = "", False
                self.expression += f"({s})" if s.startswith("-") else s
            else:
                v = float(CalculatorEngine.calculate(self.expression or "0", self.angle, self.ans))
                self.memory += v if t == "M+" else -v
                self.toast(lab("💾", "Memory: {}", CalculatorEngine.format(self.memory)))
            self.save()
        except Exception:
            self.toast(trm("Cannot store value"))
        self.refresh()

    def calculate(self):
        e = self.expression
        if not e:
            return
        try:
            if self.mode == "programmer":
                res = CalculatorEngine.to_base(CalculatorEngine.calculate_prog(e, self.base), self.base)
            else:
                res = CalculatorEngine.calculate(e, self.angle, self.ans)
                self.ans = res
            self.history_items.append((e, res))
            self.history_items = self.history_items[-100:]
            if self.mode != "programmer":
                self._record_tape(e, res)
            self.expression, self.last_result = res, True
            self.set_screen(res)
            self.set_hist(f"{e} =")
            self.update_status()
            self.fit()
            self.flash()
            self.start_roll(res)
            self.pulse_display()
            self.sparkle(self.display, 18, True)
            self.save()
        except ZeroDivisionError:
            self.error("Cannot divide by zero")
        except OverflowError:
            self.error("Number too large")
        except ValueError as ex:
            self.error(str(ex)[:40] or "Invalid expression")
        except Exception:
            self.error("Invalid expression")

    def _record_tape(self, expr, res):
        try:
            val = float(res)
        except Exception:
            return
        m = re.match(r"^([^+−×÷]+)\s*([+−×÷])\s*([^+−×÷]+)$", expr.strip())
        if m and self.tape_items:
            op_map = {"+": "+", "−": "-", "×": "×", "÷": "÷"}
            self.tape_items.append({"op": op_map.get(m.group(2), "="), "val": m.group(3).strip(), "note": expr})
        else:
            self.tape_items.append({"op": "=", "val": res, "note": expr})
        self.tape_items = self.tape_items[-100:]

    def apply_tax(self, add=True):
        try:
            raw_expr = self.expression or self.ans or "0"
            val = float(CalculatorEngine.calculate(raw_expr, self.angle, self.ans))
            rate = STATE["tax_rate"] / 100.0
            if add:
                out = val * (1.0 + rate)
                tax_amt = out - val
                op_sym, tape_op = "+", "TAX+"
            else:
                if 1.0 + rate == 0:
                    raise ZeroDivisionError
                out = val / (1.0 + rate)
                tax_amt = val - out
                op_sym, tape_op = "−", "TAX-"
            res = CalculatorEngine.format(out)
            v_fmt = CalculatorEngine.format(val)
            t_fmt = CalculatorEngine.format(tax_amt)
            hist_e = f"{v_fmt} {op_sym} {STATE['tax_rate']:g}% ({t_fmt})"
            self.ans = res
            self.history_items.append((hist_e, res))
            self.history_items = self.history_items[-100:]
            self.tape_items.append({"op": tape_op, "val": v_fmt, "rate": STATE["tax_rate"], "note": hist_e})
            self.tape_items = self.tape_items[-100:]
            self.expression, self.last_result = res, True
            self.set_screen(res)
            self.set_hist(hist_e + " =")
            self.update_status()
            self.fit()
            self.flash()
            self.pulse_display()
            self.sparkle(self.display, 14, True)
            self.save()
        except Exception:
            self.error("Invalid expression")

    def show_tax_popup(self, *_):
        ar = is_ar()
        lf = AR_FONT if ar else DEF_FONT
        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
        pop = self.make_popup(tr("VAT rate %"), box, (0.86, 0.45))
        inp = NumInput(text=f"{STATE['tax_rate']:g}", multiline=False, input_type="number",
                       size_hint_y=None, height=dp(44))
        _style_input(inp)
        box.add_widget(inp)
        presets = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        for r_ in (5, 10, 14, 15, 20):
            pb = RoundedButton("func", text=f"{r_}%", font_size=sp(13))
            pb.bind(on_release=lambda _b, rv=r_: setattr(inp, "text", str(rv)))
            presets.add_widget(pb)
        box.add_widget(presets)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        sv = RoundedButton("op", markup=True, text=trm("Save"), font_size=sp(14))
        cl = RoundedButton("special", markup=True, text=trm("Close"), font_size=sp(14))
        def do_save(*_):
            try:
                v = float((inp.text or "").translate(A2E).strip())
                if not 0 <= v <= 100:
                    raise ValueError
                STATE["tax_rate"] = v
                self.save()
                self.toast(lab("🧾", "VAT rate: {}%", f"{v:g}"))
                pop.dismiss()
            except Exception:
                self.toast(trm("Invalid number"))
        sv.bind(on_release=do_save)
        cl.bind(on_release=pop.dismiss)
        row.add_widget(sv)
        row.add_widget(cl)
        box.add_widget(row)
        pop.open()

    # ---------- converter ----------
    def refresh_cat_spinner(self):
        """Category names follow the UI language; logic keeps the English keys."""
        self._cat_lock = True
        self._cat_map = {tr(c): c for c in UNITS}
        self.cat_spin.font_name = AR_FONT if is_ar() else DEF_FONT
        self.cat_spin.values = list(self._cat_map)
        self.cat_spin.text = tr(self.conv_cat)
        self._cat_lock = False

    def on_cat(self, _, cat):
        if self._cat_lock:
            return
        cat = self._cat_map.get(cat, cat)
        self.conv_cat = cat
        names = list(UNITS[cat])
        self.from_spin.values = self.to_spin.values = names
        self.from_spin.text, self.to_spin.text = names[0], names[1]
        self.refresh()

    def handle_conv(self, t):
        s = self.conv_text
        if t.isdigit():
            s = (s + t).lstrip("0") if "." not in s else s + t
            s = s or "0"
        elif t == "." and "." not in s:
            s = (s or "0") + "."
        elif t == "⌫":
            s = s[:-1]
        elif t == "C":
            s = ""
        elif t == "±":
            s = s[1:] if s.startswith("-") else "-" + s if s else s
        elif t == "SWAP":
            self.from_spin.text, self.to_spin.text = self.to_spin.text, self.from_spin.text
        self.conv_text = s[:15]
        self.refresh()

    def update_conv(self):
        try:
            v = float(self.conv_text or 0)
        except ValueError:
            v = 0.0
        a, b = self.from_spin.text, self.to_spin.text
        try:
            res = convert(self.conv_cat, v, a, b)
            self.set_screen(f"{res:.10g}")
        except Exception:
            self.set_screen("?")
        self.set_hist(f"{self.conv_text or '0'} {a}  →  {b}")

    # ---------- popups ----------
    def make_popup(self, title, content, size=(0.92, 0.8)):
        pop = Sheet(title=title, content=content, size_hint=size,
                    title_font=AR_FONT if is_ar() else DEF_FONT)
        pop.title_align = "right" if rtl() else "left"
        # an older page finishing its dismiss animation must not clear the newer one
        pop.bind(on_dismiss=lambda *_: setattr(self, "popup", None) if self.popup is pop else None)
        self.popup = pop
        return pop

    def use_result(self, res):
        if self.mode == "converter":
            self.conv_text = res
        else:
            self.expression, self.last_result = res, True
        self.refresh()

    def show_history(self, *_):
        box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))
        sv = ScrollView()
        lst = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        lst.bind(minimum_height=lst.setter("height"))
        pop = self.make_popup(tr("History ({})", len(self.history_items)), box)
        if not self.history_items:
            lst.add_widget(Label(text=trm("No history yet"), markup=True, color=col("secondary"),
                                 size_hint_y=None, height=dp(50)))
        for expr, res in reversed(self.history_items[-50:]):
            row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(6))
            b = RoundedButton("num", text=f"{expr}\n= {res}", font_size=sp(14), shorten=True,
                              font_name=fnt(expr + res))
            b.bind(on_release=lambda _b, r=res: (self.use_result(r), pop.dismiss()))
            cp = RoundedButton("func", markup=True, text=trm("Copy"), size_hint_x=None, width=dp(64),
                               font_size=sp(12))

            def do_copy(btn, r=res):
                Clipboard.copy(r)
                btn.text = trm("Done")
                Clock.schedule_once(lambda dt: setattr(btn, "text", trm("Copy")), 1)
            cp.bind(on_release=do_copy)
            row.add_widget(b)
            row.add_widget(cp)
            lst.add_widget(row)
        sv.add_widget(lst)
        box.add_widget(sv)
        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        tp = RoundedButton("func", markup=True, text=trm("Review tape"))
        clr = RoundedButton("special", markup=True, text=trm("Clear all"))
        cls = RoundedButton("op", markup=True, text=trm("Close"))
        tp.bind(on_release=lambda *_: (pop.dismiss(), show_tape(self)))
        clr.bind(on_release=lambda *_: (self.history_items.clear(), self.save(), pop.dismiss()))
        cls.bind(on_release=pop.dismiss)
        row.add_widget(tp)
        row.add_widget(clr)
        row.add_widget(cls)
        box.add_widget(row)
        self.stagger(lst.children[::-1], 0.02)
        pop.open()

    def show_themes(self, *_):
        """Themes live inside Settings > Appearance (with a live preview), not in a separate window."""
        self.show_settings()

    def show_settings(self, *_):
        if self.popup and getattr(self.popup, "_is_settings", False):
            return
        open_settings(self)

    # ---------- keyboard ----------
    def show_palette(self, *_):
        if not self.popup:
            open_palette(self)

    def show_shortcuts(self, *_):
        if not self.popup:
            open_shortcuts(self)

    def _on_back(self, win, key, *_):
        """Android Back: close the open page, else leave Accounting, else exit the app."""
        if key != 27 or platform != "android":
            return False
        if getattr(self, "_lock", None):             # Back never gets past the lock screen
            return True
        if getattr(self, "_welcome", None):          # Back during the welcome tour = skip it
            self._welcome.finish()
            return True
        if self.popup:
            self.popup.dismiss()
            return True
        if self.workspace == "acc":
            self.goto_workspace("calc")
            return True
        self.stop()
        return True

    def on_key_down(self, win, key, scancode, codepoint, mods):
        if getattr(self, "_lock", None):             # no shortcuts behind the lock screen
            return False
        if getattr(self, "_welcome", None):          # the tour swallows shortcuts; Esc skips it
            if key == 27:
                self._welcome.finish()
            return True
        c_ = (codepoint or "").lower()
        ctrl = "ctrl" in mods or "meta" in mods

        def hit(ch):
            if c_ == ch or key == ord(ch):
                return True
            sc_ = SCANCODES.get(ch)      # physical key: shortcuts also work on an Arabic keyboard layout
            return sc_ is not None and scancode == sc_

        typing = bool(getattr(self, "acc_search", None) and self.acc_search.focus)
        # command palette: Ctrl+K (toggles)
        if ctrl and hit("k"):
            pal = getattr(self, "_palette", None)
            if pal:
                pal.dismiss()
            elif not self.popup:
                self.show_palette()
            return True
        if getattr(self, "_palette", None):
            return False
        # workspace switch: F1 / Ctrl+M / Alt+A / Tab ; Alt+1 / Alt+2 go straight to one
        if key in (282, 290) or (ctrl and hit("m")) or ("alt" in mods and hit("a")):
            if not self.popup:
                self.toggle_workspace()
                return True
        if "alt" in mods and not self.popup:
            if hit("1"):
                self.goto_workspace("calc")
                return True
            if hit("2"):
                self.goto_workspace("acc")
                return True
        if key == 9 and not typing and not self.popup and not ctrl:
            self.toggle_workspace()
            return True
        # shortcut sheet: F2 / Ctrl+/
        if key == 283 or (ctrl and hit("/")):
            if not self.popup:
                self.show_shortcuts()
                return True
        if ctrl and not self.popup:
            if hit("t"):
                show_tape(self)
                return True
            if hit("j"):
                open_tool(self, "JRN")
                return True
            if hit("i"):
                open_tool(self, "INV_C")
                return True
            if hit("h"):
                self.show_history()
                return True
            if hit(","):
                self.show_settings()
                return True
            if hit("l"):
                self.toggle_lang()
                return True
            if hit("d"):
                self.cycle_theme()
                return True
            if hit("c") and self.workspace == "calc" and not typing:
                Clipboard.copy(self._raw)
                self.toast(lab("📋", "Copied: {}", self._raw))
                return True
            if hit("f") and self.workspace == "acc":
                self.acc_search.focus = True
                return True
            for n, mode in enumerate(("standard", "scientific", "programmer", "converter"), 1):
                if hit(str(n)) or key == 256 + n:      # top row digits or keypad digits
                    self.goto_workspace("calc")
                    self.set_mode(mode)
                    return True
        if self.popup:
            return False
        if self.workspace == "acc":
            if not typing and c_ == "/":
                self.acc_search.focus = True
                return True
            if key == 27:
                if self.acc_search.text:
                    self.acc_search.text = ""
                else:
                    self.goto_workspace("calc")
                return True
            return False
        if key in (13, 271):
            self.handle("=")
            return True
        if key == 8:
            self.handle("⌫")
            return True
        if key == 27 and platform not in ("android", "ios"):
            self.handle("AC")
            return True
        ch = (codepoint or "").translate(A2E)
        t = {"*": "×", "/": "÷", "-": "−", "!": "n!"}.get(ch, ch)
        if ch == "^" and self.mode != "programmer":
            t = "x^y"
        if self.mode == "programmer":
            t = t.upper() if ch.isalpha() else t
            ok = set("0123456789ABCDEF+−×÷()&|^~")
        elif self.mode == "converter":
            ok = set("0123456789.")
        else:
            ok = set("0123456789.+−×÷()%") | {"n!", "x^y"}
        if t in ok and not ctrl:
            self.handle(t)
            return True
        return False


# ==========================================
# ACCOUNTING SECTION
# ==========================================
G = globals()   # accounting code reads the calculator's helpers from here
SCANCODES = {**{chr(97 + i): 4 + i for i in range(26)}, **{str(i): 29 + i for i in range(1, 10)},
             "0": 39, ",": 54, "/": 56}      # SDL physical-key codes (layout independent)
CURRENCIES = ("SAR", "SDG", "USD", "EUR", "GBP", "AED", "EGP", "KWD", "QAR", "BHD", "OMR", "JOD", "IQD", "TRY")


# ---------------------------------------------------------------- helpers
def money(x):
    return f"{x:,.2f} {G['STATE']['cur']}".strip()


def pct(x):
    return f"{x:,.2f}%"


def numf(x, d=2):
    return f"{x:,.{d}f}"


def parse(s, default=None):
    s = (s or "").translate(G["A2E"]).strip().replace(",", "")
    if not s:
        return default
    try:
        return float(s)
    except ValueError:
        raise ValueError("Invalid number")


def r(v, k):
    x = v.get(k)
    if x is None:
        raise ValueError("Fill all required fields")
    return x


def safe_div(a, b, mult=1.0):
    return None if (a is None or not b) else a / b * mult


def raw(L):
    """Unshaped translated text (for clipboard)."""
    k, *a = L if isinstance(L, tuple) else (L,)
    if G["is_ar"]():
        a = [G["AR"].get(x, x) if isinstance(x, str) else x for x in a]
        k = G["AR"].get(k, k)
    return k.format(*a) if a else k


def T_(L):
    L = L if isinstance(L, tuple) else (L,)
    return G["tr"](*L)


# ---------------------------------------------------------------- tools
# each returns rows: (label, value[, is_main]); label = str | (fmt, *args); value = str | (key,) to translate
def t_eq(v):
    a, l, e = v["a"], v["l"], v["e"]
    blanks = [x is None for x in (a, l, e)].count(True)
    if blanks == 1:
        if a is None:
            k, val = "Assets", l + e
        elif l is None:
            k, val = "Liabilities", a - e
        else:
            k, val = "Equity", a - l
        return [(k, money(val), True), ("Status", ("Balanced",))]
    if blanks == 0:
        d = a - (l + e)
        return [("Difference", money(d), True),
                ("Status", ("Balanced",) if abs(d) < 0.005 else ("Not balanced",))]
    raise ValueError("Leave exactly one field blank")


def t_tb(v):
    lines = [x for x in v["lines"].replace("،", ",").replace("؛", ";").splitlines() if x.strip()]
    if not lines:
        raise ValueError("Fill all required fields")
    dr = cr = 0.0
    for i, ln in enumerate(lines, 1):
        p = [x.strip() for x in re.split(r"[,;\t]", ln)]
        if len(p) < 3:
            raise ValueError("Invalid line {}|%d" % i)
        dr += parse(p[-2], 0.0)
        cr += parse(p[-1], 0.0)
    d = dr - cr
    return [("Accounts", str(len(lines))), ("Total debits", money(dr)), ("Total credits", money(cr)),
            ("Difference", money(d), True),
            ("Status", ("Balanced",) if abs(d) < 0.005 else ("Not balanced",))]


def t_ratio(v):
    ca, cl, inv, tl, eq = v["ca"], v["cl"], v["inv"], v["tl"], v["eq"]
    rev, cogs, ni, ta = v["rev"], v["cogs"], v["ni"], v["ta"]
    gp = None if (rev is None or cogs is None) else rev - cogs
    items = [
        ("Current ratio", safe_div(ca, cl), "x"),
        ("Quick ratio", safe_div(None if ca is None else ca - (inv or 0), cl), "x"),
        ("Debt-to-equity", safe_div(tl, eq), "x"),
        ("Debt ratio", safe_div(tl, ta, 100), "%"),
        ("Gross profit margin", safe_div(gp, rev, 100), "%"),
        ("Net profit margin", safe_div(ni, rev, 100), "%"),
        ("Return on assets", safe_div(ni, ta, 100), "%"),
        ("Return on equity", safe_div(ni, eq, 100), "%"),
        ("Asset turnover", safe_div(rev, ta), "x"),
        ("Inventory turnover", safe_div(cogs, inv), "x"),
        ("Days in inventory", safe_div(365 * (inv or 0), cogs) if inv is not None else None, "d"),
    ]
    rows = []
    for name, val, kind in items:
        if val is not None:
            txt = pct(val) if kind == "%" else numf(val)
            rows.append((name, txt, not rows))
    if not rows:
        raise ValueError("Fill all required fields")
    return rows


def t_dep(v):
    cost, salv, life, m = r(v, "cost"), r(v, "salv"), r(v, "life"), v["m"]
    if salv > cost or salv < 0:
        raise ValueError("Invalid number")
    base = cost - salv
    if m == "Units of production":
        try:
            units = [float(x) for x in re.split(r"[,;\s،]+", v["units"].strip()) if x]
        except ValueError:
            raise ValueError("Invalid number")
        total = r(v, "total")
        if not units or total <= 0:
            raise ValueError("Fill all required fields")
        years = len(units)
    else:
        years = int(life)
        if years < 1 or years > 60:
            raise ValueError("Invalid number")
    bv, acc, sched, first = cost, 0.0, [], 0.0
    for t in range(1, years + 1):
        if m == "Straight-line":
            e = base / years
        elif m == "Declining balance (2x)":
            e = min(bv * 2 / years, bv - salv)
        elif m == "Sum-of-years-digits":
            e = base * (years - t + 1) / (years * (years + 1) / 2)
        else:
            e = base * units[t - 1] / total
        e = max(min(e, bv - salv), 0.0)
        acc += e
        bv -= e
        first = first or e
        sched.append(("TABLE_ROW", [str(t), numf(e), numf(acc), numf(bv)]))
    rows = [("Depreciable base", money(base)), ("Year 1 expense", money(first), True),
            ("Monthly expense (Year 1)", money(first / 12.0)),
            ("Total depreciation", money(acc)),
            ("TABLE_HEADER", ["Year", "Expense", "Accum.", "Book value"])]
    return rows + sched


def t_bep(v):
    fixed, price, var = r(v, "fixed"), r(v, "price"), r(v, "var")
    cm = price - var
    if cm <= 0:
        raise ValueError("Contribution margin must be positive")
    units = fixed / cm
    rows = [("Contribution margin / unit", money(cm)), ("Contribution margin ratio", pct(cm / price * 100)),
            ("Break-even units", numf(math.ceil(units - 1e-9), 0), True),
            ("Break-even sales", money(units * price))]
    if v["target"]:
        tu = (fixed + v["target"]) / cm
        rows += [("Units for target profit", numf(math.ceil(tu - 1e-9), 0)),
                 ("Sales for target profit", money(tu * price))]
    if v["exp"]:
        rows.append(("Margin of safety", pct((v["exp"] - units) / v["exp"] * 100)))
    return rows


def t_vat(v):
    a, rate = r(v, "amount"), r(v, "rate") / 100
    if v["mode"] == "Add VAT":
        net, vat = a, a * rate
        gross = a + vat
    else:
        net = a / (1 + rate)
        vat, gross = a - net, a
    return [("Net amount", money(net)), ("VAT amount", money(vat)), ("Gross amount", money(gross), True)]


def t_margin(v):
    c, p = r(v, "cost"), r(v, "price")
    prof = p - c
    rows = [("Profit", money(prof), True),
            ("Markup on cost", pct(prof / c * 100) if c else "—"),
            ("Gross margin", pct(prof / p * 100) if p else "—")]
    if v["target"] is not None:
        if v["target"] >= 100:
            raise ValueError("Invalid number")
        rows.append(("Price for target margin", money(c / (1 - v["target"] / 100))))
    return rows


def t_disc(v):
    p, d1, d2 = r(v, "price"), r(v, "d1"), v["d2"] or 0
    f = p * (1 - d1 / 100) * (1 - d2 / 100)
    eff = ((p - f) / p * 100) if p else 0.0
    return [("Final price", money(f), True), ("You save", money(p - f)),
            ("Effective discount", pct(eff))]


def t_pct(v):
    o, n = r(v, "old"), r(v, "new")
    return [("Change", numf(n - o)), ("Percent change", pct((n - o) / abs(o) * 100), True)]


def t_si(v):
    p, rate, y = r(v, "p"), r(v, "rate"), r(v, "y")
    i = p * rate / 100 * y
    return [("Interest", money(i), True), ("Total amount", money(p + i))]


def t_ci(v):
    p, rate, y, n = r(v, "p"), r(v, "rate") / 100, r(v, "y"), r(v, "n")
    if n <= 0:
        raise ValueError("Invalid number")
    fv = p * (1 + rate / n) ** (n * y)
    return [("Future value", money(fv), True), ("Interest earned", money(fv - p)),
            ("Effective annual rate", pct(((1 + rate / n) ** n - 1) * 100))]


def t_loan(v):
    a, rate, y = r(v, "a"), r(v, "rate") / 1200, r(v, "y")
    n = int(round(y * 12))
    if n < 1 or n > 600:
        raise ValueError("Invalid number")
    pm = a / n if rate == 0 else a * rate / (1 - (1 + rate) ** -n)
    rows = [("Monthly payment", money(pm), True), ("Total payments", money(pm * n)),
            ("Total interest", money(pm * n - a)), ("First month interest", money(a * rate)),
            ("First month principal", money(pm - a * rate))]
    sched_mode = v.get("sched", "Yearly")
    bal = a
    if sched_mode == "Monthly":
        rows.append(("TABLE_HEADER", ["Month", "Principal", "Interest", "Balance"]))
        for m in range(1, min(n, 360) + 1):
            intr = bal * rate
            prin = min(pm - intr, bal)
            bal = max(0.0, bal - prin)
            rows.append(("TABLE_ROW", [str(m), numf(prin), numf(intr), numf(bal)]))
    else:
        rows.append(("TABLE_HEADER", ["Year", "Principal", "Interest", "Balance"]))
        yr_p = yr_i = 0.0
        for m in range(1, n + 1):
            intr = bal * rate
            prin = min(pm - intr, bal)
            bal = max(0.0, bal - prin)
            yr_p += prin
            yr_i += intr
            if m % 12 == 0 or m == n:
                yr_num = (m + 11) // 12
                rows.append(("TABLE_ROW", [str(yr_num), numf(yr_p), numf(yr_i), numf(bal)]))
                yr_p = yr_i = 0.0
    return rows


def t_tvm(v):
    a, i, n = r(v, "a"), r(v, "rate") / 100, r(v, "n")
    pmt = v["pmt"] or 0
    rows = [("Future value of lump sum", money(a * (1 + i) ** n), True),
            ("Present value of lump sum", money(a / (1 + i) ** n))]
    if pmt:
        if i == 0:
            fva = pva = pmt * n
        else:
            fva = pmt * ((1 + i) ** n - 1) / i
            pva = pmt * (1 - (1 + i) ** -n) / i
        rows += [("FV of ordinary annuity", money(fva)), ("PV of ordinary annuity", money(pva)),
                 ("FV of annuity due", money(fva * (1 + i))), ("PV of annuity due", money(pva * (1 + i)))]
    return rows


def _npv(i, f):
    return sum(cf / (1 + i) ** t for t, cf in enumerate(f))


def _irr(f):
    lo, hi = -0.99, 10.0
    a, b = _npv(lo, f), _npv(hi, f)
    if a * b > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        m = _npv(mid, f)
        if a * m <= 0:
            hi = mid
        else:
            lo, a = mid, m
    return (lo + hi) / 2


def t_npv(v):
    i = r(v, "rate") / 100
    if i <= -1:
        raise ValueError("Invalid number")
    try:
        f = [float(x) for x in re.split(r"[,;\s،]+", v["flows"].strip()) if x]
    except ValueError:
        raise ValueError("Invalid number")
    if len(f) < 2:
        raise ValueError("Enter at least 2 cash flows")
    npv, irr = _npv(i, f), _irr(f)
    pb, cum = None, 0.0
    for t, cf in enumerate(f):
        prev, cum = cum, cum + cf
        if t > 0 and prev < 0 <= cum and cf > 0:
            pb = t - 1 + (-prev) / cf
            break
    rows = [("NPV", money(npv), True), ("IRR", pct(irr * 100) if irr is not None else "—"),
            ("Payback period", (("{} years", numf(pb)),) if pb is not None else "—")]
    if f[0] < 0:
        rows.append(("Profitability index", numf((npv - f[0]) / -f[0], 3)))
    return rows


def t_zakat(v):
    cash, goods, rec, debt = (v[k] or 0 for k in ("cash", "goods", "rec", "debt"))
    if all(v[k] is None for k in ("cash", "goods", "rec", "debt")):
        raise ValueError("Fill all required fields")
    rate = v["rate"] if v["rate"] is not None else 2.5
    base = cash + goods + rec - debt
    nisab = 85 * v["gold"] if v["gold"] else None
    ok = base > 0 and (nisab is None or base >= nisab)
    rows = [("Zakat base", money(base))]
    if nisab is not None:
        rows += [("Nisab (85 g gold)", money(nisab)), ("Status", ("Nisab reached",) if ok else ("Below nisab",))]
    rows.insert(1, ("Zakat due", money(base * rate / 100 if ok else 0), True))
    return rows


def N(i, label, default=""):
    return (i, label, "n", default, None)


def TX(i, label, hint, h=110):
    return (i, label, "txt", hint, h)


def CH(i, label, opts):
    return (i, label, "ch", opts[0], opts)


TOOLS = {
    "EQ": ("📒", "Accounting equation", [N("a", "Assets"), N("l", "Liabilities"), N("e", "Equity")], t_eq),
    "TB": ("📑", "Trial balance",
           [TX("lines", "Entries: name, debit, credit", "Cash, 5000, 0\nCapital, 0, 5000", 150)], t_tb),
    "RATIO": ("📊", "Financial ratios",
              [N("ca", "Current assets"), N("cl", "Current liabilities"), N("inv", "Inventory"),
               N("tl", "Total liabilities"), N("eq", "Owner's equity"), N("rev", "Revenue"),
               N("cogs", "Cost of goods sold"), N("ni", "Net income"), N("ta", "Total assets")], t_ratio),
    "DEP": ("🏭", "Depreciation",
            [N("cost", "Asset cost"), N("salv", "Salvage value", "0"), N("life", "Useful life (years)", "5"),
             CH("m", "Method", ["Straight-line", "Declining balance (2x)", "Sum-of-years-digits",
                                "Units of production"]),
             TX("units", "Units per year (UOP)", "1000, 2000, 1500", 60), N("total", "Total expected units (UOP)")],
            t_dep),
    "BEP": ("⚖", "Break-even",
            [N("fixed", "Fixed costs"), N("price", "Price per unit"), N("var", "Variable cost per unit"),
             N("target", "Target profit (optional)"), N("exp", "Expected sales units (optional)")], t_bep),
    "VAT": ("🧾", "VAT / Sales tax",
            [N("amount", "Amount"), N("rate", "VAT rate %", "15"), CH("mode", "Mode", ["Add VAT", "Remove VAT"])],
            t_vat),
    "MARGIN": ("💹", "Markup & margin",
               [N("cost", "Cost"), N("price", "Selling price"), N("target", "Target margin % (optional)")], t_margin),
    "DISC": ("🏷", "Discount",
             [N("price", "Price"), N("d1", "Discount %"), N("d2", "Extra discount % (optional)")], t_disc),
    "PCT": ("📈", "% change", [N("old", "Old value"), N("new", "New value")], t_pct),
    "SI": ("💰", "Simple interest", [N("p", "Principal"), N("rate", "Rate % per year"), N("y", "Years")], t_si),
    "CI": ("🏦", "Compound interest",
           [N("p", "Principal"), N("rate", "Rate % per year"), N("y", "Years"), N("n", "Compounds per year", "12")],
           t_ci),
    "LOAN": ("🏠", "Loan payment", [N("a", "Loan amount"), N("rate", "Rate % per year"), N("y", "Years"),
                                     CH("sched", "Schedule", ["Yearly", "Monthly"])], t_loan),
    "TVM": ("⏳", "Time value of money",
            [N("a", "Amount"), N("rate", "Rate % per period"), N("n", "Periods"),
             N("pmt", "Payment per period (optional)")], t_tvm),
    "NPV": ("🎯", "NPV / IRR",
            [N("rate", "Discount rate %", "10"),
             TX("flows", "Cash flows (year 0 first)", "-10000, 3000, 4000, 5000", 80)], t_npv),
    "ZAKAT": ("🕌", "Zakat",
              [N("cash", "Cash & bank"), N("goods", "Trade goods"), N("rec", "Receivables"),
               N("debt", "Short-term debts"), N("gold", "Gold price per gram (optional)"),
               N("rate", "Zakat rate %", "2.5")], t_zakat),
}
ACC_LAYOUT = [["EQ", "TB", "RATIO"], ["DEP", "BEP", "VAT"], ["MARGIN", "DISC", "PCT"],
              ["SI", "CI", "LOAN"], ["TVM", "NPV", "ZAKAT"]]

AR_EXTRA = {
    "ACC": "محاسبة", "ACCOUNTING": "المحاسبة", "Currency": "العملة", "Calculate": "احسب",
    "Copy all": "نسخ الكل", "Tap a tool to begin": "اختر أداة محاسبية للبدء",
    "Accounting equation": "المعادلة المحاسبية", "Trial balance": "ميزان المراجعة",
    "Financial ratios": "النسب المالية", "Depreciation": "الإهلاك", "Break-even": "نقطة التعادل",
    "VAT / Sales tax": "ضريبة القيمة المضافة", "Markup & margin": "هامش الربح", "Discount": "الخصم",
    "% change": "نسبة التغير", "Simple interest": "فائدة بسيطة", "Compound interest": "فائدة مركبة",
    "Loan payment": "قسط القرض", "Time value of money": "القيمة الزمنية للنقود",
    "NPV / IRR": "صافي القيمة الحالية", "Zakat": "الزكاة",
    "Assets": "الأصول", "Liabilities": "الخصوم", "Equity": "حقوق الملكية", "Status": "الحالة",
    "Balanced": "متوازنة", "Not balanced": "غير متوازنة", "Difference": "الفرق",
    "Entries: name, debit, credit": "القيود: الحساب، مدين، دائن", "Accounts": "عدد الحسابات",
    "Total debits": "إجمالي المدين", "Total credits": "إجمالي الدائن",
    "Current assets": "الأصول المتداولة", "Current liabilities": "الخصوم المتداولة", "Inventory": "المخزون",
    "Total liabilities": "إجمالي الخصوم", "Owner's equity": "حقوق الملكية", "Revenue": "الإيرادات",
    "Cost of goods sold": "تكلفة البضاعة المباعة", "Net income": "صافي الدخل", "Total assets": "إجمالي الأصول",
    "Current ratio": "نسبة التداول", "Quick ratio": "نسبة السيولة السريعة",
    "Debt-to-equity": "الديون إلى حقوق الملكية", "Debt ratio": "نسبة الديون",
    "Gross profit margin": "هامش مجمل الربح", "Net profit margin": "هامش صافي الربح",
    "Return on assets": "العائد على الأصول", "Return on equity": "العائد على حقوق الملكية",
    "Asset turnover": "دوران الأصول", "Inventory turnover": "دوران المخزون",
    "Days in inventory": "أيام بقاء المخزون",
    "Asset cost": "تكلفة الأصل", "Salvage value": "القيمة التخريدية", "Useful life (years)": "العمر الإنتاجي (سنوات)",
    "Method": "الطريقة", "Straight-line": "القسط الثابت", "Declining balance (2x)": "القسط المتناقص (ضعف)",
    "Sum-of-years-digits": "مجموع أرقام السنوات", "Units of production": "وحدات الإنتاج",
    "Units per year (UOP)": "الوحدات المنتجة سنوياً", "Total expected units (UOP)": "إجمالي الوحدات المتوقعة",
    "Depreciable base": "الأساس القابل للإهلاك", "Year 1 expense": "إهلاك السنة الأولى",
    "Total depreciation": "مجمع الإهلاك", "Year: expense | book value": "السنة: الإهلاك | القيمة الدفترية",
    "Year {}": "السنة {}",
    "Fixed costs": "التكاليف الثابتة", "Price per unit": "سعر الوحدة",
    "Variable cost per unit": "التكلفة المتغيرة للوحدة", "Target profit (optional)": "الربح المستهدف (اختياري)",
    "Expected sales units (optional)": "الوحدات المتوقعة (اختياري)",
    "Contribution margin / unit": "هامش المساهمة للوحدة", "Contribution margin ratio": "نسبة هامش المساهمة",
    "Break-even units": "وحدات التعادل", "Break-even sales": "مبيعات التعادل",
    "Units for target profit": "وحدات الربح المستهدف", "Sales for target profit": "مبيعات الربح المستهدف",
    "Margin of safety": "هامش الأمان",
    "Amount": "المبلغ", "VAT rate %": "نسبة الضريبة %", "Mode": "الوضع", "Add VAT": "إضافة الضريبة",
    "Remove VAT": "استخراج الضريبة", "Net amount": "المبلغ الصافي", "VAT amount": "قيمة الضريبة",
    "Gross amount": "المبلغ الإجمالي",
    "Cost": "التكلفة", "Selling price": "سعر البيع", "Target margin % (optional)": "هامش مستهدف % (اختياري)",
    "Profit": "الربح", "Markup on cost": "نسبة الإضافة على التكلفة", "Gross margin": "هامش الربح الإجمالي",
    "Price for target margin": "السعر للهامش المستهدف",
    "Price": "السعر", "Discount %": "الخصم %", "Extra discount % (optional)": "خصم إضافي % (اختياري)",
    "Final price": "السعر النهائي", "You save": "قيمة التوفير", "Effective discount": "الخصم الفعلي",
    "Old value": "القيمة القديمة", "New value": "القيمة الجديدة", "Change": "التغير",
    "Percent change": "نسبة التغير",
    "Principal": "المبلغ الأصلي", "Rate % per year": "المعدل % سنوياً", "Years": "السنوات",
    "Interest": "الفائدة", "Total amount": "المبلغ الإجمالي",
    "Compounds per year": "مرات التركيب سنوياً", "Future value": "القيمة المستقبلية",
    "Interest earned": "الفائدة المكتسبة", "Effective annual rate": "المعدل السنوي الفعلي",
    "Loan amount": "مبلغ القرض", "Monthly payment": "القسط الشهري", "Total payments": "إجمالي الدفعات",
    "Total interest": "إجمالي الفوائد", "First month interest": "فائدة الشهر الأول",
    "First month principal": "أصل القسط في الشهر الأول",
    "Rate % per period": "المعدل % للفترة", "Periods": "عدد الفترات",
    "Payment per period (optional)": "الدفعة الدورية (اختياري)",
    "Future value of lump sum": "القيمة المستقبلية لمبلغ مقطوع",
    "Present value of lump sum": "القيمة الحالية لمبلغ مقطوع",
    "FV of ordinary annuity": "ق. مستقبلية لدفعات عادية", "PV of ordinary annuity": "ق. حالية لدفعات عادية",
    "FV of annuity due": "ق. مستقبلية لدفعات مقدمة", "PV of annuity due": "ق. حالية لدفعات مقدمة",
    "Discount rate %": "معدل الخصم %", "Cash flows (year 0 first)": "التدفقات النقدية (السنة 0 أولاً)",
    "NPV": "صافي القيمة الحالية", "IRR": "معدل العائد الداخلي", "Payback period": "فترة الاسترداد",
    "{} years": "{} سنة", "Profitability index": "مؤشر الربحية",
    "Cash & bank": "النقد والبنوك", "Trade goods": "عروض التجارة", "Receivables": "الديون المستحقة لك",
    "Short-term debts": "الديون قصيرة الأجل", "Gold price per gram (optional)": "سعر جرام الذهب (اختياري)",
    "Zakat rate %": "نسبة الزكاة %", "Zakat base": "وعاء الزكاة", "Nisab (85 g gold)": "النصاب (85 جم ذهب)",
    "Zakat due": "الزكاة المستحقة", "Nisab reached": "بلغ النصاب", "Below nisab": "لم يبلغ النصاب",
    "Fill all required fields": "أكمل الحقول المطلوبة", "Leave exactly one field blank": "اترك حقلاً واحداً فقط فارغاً",
    "Enter at least 2 cash flows": "أدخل تدفقين نقديين على الأقل",
    "Contribution margin must be positive": "هامش المساهمة يجب أن يكون موجباً",
    "Invalid line {}": "سطر غير صالح {}",
}


# ---------------------------------------------------------------- UI
class NumInput(TextInput):
    """Numbers only; Arabic-Indic digits are converted on the fly."""

    def insert_text(self, substring, from_undo=False):
        s = "".join(c for c in substring.translate(G["A2E"]) if c in "0123456789.-")
        return super().insert_text(s, from_undo=from_undo)


class DateInput(NumInput):
    """Date field: digits plus the separators of the chosen date format."""

    def insert_text(self, substring, from_undo=False):
        s_ = "".join(c for c in substring.translate(G["A2E"]) if c in "0123456789-/.")
        return TextInput.insert_text(self, s_, from_undo=from_undo)


def _style_input(ti):
    col = G["col"]
    ti.background_normal = ti.background_active = ""
    ti.background_color = col("number")
    ti.foreground_color = col("text")
    ti.cursor_color = col("operator")
    ti.hint_text_color = col("secondary")
    ti.font_size = sp(15)
    ti.padding = [dp(10), dp(10), dp(10), dp(8)]
    ti.write_tab = False
    if not isinstance(ti, NumInput) and is_ar():
        ti.halign = "right"


def _label(text, color, font, halign, size_hint_x=1, bold=False, fs=14, markup=False):
    lb = Label(text=text, color=color, font_name=font, font_size=sp(fs), bold=bold,
               halign=halign, valign="middle", size_hint_x=size_hint_x, markup=markup)
    lb.bind(size=lambda o, v: setattr(o, "text_size", v))
    return lb


# ---------------------------------------------------------------- books: permanent accounts + journal + inventory
NF = AR_FONT or DEF_FONT        # font for user-typed names (Latin + Arabic)
ACC_TYPES = {"A": "Asset", "L": "Liability", "E": "Equity", "R": "Revenue", "X": "Expense"}
DEFAULT_CHART = [
    ("1010", "Cash", "A"), ("1020", "Bank", "A"), ("1100", "Accounts receivable", "A"),
    ("1200", "Inventory", "A"), ("1300", "Prepaid expenses", "A"), ("1500", "Equipment", "A"),
    ("1590", "Accumulated depreciation", "A"),
    ("2010", "Accounts payable", "L"), ("2100", "Notes payable", "L"), ("2200", "Accrued expenses", "L"),
    ("2300", "VAT payable", "L"),
    ("3010", "Owner's capital", "E"), ("3020", "Owner's drawings", "E"), ("3100", "Retained earnings", "E"),
    ("4010", "Sales revenue", "R"), ("4020", "Sales returns", "R"), ("4100", "Other revenue", "R"),
    ("5010", "Cost of goods sold", "X"), ("5100", "Rent expense", "X"), ("5110", "Salaries expense", "X"),
    ("5120", "Utilities expense", "X"), ("5130", "Depreciation expense", "X"),
    ("5140", "Advertising expense", "X"), ("5150", "Other expenses", "X"),
]
BOOKS = {"accounts": [{"code": c, "name": n, "type": t} for c, n, t in DEFAULT_CHART],
         "entries": [], "seq": 1, "debts": [], "debts_seq": 1, "fx_rates": {},
         "invoices": [], "inv_seq": 1, "bank_notices": [], "bn_seq": 1, "receipts": []}
TEMPLATES = [  # (name, debit account, credit account)
    ("Owner investment", "1010", "3010"), ("Cash sale", "1010", "4010"), ("Credit sale", "1100", "4010"),
    ("Collect from customer", "1010", "1100"), ("Buy inventory (cash)", "1200", "1010"),
    ("Buy inventory (credit)", "1200", "2010"), ("Pay supplier", "2010", "1010"), ("Pay rent", "5100", "1010"),
    ("Pay salaries", "5110", "1010"), ("Buy equipment (cash)", "1500", "1010"),
    ("Record depreciation", "5130", "1590"), ("Owner drawings", "3020", "1010"),
    ("Record cost of goods sold", "5010", "1200"),
]
INV_METHODS = ("FIFO", "LIFO", "Weighted average")
INV_KINDS = {"B": "B", "BEG": "B", "P": "P", "PUR": "P", "S": "S", "SALE": "S",
             "ر": "B", "ش": "P", "ب": "S", "م": "S"}


def has_ar(s):
    return any("\u0600" <= c <= "\u06FF" for c in s)


def nm(name):
    """Display name: translated (defaults) and shaped when Arabic."""
    if is_ar():
        return tr(name)
    return _shape(name) if has_ar(name) else name


def _fix(text, font):
    """User-typed Arabic in an English UI still needs shaping + an Arabic-capable font."""
    if has_ar(text) and not is_ar():
        return _shape(text), NF
    return text, font


def numg(x):
    return f"{x:,.4f}".rstrip("0").rstrip(".")


def acct(code):
    for a in BOOKS["accounts"]:
        if a["code"] == code:
            return a
    return None


def acct_disp(code):
    a = acct(code)
    return f"{code}  {nm(a['name'] if a else '?')}"


def acct_sorted():
    return sorted(BOOKS["accounts"], key=lambda a: a["code"])


def acct_options():
    return [(tr("All accounts (trial balance)"), "*")] + [(acct_disp(a["code"]), a["code"]) for a in acct_sorted()]


def tally(since=None):
    """Account totals; `since` (ISO date) limits it to entries on/after that day."""
    t = {}
    for e in BOOKS["entries"]:
        if since and e["date"] < since:
            continue
        for code, d, c in e["lines"]:
            x = t.setdefault(code, [0.0, 0.0])
            x[0] += d
            x[1] += c
    return t


def _atomic_json_write(path, data):
    """Write JSON beside its target and atomically replace it after fsync."""
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".bayan-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def _validated_backup(data):
    """Normalize old backup shapes and reject malformed book collections."""
    if not isinstance(data, dict):
        raise ValueError("Invalid backup file")
    if "books" not in data and "accounts" in data and "entries" in data:
        data = {"books": data}
    books = data.get("books")
    if not isinstance(books, dict):
        raise ValueError("Invalid backup file")
    if not isinstance(books.get("accounts"), list) or not isinstance(books.get("entries"), list):
        raise ValueError("Invalid backup file")
    for key in ("debts", "invoices", "bank_notices", "receipts"):
        if key in books and not isinstance(books[key], list):
            raise ValueError("Invalid backup file")
    if "fx_rates" in books and not isinstance(books["fx_rates"], dict):
        raise ValueError("Invalid backup file")
    return data


def _spreadsheet_safe(value):
    """Prefix spreadsheet formula-leading text to prevent formula injection."""
    if isinstance(value, str) and value.lstrip("\t\r\n ").startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def validate_entry(date, desc, raw_lines):
    """raw_lines: [(code|None, debit, credit)] -> entry dict (not yet stored)."""
    try:
        date = parse_date(date)
    except ValueError:
        raise ValueError("Invalid date")
    out = []
    for i, (code, d, c) in enumerate(raw_lines, 1):
        if code is None and not (d or c):
            continue
        if code is None:
            raise ValueError("Line {}: choose an account|%d" % i)
        if d < 0 or c < 0:
            raise ValueError("Invalid number")
        if d and c:
            raise ValueError("Line {}: use debit or credit only|%d" % i)
        if not d and not c:
            raise ValueError("Line {}: enter an amount|%d" % i)
        out.append([code, d, c])
    if len(out) < 2:
        raise ValueError("Add at least two lines")
    if abs(sum(x[1] for x in out) - sum(x[2] for x in out)) >= 0.005:
        raise ValueError("Entry is not balanced")
    return {"id": BOOKS["seq"], "date": date, "desc": desc.strip(), "lines": out}


def post_entry(e):
    BOOKS["entries"].append(e)
    BOOKS["seq"] = max(BOOKS["seq"], e["id"]) + 1


def journal_text():
    out = []
    for e in BOOKS["entries"]:
        out.append(f"#{e['id']}  {fdate(e['date'])}  {e['desc']}".rstrip())
        for code, d, c in e["lines"]:
            a = acct(code)
            name = raw(("{}  {}", code, a["name"] if a else "?"))
            amt = raw(("{} {}", "Dr", f"{d:,.2f}")) if d else "      " + raw(("{} {}", "Cr", f"{c:,.2f}"))
            out.append(f"  {name}    {amt}")
    return "\n".join(out)


# ---- ledger / trial balance / statements (generic tools)
def t_ldg(v):
    code, t = v["acct"], tally()
    if not t:
        raise ValueError("No journal entries yet")
    if code == "*":
        rows, dr, cr = [("Trial balance", "")], 0.0, 0.0
        for a in acct_sorted():
            if a["code"] in t:
                net = t[a["code"]][0] - t[a["code"]][1]
                s, amt = ("Dr", net) if net >= 0 else ("Cr", -net)
                dr, cr = dr + (amt if s == "Dr" else 0), cr + (amt if s == "Cr" else 0)
                rows.append((("{}  {}", a["code"], a["name"]), ("{} {}", s, f"{amt:,.2f}")))
        return rows + [("Total debits", money(dr)), ("Total credits", money(cr)),
                       ("Difference", money(dr - cr), True),
                       ("Status", ("Balanced",) if abs(dr - cr) < 0.005 else ("Not balanced",))]
    a = acct(code)
    rows, run, td, tc = [(("{}  {}", code, a["name"]), "")], 0.0, 0.0, 0.0
    for e in BOOKS["entries"]:
        for c_, d, c in e["lines"]:
            if c_ != code:
                continue
            run, td, tc = run + d - c, td + d, tc + c
            s, amt = ("Dr", d) if d else ("Cr", c)
            rs, ra = ("Dr", run) if run >= 0 else ("Cr", -run)
            rows.append((("{} · {}", fdate(e["date"]), e["desc"] or "#%d" % e["id"]),
                         ("{} {} | {} {}", s, f"{amt:,.2f}", f"{ra:,.2f}", rs)))
    if len(rows) == 1:
        raise ValueError("No entries for this account")
    rs, ra = ("Dr", run) if run >= 0 else ("Cr", -run)
    return rows + [("Total debits", money(td)), ("Total credits", money(tc)),
                   ("Balance", ("{} {}", rs, money(ra)), True)]


def t_fs(v):
    t_all = tally()
    if not t_all:
        raise ValueError("No journal entries yet")
    which = v["which"]
    fy = v.get("period") == "Current fiscal year"
    start = fiscal_start() if fy else None
    t = tally(start.isoformat()) if fy else t_all

    def bal(tt, a, sign):
        return sign * (tt[a["code"]][0] - tt[a["code"]][1])

    def lbl(a):
        return ("{}  {}", a["code"], a["name"])

    def pnl(tt):
        accts = [a for a in acct_sorted() if a["code"] in tt]
        rev = [(a, bal(tt, a, -1)) for a in accts if a["type"] == "R"]
        exp = [(a, bal(tt, a, 1)) for a in accts if a["type"] == "X"]
        tot_rev = sum(x for _, x in rev)
        cogs = sum(x for a, x in exp if a["code"] == "5010")
        other = sum(x for a, x in exp if a["code"] != "5010")
        return rev, exp, tot_rev, cogs, other, tot_rev - cogs - other
    rows = []
    if which in ("Both", "Income statement"):
        rev, exp, tot_rev, cogs, other, ni = pnl(t)
        rows.append(("Income statement", ""))
        if fy:
            rows.append(("Fiscal year from", fdate(start.isoformat())))
        rows += [(lbl(a), money(x)) for a, x in rev]
        rows.append(("Total revenue", money(tot_rev)))
        if cogs:
            rows += [("Cost of goods sold", money(cogs)), ("Gross profit", money(tot_rev - cogs))]
        rows += [(lbl(a), money(x)) for a, x in exp if a["code"] != "5010"]
        rows += [("Total expenses", money(cogs + other)), ("Net income", money(ni), which != "Both")]
    if which in ("Both", "Balance sheet"):
        ni_all = pnl(t_all)[5]               # the balance sheet is always "to date"
        accts = [a for a in acct_sorted() if a["code"] in t_all]
        ass = [(a, bal(t_all, a, 1)) for a in accts if a["type"] == "A"]
        lia = [(a, bal(t_all, a, -1)) for a in accts if a["type"] == "L"]
        eqa = [(a, bal(t_all, a, -1)) for a in accts if a["type"] == "E"]
        ta, tl = sum(x for _, x in ass), sum(x for _, x in lia)
        te = sum(x for _, x in eqa) + ni_all
        rows += [("Balance sheet", ""), ("Assets", "")] + [(lbl(a), money(x)) for a, x in ass]
        rows += [("Total assets", money(ta), True), ("Liabilities", "")] + [(lbl(a), money(x)) for a, x in lia]
        rows += [("Total liabilities", money(tl)), ("Equity", "")] + [(lbl(a), money(x)) for a, x in eqa]
        rows += [("Net income", money(ni_all)), ("Total equity", money(te)),
                 ("Total liabilities & equity", money(tl + te)),
                 ("Status", ("Balanced",) if abs(ta - tl - te) < 0.005 else ("Not balanced",))]
    return rows


# ---- inventory valuation
def _inv_events(txt):
    lines = [x for x in txt.replace("،", ",").splitlines() if x.strip()]
    if not lines:
        raise ValueError("Fill all required fields")
    ev = []
    for i, ln in enumerate(lines, 1):
        t = [x for x in re.split(r"[,;\s]+", ln.strip()) if x]
        k = INV_KINDS.get(t[0].upper()) if t else None
        if k is None or len(t) < (3 if k in "BP" else 2):
            raise ValueError("Invalid line {}|%d" % i)
        q, c = parse(t[1]), (parse(t[2]) if len(t) > 2 else None)
        if q <= 0 or (c is not None and c < 0):
            raise ValueError("Invalid number")
        ev.append((k, q, c, i))
    return ev


def _inv_perpetual(ev, method):
    layers, tq, tc, cogs = [], 0.0, 0.0, 0.0
    for k, q, c, i in ev:
        if k in "BP":
            layers.append([q, c])
            tq, tc = tq + q, tc + q * c
            continue
        if q > tq + 1e-9:
            raise ValueError("Not enough stock for sale {}|%d" % i)
        if method == "Weighted average":
            cost = q * tc / tq                      # moving average
        else:
            cost, need, idx = 0.0, q, (0 if method == "FIFO" else -1)
            while need > 1e-12:
                take = min(need, layers[idx][0])
                cost += take * layers[idx][1]
                layers[idx][0] -= take
                need -= take
                if layers[idx][0] <= 1e-12:
                    layers.pop(idx)
        cogs, tc, tq = cogs + cost, tc - cost, tq - q
    return {"cogs": cogs, "end": tc, "units": tq,
            "layers": [] if method == "Weighted average" else layers}


def _inv_periodic(ev, method):
    layers = [[q, c] for k, q, c, i in ev if k in "BP"]
    avail_q = sum(l[0] for l in layers)
    avail_c = sum(l[0] * l[1] for l in layers)
    sold = sum(q for k, q, c, i in ev if k == "S")
    if sold > avail_q + 1e-9:
        raise ValueError("Sales exceed goods available")
    end_q, kept, end_val = avail_q - sold, [], 0.0
    if method == "Weighted average":
        end_val = end_q * avail_c / avail_q if avail_q else 0.0
    else:                                           # FIFO keeps the newest layers, LIFO the oldest
        need = end_q
        for q, c in (layers[::-1] if method == "FIFO" else layers):
            if need <= 1e-12:
                break
            take = min(need, q)
            kept.append([take, c])
            end_val += take * c
            need -= take
        if method == "FIFO":
            kept = kept[::-1]
    return {"cogs": avail_c - end_val, "end": end_val, "units": end_q, "layers": kept}


def t_inv(v):
    ev = _inv_events(v["lines"])
    calc_ = _inv_perpetual if v["sys"] == "Perpetual" else _inv_periodic
    res = {m: calc_(ev, m) for m in INV_METHODS}
    x = res[v["m"]]
    avail = sum(q * c for k, q, c, i in ev if k in "BP")
    sales = [(q, c) for k, q, c, i in ev if k == "S"]
    rows = [("Goods available for sale", money(avail)), ("Cost of goods sold", money(x["cogs"]), True),
            ("Ending inventory", money(x["end"])), ("Units on hand", numg(x["units"]))]
    if sales and all(p is not None for _, p in sales):
        rev = sum(q * p for q, p in sales)
        rows += [("Sales revenue", money(rev)), ("Gross profit", money(rev - x["cogs"]))]
    if x["layers"]:
        rows.append(("Ending layers", ""))
        rows += [(("Layer {}", i), f"{numg(q)} × {c:,.2f}") for i, (q, c) in enumerate(x["layers"], 1)]
    elif v["m"] == "Weighted average" and x["units"] > 1e-12:
        rows.append(("Average cost", money(x["end"] / x["units"])))
    rows.append(("TABLE_HEADER", ["Method", "COGS", "Ending inv."]))
    rows += [("TABLE_ROW", [m, f"{res[m]['cogs']:,.2f}", f"{res[m]['end']:,.2f}"]) for m in INV_METHODS]
    return rows


def CH(i, label, opts):  # noqa: N802  (opts may be a callable returning [(display, key)])
    return (i, label, "ch", None if callable(opts) else opts[0], opts)


TOOLS.update({
    "JRN": ("📔", "Journal entry", None, None),
    "JBK": ("📚", "Journal book", None, None),
    "COA": ("📂", "Chart of accounts", None, None),
    "LDG": ("📘", "Ledger & trial balance", [CH("acct", "Account", acct_options)], t_ldg, True),
    "FS": ("📋", "Financial statements",
           [CH("which", "Show", ["Both", "Income statement", "Balance sheet"]),
            CH("period", "Income period", ["All time", "Current fiscal year"])], t_fs, True),
    "INV": ("📦", "Inventory valuation",
            [TX("lines", "Transactions (B=begin, P=purchase, S=sale)", "B 100 5\nP 50 6\nS 70 10\nP 40 7\nS 60 10", 160),
             CH("sys", "System", ["Perpetual", "Periodic"]), CH("m", "Method", list(INV_METHODS))], t_inv),
})
ACC_LAYOUT = [["JRN", "JBK", "LDG"], ["COA", "FS", "INV"], ["EQ", "TB", "RATIO"], ["DEP", "BEP", "VAT"],
              ["MARGIN", "DISC", "PCT"], ["SI", "CI", "LOAN"], ["TVM", "NPV", "ZAKAT"]]

_DEFAULT_NAMES_AR = {
    "Cash": "الصندوق (النقدية)", "Bank": "البنك", "Accounts receivable": "العملاء (ذمم مدينة)",
    "Prepaid expenses": "مصروفات مدفوعة مقدماً", "Equipment": "المعدات", "Accumulated depreciation": "مجمع الإهلاك",
    "Accounts payable": "الموردون (ذمم دائنة)", "Notes payable": "أوراق الدفع", "Accrued expenses": "مصروفات مستحقة",
    "VAT payable": "ضريبة القيمة المضافة المستحقة", "Owner's capital": "رأس المال",
    "Owner's drawings": "مسحوبات المالك", "Retained earnings": "الأرباح المحتجزة",
    "Sales revenue": "إيرادات المبيعات", "Sales returns": "مردودات المبيعات", "Other revenue": "إيرادات أخرى",
    "Rent expense": "مصروف الإيجار", "Salaries expense": "مصروف الرواتب", "Utilities expense": "مصروف المرافق",
    "Depreciation expense": "مصروف الإهلاك", "Advertising expense": "مصروف الدعاية", "Other expenses": "مصروفات أخرى",
}
AR_EXTRA.update(_DEFAULT_NAMES_AR)
AR_EXTRA.update({
    "Journal entry": "قيد يومية", "Journal book": "دفتر اليومية", "Chart of accounts": "دليل الحسابات",
    "Ledger & trial balance": "الأستاذ وميزان المراجعة", "Financial statements": "القوائم المالية",
    "Inventory valuation": "تقييم المخزون",
    "Asset": "أصل", "Liability": "التزام", "Expense": "مصروف", "Revenues": "الإيرادات", "Expenses": "المصروفات",
    "Account": "الحساب", "Debit": "مدين", "Credit": "دائن", "Dr": "مدين", "Cr": "دائن", "Date": "التاريخ",
    "Description": "البيان", "Template": "قالب جاهز", "Choose template": "اختر قالباً", "Fill": "تعبئة",
    "Add line": "+ سطر", "Post entry": "ترحيل القيد", "Entry #{} posted": "تم ترحيل القيد رقم {}",
    "Invalid date": "تاريخ غير صالح (YYYY-MM-DD)", "Line {}: choose an account": "السطر {}: اختر حساباً",
    "Line {}: use debit or credit only": "السطر {}: مدين أو دائن فقط",
    "Line {}: enter an amount": "السطر {}: أدخل مبلغاً", "Add at least two lines": "أضف سطرين على الأقل",
    "Entry is not balanced": "القيد غير متوازن", "No journal entries yet": "لا توجد قيود بعد",
    "Delete": "حذف", "Confirm": "تأكيد", "Copy journal": "نسخ الدفتر", "Account in use": "الحساب مستخدم في قيود",
    "Enter account name": "أدخل اسم الحساب", "Code already exists": "الرمز موجود مسبقاً",
    "Code (optional)": "الرمز (اختياري)", "Name": "الاسم", "Type": "النوع", "Add account": "إضافة حساب",
    "Account added": "تمت إضافة الحساب", "Deleted": "تم الحذف",
    "All accounts (trial balance)": "كل الحسابات (ميزان المراجعة)",
    "No entries for this account": "لا توجد حركات على هذا الحساب", "Balance": "الرصيد",
    "Both": "الاثنان", "Income statement": "قائمة الدخل", "Balance sheet": "الميزانية العمومية", "Show": "العرض",
    "Total revenue": "إجمالي الإيرادات", "Gross profit": "مجمل الربح", "Total expenses": "إجمالي المصروفات",
    "Total equity": "إجمالي حقوق الملكية", "Total liabilities & equity": "إجمالي الخصوم وحقوق الملكية",
    "Owner investment": "استثمار المالك", "Cash sale": "بيع نقدي", "Credit sale": "بيع آجل",
    "Collect from customer": "تحصيل من عميل", "Buy inventory (cash)": "شراء بضاعة نقداً",
    "Buy inventory (credit)": "شراء بضاعة آجلاً", "Pay supplier": "سداد مورد", "Pay rent": "دفع إيجار",
    "Pay salaries": "دفع رواتب", "Buy equipment (cash)": "شراء معدات نقداً",
    "Record depreciation": "إثبات الإهلاك", "Owner drawings": "مسحوبات المالك",
    "Record cost of goods sold": "إثبات تكلفة البضاعة المباعة",
    "Transactions (B=begin, P=purchase, S=sale)": "الحركات (B رصيد أول، P شراء، S بيع: كمية سعر)",
    "System": "النظام", "Perpetual": "مستمر", "Periodic": "دوري",
    "FIFO": "الوارد أولاً صادر أولاً (FIFO)", "LIFO": "الوارد أخيراً صادر أولاً (LIFO)",
    "Weighted average": "المتوسط المرجح", "Goods available for sale": "البضاعة المتاحة للبيع",
    "Ending inventory": "مخزون آخر المدة", "Units on hand": "الوحدات المتبقية", "Sales revenue": "إيرادات المبيعات", "Value": "القيمة",
    "Switch to Calculator": "العودة إلى الآلة الحاسبة",
    "Switch to Accounting Studio": "الانتقال إلى جناح المحاسبة",
    "Ending layers": "دفعات آخر المدة", "Layer {}": "الدفعة {}", "Average cost": "متوسط التكلفة",
    "Comparison: COGS | Ending inventory": "المقارنة: تكلفة المبيعات | مخزون آخر المدة",
    "Not enough stock for sale {}": "المخزون لا يكفي للبيع في السطر {}",
    "Sales exceed goods available": "المبيعات أكبر من البضاعة المتاحة",
})


# ---------------------------------------------------------------- UI building blocks
class AcctOption(ThemedOption):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.font_name = NF


def _shell(app, title, size=(0.95, 0.92)):
    box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
    sv = ScrollView()
    grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(8), padding=[0, 0, 0, dp(10)])
    grid.bind(minimum_height=grid.setter("height"))
    sv.add_widget(grid)
    box.add_widget(sv)
    key, app._tip_key = getattr(app, "_tip_key", None), None
    _add_tip(app, grid, key)
    return app.make_popup(tr(title), box, size), grid, box


def _row(grid, label, widget, h=46, wx=0.44):
    ar = is_ar()
    rw = BoxLayout(size_hint_y=None, height=dp(h), spacing=dp(10))
    lb = _label(tr(label), col("secondary"), AR_FONT if ar else DEF_FONT, "right" if ar else "left", wx, fs=13.5)
    widget.size_hint_x = 1 - wx
    for x in ((widget, lb) if ar else (lb, widget)):
        rw.add_widget(x)
    grid.add_widget(rw)


def _bar(box, pop, items):
    btns = []
    for kind, key, cb, wx in items:
        b = RoundedButton(kind, markup=True, text=trm(key), size_hint_x=wx, font_size=sp(13))
        b.bind(on_release=cb)
        btns.append(b)
    c = RoundedButton("special", markup=True, text=trm("Close"), size_hint_x=0.5, font_size=sp(13))
    c.bind(on_release=pop.dismiss)
    btns.append(c)
    if len(btns) <= 3:
        bar = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        for x in (btns[::-1] if is_ar() else btns):
            bar.add_widget(x)
        box.add_widget(bar)
    else:
        mid = (len(btns) + 1) // 2
        for chunk in (btns[:mid], btns[mid:]):
            bar = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
            for b in chunk:
                b.size_hint_x = 1
            for x in (chunk[::-1] if is_ar() else chunk):
                bar.add_widget(x)
            box.add_widget(bar)


def _card(w):
    with w.canvas.before:
        Color(*col("number"))
        rr = RoundedRectangle(pos=w.pos, size=w.size, radius=[dp(12)])
    w.bind(pos=lambda o, v: setattr(rr, "pos", v), size=lambda o, v: setattr(rr, "size", v))


def _confirm_btn(kind, do, h=None):
    """Two-tap delete button: first tap arms it, second tap runs `do`."""
    b = RoundedButton(kind, markup=True, text=trm("Delete"), font_size=sp(12))

    def tap(*_):
        if getattr(b, "_armed", False):
            return do()
        b._armed, b.text = True, trm("Confirm")

        def back(dt):
            b._armed, b.text = False, trm("Delete")
        Clock.schedule_once(back, 3)
    b.bind(on_release=tap)
    return b


def _acct_spinner(app, wx=0.5):
    mp = {"—": None}
    mp.update({acct_disp(a["code"]): a["code"] for a in acct_sorted()})
    s = Spinner(text="—", values=list(mp), option_cls=AcctOption, size_hint_x=wx, font_name=NF)
    app.style_spinner(s)
    return s, mp


def _pv(s):
    try:
        return parse(s, 0.0)
    except ValueError:
        return 0.0


def _err_label(msg_lbl, msg, ok=False):
    k, *a = msg.split("|")
    msg_lbl.text = tr(k, *a)
    msg_lbl.color = col("operator" if ok else "special")
    msg_lbl.font_name = AR_FONT if is_ar() else DEF_FONT


# ---------------------------------------------------------------- journal entry form
def open_journal(app, edit_entry=None):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    pop, grid, box = _shell(app, "Journal entry")
    date_in = DateInput(text=fdate(edit_entry["date"] if edit_entry else datetime.date.today().isoformat()), multiline=False)
    desc_in = TextInput(text=edit_entry["desc"] if edit_entry else "", multiline=False, font_name=NF, hint_text=tr("Description"))
    amt_in = NumInput(multiline=False, input_type="number", hint_text="0")
    for w in (date_in, desc_in, amt_in):
        _style_input(w)
    _row(grid, "Date", date_in)
    _row(grid, "Description", desc_in)
    tmap = {tr(n): (d, c) for n, d, c in TEMPLATES}
    tpl = Spinner(text=tr("Choose template"), values=list(tmap), option_cls=ThemedOption, font_name=lf)
    app.style_spinner(tpl)
    _row(grid, "Template", tpl)
    fill_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
    fill_btn = RoundedButton("func", markup=True, text=trm("Fill"), size_hint_x=0.4, font_size=sp(13))
    amt_in.size_hint_x = 0.6
    for x in ((fill_btn, amt_in) if ar else (amt_in, fill_btn)):
        fill_row.add_widget(x)
    grid.add_widget(fill_row)

    hdr = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(4))
    hl = [(_label(tr("Account"), col("operator"), lf, "center", 0.5, True, 12)),
          (_label(tr("Debit"), col("operator"), lf, "center", 0.25, True, 12)),
          (_label(tr("Credit"), col("operator"), lf, "center", 0.25, True, 12))]
    for x in (hl[::-1] if ar else hl):
        hdr.add_widget(x)
    grid.add_widget(hdr)
    lines_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    lines_box.bind(minimum_height=lines_box.setter("height"))
    grid.add_widget(lines_box)
    tot = _label("", col("secondary"), lf, "center", 1, True, 13)
    tot.size_hint_y, tot.height = None, dp(30)
    msg = _label("", col("special"), lf, "center", 1, True, 13)
    msg.size_hint_y, msg.height = None, dp(30)
    grid.add_widget(tot)
    grid.add_widget(msg)
    rows = []

    def upd(*_):
        d = sum(_pv(r_[2].text) for r_ in rows)
        c = sum(_pv(r_[3].text) for r_ in rows)
        tot.text = f"{tr('Debit')}: {d:,.2f}     {tr('Credit')}: {c:,.2f}     {tr('Difference')}: {d - c:,.2f}"
        tot.color = col("operator" if (d > 0 and abs(d - c) < 0.005) else "secondary")
        tot.font_name = lf

    def add_line(*_):
        rw = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(4))
        s, mp = _acct_spinner(app, 0.5)
        deb = NumInput(multiline=False, input_type="number", hint_text="0", size_hint_x=0.25)
        cre = NumInput(multiline=False, input_type="number", hint_text="0", size_hint_x=0.25)
        for w in (deb, cre):
            _style_input(w)
            w.bind(text=upd)
        for x in ((cre, deb, s) if ar else (s, deb, cre)):
            rw.add_widget(x)
        lines_box.add_widget(rw)
        rows.append((s, mp, deb, cre))

    def fill(*_):
        pair = tmap.get(tpl.text)
        if not pair:
            return
        amt = _pv(amt_in.text)
        for (s, mp, deb, cre), code, side in ((rows[0], pair[0], "d"), (rows[1], pair[1], "c")):
            s.text = acct_disp(code) if acct(code) else "—"
            deb.text = (f"{amt:g}" if amt and side == "d" else "")
            cre.text = (f"{amt:g}" if amt and side == "c" else "")
        upd()

    def post(*_):
        try:
            e = validate_entry((date_in.text or "").translate(A2E).strip(), desc_in.text,
                               [(mp.get(s.text), _pv(deb.text), _pv(cre.text)) for s, mp, deb, cre in rows])
        except ValueError as ex:
            return _err_label(msg, str(ex))
        if edit_entry is not None:
            edit_entry["date"] = e["date"]
            edit_entry["desc"] = e["desc"]
            edit_entry["lines"] = e["lines"]
            eid = edit_entry["id"]
            pop.dismiss()
        else:
            post_entry(e)
            eid = e["id"]
        app.save()
        total = sum(x[1] for x in e["lines"])
        app.acc_last, app.acc_title = money(total), "Journal entry"
        app.refresh()
        app.toast(lab("📔", "Entry #{} posted", eid))
        app.sparkle(app.display, 12, True)
        _err_label(msg, "Entry #{} posted|%d" % e["id"], True)
        desc_in.text = amt_in.text = ""
        for s, mp, deb, cre in rows:
            deb.text = cre.text = ""
        upd()

    fill_btn.bind(on_release=fill)
    if edit_entry and edit_entry.get("lines"):
        for code_, d_, c_ in edit_entry["lines"]:
            add_line()
            s_, _mp, deb_, cre_ = rows[-1]
            s_.text = acct_disp(code_) if acct(code_) else "—"
            deb_.text = f"{d_:g}" if d_ else ""
            cre_.text = f"{c_:g}" if c_ else ""
    else:
        add_line()
        add_line()
    upd()

    def sample_jrn():
        if edit_entry is not None or len(rows) < 2:
            return
        desc_in.text = "مبيعات نقدية (مثال)" if ar else "Cash sale (example)"
        tpl.text = tr("Cash sale")
        amt_in.text = "5000"
        fill()
    SAMPLES["JRN"] = sample_jrn
    _bar(box, pop, [("op", "Post entry", post, 1), ("func", "Add line", add_line, 0.6)])
    pop.open()


# ---------------------------------------------------------------- journal book (list + delete)
def open_jbook(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    start = "right" if ar else "left"
    pop, grid, box = _shell(app, "Journal book")

    q_in = TextInput(multiline=False, font_name=NF, hint_text=tr("Search entries..."), size_hint_y=None, height=dp(38))
    _style_input(q_in)
    list_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
    list_box.bind(minimum_height=list_box.setter("height"))
    grid.add_widget(q_in)
    grid.add_widget(list_box)

    def build(*_):
        list_box.clear_widgets()
        q = (q_in.text or "").strip().lower()
        ents = BOOKS["entries"]
        shown = 0
        for e in reversed(ents[-100:]):
            blob = f"#{e['id']} {e['date']} {e['desc']} " + " ".join(
                f"{c} {acct(c)['name'] if acct(c) else ''} {AR.get(acct(c)['name'], '') if acct(c) else ''}"
                for c, _, _ in e["lines"]
            )
            if q and q not in blob.lower():
                continue
            shown += 1
            n = len(e["lines"])
            card = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(30 + 26 * n + 40),
                             padding=dp(8), spacing=dp(2))
            _card(card)
            head, _hf = _fix(f"#{e['id']}   {fdate(e['date'])}   {nm(e['desc'])}" if e["desc"] else
                             f"#{e['id']}   {fdate(e['date'])}", NF)
            hl = _label(head, col("operator"), NF, start, 1, True, 14)
            hl.size_hint_y, hl.height = None, dp(28)
            card.add_widget(hl)
            for code, d, c in e["lines"]:
                rw = BoxLayout(size_hint_y=None, height=dp(26), spacing=dp(4))
                a = _label(("      " if c else "") + acct_disp(code), col("text"), NF, start, 0.5, False, 13)
                a.shorten = True
                dl = _label(f"{d:,.2f}" if d else "", col("text"), DEF_FONT, "center", 0.25, False, 13)
                cl = _label(f"{c:,.2f}" if c else "", col("text"), DEF_FONT, "center", 0.25, False, 13)
                for x in ((cl, dl, a) if ar else (a, dl, cl)):
                    rw.add_widget(x)
                card.add_widget(rw)

            def do_del(e=e):
                BOOKS["entries"].remove(e)
                app.save()
                app.toast(lab("🗑", "Deleted"))
                build()

            def do_edit(_b, e=e):
                pop.dismiss()
                open_journal(app, edit_entry=e)

            def do_rev(_b, e=e):
                rev_lines = [[c_, cr_, dr_] for c_, dr_, cr_ in e["lines"]]
                re_e = {"id": BOOKS["seq"], "date": datetime.date.today().isoformat(),
                        "desc": f"REV #{e['id']} {e['desc']}".strip(), "lines": rev_lines}
                post_entry(re_e)
                app.save()
                app.toast(lab("🔁", "Entry #{} posted", re_e["id"]))
                build()

            db = _confirm_btn("special", do_del)
            eb = RoundedButton("func", markup=True, text=trm("Edit"), font_size=sp(12))
            eb.bind(on_release=do_edit)
            rb = RoundedButton("func", markup=True, text=trm("Reverse"), font_size=sp(12))
            rb.bind(on_release=do_rev)
            holder = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
            for x in ((db, rb, eb) if ar else (eb, rb, db)):
                holder.add_widget(x)
            card.add_widget(holder)
            list_box.add_widget(card)
        if not shown:
            lb = _label(tr("No journal entries yet"), col("secondary"), lf, "center")
            lb.size_hint_y, lb.height = None, dp(60)
            list_box.add_widget(lb)

    def copy_all(*_):
        Clipboard.copy(journal_text())
        app.toast(lab("📋", "Copied: {}", f"{len(BOOKS['entries'])}"))

    def _jrows():
        out = []
        for e in BOOKS["entries"]:
            for code, d, c in e["lines"]:
                a = acct(code)
                out.append([f"#{e['id']}", e["date"], e["desc"], f"{code} {a['name'] if a else ''}", f"{d:,.2f}", f"{c:,.2f}"])
        return out

    def exp_pdf(*_):
        p, fn = export_pdf_file(app, "journal_book", raw("Journal book"),
                                ["#", raw("Date"), raw("Description"), raw("Account"), raw("Debit"), raw("Credit")], _jrows())
        notify_exported(app, p, fn)

    def exp_xlsx(*_):
        p, fn = export_xlsx_file(app, "journal_book", raw("Journal book"),
                                 ["#", raw("Date"), raw("Description"), raw("Account"), raw("Debit"), raw("Credit")], _jrows())
        notify_exported(app, p, fn)

    q_in.bind(text=build)
    build()
    _bar(box, pop, [("op", "PDF", exp_pdf, 0.5), ("func", "Excel", exp_xlsx, 0.5), ("func", "Copy journal", copy_all, 0.8)])
    pop.open()


# ---------------------------------------------------------------- chart of accounts (permanent accounts)
def _next_code(typ):
    base = {"A": 1000, "L": 2000, "E": 3000, "R": 4000, "X": 5000}[typ]
    used = [int(a["code"]) for a in BOOKS["accounts"] if a["code"].isdigit() and base <= int(a["code"]) < base + 1000]
    return str(max(used + [base]) + 10)


def add_account(name, typ, code=""):
    name, code = name.strip(), code.strip()
    if not name:
        raise ValueError("Enter account name")
    if code:
        if not code.isdigit():
            raise ValueError("Invalid number")
        if acct(code):
            raise ValueError("Code already exists")
    else:
        code = _next_code(typ)
    BOOKS["accounts"].append({"code": code, "name": name, "type": typ})
    return code


def account_used(code):
    return any(l[0] == code for e in BOOKS["entries"] for l in e["lines"])


def open_coa(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    start = "right" if ar else "left"
    pop, grid, box = _shell(app, "Chart of accounts")
    name_in = TextInput(multiline=False, font_name=NF, hint_text=tr("Name"))
    code_in = NumInput(multiline=False, input_type="number")
    tmap = {tr(v): k for k, v in ACC_TYPES.items()}
    type_sp = Spinner(text=list(tmap)[0], values=list(tmap), option_cls=ThemedOption, font_name=lf)
    app.style_spinner(type_sp)
    for w in (name_in, code_in):
        _style_input(w)
    _row(grid, "Name", name_in)
    _row(grid, "Type", type_sp)
    _row(grid, "Code (optional)", code_in)
    list_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    list_box.bind(minimum_height=list_box.setter("height"))

    def build():
        list_box.clear_widgets()
        for a in acct_sorted():
            rw = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
            _card(rw)
            c = _label(a["code"], col("operator"), DEF_FONT, "center", 0.16, True, 13)
            n = _label(nm(a["name"]), col("text"), NF, start, 0.46, False, 13)
            n.shorten = True
            t = _label(tr(ACC_TYPES[a["type"]]), col("secondary"), lf, "center", 0.2, False, 12)

            def do_del(a=a):
                if account_used(a["code"]):
                    return app.toast(trm("Account in use"))
                BOOKS["accounts"].remove(a)
                app.save()
                build()
            d = _confirm_btn("special", do_del)
            d.size_hint_x = 0.18
            for x in ((d, t, n, c) if ar else (c, n, t, d)):
                rw.add_widget(x)
            list_box.add_widget(rw)

    def add(*_):
        try:
            code = add_account(name_in.text, tmap.get(type_sp.text, "A"), code_in.text)
        except ValueError as ex:
            return app.toast(trm(str(ex)))
        app.save()
        name_in.text = code_in.text = ""
        app.toast(lab("✅", "Account added"))
        build()

    coa_q = TextInput(multiline=False, font_name=NF, hint_text=tr("Search accounts..."), size_hint_y=None, height=dp(38))
    _style_input(coa_q)
    grid.add_widget(coa_q)
    grid.add_widget(list_box)

    def build_filtered(*_):
        list_box.clear_widgets()
        q = (coa_q.text or "").strip().lower()
        for a in acct_sorted():
            nm_disp = nm(a["name"])
            if q and (q not in a["code"].lower() and q not in a["name"].lower() and q not in AR.get(a["name"], "").lower()):
                continue
            rw = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
            _card(rw)
            c = _label(a["code"], col("operator"), DEF_FONT, "center", 0.16, True, 13)
            n = _label(nm_disp, col("text"), NF, start, 0.46, False, 13)
            n.shorten = True
            t = _label(tr(ACC_TYPES[a["type"]]), col("secondary"), lf, "center", 0.2, False, 12)
            def do_del(a=a):
                if account_used(a["code"]):
                    return app.toast(trm("Account in use"))
                BOOKS["accounts"].remove(a)
                app.save()
                build_filtered()
            d = _confirm_btn("special", do_del)
            d.size_hint_x = 0.18
            for x in ((d, t, n, c) if ar else (c, n, t, d)):
                rw.add_widget(x)
            list_box.add_widget(rw)
    build = build_filtered
    coa_q.bind(text=build_filtered)
    build_filtered()
    _bar(box, pop, [("op", "Add account", add, 1)])
    pop.open()


CUSTOM = {"JRN": open_journal, "JBK": open_jbook, "COA": open_coa}


# ---------------------------------------------------------------- generic tool form (replaces the earlier one)
TOOL_DISCLAIMER = {
    "ZAKAT": ("Helper tool only, not Sharia advice. Zakat rules vary by school of thought and by the type of asset; ask a qualified scholar or your zakat authority before paying.",
              "أداة مساعدة فقط وليست فتوى شرعية. تختلف أحكام الزكاة باختلاف المذهب ونوع المال؛ اسأل عالماً مؤهلاً أو جهة الزكاة قبل الدفع."),
    "VAT": ("Helper tool only, not tax advice. Rates and rules depend on your country and the item; confirm with your tax authority or accountant.",
            "أداة مساعدة فقط وليست استشارة ضريبية. تختلف النسب والأحكام حسب البلد والسلعة؛ تأكد من الجهة الضريبية أو محاسب مؤهل."),
    "PAY": ("Helper tool only, not accounting or legal advice. Insurance, tax and end-of-service rules depend on local labour law and the contract; confirm with an accountant or HR.",
            "أداة مساعدة فقط وليست استشارة محاسبية أو قانونية. تختلف أحكام التأمينات والضريبة ونهاية الخدمة حسب نظام العمل المحلي والعقد؛ تأكد من محاسب أو الموارد البشرية."),
}


def _tool_disclaimer(key):
    """(english, arabic) disclaimer for zakat / tax / payroll tools, else None."""
    return TOOL_DISCLAIMER.get(key)


def open_tool(app, key):
    """Open a tool page; _shell() consumes app._tip_key to show the first-open tip banner."""
    app._tip_key = key
    try:
        return _open_tool(app, key)
    finally:
        app._tip_key = None


def _open_tool(app, key):
    if key in CUSTOM:
        return CUSTOM[key](app)
    emoji, title, fields, fn, *rest = TOOLS[key]
    auto = bool(rest and rest[0])
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    vf = SYM_FONT if (STATE["adigits"] and SYM_FONT) else DEF_FONT
    start, end = ("right", "left") if ar else ("left", "right")
    try:
        if platform == "android":
            Window.softinput_mode = "below_target"
    except Exception:
        pass
    pop, grid, box = _shell(app, title)

    cur = Spinner(text=STATE["cur"], values=list(CURRENCIES), option_cls=ThemedOption)
    app.style_spinner(cur)
    cur.bind(text=lambda _w, t: (STATE.__setitem__("cur", t), app.save(), app.update_status()))
    _row(grid, "Currency", cur)

    inputs = []
    prefill = ""
    if key in ("WORDS", "ROUND"):
        raw_last = (getattr(app, "acc_last", "") or getattr(app, "ans", "") or "").split()[0].replace(",", "")
        try:
            float(raw_last)
            prefill = raw_last
        except Exception:
            pass
    for fid, label, kind, default, extra in fields:
        if kind == "n":
            init_txt = prefill if (fid == "num" and prefill and not default) else default
            w = NumInput(text=init_txt, multiline=False, input_type="number")
            _style_input(w)
            _row(grid, label, w)
            inputs.append((fid, kind, w, None))
        elif kind == "txt":
            w = TextInput(hint_text=default, multiline=True)
            _style_input(w)
            if ar:
                w.font_name = AR_FONT
            _row(grid, label, w, extra)
            inputs.append((fid, kind, w, None))
        else:
            if callable(extra):
                mp = {d: k for d, k in extra()}
                w = Spinner(text=list(mp)[0], values=list(mp), option_cls=AcctOption, font_name=NF)
            else:
                mp = {tr(o): o for o in extra}
                w = Spinner(text=list(mp)[0], values=list(mp), option_cls=ThemedOption, font_name=lf)
            app.style_spinner(w)
            _row(grid, label, w)
            inputs.append((fid, kind, w, mp))

    out = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    out.bind(minimum_height=out.setter("height"))
    grid.add_widget(out)
    state = {"raw": "", "main": ""}
    disc = _tool_disclaimer(key)
    if disc:
        d_txt = disc[1] if ar else disc[0]
        d_lb = Label(text=(_shape_multiline(d_txt, 38) if ar else d_txt), color=col("secondary"),
                     font_name=lf, font_size=sp(12), halign="right" if rtl() else "left",
                     valign="top", size_hint_y=None)
        d_lb.bind(width=lambda o, w: setattr(o, "text_size", (w, None)),
                  texture_size=lambda o, ts: setattr(o, "height", ts[1] + dp(10)))
        grid.add_widget(d_lb)

    def collect():
        v = {}
        for fid, kind, w, mp in inputs:
            if kind == "n":
                v[fid] = parse(w.text)
            elif kind == "txt":
                v[fid] = w.text.translate(A2E)
            else:
                v[fid] = mp.get(w.text, w.text)
        return v

    def fail(msg):
        out.clear_widgets()
        k, *a = msg.split("|")
        lb = _label(tr(k, *a), col("special"), lf, "center", bold=True)
        lb.size_hint_y, lb.height = None, dp(40)
        out.add_widget(lb)
        buzz(0.06)

    def calc(*_):
        try:
            rows = fn(collect())
        except ZeroDivisionError:
            return fail("Cannot divide by zero")
        except OverflowError:
            return fail("Number too large")
        except ValueError as ex:
            return fail(str(ex) or "Invalid expression")
        except Exception:
            return fail("Invalid expression")
        out.clear_widgets()
        lines = [raw(title)]
        exp_rows = []
        tbl_idx = 0
        for row in rows:
            label, value = row[0], row[1]
            if label in ("TABLE_HEADER", "TABLE_ROW") and isinstance(value, list):
                is_hdr = label == "TABLE_HEADER"
                rw = BoxLayout(size_hint_y=None, height=dp(32 if is_hdr else 28), spacing=dp(2), padding=[dp(4), 0])
                if is_hdr:
                    with rw.canvas.before:
                        Color(*col("func"))
                        _rr = RoundedRectangle(pos=rw.pos, size=rw.size, radius=[dp(6)])
                    rw.bind(pos=lambda o, v, r_=_rr: setattr(r_, "pos", v), size=lambda o, v, r_=_rr: setattr(r_, "size", v))
                    tbl_idx = 0
                else:
                    if tbl_idx % 2 == 1:
                        _card(rw)
                    tbl_idx += 1
                cols_seq = value[::-1] if ar else value
                rendered_cells = []
                for ci, cell in enumerate(cols_seq):
                    cs = str(cell)
                    ct = tr(cs) if (cs in AR) else cs
                    cf = lf if (cs in AR or has_ar(cs)) else vf
                    ct, cf = _fix(ct, cf)
                    rw.add_widget(_label(ct, col("operator" if is_hdr else "text"), cf, "center", 1, bold=is_hdr, fs=11 if is_hdr else 12))
                for cell in value:
                    cs = str(cell)
                    rendered_cells.append(raw(cs) if cs in AR else cs)
                out.add_widget(rw)
                lines.append(" | ".join(rendered_cells))
                exp_rows.append(rendered_cells)
                continue
            main = len(row) > 2 and row[2]
            ltxt, lfnt = _fix(T_(label), lf)
            if value == "":                                   # section header
                out.add_widget(_label(ltxt, col("operator"), lfnt, start, bold=True, fs=13))
                lines.append(raw(label))
                exp_rows.append([raw(label)])
                continue
            if isinstance(value, tuple):                       # translatable value
                L = value[0] if isinstance(value[0], tuple) else value
                vtxt, vraw, vfont = dig(T_(L)), raw(L), lf
            else:
                vtxt, vraw, vfont = dig(value), value, vf
            if has_ar(vraw) and len(vraw) > 26:
                vtxt = _shape_multiline(vraw, 26)
                vfont = AR_FONT or vfont
            else:
                vtxt, vfont = _fix(vtxt, vfont)
            long_ = len(vraw) > 18
            n_lines = max(vtxt.count("\n") + 1, (len(vraw) + 23) // 24 if long_ else 1)
            wa = 0.38 if long_ else 0.5
            rh = max(dp(46 if main else 34), dp(22 * n_lines + 14))
            rw = BoxLayout(size_hint_y=None, height=rh, spacing=dp(6))
            a = _label(ltxt, col("text" if main else "secondary"), lfnt, start, wa, bold=main)
            a.shorten = True
            b = _label(vtxt, col("operator" if main else "text"), vfont, end, 1 - wa, bold=True,
                       fs=16 if (main and long_) else (20 if main else (13 if long_ else 15)))
            for x in ((b, a) if ar else (a, b)):
                rw.add_widget(x)
            out.add_widget(rw)
            lines.append(f"{raw(label)}: {vraw}")
            exp_rows.append([raw(label), vraw])
            if main:
                state["main"] = vraw
        if disc:
            lines.append(disc[0])
            exp_rows.append([disc[0]])
        state["raw"] = "\n".join(lines)
        state["exp_rows"] = exp_rows
        app.acc_last, app.acc_title = state["main"], title
        app.refresh()
        app.pulse_display()
        app.stagger(out.children[::-1], 0.02)

    def copy_all(*_):
        if state["raw"]:
            Clipboard.copy(state["raw"])
            app.toast(lab("📋", "Copied: {}", state["main"]))

    def exp_csv(*_):
        data = state.get("exp_rows") or state.get("rows_data")
        if not data:
            return
        max_c = max(len(r_) for r_ in data)
        norm = [r_ + [""] * (max_c - len(r_)) for r_ in data]
        hdrs = [raw("Item"), raw("Value")] + [""] * max(0, max_c - 2)
        p, fn = export_csv_file(app, key.lower(), hdrs if max_c == 2 else None, norm)
        app.toast(lab("📄", "Saved: {}", fn))
    def exp_pdf(*_):
        data = state.get("exp_rows") or state.get("rows_data")
        if not data:
            return
        max_c = max(len(r_) for r_ in data)
        norm = [r_ + [""] * (max_c - len(r_)) for r_ in data]
        hdrs = [raw("Item"), raw("Value")] if max_c == 2 else None
        p, fn = export_pdf_file(app, key.lower(), raw(title), hdrs, norm)
        app.toast(lab("📑", "Saved: {}", fn))
    def calc_wrap(*a):
        calc(*a)
    _bar(box, pop, [("op", "Calculate", calc_wrap, 0.9), ("func", "Copy all", copy_all, 0.55),
                    ("func", "CSV", exp_csv, 0.35), ("func", "PDF", exp_pdf, 0.35)])
    if auto:
        calc_wrap()
    pop.open()


def _label_keys(app):
    lab, sp_ = G["lab"], sp
    for b in app.buttons:
        key = getattr(b, "key", None) or b.text
        if key not in TOOLS:
            continue
        b.key = key
        b.markup, b.halign, b.valign, b.font_size = True, "center", "middle", sp_(14)
        b.text = lab(TOOLS[key][0], TOOLS[key][1])
        if not getattr(b, "_acc_bound", False):
            b.bind(size=lambda o, v: setattr(o, "text_size", (v[0] - dp(12), v[1])))
            b._acc_bound = True
            b.text_size = (b.width - dp(12), b.height)




# ==========================================
# SMART UTILITIES, INVOICES, DEBTS, FX, TAPE & EXPORT
# ==========================================
def _export_dir(app=None):
    base = app.user_data_dir if app is not None else os.getcwd()
    d = os.path.join(base, "exports")
    os.makedirs(d, exist_ok=True)
    return d


def _receipts_dir(app=None):
    base = app.user_data_dir if app is not None else os.getcwd()
    d = os.path.join(base, "receipts")
    os.makedirs(d, exist_ok=True)
    return d


def _ensure_camera_permission():
    """Ask for CAMERA + storage permissions on Android at the moment they're needed
    (required on API 23+); a no-op everywhere else."""
    if request_permissions is None or Permission is None:
        return True
    perms = [Permission.CAMERA]      # photos go to the app's private folder, so no storage permission is needed
    try:
        if all(check_permission(p) for p in perms):
            return True
        request_permissions(perms)
        return all(check_permission(p) for p in perms)
    except Exception:
        return False


def capture_receipt_photo(app, on_done):
    """Open the device camera, save the shot under <app>/receipts/, and hand the
    saved file path to on_done(path_or_None). Falls back to a clear error toast
    when no camera is available (desktop, emulator without one, or plyer missing)."""
    if _plyer_camera is None:
        app.toast(trm("Camera not available on this device"))
        return on_done(None)
    if not _ensure_camera_permission():
        app.toast(trm("Camera permission denied"))
        return on_done(None)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(_receipts_dir(app), f"receipt_{ts}.jpg")

    def _cb(fp):
        ok = fp and os.path.exists(fp) and os.path.getsize(fp) > 0
        Clock.schedule_once(lambda _dt: on_done(fp if ok else None), 0)

    try:
        _plyer_camera.take_picture(filename=path, on_complete=_cb)
    except Exception:
        app.toast(trm("Camera not available on this device"))
        on_done(None)


def open_receipt_scanner(app):
    """Accounting-studio tool: snap a photo of a paper receipt/invoice and keep it
    attached to the books (BOOKS['receipts']) so it can be matched to a journal
    entry or Bankak/Cashi notice later. Pure capture + filing; no OCR is bundled."""
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    pop, grid, box = _shell(app, "Receipt scanner")

    status_lbl = _label(tr("Tap Capture to open the camera"), col("secondary"), lf, "center", 1, False, 13)
    status_lbl.size_hint_y, status_lbl.height = None, dp(60)
    grid.add_widget(status_lbl)

    note_in = TextInput(multiline=False, font_name=NF, hint_text=tr("Note (optional)"))
    _style_input(note_in)
    _row(grid, "Note", note_in)

    list_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    list_box.bind(minimum_height=list_box.setter("height"))
    grid.add_widget(list_box)

    def build():
        list_box.clear_widgets()
        items = BOOKS.setdefault("receipts", [])
        for it in reversed(items[-30:]):
            rw = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
            _card(rw)
            fn_disp, ff = _fix(f"{fdate(it['date'])}  {os.path.basename(it['path'])}  {it.get('note','')}".strip(), NF)
            lbl = _label(fn_disp, col("text"), ff, "right" if ar else "left", 0.78, False, 12)
            lbl.shorten = True
            op = RoundedButton("func", markup=True, text=trm("Open"), size_hint_x=0.22, font_size=sp(11))
            op.bind(on_release=lambda _b, p=it["path"]: open_path_os(p))
            for x in ((op, lbl) if ar else (lbl, op)):
                rw.add_widget(x)
            list_box.add_widget(rw)
        if not items:
            lb = _label(tr("No receipts captured yet"), col("secondary"), lf, "center")
            lb.size_hint_y, lb.height = None, dp(50)
            list_box.add_widget(lb)

    def after_capture(path):
        if not path:
            status_lbl.text = tr("Capture failed or cancelled")
            status_lbl.color = col("special")
            return
        BOOKS.setdefault("receipts", []).append({
            "date": datetime.date.today().isoformat(), "path": path, "note": note_in.text.strip(),
        })
        app.save()
        note_in.text = ""
        status_lbl.text = tr("Saved: {}", os.path.basename(path))
        status_lbl.color = col("operator")
        app.toast(lab("📷", "Saved: {}", os.path.basename(path)))
        app.sparkle(app.display, 10, True)
        build()

    def do_capture(*_):
        status_lbl.text = tr("Opening camera...")
        status_lbl.color = col("secondary")
        capture_receipt_photo(app, after_capture)

    build()
    _bar(box, pop, [("op", "Capture", do_capture, 0.8), ("func", "Open folder", lambda *_: open_path_os(_receipts_dir(app)), 0.7)])
    pop.open()


def export_csv_file(app, prefix, headers, rows):
    import csv
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    fn = f"{prefix}_{ts}.csv"
    path = os.path.join(_export_dir(app), fn)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if headers:
            w.writerow(headers)
        for row in rows:
            w.writerow([_spreadsheet_safe(value) for value in row])
    return path, fn


def _pdf_text(s):
    s = str(s)
    return _shape(s) if has_ar(s) else s


def company_lines():
    """Company name + tax number from Settings > Accounting (empty list when not filled in)."""
    c = STATE.get("company") or {}
    out = []
    if c.get("name"):
        out.append(c["name"])
    if c.get("tax_id"):
        out.append(f"{raw('Tax ID')}: {c['tax_id']}")
    return out


def export_pdf_file(app, prefix, title, headers, rows, subtitle=""):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    fn = f"{prefix}_{ts}.pdf"
    path = os.path.join(_export_dir(app), fn)
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

        font_name = "Helvetica"
        font_path = AR_FONT or "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
        if font_path and os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont("CalcFont", font_path))
                font_name = "CalcFont"
            except Exception:
                pass

        doc = SimpleDocTemplate(path, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        t_style = ParagraphStyle("CalcTitle", parent=styles["Title"], fontName=font_name, fontSize=16, leading=22,
                                 alignment=2 if has_ar(title) else 0)
        s_style = ParagraphStyle("CalcSub", parent=styles["Normal"], fontName=font_name, fontSize=10, leading=14,
                                 textColor=colors.grey, alignment=2 if has_ar(subtitle or title) else 0)
        story = []
        comp = STATE.get("company") or {}
        logo = comp.get("logo")
        if logo and os.path.isfile(logo):
            try:
                from reportlab.platypus import Image as _RLImage
                im = _RLImage(logo)
                k = 46.0 / max(im.imageHeight, 1)
                im.drawHeight, im.drawWidth = 46.0, im.imageWidth * k
                im.hAlign = "RIGHT" if has_ar(title) else "LEFT"
                story += [im, Spacer(1, 6)]
            except Exception:
                pass
        c_style = ParagraphStyle("CalcCompany", parent=styles["Normal"], fontName=font_name, fontSize=11, leading=15,
                                 alignment=2 if has_ar(title) else 0)
        for ln in company_lines():
            story.append(Paragraph(_pdf_text(ln), c_style))
        if story:
            story.append(Spacer(1, 8))
        story.append(Paragraph(_pdf_text(title), t_style))
        if subtitle:
            story.append(Paragraph(_pdf_text(subtitle), s_style))
        story.append(Spacer(1, 14))

        rtl_pdf = has_ar(title) or any(has_ar(str(h)) for h in (headers or [])) or any(has_ar(str(c)) for rw in rows for c in rw)
        h_cell = ParagraphStyle("CalcHCell", parent=styles["Normal"], fontName=font_name, fontSize=10, leading=13,
                                textColor=colors.white, alignment=2 if rtl_pdf else 0)
        c_cell = ParagraphStyle("CalcCell", parent=styles["Normal"], fontName=font_name, fontSize=9.5, leading=13,
                                textColor=colors.black, alignment=2 if rtl_pdf else 0)
        data = []
        if headers:
            h_seq = headers[::-1] if rtl_pdf else headers
            data.append([Paragraph(_pdf_text(h), h_cell) for h in h_seq])
        for row in rows:
            r_seq = row[::-1] if rtl_pdf else row
            data.append([Paragraph(_pdf_text(c), c_cell) for c in r_seq])
        if data:
            ncols = max(len(r_) for r_ in data)
            col_w = (A4[0] - 72) / max(ncols, 1)
            tbl = Table(data, colWidths=[col_w] * ncols, repeatRows=1 if headers else 0)
            tbl.setStyle(TableStyle([
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A52")) if headers else ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
                ("ROWBACKGROUNDS", (0, 1 if headers else 0), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(tbl)
        doc.build(story)
        return path, fn
    except Exception:
        # Fallback to plain text if reportlab is unavailable
        fn_txt = f"{prefix}_{ts}.txt"
        path_txt = os.path.join(_export_dir(app), fn_txt)
        with open(path_txt, "w", encoding="utf-8") as f:
            for ln in company_lines():
                f.write(ln + "\n")
            f.write(title + "\n")
            if subtitle:
                f.write(subtitle + "\n")
            f.write("-" * 40 + "\n")
            if headers:
                f.write(" | ".join(str(h) for h in headers) + "\n")
            for row in rows:
                f.write(" | ".join(str(c) for c in row) + "\n")
        return path_txt, fn_txt


# ---------------------------------------------------------------- Tafqeet (Numbers to Words)
_AR_ONES = ["", "واحد", "اثنان", "ثلاثة", "أربعة", "خمسة", "ستة", "سبعة", "ثمانية", "تسعة"]
_AR_TENS = ["", "عشرة", "عشرون", "ثلاثون", "أربعون", "خمسون", "ستون", "سبعون", "ثمانون", "تسعون"]
_AR_TEENS = ["عشرة", "أحد عشر", "اثنا عشر", "ثلاثة عشر", "أربعة عشر", "خمسة عشر",
             "ستة عشر", "سبعة عشر", "ثمانية عشر", "تسعة عشر"]
_AR_HUNS = ["", "مائة", "مائتان", "ثلاثمائة", "أربعمائة", "خمسمائة", "ستمائة", "سبعمائة", "ثمانمائة", "تسعمائة"]
_AR_SCALES = [
    ("", "", "", ""),
    ("ألف", "ألفان", "آلاف", "ألفاً"),
    ("مليون", "مليونان", "ملايين", "مليوناً"),
    ("مليار", "ملياران", "مليارات", "ملياراً"),
    ("تريليون", "تريليونان", "تريليونات", "تريليوناً"),
]

_CUR_WORDS_AR = {
    "NONE": ("", "", "", ""),
    "SAR": ("ريال سعودي", "ريالان", "ريالات", "هللة"),
    "SDG": ("جنيه سوداني", "جنيهان", "جنيهات", "قرش"),
    "EGP": ("جنيه مصري", "جنيهان", "جنيهات", "قرش"),
    "USD": ("دولار أمريكي", "دولاران", "دولارات", "سنت"),
    "EUR": ("يورو", "يوروان", "يورو", "سنت"),
    "AED": ("درهم إماراتي", "درهمان", "دراهم", "فلس"),
    "KWD": ("دينار كويتي", "ديناران", "دنانير", "فلس"),
    "QAR": ("ريال قطري", "ريالان", "ريالات", "درهم"),
    "GBP": ("جنيه إسترليني", "جنيهان", "جنيهات", "بنس"),
}

_CUR_WORDS_EN = {
    "NONE": ("", "", "", ""),
    "SAR": ("Saudi Riyal", "Saudi Riyals", "Halala", "Halalas"),
    "SDG": ("Sudanese Pound", "Sudanese Pounds", "Piastre", "Piastres"),
    "EGP": ("Egyptian Pound", "Egyptian Pounds", "Piastre", "Piastres"),
    "USD": ("US Dollar", "US Dollars", "Cent", "Cents"),
    "EUR": ("Euro", "Euros", "Cent", "Cents"),
    "AED": ("UAE Dirham", "UAE Dirhams", "Fils", "Fils"),
    "KWD": ("Kuwaiti Dinar", "Kuwaiti Dinars", "Fils", "Fils"),
    "QAR": ("Qatari Riyal", "Qatari Riyals", "Dirham", "Dirhams"),
    "GBP": ("British Pound", "British Pounds", "Pence", "Pence"),
}


def _ar_under_1000(n):
    parts = []
    h, rem = divmod(n, 100)
    if h:
        parts.append(_AR_HUNS[h])
    if rem:
        if rem < 10:
            parts.append(_AR_ONES[rem])
        elif rem < 20:
            parts.append(_AR_TEENS[rem - 10])
        else:
            o, t = rem % 10, rem // 10
            if o:
                parts.append(f"{_AR_ONES[o]} و{_AR_TENS[t]}")
            else:
                parts.append(_AR_TENS[t])
    return " و".join(parts)


def _ar_int(n):
    if n == 0:
        return "صفر"
    groups = []
    idx = 0
    while n > 0:
        n, chunk = divmod(n, 1000)
        if chunk:
            if idx == 0:
                groups.append(_ar_under_1000(chunk))
            else:
                sg, du, pl, acc = _AR_SCALES[idx]
                if chunk == 1:
                    groups.append(sg)
                elif chunk == 2:
                    groups.append(du)
                elif 3 <= chunk <= 10:
                    groups.append(f"{_ar_under_1000(chunk)} {pl}")
                else:
                    groups.append(f"{_ar_under_1000(chunk)} {acc}")
        idx += 1
    return " و".join(reversed(groups))


def num_to_words_ar(amount, cur_code="NONE"):
    neg = amount < 0
    amount = abs(round(float(amount), 2))
    whole = int(amount)
    frac = int(round((amount - whole) * 100))
    if frac == 100:
        whole += 1
        frac = 0
    txt = _ar_int(whole)
    cw = _CUR_WORDS_AR.get(cur_code, ("", "", "", ""))
    if cw[0]:
        if whole == 1:
            txt = f"{cw[0]}"
        elif whole == 2:
            txt = f"{cw[1]}"
        elif 3 <= (whole % 100) <= 10:
            txt = f"{txt} {cw[2]}"
        else:
            txt = f"{txt} {cw[0]}"
    if frac > 0:
        ftxt = _ar_int(frac)
        if cw[3]:
            txt = f"{txt} و{ftxt} {cw[3]}"
        else:
            txt = f"{txt} فاصلة {ftxt}"
    if neg:
        txt = f"سالب {txt}"
    return f"{txt} فقط لا غير"


_EN_ONES = ["", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
            "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
            "Seventeen", "Eighteen", "Nineteen"]
_EN_TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]
_EN_SCALES = ["", "Thousand", "Million", "Billion", "Trillion"]


def _en_under_1000(n):
    parts = []
    h, rem = divmod(n, 100)
    if h:
        parts.append(f"{_EN_ONES[h]} Hundred")
    if rem:
        if rem < 20:
            parts.append(_EN_ONES[rem])
        else:
            t, o = divmod(rem, 10)
            parts.append(f"{_EN_TENS[t]}-{_EN_ONES[o]}" if o else _EN_TENS[t])
    return " ".join(parts)


def _en_int(n):
    if n == 0:
        return "Zero"
    parts = []
    idx = 0
    while n > 0:
        n, chunk = divmod(n, 1000)
        if chunk:
            w = _en_under_1000(chunk)
            parts.append(f"{w} {_EN_SCALES[idx]}".strip())
        idx += 1
    return " ".join(reversed(parts))


def num_to_words_en(amount, cur_code="NONE"):
    neg = amount < 0
    amount = abs(round(float(amount), 2))
    whole = int(amount)
    frac = int(round((amount - whole) * 100))
    if frac == 100:
        whole += 1
        frac = 0
    txt = _en_int(whole)
    cw = _CUR_WORDS_EN.get(cur_code, ("", "", "", ""))
    if cw[0]:
        txt = f"{txt} {cw[0] if whole == 1 else cw[1]}"
    if frac > 0:
        ftxt = _en_int(frac)
        if cw[2]:
            txt = f"{txt} and {ftxt} {cw[2] if frac == 1 else cw[3]}"
        else:
            txt = f"{txt} point {ftxt}"
    if neg:
        txt = f"Minus {txt}"
    return f"{txt} Only"


def t_words(v):
    n = r(v, "num")
    c = v.get("cur_w", "NONE")
    ar_w = num_to_words_ar(n, c)
    en_w = num_to_words_en(n, c)
    return [("Number", numg(n)), ("Arabic (Tafqeet)", ar_w, True), ("English", en_w)]


# ---------------------------------------------------------------- Rounding
def _round_half_up(x, decimals=0):
    factor = 10 ** decimals
    if x >= 0:
        return math.floor(x * factor + 0.5) / factor
    return math.ceil(x * factor - 0.5) / factor


def t_round(v):
    x = r(v, "num")
    return [
        ("Nearest integer", str(int(_round_half_up(x, 0))), True),
        ("2 decimal places", f"{_round_half_up(x, 2):.2f}"),
        ("3 decimal places", f"{_round_half_up(x, 3):.3f}"),
        ("Round up (ceil)", str(math.ceil(x))),
        ("Round down (floor)", str(math.floor(x))),
        ("Nearest 0.5", numg(_round_half_up(x * 2, 0) / 2.0)),
        ("Nearest 5", numg(_round_half_up(x / 5.0, 0) * 5.0)),
        ("Nearest 10", numg(_round_half_up(x / 10.0, 0) * 10.0)),
    ]


# ---------------------------------------------------------------- Quick Income Statement
def t_inc(v):
    rev = r(v, "rev")
    cogs = v["cogs"] or 0.0
    opex = v["opex"] or 0.0
    oinc = v["oinc"] or 0.0
    oexp = v["oexp"] or 0.0
    gp = rev - cogs
    ebit = gp - opex
    ni = ebit + oinc - oexp
    rows = [
        ("Revenue", money(rev)),
        ("Cost of goods sold", money(cogs)),
        ("Gross profit", money(gp), True),
        ("Gross profit margin", pct(gp / rev * 100) if rev else "—"),
        ("Operating expenses", money(opex)),
        ("Operating profit", money(ebit)),
    ]
    if oinc:
        rows.append(("Other revenue", money(oinc)))
    if oexp:
        rows.append(("Other / tax expenses", money(oexp)))
    rows += [
        ("Net profit", money(ni), True),
        ("Net profit margin", pct(ni / rev * 100) if rev else "—"),
        ("Status", ("Profit",) if ni >= 0 else ("Loss",)),
    ]
    return rows


# ---------------------------------------------------------------- Pure helpers for Tape, Invoice, Debts
def recalc_tape_items(items, default_tax_rate=15.0):
    running = 0.0
    out = []
    for it in items:
        op = it.get("op", "+")
        try:
            v = float(str(it.get("val", "0")).translate(A2E).replace(",", "").strip() or 0.0)
        except ValueError:
            v = 0.0
        rate = float(it.get("rate", default_tax_rate)) / 100.0
        if op == "=":
            running = v
        elif op == "+":
            running += v
        elif op in ("-", "−"):
            running -= v
        elif op in ("×", "*"):
            running *= v
        elif op in ("÷", "/"):
            running = (running / v) if v != 0 else 0.0
        elif op == "TAX+":
            base = v if v != 0 else running
            running = base * (1.0 + rate)
        elif op == "TAX-":
            base = v if v != 0 else running
            running = base / (1.0 + rate) if (1.0 + rate) != 0 else 0.0
        out.append((it, running))
    return out, running


def calc_invoice(items, disc_val=0.0, disc_mode="%", tax_rate=15.0):
    sub = sum(max(0.0, float(q)) * max(0.0, float(p)) for _name, q, p in items)
    disc = sub * (disc_val / 100.0) if disc_mode == "%" else min(sub, max(0.0, disc_val))
    net = max(0.0, sub - disc)
    tax = net * max(0.0, tax_rate) / 100.0
    total = net + tax
    return {"subtotal": sub, "discount": disc, "net": net, "tax": tax, "total": total}


def calc_debts_summary(debts):
    tot_rec = tot_pay = 0.0
    parties = {}
    for d in debts:
        p = d.get("party", "").strip() or "?"
        k = d.get("kind", "receivable")
        amt = float(d.get("amount", 0.0))
        if k == "receivable":      # لنا
            delta = amt
        elif k == "collect":       # تحصيل من عميل -> يقلل لنا
            delta = -amt
        elif k == "payable":       # علينا
            delta = -amt
        else:                      # "pay": سداد لمورد -> يقلل علينا
            delta = amt
        parties[p] = parties.get(p, 0.0) + delta
    for p, bal in parties.items():
        if bal > 0:
            tot_rec += bal
        elif bal < 0:
            tot_pay += -bal
    return tot_rec, tot_pay, tot_rec - tot_pay, parties


# ---------------------------------------------------------------- Interactive Tape (شريط المراجعة)
def show_tape(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    pop, grid, box = _shell(app, "Review tape")

    add_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
    op_sp = Spinner(text="+", values=["+", "-", "×", "÷", "=", "TAX+", "TAX-"],
                    option_cls=ThemedOption, size_hint_x=0.22)
    app.style_spinner(op_sp)
    val_in = NumInput(multiline=False, input_type="number", hint_text="0", size_hint_x=0.48)
    _style_input(val_in)
    add_btn = RoundedButton("op", markup=True, text=trm("Add"), size_hint_x=0.3, font_size=sp(13))
    for x in ((add_btn, val_in, op_sp) if ar else (op_sp, val_in, add_btn)):
        add_row.add_widget(x)
    grid.add_widget(add_row)

    list_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    list_box.bind(minimum_height=list_box.setter("height"))
    grid.add_widget(list_box)

    tot_lbl = _label("", col("operator"), lf, "center", 1, True, 18)
    tot_lbl.size_hint_y, tot_lbl.height = None, dp(38)
    grid.add_widget(tot_lbl)

    run_labels = []
    state = {"final": 0.0, "rows": []}

    def update_totals(*_):
        calc_rows, final = recalc_tape_items(app.tape_items, STATE["tax_rate"])
        state["final"] = final
        state["rows"] = [[i, it.get("op", "+"), it.get("val", "0"), f"{rt:,.2f}"]
                         for i, (it, rt) in enumerate(calc_rows, 1)]
        for lbl, (_it, rt) in zip(run_labels, calc_rows):
            lbl.text = f"= {rt:,.2f}"
        tot_lbl.text = f"{tr('Final total')}: {final:,.2f}"
        tot_lbl.font_name = lf
        app.save()

    def build():
        list_box.clear_widgets()
        run_labels.clear()
        if not app.tape_items:
            lb = _label(tr("Tape is empty"), col("secondary"), lf, "center")
            lb.size_hint_y, lb.height = None, dp(48)
            list_box.add_widget(lb)
        for idx, it in enumerate(app.tape_items):
            rw = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
            _card(rw)
            n_lbl = _label(f"#{idx + 1}", col("secondary"), DEF_FONT, "center", 0.1, False, 12)
            op_s = Spinner(text=it.get("op", "+"), values=["+", "-", "×", "÷", "=", "TAX+", "TAX-"],
                           option_cls=ThemedOption, size_hint_x=0.18)
            app.style_spinner(op_s)
            v_in = NumInput(text=str(it.get("val", "0")), multiline=False, input_type="number", size_hint_x=0.32)
            _style_input(v_in)
            r_lbl = _label("= 0", col("operator"), DEF_FONT, "right", 0.28, True, 13)
            del_b = RoundedButton("special", text="×", size_hint_x=0.12, font_size=sp(14))

            def on_op(_s, txt, item=it):
                item["op"] = txt
                update_totals()

            def on_val(_w, txt, item=it):
                item["val"] = txt
                update_totals()

            def do_del(_b, i=idx):
                app.tape_items.pop(i)
                build()

            op_s.bind(text=on_op)
            v_in.bind(text=on_val)
            del_b.bind(on_release=do_del)
            run_labels.append(r_lbl)
            for x in ((del_b, r_lbl, v_in, op_s, n_lbl) if ar else (n_lbl, op_s, v_in, r_lbl, del_b)):
                rw.add_widget(x)
            list_box.add_widget(rw)
        update_totals()

    def do_add(*_):
        v = (val_in.text or "").translate(A2E).strip() or "0"
        app.tape_items.append({"op": op_sp.text, "val": v, "rate": STATE["tax_rate"]})
        val_in.text = ""
        build()

    def use_total(*_):
        res = CalculatorEngine.format(state["final"])
        app.use_result(res)
        pop.dismiss()

    def copy_tape(*_):
        txt = "\n".join(f"#{r_[0]}  {r_[1]} {r_[2]}  {r_[3]}" for r_ in state["rows"])
        Clipboard.copy(txt + f"\n= {state['final']:,.2f}")
        app.toast(lab("📋", "Copied: {}", f"{state['final']:,.2f}"))

    def exp_csv(*_):
        p, fn = export_csv_file(app, "tape", ["#", "Op", "Value", "Running Total"], state["rows"])
        app.toast(lab("📄", "Saved: {}", fn))

    def exp_pdf(*_):
        p, fn = export_pdf_file(app, "tape", raw("Review tape"),
                                ["#", "Op", "Value", "Running Total"], state["rows"],
                                f"{raw('Final total')}: {state['final']:,.2f}")
        app.toast(lab("📑", "Saved: {}", fn))

    def clr(*_):
        app.tape_items.clear()
        build()

    add_btn.bind(on_release=do_add)
    build()
    _bar(box, pop, [("op", "Use total", use_total, 0.7), ("func", "Copy", copy_tape, 0.4),
                    ("func", "CSV", exp_csv, 0.35), ("func", "PDF", exp_pdf, 0.35),
                    ("special", "Clear", clr, 0.4)])
    pop.open()


# ---------------------------------------------------------------- Invoice Calculator (حاسبة الفواتير)
def open_invoice(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    pop, grid, box = _shell(app, "Invoice calculator")

    cust_in = TextInput(multiline=False, font_name=NF, hint_text=tr("Customer name"))
    inv_in = TextInput(multiline=False, font_name=DEF_FONT, text=f"INV-{BOOKS['seq']:03d}")
    disc_in = NumInput(multiline=False, input_type="number", text="0")
    disc_sp = Spinner(text="%", values=["%", tr("Fixed")], option_cls=ThemedOption, font_name=lf)
    tax_in = NumInput(multiline=False, input_type="number", text=f"{STATE['tax_rate']:g}")
    for w in (cust_in, inv_in, disc_in, tax_in):
        _style_input(w)
    app.style_spinner(disc_sp)
    _row(grid, "Customer", cust_in)
    _row(grid, "Invoice #", inv_in)

    items_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    items_box.bind(minimum_height=items_box.setter("height"))
    grid.add_widget(items_box)

    add_item_btn = RoundedButton("func", markup=True, text=trm("Add item"), size_hint_y=None, height=dp(40), font_size=sp(13))
    grid.add_widget(add_item_btn)

    _row(grid, "Discount", disc_in)
    _row(grid, "Discount type", disc_sp)
    _row(grid, "VAT rate %", tax_in)

    sum_lbl = _label("", col("text"), lf, "right" if ar else "left", 1, True, 14)
    sum_lbl.size_hint_y, sum_lbl.height = None, dp(110)
    grid.add_widget(sum_lbl)

    item_rows = []
    state = {"res": None, "items": []}

    def recalc(*_):
        items = []
        for nm_in, q_in, p_in, lt_lbl in item_rows:
            q = _pv(q_in.text)
            p = _pv(p_in.text)
            lt_lbl.text = f"{q * p:,.2f}"
            items.append((nm_in.text.strip() or tr("Item"), q, p))
        d_mode = "%" if disc_sp.text == "%" else "fixed"
        res = calc_invoice(items, _pv(disc_in.text), d_mode, _pv(tax_in.text))
        state["res"], state["items"] = res, items
        words = num_to_words_ar(res["total"], STATE["cur"]) if ar else num_to_words_en(res["total"], STATE["cur"])
        w_disp = _shape_multiline(words, 36) if ar else words
        lines = [
            f"{money(res['subtotal'])}  :{tr('Subtotal')}   |   {money(res['discount'])}  :{tr('Discount')}" if ar else
            f"{tr('Subtotal')}: {money(res['subtotal'])}   |   {tr('Discount')}: {money(res['discount'])}",
            f"{money(res['tax'])}  :{tr('VAT amount')}   |   {money(res['total'])}  :{tr('Grand total')}" if ar else
            f"{tr('VAT amount')}: {money(res['tax'])}   |   {tr('Grand total')}: {money(res['total'])}",
            w_disp,
        ]
        sum_lbl.text = "\n".join(lines)
        sum_lbl.font_name = lf
        app.acc_last, app.acc_title = money(res["total"]), "Invoice calculator"
        app.refresh()

    def add_item(*_):
        rw = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
        _card(rw)
        nm_in = TextInput(multiline=False, font_name=NF, hint_text=tr("Item"), size_hint_x=0.34)
        q_in = NumInput(multiline=False, input_type="number", text="1", size_hint_x=0.18)
        p_in = NumInput(multiline=False, input_type="number", hint_text="0", size_hint_x=0.22)
        lt_lbl = _label("0.00", col("operator"), DEF_FONT, "center", 0.18, True, 12)
        del_b = RoundedButton("special", text="×", size_hint_x=0.08, font_size=sp(14))
        for w in (nm_in, q_in, p_in):
            _style_input(w)
        q_in.bind(text=recalc)
        p_in.bind(text=recalc)
        entry = (nm_in, q_in, p_in, lt_lbl)
        item_rows.append(entry)
        def rm(*_):
            if len(item_rows) > 1:
                item_rows.remove(entry)
                items_box.remove_widget(rw)
                recalc()
        del_b.bind(on_release=rm)
        for x in ((del_b, lt_lbl, p_in, q_in, nm_in) if ar else (nm_in, q_in, p_in, lt_lbl, del_b)):
            rw.add_widget(x)
        items_box.add_widget(rw)
        recalc()

    disc_in.bind(text=recalc)
    tax_in.bind(text=recalc)
    disc_sp.bind(text=recalc)
    add_item_btn.bind(on_release=add_item)
    add_item()

    def sample_inv():
        for rw in list(items_box.children):
            items_box.remove_widget(rw)
        del item_rows[:]
        cust_in.text = "عميل تجريبي" if ar else "Sample customer"
        data = ((("قلم", 10, 12), ("دفتر", 5, 30), ("حقيبة", 2, 85)) if ar else
                (("Pen", 10, 12), ("Notebook", 5, 30), ("Bag", 2, 85)))
        for nm_, q_, p_ in data:
            add_item()
            a_, b_, c_, _lt = item_rows[-1]
            a_.text, b_.text, c_.text = nm_, str(q_), str(p_)
        recalc()
    SAMPLES["INV_C"] = sample_inv

    def _rows():
        out = [[nm_, f"{q:g}", f"{p:,.2f}", f"{q * p:,.2f}"] for nm_, q, p in state["items"]]
        r_ = state["res"]
        out += [
            [raw("Subtotal"), "", "", money(r_["subtotal"])],
            [raw("Discount"), "", "", money(r_["discount"])],
            [raw("VAT amount"), "", "", money(r_["tax"])],
            [raw("Grand total"), "", "", money(r_["total"])],
        ]
        return out

    def copy_inv(*_):
        r_ = state["res"]
        lines = company_lines() + [f"{inv_in.text}  |  {cust_in.text or '-'}"]
        for nm_, q, p in state["items"]:
            lines.append(f"- {nm_}: {q:g} × {p:,.2f} = {q * p:,.2f}")
        lines.append(f"{raw('Grand total')}: {money(r_['total'])}")
        lines.append(num_to_words_ar(r_["total"], STATE["cur"]) if ar else num_to_words_en(r_["total"], STATE["cur"]))
        Clipboard.copy("\n".join(lines))
        app.toast(lab("📋", "Copied: {}", money(r_["total"])))

    def exp_pdf(*_):
        r_ = state["res"]
        sub = f"{inv_in.text} | {cust_in.text or '-'} | {fdate(datetime.date.today().isoformat())}"
        p, fn = export_pdf_file(app, "invoice", raw("Invoice calculator"),
                                [raw("Item"), raw("Qty"), raw("Price"), raw("Total")], _rows(), sub)
        notify_exported(app, p, fn)

    def exp_csv(*_):
        p, fn = export_xlsx_file(app, "invoice", raw("Invoice calculator"), [raw("Item"), raw("Qty"), raw("Price"), raw("Total")], _rows())
        notify_exported(app, p, fn)

    def save_inv(*_):
        r_ = state["res"]
        BOOKS.setdefault("invoices", []).append({
            "id": inv_in.text, "date": datetime.date.today().isoformat(),
            "customer": cust_in.text.strip(), "items": state["items"],
            "disc": _pv(disc_in.text), "tax": _pv(tax_in.text), "total": r_["total"],
        })
        BOOKS["inv_seq"] = BOOKS.get("inv_seq", 1) + 1
        app.save()
        app.toast(lab("💾", "Saved: {}", inv_in.text))

    def post_jrn(*_):
        r_ = state["res"]
        if r_["total"] <= 0:
            return app.toast(trm("Invalid number"))
        lines = [["1010", r_["total"], 0.0], ["4010", 0.0, r_["net"]]]
        if r_["tax"] > 0:
            lines.append(["2300", 0.0, r_["tax"]])
        e = {"id": BOOKS["seq"], "date": datetime.date.today().isoformat(),
             "desc": f"{inv_in.text} {cust_in.text}".strip(), "lines": lines}
        post_entry(e)
        app.save()
        app.toast(lab("📔", "Entry #{} posted", e["id"]))

    _bar(box, pop, [("op", "PDF", exp_pdf, 0.45), ("func", "Excel", exp_csv, 0.45),
                    ("func", "Save", save_inv, 0.45), ("func", "Copy", copy_inv, 0.45), ("func", "Post entry", post_jrn, 0.6)])
    pop.open()


# ---------------------------------------------------------------- Debts & Balances (لنا / علينا)
def open_debts(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    start = "right" if ar else "left"
    pop, grid, box = _shell(app, "Debts & balances")

    sum_lbl = _label("", col("operator"), lf, "center", 1, True, 14)
    sum_lbl.size_hint_y, sum_lbl.height = None, dp(52)
    grid.add_widget(sum_lbl)

    party_in = TextInput(multiline=False, font_name=NF, hint_text=tr("Party name"))
    amt_in = NumInput(multiline=False, input_type="number", hint_text="0")
    note_in = TextInput(multiline=False, font_name=NF, hint_text=tr("Note"))
    kinds = [(tr("Receivable (for us)"), "receivable"), (tr("Payable (on us)"), "payable"),
             (tr("Collection from party"), "collect"), (tr("Payment to party"), "pay")]
    k_map = dict(kinds)
    kind_sp = Spinner(text=kinds[0][0], values=[x[0] for x in kinds], option_cls=ThemedOption, font_name=lf)
    for w in (party_in, amt_in, note_in):
        _style_input(w)
    app.style_spinner(kind_sp)
    _row(grid, "Party", party_in)
    _row(grid, "Type", kind_sp)
    _row(grid, "Amount", amt_in)
    _row(grid, "Note", note_in)

    debt_q = TextInput(multiline=False, font_name=NF, hint_text=tr("Search party..."), size_hint_y=None, height=dp(38))
    _style_input(debt_q)
    grid.add_widget(debt_q)
    list_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    list_box.bind(minimum_height=list_box.setter("height"))
    grid.add_widget(list_box)

    def build():
        list_box.clear_widgets()
        debts = BOOKS.setdefault("debts", [])
        tot_rec, tot_pay, net_pos, parties = calc_debts_summary(debts)
        sum_lbl.text = (f"{tr('Receivable (for us)')}: {money(tot_rec)}   |   "
                        f"{tr('Payable (on us)')}: {money(tot_pay)}\n"
                        f"{tr('Net balance')}: {money(net_pos)}")
        sum_lbl.font_name = lf

        q = (debt_q.text or "").strip().lower()
        if parties:
            list_box.add_widget(_label(tr("Party balances"), col("operator"), lf, start, 1, True, 13))
            for pname, pbal in sorted(parties.items()):
                if q and q not in pname.lower():
                    continue
                rw = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(6))
                _card(rw)
                pn, pf = _fix(pname, NF)
                st_txt = tr("For us") if pbal > 0 else (tr("On us") if pbal < 0 else tr("Settled"))
                a = _label(pn, col("text"), pf, start, 0.5, True, 13)
                b = _label(f"{money(abs(pbal))} ({st_txt})",
                           col("operator" if pbal >= 0 else "special"), lf, "right" if not ar else "left", 0.5, True, 13)
                for x in ((b, a) if ar else (a, b)):
                    rw.add_widget(x)
                list_box.add_widget(rw)

        list_box.add_widget(_label(tr("Transactions"), col("operator"), lf, start, 1, True, 13))
        for d in reversed(debts[-60:]):
            if q and q not in d["party"].lower() and q not in d.get("note", "").lower():
                continue
            rw = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
            _card(rw)
            pn, pf = _fix(d["party"], NF)
            lbl = _label(f"{fdate(d['date'])} · {pn}: {money(d['amount'])}", col("text"), pf, start, 0.78, False, 12)
            def do_del(item=d):
                debts.remove(item)
                app.save()
                build()
            db = _confirm_btn("special", do_del)
            db.size_hint_x = 0.22
            for x in ((db, lbl) if ar else (lbl, db)):
                rw.add_widget(x)
            list_box.add_widget(rw)

    def add_debt(*_):
        p = party_in.text.strip()
        amt = _pv(amt_in.text)
        if not p or amt <= 0:
            return app.toast(trm("Fill all required fields"))
        BOOKS.setdefault("debts", []).append({
            "id": BOOKS.get("debts_seq", 1),
            "date": datetime.date.today().isoformat(),
            "party": p,
            "kind": k_map.get(kind_sp.text, "receivable"),
            "amount": amt,
            "note": note_in.text.strip(),
        })
        BOOKS["debts_seq"] = BOOKS.get("debts_seq", 1) + 1
        app.save()
        amt_in.text = note_in.text = ""
        build()

    def _debt_rows():
        return [[d["date"], d["party"], d["kind"], f"{d['amount']:,.2f}", d.get("note", "")]
                for d in BOOKS.get("debts", [])]

    def exp_csv(*_):
        p, fn = export_xlsx_file(app, "debts", raw("Debts & balances"), ["Date", "Party", "Type", "Amount", "Note"], _debt_rows())
        notify_exported(app, p, fn)

    def exp_pdf(*_):
        p, fn = export_pdf_file(app, "debts", raw("Debts & balances"),
                                ["Date", "Party", "Type", "Amount", "Note"], _debt_rows())
        notify_exported(app, p, fn)

    debt_q.bind(text=lambda *_: build())
    build()

    def sample_debt():
        party_in.text = "محمد أحمد" if ar else "Sample customer"
        kind_sp.text = kinds[0][0]
        amt_in.text = "2500"
        note_in.text = "فاتورة تجريبية" if ar else "Sample invoice"
    SAMPLES["DEBT"] = sample_debt
    _bar(box, pop, [("op", "Add", add_debt, 0.8), ("func", "Excel", exp_csv, 0.45), ("func", "PDF", exp_pdf, 0.45)])
    pop.open()


# ---------------------------------------------------------------- Currency Converter with Custom Locked Rate
def open_fx(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    pop, grid, box = _shell(app, "Currency converter")
    rates = BOOKS.setdefault("fx_rates", {})

    amt_in = NumInput(multiline=False, input_type="number", text="100")
    from_sp = Spinner(text="USD", values=list(CURRENCIES), option_cls=ThemedOption)
    to_sp = Spinner(text="SDG" if "SDG" in CURRENCIES else "SAR", values=list(CURRENCIES), option_cls=ThemedOption)
    rate_in = NumInput(multiline=False, input_type="number", text="1")
    for w in (amt_in, rate_in):
        _style_input(w)
    for s in (from_sp, to_sp):
        app.style_spinner(s)

    def pair_key():
        return f"{from_sp.text}_{to_sp.text}"

    def load_rate(*_):
        pk = pair_key()
        inv = f"{to_sp.text}_{from_sp.text}"
        if pk in rates:
            rate_in.text = f"{rates[pk]:g}"
        elif inv in rates and rates[inv]:
            rate_in.text = f"{1.0 / rates[inv]:.6g}"
        elif from_sp.text == to_sp.text:
            rate_in.text = "1"

    _row(grid, "Amount", amt_in)
    _row(grid, "From", from_sp)
    _row(grid, "To", to_sp)
    _row(grid, "Exchange rate", rate_in)

    res_lbl = _label("", col("operator"), lf, "center", 1, True, 20)
    res_lbl.size_hint_y, res_lbl.height = None, dp(60)
    grid.add_widget(res_lbl)

    def calc_fx(*_):
        a = _pv(amt_in.text)
        rt = _pv(rate_in.text)
        out = a * rt
        res_lbl.text = f"{a:,.2f} {from_sp.text} = {out:,.2f} {to_sp.text}"
        app.acc_last, app.acc_title = f"{out:,.2f} {to_sp.text}", "Currency converter"
        app.refresh()

    def lock_rate(*_):
        rt = _pv(rate_in.text)
        if rt <= 0:
            return app.toast(trm("Invalid number"))
        rates[pair_key()] = rt
        app.save()
        calc_fx()
        app.toast(lab("🔒", "Rate locked: {}", f"1 {from_sp.text} = {rt:g} {to_sp.text}"))

    def swap_fx(*_):
        from_sp.text, to_sp.text = to_sp.text, from_sp.text
        load_rate()
        calc_fx()

    amt_in.bind(text=calc_fx)
    rate_in.bind(text=calc_fx)
    from_sp.bind(text=lambda *_: (load_rate(), calc_fx()))
    to_sp.bind(text=lambda *_: (load_rate(), calc_fx()))
    load_rate()
    calc_fx()
    def copy_fx(*_):
        Clipboard.copy(res_lbl.text)
        app.toast(lab("📋", "Copied: {}", res_lbl.text))
    _bar(box, pop, [("op", "Lock rate", lock_rate, 0.8), ("func", "SWAP", swap_fx, 0.5), ("func", "Copy", copy_fx, 0.5)])
    pop.open()


CUSTOM.update({"INV_C": open_invoice, "DEBT": open_debts, "FX": open_fx, "TAPE": show_tape})

_CUR_WORD_OPTS = ["NONE", "SAR", "SDG", "EGP", "USD", "EUR", "AED", "KWD", "QAR", "GBP"]
TOOLS.update({
    "INC": ("📊", "Quick income stmt",
            [N("rev", "Revenue"), N("cogs", "Cost of goods sold", "0"), N("opex", "Operating expenses", "0"),
             N("oinc", "Other revenue", "0"), N("oexp", "Other / tax expenses", "0")], t_inc),
    "INV_C": ("🧾", "Invoice calculator", None, None),
    "DEBT": ("🤝", "Debts & balances", None, None),
    "FX": ("💱", "Currency converter", None, None),
    "WORDS": ("✍", "Numbers to words", [N("num", "Number"), CH("cur_w", "Currency", _CUR_WORD_OPTS)], t_words),
    "ROUND": ("🎯", "Rounding", [N("num", "Number")], t_round),
    "TAPE": ("📜", "Review tape", None, None),
})

ACC_LAYOUT = [
    ["JRN", "JBK", "LDG", "COA"],
    ["FS", "INV", "INC", "BEP"],
    ["INV_C", "DEBT", "FX", "TAPE"],
    ["WORDS", "ROUND", "VAT", "MARGIN"],
    ["DISC", "PCT", "EQ", "TB"],
    ["RATIO", "DEP", "LOAN", "SI"],
    ["CI", "TVM", "NPV", "ZAKAT"],
]

AR_EXTRA.update({
    "Quick income stmt": "قائمة الدخل السريعة",
    "Operating expenses": "المصاريف التشغيلية",
    "Operating profit": "الربح التشغيلي",
    "Other / tax expenses": "مصاريف أخرى / ضرائب",
    "Net profit": "صافي الربح",
    "Profit": "ربح",
    "Loss": "خسارة",
    "Invoice calculator": "حاسبة الفواتير",
    "Customer": "العميل",
    "Customer name": "اسم العميل",
    "Invoice #": "رقم الفاتورة",
    "Add item": "+ إضافة صنف",
    "Item": "الصنف",
    "Qty": "الكمية",
    "Total": "الإجمالي",
    "Discount type": "نوع الخصم",
    "Fixed": "مبلغ ثابت",
    "Subtotal": "المجموع الفرعي",
    "Grand total": "الإجمالي النهائي",
    "Debts & balances": "متابعة الديون (لنا / علينا)",
    "Party": "الطرف",
    "Party name": "اسم العميل / المورد",
    "Note": "ملاحظة",
    "Receivable (for us)": "لنا (مدين)",
    "Payable (on us)": "علينا (دائن)",
    "Collection from party": "تحصيل من عميل",
    "Payment to party": "سداد لمورد",
    "Net balance": "صافي الرصيد",
    "Party balances": "أرصدة الأطراف",
    "For us": "لنا",
    "On us": "علينا",
    "Settled": "خالص",
    "Transactions": "الحركات",
    "Add": "إضافة",
    "Currency converter": "محول العملات",
    "From": "من",
    "To": "إلى",
    "Exchange rate": "سعر الصرف",
    "Lock rate": "تثبيت السعر",
    "Rate locked: {}": "تم تثبيت السعر: {}",
    "Numbers to words": "التفقيط (كتابة الرقم)",
    "Number": "الرقم",
    "Arabic (Tafqeet)": "التفقيط بالعربية",
    "English": "بالإنجليزية",
    "Rounding": "تقريب الأرقام",
    "Nearest integer": "أقرب عدد صحيح",
    "2 decimal places": "أقرب منزلتين",
    "3 decimal places": "أقرب 3 منازل",
    "Round up (ceil)": "تقريب للأعلى",
    "Round down (floor)": "تقريب للأسفل",
    "Nearest 0.5": "أقرب 0.5",
    "Nearest 5": "أقرب 5",
    "Nearest 10": "أقرب 10",
    "Review tape": "شريط المراجعة",
    "Tape is empty": "الشريط فارغ",
    "Final total": "النتيجة النهائية",
    "Use total": "استخدام النتيجة",
    "Clear": "مسح",
    "Save": "حفظ",
    "Saved: {}": "تم الحفظ: {}",
    "VAT rate: {}%": "نسبة الضريبة: {}%",
    "Monthly expense (Year 1)": "القسط الشهري (السنة 1)",
    "Schedule": "جدول السداد",
    "Yearly": "سنوي",
    "Monthly": "شهري",
    "Year: principal | interest | balance": "السنة: الأصل | الفائدة | المتبقي",
    "Month: principal | interest | balance": "الشهر: الأصل | الفائدة | المتبقي",
    "Month {}": "الشهر {}",
    "NONE": "بدون عملة",
    "Year": "السنة", "Expense": "الإهلاك", "Accum.": "المجمع", "Book value": "القيمة الدفترية",
    "Month": "الشهر", "Principal": "الأصل", "Interest": "الفائدة", "Balance": "المتبقي",
    "Method": "الطريقة", "COGS": "تكلفة المبيعات", "Ending inv.": "مخزون آخر المدة",
    "Bucket": "الفترة", "Share": "النسبة", "Provision": "المخصص",
})



# ==========================================
# ADDITIONAL ACCOUNTANT TOOLS (PAY, AGING, BANK, CF)
# ==========================================
def t_pay(v):
    basic = r(v, "basic")
    allow = v["allow"] or 0.0
    ot = v["ot"] or 0.0
    ded_pct = v["ded"] or 0.0
    other_ded = v["oded"] or 0.0
    gross = basic + allow + ot
    gosi = basic * ded_pct / 100.0
    net = gross - gosi - other_ded
    rows = [
        ("Gross salary", money(gross)),
        ("Social insurance / % ded", money(gosi)),
        ("Other deductions", money(other_ded)),
        ("Net monthly salary", money(net), True),
        ("Annual net salary", money(net * 12)),
    ]
    yrs = v["yrs"] or 0.0
    if yrs > 0:
        if yrs <= 5:
            eos = (gross / 2.0) * yrs
        else:
            eos = (gross / 2.0) * 5.0 + gross * (yrs - 5.0)
        rows.append(("End of service gratuity", money(eos)))
    return rows


def t_aging(v):
    b1 = v["b1"] or 0.0
    b2 = v["b2"] or 0.0
    b3 = v["b3"] or 0.0
    b4 = v["b4"] or 0.0
    tot = b1 + b2 + b3 + b4
    if tot <= 0:
        raise ValueError("Fill all required fields")
    p1 = (v["p1"] if v["p1"] is not None else 1.0) / 100.0
    p2 = (v["p2"] if v["p2"] is not None else 5.0) / 100.0
    p3 = (v["p3"] if v["p3"] is not None else 15.0) / 100.0
    p4 = (v["p4"] if v["p4"] is not None else 50.0) / 100.0
    prov = b1 * p1 + b2 * p2 + b3 * p3 + b4 * p4
    return [
        ("Total receivables", money(tot)),
        ("Doubtful accounts allowance", money(prov), True),
        ("Net realizable receivables", money(tot - prov)),
        ("TABLE_HEADER", ["Bucket", "Amount", "Share", "Provision"]),
        ("TABLE_ROW", ["0-30", f"{b1:,.2f}", f"{b1 / tot * 100:.1f}%", f"{b1 * p1:,.2f}"]),
        ("TABLE_ROW", ["31-60", f"{b2:,.2f}", f"{b2 / tot * 100:.1f}%", f"{b2 * p2:,.2f}"]),
        ("TABLE_ROW", ["61-90", f"{b3:,.2f}", f"{b3 / tot * 100:.1f}%", f"{b3 * p3:,.2f}"]),
        ("TABLE_ROW", ["90+", f"{b4:,.2f}", f"{b4 / tot * 100:.1f}%", f"{b4 * p4:,.2f}"]),
    ]


def t_bank(v):
    bank_bal = r(v, "bank")
    dep_tr = v["dep_tr"] or 0.0
    out_chk = v["out_chk"] or 0.0
    book_bal = r(v, "book")
    bank_col = v["bank_col"] or 0.0
    bank_fee = v["bank_fee"] or 0.0
    adj_bank = bank_bal + dep_tr - out_chk
    adj_book = book_bal + bank_col - bank_fee
    diff = adj_bank - adj_book
    return [
        ("Adjusted bank balance", money(adj_bank), True),
        ("Adjusted book balance", money(adj_book)),
        ("Difference", money(diff)),
        ("Status", ("Reconciled",) if abs(diff) < 0.005 else ("Not reconciled",)),
    ]


def t_cf(v):
    ocf = r(v, "ocf")
    capex = v["capex"] or 0.0
    ca = v["ca"] or 0.0
    cl = v["cl"] or 0.0
    fcf = ocf - capex
    wc = ca - cl
    rows = [
        ("Free cash flow", money(fcf), True),
        ("Working capital", money(wc)),
    ]
    if cl > 0:
        rows.append(("Current ratio", numf(ca / cl)))
    if v["burn"] and v["burn"] > 0 and ca > 0:
        rows.append(("Cash runway (months)", numf(ca / v["burn"], 1)))
    return rows


TOOLS.update({
    "PAY": ("👔", "Payroll & gratuity",
            [N("basic", "Basic salary"), N("allow", "Allowances", "0"), N("ot", "Overtime / bonus", "0"),
             N("ded", "Insurance / tax %", "0"), N("oded", "Other deductions", "0"),
             N("yrs", "Service years (optional)")], t_pay),
    "AGING": ("📆", "Receivables aging",
              [N("b1", "0-30 days", "0"), N("b2", "31-60 days", "0"),
               N("b3", "61-90 days", "0"), N("b4", "90+ days", "0"),
               N("p1", "0-30 provision %", "1"), N("p2", "31-60 provision %", "5"),
               N("p3", "61-90 provision %", "15"), N("p4", "90+ provision %", "50")], t_aging),
    "BANK": ("🏛", "Bank reconciliation",
             [N("bank", "Bank statement balance"), N("dep_tr", "Deposits in transit (+)", "0"),
              N("out_chk", "Outstanding checks (-)", "0"), N("book", "Book cash balance"),
              N("bank_col", "Bank collections (+)", "0"), N("bank_fee", "Bank fees (-)", "0")], t_bank),
    "CF": ("💧", "Cash flow & working cap",
           [N("ocf", "Operating cash flow"), N("capex", "Capital expenditures", "0"),
            N("ca", "Current assets", "0"), N("cl", "Current liabilities", "0"),
            N("burn", "Monthly cash burn (optional)")], t_cf),
})

AR_EXTRA.update({
    "CALC": "الحاسبة",
    "ACCOUNTING STUDIO": "جناح المحاسبة الذكي",
    "Payroll & gratuity": "الرواتب ونهاية الخدمة",
    "Basic salary": "الراتب الأساسي",
    "Allowances": "البدلات",
    "Overtime / bonus": "إضافي / حوافز",
    "Insurance / tax %": "نسبة التأمينات / الضريبة %",
    "Other deductions": "خصومات أخرى",
    "Service years (optional)": "سنوات الخدمة (اختياري)",
    "Gross salary": "إجمالي الراتب",
    "Social insurance / % ded": "استقطاع التأمينات / النسبة",
    "Other deductions": "خصومات أخرى",
    "Net monthly salary": "صافي الراتب الشهري",
    "Annual net salary": "صافي الراتب السنوي",
    "End of service gratuity": "مكافأة نهاية الخدمة",
    "Receivables aging": "أعمار الديون",
    "0-30 days": "0-30 يوم",
    "31-60 days": "31-60 يوم",
    "61-90 days": "61-90 يوم",
    "90+ days": "أكثر من 90 يوم",
    "0-30 provision %": "مخصص 0-30 %",
    "31-60 provision %": "مخصص 31-60 %",
    "61-90 provision %": "مخصص 61-90 %",
    "90+ provision %": "مخصص +90 %",
    "Doubtful accounts allowance": "مخصص الديون المشكوك فيها",
    "Net realizable receivables": "صافي الذمم القابل للتحصيل",
    "Bank reconciliation": "تسوية البنك",
    "Bank statement balance": "رصيد كشف البنك",
    "Deposits in transit (+)": "إيداعات بالطريق (+)",
    "Outstanding checks (-)": "شيكات لم تصرف (-)",
    "Book cash balance": "الرصيد الدفتري",
    "Bank collections (+)": "تحصيلات بنكية (+)",
    "Bank fees (-)": "عمولات ومصاريف بنكية (-)",
    "Adjusted bank balance": "رصيد البنك المعدل",
    "Adjusted book balance": "الرصيد الدفتري المعدل",
    "Reconciled": "متطابق",
    "Not reconciled": "غير متطابق",
    "Cash flow & working cap": "التدفق النقدي ورأس المال",
    "Operating cash flow": "التدفق التشغيلي",
    "Capital expenditures": "النفقات الرأسمالية",
    "Free cash flow": "التدفق النقدي الحر",
    "Working capital": "رأس المال العامل",
    "Monthly cash burn (optional)": "الإنفاق الشهري (اختياري)",
    "Cash runway (months)": "عمر السيولة (أشهر)",
    "All": "الكل",
    "Books": "الدفاتر",
    "Sales": "المبيعات",
    "Reports": "التقارير",
    "Assets": "الأصول",
    "Utilities": "أدوات ذكية",
    "Search tools...": "ابحث في الأدوات المحاسبية...",
    "+ Entry": "+ قيد",
    "+ Invoice": "+ فاتورة",
    "+ Debt": "+ دين",
    "Tafqeet": "تفقيط",
    "Export All": "تصدير شامل",
    "Entries": "القيود",
    "Journal & Debts exported": "تم تصدير الدفاتر والتقارير",
})


# ==========================================
# ACCOUNTING STUDIO WORKSPACE UI
# ==========================================
ACC_CATEGORIES = [
    ("ALL", "All", None),
    ("BOOKS", "Books", ["JRN", "JBK", "LDG", "COA", "FS", "TB", "EQ"]),
    ("SALES", "Sales", ["INV_C", "DEBT", "VAT", "MARGIN", "DISC", "INV", "AGING"]),
    ("FIN", "Reports", ["INC", "BEP", "RATIO", "CF", "PAY", "BANK", "ZAKAT"]),
    ("CAP", "Assets", ["DEP", "LOAN", "SI", "CI", "TVM", "NPV"]),
    ("UTIL", "Utilities", ["WORDS", "ROUND", "FX", "TAPE", "PCT"]),
]


def build_accounting_studio(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    app.acc_cat = "ALL"
    app.acc_studio_btns = []
    app.acc_shortcut_btns = []

    # 1. Clean Dashboard Card (Summary + Currency Switcher)
    dash = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(64), padding=[dp(14), dp(8)], spacing=dp(4))
    with dash.canvas.before:
        app._acc_dash_c = Color(*col("panel"))
        app._acc_dash_r = RoundedRectangle(pos=dash.pos, size=dash.size, radius=[dp(12)])
    dash.bind(pos=lambda o, v: setattr(app._acc_dash_r, "pos", v),
              size=lambda o, v: setattr(app._acc_dash_r, "size", v))
    top_row = BoxLayout(size_hint_y=0.52, spacing=dp(8))
    app.acc_dash_title = _label("", col("operator"), lf, "left", 0.74, True, 14, markup=True)
    app.acc_cur_btn = RoundedButton("func", text=STATE["cur"], size_hint_x=0.26, font_size=sp(12))
    def cycle_cur(*_):
        idx = (CURRENCIES.index(STATE["cur"]) + 1) % len(CURRENCIES) if STATE["cur"] in CURRENCIES else 0
        STATE["cur"] = CURRENCIES[idx]
        app.save()
        refresh_accounting_studio(app)
        app.update_status()
    app.acc_cur_btn.bind(on_release=cycle_cur)
    top_row.add_widget(app.acc_dash_title)
    top_row.add_widget(app.acc_cur_btn)
    app.acc_dash_stats = _label("", col("secondary"), lf, "left", 1, False, 12)
    app.acc_dash_stats.size_hint_y = 0.48
    dash.add_widget(top_row)
    dash.add_widget(app.acc_dash_stats)
    app.acc_layer.add_widget(dash)

    # 2. Search Bar with 1-tap clear
    s_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
    app.acc_search = TextInput(multiline=False, font_name=NF, hint_text=tr("Search tools..."), size_hint_x=0.86)
    _style_input(app.acc_search)
    app.acc_search.bind(text=lambda *_: populate_acc_grid(app))
    clr_s = IconBtn("x", "func", size_px=16, size_hint_x=0.14)
    clr_s.bind(on_release=lambda *_: setattr(app.acc_search, "text", ""))
    app.acc_studio_btns.append(clr_s)
    for x in ((clr_s, app.acc_search) if ar else (app.acc_search, clr_s)):
        s_row.add_widget(x)
    app.acc_layer.add_widget(s_row)

    # 3. Spacious Horizontal Scrollable Category Pills (zero clipping!)
    cat_sv = ScrollView(size_hint_y=None, height=dp(40), do_scroll_y=False, do_scroll_x=True, bar_width=dp(2))
    cat_bar = BoxLayout(size_hint_x=None, size_hint_y=1, spacing=dp(6), padding=[dp(2), dp(2)])
    cat_bar.bind(minimum_width=cat_bar.setter("width"))
    app.acc_cat_btns = {}
    cats_ordered = ACC_CATEGORIES[::-1] if ar else ACC_CATEGORIES
    for cid, ctitle, _tools in cats_ordered:
        b = RoundedButton("chip_on" if cid == app.acc_cat else "chip", markup=True, font_size=sp(13),
                          size_hint_x=None, width=dp(106))
        b._ctitle = ctitle
        def pick_cat(_b, c=cid):
            app.acc_cat = c
            for k, btn in app.acc_cat_btns.items():
                btn.kind = "chip_on" if k == c else "chip"
                btn.restyle(True)
            populate_acc_grid(app)
            app.stagger(app.acc_grid.children[::-1], 0.02)
        b.bind(on_release=pick_cat)
        app.acc_cat_btns[cid] = b
        app.acc_studio_btns.append(b)
        cat_bar.add_widget(b)
    cat_sv.add_widget(cat_bar)
    app.acc_cat_bar = cat_bar
    app.acc_layer.add_widget(cat_sv)

    # 4. Spacious 2-Column Scrollable Tool Grid (takes ~70% of workspace height)
    sv = ScrollView(size_hint_y=1, bar_width=dp(4))
    app.acc_grid = GridLayout(cols=2, size_hint_y=None, spacing=dp(10), padding=[0, dp(4), 0, dp(8)])
    app.acc_grid.bind(minimum_height=app.acc_grid.setter("height"))
    sv.add_widget(app.acc_grid)
    app.acc_layer.add_widget(sv)

    # 5. Clean Bottom Bar (Last Result + Copy + Export All)
    res_bar = BoxLayout(size_hint_y=None, height=dp(42), padding=[dp(10), dp(2)], spacing=dp(6))
    with res_bar.canvas.before:
        app._acc_res_c = Color(*col("panel"))
        app._acc_res_r = RoundedRectangle(pos=res_bar.pos, size=res_bar.size, radius=[dp(12)])
    res_bar.bind(pos=lambda o, v: setattr(app._acc_res_r, "pos", v),
                 size=lambda o, v: setattr(app._acc_res_r, "size", v))
    app.acc_res_lbl = _label(tr("Tap a tool to begin"), col("text"), lf, "left", 0.52, True, 12.5)
    app.acc_res_lbl.shorten = True
    app.acc_copy_last = RoundedButton("func", markup=True, text=trm("Copy"), size_hint_x=0.22, font_size=sp(12))
    app.acc_export_all = RoundedButton("op", markup=True, text=trm("Export All"), size_hint_x=0.26, font_size=sp(12))
    def copy_last(*_):
        v = getattr(app, "acc_last", "") or "0"
        Clipboard.copy(v)
        app.toast(lab("📋", "Copied: {}", v))
    app.acc_copy_last.bind(on_release=copy_last)
    app.acc_export_all.bind(on_release=lambda *_: export_all_accounting(app))
    app.acc_studio_btns.extend([app.acc_copy_last, app.acc_export_all])
    for x in ((app.acc_export_all, app.acc_copy_last, app.acc_res_lbl) if ar else (app.acc_res_lbl, app.acc_copy_last, app.acc_export_all)):
        res_bar.add_widget(x)
    app.acc_layer.add_widget(res_bar)

    refresh_accounting_studio(app)


TOOL_HINTS = {'BANKAK': ('AI SMS & auto-post', 'تحليل إشعارات البنك'), 'JRN': ('Double-entry & templates', 'قيد مزدوج وقوالب'), 'JBK': ('Browse, edit & reverse', 'تصفح وتعديل وعكس'), 'LDG': ('Ledger & trial balance', 'كشف حساب وميزان'), 'COA': ('Permanent account tree', 'شجرة الحسابات'), 'FS': ('Income & balance sheet', 'قائمة الدخل والميزانية'), 'INV': ('FIFO, LIFO, Avg cost', 'تقييم المخزون'), 'INC': ('Gross & net profit', 'مجمل وصافي الربح'), 'BEP': ('Break-even units', 'وحدات ومبيعات التعادل'), 'INV_C': ('Items, disc, tax, PDF', 'أصناف وخصم وPDF'), 'DEBT': ('Receivables & payables', 'ذمم العملاء والموردين'), 'FX': ('Custom locked rate', 'تثبيت سعر الصرف'), 'TAPE': ('Edit steps & export', 'تعديل الشريط وتصديره'), 'WORDS': ('Amount in words', 'تفقيط الشيكات والفواتير'), 'ROUND': ('Int, 2 dec, ceil, floor', 'تقريب الأرقام والكسور'), 'VAT': ('Add or extract VAT', 'إضافة واستخراج الضريبة'), 'MARGIN': ('Margin vs markup %', 'هامش الربح والزيادة'), 'DISC': ('Discount & savings', 'السعر بعد الخصم'), 'PCT': ('Growth & change %', 'نسبة التغير والنمو'), 'EQ': ('A = L + E solver', 'معادلة الميزانية'), 'TB': ('Debit/credit balance', 'فحص توازن الأرصدة'), 'RATIO': ('Liquidity & profit', 'النسب والمؤشرات'), 'DEP': ('Monthly & annual', 'شهري وسنوي وجدول'), 'LOAN': ('EMI & schedule', 'القسط وجدول السداد'), 'SI': ('Simple interest', 'الفائدة البسيطة'), 'CI': ('Compound & EAR', 'الفائدة المركبة'), 'TVM': ('PV, FV & annuities', 'القيمة الزمنية للنقود'), 'NPV': ('NPV, IRR & payback', 'صافي القيمة والعائد'), 'ZAKAT': ('Trade goods & nisab', 'حساب الزكاة والنصاب'), 'PAY': ('Salary & gratuity', 'الراتب ونهاية الخدمة'), 'AGING': ('Buckets & allowance', 'أعمار الديون والمخصص'), 'BANK': ('Bank vs book', 'مطابقة كشف البنك'), 'CF': ('FCF & working cap', 'التدفق الحر والسيولة'), 'IMP_EXP': ('Excel/CSV & backup', 'استيراد إكسل ونسخ'), 'EXP_HUB': ('Print & manage files', 'طباعة وإدارة الملفات')}


def populate_acc_grid(app):
    sig = (STATE["lang"], STATE["theme"], STATE["adigits"], STATE["emoji"])
    if getattr(app, "_tile_sig", None) != sig:      # tiles carry language / theme in their markup
        app._tile_cache, app._tile_sig = {}, sig
    cache = app._tile_cache
    app.acc_grid.clear_widgets()
    q = (app.acc_search.text or "").strip().lower()
    ar = is_ar()
    allowed = None
    for cid, _ctitle, tlist in ACC_CATEGORIES:
        if cid == app.acc_cat:
            allowed = tlist
            break
    keys = allowed if allowed is not None else list(TOOLS.keys())
    sec = hx("secondary")
    for key in keys:
        if key not in TOOLS:
            continue
        _emoji, title, *_ = TOOLS[key]
        ar_title = AR.get(title, title)
        hint_en, hint_ar = TOOL_HINTS.get(key, ("", ""))
        if q and (q not in title.lower() and q not in ar_title.lower()
                  and q not in hint_en.lower() and q not in hint_ar and q not in key.lower()):
            continue
        b = cache.get(key)
        if b is None:
            is_primary = key in ("BANKAK", "JRN", "INV_C", "DEBT", "FX", "WORDS")
            b = ToolTile(TOOL_ICONS.get(key, "logo"), "num" if is_primary else "func",
                         size_hint_y=None, height=dp(96), font_size=sp(13.5), line_height=1.2)
            b.key = key
            b.font_name = AR_FONT if (ar and AR_FONT) else DEF_FONT
            sub = _shape(hint_ar) if ar else hint_en
            if sub and ar and AR_FONT:
                sub = "[font=%s]%s[/font]" % (AR_FONT, sub)
            head = "[b]%s[/b]" % trm(title)
            b.text = "%s\n[size=11sp][color=#%s]%s[/color][/size]" % (head, sec, sub) if sub else head
            b.bind(on_release=lambda _b, k=key: (buzz(), open_tool(app, k)))
            cache[key] = b
        app.acc_grid.add_widget(b)


def refresh_accounting_studio(app, rebuild=True):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    app.acc_dash_title.text = "[b]%s[/b]" % trm("ACCOUNTING STUDIO")
    app.acc_dash_title.font_name = lf
    app.acc_dash_title.halign = "right" if ar else "left"
    app.acc_cur_btn.text = STATE["cur"]
    rec, pay, _net, _p = calc_debts_summary(BOOKS.get("debts", []))
    stats_txt = (f"{tr('Entries')}: {dig(str(len(BOOKS['entries'])))}  |  "
                 f"{tr('For us')}: {dig(f'{rec:,.0f}')}  |  {tr('On us')}: {dig(f'{pay:,.0f}')} {STATE['cur']}")
    app.acc_dash_stats.text = stats_txt
    app.acc_dash_stats.font_name = lf
    app.acc_dash_stats.halign = "right" if ar else "left"
    app.acc_search.hint_text = tr("Search tools...")
    app.acc_copy_last.text = trm("Copy")
    if hasattr(app, "acc_export_all"):
        app.acc_export_all.text = trm("Export All")
    for b in app.acc_shortcut_btns:
        b.text = trm(b._skey)
    for b in app.acc_cat_btns.values():
        b.text = trm(b._ctitle)
    if rebuild:
        populate_acc_grid(app)


def restyle_accounting_studio(app, animate=True):
    if hasattr(app, "_acc_dash_c"):
        tween(app._acc_dash_c, animate, rgba=col("panel"))
        tween(app._acc_res_c, animate, rgba=col("panel"))
        tween(app.acc_dash_title, animate, color=col("operator"))
        tween(app.acc_dash_stats, animate, color=col("secondary"))
        tween(app.acc_res_lbl, animate, color=col("text"))
        _style_input(app.acc_search)
        populate_acc_grid(app)      # tile hints carry theme colours in their markup


def export_all_accounting(app):
    rows = []
    for e in BOOKS.get("entries", []):
        for code, d, c in e["lines"]:
            rows.append([e["date"], f"#{e['id']} {e['desc']}", code, f"{d:,.2f}", f"{c:,.2f}"])
    if not rows:
        rows = [["-", raw("No journal entries yet"), "-", "0.00", "0.00"]]
    _p1, fn1 = export_csv_file(app, "accounting_journal", ["Date", "Entry", "Account", "Debit", "Credit"], rows)
    _p2, fn2 = export_pdf_file(app, "accounting_report", raw("ACCOUNTING STUDIO"),
                               ["Date", "Entry", "Account", "Debit", "Credit"], rows,
                               f"{raw('Currency')}: {STATE['cur']} | {fdate(datetime.date.today().isoformat())}")
    app.toast(lab("📦", "Journal & Debts exported"))



# ==========================================
# EXCEL (.XLSX) EXPORT, PRINT/SHARE & IMPORT WORKBENCH
# ==========================================
def export_xlsx_file(app, prefix, title, headers, rows):
    """Export to styled Excel (.xlsx) if openpyxl is installed, else UTF-8-SIG CSV."""
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        fn = f"{prefix}_{ts}.xlsx"
        path = os.path.join(_export_dir(app), fn)
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Report"
        if is_ar() or has_ar(title):
            ws.views.sheetView[0].rightToLeft = True
        r_idx = 1
        if title:
            ws.cell(r_idx, 1, title).font = Font(bold=True, size=13)
            r_idx += 2
        if headers:
            for ci, h in enumerate(headers, 1):
                c = ws.cell(r_idx, ci, str(h))
                c.font = Font(bold=True, color="FFFFFF")
                c.fill = PatternFill("solid", fgColor="1F3A52")
                c.alignment = Alignment(horizontal="center", vertical="center")
            r_idx += 1
        for rw in rows:
            for ci, val in enumerate(rw, 1):
                c = ws.cell(r_idx, ci, _spreadsheet_safe(val))
                c.alignment = Alignment(horizontal="right" if has_ar(str(val)) else "left", vertical="center")
            r_idx += 1
        for col_cells in ws.columns:
            length = max(len(str(c.value or "")) for c in col_cells)
            ws.column_dimensions[col_cells[0].column_letter].width = min(max(length + 4, 12), 45)
        wb.save(path)
        return path, fn
    except Exception:
        return export_csv_file(app, prefix, headers, rows)


def open_path_os(path):
    """Open file or folder in the OS default viewer / printer / file manager."""
    try:
        if _sys.platform.startswith("win"):
            os.startfile(path)
        elif _sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return True
    except Exception:
        try:
            webbrowser.open("file://" + os.path.abspath(path))
            return True
        except Exception:
            return False


def notify_exported(app, path, fn):
    """Show an interactive Share / Print / Open popup right after exporting a file."""
    if app is None:
        return
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
    pop = app.make_popup(tr("Export & Print"), box, (0.88, 0.42))
    info = _label(f"{tr('Saved: {}', fn)}\n{path}", col("text"), lf, "center", 1, False, 12)
    box.add_widget(info)
    row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
    b_open = RoundedButton("op", markup=True, text=trm("Open / Print"), font_size=sp(13))
    b_dir = RoundedButton("func", markup=True, text=trm("Open folder"), font_size=sp(13))
    b_cp = RoundedButton("func", markup=True, text=trm("Copy path"), font_size=sp(13))
    b_cl = RoundedButton("special", markup=True, text=trm("Close"), font_size=sp(13))
    b_open.bind(on_release=lambda *_: (open_path_os(path), pop.dismiss()))
    b_dir.bind(on_release=lambda *_: (open_path_os(os.path.dirname(path)), pop.dismiss()))
    b_cp.bind(on_release=lambda *_: (Clipboard.copy(path), app.toast(lab("📋", "Copied: {}", fn))))
    b_cl.bind(on_release=pop.dismiss)
    for x in ((b_cl, b_cp, b_dir, b_open) if ar else (b_open, b_dir, b_cp, b_cl)):
        row.add_widget(x)
    box.add_widget(row)
    pop.open()


def read_tabular_file(path):
    """Read rows from .xlsx or .csv (UTF-8 / UTF-8-SIG / CP1256)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(path, data_only=True)
        ws = wb.active
        return [[("" if c is None else str(c).strip()) for c in rw] for rw in ws.iter_rows(values_only=True)]
    import csv
    for enc in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            with open(path, encoding=enc, newline="") as f:
                return [[c.strip() for c in rw] for rw in csv.reader(f) if any(x.strip() for x in rw)]
        except UnicodeDecodeError:
            continue
    raise ValueError("Invalid file")


def import_coa_rows(rows):
    added = 0
    for rw in rows:
        if len(rw) < 2:
            continue
        code, name = rw[0].strip(), rw[1].strip()
        typ = (rw[2].strip().upper()[:1] if len(rw) > 2 and rw[2].strip() else "A")
        if code.lower() in ("code", "الرمز") or not code.isdigit():
            continue
        if typ not in ACC_TYPES:
            typ = "A"
        if not acct(code) and name:
            BOOKS["accounts"].append({"code": code, "name": name, "type": typ})
            added += 1
    return added


def import_journal_rows(rows):
    grouped = {}
    for rw in rows:
        if len(rw) < 5:
            continue
        dt, desc, code = rw[0].strip(), rw[1].strip(), rw[2].strip()
        if dt.lower() in ("date", "التاريخ") or not code:
            continue
        dr = parse(rw[3], 0.0) or 0.0
        cr = parse(rw[4], 0.0) or 0.0
        if dr == 0 and cr == 0:
            continue
        grouped.setdefault((dt, desc), []).append((code, dr, cr))
    # Validate every group before mutating BOOKS so one bad row cannot partially import.
    pending = [validate_entry(dt, desc, lines) for (dt, desc), lines in grouped.items()]
    first_id = BOOKS["seq"]
    for offset, entry in enumerate(pending):
        entry["id"] = first_id + offset
    BOOKS["entries"].extend(pending)
    BOOKS["seq"] = first_id + len(pending)
    return len(pending)


def import_debts_rows(rows):
    added = 0
    for rw in rows:
        if len(rw) < 4:
            continue
        dt, party, kind, amt_s = rw[0].strip(), rw[1].strip(), rw[2].strip().lower(), rw[3]
        if dt.lower() in ("date", "التاريخ") or not party:
            continue
        amt = parse(amt_s, 0.0) or 0.0
        if amt <= 0:
            continue
        if kind not in ("receivable", "payable", "collect", "pay"):
            kind = "receivable"
        BOOKS.setdefault("debts", []).append({
            "id": BOOKS.get("debts_seq", 1), "date": dt, "party": party,
            "kind": kind, "amount": amt, "note": rw[4].strip() if len(rw) > 4 else ""
        })
        BOOKS["debts_seq"] = BOOKS.get("debts_seq", 1) + 1
        added += 1
    return added


def export_backup_json(app):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    fn = f"accounting_backup_{ts}.json"
    path = os.path.join(_export_dir(app), fn)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"cur": STATE["cur"], "tax_rate": STATE["tax_rate"], "books": BOOKS}, f, ensure_ascii=False, indent=2)
    return path, fn


def import_backup_json(path):
    with open(path, encoding="utf-8") as f:
        d = _validated_backup(json.load(f))
    bk = d["books"]
    defaults = {
        "accounts": [], "entries": [], "debts": [], "fx_rates": {}, "invoices": [],
        "bank_notices": [], "receipts": [],
    }
    restored = {key: bk.get(key, default) for key, default in defaults.items()}
    restored.update({
        "seq": int(bk.get("seq", len(restored["entries"]) + 1)),
        "debts_seq": int(bk.get("debts_seq", len(restored["debts"]) + 1)),
        "inv_seq": int(bk.get("inv_seq", len(restored["invoices"]) + 1)),
        "bn_seq": int(bk.get("bn_seq", len(restored["bank_notices"]) + 1)),
    })
    BOOKS.update(restored)
    if d.get("cur") in CURRENCIES:
        STATE["cur"] = d["cur"]
    if isinstance(d.get("tax_rate"), (int, float)) and 0 <= d["tax_rate"] <= 100:
        STATE["tax_rate"] = float(d["tax_rate"])
    return len(BOOKS["entries"])


def open_import_export(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    pop, grid, box = _shell(app, "Import & Backup")

    kinds = [
        (tr("Journal Entries (CSV/XLSX)"), "journal"),
        (tr("Chart of Accounts (CSV/XLSX)"), "coa"),
        (tr("Debts Ledger (CSV/XLSX)"), "debts"),
        (tr("Full Backup (JSON)"), "backup"),
    ]
    k_map = dict(kinds)
    kind_sp = Spinner(text=kinds[0][0], values=[x[0] for x in kinds], option_cls=ThemedOption, font_name=lf)
    app.style_spinner(kind_sp)
    _row(grid, "Import type", kind_sp)

    fc = FileChooserListView(path=_export_dir(app), filters=["*.csv", "*.xlsx", "*.json"],
                             size_hint_y=None, height=dp(240))
    grid.add_widget(fc)

    path_in = TextInput(multiline=False, font_name=DEF_FONT, hint_text=tr("File path..."),
                        size_hint_y=None, height=dp(38))
    _style_input(path_in)
    fc.bind(selection=lambda _w, sel: setattr(path_in, "text", sel[0]) if sel else None)
    grid.add_widget(path_in)

    def do_import(*_):
        p = path_in.text.strip()
        if not p or not os.path.exists(p):
            return app.toast(trm("File not found"))
        k = k_map.get(kind_sp.text, "journal")
        try:
            if k == "backup" or p.lower().endswith(".json"):
                cnt = import_backup_json(p)
            else:
                rows = read_tabular_file(p)
                if k == "journal":
                    cnt = import_journal_rows(rows)
                elif k == "coa":
                    cnt = import_coa_rows(rows)
                else:
                    cnt = import_debts_rows(rows)
            app.save()
            refresh_accounting_studio(app)
            app.toast(lab("✅", "Imported: {}", str(cnt)))
        except Exception as ex:
            app.toast(trm(str(ex)[:40] or "Invalid file"))

    def do_backup(*_):
        p, fn = export_backup_json(app)
        notify_exported(app, p, fn)

    def make_tpl(*_):
        k = k_map.get(kind_sp.text, "journal")
        if k == "coa":
            p, fn = export_csv_file(app, "template_coa", ["Code", "Name", "Type"],
                                    [["1050", "Petty Cash", "A"], ["5200", "Travel Expense", "X"]])
        elif k == "debts":
            p, fn = export_csv_file(app, "template_debts", ["Date", "Party", "Type", "Amount", "Note"],
                                    [[datetime.date.today().isoformat(), "Customer A", "receivable", "1500", "Invoice 1"]])
        else:
            dt = datetime.date.today().isoformat()
            p, fn = export_csv_file(app, "template_journal", ["Date", "Description", "Account", "Debit", "Credit"],
                                    [[dt, "Sample sale", "1010", "1000", "0"], [dt, "Sample sale", "4010", "0", "1000"]])
        notify_exported(app, p, fn)

    _bar(box, pop, [("op", "Import", do_import, 0.7), ("func", "Backup JSON", do_backup, 0.65),
                    ("func", "Template", make_tpl, 0.55)])
    pop.open()


def open_exports_hub(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    pop, grid, box = _shell(app, "Prints & Exports")
    d = _export_dir(app)
    files = sorted((f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f))), reverse=True)
    if not files:
        lb = _label(tr("No exported files yet"), col("secondary"), lf, "center")
        lb.size_hint_y, lb.height = None, dp(60)
        grid.add_widget(lb)
    for fn in files[:40]:
        fp = os.path.join(d, fn)
        rw = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
        _card(rw)
        lbl = _label(fn, col("text"), DEF_FONT, "left", 0.62, False, 12)
        lbl.shorten = True
        bo = RoundedButton("op", markup=True, text=trm("Print"), size_hint_x=0.2, font_size=sp(11))
        bo.bind(on_release=lambda _b, p=fp: open_path_os(p))
        bd = RoundedButton("special", text="×", size_hint_x=0.12, font_size=sp(14))
        def rm(_b, p=fp):
            try:
                os.remove(p)
            except Exception:
                pass
            pop.dismiss()
            open_exports_hub(app)
        bd.bind(on_release=rm)
        for x in ((bd, bo, lbl) if ar else (lbl, bo, bd)):
            rw.add_widget(x)
        grid.add_widget(rw)

    def open_dir(*_):
        open_path_os(d)

    _bar(box, pop, [("op", "Open folder", open_dir, 1)])
    pop.open()


CUSTOM.update({"IMP_EXP": open_import_export, "EXP_HUB": open_exports_hub})
TOOLS.update({
    "IMP_EXP": ("📥", "Import & Backup", None, None),
    "EXP_HUB": ("🖨", "Prints & Exports", None, None),
})
TOOL_HINTS.update({
    "IMP_EXP": ("Import CSV/XLSX & backup", "استيراد إكسل/CSV ونسخ احتياطي"),
    "EXP_HUB": ("Open, print & manage files", "فتح وطباعة الملفات المصدرة"),
})
ACC_CATEGORIES[1][2].append("IMP_EXP")
ACC_CATEGORIES[5][2].append("EXP_HUB")

AR_EXTRA.update({
    "Import & Backup": "الاستيراد والنسخ الاحتياطي",
    "Prints & Exports": "المطبوعات والتصدير",
    "Export & Print": "التصدير والطباعة",
    "Open / Print": "فتح / طباعة",
    "Open folder": "فتح المجلد",
    "Copy path": "نسخ المسار",
    "Print": "طباعة",
    "Import": "استيراد",
    "Backup JSON": "نسخة احتياطية",
    "Template": "نموذج جاهز",
    "Import type": "نوع الاستيراد",
    "Journal Entries (CSV/XLSX)": "قيود اليومية (CSV/Excel)",
    "Chart of Accounts (CSV/XLSX)": "دليل الحسابات (CSV/Excel)",
    "Debts Ledger (CSV/XLSX)": "سجل الديون (CSV/Excel)",
    "Full Backup (JSON)": "نسخة احتياطية كاملة (JSON)",
    "File path...": "مسار الملف...",
    "File not found": "الملف غير موجود",
    "Invalid file": "ملف غير صالح",
    "Invalid backup file": "ملف نسخة احتياطية غير صالح",
    "Imported: {}": "تم استيراد: {}",
    "No exported files yet": "لا توجد ملفات مصدرة بعد",
    "Search entries...": "ابحث في القيود أو الحسابات...",
    "Search accounts...": "ابحث برمز أو اسم الحساب...",
    "Search party...": "ابحث باسم العميل / المورد...",
    "Edit": "تعديل",
    "Reverse": "عكس القيد",
    "Excel": "Excel",
})



# ==========================================
# BANKAK / CASHI SMART AI NOTIFICATION ENGINE
# ==========================================
_AI_CAT_RULES = [
    (["مبيعات", "بيع", "فاتورة بيع", "بضاعة", "sale", "sales", "invoice"], "4010", "Sales revenue"),
    (["عميل", "تحصيل", "سداد عميل", "customer", "client", "receivable"], "1100", "Accounts receivable"),
    (["مورد", "شراء", "بضاعة", "توريد", "supplier", "vendor", "inventory", "purchase"], "1200", "Inventory"),
    (["إيجار", "ايجار", "rent"], "5100", "Rent expense"),
    (["راتب", "رواتب", "مرتب", "salary", "payroll", "wage"], "5110", "Salaries expense"),
    (["كهرباء", "ماء", "مياه", "انترنت", "إنترنت", "اتصالات", "شحن", "رصيد", "زين", "سوداني", "mtN", "mtn", "electricity", "water", "internet", "utility"], "5120", "Utilities expense"),
    (["إعلان", "دعاية", "تسويق", "ad", "marketing"], "5140", "Advertising expense"),
    (["معدات", "أجهزة", "لابتوب", "equipment"], "1500", "Equipment"),
    (["رأس مال", "تمويل", "capital"], "3010", "Owner's capital"),
]


def analyze_bank_notice(text):
    """AI-like heuristic parser for Bankak / Cashi / wallet / bank SMS notifications."""
    raw_txt = (text or "").strip()
    if not raw_txt:
        raise ValueError("Paste a bank notification first")
    norm = raw_txt.translate(A2E)
    low = norm.lower()

    # 1. Detect platform
    if any(k in low for k in ("بنكك", "bankak", "الخرطوم", "bok")):
        platform_name = "Bankak"
    elif any(k in low for k in ("كاشي", "cashi", "mycashi")):
        platform_name = "Cashi"
    elif any(k in low for k in ("فوري", "fawry", "أوكاش", "okash")):
        platform_name = "Fawry/Okash"
    else:
        platform_name = "Bank Transfer"

    # 2. Detect direction (in vs out)
    in_kw = ("استلام", "وارد", "إيداع", "ايداع", "أضيف", "اضيف", "لحسابك", "في حسابك",
             "received", "credited", "deposit", "incoming", "refund")
    out_kw = ("خصم", "سحب", "تم تحويل مبلغ", "تحويل إلى", "تحويل الى", "دفع", "سداد", "شراء",
              "من حسابك", "صادر", "debited", "sent", "transferred to", "paid", "withdrawn", "outgoing")
    in_score = sum(1 for k in in_kw if k in low)
    out_score = sum(1 for k in out_kw if k in low)
    if "من:" in low and "إلى حسابك" in low:
        in_score += 2
    direction = "in" if in_score > out_score else "out"

    # 3. Extract amount (prefer numbers near currency or 'مبلغ' / 'amount')
    amt = None
    m_cur = re.search(
        r"(?:مبلغ|المبلغ|amount|amt|sum|total|value)?\s*[:=]?\s*(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(?:ج\.?س|جنيه|sdg|sar|usd|ريال|دولار)?",
        norm, flags=re.IGNORECASE
    )
    # Better: search specifically with currency or amount keyword first
    m_pref = re.search(
        r"(?:مبلغ|المبلغ|amount|amt)\s*[:=]?\s*(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s*(?:ج\.?س|جنيه|sdg|sar|usd|ريال|دولار)",
        norm, flags=re.IGNORECASE
    )
    if m_pref:
        num_s = (m_pref.group(1) or m_pref.group(2)).replace(",", "")
        amt = float(num_s)
    else:
        nums = [float(x.replace(",", "")) for x in re.findall(r"\b\d[\d,]*(?:\.\d+)?\b", norm)
                if not re.match(r"^20\d{2}$", x)]
        # Filter out likely phone/ref numbers > 1e9
        cands = [x for x in nums if 0 < x < 1e9]
        if cands:
            amt = max(cands)
    if not amt or amt <= 0:
        raise ValueError("Could not detect amount")

    # 4. Extract reference / transaction ID
    ref = ""
    m_ref = re.search(r"(?:رقم العملية|المرجع|مرجع|العملية|ref|txn|trx|id)\s*[:#=-]?\s*([A-Za-z0-9-]{4,24})", norm, re.IGNORECASE)
    if m_ref:
        ref = m_ref.group(1)

    # 5. Extract counterparty
    party = ""
    m_party = re.search(r"(?:المستفيد|المرسل|من|إلى|الى|طرف|from|to|beneficiary)\s*[:=]\s*([^\n,|،]+)", norm, re.IGNORECASE)
    if m_party:
        party = m_party.group(1).strip()[:40]

    # 6. Extract date or default today
    m_dt = re.search(r"(\d{4}[-/]\d{1,2}[-/]\d{1,2})", norm)
    dt = m_dt.group(1).replace("/", "-") if m_dt else datetime.date.today().isoformat()

    # 7. AI Smart Account Suggestion + Confidence
    sugg_code = "4010" if direction == "in" else "5150"
    sugg_name = "Sales revenue" if direction == "in" else "Other expenses"
    conf = 72
    for kws, code, cname in _AI_CAT_RULES:
        if any(k in low for k in kws):
            sugg_code, sugg_name = code, cname
            conf = 94
            break
    if ref:
        conf = min(99, conf + 4)

    return {
        "platform": platform_name,
        "direction": direction,
        "amount": amt,
        "ref": ref,
        "party": party,
        "date": dt,
        "acct_code": sugg_code,
        "acct_name": sugg_name,
        "confidence": conf,
        "raw": raw_txt,
    }


def summarize_bank_notices(notices):
    tot_in = sum(n["amount"] for n in notices if n.get("direction") == "in")
    tot_out = sum(n["amount"] for n in notices if n.get("direction") == "out")
    by_plat = {}
    for n in notices:
        p = n.get("platform", "Bank Transfer")
        by_plat[p] = by_plat.get(p, 0.0) + (n["amount"] if n.get("direction") == "in" else -n["amount"])
    return {
        "count": len(notices),
        "total_in": tot_in,
        "total_out": tot_out,
        "net": tot_in - tot_out,
        "by_platform": by_plat,
    }


def is_duplicate_notice(parsed, notices):
    ref = (parsed.get("ref") or "").strip()
    raw_txt = (parsed.get("raw") or "").strip()
    for n in notices:
        if ref and n.get("ref") == ref:
            return True
        if raw_txt and n.get("raw", "").strip() == raw_txt:
            return True
    return False


def open_bankak(app):
    ar = is_ar()
    lf = AR_FONT if ar else DEF_FONT
    start = "right" if ar else "left"
    pop, grid, box = _shell(app, "Bankak / Cashi")

    sum_lbl = _label("", col("operator"), lf, "center", 1, True, 13)
    sum_lbl.size_hint_y, sum_lbl.height = None, dp(56)
    grid.add_widget(sum_lbl)

    txt_in = TextInput(multiline=True, font_name=NF, hint_text=tr("Paste Bankak / Cashi notification..."),
                       size_hint_y=None, height=dp(96))
    _style_input(txt_in)
    grid.add_widget(txt_in)

    act_row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
    b_paste = RoundedButton("func", markup=True, text=trm("Paste"), font_size=sp(12))
    b_ai = RoundedButton("op", markup=True, text=trm("AI Analyze & Post"), font_size=sp(12))
    b_sample = RoundedButton("func", markup=True, text=trm("Sample"), font_size=sp(12))
    for x in ((b_sample, b_ai, b_paste) if ar else (b_paste, b_ai, b_sample)):
        act_row.add_widget(x)
    grid.add_widget(act_row)

    ai_lbl = _label("", col("text"), lf, start, 1, True, 12, markup=True)
    ai_lbl.size_hint_y, ai_lbl.height = None, dp(44)
    grid.add_widget(ai_lbl)

    q_in = TextInput(multiline=False, font_name=NF, hint_text=tr("Search notices..."), size_hint_y=None, height=dp(36))
    _style_input(q_in)
    grid.add_widget(q_in)

    list_box = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    list_box.bind(minimum_height=list_box.setter("height"))
    grid.add_widget(list_box)

    def build(*_):
        list_box.clear_widgets()
        notices = BOOKS.setdefault("bank_notices", [])
        sm = summarize_bank_notices(notices)
        sum_lbl.text = (
            f"{tr('Incoming')}: {money(sm['total_in'])}   |   {tr('Outgoing')}: {money(sm['total_out'])}\n"
            f"{tr('Net flow')}: {money(sm['net'])}   |   {tr('Notices')}: {sm['count']}"
        )
        sum_lbl.font_name = lf

        q = (q_in.text or "").strip().lower()
        for n in reversed(notices[-50:]):
            blob = f"{n.get('platform','')} {n.get('party','')} {n.get('ref','')} {n.get('raw','')}"
            if q and q not in blob.lower():
                continue
            rw = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(4))
            _card(rw)
            sign = "+" if n.get("direction") == "in" else "-"
            p_txt, pf = _fix(n.get("party") or n.get("platform", ""), NF)
            info = _label(f"{fdate(n['date'])} · {tr(n['platform'])} · {p_txt}\n{sign}{money(n['amount'])}  ({n.get('acct_code','')})",
                          col("operator" if sign == "+" else "special"), pf, start, 0.78, True, 12)
            def do_del(item=n):
                notices.remove(item)
                app.save()
                build()
            db = _confirm_btn("special", do_del)
            db.size_hint_x = 0.22
            for x in ((db, info) if ar else (info, db)):
                rw.add_widget(x)
            list_box.add_widget(rw)

    def do_paste(*_):
        txt_in.text = Clipboard.paste() or ""

    def do_sample(*_):
        txt_in.text = "بنكك: تم استلام مبلغ 150,000 ج.س من العميل محمد أحمد رقم العملية 884512 مبيعات"
    SAMPLES["BANKAK"] = do_sample

    def do_ai(*_):
        blocks = [b.strip() for b in re.split(r"\n\s*\n+", txt_in.text.strip()) if b.strip()]
        if not blocks:
            return app.toast(trm("Paste a bank notification first"))
        added = 0
        last_p = None
        notices = BOOKS.setdefault("bank_notices", [])
        for blk in blocks:
            try:
                p = analyze_bank_notice(blk)
            except ValueError as ex:
                app.toast(trm(str(ex)))
                continue
            if is_duplicate_notice(p, notices):
                app.toast(trm("Duplicate notice skipped"))
                continue
            # Post balanced double-entry to Journal Book (1020 Bank vs suggested account)
            if p["direction"] == "in":
                lines = [["1020", p["amount"], 0.0], [p["acct_code"], 0.0, p["amount"]]]
            else:
                lines = [[p["acct_code"], p["amount"], 0.0], ["1020", 0.0, p["amount"]]]
            desc = f"{p['platform']} {p['party']} {p['ref']}".strip()
            e = {"id": BOOKS["seq"], "date": p["date"], "desc": desc, "lines": lines}
            post_entry(e)
            p["id"] = BOOKS.get("bn_seq", 1)
            p["entry_id"] = e["id"]
            BOOKS["bn_seq"] = p["id"] + 1
            notices.append(p)
            added += 1
            last_p = p
        if added:
            app.save()
            refresh_accounting_studio(app)
            txt_in.text = ""
            if last_p:
                dir_t = tr("Incoming") if last_p["direction"] == "in" else tr("Outgoing")
                ai_lbl.text = (f"{tr('AI Suggestion')}: {dir_t} {money(last_p['amount'])} -> "
                               f"{last_p['acct_code']} ({last_p['confidence']}%) | #{last_p['entry_id']}")
                ai_lbl.font_name = lf
            app.acc_last, app.acc_title = money(last_p["amount"]), "Bankak / Cashi"
            app.refresh()
            app.toast(lab("🤖", "Posted {} notices", str(added)))
            build()

    def _rows():
        return [[n["date"], n["platform"], n["direction"], f"{n['amount']:,.2f}",
                 n.get("party", ""), n.get("ref", ""), n.get("acct_code", "")]
                for n in BOOKS.get("bank_notices", [])]

    def exp_xlsx(*_):
        p, fn = export_xlsx_file(app, "bankak_cashi", raw("Bankak / Cashi"),
                                 [raw("Date"), "Platform", "Dir", raw("Amount"), raw("Party"), "Ref", raw("Account")], _rows())
        notify_exported(app, p, fn)

    def exp_pdf(*_):
        p, fn = export_pdf_file(app, "bankak_cashi", raw("Bankak / Cashi"),
                                [raw("Date"), "Platform", "Dir", raw("Amount"), raw("Party"), "Ref", raw("Account")], _rows())
        notify_exported(app, p, fn)

    b_paste.bind(on_release=do_paste)
    b_sample.bind(on_release=do_sample)
    b_ai.bind(on_release=do_ai)
    q_in.bind(text=build)
    build()
    _bar(box, pop, [("op", "Excel", exp_xlsx, 0.5), ("func", "PDF", exp_pdf, 0.5)])
    pop.open()


CUSTOM.update({"BANKAK": open_bankak})
TOOLS.update({"BANKAK": ("📱", "Bankak / Cashi", None, None)})
TOOL_HINTS.update({"BANKAK": ("AI SMS parser & auto-post", "تحليل إشعارات بنكك/كاشي بالذكاء الاصطناعي")})
ACC_CATEGORIES[1][2].insert(0, "BANKAK")

CUSTOM.update({"SCAN": open_receipt_scanner})
TOOLS.update({"SCAN": ("📷", "Receipt scanner", None, None)})
TOOL_HINTS.update({"SCAN": ("Camera capture & filing", "تصوير الفواتير بالكاميرا وحفظها")})
ACC_CATEGORIES[-1][2].insert(0, "SCAN")  # Utilities category

AR_EXTRA.update({
    "Receipt scanner": "ماسح الفواتير (الكاميرا)",
    "Tap Capture to open the camera": "اضغط التقاط لفتح الكاميرا",
    "Capture": "التقاط",
    "Open": "فتح",
    "Note (optional)": "ملاحظة (اختياري)",
    "No receipts captured yet": "لا توجد فواتير مصوَّرة بعد",
    "Opening camera...": "جارٍ فتح الكاميرا...",
    "Capture failed or cancelled": "فشل الالتقاط أو تم الإلغاء",
    "Camera not available on this device": "الكاميرا غير متاحة على هذا الجهاز",
    "Camera permission denied": "تم رفض إذن الكاميرا",
})

AR_EXTRA.update({
    "Bankak / Cashi": "بنكك / كاشي",
    "Bankak/Cashi": "بنكك/كاشي",
    "Bankak": "بنكك",
    "Cashi": "كاشي",
    "Fawry/Okash": "فوري/أوكاش",
    "Bank Transfer": "تحويل بنكي",
    "Paste Bankak / Cashi notification...": "الصق إشعار بنكك أو كاشي هنا (أو عدة إشعارات)...",
    "Paste": "لصق",
    "AI Analyze & Post": "تحليل ذكي وترحيل",
    "Sample": "مثال",
    "Search notices...": "ابحث في الإشعارات...",
    "Incoming": "الوارد",
    "Outgoing": "الصادر",
    "Net flow": "الصافي",
    "Notices": "الإشعارات",
    "Paste a bank notification first": "الصق إشعاراً بنكياً أولاً",
    "Could not detect amount": "تعذر استخراج المبلغ من الإشعار",
    "Duplicate notice skipped": "إشعار مكرر — تم تخطيه",
    "AI Suggestion": "تحليل الذكاء الاصطناعي",
    "Posted {} notices": "تم تحليل وترحيل {} إشعار",
})

# ---------------------------------------------------------------- command palette & shortcuts
def _mk(text_en, *args):
    """Shaped/translated display text + the raw haystack used for searching."""
    shown = tr(text_en, *args)
    hay = (text_en.format(*args) if args else text_en).lower()
    return shown, hay + " " + AR.get(text_en, "")


def _palette_items(app):
    items = []

    def add(icon, en, group, action, extra="", *args):
        shown, hay = _mk(en, *args)
        items.append((icon, shown, (hay + " " + extra).lower(), tr(group), action))

    add("calc", "Calculator", "Workspace", lambda: app.goto_workspace("calc"))
    add("book", "Accounting", "Workspace", lambda: app.goto_workspace("acc"), "accounting studio journal")
    for _label, mode in MODE_TABS:
        def go(m=mode):
            app.goto_workspace("calc")
            app.set_mode(m)
        add(MODE_ICONS[mode], MODE_NAMES[mode], "Mode", go, mode)
    for key, spec in TOOLS.items():
        title = spec[1]
        hint_en, hint_ar = TOOL_HINTS.get(key, ("", ""))
        add(TOOL_ICONS.get(key, "logo"), title, "Tools", (lambda k=key: open_tool(app, k)),
            "%s %s %s" % (key, hint_en, hint_ar))
    for name in THEMES:
        add("contrast", "Theme: {}", "Themes", (lambda n=name: app.set_theme(n)), name, theme_name(name))
    add("clock", "HIST", "System", app.show_history, "history")
    add("sliders", "SET", "System", app.show_settings, "settings preferences")
    add("keyboard", "Keyboard shortcuts", "System", app.show_shortcuts, "keys help")
    add("message", "Help", "System", lambda: open_help(app), "how to use guide tutorial examples welcome tour مساعدة شرح")
    return items


def open_palette(app):
    if getattr(app, "_palette", None) or app.popup:
        return
    items = _palette_items(app)
    ar = is_ar()
    box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(4))
    q = TextInput(multiline=False, size_hint_y=None, height=dp(46), font_name=NF,
                  hint_text=tr("Type a command or tool..."))
    _style_input(q)
    sv = ScrollView(bar_width=dp(3))
    lst = GridLayout(cols=1, size_hint_y=None, spacing=dp(4))
    lst.bind(minimum_height=lst.setter("height"))
    sv.add_widget(lst)
    box.add_widget(q)
    box.add_widget(sv)
    pop = app.make_popup(tr("Command palette"), box, (0.94, 0.66))
    app._palette = pop
    pop.bind(on_dismiss=lambda *_: setattr(app, "_palette", None))
    first = {"action": None}
    sec = hx("secondary")

    def run(action):
        pop.dismiss()
        Clock.schedule_once(lambda _dt: action(), 0.12)

    def fill(*_):
        lst.clear_widgets()
        text = (q.text or "").strip().lower()
        first["action"], shown_n = None, 0
        for icon, shown, hay, group, action in items:
            if text and text not in hay:
                continue
            if shown_n >= 40:
                break
            f1 = "[font=%s]" % AR_FONT if (ar and AR_FONT) else ""
            f2 = "[/font]" if f1 else ""
            label = "%s%s%s   [size=11sp][color=#%s]%s%s%s[/color][/size]" % (f1, shown, f2, sec, f1, group, f2)
            row = IconRow(icon, "func" if shown_n == 0 else "ghost", text=label,
                          size_hint_y=None, height=dp(48), font_size=sp(14))
            row.bind(on_release=lambda _b, a=action: run(a))
            lst.add_widget(row)
            if shown_n == 0:
                first["action"] = action
            shown_n += 1
        if not shown_n:
            lst.add_widget(_label(tr("No matches"), col("secondary"), AR_FONT if ar else DEF_FONT, "center", fs=13))
            lst.children[0].size_hint_y = None
            lst.children[0].height = dp(48)

    q.bind(text=fill)
    q.bind(on_text_validate=lambda *_: first["action"] and run(first["action"]))
    fill()
    pop.open()
    Clock.schedule_once(lambda _dt: setattr(q, "focus", True), 0.25)


SHORTCUTS = [
    ("Ctrl + K", "Command palette"), ("F1  /  Tab", "Switch workspace"),
    ("Alt + 1  /  2", "Calculator / Accounting"), ("Ctrl + 1 .. 4", "Calculator modes"),
    ("Ctrl + H", "HIST"), ("Ctrl + ,", "SET"), ("Ctrl + D", "Light / dark theme"),
    ("Ctrl + L", "Switch language"), ("Ctrl + C", "Copy result"), ("Ctrl + T", "Tape"),
    ("Ctrl + J", "New journal entry"), ("Ctrl + I", "Invoice"), ("/  or  Ctrl + F", "Search tools"),
    ("Enter  /  Esc", "Equals / clear"), ("Esc  /  Back", "Close page / back"),
    ("F2  /  Ctrl + /", "Keyboard shortcuts"),
]


def open_shortcuts(app):
    ar = is_ar()
    box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(6))
    sv = ScrollView(bar_width=dp(3))
    grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(6), padding=[0, 0, 0, dp(6)])
    grid.bind(minimum_height=grid.setter("height"))
    sv.add_widget(grid)
    box.add_widget(sv)
    pop = app.make_popup(tr("Keyboard shortcuts"), box, (0.92, 0.8))
    for combo, desc in SHORTCUTS:
        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        slot = AnchorLayout(anchor_x="right" if ar else "left", size_hint_x=0.46)
        slot.add_widget(KeyCap(text=combo))
        text = _label(tr(desc), col("text"), AR_FONT if ar else DEF_FONT, "right" if ar else "left", 0.54, fs=13.5)
        for w in ((text, slot) if ar else (slot, text)):
            row.add_widget(w)
        grid.add_widget(row)
    close = RoundedButton("op", markup=True, text=trm("Close"), size_hint_y=None, height=dp(44))
    close.bind(on_release=pop.dismiss)
    box.add_widget(close)
    app.stagger(grid.children[::-1], 0.03)
    pop.open()


# ==========================================
# SETTINGS PAGE  (seven sections, live theme preview)
# ==========================================
APP_VERSION = "3.9.0"          # keep in sync with buildozer.spec
FEEDBACK_ENDPOINT = ""   # HTTPS form-forwarding URL (e.g. a Formspree endpoint); the developer's email stays on that service, never in the app
DEVELOPER_NAME = "AbdulLatef"
GOVERNING_COUNTRY_EN = "the Republic of the Sudan"
GOVERNING_COUNTRY_AR = "جمهورية السودان"
SET_SECTIONS = [("appearance", "Appearance"), ("language", "Language & numbers"), ("calc", "Calculator"),
                ("acct", "Accounting"), ("feel", "Interaction"), ("security", "Security"), ("data", "Data"), ("about", "About")]
MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
             "October", "November", "December"]
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر",
             "أكتوبر", "نوفمبر", "ديسمبر"]

HOWTO_EN = [
    "Calculator: four modes (Standard, Scientific, Programmer, Converter) from the tabs under the header.",
    "Swipe the display sideways to delete the last character; double-tap it to copy the result.",
    "TAX+ / TAX- add or remove VAT using the rate set in Settings > Calculator.",
    "Tape (TAPE key) keeps a running list of results you can copy.",
    "Accounting: switch with the bottom bar. Journal entries feed the ledger, trial balance and financial statements.",
    "Invoices, journal book and tools can be exported to PDF / Excel from their own screens.",
    "Settings > Data: make a backup regularly and keep a copy outside the phone.",
]
HOWTO_AR = [
    "الحاسبة: أربعة أوضاع (عادي، علمي، مبرمج، محوّل) من التبويبات تحت الرأس.",
    "اسحب الشاشة جانباً لحذف آخر رقم، وانقر عليها مرتين لنسخ النتيجة.",
    "مفتاحا ضريبة + و ضريبة − يضيفان القيمة المضافة أو يزيلانها بالنسبة المضبوطة في الإعدادات > الحاسبة.",
    "الشريط (مفتاح TAPE) يحفظ قائمة نتائج متتابعة يمكن نسخها.",
    "المحاسبة: انتقل إليها من الشريط السفلي. قيود اليومية تغذّي الأستاذ وميزان المراجعة والقوائم المالية.",
    "يمكن تصدير الفواتير ودفتر اليومية والأدوات إلى PDF / Excel من شاشاتها.",
    "الإعدادات > البيانات: خذ نسخة احتياطية بانتظام واحتفظ بنسخة خارج الهاتف.",
]
TERMS_EN = [
    "Bayan Pro is provided as is, without warranty of any kind.",
    "Results are for information and convenience. They are not accounting, tax, legal or financial advice; check important figures before relying on them.",
    "Zakat, tax (VAT) and payroll / end-of-service calculations are helper tools only. They are not accounting, tax or Sharia advice and do not replace a qualified accountant, a tax authority or a scholar. Rules differ by country, school of thought and employment contract, so confirm the result with a qualified person before you pay, file or decide anything.",
    "You are responsible for the data you enter, for keeping backups, and for how you use exported files.",
    "Do not use the app in any way that is unlawful.",
    "To the extent the law allows, the developer is not liable for losses that result from relying on the results, from lost or corrupted data, or from use of the app. Nothing here limits any right you have that cannot be limited by law.",
    "These terms are governed by the laws of " "the Republic of the Sudan" ", and disputes fall to its competent courts, without removing any consumer rights you have where you live.",
    "The app is developed by " "AbdulLatef" ". We may update these terms; the version number shows which version you accepted. Questions: use Settings > About > Send feedback.",
]
TERMS_AR = [
    "يُقدَّم تطبيق بيان برو كما هو، دون أي ضمان.",
    "النتائج للاستئناس والتسهيل، وليست استشارة محاسبية أو ضريبية أو قانونية أو مالية؛ راجع الأرقام المهمة قبل الاعتماد عليها.",
    "حسابات الزكاة والضريبة (القيمة المضافة) والرواتب ونهاية الخدمة أدوات مساعدة فقط، وليست استشارة محاسبية أو ضريبية أو شرعية، ولا تغني عن محاسب مؤهل أو الجهة الضريبية أو أهل العلم. تختلف الأحكام باختلاف البلد والمذهب وعقد العمل، فتأكد من النتيجة مع مختص قبل أن تدفع أو تقدّم إقراراً أو تتخذ قراراً.",
    "أنت المسؤول عن البيانات التي تدخلها، وعن الاحتفاظ بنسخ احتياطية، وعن طريقة استخدام الملفات المصدَّرة.",
    "لا تستخدم التطبيق في أي غرض مخالف للقانون.",
    "بالقدر الذي يسمح به القانون، لا يتحمل المطوّر مسؤولية الخسائر الناتجة عن الاعتماد على النتائج أو عن فقدان البيانات أو تلفها أو عن استخدام التطبيق. ولا ينتقص هذا من أي حق لك لا يجوز التنازل عنه قانوناً.",
    "تخضع هذه الشروط لقوانين جمهورية السودان، وتُحال النزاعات إلى محاكمها المختصة، دون إسقاط أي حقوق للمستهلك تثبت لك في بلد إقامتك.",
    "طوّر هذا التطبيق AbdulLatef. وقد نحدّث هذه الشروط، ورقم الإصدار يبيّن النسخة التي وافقت عليها. للاستفسار: استخدم الإعدادات > حول > إرسال ملاحظة.",
]
PRIVACY_EN = [
    "Where your data is. Everything you enter stays on this device: settings, journal entries, accounts, invoices, debts, pasted bank notices, the tape, history and receipt photos. They are saved in the app's private storage. The app has no account, no server and no analytics, and it does not send any of this to anyone. The only thing that can leave your phone is a feedback message you choose to send.",
    "Bank and wallet messages. The Bankak / Cashi tool only analyses text that you paste into it yourself. The app does not read your SMS or your notifications, and it asks for no permission to do so. The analysis uses rules built into the app and runs on your phone; it is not an online service.",
    "Camera. It opens only when you tap Capture in the receipt scanner, after you allow it. Photos are stored inside the app's own folder and are not uploaded. No text recognition is performed.",
    "Files. Backups and exports (PDF, Excel, CSV, ZIP) are created inside the app's private folder. They leave your phone only if you open, print or share them yourself. If you choose a company logo, a copy is kept inside the app.",
    "Feedback. The app uses the internet only when you tap Send in Send feedback. It sends just the message you wrote, the type you chose and, if you tick it, the app version details. No account or identifier is attached. Nothing else is ever sent.",
    "Clipboard. The app reads the clipboard only when you tap Paste, and writes to it only when you tap Copy.",
    "Android backup. Automatic cloud backup of the app's data is turned off, so your records are not copied to your Google account by the system.",
    "App lock and automatic backup. If you turn on App lock, a salted hash of your PIN (never the PIN itself) is kept in a small file inside the app, outside your backups. The PIN controls access to the app; it does not encrypt your files. While App lock is on, Android hides the app in the recent-apps list and blocks screenshots. Automatic backup writes one copy a day (the last 7 are kept) inside the app's folder on this phone. Nothing is uploaded.",
    "Deleting. Settings > Data > Erase all data removes your journal, debts, invoices, notices, history and tape (a backup copy is saved first). Uninstalling the app removes everything it stored. Files you exported or shared elsewhere stay where they are until you delete them.",
    "Keep a backup. Because nothing is stored online, a lost phone means lost data unless you saved a backup copy elsewhere.",
    "Children. The app is a general accounting tool and is not directed at children.",
    "Changes and contact. If this policy changes, the version number changes with it. Developer: AbdulLatef. Contact: Settings > About > Send feedback.",
]
PRIVACY_AR = [
    "أين بياناتك. كل ما تدخله يبقى على هذا الجهاز: الإعدادات وقيود اليومية والحسابات والفواتير والديون والإشعارات التي تلصقها والشريط والسجل وصور الإيصالات. وتُحفظ في مساحة التطبيق الخاصة. لا يوجد حساب ولا خادم ولا أدوات تحليل، والتطبيق لا يرسل شيئاً من ذلك إلى أي جهة.",
    "رسائل البنك والمحافظ. أداة بنكك / كاشي تحلّل فقط النص الذي تلصقه أنت بنفسك. التطبيق لا يقرأ رسائلك النصية ولا إشعاراتك، ولا يطلب أي إذن لذلك. ويجري التحليل بقواعد مدمجة داخل التطبيق وعلى هاتفك، وليس عبر خدمة على الإنترنت.",
    "الكاميرا. لا تُفتح إلا حين تضغط «التقاط» في ماسح الإيصالات وبعد موافقتك. تُحفظ الصور داخل مجلد التطبيق ولا تُرفع إلى أي مكان، ولا يجري أي تعرّف على النصوص.",
    "الملفات. النسخ الاحتياطية والتصدير (PDF وExcel وCSV وZIP) تُنشأ داخل مجلد التطبيق الخاص، ولا تغادر هاتفك إلا إذا فتحتها أو طبعتها أو شاركتها بنفسك. وإذا اخترت شعاراً للشركة فتُحفظ نسخة منه داخل التطبيق.",
    "الملاحظات. يستخدم التطبيق الإنترنت فقط حين تضغط «إرسال» في صفحة إرسال ملاحظة. ويُرسل نص رسالتك ونوعها، وتفاصيل الإصدار إن اخترت ذلك. لا يُرفق أي حساب أو معرّف، ولا يُرسل شيء غير ذلك أبداً.",
    "الحافظة. يقرأ التطبيق الحافظة فقط عند ضغطك «لصق»، ويكتب فيها فقط عند ضغطك «نسخ».",
    "النسخ الاحتياطي في أندرويد. النسخ السحابي التلقائي لبيانات التطبيق معطَّل، فلا ينسخ النظام سجلاتك إلى حسابك في Google.",
    "قفل التطبيق والنسخ التلقائي. عند تفعيل قفل التطبيق يُحفظ ملخص مشفَّر (hash) للرمز مع قيمة عشوائية، وليس الرمز نفسه، في ملف صغير داخل التطبيق وخارج نسخك الاحتياطية. الرمز يتحكم في الدخول إلى التطبيق ولا يشفّر ملفاتك. وأثناء تفعيل القفل يُخفي أندرويد التطبيق من قائمة التطبيقات الأخيرة ويمنع لقطات الشاشة. النسخ التلقائي يكتب نسخة واحدة يومياً (تُحفظ آخر 7) داخل مجلد التطبيق على هذا الهاتف، ولا يُرفع شيء إلى أي مكان.",
    "الحذف. الإعدادات > البيانات > حذف كل البيانات يمسح اليومية والديون والفواتير والإشعارات والسجل والشريط (وتُحفظ نسخة احتياطية قبل ذلك). وإزالة التطبيق تزيل كل ما خزّنه. أما الملفات التي صدّرتها أو شاركتها خارج التطبيق فتبقى في مكانها حتى تحذفها أنت.",
    "احتفظ بنسخة احتياطية. لأن شيئاً لا يُخزَّن على الإنترنت، فضياع الهاتف يعني ضياع البيانات ما لم تحفظ نسخة احتياطية في مكان آخر.",
    "الأطفال. التطبيق أداة محاسبة عامة وغير موجَّه للأطفال.",
    "التغييرات والتواصل. إذا تغيّرت هذه السياسة فسيتغيّر رقم الإصدار معها. المطوّر: AbdulLatef. للتواصل: الإعدادات > حول > إرسال ملاحظة.",
]


# ==========================================
# WELCOME TOUR, FIRST-OPEN TIPS, HELP PAGE
# ==========================================
SAMPLES = {}                                   # tool key -> callable that FILLS fields with an example (never saves)
SAMPLE_KEYS = ("INV_C", "JRN", "DEBT", "BANKAK")

WELCOME_PAGES = [
    {"icon": "calc",
     "en": {"title": "A calculator with four modes",
            "body": ["Standard, Scientific, Programmer and Converter. Switch between them from the tabs under the header.",
                     "Swipe the display sideways to delete the last digit. Double-tap it to copy the result.",
                     "TAX+ and TAX- add or remove VAT using the rate you set in Settings.",
                     "TAPE keeps a running list of results that you can copy or export."]},
     "ar": {"title": "حاسبة بأربعة أوضاع",
            "body": ["عادي وعلمي ومبرمج ومحوّل وحدات. انتقل بينها من التبويبات تحت الرأس.",
                     "اسحب الشاشة جانباً لحذف آخر رقم، وانقر عليها مرتين لنسخ النتيجة.",
                     "مفتاحا ضريبة + و ضريبة − يضيفان القيمة المضافة أو يزيلانها بالنسبة التي تضبطها في الإعدادات.",
                     "الشريط (مفتاح TAPE) يحفظ قائمة نتائج متتابعة يمكنك نسخها أو تصديرها."]}},
    {"icon": "book",
     "en": {"title": "What is accounting here?",
            "body": ["Accounting means recording every amount that comes into your business or goes out of it, in an organised way, so you can see where your money is and what you earned.",
                     "Open it from the bottom bar. It has journal entries, invoices, debts (owed to you and by you) and a Bankak / Cashi notice analyser.",
                     "Every journal entry has a debit side and a credit side, and they must be equal. The ledger, trial balance and financial statements are built from your entries automatically.",
                     "Nothing is recorded until you press a save, post or add button."]},
     "ar": {"title": "ما هي المحاسبة هنا؟",
            "body": ["المحاسبة تعني تسجيل كل مبلغ يدخل نشاطك أو يخرج منه بطريقة منظّمة، لتعرف أين مالك وكم ربحت.",
                     "افتحها من الشريط السفلي. فيها قيد اليومية والفواتير والديون (لنا وعلينا) وتحليل إشعارات بنكك وكاشي.",
                     "لكل قيد طرفان: مدين ودائن، ويجب أن يتساويا. ومن قيودك تُبنى تلقائياً كشوف الأستاذ وميزان المراجعة والقوائم المالية.",
                     "لا يُسجَّل شيء إلا حين تضغط زر الحفظ أو الترحيل أو الإضافة."]}},
    {"icon": "sliders",
     "en": {"title": "Language and look",
            "body": ["Choose the language and the theme. You can change both later in Settings.",
                     "Your data stays on this device. The app has no account and sends nothing unless you choose to send a feedback message.",
                     "Zakat, tax and payroll results are helper tools, not accounting, tax or Sharia advice. Confirm important figures with a qualified person."]},
     "ar": {"title": "اللغة والمظهر",
            "body": ["اختر اللغة والثيم. يمكنك تغييرهما لاحقاً من الإعدادات.",
                     "بياناتك تبقى على هذا الجهاز. لا يوجد حساب، والتطبيق لا يرسل شيئاً إلا رسالة تختار إرسالها بنفسك.",
                     "نتائج الزكاة والضريبة والرواتب أدوات مساعدة وليست استشارة محاسبية أو ضريبية أو شرعية. تأكد من الأرقام المهمة مع مختص مؤهل."]}},
]

# one short tip per tool, shown once the first time the tool is opened: (English, Arabic)
GENERIC_TIP = ("Fill in the fields and press Calculate. Copy all, CSV and PDF share the result.",
               "املأ الحقول واضغط «احسب». ويمكنك نسخ النتيجة أو تصديرها بصيغة CSV أو PDF.")
TOOL_TIPS = {
    "JRN": ("Every entry needs a debit side and a credit side that are equal. Pick a template, type the amount, press Fill, then Post entry. The ledger and statements update by themselves.",
            "لكل قيد طرفان: مدين ودائن ويجب أن يتساويا. اختر قالباً واكتب المبلغ واضغط «تعبئة» ثم «ترحيل القيد»، وتتحدّث كشوف الأستاذ والقوائم تلقائياً."),
    "JBK": ("All posted entries are listed here. Search, edit or reverse an entry, and export the book to PDF or Excel.",
            "هنا كل القيود المرحَّلة. ابحث أو عدّل أو اعكس أي قيد، وصدّر الدفتر إلى PDF أو Excel."),
    "COA": ("Your permanent list of accounts: assets, liabilities, equity, revenue and expenses. Accounts you add here appear in the journal entry screen.",
            "قائمة حساباتك الدائمة: أصول وخصوم وحقوق ملكية وإيرادات ومصروفات. الحسابات التي تضيفها هنا تظهر في شاشة قيد اليومية."),
    "LDG": ("Shows account movements and the trial balance built from your journal entries. Post some entries first.",
            "يعرض حركة الحسابات وميزان المراجعة المبنيين على قيود اليومية. رحّل بعض القيود أولاً."),
    "FS": ("The income statement and balance sheet are generated from your journal entries. Post entries first, then press Calculate.",
           "قائمة الدخل والميزانية تُبنى من قيود اليومية. رحّل القيود أولاً ثم اضغط «احسب»."),
    "INV_C": ("Add items (name, quantity, price), set the discount and VAT, and the total is also written in words. Then Save the invoice, export it as PDF / Excel, or Post entry to record the sale in your journal.",
              "أضف الأصناف (الاسم والكمية والسعر) وحدّد الخصم والضريبة، ويُكتب الإجمالي بالحروف أيضاً. ثم احفظ الفاتورة أو صدّرها PDF / Excel أو اضغط «ترحيل القيد» لتسجيل البيع في اليومية."),
    "DEBT": ("Record what customers owe you and what you owe suppliers, plus collections and payments. The balance of each party is calculated for you.",
             "سجّل ما يدين به العملاء لك وما تدين به للموردين، مع التحصيل والسداد. يُحسب رصيد كل طرف تلقائياً."),
    "BANKAK": ("Paste a bank or wallet message (Bankak, Cashi...) and press the analyse button. The app reads the amount and details with built-in rules on your phone. It never reads your messages by itself.",
               "الصق رسالة بنك أو محفظة (بنكك، كاشي...) ثم اضغط زر التحليل. يقرأ التطبيق المبلغ والتفاصيل بقواعد مدمجة داخل هاتفك، ولا يقرأ رسائلك من تلقاء نفسه."),
    "SCAN": ("Tap Capture to photograph a paper receipt. Photos stay inside the app only, so you can match them with entries later. The camera opens only when you tap.",
             "اضغط «التقاط» لتصوير إيصال ورقي. تبقى الصور داخل التطبيق فقط لتطابقها لاحقاً مع القيود. لا تُفتح الكاميرا إلا عند ضغطك."),
    "FX": ("Type the exchange rate you want and press Lock rate to keep it for that pair. Rates are typed by you; nothing is downloaded.",
           "اكتب سعر الصرف الذي تريده واضغط «تثبيت السعر» ليُحفظ لهذا الزوج. الأسعار تكتبها أنت، ولا يُنزَّل شيء من الإنترنت."),
    "TAPE": ("These are the steps you added with the TAPE key. Review them, then copy the list or export it.",
             "هذه الخطوات التي أضفتها بمفتاح TAPE. راجعها ثم انسخ القائمة أو صدّرها."),
    "WORDS": ("Type an amount to see it written in words for cheques and invoices. The words follow the app language.",
              "اكتب مبلغاً لتراه مكتوباً بالحروف للشيكات والفواتير. لغة الكتابة تتبع لغة التطبيق."),
    "IMP_EXP": ("Bring in accounts, journal entries or debts from Excel / CSV, and make a full backup of everything.",
                "استورد الحسابات أو القيود أو الديون من Excel / CSV، وخذ نسخة احتياطية كاملة."),
    "EXP_HUB": ("Your exported PDF and Excel files in one place, ready to open or print.",
                "ملفاتك المصدَّرة PDF و Excel في مكان واحد، جاهزة للفتح أو الطباعة."),
}
HELP_TOOLS = ("JRN", "JBK", "COA", "INV_C", "DEBT", "BANKAK", "SCAN", "FX", "WORDS", "TAPE", "IMP_EXP")


def _auto_label(text, fs=15, color="text", bold=False, halign=None):
    """Wrapped, auto-height label; Arabic is shaped + pre-wrapped like _text_page()."""
    lb = Label(text=_shape_multiline(text, 34) if is_ar() else text, color=col(color), font_name=_lang_font(),
               font_size=sp(fs), bold=bold, halign=halign or ("right" if rtl() else "left"),
               valign="top", size_hint_y=None)
    lb.bind(width=lambda o, w: setattr(o, "text_size", (w, None)),
            texture_size=lambda o, ts: setattr(o, "height", ts[1] + dp(4)))
    return lb


def _run_sample(app, key):
    fn = SAMPLES.get(key)
    if fn:
        fn()
        app.toast(trm("Example filled in. Nothing is saved until you confirm"))


def _add_tip(app, grid, key):
    """First time a tool is opened: a dismissible tip card at the top of its page (with an example when one exists)."""
    seen = STATE.setdefault("tips_seen", [])
    if not key or key in seen:
        return
    seen.append(key)
    Clock.schedule_once(lambda _dt: app.save(), 1.0)
    en, ar_ = TOOL_TIPS.get(key, GENERIC_TIP)
    inner = BoxLayout(orientation="vertical", size_hint_y=None, padding=dp(12), spacing=dp(8))
    inner.bind(minimum_height=inner.setter("height"))
    inner.add_widget(_auto_label(tr("Quick tip"), 12, "operator", True))
    inner.add_widget(_auto_label(ar_ if is_ar() else en, 13.5))
    card = Card()
    card.add(inner)
    row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
    btns = []
    if key in SAMPLE_KEYS:
        ex = RoundedButton("op", markup=True, text=trm("Try an example"), font_size=sp(12))
        ex.bind(on_release=lambda *_: _run_sample(app, key))
        btns.append(ex)
    hp = RoundedButton("func", markup=True, text=trm("Help"), font_size=sp(12))
    hp.bind(on_release=lambda *_: open_help(app, app.popup))
    gt = RoundedButton("func", markup=True, text=trm("Got it"), font_size=sp(12))
    gt.bind(on_release=lambda *_: grid.remove_widget(card))
    btns += [hp, gt]
    for b in (btns[::-1] if rtl() else btns):
        row.add_widget(b)
    inner.add_widget(row)
    grid.add_widget(card)


class Dots(Widget):
    """Page indicator for the welcome tour."""

    def __init__(self, n, **kw):
        super().__init__(size_hint=(None, None), **kw)
        self.n, self.i = n, 0
        self.size = (n * dp(8) + (n - 1) * dp(10), dp(8))
        self.bind(pos=self.draw, size=self.draw)

    def draw(self, *_):
        self.canvas.clear()
        with self.canvas:
            for k in range(self.n):
                Color(*col("operator" if k == self.i else "line"))
                slot = (self.n - 1 - k) if rtl() else k
                Ellipse(pos=(self.x + slot * dp(18), self.y), size=(dp(8), dp(8)))


class Welcome(ModalView):
    """Three full-screen pages shown once: the calculator, accounting, language + theme."""

    def __init__(self, app, **kw):
        super().__init__(size_hint=(1, 1), auto_dismiss=False, background="", background_color=(0, 0, 0, 0), **kw)
        self.app, self.page, self._done = app, 0, False
        self.body = BoxLayout(orientation="vertical", padding=[dp(20), dp(10), dp(20), dp(18)], spacing=dp(10))
        with self.body.canvas.before:
            self._bgc = Color(*col("background"))
            self._bg = Rectangle()
        self.body.bind(pos=self._u, size=self._u)
        self.add_widget(self.body)
        self.render()

    def _u(self, *_):
        self._bg.pos, self._bg.size = self.body.pos, self.body.size

    def go(self, delta):
        self.page = max(0, min(len(WELCOME_PAGES) - 1, self.page + delta))
        self.render()

    def finish(self, *_):
        if self._done:
            return
        self._done = True
        STATE["onboarded"] = True
        self.app.save()
        self.app._welcome = None
        self.dismiss()

    def pick_lang(self, code):
        if code == STATE["lang"]:
            return
        if code == "ar" and not AR_OK:
            return self.app.toast("No Arabic font found")
        self.app.toggle_lang()
        self.render()

    def pick_theme(self, name):
        self.app.set_theme(name)
        self.render()

    def render(self):
        ar = is_ar()
        pg = WELCOME_PAGES[self.page]
        txt = pg["ar" if ar else "en"]
        last = self.page == len(WELCOME_PAGES) - 1
        self._bgc.rgba = col("background")
        b = self.body
        b.clear_widgets()

        top = BoxLayout(size_hint_y=None, height=dp(44))
        gap = Widget()
        if last:
            top.add_widget(gap)
        else:
            skip = RoundedButton("ghost", markup=True, text=trm("Skip"), size_hint=(None, 1), width=dp(96), font_size=sp(13))
            skip.bind(on_release=self.finish)
            for w in ((skip, gap) if rtl() else (gap, skip)):
                top.add_widget(w)
        b.add_widget(top)

        sv = ScrollView(bar_width=dp(3))
        inner = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(14), padding=[0, dp(4), 0, dp(10)])
        inner.bind(minimum_height=inner.setter("height"))
        ic_row = AnchorLayout(size_hint_y=None, height=dp(80))
        ic_row.add_widget(LineIcon(pg["icon"], size=(dp(64), dp(64)), color=col("operator")))
        inner.add_widget(ic_row)
        title = _auto_label(txt["title"], 22, "text", True, "center")
        if ar:
            title.text = _shape_multiline(txt["title"], 24)
        inner.add_widget(title)
        for para in txt["body"]:
            inner.add_widget(_auto_label(para, 15, "text" if para is txt["body"][0] else "secondary"))

        if last:
            lang_row = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
            ar_name = f"[font={AR_FONT}]{_shape('العربية')}[/font]" if AR_FONT else "Arabic"
            opts = [("ar", ar_name), ("en", "English")]
            for code, label in (opts[::-1] if rtl() else opts):
                bt = RoundedButton("op" if STATE["lang"] == code else "func", markup=True, text=label, font_size=sp(15))
                bt.bind(on_release=lambda *_a, c=code: self.pick_lang(c))
                lang_row.add_widget(bt)
            inner.add_widget(lang_row)
            names = list(THEMES)
            tg = GridLayout(cols=2, size_hint_y=None, spacing=dp(10))
            tg.height = ((len(names) + 1) // 2) * dp(72) + ((len(names) + 1) // 2 - 1) * dp(10)
            for name in names:
                sw = Swatch(name, name == STATE["theme"], size_hint_y=None, height=dp(72))
                sw.bind(on_release=lambda *_a, n=name: self.pick_theme(n))
                tg.add_widget(sw)
            inner.add_widget(tg)
        sv.add_widget(inner)
        b.add_widget(sv)

        dots_row = AnchorLayout(size_hint_y=None, height=dp(20))
        dots = Dots(len(WELCOME_PAGES))
        dots.i = self.page
        dots.draw()
        dots_row.add_widget(dots)
        b.add_widget(dots_row)

        nav = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        if self.page > 0:
            bk = RoundedButton("func", markup=True, text=trm("Back"), size_hint_x=0.4, font_size=sp(15))
            bk.bind(on_release=lambda *_: self.go(-1))
        else:
            bk = Widget(size_hint_x=0.4)
        nx = RoundedButton("op", markup=True, text=trm("Start") if last else trm("Next"), size_hint_x=0.6, font_size=sp(15))
        nx.bind(on_release=(self.finish if last else (lambda *_: self.go(1))))
        for w in ((nx, bk) if rtl() else (bk, nx)):
            nav.add_widget(w)
        b.add_widget(nav)


class TermsGate(ModalView):
    """Full-screen terms the user must accept on first launch (declining closes the app)."""

    def __init__(self, app, **kw):
        super().__init__(size_hint=(1, 1), auto_dismiss=False, background="", background_color=(0, 0, 0, 0), **kw)
        self.app, self._done = app, False
        self.body = BoxLayout(orientation="vertical", padding=[dp(20), dp(10), dp(20), dp(18)], spacing=dp(10))
        with self.body.canvas.before:
            self._bgc = Color(*col("background"))
            self._bg = Rectangle()
        self.body.bind(pos=self._u, size=self._u)
        self.add_widget(self.body)
        self.render()

    def _u(self, *_):
        self._bg.pos, self._bg.size = self.body.pos, self.body.size

    def pick_lang(self, code):
        if code == STATE["lang"]:
            return
        if code == "ar" and not AR_OK:
            return self.app.toast("No Arabic font found")
        self.app.toggle_lang()
        self.render()

    def accept(self, *_):
        if self._done:
            return
        self._done = True
        STATE["terms_ok"] = True
        self.app.save()
        self.app._terms = None
        self.dismiss()
        Clock.schedule_once(lambda _dt: self.app.maybe_welcome(), 0.2)

    def decline(self, *_):
        self._done = True
        self.app.stop()

    def render(self):
        ar = is_ar()
        self._bgc.rgba = col("background")
        b = self.body
        b.clear_widgets()

        lang_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        ar_name = f"[font={AR_FONT}]{_shape('العربية')}[/font]" if AR_FONT else "Arabic"
        opts = [("ar", ar_name), ("en", "English")]
        for code, label in (opts[::-1] if rtl() else opts):
            bt = RoundedButton("op" if STATE["lang"] == code else "func", markup=True, text=label, font_size=sp(14))
            bt.bind(on_release=lambda *_a, c=code: self.pick_lang(c))
            lang_row.add_widget(bt)
        b.add_widget(lang_row)

        sv = ScrollView(bar_width=dp(3))
        inner = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12), padding=[0, dp(4), 0, dp(10)])
        inner.bind(minimum_height=inner.setter("height"))
        inner.add_widget(_auto_label("شروط الاستخدام" if ar else "Terms of use", 22, "text", True, "center"))
        for i, para in enumerate(TERMS_AR if ar else TERMS_EN):
            inner.add_widget(_auto_label(para, 15, "text" if i < 2 else "secondary"))
        inner.add_widget(_auto_label("بالضغط على «أوافق» فإنك تقبل هذه الشروط." if ar
                                     else "By tapping I agree you accept these terms.", 13, "secondary"))
        sv.add_widget(inner)
        b.add_widget(sv)

        nav = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(10))
        no = RoundedButton("func", markup=True, text=trm("Decline and exit"), size_hint_x=0.4, font_size=sp(14))
        no.bind(on_release=self.decline)
        yes = RoundedButton("op", markup=True, text=trm("I agree"), size_hint_x=0.6, font_size=sp(15))
        yes.bind(on_release=self.accept)
        for w in ((yes, no) if rtl() else (no, yes)):
            nav.add_widget(w)
        b.add_widget(nav)


def open_help(app, parent=None):
    """Help page: quick start, calculator basics, every main accounting tool with its tip and a ready example."""
    ar = is_ar()
    sv = ScrollView(bar_width=dp(3))
    grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(10), padding=[dp(14), dp(10), dp(14), dp(28)])
    grid.bind(minimum_height=grid.setter("height"))
    sv.add_widget(grid)
    pop = app.make_popup(tr("Help"), sv, (1, 1))
    _link_parent(app, pop, parent)

    def head(text):
        grid.add_widget(_auto_label(tr(text), 13, "operator", True))

    def para(en, ar_):
        grid.add_widget(_auto_label(ar_ if ar else en, 14.5))

    def btn_row(items):
        row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        for b in (items[::-1] if rtl() else items):
            row.add_widget(b)
        grid.add_widget(row)

    def mk(kind, text, cb):
        b = RoundedButton(kind, markup=True, text=trm(text), font_size=sp(12.5))
        b.bind(on_release=cb)
        return b

    head("Quick start")
    for en, ar_ in zip(HOWTO_EN[:4], HOWTO_AR[:4]):
        para(en, ar_)
    btn_row([mk("op", "Welcome tour", lambda *_: (pop.dismiss(animation=False), app.maybe_welcome(True))),
             mk("func", "Show tips again", lambda *_: (STATE.__setitem__("tips_seen", []), app.save(),
                                                       app.toast(trm("Tips will show again"))))])

    head("Accounting")
    for en, ar_ in zip(WELCOME_PAGES[1]["en"]["body"][:3], WELCOME_PAGES[1]["ar"]["body"][:3]):
        para(en, ar_)

    head("Tools and examples")

    def go(k, example=False):
        pop.dismiss(animation=False)      # so the parent-restore hook runs before the tool page opens
        open_tool(app, k)
        if example:
            _run_sample(app, k)

    for key in HELP_TOOLS:
        if key not in TOOLS:
            continue
        en, ar_ = TOOL_TIPS.get(key, GENERIC_TIP)
        card = Card()
        inner = BoxLayout(orientation="vertical", size_hint_y=None, padding=dp(12), spacing=dp(8))
        inner.bind(minimum_height=inner.setter("height"))
        inner.add_widget(_auto_label(tr(TOOLS[key][1]), 15, "text", True))
        inner.add_widget(_auto_label(ar_ if ar else en, 13, "secondary"))
        row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        bs = [mk("func", "Open", lambda *_a, k=key: go(k))]
        if key in SAMPLE_KEYS:
            bs.insert(0, mk("op", "Try an example", lambda *_a, k=key: go(k, True)))
        for b in (bs[::-1] if rtl() else bs):
            row.add_widget(b)
        inner.add_widget(row)
        card.add(inner)
        grid.add_widget(card)

    head("Data")
    for en, ar_ in zip(HOWTO_EN[5:], HOWTO_AR[5:]):
        para(en, ar_)
    btn_row([mk("func", "Privacy", lambda *_: _info_page(app, pop, "Privacy",
                                                         lambda b, s_: _text_page(b, PRIVACY_EN, PRIVACY_AR)))])
    pop.open()
    return pop


def _lang_font():
    return AR_FONT if is_ar() else DEF_FONT


def system_is_dark():
    """True / False for the OS dark-mode setting, or None when it cannot be read on this platform."""
    try:
        if platform == "android":
            from jnius import autoclass
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            return (act.getResources().getConfiguration().uiMode & 0x30) == 0x20
        if platform == "win":
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        if platform == "macosx":
            r_ = subprocess.run(["defaults", "read", "-g", "AppleInterfaceStyle"],
                                capture_output=True, text=True, timeout=2)
            return "dark" in r_.stdout.lower()
        if platform == "linux":
            r_ = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
                                capture_output=True, text=True, timeout=2)
            if r_.returncode == 0 and r_.stdout.strip():
                return "dark" in r_.stdout.lower()
    except Exception:
        pass
    return None


class Toggle(Widget):
    """Switch drawn on the canvas. Mirrors in right-to-left layouts. Taps are handled by its row."""

    def __init__(self, on=False, **kw):
        super().__init__(size_hint=(None, None), size=(dp(58), dp(40)), **kw)
        self.on = bool(on)
        with self.canvas:
            self._tc = Color(*col("number"))
            self._track = RoundedRectangle(radius=[dp(13)])
            self._lc = Color(*col("line"))
            self._ln = Line(width=dp(1))
            self._kc = Color(*col("secondary"))
            self._knob = Ellipse()
        self.bind(pos=self._lay, size=self._lay)
        self.paint()

    def _lay(self, *_):
        w, h, d = dp(46), dp(26), dp(20)
        x, y = self.center_x - w / 2, self.center_y - h / 2
        self._track.pos, self._track.size = (x, y), (w, h)
        self._ln.rounded_rectangle = (x, y, w, h, dp(13))
        right = self.on != rtl()
        self._knob.pos = (x + (w - d - dp(3) if right else dp(3)), y + (h - d) / 2)
        self._knob.size = (d, d)

    def paint(self):
        self._tc.rgba = col("operator") if self.on else col("number")
        self._lc.rgba = col("operator") if self.on else col("line")
        self._kc.rgba = col("on_operator") if self.on else col("secondary")
        self._lay()

    def on_touch_down(self, touch):
        return False

    def on_touch_up(self, touch):
        return False


class TapRow(ButtonBehavior, BoxLayout):
    """A whole settings row that can be tapped."""


class StaticKey(RoundedButton):
    """Key look-alike for the preview card: draws like a key, ignores touches."""

    def on_touch_down(self, touch):
        return False

    def on_touch_up(self, touch):
        return False


class Card(BoxLayout):
    """Grouped rows on a panel with a hairline border and hairline dividers."""

    def __init__(self, **kw):
        super().__init__(orientation="vertical", size_hint_y=None, **kw)
        self.bind(minimum_height=self.setter("height"))
        with self.canvas.before:
            Color(*col("panel"))
            self._bg = RoundedRectangle(radius=[dp(14)])
            Color(*col("line"))
            self._ln = Line(width=dp(1))
        self.bind(pos=self._u, size=self._u)

    def _u(self, *_):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rounded_rectangle = (self.x, self.y, max(self.width, 1), max(self.height, 1), dp(14))

    def add(self, w):
        if self.children:
            d = Widget(size_hint_y=None, height=dp(1))
            with d.canvas:
                Color(*col("line"))
                rr = Rectangle()
            d.bind(pos=lambda o, v, rr=rr: setattr(rr, "pos", (o.x + dp(14), o.y)),
                   size=lambda o, v, rr=rr: setattr(rr, "size", (max(o.width - dp(28), 0), dp(1))))
            self.add_widget(d)
        self.add_widget(w)


def _info_page(app, parent, title, build):
    """Open a full page on top of Settings; Back returns to Settings (and keeps app.popup right)."""
    box = BoxLayout(orientation="vertical", padding=[dp(14), dp(10), dp(14), dp(14)], spacing=dp(10))
    pop = app.make_popup(tr(title), box, (1, 1))
    _link_parent(app, pop, parent)
    build(box, pop)
    pop.open()
    return pop


def _link_parent(app, child, parent):
    if parent is None:
        return
    child.bind(on_dismiss=lambda *_: setattr(app, "popup", parent) if getattr(parent, "_is_open", False) else None)


def _text_page(box, paras_en, paras_ar):
    sv = ScrollView(bar_width=dp(3))
    col_ = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(12), padding=[0, dp(4), 0, dp(12)])
    col_.bind(minimum_height=col_.setter("height"))
    ar = is_ar()
    for t in (paras_ar if ar else paras_en):
        txt = _shape_multiline(t, 34) if ar else t
        lb = Label(text=txt, color=col("text"), font_name=_lang_font(), font_size=sp(15),
                   halign="right" if rtl() else "left", valign="top", size_hint_y=None)
        lb.bind(width=lambda o, w: setattr(o, "text_size", (w, None)),
                texture_size=lambda o, ts: setattr(o, "height", ts[1] + dp(4)))
        col_.add_widget(lb)
    sv.add_widget(col_)
    box.add_widget(sv)


def snapshot_json(app):
    d = app.snapshot()
    d["backup"] = {"app": "BayanPro", "version": APP_VERSION,
                   "created": datetime.datetime.now().isoformat(timespec="seconds")}
    return d


def write_full_backup(app, prefix="bayan_backup"):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    fn = f"{prefix}_{ts}.json"
    path = os.path.join(_export_dir(app), fn)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(snapshot_json(app), f, ensure_ascii=False, indent=1)
    return path, fn


def write_export_zip(app):
    import csv
    import io
    import zipfile
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    fn = f"bayan_export_{ts}.zip"
    path = os.path.join(_export_dir(app), fn)

    def csv_text(headers, rows):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(headers)
        w.writerows(rows)
        return "﻿" + buf.getvalue()
    jr = []
    for e in BOOKS["entries"]:
        for code, d, c in e["lines"]:
            a = acct(code)
            jr.append([e["id"], e["date"], e["desc"], code, a["name"] if a else "", d, c])
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("backup.json", json.dumps(snapshot_json(app), ensure_ascii=False, indent=1))
        z.writestr("journal.csv", csv_text(["id", "date", "description", "code", "account", "debit", "credit"], jr))
        z.writestr("accounts.csv", csv_text(["code", "name", "type"],
                                            [[a["code"], a["name"], a["type"]] for a in BOOKS["accounts"]]))
        z.writestr("debts.csv", csv_text(["date", "party", "kind", "amount", "note"],
                                         [[d.get("date", ""), d.get("party", ""), d.get("kind", ""),
                                           d.get("amount", ""), d.get("note", "")] for d in BOOKS.get("debts", [])]))
        z.writestr("invoices.csv", csv_text(["id", "date", "customer", "total"],
                                            [[i.get("id", ""), i.get("date", ""), i.get("customer", ""),
                                              i.get("total", "")] for i in BOOKS.get("invoices", [])]))
    return path, fn


def restore_full_backup(app, path):
    """Validate a backup, atomically replace saved state, then reload the app."""
    with open(path, encoding="utf-8") as f:
        d = _validated_backup(json.load(f))
    write_full_backup(app, "before_restore")
    _atomic_json_write(app.store_path, d)
    app.load()
    app.after_data_change(full=True)
    return len(BOOKS["entries"])


# ==========================================
# SECURITY: app lock (PIN + device credential), automatic backup, safe erase
# ==========================================
PIN_MIN, PIN_MAX, PIN_ITERS, AUTO_KEEP = 4, 8, 150000, 7
_SKIP_LOCK = [False]            # True while a system screen we opened (device unlock) is on top of the app


def _lock_path(app):
    return os.path.join(app.user_data_dir, "lock.json")      # kept OUT of backups on purpose


def lock_load(app):
    try:
        with open(_lock_path(app), encoding="utf-8") as f:
            d = json.load(f)
        if isinstance(d, dict) and d.get("salt") and d.get("hash"):
            return d
    except Exception:
        pass
    return {}


def lock_save(app, d):
    tmp = _lock_path(app) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(tmp, _lock_path(app))


def lock_enabled(app):
    return bool(getattr(app, "lock_cfg", None))


def lock_remove(app):
    try:
        os.remove(_lock_path(app))
    except FileNotFoundError:
        pass
    app.lock_cfg = {}


def _pin_digest(pin, salt_hex, iters):
    return hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), iters).hex()


def pin_ok_format(pin):
    return pin.isascii() and pin.isdigit() and PIN_MIN <= len(pin) <= PIN_MAX


def pin_set(app, pin):
    old = app.lock_cfg or {}
    salt = os.urandom(16).hex()
    d = {"salt": salt, "iters": PIN_ITERS, "hash": _pin_digest(pin, salt, PIN_ITERS), "len": len(pin),
         "fails": 0, "until": 0, "device": bool(old.get("device")), "grace": int(old.get("grace", 60))}
    lock_save(app, d)                       # raises if it cannot be written: nothing is locked then
    app.lock_cfg = d


def lock_update(app, **kw):
    d = dict(app.lock_cfg or {})
    d.update(kw)
    lock_save(app, d)
    app.lock_cfg = d


def pin_check(app, pin):
    """-> (ok, wait_seconds). Wrong tries are counted on disk; from the 5th in a row a growing delay applies."""
    d = dict(app.lock_cfg or {})
    now = _time.time()
    if now < d.get("until", 0):
        return False, int(d["until"] - now) + 1
    if hmac.compare_digest(_pin_digest(pin, d["salt"], d.get("iters", PIN_ITERS)), d["hash"]):
        if d.get("fails") or d.get("until"):
            d["fails"], d["until"] = 0, 0
            try:
                lock_save(app, d)
            except Exception:
                pass
            app.lock_cfg = d
        return True, 0
    d["fails"] = d.get("fails", 0) + 1
    wait = 0
    if d["fails"] >= 5:
        wait = min(900, 30 * 2 ** (d["fails"] - 5))
        d["until"] = now + wait
    try:
        lock_save(app, d)
    except Exception:
        pass
    app.lock_cfg = d
    return False, wait


def secure_window(on):
    """Android: hide the app's content in the recent-apps list and block screenshots (FLAG_SECURE)."""
    if platform != "android":
        return
    try:
        from jnius import autoclass
        from android.runnable import run_on_ui_thread

        @run_on_ui_thread
        def _apply():
            w = autoclass("org.kivy.android.PythonActivity").mActivity.getWindow()
            (w.addFlags if on else w.clearFlags)(8192)
        _apply()
    except Exception:
        pass


def device_auth(title, desc, cb):
    """Ask Android for the phone's own unlock (fingerprint / face / PIN / pattern).
    cb(True) = passed, cb(False) = cancelled or failed, cb(None) = not available on this phone."""
    if platform != "android":
        return cb(None)
    try:
        from android import activity
        from jnius import autoclass
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        km = act.getSystemService(autoclass("android.content.Context").KEYGUARD_SERVICE)
        intent = km.createConfirmDeviceCredentialIntent(title, desc) if km.isKeyguardSecure() else None
        if intent is None:
            return cb(None)
        code = 7311

        def on_result(req, res, _data):
            if req != code:
                return
            activity.unbind(on_activity_result=on_result)
            Clock.schedule_once(lambda _dt: cb(res == -1), 0)
        activity.bind(on_activity_result=on_result)
        _SKIP_LOCK[0] = True
        act.startActivityForResult(intent, code)
    except Exception:
        _SKIP_LOCK[0] = False
        cb(None)


def _auto_dir(app):
    d = os.path.join(_export_dir(app), "auto")
    os.makedirs(d, exist_ok=True)
    return d


def auto_backup(app, force=False):
    """One rotating copy per day in exports/auto (the last AUTO_KEEP are kept). Never raises.
    Skipped when there is nothing to protect, so an empty book can never push out good copies."""
    try:
        if not (STATE.get("auto_bk") or force):
            return None
        today = datetime.date.today().isoformat()
        if not force and STATE.get("last_auto") == today:
            return None
        if not any(BOOKS.get(k) for k in ("entries", "invoices", "debts", "bank_notices")):
            return None
        d = _auto_dir(app)
        path = os.path.join(d, f"autobackup_{datetime.datetime.now():%Y%m%d_%H%M%S}.json")
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(snapshot_json(app), f, ensure_ascii=False, indent=1)
        os.replace(path + ".tmp", path)
        names = sorted(n for n in os.listdir(d) if n.startswith("autobackup_") and n.endswith(".json"))
        for n in names[:-AUTO_KEEP]:
            try:
                os.remove(os.path.join(d, n))
            except OSError:
                pass
        STATE["last_auto"] = today
        app.save()
        return path
    except Exception:
        return None


def last_auto_text(app):
    try:
        names = sorted(n for n in os.listdir(_auto_dir(app)) if n.startswith("autobackup_") and n.endswith(".json"))
        if names:
            ymd, hms = names[-1][11:19], names[-1][20:26]
            return f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]} {hms[:2]}:{hms[2:4]}"
    except Exception:
        pass
    return "—"


class LockScreen(ModalView):
    """Full-screen PIN lock. Cannot be dismissed except by the right PIN (or the phone's own unlock)."""

    def __init__(self, app, **kw):
        super().__init__(size_hint=(1, 1), auto_dismiss=False, background="", background_color=(0, 0, 0, 0), **kw)
        self.app = app
        ar, lf = is_ar(), _lang_font()
        body = BoxLayout(orientation="vertical", padding=[dp(28), dp(24), dp(28), dp(24)], spacing=dp(14))
        with body.canvas.before:
            Color(*col("background"))
            self._bg = Rectangle()
        body.bind(pos=lambda o, v: setattr(self._bg, "pos", v), size=lambda o, v: setattr(self._bg, "size", v))
        self.add_widget(body)
        body.add_widget(Widget())
        body.add_widget(_label(tr("App locked"), col("text"), lf, "center", 1, True, 24))
        body.children[0].size_hint_y, body.children[0].height = None, dp(44)
        self.inp = TextInput(password=True, multiline=False, input_type="number", input_filter="int",
                             hint_text=tr("Enter your PIN"), font_name=lf, halign="center", font_size=sp(24),
                             size_hint_y=None, height=dp(58), write_tab=False)
        _style_input(self.inp)
        self.inp.halign = "center"
        self.inp.bind(on_text_validate=self.submit, text=self._typed)
        body.add_widget(self.inp)
        self.msg = _label("", col("special"), lf, "center", 1, False, 13)
        self.msg.size_hint_y, self.msg.height = None, dp(30)
        body.add_widget(self.msg)
        ok = RoundedButton("op", markup=True, text=trm("Unlock"), size_hint_y=None, height=dp(50), font_size=sp(16))
        ok.bind(on_release=self.submit)
        body.add_widget(ok)
        if platform == "android" and app.lock_cfg.get("device"):
            dv = RoundedButton("func", markup=True, text=trm("Use fingerprint / device lock"), size_hint_y=None,
                               height=dp(50), font_size=sp(14))
            dv.bind(on_release=lambda *_: self.device())
            body.add_widget(dv)
            Clock.schedule_once(lambda _dt: self.device(), 0.5)
        body.add_widget(Widget())
        Clock.schedule_once(lambda _dt: setattr(self.inp, "focus", True), 0.3)

    def _typed(self, _w, text):
        n = self.app.lock_cfg.get("len", 0)
        if n and len(text) >= n:
            self.submit()

    def say(self, text):
        self.msg.text = text

    def submit(self, *_):
        pin = self.inp.text.translate(A2E)
        if not pin:
            return
        ok, wait = pin_check(self.app, pin)
        if ok:
            return self.unlock()
        self.inp.text = ""
        buzz(0.06)
        self.say(tr("Too many attempts. Try again in {} s", wait) if wait else tr("Wrong PIN"))

    def device(self):
        def done(res):
            if res:
                self.unlock()
            elif res is None:
                self.say(tr("Device lock is not available"))
        device_auth("Bayan Pro", "بيان برو" if is_ar() else "Confirm it is you", done)

    def unlock(self):
        self.app._lock = None
        self.dismiss()


def pin_page(app, parent, mode, done=None):
    """mode: 'set' | 'change' | 'remove'. Every check happens before anything is changed."""
    ar, lf = is_ar(), _lang_font()
    halign = "right" if rtl() else "left"

    def build(box, sub):
        inputs = {}

        def field(key, label):
            lb = _label(tr(label), col("secondary"), lf, halign, 1, False, 13)
            lb.size_hint_y, lb.height = None, dp(24)
            box.add_widget(lb)
            ti = TextInput(password=True, multiline=False, input_type="number", input_filter="int",
                           size_hint_y=None, height=dp(46), write_tab=False)
            _style_input(ti)
            box.add_widget(ti)
            inputs[key] = ti

        if mode in ("change", "remove"):
            field("cur", "Current PIN")
        if mode in ("set", "change"):
            field("new", "New PIN")
            field("conf", "Confirm PIN")
            box.add_widget(_auto_label(
                "إذا نسيت الرمز فالطريقة الوحيدة للدخول هي مسح بيانات التطبيق من إعدادات أندرويد، وهذا يحذف كل شيء على هذا الهاتف. احتفظ بنسخة احتياطية خارج الهاتف."
                if ar else
                "If you forget the PIN, the only way back in is to clear the app's data in Android settings, which erases everything on this phone. Keep a backup copy outside the phone.",
                13, "secondary"))
            box.children[0].size_hint_y = None
        msg = _label("", col("special"), lf, "center", 1, False, 13)
        msg.size_hint_y, msg.height = None, dp(30)
        box.add_widget(msg)
        box.add_widget(Widget())

        def go(*_):
            t = {k: v.text.translate(A2E) for k, v in inputs.items()}
            if "cur" in t:
                ok, wait = pin_check(app, t["cur"])
                if not ok:
                    msg.text = tr("Too many attempts. Try again in {} s", wait) if wait else tr("Wrong PIN")
                    inputs["cur"].text = ""
                    return
            if mode == "remove":
                lock_remove(app)
                secure_window(False)
                app.toast(trm("App lock is off"))
                return sub.dismiss()
            if not pin_ok_format(t["new"]):
                msg.text = tr("PIN must be 4 to 8 digits")
                return
            if t["new"] != t["conf"]:
                msg.text = tr("PINs do not match")
                return
            try:
                pin_set(app, t["new"])
            except Exception:
                msg.text = tr("Could not write the file")
                return
            secure_window(True)
            app.toast(trm("PIN saved"))
            sub.dismiss()
        btn = RoundedButton("op", markup=True, text=trm("Save" if mode != "remove" else "Turn off app lock"),
                            size_hint_y=None, height=dp(50), font_size=sp(15))
        btn.bind(on_release=go)
        box.add_widget(btn)

    titles = {"set": "Set PIN", "change": "Change PIN", "remove": "Turn off app lock"}
    pg = _info_page(app, parent, titles[mode], build)
    if done:
        pg.bind(on_dismiss=lambda *_: done())
    return pg


def erase_all_data(app):
    """Safety backup first. If that copy cannot be written, NOTHING is erased."""
    try:
        write_full_backup(app, "before_erase")
    except Exception:
        return False
    BOOKS.clear()
    BOOKS.update(fresh_books())
    app.history_items, app.tape_items, app.memory = [], [], 0.0
    app.expression, app.last_result = "", False
    app.save()
    app.after_data_change()
    return True


def erase_page(app, parent, done=None):
    """Warning page: says exactly what goes, where the safety copy is, and needs a PIN (if set) + a second tap."""
    ar, lf = is_ar(), _lang_font()
    n = (len(BOOKS.get("entries", [])), len(BOOKS.get("invoices", [])), len(BOOKS.get("debts", [])),
         len(BOOKS.get("bank_notices", [])))
    en = ("This permanently erases:\n• {} journal entries\n• {} invoices\n• {} debt records\n• {} bank notices\n"
          "• history and tape\n\nA safety copy is saved first, inside the app's folder on this phone. If you lose the "
          "phone or uninstall the app, that copy goes too. Use Settings > Data > Back up everything and keep a copy "
          "somewhere else before you continue.").format(*n)
    ar_t = ("سيُحذف نهائياً:\n• {} قيد يومية\n• {} فاتورة\n• {} سجل دين\n• {} إشعار بنكي\n• السجل والشريط\n\n"
            "تُحفظ نسخة احتياطية احترازية أولاً داخل مجلد التطبيق على هذا الهاتف. وإذا فقدت الهاتف أو أزلت التطبيق "
            "فستضيع هذه النسخة أيضاً. استخدم الإعدادات > البيانات > نسخ احتياطي لكل شيء واحتفظ بنسخة في مكان آخر "
            "قبل المتابعة.").format(*n)

    def build(box, sub):
        sv = ScrollView(bar_width=dp(3))
        inner = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(10), padding=[0, dp(4), 0, dp(10)])
        inner.bind(minimum_height=inner.setter("height"))
        inner.add_widget(_auto_label(ar_t if ar else en, 15))
        sv.add_widget(inner)
        box.add_widget(sv)
        pin = None
        if lock_enabled(app):
            pin = TextInput(password=True, multiline=False, input_type="number", input_filter="int",
                            hint_text=tr("Enter your PIN to continue"), font_name=lf, size_hint_y=None,
                            height=dp(46), write_tab=False)
            _style_input(pin)
            box.add_widget(pin)
        msg = _label("", col("special"), lf, "center", 1, False, 13)
        msg.size_hint_y, msg.height = None, dp(30)
        box.add_widget(msg)
        st = {"armed": False}
        btn = RoundedButton("special", markup=True, text=trm("Erase everything"), size_hint_y=None, height=dp(50),
                            font_size=sp(15))

        def go(*_):
            if not st["armed"]:
                if pin is not None:
                    ok, wait = pin_check(app, pin.text.translate(A2E))
                    if not ok:
                        pin.text = ""
                        msg.text = tr("Too many attempts. Try again in {} s", wait) if wait else tr("Wrong PIN")
                        return
                st["armed"] = True
                btn.text = trm("Tap again to confirm")

                def back(_dt):
                    st["armed"] = False
                    btn.text = trm("Erase everything")
                Clock.schedule_once(back, 4)
                return
            if not erase_all_data(app):
                st["armed"] = False
                btn.text = trm("Erase everything")
                msg.text = tr("Nothing was erased: the safety backup could not be saved")
                return
            sub.dismiss()
            app.toast(trm("All data erased. A backup copy was saved first"))
            if done:
                done()
        btn.bind(on_release=go)
        box.add_widget(btn)
    return _info_page(app, parent, "Erase all data", build)


def fresh_books():
    return {"accounts": [{"code": c, "name": n, "type": t} for c, n, t in DEFAULT_CHART],
            "entries": [], "seq": 1, "debts": [], "debts_seq": 1, "fx_rates": {},
            "invoices": [], "inv_seq": 1, "bank_notices": [], "bn_seq": 1, "receipts": []}


# ==========================================
# APP ICON  (alternative launcher icons)
# ==========================================
# Android lets an app swap its home-screen icon only through <activity-alias> entries declared in the
# manifest.  p4a_hook.py adds them at build time (IconBlack = default, enabled; the others disabled) and
# copies the PNGs from launcher_res/.  Here we just enable one alias and disable the rest.
# Keep APP_ICONS / _ICON_ALIAS in sync with ICONS in p4a_hook.py.
APP_ICONS = [("black", "Classic black"), ("wallet", "Wallet & growth"), ("alu", "Aluminium"),
             ("crown", "Crown"), ("base", "Number bases")]
ICON_KEYS = [k for k, _n in APP_ICONS]
DEFAULT_ICON = "black"
_ICON_ALIAS = {"black": "IconBlack", "wallet": "IconWallet", "alu": "IconAlu", "crown": "IconCrown",
               "base": "IconBase"}


def icon_asset(key):
    p_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "launcher", key + ".png")
    return p_ if os.path.isfile(p_) else ""


def _android_pm():
    from jnius import autoclass
    act = autoclass("org.kivy.android.PythonActivity").mActivity
    return (act.getPackageManager(), act.getPackageName(), autoclass("android.content.ComponentName"),
            autoclass("android.content.pm.PackageManager"))


def android_icon_current():
    """Key of the launcher icon enabled right now; None when not on Android or this build has no icon aliases."""
    if platform != "android":
        return None
    try:
        pm, pkg, CN, PM = _android_pm()
        on = None
        for k in ICON_KEYS:
            st = pm.getComponentEnabledSetting(CN(pkg, "%s.%s" % (pkg, _ICON_ALIAS[k])))
            if on is None and (st == PM.COMPONENT_ENABLED_STATE_ENABLED
                               or (st == PM.COMPONENT_ENABLED_STATE_DEFAULT and k == DEFAULT_ICON)):
                on = k
        return on
    except Exception:           # alias missing (older build) or no jnius: the feature is simply unavailable
        return None


def android_icon_apply(key):
    """-> 'ok' | 'unsupported' (not Android / aliases missing in this build) | 'error'."""
    if key not in _ICON_ALIAS or android_icon_current() is None:
        return "unsupported"
    try:
        pm, pkg, CN, PM = _android_pm()
        pm.setComponentEnabledSetting(CN(pkg, "%s.%s" % (pkg, _ICON_ALIAS[key])),
                                      PM.COMPONENT_ENABLED_STATE_ENABLED, PM.DONT_KILL_APP)   # new one first
        for k in ICON_KEYS:
            if k != key:
                pm.setComponentEnabledSetting(CN(pkg, "%s.%s" % (pkg, _ICON_ALIAS[k])),
                                              PM.COMPONENT_ENABLED_STATE_DISABLED, PM.DONT_KILL_APP)
        return "ok"
    except Exception:
        return "error"


def sync_app_icon():
    """Make the phone's icon match the saved choice (after an update, restore or data clear)."""
    try:
        cur = android_icon_current()
        if cur is not None and cur != STATE.get("app_icon", DEFAULT_ICON):
            android_icon_apply(STATE["app_icon"])
    except Exception:
        pass


class IconPic(Widget):
    """A launcher icon drawn as a centred rounded square."""

    def __init__(self, key, **kw):
        super().__init__(**kw)
        tex = None
        try:
            src = icon_asset(key)
            tex = CoreImage(src).texture if src else None
        except Exception:
            tex = None
        with self.canvas:
            Color(1, 1, 1, 1) if tex else Color(*col("number"))
            self._r = RoundedRectangle(texture=tex, radius=[dp(16)]) if tex else RoundedRectangle(radius=[dp(16)])
        self.bind(pos=self._u, size=self._u)

    def _u(self, *_):
        s_ = max(min(self.width, self.height), 0)
        self._r.size = (s_, s_)
        self._r.pos = (self.x + (self.width - s_) / 2, self.y + (self.height - s_) / 2)


class IconTile(ButtonBehavior, BoxLayout):
    """Selectable tile: icon preview + caption; the active one gets an accent border."""

    def __init__(self, key, active, **kw):
        super().__init__(orientation="vertical", padding=[dp(8), dp(8), dp(8), dp(6)], spacing=dp(4), **kw)
        self.key = key
        with self.canvas.before:
            Color(*col("panel"))
            self._bg = RoundedRectangle(radius=[dp(14)])
            Color(*(col("operator") if active else col("line")))
            self._ln = Line(width=dp(2.4 if active else 1))
        self.bind(pos=self._u, size=self._u)
        self.add_widget(IconPic(key))

    def _u(self, *_):
        self._bg.pos, self._bg.size = self.pos, self.size
        self._ln.rounded_rectangle = (self.x, self.y, max(self.width, 1), max(self.height, 1), dp(14))


def open_settings(app):
    """Sectioned settings: Appearance, Language & numbers, Calculator, Accounting, Interaction, Data, About."""
    S = {"anchors": {}, "save_ev": None}
    root = BoxLayout(orientation="vertical", spacing=0)
    nav = ScrollView(size_hint_y=None, height=dp(48), do_scroll_y=False, bar_width=0)
    sv = ScrollView(bar_width=dp(3))
    root.add_widget(nav)
    root.add_widget(sv)
    grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(8), padding=[dp(14), dp(4), dp(14), dp(28)])
    grid.bind(minimum_height=grid.setter("height"))
    sv.add_widget(grid)
    pop = app.make_popup(tr("Settings"), root, (1, 1))
    pop._is_settings = True
    start = lambda: "right" if rtl() else "left"      # noqa: E731

    # ---- small builders -------------------------------------------------------------------------
    def save_soon(*_):
        if S["save_ev"]:
            S["save_ev"].cancel()
        S["save_ev"] = Clock.schedule_once(lambda dt: app.save(), 0.6)

    def line(text, color, fs, bold=False, h=None):
        lb = Label(text=text, markup=True, color=color, font_name=_lang_font(), font_size=sp(fs), bold=bold,
                   halign=start(), valign="middle", size_hint_y=None, height=h or sp(fs + 6), shorten=True,
                   shorten_from="right")
        lb.bind(size=lambda o, v: setattr(o, "text_size", v))
        return lb

    def text_col(title, sub):
        c = BoxLayout(orientation="vertical", size_hint_x=1, padding=[0, dp(2), 0, dp(2)])
        c.add_widget(Widget())
        c.add_widget(line(trm(title), col("text"), 15))
        if sub:
            c.add_widget(line(trm(sub), col("secondary"), 12))
        c.add_widget(Widget())
        return c

    def row_h(sub):
        return max(dp(54), dp(14) + sp(21) + (sp(18) if sub else 0))

    def order(*ws):
        for w in (ws[::-1] if rtl() else ws):
            yield w

    def header(key, title):
        lb = line(trm(title), col("secondary"), 12.5, True, sp(30) + dp(8))
        lb.padding = [dp(4), dp(10)]
        S["anchors"][key] = lb
        grid.add_widget(lb)

    def toggle_row(title, sub, get, setter):
        r_ = TapRow(size_hint_y=None, height=row_h(sub), padding=[dp(14), 0, dp(6), 0], spacing=dp(8))
        tg = Toggle(get())
        for w in order(text_col(title, sub), tg):
            r_.add_widget(w)

        def tap(*_):
            tg.on = not tg.on
            tg.paint()
            setter(tg.on)
        r_.bind(on_release=tap)
        return r_

    def seg_row(title, sub, options, current, setter):
        """options: (label, value[, literal_markup])"""
        head_h = dp(14) + sp(21) + (sp(18) if sub else 0)
        bar_h = dp(42)
        c = BoxLayout(orientation="vertical", size_hint_y=None, padding=[dp(14), dp(8), dp(14), dp(12)],
                      spacing=dp(8))
        c.height = dp(8) + head_h + dp(8) + bar_h + dp(12)
        tc = text_col(title, sub)
        tc.size_hint_y, tc.height = None, head_h
        c.add_widget(tc)
        bar = BoxLayout(size_hint_y=None, height=bar_h, spacing=dp(6))
        btns = []
        for opt in options:
            label, val = opt[0], opt[1]
            lit = len(opt) > 2 and opt[2]
            b_ = RoundedButton("chip_on" if val == current else "chip", markup=True, font_size=sp(13),
                               text=label if lit else trm(label))
            b_.bind(on_release=lambda _b, v=val: setter(v))
            btns.append(b_)
        for b_ in order(*btns):
            bar.add_widget(b_)
        c.add_widget(bar)
        return c

    def value_row(title, sub, control, width=dp(130)):
        r_ = BoxLayout(size_hint_y=None, height=max(row_h(sub), dp(60)), padding=[dp(14), dp(8), dp(14), dp(8)],
                       spacing=dp(10))
        control.size_hint = (None, 1)
        control.width = width
        for w in order(text_col(title, sub), control):
            r_.add_widget(w)
        return r_

    def input_row(title, text, hint, on_text):
        c = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(14) + sp(21) + dp(52),
                      padding=[dp(14), dp(8), dp(14), dp(10)], spacing=dp(6))
        c.add_widget(line(trm(title), col("text"), 15))
        ti = TextInput(text=text, multiline=False, font_name=NF, hint_text=tr(hint), size_hint_y=None, height=dp(42))
        _style_input(ti)
        ti.halign = start()
        ti.bind(text=lambda _w, v: on_text(v))
        c.add_widget(ti)
        return c

    def action_row(title, sub, tap, danger=False, value=None, confirm=False):
        b = RoundedButton("ghost", markup=True, size_hint_y=None, height=row_h(sub), font_size=sp(15))
        b.halign, b.valign = start(), "middle"
        b.bind(size=lambda o, v: setattr(o, "text_size", (v[0] - dp(28), v[1])))
        sec = hx("secondary")
        col_name = "on_special" if danger else "text"

        def paint(armed=False):
            f1, f2 = (f"[font={AR_FONT}]", "[/font]") if is_ar() else ("", "")
            t1 = trm("Tap again to confirm") if armed else trm(title)
            s1 = sub and trm(sub)
            val = f"   [color=#{sec}]{value}[/color]" if value else ""
            b.text = (f"[color=#{hx('on_special') if (danger or armed) else hx('text')}]{t1}[/color]{val}"
                      + (f"\n[size={int(sp(12))}][color=#{sec}]{s1}[/color][/size]" if s1 and not armed else ""))
            b.color = col(col_name)
        paint()

        def on_tap(*_):
            if not confirm:
                return tap()
            if getattr(b, "_armed", False):
                b._armed = False
                return tap()
            b._armed = True
            paint(True)

            def back(dt):
                b._armed = False
                paint()
            Clock.schedule_once(back, 3.5)
        b.bind(on_release=on_tap)
        return b

    def chevron_row(title, sub, tap, value=None):
        return action_row(title, sub, tap, value=value)

    def info_row(title, value):
        r_ = BoxLayout(size_hint_y=None, height=dp(52), padding=[dp(14), 0, dp(14), 0], spacing=dp(10))
        a = line(trm(title), col("text"), 15)
        a.size_hint_y = 1
        v = Label(text=value, color=col("secondary"), font_name=DEF_FONT, font_size=sp(14), halign="right" if not rtl() else "left",
                  valign="middle", size_hint_x=0.5)
        v.bind(size=lambda o, s_: setattr(o, "text_size", s_))
        for w in order(a, v):
            r_.add_widget(w)
        return r_

    # ---- apply helpers --------------------------------------------------------------------------
    def rebuild(keep_scroll=True):
        y = sv.scroll_y
        build()
        if keep_scroll:
            Clock.schedule_once(lambda dt: setattr(sv, "scroll_y", y), 0)
            Clock.schedule_once(lambda dt: setattr(sv, "scroll_y", y), 0.08)

    def retitle():
        pop.title = tr("Settings")
        pop.title_font = _lang_font()
        pop.title_align = "right" if rtl() else "left"

    def set_theme_(name):
        app.set_theme(name)
        pop.restyle()
        rebuild()

    def set_app_icon(key):
        res = android_icon_apply(key)
        if res == "error":
            return app.toast(trm("Could not change the app icon"))
        STATE["app_icon"] = key
        app.save()
        rebuild()
        app.toast(trm("App icon changed" if res == "ok" else "Icon saved. It changes the home screen on Android only"))

    def set_auto(on):
        STATE["theme_auto"] = on
        if on:
            if not app.apply_auto_theme(True):
                app.toast(trm("Could not read the system theme on this device"))
        app.save()
        pop.restyle()
        rebuild()

    def set_font(key):
        set_font_scale(key)
        app.apply_font_scale()
        app.save()
        rebuild()

    def set_lang(v):
        if v == STATE["lang"]:
            return
        if v == "ar" and not AR_OK:
            return app.toast("No Arabic font found")
        app.toggle_lang()
        retitle()
        rebuild()

    def set_digits(v):
        if v and not AR_FONT:
            return app.toast("Add an Arabic .ttf font next to the script")
        STATE["adigits"] = bool(v)
        app.relabel_keys()
        app.refresh()
        app.save()
        rebuild()

    def set_dir(v):
        STATE["dir"] = v
        app.relabel()
        retitle()
        app.save()
        rebuild()

    def set_prec(v):
        STATE["prec"] = v
        CalculatorEngine.PREC = v
        app.save()
        app.refresh()
        rebuild()

    def set_angle(v):
        if app.angle != v:
            app.angle = v
            app.style_keys()
            app.update_status()
            app.save()
        rebuild()

    def set_sep(v):
        STATE["sep"] = v
        app.refresh()
        app.save()
        rebuild()

    def set_tax(txt, toast_bad=True):
        try:
            v = float((txt or "").translate(A2E).strip())
            if not 0 <= v <= 100:
                raise ValueError
        except ValueError:
            if toast_bad:
                app.toast(trm("Invalid number"))
            return False
        STATE["tax_rate"] = v
        save_soon()
        return True

    def set_cur(sp_):
        if sp_.text in CURRENCIES:
            STATE["cur"] = sp_.text
            app.acc_cur_btn.text = sp_.text
            app.update_status()
            refresh_accounting_studio(app, rebuild=False)
            app.save()

    def set_datefmt(v):
        STATE["datefmt"] = v
        app.save()
        rebuild()

    def set_fy(sp_, names):
        if sp_.text in names:
            STATE["fy"] = names.index(sp_.text) + 1
            app.save()

    def set_company(key, v):
        STATE["company"][key] = v.strip()
        save_soon()

    def choose_logo(*_):
        def build_pick(box, sub):
            start_dir = "/storage/emulated/0" if platform == "android" and os.path.isdir("/storage/emulated/0") \
                else os.path.expanduser("~")
            fc = FileChooserListView(path=start_dir if os.path.isdir(start_dir) else os.getcwd(),
                                     filters=["*.png", "*.jpg", "*.jpeg"])
            box.add_widget(fc)

            def use(*_a):
                if not fc.selection:
                    return app.toast(trm("File not found"))
                src = fc.selection[0]
                try:
                    if os.path.getsize(src) > 3 * 1024 * 1024:
                        return app.toast(trm("Image is larger than 3 MB"))
                    import shutil
                    dst = os.path.join(app.user_data_dir, "company_logo" + os.path.splitext(src)[1].lower())
                    shutil.copyfile(src, dst)
                    STATE["company"]["logo"] = dst
                    app.save()
                    sub.dismiss()
                    rebuild()
                except Exception:
                    app.toast(trm("Invalid file"))
            row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
            ok = RoundedButton("op", markup=True, text=trm("Use this image"), font_size=sp(14))
            ok.bind(on_release=use)
            cancel = RoundedButton("special", markup=True, text=trm("Close"), font_size=sp(14))
            cancel.bind(on_release=sub.dismiss)
            for w in order(ok, cancel):
                row.add_widget(w)
            box.add_widget(row)
        _info_page(app, pop, "Company logo", build_pick)

    def clear_logo(*_):
        STATE["company"]["logo"] = ""
        app.save()
        rebuild()

    def set_motion(v):
        STATE["motion_lvl"] = v
        STATE["motion"] = v == "full"
        app.start_idle()
        app.save()
        rebuild()

    def flip(key):
        def f(on):
            STATE[key] = on
            if key == "sound" and on:
                tick()
            if key == "haptic" and on:
                buzz(0.03)
            app.save()
        return f

    def do_backup(*_):
        try:
            p, fn = write_full_backup(app)
        except Exception:
            return app.toast(trm("Could not write the file"))
        notify_exported(app, p, fn)
        _link_parent(app, app.popup, pop)

    def do_export_all(*_):
        try:
            p, fn = write_export_zip(app)
        except Exception:
            return app.toast(trm("Could not write the file"))
        notify_exported(app, p, fn)
        _link_parent(app, app.popup, pop)

    def do_restore(*_):
        def build_restore(box, sub):
            fc = FileChooserListView(path=_export_dir(app), filters=["*.json"])
            box.add_widget(fc)
            msg = _label("", col("secondary"), _lang_font(), "center", 1, False, 12)
            msg.size_hint_y, msg.height = None, dp(34)
            box.add_widget(msg)
            st = {"armed": False}
            btn = RoundedButton("op", markup=True, text=trm("Restore"), size_hint_y=None, height=dp(46), font_size=sp(14))

            def go(*_a):
                if not fc.selection:
                    return app.toast(trm("File not found"))
                if not st["armed"]:
                    st["armed"] = True
                    msg.text = trm("This replaces your current data. Tap Restore again to confirm")
                    msg.markup = True
                    return
                try:
                    n = restore_full_backup(app, fc.selection[0])
                except Exception as ex:
                    st["armed"] = False
                    msg.text = trm("Invalid backup file")
                    return app.toast(trm(str(ex)[:40] or "Invalid file"))
                sub.dismiss()
                app.toast(lab("✅", "Imported: {}", str(n)))
                retitle()
                rebuild()
            btn.bind(on_release=go)
            fc.bind(selection=lambda *_a: (st.update(armed=False), setattr(msg, "text", "")))
            box.add_widget(btn)
        _info_page(app, pop, "Restore a backup", build_restore)

    def do_clear_history(*_):
        app.history_items, app.tape_items = [], []
        app.save()
        app.toast(trm("History cleared"))

    def do_reset_settings(*_):
        keep = {"lang": STATE["lang"], "cur": STATE["cur"], "company": STATE["company"]}
        STATE.update(theme="carbon", sparkle=False, haptic=True, emoji=False, prec=12, adigits=False,
                     motion=True, tax_rate=15.0)
        STATE.update({k: v for k, v in SETTING_DEFAULTS.items() if k != "company"})
        STATE.update(keep)
        set_font_scale("normal")
        CalculatorEngine.PREC = STATE["prec"]
        app.angle = "DEG"
        app.apply_theme(True)
        app.apply_font_scale()
        app.relabel()
        app.save()
        retitle()
        pop.restyle()
        rebuild()
        app.toast(trm("Settings reset"))

    def do_erase_all(*_):
        erase_page(app, pop, rebuild)

    def set_lock(on):
        pin_page(app, pop, "set" if on else "remove", rebuild)

    def set_device(on):
        if not on:
            lock_update(app, device=False)
            return rebuild()

        def got(res):
            if res:
                lock_update(app, device=True)
            elif res is None:
                app.toast(trm("Device lock is not available"))
            rebuild()
        device_auth("Bayan Pro", "بيان برو" if is_ar() else "Confirm it is you", got)

    def set_grace(v):
        lock_update(app, grace=v)
        rebuild()

    def set_auto(on):
        STATE["auto_bk"] = on
        app.save()
        if on:
            auto_backup(app)
        rebuild()

    def contact_page(*_):
        def build_c(box, sub):
            kinds = [("bug", "Report a problem"), ("msg", "Message"), ("idea", "Feedback")]
            st = {"kind": "bug", "ver": True, "busy": False}
            note = _shape_multiline("يلزم اتصال بالإنترنت لإرسال البلاغ أو الرسالة. بقية التطبيق يعمل دون إنترنت.", 34) if is_ar() else \
                "An internet connection is needed to send a report or message. The rest of the app works offline."
            nl = Label(text=note, color=col("secondary"), font_name=_lang_font(), font_size=sp(13), size_hint_y=None,
                       height=dp(54), halign="center", valign="middle")
            nl.bind(size=lambda o, v: setattr(o, "text_size", v))
            box.add_widget(nl)
            row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
            btns = {}

            def paint():
                for k, lab in kinds:
                    btns[k].text = ("● " if st["kind"] == k else "") + trm(lab)
                vb.text = ("☑ " if st["ver"] else "☐ ") + trm("Include app version details")

            def pick(k, *_a):
                st["kind"] = k
                paint()
            for k, lab in (kinds[::-1] if rtl() else kinds):
                b_ = RoundedButton("func", markup=True, text=trm(lab), font_size=sp(13))
                b_.bind(on_release=lambda *_a, k=k: pick(k))
                btns[k] = b_
                row.add_widget(b_)
            box.add_widget(row)
            msg = TextInput(multiline=True, font_name=NF, hint_text=tr("Write your message here..."))
            box.add_widget(msg)
            vb = RoundedButton("func", markup=True, text="", size_hint_y=None, height=dp(42), font_size=sp(13))
            vb.bind(on_release=lambda *_a: (st.__setitem__("ver", not st["ver"]), paint()))
            box.add_widget(vb)
            send = RoundedButton("op", markup=True, text=trm("Send"), size_hint_y=None, height=dp(48), font_size=sp(15))

            def done(ok, why=""):
                st["busy"] = False
                send.text = trm("Send")
                if ok:
                    msg.text = ""
                    app.toast(trm("Sent. Thank you"))
                else:
                    app.toast(trm(why or "No internet connection. Connect and try again"))

            def work(payload):
                import threading
                def run():
                    try:
                        import urllib.request
                        rq = urllib.request.Request(FEEDBACK_ENDPOINT, data=json.dumps(payload).encode("utf-8"),
                                                    headers={"Content-Type": "application/json", "Accept": "application/json"})
                        with urllib.request.urlopen(rq, timeout=12) as r_:
                            ok = 200 <= r_.status < 300
                        Clock.schedule_once(lambda dt: done(ok, "" if ok else "Could not send. Try again later"))
                    except Exception:
                        Clock.schedule_once(lambda dt: done(False))
                threading.Thread(target=run, daemon=True).start()

            def do_send(*_a):
                if st["busy"]:
                    return
                text = msg.text.strip()
                if len(text) < 5:
                    return app.toast(trm("Write a longer message"))
                if not FEEDBACK_ENDPOINT:
                    return app.toast(trm("Sending is not available in this build"))
                st["busy"] = True
                send.text = trm("Sending...")
                payload = {"type": st["kind"], "message": text[:4000], "app": "Bayan Pro"}
                if st["ver"]:
                    payload["details"] = f"{APP_VERSION} | {platform} | {'ar' if is_ar() else 'en'}"
                work(payload)
            send.bind(on_release=do_send)
            box.add_widget(send)
            paint()
        _info_page(app, pop, "Send feedback", build_c)

    # ---- build ---------------------------------------------------------------------------------
    def build():
        grid.clear_widgets()
        S["anchors"] = {}
        # section chips
        nb = BoxLayout(size_hint=(None, 1), spacing=dp(6), padding=[dp(12), dp(7), dp(12), dp(7)])
        nb.bind(minimum_width=nb.setter("width"))
        chips = []
        for key, title in SET_SECTIONS:
            b = RoundedButton("chip", markup=True, size_hint_x=None, font_size=sp(13), text=trm(title))
            b.width = dp(28) + sp(8.2) * len(tr(title))
            b.bind(on_release=lambda _b, k=key: sv.scroll_to(S["anchors"][k], padding=dp(6), animate=True))
            chips.append(b)
        nav.clear_widgets()
        for b in order(*chips):
            nb.add_widget(b)
        nb.size_hint_x = None
        nav.add_widget(nb)
        Clock.schedule_once(lambda dt: setattr(nav, "scroll_x", 1 if rtl() else 0), 0)

        # 1 ── Appearance
        header("appearance", "Appearance")
        prev = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(24) + sp(34) + dp(56) + dp(20),
                         padding=dp(10), spacing=dp(8))
        with prev.canvas.before:
            Color(*col("background"))
            pbg = RoundedRectangle(radius=[dp(14)])
            Color(*col("line"))
            pln = Line(width=dp(1))
        prev.bind(pos=lambda o, v: (setattr(pbg, "pos", v), setattr(pln, "rounded_rectangle", (o.x, o.y, o.width, o.height, dp(14)))),
                  size=lambda o, v: (setattr(pbg, "size", v), setattr(pln, "rounded_rectangle", (o.x, o.y, o.width, o.height, dp(14)))))
        lcd = BoxLayout(padding=[dp(14), 0, dp(14), 0])
        with lcd.canvas.before:
            Color(*col("lcd"))
            lbg = RoundedRectangle(radius=[dp(10)])
        lcd.bind(pos=lambda o, v: setattr(lbg, "pos", v), size=lambda o, v: setattr(lbg, "size", v))
        sample = group_digits("12480.50")
        if STATE["adigits"]:
            sample = dig(sample)
        sl = Label(text=sample, color=col("lcdtext"), font_size=sp(30), halign="right" if not rtl() else "left",
                   valign="middle", font_name=(SYM_FONT or DEF_FONT) if STATE["adigits"] else DEF_FONT)
        sl.bind(size=lambda o, v: setattr(o, "text_size", v))
        lcd.add_widget(sl)
        prev.add_widget(lcd)
        keys = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        for kind, t in (("num", "7"), ("func", "8"), ("special", "C"), ("opsoft", "+"), ("op", "=")):
            keys.add_widget(StaticKey(kind, text=dig(t) if t.isdigit() else t, font_size=sp(18),
                                      font_name=(SYM_FONT or DEF_FONT) if (STATE["adigits"] and t.isdigit()) else DEF_FONT))
        prev.add_widget(keys)
        grid.add_widget(prev)

        sw_grid = GridLayout(cols=3, size_hint_y=None, spacing=dp(8))
        sw_grid.bind(minimum_height=sw_grid.setter("height"))
        for name in THEMES:
            sw = Swatch(name, name == STATE["theme"], size_hint_y=None, height=dp(78))
            sw.font_size = sp(12.5)
            sw.bind(on_release=lambda _b, n=name: set_theme_(n))
            sw_grid.add_widget(sw)
        grid.add_widget(sw_grid)

        # App icon (home-screen / launcher icon)
        ih = line(trm("App icon"), col("secondary"), 12.5, True, sp(30) + dp(8))
        ih.padding = [dp(4), dp(10)]
        grid.add_widget(ih)
        ic_grid = GridLayout(cols=3, size_hint_y=None, spacing=dp(8))
        ic_grid.bind(minimum_height=ic_grid.setter("height"))
        for key_, nm_ in APP_ICONS:
            t_ = IconTile(key_, key_ == STATE["app_icon"], size_hint_y=None, height=dp(112) + sp(16))
            cap = line(trm(nm_) + ("  \u2713" if key_ == STATE["app_icon"] else ""), col("text"), 12.5)
            cap.halign = "center"
            t_.add_widget(cap)
            t_.bind(on_release=lambda _b, k=key_: set_app_icon(k))
            ic_grid.add_widget(t_)
        grid.add_widget(ic_grid)
        note_en = "Changes the app icon on your home screen. It may take a few seconds to appear."
        note_txt = _shape_multiline(AR.get(note_en, note_en), 34) if is_ar() else note_en
        note = Label(text=note_txt, color=col("secondary"), font_name=_lang_font(), font_size=sp(12),
                     halign=start(), valign="top", size_hint_y=None)
        note.bind(width=lambda o, w: setattr(o, "text_size", (w, None)),
                  texture_size=lambda o, ts: setattr(o, "height", ts[1] + dp(6)))
        grid.add_widget(note)

        c = Card()
        c.add(toggle_row("Automatic (follow the system)", "Uses the paired light or dark theme",
                         lambda: STATE["theme_auto"], set_auto))
        c.add(seg_row("Font size", None, [("Small", "small"), ("Normal", "normal"), ("Large", "large")],
                      STATE["fs"], set_font))
        grid.add_widget(c)

        # 2 ── Language & numbers
        header("language", "Language & numbers")
        c = Card()
        ar_name = f"[font={AR_FONT}]{_shape('العربية')}[/font]" if AR_FONT else "Arabic"
        c.add(seg_row("Language", None, [(ar_name, "ar", True), ("English", "en", True)], STATE["lang"], set_lang))
        c.add(seg_row("Digits", None, [("0123  English", False, True),
                                       (f"[font={AR_FONT}]٠١٢٣  {_shape('عربية')}[/font]" if AR_FONT else "Arabic",
                                        True, True)],
                      bool(STATE["adigits"]), set_digits))
        c.add(seg_row("Interface direction", "Mirrors the header, tabs and bottom bar",
                      [("Auto", "auto"), ("Right to left", "rtl"), ("Left to right", "ltr")], STATE["dir"], set_dir))
        grid.add_widget(c)

        # 3 ── Calculator
        header("calc", "Calculator")
        c = Card()
        c.add(seg_row("Precision", "Significant digits in results",
                      [(str(p), p, True) for p in PRECS], STATE["prec"], set_prec))
        c.add(seg_row("Angle unit", None, [("Degrees", "DEG"), ("Radians", "RAD")], app.angle, set_angle))
        tax_box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(14) + sp(21) + dp(48) + dp(50),
                            padding=[dp(14), dp(8), dp(14), dp(10)], spacing=dp(8))
        tax_box.add_widget(line(trm("VAT rate %"), col("text"), 15))
        trow = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        tin = NumInput(text=f"{STATE['tax_rate']:g}", multiline=False, input_type="number", size_hint_x=0.3)
        _style_input(tin)
        tin.bind(text=lambda _w, v: set_tax(v, False))

        def tax_focus(w, f):
            if not f:
                set_tax(w.text)
        tin.bind(focus=tax_focus)
        pbtns = [tin]
        for pv in (5, 10, 15):
            pb = RoundedButton("chip", text=f"{pv}%", font_size=sp(13), size_hint_x=0.2)
            pb.bind(on_release=lambda _b, v=pv: (setattr(tin, "text", str(v))))
            pbtns.append(pb)
        for w in order(*pbtns):
            trow.add_widget(w)
        tax_box.add_widget(trow)
        c.add(tax_box)
        c.add(seg_row("Thousands separator", None,
                      [("None", "none"), (", comma", "comma"), ("Space", "space")], STATE["sep"], set_sep))
        c.add(action_row("Clear memory (M)", None, lambda: (setattr(app, "memory", 0.0), app.save(), app.refresh(),
                                                            app.toast(trm("Memory cleared")))))
        grid.add_widget(c)

        # 4 ── Accounting
        header("acct", "Accounting")
        c = Card()
        cur = Spinner(text=STATE["cur"], values=list(CURRENCIES), option_cls=ThemedOption)
        app.style_spinner(cur)
        cur.bind(text=lambda s_, v: set_cur(s_))
        c.add(value_row("Default currency", "Used in totals and exports", cur, dp(110)))
        c.add(seg_row("Date format", "Applies to lists and printed documents",
                      [("2026-12-31", "iso", True), ("31/12/2026", "dmy", True), ("12/31/2026", "mdy", True)],
                      STATE["datefmt"], set_datefmt))
        names = MONTHS_AR if is_ar() else MONTHS_EN
        shown = [_shape(n) if is_ar() else n for n in names]
        fy = Spinner(text=shown[STATE["fy"] - 1], values=shown, option_cls=ThemedOption,
                     font_name=AR_FONT if is_ar() else DEF_FONT)
        app.style_spinner(fy)
        fy.bind(text=lambda s_, v: set_fy(s_, shown))
        c.add(value_row("Fiscal year starts", "Used by the income statement", fy, dp(130)))
        grid.add_widget(c)
        header("acct2", "Company details (shown on invoices and PDFs)")
        c = Card()
        c.add(input_row("Company name", STATE["company"]["name"], "Name", lambda v: set_company("name", v)))
        c.add(input_row("Tax ID", STATE["company"]["tax_id"], "Tax / VAT number", lambda v: set_company("tax_id", v)))
        logo = STATE["company"]["logo"]
        lr = BoxLayout(size_hint_y=None, height=dp(66), padding=[dp(14), dp(8), dp(14), dp(8)], spacing=dp(8))
        lt = text_col("Logo", None)
        lt.clear_widgets()
        lt.add_widget(Widget())
        lt.add_widget(line(trm("Logo"), col("text"), 15))
        lt.add_widget(line(os.path.basename(logo) if logo else "—", col("secondary"), 12))
        lt.add_widget(Widget())
        pick = RoundedButton("func", markup=True, text=trm("Choose"), size_hint=(None, 1), width=dp(90), font_size=sp(13))
        pick.bind(on_release=choose_logo)
        parts = [lt, pick]
        if logo:
            rm_ = RoundedButton("special", markup=True, text=trm("Remove"), size_hint=(None, 1), width=dp(90),
                                font_size=sp(13))
            rm_.bind(on_release=clear_logo)
            parts.append(rm_)
        for w in order(*parts):
            lr.add_widget(w)
        c.add(lr)
        grid.add_widget(c)

        # 5 ── Interaction
        header("feel", "Interaction")
        c = Card()
        c.add(toggle_row("Haptics", "Short vibration on key press", lambda: STATE["haptic"], flip("haptic")))
        c.add(toggle_row("Sound", "Soft click on key press", lambda: STATE["sound"], flip("sound")))
        c.add(seg_row("Motion", "Reduced skips slides and wave effects",
                      [("Full", "full"), ("Reduced", "reduced"), ("Off", "off")], STATE["motion_lvl"], set_motion))
        c.add(toggle_row("Sparkles", "Only with full motion", lambda: STATE["sparkle"], flip("sparkle")))
        if EMOJI_FONT:
            c.add(toggle_row("Emoji", None, lambda: STATE["emoji"],
                             lambda on: (STATE.__setitem__("emoji", on), app.relabel(), app.save(), rebuild())))
        grid.add_widget(c)

        # 5b ── Security
        header("security", "Security")
        c = Card()
        c.add(toggle_row("App lock (PIN)", "Ask for a PIN when the app opens", lambda: lock_enabled(app), set_lock))
        if lock_enabled(app):
            c.add(action_row("Change PIN", None, lambda: pin_page(app, pop, "change", rebuild)))
            if platform == "android":
                c.add(toggle_row("Fingerprint / device lock", "Unlock with the phone's own screen lock",
                                 lambda: bool(app.lock_cfg.get("device")), set_device))
            c.add(seg_row("Lock after leaving the app", None,
                          [("Immediately", 0), ("1 min", 60), ("5 min", 300)], app.lock_cfg.get("grace", 60), set_grace))
        c.add(toggle_row("Automatic daily backup", "Keeps the last 7 copies on this phone",
                         lambda: STATE["auto_bk"], set_auto))
        c.add(info_row("Last automatic backup", last_auto_text(app)))
        grid.add_widget(c)

        # 6 ── Data
        header("data", "Data")
        c = Card()
        c.add(action_row("Back up everything", "Saves one file with settings and all your records", do_backup))
        c.add(action_row("Restore a backup", "Choose a backup file", do_restore))
        c.add(action_row("Export everything", "ZIP with the backup and CSV tables", do_export_all))
        c.add(action_row("Clear history and tape", None, do_clear_history, confirm=True))
        c.add(action_row("Reset settings", "Keeps your records, language, currency and company details",
                         do_reset_settings, confirm=True))
        c.add(action_row("Erase all data", "Journal, debts, invoices, history. A backup copy is saved first",
                         do_erase_all, danger=True))
        grid.add_widget(c)

        # 7 ── About
        header("about", "About")
        c = Card()
        c.add(info_row("Version", APP_VERSION))
        c.add(info_row("Developer", DEVELOPER_NAME))
        c.add(chevron_row("Help", None, lambda: open_help(app, pop)))
        c.add(chevron_row("Welcome tour", None, lambda: (pop.dismiss(animation=False), app.maybe_welcome(True))))
        c.add(chevron_row("Terms of use", None, lambda: _info_page(app, pop, "Terms of use",
                                                                     lambda b, s_: _text_page(b, TERMS_EN, TERMS_AR))))
        c.add(chevron_row("Privacy", None, lambda: _info_page(app, pop, "Privacy",
                                                                lambda b, s_: _text_page(b, PRIVACY_EN, PRIVACY_AR))))
        c.add(chevron_row("Send feedback", None, contact_page))
        grid.add_widget(c)

    build()
    pop.open()
    app.stagger(list(grid.children)[::-1][:8], 0.03)
    return pop


SET_AR = {
    "Send feedback": "إرسال ملاحظة أو إبلاغ",
    "Report a problem": "إبلاغ عن مشكلة",
    "Message": "رسالة",
    "Feedback": "رأي",
    "Include app version details": "إرفاق تفاصيل الإصدار",
    "Write your message here...": "اكتب رسالتك هنا...",
    "Send": "إرسال",
    "Sending...": "جارٍ الإرسال...",
    "Sent. Thank you": "تم الإرسال، شكراً لك",
    "No internet connection. Connect and try again": "لا يوجد اتصال بالإنترنت. اتصل وحاول مجدداً",
    "Could not send. Try again later": "تعذّر الإرسال. حاول لاحقاً",
    "Write a longer message": "اكتب رسالة أطول",
    "Sending is not available in this build": "الإرسال غير متاح في هذه النسخة",
    "Settings": "الإعدادات", "Appearance": "المظهر", "Language & numbers": "اللغة والأرقام",
    "Calculator": "الحاسبة", "Accounting": "المحاسبة", "Interaction": "التفاعل", "Data": "البيانات",
    "About": "حول",
    "Automatic (follow the system)": "تلقائي (حسب النظام)",
    "Uses the paired light or dark theme": "يختار الثيم الفاتح أو الداكن المقابل",
    "Could not read the system theme on this device": "تعذّر قراءة ثيم النظام على هذا الجهاز",
    "Font size": "حجم الخط", "Small": "صغير", "Normal": "عادي", "Large": "كبير",
    "Language": "اللغة", "Digits": "الأرقام", "Interface direction": "اتجاه الواجهة",
    "Mirrors the header, tabs and bottom bar": "يعكس الرأس والتبويبات والشريط السفلي",
    "Auto": "تلقائي", "Right to left": "من اليمين", "Left to right": "من اليسار",
    "Precision": "الدقة", "Significant digits in results": "عدد الخانات المعنوية في النتائج",
    "Angle unit": "وحدة الزاوية", "Degrees": "درجات", "Radians": "راديان",
    "VAT rate %": "نسبة الضريبة %", "Thousands separator": "فاصل الآلاف", "None": "بدون",
    ", comma": "، فاصلة", "Space": "مسافة", "Clear memory (M)": "مسح الذاكرة (M)",
    "Default currency": "العملة الافتراضية", "Used in totals and exports": "تُستخدم في الإجماليات والتصدير",
    "Date format": "تنسيق التاريخ", "Applies to lists and printed documents": "يُطبَّق على القوائم والمستندات المطبوعة",
    "Fiscal year starts": "بداية السنة المالية", "Used by the income statement": "تُستخدم في قائمة الدخل",
    "Company details (shown on invoices and PDFs)": "بيانات الشركة (تظهر في الفواتير وملفات PDF)",
    "Company name": "اسم الشركة", "Name": "الاسم", "Tax ID": "الرقم الضريبي", "Tax / VAT number": "الرقم الضريبي",
    "Logo": "الشعار", "Choose": "اختيار", "Remove": "إزالة", "Company logo": "شعار الشركة",
    "Use this image": "استخدام هذه الصورة", "Image is larger than 3 MB": "الصورة أكبر من 3 ميغابايت",
    "Invalid file": "ملف غير صالح", "File not found": "الملف غير موجود",
    "Haptics": "الاهتزاز", "Short vibration on key press": "اهتزاز قصير عند الضغط على المفتاح",
    "Sound": "الصوت", "Soft click on key press": "نقرة خفيفة عند الضغط على المفتاح",
    "Motion": "الحركات", "Reduced skips slides and wave effects": "«مخففة» تلغي الانزلاق والموجات",
    "Full": "كاملة", "Reduced": "مخففة", "Off": "متوقفة",
    "Sparkles": "الشرارات", "Only with full motion": "مع الحركات الكاملة فقط", "Emoji": "الإيموجي",
    "Back up everything": "نسخ احتياطي لكل شيء",
    "Saves one file with settings and all your records": "ملف واحد فيه الإعدادات وكل سجلاتك",
    "Restore a backup": "استعادة نسخة احتياطية", "Choose a backup file": "اختر ملف نسخة احتياطية",
    "Restore": "استعادة", "Invalid backup file": "ملف نسخة احتياطية غير صالح",
    "This replaces your current data. Tap Restore again to confirm": "هذا يستبدل بياناتك الحالية. اضغط استعادة مرة أخرى للتأكيد",
    "Export everything": "تصدير كل شيء", "ZIP with the backup and CSV tables": "ملف ZIP فيه النسخة وجداول CSV",
    "Could not write the file": "تعذّرت كتابة الملف",
    "Clear history and tape": "مسح السجل والشريط", "History cleared": "تم مسح السجل",
    "Tap again to confirm": "اضغط مرة أخرى للتأكيد",
    "Reset settings": "إعادة ضبط الإعدادات",
    "Keeps your records, language, currency and company details": "تبقى سجلاتك واللغة والعملة وبيانات الشركة",
    "Settings reset": "تمت إعادة الضبط",
    "Erase all data": "حذف كل البيانات",
    "Journal, debts, invoices, history. A backup copy is saved first": "اليومية والديون والفواتير والسجل. تُحفظ نسخة احتياطية أولاً",
    "All data erased. A backup copy was saved first": "حُذفت كل البيانات. حُفظت نسخة احتياطية أولاً",
    "Version": "الإصدار", "Developer": "المطوّر", "How to use": "طريقة الاستخدام", "Terms of use": "شروط الاستخدام",
    "Privacy": "الخصوصية", "Contact": "التواصل", "Copy version details": "نسخ تفاصيل الإصدار",
    "Email us": "راسلنا", "Copied": "تم النسخ",
    "Income period": "فترة الدخل", "All time": "كل الفترات", "Current fiscal year": "السنة المالية الحالية",
    "Fiscal year from": "بداية السنة المالية",
    "Invalid date": "تاريخ غير صالح",
}


UI_AR = {
    "Calculator": "الحاسبة", "Accounting": "المحاسبة", "Command palette": "لوحة الأوامر",
    "Type a command or tool...": "اكتب أمراً أو أداة...", "No matches": "لا توجد نتائج",
    "Workspace": "مساحة العمل", "Mode": "الوضع", "Tools": "الأدوات", "Themes": "الثيمات", "System": "النظام",
    "Keyboard shortcuts": "اختصارات لوحة المفاتيح", "Switch workspace": "تبديل مساحة العمل",
    "Calculator modes": "أوضاع الحاسبة", "Light / dark theme": "ثيم فاتح / داكن", "Switch language": "تبديل اللغة",
    "Calculator / Accounting": "الحاسبة / المحاسبة", "Copy result": "نسخ النتيجة",
    "Close page / back": "إغلاق الصفحة / رجوع",
    "Search tools": "البحث في الأدوات", "Equals / clear": "يساوي / مسح",
    "New journal entry": "قيد يومية جديد", "Invoice": "فاتورة", "Tape": "الشريط",
    "ACCOUNTING STUDIO": "استوديو المحاسبة", "PALETTE": "الأوامر",
    "App icon": "أيقونة التطبيق", "Classic black": "الأسود الكلاسيكي", "Wallet & growth": "المحفظة والنمو",
    "Aluminium": "الألمنيوم", "Crown": "التاج", "Number bases": "الأنظمة العددية",
    "Changes the app icon on your home screen. It may take a few seconds to appear.":
        "يغيّر أيقونة التطبيق في الشاشة الرئيسية. قد يستغرق ظهورها بضع ثوانٍ.",
    "App icon changed": "تم تغيير أيقونة التطبيق",
    "Could not change the app icon": "تعذّر تغيير أيقونة التطبيق",
    "Icon saved. It changes the home screen on Android only": "تم حفظ الاختيار. تتغير أيقونة الشاشة الرئيسية على أندرويد فقط",
    "Carbon": "كربون", "Paper": "ورق", "Night": "ليلي", "Ledger": "دفتر", "OLED": "أسود", "Steel": "فولاذ",
}


# ---------------------------------------------------------------- register the accounting mode
STATE["cur"] = "SAR"
AR.update(AR_EXTRA)
AR.update(UI_AR)
AR.update(SET_AR)
UX_AR = {
    "Help": "المساعدة", "Welcome tour": "جولة الترحيب", "Skip": "تخطي", "Next": "التالي", "Back": "رجوع",
    "I agree": "أوافق", "Decline and exit": "أرفض وأخرج",
    "Start": "ابدأ الآن", "Got it": "فهمت", "Try an example": "جرّب مثالاً", "Quick tip": "نصيحة سريعة",
    "Quick start": "بداية سريعة", "Tools and examples": "الأدوات وأمثلتها", "Show tips again": "إظهار التلميحات من جديد",
    "Tips will show again": "ستظهر التلميحات من جديد",
    "Example filled in. Nothing is saved until you confirm": "تمت تعبئة المثال. لا يُحفظ شيء حتى تؤكد",
}
SEC_AR = {
    "Security": "الأمان", "App lock (PIN)": "قفل التطبيق (رمز PIN)",
    "Ask for a PIN when the app opens": "يطلب رمزاً عند فتح التطبيق", "Change PIN": "تغيير الرمز",
    "Fingerprint / device lock": "البصمة / قفل الجهاز",
    "Unlock with the phone's own screen lock": "الفتح ببصمة الهاتف أو قفل شاشته",
    "Lock after leaving the app": "القفل بعد مغادرة التطبيق", "Immediately": "فوراً", "1 min": "دقيقة",
    "5 min": "5 دقائق", "Automatic daily backup": "نسخ احتياطي تلقائي يومي",
    "Keeps the last 7 copies on this phone": "يحتفظ بآخر 7 نسخ على هذا الهاتف",
    "Last automatic backup": "آخر نسخ تلقائي", "None yet": "لا يوجد بعد", "Set PIN": "تعيين الرمز",
    "Turn off app lock": "إيقاف قفل التطبيق", "Current PIN": "الرمز الحالي", "New PIN": "الرمز الجديد",
    "Confirm PIN": "تأكيد الرمز", "Save": "حفظ", "App locked": "التطبيق مقفل", "Enter your PIN": "أدخل الرمز",
    "Unlock": "فتح", "Use fingerprint / device lock": "استخدم البصمة / قفل الجهاز", "Wrong PIN": "الرمز غير صحيح",
    "Too many attempts. Try again in {} s": "محاولات كثيرة. حاول بعد {} ثانية",
    "PIN must be 4 to 8 digits": "يجب أن يكون الرمز من 4 إلى 8 أرقام", "PINs do not match": "الرمزان غير متطابقين",
    "PIN saved": "تم حفظ الرمز", "App lock is off": "تم إيقاف قفل التطبيق",
    "Device lock is not available": "قفل الجهاز غير متاح. فعّل قفل الشاشة من إعدادات أندرويد",
    "Erase everything": "احذف كل شيء", "Enter your PIN to continue": "أدخل الرمز للمتابعة",
    "Nothing was erased: the safety backup could not be saved": "لم يُحذف شيء: تعذّر حفظ النسخة الاحتياطية الاحترازية",
}
for _k, _v in {**UX_AR, **SEC_AR}.items():
    AR.setdefault(_k, _v)
LAYOUTS["accounting"] = ACC_LAYOUT
# ACC is now a dedicated full-screen studio toggled via switch_workspace()
MODE_NAMES["accounting"] = "ACCOUNTING"
MODE_EMOJI["accounting"] = "📒"


if __name__ == "__main__":
    CalculatorApp().run()