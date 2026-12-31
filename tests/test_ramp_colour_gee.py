"""The colour of each class of breaks of the Earth Engine app (gee/core.js breakColours, in Node) is that of the package
(classes.break_colours): the one that the map of the variable has at the values of the class (its ramp or its log scale; the
ends of the ramp for the open classes), or that of class_colours of the catalog. The same hex, the halves rounded to the even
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
	assert four[0] == ramp[0].lower().lstrip('#') and four[-1] == ramp[-1].lower().lstrip('#')  # open: the ends of the ramp
	fine = animation.ramp(ramp, 1001)  # those between: the colour of the map in the middle of the class
	near = lambda c, rgb: max(abs(int(c[i:i + 2], 16) - v) for i, v in zip((0, 2, 4), rgb))  # noqa: E731
	assert near(four[1], fine[375]) <= 3 and near(four[2], fine[625]) <= 3 and len(set(four)) == 4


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
