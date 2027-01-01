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
	spread: mo.breakColours([0.1], mo.rampEntry(mo.byRef(input.water), 'std')),
	maps: input.maps.map(function (m) { return mo.visParams(null, mo.rampEntry(mo.byRef(m[0]), m[3]), null, m[1], m[2]).palette; })}));
"""
RANGES = ((0.01, 0.6), (-0.004, 0.56), (-0.0371, 0.77), (-0.5, 0.5), (-0.4, -0.1), (-0.9, 0.001), (0, 1))
CUTS = ([0], [-0.1, 0, 0.1], [0.2, 0.4, 0.6], [-1000, -10, 1, 5, 20, 300, 4000], [10], [0.5, 2])


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_colour_of_each_class_is_that_of_python():
	entries = {v['ref']: v for v in catalog.variables() if not v.get('categorical')}
	breaks = [(list(b), ref) for ref in entries for b in CUTS]
	water = catalog.find('NDWI', 'Sentinel-2')
	drawn = [(ref, lo, hi, metric) for ref in entries for lo, hi in RANGES for metric in ('median', 'std', 'count')]
	run = subprocess.run(['node', '-e', SCRIPT, GEE], capture_output=True, text=True, timeout=60,
	                     input=json.dumps({'breaks': breaks, 'water': water['ref'], 'maps': drawn}))
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	assert got['breaks'] == [classes.break_colours(b, entries[ref]) for b, ref in breaks]
	for (ref, lo, hi, metric), palette in zip(drawn, got['maps']):  # and the ramp of the map, with its blue below 0
		entry = entries[ref] if metric == 'median' else services.maps.neutral(entries[ref])
		if entries[ref].get('blue_below') is not None or metric == 'median':
			assert palette == services.maps.ramp_between(entry, lo, hi)[0], (entries[ref]['index'], lo, hi, metric)
	spec = services.make_spec('NDWI', 'Sentinel-2', '2020-01-01', '2020-12-31', metric='std')
	assert got['spread'] == classes.break_colours([0.1], services.ramp_entry(spec))


def test_the_classes_have_the_colours_of_the_map():
	ndvi = catalog.find('NDVI', 'Modis')
	low, high = float(ndvi['minp']), float(ndvi['maxp'])
	four = classes.break_colours([0.25, 0.5, 0.75], ndvi)
	ramp, _ = services.maps.ramp_between(ndvi, low, high)  # its blue only below 0
	fine = animation.ramp(ramp[ramp.index('df923d'):], 1001)  # from 0 up: the colour of the map in the middle of the class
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


GREEN = ('NDVI', 'EVI', 'MSAVI2', 'LAI', 'CLre', 'CLreB7', 'WAVI')  # the WAVI: open water reflects more blue than near infrared


def blueness(c):
	"""Above 0 if C is a blue: more blue than red and than green."""
	red, green, blue = (int(c[i:i + 2], 16) for i in (0, 2, 4))
	return blue - max(red, green)


@pytest.mark.parametrize('index', GREEN)
def test_the_blue_of_the_map_is_only_for_the_values_below_0(index):
	"""The lava of La Palma, with an NDVI a little above 0, was blue as a lake: the ramp gave the blue of the water to the
	lowest values of any map."""
	maps = services.maps
	for entry in (e for e in catalog.variables() if e['index'] == index):
		assert entry['blue_below'] == 0
		for lo, hi in ((0.006, 0.24), (0, 1), (-0.003, 0.6)):  # no water (or less than 1 % of the range below 0)
			colours, log = maps.ramp_between(entry, lo, hi)
			assert colours[0] == 'DF923D' and all(blueness(c) <= 0 for c in colours) and not log
		for lo, hi in ((-0.0371, 0.77), (-0.2, 1), (-0.5, 0.5), (-0.9, 0.05)):
			colours, _ = maps.ramp_between(entry, lo, hi)
			at = lambda v: maps._colour_at(colours, (v - lo) / (hi - lo))  # noqa: E731,B023
			step = (hi - lo) / 100
			assert colours[0] == '0000ff' and blueness(at(-2.1 * step)) > 0 and at(0) != '0000ff'
			assert all(blueness(at(k * hi / 50)) <= 0 for k in range(51)), (lo, hi)  # nothing from 0 up is blue
		assert all(blueness(c) > 0 for c in maps.ramp_between(entry, -0.6, -0.1)[0])  # all of it is water
		assert maps.ramp_between(entry, -0.6, 0.5, ['ffffff', '000000'])[0] == ['ffffff', '000000']  # that of the user


def test_the_other_indices_keep_their_ramp():
	"""Below 0 the NDCI is water with little chlorophyll, and the NDWI of Gao dry vegetation: not a threshold of water, and no blue in
	their ramps, which painted the clearest water of a lagoon or the driest vegetation as if it were the only water."""
	for entry in catalog.variables():
		if entry['index'] not in GREEN and not entry.get('log_ramp'):
			assert entry.get('blue_below') is None
			assert services.maps.ramp_between(entry, -0.2, 0.8)[0] == services.maps.ramp(entry)


def test_the_classes_below_0_are_the_blue_of_the_map():
	ndvi = catalog.find('NDVI', 'Landsat')
	deep, shallow, soil, green = classes.break_colours([-0.1, 0, 0.3], ndvi)
	assert deep == services.maps.WATER[0] and shallow == services.maps.WATER[1] and blueness(soil) < 0 and blueness(green) < 0
	below, above = classes.break_colours([0], ndvi)
	assert below == '0000ff' and blueness(above) < 0
	near, _ = classes.break_colours([0.1], ndvi)  # from below 0 to 0.1: lava and bare soil more than water
	assert blueness(near) < 0


def test_other_ends_given_in_qgis_keep_the_blue_below_0():
	maps, ndvi = services.maps, catalog.find('NDVI', 'Sentinel-2')
	for ends in ((-0.2, 0.8), (0.05, 0.8)):
		painted, _ = maps.ramp_between(ndvi, *ends)
		for new in ((-0.4, 0.6), (0.1, 0.5)):
			got, want = maps.other_ends(painted, ends, new), maps.ramp_between(ndvi, *new)[0]
			assert len(got) == len(want) or new[0] > 0
			for t in (0, 0.2, 0.5, 0.9, 1):
				a, b = maps._colour_at(got, t), maps._colour_at(want, t)
				assert max(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) for i in (0, 2, 4)) <= 12, (ends, new, t)
