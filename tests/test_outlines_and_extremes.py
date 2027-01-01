"""The outlines of the protected areas with very few vertices (areas.is_coarse_outline) in the searches of the tools, and
the key line of a time series (timeseries.extremes, assistant.series_figures): the daily check of 1 January 2027, the
chlorophyll of the Mar Menor."""
import asyncio
import json
import os
import shutil
import subprocess

import ee
import pytest

from monitoreo import areas, assistant, cli, services, timeseries

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
# measured in WDPA on 2027-01-01: SITE_ID, vertices, perimeter (m), area (m²) and whether it is coarse
MEASURED = [(102876, 13, 54462.4, 154.22e6, True), (555524031, 4650, 74805.9, 135.81e6, False),
            (365014, 2399, 199000, 274.97e6, False)]
ROWS = [{'SITE_ID': 102876, 'NAME': 'Mar Menor', 'DESIG': 'Ramsar Site', 'COUNTRY': 'Spain', 'REP_AREA': 149.3, 'VERTICES': 13,
         'COARSE_OUTLINE': True},
        {'SITE_ID': 555524031, 'NAME': 'Mar Menor', 'DESIG': 'Special Area of Conservation', 'COUNTRY': 'Spain',
         'REP_AREA': 135.8, 'VERTICES': 4650}]


class _Found:
	"""The collection of WDPA, whose outlines are FEATURES (or an error of Earth Engine)."""

	def __init__(self, features):
		self.features = features

	def filter(self, _):
		return self

	map = filter

	def getInfo(self):
		if isinstance(self.features, Exception):
			raise self.features
		return {'features': [{'properties': p} for p in self.features]}


def _outlines(monkeypatch, features):
	monkeypatch.setattr(areas.ee, 'FeatureCollection', lambda *_: _Found(features))
	monkeypatch.setattr(areas.ee.Filter, 'inList', lambda *_: None)


@pytest.mark.parametrize('site, vertices, perimeter, area, coarse', MEASURED)
def test_which_outlines_are_coarse(site, vertices, perimeter, area, coarse):
	assert areas.is_coarse_outline(vertices, perimeter, area) is coarse


def test_an_outline_without_its_measures_is_not_coarse():
	assert not areas.is_coarse_outline(0, 0, 0) and not areas.is_coarse_outline(5, 100, 0)


def test_the_search_says_the_vertices(monkeypatch):
	"""The parcels of an area (two features with its SITE_ID) are added up; an area without an answer stays as it is."""
	_outlines(monkeypatch, [{'SITE_ID': 1, 'vertices': 13, 'perimeter': 54462, 'area': 154e6},
	                        {'SITE_ID': 2, 'vertices': 2000, 'perimeter': 4e4, 'area': 6e7},
	                        {'SITE_ID': 2, 'vertices': 2650, 'perimeter': 3e4, 'area': 7e7}])
	assert areas.with_outlines([{'SITE_ID': 1}, {'SITE_ID': 2}, {'SITE_ID': 3}]) == [
		{'SITE_ID': 1, 'VERTICES': 13, 'COARSE_OUTLINE': True}, {'SITE_ID': 2, 'VERTICES': 4650}, {'SITE_ID': 3}]
	assert areas.with_outlines([]) == []


@pytest.mark.parametrize('error', [ee.EEException('User memory limit exceeded.'), TimeoutError()])
def test_the_search_goes_on_without_the_vertices(monkeypatch, error):
	_outlines(monkeypatch, error)
	assert areas.with_outlines([{'SITE_ID': 1}]) == [{'SITE_ID': 1}]


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_marks_the_same_outlines():
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
process.stdout.write(JSON.stringify(MonitorEO.coarseOutlines(JSON.parse(fs.readFileSync(0, 'utf8')))));
"""
	info = {'features': [{'properties': {'SITE_ID': s, 'vertices': n, 'perimeter': p, 'area': a}} for s, n, p, a, _ in MEASURED]}
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(info), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	assert json.loads(run.stdout.strip().splitlines()[-1]) == {'102876': 13}


def test_the_command_line_says_which_outline_may_be_approximate(monkeypatch, capsys):
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'project')
	monkeypatch.setattr(services, 'find_protected_areas', lambda *a, **k: ROWS)
	cli.main(['parks', 'Mar Menor'])
	out = capsys.readouterr()
	assert 'VERTICES' in out.out and '4650' in out.out and 'maybe an approximate outline' in out.err
	cli.main(['parks', 'Mar Menor', '--json'])
	assert json.loads(capsys.readouterr().out)['rows'][0]['COARSE_OUTLINE'] is True


def test_the_model_knows_which_outline_follows_the_shore():
	text = assistant.areas_text(ROWS, 'the chlorophyll of the Mar Menor')
	assert 'outline of only 13 vertices: maybe approximate' in text and 'outline of 4650 vertices' in text
	assert text.endswith(assistant.COARSE_TOLD) and assistant.COARSE_TOLD not in assistant.areas_text(ROWS[1:])
	a = assistant.Assistant()
	assert a._remember_names(json.dumps(ROWS))[0]['COARSE_OUTLINE'] is True  # for the list of the page
	for big in (False, True):  # the small models of Ollama too
		assert '"variable": "NDWI", "sensor": "Sentinel-2", "min": 0}' in assistant.instructions(big=big)


# The key line of a time series ----------------------------------------------------------------------------------------

def _series(values, step='annual', region='Mar Menor', **more):
	return [{'region': region, 'date': f'{2017 + i}-07-01' if step == 'annual' else f'2022-{i + 1:02d}-01', 'value': v, **more}
	        for i, v in enumerate(values)]


def _item(rows, step='annual', season=None, unit='[unitless]', **result):
	return {'tool': 'time_series', 'args': {'step': step, 'season': season}, 'result': {'rows': rows, 'unit': unit, **result}}


NDCI = [-0.0381, -0.02, -0.022, -0.0061, -0.015, -0.0375, -0.02, -0.03, -0.021, -0.0259]


def test_the_key_line_of_a_series():
	item = _item(_series(NDCI))
	assert assistant.key_figures(item) == 'Highest: 2020 (-0.006); lowest: 2017 (-0.038); last: 2026 (-0.026).'
	assert assistant.key_figures(item, 'es') == 'Máximo: 2020 (-0,006); mínimo: 2017 (-0,038); último: 2026 (-0,026).'


def test_the_units_and_the_decimals():
	assert assistant.key_figures(_item(_series([12.34, 25.61, 13.3], 'monthly'), 'monthly', unit='[ºC]')) == \
		'Highest: 2022-02 (25.6 °C); lowest: 2022-01 (12.3 °C); last: 2022-03 (13.3 °C).'
	assert '(1,512 mm)' in assistant.key_figures(_item(_series([1512.3, 640.2]), unit='[mm]'))
	close = assistant.key_figures(_item(_series([0.50012, 0.50034])))  # the highest and the lowest never read the same
	assert '0.50034' in close and '0.50012' in close
	assert '-0.0' not in assistant.key_figures(_item(_series([-0.00001, 10, 20])))


def test_a_season_that_crosses_the_new_year():
	text = assistant.key_figures(_item([{'region': 'r', 'date': '2021-10-01', 'value': 90}, {'region': 'r', 'date': '2022-10-01',
	                                    'value': 120}], season=['10-01', '05-31']))
	assert text.startswith('Highest: 2022-23 (120)') and 'lowest: 2021-22 (90)' in text


def test_the_steps_seen_in_part_or_incomplete_do_not_count():
	rows = _series(NDCI)
	rows[3]['low_coverage'], rows[-1]['partial'] = 1, 1
	assert assistant.key_figures(_item(rows)) == ('Highest: 2021 (-0.015); lowest: 2017 (-0.038); last: 2025 (-0.021). 2 years not '
	                                              'used (few data or incomplete).')
	assert assistant.key_figures(_item(rows), 'es').endswith(' 2 años sin usar (pocos datos o incompletos).')


def test_the_ties_and_a_flat_series():
	rows = _series([5, 0, 0, 0, 2], 'monthly')
	assert 'lowest: 2022-02 (0 mm) and 2 months more with the same value' in assistant.key_figures(_item(rows, 'monthly', unit='[mm]'))
	assert 'y 2 meses más con el mismo valor' in assistant.key_figures(_item(rows, 'monthly', unit='[mm]'), 'es')
	assert assistant.key_figures(_item(_series([0, 0, 0]))) == 'The same value in all of them, up to 2019 (0).'


def test_several_regions():
	rows = [r for i in range(6) for r in _series([i, i + 1], region=f'r{i}')]
	text = assistant.key_figures(_item(rows))
	assert text.startswith('r0: highest: 2018 (1)') and text.endswith('And 2 more, in the table.') and 'r4' not in text
	ring = [*_series([1, 2], region='affected'), *_series([0, 1], region='affected - control')]
	assert 'afectada - control: máximo' in assistant.key_figures(_item(ring, ring={'ha': 1}), 'es')


def test_no_key_line():
	"""One step, no values, a seasonal profile, or the first rows of a long series without the extremes of all of them."""
	assert assistant.key_figures(_item(_series([0.5]))) is None and assistant.key_figures(_item([])) is None
	assert assistant.key_figures(_item(_series([None, float('nan'), 1]))) is None
	assert assistant.key_figures(_item(_series([1, 2]), profile=[{'doy': 1}])) is None
	assert assistant.key_figures(_item(_series([1, 2]), note='900 rows: the first 300 are shown')) is None


def test_a_long_series_has_the_extremes_of_all_its_steps():
	"""The answer of the MCP server shows the first 300 rows: the highest and the last step may not be among them."""
	rows = [{'region': 'r', 'date': f'{1700 + i}-01-01', 'value': i} for i in range(320)]
	found = timeseries.extremes(rows, 'annual')
	item = _item(rows[:300], note='320 rows: the first 300 are shown', extremes=found)
	assert assistant.key_figures(item).startswith('Highest: 2019 (319)') and 'last: 2019 (319)' in assistant.key_figures(item)


def test_the_mcp_server_answers_the_extremes(monkeypatch, tmp_path):
	from monitoreo import mcp_server as mcp
	rows = [{'region': 'r', 'date': f'{1700 + i}-01-01', 'value': i} for i in range(320)]
	monkeypatch.setattr(mcp, '_ready', lambda: None)
	monkeypatch.setattr(mcp, '_out', lambda *a: str(tmp_path / 'x'))
	monkeypatch.setattr(mcp.services, 'time_series', lambda *a, **k: {'rows': rows, 'title': 't', 'chart': None})
	out = mcp.time_series(region={'wdpa_id': 1}, variable='NDCI', sensor='Sentinel-2', start='2018-01-01', end='2019-12-31', step='annual')
	out = asyncio.run(out) if asyncio.iscoroutine(out) else out
	answer = json.loads(getattr(out[0], 'text', out[0]))
	assert len(answer['rows']) == 300 and answer['extremes'][0]['highest']['name'] == '2019'


def test_the_month_in_progress_does_not_count():
	"""Nor a month or a year that the period cuts: the value of its first days is not that of the step."""
	rows = _series([1, 3, 2, 9], 'monthly')
	assert timeseries.extremes(rows, 'monthly', None, ('2022-01-01', '2022-04-10'))[0]['highest']['name'] == '2022-02'
	today = timeseries.extremes(rows, 'monthly', None, ('2022-01-01', '2022-12-31'), timeseries.dt.date(2022, 4, 10))[0]
	assert today['last']['name'] == '2022-03' and today['left_out'] == 1
	whole = timeseries.extremes(rows, 'monthly', None, ('2022-01-01', '2022-04-30'))[0]
	assert whole['last']['name'] == '2022-04' and whole['left_out'] == 0
	season = timeseries.extremes(_series(NDCI), 'annual', ['07-01', '10-31'], ('2017-07-01', '2026-10-31'))[0]
	assert season['left_out'] == 0 and season['last']['name'] == '2026'  # the season ends before the year


def test_tiny_values_read_different():
	rows = _series([5.21e-5, 5.18e-5, 5.19e-5])
	assert assistant.key_figures(_item(rows)) == 'Highest: 2017 (5.21e-05); lowest: 2018 (5.18e-05); last: 2019 (5.19e-05).'
	assert assistant.key_figures(_item(_series([0.1, 0.1 + 1e-16, 0.1]))).startswith('The same value in all of them')


def test_the_note_on_two_trends_goes_under_a_trend():
	"""Not under a series that comes after them."""
	a = assistant.Assistant()
	trend = {'region': 'r', 'slope': 0.1, 'first_year': 2001, 'last_year': 2020, 'n': 20}
	a.results = [{'id': i, 'tool': 'trend_table', 'args': {'region': {'wdpa_id': i}}, 'result': {'trends': [{**trend, 'p_value': p}]}}
	             for i, p in ((1, 0.001), (2, 0.5))] + [{**_item(_series([1, 2])), 'id': 3}]
	a.figures = [1, 2, 3]
	texts = {e['id']: e['text'] for e in a.figures_of('')}
	assert assistant.NOT_A_DIFFERENCE['en'] in texts[2] and assistant.NOT_A_DIFFERENCE['en'] not in texts[3]


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_mar_menor_in_earth_engine():
	services.init()
	found = {r['SITE_ID']: r for r in services.find_protected_areas('Mar Menor')}
	assert found[102876]['VERTICES'] < 30 and found[102876]['COARSE_OUTLINE'] is True
	assert found[555524031]['VERTICES'] > 1000 and 'COARSE_OUTLINE' not in found[555524031]
