"""The warning that the region has land, which the NDCI counts (coverage.land_warning, services.land_warning), and the colours of
the chlorophyll of the water, in the package and in the core of the Earth Engine app. Without Earth Engine, but for the last ones."""

import json
import os
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, classes, coverage, maps, services, trends, warnings_es

from test_open_water_mean import NODE

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
NDCI = catalog.find('NDCI', 'Sentinel-2')
BOX = {'bbox': [-0.82, 37.64, -0.75, 37.78]}
CALL = {'region': BOX, 'variable': 'NDCI', 'sensor': 'Sentinel-2', 'start': '2022-07-01', 'end': '2022-10-31'}
WATER = [coverage.KEEP_WATER]


def test_the_limit_and_the_words():
	assert coverage.land_warning(NDCI, 1) is None and coverage.land_warning(NDCI, 0.96) is None
	text = coverage.land_warning(NDCI, 0.8849)
	assert text.startswith('About 12 % of the region is not water') and 'the NDCI counts it' in text
	pasted = re.search(r'\[\{.*?\}\]', text)[0]  # the condition to paste is the one that is measured
	assert json.loads(pasted) == WATER and coverage.keeps_water(json.loads(pasted))
	assert 'could not be checked' in coverage.land_warning(NDCI, None)
	assert 'About 100 %' in coverage.land_warning(NDCI, 0)


def test_only_the_ndci_and_only_without_the_condition():
	assert {e['index'] for e in catalog.variables() if coverage.land_counts(e)} == {'NDCI'}  # the Chl-a has its own mask
	assert not coverage.land_counts(NDCI, 'count') and not coverage.land_counts(None)
	assert coverage.keeps_water(WATER[0]) and coverage.keeps_water([{'variable': 'ndwi', 'sensor': 'Landsat', 'min': 0.1}])
	for where in (None, [], [{'variable': 'NDWI', 'sensor': 'Modis', 'min': 0}], [{'variable': 'NDWI', 'sensor': 'Sentinel-2', 'max': 0}],
	              [{'variable': 'NDWI', 'sensor': 'Sentinel-2', 'min': -0.2}], [{'landcover': 'CORINE', 'exclude': ['built']}]):
		assert not coverage.keeps_water(where), where


def test_the_tools_that_warn(monkeypatch):
	asked = []
	monkeypatch.setattr(services, '_water_share', lambda args: asked.append(args) or 0.8)
	for tool in services.OVER_THE_REGION:
		assert hasattr(services, tool) and 'About 20 %' in services.land_warning(tool, CALL), tool
	n = len(asked)
	for tool, args in (('map_layer', CALL), ('time_series', dict(CALL, variable='NDVI')), ('time_series', dict(CALL, where=WATER)),
	                   ('time_series', dict(CALL, metric='count')), ('area_by_class', dict(CALL, landcover='CORINE'))):
		assert services.land_warning(tool, args) is None, (tool, args)
	assert len(asked) == n  # Earth Engine is asked nothing for them
	assert services.land_warning('time_series', dict(CALL, variable='NDVI', other_variable='NDCI'))  # the right axis
	monkeypatch.setattr(services, '_water_share', lambda args: None)  # no pixel with data
	assert services.land_warning('time_series', CALL) is None

	def fails(args):
		raise RuntimeError('Computation timed out')
	monkeypatch.setattr(services, '_water_share', fails)
	assert 'could not be checked' in services.land_warning('time_series', CALL)


def test_it_goes_in_the_answer(monkeypatch):
	monkeypatch.setattr(services, '_water_share', lambda args: 0.8)

	def time_series(region, variable=None, sensor=None, start=None, end=None, **source):
		return {'rows': []}
	with pytest.warns(coverage.LandInRegionWarning, match='About 20 %'):
		out = services._cited(time_series)(**CALL)
	assert sum('is not water' in w for w in out['warnings']) == 1
	monkeypatch.setattr(services, '_water_share', lambda args: 0.99)
	with warnings.catch_warnings():
		warnings.simplefilter('error', coverage.LandInRegionWarning)
		assert not any('not water' in w for w in services._cited(time_series)(**CALL).get('warnings') or [])


@pytest.mark.parametrize('water, words', [(0.88, 'Alrededor del 12 % de la región no es agua'), (None, 'No se ha podido comprobar')])
def test_in_spanish(water, words):
	text = warnings_es.spanish(coverage.land_warning(NDCI, water))
	assert words in text and json.loads(re.search(r'\[\{.*?\}\]', text)[0]) == WATER


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_gives_the_same_warning():
	shares = [0, 0.5, 0.8849, 0.875, 0.94, 0.95, 0.96, 1, None]
	script = NODE[:NODE.index('process.stdout.write')] + """
	var mo = MonitorEO, e = mo.byRef(input.ref), ndwi = input.ndwi;
	process.stdout.write(JSON.stringify({texts: input.shares.map(function (w) { return mo.landWarning(e, w === null ? undefined : w); }),
		counted: mo.CATALOG.variables.filter(function (v) { return mo.landCounts({ref: v.ref}); }).map(function (v) { return v.index; }),
		asked: [[null, 'mean'], [null, 'count'], [[{ref: ndwi, min: 0}], 'mean'], [[{ref: ndwi, max: 0}], 'mean'], [[{ref: ndwi, min: -0.1}], 'mean']]
			.map(function (c) { return mo.landCounts({ref: input.ref, where: c[0]}, c[1]); }),
		ramps: [mo.diverging(e), mo.signs(e)]}));
	"""
	data = {'ref': NDCI['ref'], 'ndwi': catalog.find('NDWI', 'Sentinel-2')['ref'], 'shares': shares}
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	assert got['texts'] == [coverage.land_warning(NDCI, w) for w in shares]
	assert got['counted'] == ['NDCI'] and got['asked'] == [True, False, False, True, True]
	assert got['ramps'] == [trends.DIVERGING_CHLOROPHYLL, list(trends.signs(trends.DIVERGING_CHLOROPHYLL))]
	with open(os.path.join(GEE, 'core.js'), encoding='utf-8') as f:
		ref = re.search(r'WATER_REF = (\d+)', f.read())[1]
	assert int(ref) == catalog.find(coverage.KEEP_WATER['variable'], coverage.KEEP_WATER['sensor'])['ref']


def test_every_analysis_of_the_app_and_the_field_app_asks():
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		ui = f.read()
	for name in ('computeSeries', 'computeProfile', 'compareSeries', 'computeAnomalies', 'trendTable', 'trendMap', 'computeRecovery',
	             'areasByStep', 'zoneStatistics', 'classZoneStatistics', 'addMapWith'):
		body = ui.split(f'\tfunction {name}(')[1].split('\n\t}\n')[0]
		assert body.count('noteLand(id') == 1 and 'start()' in body.split('noteLand(id')[0], name  # with the ID of its computation
	assert ui.count('noteLand(') == 14
	path = os.path.join(os.path.dirname(GEE), 'campo', 'app', 'src', 'main', 'assets', 'www', 'app.js')
	with open(path, encoding='utf-8') as f:
		app = f.read()
	assert all(f'{name} = withLand({name});' in app for name in ('computeValue', 'computeSeries', 'computeTrend'))


def rgb(c):
	return [int(c.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]


def test_the_colours_of_the_chlorophyll():
	ramp = maps.ramp(NDCI)
	assert all(maps.ramp(e) == ramp for e in catalog.variables() if e['index'] == 'Chl-a')
	light = [sum(rgb(c)) for c in ramp]
	assert light == sorted(light, reverse=True) and all(g >= max(r, b) for r, g, b in map(rgb, ramp))  # green, always darker
	assert all(rgb(c)[1] > rgb(c)[2] for c in classes.break_colours([0, 0.05, 0.1], NDCI))  # no blue class
	assert {e['index'] for e in catalog.variables() if trends.diverging(e['index']) is trends.DIVERGING_CHLOROPHYLL} == {'NDCI', 'Chl-a'}
	less, more = map(rgb, trends.signs(trends.DIVERGING_CHLOROPHYLL))
	assert less[2] > less[0] and more[0] > more[1] > more[2]  # blue, brown
	assert maps.ramp(catalog.find('NDWI', 'Modis')) == maps.ramp(catalog.find('LSWI', 'Modis'))


@pytest.mark.ee
def test_the_mar_menor():
	"""The Ramsar site has land and salt pans; the Special Area of Conservation follows the shore."""
	services.init()
	call = dict(CALL, step='annual', season=['07-01', '10-31'])
	ramsar = services.time_series(**dict(call, region={'wdpa_id': 102876}))
	assert any('is not water' in w for w in ramsar['warnings'])
	kept = services.time_series(**dict(call, region={'wdpa_id': 102876}, where=WATER))
	assert not any('not water' in w for w in kept.get('warnings') or [])
	assert kept['rows'][0]['value'] < ramsar['rows'][0]['value'] - 0.01
	assert services._water_share(dict(call, region={'wdpa_id': 555524031})) > 0.95
