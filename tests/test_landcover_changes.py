"""The changes between two maps of CORINE mix changes on the ground with changes of method: the warning, the hectares that
differ between each two consecutive maps (by_pair) and what the tools show of them, without Earth Engine (a real run, with it)."""
import json
import os
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import assistant, classes, cli, coverage, publish, report, report_es, services, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
REGION = {'bbox': [-6.4, 43.0, -6.0, 43.2]}
M = 1000000
# a park of 100 ha: 1 ha differs in 1990-2000, 45 in 2000-2006 and 2 in 2006-2012 (1 of them, back to its first class)
HA = {311311: 53.0, 321322 + 2 * M: 44.0, 311324 + 1 * M: 1.0, 311312 + 4 * M: 1.0, 311311 + 6 * M: 1.0}


@pytest.fixture
def maps(monkeypatch):
	"""services.area_by_class of the changes of a map without Earth Engine: the hectares to give, and the maps asked for."""
	class Regions:
		def geometry(self):
			return None
	asked = {'ha': [('Somiedo', dict(HA))]}
	monkeypatch.setattr(services.areas, 'region', lambda region: Regions())
	monkeypatch.setattr(services.classes, 'source', lambda m, year, geom: year)
	monkeypatch.setattr(services.classes, 'pairs', lambda first, other: (first, other))
	monkeypatch.setattr(services.classes, 'with_steps', lambda img, years: asked.update(steps=years) or img)
	monkeypatch.setattr(services.classes, 'hectares', lambda img, regions, scale, crs: asked['ha'])
	monkeypatch.setattr(services.timeseries, 'region_crs', lambda regions: 'EPSG:3035')
	return asked


def test_corine_warns_and_names_the_pair_of_maps_with_most_change(maps):
	with pytest.warns(coverage.LandcoverMethodWarning, match='2000-2006, with 45 ha, 45 % of the area'):
		res = services.area_by_class(REGION, landcover='CORINE', year=1990, other_year=2018, scale=100.0)
	assert maps['steps'] == [1990, 2000, 2006, 2012, 2018]
	assert [(r['year'], r['other_year'], r['ha'], r['percent']) for r in res['by_pair']] == [
		(1990, 2000, 1.0, 1.0), (2000, 2006, 45.0, 45.0), (2006, 2012, 2.0, 2.0), (2012, 2018, 0.0, 0.0)]
	# the codes of the pairs of maps are not those of the classes, and the pixel that came back to its class did not change
	assert res['changed_ha'] == {'Somiedo': 46.0} and res['unchanged_ha'] == {'Somiedo': 54.0}
	assert {(r['from_class'], r['to_class']) for r in res['rows']} == {(311, 311), (321, 322), (311, 324), (311, 312)}
	text, = [w for w in res['warnings'] if 'changes of method' in w]
	assert 'SIOSE' in text and 'CLC-Change' in text and '1990-2000, 1 ha; 2006-2012, 2 ha; 2012-2018, 0 ha' in text
	assert any('CORINE land cover' in str(r) and '8914' in str(r) for r in res['references'])


def test_two_consecutive_maps_and_the_years_the_other_way_round(maps):
	maps['ha'] = [('Somiedo', {311311: 55.0, 321322 + M: 45.0})]
	with pytest.warns(coverage.LandcoverMethodWarning, match='45 ha differ between 2000 and 2006, 45 % of the area'):
		res = services.area_by_class(REGION, landcover='CORINE', year=2000, other_year=2006, scale=100.0)
	assert [r['ha'] for r in res['by_pair']] == [45.0]
	maps['ha'] = [('Somiedo', dict(HA))]
	with pytest.warns(coverage.LandcoverMethodWarning, match='differ between 2018 and 1990; .+ 2000-2006'):
		services.area_by_class(REGION, landcover='CORINE', year=2018, other_year=1990, scale=100.0)
	assert maps['steps'] == [1990, 2000, 2006, 2012, 2018]
	with pytest.warns(coverage.LandcoverMethodWarning) as got:  # after the change of method in Spain
		services.area_by_class(REGION, landcover='CORINE', year=2012, other_year=2018, scale=100.0)
	assert not any('SIOSE' in str(w.message) for w in got)


def test_no_warning_for_the_other_maps_nor_without_changes(maps):
	with warnings.catch_warnings():
		warnings.simplefilter('error', coverage.LandcoverMethodWarning)
		maps['ha'] = [('Somiedo', {10010: 50.0, 10020: 50.0})]
		res = services.area_by_class(REGION, landcover='WorldCover', year=2020, other_year=2021, scale=10.0)
		assert 'by_pair' not in res and 'steps' not in maps
		assert not any('changes of method' in w for w in res.get('warnings') or [])
		maps['ha'] = [('Somiedo', {311311: 100.0})]
		services.area_by_class(REGION, landcover='CORINE', year=2012, other_year=2018, scale=100.0)


def _warning(names, year=1990, other=2018, ha=None):
	m, _ = classes.landcover_map('CORINE', 2018)
	plain, pairs = classes.split_steps([(n, ha or {k: v * (i + 1) for k, v in HA.items()}) for i, n in enumerate(names)],
	                                   classes.maps_between(m, year, other))
	rows = classes.transition_rows(plain, m, year, other)
	return classes.method_warning(m, year, other, pairs, classes.changed(rows)), pairs, rows


@pytest.mark.parametrize('names', [['Somiedo'], ['P. N. X (A)', 'B: c', 'D', 'E', 'D'], list('ABCDE')])
def test_in_spanish(names):
	text = warnings_es.spanish(_warning(names)[0])
	assert text and 'mezcla cambios del terreno con cambios de método' in text and '2000-2006, con ' in text
	assert text.count('son distintas entre 1990 y 2018') == min(3, len(names))
	assert not re.search(r'\b(the|with|maps|differ|others)\b', text)


def test_the_line_under_the_title_of_the_sankey_diagram(maps, tmp_path, monkeypatch):
	pytest.importorskip('matplotlib')
	figs = []
	png = services.charts._png
	monkeypatch.setattr(services.charts, '_png', lambda fig, path=None: figs.append(fig) or png(fig, path))
	with pytest.warns(coverage.LandcoverMethodWarning):
		res = services.area_by_class(REGION, landcover='CORINE', year=1990, other_year=2018, scale=100.0, chart=str(tmp_path / 's.png'))
	text = ' '.join(t.get_text() for t in figs[0].axes[0].texts)
	assert 'Mixes changes on the ground with changes of method' in text and '2000-2006, 45 ha (45 %)' in text
	report_es.areas_chart(res, {'landcover': 'CORINE', 'year': 1990, 'other_year': 2018}, 'Cambios')
	assert 'Mezcla cambios del terreno y cambios de método' in ' '.join(t.get_text() for t in figs[1].axes[0].texts)


def test_the_command_line_the_report_and_the_model_get_the_pairs(maps, capsys):
	with pytest.warns(coverage.LandcoverMethodWarning):
		res = services.area_by_class(REGION, landcover='CORINE', year=1990, other_year=2018, scale=100.0)
	told = assistant.told_values('area_by_class', res, 4000)
	assert '1990-2000 1.0 ha (1.0 %); 2000-2006 45.0 ha (45.0 %); 2006-2012 2.0 ha (2.0 %)' in told
	args = {'region': REGION, 'landcover': 'CORINE', 'year': 1990, 'other_year': 2018}
	facts = dict(report.item_facts('area_by_class', args, res))
	assert facts['Changed between consecutive maps'] == '1990-2000: 1 ha; 2000-2006: 45 ha; 2006-2012: 2 ha; 2012-2018: 0 ha'
	label, value = report_es.fact('Changed between consecutive maps', facts['Changed between consecutive maps'], args, res)
	assert label == 'Superficie que cambió entre mapas seguidos' and '2000-2006: 45 ha' in value


NODE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
process.stdout.write(JSON.stringify(input.map(function (c) {
	var m = MonitorEO.landcoverMap('CORINE'), years = MonitorEO.mapsBetween(m, c.year, c.other);
	var pairs = MonitorEO.splitSteps(c.features, years), rows = MonitorEO.transitionRows(c.features, m, c.year, c.other);
	return {years: years, pairs: pairs, en: MonitorEO.methodWarning(m, c.year, c.other, pairs, rows, 'en'),
		es: MonitorEO.methodWarning(m, c.year, c.other, pairs, rows, 'es'),
		none: MonitorEO.mapsBetween(MonitorEO.landcoverMap('WorldCover'), 2020, 2021)};
})));
"""


def test_a_change_of_few_hectares_is_whole_in_spanish():
	text = warnings_es.spanish(_warning(['Big', 'Other'], 2012, 2018, {311311: 2e6, 311324 + M: 1.0})[0])
	assert 'Big: 1 ha son distintas entre 2012 y 2018, el <0,01 % de la superficie. Other: 1 ha' in text


def test_the_model_is_not_told_of_the_method_with_two_maps_only(maps):
	maps['ha'] = [('Somiedo', {311311: 55.0, 311334 + M: 45.0})]  # a fire
	with pytest.warns(coverage.LandcoverMethodWarning):
		res = services.area_by_class(REGION, landcover='CORINE', year=2012, other_year=2018, scale=100.0)
	assert 'suspect' not in assistant.told_values('area_by_class', res, 4000)


def test_the_warning_of_a_published_table(maps, tmp_path):
	"""A report made from the CSV and its parameters has the warning, without the pairs of maps."""
	path = str(tmp_path / 'changes.csv')
	with pytest.warns(coverage.LandcoverMethodWarning):
		services.area_by_class(REGION, landcover='CORINE', year=1990, other_year=2018, scale=100.0, csv=path)
	args = {'region': REGION, 'landcover': 'CORINE', 'year': 1990, 'other_year': 2018}
	text, = publish._result_of('area_by_class', args, path)['warnings']
	assert 'Somiedo: 46 ha differ between 1990 and 2018, 46 % of the area.' in text and warnings_es.spanish(text)


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_gives_the_same_pairs_and_warning():
	cases = [(['Somiedo'], 1990, 2018, HA), (list('ABCDB'), 2018, 1990, {k: v * 1234.6 for k, v in HA.items()}),
	         (['X'], 2000, 2006, {311311: 99.5, 311324 + M: 0.53}), (['X'], 2012, 2018, {311311: 99.5, 311324 + M: 0.53}),
	         (['X'], 2012, 2018, {311311: 99.5}), (['X', 'Y. Z (b): c'], 2012, 2018, {311311: 2e6, 311324 + M: 0.003})]
	data = [{'year': y, 'other': o, 'features': [{'properties': {'name': n, 'groups': [{'class': k, 'sum': v} for k, v in ha.items()]}}
	                                            for n in names]} for names, y, o, ha in cases]
	run = subprocess.run(['node', '-e', NODE, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	for got, (names, y, o, ha) in zip(json.loads(run.stdout), cases):
		text, pairs, _ = _warning(names, y, o, ha)
		assert got['pairs'] == [pytest.approx(p) for p in pairs] and got['none'] == []
		assert got['en'] == text and got['es'] == (text and warnings_es.spanish(text))


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_somiedo_in_earth_engine():
	"""The pairs of maps in one request are those of each pair asked for alone (the park of the check of 2027-01-02)."""
	services.init()
	with pytest.warns(coverage.LandcoverMethodWarning, match='2000-2006'):
		res = services.area_by_class({'wdpa_id': 151315}, landcover='CORINE', year=1990, other_year=2018)
	assert [round(r['ha']) for r in res['by_pair']] == pytest.approx([168, 13106, 733, 0], abs=5)
	assert sum(res['changed_ha'].values()) == pytest.approx(13228, abs=10)
