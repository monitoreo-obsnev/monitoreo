"""The assistant answers about a drought with the anomalies of each year, never with the mean of its years; the model sees
their latest steps; and the page offers the map of their episodes (daily check of 2026-12-31, items 5, 6 and 10)."""

import asyncio
import json
import os

import pytest

pytest.importorskip('mcp')

from conftest import with_maps  # noqa: E402

from monitoreo import anomalies, assistant, mcp_server  # noqa: E402

PAGE = open(os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html'), encoding='utf-8').read()
QUESTION = ('¿Cuánto afectó la sequía de 2022-2023 a la vegetación del Parque Nacional de Monfragüe en primavera, comparada '
            'con 2001-2020, y se ha recuperado?')
REGION, SEASON, REFERENCE = {'wdpa_id': 4820}, ['03-01', '05-31'], ['2001-01-01', '2020-12-31']
ARGS = {'region': REGION, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2001-01-01', 'end': '2026-12-31', 'step': 'annual',
        'season': SEASON, 'reference': REFERENCE}
COMPARED = {**{k: ARGS[k] for k in ('region', 'variable', 'sensor', 'step', 'season')}, 'start': '2001-01-01',
            'end': '2020-12-31', 'other_start': '2022-01-01', 'other_end': '2023-12-31'}
CITED = [{'citation': 'x' * 900, 'url': 'https://doi.org/10.1000/x'}] * 4


def result(first=2001, last=2026, dips=(2005, 2023), step='annual', regions=('Monfragüe',), **more):
	"""A result of the tool anomalies, as the MCP server gives it: years around 0.5, with a fall in those of DIPS."""
	days = [f'{y}-03-01' for y in range(first, last + 1)] if step == 'annual' else \
		[f'{y}-{m:02d}-01' for y in range(first, last + 1) for m in range(1, 13)]
	rows = [{'date': d, 'value': 0.5 + 0.01 * (int(d[:4]) % 3) + 0.001 * int(d[5:7]) - 0.1 * (int(d[:4]) in dips),
	         'coverage': 0.98765432} for d in days]
	a = anomalies.of_series(rows, step, tuple(map(anomalies._date, REFERENCE)))
	out = {'title': 'Anomalies', 'reference': REFERENCE, 'threshold': 1.5, 'step': step, 'unit': '[unitless]',
	       'episodes': [dict(e, region=r) for r in regions for e in a['episodes']], 'summary': {r: a['summary'] for r in regions},
	       'references': CITED, 'csv': '/tmp/a/anomalies.csv', 'manual': [],
	       'rows': [dict(x, region=r) for r in regions for x in a['rows']], **more}
	out['episode_maps'] = [{'region': e['region'], 'start': e['start'], 'end': e['end'], 'map': dict(
		anomalies.episode_map(e, step, REFERENCE, SEASON if step == 'annual' else None), metric='mean')} for e in out['episodes']]
	return out


@pytest.fixture(autouse=True)
def log(tmp_path, monkeypatch):
	monkeypatch.setattr(assistant, 'LOG', str(tmp_path / 'assistant.log'))
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)


def ask(monkeypatch, tool, args, answer, tiles=True, question=QUESTION):
	"""(the assistant, its events, its calls) for QUESTION, for which the model calls TOOL with ARGS, answered with ANSWER."""
	turns = iter([{'content': '', 'tool_calls': [{'function': {'name': tool, 'arguments': args}}]}, {'content': 'Hecho.'}])
	calls = []

	class Fake(assistant.Assistant):
		async def call(self, name, args):
			calls.append((name, args))
			if name == tool:
				return None, [json.dumps(answer)], []
			return (None, [json.dumps({'url': f'https://tiles/{len(calls)}', 'bounds': [-6, 39, -5, 40], 'min': -3, 'max': 3,
			                           'palette': ['ff0000', '0000ff'], 'unit': '[unitless]'})], []) if tiles else ('EEException: x', [], [])
	monkeypatch.setattr(assistant, 'chat_model', lambda *a: next(turns))
	monkeypatch.setattr(assistant, 'fix_links', lambda text, said: text)

	async def run():
		a = Fake({**assistant.DEFAULTS, 'project': 'p'})
		a.names['4820'] = 'Monfragüe'
		a.tools = assistant.model_tools([{'name': tool, 'description': 'x', 'inputSchema': {'type': 'object', 'properties': {
			k: {} for k in args}}}])
		return a, await with_maps(a, a.chat(question))
	a, events = asyncio.run(run())
	return a, events, calls


def told(a):
	return next(m['content'] for m in a.messages if m['role'] == 'tool')


# Item 6: what the model sees of the anomalies ------------------------------------------------------------------------

def test_the_model_sees_the_latest_years(monkeypatch):
	a, _, _ = ask(monkeypatch, 'anomalies', ARGS, result())
	text = told(a)
	assert '2026-03-01' in text and '2001-03-01' in text and text.index('2026-03-01') < text.index('2001-03-01')
	assert 'xxx' not in text and 'anomalies.csv' not in text and 'do not fit' not in text
	line = json.loads(next(x for x in text.splitlines() if x.startswith('["2023-03-01"')))
	row = next(r for r in result()['rows'] if r['date'] == '2023-03-01')
	assert line == ['2023-03-01'] + [float(f'{row[k]:.4g}') for k in ('value', 'z', 'p_value', 'coverage')]
	assert '"reference_std":' in text  # one for all the years
	assert 'write in your answer the value and the z of each of those years and of each later one' in text


@pytest.mark.parametrize('limit', [assistant.MAX_ADVICE, assistant.BIG_ADVICE])
def test_the_oldest_steps_are_left_out_when_they_do_not_fit(limit):
	for answer in (result(1901, step='monthly'), result(step='monthly', regions=[f'Zona {i}' for i in range(40)])):
		text = assistant.told_values('anomalies', answer, limit)
		assert len(text) <= limit and '2026-12-01' in text and '"threshold":1.5' in text
		oldest = answer['rows'][0]['date']
		assert f'"{oldest}",' not in text.split('The rest of the result')[0] and 'The oldest ' in text and 'say that they are in the table' in text


def test_the_other_results_that_the_model_reads_lose_no_figure():
	answer = {'title': 'R', 'references': CITED, 'file': '/tmp/a.tif', 'summary': {'ha': 12345.678, 'n': float('nan')},
	          'warnings': ['w'], 'years': [2001, 2026]}
	assert json.loads(assistant.told_values('breaks_map', answer, 8000)) == {'summary': {'ha': 12345.7, 'n': None}, 'years': [2001, 2026]}
	cut = assistant.told_values('recovery_metrics', {'rows': [{'region': 'a' * 50}] * 500}, 8000)
	assert len(cut) == 8000 and cut.endswith('in the table of the result]')
	assert assistant.told_values('anomalies', {'text': 'odd'}, 8000) == '{"text":"odd"}'


# Item 5: a drought, year by year ---------------------------------------------------------------------------------------

@pytest.mark.parametrize('big', [False, True])
def test_the_instructions_send_a_drought_to_the_anomalies_of_each_year(big):
	text = assistant.instructions(big=big)
	line = next(x for x in text.splitlines() if x.startswith('- A drought, a heat wave'))
	assert 'anomalies' in line and 'each year, never the mean' in line and 'to today' in line
	if big:
		assert 'Never compare_series' in text and 'the drought of 2022-2023, compared with 2001-2020' in text


def comparison(**more):
	years = [('reference', 2001 + i, 0.55 + 0.02 * (i % 3)) for i in range(20)] + [('other', 2022, 0.5982), ('other', 2023, 0.5336)]
	return {'unit': '[unitless]', 'comparison': [{
		'region': 'Monfragüe', 'part': 0, 'label': 'year', 'reference': 0.5685, 'other': 0.5659, 'difference': -0.0026,
		'std_reference': 0.02583, 'std_other': 0.0456, 'n_reference': 20, 'n_other': 2}],
		'rows': [{'region': 'Monfragüe', 'period': p, 'year': y, 'value': v} for p, y, v in years], **more}


def test_a_comparison_of_a_few_years_says_each_one(monkeypatch):
	"""The mean of 2022-2023 was that of the reference (-0.3 %): one year above it and the other one below."""
	a, events, _ = ask(monkeypatch, 'compare_series', COMPARED, comparison())
	figures = next(e for e in events if e['type'] == 'figures')
	assert '20 years, standard deviation 0.0258) to 0.5659 (2022-2023, 2 years: 2022 0.5982, 2023 0.5336)' in figures['text']
	assert '20 años, desviación típica 0,0258) a 0,5659 (2022-2023, 2 años: 2022 0,5982, 2023 0,5336)' in figures['text_es']
	assert 'compute the anomalies of each year too' in told(a)


def test_only_the_short_periods_have_their_years():
	item, nine = {'tool': 'compare_series', 'result': comparison()}, comparison()
	nine['comparison'][0]['n_other'] = 9
	long = assistant.key_figures({'tool': 'compare_series', 'result': nine, 'args': {**COMPARED, 'other_start': '2015-01-01'}})
	assert '2023 0.5' not in long and 'deviation' not in long
	assert '2001 0.5' not in assistant.key_figures({**item, 'args': COMPARED})
	few = comparison()
	few['comparison'][0].update(n_reference=2)
	assert 'deviation' not in assistant.key_figures({'tool': 'compare_series', 'args': COMPARED, 'result': few})
	short = assistant.short_period
	winters = {**COMPARED, 'other_start': '2018-11-01', 'other_end': '2023-03-31'}  # five winters in six calendar years
	assert short({'n_other': 5}, winters, 'other') and not short({'n_other': 6}, winters, 'other')
	assert short({}, COMPARED, 'other') and not short({}, winters, 'other') and not short({}, {}, 'other')
	one = comparison()
	one['comparison'][0]['n_other'] = 1
	assert 'mean of a few years' not in assistant.comparison_text({'args': COMPARED, 'result': one})
	many = comparison(comparison=comparison()['comparison'] * 12)
	text = assistant.comparison_text({'args': COMPARED, 'result': many})
	assert 'the value of each year' not in text and 'mean of a few years' in text and '{' not in text



def test_the_years_of_each_month_of_a_short_period():
	"""compare_series by months gives the years of its short period too, each one with its month."""
	rows = [{'region': 'a', 'period': p, 'part': m, 'year': y, 'value': 0.1 * m + (y - 2020) / 100, 'n_images': 3}
	        for m in (3, 4) for p, years in (('reference', range(2001, 2021)), ('other', (2022, 2023))) for y in years]
	summary = {}
	mcp_server._short_periods(summary, {'rows': rows})
	assert [(r['part'], r['year']) for r in summary['each_year']] == [(3, 2022), (3, 2023), (4, 2022), (4, 2023)]
	table = [{'region': 'a', 'part': m, 'label': n, 'reference': 0.1 * m, 'other': 0.1 * m + 0.025, 'difference': 0.025}
	         for m, n in ((3, 'March'), (4, 'April'))]
	text = assistant.key_figures({'tool': 'compare_series', 'args': COMPARED, 'result': {'comparison': table, **summary}})
	assert 'March: 0.300' in text and '2022 0.320, 2023 0.330' in text and '2022 0.420, 2023 0.430' in text


# Item 10: the map of the last answer ----------------------------------------------------------------------------------------

def test_the_map_of_the_strongest_episode(monkeypatch):
	a, events, calls = ask(monkeypatch, 'anomalies', ARGS, result())
	shown = next(e for e in events if e['type'] == 'map')
	assert shown['id'] == 1 and shown['steps_label'] == 'Episode' and shown['title'] == a.results[0]['title']
	peaks = {e['start'][:4]: e for e in result()['episodes']}
	strongest = max(peaks, key=lambda y: abs(peaks[y]['intensity']))
	assert shown['main'].startswith(f'Episode {strongest} (z -') and len(shown['steps']) == len(peaks) - 1
	name, args = calls[1]
	assert name == 'compare_map' and args == {
		'region': REGION, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2001-01-01', 'end': '2020-12-31', 'z': True,
		'other_start': f'{strongest}-01-01', 'other_end': f'{strongest}-12-31', 'season': SEASON, 'metric': 'mean'}
	assert shown['main'] in told(a) and '‹' not in told(a)
	other = asyncio.run(a.step_map(1, shown['steps'][0]['key']))  # another episode, from the list
	assert other['map']['url'] != shown['map']['url'] and calls[-1][0] == 'compare_map'
	assert calls[-1][1]['other_start'][:4] in shown['steps'][0]['label'] and calls[-1][1]['z'] is True
	assert (calls[-1][1]['vmin'], calls[-1][1]['vmax']) == (-3, 3)  # the colours of the first one: they compare


def test_a_result_without_a_map_says_so(monkeypatch):
	_, events, calls = ask(monkeypatch, 'anomalies', ARGS, result(dips=(), threshold=1.5, episodes=[], episode_maps=[]))
	card = next(e for e in events if e['type'] == 'result')
	assert card['no_map'] == 'This result has no map: it has no episode (no step with |z| ≥ 1.5).' and len(calls) == 1
	assert not any(e['type'] == 'map' for e in events)
	_, events, _ = ask(monkeypatch, 'anomalies', ARGS, result(), tiles=False)
	assert 'no_map' not in next(e for e in events if e['type'] == 'result')
	assert any(e.get('text') == 'The map of result 1 could not be prepared.' for e in events if e['type'] == 'map_failed')


def test_the_episodes_of_months_and_of_several_regions():
	answer = result(step='monthly', regions=('A', 'B'))
	steps = assistant.episode_steps(answer, {'step': 'monthly'})
	assert steps and all(s['label'].endswith((', A)', ', B)')) and ' - ' in s['label'] or s['start'][5:] == '01-01' for s in steps)
	assert assistant.episode_steps({'rows': []}, {}) == [] and assistant.episode_steps({'text': 'odd'}, {}) == []


def test_the_page_shows_and_translates_them():
	assert 'if (e.no_map)' in PAGE and "'Episode': 'Episodio'" in PAGE and 'Este resultado no tiene mapa' in PAGE


def test_a_last_year_that_is_not_over_is_warned(monkeypatch):
	"""The mean of the first months of a year against whole years gave a false fall after the drought."""
	from monitoreo import warnings_es
	day, answer = anomalies._date, result()
	for args, today, cut in (({}, '2026-04-20', True), ({}, '2026-05-31', False), ({'end': '2026-04-30'}, '2026-12-31', True),
	                         ({'season': None}, '2026-08-31', True), ({'season': None}, '2026-12-31', False),
	                         ({'step': 'monthly'}, '2026-04-20', False)):
		text = assistant.unfinished(answer, {**ARGS, **args}, day(today))
		assert bool(text) == cut, (args, today)
		assert not text or 'no está completo' in warnings_es.spanish(text)
	winter = {'rows': [{'date': '2025-12-01', 'z': 1.0}]}
	args = {**ARGS, 'season': ['12-01', '02-28'], 'end': '2026-12-31'}
	assert assistant.unfinished(winter, args, day('2026-01-31')) and not assistant.unfinished(winter, args, day('2026-03-01'))
	assert assistant.unfinished({'rows': []}, ARGS) is None and assistant.unfinished({'text': 'odd'}, ARGS) is None
	a, events, _ = ask(monkeypatch, 'anomalies', {**ARGS, 'end': '2026-04-30'}, answer)
	assert 'is not whole' in told(a) and 'no está completo' in next(e for e in events if e['type'] == 'result')['warnings_es']


def test_an_episode_without_a_map_is_counted_and_the_summary_stays():
	answer = result(step='monthly', dips=(2005, 2012, 2023))
	answer['episode_maps'][0]['map'] = None
	steps = assistant.episode_steps(answer, {'step': 'monthly'})
	text = assistant.episodes_text(steps, answer)
	assert 'strongest episode with a map' in text and '1 more episodes have no map' in text
	answer['episodes'] = answer['episodes'] * 30  # many episodes: the short summary is not what goes
	told_of = assistant.told_values('anomalies', answer, 16000)
	assert '"summary"' in told_of and '"episodes_note":"the latest' in told_of and len(told_of) <= 16000


def test_an_empty_result_says_that_it_has_no_map(monkeypatch):
	_, events, _ = ask(monkeypatch, 'anomalies', ARGS, {'rows': [], 'episodes': [], 'episode_maps': [], 'summary': {}, 'threshold': 1.5})
	assert 'no_map' in next(e for e in events if e['type'] == 'result')
