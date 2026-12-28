"""The sum of the variables whose images each cover several days (the ET and the LE of MODIS, 8 days: sensors.image_days),
and the sums that the pixel filters leave incomplete (coverage.mark_partial), in the package and in the Earth Engine app;
those marked ee, with Earth Engine (EE_PROJECT set)."""
import json
import os
import re
import shutil
import subprocess

import pytest

from monitoreo import catalog, composite, control, coverage, sensors, services, timeseries, warnings_es
from monitoreo import variable as variables

pytestmark = pytest.mark.filterwarnings('ignore')
GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
OFF = {'clouds': False, 'water': False, 'snow': False, 'aerosols': False}
YEARS = [('2019-01-01', '2020-01-01'), ('2020-01-01', '2021-01-01')]
ROWS = [{'region': 'a', 'date': '2019-01-01', 'value': 5.0, 'observed': 0.7},
        {'region': 'b', 'date': '2019-01-01', 'value': 6.0, 'observed': 0.95},
        {'region': 'a', 'date': '2020-01-01', 'value': 7.0, 'observed': 1.0},
        {'region': 'b', 'date': '2020-01-01', 'value': None, 'observed': None}]
needs_ee = [pytest.mark.ee, pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')]
PICOS = {'bbox': [-4.95, 43.15, -4.80, 43.25]}  # a box in the Picos de Europa, with clouds most of the year


def _spec(index='ET', sensor='Modis', metric='sum', period=('2019-01-01', '2020-12-31'), **more):
	return variables.specs(dict({'index': index, 'sensor': sensor, 'metric': metric, 'period': list(period)}, **more))[0]


def _app(code, given):
	"""The JSON of the variable out of CODE, run with the core of the app (mo) and GIVEN."""
	node = shutil.which('node')
	if not node:
		pytest.skip('needs node')
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        f'var mo = global.MonitorEO, given = {json.dumps(given)}, out; mo.resetNotes(); {code}'
	        'process.stdout.write(JSON.stringify(out));')
	done = subprocess.run([node, '-e', code], cwd=GEE, capture_output=True, text=True, encoding='utf-8', timeout=60)
	assert done.returncode == 0, done.stderr[-2000:]
	return json.loads(done.stdout)


def _of(spec):
	return {'ref': variables.entry_of(spec)['ref'], 'period': spec['period'], 'metric': spec['metric'],
	        'quality': spec.get('quality') or {}}


def test_the_days_of_the_images_and_whether_they_are_totals():
	assert sensors.image_days(catalog.find('ET', 'Modis')) == (8, True)
	assert sensors.image_days(catalog.find('LE', 'Modis')) == (8, False)
	several = [(e['index'], e['sensor']) for e in catalog.variables() if sensors.image_days(e)]
	assert sorted(several) == [('ET', 'Modis'), ('LE', 'Modis')]  # not those whose images are of a day or a month
	refs = [e['ref'] for e in catalog.variables()]
	found = _app('out = given.map(function (r) { return mo.imageDays(mo.byRef(r)); });', refs)
	assert found == [list(d) if d else None for d in map(sensors.image_days, catalog.variables())]


def test_the_unit_of_the_sums_is_that_of_a_total():
	for index, total, udunits in (('ET', '[kg/m²]', 'kg m-2'), ('LE', '[J/m²]', 'J m-2')):
		assert services._unit(_spec(index)) == total
		assert variables.describe(_spec(index))['udunits'] == udunits
		assert services._unit(_spec(index, metric='mean')) == catalog.find(index, 'Modis')['unit']
	assert _app("out = given.map(function (r) { return ['sum', 'mean'].map(function (m) { return mo.unitOf(mo.byRef(r), m); "
	            '}); });', [catalog.find(i, 'Modis')['ref'] for i in ('ET', 'LE')]) == [
		['[kg/m²]', '[kg/m²/8 days]'], ['[J/m²]', '[J/m²/day]']]


def test_the_gap_filled_images_have_no_filter_of_clouds():
	for index in ('ET', 'LE'):
		for metric in ('sum', 'mean', 'max'):
			spec = _spec(index, metric=metric)
			assert not any(sensors.filters(variables.entry_of(spec), {'clouds': True}).values())
			assert variables.filtered_sum(spec) == []
	assert variables.filtered_sum(_spec('NDVI')) == ['clouds', 'water', 'snow', 'aerosols']
	assert variables.filtered_sum(_spec('NDVI', quality=OFF)) == [] == variables.filtered_sum(_spec('NDVI', metric='mean'))
	assert variables.filtered_sum(_spec('PRECIP', 'CHIRPS')) == []


def test_the_pixel_filters_of_a_sum_are_those_of_the_app():
	specs = [_spec(i, s, quality=q) for i, s in (
		('NDVI', 'Modis'), ('NDVI', 'Sentinel-2'), ('NDVI', 'Landsat'), ('LST', 'Modis'), ('ET', 'Modis'), ('LAI', 'Modis'),
		('NDWI', 'Modis'), ('PRECIP', 'CHIRPS')) for q in (
			{}, OFF, {'water': 'permanent'}, dict(OFF, scene_clouds=20), {'scene_clouds': 100})]
	assert _app('out = given.map(function (g) { return mo.filteredSum(mo.spec(g)); });', [_of(s) for s in specs]) == [
		variables.filtered_sum(s) for s in specs]


def test_a_sum_by_days_of_images_of_eight_days_is_refused():
	for index in ('ET', 'LE'):
		spec = _spec(index)
		with pytest.raises(ValueError, match='covers 8 days, so it has no sum by day'):
			variables.check_step(spec, 'daily', 'sum')
		variables.check_step(spec, 'daily', 'mean')
		for step in ('16-day', 'monthly', 'annual'):
			variables.check_step(spec, step, 'sum')
	with pytest.raises(ValueError) as error:
		composite.check_step('sum', 'daily', catalog.find('ET', 'Modis'))
	assert _app("try { mo.checkStep('sum', 'daily', mo.byRef(given)); } catch (e) { out = e.message; }",
	            catalog.find('ET', 'Modis')['ref']) == str(error.value)
	composite.check_step('sum', 'daily', catalog.find('PRECIP', 'CHIRPS'))


@pytest.mark.parametrize('left_out', [False, True])
@pytest.mark.parametrize('left', [[], [YEARS[1]]])
def test_a_sum_without_all_its_images_is_marked(left_out, left):
	spec = _spec('NDVI')
	with coverage.collect() as notes:
		rows = coverage.mark_partial(spec, ROWS, YEARS, {a for a, _ in left}, left_out)
	marked = [r.get('partial', False) for r in rows]
	assert marked == [True, False, bool(left), bool(left)]  # 0.95 of the images is enough
	assert [r['value'] for r in rows] == ([None, 6.0, None if left else 7.0, None] if left_out else [5.0, 6.0, 7.0, None])
	assert ROWS[0]['value'] == 5.0 and 'partial' not in ROWS[0]  # those given are as they were
	text, = notes.warnings
	assert text.startswith('The sum of NDVI (Modis) over 2019-01-01 to 2019-12-31 adds only a part of its images in some '
	                       'regions (70% of those of each pixel in the lowest): the pixel filters (clouds, water, snow, '
	                       'aerosols) removed the others')
	assert ('it is left out.' in text) == left_out
	spanish = warnings_es.spanish(text)
	assert spanish.startswith('La suma de NDVI (Modis) de 2019-01-01 a 2019-12-31 solo suma una parte de sus imágenes en '
	                          'algunas regiones (el 70 %')
	assert ('se deja fuera' in spanish) == left_out
	given = {'spec': _of(spec), 'rows': ROWS, 'steps': YEARS, 'left': left, 'out': left_out}
	assert _app('out = [mo.markPartial(mo.spec(given.spec), given.rows, given.steps, given.left, given.out), '
	            'mo.notes().warnings];', given) == [rows, list(notes.warnings)]


def test_the_scenes_left_out_by_their_clouds_count_as_missing():
	spec = _spec('NDVI', 'Landsat', quality=dict(OFF, scene_clouds=20))
	assert variables.filtered_sum(spec) == ['scene_clouds']
	with coverage.collect() as notes:
		coverage.filtered_warning(spec)
	assert 'the pixel filter (clouds of the scene)' in notes.warnings[0]
	assert 'el filtro por píxel (nubes de la escena) quitó' in warnings_es.spanish(notes.warnings[0])


def test_a_daily_sum_names_its_days():
	with coverage.collect() as notes:
		coverage.mark_partial(_spec('NDVI', 'Sentinel-2'), [dict(ROWS[0], date='2019-05-03')], [])
	assert 'over 2019-05-03 to 2019-05-03 adds only' in notes.warnings[0] and warnings_es.spanish(notes.warnings[0])


def test_the_app_refuses_the_days_of_a_sum_whose_spec_has_another_metric():
	spec = _of(_spec(metric='mean'))
	assert 'covers 8 days' in _app(
		"try { mo.dailyDays(mo.spec(given), null, 'sum'); } catch (e) { out = e.message; }", spec)


def test_the_difference_with_the_control_of_an_incomplete_sum_is_marked():
	rows = [{'region': 'affected', 'date': '2019-01-01', 'value': 5.0, 'n_images': 3},
	        {'region': 'control', 'date': '2019-01-01', 'value': 6.0, 'n_images': 3, 'partial': 1}]
	assert control.difference_rows(rows)[0]['partial'] == 1
	assert _app('out = mo.ringDifference(given)[0].partial;', rows) == 1
	assert 'partial' not in control.difference_rows([dict(r, partial=None) for r in rows])[0]


def test_the_rows_of_a_whole_sum_stay_as_they_are():
	rows = [{'region': 'a', 'date': '2019-01-01', 'value': 5.0}]
	with coverage.collect() as notes:
		assert coverage.mark_partial(_spec(), rows, YEARS) == rows
	assert not notes.warnings


def test_the_maps_of_a_filtered_sum_have_a_warning():
	for spec, texts in ((_spec('NDVI'), 1), (_spec(), 0), (_spec('NDVI', metric='mean'), 0), (_spec('NDVI', quality=OFF), 0)):
		for left_out in (False, True):
			with coverage.collect() as notes:
				coverage.filtered_warning(spec, left_out)
			assert len(notes.warnings) == texts, spec
			for text in notes.warnings:
				assert ('more than 5% of the images' in text) == left_out
				assert not re.search(r'\bthe\b', warnings_es.spanish(text))
			assert _app('mo.filteredWarning(mo.spec(given[0]), given[1]); out = mo.notes().warnings;',
			            [_of(spec), left_out]) == list(notes.warnings)


def test_the_images_not_filled_yet_are_provisional():
	last = catalog.load()['collections']['MODIS/061/MOD16A2GF']['end']
	after = f'{int(last[:4]) + 1}-01-01'  # its last image ends with the year
	for index in ('ET', 'LE'):
		for metric in ('mean', 'sum'):
			for end, texts in ((f'{last[:4]}-12-31', 0), (after, 1)):
				spec = _spec(index, metric=metric, period=('2019-01-01', end))
				with coverage.collect() as notes:
					coverage.not_filled_warning(spec, variables.entry_of(spec))
				assert len(notes.warnings) == texts, end
				for text in notes.warnings:
					assert f'from {after} on are provisional' in text
					assert f'desde el {after} son provisionales' in warnings_es.spanish(text)
				assert _app('mo.notFilledWarning(mo.spec(given)); out = mo.notes().warnings;', _of(spec)) == list(notes.warnings)
	spec = _spec('NDVI', period=('2019-01-01', after))
	assert coverage.not_filled_warning(spec, variables.entry_of(spec)) is None


def test_a_comparison_of_filtered_sums_asks_for_whole_steps():
	"""services._whole: the maps of a comparison are, on each pixel, without the years with images missing."""
	spec = _spec('NDVI')
	assert services._whole(spec, 'annual').get('whole') is True
	assert not services._whole(spec, 'period').get('whole')
	assert not services._whole(_spec(), 'annual').get('whole')
	assert not services._whole(_spec('NDVI', metric='mean'), 'annual').get('whole')


# With Earth Engine ----------------------------------------------------------------------------------------------------

class TestEarthEngine:
	pytestmark = needs_ee

	@pytest.fixture(scope='class', autouse=True)
	def connect(self):
		services.init()

	def _series(self, index, step, metric='sum', period=('2019-01-01', '2020-12-31'), sensor='Modis', **more):
		return services.time_series(PICOS, index, sensor, *period, step=step, metric=metric, **more)['rows']

	def _raw(self, index, year):
		"""The total of YEAR from the images of MOD16A2GF, added here: of each one, its days (8; 5 or 6 the last one)."""
		import ee
		entry = catalog.find(index, 'Modis')
		region = ee.Geometry.Rectangle(PICOS['bbox'], None, False)
		col = ee.ImageCollection('MODIS/061/MOD16A2GF').filterDate(f'{year}-01-01', f'{year + 1}-01-01').select(index)
		last = 6 if year % 4 == 0 else 5
		images = col.toList(50)
		assert images.size().getInfo() == 46
		days = [1 if index == 'ET' else 8] * 45 + [1 if index == 'ET' else last]
		total = ee.ImageCollection([ee.Image(images.get(i)).updateMask(ee.Image(images.get(i)).lte(32700)).multiply(d)
		                            for i, d in enumerate(days)]).sum().multiply(0.1 if index == 'ET' else 10000)
		assert entry['unit'] in ('[kg/m²/8 days]', '[J/m²/day]')
		grid = ee.Image(images.get(0)).projection()
		return total.reduceRegion(ee.Reducer.mean(), region, crs=grid, maxPixels=1e9).values().get(0).getInfo()

	@pytest.mark.parametrize('index', ['ET', 'LE'])
	def test_the_sum_of_a_year_is_that_of_all_its_images_and_of_its_months(self, index):
		years = self._series(index, 'annual')
		for row, year in zip(years, (2019, 2020)):
			assert row['value'] == pytest.approx(self._raw(index, year), rel=5e-3) and row['n_images'] == 46
			assert 'partial' not in row
		months = self._series(index, 'monthly')
		assert sum(r['value'] for r in months[:12]) == pytest.approx(years[0]['value'], rel=1e-4)
		assert sum(r['value'] for r in months[12:]) == pytest.approx(years[1]['value'], rel=1e-4)

	def test_the_sum_of_a_month_has_its_days(self):
		"""May 2020: the images of 30 April (7 of its days), 8, 16 and 24 May; not only those that begin in it."""
		month = self._series('ET', 'monthly', period=('2020-05-01', '2020-05-31'))[0]
		images = self._series('ET', 'daily', 'mean', ('2020-04-30', '2020-05-31'))
		assert [r['date'][5:] for r in images] == ['04-30', '05-08', '05-16', '05-24']
		want = sum(r['value'] * d / 8 for r, d in zip(images, (7, 8, 8, 8)))
		assert month['value'] == pytest.approx(want, rel=1e-3) and month['n_images'] == 4

	def test_the_map_of_the_sum_is_that_of_the_series(self):
		years = self._series('ET', 'annual')
		for temporal, want in (('annual', (years[0]['value'] + years[1]['value']) / 2),
		                       ('period', years[0]['value'] + years[1]['value'])):
			stats = services.region_stats(PICOS, 'ET', 'Modis', '2019-01-01', '2020-12-31', metric='sum', temporal=temporal)
			assert stats['rows'][0]['mean'] == pytest.approx(want, rel=1e-2), temporal

	def test_a_filtered_sum_says_its_images_and_leaves_the_analyses(self):
		with coverage.collect() as notes:
			rows = self._series('NDVI', 'annual')
		assert all(0 < r['observed'] < 0.95 and r['partial'] and r['value'] for r in rows)
		assert any('adds only a part of its images' in t for t in notes.warnings)
		off = self._series('NDVI', 'annual', quality=OFF)
		assert all('observed' not in r and 'partial' not in r for r in off)
		assert all(a['value'] < b['value'] for a, b in zip(rows, off))
		spec = _spec('NDVI', period=('2017-01-01', '2020-12-31'))
		import ee
		region = ee.FeatureCollection([ee.Feature(ee.Geometry.Rectangle(PICOS['bbox'], None, False), {'name': 'r'})])
		left, _ = services._seasonal_rows(spec, region, 'annual', 'sum', 'mean', None, None)
		assert len(left) == 4 and all(r['value'] is None for r in left)
