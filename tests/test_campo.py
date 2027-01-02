"""MonitorEO Campo, the field app (campo/): it computes with the core of gee/ unchanged, so its copy must be that of
gee/, the functions of the core that it calls must exist, and its workflow must build it when the core changes.
Offline, without Earth Engine, Android or Xcode."""

import filecmp
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMPO = os.path.join(ROOT, 'campo')
WWW = os.path.join(CAMPO, 'app', 'src', 'main', 'assets', 'www')

pytestmark = pytest.mark.skipif(not os.path.isdir(CAMPO), reason='no campo/')


def read(*path):
	with open(os.path.join(*path), encoding='utf-8') as f:
		return f.read()


@pytest.mark.parametrize('name', ['core.js', 'catalog.js'])
def test_the_app_has_the_core_of_gee(name):
	"""The page of the app carries gee/core.js and gee/catalog.js as they are: after changing them, run
	python campo/sync.py core (gee/build.py does it too)."""
	assert filecmp.cmp(os.path.join(ROOT, 'gee', name), os.path.join(WWW, 'lib', name), shallow=False), (
		f'campo/ has not got gee/{name}: run python campo/sync.py core')


def exported(core):
	"""The names that the object MonitorEO of core.js exports (its last return {...})."""
	body = core[core.rindex('return {'):]
	return set(re.findall(r'\b([A-Za-z_]\w*)\s*:', body))


def test_the_functions_of_the_core_that_the_app_calls_exist():
	"""A function of core.js that the app uses (mo.<name> in app.js and ai.js) cannot be renamed or removed without
	changing the app."""
	names = exported(read(ROOT, 'gee', 'core.js'))
	used = set()
	for page in ('app.js', 'ai.js'):
		used |= set(re.findall(r'\bmo\.([A-Za-z_]\w*)', read(WWW, page)))
	assert used, 'the app calls no function of the core?'
	assert not used - names, f'core.js no longer has what the field app calls: {sorted(used - names)}'


def test_build_copies_the_core_of_its_own_folder_only(tmp_path, monkeypatch):
	"""gee/build.py copies the core into the campo/ next to the gee/ it writes: run on a copy elsewhere (as
	tests/test_release_date.py does, with an older version), it leaves the app of this repository alone."""
	import importlib.util
	import shutil
	spec = importlib.util.spec_from_file_location('build_campo', os.path.join(ROOT, 'gee', 'build.py'))
	build = importlib.util.module_from_spec(spec)
	sys.path.insert(0, os.path.join(ROOT, 'src'))
	spec.loader.exec_module(build)
	gee = tmp_path / 'gee'
	lib = tmp_path / 'campo' / 'app' / 'src' / 'main' / 'assets' / 'www' / 'lib'
	gee.mkdir()
	lib.mkdir(parents=True)
	for name in ('catalog.js', 'core.js', 'ui.js'):
		shutil.copy(os.path.join(ROOT, 'gee', name), gee / name)
	(gee / 'core.js').write_text('// changed', encoding='utf-8')
	before = read(WWW, 'lib', 'core.js')
	monkeypatch.setattr(build, 'HERE', str(gee))
	build.app()
	assert (lib / 'core.js').read_text(encoding='utf-8') == '// changed'  # the campo/ next to its gee/
	assert read(WWW, 'lib', 'core.js') == before  # not that of this repository


def test_sync_check_says_whether_the_core_is_there():
	out = subprocess.run([sys.executable, os.path.join(CAMPO, 'sync.py'), 'check'], capture_output=True, text=True)
	assert out.returncode == 0, out.stdout + out.stderr


def test_it_is_developed_here():
	"""Since 2026-12-03 the app is developed in campo/, like the other tools: nothing goes back to its old repository
	(sync.py has no push), and its README says so."""
	out = subprocess.run([sys.executable, os.path.join(CAMPO, 'sync.py'), 'push'], capture_output=True, text=True)
	assert out.returncode != 0 and "invalid choice: 'push'" in out.stderr
	assert 'Se desarrolla en el repositorio [monitoreo]' in read(CAMPO, 'README.md')
	assert 'kampax/monitoreo-campo' not in read(ROOT, '.claude', 'skills', 'monitoreo-change', 'SKILL.md')


# noted and warningsOf of app.js, as they are, with the core of gee/: the warnings of an analysis are those of its own
# spec (the notes of the core are new for each one), and a card shows each warning once
WARNINGS = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(input.lib, f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
vm.runInThisContext(input.functions);
function ref(index, sensor) { return mo.variables().filter(function (e) { return e.index === index && e.sensor === sensor; })[0].ref; }
function warnings(index, sensor, period) {
	return noted(function () { return mo.spec({ref: ref(index, sensor), period: period, metric: 'mean'}); }).warnings;
}
var out = {};
out.across = warnings('NDSI', 'Landsat', ['2008-01-01', '2018-12-31']);
out.after = warnings('NDSI', 'Landsat', ['2015-01-01', '2018-12-31']);  // right after the one across 2013
out.harmonized = warnings('NDVI', 'Landsat', ['2008-01-01', '2018-12-31']);
out.before = warnings('NDVI', 'Sentinel-2', ['2015-01-01', '2018-12-31']);
out.card = warningsOf({kind: 'ficha', items: [{warnings: out.across}, {}, {warnings: out.across.concat(out.before)}]});
out.old = warningsOf({kind: 'value'});
out.ordered = mo.inOrder(['the days', mo.ofKind('the place', 'ValidArea'), mo.ofKind('the test', 'Autocorrelation')]);
process.stdout.write(JSON.stringify(out));
"""


def app_function(app, name):
	"""The source of the function NAME of app.js (at the indentation of its other functions)."""
	found = re.search(r'\n  function ' + name + r'\(.*?\n  \}\n', app, re.S)
	assert found, f'app.js has no function {name}'
	return found.group(0)


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_results_keep_and_show_their_warnings():
	"""Each result keeps the warnings of the core for its own analysis (days of the period without data, Landsat not
	harmonized from TM/ETM+ and OLI), its card shows them and its assistant gets them."""
	app = read(WWW, 'app.js')
	functions = app_function(app, 'noted') + app_function(app, 'warningsOf')
	run = subprocess.run(['node', '-e', WARNINGS], input=json.dumps({'lib': os.path.join(ROOT, 'gee'), 'functions': functions}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert len(out['across']) == 1 and out['across'][0].startswith('NDSI (Landsat) is not harmonized')
	assert out['after'] == [] and out['harmonized'] == []
	assert len(out['before']) == 1 and 'start on 2017-03-28' in out['before'][0]
	assert out['card'] == out['across'] + out['before'] and out['old'] == []
	# every spec of the app is made with new notes, and every result keeps its warnings
	assert app.count('mo.spec(') == app.count('noted(function () { return mo.spec(')
	# value and layer (with those of the whole period), series and trend (the quick card, of each variable)
	assert app.count('warnings: mo.inOrder(c.warnings.concat(') == 1 and app.count('warnings: mo.inOrder(c.whole.concat(c.warnings)') == 2
	assert 'warnings: mo.inOrder(depend.concat(c.warnings, ' in app
	assert out['ordered'] == ['the test', 'the place', 'the days']
	assert "warningsOf(r).map(function (w) { return '<div class=\"warn\">" in app
	ai = read(WWW, 'ai.js')
	assert 'o.avisos = r.warnings' in ai and 'avisos: x.warnings' in ai



def test_the_iphone_app_launches_with_a_scene():
	"""Apps built with the iOS 27 SDK launch only with the UIScene life cycle: the window of the page is made by the
	SceneDelegate that Info.plist names, not by the AppDelegate (built without it, the app closed at once)."""
	import plistlib
	with open(os.path.join(CAMPO, 'ios', 'Info.plist'), 'rb') as f:
		info = plistlib.load(f)
	manifest = info['UIApplicationSceneManifest']
	assert manifest['UIApplicationSupportsMultipleScenes'] is False
	(scene,) = manifest['UISceneConfigurations']['UIWindowSceneSessionRoleApplication']
	assert scene['UISceneDelegateClassName'] == '$(PRODUCT_MODULE_NAME).SceneDelegate'
	swift = read(CAMPO, 'ios', 'Campo', 'AppDelegate.swift')
	assert re.search(r'class SceneDelegate: UIResponder, UIWindowSceneDelegate', swift)
	assert 'UIWindow(windowScene: scene)' in swift and 'rootViewController = WebViewController()' in swift
	assert 'UIWindow(frame:' not in swift


def test_the_fields_neither_zoom_nor_overlap_on_the_iphone():
	"""iOS zooms in on a field under 16 px when it gets focus (and stays zoomed), and draws its date fields wider than half
	the screen whatever their width: on iOS the fields are 16 px and the date fields have no native look (they take the
	width of their column, and the height of the other fields even when empty)."""
	css = read(WWW, 'style.css')
	ios = re.search(r'@supports \(-webkit-touch-callout: none\) \{(.*?)\n\}', css, re.S)
	assert ios and re.search(r'input:not\(\[type="checkbox"\]\):not\(\[type="radio"\]\):not\(\[type="range"\]\), select, '
	                         r'textarea, \.ask-bar textarea \{\s*font-size: 16px; \}', ios.group(1))
	date = re.search(r'input\[type="date"\] \{([^}]*)\}', ios.group(1))
	assert date and re.search(r'(?<!-webkit-)appearance: none', date.group(1)) and '-webkit-appearance: none' in date.group(1)
	assert 'min-height: calc(1.4em + 18px)' in date.group(1)
	# 1.4em is the line of the page: if its line-height changes, the date fields' min-height has to follow it
	assert re.search(r'html, body \{[^}]*font: 15px/1\.4 ', css)
	assert re.search(r'\.grid2 \{[^}]*grid-template-columns: repeat\(2, minmax\(0, 1fr\)\)', css)
	assert '.grid2 input, .grid2 select { min-width: 0; }' in css

def test_the_workflow_builds_it_when_the_core_changes():
	text = read(ROOT, '.github', 'workflows', 'campo.yml')
	for path in ("'campo/**'", "'gee/core.js'", "'gee/catalog.js'"):
		assert path in text
	assert 'campo/sync.py core' in text
	assert 'assembleRelease' in text and 'xcodebuild' in text


def step(workflow, name):
	"""The script of a step of a workflow, without a YAML parser: its lines after `run: |`."""
	text = read(ROOT, '.github', 'workflows', workflow)
	block = text.split(f'- name: {name}\n', 1)[1].split('        run: |\n', 1)[1]
	lines = []
	for line in block.split('\n'):
		if line and not line.startswith(' ' * 10):
			break
		lines.append(line[10:])
	return '\n'.join(lines)


bash = pytest.mark.skipif(sys.platform == 'win32' or not shutil.which('bash'), reason='no bash')


@bash
@pytest.mark.parametrize('changed, event, tag, build', [
	('campo/ios/a.swift', 'push', '', 'true'), ('gee/core.js', 'push', '', 'false'), ('gee/core.js', 'push', 'v1', 'true'),
	('gee/core.js', 'workflow_dispatch', '', 'true'), (None, 'push', '', 'true')])
def test_the_ipa_is_built_only_when_needed(tmp_path, changed, event, tag, build):
	"""On main, only when campo/ios/ changed; always for a tag, by hand and without a previous commit (changed=None)."""
	def git(*args):
		return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c', 'commit.gpgsign=false', *args],
		                      cwd=tmp_path, check=True, capture_output=True, text=True).stdout.strip()
	git('init', '-q')
	git('commit', '-q', '--allow-empty', '-m', 'a')
	before = git('rev-parse', 'HEAD') if changed else '0' * 40
	path = tmp_path / (changed or 'gee/core.js')
	path.parent.mkdir(parents=True)
	path.write_text('x')
	git('add', '.')
	git('commit', '-q', '-m', 'b')
	env = dict(os.environ, EVENT=event, BEFORE=before, TAG=tag, GITHUB_SHA=git('rev-parse', 'HEAD'),
	           GITHUB_OUTPUT=str(tmp_path / 'out'))
	subprocess.run(['bash', '-e', '-c', step('campo.yml', 'Does the iPhone app need a build?')], cwd=tmp_path, env=env,
	               check=True, capture_output=True)
	assert (tmp_path / 'out').read_text() == f'ios={build}\n'


@bash
@pytest.mark.parametrize('runs, no_mac, again', [
	(['7 queued none 1 v1.0', '7 completed failure 1 v1.0', '7 queued none 2 v1.0', '7 completed failure 2 v1.0',
	  '7 completed success 3 v1.0'], 1, 2),        # no Mac twice, then the build
	(['error', '7 completed failure 1 v1.0', '7 completed success 2 v1.0'], 1, 1),  # GitHub does not answer once
	(['7 completed failure 1 v1.0'], 0, 0),       # the build had a Mac: an error of the code
	(['7 completed cancelled 1 v1.0'], 1, 0),     # cancelled by someone
	(['7 completed failure 24 v1.0'], 1, 0),      # the last attempt
	([''], 0, 0)])
def test_the_ipa_is_tried_again_only_without_a_mac(tmp_path, runs, no_mac, again):
	"""gh answers one state of the run of the last tag in each check; every state is asked for, and no more."""
	gh, states, done = tmp_path / 'gh', tmp_path / 'states', tmp_path / 'done'
	states.write_text('\n'.join(runs) + '\n')
	done.write_text('')
	gh.write_text('#!/bin/bash\ncase "$*" in\n  *runs/7/rerun-failed-jobs*) echo x >> "$DONE" ;;\n'
	              f'  *runs/7/jobs*) echo {no_mac} ;;\n'
	              '  *campo.yml/runs*) s=$(head -n 1 "$STATES"); tail -n +2 "$STATES" > "$STATES.n"; mv "$STATES.n" "$STATES"\n'
	              '    [ "$s" != error ] || exit 1; echo "$s" ;;\n  *) exit 1 ;;\nesac\n')
	gh.chmod(0o755)
	env = dict(os.environ, PATH=f'{tmp_path}{os.pathsep}{os.environ["PATH"]}', DONE=str(done), STATES=str(states),
	           ACTIONS='a', MAX_ATTEMPTS='24', CHECKS='10', WAIT='0')
	r = subprocess.run(['bash', '-e', '-c', step('campo-retry-ios.yml', 'Run the iPhone build again')], env=env,
	                   capture_output=True, text=True)
	assert r.returncode == 0, r.stderr
	assert len(done.read_text().split()) == again and states.read_text() == ''


def test_feedback_names_the_tool_as_about_does():
	"""The links to suggest a change or report an error of the app name it as monitoreo.about.TOOLS['campo']."""
	sys.path.insert(0, os.path.join(ROOT, 'src'))
	from monitoreo import about
	name, option = about.TOOLS['campo']
	app = read(WWW, 'app.js')
	assert f"['{name}', '{option}']" in app
	assert about.FORM in app and about.FORM_FIELDS['tool'] in app and about.FORM_FIELDS['version'] in app


def test_no_keys_in_the_app():
	"""The keys of the user stay in the private storage of the phone: none in the repository."""
	for folder, _, files in os.walk(CAMPO):
		if 'build' in folder.split(os.sep) or '.gradle' in folder:
			continue
		for name in files:
			assert not name.endswith(('.jks', '.keystore', '.p12', '.pem')), os.path.join(folder, name)
			if name.endswith(('.js', '.java', '.swift', '.gradle', '.py', '.json', '.md', '.yml')) and 'lib' not in folder:
				text = read(folder, name)
				assert '-----BEGIN PRIVATE KEY-----\n' not in text and not re.search(r'sk-ant-[A-Za-z0-9]{8}', text), \
					os.path.join(folder, name)


# The pixel grid of an area (campo/.../www/grid.js): the projections of the phone, the conventions of each product, the
# checks before computing, the answer of Earth Engine and the cell under a tap, with values of Earth Engine of 2026-12-09
GRID = r"""
var fs = require('fs'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
vm.runInThisContext(fs.readFileSync(input.grid, 'utf8'), {filename: 'grid.js'});
var G = CampoGrid, out = {};
out.selfTest = G.selfTest();
out.transforms = input.transforms.map(function (c) {
  var inv = c[0] === 'utm' ? G.utmInverse(c[3], c[4], c[1], c[2]) : G.sinInverse(c[3], c[4]);
  var fwd = c[0] === 'utm' ? G.utmForward(c[5], c[6], c[1], c[2]) : G.sinForward(c[5], c[6]);
  return [G.metres(inv, [c[5], c[6]]), Math.hypot(fwd[0] - c[3], fwd[1] - c[4])];
});
out.centres = input.centres.map(function (c) {
  var g = G.grid(c[0], [c[2], c[1], c[2], c[1]]);
  return G.metres(G.centreOf(g, c[1], c[2]), [c[1], c[2]]);
});
var tuc = [-26.615, -65.01, -26.605, -65.00], lg = G.compute('landsat', tuc), gl = G.grid('landsat', tuc);
out.tucuman = {crs: lg.crs, edges: lg.cells.slice(0, 50).map(function (c) { return gl.fwd(c[2], c[3]); })};
function check(s, b) {
  var c = G.check(s, b);
  return {error: c.error && c.error.msg, warnings: c.warnings.map(function (w) { return w.msg; }), n: c.n};
}
out.norway = check('s2-10', [59.999, 4.998, 60.001, 5.002]);
out.svalbard = check('landsat', [78.2, 15.5, 78.21, 15.6]);
out.equator = check('s2-10', [-0.002, 10, 0.002, 10.002]);
out.many = check('s2-10', [37, -3.5, 37.5, -3]);
out.edge = check('s2-10', [37.0, -6.05, 37.004, -6.045]);
out.across = check('landsat', [37.0, -6.01, 37.01, -5.99]);
out.middle = check('s2-10', [37.092, -3.398, 37.097, -3.390]);
out.modisPole = check('modis-500', [86, 10, 86.1, 10.1]);
out.utmPole = check('landsat', [84.1, 10, 84.2, 10.1]);
out.estimate = G.estimate('s2-10', [37.092, -3.398, 37.097, -3.390]);
function fromEE(list, n) { try { return {cells: G.fromEE(list, n)}; } catch (e) { return {error: e.msg}; } }
var ring = input.ring, centre = [-3.4008, 37.0958];
out.incomplete = fromEE([[centre, ring]], 2);
out.short = fromEE([[centre, ring.slice(0, 3)]], 1);
out.seven = fromEE([[centre, ring]], 1);
var cells = G.compute('s2-20', [37.092, -3.398, 37.097, -3.390]).cells.concat(out.seven.cells);
out.taps = cells.map(function (c, k) { return G.cellAt(cells, c[0], c[1]) === k; });
out.outside = G.cellAt(cells, -3.2, 37.2);
out.levels = [G.level(10, 4), G.level(10, 2), G.level(10, 0.5), G.level(10, 0.05)];
var sn = [37.092, -3.398, 37.097, -3.390], local = G.compute('s2-10', sn).cells;
out.agree = G.agree('s2-10', sn, local, 'EPSG:32630');
out.disagree = G.agree('s2-10', sn, local, 'EPSG:32629');
process.stdout.write(JSON.stringify(out));
"""
GRID_TRANSFORMS = [  # Geometry.transform of Earth Engine, with no margin of error
	['utm', 30, False, 464455, 4105375, -3.3999814726152, 37.09399992281819],
	['utm', 20, True, 300015, 7055025, -65.00856368091712, -26.611481252988952],
	['utm', 32, False, 801234.5, 6654321.5, 14.390923882938697, 59.915901726750725],
	['utm', 30, False, 166021.44, 0, -6.000000027679968, 0],
	['utm', 33, False, 500000, 9000000, 15, 81.06088097496355],
	['sin', 0, False, -6000000.5, -3000000.25, -60.5489009747868, -26.979620016094884],
	['sin', 0, False, 1234567, 5555555, 17.25921051269303, 49.96225012931783],
]
GRID_CENTRES = [  # centres of cells of coveringGrid in Sierra Nevada
	['s2-10', -3.3999814726152, 37.09399992281819],
	['landsat', -3.399925444767769, 37.09404517783917],
	['modis-250', -3.3993562925923446, 37.09479167054681],
]
MODIS_1KM_RING = [  # a cell of MODIS 1 km: Earth Engine adds vertices in the middle of its sides
	[-3.4061201192311628, 37.10000000001591], [-3.405745528314077, 37.09166666668257],
	[-3.400521992227855, 37.09166666668257], [-3.3952984561416333, 37.09166666668257],
	[-3.3956718980068263, 37.10000000001591], [-3.4008960086189943, 37.10000000001591],
	[-3.4061201192311628, 37.10000000001591]]


@pytest.fixture(scope='module')
def grid_run():
	if not shutil.which('node'):
		pytest.skip('no Node')
	run = subprocess.run(['node', '-e', GRID], input=json.dumps({
		'grid': os.path.join(WWW, 'grid.js'), 'transforms': GRID_TRANSFORMS, 'centres': GRID_CENTRES,
		'ring': MODIS_1KM_RING}), capture_output=True, text=True, encoding='utf-8', timeout=120)
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout)


def test_the_grid_of_the_phone_reproduces_earth_engine(grid_run):
	"""The self-test passes: the inverse and the forward projections reproduce the 7 transformations of Earth Engine to
	1 cm, and the local centre of the pixel that holds each centre of coveringGrid is that centre (< 5 cm)."""
	assert grid_run['selfTest'] is None
	for inverse, forward in grid_run['transforms']:
		assert inverse < 0.01 and forward < 0.01
	assert all(e < 0.05 for e in grid_run['centres'])
	assert grid_run['agree'] is True and grid_run['disagree'] is False


def test_landsat_in_the_south_is_gridded_as_earth_engine_gives_it(grid_run):
	"""In Tucumán, Landsat is in EPSG:32720 with the edges of its pixels at x ≡ 15 and y ≡ 25 (mod 30): the USGS grids it
	in the northern zone with negative y."""
	tuc = grid_run['tucuman']
	assert tuc['crs'] == 'EPSG:32720'
	for x, y in tuc['edges']:
		assert abs((x - 15 + 1) % 30 - 1) < 0.02 and abs((y - 25 + 1) % 30 - 1) < 0.02


def test_the_grid_is_not_computed_on_the_phone_where_it_would_be_wrong(grid_run):
	r = grid_run
	assert r['norway']['error'].startswith('zona con excepciones de UTM') and r['svalbard']['error'] == r['norway']['error']
	assert r['equator']['error'].startswith('la zona cruza el ecuador')
	assert r['many']['error'].startswith('demasiados píxeles') and r['many']['n'] > 20000
	assert r['modisPole']['error'].startswith('la grilla de MODIS no se calcula')
	assert r['utmPole']['error'].startswith('UTM solo llega')
	assert r['middle'] == {'error': None, 'warnings': [], 'n': r['estimate']} and 0 < r['estimate'] <= 20000
	# computed anyway, with a warning: near the edge of a UTM zone (-6°), and across it
	assert r['edge']['error'] is None and len(r['edge']['warnings']) == 1
	assert r['edge']['warnings'][0].startswith('cerca del límite de la zona UTM')
	assert r['across']['error'] is None and r['across']['warnings'][0].startswith('la zona cruza el límite de las zonas UTM')


def test_the_answer_of_earth_engine_is_checked_and_kept_whole(grid_run):
	"""A list without the N rows announced is refused; a ring of 7 vertices (MODIS 1 km) is kept whole, without its
	closing vertex."""
	assert grid_run['incomplete'] == {'error': 'Earth Engine devolvió una grilla incompleta'}
	assert grid_run['short'] == {'error': 'Earth Engine devolvió una celda no válida'}
	(cell,) = grid_run['seven']['cells']
	assert len(cell) == 2 + 2 * 6 and cell[2:4] == [round(v, 7) for v in MODIS_1KM_RING[0]]


def test_a_tap_on_a_pixel_finds_it(grid_run):
	"""The centre of each cell is inside that cell only (point in a polygon of N vertices), and the levels of the map
	follow the size of a pixel on the screen."""
	assert grid_run['taps'] and all(grid_run['taps']) and grid_run['outside'] == -1
	assert [x['level'] for x in grid_run['levels']] == [0, 1, 2, 2]
	assert abs(grid_run['levels'][2]['radius'] - 20 / 7) < 1e-12 and grid_run['levels'][3]['radius'] == 4.5


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_texts_of_the_grid_are_in_english():
	"""Every message of grid.js and every text of app.js (t('…')) and of the page about the grid is in en.js."""
	run = subprocess.run(['node', '-e', 'global.window = {}; require(process.argv[1]); '
	                      'process.stdout.write(JSON.stringify(window.CAMPO_EN))', os.path.join(WWW, 'en.js')],
	                     capture_output=True, text=True, encoding='utf-8', timeout=60)
	assert run.returncode == 0, run.stderr
	en = json.loads(run.stdout)
	quoted = r"'((?:[^'\\]|\\.)*)'"
	texts = set(re.findall(r'\berr\(' + quoted, read(WWW, 'grid.js')))
	assert len(texts) >= 13
	app = read(WWW, 'app.js')
	texts |= set(re.findall(r'\bt\(' + quoted, app)) | set(re.findall(r'msg: ' + quoted, app))
	page = read(WWW, 'index.html')
	assert 'Grilla de píxeles' in page and 'Sensor de la grilla' in page and '<script src="grid.js">' in page
	texts |= {'Grilla de píxeles', 'Sensor de la grilla'}
	missing = sorted(x for x in texts if x.replace("\\'", "'") not in en)
	assert not missing, f'en.js has not got: {missing}'


def test_the_grid_of_earth_engine_is_asked_as_agreed():
	"""coveringGrid of a flat rectangle in the projection of one band of the latest image, the cells at once with
	reduceColumns, and time limits of 90 s and 180 s."""
	app = read(WWW, 'app.js')
	assert 'ee.Geometry.Rectangle([b[1], b[0], b[3], b[2]], null, false)' in app
	assert "typeof rect.coveringGrid !== 'function'" in app and 'img.select(s.band).projection()' in app
	assert "reduceColumns(ee.Reducer.toList(2), ['c', 'r'])" in app and 'EE_WAIT = [90000, 180000]' in app
	grid = read(WWW, 'grid.js')
	for collection, band in (('COPERNICUS/S2_SR_HARMONIZED', 'B4'), ('COPERNICUS/S2_SR_HARMONIZED', 'B11'),
	                         ('LANDSAT/LC08/C02/T1_L2', 'SR_B4'), ('MODIS/061/MOD09GQ', 'sur_refl_b01'),
	                         ('MODIS/061/MOD09GA', 'sur_refl_b03'), ('MODIS/061/MOD11A1', 'LST_Day_1km')):
		assert f"coll: '{collection}', band: '{band}'" in grid


# measuredOff and snowNdsiApplies of app.js, as they are, with the core of gee/
SNOW_NDSI = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(input.lib, f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
vm.runInThisContext(input.functions);
var out = {};
mo.variables().forEach(function (e) {
	out[e.index + ' ' + e.sensor] = {applies: snowNdsiApplies(e), off: measuredOff(e),
		filters: mo.filters(e, measuredOff(e))};
	(out.all = out.all || []).push({off: measuredOff(e), has: mo.filters(e, {clouds: true, water: true, snow: true, aerosols: true})});
});
process.stdout.write(JSON.stringify(out));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_snow_by_its_ndsi_and_the_filters_of_what_a_variable_measures():
	"""The snow by its NDSI is offered, recorded and shown only where the core applies it (Sentinel-2 and Landsat, not
	the variables that measure water or snow, nor the fixed layers), and the filter of what a variable measures is off
	(the snow of the NDSI, the water of the NDWI), as in the Earth Engine app and the QGIS plugin."""
	app = read(WWW, 'app.js')
	functions = app_function(app, 'measuredOff') + app_function(app, 'snowNdsiApplies')
	run = subprocess.run(['node', '-e', SNOW_NDSI], input=json.dumps({'lib': os.path.join(ROOT, 'gee'),
	                                                                   'functions': functions}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	for name in ('NDVI Sentinel-2', 'NDVI Landsat', 'LSWI Sentinel-2'):
		assert out[name]['applies'] and out[name]['off'] == {}, name
	for name in ('NDWI Sentinel-2', 'NDWI Landsat', 'WAVI Sentinel-2', 'NDSI Sentinel-2', 'NDSI Landsat',
	             'SCF Sentinel-2', 'SCF Landsat', 'NDVI Modis', 'ELEVATION Copernicus'):
		assert not out[name]['applies'], name
	assert out['NDSI Sentinel-2']['off'] == {'snow': False} and not out['NDSI Sentinel-2']['filters']['snow']
	assert out['NDWI Sentinel-2']['off'] == {'water': False} and not out['NDWI Sentinel-2']['filters']['water']
	assert out['SCF Sentinel-2']['off'] == {} and out['NDVI Sentinel-2']['filters']['snow']
	# the one guard everywhere: the box, the form, the analysis, the meta of a card and the assistant
	assert 'mo.SNOW_NDSI[e.sensor]' not in app
	for name in ('varInfo', 'qualityOf', 'analysis'):
		assert 'snowNdsiApplies(e)' in app_function(app, name), name
	assert "nieve_ndsi: C.snowNdsiApplies(e) ? 'sí' : 'no'" in read(WWW, 'ai.js')
	assert 'var q = measuredOff(e);' in app_function(app, 'analysis')
	assert 'if (period && Object.keys(off).length) opts.quality = off;' in app  # the quick card (computeFicha) too
	# never a filter that its sensor does not have (the water of most products of MODIS)
	assert all(v['has'][f] for v in out['all'] for f in v['off'])


USABILITY = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(input.lib, f), 'utf8'), {filename: f});
});
global.mo = MonitorEO;
// a select of the page: its options, the value of a selected one ('' if none), and its first one when the selected
// option is removed (as the browsers do)
function select(values) {
	var s = {disabled: false, options: [], selected: null};
	function option(v) {
		var o = {value: v, own: false, setAttribute: function (k) { if (k === 'data-own') o.own = true; },
			remove: function () { s.options.splice(s.options.indexOf(o), 1); if (s.selected === o) s.selected = s.options[0]; }};
		return o;
	}
	values.forEach(function (v) { s.options.push(option(v)); });
	s.selected = s.options[0];
	s.appendChild = function (o) { s.options.push(o); };
	s.querySelector = function (q) {
		if (q === 'option[data-own]') return s.options.find(function (o) { return o.own; }) || null;
		var v = /value="([^"]*)"/.exec(q)[1];
		return s.options.find(function (o) { return o.value === v; }) || null;
	};
	Object.defineProperty(s, 'value', {get: function () { return s.selected ? s.selected.value : ''; },
		set: function (v) { s.selected = s.options.find(function (o) { return o.value === v; }) || null; }});
	return s;
}
var els = {'an-metric': select(['mean', 'median', 'max', 'min']), 'an-step': select(['monthly', '16-day', 'annual']),
	'an-cancel': {classList: {toggle: function () {}}}};
global.$ = function (id) { return els[id]; };
global.document = {createElement: function () {
	var o = {value: '', own: false, textContent: ''};
	o.setAttribute = function (k) { if (k === 'data-own') o.own = true; };
	o.remove = function () { var s = els['an-metric']; s.options.splice(s.options.indexOf(o), 1); if (s.selected === o) s.selected = s.options[0]; };
	return o;
}};
global.t = function (x) { return x; };
global.S = {'an-metric': 'max', 'an-step': '16-day'};
vm.runInThisContext(input.functions);
var out = {};
function show(index, sensor) {
	metricInfo(mo.findEntry(index, sensor));
	var m = els['an-metric'], s = els['an-step'];
	return {metric: m.value, metricOff: m.disabled, label: (m.querySelector('option[data-own]') || {}).textContent || null,
		step: s.value, stepOff: s.disabled, options: m.options.length};
}
out.ndvi = show('NDVI', 'Sentinel-2');
out.scd = show('SCD', 'Modis');
out.smod = show('SMOD', 'Modis');
out.gpp = show('GPP', 'Modis');
out.back = show('NDVI', 'Landsat');
out.scf = show('SCF', 'Modis');
global.S = {};  // nothing chosen yet: the defaults of the form, also after SMOD
out.fresh = [show('NDVI', 'Sentinel-2'), show('SMOD', 'Modis'), show('NDVI', 'Sentinel-2')].map(function (x) {
	return [x.metric, x.step];
});
// run: the choices checked before connecting with Earth Engine; Cancel drops the result
var log = [], pending = null;
global.busy = false;
global.selected = 'p1';
global.pointById = function (id) { return {id: id}; };
global.toast = function (x) { log.push('toast ' + x); };
global.status = function (x, error) { log.push((error ? 'error ' : 'status ') + x); };
global.errText = function (e) { return e.message; };
global.connect = function () { log.push('connect'); return Promise.resolve('proj'); };
global.keep = function (r) { log.push('kept ' + r.id); return Promise.resolve(r); };
global.drawResults = function () {};
runId = 0; running = false;
run('Serie', function () { log.push('computed'); }, function () { throw new Error('elige las fechas'); });
out.refused = log.slice();
log.length = 0;
run('Serie', function (p, project, c, say) {
	return new Promise(function (resolve) { pending = function () { say('late progress'); resolve({id: 'r1'}); }; });
}, function () { return 'checked'; });
setTimeout(function () {
	out.busyBefore = busy;
	cancelRun();
	out.busyAfter = busy;
	pending();
	setTimeout(function () {
		out.cancelled = log.slice();
		process.stdout.write(JSON.stringify(out));
	}, 20);
}, 20);
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_own_metric_the_step_of_the_melt_the_checks_first_and_cancel():
	"""A variable with a single metric (SCD: days with snow; SMOD: the melt-out day; SCF: the mean) shows it, fixed,
	and SMOD its annual step, fixed; the others get back the metric and step chosen. A computation checks its choices
	before connecting with Earth Engine, and Cancel drops its result and its progress."""
	app = read(WWW, 'app.js')
	functions = app_function(app, 'metricInfo') + 'var OWN_METRICS = {days: "días con nieve", melt: "día de fusión de la nieve"};\n' + \
		app_function(app, 'run').replace('  var runId = 0', '') + app_function(app, 'cancelRun')
	functions = re.sub(r'\n  var runId = 0, running = false;[^\n]*', '', functions)
	run = subprocess.run(['node', '-e', USABILITY], input=json.dumps({'lib': os.path.join(ROOT, 'gee'),
	                                                                   'functions': 'var runId, running;\n' + functions}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['ndvi'] == {'metric': 'max', 'metricOff': False, 'label': None, 'step': '16-day', 'stepOff': False, 'options': 4}
	assert out['scd'] == {'metric': 'days', 'metricOff': True, 'label': 'días con nieve', 'step': '16-day', 'stepOff': False,
	                      'options': 5}
	assert out['smod'] == {'metric': 'melt', 'metricOff': True, 'label': 'día de fusión de la nieve', 'step': 'annual',
	                       'stepOff': True, 'options': 5}
	assert (out['gpp']['step'], out['gpp']['stepOff'], out['gpp']['metricOff']) == ('annual', True, False)  # an image a year
	assert out['back'] == out['ndvi']  # the metric and the step chosen, again
	assert out['scf'] == {'metric': 'mean', 'metricOff': True, 'label': None, 'step': '16-day', 'stepOff': False, 'options': 4}
	assert out['fresh'] == [['mean', 'monthly'], ['melt', 'annual'], ['mean', 'monthly']]
	assert out['refused'] == ['error Serie: elige las fechas']  # no connection with Earth Engine
	assert out['busyBefore'] is True and out['busyAfter'] is False
	assert out['cancelled'][:2] == ['status {0}… (conectando con Earth Engine)', 'connect']
	assert out['cancelled'][-1].startswith('status Cancelado') and not any('kept' in x or 'late' in x for x in out['cancelled'])
	# the form checks before connecting, and the analysis checks the step of the melt (mo.checkStep)
	for label, check in (('Valor del periodo', 'chosen'), ('Capa en el mapa', 'chosen'),
	                     ('Serie temporal', 'function () { var c = chosen(); seriesSteps(c); return c; }'),
	                     ('Tendencia', 'function () { var c = chosen(); trendYears(c); return c; }')):
		assert re.search(r"run\(t\('" + label + r"'\), function \(p, project, c(, say)?\) \{.*?\}, " + re.escape(check) + r"\);",
		                 app, re.S), label
	# its definition, the checks of the series and the trend and the warnings of the form: none inside a run
	assert app.count('chosen()') == 4 and 'var c = chosen();' in app_function(app, 'formWarnings')
	assert 'mo.checkStep(params.metric, params.step, e);' in app_function(app, 'analysis')
	for text in ('días con nieve', 'día de fusión de la nieve', 'Cancelar el cálculo'):
		assert f'"{text}"' in read(WWW, 'en.js'), text
	css = read(WWW, 'style.css')
	assert 'min-height: 44px' in css and ':focus-visible' in css and '.fab.small { width: 44px; height: 44px;' in css


WATER = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(input.lib, f), 'utf8'), {filename: f});
});
global.mo = MonitorEO;
global.t = function (x) { return x; };
var els = {'an-topo': {checked: false}, 'an-snowndsi': {checked: false}, 'an-water': {value: 'qa'},
	'an-harmonize': {checked: true}, 'an-landsat7': {value: ''}};
global.$ = function (id) { return els[id]; };
vm.runInThisContext(input.functions);
var out = {};
['NDVI Sentinel-2', 'NDWI Sentinel-2', 'NDVI Modis', 'NDWI Modis'].forEach(function (name) {
	var e = mo.findEntry(name.split(' ')[0], name.split(' ')[1]);
	out[name] = ['qa', 'permanent', 'off'].map(function (w) {
		els['an-water'].value = w;
		var a = analysis({ref: e.ref, period: ['2021-01-01', '2021-12-31'], quality: qualityOf(e)});
		return a.params.quality || {};
	});
});
process.stdout.write(JSON.stringify(out));
"""


def test_the_water_removed_in_the_field_app():
	"""The list «Agua que se quita» of the form: the flags of each image (the default, not in the parameters), the
	permanent water of the JRC Global Surface Water or none, only for the variables whose sensor has the water filter
	and that do not measure water (the NDWI keeps its water off)."""
	app = read(WWW, 'app.js')
	functions = ''.join(app_function(app, n) for n in ('measuredOff', 'snowNdsiApplies', 'qualityOf', 'noted',
	                                                      'analysis'))
	run = subprocess.run(['node', '-e', WATER], input=json.dumps({'lib': os.path.join(ROOT, 'gee'),
	                                                              'functions': functions}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['NDVI Sentinel-2'] == [{}, {'water': 'permanent'}, {'water': False}]
	assert out['NDWI Sentinel-2'] == [{'water': False}] * 3  # what it measures: off whatever the list says
	assert out['NDVI Modis'] == out['NDVI Sentinel-2']  # MOD13Q1 has a water filter too
	# MOD09A1 C6.1, the NDWI of MODIS without collection: its water filter, off (what it measures)
	assert out['NDWI Modis'] == [{'water': False}] * 3
	html = read(WWW, 'index.html')
	assert all(f'<option value="{v}">' in html for v in ('qa', 'permanent', 'off')) and 'id="an-water"' in html
	english = read(WWW, 'en.js')
	assert '"Agua que se quita": "Water removed"' in english and '"sin el agua permanente (JRC)"' in english


FIRE_LANDSAT = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(input.lib, f), 'utf8'), {filename: f});
});
global.mo = MonitorEO;
global.t = function (x) { var a = arguments; return x.replace(/\{(\d)\}/g, function (m, k) { return a[+k + 1]; }); };
var els = {'an-topo': {checked: false}, 'an-snowndsi': {checked: false}, 'an-water': {value: 'qa'},
	'an-harmonize': {checked: true}, 'an-landsat7': {value: ''}};
global.$ = function (id) { return els[id]; };
vm.runInThisContext(input.functions);
var out = {}, burn = mo.findEntry('BURNDATE', 'Modis', 'MODIS/061/MCD64A1'),
	cci = mo.findEntry('BURNDATE', 'Modis', 'ESA/CCI/FireCCI/5_1'), ndvi = mo.findEntry('NDVI', 'Landsat'),
	s2 = mo.findEntry('NDVI', 'Sentinel-2');
function run(e, o) {
	var a = analysis(Object.assign({ref: e.ref, period: ['2021-06-01', '2021-09-30']}, o));
	return {metric: a.params.metric, quality: a.params.quality || {}, warnings: a.warnings, whole: a.whole};
}
out.burnMean = run(burn, {metric: 'mean'});
out.burnNone = run(burn, {});
out.burnYears = run(burn, {period: ['2020-06-01', '2021-09-30'], metric: 'min'});
out.cciAfter = run(cci, {period: ['2021-06-01', '2021-09-30']});
out.cciIn = run(cci, {period: ['2019-06-01', '2019-09-30']});
out.landsat = run(ndvi, {period: ['2011-01-01', '2013-12-31'], quality: {harmonize: false, landsat7: 'gap'}});
out.landsatAll = run(ndvi, {period: ['2011-01-01', '2013-12-31'], quality: {landsat7: true}});
out.s2 = run(s2, {quality: {harmonize: false, landsat7: 'gap'}});
els['an-harmonize'].checked = false; els['an-landsat7'].value = 'all';
out.form = [qualityOf(ndvi), qualityOf(s2)];
process.stdout.write(JSON.stringify(out));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_burndate_its_metric_its_years_and_dates_and_the_options_of_landsat():
	"""BURNDATE is computed with its only metric (min), said when another is asked for; a period of several years and
	the dates after FireCCI51 (which ends in 2020) are warned, in the form before computing too; Landsat 7 after 2003
	(true or 'gap') and harmonize off, from the form and the assistant, only for the variables of Landsat (said for
	the others)."""
	app = read(WWW, 'app.js')
	functions = ''.join(app_function(app, n) for n in ('measuredOff', 'snowNdsiApplies', 'qualityOf', 'noted',
	                                                      'analysis'))
	functions = re.search(r"  var BURNDATE_YEARS = '[^\n]*\n", app).group(0) + functions
	run = subprocess.run(['node', '-e', FIRE_LANDSAT], input=json.dumps({'lib': os.path.join(ROOT, 'gee'),
	                                                                     'functions': functions}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['burnMean']['metric'] == 'min' and 'BURNDATE solo tiene la métrica min' in out['burnMean']['warnings'][0]
	assert out['burnNone']['metric'] == 'min' and out['burnNone']['warnings'] == []
	# several years: a warning of the value and the layer of the period, not of a series or a trend (they have steps)
	assert out['burnYears']['warnings'] == [] and len(out['burnYears']['whole']) == 1
	assert 'el valor o la capa de un periodo de varios años' in out['burnYears']['whole'][0]
	assert out['burnMean']['whole'] == [] and out['cciIn']['whole'] == []
	for name in ('computeValue', 'computeLayer'):
		assert 'warnings: mo.inOrder(c.whole.concat(c.warnings)' in app_function(app, name), name
	for name in ('computeSeries', 'computeTrend'):
		assert 'c.whole' not in app_function(app, name), name
	assert 'w = c.whole.concat(c.warnings);' in app_function(app, 'formWarnings')
	assert any('end on 2020-12-01' in w and 'begins after them' in w for w in out['cciAfter']['warnings'])
	assert out['cciIn']['warnings'] == []
	assert out['landsat']['quality'] == {'harmonize': False, 'landsat7': 'gap'}
	assert out['landsatAll']['quality'] == {'landsat7': True}
	assert out['s2']['quality'] == {} and len(out['s2']['warnings']) == 2
	assert 'no es una variable de Landsat' in out['s2']['warnings'][1]
	assert out['form'] == [{'harmonize': False, 'landsat7': True}, {}]
	html = read(WWW, 'index.html')
	assert 'id="an-harmonize" checked' in html and 'id="an-landsat7"' in html and 'id="an-warn"' in html
	assert 'formWarnings();' in app_function(app, 'varInfo')
	en = read(WWW, 'en.js')
	assert re.search(r"var BURNDATE_YEARS = '([^']*)'", app).group(1) in en
	ai = read(WWW, 'ai.js')
	assert "metric: a.metrica," in ai and ai.count('armonizar: P_ARM, landsat7: P_L7') == 4
	assert "a.landsat7 === 'gap' || a.landsat7 === 'fill' ? a.landsat7 : false" in ai
	assert '10. Incendios: BURNDATE' in ai and 'FireCCI51 termina el 2020-12-31' in ai and '11. Landsat' in ai


QUICK_WATER = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(input.lib, f), 'utf8'), {filename: f});
});
global.mo = MonitorEO;
global.t = function (x) { return x; };
var asked = [], spec = mo.spec;
mo.spec = function (o) { asked.push({ref: o.ref, quality: o.quality || {}}); return spec(o); };
mo.image = function () { return nothing(); };
global.FICHA = ['NDVI Sentinel-2', 'NDWI Sentinel-2', 'ELEVATION Copernicus'].map(function (name) {
	var e = mo.findEntry(name.split(' ')[0], name.split(' ')[1]);
	return e.static ? {ref: e.ref} : {ref: e.ref, days: 30, metric: 'median'};
});
global.daysAgo = function (n) { return n ? '2026-01-01' : '2026-01-31'; };
global.radiusFor = function (e, r) { return r; };
global.scaleOf = function () { return 10; };
global.regionOf = function () { return {geometry: function () { return nothing(); }}; };
global.evaluate = function () { return Promise.resolve({features: []}); };
global.errText = String;
vm.runInThisContext(input.functions);
var pts = [{id: 'p1', lon: -3.4, lat: 37.1}], out = {};
['qa', 'permanent', 'off'].reduce(function (prev, w) {
	return prev.then(function () {
		asked = [];
		return computeFicha(pts, 100, null, w).then(function (res) {
			var r = fichaRecord(pts[0], res.p1, 100, 'shared', w);
			out[w] = {asked: asked.map(function (a) { return a.quality; }), id: r.id, params: r.params};
		});
	});
}, Promise.resolve()).then(function () { process.stdout.write(JSON.stringify(out)); });
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_water_removed_in_the_quick_card():
	"""The quick card (and the cards of every point computed before going to the field, and that of the assistant of
	the app) remove the water of the list «Agua que se quita», as the other analyses: the permanent water or none for
	the variables with dates that have that filter, the NDWI with its water off (what it measures), nothing for the
	fixed layers; a card of its own, which says it."""
	app = read(WWW, 'app.js')
	functions = ''.join(app_function(app, n) for n in ('measuredOff', 'noted', 'fichaPeriod', 'computeFicha',
	                                                      'fichaRecord'))
	run = subprocess.run(['node', '-e', QUICK_WATER], input=json.dumps({'lib': os.path.join(ROOT, 'gee'),
	                                                                    'functions': functions}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['qa']['asked'] == [{}, {'water': False}, {}]
	assert out['permanent']['asked'] == [{'water': 'permanent'}, {'water': False}, {}]
	assert out['off']['asked'] == [{'water': False}, {'water': False}, {}]
	assert out['qa']['id'] == 'p1|ficha|100' and out['qa']['params'] == {'radius': 100}
	assert out['permanent']['id'] == 'p1|ficha|100|permanent'
	assert out['off']['params'] == {'radius': 100, 'quality': {'water': False}}
	assert "S['an-water'] || 'qa'" in read(WWW, 'ai.js')  # the assistant of the app: the same list


POINT_TOOL = r"""
var common = require(process.argv[1]);
var from = common.fromApp(['radiusFor', 'scaleOf', 'regionOf'], {mo: {autoScale: function (e, area) { return [e.m, area]; }}});
var said = [];
var check = common.checker(function (line) { said.push(line); });
check('ET', {mean: 12.5, count: 1}, 'mean');
check('zero', {mean: 0}, 'mean');
var before = check.failed();
check('PRECIP', {mean: null, count: 0}, 'mean');
check('series', [{value: null}, {value: null}], 'value');
check('some', [{value: null}, {value: 3}], 'value');
check('no rows', [], 'value');
console.log(JSON.stringify({fine: from.radiusFor({m: 10}, 100), coarse: from.radiusFor({m: 4638.3}, 100),
	scale: from.scaleOf({m: 500}, 0), before: before, failed: check.failed(), said: said}));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_tool_of_a_point_uses_the_radius_of_the_app_and_fails_without_a_value():
	"""tools/test_point.js printed «mean: null» for the precipitation and passed: its own copy of the functions of the app
	had no radiusFor (a circle of 100 m has no centre of a pixel of 4.6 km), and it checked no value."""
	run = subprocess.run(['node', '-e', POINT_TOOL, os.path.join(CAMPO, 'tools', 'common.js')], capture_output=True,
	                     text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert (out['fine'], out['coarse'], out['scale']) == (100, 0, [500, 0])
	assert out['before'] == [] and out['failed'] == ['PRECIP', 'series', 'no rows'], out
	tool = read(CAMPO, 'tools', 'test_point.js')
	assert not re.search(r'function (radiusFor|scaleOf|regionOf)\b', tool)  # those of app.js, not a copy
	assert 'process.exitCode = 1' in tool or 'process.exit(1)' in tool
