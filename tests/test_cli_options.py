"""The options of the command line that every command with dates takes (--season), the GeoTIFFs of the trend and of
the comparison on each pixel (trend-map, compare-map), --scale of transect, the closest names of the municipalities of
Spain and the hint of Terra and Aqua of MODIS: without Earth Engine (the services faked)."""

import json

import pytest

from monitoreo import catalog, cli, municipalities, services

REGION = json.dumps({'bbox': [-3.5, 37.0, -3.4, 37.1]})
LINE = json.dumps([[-3.5, 37.0], [-3.4, 37.1]])
DATES = ['--start', '2018-01-01', '--end', '2022-12-31']
# each command with dates and the service it calls
COMMANDS = {
	'series': ('time_series', ['--region', REGION]),
	'trend': ('trend_table', ['--region', REGION]),
	'compare': ('compare_series', ['--region', REGION, '--other-start', '2023-01-01', '--other-end', '2024-12-31']),
	'count': ('image_count', ['--region', REGION]),
	'recovery': ('recovery_metrics', ['--region', REGION, '--event', '2020-07-01', '--ring']),
	'recovery-map': ('recovery_map', ['--region', REGION, '--event', '2020-07-01']),
	'anomalies': ('anomalies', ['--region', REGION]),
	'image': ('download_image', ['--region', REGION, '--out', 'x.tif']),
	'stats': ('region_stats', ['--region', REGION]),
	'transect': ('transect', ['--line', LINE]),
	'figure': ('map_figure', ['--region', REGION, '--out', 'x.png']),
	'timelapse': ('timelapse', ['--region', REGION, '--out', 'x.gif']),
	'areas': ('area_by_class', ['--region', REGION, '--breaks', '0.2,0.4']),
	'trend-map': ('download_trend', ['--region', REGION]),
	'compare-map': ('download_comparison', ['--region', REGION, '--other-start', '2023-01-01', '--other-end',
	                                        '2024-12-31']),
}


@pytest.fixture
def calls(monkeypatch):
	"""The services faked: each records its arguments and refuses (a ValueError: the command line exits with it)."""
	out = {}

	def fake(name):
		def call(*args, **kw):
			out[name] = (args, kw)
			raise ValueError('faked')
		return call
	for name, _ in COMMANDS.values():
		monkeypatch.setattr(services, name, fake(name))
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	return out


@pytest.mark.parametrize('command', sorted(COMMANDS))
def test_every_command_with_dates_takes_the_season(command, calls):
	name, more = COMMANDS[command]
	with pytest.raises(SystemExit):
		cli.main([command, 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--season', '06-01', '09-30', *more])
	assert calls[name][1]['season'] == ['06-01', '09-30'], command
	calls.clear()
	with pytest.raises(SystemExit):
		cli.main([command, 'NDVI', '--sensor', 'Sentinel-2', *DATES, *more])
	assert calls[name][1].get('season') is None, command  # without it, the whole year


def test_the_maps_of_the_trend_and_of_the_comparison(calls):
	with pytest.raises(SystemExit):
		cli.main(['trend-map', 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--region', REGION, '--step', 'monthly',
		          '--part', '7', '--test', 'hamed-rao', '--alpha', '0.05', '--out', 'trend.tif', '--resolution', '100'])
	kw = calls['download_trend'][1]
	assert (kw['step'], kw['part'], kw['test'], kw['alpha'], kw['path'], kw['resolution']) == \
		('monthly', 7, 'hamed-rao', 0.05, 'trend.tif', 100.0)
	assert (kw['variable'], kw['sensor'], kw['metric']) == ('NDVI', 'Sentinel-2', None)  # the service chooses it
	with pytest.raises(SystemExit):
		cli.main(['compare-map', 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--region', REGION, '--other-start',
		          '2023-01-01', '--other-end', '2024-12-31', '--z', '--temporal', 'annual'])
	kw = calls['download_comparison'][1]
	assert kw['z'] is True and (kw['other_start'], kw['other_end'], kw['temporal']) == ('2023-01-01', '2024-12-31',
	                                                                                    'annual')
	assert 'monitoreo trend-map VARIABLE' in cli.__doc__ and 'monitoreo compare-map VARIABLE' in cli.__doc__


def test_the_map_of_the_trend_is_printed(monkeypatch, capsys):
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	monkeypatch.setattr(services, 'download_trend', lambda region, **kw: {
		'file': 'trend.tif', 'name': 'NDVI Sentinel-2 trend', 'grid': {'width': 10, 'height': 12}, 'resolution': 10.0,
		'bands': ['slope', 'tau', 'z', 'p_value', 'intercept', 'n'], 'min': -0.01, 'max': 0.01,
		'unit': '[unitless] / year', 'stretch': {'text': 'p1-p99'}})
	cli.main(['trend-map', 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--region', REGION])
	out = capsys.readouterr().out
	assert 'trend.tif: NDVI Sentinel-2 trend | 10 x 12 pixels of 10 m | bands slope, tau, z, p_value, intercept, n' in out
	assert 'colours of the slope -0.01 to 0.01 [unitless] / year (p1-p99)' in out


def test_the_transect_takes_the_scale(calls):
	with pytest.raises(SystemExit):
		cli.main(['transect', 'NDVI', '--sensor', 'Sentinel-2', *DATES, '--line', LINE, '--scale', '30'])
	assert calls['transect'][1]['scale'] == 30.0


def test_the_closest_names_of_the_municipalities_of_spain(capsys):
	assert [r['ADMIN3_CODE'] for r in municipalities.find('Monachil')] == ['18134']
	assert 'closest' not in municipalities.find('Monachil')[0]
	near = municipalities.find('Monachill')  # a typo: no name contains it
	assert near[0]['ADMIN3_CODE'] == '18134' and near[0]['closest'] is True
	assert municipalities.find('Sevila')[0]['NAME'] == 'Sevilla'
	assert municipalities.find('zzzqqq') == [] and municipalities.find('99999') == []
	cli.main(['units', 'Monachill', '--level', '3'])
	captured = capsys.readouterr()
	assert 'Monachil (Granada)' in captured.out and 'the closest names' in captured.err


def test_terra_and_aqua_are_the_sensor_modis():
	with pytest.raises(KeyError) as e:
		catalog.find('NDVI', 'Aqua')
	assert 'both sensor Modis' in e.value.args[0] and 'MODIS/061/MYD13Q1' in e.value.args[0]
	with pytest.raises(KeyError) as e:
		catalog.find('SCF', 'terra')
	assert 'MODIS/061/MYD10A1' in e.value.args[0]
	with pytest.raises(KeyError) as e:
		catalog.find('NDVI', 'Sentinel')
	assert 'Modis' not in e.value.args[0].split('Options:')[1].replace('NDVI (Modis)', '')
	assert catalog.find('NDVI', 'Modis', 'MODIS/061/MYD13Q1')['col'] == 'MODIS/061/MYD13Q1'


def test_the_assistant_asks_which_of_the_closest_names():
	from monitoreo import assistant
	near = municipalities.find('Monachill')
	assert assistant.units_must_choose(near, 'Monachill')  # one suggestion: not taken as the answer
	assert 'ask the user which one' in assistant.units_text(near) and '"admin3": "18134"' in assistant.units_text(near)
	exact = municipalities.find('Monachil')
	assert not assistant.units_must_choose(exact, 'Monachil')
	assert 'closest' not in assistant.units_text(exact)


def test_the_recovery_map_takes_the_data_of_earth_engine_by_its_id(calls):
	"""recovery-map, as recovery: VARIABLE and --sensor, or --collection and --band (with --band-reducer, --unit...)."""
	with pytest.raises(SystemExit):
		cli.main(['recovery-map', '--collection', 'IDAHO_EPSCOR/TERRACLIMATE', '--band', 'aet,def', '--band-reducer',
		          'sum', '--unit', 'mm', *DATES, '--region', REGION, '--event', '2020-07-01'])
	args, kw = calls['recovery_map']
	assert (kw['collection'], kw['band'], kw['band_reducer'], kw['unit'], kw['event']) == \
		('IDAHO_EPSCOR/TERRACLIMATE', 'aet,def', 'sum', 'mm', '2020-07-01'), kw
	assert 'variable' not in kw and 'sensor' not in kw
	with pytest.raises(SystemExit):
		cli.main(['recovery-map', 'NBR', '--sensor', 'Sentinel-2', *DATES, '--region', REGION, '--event', '2020-07-01',
		          '--no-clouds'])
	kw = calls['recovery_map'][1]
	assert (kw['variable'], kw['sensor'], kw['quality']) == ('NBR', 'Sentinel-2', {'clouds': False}), kw
	for wrong in (['NBR', '--sensor', 'Sentinel-2', '--band', 'B4'], ['--collection', 'IDAHO_EPSCOR/TERRACLIMATE']):
		with pytest.raises(SystemExit):  # a variable with --band, or a collection without it: errors before Earth Engine
			cli.main(['recovery-map', *wrong, *DATES, '--region', REGION, '--event', '2020-07-01'])


def test_the_map_of_the_strongest_episode_is_a_whole_command(monkeypatch, capsys):
	"""The command that anomalies suggests has the region, the conditions and the filters given, and compare-map takes it."""
	import shlex
	episode = {'region': 'a', 'start': '2022-05-01', 'end': '2022-05-01', 'sign': 'negative', 'peak': -2.2,
	           'intensity': -2.2}
	where = {'start': '2017-04-01', 'end': '2026-11-30', 'other_start': '2022-01-01', 'other_end': '2022-12-31',
	         'season': ['05-01', '05-31'], 'metric': 'mean'}
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')
	monkeypatch.setattr(services, 'anomalies', lambda *a, **k: {
		'rows': [], 'episodes': [episode], 'summary': {}, 'threshold': 1.5, 'csv': None, 'chart': None, 'title': 't',
		'scale': 20, 'episode_maps': [{'region': 'a', 'start': '2022-05-01', 'end': '2022-05-01', 'map': where}]})
	monkeypatch.setattr(cli, '_table', lambda *a, **k: None)
	cli.main(['anomalies', 'NDCI', '--sensor', 'Sentinel-2', '--start', '2017-04-01', '--end', '2026-11-30', '--region',
	          REGION, '--no-water', '--snow-ndsi', '0.5', '--threshold', '2', '--scale', '60'])
	line = [x for x in capsys.readouterr().err.splitlines() if 'strongest negative episode' in x][0]
	assert '--quality' not in line and '--threshold' not in line and '--scale' not in line
	command = shlex.split(line.split('monitoreo compare-map ')[1])
	got = {}

	def fake(region, **kw):
		got.update(kw, region=region)
		raise ValueError('faked')
	monkeypatch.setattr(services, 'download_comparison', fake)
	with pytest.raises(SystemExit, match='faked'):
		cli.main(['compare-map', *command])
	assert got['region'] == __import__('json').loads(REGION) and got['variable'] == 'NDCI' and got['z'] is True
	assert got['quality']['water'] is False and got['quality']['snow_ndsi'] == 0.5
	assert (got['other_start'], got['season']) == ('2022-01-01', ['05-01', '05-31'])


def test_the_options_shared_by_two_commands():
	import argparse
	p = argparse.ArgumentParser()
	p.add_argument('variable', nargs='?')
	p.add_argument('--harmonize', action=argparse.BooleanOptionalAction, default=None)
	seven = p.add_mutually_exclusive_group()
	seven.add_argument('--landsat7', action='store_const', const=True, default=False)
	seven.add_argument('--landsat7-gap', dest='landsat7', action='store_const', const='gap')
	p.add_argument('--reference', nargs=2)
	args = p.parse_args(['NDVI', '--reference', 'a b', 'c'])
	assert cli._same_options(args, p, ()) == "NDVI --reference 'a b' c"
	assert cli._same_options(args, p, ('reference',)) == 'NDVI'
	args = p.parse_args(['NDVI', '--no-harmonize', '--landsat7-gap'])
	assert cli._same_options(args, p, ()) == 'NDVI --no-harmonize --landsat7-gap'
	assert cli._same_options(p.parse_args(['NDVI', '--landsat7']), p, ()) == 'NDVI --landsat7'


def _compare_map(*more):
	return ['compare-map', 'ET', '--sensor', 'Modis', *DATES, '--region', REGION, '--other-start', '2023-01-01',
	        '--other-end', '2024-12-31', *more]


def test_compare_map_takes_the_annual_step_of_compare(calls):
	"""--step annual, as in compare: the annual totals of the two periods (--temporal annual)."""
	with pytest.raises(SystemExit):
		cli.main(_compare_map('--step', 'annual', '--metric', 'sum'))
	kw = calls['download_comparison'][1]
	assert (kw['temporal'], kw['metric']) == ('annual', 'sum')
	with pytest.raises(SystemExit):  # the z is already of the values of each year
		cli.main(_compare_map('--step', 'annual', '--z'))
	kw = calls['download_comparison'][1]
	assert (kw['temporal'], kw['z']) == ('period', True)


@pytest.mark.parametrize('more, said', [
	(('--step', 'monthly'), ('one map', '--temporal monthly', '--season')),
	(('--step', '16-day'), ('one map', '--temporal 16-day', '--season')),
	(('--step', 'annual', '--temporal', 'monthly'), ('--step annual', '--temporal monthly'))])
def test_compare_map_says_what_to_give_instead_of_another_step(calls, capsys, more, said):
	with pytest.raises(SystemExit):
		cli.main(_compare_map(*more))
	error = capsys.readouterr().err
	assert all(s in error for s in said), error
	assert 'download_comparison' not in calls


def test_the_command_of_the_map_of_an_episode_has_no_step(calls, monkeypatch):
	"""anomalies --step 16-day suggests a compare-map command (--z) for its strongest episode: its step is not of it."""
	seen = []
	monkeypatch.setattr(cli, '_anomalies', lambda args, *rest: seen.append(args.map_options))
	cli.main(['anomalies', 'NDVI', '--sensor', 'Modis', *DATES, '--region', REGION, '--step', '16-day'])
	assert seen and '--step' not in seen[0], seen


@pytest.mark.parametrize('command', ['image', 'stats', 'transect', 'compare-map', 'areas', 'figure'])
def test_the_help_explains_temporal(command, capsys):
	"""--temporal is how the images are aggregated, not the step of a table: the help of areas says which one gives it."""
	with pytest.raises(SystemExit):
		cli.main([command, '--help'])
	text = ' '.join(capsys.readouterr().out.split())
	assert 'how the images of the period are aggregated into' in text and '--interannual between the years' in text
	assert ('for a table per year use --step annual' in text) == (command == 'areas')
