"""The suggestions of the review of the fire tools (batch G1), without Earth Engine: the colours of the burn indices and
of the maps of the recovery in the reports (monitoreo.publish), the three states of the water filter (the flags of
each image, the permanent water of the JRC Global Surface Water, none) in the package, the command line, core.js of
the Earth Engine app and the QGIS plugin, the parameters of the recovery, the anomalies, the control ring and the image
count, the command line without --source (monitoreo ring), the season of burn, and the collection that the assistant
keeps when it is one of the variable."""

import json
import os
import shutil
import subprocess

import numpy as np
import pytest

from monitoreo import assistant, catalog, cli, fire, parameters, publish, sensors, services, trends

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEE = os.path.join(ROOT, 'gee')
REGION = json.dumps({'bbox': [-3.5, 37.0, -3.4, 37.1]})
DATES = ['--start', '2018-01-01', '--end', '2022-12-31']
RED_TO_GREEN = ['#' + c.lstrip('#') for c in trends.DIVERGING]  # a decrease in red, an increase in green
GREEN_TO_RED = list(reversed(RED_TO_GREEN))  # a positive value is a loss, in red


def _legends(tool, arrays, args=None, lang='en'):
	return {b['name']: b['legend'] for b in publish._bands(tool, args or {'variable': 'NDVI', 'sensor': 'Sentinel-2'},
	                                                       {}, arrays, None, '1', lang)}


# the colours of the reports -----------------------------------------------------------------------------------------

def test_the_burned_pixels_are_red_in_every_burn_index():
	a = np.linspace(-0.5, 0.8, 100).reshape(10, 10)
	for band in ('dnbr', 'rbr', 'rdnbr'):
		legend = _legends('burn_severity', {band: a}, {})[band]
		assert legend['type'] == 'continuous' and legend['palette'] == GREEN_TO_RED, band
		assert legend['min'] == -legend['max']  # symmetric around 0


def test_the_maps_of_the_recovery():
	a = np.linspace(-0.5, 0.5, 100).reshape(10, 10)
	legends = _legends('recovery_map', {'impact': a, 'impact_pct': a * 100, 'impact_mad': a * 3,
	                                    'direction': np.sign(a)})
	assert legends['impact']['palette'] == GREEN_TO_RED  # the median minus the value after: positive is a loss
	for band in ('impact_pct', 'impact_mad'):  # the value after minus the median: negative is a loss
		assert legends[band]['palette'] == RED_TO_GREEN and legends[band]['min'] == -legends[band]['max'], band
	assert legends['direction'] == {'type': 'categories', 'classes': [
		{'value': -1, 'label': 'Decrease', 'color': '#d73027'}, {'value': 1, 'label': 'Increase', 'color': '#1a9850'}]}
	es = _legends('recovery_map', {'direction': np.sign(a)}, lang='es')['direction']
	assert [c['label'] for c in es['classes']] == ['Descenso', 'Aumento']


# the water filter ---------------------------------------------------------------------------------------------------

def test_the_three_states_of_the_water_filter():
	assert sensors.WATER_MODES == ('qa', 'permanent', 'off')
	for quality, burn, mode in (({}, False, 'qa'), ({}, True, 'permanent'), ({'water': True}, False, 'qa'),
	                            ({'water': 'auto'}, True, 'permanent'), ({'water': 'QA'}, True, 'qa'),
	                            ({'water': 'permanent'}, False, 'permanent'), ({'water': False}, True, 'off'),
	                            ({'water': 'off'}, False, 'off'), ({'water': None}, False, 'off'),
	                            ({'water': 'no'}, False, 'off'), ({'water': 0}, False, 'off')):
		assert sensors.water_mode(quality, burn) == mode, (quality, burn)
	assert [sensors.water_quality(m) for m in ('qa', 'permanent', 'off')] == [
		{'water': 'qa'}, {'water': 'permanent'}, {'water': False}]
	with pytest.raises(ValueError):
		sensors.water_quality('sometimes')


def test_every_state_of_the_water_filter_reaches_the_masks():
	ndvi = catalog.find('NDVI', 'Sentinel-2')
	for value, on, permanent in (('qa', True, False), ('permanent', True, True), ('off', False, False),
	                             ('false', False, False), (False, False, False), (True, True, False)):
		assert sensors.filters(ndvi, {'water': value})['water'] is on, value
		assert sensors.water_permanent({'water': value}) is permanent, value
	# the burn severity: the permanent water by default, the flags when asked for ('qa'), none when off
	assert fire.burn_quality({}) == {'water': 'permanent'}
	assert fire.burn_quality({'water': 'qa'}) == {'water': 'qa'}
	assert fire.burn_quality({'water': 'off'}) == {'water': 'off'}


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_core_js_has_the_three_states_of_the_package():
	cases = [[q, burn] for q in ({}, {'water': True}, {'water': 'auto'}, {'water': 'qa'}, {'water': 'permanent'},
	                             {'water': False}, {'water': 'off'}, {'water': None}, {'water': 'no'}, {'water': ''},
	                             {'water': 'false'}, {'water': 0}) for burn in (0, 1)]
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO, ndvi = mo.findEntry('NDVI', 'Sentinel-2');
console.log(JSON.stringify({modes: mo.WATER_MODES, out: input.map(function (c) {
	return [mo.waterMode(c[0], Boolean(c[1])), mo.filters(ndvi, c[0]).water];
})}));
"""
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(cases), capture_output=True, text=True,
	                     timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout.strip().splitlines()[-1])
	assert out['modes'] == list(sensors.WATER_MODES)
	ndvi = catalog.find('NDVI', 'Sentinel-2')
	assert out['out'] == [[sensors.water_mode(q, bool(burn)), sensors.filters(ndvi, q)['water']] for q, burn in cases]


# the command line ---------------------------------------------------------------------------------------------------

@pytest.fixture
def calls(monkeypatch):
	"""The services faked: each records its arguments and refuses (a ValueError: the command line exits with it)."""
	out = {}

	def fake(name):
		def call(*args, **kw):
			out[name] = (args, kw)
			raise ValueError('faked')
		return call
	for name in ('time_series', 'recovery_map', 'burn_severity', 'anomalies'):
		monkeypatch.setattr(services, name, fake(name))
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	return out


@pytest.mark.parametrize('water, quality', [('qa', 'qa'), ('permanent', 'permanent'), ('off', False)])
def test_the_water_option_of_the_command_line(water, quality, calls):
	for command, name in (('series', 'time_series'), ('recovery-map', 'recovery_map'), ('anomalies', 'anomalies')):
		with pytest.raises(SystemExit):
			cli.main([command, 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--region', REGION, '--water', water,
			          *(['--event', '2020-07-01'] if command == 'recovery-map' else [])])
		assert calls[name][1]['quality']['water'] == quality, command
	with pytest.raises(SystemExit):
		cli.main(['burn', '--region', REGION, '--start', '2022-06-01', '--end', '2022-09-30', '--other-start', '2022-10-01', '--other-end', '2022-12-31', '--water', water])
	assert calls['burn_severity'][1]['quality']['water'] == quality


def test_no_water_and_another_water_option_contradict_each_other(calls):
	with pytest.raises(SystemExit) as e:
		cli.main(['series', 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--region', REGION, '--no-water', '--water',
		          'permanent'])
	assert 'time_series' not in calls and '--water permanent' in str(e.value.code)
	with pytest.raises(SystemExit):
		cli.main(['series', 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--region', REGION, '--no-water', '--water',
		          'off'])
	assert calls['time_series'][1]['quality']['water'] is False
	with pytest.raises(SystemExit):
		cli.main(['series', 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--region', REGION, '--water', 'sometimes'])


def test_the_water_option_is_for_the_variables_not_the_land_cover(calls, capsys):
	with pytest.raises(SystemExit):
		cli.main(['areas', '--region', REGION, '--landcover', 'CORINE', '--water', 'permanent'])
	assert '--water' in capsys.readouterr().err


def test_the_season_of_burn(calls):
	with pytest.raises(SystemExit):
		cli.main(['burn', '--region', REGION, '--start', '2022-06-01', '--end', '2022-09-30', '--other-start', '2022-10-01', '--other-end', '2022-12-31', '--season', '06-01',
		          '09-30'])
	assert calls['burn_severity'][1]['season'] == ['06-01', '09-30']
	with pytest.raises(SystemExit):
		cli.main(['burn', '--region', REGION, '--start', '2022-06-01', '--end', '2022-09-30', '--other-start', '2022-10-01', '--other-end', '2022-12-31'])
	assert calls['burn_severity'][1].get('season') is None


def test_an_error_of_a_command_without_source(monkeypatch):
	"""monitoreo ring has no --sensor nor --source: its errors are reported, not an AttributeError."""
	def refuse(*args, **kw):
		raise ValueError('no region')
	monkeypatch.setattr(services, 'control_ring', refuse)
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	with pytest.raises(SystemExit) as e:
		cli.main(['ring', '--region', REGION, '--out', 'ring.gpkg'])
	assert e.value.code == 'ERROR: no region'  # _error, without args.source
	assert cli.PATH_EXT['control_ring'] == '.gpkg'


def test_every_command_gives_its_readme_and_its_parameters():
	"""Every line of a result of the command line gives its README and its parameters (_documented), not only the
	manual."""
	with open(cli.__file__, encoding='utf-8') as f:
		source = f.read()
	assert source.count('+ _manual(res)') == 1  # only in _documented
	res = {'readme': 'a/README.md', 'parameters': 'a/x.parameters.json', 'manual': [{'variable': 'NDVI', 'url': 'u'}]}
	assert cli._documented(res) == ' | README a/README.md | parameters a/x.parameters.json\n  What NDVI is: u'


# the parameters -----------------------------------------------------------------------------------------------------

def test_the_parameters_of_the_recovery_the_anomalies_the_ring_and_the_count():
	for analysis in ('recovery_metrics', 'recovery_map', 'control_ring', 'anomalies', 'image_count'):
		# the count of images, the recovery and the anomalies are in the panels of QGIS and the app; the others are not
		assert analysis in parameters.ANALYSES and (analysis in parameters.NOT_IN_PANELS) == (
			analysis in ('recovery_map', 'control_ring'))
		assert parameters.accepted(analysis), analysis
		given = {'region': {'bbox': [-3.5, 37.0, -3.4, 37.1]}}
		if analysis != 'control_ring':  # the ring has no pixel filters
			given['quality'] = {'water': 'permanent'}
		checked = parameters.check(parameters.make(analysis, given))
		assert checked['analysis'] == analysis and checked['not_applied'] == [], (analysis, checked['not_applied'])
		assert checked['parameters'].get('quality') == given.get('quality')


# the assistant ------------------------------------------------------------------------------------------------------

TOOLS = [{'name': 'time_series', 'description': '', 'inputSchema': {'type': 'object', 'properties': {
	k: {'type': 'string'} for k in ('variable', 'sensor', 'collection', 'image', 'band', 'start')}}}]


@pytest.mark.parametrize('variable, sensor, collection', [('NDWI', 'Modis', 'MODIS/061/MOD09A1'),
                                                          ('BURNDATE', 'Modis', 'ESA/CCI/FireCCI/5_1')])
def test_the_assistant_keeps_a_collection_of_the_variable(variable, sensor, collection):
	tools = assistant.model_tools(TOOLS)
	given = {'variable': variable, 'sensor': sensor, 'collection': collection, 'start': '2020-01-01'}
	assert assistant.fix_args('time_series', given, tools) == given
	# a collection that is not one of the variable, or with an image, goes: the variable says its data
	other = dict(given, collection='COPERNICUS/S2_SR_HARMONIZED')
	assert assistant.fix_args('time_series', other, tools) == {k: v for k, v in given.items() if k != 'collection'}
	assert 'collection' not in assistant.fix_args('time_series', dict(given, image='x'), tools)
