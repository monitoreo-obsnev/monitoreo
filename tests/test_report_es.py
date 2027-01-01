"""The printable report in Spanish (monitoreo.report with lang='es', monitoreo.report_es): every fact, method, header and
fixed text has its translation, the numbers have a decimal comma and the report in English does not change. Offline.

    python -m pytest tests/test_report_es.py
"""

import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'src'))

from monitoreo import assistant, maps, report, report_es, variable  # noqa: E402

BOX = [-3.4, 37, -3.2, 37.1]
NDVI = {'variable': 'NDVI', 'sensor': 'Modis', 'start': '2003-01-01', 'end': '2020-12-31', 'region': BOX}
OTHER = {'other_start': '2021-01-01', 'other_end': '2023-12-31'}
S2 = {**NDVI, 'sensor': 'Sentinel-2', 'start': '2018-01-01'}
LANDSAT = {**NDVI, 'sensor': 'Landsat'}
FIRE = {'region': BOX, 'start': '2021-06-01', 'end': '2021-08-01', 'other_start': '2021-10-01', 'other_end': '2021-12-01'}
EVENT = {**NDVI, 'event': '2010-08-01'}
TERRACLIMATE = {'collection': 'IDAHO_EPSCOR/TERRACLIMATE', 'band': ['aet', 'def'], 'band_reducer': 'sum', 'band_scale': 0.1,
                'region': BOX, 'start': '2003-01-01', 'end': '2020-12-31'}
FDR = {'q': 0.1, 'm': 12345, 'significant': 1234, 'p_star': 0.0123}
CALLS = [
	('time_series', {**NDVI, 'step': 'monthly', 'season': ['02-01', '04-30'], 'min_coverage': 0.5, 'stat': 'median'}, {}),
	('time_series', {**NDVI, 'step': '16-day', 'doy': True, 'interannual': 'median', 'ylim': [0.1, 0.9]}, {}),
	('time_series', {**NDVI, 'step': 'daily', 'doy': True, 'interannual': 'mean'}, {}),
	('time_series', {**NDVI, 'doy': True}, {}),
	('time_series', {**NDVI, 'variable': 'NDSI', 'doy': True, 'other_variable': 'NDVI'}, {}),
	('time_series', {**NDVI, 'variable': 'SCD', 'metric': 'days', 'step': 'daily'}, {}),
	('time_series', {**NDVI, 'ring': {'gap': 150, 'width': 1500}},
	 {'ring': {'match': {'ELEVATION': [1200, 1800.5]}, 'pixels': 40, 'scale': 250, 'excluded': [{'effis_id': 7}]}}),
	('image_count', {**NDVI, 'step': 'monthly'}, {}),
	('region_stats', {**NDVI, 'temporal': 'monthly', 'interannual': 'mean', 'metric': 'p90'}, {'scale': 1234.5}),
	('region_stats', {'variable': 'ELEVATION', 'region': BOX}, {}),
	('region_stats', {**NDVI, 'zones': {'variable': 'ELEVATION', 'breaks': [1000, 2000]}}, {}),
	('region_stats', {**NDVI, 'zones': {'variable': 'NDVI', 'breaks': [0.2, 0.4], 'period': ['2003-01-01', '2010-12-31']}}, {}),
	('region_stats', {**NDVI, 'zones': {'landcover': 'WorldCover'}}, {}),
	('region_stats', {**NDVI, 'zones': {'variable': 'ECOREGION', 'sensor': 'RESOLVE'}}, {}),
	('region_stats', {'variable': 'ECOREGION', 'sensor': 'RESOLVE', 'region': BOX}, {}),
	('region_stats', {'variable': 'ECOREGION', 'sensor': 'RESOLVE', 'region': BOX, 'zones': {'landcover': 'CORINE'}}, {}),
	('map_layer', S2, {'min': 0.12, 'max': 0.63, 'images': 1234, 'stretch': {
		'method': 'percentiles', 'percentiles': [1, 99], 'over': 'region', 'text': 'stretched between the percentiles'}}),
	('map_layer', {**NDVI, 'where': {'variable': 'ELEVATION', 'min': 1000}}, {}),
	('map_layer', {**NDVI, 'where': {'variable': 'ELEVATION', 'min': 1000, 'max': 2000}}, {}),
	('map_layer', {**NDVI, 'where': {'landcover': 'CORINE', 'exclude': ['water', 'built']}}, {}),
	('map_layer', {**NDVI, 'where': {'landcover': 'WorldCover', 'include': ['trees']}}, {}),
	('map_layer', {**LANDSAT, 'quality': {'harmonize': True, 'topographic': True, 'landsat7': 'gap'}}, {}),
	('map_layer', {**LANDSAT, 'quality': {'landsat7': True}}, {}),
	('map_layer', {'variable': 'ECOREGION', 'sensor': 'RESOLVE', 'region': BOX},
	 {'classes': [{'value': i, 'label': f'{i}', 'color': 'fff'} for i in range(14)]}),
	('map_layer', TERRACLIMATE, {}),
	('map_layer', {'image': 'USGS/SRTMGL1_003', 'band': 'elevation', 'terrain': 'slope', 'region': BOX}, {}),
	('map_layer', {'image': 'users/a/b', 'band': 'c', 'categorical': True, 'region': BOX}, {}),
	('trend_table', {**NDVI, 'test': 'hamed-rao'}, {}),
	('trend_table', {**NDVI, 'test': 'tfpw', 'deseasonalize': True}, {}),
	('trend_map', {**NDVI, 'step': 'monthly', 'part': 2, 'fdr': 0.1}, {'fdr': FDR}),
	('trend_map', {**NDVI, 'step': '16-day', 'part': 3, 'fdr': 0.1}, {'fdr': {'m': 10, 'min_q': 0.27}}),
	('trend_map', {**NDVI, 'alpha': 0.05}, {'none_significant': {'pixels': 10}}),
	('compare_map', {**NDVI, **OTHER, 'z': True, 'fdr': 0.05}, {'fdr': FDR}),
	('compare_map', {**NDVI, **OTHER, 'z': True, 'detrend': True}, {}),
	('compare_series', {**NDVI, **OTHER}, {}),
	('anomalies', {**NDVI, 'reference': ['2003-01-01', '2015-12-31'], 'threshold': 2}, {}),
	('recovery_metrics', {**EVENT, 'affected': 'a', 'control': 'b'}, {}),
	('recovery_metrics', {**EVENT, 'pairs': [['a', 'b'], ['c', 'd']], 'direction': 'decrease'}, {}),
	('recovery_map', EVENT, {'summary': {'pixels': 12345, 'recovered_share': 0.45}}),
	('breaks_map', {**LANDSAT, 'min_magnitude': 0.05, 'max_duration': 3, 'sort': 'newest', 'change_years': [2005, 2020]},
	 {'summary': {'pixels': 300, 'modelled': 1000, 'pixel_ha': 0.36, 'abrupt': 200, 'gradual': 100, 'in_a_gap': 20, 'starts': [
		 {'years': '2011-2013', 'pixels': 20, 'abrupt': 10, 'gradual': 10}, {'years': '2016', 'pixels': 280, 'abrupt': 190, 'gradual': 90}]}}),
	('breaks_map', LANDSAT, {}),
	('timelapse', NDVI, {'min': 0, 'max': 1, 'n_frames': 18, 'fps': 2, 'frames': [{'images': 0}]}),
	('area_by_class', {'landcover': 'WorldCover', 'region': BOX}, {}),
	('area_by_class', {'landcover': 'CORINE', 'region': BOX}, {}),
	('area_by_class', {'landcover': 'MODIS', 'region': BOX}, {}),
	('area_by_class', {'landcover': 'DynamicWorld', 'region': BOX, 'year': 2018, 'other_year': 2023},
	 {'changed_ha': {'a': 1234.5, 'b': 3}, 'unchanged_ha': {'a': 1, 'b': 2}}),
	('area_by_class', {**NDVI, 'breaks': [0.2, 0.4]}, {}),
	('area_by_class', {**NDVI, 'trend': True}, {}),
	('area_by_class', {'variable': 'ECOREGION', 'sensor': 'RESOLVE', 'region': BOX}, {}),
	('transect', {**NDVI, 'line': [[-3.4, 37], [-3.2, 37.1]]}, {'length_m': 21234.5, 'spacing': 250}),
	('transect', {**NDVI, 'line': [[-4, 36.2], [-3.5, 36.3]]}, {'length_m': 45000, 'spacing': 250, 'rows': [{'distance_m': 0}]}),
	('map_figure', NDVI, {}), ('rgb_map', S2, {'min': 0.01, 'max': 0.3}), ('download_rgb', S2, {}),
	('burn_severity', FIRE, {'burned_ha': {'a': 1234.5}, 'perimeter_ha': {'a': 7166.7}, 'perimeter_patches': {'a': 26},
	                         'burned_min': 0.1, 'min_ha': 1, 'perimeter_kept': 'the largest patch', 'offset': 0.0123}),
	('burn_severity', {**FIRE, 'index': 'RdNBR'},
	 {'burned_ha': {'a': 1.5}, 'stats': [{'median': 0.51, 'p10': 0.1, 'p90': 0.9}]}),
	('burn_severity', {**FIRE, 'index': 'RBR'}, {}),
	('download_image', NDVI, {'grid': {'width': 1234, 'height': 200, 'crs': 'EPSG:4326'}, 'resolution': 500,
	                          'native_resolution': 250}),
	('download_trend', NDVI, {}), ('download_comparison', {**NDVI, **OTHER}, {}),
	('download_variables', {'area': BOX, 'recipe': {'variables': [{'index': 'NDVI', 'sensor': 'Modis', 'metric': ['mean', 'p90']},
	                                                              {'image': 'USGS/SRTMGL1_003', 'band': 'elevation'}],
	                                                'period': ['2003-01-01', '2020-12-31'], 'season': ['02-01', '04-30']}},
	 {'grids': {'study': {'width': 10, 'height': 20, 'resolution': 30, 'mb_per_variable': 1.5}}, 'pending': [1, 2]}),
]
ENGLISH = re.compile(r'\b(the|of|and|with|without|each|from|to|only|where|is|are|between|years?|pixels|month|values?|period|by|at|'
                     r'or|images?|days?|scenes?|more|less|than|its|given|decrease|patches|points)\b')
# facts whose text is a name, the same in both languages
SAME = {'φ', 'Variable', 'Variables', 'Sensor', 'z', 'p', 'CV (%)', 'P5', 'P10', 'P25', 'P75', 'P90', 'P95', 'GeoTIFF', 'Landsat 7', 'LandTrendr'}


@pytest.mark.parametrize('n', range(len(CALLS)), ids=[f'{t}-{i}' for i, (t, _, _) in enumerate(CALLS)])
def test_no_fact_stays_in_english(n):
	tool, args, result = CALLS[n]
	facts = report.item_facts(tool, args, result)
	assert facts
	for name, text in facts:
		es_name, es_text = report_es.fact(name, text, args, result)
		assert es_name != name or name in SAME, name
		if name == 'Classes of the land cover map':  # the names of the classes stay as in the map
			es_text = es_text.split(':')[0]
		assert not ENGLISH.search(re.sub('«.+?»', '', es_text)), (name, es_text)  # not the names of the bands
		if name not in report_es.NUMBERS and name != 'Method':  # no decimal point left between digits
			assert not re.search(r'(?<![\w/.])\d+\.\d+(?![\w/.])', es_text), (name, es_text)


def test_every_method_and_header_has_its_spanish():
	assert set(report_es.METHODS) == set(report.METHODS)
	for key, english in report.METHODS.items():
		assert report_es.method(english) == report_es.METHODS[key] and not ENGLISH.search(report_es.METHODS[key]), key
	for _, columns in report.TABLES.values():
		for _, name in columns:
			name = name.format(u=' (days)', uy=' (days per year)')
			assert report_es.label(name) != name or name in SAME, name
	for name in report.METHOD_FACTS:
		assert name in report_es.LABELS, name


def test_the_long_text_of_landsat_keeps_its_numbers():
	text = report_es.fact('Landsat 5 and 7 harmonized', variable.HARMONIZE_TEXT)[1]
	numbers = re.findall(r'\d\.\d{4}', variable.HARMONIZE_TEXT)
	assert [n.replace('.', ',') for n in numbers] == re.findall(r'\d,\d{4}', text) and len(numbers) == 24


def test_the_cells_and_the_numbers():
	assert [report_es.cell(x) for x in ('1,234', '12,345', '-0.0043', '1.2e-05', 'yes', 'February', 'days 177-192',
	                                    '0.2 to 0.4', 'below 1,000 m', '2 or more', 'clouds, snow', 'Granada', '–')] == \
		['1234', '12\u202f345', '-0,0043', '1,2e-05', 'sí', 'febrero', 'días 177-192', '0,2 a 0,4', 'menos de 1000 m', '2 o más',
		 'nubes, nieve', 'Granada', '–']


def test_the_names_of_the_regions_and_the_small_numbers_stay():
	assert report_es.cell('2e-06') == '2e-06' and report_es.cell('-1e-05') == '-1e-05' and report_es.number('+0.5') == '+0,5'
	columns, rows = report_es.table((['Region', 'Value'], [[n, '1,234.5'] for n in ('18087', '1.10', 'Water', 'May', '2 to 3')]))
	assert [r[0] for r in rows] == ['18087', '1.10', 'Water', 'May', '2 to 3'] and rows[0][1] == '1234,5'
	assert report_es.fact('Burned area', 'Plot 1.5: 1,234 ha; Plot 2: 0.5 ha')[1] == 'Plot 1.5: 1234 ha; Plot 2: 0,5 ha'
	assert report_es.fact('Changed (Plot 1.5)', '1,234 ha; unchanged 2.5 ha') == \
		('Superficie que cambió (Plot 1.5)', '1234 ha; sin cambios 2,5 ha')
	assert report_es.fact('RdNBR, median (percentiles 10 to 90)', 'Plot 1.5: 0.5 (0.1 to 0.9)')[1] == 'Plot 1.5: 0,5 (0,1 a 0,9)'
	assert report_es.fact('Areas', 'x', {'pairs': [['Fire and Ice', 'b']]})[1].endswith(': Fire and Ice y b')


def _items():
	stretch = {'method': 'percentiles', 'percentiles': [1, 99], 'over': 'region', 'text': 'stretched between percentiles'}
	png = 'data:image/png;base64,AA=='
	return [
		{'tool': 'trend_table', 'args': {**NDVI, 'step': 'monthly'}, 'title': 'Trend of NDVI', 'title_es': 'Tendencia del NDVI',
		 'result': {'unit': '', 'trends': [{'label': 'February', 'n': 18, 'slope': -0.0043, 'tau': 0.1, 'p_value': 0.49,
		                                    'significant': False}]}},
		{'tool': 'map_layer', 'args': NDVI, 'image': png,
		 'result': {'min': 0.12, 'max': 0.63, 'palette': ['ffffff', '000000'], 'stretch': stretch}},
		{'tool': 'burn_severity', 'args': FIRE, 'image': png,
		 'result': {'bands': ['dnbr', 'severity'], 'classes': [{'label': 'Low severity', 'dnbr_min': 0.1, 'dnbr_max': 0.27, 'ha': 1234.5}]}},
		{'tool': 'anomalies', 'args': NDVI,
		 'result': {'threshold': 1.5, 'episodes': [], 'rows_note': 'the latest 120 of 500 steps: all of them in the CSV',
		            'rows': [{'date': '2003-01-01', 'value': 0.5, 'z': 1.2}] * 50}},
	]


def test_the_report_in_spanish(tmp_path):
	text = open(report.write(_items(), str(tmp_path / 'r.html'), question='¿Baja el NDVI?', shared=True, lang='es'),
	            encoding='utf-8').read()
	for piece in ('<html lang="es">', '<h1>Informe de MonitorEO</h1>', 'Pregunta:', 'Datos y métodos', '4 resultados',
	              'calculado en Google Earth Engine con la cuenta compartida', '1. Tendencia del NDVI', '2. Mapa de NDVI',
	              'Referencias', 'Cómo citar MonitorEO', 'Imprimir o guardar como PDF', '-0,0043', 'febrero', '<td>no</td>',
	              '<span>0,12</span>', 'percentiles 1 y 99', 'Severidad baja (dNBR 0,1 a 0,27)', '1234', 'Ningún episodio',
	              'Tabla de 50 filas: en el anexo (tabla 4). (los últimos 120 de 500 pasos', 'Anexo: tablas completas',
	              'NDVI: índice de vegetación de diferencia normalizada', 'wiki/Conceptos#ndvi', 'Para reproducirlo en Python', 'import monitoreo.services as mo'):
		assert piece in text, piece
	body = re.sub(r'<style>.*?</style>|<code>.*?</code>|<ol class="references">.*?</section>|<footer>.*', '', text, flags=re.S)
	left = [t for t in re.findall(r'>([^<>]+)<', body) if ENGLISH.search(t)]
	assert not left, left


def test_the_legend_of_a_logarithmic_scale_in_spanish():
	stretch = {'method': 'percentiles', 'percentiles': [1, 99], 'over': 'the values of the map over the region', 'log': True}
	drawn = {'min': 0.15, 'max': 2.4, 'palette': ['ffffff', '000000'], 'unit': 'mg/m³', 'stretch': {
		**stretch, 'text': maps.stretch_text(stretch)}}
	text = report._legend(drawn, report_es)
	assert '<i>0,6</i>' in text and '<span>0,15</span>' in text and '2,4' in text and 'en escala logarítmica' in text
	assert not ENGLISH.search(re.sub('<.*?>', ' ', text)), text
	frames = report._legend({**drawn, 'stretch': {**drawn['stretch'], 'log_frames': True}}, report_es)
	assert '0,15 – 2,4' in frames and 'class="bar"' not in frames
	assert '<i>0.6</i>' in report._legend(drawn) and 'on a logarithmic scale' in report._legend(drawn)


def test_the_report_in_english_does_not_change(tmp_path):
	text = open(report.write(_items(), str(tmp_path / 'r.html')), encoding='utf-8').read()
	for piece in ('<html lang="en">', 'MonitorEO report', 'Data and methods', '1. Trend of NDVI', '-0.0043', 'February',
	              '<span>0.12</span>', 'Low severity (dNBR 0.1 to 0.27)', 'Table of 50 rows: in the annex (table 4).'):
		assert piece in text, piece
	with pytest.raises(ValueError, match='language of a report'):
		report.write(_items(), str(tmp_path / 'f.html'), lang='fr')


def test_the_assistant_writes_it_in_the_language_asked_for(tmp_path, monkeypatch):
	monkeypatch.setattr(report, 'FOLDER', str(tmp_path))
	a = assistant.Assistant({})
	a.results = [{'id': 1, **_items()[0]}]
	assert '<html lang="es">' in open(a.write_report('T', lang='es'), encoding='utf-8').read()
	assert '<html lang="en">' in open(a.write_report('U'), encoding='utf-8').read()


@pytest.mark.skipif(not shutil.which('node'), reason='without node')
def test_the_page_in_spanish(tmp_path):
	"""Item texts of the page that stayed in English: the line of a result, the dates of the list Period, the model."""
	page = open(os.path.join(ROOT, 'src', 'monitoreo', 'ui', 'assistant.html'), encoding='utf-8').read()
	dates = page[page.index('const MONTHS_ES'):page.index('const ES = {')] if page.index('const MONTHS_ES') < \
		page.index('const ES = {') else ''
	start = page.index('const ES = {')
	end = page.index('\n}', page.index('function tr(')) + 2
	cases = ['(with its map)', ' (with its map)', '1 Apr 2025 - 30 Apr 2025', 'Claude Sonnet 5.5 of MonitorEO',
	         'Language of the report', 'Create report']
	js = tmp_path / 't.js'
	js.write_text(dates + page[start:end].replace("let uiLang = 'en'", "let uiLang = 'es'") +
	              f'\nconsole.log(JSON.stringify({json.dumps(cases)}.map(tr)))', encoding='utf-8')
	out = subprocess.run(['node', str(js)], capture_output=True, text=True, timeout=60)
	assert not out.returncode, out.stderr
	assert json.loads(out.stdout) == ['(con su mapa)', ' (con su mapa)', '1 abr 2025 - 30 abr 2025',
	                                  'Claude Sonnet 5.5 de MonitorEO', 'Idioma del informe', 'Crear informe']


def test_the_names_of_the_classes_of_the_maps_stay_whole():
	"""A class of a land cover map goes with its code and its name (in the map, or in Spanish for CORINE), and the words of that name are not
	translated one by one («80 Permanent agua bodies»); the broad land covers are."""
	from monitoreo import landcover
	for m in landcover.maps():
		year = landcover.years(m)[-1]
		for code, name in m['names'].items():
			if code not in m['classes']:
				continue
			broad, spanish = ('trees', 'árboles') if m['classes'][code] == 'water' else ('water', 'agua')
			text = 'only where ' + landcover.text({'landcover': m['key'], 'year': year, 'classes': [int(code), broad]})
			out = report_es.fact('Pixels of the region', text)[1]
			name = landcover.class_name(m, code, 'es')  # that in Spanish of CORINE
			assert f'{code} {name}' in out and spanish in out and 'solo donde' in out and '\x00' not in out, (text, out)
	text = 'only where ' + landcover.text({'landcover': 'CORINE', 'year': 2018, 'classes': [312, 222]})
	assert '312 Bosques de coníferas o 222 Frutales y plantaciones de bayas' in report_es.fact('Pixels of the region', text)[1]


def test_the_thousands_of_the_titles():
	"""2,400 m is 2.4 m in Spanish: the titles have the numbers of the rest of the report (2400, and a thin space from 10 000)."""
	high = {**NDVI, 'region': {'point': [-3.3, 37.05], 'buffer': 2500},
	        'where': {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 2400}}
	a = assistant.Assistant.__new__(assistant.Assistant)
	a.names, a.layers = {}, {}
	title = a.titled_es('trend_table', high)  # of the page and of the report
	assert 'ELEVATION ≥ 2400 m' in title and 'Círculo de 2500 m de radio' in title and '2,' not in title
	assert 'ELEVATION ≥ 2400 m' in a.heading_es({'tool': 'map_layer', 'args': high})  # over the map
	assert 'ELEVATION ≥ 2,400 m' in a.titled('trend_table', high) and '2,500 m' in a.titled('trend_table', high)
	item = {'tool': 'trend_table', 'args': high}
	assert 'ELEVATION ≥ 2400 m' in report_es.title(item, 'x') and report_es.title({**item, 'title_es': title}, 'x') == title
	assert dict(report_es.fact(*f, high) for f in report.item_facts('trend_table', high))['Región'].startswith('Círculo de 2500 m')
	for where, spanish in (({'min': 2000, 'max': 2400}, 'ELEVATION 2000 a 2400 m'), ({'max': 12000}, 'ELEVATION ≤ 12\u202f000 m'),
	                       ({'min': 1234.5}, 'ELEVATION ≥ 1234 m')):
		assert report.short_where({'variable': 'ELEVATION', 'sensor': 'Copernicus', **where}, lang='es') == spanish
	assert report.short_where({'variable': 'NDVI', 'sensor': 'Sentinel-2', 'max': 0.35}, lang='es') == 'NDVI ≤ 0,35'
