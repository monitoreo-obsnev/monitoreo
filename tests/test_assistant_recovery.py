"""The assistant on the recovery of a burned forest (issue 600): the NBR by years, the key line of the recovery and the warning
of a recovery with the NDVI alone. Without Earth Engine."""
import asyncio
import json

import pytest

from monitoreo import assistant, mcp_server, warnings_es
from test_assistant import TOOLS, FakeAssistant

FIRE = {'effis_id': 8639}
ARGS = {'region': FIRE, 'variable': 'NBR', 'sensor': 'Landsat', 'start': '2004-01-01', 'end': '2026-09-30', 'event': '2012-08-04',
        'step': 'annual', 'season': ['06-01', '09-30'], 'reference_years': 8, 'ring': True}
# the difference of the fire of Garajonay of 2012 (Earth Engine, 2 January 2027)
ROW = {'series': 'difference', 'region': 'affected - control', 'direction': 'decrease', 'reference_median': -0.1041,
       'reference_mad': 0.00865, 'impact': -0.2501, 'impact_pct': None, 'impact_mad': -28.91, 'DIT_years': 0.91, 'RRT_years': None,
       'recovered_pct': 93.9, 'n_reference': 8}
METRICS = {'difference': {'reference': {'median': -0.1041, 'years': 8, 'years_asked': 8}, 'impact': -0.2501, 'gaps': 0.0,
                          'last_year': '2026-07-01', 'yearly_medians_from_tINF': [
                              ['2023-07-01', -0.125], ['2024-07-01', -0.215], ['2025-07-01', -0.1495], ['2026-07-01', -0.1193]]}}


def item(metrics=METRICS, args=None, result=None, **row):
	rows = [{'series': 'affected', 'region': 'affected', 'impact': -0.27, 'recovered_pct': 100.2}, {**ROW, **row}]
	return {'id': 1, 'tool': 'recovery_metrics', 'args': {**ARGS, **(args or {})}, 'title': 'Recovery', 'result': {
		'rows': rows, 'metrics': metrics, 'event': '2012-08-04', 'reference_years': 8, 'unit': '[unitless]', 'step': 'annual', **(result or {})}}


def test_the_key_line_of_a_recovery():
	assert assistant.key_figures(item()) == (
		'NBR, difference between the affected area and its control: impact -0.25 (-28.9 MAD); not back in its reference interval in 13.9 '
		'years; 93.9 % of the impact recovered in 2026 (55.7 to 93.9 % in its last 3 years).')
	assert assistant.key_figures(item(), 'es') == (
		'NBR, diferencia entre la zona afectada y su control: impacto -0,25 (-28,9 MAD); no ha vuelto a su intervalo de referencia en 13,9 '
		'años; 93,9 % del impacto recuperado en 2026 (entre el 55,7 y el 93,9 % en los 3 últimos años).')
	back = assistant.key_figures(item(RRT_years=1.41, recovered_pct=145.0))
	assert 'back in its reference interval 1.4 years after the event' in back and 'not back' not in back
	assert 'out of it again' not in back and '145.0 % of the impact recovered in 2026, beyond its value before the event' in back
	assert '1.0 year after' in assistant.key_figures(item(RRT_years=1.0)) and '1,0 año después' in assistant.key_figures(item(RRT_years=1.0), 'es')
	filled = {'difference': {**METRICS['difference'], 'gaps': 0.2}}  # years filled by interpolation are not observations
	assert 'last 3 years' not in assistant.key_figures(item(filled))


@pytest.mark.parametrize('row, en, es', [
	({'n_reference': 1, 'reference_mad': 0.0}, 'only 1 of the 8 reference years has data (it needs 3)',
	 'solo 1 de los 8 años de referencia tiene datos (hacen falta 3)'),
	({'n_reference': 2}, 'only 2 of the 8 reference years have data', 'solo 2 de los 8 años de referencia tienen datos'),
	({'n_reference': None}, 'the reference is not enough', 'la referencia no basta'),
	({'n_reference': 5, 'reference_mad': 0.0}, '(MAD 0', '(MAD 0'),
	({'n_reference': None, 'reference_mad': 0.0}, '(MAD 0', '(MAD 0')])
def test_the_key_line_without_a_reference(row, en, es):
	"""With it, neither the time nor the share, also where the answer still has one (92.9 % with a single year of reference)."""
	text, spanish = (assistant.key_figures(item(**row, impact_mad=None), lang) for lang in ('en', 'es'))
	assert en in text and es in spanish and 'cannot be known' in text and 'no se puede saber' in spanish
	assert 'not back' not in text and '93.9' not in text and '93,9' not in spanish and 'impact -0.25;' in text


def test_the_key_line_of_the_other_cases():
	none = assistant.key_figures(item(impact=None, impact_mad=None, DIT_years=None, recovered_pct=None))
	assert 'no values in the first year after the event' in none
	assert 'there is no loss to recover' in assistant.key_figures(item(impact=-0.005, impact_mad=-0.6, recovered_pct=None))
	away = assistant.key_figures(item(DIT_years=None, recovered_pct=None))
	assert 'no recovery time' in away and 'not back' not in away
	alone = item()
	alone['result']['rows'] = [{**ROW, 'series': 'affected', 'impact_pct': -86.4}]
	text = assistant.key_figures(alone)
	assert text.startswith('NBR, affected area, without a control') and '(-86.4 %, -28.9 MAD)' in text
	assert 'sin un control que quite' in assistant.key_figures(alone, 'es')
	pairs = item(metrics=None)
	pairs['result']['rows'] = [{**ROW, 'region': f'p{i} - c{i}'} for i in range(6)]
	text = assistant.key_figures(pairs)
	assert 'p0 - c0: impact' in text and 'p3 - c3' in text and 'p4' not in text and text.endswith('And 2 more, in the table.')
	assert assistant.key_figures({**pairs, 'result': {'rows': []}}) is None and assistant.key_figures({**pairs, 'result': []}) is None


def test_the_key_line_says_where_the_last_value_is():
	again = [assistant.key_figures(item(RRT_years=3.9, recovered_pct=8.0), lang) for lang in ('en', 'es')]
	assert '3.9 years after the event, but it is out of it again in 2026; 8.0 %' in again[0] and 'pero en 2026 está otra vez fuera' in again[1]
	past = [assistant.key_figures(item(recovered_pct=147.4), lang) for lang in ('en', 'es')]
	assert 'gone past its reference interval' in past[0] and 'not back' not in past[0] and 'ha pasado de largo' in past[1]
	inside = [assistant.key_figures(item(recovered_pct=100.8), lang) for lang in ('en', 'es')]
	assert 'in 13.9 years, although the value of 2026 is inside it' in inside[0] and 'beyond' not in inside[0]
	assert 'aunque el valor de 2026 está dentro' in inside[1]
	none = [assistant.key_figures(item(impact=None, impact_mad=None, reference_median=None, reference_mad=None, n_reference=None), lang) for lang in ('en', 'es')]
	assert 'only 0 of the 8 reference years' in none[0] and 'no se puede saber si se ha recuperado' in none[1]
	pairs = item(metrics=None)  # the result of several pairs has no metrics: no year is invented
	assert 'not back in its reference interval; 93.9 % of the impact recovered in the last year' in assistant.key_figures(pairs)
	monthly = {'step': 'monthly'}
	assert 'no clear loss' in assistant.key_figures(item(args=monthly, impact_mad=-1.4, RRT_years=0.6))
	assert 'impact -9,100' in assistant.key_figures(item(impact=-9100.0)) and 'impacto -9100' in assistant.key_figures(item(impact=-9100.0), 'es')


def test_nothing_recovered_and_a_reference_that_the_model_has_to_repeat():
	text, es = (assistant.key_figures(item(recovered_pct=-43.1), lang) for lang in ('en', 'es'))
	assert 'nothing recovered in 2026' in text and 'nada recuperado en 2026' in es and '-43' not in text
	poor = {'n_reference': 1, 'reference_mad': 0.0, 'impact_mad': None}
	told = assistant.recovered_text(item(**poor))
	assert 'do not say that it has recovered nor that it has not' in told and 'min_coverage 0.5 and common_pixels true' in told
	assert 'once more' not in assistant.recovered_text(item(args={'min_coverage': 0.5}, **poor))  # once
	assert 'once more' not in assistant.recovered_text(item()) and assistant.recovered_text({**item(), 'result': {'rows': []}}) == ''


def test_which_recovery_is_that_of_a_burned_or_felled_forest():
	place = {'region': {'bbox': [-17.3, 28.1, -17.2, 28.2]}}
	for said, yes in (('¿Se ha recuperado el bosque quemado de Garajonay?', True), ('recuperación tras el INCENDIO', True),
	                  ('Has the beech forest recovered from the late frost of 2017?', False), ('la helada tardía del hayedo', False),
	                  ('the recovery of the pine forest after the storm', True), ('the lava of La Palma', False),
	                  ('¿Y el pastizal tras la sequía?', False), ('grassland after the fire', False), ('¿Se ha recuperado el pastizal quemado?', False),
	                  ('No fue un incendio, fue una helada en el prado', False), ('it was not a fire but a drought in the meadow', False),
	                  ('glaciar de Tierra del Fuego', False), ('los montes que ardieron en 2005', True), ('la corta del eucaliptal', True),
	                  ('matorral y pastizal quemados', True), ('logging of the plantation', True), ('the NDVI of the park', False)):
		assert assistant.woody_loss(place, [said]) is yes, said
	assert assistant.woody_loss(place, ['el incendio de 2012', 'repítelo con el NDVI'])  # the last message that tells it
	assert not assistant.woody_loss(place, ['el incendio de 2012', 'ahora la helada de 2017'])
	assert assistant.woody_loss({'region': FIRE}, ['recovery?'])
	assert assistant.woody_loss({'region': {'file': '/x/layers/burned_area_1.gpkg'}}, [])
	assert assistant.woody_loss({'region': FIRE}, ['after the drought?']) and not assistant.woody_loss({'region': FIRE}, ['the burned grassland'])
	assert not assistant.woody_loss({'region': {'file': '/x/park_perimeter.geojson'}}, ['the frost'])


def test_the_warning_of_a_recovery_with_the_ndvi_alone():
	said, ndvi = ['¿Se ha recuperado el bosque quemado?'], {**ARGS, 'variable': 'NDVI'}
	text = assistant.greenness_warning('recovery_metrics', ndvi, [], said)
	assert text.startswith('the NDVI measures the green cover') and 'NBR' in text
	es = warnings_es.spanish(text)
	assert es.startswith('el NDVI mide la cubierta verde') and '10.3390/rs10030460' in es
	assert assistant.greenness_warning('recovery_map', ndvi, [], said) == text
	assert assistant.greenness_warning('time_series', ndvi, [], said) is None
	assert assistant.greenness_warning('recovery_metrics', ARGS, [], said) is None
	assert assistant.greenness_warning('recovery_metrics', ndvi, [item()], said) is None  # the NBR is there
	other = {**ndvi, 'region': {'effis_id': 1}}
	assert assistant.greenness_warning('recovery_metrics', other, [item()], said) == text  # that of another fire is not


@pytest.mark.parametrize('variable', ['NBR', 'NDVI'])
def test_the_model_answers_with_the_line_of_the_page(variable, monkeypatch):
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)
	answer = item()['result']

	class Told(FakeAssistant):
		async def call(self, name, args):
			return None, [json.dumps(answer)], []
	a = Told({**assistant.DEFAULTS, 'project': 'p'})
	a.tools = assistant.model_tools(TOOLS + [{'name': 'recovery_metrics', 'description': 'Recovery.', 'inputSchema': {
		'type': 'object', 'properties': {'region': {'type': 'object'}, 'variable': {'type': 'string'}}}}])

	async def run():
		a.reset()
		a.messages.append({'role': 'user', 'content': '¿Se ha recuperado el bosque quemado de Garajonay?'})
		return [e async for e in a.run_tool({'name': 'recovery_metrics', 'arguments': {**ARGS, 'variable': variable}})]
	events = asyncio.run(run())
	told = a.messages[-1]['content']
	assert len(told) <= a.advice_limit() and 'never send the user to the table' in told
	assert f'«{variable}, difference between the affected area and its control: impact -0.25' in told
	warned = [e for e in events if e['type'] == 'data_warning']
	assert bool(warned) == (variable == 'NDVI') == ('Compute now the same with the NBR' in told)
	line, = a.figures_of('')
	assert line['text'].startswith(f'Result 1: {variable}, difference') and line['text_es'].startswith('Resultado 1: ')


def test_the_instructions_take_the_nbr_for_a_burned_forest():
	for text in (assistant.instructions(), assistant.instructions(big=True), mcp_server.INSTRUCTIONS):
		text = ' '.join(text.split())
		assert 'NBR of Landsat, step "annual"' in text or 'NBR of Landsat (never the NDVI first' in text
		assert 'the recovery of the NDVI after the fire' not in text
