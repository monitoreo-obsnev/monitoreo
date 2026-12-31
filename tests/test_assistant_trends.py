"""The trends of the assistant, without Earth Engine or a language model: the map with only its significant pixels and
what the model is told of it, the same trend asked for twice, the end of the period and the key figures under the
answer (issue 466)."""

import asyncio
import datetime as dt
import json

import pytest
from conftest import with_maps

from monitoreo import assistant, coverage, trends

URL = {'url': 'https://ee/map/{z}/{x}/{y}', 'bounds': [-5.5, 35, -1, 37], 'min': -0.04, 'max': 0.04,
       'palette': ['0000ff', 'ffffff', 'ff0000'], 'unit': '[mg m⁻³] / year'}
NOTHING = trends.nothing_text({'q': 0.1, 'm': 2647, 'min_q': 0.47, 'min_p': 0.001})
ROW = {'region': 'region', 'part': None, 'label': 'Year', 'n': 23, 'slope': -0.0043, 'tau': -0.1, 'p_value': 0.49,
       'significant': False, 'first_year': 2003, 'last_year': 2025}
TABLE = {'title': 'Chl-a', 'unit': '[mg m⁻³]', 'trends': [ROW], 'csv': None, 'chart': None}
ARGS = {'region': {'sea': 'Alboran Sea'}, 'variable': 'Chl-a', 'sensor': 'Modis', 'start': '2003-01-01',
        'end': '2025-11-30', 'season': ['02-01', '04-30']}
PROPS = {**{k: {'type': 'string'} for k in ('variable', 'sensor', 'start', 'end', 'step', 'metric', 'output', 'stat')},
         'region': {'type': 'object'}, 'season': {'type': 'array'}, 'part': {'type': 'integer'},
         'fdr': {'type': 'number'}, 'alpha': {'type': 'number'}}
TOOLS = [{'name': n, 'description': n, 'inputSchema': {'type': 'object', 'properties': PROPS}}
         for n in ('trend_table', 'trend_map')]


class Trends(assistant.Assistant):
	"""An assistant whose MCP server answers the trends; FOUND: whether some pixel is significant, or 'error'."""
	found = True

	async def call(self, name, args):
		self.calls = [*getattr(self, 'calls', []), (name, args)]
		if name == 'trend_table':
			return None, [json.dumps(TABLE)], []
		if args.get('fdr') or args.get('alpha'):
			if self.found == 'error':
				return 'EEException: Computation timed out.', [], []
			if not self.found:
				return None, [json.dumps({**URL, 'min': None, 'max': None, 'warnings': [NOTHING],
				                          'none_significant': {'q': 0.1, 'm': 2647, 'min_q': 0.47, 'min_p': 0.001}})], []
		return None, [json.dumps(URL)], []


@pytest.fixture
def ready(monkeypatch):
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)
	monkeypatch.setattr(assistant, '_log', lambda entry: None)

	def make(found=True, provider='monitoreo'):
		a = Trends({**assistant.DEFAULTS, 'project': 'p', 'provider': provider})
		a.found = found
		a.tools = a.tools_big = assistant.model_tools(TOOLS, big=True)
		return a
	return make


def run(a, name, **more):
	async def go():
		return await with_maps(a, a.run_tool({'name': name, 'arguments': {**ARGS, **more}}))
	events = asyncio.run(go())
	return events, a.messages[-1]['content']


def of(events, kind):
	return [e for e in events if e['type'] == kind]


def test_the_model_knows_that_the_map_has_every_pixel(ready):
	for name in ('trend_table', 'trend_map'):
		events, told = run(ready(), name)
		assert told.startswith('Done') and 'shows ALL the pixels' in told and 'never say' in told
		assert '«Significant pixels only (p < 0.05)»' in told and 'opens with the box' not in told
		assert of(events, 'map')[0]['open'] == {'key': '', 'significant': False}


@pytest.mark.parametrize('kept, text', [({'fdr': 0.1}, 'FDR q = 0.1'), ({'alpha': 0.01}, 'p < 0.01')])
def test_the_map_opens_with_its_significant_pixels(ready, kept, text):
	a = ready()
	events, told = run(a, 'trend_map', **kept)
	assert [c[0] for c in a.calls] == ['trend_table', 'trend_map', 'trend_map']
	assert not {'fdr', 'alpha'} & set(a.calls[1][1]) and {k: a.calls[2][1].get(k) for k in kept} == kept
	assert len({'fdr', 'alpha'} & set(a.calls[2][1])) == 1
	shown = of(events, 'map')[0]
	assert shown['open'] == {'key': '', 'significant': True}
	only = shown['cache']['|p<0.05']  # the key of the page for the box
	assert text in only['title'] and shown['map'].items() >= kept.items() and only['map'].items() >= kept.items()
	assert f'«Significant pixels only ({text})» on' in told and 'ALL the pixels' not in told
	assert not of(events, 'data_warning')


def test_the_map_without_any_significant_pixel(ready):
	events, told = run(ready(found=False), 'trend_map', fdr=0.1)
	assert of(events, 'map')[0]['open']['significant'] is True
	assert 'NO pixel has a significant trend' in told and NOTHING in told and 'ALL the pixels' not in told
	warned = of(events, 'data_warning')
	assert len(warned) == 1 and NOTHING in warned[0]['text'] and '0,47' in warned[0]['text_es']


def test_the_significant_pixels_that_cannot_be_computed(ready):
	events, told = run(ready(found='error'), 'trend_map', fdr=0.1)
	assert of(events, 'map')[0]['open'] == {'key': '', 'significant': False}
	assert 'could not be computed' in told and 'shows ALL the pixels' in told
	assert any('Computation timed out' in e['text'] for e in of(events, 'notice'))


def test_the_part_of_the_year_of_the_map(ready):
	a = ready()
	a.settings['provider'] = 'monitoreo'
	events, told = run(a, 'trend_map', step='monthly', part=3, season=None, fdr=0.1)
	assert of(events, 'map')[0]['open'] == {'key': 'part:3', 'significant': True}
	assert a.calls[-1][1]['part'] == 3 and a.calls[-1][1]['step'] == 'monthly'
	assert 'part of the year (3)' in told


def test_wrong_thresholds(ready):
	for wrong in ({'fdr': 5}, {'alpha': 2}):
		a = ready()
		events, told = run(a, 'trend_map', **wrong)
		assert told.startswith('Error') and 'between 0 and 1' in told and not a.results and not hasattr(a, 'calls')
	assert assistant.trend_filter({'fdr': 0.1, 'alpha': 0.05}) == {'fdr': 0.1}  # small models fill every argument
	assert assistant.trend_filter({'fdr': None, 'alpha': 0}) == {}


def test_a_map_after_its_trend_is_not_another_result(ready):
	"""The table of a trend and then its map: the map of the same result, also when the model ends the second one at the
	last image of the data, not today."""
	a = ready()
	run(a, 'trend_table', end='2026-12-29')
	a.figures = []  # the map is asked for in another message
	events, told = run(a, 'trend_map', fdr=0.1, end='2025-11-30')
	assert len(a.results) == 1 and [c[0] for c in a.calls] == ['trend_table', 'trend_map', 'trend_map']
	assert not of(events, 'result') and not of(events, 'running')
	shown = of(events, 'map')[0]
	assert shown['id'] == 1 and shown['open'] == {'key': '', 'significant': True} and shown['map']['fdr'] == 0.1
	assert 'already computed, as result 1' in told and 'there is no new result' in told and 'FDR q = 0.1' in told
	assert of(events, 'notice')[0]['text'] == ('This trend is already in result 1: its map is shown, with only its '
	                                           'significant pixels (FDR q = 0.1).')
	n = len(a.calls)  # the same again: from what is there; another threshold: its map is made
	run(a, 'trend_map', fdr=0.1)
	assert len(a.calls) == n
	events, _ = run(a, 'trend_map', alpha=0.01)
	assert len(a.calls) == n + 1 and a.calls[-1][1]['alpha'] == 0.01 and 'fdr' not in a.calls[-1][1]
	assert of(events, 'map')[0]['map']['alpha'] == 0.01 and 'fdr' not in of(events, 'map')[0]['map']


@pytest.mark.parametrize('other', [{'end': '2020-12-31'}, {'season': ['06-01', '08-31']}, {'metric': 'median'},
                                   {'region': {'sea': 'Ligurian Sea'}}, {'step': 'monthly'}])
def test_another_trend_is_another_result(ready, other):
	a = ready()
	run(a, 'trend_table')
	run(a, 'trend_map', **other)
	assert len(a.results) == 2


def test_the_end_of_the_period():
	said = ['Chl-a of the Alboran Sea since 2003']
	today = dt.date(2026, 12, 29)
	last = coverage.dates(assistant.catalog.find('Chl-a', 'Modis'))['end']
	assert last and last < '2026-12-29' and assistant.last_image(ARGS) == last
	assert assistant.open_end({**ARGS, 'end': last}, said, today)['end'] == last  # not past the last image
	assert assistant.open_end({**ARGS, 'end': '2024-12-31'}, said, today)['end'] == last
	assert assistant.last_image({'variable': 'NDVI', 'sensor': 'Sentinel-2'}) is None
	assert assistant.last_image({'variable': 'nothing'}) is None and assistant.last_image({}) is None


@pytest.mark.parametrize('provider', ['monitoreo', 'ollama'])
def test_a_trend_ends_with_its_last_complete_season(ready, provider):
	a = ready(provider=provider)
	a.messages.append({'role': 'user', 'content': 'Trend of the Chl-a of the Alboran Sea since 2003'})
	_, told = run(a, 'trend_table', end='2024-12-31')  # February to April; the data end in November 2025
	assert a.results[0]['args']['end'] == '2025-04-30'
	assert 'ends on 2025-04-30, not on 2024-12-31' in told and 'Say the years that it covers' in told
	_, told = run(a, 'trend_table', end='2025-04-30', metric='median')
	assert 'Its period ends on' not in told


SNOW = {'variable': 'SCD', 'sensor': 'Modis', 'start': '2000-10-01', 'season': ['10-01', '05-31'], 'step': 'annual'}
MELT = {'variable': 'SMOD', 'sensor': 'Modis', 'start': '2000-01-01', 'step': 'annual'}
SAID = ['¿Se ha acortado la temporada de nieve del parque desde el año 2000, y se derrite antes?']
TODAY = dt.date(2026, 12, 31)


def ends(args, end, tool='trend_table', said=SAID, today=TODAY, cloud=True):
	return assistant.open_end({**args, 'end': end}, said, today, tool, cloud)['end']


@pytest.mark.parametrize('cloud', [True, False])
def test_the_last_complete_season(cloud):
	for end in ('2025-09-30', '2025-12-31', '2024-12-31', '2026-05-31', '2026-12-31'):  # too early, right, or with the first
		assert ends(SNOW, end, cloud=cloud) == '2026-05-31', end  # months of the season in progress
	assert ends(SNOW, '2026-09-30', cloud=cloud) == '2026-09-30'  # the same seasons: as the model gave it
	assert ends(SNOW, '2025-09-30', today=dt.date(2026, 5, 31), cloud=cloud) == '2025-09-30'  # its last day is not over
	assert ends(SNOW, '2025-09-30', today=dt.date(2026, 6, 1), cloud=cloud) == '2026-05-31'
	assert ends(SNOW, '2026-03-01', today=dt.date(2026, 3, 1), cloud=cloud) == '2025-05-31'
	# the melt-out day has its own season, January to August
	assert ends(MELT, '2025-12-31', cloud=cloud) == '2026-08-31' and ends(MELT, '2026-12-31', cloud=cloud) == '2026-12-31'
	assert ends(MELT, '2026-06-15', today=dt.date(2026, 6, 15), cloud=cloud) == '2025-08-31'
	for said in (['Nieve desde 2000 hasta 2025'], ['Nieve de 2000 a 2025'], ['Nieve de 2000'], []):
		assert ends(SNOW, '2025-09-30', said=said, cloud=cloud) == '2025-09-30', said


def test_the_end_that_the_big_models_choose():
	year = {'variable': 'NDVI', 'sensor': 'Modis', 'start': '2000-01-01'}
	assert ends(year, '2024-12-31', today=dt.date(2026, 7, 1)) == '2025-12-31'  # by years: the last whole one
	assert ends(year, '2026-06-30', today=dt.date(2026, 7, 1)) == '2026-06-30'
	assert ends(year, '2026-06-30', 'time_series') == '2026-12-31'  # by months: today
	assert ends(year, '2026-06-30', cloud=False, today=dt.date(2026, 7, 1)) == '2026-07-01'  # a small model, as before
	for args, end, tool in ((year, '2012-12-31', 'trend_table'),  # the first half of the record
	                        ({**year, 'start': '2025-06-01'}, '2025-08-31', 'time_series'),  # a later part
	                        ({**year, 'step': 'daily'}, '2025-08-31', 'time_series'),
	                        (year, '2025-08-31', 'map_layer'), (year, '2025-08-31', 'compare_series'),
	                        (year, '2025-08-31', 'anomalies'), ({**year, 'start': 'x'}, '2025-08-31', 'trend_table'),
	                        ({**year, 'variable': 'nothing'}, '2025-08-31', 'trend_table'),
	                        ({**SNOW, 'season': ['a', 'b']}, '2025-09-30', 'trend_table')):
		assert ends(args, end, tool) == end, (args, tool)
	# an end in other words, or another message after it: as the model understood it
	for said in (['Nieve desde 2000', 'Repítelo sin la última temporada'], ['Snow trend since 2000', 'Now without the last one'],
	             ['Snow since 2000 up to last year'], ['Snow since 2000, leaving out the last winter'],
	             ['Nieve desde 2000 sin contar el invierno pasado'], ['Nieve desde 2000, salvo la última temporada']):
		assert ends(SNOW, '2025-05-31', said=said) == '2025-05-31', said
	chosen = ['Nieve desde 2000 en Aigüestortes', 'Calcula lo que he pedido con el espacio Aigüestortes, WDPA 196014']
	assert ends(SNOW, '2025-05-31', said=chosen) == '2026-05-31'  # an area chosen in the list of the search
	assert ends(year, '2026-06-30', 'time_series', today=dt.date(2026, 7, 1)) == '2026-06-30'  # not a July of one day
	# data that begin after the year asked for, and the data of a year in a single image
	assert ends({**year, 'sensor': 'Sentinel-2', 'start': '2017-03-28', 'season': ['06-01', '08-31']}, '2025-08-31') == '2026-08-31'
	assert ends({'variable': 'NPP', 'sensor': 'Modis', 'start': '2001-01-01'}, '2024-12-31') == '2025-12-31'


def test_the_big_models_know_that_the_years_go_together():
	assert 'The results of one answer cover the same years' in assistant.instructions(big=True)
	assert 'The results of one answer cover the same years' not in assistant.instructions()  # no room (see test_assistant)


def test_key_figures():
	item = {'tool': 'trend_table', 'args': ARGS, 'result': TABLE}
	assert assistant.key_figures(item) == ("Sen's slope -0.0043 mg m⁻³ per year, p = 0.49, not significant at 0.05 "
	                                       '(2003-2025, 23 years).')
	assert assistant.key_figures(item, 'es') == ('Pendiente de Sen -0,0043 mg m⁻³ por año, p = 0,49, no significativa al '
	                                             '0,05 (2003-2025, 23 años).')
	months = [{**ROW, 'part': n, 'label': m, 'p_value': 0.0001 if n == 3 else 0.4, 'significant': n == 3}
	          for n, m in enumerate(trends.MONTHS, 1)]
	many = {**item, 'args': {**ARGS, 'step': 'monthly'}, 'result': {**TABLE, 'trends': months}}
	assert assistant.key_figures(many).startswith("1 of 12 trends significant at 0.05. March: Sen's slope -0.0043")
	assert 'marzo: pendiente de Sen' in assistant.key_figures(many, 'es') and 'p < 0,001' in assistant.key_figures(many, 'es')
	two = {**item, 'result': {**TABLE, 'trends': [{**ROW, 'region': r} for r in ('A', 'B')]}}
	assert assistant.key_figures(two).count("Sen's slope") == 2 and '; B: ' in assistant.key_figures(two)
	assert assistant.key_figures({**item, 'result': {'trends': [{**ROW, 'slope': None, 'p_value': None}]}}) is None
	assert assistant.key_figures({**item, 'tool': 'time_series'}) is None
	assert 'TFPW' in assistant.key_figures({**item, 'args': {**ARGS, 'test': 'tfpw'}})


def test_named_results():
	assert assistant.named_results('Está en el **resultado 1**.') == {1}
	assert assistant.named_results('See results 1, 3 and 4 of 2020') == {1, 3, 4}
	assert assistant.named_results('The trend since 2003') == set()


def test_the_figures_go_under_the_answer(ready, monkeypatch):
	"""After the last answer of the model, not before it, and also under a later answer that names the result; the model
	never gets them."""
	call = {'content': '', 'tool_calls': [{'function': {'name': 'trend_map', 'arguments': {**ARGS, 'fdr': 0.1}}}]}
	answers = iter([call, {'content': 'The trend is computed.'}, {'content': 'I do not interpret: see result 1.'},
	                {'content': 'Hello.'}])
	seen = []

	def model(settings, system, messages, tools):
		seen.append(json.dumps(messages, ensure_ascii=False))
		return next(answers)
	monkeypatch.setattr(assistant, 'chat_model', model)
	a = ready()

	async def talk():
		return [[e async for e in a.chat(text)] for text in ('Is the bloom weakening?', 'So, is it?', 'Hi')]
	first, second, third = asyncio.run(talk())
	assert [e['type'] for e in first][-2:] == ['assistant', 'figures'] and [e['type'] for e in second][-1] == 'figures'
	assert first[-1]['text'].startswith("Result 1: Sen's slope -0.0043") and first[-1]['text_es'].startswith('Resultado 1: Pend')
	assert not of(third, 'figures')
	assert not any('0.0043' in text for text in seen)


def test_a_stop_while_the_map_is_made(ready):
	a = ready()

	async def go():
		a.messages.append({'role': 'assistant', 'content': '', 'tool_calls': [
			{'id': 'x', 'function': {'name': 'trend_map', 'arguments': ARGS}}]})
		a.call_id = 'x'

		async def slow(item):
			await asyncio.sleep(60)
		a.period_map = slow

		async def answer():
			async for _ in a.run_tool({'name': 'trend_map', 'arguments': {**ARGS, 'fdr': 0.1}}):
				pass
		a.task = asyncio.create_task(answer())
		await asyncio.sleep(0.05)
		assert a.map_tasks and await a.stop()
		assert a.task.cancelled()
		a.stopped()
	asyncio.run(go())
	tools = [m for m in a.messages if m['role'] == 'tool']
	assert len(tools) == 1 and tools[0]['content'].startswith('Done')  # its table is there


def test_the_annual_trend_after_that_of_each_month_is_another_result(ready):
	a = ready()
	run(a, 'trend_table', step='monthly')
	run(a, 'trend_map')
	assert [r['args'].get('step') or 'annual' for r in a.results] == ['monthly', 'annual']


def test_the_table_the_map_and_the_figures_have_the_same_threshold(ready):
	a = ready()
	run(a, 'trend_map', alpha=0.01)
	assert a.calls[0][1]['alpha'] == 0.01  # the table
	b = ready()
	events, told = run(b, 'trend_table', alpha=0.01)
	assert 'only (p < 0.01)»' in told and of(events, 'map')[0]['map']['alpha'] == 0.01
	c = ready()
	run(c, 'trend_map', fdr=0.1)
	assert '(FDR q = 0.1)»' in run(c, 'trend_map')[1]  # that of the box of the page
	row = {**ROW, 'p_value': 0.03, 'significant': True}
	item = {'tool': 'trend_table', 'args': {}, 'result': {**TABLE, 'trends': [row]}}
	assert ', significant at 0.05' in assistant.key_figures(item)
	assert ', not significant at 0.01' in assistant.key_figures({**item, 'alpha': 0.01})


def test_a_map_without_values_is_told_as_empty(ready, monkeypatch):
	a = ready()

	async def call(name, args):
		empty = {'min': None, 'max': None} if args.get('fdr') else {}
		return None, [json.dumps(TABLE if name == 'trend_table' else {**URL, **empty})], []
	monkeypatch.setattr(a, 'call', call)
	assert 'it is empty' in run(a, 'trend_map', fdr=0.1)[1]


def test_the_figures_near_the_threshold_and_big_ones():
	def line(lang='en', **row):
		return assistant.key_figures({'tool': 'trend_table', 'args': {}, 'result': {**TABLE, 'trends': [{**ROW, **row}]}}, lang)
	assert 'p = 0.0496, significant' in line(p_value=0.0496, significant=True)
	assert 'p = 0.0504, not significant' in line(p_value=0.0504)
	assert '-1,234 mg' in line(slope=-1234.4) and '-1234 mg' in line('es', slope=-1234.4)
	assert "slope 0 mg" in line(slope=0) and line(p_value=float('nan')) is None and line(p_value='x') is None
	two = {'tool': 'trend_table', 'args': {}, 'result': {**TABLE, 'trends': [
		{**ROW, 'part': i, 'label': f'days {i}-{i + 15}'} for i in (1, 17)]}}
	assert 'días 1-16: pendiente' in assistant.key_figures(two, 'es')


def test_named_results_of_a_range_and_not_of_a_quantity():
	assert assistant.named_results('los resultados 1-3 y el resultado n.º 5') == {1, 2, 3, 5}
	assert assistant.named_results('resultado 1, 2 meses') == {1}
	assert assistant.named_results('result 1 and 2 show, result #4') >= {1, 4}


def test_the_figures_are_shown_if_the_model_fails_afterwards(ready, monkeypatch):
	a = ready()
	answers = iter([{'content': '', 'tool_calls': [{'id': '1', 'function': {'name': 'trend_table', 'arguments': ARGS}}]}])

	async def ask():
		try:
			return next(answers), []
		except StopIteration:
			raise assistant.ModelError('down') from None
	monkeypatch.setattr(a, 'ask_model', ask)

	async def go():
		return [e async for e in a.chat('tendencia')]
	assert of(asyncio.run(go()), 'figures')


def test_the_maps_of_each_month_are_one_result_and_one_notice(ready):
	a = ready()
	notices = [of(run(a, 'trend_map', step='monthly', part=m, alpha=0.01)[0], 'notice') for m in range(1, 5)]
	assert len(a.results) == 1 and not any(notices)
	a.figures = []  # another message of the user
	assert of(run(a, 'trend_map', step='monthly', part=2, alpha=0.01)[0], 'notice')
