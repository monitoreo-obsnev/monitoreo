"""The chlorophyll-a: the Chl-a of Sentinel-2, whose formula is calibrated only for the small high-mountain lakes of Sierra
Nevada, has data only on water (sensors.water_only_mask) and a warning outside them (services.valid_area_warning), in the
package and in the core of the Earth Engine app (in Node); the filter of water is off by default for the variables that
measure water (sensors.defaults); and the names and dates of the catalog. Without Earth Engine; with it (EE_PROJECT), the
Bay of Malaga and a lake of Sierra Nevada."""

import json
import os
import re
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, coverage, recipe, report, sensors, services, warnings_es
from monitoreo import variable as variables

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
CHLA = catalog.find('Chl-a', 'Sentinel-2')
WATER = [e for e in catalog.variables() if sensors.measures('water', e)]
SEA = {'bbox': [-4.45, 36.55, -4.35, 36.65]}
LAKE = {'bbox': [-3.3305, 37.0535, -3.3270, 37.0555]}  # La Caldera
POINTS = {(-3.3288, 37.0545): True, (-3.31, 37.05): True, (-4.4, 36.6): False, (-3.6, 37.18): False, (-3.329, 40): False}


def _node(script, given=None):
	node = shutil.which('node')
	if not node:
		pytest.skip('no Node')
	code = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
	        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
	        'var mo = global.MonitorEO, given = ' + json.dumps(given) + ';' + script)
	out = subprocess.run([node, '-e', code], cwd=GEE, capture_output=True, text=True, timeout=60)
	assert out.returncode == 0, out.stderr[-2000:]
	return json.loads(out.stdout)


# The filter of water -------------------------------------------------------------------------------------------------

def test_the_filter_of_water_is_off_for_what_measures_it():
	assert {e['index'] for e in WATER} == {'NDWI', 'Chl-a', 'NDCI', 'WAVI'}
	for e in catalog.variables():
		if sensors.fixed_filters(e) is not None:
			continue
		assert sensors.defaults(e)['water'] is not sensors.measures('water', e), e['index']
		assert sensors.filters(e) == sensors.filters(e, {'water': 'auto'}), e['index']
	for e in WATER:
		assert not sensors.filters(e)['water'] and 'water' not in sensors.conflicts(e)
	assert sensors.filters(CHLA, {'water': True})['water'] and sensors.filters(CHLA, {'water': 'permanent'})['water']
	assert sensors.filters(CHLA, {'snow': False})['snow'] is False  # another option does not turn it on
	assert not sensors.filters(CHLA, {'snow': False})['water']
	assert sensors.QUALITY['water'] is True  # that of the others


@pytest.mark.parametrize('given, on', [(None, False), ({}, False), ({'snow': False}, False), ({'water': True}, True),
                                       ({'water': 'qa'}, True), ({'water': False}, False)])
def test_the_spec_keeps_it(given, on):
	spec = variables.specs({'index': 'NDWI', 'sensor': 'Sentinel-2', 'metric': 'mean', 'quality': given or {},
	                        'period': ['2021-06-01', '2021-08-31']})[0]
	assert sensors.filters(variables.entry_of(spec), spec['quality'])['water'] is on
	other = variables.specs({'index': 'NDVI', 'sensor': 'Sentinel-2', 'metric': 'mean', 'quality': given or {},
	                         'period': ['2021-06-01', '2021-08-31']})[0]
	assert sensors.filters(variables.entry_of(other), other['quality'])['water'] is not ((given or {}).get('water') is False)


def test_the_app_has_the_same_defaults():
	refs = [e['ref'] for e in catalog.variables()]
	for quality in ({}, {'snow': False}, {'water': True}, {'water': 'auto'}):
		found = _node('process.stdout.write(JSON.stringify(given.refs.map(function (r) {'
		              'return mo.filters(mo.byRef(r), given.q); })));', {'refs': refs, 'q': quality})
		assert found == [sensors.filters(e, quality) for e in catalog.variables()], quality


def test_the_reports_say_that_the_water_is_kept():
	assert report._discarded(catalog.find('NDWI', 'Sentinel-2'), None).endswith('(not the water, which NDWI measures)')
	assert 'which NDWI' not in report._discarded(catalog.find('NDWI', 'Sentinel-2'), {'water': True})
	assert 'the land (an NDWI of 0 or less) has no data' in report._discarded(CHLA, None)
	assert 'not the water' not in report._discarded(catalog.find('NDVI', 'Sentinel-2'), None)


# The land ------------------------------------------------------------------------------------------------------------

class _Band:
	def __init__(self, name):
		self.name = name

	def gt(self, other):
		return f'{self.name} > {other.name}'


class _Image:
	def select(self, name):
		return _Band(name)


def test_only_the_water_has_data():
	"""Compared, not a normalized difference, which gives no data where a band is below 0 (clear water)."""
	assert sensors.water_only_mask(CHLA, _Image()) == 'B3 > B8'
	assert [e['ref'] for e in catalog.variables() if e.get('water_only')] == [CHLA['ref']]
	for e in catalog.variables():
		if e is not CHLA and e['ref'] != CHLA['ref']:
			assert sensors.water_only_mask(e, None) is None
	assert 'mcfeeters1996' in CHLA['references']
	assert _node("var band = function (n) { return {n: n, gt: function (o) { return n + ' > ' + o.n; }}; };"
	             "process.stdout.write(JSON.stringify([given, 31].map(function (r) {"
	             "return mo.waterOnlyMask(mo.byRef(r), {select: band}); })));", CHLA['ref']) == ['B3 > B8', None]


# The warning ---------------------------------------------------------------------------------------------------------

def test_the_warning_outside_sierra_nevada(monkeypatch):
	asked = []

	def inside(region, ring):
		asked.append(region)
		return region == LAKE
	monkeypatch.setattr(services, '_inside', inside)
	args = {'region': SEA, 'variable': 'Chl-a', 'sensor': 'Sentinel-2'}
	text, = services.valid_area_warnings(args)
	assert text == ('Chl-a of Sentinel-2 is calibrated only for the small high-mountain lakes of Sierra Nevada (Spain): '
	                'elsewhere its values are not chlorophyll. At sea, use Chl-a (Modis); in other lakes, reservoirs and '
	                'lagoons, NDCI (Sentinel-2), an index and not a concentration.')
	assert services.valid_area_warnings(dict(args, region=LAKE)) == []
	assert services.valid_area_warnings({'region': SEA, 'ref': CHLA['ref']}) == [text]
	both = {'region': SEA, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'other_variable': 'Chl-a',
	        'other_sensor': 'Sentinel-2'}
	assert services.valid_area_warnings(both) == [text]
	assert services.valid_area_warnings(dict(args, other_variable='Chl-a', other_sensor='Sentinel-2')) == [text]  # once
	# those of a condition of where, named, and of the zones
	condition = {'variable': 'Chl-a', 'sensor': 'Sentinel-2', 'min': 2}
	ndci = {'region': SEA, 'variable': 'NDCI', 'sensor': 'Sentinel-2'}
	label = 'where, the condition on Chl-a (Sentinel-2): '
	assert services.valid_area_warnings(dict(ndci, where=[condition])) == [label + text]
	assert warnings_es.spanish(label + text).startswith('where, la condición sobre Chl-a')
	assert services.valid_area_warnings(dict(ndci, zones=dict(condition, breaks=[1, 2]))) == [text]
	assert services.valid_area_warnings(dict(ndci, region=LAKE, where=[condition])) == []
	del asked[:]
	for index, sensor in (('Chl-a', 'Modis'), ('NDCI', 'Sentinel-2'), ('NDVI', 'Sentinel-2')):
		assert services.valid_area_warnings({'region': SEA, 'variable': index, 'sensor': sensor}) == []
	assert services.valid_area_warnings({'region': SEA}) == [] and asked == []  # Earth Engine is not asked for them


def test_it_warns_when_the_region_cannot_be_checked(monkeypatch):
	assert services._inside(None, CHLA['valid_area']['polygon']) is False

	def fails(region):
		raise ValueError('no region')
	monkeypatch.setattr(services.areas, 'region', fails)
	assert services._inside(LAKE, CHLA['valid_area']['polygon']) is False


def test_the_results_have_it(monkeypatch):
	monkeypatch.setattr(services, '_inside', lambda region, ring: region == LAKE)

	@services._cited
	def fake(region=None, variable=None, sensor=None):
		return {'mean': 1}
	with warnings.catch_warnings(record=True) as w:
		warnings.simplefilter('always')
		out = fake(SEA, 'Chl-a', 'Sentinel-2')
	assert len(out['warnings']) == 1 and 'not chlorophyll' in out['warnings'][0]
	assert any(issubclass(x.category, coverage.ValidAreaWarning) for x in w)
	assert issubclass(coverage.ValidAreaWarning, coverage.DataDatesWarning)  # shown by the command line
	assert not fake(LAKE, 'Chl-a', 'Sentinel-2').get('warnings')


def test_a_transect_is_checked_by_its_line(monkeypatch):
	monkeypatch.setattr(services.ee.Geometry, 'LineString', lambda coords: ('line', coords))
	line = [[-3.3300, 37.0540], [-3.3275, 37.0550]]
	assert services._place({'line': line, 'region': None}) == ('line', line)
	assert services._place({'region': SEA}) == SEA
	monkeypatch.setattr(services, '_inside', lambda place, ring: place == ('line', line))
	args = {'variable': 'Chl-a', 'sensor': 'Sentinel-2'}
	assert services.valid_area_warnings(dict(args, line=line)) == []
	assert len(services.valid_area_warnings(dict(args, line=[[-4.4, 36.6], [-4.3, 36.6]]))) == 1


def test_an_image_without_answer_notes_it(monkeypatch):
	"""composite_image (R, rgee, geemap) and thumbnail give no dictionary: noted for coverage.noted; none with rgb."""
	monkeypatch.setattr(services, '_inside', lambda region, ring: False)
	monkeypatch.setattr(services, '_build', lambda *a, **k: (None, 'regions', 'image', 20))
	for rgb, n in ((False, 1), (True, 0)):
		with warnings.catch_warnings():
			warnings.simplefilter('ignore')
			out, found = coverage.noted(services.composite_image, SEA, 'Chl-a', 'Sentinel-2', '2025-04-01', '2025-04-30',
			                            rgb=rgb)
		assert out == ('image', 'regions') and len(found) == n
	source = open(os.path.join(GEE, '..', 'src', 'monitoreo', 'notebook.py'), encoding='utf-8').read()
	assert source.count('services.warn_valid_area(') == 3


def test_a_recipe_makes_again_the_files_with_land():
	old = variables.specs({'index': 'Chl-a', 'sensor': 'Sentinel-2', 'metric': 'mean', 'quality': {'water': 'auto'},
	                       'period': ['2021-06-01', '2021-08-31']})[0]
	assert 'water_only' in recipe.spec_key(old)
	assert 'water_only' not in recipe.spec_key(dict(old, index='NDCI'))


def test_the_panel_checks_the_line_and_where():
	ui = open(os.path.join(GEE, 'ui.js'), encoding='utf-8').read()
	assert ui.count('noteValidAreas(e, ') == 3  # its definition, ready() and the profile along a line
	assert 'noteValidAreas(e, d.valid)' in ui and 'noteValidAreas(e, state.validAreas)' in ui


def test_a_recipe_has_it(monkeypatch):
	monkeypatch.setattr(services, '_inside', lambda region, ring: region == LAKE)
	specs = variables.specs({'index': 'Chl-a', 'sensor': 'Sentinel-2', 'metric': ['mean', 'max'],
	                         'period': ['2021-06-01', '2021-08-31']})

	def found(geometry, grids=('study',)):
		with coverage.collect() as notes, warnings.catch_warnings():
			warnings.simplefilter('ignore')
			services._recipe_warnings(recipe.Plan({}, specs, dict.fromkeys(grids), 'x', geometry=geometry))
		return notes.warnings
	assert len(found(SEA)) == 1 and 'not chlorophyll' in found(SEA)[0]
	assert found(LAKE) == [] and len(found(LAKE, ('study', 'ecoregion'))) == 1


def test_the_app_warns_as_the_package():
	found = _node('process.stdout.write(JSON.stringify(given.refs.map(function (r) { return ['
	              'mo.validAreaWarning(mo.byRef(r), false), mo.validAreaWarning(mo.byRef(r), true)]; })));',
	              {'refs': [e['ref'] for e in catalog.variables()]})
	assert found == [[services.valid_area_warning(e, False), None] for e in catalog.variables()]


def test_the_points_of_the_field_app():
	found = _node('var e = mo.byRef(given.ref); process.stdout.write(JSON.stringify(given.p.map(function (p) {'
	              'return mo.pointInValidArea(e, p[0], p[1]); })));', {'ref': CHLA['ref'], 'p': list(map(list, POINTS))})
	assert found == list(POINTS.values())
	app = open(os.path.join(GEE, '..', 'campo', 'app', 'src', 'main', 'assets', 'www', 'app.js'), encoding='utf-8').read()
	assert app.count('placeWarnings(e, [p])') == 4  # the value, the series, the trend and the layer


def test_the_warnings_in_spanish():
	text = warnings_es.spanish(services.valid_area_warning(CHLA, False))
	assert text.startswith('Chl-a de Sentinel-2 solo está calibrada') and 'no son clorofila' in text
	for index, sensor in (('NDWI', 'Landsat'), ('NDCI', 'Sentinel-2')):
		sea = services.sea_warning({'region': {'sea': 'Alboran Sea'}, 'variable': index, 'sensor': sensor})
		assert 'may cover a sea only in part' in sea and 'of the land:' not in sea and 'Chl-a (Modis)' in sea
		assert warnings_es.spanish(sea).startswith(f'{index} de {sensor} puede cubrir solo una parte de un mar')


# The catalog ---------------------------------------------------------------------------------------------------------

def test_the_catalog_names_and_dates():
	text = json.dumps(catalog.load(), ensure_ascii=False)
	assert not re.search('chlorophylla', text, re.I)
	for e in catalog.variables():
		if e['index'] == 'Chl-a':
			assert e['vname_en'] == 'Chlorophyll-a concentration'
	for col, last in (('MODIS-Aqua', '2025-11-30'), ('MODIS-Terra', '2025-11-29')):
		e = catalog.find('Chl-a', 'Modis', f'NASA/OCEANDATA/{col}/L3SMI')
		assert e['dr'].endswith(last.replace('-', '/'))
	ring = CHLA['valid_area']['polygon']
	assert ring[0] == ring[-1] and len(ring) > 10


# With Earth Engine ---------------------------------------------------------------------------------------------------

@pytest.mark.ee
def test_the_bay_of_malaga_and_a_lake():
	services.init(os.environ.get('EE_PROJECT'))
	land = {'bbox': [-4.60, 36.68, -4.55, 36.72]}  # hills north of Malaga
	out = services.region_stats(land, 'Chl-a', 'Sentinel-2', '2025-04-01', '2025-04-30')
	assert any('not chlorophyll' in w for w in out['warnings'])
	assert not services._inside(SEA, CHLA['valid_area']['polygon'])
	assert services._inside(LAKE, CHLA['valid_area']['polygon'])
