"""The warnings of the results in Spanish (monitoreo.warnings_es), without Earth Engine: every warning that the code can
write has its translation, checked with the texts that the functions write and with the templates read in the code."""
import ast
import datetime as dt
import json
import os
import re
import sys
import shutil
import subprocess

import pytest

from monitoreo import (anomalies, assistant, catalog, classes, coverage, publish, recovery, report, sensors, services, timeseries,
                       trends, warnings_es)

pytestmark = pytest.mark.filterwarnings('ignore')
SRC = os.path.dirname(services.__file__)


def es(text):
	out = warnings_es.spanish(text)
	assert out, f'no translation: {text}'
	# no word of an English sentence is left
	assert not re.search(r'\b(the|with|years|days|of the|and|than|have|has|their|pixels)\b',
	                     re.sub(r'\([^)]*\)|«[^»]*»|https?:\S+', '', out)), out
	return out


def _templates(module):
	"""The texts of the calls of _warn of MODULE that are written in the call (not a variable), with 7 or a name in the
	place of each value."""
	with open(os.path.join(SRC, module), encoding='utf-8') as f:
		tree = ast.parse(f.read())

	def text(node):
		if isinstance(node, ast.Constant):
			return str(node.value)
		if isinstance(node, ast.JoinedStr):
			return ''.join(text(v) for v in node.values)
		if isinstance(node, ast.FormattedValue):
			return 'give a scale of 30 m or a sensor of finer pixels (Sentinel-2, Landsat) to keep the matching' if (
				ast.unparse(node.value) == 'advice') else '7'
		if isinstance(node, ast.BinOp):
			return text(node.left) + text(node.right)
		if isinstance(node, ast.Call):  # ', '.join(...): one of its items
			return 'x (7 points)' if 'k, v in sorted' in ast.unparse(node) else 'x'
		return None
	for node in ast.walk(tree):
		if isinstance(node, ast.Call) and getattr(node.func, 'attr', getattr(node.func, 'id', '')) == '_warn':
			if not isinstance(node.args[0], ast.Name) and not isinstance(node.args[0], ast.Call):
				yield text(node.args[0])


def test_every_warning_written_in_the_services_has_a_translation():
	found = list(_templates('services.py'))
	assert len(found) >= 7
	for text in found:
		es(text)


def test_the_warnings_of_the_periods_and_sensors():
	ndvi, s2 = catalog.find('NDVI', 'Landsat'), catalog.find('NDVI', 'Sentinel-2')
	spec = {'index': 'NDVI', 'sensor': 'Sentinel-2', 'period': ['2015-01-01', '2020-12-31']}
	text, = coverage._verdict(spec, s2)[1]
	assert es(text).startswith('Las imágenes de COPERNICUS/S2_SR_HARMONIZED (') and 'no tienen datos' in es(text)
	text, = coverage._verdict({**spec, 'season': ['06-01', '08-31'], 'period': ['2016-01-01', '2020-12-31']}, s2)[1]
	assert '(en su estación)' in es(text)
	assert 'su primer día no tiene datos' in warnings_es.spanish(
		'The images of X (Y) start on 2017-03-28: the period asked for begins on 2017-03-27, so its first day has no data.')
	assert 'sus últimos 15 meses no tienen datos' in warnings_es.spanish(
		'The images of A and B (Y) end on 2017-03-28: the period asked for (in its season) ends on 2018-06-27, so its last '
		'15 months have no data.')
	off = coverage.unharmonized({'quality': {'harmonize': False}}, ndvi)
	assert 'está desactivada' in es(off)
	for index in ('NDWI', 'NDSI', 'LST', 'CF'):
		entry = catalog.find(index, 'Landsat')
		if entry:
			assert 'No se puede armonizar' in es(coverage.unharmonized({'quality': {}}, entry)), index
	seven = coverage.landsat7_warning({'period': ['2010-01-01', '2012-12-31'], 'quality': {'landsat7': True}}, ndvi)
	assert 'franjas' in es(seven)
	for col, name in (('MODIS/061/MOD11A2', 'LST_Night_1km'), ('MODIS/061/MOD11A2', 'LST_Day_1km'),
	                  ('MODIS/061/MYD11A2', 'LST_Night_1km'), ('MODIS/061/MYD11A2', 'LST_Day_1km')):
		text = coverage.drift_warning(col, name, [['2001-01-01', '2025-12-31']])
		assert text and 'La órbita de' in es(text)
	es(services.sea_warning({'region': {'sea': 'Alboran Sea'}, 'variable': 'NDVI', 'sensor': 'Modis'}))


def test_the_warnings_of_the_filters_with_the_label_of_a_condition():
	for index, sensor in (('ARSL', 'Modis'), ('NDSI', 'Sentinel-2'), ('NDWI', 'Landsat')):
		entry = catalog.find(index, sensor)
		for f in sensors.FILTERS:
			for condition in (False, True):
				with coverage.collect() as notes:
					coverage.filters_warning(entry, {f: True}, condition)
				for text in notes.warnings:
					es(text)
					label = warnings_es.spanish(f'where, the condition on {index} ({sensor}): {text}')
					assert label == f'where, la condición sobre {index} ({sensor}): ' + es(text)


def test_the_warnings_of_the_sums():
	with coverage.collect() as notes:
		for out in (False, True):
			coverage.partial_sums({'index': 'PRECIP', 'sensor': 'TerraClimate', 'quality': {}},
			                      [('2024-10-01', '2025-06-01')], 'sum', out, today=dt.date(2026, 1, 1))
	assert len(notes.warnings) == 2
	for text in notes.warnings:
		assert 'La suma de PRECIP (TerraClimate) de 2024-10-01 a 2025-05-31' in es(text)


def test_the_warnings_of_the_snow_and_of_the_years_cut():
	today, season = dt.date(2026, 12, 27), [('2025-10-01', '2026-06-01'), ('2026-10-01', '2027-06-01')]
	years = [('2024-10-01', '2025-01-01'), ('2025-01-01', '2026-01-01'), ('2026-01-01', '2026-12-01')]
	for index, sensor, metric, start in (('SCD', 'Modis', 'days', 'SCD (Modis) de 2026-10-01 a 2027-05-31'),
	                                     ('SCF', 'Modis', 'mean', 'SCF (Modis) de 2026-10-01 a 2027-05-31'),
	                                     ('PRECIP', 'CHIRPS', 'sum', 'La suma de PRECIP (CHIRPS) de 2026-10-01 a')):
		spec = {'index': index, 'sensor': sensor, 'quality': {}}
		for out in (False, True):
			with coverage.collect() as notes:
				coverage.partial_sums(dict(spec, season=['10-01', '05-31']), season, metric, out, today=today, step='annual')
			assert len(notes.warnings) == 1 and es(notes.warnings[0]).startswith(start)
			with coverage.collect() as notes:
				coverage.partial_sums(spec, years, metric, out, today=today, step='annual')
			text = es(notes.warnings[-1])
			assert text.startswith('El periodo solo tiene una parte de algunos años') and '2024-10-01 a 2024-12-31' in text
			assert ('se dejan fuera' in text) == out and ('la suma de' in text) == (metric == 'sum')


def test_the_warnings_of_the_analyses():
	aerosols = {'index': 'ARSL', 'sensor': 'Modis', 'collection': None}
	rows = [{'region': 'r', 'date': f'2022-03-{d}', 'value': None, 'n_pixels': 0, 'n_images': 4} for d in range(10, 18)]
	text = es(timeseries.dust_warning(rows, aerosols))
	assert '8 de los 8 pasos' in text and '2022-03-10' in text and 'NASA/GSFC/MERRA/aer/2' in text
	names = [{'region': f'r{i}', 'n_pixels': 1} for i in range(9)]
	assert 'Menos de' in es(timeseries.few_pixels(names, {'index': 'PRECIP', 'sensor': 'TerraClimate'}, 4638.3))
	assert '(sin datos)' in es(classes.low_coverage([('a', 0), ('b', 0.005), ('c', 0.3)] + [('d', 0.1)] * 4))
	first = [dt.date(2001, 1, 1), dt.date(2004, 12, 31)]
	for n, top, step, threshold in ((4, 4, 'annual', 2), (4, 9, 'annual', 2), (4, 4, 'daily', 2), (12, 12, 'annual', 2),
	                                (3, 9, 'annual', 2)):
		summary = {'r': {'reference_n_min': n, 'reference_n_max': top, 'steps_in_reference': 4, 'steps_with_z': 4}}
		for text in anomalies.warnings_of(summary, step, threshold, first):
			es(text)
	for tests in (('seasonal',), ('regional',), ('seasonal', 'regional')):
		combined = {k: [{'years': 8}] if k in tests else [] for k in ('seasonal', 'regional')}
		es(trends.combined_warning(combined))
		one = {k: [{'region': 'r', 'label': 'year', 'homogeneous': False}] if k in tests else [] for k in combined}
		assert 'no comparten la tendencia' in es(trends.homogeneity_warning(one))
	labels = [trends.part_label('monthly', m) for m in range(1, 13)]
	text = es(trends.homogeneity_warning({
		'regional': [{'label': x, 'homogeneous': i > 3} for i, x in enumerate(labels)],
		'seasonal': [{'region': 'El Ejido', 'homogeneous': False}, {'region': 'Tabernas', 'homogeneous': True}]}))
	assert '(enero, febrero, marzo y 1 más; 4 de 12 pruebas)' in text and '(El Ejido; 1 de 2 pruebas)' in text


def test_the_warnings_of_the_recovery():
	es(recovery.gaps_warning({'affected': 0.6, 'control': 0.1, 'union': 0.65}, 'burned', 'ring'))
	for p in ({'compared': 3, 'p_value': 0.25, 'observed': -3.2}, {'compared': 25, 'p_value': 0.4, 'observed': -3.2}):
		assert '-3,2 MAD' in es(recovery.placebo_warning({'metrics': {'impact_mad': p}}, 'series'))
	fit = {'trend': {'significant': True, 'sen_per_year': 0.01, 'p_value': 0.01, 'n': 12}, 'r': -0.2}
	text = es(recovery.pre_fit_warning(fit, 'burned', 'ring'))
	assert 'p de Mann-Kendall 0,01' in text and '(r -0,20)' in text


def test_the_warnings_of_a_control_that_changed_too_and_of_an_early_reference():
	change = {'changed': True, 'p_value': 0.044, 'reference_years': 4, 'share_of_affected': 51.7}
	metrics = {'impact': -0.0416, 'impact_pct': -8.7, 'impact_mad': -3.9}
	text = es(recovery.control_change_warning(change, metrics, 'ring'))
	assert '(impacto -8,7 %, -3,9 MAD; la media de su primer año cambió un 52 % de lo que cambió la de la zona afectada' in text and 'subestima el impacto' in text
	assert 'beyond_null deja fuera' in es(recovery.control_change_warning(change, metrics, 'ring', True))
	assert 'empieza el 2017-01-01' in es(anomalies.extended('2021-01-01', (dt.date(2017, 1, 1), dt.date(2020, 12, 31))))


def test_the_restricted_mode():
	for k, text in services._QUOTA_TEXT.items():
		es(text.format(project='my-project'))
	es(services._QUOTA_TEXT['shared'] + assistant.SWITCH_ACCOUNT)


def test_without_a_rule_the_text_stays_in_english():
	assert warnings_es.spanish('A new warning.') is None


def test_the_numbers_have_a_decimal_comma_but_not_the_arguments_nor_the_links():
	c = warnings_es._comma
	assert c('p 0.05, 2016-01-01, 10.1016/j.rse.2015.12.024.') == 'p 0,05, 2016-01-01, 10.1016/j.rse.2015.12.024.'
	assert c('un pval_threshold de 0.1') == 'un pval_threshold de 0.1'
	assert c('pval_threshold 0.1 y (band_scale 0.1)') == 'pval_threshold 0.1 y (band_scale 0.1)'


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_page_in_spanish_translates_the_texts_of_the_results():
	"""«What it is (manual):», the buttons of the files, the result of the chat, the report, the colours of the legend and
	the warnings; and a word that only begins as a prefix is not cut."""
	with open(os.path.join(SRC, 'ui', 'assistant.html'), encoding='utf-8') as f:
		page = f.read()
	stretch = {'method': 'percentiles', 'percentiles': [1, 99], 'text': 'stretched between the percentiles 1 and 99 of the '
	           'values of the map over the region'}
	legend = {'stretch': assistant.stretch_text({'stretch': stretch}),
	          'stretch_es': assistant.stretch_text({'stretch': stretch}, 'es')}
	event = {'text': 'Result 3: some  warning', 'text_es': 'Resultado 3: un aviso', 'legend': legend,
	         'warnings': 'one two', 'warnings_es': 'uno dos'}
	texts = {'What it is (manual): ': 'Qué es (manual): ', 'Download CSV': 'Descargar CSV', 'Download JSON': 'Descargar JSON',
	         'Download CSV (steps)': 'Descargar CSV (pasos)', 'Download CSV (episodes)': 'Descargar CSV (episodios)',
	         'Result 12: ': 'Resultado 12: ', 'Report saved in ': 'Informe guardado en ',
	         ' and opened in the browser. ': ' y abierto en el navegador. ', '⚠ Result 3: some  warning': '⚠ Resultado 3: un aviso',
	         'Colours ' + legend['stretch']: 'Colores: ' + publish.stretch_text_es(stretch), 'one two': 'uno dos',
	         'The computation «A» has failed: x': 'El cálculo «A» ha fallado: x',
	         'The request find_seas has failed: x': 'La petición find_seas ha fallado: x',
	         'Forest': 'Forest', 'For X': 'Para X'}
	code = page[page.index('const ES = {'):page.index('const ATTRS =')] + """
	uiLang = 'es';
	const [event, texts] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
	learnTitles(event);
	console.log(JSON.stringify(texts.map(tr)));"""
	run = subprocess.run(['node', '-e', code], input=json.dumps([event, list(texts)]), capture_output=True, text=True,
	                     timeout=60)
	assert run.returncode == 0, run.stderr
	assert json.loads(run.stdout) == list(texts.values())


def test_several_warnings_do_not_read_as_one_sentence():
	"""In the card of the assistant and in the report, each warning begins with a bullet when there are several, the same
	text in both (the page finds the Spanish of the card by it)."""
	assert report.warnings_line(['give another control']) == 'give another control'
	assert report.warnings_line(['give another control', '', 'the control ring was']) == \
		'• give another control • the control ring was'
	facts = dict(report.item_facts('time_series', {'variable': 'NDVI', 'sensor': 'Modis'}, {'warnings': ['a', 'b']}))
	assert facts['Warnings'] == '• a • b'


def test_the_report_of_the_plugin_does_without_the_spanish_warnings(monkeypatch):
	"""The zip of the QGIS plugin has no warnings_es: the README of a result with warnings must not import it."""
	monkeypatch.setitem(sys.modules, 'monitoreo.warnings_es', None)
	monkeypatch.delattr('monitoreo.warnings_es', raising=False)
	assert report.warnings_line(['one', 'two']) == '• one • two'
