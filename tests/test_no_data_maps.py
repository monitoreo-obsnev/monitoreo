"""The pixels of the region without data in a map (coverage.no_data, maps.count_pixels, figures.hatch) and the colours of the
albedo (issue 573): what each tool says of them, in English and Spanish, in Python and in the core of the Earth Engine app, and
a ramp of the albedo that no one takes for them, without Earth Engine."""

import io
import json
import os
import shutil
import subprocess

import numpy as np
import pytest

from monitoreo import assistant, catalog, cli, coverage, figures, maps, report, report_es, sensors, services, trends

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
SUMMER = ('2026-06-01', '2026-08-31')
LANDSAT = services.make_spec('ALBEDO', 'Landsat', *SUMMER, metric='mean')
CASES = [  # (arguments of make_spec, share, compared, the English text, the Spanish one)
	(('ALBEDO', 'Landsat'), {}, 0.0333, None,
	 '3.3% of the region has no data in the map: the pixel filters (clouds, water, snow, aerosols) removed it from every image, or no '
	 'image has a value there. Compare with the map without the filters.',
	 'El 3,3 % de la región no tiene datos en el mapa: los filtros por píxel (nubes, agua, nieve, aerosoles) quitaron esos píxeles de '
	 'todas las imágenes, o ninguna imagen tiene ahí un valor. Compáralo con el mapa sin los filtros.'),
	(('ALBEDO', 'Landsat'), {'where': [{'variable': 'SLOPE', 'max': 3}], 'quality': {'water': False, 'snow': False, 'aerosols': False}},
	 0.1234, 'periods',
	 '12% of the pixels that the conditions keep have no data in one of the two periods, or in both: the pixel filter (clouds) removed '
	 'them from every image, or no image has a value there. Compare with the map without the filter.',
	 'El 12 % de los píxeles que dejan las condiciones no tiene datos en uno de los dos periodos, o en ninguno: el filtro por píxel '
	 '(nubes) quitó esos píxeles de todas las imágenes, o ninguna imagen tiene ahí un valor. Compáralo con el mapa sin el filtro.'),
	(('ELEVATION', 'Copernicus'), {}, 0.0004, None, 'Less than 0.1% of the region has no data in the map: no image has a value there.',
	 'Menos del 0,1 % de la región no tiene datos en el mapa: ninguna imagen tiene ahí un valor.'),
	(('TMEAN', 'ERA5-Land'), {}, 0.9999, 'z',
	 'More than 99% of the region has no data in the map: no image has a value there, or too few years of the reference do.',
	 'Más del 99 % de la región no tiene datos en el mapa: ninguna imagen tiene ahí un valor, o lo tienen muy pocos años de la referencia.'),
	(('NDVI', 'Sentinel-2'), {'exclude_landcover': [40], 'metric': 'sum'}, 0.02, 'trend',
	 '2.0% of the pixels that the conditions keep have no data in the map: the pixel filters (clouds, water, snow) removed them from '
	 'every image, or from too many for a whole sum, or no image has a value there, or too few years do. Compare with the map without '
	 'the filters.',
	 'El 2,0 % de los píxeles que dejan las condiciones no tiene datos en el mapa: los filtros por píxel (nubes, agua, nieve) quitaron '
	 'esos píxeles de todas las imágenes, o de demasiadas para una suma completa, o ninguna imagen tiene ahí un valor, o lo tienen muy '
	 'pocos años. Compáralo con el mapa sin los filtros.'),
	(('BURNDATE', 'Modis'), {}, 0.5, None, '50% of the region has no value in the map.',
	 'El 50 % de la región no tiene ningún valor en el mapa.'),
]


def _spec(names, options):
	static = names[0] == 'ELEVATION'
	return services.make_spec(*names, *((None, None) if static else SUMMER), **dict(
		{'metric': 'min' if names[0] == 'BURNDATE' else 'mean'}, **options))


@pytest.mark.parametrize('names, options, share, compared, english, spanish', CASES)
def test_the_sentence(names, options, share, compared, english, spanish):
	said = coverage.no_data(_spec(names, options), share, compared)
	assert said['text'] == english and report_es.no_data(said) == spanish


def test_nothing_is_said_without_pixels_without_data():
	said = coverage.no_data(LANDSAT, 0.0)
	assert said['why'] is None and said['text'] is None and said['percent'] == 0
	assert report_es.no_data(said) is None and assistant.no_data_legend({'no_data': said}) == {}
	assert cli._no_data({'no_data': said}) == '' and cli._no_data({}) == ''
	assert services._no_data(LANDSAT, None, None, 30, {'value_count': 5, 'all_count': 5})['no_data']['text'] is None


def test_the_share():
	assert maps.no_data_share({'value_count': 97, 'all_count': 100}) == pytest.approx(0.03)
	assert maps.no_data_share({'all_count': 10}) == 1  # no pixel with data
	assert maps.no_data_share({}) is None and maps.no_data_share(None) is None and maps.no_data_share({'all_count': 0}) is None
	assert maps.no_data_share({'value_count': 11, 'all_count': 10}) == 0


def test_a_count_that_failed_is_not_asked_again(monkeypatch):
	import ee

	class Image:
		def __getattr__(self, name):
			return lambda *a, **k: self

		def getInfo(self):
			raise ee.EEException('Computation timed out.')
	image, asked = Image(), []
	monkeypatch.setattr(maps.ee, 'Image', lambda *a: image)
	monkeypatch.setattr(maps.ee, 'Reducer', image)
	monkeypatch.setattr(maps, '_with_all', lambda img, kept: image)
	monkeypatch.setattr(maps, '_reducer', lambda *a: image)
	monkeypatch.setattr(maps, 'count_pixels', lambda *a: asked.append(a) or {})
	counted = {}
	maps.vis_params(image, None, {'pm': ['000000', 'ffffff'], 'minp': 0, 'maxp': 1}, 30, counted=counted)
	assert counted == {'failed': True}
	assert services._no_data(LANDSAT, image, None, 30, counted) == {} and not asked


def test_the_pixels_left_out_by_the_conditions_are_not_grey(monkeypatch):
	"""The grey of the preview is made with the mask of the conditions of the map (services._kept)."""
	seen = []
	monkeypatch.setattr(services, '_kept_mask', lambda spec, regions, res: (spec, res))
	monkeypatch.setattr(maps, 'filled', lambda regions, kept=None, *a: seen.append(kept) or 'grey')
	monkeypatch.setattr(maps, 'coarse', lambda img, *a: img)
	monkeypatch.setattr(maps, 'with_outline', lambda img, vis, regions, grey=None: seen.append(grey))
	monkeypatch.setattr(maps, 'thumbnail', lambda *a, **k: b'')

	class Any:
		def __getattr__(self, name):
			return lambda *a: self
	services._preview({'bounds': [0, 0, 1, 1]}, Any(), {}, Any(), 30, 'map.png', grey=LANDSAT)
	services._preview({'bounds': [0, 0, 1, 1]}, Any(), {}, Any(), 30, 'map.png')
	assert seen == [(LANDSAT, 30), 'grey', None]


@pytest.mark.ee
def test_the_share_and_the_grey_with_a_condition(tmp_path):
	"""A fixed layer has data in every pixel that a condition keeps: nothing to say, and no grey in its preview nor figure."""
	from matplotlib.image import imread
	region, where = {'bbox': [-2.85, 36.74, -2.79, 36.79]}, [{'variable': 'SLOPE', 'max': 3}]
	path = str(tmp_path / 'map.png')
	res = services.map_layer(region, 'ELEVATION', 'Copernicus', where=where, thumbnail=path)
	assert res['no_data']['text'] is None
	rgb = np.round(imread(path)[..., :3] * 255).astype(int)
	assert (rgb == 0xd9).all(-1).mean() < 0.001
	said = services.download_image(region, 'ELEVATION', 'Copernicus', where=where, path=str(tmp_path / 'map.tif'))['no_data']
	assert said['percent'] < 0.1 and said['of'] == 'kept'


def test_every_tool_says_it():
	result = {'no_data': coverage.no_data(LANDSAT, 0.0333), 'min': 0.1, 'max': 0.5, 'unit': '[unitless]', 'palette': ['000000', 'ffffff']}
	args = {'region': {'admin3': ['04902']}, 'variable': 'ALBEDO', 'sensor': 'Landsat', 'start': SUMMER[0], 'end': SUMMER[1]}
	for tool in ('map_layer', 'map_figure', 'download_image', 'compare_map', 'download_comparison'):
		facts = dict(report.item_facts(tool, args, result))
		assert facts['Pixels without data'] == CASES[0][4], tool
	assert report_es.fact('Pixels without data', CASES[0][4], args, result) == ('Píxeles sin datos', CASES[0][5])
	assert assistant.no_data_legend(result) == {'no_data': CASES[0][4], 'no_data_es': CASES[0][5]}
	assert cli._no_data(result) == ' | ' + CASES[0][4]


def _png(a):
	from matplotlib.image import imsave
	out = io.BytesIO()
	imsave(out, a, format='png')
	return out.getvalue()


def _map():
	"""A map of 200 x 200 pixels with data on its left half, in a region of its columns 20 to 180."""
	img, region = np.zeros((200, 200, 4)), np.zeros((200, 200, 4))
	region[:, 20:180] = [0.85, 0.85, 0.85, 1]
	img[:, 20:100] = [1, 1, 0, 1]
	return img, region


def test_the_hatch_is_only_where_the_region_has_no_data():
	img, region = _map()
	out, some = figures.hatch(img, region)
	assert some and (out[:, 20:100] == [1, 1, 0, 1]).all()  # the map as it was
	assert (out[:, :20, 3] == 0).all() and (out[:, 180:, 3] == 0).all()  # outside the region, nothing
	colours = {tuple(np.round(c * 255).astype(int)[:3]) for c in out[:, 100:180].reshape(-1, 4)}
	assert colours == {(0xd9,) * 3, (0x8c,) * 3}  # two greys: stripes
	assert (out[:, 100:180, 3] == 1).all()
	flat = figures.hatch(img, region, False)[0][:, 100:180]  # where having no value is a result
	assert {tuple(np.round(c * 255).astype(int)[:3]) for c in flat.reshape(-1, 4)} == {(0xd9,) * 3}
	full = region.copy()
	assert figures.hatch(full, region)[1] is False
	assert figures.hatch(img, region[:50])[1] is False  # of another size: the map as it was


@pytest.mark.parametrize('classes', [None, [{'value': 1, 'label': 'one', 'color': '#ffff00'}]])
def test_the_legend_of_the_figure(tmp_path, monkeypatch, classes):
	from matplotlib.figure import Figure
	legends, was = [], Figure.legend
	monkeypatch.setattr(Figure, 'legend', lambda self, *a, **k: legends.append([h.get_label() for h in k['handles']]) or was(self, *a, **k))
	img, region = _map()

	def draw(**options):
		legends.clear()
		figures.map_figure(_png(img), [-2.9, 36.6, -2.7, 36.8], {'min': 0, 'max': 1, 'palette': ['000000', 'ffff00']},
		                   path=str(tmp_path / 'map.png'), dpi=72, classes=classes, **options)
		return [label for legend in legends for label in legend]
	first = ['one'] if classes else []
	assert draw() == first
	assert draw(region_png=_png(region), percent=3.33) == first + ['no data (3.3% of the region)']
	assert draw(region_png=_png(region), no_data='no value') == first + ['no value']  # its share could not be counted
	assert draw(region_png=_png(np.where(region[..., 3:] > 0, img, 0)), percent=0.02) == first + ['no data (less than 0.1% of the region)']


def _lab(rgb):
	"""The CIE L*a*b* (D65) of linear RGB."""
	m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
	x = (np.clip(rgb, 0, 1) @ m.T) / [0.9505, 1, 1.089]
	f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
	return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


# Machado, Oliveira & Fernandes (2009), https://doi.org/10.1109/TVCG.2009.113: severity 1
VISION = {'normal': np.eye(3),
          'protan': [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
          'deutan': [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]}


def _seen(palette, vision):
	c = np.array([[int(str(p).lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)] for p in palette])
	linear = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
	return _lab(linear @ np.array(VISION[vision]).T)


@pytest.mark.parametrize('vision', VISION)
def test_the_albedo_is_not_taken_for_a_pixel_without_data(vision):
	entries = [e for e in catalog.variables() if e['index'] == 'ALBEDO']
	assert {e['sensor'] for e in entries} == {'Landsat', 'Modis', 'Sentinel-2'} and len({tuple(e['pm']) for e in entries}) == 1
	ramp = _seen(entries[0]['pm'], vision)
	for blank in ('ffffff', maps.NO_DATA):
		assert np.linalg.norm(ramp - _seen([blank], vision), axis=1).min() > 15, blank
	assert (np.diff(ramp[:, 0]) > 0).all()  # always lighter with more albedo
	change = _seen(trends.DIVERGING_NEUTRAL, vision)
	half = len(change) // 2
	for less, more in zip(change[:half], change[:half:-1]):  # the two sides of 0, at the same distance
		assert np.linalg.norm(less - more) > 15


def test_the_changes_of_the_albedo_by_its_id():
	assert sensors.is_neutral('MODIS/061/MCD43A3', ['Albedo_BSA_shortwave', 'Albedo_WSA_shortwave'])
	assert not sensors.is_neutral('MODIS/061/MCD43A3', ['BRDF_Albedo_Band_Mandatory_Quality_shortwave'])
	assert not sensors.is_neutral('MODIS/061/MOD13Q1', ['NDVI']) and not sensors.is_neutral('MODIS/061/MCD43A3', [])


@pytest.mark.skipif(not shutil.which('node'), reason='without Node')
def test_the_core_of_the_app_says_the_same():
	sources = ''
	for name in ('catalog.js', 'core.js'):
		with open(os.path.join(GEE, name), encoding='utf-8') as f:
			sources += f.read() + '\n'
	cases = [{'index': n[0], 'sensor': n[1], 'quality': o.get('quality'), 'where': bool(o.get('where') or o.get('exclude_landcover')), 'metric': o.get('metric', 'mean'), 'share': s, 'compared': c}
	         for n, o, s, c, _, _ in CASES]
	code = sources + """
	var out = JSON.parse(require('fs').readFileSync(0, 'utf8')).map(function (c) {
		var e = MonitorEO.findEntry(c.index, c.sensor);
		var s = {ref: e.ref, quality: c.quality || {}, where: c.where ? [{}] : null, metric: c.metric};
		var said = MonitorEO.noData(s, {value_count: 10000 * (1 - c.share), all_count: 10000}, c.compared);
		return [MonitorEO.noDataText(said, 'en'), MonitorEO.noDataText(said, 'es')];
	});
	var of = function (e) { return MonitorEO.diverging(e)[0]; };
	console.log(JSON.stringify([out, MonitorEO.noData({ref: 1}, null), MonitorEO.noDataText(null, 'en'),
		['Landsat', 'Modis', 'Sentinel-2'].map(function (x) { return of(MonitorEO.findEntry('ALBEDO', x)); }),
		of({custom: true, col: 'MODIS/061/MCD43A3', band: 'Albedo_BSA_shortwave'}),
		of({custom: true, col: 'MODIS/061/MCD43A3', band: 'BRDF_Albedo_Band_Mandatory_Quality_shortwave'})]));"""
	run = subprocess.run(['node', '-'], input=code.replace("require('fs').readFileSync(0, 'utf8')", json.dumps(json.dumps(cases))),
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr[-2000:]
	texts, none, empty, ramps, by_id, quality = json.loads(run.stdout)
	assert texts == [[en, es] for *_, en, es in CASES]
	assert none is None and empty == '' and ramps == [trends.DIVERGING_NEUTRAL[0]] * 3 and by_id == ramps[0]
	assert quality == trends.DIVERGING[0]


def test_no_function_of_the_package_hides_another():
	"""Two functions with one name in a module: the second replaces the first without an error, as `_kept` did with the titles of
	the burn severity (issue 573)."""
	import ast
	import collections
	import pathlib

	import monitoreo
	for path in pathlib.Path(monitoreo.__file__).parent.glob('*.py'):
		names = collections.Counter(node.name for node in ast.parse(path.read_text(encoding='utf-8')).body
		                            if isinstance(node, (ast.FunctionDef, ast.ClassDef)))
		assert not [name for name, n in names.items() if n > 1], path.name
