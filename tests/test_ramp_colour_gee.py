"""The colour of each class of breaks (the interval of each class at the middle of the colour ramp, interpolated) of
the Earth Engine app (gee/core.js rampColour, in Node) is that of services.area_by_class (_ramp_colour): the same hex,
the halves rounded to the even as Python does. Without Earth Engine."""

import json
import shutil
import subprocess

import pytest

from monitoreo import catalog, services

from test_doy_profile_app import CORE, GEE

SCRIPT = CORE[:CORE.index('var mo = MonitorEO;')] + r"""
var mo = MonitorEO;
process.stdout.write(JSON.stringify(input.cases.map(function (c) { return mo.rampColour(c[0], c[1]); })));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_colour_of_each_interval_is_that_of_python():
	ramps = [services.maps.ramp(v) for v in catalog.variables()[:40]] + [['000000', 'ffffff'], ['#ff0000'],
	                                                                     ['000080', '0000FF', 'FFFFFF', 'FF0000']]
	cases = [(r, (i + 0.5) / n) for r in ramps for n in (1, 2, 3, 4, 5, 7, 10) for i in range(n)]
	cases += [(['000000', 'ffffff'], t) for t in (0, 0.005, 0.125, 0.375, 0.625, 0.995, 1, -1, 2)]
	run = subprocess.run(['node', '-e', SCRIPT, GEE], input=json.dumps({'cases': cases}), capture_output=True,
	                     text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	want = [services._ramp_colour(r, t) for r, t in cases]
	assert got == want
	# the classes of a variable cut at three values: four colours along its ramp, not the same colour twice
	ndvi = services.maps.ramp(catalog.find('NDVI', 'Modis'))
	assert len({services._ramp_colour(ndvi, (i + 0.5) / 4) for i in range(4)}) == 4
