"""The checks in code of the calls of the assistant's model (monitoreo.assistant_calls and open_end), without Earth Engine or a
language model: the topographic correction that nobody asked for, the same call after one too large, the options that changed,
the last complete season of a question without a year and the limits of elevation of the model (issue 614)."""
import asyncio
import datetime as dt
import json

import pytest
from conftest import with_maps

from monitoreo import assistant, assistant_calls, warnings_es

QUESTION = '¿Se están cerrando con matorral los pastos de montaña del parque? ¿Dónde y desde cuándo?'
NEW_YEAR = dt.date(2027, 1, 2)
TOO_LARGE = 'Error executing tool trend_table: EEException: Earth Engine capacity exceeded.'
HIGH = [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1400}]
ARGS = {'region': {'bbox': [-6.4, 43, -6, 43.2]}, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': '1985-01-01', 'end': '2026-12-31',
        'season': ['07-01', '09-15'], 'step': 'annual', 'metric': 'mean'}
TOPO = {**ARGS, 'quality': {'topographic': True}}
ROW = {'region': 'region', 'part': None, 'label': 'Year', 'n': 42, 'slope': 0.001, 'tau': 0.1, 'p_value': 0.2, 'significant': False,
       'first_year': 1985, 'last_year': 2026}
TOOLS = [{'name': n, 'description': n, 'inputSchema': {'type': 'object', 'properties': {
	**{k: {'type': 'string'} for k in ('variable', 'sensor', 'start', 'end', 'step', 'metric')}, 'region': {'type': 'object'},
	'season': {'type': 'array'}, 'quality': {'type': 'object'}, 'where': {'type': 'array'}}}} for n in ('trend_table', 'trend_map', 'time_series')]


# --- the topographic correction

@pytest.mark.parametrize('said', [
	[QUESTION], ['NDVI trend of the grasslands of the park in summer since 1985'], ['NDVI sin la corrección topográfica en las umbrías'],
	['Compute it without any topographic correction'], ['NDVI desde 1985-01-01 hasta 2025-12-31'], ['¿Y en las laderas del parque en verano?'],
	['Compara las umbrías y las solanas del parque de Ordesa en verano', '¿Se están cerrando con matorral los pastos del parque de Somiedo desde 1985?'],
	['No hace falta que apliques la corrección topográfica'], ["I don't want you to apply any topographic correction"],
	['La corrección topográfica no la apliques'], ['Tendencia del NDVI de enero de 1985 a diciembre de 2024'],
	['What aspects of the vegetation have changed in the park?'], ['What are the threats facing the pastures of the park?'],
	['NDVI with the topographic correction', 'Repeat the same, but without the topographic correction please']])
def test_the_topographic_correction_that_nobody_asked_for(said):
	assert 'quality' not in assistant_calls.without_topographic(TOPO, said)
	both = {**TOPO, 'quality': {'topographic': 'true', 'snow': False}}
	assert assistant_calls.without_topographic(both, said)['quality'] == {'snow': False}
	assert both['quality'] == {'topographic': 'true', 'snow': False}  # the call of the model, as it was


@pytest.mark.parametrize('said, before', [
	(['NDVI con corrección topográfica'], ''), (['NDVI corregido por el relieve'], ''), (['Correct the NDVI for the terrain'], ''),
	(['NDVI with SCS+C'], ''), (['No olvides la corrección topográfica'], ''), (['¿Cambia más el NDVI en las umbrías que en las solanas?'], ''),
	(['NDVI of the north-facing and south-facing slopes'], ''), (['NDVI de la ladera norte frente a la ladera sur'], ''),
	(['NDVI of the north and south slopes'], ''), (['NDVI según la orientación'], ''), (['Compara el NDVI de enero y de julio'], ''),
	(['NDVI in winter since 2000'], ''), (['NDVI del 2020-12-20 al 2021-02-10'], ''), (['NDVI del 15/01/2021'], ''),
	(['Compara las umbrías y las solanas de Ordesa', '¿Y en Somiedo?'], ''), (['Compara las umbrías y las solanas', 'Somiedo'], ''),
	(['NDVI sin nubes y con corrección topográfica'], ''), (['NDVI without clouds, with the topographic correction'], ''),
	(['¿Por qué no aplicas la corrección topográfica? Aplícala'], ''), (['Compara las umbrías y las solanas de Ordesa', '¿Puedes repetirlo en Somiedo?'], ''),
	(['NDVI with the topographic correction in Ordesa National Park', 'And now the trend of the EVI in Somiedo, please'], ''),
	(['NDVI sin nubes corregido topográficamente'], ''), (['NDVI without clouds corrected for terrain'], ''),
	(['NDVI sin nubes ni nieve usando la corrección topográfica'], ''), (['No has aplicado la corrección topográfica'], ''),
	(['You did not apply the topographic correction'], ''), (['¿No se puede aplicar la corrección topográfica?'], ''),
	([QUESTION, 'Sí, aplícala, pero sin nubes'], '¿Aplico la corrección topográfica?'), ([QUESTION, 'No hay problema, adelante'], '¿Aplico la corrección topográfica?'),
	(['NDVI sin corrección topográfica', 'Sí'], '¿Y si aplico ahora la corrección topográfica?'),
	([QUESTION, 'Sí, por favor'], 'Puedo aplicar la corrección topográfica. ¿La aplico?'), ([QUESTION, 'la segunda'], '1) sin más; 2) con corrección topográfica')])
def test_the_topographic_correction_asked_for(said, before):
	accepted = {len(said) - 1: before} if before and assistant_calls.accepts(said[-1]) else {}
	assert assistant_calls.without_topographic(TOPO, said, accepted) is TOPO


def test_the_topographic_correction_of_the_call():
	for said in ('No, sin ella', 'No', 'Vale, pero sin ella', 'Ok, but without it', '¿Y qué hace?'):
		assert not assistant_calls.accepts(said), said
	for said in ('sí', 'Sí, sin problema', 'la segunda', 'Yes, go ahead with what you have proposed'):
		assert assistant_calls.accepts(said), said
	aspects = {**TOPO, 'zones': {'variable': 'ASPECT', 'sensor': 'Copernicus', 'breaks': [90, 270]}}
	assert assistant_calls.without_topographic(aspects, [QUESTION]) is aspects
	for quality in (None, {}, {'topographic': False}, {'snow': 'auto'}):
		args = {**ARGS, 'quality': quality}
		assert assistant_calls.without_topographic(args, [QUESTION]) is args


# --- a computation too large for Earth Engine

def test_the_same_call():
	same = assistant_calls.same_call
	assert same('trend_table', TOPO) == same('trend_table', {**TOPO, 'lang': 'es', 'metric': 'mean'}) != same('trend_table', ARGS)
	assert same('trend_table', ARGS) == same('trend_table', {**ARGS, 'step': None, 'quality': {'topographic': False}, 'where': []})
	assert same('trend_table', ARGS) != same('time_series', ARGS) != same('time_series', {**ARGS, 'end': '2020-12-31'})


def test_what_changed():
	text = assistant_calls.changed_text(TOPO, ARGS)
	assert text.endswith('computed differently: without the topographic correction')
	assert warnings_es.spanish(text).endswith('se ha calculado de otra forma: sin la corrección topográfica')
	assert assistant_calls.changed_text(ARGS, ARGS) is None
	assert assistant_calls.changed_text(TOPO, {**ARGS, 'variable': 'EVI'}) is None  # another question
	assert assistant_calls.changed_text(TOPO, {**ARGS, 'region': {'wdpa_id': 1}}) is None
	small = warnings_es.spanish(assistant_calls.changed_text({**ARGS, 'region': {'wdpa_id': 1}}, ARGS))
	assert small.endswith('de otra forma: en otra zona')
	assert assistant_calls.changed(ARGS, {**ARGS, 'where': [], 'zones': None}) == []
	# two computations that the user asked for, not one in place of the other
	halves = [{**ARGS, 'start': f'{a}-01-01', 'end': f'{b}-12-31'} for a, b in ((1985, 2005), (2006, 2026), (1995, 2015))]
	assert assistant_calls.changed(halves[0], halves[1]) == [] != assistant_calls.changed(halves[0], halves[2])
	assert assistant_calls.changed(halves[0], halves[2], ['Compara 1985-2005 con 1995-2015']) == []
	assert assistant_calls.changed(ARGS, {**ARGS, 'season': ['03-01', '05-31']}) == [] == assistant_calls.changed(ARGS, {**ARGS, 'metric': 'max'})
	cover = lambda *c: {**ARGS, 'where': [{'landcover': 'CORINE', 'year': 2018, 'classes': [*c]}]}  # noqa: E731
	assert assistant_calls.changed(cover(321), cover(311)) == [] != assistant_calls.changed(cover(321), {**cover(321), 'where': [*cover(321)['where'], *HIGH]})
	assert assistant_calls.changed({**ARGS, 'step': 'monthly'}, ARGS, ['Serie mensual y anual del NDVI']) == [] != assistant_calls.changed({**ARGS, 'step': 'monthly'}, ARGS)
	assert assistant_calls.changed(ARGS, {**ARGS, 'sensor': 'Modis'}, ['Compara Landsat y MODIS']) == []
	other = {**ARGS, 'start': '2005-01-01', 'season': ['06-01', '08-31'], 'step': 'monthly', 'sensor': 'Sentinel-2',
	         'where': HIGH, 'zones': {'a': 1}, 'scale': 90, 'quality': {'snow': False}}
	for a, b in ((ARGS, other), (other, ARGS)):
		said = warnings_es.spanish(assistant_calls.changed_text(a, b))
		assert not any(w in said for w in (' the ', 'with', ' from ', ' of ', 'instead')), said
	assert 'del 2005-01-01 al 2026-12-31 en lugar del 1985-01-01 al 2026-12-31' in warnings_es.spanish(assistant_calls.changed_text(ARGS, other))


class Fails(assistant.Assistant):
	"""An assistant whose Earth Engine has no capacity for the calls with the topographic correction."""
	async def call(self, name, args):
		self.calls = [*getattr(self, 'calls', []), (name, args)]
		if name == 'trend_table' and (args.get('quality') or {}).get('topographic'):
			return TOO_LARGE, [], []
		return None, [json.dumps({'title': 'NDVI', 'unit': '', 'trends': [ROW], 'csv': None, 'chart': None, 'warnings': ['x']})], []


@pytest.fixture
def ready(monkeypatch):
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)
	monkeypatch.setattr(assistant, '_log', lambda entry: None)
	monkeypatch.setattr(assistant, 'fix_links', lambda text, said: text)

	def make(*said):
		a = Fails({**assistant.DEFAULTS, 'project': 'p', 'provider': 'monitoreo'})
		a.tools = a.tools_big = assistant.model_tools(TOOLS, big=True)
		a.messages = [{'role': 'user', 'content': t} for t in said]
		return a
	return make


def run(a, name='trend_table', **args):
	async def go():
		return await with_maps(a, a.run_tool({'name': name, 'arguments': args}))
	return asyncio.run(go()), a.messages[-1]['content']


def of(events, kind):
	return [e for e in events if e['type'] == kind]


def test_the_model_cannot_add_the_correction(ready):
	a = ready(QUESTION)
	events, told = run(a, **TOPO)
	assert not of(events, 'error') and len(a.calls) >= 1 and not any('quality' in c[1] for c in a.calls)
	assert 'WITHOUT the topographic correction' in told and 'quality' not in a.results[0]['args']


def test_the_same_call_is_not_sent_again(ready):
	a = ready('NDVI de los pastos con corrección topográfica, en verano')
	events, told = run(a, **TOPO)
	error, = of(events, 'error')
	assert error['text'].startswith('The computation «') and 'too large for Earth Engine, even in parts (Earth Engine capacity exceeded)' in error['text']
	assert error['text_es'].startswith('El cálculo «Tendencia') and 'sin la corrección topográfica o en un periodo más corto' in error['text_es']
	assert 'Error executing' not in error['text'] + error['text_es'] and 'EEException' not in error['text'] + error['text_es']
	assert told.startswith('Error: ') and 'not accepted a second time' in told and 'without the topographic correction' in told
	events, told = run(a, **{**TOPO, 'step': ''})
	assert events == [] and len(a.calls) == 1 and told.startswith('Error: not computed again.')
	events, told = run(a, 'trend_map', **TOPO)  # its table is the same computation
	assert len(a.calls) == 1 and told.startswith('Error: not computed again.')
	# the lighter one: the result says first what it has different, to the user and to the model
	events, told = run(a, **ARGS)
	warned = of(events, 'data_warning')
	assert len(warned) == 1 and warned[0]['text'].endswith('computed differently: without the topographic correction')
	assert [w['text'] for w in of(events, 'more_warnings')[0]['items']] == ['x']  # that of the data, folded
	assert warned[0]['text_es'].endswith('sin la corrección topográfica') and 'computed differently' in told
	assert a.results[0]['result']['warnings'][0].startswith('the first attempt')


def test_what_the_user_did_not_ask_for_stays_in_sight(ready):
	"""The warnings of the options changed after a call too large and of a limit of elevation of the model are never folded."""
	a = ready('NDVI de los pastos con corrección topográfica, en verano')
	high = {'where': [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1500}]}
	run(a, **{**TOPO, **high})
	events, _ = run(a, **{**ARGS, **high})
	seen = [e['text'] for e in of(events, 'data_warning')]
	assert len(seen) == 2 and 'computed differently' in seen[0] and 'only the land above 1500 m' in seen[1]
	assert [w['text'] for w in of(events, 'more_warnings')[0]['items']] == ['x'] and a.results[0]['result']['main_warnings'] == 2


def test_a_shorter_period_after_one_too_large(ready):
	a = ready(QUESTION)

	async def call(name, args):
		a.calls = [*getattr(a, 'calls', []), (name, args)]
		return (TOO_LARGE, [], []) if args['end'] > '2025' else (None, [json.dumps({'title': 'NDVI', 'unit': '', 'trends': [ROW]})], [])
	a.call = call
	run(a, **{**ARGS, 'end': '2025-12-31'})  # sent up to the summer of 2026
	_, told = run(a, **{**ARGS, 'end': '2025-12-31'})
	assert told.startswith('Error: not computed again.') and len(a.calls) == 1
	_, told = run(a, **{**ARGS, 'end': '2024-12-31'})
	assert a.results[0]['args']['end'] == '2024-12-31' and 'from 1985-01-01 to 2024-12-31 instead of' in told


def test_what_the_user_accepted(ready):
	a = ready()
	a.messages = [{'role': 'user', 'content': QUESTION}, {'role': 'assistant', 'content': '¿Solo por encima de 1400 m?'}, {'role': 'user', 'content': 'sí' + assistant.NOTE + 'x)'},
	              {'role': 'assistant', 'content': 'Hecho. ¿Aplico la corrección topográfica?'}, {'role': 'user', 'content': 'No'},
	              {'role': 'assistant', 'content': 'Bien.'}, {'role': 'user', 'content': '¿Y con el EVI?'}]
	assert a.accepted() == {1: '¿Solo por encima de 1400 m?'}


def test_the_next_message_may_try_it_again(ready, monkeypatch):
	a = ready()
	answers = [{'content': '', 'tool_calls': [{'function': {'name': 'trend_table', 'arguments': TOPO}}]}] * 2 + [{'content': 'No.'}]
	monkeypatch.setattr(assistant, 'chat_model', lambda *_, **__: dict(answers[a.n]))

	async def ask_model(self=None):
		a.n += 1
		return dict(answers[a.n - 1]), []
	a.ask_model = ask_model

	async def chat():
		for _ in range(2):
			a.n = 0
			async for _ in a.chat('NDVI con corrección topográfica'):
				pass
	asyncio.run(chat())
	assert len(a.calls) == 2  # one for each message


def test_other_errors_in_both_languages(ready):
	a = ready(QUESTION)

	async def call(name, args):
		return 'Error executing tool trend_table: EEException: Image.select: no band', [], []
	a.call = call
	events, told = run(a, **ARGS)
	error, = of(events, 'error')
	assert error['text'].endswith('has failed: Image.select: no band') and error['text_es'].endswith('ha fallado: Image.select: no band')
	assert not a.too_large and 'second time' not in told


# --- a question without a year

def end(said, last='2025-12-31', tool='trend_table', **more):
	return assistant.open_end({**ARGS, **more, 'end': last}, [said] if isinstance(said, str) else said, NEW_YEAR, tool, True)['end']


def early(said, last, tool='trend_table', **more):
	return assistant.early_end({**ARGS, **more, 'end': last}, [said] if isinstance(said, str) else said, tool, NEW_YEAR)


@pytest.mark.parametrize('said', [
	'¿Se están cerrando los pastos? ¿Desde cuándo?', QUESTION, 'Are the pastures closing with shrubs? Since when?',
	'¿Se están cerrando los pastos en los últimos años?', 'Has the NDVI risen in the last 20 years?', '¿Ha cambiado en las últimas décadas?',
	'¿Hay menos nieve cada año en el parque?', '¿Duran menos los inviernos?', '¿Está el pasto menos verde en verano?', 'Is the forest not greening in summer?',
	'¿Se secan los 20 humedales de la comarca?', 'Is the pasture ending in shrubland?', '¿Cambian los pastos de 10 a 20 hectáreas?', '¿Ha cambiado en lo que va de siglo?',
	'Tendencia del NDVI, últimos 30 años', 'NDVI trend, last 20 years', 'NDVI de estos últimos años', 'NDVI del valle sin el embalse', 'NDVI without the reservoir',
	'NDVI de los pastos por encima de 2000 m', '¿Hasta qué punto se cierran los pastos?', 'Has it changed up to now?', [QUESTION, 'Somiedo'], [QUESTION, 'sí'],
	[QUESTION, 'Calcula lo que he pedido con el espacio Somiedo, WDPA 151315'], ['NDVI de Doñana en 2018', QUESTION]])
@pytest.mark.parametrize('cloud', [True, False])
def test_a_question_without_a_year_has_the_last_summer(said, cloud):
	said = [said] if isinstance(said, str) else said
	for last in ('2025-12-31', '2025-09-15', '2024-12-31'):
		for tool in ('trend_table', 'trend_map', 'anomalies', 'time_series', 'breaks_map'):
			args = {**ARGS, 'end': last}
			assert assistant.open_end(args, said, NEW_YEAR, tool, cloud)['end'] == '2026-09-15', (last, tool)
	assert end(said, '2026-12-31') == '2026-12-31'  # the same seasons


@pytest.mark.parametrize('said', [
	'¿Se están cerrando los pastos hasta 2020?', '¿Se cierran los pastos hasta el verano pasado?', 'NDVI de los pastos sin el último verano',
	'NDVI trend without the last summer', 'NDVI de los pastos, un año menos', 'NDVI en los años 90', 'NDVI in the 1990s', 'NDVI until last summer',
	'NDVI de la primera década', 'No tengas en cuenta el verano más reciente', 'NDVI entre el 90 y el 23', 'NDVI sin los últimos dos años', 'NDVI except the last two years', [QUESTION, 'Repítelo sin la última temporada'], [QUESTION, 'Quita un año'], [QUESTION, 'Now without the last one'],
	['NDVI de 1985 a 2025', '¿Y con el EVI?'], ['NDVI de 1985 a 2025', 'Ahora calcula lo mismo pero con el EVI de Landsat'],
	'NDVI de 2025', 'NDVI de 1985 a 2025', 'NDVI del 85 al 24', "NDVI from '85 to '24", 'NDVI que termine hace dos años', 'NDVI ending two years ago',
	'NDVI, deja fuera la temporada más reciente', 'NDVI de los 20 años previos al incendio', 'NDVI en los noventa',
	['NDVI de los pastos sin el último verano', 'Repite el mismo cálculo con el EVI para el parque de Ordesa'],
	['NDVI de los pastos hasta el verano pasado', '¿Puedes repetirlo en Ordesa?'],
	['Hubo un incendio en 2019 en el monte', '¿Cómo evolucionó el NDVI en los cinco años siguientes al incendio?']])
def test_an_end_of_the_user_stays_without_a_year(said):
	for last in ('2025-12-31', '2025-09-15'):
		assert end(said, last) == last and early(said, last) is None


@pytest.mark.parametrize('said', ['NDVI before the fire', 'NDVI hasta el incendio', 'NDVI de los pastos hasta la cumbre'])
def test_an_end_that_is_not_clear_stays_and_is_said(said):
	assert end(said) == '2025-12-31' and 'ended on 2026-09-15' in early(said, '2025-12-31')


def test_what_a_question_without_a_year_does_not_change():
	assert end('hasta 2020', '2020-12-31') == '2020-12-31'
	assert end(QUESTION, '2005-12-31') == '2005-12-31'  # a part of the record
	assert end(QUESTION, '2025-09-15', start='2024-07-01') == '2025-09-15'  # some years
	assert end(QUESTION, '2025-12-31', 'map_layer') == '2025-12-31' == end(QUESTION, '2025-12-31', step='monthly', season=None)
	assert 'ended on 2026-09-15' in early(QUESTION, '2005-12-31') and early(QUESTION, '2025-09-15', start='2024-07-01') is None  # but it is said
	assert early(QUESTION, '2026-09-15') is None and early(QUESTION, '2005-12-31', 'map_layer') is None
	for wrong in ('x', None):
		assert end(QUESTION, wrong) == wrong and early(QUESTION, wrong) is None
	assert end(QUESTION, '2025-06-30', season=None) == '2026-12-31'  # by years without a season: the last whole year


def test_the_model_knows_the_end_it_got(ready):
	a = ready(QUESTION)
	_, told = run(a, **{**ARGS, 'end': '2025-12-31'})
	assert a.results[0]['args']['end'] >= '2026-09-15' and 'not on 2025-12-31 as you asked' in told


# --- an elevation limit of the model

def test_the_elevation_that_only_the_model_chose(ready):
	own = assistant_calls.own_elevation
	where = {**ARGS, 'where': [*HIGH, {'landcover': 'CORINE', 'year': 1990, 'classes': [321]}]}
	assert own(where, [QUESTION]) == (1400, None)
	for said in ('Los pastos por encima de 1400 m', 'above 1,400 m', 'sobre los 1.400 m', 'above 1 400 m', 'por encima de 1,4 km',
	             'por encima de mil cuatrocientos metros', 'above 4600 ft'):
		assert own(where, [said]) is None, said
	assert own(where, [QUESTION, 'sí'], {1: '¿Solo por encima de 1400 m?'}) is None
	assert own({**ARGS, 'where': [{**HIGH[0], 'max': 1800}]}, ['sobre 1400 m']) == (1400, 1800)
	between = lambda low, high: {**ARGS, 'where': [{**HIGH[0], 'min': low, 'max': high}]}  # noqa: E731
	assert own(between(0, 1400), ['Pastos por debajo de 1400 m']) is None is own(between(1400, 9000), ['Pastos sobre 1400 m'])
	assert own(between(float('nan'), None), [QUESTION]) is None is own(between(1000, 1500), ['Tendencia por franjas de altitud'])
	assert own(between(2000, None), ['Pastos de montaña desde 2000']) == (2000, None)
	for said in ('por encima de 2000 m', 'above 2000', 'por encima de los 2000', 'entre 2000 y 2400 m', 'a más de 2000 de altitud', 'higher than 2000', 'a partir de la cota de 2000', '2000 mts'):
		assert own(between(2000, None), [said]) is None, said
	assert own(ARGS, [QUESTION]) is None and own({**ARGS, 'where': [{**HIGH[0], 'min': 'x'}]}, [QUESTION]) is None
	for limits, text in (((1400, None), 'por encima de 1400 m'), ((None, 1400.5), 'por debajo de 1400,5 m'), ((1400, 1800), 'entre 1400 y 1800 m'),
	                     ((100, 500), 'entre 100 y 500 m')):
		assert text in warnings_es.spanish(assistant_calls.elevation_text(limits))
	a = ready(QUESTION)
	events, told = run(a, **where)
	assert 'above 1400 m, a limit that the assistant chose' in told and 'elevation bands' in told
	assert 'franjas de altitud' in of(events, 'data_warning')[0]['text_es']
