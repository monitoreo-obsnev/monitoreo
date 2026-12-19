"""The metric and the step that a variable with an only metric takes when none is given (the snow cover and the cloud
frequency, SCF and CF: mean; the snow cover days, SCD: days; the snow melt-out day, SMOD: melt, with the step annual),
in the services, the MCP server and the command line, and the metric of the right axis of the chart by day of the
year (other_metric): without Earth Engine (the specs are made before it; the calls are faked)."""

import asyncio
import inspect
import json

import pytest

from monitoreo import cli, services

REGION = {'bbox': [-3.5, 37.0, -3.4, 37.1]}


def test_the_only_metric_of_a_variable():
	assert (services.only_metric('SCF', 'Landsat'), services.only_metric('CF', 'Sentinel-2'),
	        services.only_metric('SCD', 'Modis'), services.only_metric('SMOD')) == ('mean', 'mean', 'days', 'melt')
	assert services.only_metric('NDVI', 'Sentinel-2') is None and services.only_metric('ELEVATION') is None
	assert services.only_metric('IDAHO_EPSCOR/TERRACLIMATE') is None and services.only_metric('XYZ') is None
	assert services.only_metric(None) is None


def test_the_defaults_of_a_call():
	sig = inspect.signature(inspect.unwrap(services.time_series))

	def chosen(**kw):
		call = sig.bind_partial(*services.with_defaults(sig, (REGION,), kw)[0],
		                        **services.with_defaults(sig, (REGION,), kw)[1]).arguments
		return call.get('metric'), call.get('step')
	assert chosen(variable='SMOD', sensor='Modis') == ('melt', 'annual')
	assert chosen(variable='SCD', sensor='Modis') == ('days', None)  # the step: that of the function, monthly
	assert chosen(variable='SCF', sensor='Landsat', metric=None, step=None) == ('mean', 'monthly')
	assert chosen(variable='NDVI', sensor='Sentinel-2') == (None, None)  # nothing given, nothing changed
	assert chosen(variable='NDVI', sensor='Sentinel-2', metric=None, step=None) == ('mean', 'monthly')
	# what is given is kept: an error of the variable, not another metric
	assert chosen(variable='SMOD', sensor='Modis', metric='median', step='monthly') == ('median', 'monthly')
	assert chosen(variable='SMOD', sensor='Modis', step='monthly') == ('melt', 'monthly')
	assert chosen(collection='IDAHO_EPSCOR/TERRACLIMATE', band='pr', metric=None) == ('mean', None)


def test_the_specs_take_the_only_metric():
	spec = services.make_spec('SCF', 'Landsat', '2020-10-01', '2021-05-31', metric=None)
	assert spec['metric'] == 'mean'
	assert services.make_spec('SCD', 'Modis', '2020-10-01', '2021-05-31')['metric'] == 'days'
	assert services.make_spec('NDVI', 'Sentinel-2', '2020-10-01', '2021-05-31', metric=None)['metric'] == 'mean'
	with pytest.raises(ValueError, match="only takes the metric 'days'"):  # given: refused, as before
		services.make_spec('SCD', 'Modis', '2020-10-01', '2021-05-31', metric='median')


@pytest.fixture
def series(monkeypatch):
	"""timeseries.series faked: it records the spec, step and metric of each variable and answers no rows."""
	calls = []
	monkeypatch.setattr(services.timeseries, 'series', lambda spec, regions, step, metric, *a, **k:
	                    calls.append((spec['metric'], step, metric)) or ([], 30))
	monkeypatch.setattr(services.variables, 'check_dates', lambda *a, **k: None)
	monkeypatch.setattr(services.areas, 'region', lambda r: r)
	return calls


def test_the_series_of_a_variable_with_an_only_metric(series):
	services.time_series(REGION, 'SMOD', 'Modis', '2015-01-01', '2020-12-31')
	services.time_series(REGION, 'SCD', 'Modis', '2015-01-01', '2020-12-31')
	assert series == [('melt', 'annual', 'melt'), ('days', 'monthly', 'days')]


def test_the_right_axis_takes_its_own_metric(series):
	services.time_series(REGION, 'NDVI', 'Modis', '2015-01-01', '2020-12-31', metric='median', doy=True,
	                     other_variable='SCD')
	assert series == [('median', 'monthly', 'median'), ('days', 'monthly', 'days')]
	series.clear()
	services.time_series(REGION, 'SCF', 'Modis', '2015-01-01', '2020-12-31', doy=True, other_variable='NDVI')
	assert series == [('mean', 'monthly', 'mean'), ('mean', 'monthly', 'mean')]  # not the SCF's: the default
	series.clear()
	services.time_series(REGION, 'NDVI', 'Modis', '2015-01-01', '2020-12-31', metric='p90', doy=True,
	                     other_variable='LST', other_metric='max')
	assert series == [('p90', 'monthly', 'p90'), ('max', 'monthly', 'max')]
	with pytest.raises(ValueError, match="SCF \\(Modis\\) only takes the metric 'mean'"):
		services.time_series(REGION, 'NDVI', 'Modis', '2015-01-01', '2020-12-31', doy=True, other_variable='SCF',
		                     other_metric='median')
	with pytest.raises(ValueError, match='other_metric: only for the chart by day of the year'):
		services.time_series(REGION, 'NDVI', 'Modis', '2015-01-01', '2020-12-31', other_metric='max')


def test_the_mcp_server_and_the_command_line_leave_them_to_the_services(monkeypatch):
	from monitoreo import mcp_server
	tools = {t.name: t for t in asyncio.run(mcp_server.server.list_tools())}
	for name in ('time_series', 'map_layer', 'trend_table', 'recovery_metrics', 'download_image'):
		props = tools[name].input_schema['properties']
		assert props['metric'].get('default') is None, name  # null: the service chooses it
		if 'step' in props and name != 'trend_table':
			assert props['step'].get('default') is None, name
	assert 'other_metric' in tools['time_series'].input_schema['properties']
	got = {}
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')

	def fake(*args, **kw):
		got.update(kw)
		raise ValueError('faked')
	monkeypatch.setattr(services, 'time_series', fake)
	with pytest.raises(SystemExit):
		cli.main(['series', 'SMOD', '--sensor', 'Modis', '--region', json.dumps(REGION), '--start', '2015-01-01',
		          '--end', '2020-12-31'])
	assert got['metric'] is None and got['step'] is None  # the service chooses them (melt, annual)
	with pytest.raises(SystemExit):
		cli.main(['series', 'NDVI', '--sensor', 'Modis', '--region', json.dumps(REGION), '--start', '2015-01-01',
		          '--end', '2020-12-31', '--doy', '--other-variable', 'SCD', '--other-metric', 'days'])
	assert got['other_metric'] == 'days'


def test_the_melt_out_day_on_the_right_axis_is_refused_before_earth_engine(series):
	with pytest.raises(ValueError, match="other_variable \\(the right axis\\): the snow melt-out day"):
		services.time_series(REGION, 'NDVI', 'Modis', '2015-01-01', '2020-12-31', doy=True, other_variable='SMOD')
	assert series == []  # nothing computed
