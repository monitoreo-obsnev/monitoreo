"""Keep the installed package at the last version of its GitHub repository (github.com/monitoreo-obsnev/monitoreo).

The tools that run from an installed copy call ensure_latest() when they start (the MCP server: `monitoreo mcp`), so
they always compute with the last version: if the installed commit is not the last one of GitHub, that version is
installed with pip in the same Python. Only a copy installed in site-packages is replaced: a clone, an editable
install (`pip install -e`, for development) or a copy inside another program (the QGIS plugin) is left as it is.

pip removes the command `monitoreo` of the environment and then writes it again. An update cut between both leaves the
environment without it, and a client that starts that command (`.../bin/monitoreo mcp`) cannot start again. So only one
process updates an environment at a time (_alone), and pip goes on to its end when the program that started it is closed
(_pip). What nothing here can avoid (a power cut) is repaired by the next start with the Python of the environment
(`python -m monitoreo.cli mcp`), which pip never removes, unless the files of the package were left halfway too: then
it has to be installed by hand (wiki, Troubleshooting).
"""

import contextlib
import errno
import importlib
import importlib.metadata
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

REPO = 'monitoreo-obsnev/monitoreo'
BRANCH = 'main'
WAIT = 300  # seconds that a process waits for the update of another one, at most


def _stderr(msg):
	print(msg, file=sys.stderr, flush=True)


def installed():
	"""(version, commit of GitHub or None, folder of an editable copy or None) of the installed package, or None."""
	try:
		dist = importlib.metadata.distribution('monitoreo')
	except importlib.metadata.PackageNotFoundError:
		return None
	try:
		url = json.loads(dist.read_text('direct_url.json') or '{}')
	except ValueError:
		url = {}
	commit = url.get('vcs_info', {}).get('commit_id')
	m = re.search(r'/archive/([0-9a-f]{40})\.zip$', url.get('url', ''))
	if m:
		commit = m.group(1)
	folder = None
	if url.get('dir_info', {}).get('editable') and url.get('url', '').startswith('file:'):
		folder = urllib.request.url2pathname(urllib.parse.urlparse(url['url']).path)
	return dist.version, commit, folder


def local_copy():
	"""Folder of the running package if it is not an installed copy (a clone, an editable install or a copy inside
	another program), else None."""
	here = os.path.dirname(os.path.abspath(__file__))
	parts = os.path.normcase(here).split(os.sep)
	return None if 'site-packages' in parts or 'dist-packages' in parts else here


def latest(timeout=15):
	"""Commit of the last version in GitHub (branch BRANCH)."""
	req = urllib.request.Request(f'https://api.github.com/repos/{REPO}/commits/{BRANCH}',
	                             headers={'Accept': 'application/vnd.github.sha', 'User-Agent': 'monitoreo'})
	with urllib.request.urlopen(req, timeout=timeout) as r:
		sha = r.read().decode().strip()
	if not re.fullmatch(r'[0-9a-f]{40}', sha):
		raise ValueError(f'unexpected answer of GitHub: {sha[:80]}')
	return sha


def requirement(commit, extras=''):
	"""pip requirement of the version COMMIT of GitHub (an archive: it does not need git)."""
	return f"monitoreo{'[' + extras + ']' if extras else ''} @ https://github.com/{REPO}/archive/{commit}.zip"


def _try_lock(f):
	"""Lock the open file F for this process: False if another one has it. The system frees it when the process ends,
	however it ends."""
	try:
		if os.name == 'nt':
			import msvcrt
			f.seek(0)
			msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
		else:
			import fcntl
			fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
	except OSError as e:
		if e.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
			return False
		raise
	return True


@contextlib.contextmanager
def _alone(log=_stderr, wait=None):
	"""Only one process at a time updates the environment (Claude Desktop starts a server for the chat and others for
	Cowork and Code; the assistant is another): the others wait here until it ends, WAIT seconds at most. Yields the
	open file of the lock, that pip keeps too (see _pip); None if the environment cannot have it (a folder without
	permission to write, a network disk without locks): then the update goes on as if it were alone. Raises
	TimeoutError if the other does not end."""
	try:
		f = open(os.path.join(sys.prefix, '.monitoreo-update.lock'), 'a+b')
	except OSError:
		yield None
		return
	with f:
		end, told = time.monotonic() + (WAIT if wait is None else wait), False
		while True:
			try:
				locked = _try_lock(f)
			except OSError:
				locked = None
			if locked is not False:
				break
			if time.monotonic() > end:
				raise TimeoutError('another process is still updating it')
			if not told:
				log('monitoreo: another process is updating it, waiting...')
				told = True
			time.sleep(0.3)
		yield f if locked else None


def _pip(*args, lock=None):
	"""pip install ARGS, to its end even if this program is closed meanwhile (the MCP client closes its server, Ctrl+C):
	on macOS and Linux it runs in a session of its own, which the signals to the group of this program do not reach,
	and with the LOCK of _alone, so that it is not freed until pip ends; on Windows, in a group of its own, which
	Ctrl+C does not reach."""
	# what pip writes goes to a file and then to stderr: the MCP server talks to its client through stdout, and a pipe
	# whose other end closes (the client, or pythonw.exe, the assistant on Windows, which has no console) would make pip
	# fail when it writes there, even its warnings
	if os.name == 'nt':
		own = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP}
	else:
		own = {'start_new_session': True, 'pass_fds': [lock.fileno()] if lock else []}
	cmd = [sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-warn-script-location', '--quiet',
	       *args]
	with tempfile.TemporaryFile() as out:
		try:
			# not subprocess.run, which kills pip if Ctrl+C stops this program
			code = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, **own).wait()
			if code:
				raise subprocess.CalledProcessError(code, cmd)
		finally:
			out.seek(0)
			text = out.read().decode(errors='replace').strip()
			if text and sys.stderr is not None:
				_stderr(text)


def missing(extras=''):
	"""The dependencies of the installed monitoreo (and of its EXTRAS, e.g. 'assistant') that are not installed: a
	version installed by a program with other extras (the MCP server, 'mcp,plot', updates the package that the
	assistant shares) lacks those of the assistant until they are installed."""
	try:
		requires = importlib.metadata.distribution('monitoreo').requires or []
	except importlib.metadata.PackageNotFoundError:
		return []
	wanted = {e.strip().lower() for e in str(extras or '').split(',') if e.strip()}
	out = []
	for req in requires:
		spec, _, marker = req.partition(';')
		extra = re.search(r'extra\s*==\s*[\'"]([^\'"]+)[\'"]', marker)
		if (extra and extra.group(1).lower() not in wanted) or (marker.strip() and not extra):
			continue
		name = re.match(r'\s*([A-Za-z0-9._-]+)', spec)
		if not name:
			continue
		try:
			importlib.metadata.distribution(name.group(1))
		except importlib.metadata.PackageNotFoundError:
			out.append(name.group(1))
	return list(dict.fromkeys(out))


def ensure_latest(extras='', log=_stderr, installing=None):
	"""Install the last version of GitHub if the installed one is another, with the dependencies of EXTRAS (e.g.
	'mcp,plot'), calling INSTALLING() before (it takes some minutes). Returns 'updated' (the new version is used by
	the modules imported from now on: restart the program), 'current', 'local' (a local copy, see local_copy, left as
	it is) or 'offline' (GitHub cannot be reached, or the update failed: the installed version goes on)."""
	inst = installed()
	local = local_copy()
	try:
		sha = latest()
	except (OSError, ValueError) as e:
		log(f"monitoreo {inst[0] if inst else ''}: GitHub cannot be reached to check the last version ({e}); "
		    'using the installed one')
		return 'offline'
	if local:
		log(f'monitoreo: local copy in {local}, not updated from GitHub ({sha[:7]})')
		return 'local'
	if inst and inst[1] == sha:
		log(f'monitoreo {inst[0]} ({sha[:7]}): the last version of GitHub')
		lacking = missing(extras)
		if lacking:  # installed by another program with other extras, or without PyPI then: those it lacks
			log(f"monitoreo: installing what it needs and is missing: {', '.join(lacking)}...")
			try:
				with _alone(log) as lock:
					_pip(requirement(sha, extras), lock=lock)
			except (OSError, subprocess.CalledProcessError) as e:
				log(f"monitoreo: cannot install {', '.join(lacking)} ({e})")
		return 'current'
	log(f'monitoreo: installing the last version of GitHub ({REPO}, {sha[:7]})...')
	if installing:
		installing()
	try:
		with _alone(log) as lock:
			importlib.invalidate_caches()
			before = installed()
			if before in (inst, None):  # None: the update of another process was cut
				# first with its dependencies: if it is cut here, the next start does not take it for the last version
				# without having them
				_pip(requirement(sha, extras), lock=lock)
				importlib.invalidate_caches()
				now = installed()
				if not (now and now[1] == sha):  # pip leaves the installed one if its version number is the same
					_pip('--force-reinstall', '--no-deps', requirement(sha), lock=lock)
			elif missing(extras):  # another process has updated it while this one waited, maybe to a later version
				_pip(requirement(before[1] or sha, extras), lock=lock)
	except (OSError, subprocess.CalledProcessError) as e:
		log(f'monitoreo: cannot install the last version of GitHub ({e}); using the installed one')
		return 'offline'
	importlib.invalidate_caches()
	log(f"monitoreo {installed()[0]} ({sha[:7]}) installed")
	return 'updated'
