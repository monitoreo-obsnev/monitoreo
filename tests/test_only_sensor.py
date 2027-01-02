"""A variable with a single sensor does not ask for it (catalog.only_sensor), the errors of the command line without the
lines of its usage, and the last steps in its table of anomalies. Without Earth Engine."""

import contextlib
import inspect
import json

import pytest

from monitoreo import assistant, catalog, cli, services
from monitoreo import mcp_server as mcp

REGION = {'wdpa_id': 349125}
PERIOD = ['--region', '349125', '--start', '2001-01-01', '--end', '2024-12-31']


@pytest.mark.parametrize('name, sensor', [('SPEI12', 'SPEIbase'), ('spei12', 'SPEIbase'), ('NDCI', 'Sentinel-2'), ('TCW', 'Landsat'),
                                          ('NDVI', None), ('xqzzt', None), (None, None), ('CSIC/SPEI/2_11', None)])
def test_the_only_sensor_of_a_variable(name, sensor):
	assert catalog.only_sensor(name) == sensor


def test_every_sensor_taken_is_the_only_one():
	for e in catalog.variables():
		only = catalog.only_sensor(e['index'])
		assert only in (None, e['sensor'])


@pytest.mark.parametrize('name, collection, sensor', [
	('CF', 'MODIS/061/MYD09GA', 'Modis'), ('cf', 'COPERNICUS/S2_SR_HARMONIZED', 'Sentinel-2'), ('CF', 'MODIS/061/MOD13Q1', None),
	('SPEI12', 'MODIS/061/MOD13Q1', 'SPEIbase'), ('xqzzt', 'MODIS/061/MYD09GA', None), ('CF', None, None)])
def test_the_sensor_of_a_collection(name, collection, sensor):
	assert catalog.only_sensor(name, collection) == sensor


def test_every_collection_of_a_variable_says_its_sensor():
	for e in catalog.variables():
		assert catalog.only_sensor(e['index'], e['col']) == e['sensor'], (e['index'], e['col'])


def _call(fn, *args, **kwargs):
	sig = inspect.signature(fn)
	args, kwargs = services.with_sensor(sig, args, kwargs)
	return sig.bind_partial(*args, **kwargs).arguments


def test_the_services_take_the_only_sensor():
	got = _call(services.time_series, REGION, 'SPEI12', start='2001-01-01', end='2024-12-31')
	assert got['sensor'] == 'SPEIbase' and got['start'] == '2001-01-01'
	assert _call(services.time_series, REGION, 'NDVI').get('sensor') is None  # several: not chosen for the user
	assert _call(services.time_series, REGION, 'NDVI', 'Modis', other_variable='SPEI12')['other_sensor'] == 'SPEIbase'
	assert 'other_sensor' not in _call(services.time_series, REGION, 'NDVI', 'Modis', other_variable='NDWI')  # that of the first
	assert _call(services.time_series, REGION, 'SPEI12', 'Modis')['sensor'] == 'Modis'  # a wrong one is an error, not changed
	assert 'sensor' not in _call(services.time_series, REGION, collection='CSIC/SPEI/2_11', band='SPEI_12_month')


def test_the_services_take_the_sensor_of_the_collection():
	aqua = 'MODIS/061/MYD09GA'
	assert _call(services.trend_table, REGION, 'CF', collection=aqua)['sensor'] == 'Modis'
	got = _call(services.time_series, REGION, 'NDVI', 'Landsat', other_variable='CF', other_collection=aqua)
	assert got['sensor'] == 'Landsat' and got['other_sensor'] == 'Modis'
	assert _call(services.trend_table, REGION, 'CF', 'Landsat', collection=aqua)['sensor'] == 'Landsat'  # an error, not changed
	assert _call(mcp.trend_table, REGION, 'CF', collection=aqua)['sensor'] == 'Modis'
	assert mcp._source('CF', None, aqua) == {'collection': aqua}
	with pytest.raises(ValueError, match='the catalog has no CF of the collection MODIS/061/MOD13Q1; it has MODIS/061/MOD09GA, MODIS/061/MYD09GA'):
		mcp._source('CF', None, 'MODIS/061/MOD13Q1')


def test_the_command_line_takes_the_sensor_of_the_collection(offline, capsys):
	calls, answer = offline
	answer('time_series', {'rows': [{'region': 'a', 'date': '2003-01-01', 'value': 1, 'n_images': 1}], 'title': 'CF Modis',
	                       'scale': 500, 'unit': '%', 'csv': None, 'chart': None})
	cli.main(['series', 'CF', '--collection', 'MODIS/061/MYD09GA', *PERIOD])
	assert calls[0]['sensor'] == 'Modis' and calls[0]['collection'] == 'MODIS/061/MYD09GA'
	with pytest.raises(SystemExit):
		cli.main(['series', 'CF', '--collection', 'MODIS/061/MOD13Q1', *PERIOD])
	assert 'give the sensor of CF (--sensor): Modis, Sentinel-2, Landsat (the catalog has no CF of' in capsys.readouterr().err


def test_the_mcp_server_names_its_files_with_the_only_sensor(monkeypatch, tmp_path):
	asked = {}

	def series(region, variable, sensor, *a, **k):
		asked.update(variable=variable, sensor=sensor, csv=k['csv'])
		return {'title': 'SPEI12 SPEIbase', 'rows': [], 'chart': None, 'csv': None}
	monkeypatch.setattr(mcp, 'OUTPUT', str(tmp_path))
	monkeypatch.setattr(mcp, '_ready', lambda: None)
	monkeypatch.setattr(services, 'quota_warning', lambda *a, **k: None)
	monkeypatch.setattr(services, 'time_series', series)
	mcp.time_series(REGION, 'SPEI12', start='2001-01-01', end='2024-12-31')
	assert asked['sensor'] == 'SPEIbase' and 'SPEI12_SPEIbase_monthly' in asked['csv']


def test_the_assistant_takes_the_only_sensor():
	tools = [{'function': {'name': 'time_series', 'parameters': {'properties': {
		'region': {'type': 'object'}, 'variable': {'type': 'string'}, 'sensor': {'type': 'string'},
		'other_variable': {'type': 'string'}, 'other_sensor': {'type': 'string'}}}}}]
	assert assistant.fix_args('time_series', {'variable': 'SPEI12'}, tools)['sensor'] == 'SPEIbase'
	assert 'sensor' not in assistant.fix_args('time_series', {'variable': 'NDVI'}, tools)
	got = assistant.fix_args('time_series', {'variable': 'NDVI', 'sensor': 'Modis', 'other_variable': 'SPEI12'}, tools)
	assert got['other_sensor'] == 'SPEIbase'
	tools[0]['function']['parameters']['properties']['collection'] = {'type': 'string'}
	got = assistant.fix_args('time_series', {'variable': 'CF', 'collection': 'MODIS/061/MYD09GA'}, tools)
	assert got['sensor'] == 'Modis' and got['collection'] == 'MODIS/061/MYD09GA'


def test_the_true_colour_takes_the_only_sensor(monkeypatch):
	monkeypatch.setattr(mcp, '_ready', lambda: None)
	monkeypatch.setattr(services, 'quota_warning', lambda *a, **k: None)
	monkeypatch.setattr(services, 'rgb_map', lambda region, variable, sensor, *a, **k: {'title': f'{variable} {sensor}'})
	assert 'TCW Landsat' in str(mcp.rgb_map(REGION, 'TCW', start='2024-06-01', end='2024-06-30', quick=True))
	with pytest.raises(Exception, match='give the sensor of NDVI'):
		mcp.rgb_map(REGION, 'NDVI', start='2024-06-01', end='2024-06-30', quick=True)


def test_the_readme_says_the_series_starts_with_the_reference_only_if_it_does():
	from monitoreo import report
	args = {'region': REGION, 'variable': 'LSWI', 'sensor': 'Landsat', 'start': '1985-06-01', 'end': '2026-12-31', 'step': 'annual'}
	reference = ['1985-01-01', '2014-12-31']
	said = lambda start: dict(report.item_facts('anomalies', args, {'reference': reference, 'start': start}))['Reference']  # noqa: E731
	assert 'starts with it' not in said('1985-06-01') and 'starts with it, on 1985-01-01' in said('1985-01-01')


@pytest.fixture
def offline(monkeypatch):
	"""The command line without Earth Engine: the calls of its services."""
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'project')
	monkeypatch.setattr(services, 'quota_warning', lambda *a, **k: None)
	monkeypatch.setattr(cli, '_before_earth_engine', lambda fn: contextlib.nullcontext())
	calls = []

	def answer(name, res):
		monkeypatch.setattr(services, name, lambda *a, **k: calls.append(k) or res)
	return calls, answer


def test_the_command_line_takes_the_only_sensor(offline, capsys):
	calls, answer = offline
	answer('time_series', {'rows': [{'region': 'a', 'date': '2001-01-01', 'value': 1, 'n_images': 1}], 'title': 'SPEI12 SPEIbase',
	                       'scale': 50000, 'unit': '', 'csv': None, 'chart': None})
	cli.main(['series', 'SPEI12', *PERIOD])
	assert calls[0]['sensor'] == 'SPEIbase'


def test_an_error_of_the_command_line_has_no_usage(capsys):
	for argv, last in ((['series', 'NDVI', *PERIOD], 'see monitoreo series --help'), (['seris'], 'see monitoreo --help'),
	                   (['series', 'NDVI'], 'see monitoreo series --help')):
		with pytest.raises(SystemExit) as error:
			cli.main(argv)
		lines = capsys.readouterr().err.splitlines()
		assert error.value.code == 2 and len(lines) == 2 and lines[1] == last, lines
		assert ': error: ' in lines[0]


def _anomalies(years, regions=('Cabañeros',), episodes=(), season=None, csv=None, empty=0):
	rows = [{'region': g, 'date': f'{y}-06-01', 'value': None if y > years[-1] - empty else 0.2, 'reference_mean': 0.25,
	         'reference_std': 0.1, 'reference_n': 30, 'z': -0.5, 'p_value': 0.6, 'in_reference': True, 'coverage': 1}
	        for g in regions for y in years]
	return {'rows': rows, 'episodes': list(episodes), 'summary': {g: {'steps': len(years), 'steps_with_z': len(years),
	        'negative_steps': 0, 'positive_steps': 0} for g in regions}, 'threshold': 1.5, 'step': 'annual', 'csv': csv,
	        'episodes_csv': csv, 'chart': None, 'scale': 30, 'title': 'z', 'episode_maps': [], 'season': season}


ARGS = ['anomalies', 'LSWI', '--sensor', 'Landsat', *PERIOD, '--step', 'annual', '--season', '06-01', '08-31']


def test_the_anomalies_print_their_last_steps_without_an_episode(offline, capsys):
	_, answer = offline
	answer('anomalies', _anomalies(range(1985, 2027)))
	cli.main(ARGS)
	out = capsys.readouterr().out
	assert all(f' {y} ' in out for y in range(2017, 2027)) and ' 2016 ' not in out
	assert 'The last 10 of 42 steps: give --csv FILE for all of them' in out
	assert 'No episode with |z| ≥ 1.5' in out


def test_the_last_steps_of_each_region(offline, capsys):
	_, answer = offline
	answer('anomalies', _anomalies(range(2010, 2027), ('a', 'b'), csv='x.csv', empty=2, season=['10-01', '06-30']))
	cli.main(ARGS)
	out = capsys.readouterr().out
	assert 'The last 10 of 15 steps of each region: the others are in the CSV' in out
	assert out.count('2023-24') == 2 and '2025-26' not in out  # the seasons after the last image have no value
	answer('anomalies', _anomalies(range(2020, 2025)))
	cli.main(ARGS)
	out = capsys.readouterr().out
	assert 'The last' not in out and ' 2020 ' in out
	cli.main([*ARGS, '--json'])
	assert len(json.loads(capsys.readouterr().out)['rows']) == 5
