"""The EVI of Sentinel-2 and Landsat has no data where its denominator (NIR + 6 red - 7.5 blue + 1) is below
min_denominator (sensors.denominator_mask): on bright targets that the pixel filters miss it reaches 0 and below, and
the mean EVI of the whole Sierra Nevada, 17 November to 2 December 2021, was -209 million. The CLre, the CLreB7 and
the MSI, ratios to one reflectance, have none where it is below 0.01 (dark pixels), nor the NDCI where B5 + B4 is below
0.02 (clear, dark water). Without Earth Engine: the
catalog, the formula on the reflectances of those pixels, the mask of the package and that of gee/core.js (in Node).
With it (EE_PROJECT): the glacial lakes on one of those days."""

import json
import os
import re
import shutil
import subprocess

import pytest

from monitoreo import catalog, sensors, services
from monitoreo import variable as variables

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
EVIS = [catalog.find('EVI', 'Sentinel-2'), catalog.find('EVI', 'Landsat')]
RATIOS = [catalog.find(i, s) for i, s in (('CLre', 'Sentinel-2'), ('CLreB7', 'Sentinel-2'), ('MSI', 'Sentinel-2'),
                                        ('MSI', 'Landsat'))]
NDCI = catalog.find('NDCI', 'Sentinel-2')
ROLES = {'B2': 'blue', 'B4': 'red', 'B8': 'nir', 'blue': 'blue', 'red': 'red', 'nir': 'nir'}
# (blue, red, nir), surface reflectance. The snow: pixels of Sentinel-2 of Sierra Nevada, in the shadow of the relief
# (SCL 2) and in a cloud (SCL 8), whose denominator is exactly 0 (24, 26 and 29 November 2021)
SNOW = [(0.8628, 0.7840, 0.7670), (0.2798, 0.1576, 0.1529), (0.3104, 0.1888, 0.1952), (0.1922, 0.0620, 0.0695)]
SNOW_BELOW_0 = (0.3300, 0.1950, 0.1700)  # a denominator of -0.135: an EVI of 0.46, as that of vegetation
SURFACES = {'grass': (0.03, 0.03, 0.60), 'forest': (0.02, 0.02, 0.25), 'soil': (0.10, 0.20, 0.28),
            'water': (0.05, 0.03, 0.01)}


def _compute(expression, reflectance):
	values = dict(zip(('blue', 'red', 'nir'), reflectance))
	return eval(expression, {}, {name: values[role] for name, role in ROLES.items()})


@pytest.mark.parametrize('entry', EVIS, ids=lambda e: e['sensor'])
def test_the_denominator_is_that_of_the_formula(entry):
	assert entry['min_denominator'] == 0.5
	ft = re.sub(r'\s', '', entry['ft'])
	assert '/(' + re.sub(r'\s', '', entry['denominator']) + ')' in ft
	for name, r in SURFACES.items():  # they keep their EVI
		assert _compute(entry['denominator'], r) >= entry['min_denominator'], name
		assert -0.2 <= _compute(entry['ft'], r) <= 1, name
	for r in SNOW:
		assert abs(_compute(entry['denominator'], r)) < 1e-12
	assert _compute(entry['denominator'], SNOW_BELOW_0) < 0 and 0.4 < _compute(entry['ft'], SNOW_BELOW_0) < 0.5


@pytest.mark.parametrize('entry', RATIOS, ids=lambda e: f"{e['index']} {e['sensor']}")
def test_the_ratios_need_a_reflectance_of_0_01(entry):
	assert entry['min_denominator'] == 0.01
	assert re.search(r'/ ' + entry['denominator'] + r'( - 1)?$', entry['ft'])
	spec = variables.specs({'index': entry['index'], 'sensor': entry['sensor'], 'metric': 'mean',
	                        'period': ['2021-06-01', '2021-08-31']})[0]
	assert 'below 0.01' in variables.describe(spec)['note']


def test_the_ndci_needs_a_mean_reflectance_of_0_01():
	assert NDCI['ft'] == 'N(B5,B4)' and NDCI['denominator'] == 'B5 + B4' and NDCI['min_denominator'] == 0.02
	spec = variables.specs({'index': 'NDCI', 'sensor': 'Sentinel-2', 'metric': 'mean',
	                        'period': ['2021-06-01', '2021-08-31']})[0]
	assert 'below 0.02' in variables.describe(spec)['note']


def test_every_ratio_without_a_bound_has_it():
	"""A formula divided by bands needs it, but the WAVI, whose denominator is at least 0.5."""
	ratios = {e['ref'] for e in catalog.variables() if re.search(r'/ *\(?[A-Za-z]', e['ft'])}
	have = {e['ref'] for e in catalog.variables() if e.get('min_denominator') is not None}
	assert have == {20, 23, 31, 158, 160, 165, 166} and NDCI['ref'] == 31 and ratios - have == {catalog.find('WAVI', 'Sentinel-2')['ref']}
	assert sensors.denominator_mask(catalog.find('NDVI', 'Sentinel-2'), None, {}) is None
	assert sensors.denominator_mask(catalog.find('EVI', 'Modis'), None, {}) is None


def test_the_metadata_say_it():
	for sensor in ('Sentinel-2', 'Landsat'):
		spec = variables.specs({'index': 'EVI', 'sensor': sensor, 'metric': 'mean',
		                        'period': ['2021-06-01', '2021-08-31']})[0]
		assert 'below 0.5' in variables.describe(spec)['note']


class _Data:
	"""An image that records the expression and the comparison asked of it."""
	def expression(self, text, names):
		self.asked = [text, sorted(names)]
		return self

	def gte(self, value):
		return self.asked + [value]


def test_the_package_and_the_app_ask_the_same():
	python = [sensors.denominator_mask(e, _Data(), {b: b for b in re.findall('[A-Za-z]+[0-9]*', e['denominator'])})
	          for e in EVIS + RATIOS + [NDCI]]
	assert python == [['B8 + 6 * B4 - 7.5 * B2 + 1', ['B2', 'B4', 'B8'], 0.5],
	                  ['nir + 6 * red - 7.5 * blue + 1', ['blue', 'nir', 'red'], 0.5],
	                  ['B5', ['B5'], 0.01], ['B5', ['B5'], 0.01], ['B8', ['B8'], 0.01], ['nir', ['nir'], 0.01],
	                  ['B5 + B4', ['B4', 'B5'], 0.02]]
	if not shutil.which('node'):
		pytest.skip('no node')
	# the images of the app, faked: what sensorCollection asks of each (expressions, comparisons and masks)
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var log;
function fake(name) {
	return new Proxy(function () {}, {
		get: function (t, k) {
			if (k === Symbol.toPrimitive) return function () { return name; };
			if (k === 'map') return function (f) { f(fake('img')); return fake('col'); };
			if (k === 'expression') return function (text, names) {
				log.push([text, Object.keys(names).sort()]);
				return fake(text);
			};
			if (k === 'gte') return function (v) { return fake(name + ' >= ' + v); };
			if (k === 'updateMask') return function (m) { log.push('mask ' + String(m)); return fake(name); };
			return fake(name);
		},
		apply: function () { return fake(name); }
	});
}
global.ee = fake('ee');
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
process.stdout.write(JSON.stringify([23, 20, 158, 160, 166, 165, 31, 27].map(function (ref) {
	log = [];
	mo.sensorCollection(mo.byRef(ref), fake('region'), '2021-01-01', '2021-02-01', {});
	return log;
})));
"""
	run = subprocess.run(['node', '-e', script, GEE], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	*logs, ndci, ndvi = json.loads(run.stdout)
	assert [x for x in ndci if isinstance(x, list)] == [python[-1][:2]] and ndci[-1] == 'mask B5 + B4 >= 0.02'
	for entry, (text, names, least), log in zip(EVIS + RATIOS, python, logs):
		i = max(k for k, x in enumerate(log) if isinstance(x, list) and x[0] == text)  # the denominator, after the formula
		assert log[i - 1][0] == entry['ft'] and log[i + 1] == f'mask {text} >= {least}'
	assert not [x for x in ndvi if isinstance(x, list)]


class _Image:
	"""An image that records the masks put on it; any other call gives it back."""
	def __init__(self, name='image', masks=None):
		self.name, self.masks = name, masks if masks is not None else []

	def __getattr__(self, name):
		return lambda *a, **k: self

	def expression(self, text, names):
		return _Image(text, self.masks)

	def normalizedDifference(self, bands):
		return _Image(f"N({','.join(bands)})", self.masks)

	def gte(self, value):
		return _Image(f'{self.name} >= {value}', self.masks)

	def updateMask(self, mask):
		self.masks.append((self.name, mask.name))
		return self


@pytest.mark.parametrize('entry', EVIS + RATIOS + [NDCI], ids=lambda e: f"{e['index']} {e['sensor']}")
def test_the_images_of_the_package_carry_the_mask(entry, monkeypatch):
	image = _Image()

	class Collection:
		def map(self, compute):
			return compute(image)

	names = {b: b for b in re.findall('[A-Za-z]+[0-9]*', entry['denominator'])}
	monkeypatch.setattr(sensors.ee, 'Image', lambda i: i)
	formula = ('nd', ['B5', 'B4']) if entry is NDCI else ('expr', names)
	monkeypatch.setattr(sensors, 'parse_formula', lambda e: formula)
	monkeypatch.setattr(sensors, 'quality_mask', lambda *a: None)
	monkeypatch.setattr(sensors, 'raw_collection', lambda *a: Collection())
	sensors.collection(entry, None, '2021-01-01', '2021-02-01')
	assert image.masks == [(entry['ft'], f"{entry['denominator']} >= {entry['min_denominator']}")]


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_snow_in_the_shadow_has_no_evi():
	"""The glacial lakes of Sierra Nevada, 24 November 2021: without the mask, a mean of -1.06e9."""
	services.init()
	rows = services.time_series({'bbox': [-3.40, 37.03, -3.33, 37.07]}, 'EVI', 'Sentinel-2', '2021-11-24',
	                            '2021-11-24', step='daily', scale=10)['rows']
	assert len(rows) == 1 and rows[0]['n_pixels'] > 0 and -0.2 < rows[0]['value'] < 1


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_dark_water_has_no_ndci():
	"""The Mar Menor, November 2021: without the mask, a mean of -0.56 on all its pixels."""
	services.init()
	[row] = services.time_series({'bbox': [-0.82, 37.72, -0.78, 37.76]}, 'NDCI', 'Sentinel-2', '2021-11-01',
	                             '2021-11-30', quality={'water': False})['rows']
	assert row['n_pixels'] < 4000 and row['value'] > -0.3
