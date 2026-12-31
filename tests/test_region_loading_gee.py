"""The Earth Engine app does not compute while the region chosen is loading (gee/ui.js in Node, with the ui and ee of
tests/test_themes.py; nothing computes in Earth Engine). The outline of a protected area can take over 16 seconds, and
until it came the panel still had the region before: a computation started meanwhile was of that one."""

import shutil

import pytest

from test_parameters_gee import HELPERS, ANSWER, ASSETS, HINT, _node, _panel

pytestmark = pytest.mark.skipif(not shutil.which('node'), reason='no Node')

STEPS = r"""
function outlineOf(name) {
	return {features: [{geometry: {type: 'Polygon', coordinates: [[[-3.5, 37], [-3, 37], [-3, 37.2], [-3.5, 37]]]},
		properties: {name: name}}]};
}
var INFO = {info: {area: 8.6e8, centroid: [-3.2, 37.1], total: 8.6e8, boundsArea: 9e8}, n: 1};
function release(k, a, error) { held.splice(k, 1)[0](a, error); }
function releaseAll(a) { while (held.length) release(0, a); }
function region() { return texts(controls).filter(function (s) { return /^(Region: |Loading the region)/.test(s); }); }
function applyPark(id) {
	return apply({analysis: 'map_layer', parameters: {region: {wdpa_id: id}, variable: 'NDVI', sensor: 'Modis',
		start: '2020-01-01', end: '2020-12-31'}});
}
function press(label) {  // what a button gives: the layers added, what the results say, what is asked to Earth Engine
	var n = layers.length, h = held.length;
	button(label).opts.onClick();
	return {layers: layers.length - n, asked: held.length - h, says: texts(results).join(' ')};
}
// a first region, loaded
answer = Object.assign(outlineOf('Doñana'), INFO);
applyPark(389012);
out.first = region();
// another one that takes long
holding = true;
applyPark(389011);
out.loading = region();
out.map = press('Add to the map');
out.series = press('Compute the time series');
out.areas = press('Compute the areas');
out.trend = press('Trend map');
out.control = press('Use this region as the control');
out.shown = (function () { var s = show('map_layer'); return {region: s.json.parameters.region || null, report: s.report}; })();
// another kind of region chosen meanwhile: it goes on loading, and says so
selectWith('wdpa').opts.onChange('admin');
out.otherMode = {region: region(), map: press('Add to the map')};
selectWith('wdpa').opts.onChange('wdpa');
// its outline came, not its area yet: this is not «Choose a region first»
release(0, outlineOf('Sierra Nevada'));
out.outline = {region: region(), map: press('Add to the map')};
releaseAll(INFO);
out.loaded = region();
out.shownLoaded = JSON.parse(box().opts.value).parameters.region;
holding = false;
answer = {value_lo: 0.1, value_hi: 0.8};
out.afterwards = press('Add to the map');
// two in a row: the last chosen counts, whichever comes last
holding = true;
applyPark(1);
applyPark(2);
release(1, outlineOf('Second'));
release(0, outlineOf('First'));
releaseAll(INFO);
out.last = region();
// an error: said, and the region before computes again
applyPark(3);
release(0, null, 'Computation timed out.');
holding = false;
out.failed = {region: region(), says: texts(results).join(' ')};
out.afterFailure = press('Add to the map');
// a click on the map: the ecoregion, and nothing at a point of the sea
selectWith('wdpa').opts.onChange('ecoregion');
holding = true;
clicked({lon: -3.3, lat: 37.1});
out.click = {region: region(), map: press('Add to the map')};
release(0, []);
holding = false;
out.nothing = {said: texts(results).join(' '), region: region(), map: press('Add to the map')};
// the area of a region that fails: no wait without end
holding = true;
clicked({lon: -3.3, lat: 37.1});
release(0, ['Iberian conifer forests']);
release(0, null, 'Too complex');
held = [];
holding = false;
out.areaFailed = press('Add to the map');
// the parameters shown while loading: a failure gives those of the region before again, a JSON pasted stays
answer = Object.assign(outlineOf('Doñana'), INFO);
applyPark(389012);
holding = true;
applyPark(4);
show('map_layer');
release(0, null, 'timed out');
out.shownFailed = {box: JSON.parse(box().opts.value).parameters.region, report: report()};
applyPark(4);
show('map_layer');
box().opts.onChange('{"pasted": 1}');
release(0, outlineOf('Fourth'));
releaseAll(INFO);
out.pasted = box().opts.value;
// a computation that is running when the region changes: stopped, and it says so; its late answers are left out
button('Compute the time series').opts.onClick();
var running = held.splice(0);
applyPark(5);
button('Add to the map').opts.onClick();  // it only says to wait
release(0, outlineOf('Fifth'));
out.stopped = texts(results).join(' ');
running.forEach(function (f) { f({features: []}); });
out.late = texts(results).join(' ');
releaseAll(INFO);
// a result keeps its region: its GeoTIFF after another one is chosen
holding = false;
answer = {value_lo: 0.1, value_hi: 0.8};
button('Add to the map').opts.onClick();
var download = find(results, 'Button', function (w) { return w.opts.label === 'Download GeoTIFF'; })[0];
var files0 = files.length;
holding = true;
applyPark(6);
release(0, outlineOf('Sixth'));
download.opts.onClick();
out.downloaded = files.length - files0;
// the list of areas: the area chosen while it loads and while it is the region; none with another region or a failure
function list() { return find(controls, 'Select', function (w) { return w.opts.placeholder === 'Choose the area'; })[0]; }
function value() { return list().opts.value; }
releaseAll(INFO);
holding = false;
answer = {features: [{properties: {SITE_ID: 389011, NAME: 'Sierra Nevada', DESIG_ENG: 'National Park',
	DESIG: 'Parque Nacional', ISO3: 'ESP', REP_AREA: 859}}]};
button('Search').opts.onClick();
out.list = [value()];
holding = true;
list().opts.onChange(389011);
out.list.push(value());
release(0, null, 'timed out');
out.list.push(value());
list().opts.onChange(389011);
release(0, outlineOf('Sierra Nevada'));
releaseAll(INFO);
out.list.push(value());
selectWith('wdpa').opts.onChange('ecoregion');
clicked({lon: -3.3, lat: 37.1});
release(0, ['Iberian conifer forests']);
releaseAll(INFO);
selectWith('ecoregion').opts.onChange('wdpa');
out.list.push(value());
"""


def _run():
	panel = _panel()
	now = 'args[0](a, undefined);'
	assert panel.count(now) == 1
	panel = 'var holding = false, held = [];\n' + panel.replace(now, 'if (holding) held.push(args[0]);\n\t\t\telse ' + now)
	from monitoreo import catalog
	from test_themes import _build
	return _node(panel + HELPERS + STEPS + '\nconsole.log(JSON.stringify(out));', {
		'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': ASSETS,
		'answer': ANSWER, 'hint': HINT})


WAIT = 'The region chosen is still loading, and nothing was computed.'


@pytest.fixture(scope='module')
def out():
	return _run()


def test_nothing_is_computed_while_the_region_loads(out):
	assert out['first'] == ['Region: Doñana · 860 km²']
	assert out['loading'] == ['Loading the region…', 'Region: Doñana · 860 km²']
	for button in ('map', 'series', 'areas', 'trend', 'control'):
		assert out[button]['layers'] == 0 and out[button]['asked'] == 0, button
		assert WAIT in out[button]['says'], button
	assert out['shown']['region'] is None and 'Loading the region…' in out['shown']['report']
	assert out['otherMode']['region'][0] == 'Loading the region…' and WAIT in out['otherMode']['map']['says']
	assert out['outline']['region'][-1] == 'Region: Sierra Nevada'
	assert out['outline']['map']['layers'] == 0 and WAIT in out['outline']['map']['says']


def test_it_computes_once_the_region_came(out):
	assert out['loaded'] == ['Region: Sierra Nevada · 860 km²']
	assert out['shownLoaded'] == {'wdpa_id': 389011}
	assert out['afterwards']['layers'] == 1 and WAIT not in out['afterwards']['says']


def test_the_last_region_chosen_counts_and_an_error_does_not_block(out):
	assert out['last'] == ['Region: Second · 860 km²']
	assert out['failed']['region'] == ['Region: Second · 860 km²'] and 'timed out' in out['failed']['says']
	assert out['afterFailure']['layers'] == 1
	assert out['click']['region'][0] == 'Loading the region…' and WAIT in out['click']['map']['says']
	assert 'Nothing of this kind at that point' in out['nothing']['said'] and WAIT not in out['nothing']['said']
	assert out['nothing']['region'] == ['Region: Second · 860 km²'] and out['nothing']['map']['layers'] == 1
	assert out['areaFailed']['layers'] == 0 and 'Choose a region first' in out['areaFailed']['says']


def test_the_parameters_shown_while_a_region_loads(out):
	assert out['shownFailed']['box'] == {'wdpa_id': 389012} and 'Loading the region…' not in out['shownFailed']['report']
	assert out['pasted'] == '{"pasted": 1}'


def test_a_region_that_changes_during_a_computation(out):
	assert 'that computation was stopped' in out['stopped'] and out['late'] == out['stopped']
	assert out['downloaded'] == 1


def test_the_list_of_areas_shows_only_the_region_of_the_panel(out):
	"""An area that the list still showed chosen, with another region in the panel, could not be chosen again."""
	assert out['list'] == [None, 389011, None, 389011, None]
