"""ReportLab recipe for Android using the maintained PyPI source."""
import os
import subprocess
import sys

from pythonforandroid.recipe import CompiledComponentsPythonRecipe
from pythonforandroid.util import current_directory, touch


class ReportLabRecipe(CompiledComponentsPythonRecipe):
    version = "4.3.1"
    url = "https://files.pythonhosted.org/packages/source/r/reportlab/reportlab-{version}.tar.gz"
    depends = ["freetype"]
    call_hostpython_via_targetpython = False

    def build_arch(self, arch):
        # Host Python 3.11 no longer bundles setuptools, but ReportLab's
        # setup.py still imports it when building its Android extensions.
        host_site_packages = os.path.join(
            os.path.dirname(self.hostpython_location), "Lib", "site-packages"
        )
        os.makedirs(host_site_packages, exist_ok=True)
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

        ft = self.get_recipe("freetype", self.ctx)
        ft_dir = ft.get_build_dir(arch.arch)
        ft_lib_dir = os.environ.get("_FT_LIB_", os.path.join(ft_dir, "objs", ".libs"))
        ft_inc_dir = os.environ.get("_FT_INC_", os.path.join(ft_dir, "include"))
        with current_directory(recipe_dir):
            if os.path.isfile("setup.py"):
                with open("setup.py", "r", encoding="utf-8") as f:
                    text = f.read().replace("_FT_LIB_", ft_lib_dir).replace("_FT_INC_", ft_inc_dir)
                with open("setup.py", "w", encoding="utf-8") as f:
                    f.write(text)
        touch(os.path.join(recipe_dir, ".patched"))


recipe = ReportLabRecipe()
