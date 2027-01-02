"""The warning of the drift of the hour of Terra and Aqua (coverage.drift_warning) in the changes between years of the land
surface temperature and of the cloud frequency (CF) of MODIS, without Earth Engine: the package and the core of the Earth Engine app."""

import json
import os
import shutil
import subprocess

import pytest

from monitoreo import catalog, coverage, references, services, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
TERRA, AQUA = 'MODIS/061/MOD11A1', 'MODIS/061/MYD11A1'
SUMMER = ['06-01', '08-31']
# (collection, variable, [periods], season, the last year without drift or None)
CASES = [
	(TERRA, 'LST', [['2001-01-01', '2021-12-31']], None, None),
	(TERRA, 'LST', [['2001-01-01', '2022-12-31']], None, 2021),
	(TERRA, 'LST_NIGHT', [['2001-01-01', '2026-08-31']], SUMMER, 2021),
	(TERRA, 'LST_NIGHT', [['2001-01-01', '2022-03-31']], SUMMER, None),  # its last summer is that of 2021
	(AQUA, 'LST', [['2003-01-01', '2022-12-31']], None, None),
	(AQUA, 'LST_NIGHT', [['2003-01-01', '2023-12-31']], None, 2022),
	('MODIS/061/MOD21A1N', 'LST_1KM', [['2003-01-01', '2024-12-31']], SUMMER, 2021),  # the night in the ID, not in the band
	('MODIS/061/MOD21A1D', 'LST_1KM', [['2003-01-01', '2024-12-31']], SUMMER, 2021),
	('MODIS/061/MYD21A1N', 'LST_1KM', [['2003-01-01', '2024-12-31']], None, 2022),
	(AQUA, 'LST', [['2024-01-01', '2024-12-31'], ['2003-01-01', '2010-12-31']], None, 2022),  # either of the two periods
]
CLOUDS_TERRA, CLOUDS_AQUA = 'MODIS/061/MOD09GA', 'MODIS/061/MYD09GA'
CLOUD_CASES = [
	(CLOUDS_TERRA, 'CF', [['2003-01-01', '2026-12-31']], ['06-01', '09-30'], 2021),
	(CLOUDS_TERRA, 'CF', [['2003-01-01', '2021-12-31']], ['06-01', '09-30'], None),
	(CLOUDS_TERRA, 'CF', [['2003-01-01', '2022-03-31']], SUMMER, None),  # its last summer is that of 2021
	(CLOUDS_AQUA, 'CF', [['2003-01-01', '2026-12-31']], None, 2022),
	(CLOUDS_AQUA, 'CF', [['2003-01-01', '2022-12-31']], None, None),
	(CLOUDS_AQUA, 'CF', [['2003-01-01', '2010-12-31'], ['2023-01-01', '2023-12-31']], None, 2022),  # either of the two periods
]


@pytest.mark.parametrize('col, var, periods, season, last', CLOUD_CASES)
def test_the_clouds_of_another_hour(col, var, periods, season, last):
	text = coverage.drift_warning(col, var, periods, season)
	if last is None:
		assert text is None
		return
	terra = col == CLOUDS_TERRA
	assert f"The orbit of {'Terra' if terra else 'Aqua'} drifts since {last + 1}, so MODIS sees the clouds" in text
	assert f'End the period in {last}' in text and 'Clouds have a daily cycle' in text
	assert ('compare it with Aqua (MYD09GA, until 2022)' if terra else 'compare it with Terra (MOD09GA, until 2021)') in text
	assert 'false' not in text and 'depends on the place' in text and 'surface' not in text  # no direction of the bias
	spanish = warnings_es.spanish(text)
	assert spanish.startswith('La órbita de') and 've las nubes' in spanish and f'Termina el periodo en {last}' in spanish
	assert ('Aqua (MYD09GA, hasta 2022)' if terra else 'Terra (MOD09GA, hasta 2021)') in spanish


def test_the_clouds_are_not_a_temperature():
	assert coverage.drift_of(CLOUDS_TERRA, 'CF') is None  # services.diverging takes what it finds for a temperature
	period = [['2001-01-01', '2026-12-31']]
	assert coverage.drift_warning(CLOUDS_TERRA, 'NDWI', period) is None and coverage.drift_warning('LANDSAT', 'CF', period) is None
	assert coverage.drift_warning('COPERNICUS/S2_SR_HARMONIZED', 'CF', period) is None


@pytest.mark.parametrize('col, var, periods, season, last', CASES)
def test_the_warning_begins_with_the_drift(col, var, periods, season, last):
	text = coverage.drift_warning(col, var, periods, season)
	if last is None:
		assert text is None
		return
	assert f'drifts since {last + 1}' in text and f'end the period in {last}' in text
	night = 'NIGHT' in var or '21A1N' in col
	assert f"band {'View_Time' if '21A1' in col else 'Night_view_time' if night else 'Day_view_time'} of {col}" in text
	assert ('false warming' in text) == (night and '/MOD' in col)
	assert ('Terra' in text and 'earlier' in text) if '/MOD' in col else ('Aqua' in text and 'later' in text)


def test_the_data_by_their_id_and_the_other_variables():
	period = [['2001-01-01', '2026-12-31']]
	assert coverage.drift_warning(TERRA, 'LST_Night_1km', period) == coverage.drift_warning(TERRA, 'LST_NIGHT', period)
	assert coverage.drift_warning('MODIS/061/MOD11A2', 'LST_Day_1km', period)
	assert coverage.drift_warning(TERRA, 'Night_view_time', period) is None  # the hour itself
	for e in catalog.variables():
		text = coverage.drift_warning(e['col'], e['index'], period)
		assert bool(text) == (e['index'] in ('LST', 'LST_NIGHT', 'CF') and e['sensor'] == 'Modis' or
		                      e['index'] == 'LST' and e['sensor'] == 'Landsat'), (e['index'], e['sensor'])  # test_landsat_hour.py


def test_only_the_changes_between_years():
	args = {'variable': 'LST_NIGHT', 'sensor': 'Modis', 'start': '2001-01-01', 'end': '2026-12-31'}
	assert 'Terra' in services.drift_warning('trend_table', args)
	assert 'Aqua' in services.drift_warning('trend_map', dict(args, collection=AQUA))
	assert services.drift_warning('compare_map', dict(args, end='2010-12-31', other_start='2025-01-01', other_end='2025-12-31'))
	assert services.drift_warning('anomalies', {'collection': TERRA, 'band': 'LST_Day_1km', 'start': '2001-01-01',
	                                            'end': '2026-12-31'})
	assert services.drift_warning('area_by_class', dict(args, trend=True)) and not services.drift_warning('area_by_class', args)
	assert 'Terra' in services.drift_warning('trend_table', {'ref': catalog.find('LST_NIGHT', 'Modis')['ref'], 'start': '2001-01-01',
	                                                         'end': '2026-12-31'})
	assert services.drift_warning('time_series', args) is None and services.drift_warning('map_layer', args) is None
	assert services.drift_warning('trend_table', dict(args, sensor='ECOSTRESS')) is None
	assert services.drift_warning('trend_table', dict(args, variable='NDVI')) is None


def test_the_changes_of_the_clouds():
	args = {'variable': 'CF', 'sensor': 'Modis', 'start': '2003-01-01', 'end': '2026-12-31'}
	assert 'Terra' in services.drift_warning('trend_table', dict(args, collection=CLOUDS_TERRA))
	for tool in coverage.CHANGES:
		assert 'Aqua' in services.drift_warning(tool, dict(args, collection=CLOUDS_AQUA))
	assert services.drift_warning('compare_map', dict(args, end='2010-12-31', other_start='2025-01-01', other_end='2025-12-31'))
	assert services.drift_warning('trend_table', dict(args, end='2021-12-31', collection=CLOUDS_TERRA)) is None
	assert services.drift_warning('area_by_class', dict(args, trend=True)) and not services.drift_warning('area_by_class', args)
	assert services.drift_warning('time_series', args) is None
	assert services.drift_warning('trend_table', dict(args, sensor='Sentinel-2')) is None


def test_the_references_of_the_clouds():
	@services._cited
	def trend_table(region, variable=None, sensor=None, start=None, end=None, season=None, **source):
		return {'rows': []}
	with pytest.warns(coverage.OrbitDriftWarning, match='sees the clouds'):
		out = trend_table({'bbox': [-3.8, 37.1, -3.5, 37.3]}, 'CF', 'Modis', '2003-01-01', '2026-12-31', collection=CLOUDS_TERRA)
	ids = {r['id'] for r in out['references']}
	assert len(out['warnings']) == 1 and {'devasthale2012', 'norris2015', 'wilson2023', 'liu2026'} <= ids and 'julien2021' not in ids


def test_the_answer_has_the_warning_and_its_references():
	@services._cited
	def trend_table(region, variable=None, sensor=None, start=None, end=None, season=None, **source):
		return {'rows': []}
	with pytest.warns(coverage.OrbitDriftWarning, match='Terra drifts'):
		out = trend_table({'bbox': [-3.8, 37.1, -3.5, 37.3]}, 'LST', 'Modis', '2001-01-01', '2026-12-31')
	assert len(out['warnings']) == 1
	assert {'julien2021', 'wilson2023'} <= {r['id'] for r in out['references']}
	out = trend_table({'bbox': [-3.8, 37.1, -3.5, 37.3]}, 'LST', 'Modis', '2001-01-01', '2021-12-31')
	assert 'warnings' not in out and 'julien2021' not in {r['id'] for r in out['references']}
	assert references.get('julien2021')['doi'] == '10.3390/rs13050925'


NODE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
process.stdout.write(JSON.stringify(input.map(function (c) {
	return MonitorEO.driftWarning(c.ref ? MonitorEO.byRef(c.ref) : c.entry, c.periods, c.season);
})));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_gives_the_same_warning():
	data = [dict({'entry': {'custom': True, 'col': col, 'band': var}} if '21A1' in col else
	             {'ref': catalog.find(var, 'Modis', col)['ref']}, periods=periods, season=season)
	        for col, var, periods, season, _ in CASES + CLOUD_CASES]
	data.append({'entry': {'custom': True, 'col': TERRA, 'band': 'LST_Day_1km'}, 'periods': [['2001-01-01', '2026-12-31']],
	             'season': None})
	data.append({'ref': catalog.find('NDVI', 'Modis')['ref'], 'periods': [['2001-01-01', '2026-12-31']], 'season': None})
	run = subprocess.run(['node', '-e', NODE, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	expected = [coverage.drift_warning(col, var, periods, season) for col, var, periods, season, _ in CASES + CLOUD_CASES]
	expected += [coverage.drift_warning(TERRA, 'LST', [['2001-01-01', '2026-12-31']]), None]
	assert json.loads(run.stdout) == expected


def test_every_change_of_the_app_notes_it():
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		ui = f.read()
	assert ui.count('noteDrift(e') == 10  # its definition, trends (table, map, areas), areas by step, change map, comparisons (2), anomalies, recovery
