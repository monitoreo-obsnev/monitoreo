"""A pixel filter that removes what the variable measures (the snow filter for the NDSI, the water filter for the
NDWI...) is said with the result (a warning of the services, in 'warnings' of the answers and on the standard error of
the command line), and the command line can turn each filter off (--no-clouds, --no-water, --no-snow, --no-aerosols).
The defaults of the filters do not change (all of them on: sensors.QUALITY, recorded in the parameters)."""

import warnings

import pytest

from monitoreo import cli, coverage, sensors, services

PERIOD = ['2021-01-01', '2021-12-31']


def _warned(*args, **kw):
	with warnings.catch_warnings(record=True) as w:
		warnings.simplefilter('always')
		services.make_spec(*args, **kw)
	return [str(x.message) for x in w if issubclass(x.category, coverage.PixelFilterWarning)]


def test_a_filter_that_removes_what_the_variable_measures_is_warned():
	assert sensors.QUALITY['snow'] is True and sensors.QUALITY['water'] is True  # the defaults stay
	snow = _warned('NDSI', 'Sentinel-2', *PERIOD)
	assert len(snow) == 1 and 'the snow filter, on, removes the pixels of what NDSI measures' in snow[0]
	assert "quality {'snow': false}" in snow[0] and '--no-snow' in snow[0]
	# that of water is off by default for what measures it: only warned when it is asked for
	assert not _warned('NDWI', 'Sentinel-2', *PERIOD)
	for on in (True, 'qa', 'permanent'):
		assert _warned('NDWI', 'Sentinel-2', *PERIOD, quality={'water': on})[0].startswith('the water filter, on, removes')
	assert not _warned('NDSI', 'Sentinel-2', *PERIOD, quality={'snow': False})
	assert not _warned('NDSI', 'Sentinel-2', *PERIOD, quality={'snow': 'auto'})  # auto: off for what it measures
	assert not _warned('NDVI', 'Sentinel-2', *PERIOD)
	assert not _warned('SCF', 'Sentinel-2', *PERIOD)  # fixed filters, never that of snow
	assert issubclass(coverage.PixelFilterWarning, coverage.DataDatesWarning)  # shown by the command line


def test_the_warning_reaches_the_answers(monkeypatch):
	"""In 'warnings' of the answer of a service (as those of the periods), which the MCP server and the assistant
	pass on."""
	@services._cited
	def fake(region=None, variable=None, sensor=None, start=None, end=None, quality=None):
		services.make_spec(variable, sensor, start, end, quality=quality)
		return {'rows': []}

	monkeypatch.setattr(services.references, 'cite', lambda *a, **k: {})
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		out = fake(None, 'NDSI', 'Sentinel-2', *PERIOD)
	assert any('the snow filter, on, removes' in w for w in out.get('warnings', [])), out


def test_the_command_line_turns_the_filters_off(monkeypatch, capsys):
	seen = {}

	def fake(region, **kw):
		seen.update(kw)
		raise ValueError('stop')

	monkeypatch.setattr(services, 'map_figure', fake)
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	base = ['figure', 'NDSI', '--sensor', 'Sentinel-2', '--region', '{"bbox": [-3.5, 37, -3, 37.2]}', '--start',
	        PERIOD[0], '--end', PERIOD[1], '--out', 'x.png']
	with pytest.raises(SystemExit):
		cli.main(base + ['--no-snow', '--no-clouds'])
	assert seen['quality'] == {'snow': False, 'clouds': False}
	seen.clear()
	with pytest.raises(SystemExit):
		cli.main(base)
	assert 'quality' not in seen  # the defaults of the services
	with pytest.raises(SystemExit) as e:  # not for the data by ID
		cli.main(['figure', '--collection', 'IDAHO_EPSCOR/TERRACLIMATE', '--band', 'pr', '--region',
		          '{"bbox": [-3.5, 37, -3, 37.2]}', '--start', PERIOD[0], '--end', PERIOD[1], '--out', 'x.png',
		          '--no-water'])
	assert e.value.code == 2 and 'the pixel filters are for the variables of the catalog' in capsys.readouterr().err
	for f in sensors.FILTERS:
		assert f in cli.FILTER_HELP


def test_a_condition_of_where_and_the_right_axis_of_a_profile():
	"""A condition of where on the NDSI warns with its own quality; the right axis of a profile never gets the filter
	of what it measures (as the Earth Engine app), so it does not warn."""
	from monitoreo import variable
	spec = services.make_spec('NDVI', 'Sentinel-2', *PERIOD, where=[{'variable': 'NDSI', 'sensor': 'Sentinel-2',
	                                                                 'min': 0.4}])
	with warnings.catch_warnings(record=True) as w:
		warnings.simplefilter('always')
		variable.where_specs(spec)
	found = [str(x.message) for x in w if issubclass(x.category, coverage.PixelFilterWarning)]
	assert len(found) == 1 and found[0].startswith('where, the condition on NDSI (Sentinel-2): the snow filter, on')
	assert "give the condition quality {'snow': false}" in found[0] and '--no-snow' not in found[0]
	with warnings.catch_warnings(record=True) as w:
		warnings.simplefilter('always')
		other = services._other_spec('NDSI', 'Sentinel-2', *PERIOD, 'mean', None, {}, {})
	assert other['quality']['snow'] is False and other['quality']['clouds'] is True
	assert not [x for x in w if issubclass(x.category, coverage.PixelFilterWarning)]


def test_the_filters_of_recovery_map_and_not_of_a_landcover(monkeypatch, capsys):
	seen = {}

	def fake(*a, **kw):
		seen.update(kw)
		raise ValueError('stop')

	monkeypatch.setattr(services, 'recovery_map', fake)
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	with pytest.raises(SystemExit):
		cli.main(['recovery-map', 'NDWI', '--sensor', 'Sentinel-2', '--region', '{"bbox": [-3.5, 37, -3, 37.2]}',
		          '--start', '2018-01-01', '--end', '2024-12-31', '--event', '2020-08-01', '--no-water'])
	assert seen['quality'] == {'water': False}
	with pytest.raises(SystemExit) as e:
		cli.main(['areas', '--landcover', 'CORINE', '--year', '2018', '--region', '{"bbox": [-3.5, 37, -3, 37.2]}',
		          '--no-snow'])
	assert e.value.code == 2 and 'not for --landcover' in capsys.readouterr().err
