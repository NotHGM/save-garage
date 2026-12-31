"""scripts/build_windows.bat ran PyInstaller from the system Python without installing it, so it failed on a fresh
Python. It installs PyInstaller itself, as the macOS and Linux builds do: requirements.txt goes out with the app."""
import os
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


class BuildWindowsDeps(unittest.TestCase):
    def test_installs_pyinstaller_before_running_it(self):
        src = read('scripts', 'build_windows.bat')
        venv = src.index('python -m venv .venv')
        pip = src.index(r'.venv\Scripts\python -m ensurepip')      # a venv made with uv has no pip
        install = src.index(r'.venv\Scripts\python -m pip install -q -r requirements.txt pyinstaller')
        build = src.index(r'.venv\Scripts\python -m PyInstaller')
        self.assertLess(venv, pip)
        self.assertLess(pip, install)
        self.assertLess(install, build)

    def test_pyinstaller_is_not_an_app_requirement(self):
        self.assertNotIn('pyinstaller', read('requirements.txt').lower())


if __name__ == '__main__':
    unittest.main()
