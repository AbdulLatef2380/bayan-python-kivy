[app]

# (str) Title of your application
title = Bayan Pro

# (str) Package name
package.name = bayanpro

# (str) Package domain (needed for android/ios packaging)
package.domain = org.accounting

# (str) Source code where the main.py lives
source.dir = .

# (list) Source files to include (leave empty to include all the files)
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,otf,json

# (list) Source files/folders to exclude (relative to source.dir)
source.exclude_dirs = tests,bin,venv,.github,.git,exports,receipts,__pycache__,launcher_res,p4a-recipes
source.exclude_patterns = *.spec,*.pyc,*.pyo,*.zip,README*.md,*.txt,p4a_hook.py

# (str) Application versioning (method 1)
version = 3.9.0

# (list) Application requirements
# kivy/python3 pinned for a reproducible build.
# reportlab & openpyxl -> PDF / Excel (.xlsx) export in the Accounting Studio.
# plyer               -> haptics (vibrator) + camera (receipt scanner).
requirements = python3,kivy==2.3.0,reportlab,openpyxl,plyer

# (str) Presplash background color (hex, matches THEMES["dark"]["background"])
android.presplash_color = #101114

# (str) Icon of the application (512x512 PNG, square, safe-zone ~66%)
icon.filename = %(source.dir)s/assets/icon.png

# (str) Presplash image shown while the app boots
presplash.filename = %(source.dir)s/assets/presplash.png

# Alternative launcher icons chosen in Settings > Appearance > App icon (adds <activity-alias> entries
# and the icon files at build time; if the hook fails the APK still builds with the default icon).
p4a.hook = %(source.dir)s/p4a_hook.py

# (str) Supported orientation (landscape, sensorLandscape, portrait, all)
orientation = portrait

# Pin python-for-android to a known stable release; newer development builds
# select Python 3.14, which pyjnius 1.7.0 cannot currently build for.
p4a.branch = v2024.01.21
p4a.local_recipes = p4a-recipes

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 0

# ---------------------------------------------------------------------------
# Android specific
# ---------------------------------------------------------------------------

# (list) Permissions
# INTERNET                         -> none of the app's own features call out, kept for future sync/update checks
# VIBRATE                          -> haptics on key press (STATE["haptic"])
# CAMERA                           -> Accounting Studio -> Receipt scanner (plyer.camera)
# READ/WRITE_EXTERNAL_STORAGE      -> exports (PDF/XLSX/CSV/JSON) + saved receipt photos on API <= 28
# READ_MEDIA_IMAGES                -> same, scoped-storage equivalent required from API 33
# POST_NOTIFICATIONS               -> required from API 33 to show any future foreground/alert notification
android.permissions = INTERNET,VIBRATE,CAMERA,READ_EXTERNAL_STORAGE,READ_MEDIA_IMAGES

# (int) Target Android API, minimum API and NDK
android.api = 36
android.minapi = 21
android.ndk = 25b

# (list) Supported architectures
android.archs = arm64-v8a,armeabi-v7a

# (bool) Use AndroidX support libraries (required by recent plyer/p4a recipes targeting API 33)
android.enable_androidx = True

# Build a directly installable APK for distribution outside Google Play.
android.release_artifact = apk
android.debug_artifact = apk

# (bool) Allow backup (Android auto-backup of app data, incl. the JSON store + exports)
android.allow_backup = False

# (bool) Automatically accept Android SDK licenses on first build
android.accept_sdk_license = True

# (str) Android entry point / service, left at p4a default
#android.entrypoint = org.kivy.android.PythonActivity

# (str) Adaptive icon background (optional, used by some launchers on API 26+)
#android.adaptive_icon_background = #101114
#android.adaptive_icon_foreground = %(source.dir)s/assets/icon.png

# (bool) Copy library instead of symlinking, keep default
#android.copy_libs = 1

# (str) The Android arch to build for debug + release; leave both targets using the archs above

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1

# (str) Path to build artifacts (APK/AAB) relative to this file
# build_dir = ./.buildozer
# bin_dir = ./bin
