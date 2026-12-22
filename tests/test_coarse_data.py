"""The statistics of coarse data (the climate) over a region: on finer pixels, so that each pixel of the data weighs as
its area in the region (timeseries.is_coarse, fine_pixel and data_pixels, and their port in gee/core.js)."""

import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, coverage, services, timeseries

GEE = os.path.join(os.path.dirname(__file__), '..', 'gee')
ORDESA = 156.5e6  # m²


def _spec(e):
	period = [] if e.get('static') else ['2020-01-01', '2020-12-31']
	return services.make_spec(e['index'], e['sensor'], *period, collection=None if e.get('static') else e['col'],
	                          metric=e.get('metric') or 'mean')


def test_the_climate_is_coarse_and_the_images_are_not():
	coarse = {(e['sensor'], e['index'] if e['sensor'] == 'Modis' else '') for e in catalog.variables()
	          if not e.get('two_periods') and timeseries.is_coarse(_spec(e), float(e['m']))}
	# not the class codes nor the products of MODIS on its grid, but its chlorophyll of the sea, of 4.6 km in degrees
	assert coarse == {(s, '') for s in ('ERA5-Land', 'TerraClimate', 'CHIRPS', 'SPEIbase', 'WorldClim')} | {
		('Modis', 'Chl-a')}
	era5 = services.make_spec('TMEAN', 'ERA5-Land', '2020-01-01', '2020-12-31')
	assert not timeseries.is_coarse(era5, 20000.0)  # only at the resolution of the data
	assert not timeseries.is_coarse(era5, 1000.0) and not timeseries.is_coarse(era5, None)


def test_the_fine_pixel():
	assert timeseries.fine_pixel(11132) == timeseries.fine_pixel(11132, ORDESA) == pytest.approx(695.75)
	assert timeseries.fine_pixel(11132, 4e12) == pytest.approx(2000)  # a big region: a million pixels
	assert timeseries.fine_pixel(11132, 5e14) == 11132  # the Earth: never coarser than the data


def test_n_pixels_are_those_of_the_data():
	assert timeseries.data_pixels(323, 11132, 695.75) == 1  # as many as the area of Ordesa, in pixels of 124 km²
	assert timeseries.data_pixels(1, 11132, 695.75) == 1  # never 0 with data
	assert timeseries.data_pixels(2560, 11132, 695.75) == 10
	assert timeseries.data_pixels(0, 11132, 695.75) == 0 and timeseries.data_pixels(None, 11132, 695.75) is None


def _rows(**regions):
	return [{'region': k, 'date': f'2020-0{i + 1}-01', 'n_pixels': n} for k, v in regions.items() for i, n in enumerate(v)]


FEW = [('ERA5-Land', 'TMEAN', 11132, _rows(Ordesa=[2, 1, 0], Andes=[60, 3])),  # that of the step with the most
       ('ERA5-Land', 'TMEAN', 11132, _rows(Andes=[60, 10], Sea=[0, None])),  # enough, and without data: none
       ('ERA5-Land', 'TMEAN', 1000, _rows(Ordesa=[157], Andes=[5000])),  # on finer pixels: as many of the data
       ('ERA5-Land', 'TMEAN', 50000, _rows(A=[4], B=[12])),  # coarser than the data: the pixels of the scale
       ('ERA5-Land', 'TMEAN', 11132, _rows(**{f'P{i}': [i + 1] for i in range(8)})),  # the names of some only
       ('TerraClimate', 'TMAX', 4638.3, [{'region': 'A', 'zone_label': '1500-2000 m', 'n_pixels': 3},
                                         {'region': 'A', 'zone_label': '< 1500 m', 'n_pixels': 40}]),
       ('ERA5-Land', 'TMEAN', 11132, _rows(A=[50]) + _rows(A=[4])),  # two features of the same name
       ('Modis', 'NDVI', 250, _rows(A=[2])), ('ELEVATION', None, 30, _rows(A=[2]))]


def _few_entry(sensor, index):
	return next(e for e in catalog.variables() if (e['index'] == sensor if index is None else
	                                                e['sensor'] == sensor and e['index'] == index))


def _few(case):
	sensor, index, scale, rows = case
	return timeseries.few_pixels(rows, _spec(_few_entry(sensor, index)), scale)


def test_the_warning_of_few_pixels():
	texts = [_few(c) for c in FEW]
	assert texts[0].startswith('Fewer than 10 pixels of ERA5-Land (of about 11.1 km) in: Ordesa (about 2). ')
	assert 'Andes' not in texts[0] and texts[1] is None
	assert 'in: Ordesa (about 1). ' in texts[2]
	assert '(of about 50 km) in: A (about 4). ' in texts[3]
	assert 'P0 (about 1); P1 (about 2); P2 (about 3); P3 (about 4); P4 (about 5); and 3 more. ' in texts[4]
	assert 'A, 1500-2000 m (about 3). ' in texts[5]
	assert 'in: A (about 4). ' in texts[6]
	assert texts[7] is None and texts[8] is None


def test_the_series_warns_of_few_pixels(monkeypatch):
	class Regions:
		def geometry(self):
			return None

		def size(self):
			return self

		def getInfo(self):
			return 1

	monkeypatch.setattr(timeseries, 'region_crs', lambda r: 'EPSG:32631')
	monkeypatch.setattr(timeseries.areas, 'max_area', lambda r: ORDESA)
	monkeypatch.setattr(timeseries, '_fetch', lambda *a, **k: _rows(Ordesa=[2]))
	era5, steps = _spec(_few_entry('ERA5-Land', 'TMEAN')), [('2020-01-01', '2020-02-01')]
	with pytest.warns(coverage.FewPixelsWarning, match='Ordesa'):
		timeseries.series(era5, Regions(), scale=11132, steps=steps)
	with warnings.catch_warnings():  # not the count of the images
		warnings.simplefilter('error')
		timeseries.series(era5, Regions(), metric='count', scale=11132, steps=steps)


JS = """
const fs = require('fs'), path = require('path');
global.exports = undefined;
['catalog.js', 'core.js'].forEach(function (f) { (0, eval)(fs.readFileSync(path.join(process.argv[1], f), 'utf8')); });
var input = JSON.parse(fs.readFileSync(0, 'utf8')), mo = MonitorEO;
process.stdout.write(JSON.stringify({
	coarse: input.refs.map(function (r) { var e = mo.entryOf({ref: r}); return mo.isCoarse(e, Number(e.m)); }),
	fine: input.fine.map(function (c) { return mo.finePixel(c[0], c[1]); }),
	pixels: input.pixels.map(function (c) { return mo.dataPixels(c[0], c[1], c[2]); }),
	few: input.few.map(function (c) { return mo.fewPixels(c[2], mo.entryOf({ref: c[0]}), c[1]); })}));
"""


@pytest.mark.skipif(shutil.which('node') is None, reason='needs Node')
def test_the_app_is_the_same():
	entries = [e for e in catalog.variables() if not e.get('two_periods')]
	fine = [[11132, None], [11132, ORDESA], [4638, 4e12], [55660, 5e14]]
	pixels = [[323, 11132, 695.75], [1, 11132, 695.75], [2560, 11132, 695.75], [0, 11132, 695.75], [None, 11132, 695.75]]
	run = subprocess.run(['node', '-e', JS, GEE], input=json.dumps({'refs': [e['ref'] for e in entries], 'fine': fine,
	                                                             'pixels': pixels,
	                     'few': [[_few_entry(*c[:2])['ref'], c[2], c[3]] for c in FEW]}), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['coarse'] == [timeseries.is_coarse(_spec(e), float(e['m'])) for e in entries]
	assert out['fine'] == pytest.approx([timeseries.fine_pixel(*c) for c in fine])
	assert out['few'] == [_few(c) for c in FEW]
	assert out['pixels'] == [timeseries.data_pixels(*c) for c in pixels]
