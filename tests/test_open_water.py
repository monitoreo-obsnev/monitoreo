"""The fixes of the check of the lagoon of Fuente de Piedra (issue #419): the filter of aerosols and the reflectances below 0
over open water, the coverage of the areas by class, the sums with a part of their days, the breaks with decimal commas
or a first number below 0, and the warnings of one result for the assistant. Without Earth Engine; what gee/core.js
ports is checked in Node with the same cases."""

import datetime as dt
import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import assistant, catalog, classes, cli, coverage, sensors, services
from monitoreo import variable as variables

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
LANDSAT = catalog.find('NDWI', 'Landsat')
TODAY = dt.date(2026, 12, 23)
RAIN = {'index': 'PRECIP', 'sensor': 'TerraClimate', 'metric': 'sum', 'temporal': 'annual', 'season': ['10-01', '05-31'],
        'period': ['2022-10-01', '2025-05-31']}
WINTERS = [('2022-10-01', '2023-06-01'), ('2023-10-01', '2024-06-01'), ('2024-10-01', '2025-06-01')]


def _node(script, **given):
	node = shutil.which('node')
	if not node:
		pytest.skip('needs node')
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, given = ' + json.dumps(given) + ';' + script)
	out = subprocess.run([node, '-e', code], cwd=GEE, capture_output=True, text=True, timeout=60)
	assert out.returncode == 0, out.stderr[-2000:]
	return json.loads(out.stdout)


@pytest.fixture
def caught():
	with warnings.catch_warnings(record=True) as found:
		warnings.simplefilter('always')
		yield found


# The filter of aerosols ----------------------------------------------------------------------------------------------

def test_the_aerosols_filter_removes_the_water_of_landsat(caught):
	assert sensors.conflicts(LANDSAT) == ['aerosols']  # the filter of water is off by default for what measures it
	assert sensors.conflicts(LANDSAT, {'water': True}) == ['water', 'aerosols']
	assert sensors.filters(LANDSAT, {'water': 'auto', 'aerosols': 'auto'}) == {
		'clouds': True, 'water': False, 'snow': True, 'aerosols': False}
	assert sensors.filters(LANDSAT)['aerosols']  # the default does not change: a warning says it
	text, = coverage.filters_warning(LANDSAT, {'water': False})
	assert "quality {'aerosols': false}" in text and '--no-aerosols' in text and 'open water' in text
	assert coverage.filters_warning(LANDSAT, {'water': False, 'aerosols': False}) == []


def test_only_for_the_water_of_landsat():
	assert sensors.conflicts(catalog.find('NDWI', 'Sentinel-2')) == []  # it has no filter of aerosols
	assert sensors.conflicts(catalog.find('NDWI', 'Sentinel-2'), {'water': True}) == ['water']
	assert 'aerosols' not in sensors.conflicts(catalog.find('NDWI', 'Modis'))
	for index in ('NDVI', 'LSWI', 'EVI'):
		assert sensors.conflicts(catalog.find(index, 'Landsat')) == []
	assert sensors.measures('aerosols', {'index': 'ARSL', 'sensor': 'Modis'})


def test_the_app_has_the_same_conflicts():
	entries = [e for e in catalog.variables() if e['sensor'] in ('Landsat', 'Sentinel-2', 'Modis')]
	found = _node('process.stdout.write(JSON.stringify(given.refs.map(function (r) {'
	              'return mo.conflicts(mo.byRef(r), {}); })));', refs=[e['ref'] for e in entries])
	assert found == [sensors.conflicts(e) for e in entries]


# The reflectances below 0 --------------------------------------------------------------------------------------------

class _Data:
	"""An image that notes what is done with it."""
	def __init__(self, done):
		self.done = done

	def __getattr__(self, name):
		def call(*args):
			self.done.append((name, args))
			return self
		return call


def test_only_the_open_water_ndwi_has_dark_water():
	"""The NDWI of MODIS is another index: the water of the leaves."""
	assert [(e['index'], e['sensor']) for e in catalog.variables() if sensors.dark_water(e)] == [
		('NDWI', 'Landsat'), ('NDWI', 'Sentinel-2')]


@pytest.mark.parametrize('index, zero', [('NDWI', True), ('NDVI', False), ('NDSI', False)])
def test_below_0_is_0_only_in_the_open_water_ndwi(monkeypatch, index, zero):
	entry, done = catalog.find(index, 'Landsat'), []

	class Collection:
		def map(self, f):
			f('image')
	monkeypatch.setattr(sensors, 'raw_collection', lambda *a: Collection())
	monkeypatch.setattr(sensors, 'quality_mask', lambda *a: None)
	monkeypatch.setattr(sensors.ee, 'Image', lambda img: _Data(done))
	sensors.collection(entry, None, '2018-03-01', '2018-06-01', {'water': False})
	names = [name for name, _ in done]
	assert ('max' in names) is zero
	if zero:
		assert names.index('max') < names.index('normalizedDifference') and ('max', (0,)) in done


# The coverage of the areas by class ----------------------------------------------------------------------------------

HA = [('full', {0: 60.0, 1: 40.0}), ('part', {0: 20.0, 1: 5.0, classes.NO_DATA: 75.0}), ('none', {classes.NO_DATA: 100.0})]
LEGEND = [(0, 'below 0', {}), (1, '0 or more', {})]


def test_the_areas_say_how_much_of_the_region_has_data():
	ha, cover = classes.split_no_data(HA)
	assert cover == [1.0, 0.25, 0.0] and ha[1] == ('part', {0: 20.0, 1: 5.0})
	rows = classes.rows(ha, LEGEND, None, cover)
	assert [(r['region'], r['ha'], r['percent'], r['coverage']) for r in rows] == [
		('full', 60.0, 60.0, 1.0), ('full', 40.0, 40.0, 1.0), ('part', 20.0, 80.0, 0.25), ('part', 5.0, 20.0, 0.25),
		('none', None, None, 0.0), ('none', None, None, 0.0)]  # not 0 ha without data
	assert 'coverage' not in classes.rows(ha, LEGEND)[0]  # the land covers and the categorical layers, as before
	text = classes.low_coverage([(r, c) for (r, _), c in zip(ha, cover)])
	assert 'part (25 %), none (no data).' in text and 'full' not in text
	assert classes.low_coverage([('full', 0.9), ('empty', None)]) is None


def test_the_app_gives_the_same_coverage():
	features = [{'properties': {'name': n, 'groups': [{'class': c, 'sum': h} for c, h in by.items()]}} for n, by in HA]
	out = _node('var f = mo.splitNoData(given.f), text = mo.lowCoverage(f);'
	            'process.stdout.write(JSON.stringify([mo.areaRows(f, given.legend, {}), text]));',
	            f=features, legend=[list(x) for x in LEGEND])
	ha, cover = classes.split_no_data(HA)
	assert out == [classes.rows(ha, LEGEND, None, cover), classes.low_coverage([(r, c) for (r, _), c in zip(ha, cover)])]


@pytest.fixture
def flooded(monkeypatch):
	"""services.area_by_class of the NDWI cut at 0 without Earth Engine: the hectares HA."""
	class Regions:
		def geometry(self):
			return None
	spec = variables.specs({'index': 'NDWI', 'sensor': 'Landsat', 'metric': 'median',
	                        'period': ['2016-03-01', '2016-05-31'], 'quality': {'water': False, 'aerosols': False}})[0]
	monkeypatch.setattr(services, '_build', lambda *a: (spec, Regions(), 'value', 30.0))
	monkeypatch.setattr(services.classes, 'classify_breaks', lambda value, cuts: 'classes')
	monkeypatch.setattr(services.classes, 'with_no_data', lambda img, kept=None: img)
	monkeypatch.setattr(services.classes, 'hectares', lambda *a: HA)
	monkeypatch.setattr(services.timeseries, 'region_crs', lambda regions: 'EPSG:32630')


def test_area_by_class_warns_and_writes_the_coverage(flooded, caught, tmp_path):
	res = services.area_by_class({'wdpa_id': 68177}, 'NDWI', 'Landsat', '2016-03-01', '2016-05-31', breaks=[0], scale=30,
	                             csv=str(tmp_path / 'a.csv'), chart=str(tmp_path / 'a.png'))
	assert any('part (25 %), none (no data)' in w for w in res['warnings'])
	with open(res['csv'], encoding='utf-8') as f:
		lines = f.read().splitlines()
	assert 'percent,coverage' in lines[0] and 'none,0,below 0,,0.0,,,0.0' in lines[5]
	with open(res['readme'], encoding='utf-8') as f:
		text = ' '.join(f.read().split())
	assert 'coverage: fraction of the area of the feature' in text and 'empty if the feature has no data' in text


# The sums with a part of their days ----------------------------------------------------------------------------------

def test_a_sum_with_a_part_of_its_days_is_named(caught):
	spec, = variables.specs(RAIN)
	assert coverage.partial_sums(spec, WINTERS, 'sum', today=TODAY) == [WINTERS[2]]  # TerraClimate ends in 2024-12
	assert '2024-10-01 to 2025-05-31' in str(caught[-1].message) and 'do not read it as a decrease' in str(caught[-1].message)
	assert coverage.partial_sums(spec, WINTERS, 'mean', today=TODAY) == []
	assert coverage.partial_sums(spec, [('2024-10-01', '2025-01-01'), ('2025-10-01', '2026-06-01')], 'sum',
	                             today=TODAY) == []  # whole (December covers its month), and without any data


def test_a_step_that_is_not_over_and_one_before_the_data(caught):
	era5, = variables.specs(dict(RAIN, sensor='ERA5-Land', season=None, period=['2024-01-01', '2026-12-31']))
	years = [(f'{y}-01-01', f'{y + 1}-01-01') for y in (2024, 2025, 2026)]
	assert coverage.partial_sums(era5, years, 'sum', today=TODAY) == [years[2]]
	start = coverage.dates(catalog.find('PRECIP', 'CHIRPS'))['start']
	y = int(start[:4])
	chirps, = variables.specs(dict(RAIN, sensor='CHIRPS', season=None, period=[f'{y}-01-01', f'{y + 1}-12-31']))
	first = (f'{y - 1}-10-01', f'{y}-06-01')
	assert coverage.partial_sums(chirps, [first], 'sum', today=TODAY) == [first]


def test_the_trends_leave_them_out(monkeypatch, caught):
	spec, = variables.specs(RAIN)
	monkeypatch.setattr(services.timeseries, 'series', lambda *a, steps=None, **k: (
		[{'region': 'x', 'date': d, 'value': 1.0} for d, _ in steps], 4638.0))
	rows, _ = services._seasonal_rows(spec, None, 'annual', 'sum', 'mean', None, None)
	assert [(r['year'], r['value']) for r in rows] == [(2022, 1.0), (2023, 1.0), (2024, None)]
	assert any('it is left out' in str(w.message) for w in caught)
	rows, _ = services._seasonal_rows(spec, None, 'annual', 'mean', 'mean', None, None)
	assert all(r['value'] == 1.0 for r in rows)


def test_the_map_of_the_trend_leaves_them_out(monkeypatch, caught):
	spec, = variables.specs(RAIN)
	monkeypatch.setattr(services.trends.variables, 'collection', lambda *a: 'images')
	monkeypatch.setattr(services.trends.composite, 'reduce_span', lambda col, metric, a, b: (a, b))
	monkeypatch.setattr(services.trends.composite, 'enough', lambda img, *a: img)  # the gaps: tests/test_gaps.py
	years = [y for y, _ in services.trends._yearly_images(spec, None, 4638, 'annual', 0, 'sum')]
	assert years == [2022, 2023]


def test_the_app_names_the_same_sums(caught):
	entry = catalog.find('PRECIP', 'TerraClimate')
	spec, = variables.specs(RAIN)
	found, text = _node(
		"var s = mo.spec({ref: given.ref, period: given.period, season: given.season, metric: 'sum'}); mo.resetNotes();"
		"var out = mo.partialSums(s, given.steps, 'sum', true, given.today);"
		'process.stdout.write(JSON.stringify([out, mo.notes().warnings[0]]));',
		ref=entry['ref'], period=RAIN['period'], season=RAIN['season'], steps=WINTERS, today=TODAY.isoformat())
	assert [tuple(x) for x in found] == coverage.partial_sums(spec, WINTERS, 'sum', left_out=True, today=TODAY)
	assert text == str(caught[-1].message)


# The breaks ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('text, breaks', [('0.1, 0.2', [0.1, 0.2]), ('0,1; 0,2', [0.1, 0.2]), ('-0,1;0,1', [-0.1, 0.1]),
                                          ('1500;2000', [1500, 2000]), ('1500, 2000;2500', [1500, 2000, 2500]), ('0.1;0.2', [0.1, 0.2]), ('-0.1,0.1', [-0.1, 0.1])])
def test_breaks_with_decimal_commas(text, breaks):
	assert classes.check_breaks(text) == breaks
	assert _node('process.stdout.write(JSON.stringify(mo.checkBreaks(given.t)));', t=text) == breaks


def test_a_first_break_below_0_in_the_command_line():
	assert cli._list_args(['areas', '--breaks', '-0.1,0.1', '--no-water']) == ['areas', '--breaks=-0.1,0.1', '--no-water']
	assert cli._list_args(['areas', '--breaks', '-.5']) == ['areas', '--breaks=-.5']
	assert cli._list_args(['areas', '--breaks', '1,2']) == ['areas', '--breaks', '1,2']
	assert cli._list_args(['areas', '--breaks', '--trend']) == ['areas', '--breaks', '--trend']  # its own error


# The assistant -------------------------------------------------------------------------------------------------------

def test_the_warnings_are_of_their_result():
	assert 'of this result only' in assistant.warnings_text(['x']) and assistant.warnings_text([]) == ''


def test_the_hint_of_the_map_is_all_in_spanish():
	page = os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html')
	with open(page, encoding='utf-8') as f:
		text = f.read()
	for hint in ('the value of a pixel and its time series', 'the value of the variable at a pixel and its time series',
	             'the time series of a pixel'):
		assert f"'{hint}': '" in text
