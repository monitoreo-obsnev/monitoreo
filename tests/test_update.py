"""The update of the installed package (monitoreo.update): one process at a time, and pip to its end."""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from monitoreo import update

SRC = str(Path(__file__).parents[1] / 'src')
NEW, OLD = 'b' * 40, 'a' * 40
posix = pytest.mark.skipif(os.name == 'nt', reason='sessions and groups of processes of macOS and Linux')


def _python(code, *args, **kwargs):
	return subprocess.Popen([sys.executable, '-c', code, *map(str, args)], stdout=subprocess.PIPE, text=True,
	                        env=dict(os.environ, PYTHONPATH=SRC), **kwargs)


def _wait(condition, seconds=20):
	end = time.monotonic() + seconds
	while not condition():
		assert time.monotonic() < end, 'it did not happen'
		time.sleep(0.02)


@pytest.fixture
def environment(monkeypatch, tmp_path):
	"""An environment in tmp_path whose installed monitoreo is OLD, and the calls to pip."""
	state = {'commit': OLD, 'calls': []}
	monkeypatch.setattr(sys, 'prefix', str(tmp_path))
	monkeypatch.setattr(update, 'local_copy', lambda: None)
	monkeypatch.setattr(update, 'latest', lambda: NEW)
	monkeypatch.setattr(update, 'missing', lambda extras='': [])
	monkeypatch.setattr(update, 'installed', lambda: ('0.3.0', state['commit'], None))
	monkeypatch.setattr(update, '_pip', lambda *args, lock=None: state['calls'].append(args))
	return state


HOLD = '''import sys, time
sys.prefix = sys.argv[1]
from monitoreo import update
with update._alone() as lock:
	print('locked' if lock else 'no lock', flush=True)
	time.sleep(60)'''


def test_one_update_at_a_time(environment, tmp_path):
	other = _python(HOLD, tmp_path)
	try:
		assert other.stdout.readline().strip() == 'locked'
		log = []
		with pytest.raises(TimeoutError, match='another process'):
			with update._alone(log.append, wait=0.5):
				pass
		assert len(log) == 1 and 'waiting' in log[0]  # said once
	finally:
		other.kill()
		other.wait()
	with update._alone(wait=5) as lock:  # a process that dies does not keep the lock
		assert lock


def test_update_of_another_process_is_not_repeated(environment, monkeypatch):
	import contextlib

	@contextlib.contextmanager
	def other_updated(log=None, wait=None):
		environment['commit'] = NEW  # while this one waited
		yield None
	monkeypatch.setattr(update, '_alone', other_updated)
	# 'updated': this process has imported modules of the version before, so it has to start again
	assert update.ensure_latest('mcp,plot', log=lambda m: None) == 'updated'
	assert environment['calls'] == []


def test_update_of_another_process_was_cut(environment, monkeypatch):
	versions = [('0.3.0', OLD, None), None, ('0.3.1', NEW, None), ('0.3.1', NEW, None)]  # None: nothing installed
	monkeypatch.setattr(update, 'installed', lambda: versions.pop(0))
	assert update.ensure_latest('mcp,plot', log=lambda m: None) == 'updated'
	assert environment['calls'] == [(update.requirement(NEW, 'mcp,plot'),)]  # once: pip has installed the new version


def test_update_too_long_of_another_process(environment, monkeypatch, tmp_path):
	monkeypatch.setattr(update, 'WAIT', 0.3)
	other, log = _python(HOLD, tmp_path), []
	try:
		other.stdout.readline()
		assert update.ensure_latest(log=log.append) == 'offline' and 'another process' in log[-1]
		assert environment['calls'] == []
	finally:
		other.kill()
		other.wait()


def test_update_without_lock(environment, monkeypatch, tmp_path):
	# an environment without permission to write, or that is not there: it updates as before
	monkeypatch.setattr(sys, 'prefix', str(tmp_path / 'none'))
	assert update.ensure_latest(log=lambda m: None) == 'updated' and len(environment['calls']) == 2


def test_pip_messages_and_error(monkeypatch, capsys):
	real = subprocess.Popen

	def pip(cmd, **kwargs):
		return real([sys.executable, '-c', 'import sys; print("a warning of pip"); sys.exit(1)'], **kwargs)
	monkeypatch.setattr(subprocess, 'Popen', pip)
	with pytest.raises(subprocess.CalledProcessError):
		update._pip('x')
	out = capsys.readouterr()
	assert out.out == '' and 'a warning of pip' in out.err  # stdout is of the MCP client


@posix
@pytest.mark.parametrize('sig', ['SIGTERM', 'SIGINT'])
def test_pip_ends_when_its_client_closes(tmp_path, sig):
	"""Claude Desktop closes the server (all its group of processes) while pip has removed the command `monitoreo` and
	has not written it yet: pip ends, and nobody else updates meanwhile."""
	command, removed, go = tmp_path / 'monitoreo', tmp_path / 'removed', tmp_path / 'go'
	command.write_text('old')
	pip = ('import sys, time\nfrom pathlib import Path\nc, r, go = map(Path, sys.argv[1:4])\nc.unlink()\nr.touch()\n'
	       'for i in range(600):\n\tif go.exists(): break\n\ttime.sleep(0.1)\n'
	       'print("a warning", flush=True)\nc.write_text("new")')
	server = _python('''import subprocess, sys
sys.prefix = sys.argv[1]
from monitoreo import update
real = subprocess.Popen
subprocess.Popen = lambda cmd, **kw: real([sys.executable, '-c', sys.argv[5], *sys.argv[2:5]], **kw)
with update._alone() as lock:
	update._pip('x', lock=lock)''', tmp_path, command, removed, go, pip, start_new_session=True, stderr=subprocess.PIPE)
	_wait(removed.exists)
	os.killpg(server.pid, getattr(signal, sig))
	server.wait()
	server.stdout.close()
	server.stderr.close()
	assert not command.exists()
	prefix, sys.prefix = sys.prefix, str(tmp_path)
	try:
		with pytest.raises(TimeoutError):
			with update._alone(lambda m: None, wait=0.2):
				pass
		go.touch()
		with update._alone(lambda m: None, wait=20):  # when pip ends
			assert command.read_text() == 'new'
	finally:
		sys.prefix = prefix
