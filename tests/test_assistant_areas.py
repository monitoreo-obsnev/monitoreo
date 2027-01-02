"""The area by class in the AI assistant and its report (daily check of 31 Dec 2026, third run: the water of a reservoir):
its Spanish, the names of the files. Offline.

    python -m pytest tests/test_assistant_areas.py
"""

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))

from monitoreo import assistant, catalog, publish, report, report_es  # noqa: E402

UI = os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html')
BOX = {'bbox': [-4.2, 36.84, -4.12, 36.9]}
WATER = {'region': BOX, 'variable': 'NDWI', 'sensor': 'Sentinel-2', 'start': '2023-09-01', 'end': '2023-09-30', 'breaks': [0]}
RESULT = {'mode': 'breaks', 'unit': '', 'scale': 10, 'title': 'Area of each class of NDWI Sentinel-2', 'rows': [
	{'region': 'La Viñuela', 'class': 0, 'label': 'below 0', 'value_from': None, 'value_to': 0, 'ha': 9160.4, 'percent': 98.6,
	 'coverage': 1.0},
	{'region': 'La Viñuela', 'class': 1, 'label': '0 or more', 'value_from': 0, 'value_to': None, 'ha': 128.25, 'percent': 1.4,
	 'coverage': 1.0}]}
needs_node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')


# Spanish -----------------------------------------------------------------------------------------------------------

def test_the_season_of_a_month_is_its_name():
	assert publish.season_text(['09-01', '09-30']) == ' (September)'
	assert publish.season_text(['09-01', '09-30'], 'es') == ' (septiembre)'
	assert publish.season_text(['02-01', '02-28']) == ' (February)'
	assert publish.season_text(['09-01', '09-15'], 'es') == ' (1 de septiembre a 15 de septiembre)'
	assert publish.season_text(['06-01', '08-31']) == ' (June to August)'
	assert report_es.dates('2018-2026 (September)') == '2018-2026 (septiembre)'
	title = assistant.Assistant({**assistant.DEFAULTS}).titled_es('area_by_class', {**WATER, 'season': ['09-01', '09-30']})
	assert '(septiembre)' in title and 'septiembre a' not in title


@needs_node
def test_the_label_of_a_study_area_is_in_spanish():
	"""«1 polygon, 120.1 ha, names in the field region», in the page in Spanish (daily check of 2026-12-31)."""
	one = assistant.layer_text({'features': 1, 'area_ha': 120.1, 'name_field': 'region'})
	many = assistant.layer_text({'features': 12, 'area_ha': 12345.6})
	page = open(UI, encoding='utf-8').read()
	code = page[page.index('const ES = {'):page.index('const ATTRS =')] + """
	uiLang = 'es';
	console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0, 'utf8')).map(tr)));"""
	texts = [one, ' · ' + one, many, f' uploaded: {one} (EPSG:32628). You can ask for computations over it now, for example: '
	         '«Annual series of NDVI in the study area lava since 2018».']
	run = subprocess.run(['node', '-e', code], input=json.dumps(texts), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	label = '1 polígono, 120,1 ha, nombres en el campo region'
	assert json.loads(run.stdout) == [label, ' · ' + label, '12 polígonos, 12\u202f346 ha', f' subida: {label} (EPSG:32628). Ya '
	                                  'puedes pedir cálculos sobre ella, por ejemplo: «Serie anual del NDVI en la zona de estudio lava desde 2018».']


def test_the_discarded_pixels_have_no_english_words():
	"""«nubes, nieve (not the agua, which NDWI measures)»: for every variable of the catalog and each filter."""
	english = re.compile(r'\b(not|the|which|measures|of|or|and|with|land|has|no data|pixels|by|more|over|least|water|snow|clouds)\b')
	for e in catalog.variables():
		for quality in (None, {'water': True}, {'water': False}):
			_, text = report_es.fact('Discarded pixels', report._discarded(e, quality))
			assert not english.search(text), (e['ref'], quality, text)
	ndwi = report_es.fact('Discarded pixels', report._discarded(catalog.find('NDWI', 'Sentinel-2'), None))[1]
	assert ndwi.endswith('(sin quitar el agua, que es lo que mide el NDWI)')


def test_the_table_of_the_page_has_its_spanish():
	labels, rows = report.item_table('area_by_class', RESULT, WATER)
	words = {k: v for d in report_es.words((labels, rows)).values() for k, v in d.items()}
	assert words['below 0'] == 'menos de 0' and words['0 or more'] == '0 o más' and words['9,160'] == '9160'
	assert 'La Viñuela' not in words


@needs_node
def test_the_numbers_of_the_page_are_those_of_its_language():
	page = open(UI, encoding='utf-8').read()
	code = page[page.index('const ES = {'):page.index('const ATTRS =')] + """
	const texts = JSON.parse(require('fs').readFileSync(0, 'utf8')), out = {};
	for (const lang of ['en', 'es']) { uiLang = lang; out[lang] = texts.map(tr); }
	console.log(JSON.stringify(out));"""
	texts = ['9,160', '12,345', '0.1234', '-0.5 per year', '0.6 [kg/m²]', '2024', '3. NDVI 0.5', '0.3.173', 'See the 9,160 rows',
	         'Mar · 2,512,000 km² (MRGID 1905)', '1.5 GB', ' · value on this map: 0.53 m (p-value 0.012)',
	         " · Sen's slope on the map on the left: -1,234.5", ' · value on this map: 1.53 km²', '20240901 S2.tif', '555526223', '1.5 GB of 3']
	run = subprocess.run(['node', '-e', code], input=json.dumps(texts), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['en'] == texts
	assert out['es'] == ['9160', '12\u202f345', '0,1234', '-0,5 por año', '0,6 [kg/m²]', '2024', '3. NDVI 0.5', '0.3.173',
	                     'Ver las 9160 filas', 'Mar · 2\u202f512\u202f000 km² (MRGID 1905)', '1,5 GB',
	                     ' · valor en este mapa: 0,53 m (valor p 0,012)', ' · pendiente de Sen en el mapa de la izquierda: -1234,5',
	                     ' · valor en este mapa: 1,53 km²', '20240901 S2.tif', '555526223', '1,5 GB of 3']


# The report ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize('lang', ['en', 'es'])
def test_the_report_does_not_tell_the_folder_of_the_user(monkeypatch, lang):
	home = os.path.join(os.sep, 'Users', 'someone')
	monkeypatch.setenv('HOME', home)
	monkeypatch.setenv('USERPROFILE', home)
	csv = os.path.join(home, 'MonitorEO', 'areas_ndwi.csv')
	for args in (WATER, {**WATER, 'region': {'file': os.path.join(home, 'capas', 'embalse.gpkg')}}):
		text = report.html_report([{'tool': 'area_by_class', 'args': args, 'result': {**RESULT, 'csv': csv}}], 'Water', lang=lang)
		assert 'someone' not in text and '>Files: areas_ndwi.csv<'.replace('Files', 'Archivos' if lang == 'es' else 'Files') in text
	assert '~/capas/embalse.gpkg' in text  # the call that reproduces it still finds the layer
	windows = [{'tool': 'area_by_class', 'args': WATER, 'result': {**RESULT, 'csv': 'C:\\Users\\someone\\MonitorEO\\a.csv'}}]
	assert 'someone' not in report.html_report(windows, 'Water', lang=lang)


# Every year in one result -------------------------------------------------------------------------------------------

def _at(year, ha):
	return {'date': f'{year}-09-01', 'name': str(year), 'ha': ha, 'coverage': 1.0, 'no_data_ha': 0.0}


def _change(a, b, unsure=False):
	return {'ha': b - a, 'percent': 100 * (b - a) / a if a else None, 'unsure': unsure}


HA = {2018: 270.0, 2019: 250.5, 2020: None, 2023: 128.3, 2024: 181.2, 2026: 337.0}
YEARLY = {**WATER, 'start': '2018-09-01', 'end': '2026-09-30', 'season': ['09-01', '09-30'], 'step': 'annual'}


def by_years(low=2023, last=2026, **more):
	rows = [{'region': 'La Viñuela', 'date': f'{y}-09-01', 'class': c, 'label': label, 'ha': ha if c or ha is None else 9400 - ha,
	         'percent': None if ha is None else 5.0, 'coverage': 0.0 if ha is None else 1.0}
	        for y, ha in HA.items() for c, label in ((0, 'below 0'), (1, '0 or more'))]
	summary = [{'region': 'La Viñuela', 'class': c, 'label': label, 'first': _at(2018, HA[2018]), 'lowest': _at(low, HA[low]),
	            'highest': _at(2026, 337.0), 'last': _at(last, HA[last]), 'left_out': ['2020'], 'changes': {
	            	'first_last': _change(HA[2018], HA[last]), 'first_lowest': _change(HA[2018], HA[low]),
	            	'lowest_last': _change(HA[low], HA[last], True)}} for c, label in ((0, 'below 0'), (1, '0 or more'))]
	return {'mode': 'breaks', 'step': 'annual', 'season': ['09-01', '09-30'], 'unit': '', 'rows': rows, 'summary': summary, **more}


def test_the_key_line_of_the_water_of_each_year():
	item = {'id': 1, 'tool': 'area_by_class', 'args': YEARLY, 'result': by_years()}
	assert assistant.key_figures(item) == (
		'0 or more: 270.0 ha (2018), lowest 128.3 ha (2023) and last 337.0 ha (2026). From the first to the last, +67.0 ha (+24.8 %); '
		'from the first to the lowest, -141.7 ha (-52.5 %); from the lowest to the last, +208.7 ha (+162.7 %), unsure for the pixels '
		'without data. 1 year not used (few data or incomplete).')
	assert assistant.key_figures(item, 'es') == (
		'0 o más: 270,0 ha (2018), mínimo 128,3 ha (2023) y último 337,0 ha (2026). Del primero al último, +67,0 ha (+24,8 %); del '
		'primero al mínimo, -141,7 ha (-52,5 %); del mínimo al último, +208,7 ha (+162,7 %), dudoso por los píxeles sin datos. '
		'1 año sin usar (pocos datos o incompleto).')
	down = {**item, 'result': by_years(last=2023)}  # the lowest is the last one
	assert assistant.key_figures(down) == ('0 or more: 270.0 ha (2018) and last 128.3 ha (2023), the lowest. From the first to the '
	                                       'last, -141.7 ha (-52.5 %). 1 year not used (few data or incomplete).')
	assert assistant.key_figures({**item, 'result': RESULT}) is None  # a single period has nothing to compare


TREND = {'slope': -12.34, 'tau': -0.3, 'p_value': 0.003, 'significant': True, 'p_ar1': 0.01, 'phi': 0.1, 'n': 40, 'first_year': 1985, 'last_year': 2026,
         'unsure': False}


def with_classes(n=4, regions=('Cabañeros',), trend=TREND, left=()):
	"""An area by class by years of N classes, as of a question since 1985."""
	out = [{'region': r, 'class': c, 'label': f'0.{c} to 0.{c + 1}', 'first': _at(1985, 1500.0 + c), 'lowest': _at(2012, 90.5), 'highest': _at(1996, 2000.0),
	        'last': _at(2026, 1200.0), 'changes': {'first_last': _change(1500.0, 1200.0)}, 'trend': trend, 'n_steps': 40, 'left_out': list(left)}
	       for r in regions for c in range(n)]
	return {'mode': 'breaks', 'step': 'annual', 'season': ['06-01', '08-31'], 'unit': '', 'rows': [], 'summary': out}


def test_several_classes_are_a_table_with_their_trend():
	"""Nine differences between single years in a paragraph, asked whether the area has changed since 1985."""
	item = {'id': 1, 'tool': 'area_by_class', 'args': YEARLY, 'result': with_classes(left=['1990'])}
	assert assistant.key_figures(item) == 'hectares of each class.'
	table, es = assistant.area_table(item), assistant.area_table(item, 'es')
	assert table['head'] == ['Class', 'Trend (ha per year)', 'First (ha)', 'Lowest (ha)', 'Highest (ha)', 'Last (ha)']
	assert [r[0] for r in table['rows']] == ['0.3 to 0.4', '0.2 to 0.3', '0.1 to 0.2', '0.0 to 0.1']  # from the upper one down
	assert table['rows'][0][1:3] == ['-12.3, significant (p = 0.003)', '1,503.0 (1985)']
	assert 'Trend from 1985 to 2026' in table['note'] and '1 year not used' in table['note']
	assert es['head'][1] == 'Tendencia (ha por año)' and es['rows'][0][:3] == ['0,3 a 0,4', '-12,3, significativa (p = 0,003)', '1503,0 (1985)']
	assert 'Tendencia de 1985 a 2026' in es['note'] and len(es['rows']) == len(table['rows'])
	# a break: its line, with the trend; several regions: a row for each one
	one = {**item, 'result': with_classes(2)}
	assert assistant.area_table(one) is None
	assert 'Trend of all the years: -12.3 ha per year, significant (p = 0.003).' in assistant.key_figures(one)
	assert 'Tendencia de todos los años: -12,3 ha por año, significativa (p = 0,003).' in assistant.key_figures(one, 'es')
	two = assistant.area_table({**item, 'result': with_classes(2, ('A', 'B'))})
	assert two['head'][0] == 'Region' and [r[0] for r in two['rows']] == ['A', 'B']


def test_the_table_says_what_it_does_not_have():
	item = {'id': 1, 'tool': 'area_by_class', 'args': YEARLY, 'result': with_classes(trend=None)}
	assert 'Trend' not in str(assistant.area_table(item)['head']) and 'it needs 10 years' in assistant.area_table(item)['note']
	unsure = with_classes(trend={**TREND, 'p_ar1': 0.3, 'unsure': True})
	cell = assistant.area_table({**item, 'result': unsure})['rows'][0][1]
	assert 'but not if each year depends on the one before (MK-AR1, p = 0.3)' in cell and 'unsure' in cell
	unsure['summary'][0].update({k: None for k in ('first', 'lowest', 'highest', 'last', 'changes', 'trend')})
	assert len(assistant.area_table({**item, 'result': unsure})['rows']) == 3
	many = assistant.area_table({**item, 'result': with_classes(20)})
	assert len(many['rows']) == assistant.MAX_TABLE and '8 more rows' in many['note']


def test_the_page_and_the_model_get_the_trend_of_the_hectares():
	a = assistant.Assistant({**assistant.DEFAULTS})
	a.results = [{'id': 1, 'tool': 'area_by_class', 'args': YEARLY, 'result': with_classes()}]
	a.figures = [1]
	event, = a.figures_of('')
	assert event['text'] == 'Result 1: hectares of each class.' and event['table']['rows'] and event['table_es']['head'][0] == 'Clase'
	told = assistant.told_values('area_by_class', with_classes(), 5000)
	assert 'trend -12.3 ha per year, significant (p = 0.003; 1985-2026, 40 years)' in told
	assert 'never with the difference between two years' in assistant.AREAS_ASKED
	page = open(UI, encoding='utf-8').read()
	assert 'figuresTable(e.table)' in page and 'o.table_es' in page


def test_a_narrow_window_folds_its_top_from_the_first_message_on():
	"""At 390 x 800 the conversation had a strip of 64 pixels (now 554, measured with Playwright)."""
	page = open(UI, encoding='utf-8').read()
	rules = page.split('@media (max-width: 999px), (max-height: 640px) {')[1].split('\n}')[0]
	assert all(x in rules for x in ('.brand img', '#setup', '#where', '.disclaimer:not([open]) summary')) and '#update' in rules
	assert page.count('fold(true)') == 1 and page.count('fold(false)') == 1 and 'id="menu"' in page


def test_the_key_line_has_the_percent_also_from_a_base_close_to_zero():
	res = by_years()
	for s in res['summary']:
		s['changes']['lowest_last'].update(ha=9308.7, percent=57818.0)
		s['changes']['first_last'].update(ha=5.0, percent=None)
	line = assistant.area_figures({'result': res, 'args': {}})
	assert '+9,308.7 ha (+57,818.0 %)' in line and 'From the first to the last, +5.0 ha;' in line  # from 0 ha, no percent


def test_the_model_gets_the_hectares_of_every_year():
	text = assistant.told_values('area_by_class', by_years(), 5000)
	assert '0 or more: 2018 270.0; 2019 250.5; 2020 – (data in 0 % of the region); 2023 128.3; 2024 181.2; 2026 337.0' in text
	assert '9160.4 ha (98.6 %)' in assistant.told_values('area_by_class', RESULT, 5000)
	short = assistant.told_values('area_by_class', by_years(), 230)
	assert len(short) <= 230 and 'does not fit' in short
	assert 'Never a call per year' in assistant.BIG_RULES['guide']


# The map of the classes ---------------------------------------------------------------------------------------------

LEGEND = [{'value': 0, 'label': 'below 0', 'color': '#e0e0e0'}, {'value': 1, 'label': '0 or more', 'color': '#2b83ba'}]


class Fake(assistant.Assistant):
	def __init__(self, fails=()):
		super().__init__({**assistant.DEFAULTS, 'project': 'p'})
		self.calls, self.fails = [], fails

	async def call(self, name, args):
		self.calls.append((name, args))
		if name in self.fails or args.get('start') in self.fails:
			return 'Error: too big', [], []
		result = {'url': 'https://earthengine.googleapis.com/{z}/{x}/{y}', 'bounds': [-4.2, 36.84, -4.12, 36.9]}
		if name == 'class_map':
			return None, [json.dumps({**result, 'mode': 'breaks', 'classes': LEGEND, 'name': 'x', 'unit': '', 'scale': 10})], [
				'data:image/png;base64,' + args['start'][:4]]
		return None, [json.dumps({**result, 'min': 0, 'max': 0.3})], []


def shown(result, args, fails=()):
	a = Fake(fails)
	item = {'id': 1, 'tool': 'area_by_class', 'args': args, 'result': result, 'image': None, 'title': 'Areas'}
	a.results.append(item)

	async def run():
		return await a.period_map(item), await a.class_pictures(item) if item.get('map') else None
	return a, item, *asyncio.run(run())


def test_the_map_of_the_classes_of_a_period():
	a, item, event, pictures = shown(RESULT, WATER)
	assert [n for n, _ in a.calls] == ['class_map'] and a.calls[0][1]['breaks'] == [0]
	assert [c['label_es'] for c in event['legend']['classes']] == ['menos de 0', '0 o más']
	assert event['rgb'] is True and event['range'] is False and event['map']['pixel'] is True and event['steps'] == []
	assert event['heading_es'].startswith('Mapa de las clases de ')
	assert len(pictures['maps']) == 1 and pictures['maps'][0]['legend']['classes'][1]['color'] == '#2b83ba'
	assert a.card(item)['class_maps'] == pictures['maps']


def test_the_maps_of_the_first_the_lowest_and_the_last_year():
	a, item, event, pictures = shown(by_years(), YEARLY)
	assert event['main'] == '2026' and [s['label'] for s in event['steps']] == [str(y) for y in range(2018, 2026)]
	assert [m['image'][-4:] for m in pictures['maps']] == ['2018', '2023', '2026']
	assert len(a.calls) == 3 and all(c['end'][5:] == '09-30' and 'season' not in c and 'step' not in c for _, c in a.calls)
	asyncio.run(a.step_map(1, '2023-09-01/2023-09-30'))
	assert len(a.calls) == 3  # made already
	asyncio.run(a.step_map(1, '2023-09-01/2023-09-30', rgb=True))
	name, args = a.calls[-1]
	assert name == 'rgb_map' and args['start'] == '2023-09-01' and 'breaks' not in args
	_, _, _, some = shown(by_years(), YEARLY, fails=('2023-09-01',))
	assert [m['image'][-4:] for m in some['maps']] == ['2018', '2026']
	assert shown(RESULT, WATER, fails=('class_map',))[2] is None


@pytest.mark.parametrize('lang, words', [('en', ('0 or more', 'Map of the classes of')), ('es', ('0 o más', 'Mapa de las clases de'))])
def test_the_report_has_the_maps_with_the_break_in_their_legend(lang, words):
	_, item, _, _ = shown(by_years(), YEARLY)
	text = report.html_report([item], 'Water', lang=lang)
	figures = re.findall(r'<figure class="classes">.*?</figure>', text)
	assert len(figures) == 3 and all(all(w in f for w in words) and '#2b83ba' in f for f in figures)


def test_a_view_of_the_map_explains_itself():
	args = {k: v for k, v in WATER.items()}
	facts = dict(report.item_facts('class_map', args, {'classes': LEGEND, 'mode': 'breaks'}))
	assert facts['Method'] == report.METHODS['area_by_class_breaks'] and facts['Classes'].startswith('cut at 0')
	assert report.item_title('class_map', args).startswith('Map of the classes of NDWI')
	assert report.item_references('class_map', args)['references']


# The chart in Spanish ----------------------------------------------------------------------------------------------

def _drawn(monkeypatch):
	"""The words of the charts drawn from now on."""
	from matplotlib.figure import Figure
	from matplotlib.text import Text

	from monitoreo import charts
	words, png = [], charts._png

	def keep(fig, path):
		assert isinstance(fig, Figure)
		words.append(' | '.join(t.get_text() for t in fig.findobj(Text)))
		return png(fig, path)
	monkeypatch.setattr(charts, '_png', keep)
	return words


def _steps():
	rows = []
	for year, ha in ((2018, 250.0), (2020, 200.0), (2021, None), (2023, 128.0), (2025, 337.0)):
		for code, label in ((0, 'below 0'), (1, '0 or more')):
			rows.append({'region': 'La Viñuela', 'date': f'{year}-09-01', 'class': code, 'label': label, 'ha': ha, 'percent': 1.0,
			             'coverage': 1.0, **({'low_coverage': 1} if year == 2020 else {}), **({'partial': 1} if year == 2025 else {})})
	return {'mode': 'breaks', 'step': 'annual', 'season': ['09-01', '09-30'], 'rows': rows, 'data_source': 'COPERNICUS/S2',
	        'classes': [{'label': 'below 0', 'colour': 'd9d9d9'}, {'label': '0 or more', 'colour': '2171b5'}]}


def test_the_chart_of_the_areas_has_its_spanish(monkeypatch):
	words = _drawn(monkeypatch)
	for result in (RESULT, _steps()):
		assert report_es.areas_chart(result, WATER, 'Superficie de cada clase')[:4] == b'\x89PNG'
		assert '0 o más' in words[-1] and 'menos de 0' in words[-1]
		assert not re.search(r'\b(or|more|below|less|than|region seen|only|Data)\b', words[-1]), words[-1]
	assert 'Datos: COPERNICUS/S2' in words[-1] and 'no comparar' in words[-1] and '2023' in words[-1]
	assert '98,6 %' in words[0]


def test_the_chart_in_english_stays_in_english(monkeypatch):
	from monitoreo import charts
	words = _drawn(monkeypatch)
	report_es.areas_chart(_steps(), WATER, 'Superficie')
	charts.area_steps_png(_steps()['rows'], title='Area', source='S2')
	assert '0 or more' in words[-1] and 'Data: S2' in words[-1] and 'do not compare' in words[-1]


def test_the_chart_of_the_changes_of_a_land_cover_map_has_its_spanish(monkeypatch):
	words = _drawn(monkeypatch)
	result = {'mode': 'transitions', 'rows': [{'region': 'A', 'ha': 1200.0}], 'classes': [], 'by_landcover': [
		{'region': 'A', 'from_label': 'Water', 'to_label': 'Cropland', 'ha': 1200.0}]}
	assert report_es.areas_chart(result, {'year': 2000, 'other_year': 2018}, 'Cambios')
	assert '1200 ha' in words[0] and '2000' in words[0] and 'Water' not in words[0].split(' | ')[0]


def test_the_page_and_the_report_show_the_chart_in_their_language():
	page = open(UI, encoding='utf-8').read()
	assert "querySelectorAll('[data-es]')" in page and "if (x.tagName === 'IMG') x.src = x.dataset[uiLang];" in page
	item = {'id': 1, 'tool': 'area_by_class', 'args': WATER, 'result': RESULT, 'title': 'Area', 'title_es': 'Superficie',
	        'image': 'data:image/png;base64,EN', 'image_es': 'data:image/png;base64,ES'}
	for lang, there, other in (('es', 'ES', 'EN'), ('en', 'EN', 'ES')):
		html = report.html_report([item], 'Water', lang=lang)
		assert f'base64,{there}"' in html and f'base64,{other}"' not in html


def test_the_map_shown_has_its_place_by_date():
	"""The last September is shown first, but Play goes from the first one to the last."""
	a = assistant.Assistant({**assistant.DEFAULTS})
	args = {**WATER, 'start': '2018-09-01', 'end': '2020-09-30', 'season': ['09-01', '09-30'], 'step': 'annual'}
	steps = assistant.map_steps('area_by_class', args)
	assert len(steps) == 3
	for shown, place in ((2, 2), (0, 0), (1, 1)):
		main = next(s for s in steps if s['start'].startswith(str(2018 + shown)))
		item = {'id': 1, 'tool': 'area_by_class', 'args': args, 'result': {}, 'steps': [s for s in steps if s is not main],
		        'main_step': main, 'map': {'tool': 'class_map', 'args': args}}
		a.results = [item]
		assert a.steps_card(item)['main_at'] == place
	assert 'options.splice(e.main_at || 0, 0' in open(UI, encoding='utf-8').read()


# From the independent review ----------------------------------------------------------------------------------------

def test_the_model_gets_the_end_of_a_long_series_and_the_water_first(tmp_path):
	rows = [{'region': 'V', 'date': f'{y}-{m:02d}-01', 'class': c, 'label': label, 'ha': 1000.0 * (1 - c) + y - 2000 + m / 100,
	         'percent': 1.0, 'coverage': 1.0} for y in range(2006, 2026) for m in range(1, 13) for c, label in ((0, 'below 0'), (1, '0 or more'))]
	path = tmp_path / 'a.csv'
	path.write_text('region,date,class,label,ha,percent,coverage\n' + ''.join(
		f"V,{r['date']},{r['class']},{r['label']},{r['ha']},1.0,1.0\n" for r in rows))
	result = {'mode': 'breaks', 'step': 'monthly', 'rows': rows[:300], 'note': '480 rows', 'csv': str(path), 'summary': [
		{'region': 'V', 'class': 1, 'label': '0 or more', 'changes': {}, **{k: {'ha': 25.1, 'name': '2025-12'} for k in (
			'first', 'lowest', 'highest', 'last')}}]}
	for limit in (20000, 3000, 600):
		text = assistant.told_values('area_by_class', result, limit)
		assert len(text) <= limit and '2025-12 25.1' in text, limit
		assert '0 or more: first 25.1 (2025-12)' in text
		if 'below 0' in text:
			assert text.index('0 or more') < text.index('below 0')
	assert 'earlier ones do not fit' in assistant.told_values('area_by_class', result, 3000)


def test_an_earlier_map_when_the_last_one_fails():
	a, item, event, pictures = shown(by_years(), YEARLY, fails=('2026-09-01',))
	assert event['main'] == '2023' and event['main_at'] == 5
	assert [m['image'][-4:] for m in pictures['maps']] == ['2018', '2023']


def test_the_lowest_of_each_region_has_its_map_and_its_name():
	result = by_years()
	other = [{**s, 'region': 'B', 'lowest': _at(2024, 100.0)} for s in result['summary']]
	_, _, _, pictures = shown({**result, 'summary': result['summary'] + other}, YEARLY)
	assert [m['image'][-4:] for m in pictures['maps']] == ['2018', '2023', '2024', '2026']
	assert pictures['maps'][1]['title'].endswith('(lowest of La Viñuela)') and pictures['maps'][2]['title_es'].endswith('(mínimo de B)')
	assert shown(by_years(), YEARLY)[3]['maps'][1]['title_es'].endswith('(mínimo)')


def test_only_the_home_folder_itself_is_shortened(monkeypatch):
	monkeypatch.setenv('HOME', '/root')
	monkeypatch.setenv('USERPROFILE', '/root')
	assert report._e('open("/root/a.gpkg")') == 'open(&quot;~/a.gpkg&quot;)'
	for text in ('https://host.org/root/data', '/mnt/backup/root/x.gpkg'):
		assert report._e(text) == text
