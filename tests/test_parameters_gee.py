"""The parameters of an analysis as JSON (monitoreo.parameters, issue #85) in the Earth Engine app, without Earth
Engine: gee/core.js ports parameters.read, parameters.text and catalog.find (in Node, with an ee that computes
nothing); and the panel (gee/ui.js in Node, with the ui and ee of tests/test_themes.py) writes the parameters of each
analysis with the names of the functions of monitoreo.services and of their arguments, as the services take them
(parameters.check applies every one), and Apply sets the panel from the parameters of any tool, without computing,
listing what it cannot apply with the reasons of parameters.check."""

import inspect
import json
import os
import shutil
import subprocess

import pytest

from monitoreo import __version__, areas, catalog, parameters, readme, sensors, services

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
pytestmark = pytest.mark.skipif(not shutil.which('node'), reason='no Node')


def _node(script, data):
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(data), capture_output=True, text=True,
	                     timeout=120)
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout.strip().splitlines()[-1])


# catalog.js and core.js in Node, with an ee that computes nothing ------------------------------------------------

CORE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var mo = MonitorEO;
function attempt(f) {
	try {
		return {value: f()};
	} catch (e) {
		return {error: e.message};
	}
}
var out = {analyses: mo.PARAMETER_ANALYSES, outputs: mo.PARAMETER_OUTPUTS, meta: mo.PARAMETER_META};
out.read = input.read.map(function (s) { return attempt(function () { return mo.readParameters(s); }); });
out.find = input.find.map(function (a) {
	return attempt(function () { return mo.findEntry(a[0], a[1], a[2], a[3]).ref; });
});
out.text = mo.parametersText(input.text);
process.stdout.write(JSON.stringify(out));
"""

READ = [
	'{"monitoreo": "0.3.52", "analysis": "time_series", "parameters": {"region": {"wdpa_id": 555588816}, '
	'"variable": "NDVI", "sensor": "Landsat", "start": "2023-01-01"}}',
	' {"analysis": "map_layer", "variable": "NDVI", "sensor": "Sentinel-2", "start": "2021-01-01"} ',  # a flat object
	'{"analysis": "map_layer", "parameters": [1, 2], "variable": "NDVI"}',  # parameters that are not an object
	{'analysis': 'trend_table', 'parameters': {'variable': 'LST', 'sensor': 'Modis'}},
]
BAD_READ = ['{"analysis": "map_layer",', [1, 2], 'map_layer.parameters.json']
FIND = [['NDVI', 'Sentinel-2', None, None], ['ndvi', 'MODIS', None, None], ['NDVI', 'Modis', 'MODIS/061/MYD13Q1', None],
        ['LST', 'Modis', 'MODIS/061/MOD11A1', 30], [None, None, None, 105], ['Elevation', 'copernicus', None, None],
        ['TWI', 'MERIT hydro', None, None]]
BAD_FIND = [['NDVI', 'Sentinel-3', None, None], ['XYZ', None, None, None], ['NDVI', 'Modis', 'X/Y', None],
            [None, None, None, 9999]]
TEXT = [{'name': 'sensor', 'value': 'MODIS', 'reason': 'not in the catalog'},
        {'name': 'where', 'value': [{'variable': 'ELEVATION', 'min': 1500, 'classes': [1, 2]}], 'reason': 'one only'},
        {'name': 'zones', 'value': None, 'reason': 'by zones'}, {'name': 'doy', 'value': True, 'reason': 'x'}]


def test_core_ports_the_parameters_of_the_package():
	"""core.js has the analyses and the outputs of the package, reads the parameters as parameters.read (the same
	errors, a flat object too), finds the variables as catalog.find (the same errors) and writes those not applied as
	parameters.text."""
	out = _node(CORE, {'read': READ + BAD_READ, 'find': FIND + BAD_FIND, 'text': TEXT})
	assert out['analyses'] == list(parameters.ANALYSES)
	assert sorted(out['outputs']) == sorted(readme.NOT_ARGS)
	assert out['meta'] == list(parameters.META)
	for source, got in zip(READ, out['read']):
		assert got == {'value': parameters.read(source)}, source
	errors = [g['error'] for g in out['read'][len(READ):]]
	with pytest.raises(ValueError, match='the parameters are not valid JSON'):
		parameters.read(BAD_READ[0])
	assert errors[0].startswith('the parameters are not valid JSON: ')
	with pytest.raises(ValueError) as error:
		parameters.read(BAD_READ[1])
	assert errors[1] == str(error.value)
	assert errors[2].startswith('map_layer.parameters.json: ')  # the app reads no files: their text is pasted
	for args, got in zip(FIND, out['find']):
		assert got == {'value': catalog.find(*args[:3], ref=args[3])['ref']}, args
	for args, got in zip(BAD_FIND, out['find'][len(FIND):]):
		with pytest.raises(KeyError) as error:
			catalog.find(*args[:3], ref=args[3])
		assert got == {'error': str(error.value).strip('"\'')}, args  # as parameters.check gives the reason
	assert out['text'] == parameters.text(TEXT)


# The panel of the app ---------------------------------------------------------------------------------------------

REGION = {'info': {'area': 8e7, 'centroid': [-3.56, 36.9], 'total': 8e7, 'boundsArea': 9e7}, 'n': 1}
# what every evaluate of the ee of the tests answers: the region (its area, its names), the geometries of a protected
# area and the bands of the data of Earth Engine read by their ID
ANSWER = dict(REGION, names=['Sierra Nevada'], bands=['aet', 'def', 'pr'],
              scales={'aet': 4638.3, 'def': 4638.3, 'pr': 4638.3}, dated=True,
              features=[{'type': 'Feature', 'properties': {'name': 'Sierra Nevada'}, 'geometry': {
	              'type': 'Polygon', 'coordinates': [[[-3.4, 37.0], [-3.2, 37.0], [-3.2, 37.1], [-3.4, 37.0]]]}}])
ASSETS = {'IDAHO_EPSCOR/TERRACLIMATE': {'type': 'IMAGE_COLLECTION', 'properties': {'title': 'TerraClimate'}},
          'WORLDCLIM/V1/BIO': {'type': 'IMAGE', 'properties': {}}}
HINT = 'Paste here the parameters of an analysis (JSON)'

# the steps of the tests in the panel: helpers to apply and show parameters, and what the box and the report say; the
# handlers of a click on the map and of a geometry drawn are kept (clicked, drawn), to call them
HELPERS = r"""
var out = {};
answer = input.answer;
function box() {
	return find(controls, 'Textbox', function (w) { return w.opts.placeholder === input.hint; })[0];
}
// what Show or Apply said: the labels after the buttons, to the header of About
function report() {
	var labels = texts(controls), at = labels.indexOf(input.hint);
	var shown = all(controls), i = shown.indexOf(box());
	var rest = shown.slice(i + 1), end = rest.findIndex(function (w) {  // the title of the section About
		return w.kind === 'Button' && /About MonitorEO$/.test(w.opts.label);
	});
	var said = (end < 0 ? rest : rest.slice(0, end)).filter(function (w) { return w.kind === 'Label' && w.opts.value; })
		.map(function (w) { return w.opts.value; });
	// the same parameters to read (after Show): kept apart, in readable
	var i = said.indexOf('The same, to read them:');
	if (i >= 0) { readable = said[i + 1]; said.splice(i, 2); }
	return said;
}
var readable = null;
function show(analysis) {
	if (analysis) find(controls, 'Select', function (w) {
		return (w.opts.items || []).some(function (i) { return i.value === 'map_layer'; });
	})[0].opts.onChange(analysis);
	button('Show the parameters').opts.onClick();
	var text = box().opts.value;
	readable = null;
	var said = report();
	return {json: text ? JSON.parse(text) : null, report: said, readable: readable};
}
function apply(p) {
	box().opts.value = typeof p === 'string' ? p : JSON.stringify(p);
	var before = layers.length;
	button('Apply parameters').opts.onClick();
	return {report: report(), layers: layers.slice(before), results: texts(results).slice(1)};
}
"""


def _panel():
	from test_themes import PANEL
	head = PANEL[:PANEL.index('var out = {};')]
	# the handlers of the map: a click (ecoregion, island, biome) and a geometry drawn (a polygon, a line)
	click = 'map.setOptions = map.setCenter = map.centerObject = map.onClick = function () {};'
	draw = 'onDraw: nothing'
	assert click in head and draw in head
	head = head.replace(click, 'map.setOptions = map.setCenter = map.centerObject = function () {};\n'
	                           'map.onClick = function (f) { clicked = f; };')
	return 'var clicked = null, drawn = null;\n' + head.replace(draw, 'onDraw: function (f) { drawn = f; }')


def _app(steps, **extra):
	"""What STEPS put in out, run on the panel with the data of the tests and EXTRA (in input)."""
	from test_themes import _build
	data = dict({'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
	             'answer': ANSWER, 'hint': HINT}, **extra)
	return _node(_panel() + HELPERS + steps + '\nconsole.log(JSON.stringify(out));', data)


def _not_applied(report):
	"""The parameters not applied of a report of the app: {name: reason} (the last reason of each name)."""
	out = {}
	for line in report:
		if line.startswith('· '):
			name, rest = line[2:].split(' (', 1)
			out[name] = rest.split('): ', 1)[1]
	return out


QUALITY = {'clouds': True, 'water': True, 'snow': False, 'aerosols': True}
S2_QUALITY = dict(QUALITY, cloud_score=None)
# the parameters of every analysis of the app, as the app writes them: Apply sets the panel from them and Show writes
# them again, the same
CASES = [
	('map_layer', {'region': {'wdpa_id': 555588816}, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2021-01-01',
	               'end': '2023-12-31', 'metric': 'p90', 'temporal': 'annual', 'interannual': 'max',
	               'season': ['06-01', '08-31'], 'quality': S2_QUALITY,
	               'where': [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1500, 'max': 2500},
	                         {'landcover': 'CORINE', 'year': 2018, 'exclude': ['built', 'cropland']}]}),
	('rgb_map', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Landsat',
	             'start': '2020-06-01', 'end': '2020-09-30', 'metric': 'median', 'temporal': 'period',
	             'quality': QUALITY}),
	('compare_map', {'region': {'admin2': 61046}, 'variable': 'NDVI', 'sensor': 'Modis',
	                 'collection': 'MODIS/061/MYD13Q1', 'start': '2018-01-01', 'end': '2018-12-31',
	                 'other_start': '2022-01-01', 'other_end': '2022-12-31', 'metric': 'mean', 'temporal': 'period',
	                 'quality': QUALITY}),
	('area_by_class', {'region': {'ecoregion_at': [-3.3, 37.1]}, 'landcover': 'WorldCover', 'year': 2021,
	                   'other_year': 2020}),
	('area_by_class', {'region': {'island_at': [2.9, 39.6]}, 'variable': 'ELEVATION', 'sensor': 'Copernicus',
	                   'breaks': [1500, 2000],
	                   'where': [{'variable': 'NDVI', 'sensor': 'Sentinel-2', 'min': 0.3,
	                              'period': ['2021-01-01', '2021-12-31']}]}),
	('time_series', {'region': {'admin3': '18134'}, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': '2020-01-01',
	                 'end': '2020-12-31', 'step': 'monthly', 'metric': 'mean', 'stat': 'mean', 'quality': QUALITY}),
	('area_by_class', {'region': {'admin1': 1653}, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2010-01-01',
	                   'end': '2020-12-31', 'trend': True, 'step': 'monthly', 'part': 7, 'metric': 'max',
	                   'test': 'tfpw', 'quality': QUALITY}),
	('area_by_class', {'region': {'admin1': 1653}, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2010-01-01',
	                   'end': '2020-12-31', 'trend': True, 'step': 'annual', 'metric': 'mean', 'fdr': 0.05,
	                   'quality': QUALITY}),
	('area_by_class', {'region': {'bbox': [-6.0, 36.0, -2.0, 38.0]}, 'variable': 'BIOME', 'sensor': 'RESOLVE',
	                   'where': [{'variable': 'ECOREGION', 'sensor': 'RESOLVE', 'exclude': [785]}]}),
	('region_stats', {'region': {'biome_at': [-3.3, 37.1], 'within': {'bbox': [-3.62, 36.86, -3.5, 36.93]}},
	                  'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2021-01-01', 'end': '2021-12-31',
	                  'zones': {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [1500, 2000, 2500]},
	                  'metric': 'median', 'temporal': 'monthly', 'interannual': 'cv', 'quality': S2_QUALITY}),
	('region_stats', {'region': {'wdpa_id': [555588816, 389011]}, 'variable': 'SLOPE', 'sensor': 'Copernicus',
	                  'zones': {'variable': 'BIOME', 'sensor': 'RESOLVE'}}),
	('timelapse', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'SCF', 'sensor': 'Landsat',
	               'start': '2015-01-01', 'end': '2020-12-31', 'step': 'monthly', 'metric': 'mean'}),
	('time_series', {'region': {'geojson': {'type': 'Feature', 'properties': {'name': 'Guájares'}, 'geometry': {
		'type': 'Polygon', 'coordinates': [[[-3.62, 36.86], [-3.5, 36.86], [-3.5, 36.93], [-3.62, 36.86]]]}}},
		'variable': 'NDSI', 'sensor': 'Modis', 'start': '2015-01-01', 'end': '2024-12-31', 'step': 'monthly',
		'metric': 'max', 'stat': 'p90', 'doy': True, 'other_variable': 'NDVI', 'other_sensor': 'Modis',
		'interannual': 'median', 'quality': dict(QUALITY, snow='auto'),  # snow: off for the NDSI, on for the NDVI
		'where': [{'landcover': 'DynamicWorld', 'year': 2021, 'classes': ['trees', 'shrubland']}]}),
	('time_series', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'collection': 'IDAHO_EPSCOR/TERRACLIMATE',
	                 'band': ['aet', 'def'], 'band_reducer': 'sum', 'band_scale': 0.1, 'unit': 'mm',
	                 'start': '2000-01-01', 'end': '2020-12-31', 'step': 'annual', 'metric': 'mean', 'stat': 'mean'}),
	('compare_series', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Landsat',
	                    'start': '2000-01-01', 'end': '2004-12-31', 'other_start': '2020-01-01',
	                    'other_end': '2024-12-31', 'step': '16-day', 'metric': 'median', 'stat': 'median',
	                    'quality': QUALITY}),
	('trend_table', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'LST', 'sensor': 'Modis',
	                 'start': '2010-01-01', 'end': '2020-12-31',
	                 'step': 'monthly', 'metric': 'mean', 'stat': 'mean', 'test': 'hamed-rao', 'quality': QUALITY}),
	('trend_table', {'region': {'wdpa_id': 196014}, 'variable': 'SMOD', 'sensor': 'Modis', 'start': '2000-10-01',
	                 'end': '2026-06-30', 'season': ['10-01', '06-30'], 'metric': 'melt', 'stat': 'mean', 'step': 'annual',
	                 'zones': {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [2000, 2400]}}),
	('trend_table', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'LST', 'sensor': 'Modis',
	                 'start': '2010-01-01', 'end': '2020-12-31', 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                 'quality': QUALITY, 'zones': {'landcover': 'CORINE', 'year': 2012}}),
	('trend_map', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Sentinel-2',
	               'start': '2017-01-01', 'end': '2024-12-31', 'step': '16-day', 'part': 5, 'output': 'p_value',
	               'metric': 'mean', 'alpha': 0.05, 'test': 'tfpw', 'season': ['03-01', '09-30'],
	               'quality': S2_QUALITY}),
	('burn_severity', {'region': {'geojson': {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': {'name': 'west'}, 'geometry': {'type': 'Polygon', 'coordinates': [
			[[-5.23, 36.47], [-5.1, 36.47], [-5.1, 36.57], [-5.23, 36.47]]]}}]}},
		'sensor': 'Modis', 'collection': 'MODIS/061/MYD09GA', 'start': '2021-06-01', 'end': '2021-08-31',
		'other_start': '2022-09-01', 'other_end': '2022-10-31', 'index': 'RdNBR', 'quality': QUALITY,
		'where': [{'variable': 'SLOPE', 'sensor': 'Copernicus', 'max': 30}]}),
	# the metric of the images of each period and the season of each year of both
	('burn_severity', {'region': {'bbox': [-5.23, 36.47, -5.1, 36.57]}, 'sensor': 'Landsat', 'start': '2020-06-01',
	                   'end': '2021-09-30', 'other_start': '2022-06-01', 'other_end': '2022-09-30', 'index': 'dNBR',
	                   'metric': 'p25', 'season': ['06-01', '09-30'], 'quality': QUALITY}),
	('map_layer', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'image': 'WORLDCLIM/V1/BIO', 'band': 'bio01',
	               'band_scale': 0.1, 'unit': 'degC'}),
	# the images and the valid observations of each step (Count images and observations, in Time series)
	('image_count', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Landsat',
	                 'start': '1990-01-01', 'end': '1999-12-31', 'step': 'annual', 'season': ['06-01', '08-31'],
	                 'quality': QUALITY}),
]

# the colour range of the maps (maps.vis_params): the percentiles, the ends and the same colours of the frames
CASES += [(name, dict(next(p for n, p in CASES if n == name), **extra)) for name, extra in (
	('map_layer', {'percentiles': [2, 98], 'vmin': 0, 'vmax': 0.8}),
	('rgb_map', {'percentiles': [1, 99]}),  # the true colour: 2 and 98 are its default
	('compare_map', {'vmin': -0.3}),
	# the map in standardized anomalies: each period by years and their mean (no interannual)
	('compare_map', {'z': True, 'start': '2001-01-01', 'end': '2020-12-31'}),
	('trend_map', {'percentiles': [2.5, 97.5]}),
	('timelapse', {'percentiles': [5, 95], 'same_colours': False}))]  # (true: the default, not written)

# the statistics of the whole region (no zones), the trends of the years from their months, the recovery after a
# disturbance with its control ring and the standardized anomalies with their reference and threshold
CASES += [
	('region_stats', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Landsat',
	                  'start': '2020-01-01', 'end': '2020-12-31', 'metric': 'median', 'temporal': 'period',
	                  'quality': QUALITY}),
	('trend_table', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Modis',
	                 'start': '2010-01-01', 'end': '2020-12-31', 'step': 'annual', 'metric': 'mean', 'stat': 'median',
	                 'deseasonalize': True, 'quality': QUALITY}),
	('trend_map', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Modis',
	               'start': '2010-01-01', 'end': '2020-12-31', 'step': 'annual', 'output': 'slope', 'metric': 'mean',
	               'test': 'hamed-rao', 'deseasonalize': True, 'quality': QUALITY}),
	('recovery_metrics', {'region': {'bbox': [-5.23, 36.47, -5.1, 36.57]}, 'variable': 'NBR', 'sensor': 'Sentinel-2',
	                      'start': '2017-01-01', 'end': '2024-12-31', 'event': '2021-09-08', 'step': 'monthly',
	                      'metric': 'mean', 'stat': 'mean', 'reference_years': 3, 'equilibrium': 0.05,
	                      'ring': {'gap': 150, 'width': 1500}, 'quality': S2_QUALITY}),
	('anomalies', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Modis',
	               'start': '2010-01-01', 'end': '2023-12-31', 'step': 'monthly', 'metric': 'mean', 'stat': 'median',
	               'reference': ['2010-01-01', '2019-12-31'], 'threshold': 2.0, 'quality': QUALITY}),
	('anomalies', {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Landsat',
	               'start': '2000-01-01', 'end': '2020-12-31', 'step': 'annual', 'metric': 'max', 'stat': 'mean',
	               'threshold': 1.5, 'quality': QUALITY}),
	# the change map of LandTrendr, with every filter, and with its defaults
	('breaks_map', {'region': {'bbox': [-5.23, 36.47, -5.1, 36.57]}, 'variable': 'NBR', 'sensor': 'Landsat',
	                'start': '1985-01-01', 'end': '2024-12-31', 'season': ['06-15', '09-15'], 'metric': 'median',
	                'direction': 'increase', 'sort': 'fastest', 'min_magnitude': 0.1, 'max_duration': 3,
	                'change_years': [2000, 2020], 'max_segments': 8, 'recovery_threshold': 1, 'pval_threshold': 0.1,
	                'quality': QUALITY}),
	('breaks_map', {'region': {'bbox': [-5.23, 36.47, -5.1, 36.57]}, 'variable': 'NDVI', 'sensor': 'Modis',
	                'start': '2001-01-01', 'end': '2024-12-31', 'metric': 'mean', 'direction': 'decrease',
	                'sort': 'greatest', 'quality': QUALITY}),
	# the annual step, the only one with a season, and no control
	('recovery_metrics', {'region': {'bbox': [-5.23, 36.47, -5.1, 36.57]}, 'variable': 'NBR', 'sensor': 'Landsat',
	                      'start': '2005-01-01', 'end': '2024-12-31', 'event': '2012-08-30', 'step': 'annual',
	                      'season': ['06-01', '09-30'], 'metric': 'median', 'stat': 'mean', 'reference_years': 5,
	                      'equilibrium': 0.1, 'quality': QUALITY}),
]

def test_the_app_writes_the_parameters_of_the_services():
	"""Apply sets the panel from the parameters of each analysis of the app (every one applied, without computing:
	no layer but that of the region, no result), and Show writes them again, the same: the analysis is a function of
	monitoreo.services, the parameters are its arguments, as parameters.check applies them all, and the region is one
	that areas.region takes."""
	steps = 'out.cases = input.cases.map(function (c) {\n' \
	        '	var applied = apply({monitoreo: "0.3.52", analysis: c[0], parameters: c[1]});\n' \
	        '	return {applied: applied, shown: show()};\n' \
	        '});'
	from test_themes import _build
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
	        'answer': dict(ANSWER, bands=['aet', 'def', 'pr', 'bio01'], scales={'aet': 4638.3, 'def': 4638.3,
	                                                                               'pr': 4638.3, 'bio01': 927.67}),
	        'hint': HINT, 'cases': CASES}
	out = _node(_panel() + HELPERS + steps + '\nconsole.log(JSON.stringify(out));', data)
	for (analysis, given), case in zip(CASES, out['cases']):
		applied, shown = case['applied'], case['shown']
		assert not _not_applied(applied['report']), (analysis, applied['report'])
		assert applied['report'][0].startswith(f'{analysis} (') and 'to compute it' in applied['report'][0]
		assert len(applied['layers']) == 1 and not applied['results'][1:], applied  # the region only: no result
		assert shown['json']['analysis'] == analysis and shown['json']['parameters'] == given, analysis
		assert shown['report'] == [f'Parameters of {analysis}: select the text of the box and copy it.']
		# the same JSON, a line per parameter (each value in one line)
		assert json.loads(shown['readable']) == shown['json']
		assert shown['readable'].count('\n') == len(given) + 1, shown['readable']
		assert shown['json']['monitoreo']  # the version of the app (catalog.js)
		checked = parameters.check(shown['json'])
		assert checked['analysis'] == analysis and checked['not_applied'] == [], (analysis, checked['not_applied'])
		assert checked['parameters'] == given
		assert set(given) <= parameters.accepted(analysis)
		areas.check(given['region'])  # a region of areas.region, checked without Earth Engine
	items = _app('out.items = find(controls, "Select", function (w) { return (w.opts.items || []).some(function (i) {'
	             'return i.value === "map_layer"; }); })[0].opts.items.map(function (i) { return i.value; });')['items']
	assert {a for a, _ in CASES} == set(items) - {'transect'}  # every analysis of the app (transect: its line drawn)


TRANSECT = r"""
// a line drawn with Draw a line and its profile: the profile is computed, and its parameters are those of transect
var LINE = {type: 'LineString', coordinates: [[-3.4, 37.0], [-3.3, 37.05], [-3.2, 37.1]]};
function geometry(json) {  // a geometry drawn: a geometry of the client, with its GeoJSON
	return new Proxy({}, {get: function (t, p) {
		if (p === 'toGeoJSON') return function () { return json; };
		return p === TAG ? true : typeof p === 'symbol' ? undefined : call(p);
	}});
}
apply({analysis: 'map_layer', parameters: {variable: 'NDVI', sensor: 'Landsat', start: '2020-01-01', end: '2020-12-31',
	metric: 'mean', temporal: 'period'}});
out.beforeLine = show('transect');
button('Draw a line and its profile').opts.onClick();
answer = {length: 20000, centroid: [-3.3, 37.05]};
drawn(geometry(LINE));
out.analysis = find(controls, 'Select', function (w) {
	return (w.opts.items || []).some(function (i) { return i.value === 'map_layer'; });
})[0].opts.value;
out.line = show();
out.applied = apply(out.line.json);
// a polygon drawn, the map view and a click on the map (an ecoregion, an island, a biome in the map view) as regions
answer = input.answer;
selectWith('view').opts.onChange('draw');
var SQUARE = {type: 'Polygon', coordinates: [[[-3.6, 36.9], [-3.5, 36.9], [-3.5, 37.0], [-3.6, 36.9]]]};
drawn(geometry(SQUARE));
out.regions = [show('map_layer').json.parameters.region];
selectWith('draw').opts.onChange('view');
button('Use the map view').opts.onClick();
out.regions.push(show().json.parameters.region);
['ecoregion', 'island', 'biome'].forEach(function (mode) {
	selectWith('view').opts.onChange(mode);
	answer = Object.assign(['Somewhere'], input.answer);  // the names at the point, and the region
	clicked({lon: -3.3, lat: 37.1});
	out.regions.push(show().json.parameters.region);
	selectWith(mode).opts.onChange('view');
});
// the analysis of the last computation
answer = Object.assign([], input.answer, {features: []});
out.last = ['Compute the time series', 'Trend table', 'Trend map', 'Make the animation', 'Add to the map',
	'Compute the areas'].map(function (label) {
	button(label).opts.onClick();
	return show().json.analysis;
});
check('Compare with another period').opts.onChange(true);
button('Compute the time series').opts.onClick();
out.last.push(show().json.analysis);
button('Add to the map').opts.onClick();
out.last.push(show().json.analysis);
"""


def test_the_line_and_the_regions_of_the_map():
	"""The line drawn for a profile is the line of transect, and the regions chosen on the map (a polygon drawn, the
	map view, the ecoregion, island and biome at a point) are those of areas.region; the analysis shown is that of
	the last computation (a comparison of periods: compare_series, compare_map)."""
	out = _app(TRANSECT)
	assert out['beforeLine']['report'][-1] == 'Without line: draw it (Gradients).'
	assert out['analysis'] == 'transect'
	p = out['line']['json']['parameters']
	assert p['line'] == {'type': 'LineString', 'coordinates': [[-3.4, 37.0], [-3.3, 37.05], [-3.2, 37.1]]}
	checked = parameters.check(out['line']['json'])
	assert checked['analysis'] == 'transect' and checked['not_applied'] == [] and 'region' not in p
	assert set(p) <= parameters.accepted('transect')
	assert _not_applied(out['applied']['report']) == {
		'line': 'the app takes the line drawn on the map (Gradients: Draw a line and its profile)'}
	drawn, view, ecoregion, island, biome = out['regions']
	assert drawn == {'geojson': {'type': 'Feature', 'properties': {'name': 'Drawn polygon'}, 'geometry': {
		'type': 'Polygon', 'coordinates': [[[-3.6, 36.9], [-3.5, 36.9], [-3.5, 37.0], [-3.6, 36.9]]]}}}
	assert view == {'bbox': [-3.62, 36.86, -3.5, 36.93]}
	assert ecoregion == {'ecoregion_at': [-3.3, 37.1]} and island == {'island_at': [-3.3, 37.1]}
	assert biome == {'biome_at': [-3.3, 37.1], 'within': {'bbox': [-3.62, 36.86, -3.5, 36.93]}}
	for region in out['regions']:
		areas.check(region)
	assert out['last'] == ['time_series', 'trend_table', 'trend_map', 'timelapse', 'map_layer', 'area_by_class',
	                       'compare_series', 'compare_map']


NOT_APPLIED = r"""
out.cases = input.bad.map(function (p) { return apply(p).report; });
out.box = box().opts.value;
"""

BAD = [
	# outputs, parameters of the services that are not options of the app, and others of no analysis
	{'monitoreo': '0.1.0', 'analysis': 'map_layer', 'parameters': {
		'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Sentinel-3', 'csv': 'a.csv',
		'thumbnail': 'a.png', 'vmin': 0.1, 'palette': ['red'], 'colour': 'red', 'stat': 'mean', 'metric': 'mode',
		'temporal': 'weekly', 'start': '2021-02-31x', 'season': ['6-1', '08-31'],
		'quality': {'clouds': True, 'scene_clouds': 20, 'cloud_score': 'high'}}},
	# a variable of the catalog with the bands of the data of Earth Engine, the snow cover frequency (fixed filters,
	# only the mean), and a region of a file (of Python, R or the command line)
	{'analysis': 'timelapse', 'parameters': {'region': {'file': '/home/me/area.gpkg', 'name_field': 'name'},
	                                         'variable': 'SCF', 'sensor': 'Landsat', 'band': 'B4', 'metric': 'max',
	                                         'quality': {'snow': False}, 'step': 'daily'}},
	{'analysis': 'time_series', 'parameters': {'region': {'country': 'ESP'}, 'variable': 'NDVI', 'sensor': 'Landsat',
	                                           'other_variable': 'ELEVATION', 'other_sensor': 'Copernicus',
	                                           'ylim': [0, 1], 'scale': 30}},
	{'analysis': 'trend_map', 'parameters': {'region': {'admin1': [1653, 1654]}, 'variable': 'NDVI', 'sensor': 'Modis',
	                                         'alpha': 0.1, 'step': 'annual', 'part': 3}},
	{'analysis': 'region_stats', 'parameters': {'region': {'ecoregion_at': [-3.3]}, 'variable': 'NDVI',
	                                            'sensor': 'Landsat', 'stats': ['mean'],
	                                            'where': [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1},
	                                                      {'variable': 'SLOPE', 'sensor': 'Copernicus', 'max': 20},
	                                                      {'variable': 'NDVI', 'sensor': 'Landsat', 'min': 0.2,
	                                                       'metric': 'max'}]}},
	# the files of other tools: the GeoTIFF of a map (as its map), the perimeter of a burned area (in its results)
	{'analysis': 'download_image', 'parameters': {'variable': 'NDVI', 'sensor': 'Landsat', 'resolution': 30,
	                                              'path': 'ndvi.tif', 'crs': 'EPSG:25830'}},
	{'analysis': 'burn_severity', 'parameters': {'sensor': 'Landsat', 'index': 'dNBR', 'collection': 'MODIS/061/MYD09GA',
	                                             'perimeter': 'fire.gpkg', 'burned_min': 0.2, 'metric': 'cv'}},
	{'analysis': 'burn_severity', 'parameters': {'sensor': 'Modis', 'index': 'dNBR'}},
	# data of Earth Engine by their ID: a band they do not have, a scale that is not a number
	{'analysis': 'map_layer', 'parameters': {'collection': 'IDAHO_EPSCOR/TERRACLIMATE', 'band': 'tmax',
	                                         'band_scale': 'x', 'sensor': 'Landsat', 'quality': {'clouds': False}}},
	{'analysis': 'transect', 'parameters': {'region': {'bbox': [0, 0, 1, 1]}, 'line': [[0, 0], [1, 1]],
	                                        'variable': 'NDVI', 'sensor': 'Landsat', 'points': 50}},
	# what is not an analysis, nor parameters
	{'analysis': 'find_protected_areas', 'parameters': {}},
	{'parameters': {'variable': 'NDVI'}},
	'{"analysis": "map_layer", "parameters": {',
	'map_layer.parameters.json',
	# a flat object, as the issue proposed them
	{'analysis': 'trend_table', 'variable': 'NDVI', 'sensor': 'Landsat', 'step': 'monthly', 'alpha': 0.05},
]


def test_what_cannot_be_applied_is_listed_with_the_reason():
	"""Apply lists each parameter it cannot apply and why, with the reasons of parameters.check where they apply (an
	output, a variable or a sensor that is not in the catalog, an analysis that is not one): a parameter of the
	services that is not an option of the app, a value its select does not have, a region it cannot use (a file, a
	country, several units), a line (drawn on the map), more conditions than it takes; and applies the rest."""
	out = _app(NOT_APPLIED, bad=BAD)
	cases = out['cases']
	first = _not_applied(cases[0])
	py = {p['name']: p['reason'] for p in parameters.check(BAD[0])['not_applied']}
	assert first['csv'] == first['thumbnail'] == py['csv'] == 'an output: each tool writes its own files'
	assert first['variable'] == first['sensor'] == py['variable'] == py['sensor']  # not in the catalog
	assert 'Sentinel-3 is not in the catalog of MonitorEO' in first['variable']
	assert py['colour'].startswith('not a parameter of map_layer in MonitorEO')
	for name in ('palette', 'colour', 'stat'):
		assert first[name] == 'not a parameter of map_layer in the Earth Engine app', name
	assert 'vmin' not in first  # the colour range: the app takes it (its box Min)
	assert first['metric'].startswith('not an option of the app: mean, median, min, max, p5')
	assert first['temporal'] == 'not an option of the app: period, annual, monthly, 16-day'
	assert first['start'] == 'Not a valid date: "2021-02-31x". Use YYYY-MM-DD (and MM-DD for the season).'
	assert first['season'].startswith('Not a valid date')
	assert any('"scene_clouds": 20' in line and 'the app has no option for it' in line for line in cases[0])
	assert any('"cloud_score": "high"' in line and 'cloud_score: "high" is not a number.' in line for line in cases[0])
	assert cases[0][0] == 'map_layer (Map): press «Add to the map» to compute it.'
	assert cases[0][1].startswith('Saved with MonitorEO 0.1.0, applied in the app of ')
	second = _not_applied(cases[1])
	assert second['region'].startswith('a file of the computer: the app reads no files')
	assert second['band'].startswith('band: only for the data of Earth Engine given by their ID')
	assert second['metric'] == "SCF (Landsat) only takes the metric 'mean'"
	assert second['quality'] == 'Fixed filters of this variable: they cannot be changed.'
	assert second['step'] == 'not an option of the app: annual, monthly, 16-day'  # daily: only in Python
	third = _not_applied(cases[2])
	assert third['region'].startswith('a region the app cannot use')
	assert third['other_variable'] == third['other_sensor'] == 'the right axis is a variable of the catalog with dates'
	assert third['ylim'] == third['scale'] == 'not a parameter of time_series in the Earth Engine app'
	fourth = _not_applied(cases[3])
	assert fourth == {'region': 'the app takes one administrative unit',
	                  'alpha': 'the app takes as significant the trends with p < 0.05',
	                  'part': 'part is a month (1-12) with step monthly, 1-23 with 16-day; none (or 0) with annual'}
	fifth = _not_applied(cases[4])
	assert fifth['region'] == 'ecoregion_at is a point, [lon, lat] in degrees, e.g. [-3.3, 37.1]; not [-3.3]'
	assert fifth['stats'] == 'not a parameter of region_stats in the Earth Engine app'
	assert 'zones' not in fifth  # without zones: the statistics of the whole region
	wheres = [line for line in cases[4] if line.startswith('· where (')]
	assert len(wheres) == 2 and all('one condition on a variable' in line for line in wheres)
	sixth = cases[5]
	assert sixth[0] == 'download_image is computed in the app as map_layer. map_layer (Map): press «Add to the map» ' \
	                   'to compute it.'
	assert _not_applied(sixth) == {'resolution': 'not a parameter of map_layer in the Earth Engine app',
	                               'crs': 'not a parameter of map_layer in the Earth Engine app',
	                               'path': 'an output: each tool writes its own files'}
	seventh = _not_applied(cases[6])
	assert seventh['collection'].startswith('collection is only for the index RdNBR with sensor Modis')
	assert seventh['perimeter'] == seventh['burned_min'] == \
		'given in the results of the severity (Perimeter of the burned area)'
	assert seventh['metric'] == 'not an option of the app: median, mean, min, max, p5, p10, p25, p75, p90, p95'
	with pytest.raises(ValueError) as error:  # as the package refuses MODIS for the dNBR
		services.burn_severity({'bbox': [0, 0, 1, 1]}, 'Modis', '2021-01-01', '2021-02-01', '2022-01-01', '2022-02-01')
	assert _not_applied(cases[7]) == {'sensor': str(error.value)}
	ninth = _not_applied(cases[8])
	assert ninth['band'] == 'IDAHO_EPSCOR/TERRACLIMATE has no band tmax: its bands are aet, def, pr'
	assert ninth['band_scale'] == 'Band scale: "x" is not a number.'
	assert ninth['sensor'] == 'only for a variable of the catalog (variable and sensor)'
	assert ninth['quality'].startswith('These data keep their own mask')
	tenth = _not_applied(cases[9])
	assert tenth == {'region': 'not a parameter of transect in the Earth Engine app',
	                 'line': 'the app takes the line drawn on the map (Gradients: Draw a line and its profile)',
	                 'points': 'not a parameter of transect in the Earth Engine app'}
	with pytest.raises(ValueError) as error:
		parameters.check({'analysis': 'find_protected_areas', 'parameters': {}})
	assert cases[10] == [str(error.value)]
	with pytest.raises(ValueError) as error:
		parameters.check({'parameters': {'variable': 'NDVI'}})
	assert cases[11] == [str(error.value)]
	assert cases[12][0].startswith('the parameters are not valid JSON: ')
	assert cases[13][0].startswith('map_layer.parameters.json: not a JSON object of parameters')
	assert cases[14] == ['trend_table (Trends (Mann-Kendall and Sen)): press «Trend table» to compute it.']


PROFILE = r"""
// the series asked for, each answered without rows: the variable and the pixel filters (sensors.filters of its spec)
// with which the app computes each axis
var asked = [];
MonitorEO.series = function (s) {
	var e = MonitorEO.entryOf(s);
	asked.push({ref: e.ref, filters: MonitorEO.filters(e, s.quality), cloud_score: s.quality.cloud_score});
	arguments[8](null, []);
};
out.cases = input.profiles.map(function (p) {
	var applied = apply({analysis: 'time_series', parameters: p});
	var shown = show();
	asked = [];
	button('Compute the time series').opts.onClick();
	return {applied: applied.report, shown: shown, asked: asked.splice(0)};
});
// the NDVI of MODIS Aqua (the second entry of NDVI and Modis) chosen for the right axis
function rightAxis() {
	return find(controls, 'Select', function (w) {
		var values = (w.opts.items || []).map(function (i) { return i.value; });
		return values.indexOf('none') >= 0 && values.indexOf(input.aqua) >= 0;
	})[0];
}
apply({analysis: 'time_series', parameters: input.profiles[0]});
rightAxis().opts.onChange(input.aqua);
out.aqua = show();
apply(out.aqua.json);
out.aquaApplied = rightAxis().opts.value;
"""

BBOX = {'bbox': [-3.62, 36.86, -3.5, 36.93]}
PROFILES = [
	# the NDSI on the left and the NDVI on the right, with the filters as the QGIS plugin writes them
	dict(variable='NDSI', sensor='Modis', other_variable='NDVI', other_sensor='Modis',
	     quality={'clouds': 'auto', 'water': 'auto', 'snow': 'auto', 'aerosols': 'auto'}),
	# the NDVI on the left and the NDSI on the right (other_sensor: that of the left), the default filters
	dict(variable='NDVI', sensor='Sentinel-2', other_variable='NDSI'),
	# the snow filter of the NDSI off, and the cloud filter off for both
	dict(variable='NDSI', sensor='Landsat', other_variable='NDVI', quality={'snow': False, 'clouds': False}),
	# fixed filters on the left (the SCF, the CF): the filters are those of the right axis
	dict(variable='SCF', sensor='Landsat', other_variable='NDVI', quality={'water': False, 'snow': 'auto'}),
	dict(variable='CF', sensor='Sentinel-2', other_variable='NDSI', quality={'cloud_score': None}),
	# the snow filter checked for the NDSI of the left (it measures it), and the NDSI on the right: no value gives both
	dict(variable='NDSI', sensor='Landsat', other_variable='NDSI', other_sensor='Sentinel-2', quality={'snow': True}),
]
PROFILES = [dict(region=BBOX, start='2019-01-01', end='2021-12-31', step='monthly', metric='mean', doy=True, **p)
            for p in PROFILES]
# the pixel filters that Show writes for each of them
PROFILE_QUALITY = [
	{'clouds': True, 'water': True, 'snow': 'auto', 'aerosols': True},
	{'clouds': True, 'water': True, 'snow': 'auto', 'aerosols': True, 'cloud_score': 0.6},
	{'clouds': False, 'water': True, 'snow': 'auto', 'aerosols': True},
	{'clouds': True, 'water': False, 'snow': True, 'aerosols': True},
	{'clouds': True, 'water': True, 'snow': 'auto', 'aerosols': True, 'cloud_score': None},
	{'clouds': True, 'water': True, 'snow': True, 'aerosols': True, 'cloud_score': 0.6},
]


def test_the_profile_on_two_axes_writes_the_filters_of_both():
	"""A profile with a variable on the right axis: the services take one quality for both variables
	(services._other_spec), so Show writes for each filter the value that gives each axis the filters the app computes
	it with ('auto' where only one of them leaves it out, as the QGIS plugin; with fixed filters on the left, those of
	the right axis), and Apply takes them back; a filter that no value gives both axes is said."""
	aqua = catalog.find('NDVI', 'Modis', 'MODIS/061/MYD13Q1')
	assert [e['ref'] for e in catalog.variables() if (e['index'], e['col']) == ('LST', 'MODIS/061/MOD11A1')] == [15]
	out = _app(PROFILE, profiles=PROFILES, aqua=aqua['ref'])
	for given, want, case in zip(PROFILES, PROFILE_QUALITY, out['cases']):
		assert not _not_applied(case['applied']), (given, case['applied'])
		shown = case['shown']['json']
		assert shown['parameters']['quality'] == want, given
		checked = parameters.check(shown)
		assert checked['not_applied'] == [] and checked['parameters']['quality'] == want
		left = catalog.find(given['variable'], given['sensor'])
		right = catalog.find(given['other_variable'], given.get('other_sensor', given['sensor']))
		(app_left, app_right) = case['asked']
		assert (app_left['ref'], app_right['ref']) == (left['ref'], right['ref']), given
		assert sensors.filters(left, want) == app_left['filters'], given  # the left axis, as the app computes it
		assert app_right['cloud_score'] == want.get('cloud_score', sensors.QUALITY['cloud_score'])
		if given.get('quality', {}).get('snow') is not True:
			assert sensors.filters(right, want) == app_right['filters'], given  # and the right one
			assert case['shown']['report'] == ['Parameters of time_series: select the text of the box and copy it.']
	# the NDSI with its snow filter on, and the NDSI on the right: the app computes the right axis without it, the other
	# tools with it
	right = catalog.find('NDSI', 'Sentinel-2')
	app_right = out['cases'][-1]['asked'][1]['filters']
	assert dict(sensors.filters(right, PROFILE_QUALITY[-1]), snow=False) == app_right and not app_right['snow']
	assert out['cases'][-1]['shown']['report'][-1] == 'Right axis: the app computes NDSI Sentinel-2 without the snow ' \
	                                                  'filter; the other tools, with the same pixel filters on both ' \
	                                                  'axes, with it.'
	# the NDVI of MODIS Aqua on the right axis: with its collection (other_collection), which the services take too
	parameters_aqua = out['aqua']['json']['parameters']
	assert (parameters_aqua['other_variable'], parameters_aqua['other_sensor'], parameters_aqua['other_collection']) == \
		('NDVI', 'Modis', 'MODIS/061/MYD13Q1')
	assert catalog.find('NDVI', 'Modis')['col'] == 'MODIS/061/MOD13Q1' and out['aquaApplied'] == aqua['ref']
	assert not any('Right axis' in r for r in out['aqua']['report'])
	assert parameters.check(out['aqua']['json'])['not_applied'] == []


FIRE_AND_TRENDS = r"""
// the period of the map, then the burn severity with a condition over the period before the fire, and over that of
// the map
apply({analysis: 'map_layer', parameters: {variable: 'NDVI', sensor: 'Landsat', start: '2015-01-01',
	end: '2020-12-31'}});
out.fire = input.fire.map(function (p) {
	var applied = apply({analysis: 'burn_severity', parameters: p});
	return {applied: applied.report, shown: show()};
});
// the annual trends of the QGIS plugin: part 0, the only part of the year (trends.parts)
out.annual = input.annual.map(function (c) {
	var applied = apply({analysis: c[0], parameters: c[1]});
	return {applied: applied.report, shown: show()};
});
"""


def test_the_condition_of_a_fire_and_the_part_of_annual_trends():
	"""The condition of a burn severity is computed over the period before the fire (as the package and the QGIS plugin
	write it): its own period is that one, not the period of the map; the annual trends of the QGIS plugin, with part
	0 (the year, trends.parts), are applied."""
	condition = {'variable': 'NDVI', 'sensor': 'Sentinel-2', 'min': 0.2}
	fire = dict(region=BBOX, sensor='Sentinel-2', start='2023-06-01', end='2023-07-31', other_start='2023-09-01',
	            other_end='2023-10-31')
	fires = [dict(fire, where=[dict(condition, period=['2023-06-01', '2023-07-31'])]),
	         dict(fire, where=[dict(condition, period=['2015-01-01', '2020-12-31'])])]
	trend = dict(region=BBOX, variable='NDVI', sensor='Landsat', start='2010-01-01', end='2020-12-31', step='annual',
	             part=0)
	annual = [('trend_map', trend), ('area_by_class', dict(trend, trend=True))]
	out = _app(FIRE_AND_TRENDS, fire=fires, annual=annual)
	before, of_map = out['fire']
	assert not _not_applied(before['applied']), before['applied']
	assert before['shown']['json']['parameters']['where'] == [condition]  # over the period before the fire
	assert _not_applied(of_map['applied']) == {
		'where': 'the app computes the condition with its mean over the period of the analysis'}
	for (analysis, given), case in zip(annual, out['annual']):
		assert parameters.check({'analysis': analysis, 'parameters': given})['not_applied'] == []
		assert not _not_applied(case['applied']), (analysis, case['applied'])
		shown = case['shown']['json']['parameters']
		assert shown['step'] == 'annual' and 'part' not in shown, analysis


ONE_METRIC = r"""
out.said = input.cases.map(function (c) {
	apply({analysis: c[0], parameters: c[1]});
	button(c[2]).opts.onClick();
	return texts(results);
});
"""


def test_the_app_computes_the_variables_with_a_single_metric():
	"""The snow cover days and the melt-out day (only the metrics days and melt): their analyses start, instead of the
	error «only takes the metric 'days'»."""
	cases = [[analysis, dict(region=BBOX, variable=v, sensor='Modis', start='2010-10-01', end='2020-09-30', step='annual',
	                         metric=m, season=['10-01', '06-30']), label]
	         for v, m in (('SCD', 'days'), ('SMOD', 'melt'))
	         for analysis, label in (('trend_table', 'Trend table'), ('time_series', 'Compute the time series'))]
	for said in _app(ONE_METRIC, cases=cases)['said']:
		assert said and not any('only takes the metric' in t for t in said), said


def test_the_app_takes_only_parameters_of_the_services():
	"""For each analysis, the parameters the app takes (those it does not list as not parameters of that analysis in
	the app, nor as outputs) are parameters of its function of monitoreo.services, given any name of any of them; the
	analyses of the package that the app computes as another one (the files of its maps and series) are applied as
	that one."""
	names = sorted(set().union(*(parameters.accepted(a) for a in parameters.ANALYSES)) | set(readme.NOT_ARGS) |
	               {'bogus', 'name', 'figure'})
	steps = r"""
out.analyses = parameters_analyses = find(controls, 'Select', function (w) {
	return (w.opts.items || []).some(function (i) { return i.value === 'map_layer'; });
})[0].opts.items.map(function (i) { return i.value; });
out.taken = {};
out.applied = {};
input.all.forEach(function (analysis) {
	var p = {};
	input.names.forEach(function (n) { p[n] = '?'; });
	var r = apply({analysis: analysis, parameters: p}).report;
	out.applied[analysis] = r[0];
	var refused = r.filter(function (l) {
		return / \("\?"\): (not a parameter of |an output: )/.test(l);
	}).map(function (l) { return l.slice(2).split(' (')[0]; });
	out.taken[analysis] = input.names.filter(function (n) { return refused.indexOf(n) < 0; });
});
"""
	from test_themes import _build
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
	        'answer': ANSWER, 'hint': HINT, 'names': names, 'all': list(parameters.ANALYSES)}
	out = _node(_panel() + HELPERS + steps + '\nconsole.log(JSON.stringify(out));', data)
	assert set(out['analyses']) <= set(parameters.ANALYSES)
	for analysis in parameters.ANALYSES:
		applied = out['applied'][analysis]
		if analysis in parameters.NOT_IN_PANELS:  # the app says where to compute it
			assert 'monitoreo run' in applied, applied
			continue
		target = applied.split(' (')[0].split(' is computed in the app as ')[-1].split('. ')[-1]
		assert target in out['analyses'], applied  # every analysis of the package is applied
		assert set(out['taken'][analysis]) <= parameters.accepted(target), (analysis, target)
	assert out['taken']['map_layer'] and 'region' in out['taken']['map_layer']


DEFAULTS = r"""
// the panel far from the defaults, then the parameters of each analysis with only the variable: the others are the
// defaults of the services
apply({analysis: 'trend_map', parameters: {variable: 'NDVI', sensor: 'Sentinel-2', step: '16-day', part: 3,
	output: 'tau', metric: 'max', alpha: 0.05, season: ['01-01', '02-01'], quality: {clouds: false},
	where: [{variable: 'SLOPE', sensor: 'Copernicus', max: 10}]}});
apply({analysis: 'time_series', parameters: {variable: 'NDVI', sensor: 'Landsat', step: 'daily', metric: 'p5',
	stat: 'cv', doy: true, interannual: 'max'}});
apply({analysis: 'map_layer', parameters: {variable: 'NDVI', sensor: 'Landsat', metric: 'p95', temporal: 'annual',
	interannual: 'std'}});
apply({analysis: 'timelapse', parameters: {variable: 'NDVI', sensor: 'Landsat', step: 'monthly', metric: 'p95'}});
apply({analysis: 'burn_severity', parameters: {sensor: 'Landsat', index: 'RBR'}});
out.shown = {};
input.analyses.forEach(function (analysis) {
	apply({analysis: analysis, parameters: analysis === 'burn_severity' ? {} : {variable: 'NDVI', sensor: 'Landsat'}});
	out.shown[analysis] = show(analysis).json.parameters;
});
"""


def test_what_is_not_given_takes_the_defaults_of_the_services():
	"""Apply sets what the parameters do not give to the defaults of the arguments of the services (the metric, the
	step, the statistic...; the pixel filters of sensors.QUALITY; no season, no conditions), whatever the panel had."""
	analyses = ['map_layer', 'rgb_map', 'compare_map', 'region_stats', 'transect', 'timelapse', 'time_series',
	            'compare_series', 'trend_table', 'trend_map', 'burn_severity']
	from test_themes import _build
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
	        'answer': ANSWER, 'hint': HINT, 'analyses': analyses}
	out = _node(_panel() + HELPERS + DEFAULTS + '\nconsole.log(JSON.stringify(out));', data)
	for analysis in analyses:
		shown = out['shown'][analysis]
		signature = inspect.signature(getattr(services, analysis)).parameters
		for name, value in shown.items():
			if name in signature and signature[name].default not in (None, inspect.Parameter.empty):
				assert value == signature[name].default, (analysis, name)
		assert 'season' not in shown and 'where' not in shown and 'doy' not in shown and 'alpha' not in shown, analysis
		if analysis != 'burn_severity':  # Landsat: no Cloud Score+
			assert shown['quality'] == {f: sensors.QUALITY[f] for f in sensors.FILTERS}, analysis
	assert out['shown']['map_layer'] == {'variable': 'NDVI', 'sensor': 'Landsat', 'start': '2025-01-01',
	                                     'end': '2025-12-31', 'metric': 'median', 'temporal': 'period',
	                                     'quality': {f: True for f in sensors.FILTERS}}
	assert out['shown']['burn_severity']['sensor'] == 'Sentinel-2' and out['shown']['burn_severity']['index'] == 'dNBR'
	assert out['shown']['burn_severity']['quality'] == {f: True for f in sensors.FILTERS} | {'cloud_score': 0.6}


def test_the_help_of_the_parameters_in_both_languages():
	"""The group of the parameters says what Show and Apply do, in English and Spanish, with a link to the page of the
	Earth Engine app of the manual, as the other links of the app to the manual."""
	steps = r"""
function help() {
	return find(controls, 'Label', function (w) { return w.opts.url && /parameters|parámetros/.test(w.opts.url); })
		.map(function (w) { return [w.opts.value, w.opts.url]; });
}
out.en = help();
button('Español').opts.onClick();
out.es = help();
out.buttons = ['Mostrar los parámetros', 'Aplicar los parámetros'].map(function (l) { return Boolean(button(l)); });
"""
	out = _app(steps)
	manual = _catalog_about()['manual']
	(en, url_en), = out['en']
	(es, url_es), = out['es']
	assert url_en == manual + '/Earth-Engine-app#parameters-of-the-analysis'
	assert url_es == manual + '/App-de-Earth-Engine#parámetros-del-análisis'
	assert 'Show' in en and 'Apply' in en and 'without computing' in en and 'Manual: Earth Engine app.' in en
	assert 'Mostrar' in es and 'Aplicar' in es and 'sin calcular' in es and 'Manual: App de Earth Engine.' in es
	assert out['buttons'] == [True, True]


def _catalog_about():
	with open(os.path.join(GEE, 'catalog.js'), encoding='utf-8') as f:
		text = f.read()
	return json.loads(text[text.index('{'):text.rstrip().rindex('}') + 1])['about']


def test_the_app_published_has_the_parameters():
	"""gee/monitoreo_app.js (python gee/build.py --app-only) carries the parameters of core.js and ui.js."""
	with open(os.path.join(GEE, 'monitoreo_app.js'), encoding='ascii') as f:
		app = f.read()
	for name in ('function readParameters(', 'function findEntry(', 'function applyParameters(',
	             'function parametersOf(', 'function parametersWidgets('):
		assert name in app, name


def test_the_map_in_standardized_anomalies():
	"""z (compare_map): Apply checks its box (true or false) and, as services._z_check, takes each period by years and
	their mean: a temporal or an interannual given with it is not applied."""
	base = {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'variable': 'NDVI', 'sensor': 'Modis',
	        'start': '2001-01-01', 'end': '2020-12-31', 'other_start': '2021-01-01', 'other_end': '2024-12-31'}
	bad = [{'analysis': 'compare_map', 'parameters': dict(base, z=True, temporal='annual', interannual='max')},
	       {'analysis': 'compare_map', 'parameters': dict(base, z='yes')},
	       {'analysis': 'compare_map', 'parameters': dict(base, z=False)}]
	bad.append({'analysis': 'compare_map', 'parameters': dict(base, z=True, start='2020-01-01', end='2021-12-31')})
	steps = 'out.cases = input.bad.map(function (p) { var r = apply(p).report; return [r, show()]; });'
	(first, shown), (second, _), (third, plain), (_, short) = _app(steps, bad=bad)['cases']
	assert _not_applied(first) == {'temporal': 'z takes each period by years already: give no temporal',
	                               'interannual': 'z takes the mean of the years of each period: give no interannual'}
	assert shown['json']['parameters'] == dict(base, z=True, metric='median', temporal='period',
	                                           quality=shown['json']['parameters']['quality'])
	assert _not_applied(second) == {'z': 'z is true or false'} and _not_applied(third) == {}
	assert 'z' not in plain['json']['parameters']
	# a reference period shorter than the years z needs: Show refuses it, as the map (mo.checkZ, services._z_check)
	assert short['report'] == ['z needs a reference period of at least 3 years (its standard deviation between years), '
	                           'not 2020-01-01 / 2021-12-31']
	assert 'z' in parameters.accepted('compare_map')


def test_the_parameters_shown_follow_the_last_computation_and_empty():
	"""Parameters shown, then another analysis computed: the box has those of that one (not of the one before), and
	says so; Empty the box clears the box and what Show said."""
	steps = r"""
out.first = show('time_series');
button('Add to the map').opts.onClick();  // a map of the variable: computes map_layer (with the answer of the ee)
out.after = {json: JSON.parse(box().opts.value), report: report()};
// a JSON pasted in the box, not applied yet: a computation does not write over it
box().opts.value = '{"analysis": "time_series"}';  // as typed: the box has it, and its onChange
box().opts.onChange(box().opts.value);
button('Add to the map').opts.onClick();
out.pasted = [box().opts.value, report()[0]];
button('Empty the box').opts.onClick();
out.empty = {value: box().opts.value, report: report()};
"""
	from test_themes import _build
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
	        'answer': ANSWER, 'hint': HINT}
	out = _node(_panel() + HELPERS + steps + '\nconsole.log(JSON.stringify(out));', data)
	assert out['first']['json']['analysis'] == 'time_series'
	assert out['after']['json']['analysis'] == 'map_layer'
	assert out['after']['report'][0] == 'Parameters of map_layer, the last one computed: select the text of the box and ' \
	                                    'copy it.'
	assert out['pasted'][0] == '{"analysis": "time_series"}' and out['pasted'][1].startswith('Parameters of map_layer, the')
	assert out['empty'] == {'value': '', 'report': []}


QA_G4 = r"""
out.cases = input.cases.map(function (p) { return apply(p).report; });
"""


def test_official_perimeters_and_a_view_zenith_angle_that_cannot_be_applied():
	"""A region of the official perimeters of the fires (EFFIS, Copernicus EMS, a WFS, a file of the web) is said for
	what it is, with where to compute it, not the list of the kinds of region; a view zenith angle given to a variable
	that cannot have it (nor its right axis) is said too, not left out in silence; that of the right axis is applied."""
	base = {'variable': 'NDVI', 'sensor': 'Modis', 'start': '2020-01-01', 'end': '2020-12-31', 'step': 'monthly'}
	cases = [{'analysis': 'time_series', 'parameters': dict(base, region={'effis_id': 123456})},
	         {'analysis': 'burn_severity', 'parameters': {'region': {'ems': 'EMSR686'}, 'start': '2023-06-01',
	                                                      'end': '2023-07-31', 'other_start': '2023-09-01',
	                                                      'other_end': '2023-10-31'}},
	         {'analysis': 'time_series', 'parameters': dict(base, region={'bbox': [-3.6, 36.9, -3.5, 37]},
	                                                        quality={'view_zenith': 30})},
	         {'analysis': 'time_series', 'parameters': dict(base, region={'bbox': [-3.6, 36.9, -3.5, 37]}, doy=True,
	                                                        other_variable='NDWI', other_sensor='Modis',
	                                                        other_collection='MODIS/061/MOD09GA',
	                                                        quality={'view_zenith': 30})},
	         {'analysis': 'time_series', 'parameters': dict(base, region={'bbox': [-3.6, 36.9, -3.5, 37]}, doy=True,
	                                                        other_variable='NDSI', other_sensor='Modis',
	                                                        quality={'view_zenith': 30})}]
	out = _app(QA_G4, cases=cases)['cases']
	for report, key in ((out[0], 'effis_id'), (out[1], 'ems')):
		region = _not_applied(report)['region']
		assert region.startswith(f'an official perimeter ({key}: EFFIS, Copernicus EMS') and 'QGIS' in region, region
		assert 'geojson, file' not in region
	assert 'is not of the daily surface reflectance of MODIS' in _not_applied(out[2])['quality']
	assert 'quality' not in _not_applied(out[3])  # the daily NDWI on the right axis: its option
	zenith = _not_applied(out[4])['quality']
	assert zenith.startswith('neither the left nor the right axis can have the view zenith angle'), zenith


def test_what_the_app_does_not_apply_of_the_recovery_and_the_anomalies():
	"""The control of the recovery as other tools give it (affected, control, pairs) and a min_years of the anomalies
	other than 3 are reported, each with its reason; a control drawn before is not kept when the parameters have none."""
	from monitoreo import catalog
	from test_themes import _build
	recovery = dict(next(p for n, p in CASES if n == 'recovery_metrics'))
	recovery.pop('ring')
	cases = [('recovery_metrics', dict(recovery, affected='a', control='b')),
	         ('anomalies', dict(next(p for n, p in CASES if n == 'anomalies'), min_years=4))]
	steps = """
answer = {info: {area: 8e7, centroid: [-5.17, 36.52], total: 8e7, boundsArea: 9e7}, n: 1};
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
button('Use this region as the control').opts.onClick();
out.drawn = texts(controls).filter(function (x) { return x.indexOf('Control: ') === 0; });
out.cases = input.cases.map(function (c) {
	var applied = apply({monitoreo: 'x', analysis: c[0], parameters: c[1]});
	return {applied: applied, controls: texts(controls).filter(function (x) { return x.indexOf('Control: ') === 0; })};
});
"""
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
	        'answer': ANSWER, 'hint': HINT, 'cases': cases}
	out = _node(_panel() + HELPERS + steps + '\nconsole.log(JSON.stringify(out));', data)
	rec, anom = out['cases']
	report = ' '.join(rec['applied']['report'])
	assert 'affected ("a"): the app takes the control' in report and 'control ("b")' in report
	assert out['drawn'] and not out['drawn'][0].startswith('Control: none')  # a control drawn before...
	assert rec['controls'][0].startswith('Control: none')  # ...is no longer the control
	assert '· min_years (4): the app takes 3 reference years at least' in anom['applied']['report']


def test_the_app_applies_a_control_of_its_own():
	"""A recovery with affected and control, two features of a region in GeoJSON (as a recipe gives them, e2e P5): the
	affected one is the region and the other the control of the panel; Show gives both back; a name that is not of a
	feature is reported."""
	from monitoreo import catalog
	from test_themes import _build
	recovery = dict(next(p for n, p in CASES if n == 'recovery_metrics'))
	recovery.pop('ring')
	square = lambda x: {'type': 'Polygon', 'coordinates': [[[x, 36.5], [x + 0.01, 36.5], [x + 0.01, 36.51],
	                                                        [x, 36.51], [x, 36.5]]]}
	region = {'geojson': {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': {'zona': 'afectada'}, 'geometry': square(-5.2)},
		{'type': 'Feature', 'properties': {'zona': 'control'}, 'geometry': square(-5.1)}]}, 'name_field': 'zona'}
	cases = [dict(recovery, region=region, affected='afectada', control='control'),
	         dict(recovery, region=region, affected='afectada', control='otra')]
	steps = """
answer = {info: {area: 1e6, centroid: [-5.17, 36.5], total: 1e6, boundsArea: 1e6}, n: 1};
out.cases = input.cases.map(function (c) {
	var applied = apply({monitoreo: 'x', analysis: 'recovery_metrics', parameters: c});
	return {applied: applied, controls: texts(controls).filter(function (x) { return x.indexOf('Control: ') === 0; }),
		shown: show('recovery_metrics').json, series: show('time_series').json};
});
"""
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
	        'answer': ANSWER, 'hint': HINT, 'cases': cases}
	out = _node(_panel() + HELPERS + steps + '\nconsole.log(JSON.stringify(out));', data)
	own, wrong = out['cases']
	assert not any('affected' in r or 'control (' in r for r in own['applied']['report']), own['applied']['report']
	assert own['controls'][0].startswith('Control: control')
	params = own['shown']['parameters']
	assert params['affected'] == 'afectada' and params['control'] == 'control' and params['region'] == region
	# another analysis: the region of the panel, the affected feature alone
	assert [f['properties']['zona'] for f in own['series']['parameters']['region']['geojson']['features']] == \
		['afectada']
	assert any('not the name of a part of the region (afectada, control)' in r for r in wrong['applied']['report'])


YEARLY = r"""
// the selects whose value is not one of their items: Earth Engine stops there («Invalid select item»)
function invalid() {
	return all(controls).filter(function (w) {
		if (w.kind !== 'Select' || w.opts.value === undefined || w.opts.value === null) return false;
		return !(w.opts.items || []).some(function (i) { return (i && i.value !== undefined ? i.value : i) === w.opts.value; });
	}).map(function (w) { return w.opts.value; });
}
out.runs = input.runs.map(function (p) {
	apply(p);
	var r = {invalid: invalid(), said: report()};
	var s = show(p.analysis);
	r.shown = s.json ? s.json.parameters : s.report;
	return r;
});
"""


def test_the_step_of_a_variable_with_one_value_per_year():
	"""Apply sets the step annual for the variables with one value per year (GPP, NPP, the snow melt-out day), as
	services.with_defaults, and lists another step given with the reason of the services: no select of the panel is left
	with a value that is not in its list, which stops the app in Earth Engine."""
	analyses = ['time_series', 'anomalies', 'compare_series', 'image_count', 'recovery_metrics', 'timelapse',
	            'trend_table', 'trend_map']
	base = {'region': {'bbox': [-3.62, 36.86, -3.5, 36.93]}, 'start': '2005-01-01', 'end': '2020-12-31'}
	own = {'compare_series': {'other_start': '2001-01-01', 'other_end': '2004-12-31'},
	       'recovery_metrics': {'event': '2012-07-01'}}
	cases = [(index, sensor, a, step) for index, sensor in (('GPP', 'Modis'), ('NPP', 'Modis'), ('SMOD', 'Modis'))
	         for a in analyses for step in (None, 'monthly', 'annual')]
	runs = [{'analysis': a, 'parameters': dict(base, variable=v, sensor=s, **own.get(a, {}),
	                                         **({'step': step} if step else {}))}
	        for v, s, a, step in cases]
	runs += [{'analysis': 'map_layer', 'parameters': dict(base, variable='GPP', sensor='Modis', temporal='monthly')},
	         {'analysis': 'time_series', 'parameters': dict(base, variable='NDVI', sensor='Modis', doy=True,
	                                                        other_variable='GPP')},
	         {'analysis': 'time_series', 'parameters': dict(base, variable='NDVI', sensor='Modis')}]
	out = _app(YEARLY, runs=runs)['runs']
	for (v, _, a, step), got in zip(cases, out):
		assert got['invalid'] == [] and got['shown']['step'] == 'annual', (v, a, step, got)
		reason = _not_applied(got['said']).get('step')
		assert (reason is not None) == (step == 'monthly'), (v, a, step, got['said'])
		if reason and v != 'SMOD':
			with pytest.raises(ValueError) as error:
				services.composite.check_step('mean', 'monthly', catalog.find(v, 'Modis'))
			assert reason == str(error.value)
	assert [r['invalid'] for r in out[len(cases):]] == [[], [], []]  # nor the metric of the last one (SMOD, 'melt')
	monthly, right, other = out[len(cases):]
	assert monthly['shown']['temporal'] == 'period'
	assert _not_applied(monthly['said'])['temporal'].startswith('GPP (Modis) has one image per year')
	assert 'one image per year' in _not_applied(right['said'])['other_variable']
	assert (other['shown']['step'], other['shown']['metric']) == ('monthly', 'mean')  # the default again for the others


BOXES = {'Casa de Campo': [-3.77, 40.405, -3.72, 40.435], 'Coca': [-4.55, 41.2, -4.5, 41.24]}
NAMED = r"""
out.boxes = apply(input.boxes).report;
out.shown = show('time_series').json;
out.named = apply(input.named).report;
out.shownNamed = show('time_series').json;
out.bad = input.badBoxes.map(function (b) {
	return apply({analysis: 'time_series', parameters: {region: {boxes: b}, variable: 'NDVI', sensor: 'Landsat'}}).report;
});
"""


def test_the_boxes_with_their_names():
	"""Several boxes with their names, and the name of a box (issue 476): the app takes them, as the polygons of a GeoJSON
	(boxes) and as the box with its name, and writes them again as a region of the package with the same names."""
	def ask(region):
		return {'analysis': 'time_series', 'parameters': {'region': region, 'variable': 'NDVI', 'sensor': 'Landsat',
		                                                  'start': '2020-01-01', 'end': '2021-12-31'}}
	named = {'bbox': BOXES['Coca'], 'name': 'Coca'}
	bad = [[1, 2, 3, 4], {}, {'a': [1, 2, 3]}, {'a': [1, 2, 3, 4], ' a': [1, 2, 3, 4]}, {' ': [1, 2, 3, 4]}]
	out = _app(NAMED, boxes=ask({'boxes': BOXES}), named=ask(named), badBoxes=bad)
	assert 'region' not in _not_applied(out['boxes']) and 'region' not in _not_applied(out['named'])
	features = out['shown']['parameters']['region']['geojson']['features']
	assert [f['properties']['name'] for f in features] == list(BOXES)
	assert features[0]['geometry']['coordinates'][0][0] == [-3.77, 40.405]
	assert out['shownNamed']['parameters']['region'] == named
	areas.check(out['shown']['parameters']['region'])
	assert all('region' in _not_applied(r) for r in out['bad']), out['bad']


AREA_STEP = r"""
out.cases = input.cases.map(function (p) { var got = apply(p); return {report: got.report, shown: show().json}; });
"""


def test_the_area_by_class_in_steps_is_applied():
	"""Apply takes an area by class with breaks and a step of any version (it failed: «p is not defined», without loading the
	region of the parameters): this version, one without its version, and an older one, whose step was not used and is said."""
	args = {'region': {'bbox': [-4.23, 36.84, -4.14, 36.93]}, 'variable': 'NDWI', 'sensor': 'Sentinel-2', 'start': '2018-01-01',
	        'end': '2026-12-31', 'season': ['09-01', '09-30'], 'metric': 'mean', 'breaks': [0], 'step': 'annual'}
	case = {'analysis': 'area_by_class', 'parameters': args}
	out = _app(AREA_STEP, cases=[dict(case, monitoreo=__version__), case, dict(case, monitoreo='0.3.173')])['cases']
	for got in out:
		assert got['shown']['analysis'] == 'area_by_class'
		assert got['shown']['parameters']['region'] == args['region'] and got['shown']['parameters']['breaks'] == [0]
	assert [got['shown']['parameters'].get('step') for got in out] == ['annual', 'annual', None]
	assert ['step' in _not_applied(got['report']) for got in out] == [False, False, True]
	assert '0.3.173' in _not_applied(out[2]['report'])['step']

