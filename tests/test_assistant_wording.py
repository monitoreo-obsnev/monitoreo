"""The assistant names the buttons as its page does, in its language; it explains the gaps of a result with the pixel
filters that were on; and it does not show the error of a call that the model corrects (daily check of 2026-12-30)."""

import asyncio
import json
import os
import re

import pytest

pytest.importorskip('mcp')

from monitoreo import assistant  # noqa: E402

PAGE = open(os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html'), encoding='utf-8').read()
TOOLS = [{'name': 'time_series', 'description': 'Time series.', 'inputSchema': {'type': 'object', 'properties': {
	'region': {'type': 'object'}, 'variable': {'type': 'string'}, 'sensor': {'type': 'string'},
	'start': {'type': 'string'}, 'end': {'type': 'string'}, 'metric': {'type': 'string'}}}}]
BOX = {'bbox': [-2.5, 37, -2.3, 37.2]}
ARGS = {'region': BOX, 'variable': 'LST', 'sensor': 'Modis', 'start': '2020-06-15', 'end': '2020-09-15'}
ROWS = [{'region': 'region', 'date': '2020-06-15', 'value': 37.4, 'coverage': 0.1, 'n_pixels': 100, 'n_images': 4}]
SERIES = {'title': 'LST', 'unit': '°C', 'rows': ROWS, 'regions': ['region'], 'csv': None, 'chart': None}
LOW = 'No step of LST (MODIS) has data on more than 12% of Tabernas'


@pytest.fixture(autouse=True)
def log(tmp_path, monkeypatch):
	monkeypatch.setattr(assistant, 'LOG', str(tmp_path / 'assistant.log'))


def ask(monkeypatch, answers, replies, lang=None):
	"""(the assistant, its events) for a message answered by the model with ANSWERS (texts or lists of the arguments of
	calls of time_series), whose calls the MCP server answers with REPLIES (errors, or results)."""
	answers, replies, prompts = iter(answers), iter(replies), []

	def model(settings, system, messages, tools):
		prompts.append(system)
		a = next(answers)
		return {'content': a} if isinstance(a, str) else {'content': '', 'tool_calls': [
			{'function': {'name': 'time_series', 'arguments': args}} for args in a]}

	class Fake(assistant.Assistant):
		async def call(self, name, args):
			if name != 'time_series':
				return 'EEException: no map', [], []
			r = next(replies)
			return (r, [r], []) if isinstance(r, str) else (None, [json.dumps(r)], [])
	monkeypatch.setattr(assistant, 'chat_model', model)
	monkeypatch.setattr(assistant, 'fix_links', lambda text, said: text)

	async def run():
		a = Fake({**assistant.DEFAULTS, 'project': ''})
		a.tools, a.ui_lang = assistant.model_tools(TOOLS), lang
		return a, [e async for e in a.chat('LST de Tabernas')]
	a, events = asyncio.run(run())
	a.prompts = prompts
	return a, events


def types(events):
	return [e['type'] for e in events if e['type'] in ('running', 'withdrawn', 'error', 'result', 'assistant')]


def test_the_names_are_those_of_the_page():
	"""Each name in Spanish of PAGE_NAMES_ES is the one with which the page translates it."""
	written = dict(re.findall(r"'([^'\n]+)':\s*'([^'\n]+)'", PAGE))
	for en, es in assistant.PAGE_NAMES_ES.items():
		if en in ('Create report', 'See the N rows', 'Another project…', 'Download CSV', 'Download TIF'):
			continue
		assert written.get(en) == es, en
	assert written['Create report'] == 'Crear informe' and "'Ver las $1 filas'" in PAGE
	assert written['Another project… (write it)'].startswith('Otro proyecto…')
	assert 'Descargar $1' in PAGE or 'Descargar CSV' in PAGE


@pytest.mark.parametrize('big', [False, True])
def test_the_instructions_name_the_buttons_in_the_language_of_the_page(big):
	en, es = assistant.instructions(big=big), assistant.instructions(big=big, lang='es')
	for text in (en, es):
		assert '‹' not in text and '›' not in text.replace('› ', '') and 'PAGE_RULE' not in text
	assert 'in Results, on the right' in en and 'in Resultados, on the right' in es and 'in Results,' not in es
	if big:
		assert 'The page is in English' in en and 'Consultar píxel' not in en
		assert 'The page is in Spanish' in es and 'The page is in English' not in es
		guide = es[es.index('The page of the assistant (to explain'):]
		for name in ('Query pixel', 'Compare with', 'Create report', 'Upload study area', 'Base map', 'New request'):
			assert name not in guide, name
		assert 'Consultar píxel gives the value' in guide and 'press Crear informe' in guide


def test_the_texts_of_the_results_name_them_too(monkeypatch):
	for lang, name, other in (('es', 'Resultados', 'Results,'), ('en', 'Results', 'Resultados'), (None, 'Results', 'Resultados')):
		a, _ = ask(monkeypatch, [[ARGS], 'Hecho'], [SERIES], lang)
		told = next(m['content'] for m in a.messages if m['role'] == 'tool')
		assert f'(in {name}, on the right)' in told and other not in told and '‹' not in told
		assert ('The page is in Spanish' in a.prompts[0]) == (lang == 'es')
	assert '‹' in assistant.COMPARED and assistant.in_page(assistant.COMPARED, 'es').count('Comparar con') == 1
	quoted = assistant.in_page(assistant.SWITCH_ACCOUNT, 'es', quoted=True)
	assert '«Usar mi cuenta de Google»' in quoted and 'a «name» stays' == assistant.in_page('a «name» stays', 'es', True)


def test_the_page_says_its_language_with_each_message():
	assert "api('/api/chat', {text, lang: uiLang})" in PAGE
	a = assistant.Assistant({**assistant.DEFAULTS, 'project': '', 'ui_lang': 'es'})
	assert a.page_lang() == 'es'  # that of the settings, until the page says its own
	a.ui_lang = 'en'
	assert a.page_lang() == 'en'


def test_the_model_gets_the_filters_of_a_result_with_gaps(monkeypatch):
	"""Asked why Tabernas had data on 10-12 % of its area, it guessed dry riverbeds or water: it is a quality filter."""
	a, _ = ask(monkeypatch, [[ARGS], 'Hecho'], [{**SERIES, 'warnings': [LOW]}])
	told = next(m['content'] for m in a.messages if m['role'] == 'tool')
	assert LOW in told and 'the pixel filters that were on in it discard: clouds, snow' in told and 'QC_Day' in told
	assert 'do not guess another cause' in told
	off = assistant.gaps_text('time_series', {**ARGS, 'quality': {'clouds': False, 'snow': False}}, {'warnings': ['x']})
	assert 'discard: none' in off
	assert assistant.gaps_text('time_series', ARGS, SERIES) == ''  # whole
	assert assistant.gaps_text('time_series', ARGS, {**SERIES, 'partial_steps': [{'region': 'a'}]})
	assert assistant.gaps_text('time_series', {**ARGS, 'variable': None, 'collection': 'A/B'}, {'warnings': ['x']}) == ''
	assert 'never from a guess about the place' in ' '.join(assistant.instructions(big=True).split())


@pytest.mark.parametrize('region', [{'boxes': None}, {}, {'bbox': [1, 2]}, {'place': 1}])
def test_a_region_badly_written_is_not_shown(monkeypatch, region):
	"""{"boxes": null} showed «Computing» and an internal error in English, and then the right call worked."""
	a, events = ask(monkeypatch, [[{**ARGS, 'region': region}], [ARGS], 'Hecho'], [SERIES])
	assert types(events) == ['running', 'result', 'assistant']
	assert [m['content'] for m in a.messages if m['role'] == 'tool'][0].startswith('Error: ')


def test_the_error_of_a_call_that_the_model_corrects_is_not_shown(monkeypatch):
	bad = 'Error executing tool time_series: ValueError: metric: average is not one of mean, median'
	a, events = ask(monkeypatch, [[{**ARGS, 'metric': 'average'}], [ARGS], 'Hecho'], [bad, SERIES])
	assert types(events) == ['running', 'withdrawn', 'running', 'result', 'assistant']
	assert not any('last' in e for e in events)
	assert "e.type === 'withdrawn'" in PAGE


def test_the_errors_that_nobody_corrects_are_shown(monkeypatch):
	bad, other = 'ValueError: no images', {**ARGS, 'region': {'bbox': [-3, 37, -2.8, 37.2]}}
	# the model gives up: before its last words
	assert types(ask(monkeypatch, [[ARGS], 'No se puede'], [bad])[1]) == ['running', 'withdrawn', 'error', 'assistant']
	# another region done is not its correction, nor a call of the same answer of the model
	for answers in ([[ARGS], [other], 'Hecho'], [[ARGS, ARGS], 'Hecho']):
		shown = types(ask(monkeypatch, answers, [bad, SERIES])[1])
		assert shown == ['running', 'withdrawn', 'running', 'result', 'error', 'assistant'], answers
	# an error of the computation, at once
	shown = types(ask(monkeypatch, [[ARGS], [ARGS], 'Hecho'], ['EEException: out of memory', SERIES])[1])
	assert shown == ['running', 'error', 'running', 'result', 'assistant']


def test_a_region_never_corrected_is_shown(monkeypatch):
	shown = types(ask(monkeypatch, [[{**ARGS, 'region': {'boxes': None}}], 'Hecho'], [])[1])
	assert shown == ['error', 'assistant']


def test_which_calls_correct_an_error(monkeypatch):
	bad, ok = 'ValueError: x', ['running', 'withdrawn', 'running', 'result', 'assistant']
	lost = ok[:-1] + ['error', 'assistant']
	unknown = {**ARGS, 'variable': 'LTS'}  # a variable that does not exist: any other one corrects it
	for first, expected in (({**ARGS, 'variable': 'NDVI'}, lost), ({**ARGS, 'start': '2010-06-15'}, lost), (unknown, ok)):
		assert types(ask(monkeypatch, [[first], [ARGS], 'Hecho'], [bad, SERIES])[1]) == expected, first
	# two failures and the right call: none is shown
	assert types(ask(monkeypatch, [[ARGS], [ARGS], [ARGS], 'Hecho'], [bad, bad, SERIES])[1]).count('error') == 0


@pytest.mark.parametrize('end', ['stop', 'crash'])
def test_the_errors_held_are_shown_when_the_answer_ends_early(monkeypatch, end):
	calls = []

	def model(settings, system, messages, tools):
		calls.append(1)
		if len(calls) == 2 and end == 'crash':
			raise RuntimeError('boom')
		return {'content': '', 'tool_calls': [{'function': {'name': 'time_series', 'arguments': ARGS}}]}

	class Fake(assistant.Assistant):
		async def call(self, name, args):
			if len(calls) == 1:
				return 'ValueError: x', [], []
			self.task.cancel()  # the user stops the second call
			await asyncio.sleep(5)
	monkeypatch.setattr(assistant, 'chat_model', model)
	monkeypatch.setattr(assistant, 'fix_links', lambda text, said: text)
	events = []

	async def run():
		a = Fake({**assistant.DEFAULTS, 'project': ''})
		a.tools = assistant.model_tools(TOOLS)
		a.emit = events.append
		a.start('LST')
		await asyncio.wait([a.task])
	asyncio.run(run())
	errors = [e['text'] for e in events if e['type'] == 'error']
	assert len([e for e in errors if e.endswith('has failed: x')]) == 1
	assert events[-2]['type'] == ('stopped' if end == 'stop' else 'error')
