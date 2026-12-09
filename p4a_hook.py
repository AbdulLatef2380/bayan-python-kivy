"""
python-for-android build hook: alternative launcher icons for Bayan Pro.

What it does (after p4a has generated the Android project and before Gradle runs):
  1. copies launcher_res/mipmap-*/ic_alias_*.png into the project's res/ folder;
  2. turns the main activity's MAIN/LAUNCHER entry into five <activity-alias> entries
     (one per icon, the black calculator enabled by default, the others disabled);
  3. the app (Settings > Appearance > App icon) switches between them with
     PackageManager.setComponentEnabledSetting().

Safety: every step is wrapped so that a failure only prints a warning and leaves the manifest
untouched -- the APK then builds exactly as before, with the single default icon.
Alias names must stay in sync with _ICON_ALIAS in main.py.
"""
import glob
import os
import re
import shutil
import traceback
from xml.dom import minidom

ICONS = [("black", "IconBlack"), ("wallet", "IconWallet"), ("alu", "IconAlu"),
         ("crown", "IconCrown"), ("base", "IconBase")]
DEFAULT_ICON = "black"
MARK = "<!-- bayan-icon-aliases -->"

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:  # pragma: no cover
    HERE = os.getcwd()


def _log(msg):
    print("[icons-hook] " + str(msg))


def _manifest_candidates(toolchain):
    """(manifest_path, res_dir) pairs, most likely first."""
    dists = []
    for getter in (lambda: toolchain._dist.dist_dir, lambda: toolchain.ctx.dist_dir):
        try:
            d = getter()
            if d:
                dists.append(d)
        except Exception:
            pass
    dists.append(os.getcwd())
    found = []
    for root in (HERE, os.getcwd()):
        found += sorted(glob.glob(os.path.join(root, ".buildozer", "android", "platform", "build-*", "dists", "*")),
                        key=os.path.getmtime, reverse=True)
    dists += found
    out, seen = [], set()
    for d in dists:
        for man, res in ((os.path.join(d, "src", "main", "AndroidManifest.xml"), os.path.join(d, "src", "main", "res")),
                         (os.path.join(d, "AndroidManifest.xml"), os.path.join(d, "res"))):
            if man not in seen and os.path.isfile(man):
                seen.add(man)
                out.append((man, res))
    return out


def _copy_resources(res_dir):
    src_root = os.path.join(HERE, "launcher_res")
    if not os.path.isdir(src_root):
        raise RuntimeError("launcher_res/ not found next to p4a_hook.py")
    n = 0
    for f in glob.glob(os.path.join(src_root, "mipmap-*", "ic_alias_*.png")):
        dst_dir = os.path.join(res_dir, os.path.basename(os.path.dirname(f)))
        os.makedirs(dst_dir, exist_ok=True)
        shutil.copy2(f, os.path.join(dst_dir, os.path.basename(f)))
        n += 1
    if n < len(ICONS):
        raise RuntimeError("only %d icon files were copied" % n)
    return n


def _package_name(toolchain, manifest):
    """Resolve the Android package from p4a Gradle metadata or older manifests."""
    for getter in (lambda: toolchain._dist.dist_dir, lambda: toolchain.ctx.dist_dir):
        try:
            dist_dir = getter()
            gradle = os.path.join(dist_dir, "build.gradle")
            if os.path.isfile(gradle):
                with open(gradle, encoding="utf-8") as f:
                    text = f.read()
                match = re.search(r"\b(?:namespace|applicationId)\s+['\"]([^'\"]+)['\"]", text)
                if match:
                    return match.group(1)
        except Exception:
            pass
    try:
        with open(manifest, encoding="utf-8") as f:
            text = f.read()
        match = re.search(r'<manifest\b[^>]*?\bpackage="([^"]+)"', text, re.S)
        if match:
            return match.group(1)
    except OSError:
        pass
    raise RuntimeError("Android package ID not found in Gradle namespace or manifest")


def _build_manifest(text, pkg=None):
    """Return the patched manifest text, or raise."""
    if MARK in text:
        return text                                   # already patched (idempotent)
    if pkg is None:
        pkg_match = re.search(r'<manifest\b[^>]*?\bpackage="([^"]+)"', text, re.S)
        if not pkg_match:
            raise RuntimeError("package ID was not supplied")
        pkg = pkg_match.group(1)

    launcher = None
    for m in re.finditer(r"<intent-filter\b[^>]*>.*?</intent-filter>", text, re.S):
        blk = m.group(0)
        if 'android.intent.action.MAIN"' in blk and 'android.intent.category.LAUNCHER"' in blk:
            launcher = m
            break
    if launcher is None:
        raise RuntimeError("MAIN/LAUNCHER intent-filter not found")

    start = text.rfind("<activity", 0, launcher.start())
    if start < 0 or "</activity>" in text[start:launcher.start()]:
        raise RuntimeError("launcher filter is not inside an <activity>")
    head = text[start:text.find(">", start)]
    name = re.search(r'android:name="([^"]+)"', head)
    if not name:
        raise RuntimeError("launcher activity has no android:name")
    target = name.group(1)

    end_app = text.rfind("</application>")
    if end_app < 0:
        raise RuntimeError("</application> not found")

    aliases = [MARK]
    for key, alias in ICONS:
        aliases.append(
            '<activity-alias android:name="%s.%s" android:targetActivity="%s" '
            'android:enabled="%s" android:exported="true" '
            'android:icon="@mipmap/ic_alias_%s" android:label="@string/app_name">'
            '<intent-filter><action android:name="android.intent.action.MAIN" />'
            '<category android:name="android.intent.category.LAUNCHER" /></intent-filter>'
            '</activity-alias>' % (pkg, alias, target, "true" if key == DEFAULT_ICON else "false", key))
    block = "\n        ".join(aliases) + "\n    "

    # insert the aliases first (later offset), then drop the original launcher filter (earlier offset)
    out = text[:end_app] + block + text[end_app:]
    out = out[:launcher.start()] + out[launcher.end():]
    minidom.parseString(out.encode("utf-8"))           # must still be well-formed XML
    return out


def _apply(toolchain):
    cands = _manifest_candidates(toolchain)
    if not cands:
        _log("AndroidManifest.xml not found - leaving the single default icon")
        return
    manifest, res_dir = cands[0]
    with open(manifest, encoding="utf-8") as f:
        original = f.read()
    patched = _build_manifest(original, _package_name(toolchain, manifest))
    n = _copy_resources(res_dir)                       # resources first: a missing icon would break aapt
    if patched != original:
        with open(manifest, "w", encoding="utf-8") as f:
            f.write(patched)
    _log("launcher aliases ready (%d icon files) in %s" % (n, manifest))


def after_apk_build(toolchain):
    try:
        _apply(toolchain)
    except Exception as exc:                            # never break the build for a cosmetic feature
        _log("skipped: %s" % exc)
        traceback.print_exc()


after_aab_build = after_apk_build
