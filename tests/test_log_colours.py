"""The colours of the chlorophyll a: a sequential ramp whose lightness goes one way (safe for colour blindness), and a
logarithmic scale in the maps of a wide range, that changes the colours and never the values, with its legend in each
tool; and the anomalies with the same pair of colours in every tool. Without Earth Engine."""

import json
import math
import os
import re
import shutil
import subprocess

import pytest

from monitoreo import catalog, figures, maps, publish, report, services, trends

VIEWER = os.path.join(os.path.dirname(publish.__file__), 'viewer', 'assets')
CHL = catalog.find('Chl-a', 'Modis')
RANGE = (0.1, 10.0)


def _rgb(c):
	return [int(c.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)]


def _lightness(c):
	"""The lightness L* (CIE 1976, 0 to 100) of the colour C."""
	r, g, b = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (x / 255 for x in _rgb(c))]
	y = 0.2126 * r + 0.7152 * g + 0.0722 * b
	return 116 * y ** (1 / 3) - 16 if y > 0.008856 else 903.3 * y


def _painted(palette, lo, hi, v):
	"""The colour of the value V in a map of PALETTE from LO to HI, as Earth Engine, QGIS and the viewer paint it."""
	return _rgb(maps._colour_at(palette, (v - lo) / (hi - lo)))


@pytest.mark.parametrize('ref', [17, 18, 19])
def test_the_ramp_of_the_chlorophyll_goes_from_light_to_dark(ref):
	"""Its order is read by its lightness alone, without telling red from green: each colour clearly darker than the
	one before, and in even steps."""
	light = [_lightness(c) for c in catalog.find(None, ref=ref)['pm']]
	steps = [a - b for a, b in zip(light, light[1:])]
	assert min(steps) > 5 and max(steps) < 2 * min(steps) and light[0] - light[-1] > 70


def test_only_a_wide_range_of_the_chlorophyll_is_logarithmic():
	assert {e['ref'] for e in catalog.variables() if e.get('log_ramp')} == {17, 18}  # the linear model of ref 19 may be < 0
	assert maps.is_log(CHL, *RANGE) and maps.is_log(CHL, 1, 10)
	assert not maps.is_log(CHL, 1, 9.9) and not maps.is_log(CHL, 0, 10) and not maps.is_log(CHL, -1, 10)
	assert not maps.is_log(CHL, None, None) and not maps.is_log(None, *RANGE)
	assert not maps.is_log(CHL, *RANGE, palette=['000000', 'ffffff'])  # the colours of the user, as they are given
	assert not maps.is_log(catalog.find('NDVI', 'Modis'), *RANGE)
	# the standard deviation and the coefficient of variation are not the concentration
	spec = services.make_spec('Chl-a', 'Modis', '2020-01-01', '2020-12-31', metric='cv')
	assert not services.ramp_entry(spec)['log_ramp']
	assert services.ramp_entry(dict(spec, metric='mean'))['log_ramp']


def test_each_value_has_the_colour_of_its_logarithm():
	palette, log = maps.ramp_between(CHL, *RANGE)
	assert log and len(palette) == maps.log_size(*RANGE) == 50 and (palette[0], palette[-1]) == (CHL['pm'][0], CHL['pm'][-1])
	n = len(palette)
	for i in range(n):  # exact at each of its colours
		v = RANGE[0] + (RANGE[1] - RANGE[0]) * i / (n - 1)
		assert palette[i] == maps._colour_at(CHL['pm'], math.log(v / RANGE[0]) / math.log(RANGE[1] / RANGE[0]))
	# 1 is the middle of 0.1 to 10: that of the ramp (in a linear one, it would be almost the first colour)
	assert max(abs(a - b) for a, b in zip(_painted(palette, *RANGE, 1.0), _rgb(CHL['pm'][5]))) <= 6
	assert maps.ramp_between(CHL, 1, 5) == (CHL['pm'], False)


def test_the_bar_of_the_legend_has_the_colours_of_the_map():
	"""The bar on a logarithmic axis: at each place, the colour that the map paints for the value written there, also
	between 0.05 and 20, where the first colours of the palette are far apart."""
	for lo, hi in (RANGE, (0.05, 20.0)):
		palette = maps.ramp_between(CHL, lo, hi)[0]
		bar = maps.legend_colours(palette, lo, hi)
		for i in range(0, len(bar), 7):
			v = lo * (hi / lo) ** (i / (len(bar) - 1))
			assert _rgb(bar[i]) == _painted(palette, lo, hi, v), v


def test_the_low_values_of_a_very_wide_range_are_told_apart():
	"""From 0.02 to 20 (1000 times), the colour painted at 0.1 is not almost that of 0.02: at least half the way that the
	logarithm gives it."""
	lo, hi = 0.02, 20.0
	palette = maps.ramp_between(CHL, lo, hi)[0]
	light = [_lightness('%02x%02x%02x' % tuple(c)) for c in (_painted(palette, lo, hi, lo), _painted(palette, lo, hi, 0.1),
	                                                        _rgb(maps._colour_at(CHL['pm'], math.log(5) / math.log(1000))))]
	assert light[0] - light[1] > 0.5 * (light[0] - light[2])
	assert maps.log_size(lo, hi) == 256


def test_the_frames_with_their_own_range_have_no_single_bar():
	st = maps.frame_stretch([(0.1, 5), (0.5, 1)], (1, 99), False, False, log=True)
	assert st['log_frames'] and 'log' not in st and st['text'].endswith('10 times their minimum or more, on a logarithmic scale')
	assert publish.stretch_text_es(st).endswith('10 o más veces su mínimo, en escala logarítmica')
	html = report._legend({'min': 0.1, 'max': 5.0, 'palette': CHL['pm'], 'stretch': st, 'unit': ''})
	assert 'gradient' not in html and '0.1 – 5' in html


def test_the_palette_of_the_user_is_not_said_to_be_logarithmic(tmp_path):
	import numpy as np
	res = {'min': 0.1, 'max': 10.0, 'palette': maps.ramp_between(CHL, *RANGE)[0],
	       'stretch': maps.stretch_of(None, (1, 99), False, False, log=True)}
	(band,) = _report(tmp_path, np.geomspace(0.1, 10, 400).reshape(20, 20), ['ffffff', '000000'], **res)
	assert 'log' not in band['legend'] and 'logarithmic' not in band['legend']['how']


def test_the_scale_is_said_in_words():
	st = maps.stretch_of(None, (1, 99), False, False, log=True)
	assert st['log'] is True and st['text'].endswith('over the region, on a logarithmic scale')
	assert 'log' not in maps.stretch_of(None, (1, 99), False, False)
	assert publish.stretch_text_en(st).endswith(', on a logarithmic scale')
	assert publish.stretch_text_es(st).endswith(', en escala logarítmica')
	assert publish.stretch_text_es({'method': 'given'}) == 'rango dado por el usuario (vmin y vmax)'


def test_the_legend_of_the_reports():
	palette = maps.ramp_between(CHL, *RANGE)[0]
	res = {'min': 0.1, 'max': 10.0, 'palette': palette, 'unit': 'mg m⁻³',
	       'stretch': maps.stretch_of(None, (1, 99), False, False, log=True)}
	html = report._legend(res)
	assert '<i>1</i>' in html and '#' + maps.legend_colours(palette, *RANGE)[25] in html
	plain = report._legend(dict(res, stretch=maps.stretch_of(None, (1, 99), False, False)))
	assert '<i>' not in plain and '#' + palette[25] in plain


def test_the_ticks_of_the_figures():
	assert figures.log_values(0.1, 10) == [0.1, 0.2, 0.5, 1, 2, 5, 10]
	assert figures.log_values(0.13, 7) == [0.2, 0.5, 1, 2, 5]
	assert figures.log_values(0.01, 100) == [0.01, 0.1, 1, 10, 100]


def test_the_figure_has_a_logarithmic_bar(tmp_path, monkeypatch):
	pytest.importorskip('matplotlib')
	import io
	import numpy as np
	from matplotlib import figure, image
	buf = io.BytesIO()
	image.imsave(buf, np.full((40, 60, 3), 0.5), format='png')
	bars = []
	save = figure.Figure.savefig
	monkeypatch.setattr(figure.Figure, 'savefig', lambda self, *a, **k: bars.append(self.axes[-1]) or save(self, *a, **k))
	vis = {'min': 0.1, 'max': 10.0, 'palette': maps.ramp_between(CHL, *RANGE)[0]}
	for log in (True, False):
		figures.map_figure(buf.getvalue(), [-5, 35, -1, 37], vis, 'mg m⁻³', path=str(tmp_path / f'{log}.png'), dpi=60,
		                   log=log)
	assert [b.get_xscale() for b in bars] == ['log', 'linear']
	assert [t.get_text() for t in bars[0].get_xticklabels()] == ['0.1', '0.2', '0.5', '1', '2', '5', '10']


def _report(tmp_path, values, user=None, **result):
	gdal = pytest.importorskip('osgeo.gdal')
	import numpy as np
	path = str(tmp_path / 'chl.tif')
	ds = gdal.GetDriverByName('GTiff').Create(path, values.shape[1], values.shape[0], 1, gdal.GDT_Float32)
	srs = __import__('osgeo.osr', fromlist=['osr']).SpatialReference()
	srs.ImportFromEPSG(32630)
	ds.SetProjection(srs.ExportToWkt())
	ds.SetGeoTransform([300000, 4600, 0, 4050000, 0, -4600])
	ds.GetRasterBand(1).SetNoDataValue(-9999)
	ds.GetRasterBand(1).WriteArray(values.astype(np.float32))
	ds = None
	args = {'region': {'sea': 3324}, 'variable': 'Chl-a', 'sensor': 'Modis', 'start': '2020-01-01', 'end': '2020-12-31'}
	return publish._bands('download_image', args, dict(result, file=path), {'value': values}, user, 'mg m⁻³')


def test_the_legend_of_the_viewer(tmp_path):
	"""The palette of the service with its scale; and that of a file without its result, from its own values."""
	import numpy as np
	values = np.geomspace(0.1, 10, 400).reshape(20, 20)
	palette = maps.ramp_between(CHL, *RANGE)[0]
	res = {'min': 0.1, 'max': 10.0, 'palette': palette, 'unit': 'mg m⁻³',
	       'stretch': maps.stretch_of('the values of the file', (1, 99), False, False, log=True)}
	(band,) = _report(tmp_path, values, **res)
	assert band['legend']['log'] is True and band['legend']['palette'] == ['#' + c for c in palette]
	assert band['legend']['how'].endswith(', on a logarithmic scale')
	(band,) = _report(tmp_path, values)
	assert band['legend']['log'] is True and len(band['legend']['palette']) >= maps.LOG_COLOURS[0]
	assert band['legend']['how'].count('on a logarithmic scale') == 1
	(band,) = _report(tmp_path, np.linspace(1, 3, 400).reshape(20, 20))
	assert 'log' not in band['legend'] and band['legend']['palette'] == ['#' + c for c in CHL['pm']]


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_bar_of_the_viewer_is_that_of_the_package():
	"""barColours of map.js, with the numbers of maps.legend_colours."""
	with open(os.path.join(VIEWER, 'map.js'), encoding='utf-8') as f:
		js = f.read()
	fn = js[js.index('function barColours(L)'):js.index('function style(result')]
	palette = maps.ramp_between(CHL, *RANGE)[0]
	legend = {'min': 0.1, 'max': 10.0, 'palette': ['#' + c for c in palette], 'log': True}
	run = subprocess.run(['node', '-e', fn + f'console.log(JSON.stringify([barColours({json.dumps(legend)}), '
	                      f'barColours({json.dumps(dict(legend, log=False))})]))'], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	log, linear = json.loads(run.stdout)
	assert [[int(x) for x in re.findall(r'\d+', c)] for c in log] == [_rgb(c) for c in maps.legend_colours(palette, *RANGE)]
	assert linear == legend['palette']


def test_the_anomalies_have_one_pair_of_colours():
	"""Those of trends.SIGNS (brown and teal) in the viewer too, for the results without their own."""
	with open(os.path.join(VIEWER, 'viewer.css'), encoding='utf-8') as f:
		css = f.read()
	light = css[:css.index('prefers-color-scheme: dark')]
	assert [re.search(rf'--{k}: #([0-9a-f]{{6}});', light).group(1) for k in ('below', 'above')] == list(trends.SIGNS)
	assert css.count('--below:') == css.count('--above:') == css.count('--series-other:') == 3  # and both dark themes
	with open(os.path.join(VIEWER, 'charts.js'), encoding='utf-8') as f:
		js = f.read()
	spec = js[js.index('function anomaliesSpec'):js.index('function comparisonYearsSpec')]
	assert "[MO.css('--below'), MO.css('--above')]" in spec and '--series' not in spec
