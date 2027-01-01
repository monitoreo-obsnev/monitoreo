"""The water filter of MODIS, which removed land (its flag of land and water calls «shorelines» or «inland water» half of the
land), and the filter that explains a small coverage, named in its warning (issue 507), without Earth Engine but for the last tests."""
import datetime as dt
import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, coverage, sensors, services, timeseries, variable, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
node = pytest.mark.skipif(not shutil.which('node'), reason='needs node')
# the products whose water filter reads a flag of land and water: (band, its first bit, how many classes)
FLAGS = {'MODIS/061/MOD13Q1': ('DetailedQA', 11, 8), 'MODIS/061/MYD13Q1': ('DetailedQA', 11, 8),
         'MODIS/061/MOD09A1': ('StateQA', 3, 8), 'MODIS/061/MYD09A1': ('StateQA', 3, 8),
         'MODIS/061/MOD09GA': ('state_1km', 3, 8), 'MODIS/061/MYD09GA': ('state_1km', 3, 8),
         'MODIS/061/MCD15A3H': ('FparExtra_QC', 0, 4)}
OCCURRENCES = (0, 9, 10, 49, 50, 100)
VEGETATION = {0: 10, 1: 50, 2: 50, 3: 10, 4: 10, 5: 0, 6: 0, 7: 0}  # {class: the occurrence from which it is removed}
LAI = {0: 50, 1: 50, 2: 10, 3: 0}


class Pixel(int):
	"""A pixel of a QA band, with the operations of ee.Image that the filter uses."""

	def select(self, band):
		assert band == self.band
		return self

	def rightShift(self, n):  # noqa: N802
		return Pixel(int(self) >> n)

	def bitwiseAnd(self, n):  # noqa: N802
		return Pixel(int(self) & n)

	def remap(self, classes, values, other):
		return dict(zip(classes, values)).get(int(self), other)


class Water(int):
	def lt(self, limit):
		return int(self) < limit


@pytest.mark.parametrize('product', FLAGS)
def test_shorelines_are_land_and_deep_water_is_not(product, monkeypatch):
	band, first, n = FLAGS[product]
	keep = sensors.PRODUCTS[product]['water']
	limits = LAI if n == 4 else VEGETATION
	for cls in range(n):
		for seen in OCCURRENCES:
			monkeypatch.setattr(sensors, 'water_occurrence', lambda coarse: Water(seen if coarse else -1))
			pixel = Pixel(cls << first)
			pixel.band = band
			assert keep(pixel) == (seen < limits[cls]), (cls, seen)
	if n == 8:  # as asked: class 2 kept, class 5 removed, where the JRC never saw water
		assert limits[2] > 0 and limits[5] == 0


CORE = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
        'var mo = global.MonitorEO, given = JSON.parse(fs.readFileSync(0, "utf8"));')
PIXEL = '''
function pixel(v, band) { return {
	select: function (b) { if (b !== band) throw new Error(b); return this; },
	rightShift: function (n) { return pixel(v >> n, band); }, bitwiseAnd: function (n) { return pixel(v & n, band); },
	remap: function (a, b, other) { var i = a.indexOf(v); return i < 0 ? other : b[i]; }}; }
var seen;
ee.Reducer = {mean: function () { return 'mean'; }};
['ImageCollection', 'Image'].forEach(function (k) { ee[k] = function () { var o = {};
	['select', 'unmask', 'mosaic', 'eq', 'updateMask'].forEach(function (f) { o[f] = function () { return o; }; });
	o.reduceResolution = function (a) { if (a.reducer !== 'mean') throw new Error(a.reducer); return {where: function (sea, n) {
		if (n !== 100) throw new Error(n); return {lt: function (n) { return seen < n; }}; }}; };  // the ocean, after the mean
	return o; }; });
'''


def _node(code, given=None, before=''):
	run = subprocess.run(['node', '-e', CORE + before + 'process.stdout.write(JSON.stringify(' + code + '));'], cwd=GEE,
	                     input=json.dumps(given), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr[-2000:]
	return json.loads(run.stdout)


@node
def test_the_app_keeps_the_same_pixels():
	got = _node('given.products.map(function (p) { var out = []; for (var c = 0; c < p[3]; c++) given.seen.forEach(function (s) { '
	            'seen = s; out.push(mo.PRODUCTS[p[0]].water(pixel(c << p[2], p[1]))); }); return out; })',
	            {'products': [[p, *f] for p, f in FLAGS.items()], 'seen': OCCURRENCES}, PIXEL)
	for (product, (_, _, n)), kept in zip(FLAGS.items(), got):
		limits = LAI if n == 4 else VEGETATION
		assert kept == [s < limits[c] for c in range(n) for s in OCCURRENCES], product


# the filter that explains a small coverage ---------------------------------------------------------------------------

def _spec(quality=None, **daily):
	return services.make_spec('LSWI' if daily else 'NDVI', 'Modis', '2023-03-01', '2023-05-31', quality=quality, **daily)


DAILY = {'collection': 'MODIS/061/MOD09GA'}  # with the filter of the view zenith angle


LOST = {
	'main': {'now': .6, 'none': 1, 'clouds': .62, 'water': 1, 'snow': .6, 'aerosols': .6},
	'clouds': {'now': .4, 'none': .92, 'clouds': .91, 'water': .4, 'snow': .4, 'aerosols': .4},
	'several': {'now': .4, 'none': .9, 'clouds': .43, 'water': .41, 'snow': .42, 'aerosols': .4},
	'none': {'now': .5, 'none': .52, 'clouds': .52, 'water': .5, 'snow': .5, 'aerosols': .5},
	'one': {'now': .4, 'none': .41, 'clouds': .41},
	'zenith': {'now': .3, 'none': .99, 'clouds': .4, 'water': .3, 'snow': .3, 'aerosols': .3, 'view_zenith': .8},
}
CASES = [('main', _spec()), ('main', _spec(quality={'water': 'permanent'})), ('clouds', _spec()), ('several', _spec()),
         ('none', _spec()), ('one', _spec(quality={'water': False, 'snow': False, 'aerosols': False})),
         ('zenith', _spec(**DAILY))]


def _warned(monkeypatch, spec, lost, rows=None, cover=None):
	asked = []

	def losses(s, regions, steps, scale=None):
		asked.append((regions, steps, scale))
		if isinstance(lost, Exception):
			raise lost
		return {'Monfragüe': lost, 'Monfragüe (2)': LOST['clouds']}
	monkeypatch.setattr(timeseries, 'filter_losses', losses)
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		if cover:
			coverage.low_coverage_warning(spec, cover, 'fc', 250)
		else:
			coverage.seen_in_part(spec, rows, [('2023-03-01', '2023-04-01'), ('2023-04-01', '2023-05-01')], 'monthly', 0,
			                      region='fc', today=dt.date(2026, 12, 31), scale=500)
	return notes.warnings, asked


def _rows(*covers):
	return [{'region': 'Monfragüe', 'date': f'2023-0{3 + i}-01', 'value': .5, 'coverage': c, 'n_images': 2} for i, c in enumerate(covers)]


def test_the_warning_names_the_filter_and_its_option(monkeypatch):
	(text,), asked = _warned(monkeypatch, _spec(), LOST['main'], _rows(.2, .4))
	assert asked == [('fc', [('2023-04-01', '2023-05-01')], 500)]  # the best step
	assert 'The water filter removes 40% of Monfragüe, the most of its filters: without it, 100% has data.' in text
	assert "uncheck 'water' in 'Remove pixels with' (QGIS plugin, Earth Engine app); in code, quality {'water': false} (command " \
	       "line: --no-water)" in text and '--water permanent' in text
	(text,), asked = _warned(monkeypatch, _spec(), LOST['clouds'], cover=[('Monfragüe', .4), ('Doñana', .45)])
	assert asked == [('fc', [('2023-03-01', '2023-06-01')], 250)]
	assert 'The clouds filter removes 51% of Monfragüe' in text and '--no-clouds' in text and 'a longer step' in text


def test_the_warning_stays_general_without_an_answer(monkeypatch):
	(text,), asked = _warned(monkeypatch, _spec(), ValueError('too many pixels'), _rows(.4, .3))
	assert len(asked) == 1 and 'compare with the result without the filters' in text
	(text,), asked = _warned(monkeypatch, _spec(quality={f: False for f in sensors.FILTERS}), LOST['main'], _rows(.4, .3))
	assert not asked and 'no data in the images' in text  # no filter is on
	assert not _warned(monkeypatch, _spec(), LOST['main'], _rows(.9, 1))[0]


def test_the_options_that_it_names_exist():
	from monitoreo import cli
	for name, (quality, _, _) in coverage.FILTER_OFF.items():
		assert json.loads(quality.replace("'", '"')) == {name: False}
		assert coverage.removable(_spec(json.loads(quality.replace("'", '"')), **DAILY)).count(name) == 0
	assert set(coverage.removable(_spec(**DAILY))) == set(coverage.FILTER_OFF)
	code = open(cli.__file__, encoding='utf-8').read()
	assert "f'--no-{f}'" in code and "'--view-zenith'" in code and set(cli.FILTER_HELP) >= set(sensors.FILTERS)
	assert coverage.removable(services.make_spec('SCF', 'Modis', '2023-01-01', '2023-02-01')) == []  # its filters are fixed


def test_every_text_has_its_spanish(monkeypatch):
	for name, spec in CASES:
		for kind in ({'rows': _rows(.4, .3)}, {'cover': [('Monfragüe', .4)]}):
			(text,), _ = _warned(monkeypatch, spec, LOST[name], **kind)
			es = warnings_es.spanish(text)
			assert es != text and 'Monfragüe' in es and ' filter' not in es and 'without' not in es, text
	es = warnings_es.spanish(_warned(monkeypatch, _spec(), LOST['main'], _rows(.4))[0][0])
	assert 'El filtro de agua quita el 40 % de Monfragüe, el que más quita: sin él, el 100 % tiene datos.' in es
	assert '--no-water' in es and "'Quitar píxeles con'" in es


@node
def test_the_app_says_the_same(monkeypatch):
	want, given = [], []
	for name, spec in CASES:
		(a,), _ = _warned(monkeypatch, spec, LOST[name], _rows(.4, .3))
		(b,), _ = _warned(monkeypatch, spec, LOST[name], cover=[('Monfragüe', .4)])
		want.append([a, b])
		given.append({'ref': variable.entry_of(spec)['ref'], 'quality': spec['quality'], 'lost': {'Monfragüe': dict(LOST[name], seen=.4)}})
	got = _node('given.map(function (g) { var s = mo.spec({ref: g.ref, period: ["2023-03-01", "2023-05-31"], metric: "mean", quality: '
	            'g.quality}); s.lost = g.lost; mo.resetNotes(); mo.seenInPart(s, [0.4, 0.3].map(function (c, i) { return {region: '
	            '"Monfragüe", date: "2023-0" + (3 + i) + "-01", value: 0.5, coverage: c, n_images: 2}; }), [["2023-03-01", '
	            '"2023-04-01"], ["2023-04-01", "2023-05-01"]], "monthly", 0, "mean", true, "2026-12-31"); '
	            'mo.lowCoverageOf(s, [{region: "Monfragüe", coverage: 0.4}]); return mo.notes().warnings; })', given)
	assert got == want


def test_regions_of_the_same_name_have_their_own_filter(monkeypatch):
	(text,), _ = _warned(monkeypatch, _spec(), LOST['main'], cover=[('Monfragüe', .48), ('Monfragüe', .4)])
	assert 'data only on 40% of Monfragüe (2), 48% of Monfragüe' in text and 'The clouds filter removes 51% of Monfragüe (2)' in text


def test_a_long_period_is_not_counted_again(monkeypatch):
	spec = services.make_spec('NDVI', 'Modis', '2001-01-01', '2020-12-31')
	(text,), asked = _warned(monkeypatch, spec, LOST['main'], cover=[('Monfragüe', .4)])
	assert not asked and 'compare with the result without the filters' in text


def test_a_strange_name_does_not_stop_the_spanish():
	for name in ('a\nb', 'a, (b) 5%', 'without it, 3% has data'):
		for case, spec in CASES:
			text = coverage.lost_text(spec, name, LOST[case])
			assert name in warnings_es._why(text) and 'filtro' in warnings_es._why(text), text


@node
def test_a_comparison_takes_the_filter_of_the_period_that_sees_more():
	lost = [{'A': dict(LOST['main'], seen=.2)}, {'A': dict(LOST['clouds'], seen=.4)}]
	code = ('given.map(function (g) { var s = [0, 1].map(function (i) { var x = mo.spec({ref: 9999, period: ["2023-03-01", "2023-05-31"], '
	        'metric: "mean"}); x.lost = g[i]; return x; }); mo.resetNotes(); mo.lowCoverageOf(mo.bothPeriods(s[0], s[1]), '
	        '[{region: "A", coverage: 0.4}]); return mo.notes().warnings[0]; })').replace('9999', str(variable.entry_of(_spec())['ref']))
	texts = _node(code, [lost, lost[::-1], [lost[0], None]])
	assert 'The clouds filter' in texts[0] and texts[0] == texts[1]
	assert 'compare with the result without the filters' in texts[2]  # those of another step


def test_the_sea_that_the_jrc_does_not_see_is_cited():
	from monitoreo import references
	def ids(sensor, quality):
		return set(references.of_variable(catalog.find('NDVI', sensor), quality, ['2023-01-01', '2023-12-31'])[0])
	assert {'pekel2016', 'esa_copernicus_dem'} <= ids('Modis', {}) and {'pekel2016', 'esa_copernicus_dem'} <= ids('Modis', {'water': 'permanent'})
	assert not {'pekel2016', 'esa_copernicus_dem'} & ids('Modis', {'water': False})
	assert 'esa_copernicus_dem' not in ids('Landsat', {'water': 'permanent'})


def test_the_limits_are_those_of_the_products():
	assert sensors.LAND_WATER == {c: n for c, n in VEGETATION.items() if n} and sensors.LAND_WATER_LAI == {c: n for c, n in LAI.items() if n}
	for name in ('NDVI', 'EVI'):
		assert sensors.product_of(catalog.find(name, 'Modis')) in FLAGS


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_monfrague_is_seen_almost_whole():
	"""In Earth Engine: the monthly NDVI of Monfragüe in spring 2023 had data on 64 % of this part of the
	park, with the class of land alone."""
	services.init()
	region = {'bbox': [-6.1, 39.8, -5.9, 39.9], 'name': 'Monfragüe'}
	out = services.time_series(region, 'NDVI', 'Modis', '2023-04-01', '2023-04-30')
	assert out['rows'][0]['coverage'] > .9
	sea = services.time_series({'bbox': [-78.6, 24.0, -78.3, 24.3]}, 'LSWI', 'Modis', '2023-06-01', '2023-06-30')
	assert not sea['rows'][0].get('coverage')  # the Great Bahama Bank: class 0, and the JRC gives 0 % of water
	losses = timeseries.filter_losses(_spec(), services.areas.region(region), [('2023-04-01', '2023-05-01')])['Monfragüe']
	assert losses['none'] == 1 and losses['now'] == pytest.approx(out['rows'][0]['coverage'], abs=.02)
