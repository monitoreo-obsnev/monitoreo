"""WINDIR on Windows, set by monitoreo from SYSTEMROOT when it is missing: the MCP SDK starts the server with a few
variables, SYSTEMROOT but not WINDIR, and matplotlib reads WINDIR to find the fonts when the registry does not say where
they are, so every chart of the assistant failed with KeyError: 'WINDIR'."""

import os
import subprocess
import sys

import pytest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src')


def _run(code, platform='win32', **env):
	"""The output of CODE in another Python, with sys.platform PLATFORM while monitoreo is imported."""
	environ = {k: v for k, v in os.environ.items() if k.upper() not in ('WINDIR', 'SYSTEMROOT')}
	code = f'import os, sys; real = sys.platform; sys.platform = {platform!r}; import monitoreo; sys.platform = real; {code}'
	run = subprocess.run([sys.executable, '-c', code], env={**environ, 'PYTHONPATH': SRC, **env}, capture_output=True,
	                     text=True)
	assert run.returncode == 0, run.stderr
	return run.stdout.strip()


@pytest.mark.skipif(sys.platform == 'win32', reason='Python does not start on Windows without its SYSTEMROOT')
def test_windir_from_systemroot():
	show = "print(os.environ.get('WINDIR'))"
	assert _run(show, SYSTEMROOT=r'C:\Windows') == r'C:\Windows'
	assert _run(show, SYSTEMROOT=r'C:\Windows', WINDIR=r'D:\Win') == r'D:\Win'  # that of the user is kept
	assert _run(show) == 'None'
	assert _run(show, platform='linux', SYSTEMROOT=r'C:\Windows') == 'None'


@pytest.mark.skipif(sys.platform == 'win32', reason='Python does not start on Windows without its SYSTEMROOT')
def test_fonts_of_matplotlib_without_the_registry():
	"""The function of matplotlib that failed, with a registry without the folder of the fonts."""
	pytest.importorskip('matplotlib')
	code = '''import types
def missing(*args): raise OSError
sys.modules['winreg'] = types.SimpleNamespace(OpenKey=missing, HKEY_CURRENT_USER=0)
from matplotlib import font_manager
print(font_manager.win32FontDirectory())'''
	assert _run('pass\n' + code, SYSTEMROOT=r'C:\Windows').startswith(r'C:\Windows')
