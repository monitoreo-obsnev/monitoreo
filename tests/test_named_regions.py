"""Rectangles with their names and the assistant that compares two of them (issue 476), without Earth Engine: several boxes
in one region and the name of a box or a point, their coordinates in the README, the figures of a comparison of periods
under the answer, the notice of two areas with pixels of another size, the recovery table in Spanish and the Markdown
tables of the answers in the page (tests/test_ee.py computes two boxes in Earth Engine)."""

import asyncio
import json
import os
import re
import shutil
import subprocess

import pytest

from monitoreo import areas, assistant, report, report_es, services, warnings_es

CASA, COCA = [-3.77, 40.405, -3.72, 40.435], [-4.55, 41.2, -4.5, 41.24]
BOXES = {'boxes': {'Casa de Campo': CASA, 'Coca': COCA}}
UI = os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html')
WWW = os.path.join(os.path.dirname(__file__), '..', 'campo', 'app', 'src', 'main', 'assets', 'www')
needs_node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')


# The regions -------------------------------------------------------------------------------------------------------

def test_the_boxes_and_the_names_of_a_region():
	assert areas.check(BOXES) == 'boxes' and areas.check({'bbox': CASA, 'name': 'Casa de Campo'}) == 'bbox'
	assert areas.named_boxes({' Coca ': COCA, 7: CASA}) == {'Coca': COCA, '7': CASA}
	assert areas.given_names(BOXES) == ['Casa de Campo', 'Coca']
	assert areas.given_names({'point': [1, 2], 'name': 'plot'}) == ['plot']
	assert areas.given_names({'bbox': CASA}) == areas.given_names({'wdpa_id': 1}) == []
	assert areas.name_of({'bbox': CASA}, 'bbox') == 'bbox' and areas.name_of({'name': ' Coca '}, 'bbox') == 'Coca'


@pytest.mark.parametrize('region, words', [
	({'boxes': [CASA, COCA]}, 'by their names'), ({'boxes': {}}, 'by their names'),
	({'boxes': {'Coca': [1, 2, 3]}}, "the box 'Coca'"), ({'boxes': {' ': COCA}}, 'a name of its own'),
	({'boxes': {'Coca': COCA, 'Coca ': CASA}}, 'a name of its own'),
	({'bbox': CASA, 'name': ' '}, 'name is the name of the bbox'), ({'point': [1, 2], 'name': ['x']}, 'of the point')])
def test_the_errors_of_the_boxes_come_before_earth_engine(region, words):
	with pytest.raises(ValueError, match=words):
		areas.check(region)


def test_the_features_have_the_names(monkeypatch):
	class Geometry:
		Rectangle = staticmethod(lambda box, *more: ('box', box))
		Point = staticmethod(lambda p, *more: ('point', p))
	fake = type('ee', (), {'Geometry': Geometry, 'Feature': staticmethod(lambda g, p: (g, p['name'])),
	                       'FeatureCollection': staticmethod(list)})
	monkeypatch.setattr(areas, 'ee', fake)
	assert areas.region(BOXES) == [(('box', CASA), 'Casa de Campo'), (('box', COCA), 'Coca')]
	assert areas.region({'bbox': CASA}) == [(('box', CASA), 'bbox')]
	assert areas.region({'bbox': CASA, 'name': 'Casa de Campo'}) == [(('box', CASA), 'Casa de Campo')]
	assert areas.region({'point': [1, 2], 'name': 'plot'}) == [(('point', [1, 2]), 'plot')]


def test_the_coordinates_are_not_rounded_to_500_m():
	"""40.405 was written 40.41 (four figures): five decimals, about 1 m."""
	assert report.region_text({'bbox': CASA}) == 'Rectangle of longitude -3.77 to -3.72 and latitude 40.405 to 40.435'
	assert report.region_text({'bbox': [-103.123456, 0, 0.00001, 4]}) == \
		'Rectangle of longitude -103.12346 to 0.00001 and latitude 0 to 4'
	assert report.region_text(BOXES) == ('Casa de Campo: rectangle of longitude -3.77 to -3.72 and latitude 40.405 to 40.435; '
	                                     'Coca: rectangle of longitude -4.55 to -4.5 and latitude 41.2 to 41.24')
	assert report_es.region_text_es(report.region_text(BOXES)) == ('Casa de Campo: rectángulo de longitud -3.77 a -3.72 y latitud 40.405 a 40.435; '
	                                                              'Coca: rectángulo de longitud -4.55 a -4.5 y latitud 41.2 a 41.24')


# The assistant -----------------------------------------------------------------------------------------------------

ARGS = {'region': BOXES, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2018-06-01', 'end': '2020-09-15',
        'other_start': '2021-06-01', 'other_end': '2025-09-15'}


def row(region='Casa de Campo', a=0.46, b=0.383, **more):
	return {'region': region, 'part': None, 'label': 'Year', 'reference': a, 'other': b, 'difference': b - a,
	        'n_reference': 3, 'n_other': 5, **more}


def compared(*rows, unit='', **more):
	return {'tool': 'compare_series', 'args': ARGS, 'result': {'unit': unit, 'comparison': list(rows), **more}}


def test_the_key_figures_of_a_comparison():
	assert assistant.key_figures(compared(row())) == \
		'0.460 (2018-2020, 3 years) to 0.383 (2021-2025, 5 years), difference -0.077 (-16.7 %).'
	assert assistant.key_figures(compared(row()), 'es') == \
		'0,460 (2018-2020, 3 años) a 0,383 (2021-2025, 5 años), diferencia -0,077 (-16,7 %).'
	two = assistant.key_figures(compared(row(), row('Coca', 0.4, 0.44)))
	assert two.startswith('Casa de Campo: 0.460') and '; Coca: 0.400' in two and '+0.040 (+10.0 %)' in two
	# the same decimals in both, though the second changes less
	assert 'Casa de Campo: 0.4600' in assistant.key_figures(compared(row(), row('Coca', 0.4044, 0.4119)))
	many = assistant.key_figures(compared(*(row(f'r{i}', 0.5, 0.5 + (i - 1) / 10) for i in range(6))))
	assert many.startswith('Lower in 1 and higher in 4 of 6 regions; largest decrease, r0:') and 'largest increase, r5:' in many


def test_the_percentage_only_with_a_true_zero():
	for item in (compared(row(a=10, b=12), unit='°C'), compared(row(a=10, b=12), unit='degC'),
	             compared(row(a=10, b=12), unit='Celsius'), compared(row(a=-0.2, b=0.1)), compared(row(a=0, b=0.1))):
		text = assistant.key_figures(item)
		assert 'difference' in text and '%' not in text, text
	assert '(+20.0 %)' in assistant.key_figures(compared(row(a=10, b=12), unit='mm'))
	assert '-0' not in assistant.key_figures(compared(row(a=0.5, b=0.5 - 1e-12))).split('difference')[1]


def test_no_figures_without_both_periods():
	for item in (compared(), compared(row(b=0.1, other=None)), compared(row(difference=float('nan'))),
	             {'tool': 'compare_series', 'args': ARGS, 'result': None}):
		assert assistant.key_figures(item) is None


class Series(assistant.Assistant):
	"""An assistant whose MCP server answers the comparison, or a series at the SCALE of its region."""
	async def call(self, name, args):
		if name == 'compare_series':
			return None, [json.dumps(compared(row())['result'])], []
		scale = args.get('scale') or (20 if args['region'].get('name') == 'Coca' else 10)
		return None, [json.dumps({'title': 'NDVI', 'unit': '', 'scale': scale, 'series': [], 'csv': None, 'chart': None})], []


PROPS = {**{k: {'type': 'string'} for k in ('variable', 'sensor', 'start', 'end', 'other_start', 'other_end', 'metric')},
         'region': {'type': 'object'}, 'scale': {'type': 'number'}}
TOOLS = [{'name': n, 'description': n, 'inputSchema': {'type': 'object', 'properties': PROPS}}
         for n in ('time_series', 'compare_series')]


@pytest.fixture
def ready(monkeypatch):
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)
	monkeypatch.setattr(assistant, '_log', lambda entry: None)
	a = Series({**assistant.DEFAULTS, 'project': 'p', 'provider': 'monitoreo'})
	a.tools = a.tools_big = assistant.model_tools(TOOLS, big=True)
	return a


def run(a, name, **args):
	async def go():
		return [e async for e in a.run_tool({'name': name, 'arguments': {k: v for k, v in args.items() if v is not None}})]
	return asyncio.run(go()), a.messages[-1]['content']


def test_the_figures_of_a_comparison_go_under_the_answer(ready):
	_, told = run(ready, 'compare_series', **ARGS)
	assert ready.figures and 'the page writes the key figures of this comparison' in told
	assert '-0.077' not in told  # the model never writes them


SERIES = {k: ARGS[k] for k in ('variable', 'sensor', 'start', 'end')}


def warned(a, name, box, **more):
	run(a, 'time_series', region={'bbox': box, 'name': name}, **{**SERIES, **more})
	return [w for w in a.results[-1]['result'].get('warnings') or [] if 'pixels of' in w]


def test_two_areas_with_pixels_of_another_size_say_so(ready):
	assert not warned(ready, 'Casa de Campo', CASA)
	(text,) = warned(ready, 'Coca', COCA)
	assert text.startswith('these values are of pixels of 20 m, and those of the same computation over Casa de Campo, of 10 m')
	assert 'pixels of 20 m' in ready.messages[-1]['content']  # the model gets it too
	es = warnings_es.spanish(text)
	assert es.startswith('estos valores son de píxeles de 20 m, y los del mismo cálculo en Casa de Campo, de 10 m'), es


def test_no_notice_with_the_same_pixel_or_another_computation(ready):
	assert not warned(ready, 'Casa de Campo', CASA)
	assert not warned(ready, 'Coca', COCA, scale=10)
	assert not warned(ready, 'Coca', COCA, start='2017-06-01')  # another period: not the same computation


@pytest.mark.parametrize('region', [{'boxes': [CASA, COCA]}, {'boxes': {'Coca': [1, 2, 3]}}, {'bbox': [1, 2, 3]}])
def test_the_model_corrects_a_region_badly_written(ready, region):
	events, told = run(ready, 'time_series', region=region, **SERIES)
	assert told.startswith('Error: ') and not ready.results and not events


def test_a_region_with_an_empty_key():
	assert report.region_text({'point': [1, 2], 'boxes': None}).startswith('Pixel at')


# The recovery table in Spanish --------------------------------------------------------------------------------------

def recovery():
	empty = dict.fromkeys(services.RECOVERY_COLUMNS, 0.1234)
	rows = [dict(empty, series=s, region=r, direction='decrease') for s, r in (
		('affected', 'affected'), ('control', 'control'), ('difference', 'affected - control'))]
	return report.item_table('recovery_metrics', {'rows': rows, 'affected': 'affected', 'control': 'control', 'unit': ''},
	                         {'region': {'bbox': CASA}, 'ring': True})


def test_the_recovery_table_has_no_english_words():
	table = recovery()
	es = report_es.table(table)
	assert [r[:2] for r in es[1]] == [['afectada', 'afectada'], ['control', 'control'], ['diferencia', 'afectada - control']]
	assert not {'affected', 'difference', 'decrease', 'affected - control'} & {v for r in es[1] for v in r}
	words = report_es.words(table)
	assert {k: v for d in words.values() for k, v in d.items()} == {
		'affected': 'afectada', 'affected - control': 'afectada - control', 'difference': 'diferencia', 'decrease': 'descenso',
		'0.1234': '0,1234'}


# The page (in node, with a document of its own: only the parts that these functions use) ----------------------------

DOM = r"""
class Node { constructor(tag) { this.tag = tag; this.attrs = {}; this.childNodes = []; this.style = {}; }
	append(...c) { this.childNodes.push(...c); } setAttribute(k, v) { this.attrs[k] = v; }
	set className(v) { this.attrs.class = v; } set textContent(v) { this.childNodes = [String(v)]; }
	set innerHTML(v) { throw new Error('innerHTML'); }
	scrollIntoView() {} addEventListener() {} querySelector() { return null; } querySelectorAll() { return []; } }
const out = new Node('main');
const document = {createElement: t => new Node(t), getElementById: () => out, querySelector: () => out};
const $ = () => out, scroll = () => {};
const plain = n => typeof n === 'string' ? n : [n.tag, n.attrs, ...n.childNodes.map(plain)];
const all = (n, tag) => typeof n === 'string' ? [] : [...(n.tag === tag ? [n] : []), ...n.childNodes.flatMap(c => all(c, tag))];
const text = n => typeof n === 'string' ? n : n.childNodes.map(text).join('');
"""


def _function(page, name):
	start = page.index(f'function {name}(')
	return page[start:page.index('\n}\n', start) + 3]


def _node(code, data):
	r = subprocess.run(['node', '-e', code], input=json.dumps(data), capture_output=True, text=True, timeout=60)
	assert r.returncode == 0, r.stderr
	return json.loads(r.stdout)


TABLE = ('Resultado:\n| Zona | NDVI |\n|:---|---:|\n| **Casa de Campo** | 0.46 |\n| <img src=x onerror=alert(1)> | a\\|b |\n'
         'Después\n\nA | B no es una tabla')


@needs_node
def test_the_page_shows_the_markdown_tables():
	page = open(UI, encoding='utf-8').read()
	code = DOM + ''.join(_function(page, f) for f in ('el', 'inline', 'tableCells', 'tableAt', 'message')) + r"""
	const [md, user] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
	const shown = role => { out.childNodes = []; message(role, md); return out; };
	const a = shown('assistant');
	const r = {tables: all(a, 'table').length, rows: all(a, 'tr').map(t => t.childNodes.map(text)), bold: all(a, 'b').map(text),
		align: all(a, 'td').slice(0, 2).map(t => t.attrs.style), img: all(a, 'img').length, p: all(a, 'p').map(text)};
	r.user = all(shown('user'), 'table').length;
	console.log(JSON.stringify(r));"""
	got = _node(code, [TABLE, ''])
	assert got['tables'] == 1 and got['user'] == 0 and got['img'] == 0
	assert got['rows'] == [['Zona', 'NDVI'], ['Casa de Campo', '0.46'], ['<img src=x onerror=alert(1)>', 'a|b']]
	assert got['bold'] == ['Casa de Campo'] and got['align'] == ['text-align: left', 'text-align: right']
	assert got['p'] == ['Resultado:', 'Después', 'A | B no es una tabla']


def test_the_model_may_write_a_table():
	"""Told «no tables», it answered that a table could not be shown."""
	assert 'no tables' not in assistant.BIG_RULES['style'] and 'Markdown table' in assistant.BIG_RULES['style']


@needs_node
def test_the_table_of_the_page_translates_the_words_of_monitoreo_only():
	page = open(UI, encoding='utf-8').read()
	labels, rows = recovery()
	code = DOM + 'const TITLES = new Map(), SHORT_ROWS = 10;\n' + _function(page, 'el') + _function(page, 'table') + r"""
	const cells = all(table(JSON.parse(require('fs').readFileSync(0, 'utf8'))), 'td');
	console.log(JSON.stringify([cells.filter(c => !c.attrs.translate).map(text), [...TITLES]]));"""
	free, titles = _node(code, {'labels': labels, 'rows': rows, 'more': 0, 'words_es': report_es.words((labels, rows))})
	assert set(free) == {'affected', 'difference', 'decrease', 'affected - control', '0.1234'}  # and the numbers
	assert dict(titles)['affected'] == 'afectada' and dict(titles)['decrease'] == 'descenso'


@needs_node
def test_the_chat_of_the_field_app_shows_them_too():
	js, app = (open(os.path.join(WWW, f), encoding='utf-8').read() for f in ('ai.js', 'app.js'))
	start = js.index('  function mdCells(')
	esc = re.search(r'  function esc\(.*?\n  }\n', app, re.S).group(0)
	md = js[start:js.index('\n  }\n', js.index('  function md(', start)) + 5]
	got = _node(esc + '\n' + md + "\nconsole.log(JSON.stringify(md(JSON.parse(require('fs').readFileSync(0, 'utf8')))));", TABLE)
	assert got.count('<table>') == 1 and got.count('<tr>') == 3 and '<img' not in got and '>a|b</td>' in got
	assert '<p>Resultado:</p>' in got and '<p>Después</p>' in got
