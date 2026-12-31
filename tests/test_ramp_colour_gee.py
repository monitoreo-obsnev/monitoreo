"""The colour of each class of breaks of the Earth Engine app (gee/core.js breakColours, in Node) is that of the package
(classes.break_colours): the one that the map of the variable has at the values of the class (its ramp or its log scale; the
open classes up to its range), or that of class_colours of the catalog. The same hex, the halves rounded to the even
as Python does. Without Earth Engine."""

import json
import shutil
import subprocess

import pytest

from monitoreo import animation, catalog, classes, services

from test_doy_profile_app import CORE, GEE

SCRIPT = CORE[:CORE.index('var mo = MonitorEO;')] + r"""
var mo = MonitorEO;
process.stdout.write(JSON.stringify({breaks: input.breaks.map(function (c) { return mo.breakColours(c[0], mo.byRef(c[1])); }),
	spread: mo.breakColours([0.1], mo.rampEntry(mo.byRef(input.water), 'std'))}));
"""
CUTS = ([0], [-0.1, 0, 0.1], [0.2, 0.4, 0.6], [-1000, -10, 1, 5, 20, 300, 4000], [10], [0.5, 2])


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_colour_of_each_class_is_that_of_python():
	entries = {v['ref']: v for v in catalog.variables() if not v.get('categorical')}
	breaks = [(list(b), ref) for ref in entries for b in CUTS]
	water = catalog.find('NDWI', 'Sentinel-2')
	run = subprocess.run(['node', '-e', SCRIPT, GEE], capture_output=True, text=True, timeout=60,
	                     input=json.dumps({'breaks': breaks, 'water': water['ref']}))
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	assert got['breaks'] == [classes.break_colours(b, entries[ref]) for b, ref in breaks]
	spec = services.make_spec('NDWI', 'Sentinel-2', '2020-01-01', '2020-12-31', metric='std')
	assert got['spread'] == classes.break_colours([0.1], services.ramp_entry(spec))


def test_the_classes_have_the_colours_of_the_map():
	ndvi = catalog.find('NDVI', 'Modis')
	low, high = float(ndvi['minp']), float(ndvi['maxp'])
	ramp = services.maps.ramp(ndvi)
	four = classes.break_colours([low + (high - low) * f for f in (0.25, 0.5, 0.75)], ndvi)
	fine = animation.ramp(ramp, 1001)  # the colour of the map in the middle of the class, that of the open ones up to the range
	near = lambda c, rgb: max(abs(int(c[i:i + 2], 16) - v) for i, v in zip((0, 2, 4), rgb))  # noqa: E731
	assert all(near(c, fine[i]) <= 3 for c, i in zip(four, (125, 375, 625, 875))) and len(set(four)) == 4


@pytest.mark.parametrize('index', ['NDVI', 'EVI'])
def test_little_vegetation_is_not_the_blue_of_the_water(index):
	"""An NDVI below 0.3 was 0000ff, and it is dry bare soil: the orange of the map."""
	for entry in (e for e in catalog.variables() if e['index'] == index):
		for cuts in ([0.3], [0.3, 0.6], [0.2, 0.4, 0.6]):
			first, *_, last = classes.break_colours(cuts, entry)
			red, green, blue = (int(first[i:i + 2], 16) for i in (0, 2, 4))
			assert red > 200 and green > 140 and blue < 110, (entry['sensor'], cuts, first)  # orange
			assert int(last[2:4], 16) > max(int(last[:2], 16), int(last[4:], 16)) + 30, (cuts, last)  # green, not almost black


def test_the_colours_of_breaks_out_of_the_range_or_without_it():
	assert classes._ramp_places([0.3], {}) == [0.25, 0.75] and classes._ramp_places([0.3], None) == [0.25, 0.75]
	unit = {'minp': 0, 'maxp': 1}
	assert classes._ramp_places([0], unit) == [0, 0.5]  # below the range: its lower end, the water of the NDVI
	assert classes._ramp_places([0.5, 1.5], unit) == pytest.approx([0.25, 0.9, 1])  # two at the upper end: apart
	assert classes._ramp_places([10, 20, 30], {'minp': -90, 'maxp': 90}) == pytest.approx(
		[0.2778, 0.5611, 0.6611, 0.8333], abs=1e-4)  # only those of 15 and 25 °C, too near, move, half each
	assert classes._ramp_places(list(range(10)), {'minp': 0, 'maxp': 9}) == pytest.approx([i / 10 for i in range(11)])
	many = classes._ramp_places([i / 20 for i in range(1, 20)], unit)
	assert many == [(i + 0.5) / 20 for i in range(20)]  # they do not fit


def test_breaks_near_each_other_keep_the_colours_of_their_values():
	"""The breaks of water, soil and vegetation gave an orange water and a green soil."""
	ndvi = catalog.find('NDVI', 'Sentinel-2')
	water, soil, green = classes.break_colours([-0.1, 0.1], ndvi)
	rgb = lambda c: [int(c[i:i + 2], 16) for i in (0, 2, 4)]  # noqa: E731
	assert water == '0000ff' and rgb(soil)[0] > 200 and rgb(green)[1] > max(rgb(green)[0], rgb(green)[2])


@pytest.mark.parametrize('sensor', ['Sentinel-2', 'Landsat'])
def test_the_water_is_blue_and_the_rest_neutral(sensor):
	blue = lambda c: int(c[4:], 16) - int(c[:2], 16)  # noqa: E731
	land, water = classes.break_colours([0], catalog.find('NDWI', sensor))
	assert blue(water) > 60 and abs(blue(land)) < 30, (land, water)
	below, near, above, sure = classes.break_colours([-0.1, 0, 0.1], catalog.find('NDWI', sensor))
	assert max(abs(blue(below)), abs(blue(near))) < 30 and min(blue(above), blue(sure)) > 30 and above != sure
	# the standard deviation of the NDWI is no water: the colours of its own map
	spread = services.ramp_entry(services.make_spec('NDWI', sensor, '2020-01-01', '2020-12-31', metric='std'))
	assert not spread.get('class_colours')
