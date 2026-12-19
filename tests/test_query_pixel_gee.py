"""Query pixel in the Earth Engine app (gee/ui.js in Node, with the ui and ee of tests/test_themes.py, which compute
nothing): on, a click on the map gives the values of the layers of images of the results at that point (not a region),
at the scale of the map view, and the time series computed last at that pixel; off, a click chooses regions again."""

import shutil

import pytest

from monitoreo import catalog
from test_parameters_gee import ANSWER, ASSETS, HELPERS, HINT, _node, _panel

pytestmark = pytest.mark.skipif(not shutil.which('node'), reason='no Node')

STEPS = r"""
// the layers of the map as the Code Editor gives them (an ActiveList of ui.Map.Layer); ee.Image, a class to test them
var shownLayers = [];
map.layers = function () {
	return {length: function () { return shownLayers.length; }, get: function (i) { return shownLayers[i]; },
		remove: function () {}, add: function (l) { layers.push(l.name); }};
};
map.getScale = function () { return 30.4; };
Widget.prototype.remove = function (w) { this.children = this.children.filter(function (c) { return c !== w; }); };
var realEe = global.ee;
var imageProto = {};  // ee.Image: that of the ee of the tests, with a prototype to test instanceof
var FakeImage = new Proxy(function () { return realEe.Image.apply(null, arguments); }, {get: function (t, p) {
	return p === 'prototype' ? imageProto : realEe.Image[p];
}});
// with held, the answer of the values of a query waits in held (a slow Earth Engine)
var held = null;
function HeldList() {
	var list = realEe.List.apply(null, arguments);
	return held ? {evaluate: function (done) { held.push(function () { list.evaluate(done); }); }} : list;
}
global.ee = new Proxy(realEe, {get: function (t, p) {
	return p === 'Image' ? FakeImage : p === 'List' ? HeldList : realEe[p];
}});
function layer(name, shown, image, outline) {
	var obj = image ? Object.create(imageProto) : {};
	obj.reduceRegion = function (o) { reduced.push(o.scale); return {}; };
	return {getEeObject: function () { return obj; }, getName: function () { return name; },
		getShown: function () { return shown; }, monitoreoOutline: outline};
}
var reduced = [];
var query = find(map, 'Button', function (w) { return w.opts.label === 'Query pixel'; })[0];
function said() { return texts(map).filter(function (x) { return x !== query.opts.label; }); }
// a region (the view of the map)
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
var regions = layers.length;
var addLayer = map.addLayer, added = [];
map.addLayer = function (img, vis, name) { var l = addLayer(img, vis, name); added.push(l); return l; };
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
out.outlineMarked = added.length > 0 && added.every(function (l) { return l.monitoreoOutline === true; });
map.addLayer = addLayer;
regions = layers.length;
query.opts.onClick();
out.label = query.opts.label;
// the values of the layers of images shown (not a region, not a layer hidden)
shownLayers = [layer('NDVI median', true, true), layer('Region', true, true, true), layer('Features', true, false),
	layer('Hidden', false, true), layer('Trend', true, true)];
answer = [{value: 0.4321}, {slope: 0.01, p_value: null}];
clicked({lon: -3.51234567, lat: 37.1});
out.values = said();
out.scales = reduced.slice();
out.regionLayers = layers.length - regions;
// a time series computed, then a click: its series at the pixel (no layer of an image: only the series)
answer = 'rows';
button('Compute the time series').opts.onClick();
shownLayers = [];
answer = 'rows';
clicked({lon: -3.5, lat: 37.1});
out.series = {said: said(), charts: find(map, 'Chart').length};
// another region: the series of the one before is not that of its pixels
answer = input.answer;
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
clicked({lon: -3.5, lat: 37.1});
out.newRegion = said();
// a click while the one before computes is left out (and it says so), then it queries again
shownLayers = [layer('NDVI median', true, true)];
held = [];
answer = [{value: 0.5}];
clicked({lon: -3.4, lat: 37.0});
clicked({lon: -3.3, lat: 37.0});
clicked({lon: -3.2, lat: 37.0});
out.busy = {said: said(), held: held.length};
held.forEach(function (f) { f(); });
out.answered = said();
held = null;
clicked({lon: -3.3, lat: 37.0});
out.again = said();
// off and on while it computes: the next click queries, and the answer of the one before is left out
held = [];
clicked({lon: -3.1, lat: 37.0});
query.opts.onClick();
query.opts.onClick();
var late = held;
held = null;
answer = [{value: 0.7}];
clicked({lon: -3.0, lat: 37.0});
answer = [{value: 0.5}];
late.forEach(function (f) { f(); });
out.offOn = said();
// off: the click is that of the regions again, and the values go
query.opts.onClick();
out.off = {label: query.opts.label, said: said()};
"""


def test_query_pixel_gives_the_values_and_the_series():
	from test_themes import _build
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
	        'answer': ANSWER, 'hint': HINT}
	out = _node(_panel() + HELPERS + STEPS + '\nconsole.log(JSON.stringify(out));', data)
	assert out['label'] == 'Query pixel: on (click on the map)'
	assert out['values'] == ['Pixel at -3.51235, 37.1', 'NDVI median: 0.4321', 'Trend: slope 0.01 · p_value no data',
	                         'Values at the scale of the map view, 30 m (as the Inspector of the Code Editor): zoom in '
	                         'for the pixel of the data.'], out['values']
	assert out['scales'] == [30, 30] and out['regionLayers'] == 0  # a click with the query on is not a region
	assert out['outlineMarked']  # the outline of the region is an image, left out
	assert out['series']['said'][0] == 'Pixel at -3.5, 37.1' and out['series']['charts'] == 1, out['series']
	said = out['series']['said']
	assert said[1].startswith('Its time series, the one computed (NDVI') and ', 20' in said[1], said
	assert said[2].startswith('Computed on pixels of'), said
	assert out['newRegion'] == ['Pixel at -3.5, 37.1', 'No layer of a result on the map.'], out['newRegion']
	busy = 'The pixel before is still being computed: wait to click on another one.'
	assert out['busy'] == {'said': ['Pixel at -3.4, 37', 'Computing…', busy], 'held': 1}, out['busy']
	assert out['answered'][:2] == ['Pixel at -3.4, 37', 'NDVI median: 0.5'] and busy not in out['answered'], out
	assert out['again'][:2] == ['Pixel at -3.3, 37', 'NDVI median: 0.5'], out['again']
	assert out['offOn'][:2] == ['Pixel at -3, 37', 'NDVI median: 0.7'] and busy not in out['offOn'], out['offOn']
	assert out['off'] == {'label': 'Query pixel', 'said': []}


def test_query_pixel_in_both_languages():
	from test_themes import _ui_texts
	ui = open(__file__.replace('tests/test_query_pixel_gee.py', 'gee/ui.js'), encoding='utf-8').read()
	en, es = _ui_texts(ui, 'en'), _ui_texts(ui, 'es')
	for k in ('query', 'queryOn', 'queryBusy', 'queryPoint', 'queryNone', 'queryNoData', 'queryScale', 'querySeries',
	          'querySeriesWait'):
		assert en[k] and es[k] and en[k] != es[k], k
