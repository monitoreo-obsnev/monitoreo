"""The answer of the assistant does not wait for the map of a result, which is prepared apart, with a time limit and a
button to try again; every text of its events is in Spanish too; the instructions on crops; and the download of the manual
when the connection is cut (daily check of 2026-12-31, rice of Isla Mayor, items 1, 6, 7 and 8). Offline.

    python -m pytest tests/test_assistant_maps.py
"""

import ast
import asyncio
import http.server
import itertools
import json
import os
import shutil
import subprocess
import threading
import time

import pytest

pytest.importorskip('mcp')

from conftest import with_maps  # noqa: E402

from monitoreo import assistant, manual  # noqa: E402

UI = os.path.join(os.path.dirname(assistant.__file__), 'ui', 'assistant.html')
PAGE = open(UI, encoding='utf-8').read()
BOX = {'bbox': [-6.2, 37.0, -6.0, 37.2]}
ARGS = {'region': BOX, 'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2025-04-01', 'end': '2025-11-30'}
PROPS = {k: {} for k in (*ARGS, 'step', 'breaks', 'fdr', 'season')}
TOOLS = [{'name': n, 'description': n, 'inputSchema': {'type': 'object', 'properties': PROPS}}
         for n in ('time_series', 'trend_table', 'trend_map', 'area_by_class')]
TILES = {'url': 'https://ee/{z}/{x}/{y}', 'bounds': [-6.2, 37.0, -6.0, 37.2], 'min': 0, 'max': 1, 'palette': ['ffffff', '00aa00'],
         'unit': ''}
CLASSES = [{'value': 0, 'label': 'below 0.5', 'color': '#e0e0e0'}, {'value': 1, 'label': '0.5 or more', 'color': '#00aa00'}]
ANSWERS = {
	'time_series': {'unit': '', 'rows': [{'region': 'region', 'date': '2025-08-01', 'value': 0.778}], 'regions': ['region']},
	'trend_table': {'unit': '', 'trends': [{'region': 'region', 'part': None, 'label': 'Year', 'n': 20, 'slope': 0.01, 'tau': 0.1,
	                                        'p_value': 0.5, 'significant': False}]},
	'area_by_class': {'mode': 'breaks', 'unit': '', 'rows': [
		{'region': 'region', 'class': i, 'label': c['label'], 'ha': 100.0, 'percent': 50.0, 'coverage': 1.0} for i, c in enumerate(CLASSES)]}}
MAPS = ('map_layer', 'trend_map', 'class_map')
needs_node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')


class Slow(assistant.Assistant):
	"""An assistant whose maps take the seconds of WAIT, one after another, and then nothing."""

	def __init__(self, *wait):
		super().__init__({**assistant.DEFAULTS, 'project': ''})
		self.wait, self.calls, self.restarts = list(wait), [], []
		self.tools = self.tools_big = assistant.model_tools(TOOLS)

	async def restart_server(self):
		self.restarts.append(self.calling)

	async def call(self, name, args):
		self.calls.append(name)
		mine = assistant.OURS.get()  # as Assistant.call
		self.calling += mine
		try:
			if name in MAPS:
				await asyncio.sleep(self.wait.pop(0) if self.wait else 0)
				return None, [json.dumps({**TILES, 'mode': 'breaks', 'classes': CLASSES} if name == 'class_map' else TILES)], [
					'data:image/png;base64,AA==']
			return None, [json.dumps(ANSWERS[name])], []
		finally:
			self.calling -= mine


@pytest.fixture
def model(monkeypatch):
	"""(answers, seen): the answers of the model, names of tools (called with ARGS) or texts; and the messages that it got."""
	answers, seen = [], []

	def chat_model(settings, system, messages, tools):
		seen.append(json.loads(json.dumps(messages)))
		a = answers.pop(0)
		if a not in ANSWERS:
			return {'content': a}
		args = {**ARGS, **({'breaks': [0.5]} if a == 'area_by_class' else {})}
		return {'content': '', 'tool_calls': [{'id': f'c{len(seen)}', 'function': {'name': a, 'arguments': args}}]}
	monkeypatch.setattr(assistant, 'chat_model', chat_model)
	monkeypatch.setattr(assistant, 'fix_links', lambda text, said: text)
	return answers, seen


def kinds(events):
	return [e['type'] for e in events if e['type'] not in ('status', 'ping')]


async def until(a, kind, since=0, n=1):
	"""The events of A from the number SINCE to the Nth of KIND."""
	got = []

	async def follow():
		async for e in a.follow(since, ping=0.05):
			if e['type'] != 'ping':
				got.append(e)
			if kinds(got).count(kind) == n:
				return got
	return await asyncio.wait_for(follow(), 10)


# Item 1: the answer does not wait for the map -----------------------------------------------------------------------

@pytest.mark.parametrize('tool', list(ANSWERS))
def test_a_map_of_a_minute_does_not_delay_the_answer(model, tool):
	model[0][:] = [tool, 'Hecho.']

	async def run():
		a = Slow(60)
		began = time.monotonic()
		a.start('Arroz')
		events = await until(a, 'done')
		took = time.monotonic() - began
		waiting = a.map_tasks[1]
		assert not waiting.done()
		await a.stop()
		return a, events, took
	a, events, took = asyncio.run(run())
	assert took < 5
	shown = [k for k in kinds(events) if k != 'figures']
	assert shown == ['user', 'running', 'result', 'map_pending', 'assistant', 'done']
	told = next(m['content'] for m in model[1][-1] if m['role'] == 'tool')
	assert 'the page shows it by itself when it is ready' in told and 'nor compute it again' in told


def test_two_series_do_not_wait_for_their_maps(model):
	model[0][:] = ['time_series', 'time_series', 'Hechas.']

	async def run():
		a = Slow(0.3, 0.1)
		a.start('Dos series')
		events = await until(a, 'map', n=2)
		return a, events
	a, events = asyncio.run(run())
	assert kinds(events).index('done') < kinds(events).index('map')
	assert [e['id'] for e in events if e['type'] == 'map'] == [2, 1]  # each one when it is ready
	assert 'if (current && e.id < current.id && !e.asked)' in PAGE  # that of the older result does not take its place
	assert all(r['map'] for r in a.results) and a.calling == 0


def test_a_map_that_is_late_and_tried_again(model, monkeypatch):
	monkeypatch.setattr(assistant, 'MAP_LIMIT', 0.1)
	model[0][:] = ['time_series', 'Hecho.']

	async def run():
		a = Slow(60, 0)
		a.start('Serie')
		first = await until(a, 'map_failed')
		assert a.calling == 0  # its call is not waited for any more
		a.retry_map(1)
		a.retry_map(1)  # pressed twice: one map
		second = await until(a, 'map', len(first))
		with pytest.raises(ValueError, match='no map'):
			a.retry_map(7)
		return a, first, second
	a, first, second = asyncio.run(run())
	late = first[-1]
	assert late['id'] == 1 and 'was not ready in' in late['text'] and 'no estaba listo en' in late['text_es'] and 'quiet' not in late
	assert kinds(second) == ['map_pending', 'map'] and second[-1]['asked'] is True and a.calls.count('map_layer') == 2


def test_a_map_that_fails_says_so(model):
	model[0][:] = ['time_series', 'Hecho.']

	class Fails(Slow):
		async def call(self, name, args):
			if name in MAPS:
				raise RuntimeError('the MCP server had stopped')
			return await super().call(name, args)

	async def run():
		a = Fails()
		return await with_maps(a, a.chat('Serie'))
	failed = asyncio.run(run())[-1]
	assert failed['type'] == 'map_failed' and failed['text'] == 'The map of result 1 could not be prepared.'


@pytest.mark.parametrize('answered', [False, True])
def test_stop_stops_the_maps_too(model, answered):
	"""While the model answers, or after it: Earth Engine stops with the MCP server, and only the card says it."""
	model[0][:] = ['time_series', 'Hecho.' if answered else 'time_series', 'No llega.']

	async def run():
		a = Slow(60, 60)
		if not answered:
			ask, turns = a.ask_model, []

			async def thinks():
				turns.append(1)
				if len(turns) == 2:
					await asyncio.sleep(60)
				return await ask()
			a.ask_model = thinks
		a.start('Serie')
		await until(a, 'done' if answered else 'map_pending')
		await asyncio.sleep(0.05)
		assert a.calling == 1 and a.running() is not answered
		assert await a.stop() is True
		return a, list(a.events)
	a, events = asyncio.run(run())
	assert a.restarts == [0] and all(t.done() for t in a.map_tasks.values())
	failed = next(e for e in events if e['type'] == 'map_failed')
	assert failed['quiet'] is True and 'se paró' in failed['text_es']
	assert ('stopped' in kinds(events)) is not answered


def test_a_new_request_forgets_the_maps_in_preparation(model):
	model[0][:] = ['time_series', 'Hecho.', 'Otra cosa.']

	async def run():
		a = Slow(0.2)
		a.start('Serie')
		await until(a, 'done')
		assert await a.stop(reset=True) is True
		assert kinds(a.events) == ['reset'] and not a.map_tasks and a.restarts == [0]
		await asyncio.sleep(0.3)
		assert kinds(a.events) == ['reset']  # its map does not come later to another conversation
		a.start('Otra')
		events = await until(a, 'done', a.offset)
		assert await a.stop() is False
		a.results, a.wait = [{'id': 1, 'tool': 'time_series', 'args': ARGS, 'result': {}, 'title': 'x'}], [0.1]
		a.prepare_map(a.results[0])
		a.new_conversation()  # without stop
		await asyncio.sleep(0.2)
		return a, events
	a, events = asyncio.run(run())
	assert kinds(events) == ['reset', 'user', 'assistant', 'done'] and kinds(a.events) == ['reset']


def test_a_message_while_the_map_of_the_one_before_is_made(model):
	"""The calls in progress are still counted: a stop then has to start the server again."""
	model[0][:] = ['time_series', 'Hecho.', 'Dime.']

	async def run():
		a = Slow(60)
		a.start('Serie')
		await until(a, 'done')
		a.start('Hola')
		await until(a, 'done', n=2)
		assert a.calling == 1
		await a.stop()
		return a
	assert asyncio.run(run()).calling == 0


def test_the_significant_pixels_wait_for_the_map_of_the_table():
	"""trend_table and then trend_map with fdr: the map in preparation is not computed twice, and the answer waits for that
	of the significant pixels, because it says whether there are any."""
	async def run():
		a = Slow(0.2)
		first = [e async for e in a.run_tool({'name': 'trend_table', 'arguments': ARGS})]
		assert 'shows ALL the pixels' in a.messages[-1]['content'] and 'still being prepared' in a.messages[-1]['content']
		events = await with_maps(a, a.run_tool({'name': 'trend_map', 'arguments': {**ARGS, 'fdr': 0.1}}))
		return a, first, events
	a, first, events = asyncio.run(run())
	assert a.calls == ['trend_table', 'trend_map', 'trend_map'] and len(a.results) == 1
	assert 'still being prepared' not in a.messages[-1]['content'] and 'FDR q = 0.1' in a.messages[-1]['content']
	assert [e['open'] for e in events if e['type'] == 'map'][0]['significant'] is True


def test_a_trend_map_that_is_late_ends_the_wait(monkeypatch):
	monkeypatch.setattr(assistant, 'MAP_LIMIT', 0.1)

	async def run():
		a = Slow(60)
		return a, await with_maps(a, a.run_tool({'name': 'trend_map', 'arguments': {**ARGS, 'fdr': 0.1}}))
	a, events = asyncio.run(run())
	assert 'could not make the map' in a.messages[-1]['content'] and kinds(events)[-1] == 'map_failed'


def test_the_pictures_of_the_classes_come_after_their_map(model):
	model[0][:] = ['area_by_class', 'Hecho.']

	async def run():
		a = Slow()
		events = await with_maps(a, a.chat('Hectáreas de arroz'))
		return a, events
	a, events = asyncio.run(run())
	assert kinds(events)[-4:] == ['map_pending', 'map', 'map_pending', 'class_maps'] and a.calls.count('class_map') == 1


def test_the_report_says_which_maps_it_does_not_have_yet():
	async def run():
		a = Slow(60)
		a.results = [{'id': n, 'tool': t, 'args': {**ARGS, 'breaks': [0.5]}, 'result': {}, 'title': 'x'}
		             for n, t in ((1, 'area_by_class'), (2, 'time_series'))]
		for r in a.results:
			a.prepare_map(r)
		waiting = a.maps_missing()
		await a.stop()
		return waiting, a.maps_missing()
	assert asyncio.run(run()) == ([1], [])  # the report has the pictures of the maps only of an area by class


# Item 7: Spanish -----------------------------------------------------------------------------------------------------

def _texts(node):
	"""The texts that the expression NODE may give, with 7 for each value inside."""
	if isinstance(node, ast.Constant):
		return [str(node.value)] if node.value is not None else ['']
	if isinstance(node, ast.JoinedStr):
		return [''.join(p) for p in itertools.product(*(_texts(v) if isinstance(v, ast.Constant) else ['7'] for v in node.values))]
	if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
		return [a + b for a in _texts(node.left) for b in _texts(node.right)]
	if isinstance(node, ast.IfExp):
		return _texts(node.body) + _texts(node.orelse)
	return ['7']


def _events():
	"""{line: texts} of the events of assistant.py with a text for the user and without its Spanish (text_es)."""
	out = {}
	with open(assistant.__file__, encoding='utf-8') as f:
		tree = ast.parse(f.read())
	for node in ast.walk(tree):
		if isinstance(node, ast.Dict):
			d = {k.value: v for k, v in zip(node.keys, node.values) if isinstance(k, ast.Constant)}
			kind = d.get('type')
			if isinstance(kind, ast.Constant) and kind.value not in ('user', 'assistant') and 'text' in d and 'text_es' not in d:
				out[node.lineno] = [t for t in _texts(d['text']) if t[0] != '7']  # (7: that of something else)
	return out


@needs_node
def test_every_text_of_the_events_has_its_spanish(monkeypatch):
	texts = _events()
	assert len(texts) > 10
	labels = [v.format(**dict.fromkeys(assistant.LABEL_KEYS + ('document',), 'NDVI')) + '…' for v in assistant.LABELS.values()]
	labels += ['The computation «NDVI» has failed: no images', 'The request find_seas has failed: no images']
	monkeypatch.setattr(assistant, 'signed_in', lambda: False)
	problem = assistant.Assistant({**assistant.DEFAULTS, 'project': 'mine'}).not_ready()
	labels.append(problem[0].upper() + problem[1:] + '.')
	asked = sorted({t for found in texts.values() for t in found} | set(labels) | set(assistant.MAP_STATUS.values()))
	code = PAGE[PAGE.index('const ES = {'):PAGE.index('const ATTRS =')] + """
	uiLang = 'es';
	console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0, 'utf8')).filter(t => tr(t) === t)));"""
	run = subprocess.run(['node', '-e', code], input=json.dumps(asked), capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	assert json.loads(run.stdout) == []


def test_the_events_of_a_computation_and_of_a_stop_have_their_spanish(model):
	model[0][:] = ['time_series', 'Hecho.']

	async def run():
		a = Slow(60)
		a.tools = a.tools_big = assistant.model_tools(TOOLS)
		a.start('Serie')
		await until(a, 'map_pending')
		await a.stop()
		return a.events
	events = {e['type']: e for e in asyncio.run(run())}
	assert events['running']['text_es'].startswith('Calculando en Google Earth Engine: Serie temporal mensual de NDVI')
	assert events['stopped']['text_es'] == 'Parado. Escribe lo que quieras en su lugar.'
	es = assistant.Assistant({**assistant.DEFAULTS}).titled_es('time_series', {**ARGS, 'region': {'admin3': '41902'}, 'step': 'monthly'})
	assert 'municipio de España' in es and 'municipality' not in es


# Item 6: crops -------------------------------------------------------------------------------------------------------

def test_the_instructions_look_for_the_class_of_a_crop():
	from monitoreo import catalog
	text = ' '.join(assistant.instructions(big=True).split())
	assert '"classes": [213]' in text and 'not a crop census' in text and 'rice: [213]' in assistant.instructions()
	rule = text[text.index('- A crop («'):text.index('- Three analyses of MonitorEO')]
	with open(os.path.join(os.path.dirname(catalog.__file__), 'catalog.json'), encoding='utf-8') as f:
		names = f.read()
	for code, name, said in ((211, 'Non-irrigated arable land', 'without irrigation'), (212, 'Permanently irrigated land', 'irrigated land'),
	                         (213, 'Rice fields', 'rice fields'), (221, 'Vineyards', 'vineyards'),
	                         (222, 'Fruit trees and berry plantations', 'fruit trees'), (223, 'Olive groves', 'olive groves')):
		assert f'"{code}": "{name}"' in names and f'{code} ' in rule and said in rule


# Item 8: the manual --------------------------------------------------------------------------------------------------

def test_the_manual_goes_on_after_a_page_cut_short(tmp_path, monkeypatch):
	"""http.client.IncompleteRead stopped the download: the pages after it were not there."""
	asked = []

	class Cut(http.server.BaseHTTPRequestHandler):
		def do_GET(self):  # noqa: N802
			asked.append(self.path)
			body = b'# A page\n\nIts text.\n'
			self.send_response(200)
			self.send_header('Content-Length', str(len(body) + (100 if 'MCP' in self.path else 0)))
			self.end_headers()
			self.wfile.write(body)

		def log_message(self, *args):
			pass
	server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Cut)
	threading.Thread(target=server.serve_forever, daemon=True).start()
	monkeypatch.setattr(manual, 'RAW', f'http://127.0.0.1:{server.server_port}/')
	monkeypatch.setenv('NO_PROXY', '127.0.0.1')
	monkeypatch.setenv('no_proxy', '127.0.0.1')
	monkeypatch.setattr(manual, '_pages', lambda folder: ['Home', 'MCP', 'Python'])
	old = tmp_path / 'MCP.md'
	old.write_text('# The old page\n\nText.\n')
	os.utime(old, (0, 0))
	try:
		assert manual.update(str(tmp_path)) >= 3
	finally:
		server.shutdown()
		server.server_close()
	assert asked[-1] == '/Python.md' and (tmp_path / 'Python.md').read_text().startswith('# A page')
	assert old.read_text().startswith('# The old page')  # the page that it had stays
