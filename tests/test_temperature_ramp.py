"""The colours of a change of a temperature (trends.diverging): from blue (cooler) to red (warmer), and from red (less) to
green (more) for the other variables, in the package, the reports and the core of the Earth Engine app, without Earth
Engine."""

import json
import os
import shutil
import subprocess

import numpy as np
import pytest

from monitoreo import catalog, classes, publish, services, trends

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
WARM = trends.DIVERGING_TEMPERATURE
DUST = trends.DIVERGING_NEUTRAL  # neither good nor bad: from purple (less) to orange (more)


def test_the_temperatures_of_the_catalog():
	found = {e['index'] for e in catalog.variables() if trends.diverging(e['index']) is WARM}
	assert found == set(trends.TEMPERATURES)
	assert {e['index'] for e in catalog.variables() if trends.diverging(e['index']) is DUST} == set(trends.NEUTRAL) == {'ARSL', 'ALBEDO', 'CF'}
	for e in catalog.variables():  # every one is in °C
		assert e['index'] not in found or e['unit'] == '[°C]'
	assert trends.diverging(unit='degC') is WARM and trends.diverging(unit='mm') is trends.DIVERGING
	assert trends.diverging() is trends.DIVERGING


def test_the_ramp_of_each_output():
	assert trends.vis('slope', -1, 2) == {'min': -2, 'max': 2, 'palette': trends.DIVERGING}
	assert trends.vis('slope', -1, 2, WARM) == {'min': -2, 'max': 2, 'palette': WARM}
	assert trends.vis('tau', palette=WARM)['palette'] is WARM
	assert trends.vis('p_value', palette=WARM)['palette'] is trends.P_VALUE and trends.vis('n', palette=WARM)['palette'] is trends.YEARS
	spec = lambda *a, **k: services.make_spec(*a, metric='mean', **k)
	assert services.diverging(spec('LST_NIGHT', 'Modis', '2001-01-01', '2020-12-31')) is WARM
	assert services.diverging(spec('NDVI', 'Modis', '2001-01-01', '2020-12-31')) is trends.DIVERGING
	by_id = services.make_spec(collection='MODIS/061/MOD11A1', band='LST_Day_1km', start='2001-01-01', end='2020-12-31')
	assert services.diverging(by_id) is WARM  # the LST of MODIS by its ID, without its unit
	assert [c[2] for c in classes.trend_classes(WARM)] == ['2166ac', 'bdbdbd', 'b2182b']
	assert classes.trend_classes() == classes.TREND
	assert services.diverging(spec('ARSL', 'Modis', '2001-01-01', '2020-12-31')) is DUST
	aerosols = services.make_spec(collection='MODIS/061/MCD19A2_GRANULES', band='Optical_Depth_055', start='2001-01-01',
	                              end='2020-12-31')
	assert services.diverging(aerosols) is DUST
	for sensor in ('Landsat', 'Modis', 'Sentinel-2'):
		assert services.diverging(spec('ALBEDO', sensor, '2018-01-01', '2020-12-31')) is DUST
	for sensor in ('Landsat', 'Modis', 'Sentinel-2'):
		assert services.diverging(spec('CF', sensor, '2018-01-01', '2020-12-31')) is DUST
	albedo = services.make_spec(collection='MODIS/061/MCD43A3', band='Albedo_WSA_shortwave', start='2001-01-01', end='2020-12-31')
	assert services.diverging(albedo) is DUST
	less, _, more = [c[2] for c in classes.trend_classes(DUST)]
	assert (less, more) == trends.signs(DUST) and more not in ('1a9850', 'b2182b') and less != 'd73027'


@pytest.mark.parametrize('var, ends', [('LST', ('#053061', '#67001f')), ('NDVI', ('#a50026', '#006837')), ('CF', ('#2d004b', '#7f3b08'))])
def test_the_bands_of_a_report(var, ends):
	args = {'variable': var, 'sensor': 'Modis', 'start': '2001-01-01', 'end': '2020-12-31'}
	arrays = {'slope': np.array([[-1.0, 1.0]]), 'direction': np.array([[-1.0, 1.0]])}
	bands = {b['name']: b['legend'] for b in publish._bands('download_trend', args, {}, arrays, None, '°C')}
	assert (bands['slope']['palette'][0], bands['slope']['palette'][-1]) == ends
	assert bands['direction']['classes'][0]['color'] == {'LST': '#2166ac', 'NDVI': '#d73027', 'CF': '#542788'}[var]


@pytest.mark.parametrize('args, colours', [
	({'variable': 'LST', 'sensor': 'Modis'}, ['2166ac', 'bdbdbd', 'b2182b']),
	({'collection': 'MODIS/061/MOD11A1', 'band': 'LST_Day_1km'}, ['2166ac', 'bdbdbd', 'b2182b']),
	({'variable': 'NDVI', 'sensor': 'Modis'}, [c[2] for c in classes.TREND])])
def test_the_areas_of_a_trend_without_their_classes(tmp_path, args, colours):
	path = tmp_path / 'areas.csv'
	path.write_text('region,class,label,ha\n' + ''.join(f'A,{c},{label},1\n' for c, label, _ in classes.TREND))
	assert [c['colour'] for c in publish._area_classes(dict(args, trend=True), str(path))] == colours


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_same_in_the_app():
	script = """
	var fs = require('fs'), vm = require('vm'), path = require('path');
	global.ee = {};
	['catalog.js', 'core.js'].forEach(function (f) {
		vm.runInThisContext(fs.readFileSync(path.join(%r, f), 'utf8'), {filename: f});
	});
	var mo = global.MonitorEO;
	console.log(JSON.stringify({all: mo.CATALOG.variables.map(function (e) { return [e.ref, mo.diverging(e)[0]]; }),
		custom: ['degC', 'mm', ''].map(function (u) { return mo.diverging({custom: true, unit: u})[0]; }),
		dust: mo.trendClasses(mo.byRef(28)).map(function (c) { return c[2]; }),
		byId: mo.diverging({custom: true, col: 'MODIS/061/MOD11A1', band: 'LST_Day_1km'})[0], vis: mo.trendVis('slope', -1, 2, mo.diverging(mo.byRef(15))), classes: mo.trendClasses(mo.byRef(15)).map(
			function (c) { return c[2]; })}));
	""" % GEE
	run = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	app = json.loads(run.stdout)
	assert app['all'] == [[e['ref'], trends.diverging(e['index'])[0]] for e in catalog.variables()]
	assert app['custom'] == [WARM[0], trends.DIVERGING[0], trends.DIVERGING[0]]
	assert app['byId'] == WARM[0]
	assert app['vis'] == trends.vis('slope', -1, 2, WARM)
	assert app['classes'] == [c[2] for c in classes.trend_classes(WARM)]
	assert app['dust'] == [c[2] for c in classes.trend_classes(DUST)]
