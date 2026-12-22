"""The statistics of coarse data (the climate) over a region: on finer pixels, so that each pixel of the data weighs as
its area in the region (timeseries.is_coarse, fine_pixel and data_pixels, and their port in gee/core.js)."""

import json
import os
import shutil
import subprocess

import pytest

from monitoreo import catalog, services, timeseries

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


JS = """
const fs = require('fs'), path = require('path');
global.exports = undefined;
['catalog.js', 'core.js'].forEach(function (f) { (0, eval)(fs.readFileSync(path.join(process.argv[1], f), 'utf8')); });
var input = JSON.parse(fs.readFileSync(0, 'utf8')), mo = MonitorEO;
process.stdout.write(JSON.stringify({
	coarse: input.refs.map(function (r) { var e = mo.entryOf({ref: r}); return mo.isCoarse(e, Number(e.m)); }),
	fine: input.fine.map(function (c) { return mo.finePixel(c[0], c[1]); }),
	pixels: input.pixels.map(function (c) { return mo.dataPixels(c[0], c[1], c[2]); })}));
"""


@pytest.mark.skipif(shutil.which('node') is None, reason='needs Node')
def test_the_app_is_the_same():
	entries = [e for e in catalog.variables() if not e.get('two_periods')]
	fine = [[11132, None], [11132, ORDESA], [4638, 4e12], [55660, 5e14]]
	pixels = [[323, 11132, 695.75], [1, 11132, 695.75], [2560, 11132, 695.75], [0, 11132, 695.75], [None, 11132, 695.75]]
	run = subprocess.run(['node', '-e', JS, GEE], input=json.dumps({'refs': [e['ref'] for e in entries], 'fine': fine,
	                                                             'pixels': pixels}), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['coarse'] == [timeseries.is_coarse(_spec(e), float(e['m'])) for e in entries]
	assert out['fine'] == pytest.approx([timeseries.fine_pixel(*c) for c in fine])
	assert out['pixels'] == [timeseries.data_pixels(*c) for c in pixels]
