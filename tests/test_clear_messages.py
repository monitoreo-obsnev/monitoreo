"""What the tools say when something is not as expected (issue #452): the countries of the protected areas, never
guessed; a wrong variable or sensor of the zones and a missing GDAL, told before computing; the trend maps without any
significant pixel; the anomalies, their episodes and latest steps first; and the significance in the titles."""
import json
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import pytest

from monitoreo import areas, assistant, cli, countries, publish, report, services, trends, warnings_es
from test_parameters_qgis import plugin  # noqa: F401 - the plugin without QGIS

PAGE = pathlib.Path(assistant.__file__).parent / 'ui' / 'assistant.html'
NODE = pytest.mark.skipif(not shutil.which('node'), reason='no Node')
VENEZUELA = {'SITE_ID': 321, 'NAME': 'Sierra Nevada', 'DESIG': 'Parque Nacional', 'ISO3': 'VEN', 'REP_AREA': 2764.0}
SPAIN = {'SITE_ID': 389011, 'NAME': 'Sierra Nevada', 'DESIG': 'Parque Nacional', 'ISO3': 'ESP', 'REP_AREA': 859.0}


def _page(code, *parts):
	"""What CODE prints as JSON, run in Node with the PARTS of the page of the assistant, each from its first text to
	its second one, and elements that only keep what they are made of."""
	page = PAGE.read_text(encoding='utf-8')
	js = ['''function el(tag, attrs, ...children) {
	const e = {tag, ...attrs, children: children.filter(c => c != null), append(...c) { this.children.push(...c); },
	           classList: {add() {}, remove() {}}, querySelectorAll() { return []; }};
	return e;
}
function texts(e) { return typeof e === 'string' ? [e] : [e.text, ...(e.children || []).flatMap(texts)].filter(Boolean); }
let uiLang = 'en', userLang = null, busy = false, sent = [];
function send(t) { sent.push(t); }
''']
	js += [page[page.index(a):page.index(b, page.index(a))] for a, b in parts]
	run = subprocess.run(['node', '-e', '\n'.join(js) + '\n' + code], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout.strip().splitlines()[-1])


# a) the countries of the protected areas

def test_the_names_of_the_countries():
	assert countries.names('VEN') == 'Venezuela' and countries.names('ESP', 'es') == 'España'
	assert countries.names('ESP;FRA') == 'Spain and France'  # a transboundary area
	assert countries.names('ESP;FRA;ITA', 'es') == 'España, Francia e Italia'
	assert countries.names('ABNJ') == 'Areas beyond national jurisdiction'  # the high seas, a code of WDPA
	assert countries.names('XYZ') == 'XYZ' and countries.names(None) == ''  # never guessed
	assert len(countries.NAMES) == 260 and all(len(n) == 2 and all(n) for n in countries.NAMES.values())


def test_the_protected_areas_come_with_their_country():
	assert areas.wdpa_row(VENEZUELA)['COUNTRY'] == 'Venezuela'
	assert 'COUNTRY' not in areas.wdpa_row({'SITE_ID': 1, 'NAME': 'x'})


def test_the_assistant_knows_the_country_of_each_area():
	"""WDPA 321, the Sierra Nevada of Venezuela, was in California for the model, whose list did not have countries."""
	a = assistant.Assistant({**assistant.DEFAULTS, 'project': 'p'})
	found = a._remember_names(json.dumps([areas.wdpa_row(VENEZUELA), areas.wdpa_row(SPAIN)]))
	assert [(p['COUNTRY'], p['COUNTRY_ES']) for p in found] == [('Venezuela', 'Venezuela'), ('Spain', 'España')]
	lines = assistant.areas_text(found, 'Sierra Nevada').splitlines()[1:]
	assert 'SITE_ID 321: Sierra Nevada, Parque Nacional, Venezuela,' in lines[0] and ', Spain,' in lines[1]
	assert 'country not given' in assistant.areas_text([{'SITE_ID': 1, 'NAME': 'x'}])
	for big in (False, True):
		assert 'never guess a country' in assistant.instructions(big=big)


@NODE
def test_the_list_of_areas_of_the_page():
	"""The country by its name, in the language of the page; with several that match, none is said to be used."""
	rows = [{**areas.wdpa_row(p), 'COUNTRY_ES': countries.names(p['ISO3'], 'es'), 'match': True}
	        for p in (VENEZUELA, SPAIN)]
	out = _page(f'''
const card = a => texts(areasCard({{query: 'Sierra Nevada', areas: a}}));
const rows = {json.dumps(rows)};
const two = card(rows), one = card([rows[1], {{...rows[0], match: false}}]), none = card([{{...rows[0], match: false}}]);
uiLang = 'es';
console.log(JSON.stringify({{two, one, none, es: two.map(t => tr(t))}}));''',
	            ('const ES = {', "let uiLang = 'en'"), ('const english =', 'const ATTRS ='),
	            ('function areasCard(e)', 'const COMMON ='), ('function fmt(v)', 'function status('))
	assert out['two'][1] == 'The highlighted ones match your request: press the one to compute with.'
	assert out['two'][2] == 'Sierra Nevada · Parque Nacional · Venezuela · 2,764 km² (WDPA 321) · matches your request'
	assert 'is the one used' in out['one'][1] and out['none'][1] == 'Press one to compute with it.'
	assert out['es'][1].startswith('Los resaltados coinciden con tu petición')
	assert out['es'][3] == 'Sierra Nevada · Parque Nacional · España · 859 km² (WDPA 389011) · coincide con tu petición'


# b) a wrong variable or sensor of the zones

@pytest.mark.parametrize('zones, text', [
	({'variable': 'ELEVATIONN', 'sensor': 'Copernicus', 'breaks': [10, 20]}, 'zones: ELEVATIONN with sensor Copernicus'),
	({'variable': 'ELEVATION', 'sensor': 'Landsatt', 'breaks': [10, 20]}, 'Options: ELEVATION (Copernicus)'),
	({'variable': 'NDVI', 'sensor': 'Modis', 'collection': 'MODIS/x', 'breaks': [0.2]}, 'zones: NDVI with sensor Modis'),
	({'variable': 'NDVI', 'sensor': 'Modis', 'metric': 'days', 'breaks': [0.2]}, "the metric 'days' is that of"),
	({'variable': 'NDVI', 'sensor': 'Modis', 'temporal': 'xx', 'breaks': [0.2]}, 'unknown temporal xx'),
	({'variable': 'NDVI', 'sensor': 'Modis', 'metric': 'meen', 'breaks': [0.2]}, 'unknown metric meen')])
def test_wrong_zones_before_earth_engine(monkeypatch, capsys, zones, text):
	"""monitoreo stats --zones with a variable or a sensor that the catalog does not have ended in a traceback after
	computing the map: now an error, without connecting to Earth Engine."""
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', True)
	monkeypatch.setattr(services, 'init', lambda *a, **k: pytest.fail('connected to Earth Engine'))
	monkeypatch.setattr('ee.data.is_initialized', lambda: False)
	with pytest.raises(SystemExit) as e:
		cli.main(['stats', 'NDVI', '--sensor', 'Modis', '--region', '{"wdpa_id": 389012}', '--start', '2020-01-01',
		          '--end', '2020-12-31', '--zones', json.dumps(zones)])
	assert str(e.value.code).startswith('ERROR: ') and text in e.value.code


# c) GDAL, before computing

REGION = '{"bbox": [-3.62, 36.86, -3.50, 36.93]}'
DATES = ['--start', '2014-01-01', '--end', '2023-12-31']


@pytest.mark.parametrize('command', [
	['trend-map', 'NDVI', '--sensor', 'Modis', '--region', REGION, *DATES, '--out', 'x.tif'],
	['image', 'NDVI', '--sensor', 'Modis', '--region', REGION, *DATES, '--out', 'x.tif'],
	['image', 'NDVI', '--sensor', 'Sentinel-2', '--region', REGION, *DATES, '--rgb', 'x.tif'],
	['compare-map', 'NDVI', '--sensor', 'Modis', '--region', REGION, *DATES, '--other-start', '2024-01-01',
	 '--other-end', '2024-12-31', '--out', 'x.tif'],
	['burn', '--region', REGION, '--start', '2022-08-01', '--end', '2022-08-31', '--other-start', '2022-10-01',
	 '--other-end', '2022-10-31', '--out', 'x.tif']], ids=lambda c: c[0] + c[-2])
def test_gdal_is_checked_before_computing(monkeypatch, command):
	"""Without GDAL, a GeoTIFF failed after 31 to 41 s of Earth Engine: now before connecting to it."""
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', True)
	monkeypatch.setattr(services, 'init', lambda *a, **k: pytest.fail('connected to Earth Engine'))
	monkeypatch.setattr('ee.data.is_initialized', lambda: False)
	monkeypatch.setitem(sys.modules, 'osgeo', None)  # as when it is not installed
	with pytest.raises(SystemExit) as e:
		cli.main(command)
	assert 'needs GDAL' in str(e.value.code) and 'conda install -c conda-forge gdal' in e.value.code
	assert 'instead of a file' not in e.value.code  # the advice for a region in a file


def test_gdal_only_for_what_writes_files(monkeypatch):
	"""The other services that write a GeoTIFF ask for GDAL first; the severity of a fire without a file does not."""
	monkeypatch.setitem(sys.modules, 'osgeo', None)

	class Computed(Exception):
		pass

	def compute(*a, **k):
		raise Computed
	monkeypatch.setattr(services.areas, 'region', compute)
	monkeypatch.setattr(services.recipes, 'plan', compute)
	region = json.loads(REGION)
	fire = ('Sentinel-2', '2022-08-01', '2022-08-31', '2022-10-01', '2022-10-31')
	for call in (lambda: services.recovery_map(region, 'NDVI', 'Modis', '2014-01-01', '2023-12-31', event='2018-07-01'),
	             lambda: services.breaks_map(region, 'NDVI', 'Modis', '2001-01-01', '2023-12-31'),
	             lambda: services.download_variables({}, region, 'x'),
	             lambda: services.burn_severity(region, *fire, perimeter='x.gpkg')):
		with pytest.raises(ValueError, match='needs GDAL'):
			call()
	for call in (lambda: services.burn_severity(region, *fire),
	             lambda: services.download_variables({}, region, 'x', dry_run=True)):
		with pytest.raises(Computed):
			call()


# d) the trend maps without any significant pixel

def _none(q=0.001, alpha=None, sampled=False):
	"""The fdr of a map (or, with ALPHA, its none_significant) whose 105 p-values are all above 0.5."""
	counts = [0] * trends.FDR_BINS
	counts[-30], counts[-3] = 5, 100
	info = {**trends.bh_threshold(counts, q), 'scale': 250, **({'sampled': True} if sampled else {})}
	return info if alpha is None else {'alpha': alpha, **{k: v for k, v in info.items()
	                                                      if k in ('m', 'min_q', 'min_p', 'scale', 'sampled')}}


def test_the_smallest_rate_that_keeps_pixels():
	"""min_q: with it, the procedure keeps pixels; a bit below, none. As the smallest adjusted p-value."""
	rng = np.random.default_rng(11)
	for low, size in ((0.02, 30), (0.2, 5000), (0.4, 200)):
		p = rng.uniform(low, 1, size=size)
		counts, _ = np.histogram(np.log10(p), bins=trends.FDR_BINS, range=(trends.FDR_LOG_MIN, 0))
		got = trends.bh_threshold(counts.tolist(), 0.001)
		assert got['significant'] == 0 and p.min() <= got['min_p'] <= p.min() * 1.05
		adjusted = min(v * size / (k + 1) for k, v in enumerate(np.sort(p)))
		if got['min_q'] is None:
			assert adjusted > 0.97
			continue
		assert adjusted <= got['min_q'] <= adjusted * 1.05
		assert trends.bh_threshold(counts.tolist(), got['min_q'])['significant'] > 0
		assert trends.bh_threshold(counts.tolist(), got['min_q'] * 0.98)['significant'] == 0
	assert 'min_q' not in trends.bh_threshold([10] + [0] * (trends.FDR_BINS - 1), 0.1)  # some are significant
	for x in (0.123, 0.1231, 1e-12, 0.999, 0.9991, 0.0031):
		assert x <= trends.round_up(x) <= x * 1.011


@pytest.mark.parametrize('what', ['trend', 'difference'])
@pytest.mark.parametrize('info', [_none(), _none(sampled=True), _none(alpha=0.05), _none(alpha=0.05, sampled=True),
                                  dict(_none(), min_q=None)])
def test_the_warning_of_an_empty_map(info, what):
	text = trends.nothing_text(info, what)
	assert ('smallest q that keeps pixels is 0.955' if info['min_q'] else 'No q below 1 keeps any pixel') in text
	assert f'significant {what} (' in text and 'does not prove that there is no' in text
	assert ('smallest p-value is about 0.513' in text) == ('alpha' in info)
	assert ('or nearly' in text) == ('alpha' in info and 'sampled' in info)  # points do not see every pixel
	es = warnings_es.spanish(text)
	assert es.startswith('Ningún píxel tiene una ') and 'the' not in es.split()


class _Fake:
	"""An image, regions or geometry of Earth Engine that computes nothing."""

	def __getattr__(self, name):
		return lambda *a, **k: self


def _services(monkeypatch, values=None):
	"""The services without Earth Engine: the maps have the percentiles VALUES (None: no pixel)."""
	for name, value in (('_trend', ({'index': 'NDVI', 'sensor': 'Modis'}, _Fake(), _Fake(), None, 250, 'NDVI trend',
	                               _Fake(), 5, 10)),
	                    ('_comparison', ({'index': 'NDVI', 'sensor': 'Modis', 'period': ['2001-01-01', '2010-12-31']},
	                                     _Fake(), _Fake(), 250, 'NDVI z')),
	                    ('_few_years', {}), ('_fit_grid', (_Fake(), 250)), ('_bounds', [0, 0, 1, 1])):
		monkeypatch.setattr(services, name, lambda *a, _value=value, **k: _value)
	monkeypatch.setattr(services.maps, 'tile_url', lambda img, vis: f"https://ee/{vis['min']}")
	monkeypatch.setattr(services.maps, 'vis_params', lambda *a, **k: (
		{'min': 0.0, 'max': 1.0, 'palette': ['000000']}, {'method': 'percentiles' if values else 'catalog'}))
	monkeypatch.setattr(services.trends, 'fdr_mask', lambda img, geometry, scale, q, **k: (img, _none(q)))


TREND = ({'wdpa_id': 389012}, 'NDVI', 'Modis', '2014-01-01', '2023-12-31')


@pytest.mark.filterwarnings('ignore')
def test_a_trend_map_without_significant_pixels(monkeypatch):
	_services(monkeypatch)
	res = services.trend_map(*TREND, fdr=0.001)
	assert res['min'] is None and res['max'] is None and res['stretch'] is None and res['palette']
	assert res['none_significant'] == {'q': 0.001, 'm': 105, 'min_q': 0.955, 'min_p': 0.513, 'scale': 250}
	assert any('smallest q that keeps pixels is 0.955' in w for w in res['warnings'])
	z = services.compare_map(*TREND, other_start='2024-01-01', other_end='2024-12-31', metric='mean', z=True, fdr=0.001,
	                         interannual='mean')
	assert z['min'] is None and z['none_significant']['min_q'] == 0.955
	assert any('No pixel has a significant difference' in w for w in z['warnings'])


@pytest.mark.filterwarnings('ignore')
def test_a_trend_map_with_alpha_asks_only_when_it_has_no_value(monkeypatch):
	asked = []
	monkeypatch.setattr(services.trends, 'nothing_significant',
	                    lambda *a, **k: asked.append(1) or _none(alpha=0.05))
	_services(monkeypatch, values=True)
	res = services.trend_map(*TREND, alpha=0.05)
	assert res['max'] == 1 and 'none_significant' not in res and not asked
	_services(monkeypatch)
	for more in ({}, {'output': 'tau'}, {'vmin': -1, 'vmax': 1}):
		asked.clear()
		res = services.trend_map(*TREND, alpha=0.05, **more)
		assert asked and res['min'] is None and res['none_significant']['alpha'] == 0.05
		assert any('(p < 0.05)' in w for w in res['warnings'])
	asked.clear()
	assert services.trend_map(*TREND, alpha=0.05, quick=True)['min'] is not None and not asked  # only the tiles
	assert 'none_significant' not in services.trend_map(*TREND)  # neither alpha nor fdr


def test_nothing_significant(monkeypatch):
	"""The p-values below alpha go to the first bin: some there, and the map has pixels."""
	counts = [0] * trends.FDR_BINS
	counts[-30] = 5
	monkeypatch.setattr(trends, 'fdr_histogram', lambda *a, **k: _Histogram(counts))
	got = trends.nothing_significant(_Fake(), None, 250, 0.05, sample=100)
	assert got == {'alpha': 0.05, 'm': 5, 'min_q': 0.513, 'min_p': 0.513, 'scale': 250, 'sampled': True}
	counts[0] = 1
	assert trends.nothing_significant(_Fake(), None, 250, 0.05) is None
	monkeypatch.setattr(trends, 'fdr_histogram', lambda *a, **k: _Histogram([0] * trends.FDR_BINS))
	assert trends.nothing_significant(_Fake(), None, 250, 0.05) is None  # no pixel with a p-value: another problem


class _Histogram:
	def __init__(self, counts):
		self.counts = counts

	def getInfo(self):
		return {'p_value': [[0, c] for c in self.counts]}


def _empty_tif(path, bands=('slope', 'p_value')):
	gdal = pytest.importorskip('osgeo.gdal')
	gdal.UseExceptions()
	ds = gdal.GetDriverByName('GTiff').Create(str(path), 4, 3, len(bands), gdal.GDT_Float32)
	ds.SetGeoTransform([450000, 250, 0, 4090000, 0, -250])
	from osgeo import osr
	srs = osr.SpatialReference()
	srs.ImportFromEPSG(32630)
	ds.SetProjection(srs.ExportToWkt())
	for i, name in enumerate(bands):
		b = ds.GetRasterBand(i + 1)
		b.SetNoDataValue(-9999)
		b.SetDescription(name)
		b.Fill(-9999)
	ds = None
	return str(path)


def test_the_colours_of_an_empty_geotiff(tmp_path):
	"""They were -1e-06 to 1e-06."""
	path = _empty_tif(tmp_path / 't.tif')
	assert services._file_colours(path, (1, 99), symmetric=True) == ({'min': None, 'max': None}, None)
	for ends in ({'vmin': -1}, {'vmax': 1}):  # one end alone is not a range (the command line failed to print it)
		assert services._file_colours(path, (1, 99), symmetric=True, **ends) == ({'min': None, 'max': None}, None)


EMPTY = {'min': None, 'max': None, 'stretch': None, 'palette': ['ff0000', '0000ff'], 'unit': '[unitless] / year',
         'fdr': _none(), 'none_significant': {'q': 0.001, 'm': 105, 'min_q': 0.955, 'min_p': 0.513, 'scale': 250}}


def test_the_legend_of_an_empty_map(tmp_path, monkeypatch, capsys):
	"""The command line, the assistant and its report, and the viewer say it, without a range of colours."""
	args = dict(zip(('region', 'variable', 'sensor', 'start', 'end'), TREND), fdr=0.001)
	assert report.map_style('download_trend', args, EMPTY) == {'text': 'No significant pixel'}
	assert report.map_style('download_trend', args, {'palette': ['ff0000'], 'min': None}) == {'text': 'No valid pixel'}
	facts = dict(report.item_facts('trend_map', args, EMPTY))
	assert facts['Pixels'].endswith('no significant pixel; the smallest q that keeps pixels is 0.955')
	facts = dict(report.item_facts('trend_map', {**args, 'fdr': None, 'alpha': 0.05}, EMPTY))
	assert 'p < 0.05, no significant pixel; the smallest q' in facts['Pixels'] and 'Colours' not in facts
	a = assistant.Assistant({**assistant.DEFAULTS, 'project': 'p'})
	card = a.map_card({'tool': 'trend_map', 'args': args, 'title': 'T',
	                   'result': {**EMPTY, 'url': 'https://ee/{z}', 'bounds': [0, 0, 1, 1]}})
	assert card['legend'] == {'text': 'No significant pixel'} and card['range'] is False
	assert "'No significant pixel': 'Ningún píxel significativo'" in PAGE.read_text(encoding='utf-8')
	ds, arrays = publish._read_map(_empty_tif(tmp_path / 't.tif'))
	for lang, text in (('en', 'No significant pixel: the layer is empty'),
	                   ('es', 'Ningún píxel significativo: la capa está vacía')):
		for band in publish._bands('download_trend', args, EMPTY, arrays, None, '1', lang):
			assert [c['label'] for c in band['legend']['classes']] == [text]
			assert not publish._legend_problems(band['legend'], 'x')
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', False)
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(services, 'download_trend', lambda *a, **k: {
		**EMPTY, 'file': 'x.tif', 'name': 'T', 'bands': ['slope'], 'grid': {'width': 4, 'height': 3}, 'resolution': 250})
	cli.main(['trend-map', 'NDVI', '--sensor', 'Modis', '--region', REGION, *DATES, '--fdr', '0.001', '--out', 'x.tif'])
	out = capsys.readouterr().out
	assert 'no significant pixel' in out and '1e-06' not in out


@NODE
def test_the_earth_engine_app_says_the_same():
	"""gee/core.js in Node: the text of nothing_text, in English and in Spanish, and the check of p < alpha."""
	infos = [_none(), _none(sampled=True), _none(alpha=0.05, sampled=True), dict(_none(), min_q=None)]
	counts = [0] * trends.FDR_BINS
	counts[-30] = 5
	script = '''
var fs = require('fs'), vm = require('vm'), input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(input.gee + '/' + f, 'utf8')); });
var some = input.counts.slice();
some[0] = 1;
console.log(JSON.stringify({en: input.infos.map(function (i) { return MonitorEO.nothingText(i, 'en'); }),
	es: input.infos.map(function (i) { return MonitorEO.nothingText(i, 'es', 'difference'); }),
	none: MonitorEO.nothingSignificant(input.counts, 0.05, 250, 100),
	some: MonitorEO.nothingSignificant(some, 0.05, 250)}));'''
	gee = pathlib.Path(__file__).parents[1] / 'gee'
	run = subprocess.run(['node', '-e', script], input=json.dumps({'gee': str(gee), 'infos': infos, 'counts': counts}),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['en'] == [trends.nothing_text(i) for i in infos]
	assert out['es'] == [warnings_es.spanish(trends.nothing_text(i, 'difference')) for i in infos]
	assert out['none'] == {'alpha': 0.05, 'm': 5, 'min_q': 0.513, 'min_p': 0.513, 'scale': 250, 'sampled': True}
	assert out['some'] is None


# e) the only metric of a variable, in the QGIS plugin

@pytest.mark.parametrize('variable, metric', [('SCD', 'days'), ('SMOD', 'melt'), ('SCF', 'mean'), ('CF', 'mean')])
def test_the_only_metric_of_a_variable_is_applied(plugin, variable, metric):
	"""It was «Not applied: metric ("days"): not in its list in the panel», though the panel has it once the variable is
	chosen; a metric that the variable does not take is still said."""
	args = {'region': {'country': 'ESP'}, 'variable': variable, 'sensor': 'Modis', 'start': '2020-09-01',
	        'end': '2021-08-31', 'metric': metric}
	for analysis, field in (('time_series', 'ts_metric'), ('trend_table', 'trend_metric'),
	                        ('download_image', 'map_metric'), ('timelapse', 'anim_metric')):
		_, fields, reports = plugin.dock.panel_fields(analysis, args)
		assert 'metric' not in [r['name'] for r in reports]
		assert fields[field] == {'value': metric, 'given': True, 'name': 'metric'}
	for other in ('days', 'melt'):
		_, fields, reports = plugin.dock.panel_fields('time_series', {**args, 'variable': 'NDVI', 'metric': other})
		assert [r['name'] for r in reports] == ['metric']  # only of its variable


# f) the anomalies: their episodes, and the latest steps first

def _anomalies(n=180, regions=('x',)):
	"""A result of services.anomalies of N months from January 2010, with a drought in 2012 and in the last months."""
	rows, episodes = [], []
	for region in regions:
		for i in range(n):
			date = f'{2010 + i // 12}-{i % 12 + 1:02d}-01'
			rows.append({'region': region, 'date': date, 'value': 0.3, 'reference_mean': 0.35, 'reference_std': 0.02,
			             'z': -2.0 if date[:4] == '2012' or i >= n - 2 else 0.1, 'p_value': 0.05})
		episodes += [{'region': region, 'sign': 'negative', 'start': '2012-01-01', 'end': '2012-12-01', 'steps': 12,
		              'peak': -2.0, 'intensity': -24.0, 'mean_z': -2.0},
		             {'region': region, 'sign': 'negative', 'start': '2024-11-01', 'end': '2024-12-01', 'steps': 2,
		              'peak': -2.0, 'intensity': -4.0, 'mean_z': -2.0}]
	return {'rows': rows, 'episodes': episodes, 'summary': {r: {} for r in regions}, 'threshold': 1.5, 'step': 'monthly',
	        'unit': '1', 'title': 'Anomalies'}


ARGS = {'region': {'wdpa_id': 389011}, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2010-01-01', 'end': '2024-12-31'}


def _card(result, tool='anomalies', args=ARGS):
	return assistant.Assistant.card(assistant.Assistant.__new__(assistant.Assistant), {
		'id': 1, 'tool': tool, 'args': args, 'result': result, 'title': 'T', 'image': None})


@pytest.fixture
def _names(monkeypatch):
	monkeypatch.setattr(assistant.Assistant, 'all_names', lambda self: {})


def test_the_anomalies_show_their_episodes_and_the_latest_steps_first(_names):
	card = _card(_anomalies())
	assert card['episodes']['caption'].startswith('Episodes (consecutive steps with |z| ≥ 1.5 of the same sign)')
	assert card['episodes']['labels'] == ['Start', 'End', 'Steps', 'Peak (z)', 'Intensity (sum of z)', 'Mean z']
	assert [r[0] for r in card['episodes']['rows']] == ['2024-11-01', '2012-01-01']
	assert [r[0] for r in card['table']['rows'][:3]] == ['2024-12-01', '2024-11-01', '2024-10-01']
	assert card['table']['caption'] == 'Steps, the latest first' and card['table']['rows'][-1][0] == '2010-01-01'
	two = _anomalies(regions=('a', 'b'))
	assert [r[:2] for r in _card(two)['table']['rows'][:3]] == [['a', '2024-12-01'], ['b', '2024-12-01'],
	                                                             ['a', '2024-11-01']]
	two['episodes'] = [e for e in two['episodes'] if e['region'] == 'b']  # which region they are of, still said
	assert _card(two)['episodes']['labels'][0] == 'Region' and _card(two)['episodes']['rows'][0][0] == 'b'
	none = _card({**_anomalies(), 'episodes': []})['episodes']
	assert none['caption'] == 'No episode: no step with |z| ≥ 1.5' and none['rows'] == []


def test_the_answer_of_the_anomalies_has_the_latest_steps(monkeypatch, tmp_path, _names):
	"""It had the first 120: of a long series, the latest years did not reach the page nor the model."""
	from monitoreo import mcp_server
	monkeypatch.setattr(mcp_server, '_ready', lambda: None)
	monkeypatch.setattr(mcp_server, '_out', lambda stem, ext: str(tmp_path / f'{stem}.{ext}'))
	for regions, n in ((('x',), 180), (('a', 'b'), 100)):
		result = _anomalies(n, regions)
		monkeypatch.setattr(services, 'anomalies', lambda *a, r=result, **k: r)
		answer = json.loads(mcp_server.anomalies(**ARGS)[0])
		assert len(answer['rows']) == 120 and answer['rows'][-1] == result['rows'][-1]
		assert answer['rows'][0]['date'] == ('2015-01-01' if n == 180 else result['rows'][40]['date'])  # in their order
		assert [r for r in result['rows'] if r in answer['rows']] == answer['rows']
		assert answer['rows_note'] == f'the latest 120 of {n * len(regions)} steps: all of them in the CSV'
	assert _card(answer)['table']['caption'] == f"Steps, the latest first ({answer['rows_note']})"


def test_the_report_has_the_episodes_before_the_steps(tmp_path):
	annex = []
	page = report._item({'tool': 'anomalies', 'args': ARGS, 'result': _anomalies(24)}, 1, {}, annex)
	assert page.index('Episodes (consecutive') < page.index('2024-11-01') < page.index('2010-01-01') and not annex
	long = _anomalies()
	page = report._item({'tool': 'anomalies', 'args': ARGS, 'result': {**long, 'rows_note': 'the latest 120 of 300 steps'}},
	                    1, {}, annex)
	assert 'Episodes (consecutive' in page and '(the latest 120 of 300 steps)' in page and len(annex) == 1
	assert annex[0].index('2010-01-01') < annex[0].index('2024-12-01')  # in the document, in their order


@NODE
def test_the_tables_of_the_anomalies_in_the_page_and_in_spanish():
	got = _page('''
const t = {caption: 'Steps, the latest first', labels: ['Date'], rows: [['2024-12-01']]};
const none = {caption: 'No episode: no step with |z| ≥ 1.5', labels: [], rows: []};
uiLang = 'es';
console.log(JSON.stringify({one: texts(table(t)), none: texts(table(none)), es: [
	'Steps, the latest first', 'Steps, the latest first (the latest 120 of 180 steps: all of them in the CSV)', none.caption,
	'Episodes (consecutive steps with |z| ≥ 1.5 of the same sign), the latest first', 'Peak (z)', 'Mean z'].map(tr)}));
''', ('const ES = {', "let uiLang = 'en'"), ('const english =', 'const ATTRS ='),
	            ('const SHORT_ROWS', 'function mapButton'), ('function fmt(v)', 'function status('))
	assert got['one'] == ['Steps, the latest first', 'Date', '2024-12-01']
	assert got['none'] == ['No episode: no step with |z| ≥ 1.5']
	assert got['es'] == ['Pasos, los más recientes primero',
	                     'Pasos, los más recientes primero (los 120 últimos de 180: todos están en el CSV)',
	                     'Ningún episodio: ningún paso con |z| ≥ 1.5',
	                     'Episodios (pasos seguidos con |z| ≥ 1.5 del mismo signo), los más recientes primero', 'Pico (z)',
	                     'z media']


# g) the significance in the titles of the trend maps

def test_the_title_of_a_trend_map_says_its_significance():
	args = {**ARGS, 'step': 'annual'}
	title = publish.default_title('download_trend', args)
	assert 'significant' not in title
	assert publish.default_title('download_trend', {**args, 'alpha': 0.05}) == \
		title + ', significant pixels only (p < 0.05)'
	assert publish.default_title('download_trend', {**args, 'fdr': 0.1}) == \
		title + ', significant pixels only (FDR q = 0.1, Benjamini-Hochberg)'
	assert publish.default_title('download_trend', {**args, 'fdr': 0.1}, 'es').endswith(
		', solo píxeles significativos (FDR q = 0,1, Benjamini-Hochberg)')
	assert publish.default_title('download_trend', {**args, 'alpha': 0.01}, 'es').endswith(
		', solo píxeles significativos (p < 0,01)')
	a = assistant.Assistant.__new__(assistant.Assistant)
	a.names, a.layers = {}, {}
	for tool in ('trend_map', 'download_trend'):  # once in the titles of the assistant
		for title, q in ((a.titled(tool, {**args, 'fdr': 0.1}), '0.1'), (a.titled_es(tool, {**args, 'fdr': 0.1}), '0,1')):
			assert title.count(f'FDR q = {q}') == 1, title


# what the review of these changes found

@pytest.mark.filterwarnings('ignore')
@pytest.mark.parametrize('more', [{'vmin': 0.001}, {'output': 'z', 'vmin': 2}, {'output': 'intercept', 'vmin': 2}])
def test_an_empty_trend_map_with_an_end_of_its_colours(monkeypatch, more):
	"""The end given was compared with that of a map without values: «beyond the other end (1e-06)», and no warning."""
	_services(monkeypatch)
	res = services.trend_map(*TREND, fdr=0.001, **more)
	assert res['min'] is None and res['max'] is None and res['none_significant']['min_q'] == 0.955


def test_the_smallest_q_keeps_pixels_when_given():
	"""q = min_q may be exactly the rate of a bin that ends at a power of ten: some pixels pass, whatever the rounding."""
	for k, edge in ((999, 0.01), (899, 0.001), (799, 0.0001)):
		assert trends.fdr_edges()[k] == pytest.approx(edge)
		for m in range(2, 400):
			counts = [0] * trends.FDR_BINS
			counts[k], counts[-1] = 1, m - 1
			q = trends._smallest(counts, trends.fdr_edges())['min_q']
			if q:
				assert trends.bh_threshold(counts, q)['significant'], (edge, m, q)


@NODE
def test_the_smallest_q_keeps_pixels_in_the_earth_engine_app():
	core = pathlib.Path(__file__).parents[1] / 'gee' / 'core.js'
	text = core.read_text(encoding='utf-8')
	body = 'var FDR_BINS = 1200, FDR_LOG_MIN = -12;\n' + '\n'.join(
		text[text.index(f'\tfunction {a}('):text.index('\n\t}\n', text.index(f'\tfunction {a}(')) + 4]
		for a in ('fdrEdges', 'bhThreshold', 'roundUp', 'smallest'))
	run = subprocess.run(['node', '-e', body + """
var bad = 0;
[999, 899, 799].forEach(function (k) {
	for (var m = 2; m < 400; m++) {
		var counts = fdrEdges(FDR_BINS).map(function () { return 0; });
		counts[k] = 1; counts[1199] = m - 1;
		var q = smallest(counts, fdrEdges(FDR_BINS)).min_q;
		if (q && !bhThreshold(counts, q).significant) bad++;
	}
});
console.log(bad);"""], capture_output=True, text=True, timeout=60)
	assert run.stdout.strip() == '0', run.stdout + run.stderr


def test_the_report_of_an_empty_map_has_no_colour_bar():
	args = dict(zip(('region', 'variable', 'sensor', 'start', 'end'), TREND), fdr=0.001)
	page = report._item({'tool': 'trend_map', 'args': args, 'result': EMPTY, 'image': 'data:image/png;base64,AA=='},
	                    1, {}, [])
	assert '<figcaption class="legend">No significant pixel</figcaption>' in page and 'class="bar"' not in page
