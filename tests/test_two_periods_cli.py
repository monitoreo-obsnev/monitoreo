"""The two periods of compare and compare-map in one option each (--reference, --other), without Earth Engine."""

import pytest

from monitoreo import cli, services

REGION = '{"bbox": [-4.23, 36.84, -4.14, 36.93]}'
SERVICE = {'compare': 'compare_series', 'compare-map': 'download_comparison'}


@pytest.fixture
def calls(monkeypatch):
	got = []

	def fake(region, **kw):
		got.append((kw['start'], kw['end'], kw['other_start'], kw['other_end']))
		raise ValueError('faked')
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	for name in SERVICE.values():
		monkeypatch.setattr(services, name, fake)
	return got


def _run(command, *more):
	with pytest.raises(SystemExit):
		cli.main([command, 'NDWI', '--sensor', 'Sentinel-2', '--region', REGION, *more])


@pytest.mark.parametrize('command', SERVICE)
def test_the_periods_in_one_option_each(calls, command):
	_run(command, '--start', '2018-01-01', '--end', '2022-12-31', '--other-start', '2024-01-01', '--other-end', '2024-12-31')
	_run(command, '--reference', '2018', '2022', '--other', '2024', '2024')
	_run(command, '--reference', '2018-01-01', '2022-12-31', '--other-start', '2024-01-01', '--other-end', '2024-12-31')
	_run(command, '--start', '2018-01-01', '--end', '2022-12-31', '--other', '2024-01-01', '2024-12-31')
	assert calls == [('2018-01-01', '2022-12-31', '2024-01-01', '2024-12-31')] * 4


@pytest.mark.parametrize('command', SERVICE)
@pytest.mark.parametrize('more, said', [
	((), 'the following arguments are required: --start and --end (or --reference FIRST LAST), --other-start and --other-end '
	     '(or --other FIRST LAST)'),
	(('--reference', '2018', '2022'), 'required: --other-start and --other-end (or --other FIRST LAST)'),
	(('--start', '2018-01-01', '--other', '2024', '2024'), 'required: --end\n'),
	(('--reference', '2018', '2022', '--end', '2022-12-31'), '--reference is --start and --end: give it without --end'),
	(('--reference', '2018', '--other', '2024', '2024'), '--reference takes two dates (YYYY-MM-DD) or two years, not "2018"'),
	(('--reference', '2018', '2022', '--other', '2024'), '--other takes two dates (YYYY-MM-DD) or two years, not "2024"'),
	(('--reference', '2018', '2022-13-01', '--other', '2024', '2024'), 'two years, not "2018", "2022-13-01"')])
def test_what_is_missing_or_given_twice(calls, capsys, command, more, said):
	_run(command, *more)
	assert said in capsys.readouterr().err and not calls


def test_the_map_of_an_episode_does_not_repeat_the_reference(monkeypatch):
	"""The compare-map command that anomalies suggests has its own --start and --end: not the --reference of the anomalies too."""
	seen = []
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(cli, '_anomalies', lambda args, *rest: seen.append(args.map_options))
	cli.main(['anomalies', 'NDVI', '--sensor', 'Modis', '--start', '2001-01-01', '--end', '2024-12-31', '--region', REGION,
	          '--reference', '2001', '2020'])
	assert seen and '--reference' not in seen[0]
