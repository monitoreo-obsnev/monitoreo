"""Test of the hectares expected by chance in the areas of the classes of a trend (monitoreo.classes.by_chance) and of its false
discovery rate (fdr of area_by_class), without Earth Engine: the numbers, the line in English and in Spanish and the same of
the Earth Engine app, the errors before Earth Engine, and the option in the services, the command line, the MCP server, the
report, the titles and the references."""

import csv
import itertools
import json
import os
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))

from monitoreo import areas, assistant, classes, cli, mcp_server, publish, references, report, report_es  # noqa: E402
from monitoreo import services, timeseries, trends  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
REGION = {'bbox': [-3.45, 37.02, -3.30, 37.12]}
ARGS = {'region': REGION, 'variable': 'LSWI', 'sensor': 'Landsat', 'start': '1985-01-01', 'end': '2026-12-31', 'trend': True}
# the forest of the check of 2027-01-01: 14,600 ha tested, 4,208.6 of them with a significant decrease
HA = [('park', {-1: 4208.6, 0: 10300.0, 1: 91.4, classes.NO_DATA: 400.0})]
FDR = {'q': 0.1, 'p_star': 0.0123, 'm': 162000, 'significant': 50000, 'scale': 30.0}
NONE = {'q': 0.1, 'p_star': 0.0, 'm': 1000, 'significant': 0, 'min_q': 0.42, 'min_p': 0.002}


def cases():
	ha = classes.split_no_data(HA)[0]
	return [classes.by_chance(ha, 0.05, 'mk', 42), classes.by_chance(ha, 0.01, 'mk-ar1', 42), classes.by_chance(ha, 0.05, 'tfpw', 6),
	        classes.by_chance([('a', {-1: 3.26, 0: 40.0}), ('b', {1: 0.5})]), classes.by_chance(ha, 0.05, 'mk', 42, FDR),
	        classes.by_chance([('a', {0: 90.0})], 0.05, 'mk', 42, NONE),
	        classes.by_chance(ha, 0.05, 'mk', 42, dict(FDR, q=0.025, p_star=0.0000123))]


def test_the_hectares_expected_by_chance():
	info = cases()[0]
	assert info['tested_ha'] == pytest.approx(14600)  # not the 400 ha without data
	assert info['expected_ha'] == pytest.approx(730)  # 5 %, both directions together
	assert (info['decrease_ha'], info['increase_ha']) == (4208.6, 91.4)
	assert classes.by_chance([('park', {classes.NO_DATA: 3.0})]) is None
	text = classes.chance_text(info)
	assert 'about 730 ha (5 % of the 14,600 ha tested)' in text and '365 ha as decreases and 365 ha as increases' in text
	assert 'here they are 4,209 ha and 91.4 ha' in text and 'a mean, not a limit' in text and 'mk-ar1' in text
	assert '\n' not in text  # a line
	assert 'mk-ar1 corrects most of that, not all' in classes.chance_text(cases()[1]) and 'p < 0.01' in classes.chance_text(cases()[1])
	assert cases()[2]['expected_ha'] == pytest.approx(730)  # tfpw with 6 years passes more, not less


def test_with_few_years_the_test_gives_less_by_chance():
	"""The exact size of the test against every order of the values, and the hectares with it."""
	for n in (4, 5, 6, 7):
		orders = list(itertools.permutations(range(n)))
		found = sum(trends.mann_kendall(list(range(n)), list(o))[3] < 0.05 for o in orders) / len(orders)
		assert classes.mk_size(n, 0.05) == pytest.approx(found), n
	assert classes.chance_share(0.05, 'mk', 42) == 0.05 == classes.chance_share(0.05, 'mk', None) == classes.chance_share(0.05, 'mk', 9)
	assert classes.chance_share(0.05, 'mk', 4) == 0 and classes.chance_share(0.01, 'mk', 10) == pytest.approx(0.0047, abs=1e-4)
	ha = classes.split_no_data(HA)[0]
	text = classes.chance_text(classes.by_chance(ha, 0.05, 'mk', 6))
	assert 'about 243 ha (1.7 % of the 14,600 ha tested, as with 6 years the test passes less than 5 %)' in text
	assert 'about 0.0 ha (0 % of' in classes.chance_text(classes.by_chance(ha, 0.05, 'mk', 4))


def test_with_a_false_discovery_rate_it_says_how_many_are_expected_to_be_false():
	info = cases()[4]
	assert info['false_ha'] == pytest.approx(430) and 'expected_ha' not in info
	text = classes.chance_text(info)
	assert 'on average at most 10 % of what is significant would be false; of the 4,300 ha significant here, about 430 ha' in text
	assert 'a mean, not a limit' in text and 'The 91.4 ha of increase are fewer than those: all of them could be false' in text
	assert 'fewer than those' not in classes.chance_text(dict(info, increase_ha=3000.0))
	assert 'no pixel with a p-value' in classes.chance_text(classes.by_chance([('a', {0: 9.0})], fdr={'q': 0.1, 'p_star': None, 'm': 0}))
	none = classes.chance_text(cases()[5])
	assert 'No pixel is significant' in none and 'the smallest q with any is 0.42' in none and 'does not prove' in none


def test_the_line_in_spanish():
	text = report_es.chance_text(cases()[0])
	assert 'unas 730 ha (el 5 % de las 14\u202f600 ha analizadas)' in text and 'aquí son 4209 ha y 91,4 ha' in text
	assert 'p < 0,05, 365 ha de descenso y 365 ha de aumento' in text
	assert 'unas 430 ha, entre descensos y aumentos' in report_es.chance_text(cases()[4])


def test_each_row_has_those_of_its_feature():
	ha, cover = classes.split_no_data([('a', {-1: 10.0, 0: 90.0}), ('a', {0: 200.0}), ('b', {classes.NO_DATA: 5.0})])
	legend = [(c, label, {}) for c, label, _ in classes.TREND]
	rows = classes.add_chance(classes.rows(ha, legend, {}, cover), 0.05)
	assert [r['by_chance_ha'] for r in rows] == [2.5, None, 2.5, 5.0, None, 5.0, None, None, None]


def test_the_errors_before_earth_engine():
	with pytest.raises(ValueError, match='fdr: only for the classes of the trend'):
		services.area_by_class(REGION, 'NDVI', 'Modis', '2001-01-01', '2020-12-31', breaks=[0.2], fdr=0.1)
	with pytest.raises(ValueError, match='fdr: only for the classes of the trend'):
		services.class_map(REGION, 'NDVI', 'Modis', '2001-01-01', '2020-12-31', breaks=[0.2], fdr=0.1)
	with pytest.raises(ValueError, match='not both'):
		services.area_by_class(**ARGS, alpha=0.01, fdr=0.1)
	for wrong in (10, 0, 0.0):  # 0 is not «without it»
		with pytest.raises(ValueError, match='between 0 and 1'):
			services.area_by_class(**ARGS, fdr=wrong)


@pytest.fixture
def earth_engine(monkeypatch):
	"""services.area_by_class without Earth Engine: the trend, its threshold and the hectares of HA."""
	seen = {}

	class Regions:
		def geometry(self):
			return 'geometry'
	monkeypatch.setattr(services.variables, 'mask', lambda *a, **k: None)
	monkeypatch.setattr(services, '_trend', lambda region, variable, sensor, start, end, step, part, metric, *args, **kw: (
		services.make_spec(variable, sensor, start, end, metric), Regions(), 'trend', 0, 30.0, 'LSWI (Landsat)', 'every', 2, 42))
	monkeypatch.setattr(services, '_p_sample', lambda regions, res: 20000)
	monkeypatch.setattr(classes, 'scale_for', lambda native, regions: native)
	monkeypatch.setattr(classes, 'classify_trend', lambda img, alpha, fdr=None: seen.update(alpha=alpha, fdr=fdr) or 'classes')
	monkeypatch.setattr(trends, 'fdr_threshold', lambda img, geometry, scale, q, grid=None, sample=None: seen.update(
		scale=scale, q=q, sample=sample) or dict(FDR, q=q))
	monkeypatch.setattr(timeseries, 'region_crs', lambda regions: 'EPSG:32630')
	monkeypatch.setattr(classes, 'with_no_data', lambda img, where=None: img)
	monkeypatch.setattr(classes, 'hectares', lambda *a, **k: HA)
	monkeypatch.setattr(areas, 'max_area', lambda regions: 1e8)
	return seen


def test_the_service_gives_them_with_p_below_alpha_or_a_false_discovery_rate(earth_engine, tmp_path):
	path = str(tmp_path / 'areas.csv')
	out = services.area_by_class(**ARGS, csv=path)
	assert earth_engine == {'alpha': 0.05, 'fdr': None} and 'fdr' not in out
	assert out['by_chance']['expected_ha'] == pytest.approx(730) and out['by_chance']['years'] == 42
	assert out['by_chance']['text'] == classes.chance_text(out['by_chance'])
	assert [r['by_chance_ha'] for r in out['rows']] == [pytest.approx(365), None, pytest.approx(365)]
	with open(path, encoding='utf-8') as f:
		assert [r['by_chance_ha'] for r in csv.DictReader(f)] == ['365.0', '', '365.0']
	with open(path.replace('.csv', '_README.md') if os.path.exists(path.replace('.csv', '_README.md')) else
	          [os.path.join(tmp_path, n) for n in os.listdir(tmp_path) if 'README' in n][0], encoding='utf-8') as f:
		assert 'by_chance_ha' in f.read()
	# saved, its line is that of the CSV again (the viewer of results)
	again = publish._result_of('area_by_class', ARGS, path)['by_chance']
	assert again['expected_ha'] == pytest.approx(730) and '4,209 ha' in again['text']
	out = services.area_by_class(**ARGS, fdr=0.1, csv=path)
	assert earth_engine['fdr']['p_star'] == 0.0123 and (earth_engine['scale'], earth_engine['sample']) == (30.0, 20000)
	assert out['fdr']['p_star'] == 0.0123 and out['by_chance']['false_ha'] == pytest.approx(430)
	assert 'FDR q = 0.1' in out['title'] and 'by_chance_ha' not in out['rows'][0]
	with open(path, encoding='utf-8') as f:
		assert 'by_chance_ha' not in f.readline()
	again = publish._result_of('area_by_class', dict(ARGS, fdr=0.1), path)['by_chance']  # saved, without its threshold
	assert again['false_ha'] == pytest.approx(430) and 'q = 0.1 (Benjamini-Hochberg): over many' in again['text']
	assert 'wilks2016' in json.dumps(out['references']).lower() or 'Wilks' in json.dumps(out['references'])


def test_the_command_line_and_the_mcp_server_take_it(earth_engine, monkeypatch, capsys):
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	base = ['areas', 'LSWI', '--sensor', 'Landsat', '--region', json.dumps(REGION), '--start', '1985-01-01', '--end',
	        '2026-12-31', '--trend']
	monkeypatch.setattr(sys, 'argv', ['monitoreo'] + base)
	cli.main()
	assert 'about 730 ha (5 % of the 14,600 ha tested)' in capsys.readouterr().out
	monkeypatch.setattr(sys, 'argv', ['monitoreo'] + base + ['--fdr', '0.1'])
	cli.main()
	assert earth_engine['q'] == 0.1 and 'would be false' in capsys.readouterr().out
	assert 'fdr' in mcp_server.area_by_class.__doc__ and 'fdr' in assistant.CLASS_ARGS


def test_the_titles_the_facts_and_the_references():
	fdr = dict(ARGS, fdr=0.1)
	assert publish.default_title('area_by_class', fdr).endswith(', FDR q = 0.1')
	assert 'FDR' not in publish.default_title('area_by_class', ARGS)
	info = cases()
	facts = dict(report.item_facts('area_by_class', ARGS, {'by_chance': dict(info[0], text=classes.chance_text(info[0]))}))
	assert facts['Expected by chance'].startswith('Expected by chance: if no pixel had a trend')
	result = {'by_chance': dict(info[4], text=classes.chance_text(info[4]))}
	facts = dict(report.item_facts('area_by_class', fdr, result))
	assert 'false discovery rate q = 0.1' in facts['Classes'] and 'about 430 ha' in facts['Expected to be false']
	assert report_es.fact('Expected to be false', facts['Expected to be false'], fdr, result)[1].startswith('Tasa de falsos')
	cited = [json.dumps(references.cite('area_by_class', a), ensure_ascii=False) for a in (ARGS, fdr)]
	assert all('Wilks' in c for c in cited) and ['Hochberg' in c for c in cited] == [False, True]
	assert assistant.area_figures({'result': result}, 'es').startswith('Tasa de falsos')


CODE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
global.ee = new Proxy({}, {get: function () { return function () { return {}; }; }});  // nothing is computed
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[1], f), 'utf8'), {filename: f});
});
var mo = global.MonitorEO;
process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0, 'utf8')).map(function (c) {
	var info = mo.byChance(c[0], c[1], c[2], c[3], c[4]);
	return [info, mo.addChance(c[0], mo.chanceShare(c[1], c[2], c[3])).map(function (r) { return r.by_chance_ha; }), info && mo.chanceText(info, 'en'),
		info && mo.chanceText(info, 'es')];
})));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_earth_engine_app_says_the_same():
	"""byChance, chanceText and addChance of gee/core.js against classes, in both languages."""
	given = [
		(HA, 0.05, 'mk', 42, None), (HA, 0.05, 'mk', 6, None), (HA, 0.05, 'mk-ar1', 4, None), (HA, 0.001, 'mk', 20, None),
		(HA, 0.05, 'mk', 42, {'q': 0.1234, 'p_star': None, 'm': 0, 'significant': 0}), (HA, 0.01, 'mk-ar1', 42, None), (HA, 0.05, 'tfpw', 6, None),
		([('a', {-1: 3.26, 0: 40.0}), ('b', {1: 0.5})], 0.05, 'mk', None, None), (HA, 0.05, 'mk', 42, FDR),
		([('a', {0: 90.0})], 0.05, 'mk', 42, NONE), (HA, 0.05, 'mk', 42, dict(FDR, q=0.025, p_star=0.0000123)),
		([('a', {classes.NO_DATA: 9.0})], 0.05, 'mk', 42, None)]
	legend = [(c, label, {}) for c, label, _ in classes.TREND]
	sent, expected = [], []
	for ha, alpha, test, years, fdr in given:
		ha, cover = classes.split_no_data(ha)
		rows = classes.rows(ha, legend, {}, cover)
		info = classes.by_chance(ha, alpha, test, years, fdr)
		sent.append([rows, alpha, test, years, fdr])
		expected.append([info, [r['by_chance_ha'] for r in classes.add_chance(rows, classes.chance_share(alpha, test, years))]] + (
			[classes.chance_text(info), report_es.chance_text(info)] if info else [None, None]))
	run = subprocess.run(['node', '-e', CODE, os.path.join(ROOT, 'gee')], input=json.dumps(sent), capture_output=True, text=True,
	                     timeout=60)
	assert run.returncode == 0, run.stderr
	for got, want in zip(json.loads(run.stdout), expected):
		assert (got[0] is None) == (want[0] is None)
		if want[0]:
			assert got[0] == pytest.approx(want[0])
		assert got[1] == pytest.approx(want[1]) and got[2:] == want[2:]


# the group Area by class of the app (gee/ui.js) with the trend, as a user drives it: what it classifies with and what it shows
PANEL = r"""
var mo = MonitorEO, used = [], asked = [], classify = mo.classifyTrend;
mo.classifyTrend = function (trend, alpha, fdr) { used.push([alpha || null, fdr || null]); return classify(trend, alpha, fdr); };
mo.fdrHistogram = function () { return {evaluate: function (then) { then({}); }}; };
mo.fdrCounts = function () { return []; };
mo.bhThreshold = function (counts, q) { asked.push(q); return Object.assign({}, input.threshold, {q: q}); };
out.runs = [null, 0.1].map(function (fdr) {
	answer = input.answer;
	var p = {region: {wdpa_id: 555588816}, variable: 'NDVI', sensor: 'Modis', start: '2001-01-01', end: '2020-12-31', trend: true,
		step: 'annual', metric: 'mean'};
	if (fdr) p.fdr = fdr;
	var applied = apply({analysis: 'area_by_class', parameters: p});
	used.length = asked.length = 0;
	answer = Object.assign({}, input.answer, {features: [{properties: {name: 'park', groups: [{'class': -1, sum: 300},
		{'class': 0, sum: 690}, {'class': 1, sum: 10}]}}]});
	button('Compute the areas').opts.onClick();
	return {report: applied.report, used: used.slice(), asked: asked.slice(), texts: texts(results),
		tables: find(results, 'Chart').map(function (c) { return c.opts.table || c.opts.data || null; }),
		again: show('area_by_class').json};
});
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_panel_of_the_app_uses_the_threshold_and_shows_the_line():
	from test_parameters_gee import _app
	plain, fdr = _app(PANEL, threshold={'p_star': 0.02, 'm': 900, 'significant': 300})['runs']
	assert plain['used'][-1] == [0.05, None] and plain['asked'] == []
	text = ' '.join(plain['texts'])
	assert 'about 50.0 ha (5 % of the 1,000 ha tested)' in text and 'here they are 300 ha and 10.0 ha' in text
	assert 'Hectares expected by chance' in json.dumps(plain['tables'])
	assert fdr['asked'] == [0.1] and fdr['used'][-1] == [None, {'p_star': 0.02, 'm': 900, 'significant': 300, 'q': 0.1}]
	text = ' '.join(fdr['texts'])
	assert 'of the 310 ha significant here, about 31.0 ha' in text and 'FDR q = 0.1' in text and 'p ≤ 0.02' in text
	assert 'Hectares expected by chance' not in json.dumps(fdr['tables'])
	assert fdr['again']['parameters']['fdr'] == 0.1 and 'fdr' not in plain['again']['parameters']
