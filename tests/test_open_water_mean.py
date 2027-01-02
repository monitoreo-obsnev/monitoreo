"""The warning that the mean or the median of the open-water NDWI over a region is not the surface of its water
(coverage.open_water_warning), without Earth Engine: the package, its Spanish, the assistant and the Earth Engine app."""

import json
import os
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import assistant, catalog, coverage, services, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
BOX = {'bbox': [-4.23, 36.84, -4.14, 36.93]}
S2 = {'region': BOX, 'variable': 'NDWI', 'sensor': 'Sentinel-2'}


def test_only_the_open_water_ndwi_and_its_mean_or_median():
	warned = {(e['index'], e['sensor']) for e in catalog.variables() if coverage.open_water_warning(e)}
	assert warned == {('NDWI', 'Sentinel-2'), ('NDWI', 'Landsat')}  # not that of MODIS, of the vegetation
	entry = catalog.find('NDWI', 'Landsat')
	assert 'the mean NDWI' in coverage.open_water_warning(entry, None)
	assert 'the median NDWI' in coverage.open_water_warning(entry, 'Median')
	assert not any(coverage.open_water_warning(entry, s) for s in ('min', 'max', 'std', 'cv', 'p25'))
	assert coverage.open_water_warning(entry, 'p50') == coverage.open_water_warning(entry, 'median')
	assert coverage.open_water_warning(entry, 'mean', 'p90')
	assert not any(coverage.open_water_warning(entry, 'mean', m) for m in ('std', 'cv', 'count'))  # not values of NDWI
	assert coverage.open_water_warning(None) is None
	assert issubclass(coverage.OpenWaterMeanWarning, coverage.DataDatesWarning)  # shown by the command line


def test_only_the_tools_whose_values_are_of_the_region():
	for tool in services.OF_THE_REGION:
		text = services.open_water_warning(tool, S2)
		assert 'break 0' in text and 'open water' in text, tool
		assert 'flooded crops can stay below 0' in text and 'LSWI' in text and 'NDVI' in text, tool  # not for the paddies
		assert hasattr(services, tool)
	for tool in ('trend_map', 'compare_map', 'map_layer', 'area_by_class', 'region_stats', 'image_count'):
		assert services.open_water_warning(tool, S2) is None, tool
	assert services.open_water_warning('time_series', dict(S2, stat='max')) is None
	assert services.open_water_warning('time_series', dict(S2, sensor='Modis')) is None
	assert services.open_water_warning('time_series', {'region': BOX, 'ref': catalog.find('NDWI', 'Landsat')['ref']})
	assert services.open_water_warning('time_series', {'region': BOX, 'collection': 'COPERNICUS/S2', 'band': 'B3'}) is None
	# a point is a single pixel; with a buffer, a region
	assert services.open_water_warning('time_series', dict(S2, region={'point': [-4.18, 36.88]})) is None
	assert services.open_water_warning('time_series', dict(S2, region={'point': [-4.18, 36.88], 'buffer': 500}))
	point = {'geojson': {'type': 'Point', 'coordinates': [-4.18, 36.88]}}
	assert services.open_water_warning('time_series', dict(S2, region=point)) is None
	assert services.open_water_warning('time_series', dict(S2, region=dict(point, buffer=500)))
	assert services.open_water_warning('time_series', dict(S2, metric='std')) is None
	# the right axis of a seasonal profile, of the sensor of the left one by default
	other = {'region': BOX, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'other_variable': 'NDWI'}
	assert services.open_water_warning('time_series', other)
	assert services.open_water_warning('time_series', dict(other, other_sensor='Modis')) is None


def test_it_is_in_the_answer_once():
	@services._cited
	def anomalies(region, variable=None, sensor=None, start=None, end=None, stat='mean', **source):
		return {'rows': [], 'warnings': ['another']}
	with pytest.warns(coverage.OpenWaterMeanWarning, match='does not say how much water'):
		out = anomalies(BOX, 'NDWI', 'Sentinel-2', '2018-01-01', '2024-12-31')
	assert out['warnings'][1] == 'another' and len(out['warnings']) == 2  # after it: it may change what is concluded
	assert out['main_warnings'] == 1
	with warnings.catch_warnings():
		warnings.simplefilter('error', coverage.OpenWaterMeanWarning)
		assert anomalies(BOX, 'NDVI', 'Sentinel-2', '2018-01-01', '2024-12-31')['warnings'] == ['another']


@pytest.mark.parametrize('stat, said', [('mean', 'la media del NDWI'), ('median', 'la mediana del NDWI')])
def test_in_spanish(stat, said):
	text = warnings_es.spanish(coverage.open_water_warning(catalog.find('NDWI', 'Sentinel-2'), stat))
	assert said in text and 'hectáreas de agua' in text and 'corte 0' in text
	assert not re.search(r'\b(the|with|water|land)\b', text)


def test_the_assistant_asks_for_the_hectares():
	assert 'never the mean NDWI of a region' in assistant.instructions(big=True)


NODE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
process.stdout.write(JSON.stringify(input.map(function (c) { return MonitorEO.openWaterWarning(MonitorEO.byRef(c[0]), c[1], c[2]); })));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_gives_the_same_warning():
	how = [('mean', None), ('median', 'max'), ('p50', 'mean'), ('max', 'mean'), (None, 'p90'), ('mean', 'std'), ('mean', 'count')]
	data = [(e['ref'], *h) for e in catalog.variables() for h in how]
	run = subprocess.run(['node', '-e', NODE, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	assert json.loads(run.stdout) == [coverage.open_water_warning(e, *h) for e in catalog.variables() for h in how]


def test_every_result_of_the_app_with_a_statistic_of_the_region_notes_it():
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		ui = f.read()
	for name in ('computeSeries', 'computeProfile', 'compareSeries', 'computeAnomalies', 'trendTable', 'computeRecovery'):
		body = ui.split(f'\tfunction {name}(')[1].split('\n\t}\n')[0]
		assert body.count('noteOpenWater(e') == 1, name
		assert 'start()' not in body.split('noteOpenWater(e')[0], name  # before start, which takes the notes
	assert ui.count('noteOpenWater(') == 7


def test_the_field_app_notes_it_around_a_point():
	path = os.path.join(os.path.dirname(GEE), 'campo', 'app', 'src', 'main', 'assets', 'www', 'app.js')
	with open(path, encoding='utf-8') as f:
		app = f.read()
	assert app.count('meanWarnings(e, r, c.params.metric)') == 2  # the series and the trend
	assert "r > 0 && mo.openWaterWarning(e, 'mean', metric)" in app  # not in a single pixel
