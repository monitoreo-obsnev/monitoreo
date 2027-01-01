"""A region and its control in one trend table with the test of their difference, the texts in Spanish of the assistant and the
short title of its report (issue 571)."""

import os
import re
import shutil
import subprocess

import numpy as np
import pytest

from monitoreo import assistant, landcover, report, report_es, trends

REGION = {'admin3': ['04902', '04088']}
ALBEDO = {'variable': 'ALBEDO', 'sensor': 'Landsat', 'start': '1985-01-01', 'end': '2026-12-31', 'season': ['06-01', '08-31']}
IRRIGATED = [{'landcover': 'CORINE', 'year': 2018, 'classes': [212]}]
PAGE = os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html')


def _table(slopes, n=1, region=REGION, years=40, **args):
	"""The result of an annual trend table with an area for each slope, as the MCP server gives it."""
	rng, yearly = np.random.default_rng(3), []
	common = rng.normal(size=years)
	for name, slope in zip(('El Ejido', 'Tabernas'), slopes):
		noise = 0.6 * common + 0.8 * rng.normal(size=years)
		yearly += [{'region': name, 'part': 0, 'year': 1985 + y, 'value': float(slope * y + noise[y])} for y in range(years)]
	combined = {k: v for k, v in trends.combined_rows(yearly, 'annual').items() if v}
	return {'id': n, 'tool': 'trend_table', 'title': 'T', 'image': None, 'args': {**ALBEDO, 'region': region, **args},
	        'result': {'title': 'T', 'unit': '', 'trends': trends.trend_rows(yearly, 'annual'), **combined}}


def _assistant(items):
	a = assistant.Assistant.__new__(assistant.Assistant)
	a.results, a.figures = items, [i['id'] for i in items]
	return a


# A region and its control --------------------------------------------------------------------------------------------

def test_the_figures_say_whether_the_areas_differ():
	item = _table((0.12, 0.0))
	en, es = assistant.key_figures(item), assistant.key_figures(item, 'es')
	assert 'The homogeneity test of van Belle and Hughes finds that the trends of the 2 areas differ (p' in en
	assert 'compares how steady each trend is, not its slope' in en
	assert 'La prueba de homogeneidad de van Belle y Hughes encuentra que las tendencias de las 2 zonas difieren (p' in es
	assert not re.search(r'\d\.\d', es)
	assert assistant.NOT_A_DIFFERENCE['en'] not in en  # the test says it
	same = assistant.key_figures(_table((0.12, 0.12)))
	assert 'not shown to differ' in same and 'nor does this prove that they are equal' in same
	assert 'homogeneity' not in assistant.key_figures(_table((0.12,)))  # an area alone


def test_the_limits_of_the_test():
	"""Years that depend on the one before, few years, and a test for each month."""
	row = dict(part=0, series=2, years=40, homogeneous=False, p_homogeneity=0.5, p_homogeneity_corrected=0.0004, phi=0.6)
	note = trends.regions_note({'regional': [row]})
	assert 'p < 0.001' in note and 'take it as a hint' in note and 'unsure' not in note
	assert 'take it as a hint' not in trends.regions_note({'regional': [dict(row, phi=0.1)]})
	assert 'With fewer than 10 years' in trends.regions_note({'regional': [dict(row, years=9)]})
	assert 'p = 0.5' in trends.regions_note({'regional': [dict(row, p_homogeneity_corrected=None)]})
	assert 'estimated autocorrelation 0.6' in note
	assert 'are not all the same' in trends.regions_note({'regional': [dict(row, series=3)]})
	assert trends.regions_note({'regional': [dict(row, homogeneous=None)]}) is None
	assert trends.regions_note({}) is None and trends.regions_note({'regional': []}) is None


def test_the_months_are_corrected_for_their_number():
	"""Of 12 months with equal trends, about half of the tables have one below 0.05: it is not a difference."""
	def months(*ps):
		return {'regional': [dict(part=m, label=f'2026-{m:02d}', series=2, years=40, homogeneous=p >= 0.05, p_homogeneity=p,
		                          p_homogeneity_corrected=p, phi=0) for m, p in enumerate(ps, 1)]}
	one = trends.regions_note(months(0.03, *[0.5] * 11))
	assert 'not shown to differ' in one and '0 of 12 parts of the year, Holm-corrected p < 0.05' in one
	some = trends.regions_note(months(0.0001, *[0.5] * 11), lang='es')
	assert 'difieren (1 de 12 partes del año (' in some and 'p corregida de Holm < 0,05' in some


def test_the_level_and_the_p_next_to_it():
	def note(p, alpha=0.05):
		return trends.regions_note({'regional': [dict(part=0, series=2, years=40, homogeneous=p >= alpha, p_homogeneity=p,
		                                              p_homogeneity_corrected=p, phi=0)]}, alpha)
	assert 'differ (p = 0.0496, at the level 0.05)' in note(0.0496)
	assert 'not shown to differ' in note(0.0501) and 'p = 0.0501, at the level 0.05' in note(0.0501)
	assert 'not shown to differ' in note(0.03, 0.01) and 'at the level 0.01' in note(0.03, 0.01)


def test_very_different_slopes_can_come_out_as_equal():
	"""Two areas that rise steadily, one ten times faster: the test does not see it, and the note says so."""
	rng = np.random.default_rng(1)
	yearly = [{'region': r, 'part': 0, 'year': 1985 + y, 'value': k * (0.05 * y + 0.2 * float(rng.normal()))}
	          for r, k in (('a', 1), ('b', 10)) for y in range(40)]
	note = trends.regions_note(trends.combined_rows(yearly, 'annual'))
	assert 'not shown to differ' in note and 'can come out as equal even if one rises much faster' in note


def test_equal_slopes_with_different_noise_come_out_as_different():
	"""Why the note says that the test does not compare the slopes: the same slope, with noise 3 times higher in an area."""
	found = 0
	for seed in range(60):
		rng = np.random.default_rng(seed)
		yearly = [{'region': r, 'part': 0, 'year': 1985 + y, 'value': 0.05 * y + k * float(rng.normal())}
		          for r, k in (('a', 1), ('b', 3)) for y in range(42)]
		found += trends.combined_rows(yearly, 'annual')['regional'][0]['homogeneous'] is False
	assert found > 15  # 5 % would be 3


def test_areas_computed_apart_have_no_test():
	masked = _table((0.12,), 1, {'admin3': '04902'}, where=IRRIGATED)
	whole = _table((0.0,), 2, {'admin3': '04088'})
	first, last = _assistant([masked, whole]).figures_of('')
	assert 'computed apart' not in first['text']
	assert 'The results 1 and 2 were computed apart' in last['text']
	assert 'Los resultados 1 y 2 se han calculado por separado' in last['text_es']
	assert assistant.apart([masked, whole]) == [[1, 2]]
	again = _table((0.0,), 2, {'admin3': '04902'}, where=IRRIGATED, start='2000-01-01')
	assert assistant.apart([masked, again]) == []  # the same area
	same = _table((0.12,), 2, {'admin3': ['4902']}, where=[])
	assert assistant.apart([_table((0.12,), 1, {'admin3': 4902}), same]) == []  # written in another way
	summer = [_table((0.1,), n, {'admin3': c}, season=['06-01', '07-31']) for n, c in ((3, '04902'), (4, '04088'))]
	assert assistant.apart([masked, whole, *summer]) == [[1, 2], [3, 4]]
	joint = _table((0.12, 0.0), 3)
	assert assistant.apart([_table((0.1,), 1, {'admin3': '04902'}), whole, joint]) == []  # the table 3 tests it
	assert assistant.apart([joint, masked]) == []  # the cover apart, after both whole
	assert assistant.apart([joint, masked, _table((0.1,), 4, {'admin3': '04088'}, where=IRRIGATED)]) == [[1, 4]]
	both, = _assistant([_table((0.12, 0.0))]).figures_of('')
	assert 'computed apart' not in both['text'] and assistant.NOT_A_DIFFERENCE['en'] not in both['text']


def test_the_model_refers_to_the_test():
	item = _table((0.12, 0.0))
	assert assistant.REGION_FIGURES in assistant.table_figures(item['args'], item['result'])
	assert assistant.REGION_FIGURES not in assistant.table_figures({}, _table((0.1,))['result'])
	assert assistant.ZONE_FIGURES in assistant.table_figures({'zones': {'landcover': 'CORINE'}}, {'trends': []})
	text = ' '.join(assistant.instructions(big=True).split())
	assert 'one trend_table with both in region' in text and 'never one masked and the other whole' in text


def test_the_report_has_the_note():
	item = _table((0.12, 0.0))
	for lang, said in (('en', 'the trends of the 2 areas differ'), ('es', 'las tendencias de las 2 zonas difieren')):
		assert said in report.html_report([item], 'T', lang=lang)
	assert 'homogeneity test of van' not in report.html_report([_table((0.12,))], 'T')


# Spanish -------------------------------------------------------------------------------------------------------------

def test_every_class_of_corine_has_its_name_in_spanish():
	corine = landcover.find('CORINE')
	assert set(landcover.NAMES_ES['CORINE']) == set(corine['names'])
	assert landcover.class_name(corine, 212, 'es') == 'Terrenos regados permanentemente'
	assert landcover.class_name(landcover.find('MODIS'), 12, 'es') == 'Croplands'  # without names of its own
	assert report_es.cell('212 Permanently irrigated land') == '212 Terrenos regados permanentemente'
	assert report_es.cell('2120 Permanently irrigated land') == '2120 Permanently irrigated land'
	assert report_es.cell('built') == 'urbano y artificial' and report_es.cell('water') == 'agua'
	args = {**ALBEDO, 'where': IRRIGATED}
	assert '(solo 212 Terrenos regados permanentemente, CORINE 2018)' in report.item_title_es('trend_table', args)
	assert '212 Permanently irrigated land' in report.item_title('trend_table', args)
	classes = dict(report.item_facts('trend_table', args))['Classes of the land cover map']
	assert report_es.fact('Classes of the land cover map', classes)[1] == (
		'las que se quedan, de CORINE Land Cover 2018: 212 Terrenos regados permanentemente')


def test_the_model_gets_the_names_in_spanish():
	def cropland(lang):
		return next(m for m in landcover.describe(lang)['maps'] if m['key'] == 'CORINE')['classes']['cropland']
	assert '212 Terrenos regados permanentemente' in cropland('es') and '212 Permanently irrigated land' in cropland('en')


def test_the_language_of_the_user_is_that_of_the_last_message_that_tells():
	a = assistant.Assistant.__new__(assistant.Assistant)
	for said, lang in ((['¿Qué clases hay en El Ejido?', 'ok'], 'es'), (['Hola, ¿qué tal?', 'Now show me the classes of the map'], 'en'), ([], 'en')):
		a.messages = [{'role': 'user', 'content': x} for x in said]
		assert a.user_language() == lang


def test_the_instructions_fix_the_address_and_the_numbers():
	text = ' '.join(assistant.instructions(big=True, lang='es').split())
	assert 'address the user as «tú», never «usted»' in text and '1635 ha, 12 571,7 ha' in text
	assert report_es.number('1,635.0') == '1635,0' and report_es.number('12,571.7') == '12\u202f571,7'  # as the page
	assert 'MK-AR1 (p_ar1) is the one corrected for' in text


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_the_level_of_the_units_in_spanish():
	with open(PAGE, encoding='utf-8') as f:
		line = next(x for x in f if '(level ([123])' in x)
	code = f"const P = [{line}]; console.log('El Ejido (Almería) (level 3, INE 04902)'.replace(P[0][0], P[0][1]));"
	out = subprocess.run(['node', '-e', code], capture_output=True, text=True, encoding='utf-8', timeout=30)
	assert out.stdout.strip() == 'El Ejido (Almería) (nivel 3, INE 04902)', out.stderr


# The title of the report ---------------------------------------------------------------------------------------------

def _call(tool='trend_table', **args):
	return {'id': 1, 'tool': tool, 'args': args, 'result': {}}


BOX = [0, 0, 1, 1]
NDVI = {'variable': 'NDVI', 'sensor': 'Modis'}


@pytest.mark.parametrize('items, en, es', [
	([_call(**ALBEDO, region=REGION)], 'Albedo, El Ejido and Tabernas, 1985-2026', 'Albedo, El Ejido y Tabernas, 1985-2026'),
	([_call(**NDVI, start='2001-01-01', end='2001-12-31', region={'wdpa_id': 7})], 'NDVI, Doñana, 2001', 'NDVI, Doñana, 2001'),
	([_call(landcover='CORINE', year=2006, other_year=2018, region={'boxes': {'Ronda': BOX, 'Iznalloz': BOX}})],
	 'Land cover, Ronda and Iznalloz, 2006-2018', 'Usos del suelo, Ronda e Iznalloz, 2006-2018'),
	([_call(**NDVI, region={'boxes': {k: BOX for k in 'ABCDE'}})], 'NDVI, A, B and 3 more areas', 'NDVI, A, B y 3 zonas más'),
	([_call(**NDVI, region={'bbox': BOX}, start='2001-01-01', end='2020-12-31')], 'NDVI, 2001-2020', 'NDVI, 2001-2020'),
	([_call(**NDVI, region={'admin2': [5, 6]})], 'NDVI, Almería', 'NDVI, Almería'),  # the code without a name is left out
	([_call('burn_severity', region={'file': '/home/x/p.gpkg'})], 'Normalized burn ratio, parcelas',
	 'Índice normalizado de quema, parcelas'),
	([_call(**NDVI, region={'wdpa_name': 'Doñana'})], 'NDVI, Doñana', 'NDVI, Doñana'),
	([_call(**NDVI, region={'sea_at': [0, 40]})], 'NDVI', 'NDVI'),
	([_call(**NDVI, region={'effis_id': 12345})], 'NDVI, EFFIS 12345', 'NDVI, EFFIS 12345'),
	([_call(**NDVI, region={'ems': 'emsr1'})], 'NDVI, EMSR1', 'NDVI, EMSR1'),
	([_call(**NDVI, region={'wfs': 'https://a.b/c', 'layer': 'x'})], 'NDVI', 'NDVI'),
	([_call(**NDVI, region={'file': '/home/x/fincas.gpkg'})], 'NDVI, fincas', 'NDVI, fincas'),
	([_call(**NDVI, region={'point': [0, 40], 'buffer': 500})], 'NDVI', 'NDVI'),
	([_call(**NDVI, region={'bbox': BOX, 'within': {'country': 'ESP'}})], 'NDVI, Spain', 'NDVI, Spain'),
	([_call(**NDVI, region={'wdpa_id': 7, 'within': {'country': 'ESP'}})], 'NDVI, Doñana (Spain)', 'NDVI, Doñana (Spain)'),
	([_call(**NDVI, region={'boxes': {'affected': BOX, 'control': BOX}})], 'NDVI', 'NDVI'),
	([_call(**NDVI, region={'admin3': ['18087', '18102']})], 'NDVI, Granada and Íllora', 'NDVI, Granada e Íllora'),
	([], 'MonitorEO report', 'Informe de MonitorEO')])
def test_the_short_title(items, en, es):
	names, layers = {'7': 'Doñana (Parque Nacional)', 'admin2:5': 'Almería, Andalucía, Spain', 'country:ESP': 'Spain'}, [('/home/x/p.gpkg', 'parcelas')]
	assert report.short_title(items, names, 'en', layers) == en
	assert report.short_title(items, names, 'es', layers) == es


def test_the_report_keeps_the_question_in_its_line(tmp_path, monkeypatch):
	monkeypatch.setattr(report, 'FOLDER', str(tmp_path))
	a = _assistant([_table((0.12, 0.0))])
	a.report_choice, a.names, a.layers, a.question, a.settings = None, {}, {}, 'Has it kept rising? Compare it.', {}
	assert a.report_title('es') == 'Albedo, El Ejido y Tabernas, 1985-2026'
	with open(a.write_report('', lang='en'), encoding='utf-8') as f:
		text = f.read()
	assert '<h1>Albedo, El Ejido and Tabernas, 1985-2026</h1>' in text
	assert '<div class="question"><b>Question:</b> Has it kept rising? Compare it.</div>' in text
	a.results.append(_table((0.1,), 2, {'admin3': '18087'}))
	a.report_choice = {'results': [2]}  # only what the report will have
	assert a.report_title('en') == 'Albedo, Granada, 1985-2026'
