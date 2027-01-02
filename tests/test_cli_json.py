"""The command line: --json (the tables of a command as JSON on the standard output, unrounded, the rest on the standard
error), and the errors of the arguments before connecting to Earth Engine (a region, a date, a metric, a statistic, a
variable or a sensor that is not in the catalog): without Earth Engine, the connection faked to fail the test."""

import json
import sys

import pytest

from monitoreo import cli, services

REGION = json.dumps({'bbox': [-3.5, 37.0, -3.4, 37.1]})
DATES = ['--start', '2018-01-01', '--end', '2022-12-31']
SOURCE = ['NDVI', '--sensor', 'Sentinel-2']


@pytest.fixture
def no_connection(monkeypatch):
	"""The run before Earth Engine (which tests/conftest.py turns off), and services.init that fails the test: the
	command had to stop before connecting."""
	def init(*a, **k):
		raise AssertionError('connected to Earth Engine')
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', True)
	monkeypatch.setattr(services, 'init', init)


@pytest.fixture
def connected(monkeypatch):
	"""services.init faked (the services are faked too)."""
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')


@pytest.mark.parametrize('argv, error', [
	(['series', *SOURCE, '--region', '{"foo": 1}', *DATES], 'give one region'),
	(['series', *SOURCE, '--region', '{"bbox": [1, 2, 3]}', *DATES], 'bbox is [west, south, east, north]'),
	(['series', *SOURCE, '--region', REGION, '--start', '2021-01-01', '--end', '2020-12-31'], 'the end is before'),
	(['series', *SOURCE, '--region', REGION, '--start', '2020-13-01', '--end', '2020-12-31'], 'month must be'),
	(['series', *SOURCE, '--region', REGION, *DATES, '--metric', 'foo'], 'unknown metric foo'),
	(['series', *SOURCE, '--region', REGION, *DATES, '--stat', 'foo'], "unknown statistic of the region stat='foo'"),
	(['series', *SOURCE, '--region', REGION, *DATES, '--stat', 'days'], 'unknown statistic of the region'),
	(['trend', 'NDVI', '--sensor', 'Foo', '--region', REGION, *DATES], 'NDVI with sensor Foo is not in the catalog'),
	(['anomalies', *SOURCE, '--region', REGION, '--start', '2020-01-01', '--end', '2020-12-31'], 'fewer than 3 years'),
	(['recovery', *SOURCE, '--region', REGION, *DATES, '--event', '2030-01-01'], 'is not inside the period'),
	(['transect', *SOURCE, '--line', '[[1, 2]]', *DATES], 'a line has two points or more'),
	(['areas', '--region', REGION, '--landcover', 'FOO'], "unknown land cover map 'FOO'"),
	(['burnt', '--region', '[1, 2]'], 'give the region as a dictionary'),
	(['burnt', '--region', '{"bbox": [1, 2, 3]}'], 'bbox is [west, south, east, north]'),
])
def test_the_errors_of_the_arguments_before_earth_engine(argv, error, no_connection, capsys):
	with pytest.raises(SystemExit) as e:
		cli.main(argv)
	assert str(e.value.code).startswith('ERROR: ') and error in str(e.value.code), e.value.code
	assert capsys.readouterr().out == ''  # what the run without Earth Engine printed is dropped


def test_a_valid_command_connects(monkeypatch):
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', True)
	"""With valid arguments, the run without Earth Engine stops at its first request to Earth Engine (even one that the
	services catch), and the command connects and computes."""
	done = []

	def init(*a, **k):
		done.append('init')
		import ee
		monkeypatch.setattr(ee.data, 'is_initialized', lambda: True)  # connected: what it asks, it gets
	monkeypatch.setattr(services, 'init', init)

	def series(region, **kw):
		import ee
		if not ee.data.is_initialized():
			try:
				ee.Number(1).getInfo()  # without connecting: an error of Earth Engine, caught here
			except Exception:  # noqa: BLE001
				raise ValueError('a message after a request to Earth Engine: not one of the arguments') from None
		done.append('computed')
		return {'rows': [], 'title': 't', 'unit': '', 'scale': 10.0, 'csv': None, 'chart': None, 'step': 'monthly',
		        'references': [], 'credits': [], 'manual': []}
	monkeypatch.setattr(services, 'time_series', series)
	cli.main(['series', *SOURCE, '--region', REGION, *DATES])
	assert done == ['init', 'computed']  # once: the run before Earth Engine stopped at its request


def _fake(monkeypatch, name, result):
	calls = []

	def call(*args, **kw):
		calls.append(kw)
		return result
	monkeypatch.setattr(services, name, call)
	return calls


def test_json_prints_the_tables_unrounded(monkeypatch, capsys, connected):
	"""A command that ends without asking Earth Engine (here, the service faked) runs once; with --json its tables go to
	the standard output as JSON, with the values as computed, and the rest to the standard error."""
	rows = [{'SITE_ID': 1, 'NAME': 'Sierra Nevada', 'DESIG': 'National Park', 'COUNTRY': 'Spain', 'ISO3': 'ESP',
	         'REP_AREA': 859.08123456}]
	calls = _fake(monkeypatch, 'find_protected_areas', rows)
	cli.main(['parks', 'Sierra Nevada', '--json'])
	out = capsys.readouterr()
	assert json.loads(out.out) == {'rows': rows} and len(calls) == 1
	cli.main(['parks', 'Sierra Nevada'])
	plain = capsys.readouterr().out
	assert '859.1' in plain and '859.08123456' not in plain  # without --json, 4 digits in columns


def test_json_of_the_anomalies_has_the_steps_and_the_episodes(monkeypatch, capsys, connected):
	res = {'rows': [{'region': 'r', 'date': '2020-01-01', 'value': 0.5, 'reference_mean': 0.4, 'reference_std': 0.05,
	                 'reference_n': 3, 'z': 2.0}, {'region': 'r', 'date': '2020-02-01', 'value': float('nan'),
	                                               'reference_mean': 0.4, 'reference_std': 0.05, 'reference_n': 3,
	                                               'z': None}],
	       'episodes': [], 'summary': {'r': {'steps': 2, 'steps_with_z': 1, 'negative_steps': 0, 'positive_steps': 1}},
	       'threshold': 1.5, 'csv': None, 'episodes_csv': None, 'chart': None, 'title': 't', 'scale': 10.0,
	       'references': [], 'credits': [], 'manual': []}
	_fake(monkeypatch, 'anomalies', res)
	cli.main(['anomalies', *SOURCE, '--region', REGION, *DATES, '--json'])
	out = capsys.readouterr()
	got = json.loads(out.out)
	assert got['episodes'] == [] and got['rows'][0]['z'] == 2.0 and got['rows'][1]['value'] is None  # NaN: null
	assert list(got['rows'][0]) == services.ANOMALY_COLUMNS
	assert 'r: 1 of 2 steps with z' in out.err


def test_json_names_the_tables_of_the_burn_severity(monkeypatch, capsys, connected):
	res = {'index': 'RdNBR', 'classes': [{'region': 'r', 'class': 1, 'label': 'Low', 'rdnbr_min': 69.0,
	                                      'rdnbr_max': 315.0, 'ha': 12.345}],
	       'burned_ha': {'r': 12.345}, 'stats': [{'region': 'r', 'mean': 100.123456}], 'title': 't', 'scale': 30.0,
	       'csv': None, 'file': None, 'references': [], 'credits': [], 'manual': []}
	_fake(monkeypatch, 'burn_severity', res)
	cli.main(['burn', '--region', REGION, '--start', '2019-06-01', '--end', '2019-08-31', '--other-start',
	          '2020-06-01', '--other-end', '2020-08-31', '--index', 'RdNBR', '--json'])
	got = json.loads(capsys.readouterr().out)
	assert got['classes'][0]['ha'] == 12.345 and got['stats'][0]['mean'] == 100.123456


@pytest.mark.parametrize('command', cli.JSON_COMMANDS)
def test_json_in_the_help_of_the_commands_with_tables(command, capsys):
	with pytest.raises(SystemExit):
		cli.main([command, '--help'])
	assert '--json' in capsys.readouterr().out


def test_no_json_in_the_commands_without_tables_nor_files(capsys):
	with pytest.raises(SystemExit):
		cli.main(['info', 'NDVI', '--json'])
	assert 'unrecognized arguments: --json' in capsys.readouterr().err


@pytest.mark.parametrize('command', cli.FILE_COMMANDS)
def test_json_in_the_help_of_the_commands_that_write_files(command, capsys):
	with pytest.raises(SystemExit):
		cli.main([command, '--help'])
	assert '"files"' in capsys.readouterr().out


def test_json_of_the_files_written(monkeypatch, capsys, connected):
	"""image --json: the file written, its README, parameters, warnings and references (their texts), as JSON."""
	res = {'file': 'x.tif', 'name': 'NDVI', 'grid': {'width': 2, 'height': 3}, 'resolution': 10.0, 'images': 4,
	       'unit': '[unitless]', 'min': 0.1, 'max': float('nan'), 'readme': 'x.README.txt',
	       'parameters': 'x.parameters.json', 'warnings': ['few images'], 'credits': ['Copernicus'],
	       'references': [{'text': 'Rouse et al. (1974)', 'doi': None}], 'manual': [], 'classes': None}
	_fake(monkeypatch, 'download_image', res)
	cli.main(['image', *SOURCE, '--region', REGION, *DATES, '--out', 'x.tif', '--json'])
	out = capsys.readouterr()
	got = json.loads(out.out)
	assert got == {'files': [{'file': 'x.tif', 'name': 'NDVI', 'readme': 'x.README.txt', 'parameters': 'x.parameters.json',
	                          'unit': '[unitless]', 'min': 0.1, 'resolution': 10.0, 'warnings': ['few images'],
	                          'references': ['Rouse et al. (1974)'], 'credits': ['Copernicus']}]}
	assert 'x.tif: NDVI' in out.err


def test_the_warnings_of_the_dates_after_connecting(monkeypatch, capsys):
	"""The warnings of the run before Earth Engine (here, a period that begins before the first image of Sentinel-2)
	are not remembered: the run connected gives them, once."""
	import warnings
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', True)
	monkeypatch.setattr(services, 'init', lambda *a, **k: print('CONNECTED', file=sys.stderr))
	with warnings.catch_warnings():
		warnings.simplefilter('default')  # each warning once per place, as Python shows them
		with pytest.raises(SystemExit, match='Earth Engine client library not initialized'):  # connected (faked): its first request fails
			cli.main(['series', *SOURCE, '--region', REGION, '--start', '2016-01-01', '--end', '2018-12-31'])
	err = capsys.readouterr().err
	assert 'CONNECTED' in err and err.count('2017-03-28') == 1 and \
		err.index('2017-03-28') > err.index('CONNECTED'), err


def test_the_boxes_that_the_regions_take():
	"""A bbox is four numbers, the south below the north; across the antimeridian (west > east), or beyond the world
	(the extent of a map of QGIS zoomed out), as before."""
	from monitoreo import areas
	for box in ([179, -17, -179, -16], [-200, -100, 200, 100], [-3.5, 37, -3.4, 37.1]):
		assert areas.check({'bbox': box}) == 'bbox'
	for box in ([1, 2, 3], 'x', [0, 10, 1, 5]):
		with pytest.raises(ValueError, match='bbox is'):
			areas.check({'bbox': box})


def test_json_takes_the_numbers_of_numpy():
	import numpy as np
	assert cli._plain(np.int64(3)) == 3 and cli._plain(np.float32(np.nan)) is None and cli._plain(np.bool_(True)) is True
	assert cli._plain([np.float64(1.5), {'a': np.inf}]) == [1.5, {'a': None}]


def test_the_services_that_write_files_keep_their_signature():
	"""The services of the commands with --json, which note the files they write, keep their arguments: monitoreo run
	reads them for its outputs (--out)."""
	import inspect
	from monitoreo import services
	wrapped = cli._FilesWritten(services)
	for name in ('time_series', 'download_image', 'anomalies', 'download_comparison'):
		assert inspect.signature(getattr(wrapped, name)) == inspect.signature(getattr(services, name))


def test_json_of_the_recovery_has_every_column_and_the_checks_of_the_control(monkeypatch, capsys, connected):
	"""recovery --json: every column of the CSV (services.RECOVERY_COLUMNS) and the tables pre_fit, gaps, placebo and
	ring, by pair; a pair without null events has no entry in placebo (not a null)."""
	row = {c: None for c in services.RECOVERY_COLUMNS} | {'series': 'difference', 'region': 'a', 'impact': -0.1,
	                                                      'minimum_effect': 0.05}
	fit = {'r': 0.5, 'difference_sd': 0.02, 'trend': {'sen_per_year': 0.0, 'p_value': 0.9}}
	gaps = {'affected': 0.1, 'control': 0.1, 'union': 0.15}
	null = {'difference': {'n': 2, 'events': ['2010-04-25', '2011-04-25'],
	                       'metrics': {'impact_mad': {'observed': -3.0, 'p_value': 0.3},
	                                   'RRT_years': {'percentile': 50.0}}}}
	res = {'rows': [row], 'affected': 'a', 'control': 'c', 'csv': None, 'chart': None, 'title': 't', 'scale': 250.0,
	       'references': [], 'credits': [], 'manual': [], 'ring': {'ha': 10.0, 'where': [{'x': 1}]},
	       'pairs': [{'affected': 'a', 'control': 'c', 'pre_fit': fit, 'gaps': gaps, 'placebo': null},
	                 {'affected': 'b', 'control': 'c', 'pre_fit': fit, 'gaps': gaps, 'placebo': None}]}
	_fake(monkeypatch, 'recovery_metrics', res)
	cli.main(['recovery', *SOURCE, '--region', REGION, *DATES, '--event', '2017-04-25', '--json'])
	got = json.loads(capsys.readouterr().out)
	assert list(got['rows'][0]) == services.RECOVERY_COLUMNS and got['rows'][0]['impact'] == -0.1
	assert list(got['pre_fit']) == ['a | c', 'b | c'] and got['gaps']['a | c']['union'] == 0.15
	assert list(got['placebo']) == ['a | c'] and got['ring'] == {'ha': 10.0}
