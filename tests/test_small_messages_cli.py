"""Small obstacles of the command line (daily check of 31 December 2026): the months after the end of the data of a
series, the sensors of a variable given without one, a land cover almost right and the reference period in years."""
import json

import pytest

from monitoreo import catalog, cli, landcover, services

DATES = [f'2024-{m:02d}-01' for m in range(1, 13)]


def _series(monkeypatch, rows, **more):
	monkeypatch.setattr(services, 'init', lambda *args, **kw: None)
	monkeypatch.setattr(services, 'time_series', lambda *args, **kw: dict(
		{'rows': rows, 'title': 'SPEI12', 'scale': 55660, 'unit': '', 'csv': None, 'chart': None}, **more))


def _row(region, date, value, images):
	return {'region': region, 'date': date, 'value': value, 'n_pixels': images, 'n_images': images, 'coverage': images}


ARGS = ['series', 'SPEI12', '--sensor', 'SPEIbase', '--region', '{"wdpa_id": 4820}', '--start', '2024-01-01', '--end',
        '2024-12-31', '--step', 'monthly']


def test_the_steps_after_the_end_of_the_data_are_one_line(monkeypatch, capsys):
	rows = [_row(g, d, None if i > 8 or i == 2 else 0.5, 0 if i > 8 else 1) for g in 'ab' for i, d in enumerate(DATES)]
	_series(monkeypatch, rows, csv='s.csv')
	cli.main(ARGS)
	out = capsys.readouterr().out
	assert 'No images from 2024-10-01 on: 6 rows without data left out of this table (they are in the CSV)' in out
	assert out.count('None') == 2 and '2024-10-01  None' not in out  # a cloudy month inside the series stays
	cli.main(ARGS + ['--json'])
	assert len(json.loads(capsys.readouterr().out)['rows']) == 24
	_series(monkeypatch, [_row('a', d, 0.5, 1) for d in DATES])
	cli.main(ARGS)
	assert 'left out' not in capsys.readouterr().out


def test_the_sensors_of_a_variable_without_one(capsys):
	for name, said in (('PRECIP', 'give the sensor of PRECIP (--sensor): ERA5-Land, TerraClimate, CHIRPS'),
	                   ('NVDI', 'it is not in the catalog; the closest ones: NDVI ('),
	                   ('xqzzt', 'it is not in the catalog (monitoreo list gives its variables)')):
		with pytest.raises(SystemExit):
			cli.main(['series', name, *ARGS[4:]])
		assert said in capsys.readouterr().err
	assert catalog.sensors_text('NDMI', 'x') == catalog.sensors_text('LSWI', 'x')  # another name of it


@pytest.mark.parametrize('name, near', [('grass', ['grassland']), ('Grasslands', ['grassland']), ('forest', ['trees']),
                                        ('pastizal', ['grassland']), ('croplnd', ['cropland']), ('xqzzt', []), ('a', [])])
def test_the_closest_land_cover(name, near):
	assert landcover.closest(name) == near
	with pytest.raises(ValueError, match=f'\\(perhaps {near[0]}\\?\\): use water' if near else "': use water"):
		landcover._keys([name])


def test_the_reference_in_the_command_line(monkeypatch, capsys):
	calls = []

	def anomalies(*args, **kw):
		calls.append(kw)
		raise ValueError('stop')
	monkeypatch.setattr(services, 'init', lambda *args, **kw: None)
	monkeypatch.setattr(services, 'anomalies', anomalies)
	args = ['anomalies', 'NDVI', '--sensor', 'Modis', *ARGS[4:8], '--end', '2024-12-31', '--reference']
	with pytest.raises(SystemExit):
		cli.main(args + ['2001', '2020'])
	assert calls[0]['reference'] == ['2001-01-01', '2020-12-31']
	capsys.readouterr()
	for given, said in ((['2001'], '"2001"'), (['2001', '--threshold', '2'], '"2001"'), ([], 'none'),
	                    (['2001', '2020-13-01'], '"2001", "2020-13-01"')):
		with pytest.raises(SystemExit):
			cli.main(args + given)
		assert f'--reference takes two dates (YYYY-MM-DD) or two years, not {said}\n' in capsys.readouterr().err


def test_a_region_whose_images_end_before_keeps_its_rows():
	rows = [_row(g, d, 0.5 if i < n else None, 1 if i < n else 0) for g, n in (('a', 5), ('b', 9)) for i, d in enumerate(DATES)]
	kept, ended = cli._without_the_end(rows)
	assert len(kept) == 18 and {r['date'] for r in ended} == set(DATES[9:])  # those that no region has
