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
	assert app.count('warnings: c.warnings') == 4  # value, series, trend, layer (the quick card, of each variable)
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
