"""Build the QGIS plugin zip: dist/monitoreo_qgis-<version>.zip, installable from QGIS (Plugins > Manage and
Install Plugins > Install from ZIP).

    python qgis/build_plugin.py

It copies the package monitoreo (src/monitoreo) into monitoreo_qgis/ext and adds earthengine-api and its
dependencies as pure Python wheels for Python 3.9 or newer (QGIS 4 has 3.12; on Windows, macOS and Linux), without
google-cloud-storage, which Earth Engine does not import. It needs pip and internet. The metadata.txt of the zip gets
the changelog of the last releases, from README.md (.github/changelog.py), which the plugin manager of QGIS shows.

The security scan of plugins.qgis.org blocks a version with any finding of Bandit or of detect-secrets (each tool is
one critical check, whatever the severity of its rules: plugins/security_scanner.py of
github.com/qgis/QGIS-Plugins-Website), and the bundled libraries have false positives (constants such as
'nextPageToken', markers of PEM keys). So the zip leaves out what the plugin never runs (tests and command lines of
the libraries, the discovery documents of googleapiclient; the command line, MCP server, updater, assistant and web
viewer of monitoreo) and has a .bandit that excludes the bundled libraries and, with detect-secrets installed, a
.secrets.baseline with their findings. With Bandit and detect-secrets installed it scans the zip as plugins.qgis.org
does and fails if the plugin or monitoreo have any finding.
"""

import argparse
import configparser
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PLUGIN = os.path.join(HERE, 'monitoreo_qgis')
EXT = os.path.join(PLUGIN, 'ext')
DIST = os.path.join(ROOT, 'dist')
PURE = ['--only-binary=:all:', '--platform', 'any', '--python-version', '3.9', '--implementation', 'py', '--abi', 'none']
DEPS = ['google-api-python-client', 'google-auth', 'google-auth-httplib2', 'httplib2', 'requests']
# never run by the plugin: Earth Engine reads its discovery document from the internet (static_discovery=False)
UNUSED = ['googleapiclient/discovery_cache/documents', 'ee/tests', 'ee/apitestcase.py', 'ee/cli', 'ee/mapclient.py',
          'certifi/tests', 'rsa/cli.py']
# modules of monitoreo for the command line, the MCP server, the assistant (its page, engine, manual and the documents
# of the user), the web viewer and the maps of notebooks (geemap), not used by the plugin. tests/test_plugin_zip.py checks that the zip leaves out every
# module the plugin never imports (documents.py has XML parsers that Bandit flags) and none that it imports: report.py
# writes the titles and facts of the README of each result (monitoreo.readme)
MONITOREO_UNUSED = ['cli.py', 'mcp_server.py', 'update.py', 'viewer', 'assistant.py', 'assistant_calls.py', 'engine.py', 'manual.py', 'ui',
                    'documents.py', 'notebook.py', 'skills.py', 'warnings_es.py', 'report_es.py', 'recipes']
OURS =re.compile(r'monitoreo_qgis/(ext/monitoreo/|[^/]+$)')  # the plugin and monitoreo, not the bundled libraries


def pip_download(args, dest):
	subprocess.run([sys.executable, '-m', 'pip', 'download', '-q', '-d', dest] + args, check=True)


def asset_id_line(root, path, line):
	"""Whether the line LINE of the file PATH (in the folder ROOT) is only the ID of a collection or image of Earth Engine
	(e.g. "users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1": {, a key of the collections of catalog.json): a false
	finding of detect-secrets (a high entropy Base64 string), which goes to the .secrets.baseline with those of the
	bundled libraries instead of stopping the build (a JSON file cannot have the comment # pragma: allowlist secret).
	The gate that matters is this build: plugins.qgis.org scans with the baseline of the zip and passes what it
	lists. An ID has at least two parts after users/ or projects/."""
	try:
		with open(os.path.join(root, path), encoding='utf-8') as f:
			text = f.read().splitlines()[line - 1]
	except (OSError, IndexError, UnicodeDecodeError):
		return False
	return bool(re.fullmatch(r'\s*"(users|projects)/[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-/]+"\s*:\s*[{\[]\s*', text))


def bandit_ini():
	"""The .bandit of the zip: Bandit skips the libraries bundled in ext (all but monitoreo). None without them (an
	empty exclude would skip everything)."""
	libs = [f'/ext/{n}/' if os.path.isdir(os.path.join(EXT, n)) else f'/ext/{n}'
	        for n in sorted(os.listdir(EXT)) if n != 'monitoreo' and not n.endswith('.dist-info')]
	return libs and ('[bandit]\n# libraries bundled by build_plugin.py (earthengine-api and its dependencies), not '
	                 'code of the plugin\nexclude = ' + ','.join(libs) + '\n') or None


def scan(out):
	"""Scan the zip OUT as plugins.qgis.org does (extracted, Bandit with its .bandit and detect-secrets from its folder)
	and add the .secrets.baseline with the findings of the bundled libraries. Fails if the plugin or monitoreo have any
	finding (all the tests of Bandit). Without Bandit or detect-secrets (pip install bandit detect-secrets) it only
	warns."""
	with tempfile.TemporaryDirectory() as tmp:
		with zipfile.ZipFile(out) as z:
			z.extractall(tmp)
		critical = []
		if shutil.which('bandit'):
			r = subprocess.run(['bandit', '-r', tmp, '-f', 'json', '--quiet'], capture_output=True, text=True)
			critical += [f"{x['filename'].replace(tmp, '')}:{x['line_number']} {x['test_id']} {x['issue_text']}"
			             for x in json.loads(r.stdout)['results']]
		else:
			print('   without Bandit: the zip is not scanned (pip install bandit)')
		if shutil.which('detect-secrets'):
			r = subprocess.run(['detect-secrets', 'scan', '--all-files', '--exclude-files', r'metadata\.txt',
			                    '--exclude-files', r'\.secrets\.baseline', '.'], cwd=tmp, capture_output=True,
			                   text=True, check=True)
			baseline = json.loads(r.stdout)
			critical += [f"{f}:{s['line_number']} {s['type']}" for f, found in baseline['results'].items()
			             if OURS.match(f) for s in found if not asset_id_line(tmp, f, s['line_number'])]
			# the baseline keeps those of the bundled libraries and the IDs of Earth Engine of ours (asset_id_line)
			baseline['results'] = {f: [s for s in found if not OURS.match(f) or asset_id_line(tmp, f, s['line_number'])]
			                       for f, found in baseline['results'].items()}
			baseline['results'] = {f: found for f, found in baseline['results'].items() if found}
			with zipfile.ZipFile(out, 'a', zipfile.ZIP_DEFLATED) as z:
				z.writestr('monitoreo_qgis/.secrets.baseline', json.dumps(baseline, indent=2) + '\n')
			ours = sum(len(found) for f, found in baseline['results'].items() if OURS.match(f))
			print(f"   .secrets.baseline: {sum(map(len, baseline['results'].values())) - ours} findings of the bundled "
			      f'libraries and {ours} IDs of Earth Engine of ours')
		else:
			print('   without detect-secrets: no .secrets.baseline (pip install detect-secrets)')
	if critical:
		sys.exit('Critical findings of the security scan of plugins.qgis.org:\n' + '\n'.join(critical))


def check_metadata(text=None):
	"""Read metadata.txt (or TEXT) as plugins.qgis.org does (ConfigParser, with its interpolation of %), or stop: it
	refuses a zip whose metadata.txt it cannot read (a % that is not %% or %(name)s, e.g. "10 %")."""
	meta = configparser.ConfigParser()
	meta.optionxform = str
	try:
		if text is None:
			meta.read(os.path.join(PLUGIN, 'metadata.txt'), encoding='utf-8')
		else:
			meta.read_string(text)
		meta.items('general')
	except configparser.Error as e:
		sys.exit(f'metadata.txt cannot be read as plugins.qgis.org reads it (write "percent" instead of %): {e}')


def metadata_with_changelog():
	"""metadata.txt with the changelog of the last releases (from README.md, with .github/changelog.py), which the
	plugin manager of QGIS and plugins.qgis.org show. It goes only into the zip: the changelog has one source."""
	sys.path.insert(0, os.path.join(ROOT, '.github'))
	import changelog
	with open(os.path.join(PLUGIN, 'metadata.txt'), encoding='utf-8') as f:
		text = f.read()
	try:
		log = changelog.qgis(changelog.readme())
	except ValueError as e:
		sys.exit(f'the changelog of README.md cannot be read: {e}')
	text = re.sub(r'^changelog=.*\n(?:[ \t]+.*\n)*', '', text, flags=re.M)
	block = 'changelog=' + '\n    '.join(log.splitlines()) + '\n'  # one value of several lines, indented
	text = re.sub(r'^(version=.*\n)', lambda m: m.group(1) + block, text, count=1, flags=re.M)
	check_metadata(text)
	return text


def main():
	parser = argparse.ArgumentParser(description='Build the zip of the QGIS plugin MonitorEO.')
	parser.add_argument('--no-ee', action='store_true', help='without earthengine-api (when QGIS already has it)')
	args = parser.parse_args()
	check_metadata()
	metadata = metadata_with_changelog()

	shutil.rmtree(EXT, ignore_errors=True)
	os.makedirs(EXT)
	shutil.copytree(os.path.join(ROOT, 'src', 'monitoreo'), os.path.join(EXT, 'monitoreo'),
	                ignore=shutil.ignore_patterns('__pycache__', '*.pyc', *MONITOREO_UNUSED))
	if not args.no_ee:
		with tempfile.TemporaryDirectory() as wheels:
			pip_download(['--no-deps', 'earthengine-api'] + PURE, wheels)
			pip_download(DEPS + PURE, wheels)
			for whl in sorted(glob.glob(os.path.join(wheels, '*.whl'))):
				with zipfile.ZipFile(whl) as z:
					z.extractall(EXT)
				print('  ', os.path.basename(whl))
		for name in UNUSED:
			path = os.path.join(EXT, name)
			if os.path.isdir(path):
				shutil.rmtree(path)
			elif os.path.exists(path):
				os.remove(path)

	meta = configparser.ConfigParser()
	meta.read(os.path.join(PLUGIN, 'metadata.txt'), encoding='utf-8')
	version = meta['general']['version']
	os.makedirs(DIST, exist_ok=True)
	out = os.path.join(DIST, f'monitoreo_qgis-{version}.zip')
	with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
		for folder, dirs, files in os.walk(PLUGIN):
			dirs[:] = [d for d in dirs if d != '__pycache__']
			for f in files:
				if f.endswith('.pyc') or f == '.DS_Store':
					continue
				path = os.path.join(folder, f)
				if path == os.path.join(PLUGIN, 'metadata.txt'):
					z.writestr(os.path.relpath(path, HERE), metadata)
				else:
					z.write(path, os.path.relpath(path, HERE))
		z.write(os.path.join(ROOT, 'LICENSE'), os.path.join(os.path.basename(PLUGIN), 'LICENSE'))
		ini = bandit_ini()
		if ini:
			z.writestr(os.path.join(os.path.basename(PLUGIN), '.bandit'), ini)
	scan(out)
	print(f'{out} ({os.path.getsize(out) / 2 ** 20:.1f} MB)')


if __name__ == '__main__':
	main()
