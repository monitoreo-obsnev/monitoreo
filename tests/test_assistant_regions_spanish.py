"""How a result is computed and the chart of its trend in Spanish, and the list of the regions of a map, in the assistant
(issue 591)."""

import asyncio
import json
import os
import re
import shutil
import subprocess

import pytest

from monitoreo import assistant, charts, landcover, report, report_es, services, trends

PAGE = open(os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html'), encoding='utf-8').read()
BOXES = {'boxes': {'Santoña': [-3.52, 43.38, -3.4, 43.48], 'Urdaibai': [-2.73, 43.3, -2.6, 43.42]}}
WAVI = {'variable': 'WAVI', 'sensor': 'Sentinel-2', 'start': '2017-07-01', 'end': '2026-09-30', 'season': ['07-01', '09-30'],
        'region': BOXES, 'where': [{'landcover': 'CORINE', 'year': 2018, 'classes': ['wetland']}]}
EXTENTS = [{'name': k, 'bounds': v} for k, v in BOXES['boxes'].items()]


def _trend(**args):
	yearly = [{'region': name, 'part': 0, 'year': 2017 + y, 'value': 0.4 + slope * y + 0.01 * (y % 3), 'coverage': 1.0}
	          for name, slope in (('Santoña', 0.002), ('Urdaibai', -0.004)) for y in range(10)]
	return {'id': 1, 'tool': 'trend_table', 'title': 'Trend', 'title_es': 'Tendencia del WAVI', 'image': 'data:image/png;base64,EN',
	        'args': {**WAVI, **args}, 'result': {'ylabel': 'WAVI', 'trends': trends.trend_rows(yearly, 'annual'), 'yearly': yearly,
	                                             'season': WAVI['season'], 'data_source': 'COPERNICUS/S2_SR_HARMONIZED'}}


@pytest.fixture
def words(monkeypatch):
	"""The texts of the charts drawn."""
	from matplotlib.text import Text
	out, png = [], charts._png

	def keep(fig, path=None):
		made = png(fig, path)  # the numbers of the axes are written when it is drawn
		out.append([t.get_text() for t in fig.findobj(Text) if t.get_text()])
		return made
	monkeypatch.setattr(charts, '_png', keep)
	return out


# The names of the land covers ----------------------------------------------------------------------------------------

@pytest.mark.parametrize('cover', landcover.classes(), ids=lambda c: c['key'])
def test_every_land_cover_has_its_spanish_in_the_conditions(cover):
	"""«solo donde la cubierta del suelo es wetlands» (daily check of 2027-01-01)."""
	for condition in ({'classes': [cover['key']]}, {'exclude': [cover['key']]}):
		text = 'only where ' + report.where_text({'landcover': 'WorldCover', 'year': 2021, **condition})
		assert cover['en'].lower() in text
		es = report_es.fact('Pixels of the region', text)[1]
		assert cover['es'].lower() in es and not re.search(rf"\b{re.escape(cover['en'].lower())}\b", es), es
		assert es.startswith('solo donde la cubierta del suelo ')


def test_every_land_cover_of_the_zones_has_its_spanish():
	for cover in landcover.classes():
		args = {**WAVI, 'zones': {'landcover': 'CORINE', 'year': 2018, 'classes': [cover['key'], 'trees']}}
		text = dict(report.item_facts('trend_table', args, {}))['Zones']
		assert text.endswith(f" (only {cover['en'].lower()}, trees)")
		assert report_es.fact('Zones', text)[1].endswith(f" (solo {cover['es'].lower()}, árboles)")


def test_the_data_of_several_collections_in_spanish():
	text = 'LANDSAT/LT05/C02/T1_L2, LANDSAT/LC08/C02/T1_L2 and LANDSAT/LC09/C02/T1_L2 (USGS Landsat 5, 8 and 9)'
	assert report_es.fact('Data source', text)[1] == text.replace('L2 and L', 'L2 y L')


# How it is computed --------------------------------------------------------------------------------------------------

def test_the_card_has_how_it_is_computed_in_both_languages():
	a = assistant.Assistant({**assistant.DEFAULTS})
	item = _trend()
	a.results = [item]
	card = a.card(item)
	assert len(card['facts']) == len(card['facts_es'])
	both = {k: (v, es) for (k, v), es in zip(card['facts'], card['facts_es'])}
	assert both['Pixels of the region'] == ('only where the land cover is wetlands (CORINE Land Cover 2018)',
	                                        'solo donde la cubierta del suelo es humedales (CORINE Land Cover 2018)')
	assert both['Method'][1].startswith('Para cada parte del año')
	# as the report
	assert card['facts_es'] == [report_es.fact(k, v, item['args'], item['result'])[1] for k, v in card['facts']]


def test_a_fact_that_cannot_be_translated_stays_in_english(monkeypatch):
	monkeypatch.setattr(report_es, 'fact', lambda *a, **k: 1 / 0)
	found = assistant._both_facts('trend_table', WAVI, None, {})
	assert found['facts'] and found['facts_es'] == [v for _, v in found['facts']]


def test_the_notice_of_what_is_computing_has_them_too():
	a = assistant.Assistant({**assistant.DEFAULTS})

	async def call(name, args):
		return 'ValueError: stop', [], []
	a.call, a.not_ready = call, lambda: None

	async def run():
		return [e async for e in a.run_tool({'name': 'region_stats', 'arguments': {**WAVI, 'metric': 'median'}})]
	event = next(e for e in asyncio.run(run()) if e['type'] == 'running')
	assert len(event['facts']) == len(event['facts_es']) and 'mediana' in event['facts_es']


# The chart of the trend ----------------------------------------------------------------------------------------------

ENGLISH = r'\b(year|changes|about|Data|data on|July|days)\b'


def test_the_chart_of_a_trend_has_its_spanish(words):
	item = _trend()
	assert report_es.trends_chart(item['result'], item['args'], item['title_es'])[:4] == b'\x89PNG'
	text = ' | '.join(words[0])
	assert 'Datos: COPERNICUS/S2' in text and 'Tendencia del WAVI' in text and 'Santoña' in text and '| año |' in text
	assert not re.search(ENGLISH, text) and not re.search(r'\d\.\d', text) and re.search(r'0,4', text), text


def test_the_slope_and_the_change_of_a_single_region(words):
	item = _trend(region={'bbox': EXTENTS[0]['bounds']})
	result = item['result']
	result['trends'] = [dict(t, change_year=2021, slope_until=0.01, slope_since=0.0, value_until=0.4, value_since=0.4)
	                    for t in result['trends'] if t['region'] == 'Santoña']
	result['yearly'] = [dict(r, coverage=0.3) for r in result['yearly'] if r['region'] == 'Santoña']
	report_es.trends_chart(result, item['args'], 'T')
	text = ' | '.join(words[0])
	assert re.search(r'año  \+0,00\d+/año, p=0,\d+; cambia hacia 2021', text) and 'datos en parte de la región' in text
	charts.trends_png(result['yearly'], result['trends'], source='S2')  # in English as it was
	text = ' | '.join(words[1])
	assert re.search(r'year  \+0\.00\d+/year, p=0\.\d+; changes about 2021', text) and 'Data: S2' in text
	assert not re.search(r'\d,\d', text)


def test_the_months_the_zones_and_the_unit(words):
	item = _trend()
	result = item['result']
	for rows in (result['yearly'], result['trends']):
		for r in rows:
			r.update(feature=r['region'], zone=1, zone_label='Trees', region=f"{r['region']}: Trees", part=7)
	for t in result['trends']:
		t['label'] = 'July'
	result['ylabel'] = 'Snow Cover Days (SCD) [days]'
	report_es.trends_chart(result, {**item['args'], 'variable': 'SCD', 'sensor': 'Modis'}, 'T')
	text = ' | '.join(words[0])
	assert 'Santoña: Árboles' in text and 'julio' in text and '[días]' in text and not re.search(ENGLISH, text), text


def test_without_the_values_of_each_year_there_is_no_chart():
	item = _trend()
	assert report_es.trends_chart({**item['result'], 'yearly': None}, item['args'], 'T') is None
	assert report_es.trends_chart({**item['result'], 'trends': []}, item['args'], 'T') is None


def test_the_report_has_the_chart_of_its_language():
	item = _trend()
	item['image_es'] = assistant.chart_es(item)
	assert item['image_es'].startswith('data:image/png;base64,iVBOR')
	assert item['image_es'] in report.html_report([item], 'T', lang='es')
	assert item['image_es'] not in report.html_report([item], 'T', lang='en')


def test_only_the_assistant_gets_the_values_of_each_year(monkeypatch):
	from monitoreo import mcp_server
	item = _trend()
	full = {'rows': item['result']['trends'], **{k: item['result'][k] for k in ('yearly', 'season')}, 'unit': '', 'chart': None}
	monkeypatch.setattr(services, 'trend_table', lambda *a, **k: full)
	monkeypatch.setattr(mcp_server, '_ready', lambda: None)
	for app, there in (('assistant', True), ('mcp', False)):
		monkeypatch.setattr(services, '_app', app)
		answer = mcp_server.trend_table(WAVI['region'], 'WAVI', 'Sentinel-2', start='2017-07-01', end='2026-09-30')
		assert ('yearly' in json.loads(answer[0] if isinstance(answer, list) else answer)) is there


# The regions of a map ------------------------------------------------------------------------------------------------

class _Regions:
	"""An ee.FeatureCollection with the NAMES and the boxes of each feature."""
	def __init__(self, features):
		self.features = features

	def toList(self, n):
		return _Regions(self.features[:n])

	def map(self, f):
		return self.features

	def geometry(self, *a):
		return self
	bounds = coordinates = geometry


def _extent(monkeypatch, features, app='assistant', fails=False):
	ring = lambda w, s, e, n: [[[w, s], [e, s], [e, n], [w, n], [w, s]]]  # noqa: E731
	boxes = [b for _, b in features]
	whole = [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]

	class ee:
		class EEException(Exception):
			pass

		class Dictionary:
			def __init__(self, d):
				self.each = d['each']

			def getInfo(self):
				if fails:
					raise ee.EEException('too complex')
				return {'all': ring(*whole), 'each': [[k, ring(*b)] for k, b in self.each]}
	monkeypatch.setattr(services, 'ee', ee)
	monkeypatch.setattr(services, '_app', app)
	monkeypatch.setattr(services, '_bounds', lambda regions: whole)
	return services._extent(_Regions(features)), whole


def test_a_map_gives_the_bounds_of_each_region(monkeypatch):
	two = [(r['name'], r['bounds']) for r in EXTENTS]
	assert _extent(monkeypatch, two) == ({'bounds': [-3.52, 43.3, -2.6, 43.48], 'extents': EXTENTS},) + ([-3.52, 43.3, -2.6, 43.48],)
	found, whole = _extent(monkeypatch, [*two, ('Santoña', [-3.6, 43.4, -3.5, 43.5])])  # two polygons of the same name
	assert found['extents'][0] == {'name': 'Santoña', 'bounds': [-3.6, 43.38, -3.4, 43.5]} and len(found['extents']) == 2
	many = [(str(i), EXTENTS[0]['bounds']) for i in range(services.MAX_EXTENTS + 1)]
	for features, app, fails in ((two[:1], 'assistant', False), (many, 'assistant', False), (two, 'mcp', False), (two, 'assistant', True)):
		found, whole = _extent(monkeypatch, features, app, fails)
		assert found == {'bounds': whole}


def test_the_card_of_a_map_has_its_regions():
	a = assistant.Assistant({**assistant.DEFAULTS})
	result = {'url': 'u', 'bounds': [-3.52, 43.3, -2.6, 43.48], 'min': 0, 'max': 1, 'palette': ['ffffff'], 'unit': ''}
	m = {'tool': 'map_layer', 'args': WAVI, 'title': 'T', 'result': {**result, 'extents': EXTENTS}}
	assert a.map_card(m)['map']['regions'] == EXTENTS
	assert 'regions' not in a.map_card({**m, 'result': result})['map']
	assert 'extents' not in assistant.told_values('recovery_map', m['result'], 5000)  # the model does not need them


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_map_opens_on_the_first_region_of_those_far_apart():
	code = PAGE[PAGE.index('const APART'):PAGE.index("$('goto').onchange")]
	near = [{'name': 'A', 'bounds': [-3.5, 43.3, -3.4, 43.4]}, {'name': 'B', 'bounds': [-3.4, 43.3, -3.3, 43.4]}]
	maps = {'1': {'bounds': [-3.52, 43.3, -2.6, 43.48], 'regions': EXTENTS}, '2': {'bounds': [-3.5, 43.3, -3.3, 43.4], 'regions': near},
	        '3': {'bounds': [0, 0, 1, 1]}}
	code = '''
const nodes = {golabel: {}, goto: {dataset: {}, replaceChildren(...o) { this.options = o; this.value = ''; }}};
const $ = id => nodes[id], el = (tag, attrs) => attrs, both = (en, es) => ({text: en});
let shown = null, current = null;
let width = 800;
const leaflet = {fitBounds: b => { shown = b; }, invalidateSize() {}, getSize: () => ({x: width})};
''' + f'const maps = Object.fromEntries(Object.entries({json.dumps(maps)}).map(([k, v]) => [k, {{map: v}}]));\n' + code + '''
const open = id => { current = {id}; regionList(maps[id].map); goTo(); return [$('golabel').hidden, $('goto').value, shown[0][1]]; };
const out = [open('1')];
$('goto').value = '1'; goTo(); out.push(shown[0][1]);
out.push(open('1'));                      // another map of the same regions stays where the user is
$('goto').value = 'all'; out.push(open('1'), open('2'), open('3'), $('goto').options.length);
width = 0; open('1'); out.push(unfitted); width = 800; goTo(); out.push(unfitted);  // the panel of the map hidden, in a phone
console.log(JSON.stringify(out));'''
	run = subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	assert json.loads(run.stdout) == [[False, '0', -3.52], -2.73, [False, '1', -2.73], [False, 'all', -3.52], [False, 'all', -3.5],
	                                  [True, 'all', 0], 1, True, False]
	assert 'if (unfitted && current) goTo();' in PAGE
	assert "L.map('map', {zoomControl: true, maxZoom: 20})" in PAGE  # without it, Leaflet ignores the fit after a hidden map


# In Earth Engine -----------------------------------------------------------------------------------------------------

@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_bounds_of_two_distant_boxes(monkeypatch):
	from monitoreo import areas
	services.init()
	monkeypatch.setattr(services, '_app', 'assistant')
	found = services._extent(areas.region(BOXES))
	assert found['bounds'] == pytest.approx([-3.52, 43.3, -2.6, 43.48], abs=1e-3)
	assert {r['name']: pytest.approx(r['bounds'], abs=1e-3) for r in found['extents']} == BOXES['boxes']
