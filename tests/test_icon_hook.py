import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bayan_p4a_hook", ROOT / "p4a_hook.py")
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)


MANIFEST = '''<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
  <application>
    <activity android:name="org.kivy.android.PythonActivity" android:exported="true">
      <intent-filter>
        <action android:name="android.intent.action.MAIN" />
        <category android:name="android.intent.category.LAUNCHER" />
      </intent-filter>
    </activity>
  </application>
</manifest>
'''


class LauncherIconHookTests(unittest.TestCase):
    def test_package_is_resolved_from_gradle_namespace(self):
        with tempfile.TemporaryDirectory() as folder:
            gradle = Path(folder) / "build.gradle"
            gradle.write_text("android { namespace 'org.accounting.bayanpro' }", encoding="utf-8")
            manifest = Path(folder) / "AndroidManifest.xml"
            manifest.write_text(MANIFEST, encoding="utf-8")
            toolchain = SimpleNamespace(_dist=SimpleNamespace(dist_dir=folder), ctx=SimpleNamespace())
            package = HOOK._package_name(toolchain, str(manifest))
            self.assertEqual(package, "org.accounting.bayanpro")
            patched = HOOK._build_manifest(MANIFEST, package)
            self.assertEqual(patched.count("<activity-alias"), 5)
            self.assertIn('android:name="org.accounting.bayanpro.IconBlack"', patched)
            self.assertNotIn('android.intent.category.LAUNCHER', patched.split("<!-- bayan-icon-aliases -->")[0])

    def test_package_can_fall_back_to_legacy_manifest_attribute(self):
        with tempfile.TemporaryDirectory() as folder:
            manifest = Path(folder) / "AndroidManifest.xml"
            manifest.write_text(MANIFEST.replace("<manifest ", '<manifest package="com.example.app" '), encoding="utf-8")
            toolchain = SimpleNamespace(_dist=SimpleNamespace(dist_dir=folder), ctx=SimpleNamespace())
            self.assertEqual(HOOK._package_name(toolchain, str(manifest)), "com.example.app")


if __name__ == "__main__":
    unittest.main()
