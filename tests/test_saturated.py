"""The saturated pixels of Landsat (sensors.saturated) and the faulty scenes of Landsat 5
(sensors.FAULTY; the daily check of 31 December 2026, issue 508): a cloud over all of Monfragüe was clear in
LT05_202032_20020405, and its NDVI made the spring of 2002 the strongest negative episode. With images of one pixel, in the
package and in gee/core.js (in Node), without Earth Engine; with it (EE_PROJECT), that spring. And the snow cover days of a
step, which composite.reduce_span could not compute."""

import json
import os
import shutil
import subprocess

import pytest

from monitoreo import catalog, composite, sensors

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
CLEAR = 5440  # QA_PIXEL of a clear pixel of land of Landsat 5 and 7 (21824, of Landsat 8 and 9)
BLUE, GREEN, RED, NIR, SWIR1, THERMAL, SWIR2 = (1 << n for n in range(7))  # QA_RADSAT of Landsat 5 and 7
L5, L8 = 'LANDSAT/LT05/C02/T1_L2', 'LANDSAT/LC08/C02/T1_L2'
LAND = (0.05, 0.08, 0.08, 0.30, 0.20, 0.12)  # surface reflectance: blue, green, red, NIR, SWIR1, SWIR2
SNOW = (1.60, 0.95, 0.90, 0.80, 0.10, 0.08)
PLASTIC = (1.60, 0.46, 0.49, 0.50, 0.44, 0.36)  # greenhouses of El Ejido

# name: (collection, reflectance, QA_RADSAT, {variable: whether it has a value})
PIXELS = {
	'land': (L5, LAND, 0, {'NDVI': True, 'NDSI': True, 'ALBEDO': True, 'LST': True}),
	'snow with the visible bands saturated': (L5, SNOW, BLUE | GREEN | RED,
	                                          {'NDVI': False, 'NBR': True, 'NDSI': True, 'ALBEDO': True, 'LST': True}),
	'greenhouses with the blue band saturated': (L5, PLASTIC, BLUE,
	                                             {'NDVI': True, 'EVI': False, 'NDSI': True, 'ALBEDO': True, 'LST': True}),
	'a band of the formula saturated': (L5, LAND, RED, {'NDVI': False, 'EVI': False, 'NBR': True, 'NDSI': True, 'LST': True}),
	'the thermal band saturated': (L5, LAND, THERMAL, {'NDVI': True, 'LST': False}),
	'the high gain of the thermal band saturated': (L5, LAND, 256, {'NDVI': True, 'LST': True}),
	'a reflectance above 1, not flagged': (L5, LAND[:2] + (1.1,) + LAND[3:], 0, {'NDVI': False, 'NBR': True, 'ALBEDO': True}),
	'Landsat 8, its red band (bit 3)': (L8, LAND, 1 << 3, {'NDVI': False, 'NBR': True}),
	'Landsat 8, its blue band (bit 1)': (L8, LAND, 1 << 1, {'NDVI': True, 'EVI': False}),
	'Landsat 8, its aerosol band (bit 0)': (L8, LAND, 1, {'NDVI': True, 'EVI': True}),
	'Landsat 8, the relief hides it (bit 11)': (L8, LAND, 1 << 11, {'NDVI': True, 'LST': True}),
}
for _col, _bits in ((L5, sensors.RADSAT_57), (L8, sensors.RADSAT_89)):  # a variable with the band and one without it
	for _band, _in, _out in (('blue', 'EVI', 'NDVI'), ('green', 'TCB', 'NDVI'), ('red', 'NDVI', 'NBR'), ('nir', 'NDVI', 'LST'),
	                         ('swir1', 'LSWI', 'NDVI'), ('swir2', 'NBR', 'NDVI')):
		PIXELS[f'{_col}, the bit of the {_band}'] = (_col, LAND, 1 << _bits[_band], {_in: False, _out: True})
for _index in ('SCF', 'SCD', 'SMOD'):  # read apart, by sensors.scf_collection
	assert not sensors.reads_saturated(catalog.find(_index, 'Landsat'))
CASES = [(name, index) for name, (_, _, _, has) in PIXELS.items() for index in has]


def _raw(col, reflectance, radsat):
	"""{band: raw value} of the pixel in the collection COL."""
	five = col == L5
	names = ['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7'] if five else [f'SR_B{n}' for n in range(2, 8)]
	raw = {b: round((r + 0.2) / 2.75e-5) for b, r in zip(names, reflectance)}
	raw.update({'ST_B6' if five else 'ST_B10': 44177, 'QA_PIXEL': CLEAR if five else 21824, 'QA_RADSAT': radsat})
	return raw if five else dict(raw, SR_QA_AEROSOL=64)


class Pixel:
	"""An ee.Image of one pixel: {band: value}, None where masked."""

	def __init__(self, bands):
		self.bands = bands

	def select(self, names, new=None):
		names = [names] if isinstance(names, str) else list(names)
		return Pixel({n: self.bands[b] for b, n in zip(names, new or names)})

	def rename(self, names):
		names = [names] if isinstance(names, str) else list(names)
		return Pixel(dict(zip(names, self.bands.values())))

	def addBands(self, other, names=None, overwrite=False):
		return Pixel({**self.bands, **other.bands})

	def _with(self, other, f):
		def one(k, v):
			o = other
			if isinstance(o, Pixel):
				o = o.bands[k] if len(o.bands) > 1 else next(iter(o.bands.values()))
			return None if v is None or o is None else f(v, o)
		return Pixel({k: one(k, v) for k, v in self.bands.items()})

	def updateMask(self, mask):
		return self._with(mask, lambda v, m: v if m else None)

	def normalizedDifference(self, names):
		a, b = (self.bands[n] for n in names)
		return Pixel({'nd': None if a is None or b is None or min(a, b) < 0 or a + b == 0 else (a - b) / (a + b)})

	def expression(self, text, names):
		values = {n: next(iter(i.bands.values())) for n, i in names.items()}
		return Pixel({'constant': None if None in values.values() else eval(text, {}, values)})

	def toFloat(self):
		return self

	toUint8 = toFloat

	def copyProperties(self, *a):
		return self


for _name, _f in {'multiply': lambda a, b: a * b, 'add': lambda a, b: a + b, 'lt': lambda a, b: int(a < b),
                  'gt': lambda a, b: int(a > b), 'gte': lambda a, b: int(a >= b), 'eq': lambda a, b: int(a == b),
                  'neq': lambda a, b: int(a != b), 'Or': lambda a, b: int(bool(a or b)),
                  'And': lambda a, b: int(bool(a and b)), 'bitwiseAnd': lambda a, b: int(a) & b,
                  'rightShift': lambda a, b: int(a) >> b}.items():
	setattr(Pixel, _name, lambda self, other, f=_f: self._with(other, f))


class Pixels:
	"""An ee.ImageCollection of images of one pixel."""

	def __init__(self, images):
		self.images = images

	def map(self, f):
		return Pixels([f(i) for i in self.images])

	def select(self, names, new=None):
		return self.map(lambda i: i.select(names, new))

	def filterBounds(self, *a):
		return self

	filterDate = filter = filterBounds

	def merge(self, other):
		return Pixels(self.images + other.images)


class FakeEE:
	"""ee with one image, RAW, in the collection COL and none in the others."""

	def __init__(self, col, raw):
		self.ImageCollection = lambda c: Pixels([Pixel(raw)] if c == col else [])
		self.Filter = self
		self.left_out = []  # the periods of the filters ee.Filter.date(start, end).Not()

	def __getattr__(self, name):
		return lambda *a: type('Filter', (), {'Not': lambda me: self.left_out.append(a)})()

	class Image(Pixel):
		def __new__(cls, x):
			return x if isinstance(x, Pixel) else Pixel({'constant': x})

		constant = staticmethod(lambda v: Pixel({'constant': v}) if not isinstance(v, list)
		                        else Pixel(dict(zip(sensors.HARMONIZE['TM'], v))))


def _value(monkeypatch, name, index, quality=None):
	col, reflectance, radsat, _ = PIXELS[name]
	monkeypatch.setattr(sensors, 'ee', FakeEE(col, _raw(col, reflectance, radsat)))
	images = sensors.collection(catalog.find(index, 'Landsat'), None, '1999-01-01', '2020-01-01', quality).images
	assert len(images) == 1
	return images[0].bands['value']


@pytest.mark.parametrize('name, index', CASES)
def test_the_pixels_that_each_variable_uses(monkeypatch, name, index):
	quality = {'snow': False, 'water': False}
	assert (_value(monkeypatch, name, index, quality) is not None) == PIXELS[name][3][index]


def test_the_saturated_pixels_go_whatever_the_filters(monkeypatch):
	assert _value(monkeypatch, 'a band of the formula saturated', 'NDVI', {'clouds': False}) is None


@pytest.mark.parametrize('col, start, end, want, snow', [
	(L5, '2001-01-01', '2003-01-01', 2, 1), (L5, '2001-09-01', '2001-09-05', 1, 0), (L5, '2002-05-01', '2003-01-01', 0, 0),
	(L5, '2001-10-19', '2002-01-29', 0, 0), (L5, '2001-10-18', '2002-01-30', 2, 0), (L5, '1984-01-01', '2001-01-01', 0, 0),
	('LANDSAT/LE07/C02/T1_L2', '2001-01-01', '2003-01-01', None, None)])
def test_the_faulty_scenes_of_landsat_5(monkeypatch, col, start, end, want, snow):
	"""Every variable, the cloud frequency too, leaves out the scenes with the flag of USGS and those of both periods, and the
	snow and the albedo, those of 2002-04-05 instead; a filter of dates is only there when the dates asked for reach it.
	Landsat 7 keeps its own."""
	for index in ('NDVI', 'LST', 'CF', 'ALBEDO', 'NDSI', 'SCF', 'SCD', 'SMOD'):
		fake, entry = FakeEE(col, _raw(L5, LAND, 0)), catalog.find(index, 'Landsat')
		with monkeypatch.context() as m:
			m.setattr(sensors, 'ee', fake)
			m.setattr(sensors, 'LANDSAT', [x for x in sensors.LANDSAT if x[0] == col])
			m.setattr(sensors, '_with_toa', lambda c, *a: c)
			sensors.raw_collection(entry, None, start, end, sensors.defaults(entry))
		if want is None:
			assert not fake.left_out, index
			continue
		days = sensors.FAULTY[col][:want] if index in ('NDVI', 'LST', 'CF') else sensors.FAULTY_SNOW[col][:snow]
		assert fake.left_out == [sensors.FAULTY_FLAG] + days, index


def test_the_rule_reads_the_values_before_the_harmonization(monkeypatch):
	"""The red band of TM is lower once harmonized (1.03 becomes 0.99): the limit is that of the product."""
	monkeypatch.setitem(PIXELS, 'x', (L5, LAND[:2] + (1.02,) + LAND[3:], 0, {}))
	for harmonize in (True, False):
		assert _value(monkeypatch, 'x', 'NDVI', {'harmonize': harmonize}) is None


def test_the_rules_of_the_apps_are_the_same(monkeypatch):
	"""gee/core.js, and its copy in the field app, on the same pixels: the same variables without a value."""
	if not shutil.which('node'):
		pytest.skip('no Node')
	code = r"""
	var fs = require('fs'), vm = require('vm'), given = JSON.parse(fs.readFileSync(0, 'utf8'));
	function first(o) { return o[Object.keys(o)[0]]; }
	function P(b) { this.b = b; }
	function list(x) { return Array.isArray(x) ? x : [x]; }
	P.prototype = {
		select: function (n, m) { var o = {}, b = this.b; m = list(m || n);
			list(n).forEach(function (k, i) { if (!(k in b)) throw new Error('no band ' + k); o[m[i]] = b[k]; }); return new P(o); },
		rename: function (n) { var o = {}, b = this.b; n = list(n); Object.keys(b).forEach(function (k, i) { o[n[i]] = b[k]; }); return new P(o); },
		addBands: function (p) { return new P(Object.assign({}, this.b, p.b)); },
		on: function (p, f) { var o = {}, b = this.b; Object.keys(b).forEach(function (k) {
			var v = p instanceof P ? (Object.keys(p.b).length > 1 ? p.b[k] : first(p.b)) : p;
			o[k] = b[k] === null || v === null ? null : f(b[k], v); }); return new P(o); },
		normalizedDifference: function (n) { var a = this.b[n[0]], c = this.b[n[1]];
			return new P({nd: a === null || c === null || a < 0 || c < 0 || a + c === 0 ? null : (a - c) / (a + c)}); },
		expression: function (t, names) { var k = Object.keys(names), v = k.map(function (n) { return first(names[n].b); });
			return new P({c: v.indexOf(null) >= 0 ? null : Function.apply(null, k.concat('return ' + t)).apply(null, v)}); },
		toFloat: function () { return this; }, toUint8: function () { return this; }, copyProperties: function () { return this; }
	};
	var ops = {multiply: function (a, c) { return a * c; }, add: function (a, c) { return a + c; },
		lt: function (a, c) { return +(a < c); }, gt: function (a, c) { return +(a > c); }, gte: function (a, c) { return +(a >= c); },
		eq: function (a, c) { return +(a === c); }, neq: function (a, c) { return +(a !== c); }, or: function (a, c) { return +!!(a || c); },
		and: function (a, c) { return +!!(a && c); }, bitwiseAnd: function (a, c) { return a & c; }, rightShift: function (a, c) { return a >> c; },
		updateMask: function (a, c) { return c ? a : null; }};
	Object.keys(ops).forEach(function (n) { P.prototype[n] = function (p) { return this.on(p, ops[n]); }; });
	function C(i) { this.i = i; }
	C.prototype = {map: function (f) { return new C(this.i.map(f)); }, merge: function (o) { return new C(this.i.concat(o.i)); },
		select: function (n, m) { return this.map(function (i) { return i.select(n, m); }); }};
	['filterBounds', 'filterDate', 'filter'].forEach(function (n) { C.prototype[n] = function () { return this; }; });
	var here, out = [], filter = new Proxy({}, {get: function () { return function (a, b) {
		return {not: function () { out.push([a, b]); }}; }; }});
	function image(x) { return x instanceof P ? x : new P({constant: x}); }
	image.constant = image;
	global.ee = {Image: image, Filter: filter, ImageCollection: function (c) { return new C(c === here.col ? [new P(here.raw)] : []); }};
	['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });
	process.stdout.write(JSON.stringify(given.map(function (g) {
		here = g;
		out = [];
		var v = global.MonitorEO.sensorCollection(global.MonitorEO.entryOf({ref: g.ref}), null, '1999-01-01', '2020-01-01', g.quality).i[0].b.value;
		return [v, out];
	})));"""
	given, want = [], []
	for name, index in CASES:
		for quality in ({'snow': False, 'water': False, 'harmonize': False}, {'clouds': False, 'snow': False, 'harmonize': False}):
			col, reflectance, radsat, _ = PIXELS[name]
			given.append({'col': col, 'raw': _raw(col, reflectance, radsat), 'ref': catalog.find(index, 'Landsat')['ref'],
			              'quality': quality})
			want.append(_value(monkeypatch, name, index, quality))
	campo = os.path.join(os.path.dirname(GEE), 'campo', 'app', 'src', 'main', 'assets', 'www', 'lib')
	for folder in (GEE, campo):
		run = subprocess.run(['node', '-e', code], input=json.dumps(given), capture_output=True, text=True, cwd=folder, timeout=60)
		assert run.returncode == 0, run.stderr[-2000:]
		got = json.loads(run.stdout)
		for (_, out), g in zip(got, given):
			days = sensors.FAULTY_SNOW if catalog.find(None, ref=g['ref'])['index'] in sensors.KEEP_SATURATED else sensors.FAULTY
			assert [tuple(p) for p in out] == ([sensors.FAULTY_FLAG] + days[L5]), g
		got = [v for v, _ in got]
		assert [g is None for g in got] == [w is None for w in want]
		assert [g for g in got if g is not None] == pytest.approx([w for w in want if w is not None])


def test_the_snow_days_of_a_step(monkeypatch):
	"""composite.reduce_span has an argument days, which hid the function of the same name: the series, the trends and the
	animations of the snow cover days failed ('NoneType' object is not callable)."""
	monkeypatch.setattr(composite, '_snow_days', lambda *a: a)
	assert composite.reduce_span('images', 'days', '2022-09-01', '2023-09-01') == ('images', '2022-09-01', '2023-09-01')


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_spring_of_2002_in_monfrague():
	"""In Earth Engine: no pixel of the scene is left, and the NDVI of that spring is that of Landsat 7 (0.415 before)."""
	from monitoreo import services
	services.init()
	region = {'bbox': [-6.05, 39.78, -5.90, 39.88]}

	def ndvi(start, end):
		return services.time_series(region, 'NDVI', 'Landsat', start, end, step='annual', scale=120)['rows'][0]['value']
	assert ndvi('2002-03-01', '2002-05-31') > 0.45  # 0.415 over the park before
