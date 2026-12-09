"""ReportLab recipe for Android using the maintained PyPI source."""
import os
import subprocess
import sys

from pythonforandroid.recipe import CompiledComponentsPythonRecipe
from pythonforandroid.util import touch


class ReportLabRecipe(CompiledComponentsPythonRecipe):
    version = "4.3.1"
    url = "https://files.pythonhosted.org/packages/source/r/reportlab/reportlab-{version}.tar.gz"
    depends = ["freetype"]
    call_hostpython_via_targetpython = False

    def build_arch(self, arch):
        # Host Python 3.11 no longer bundles setuptools, but ReportLab's
        # setup.py still imports it when building its Android extensions.
        host_site_packages = subprocess.check_output(
            [
                self.hostpython_location,
                "-c",
                "import sysconfig; print(sysconfig.get_paths()['purelib'])",
            ],
            text=True,
        ).strip()
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-deps",
                "--target",
                host_site_packages,
                "setuptools",
            ],
            check=True,
        )
        super().build_arch(arch)

    def prebuild_arch(self, arch):
        if self.is_patched(arch):
            return

        # Run standard recipe preparation (including font cleanup), but do not
        # apply p4a's fix-setup.patch: that patch targets ReportLab from 2015.
        super().prebuild_arch(arch)
        recipe_dir = self.get_build_dir(arch.arch)
        font_dir = os.path.join(recipe_dir, "src", "reportlab", "fonts")
        if os.path.isdir(font_dir):
            for filename in os.listdir(font_dir):
                if filename.lower().startswith("darkgarden"):
                    os.remove(os.path.join(font_dir, filename))
        touch(os.path.join(recipe_dir, ".patched"))


recipe = ReportLabRecipe()
