"""The standardized anomalies (monitoreo.anomalies, services.anomalies) and the z of compare_map, without Earth
Engine: the z of a series with known anomalies, its episodes, the arguments refused before Earth Engine, the service
with the series faked, its CSV, README columns and facts, the MCP tool and the command line."""

import csv
import datetime as dt
import os

import numpy as np
import pytest

from monitoreo import anomalies, cli, readme, references, report, services, timeseries


def _monthly(start_year, years, f):
	return [{'date': dt.date(start_year + i // 12, i % 12 + 1, 1).isoformat(), 'value': f(i)} for i in range(12 * years)]


def test_the_z_of_each_step_against_its_month():
	# a seasonal series with a little noise in 2001-2010 and a drop of 0.3 in the summers of 2012 and 2013
	rng = np.random.default_rng(1)
	noise = rng.normal(0, 0.02, 12 * 14)

	def f(i):
		d = dt.date(2001 + i // 12, i % 12 + 1, 1)
		drop = 0.3 if d.year in (2012, 2013) and d.month in (6, 7, 8) else 0
		return 0.5 + 0.2 * np.sin(2 * np.pi * i / 12) + noise[i] - drop
	rows = _monthly(2001, 14, f)
	step, ref, thr, years = anomalies.check('monthly', '2001-01-01', '2014-12-31', ['2001-01-01', '2010-12-31'])
	a = anomalies.of_series(rows, step, ref, thr, years)
	z = {r['date']: r['z'] for r in a['rows']}
	assert all(abs(z[f'{y}-{m:02d}-01']) < 4 for y in range(2001, 2011) for m in range(1, 13))
	assert all(z[f'{y}-{m:02d}-01'] < -5 for y in (2012, 2013) for m in (6, 7, 8))  # 0.3 is ~15 standard deviations
	july = [r for r in a['rows'] if r['date'] == '2012-07-01'][0]
	values = [r['value'] for r in rows if r['date'][5:7] == '07' and r['date'] < '2011']
	assert july['reference_n'] == 10 and july['reference_mean'] == pytest.approx(np.mean(values))
	assert july['reference_std'] == pytest.approx(np.std(values, ddof=1))
	neg = [e for e in a['episodes'] if e['sign'] == 'negative' and e['start'][:4] in ('2012', '2013') and
	       '06' <= e['start'][5:7] <= '08']
	assert [(e['start'], e['end'], e['steps']) for e in neg] == [('2012-06-01', '2012-08-01', 3),
	                                                            ('2013-06-01', '2013-08-01', 3)]
	assert neg[0]['peak'] == pytest.approx(min(z[d] for d in ('2012-06-01', '2012-07-01', '2012-08-01')), abs=1e-3)
	assert neg[0]['intensity'] == pytest.approx(sum(z[d] for d in ('2012-06-01', '2012-07-01', '2012-08-01')), abs=1e-3)
	assert a['summary']['longest_steps'] >= 3 and a['summary']['negative_episodes'] >= 2


def test_the_p_value_of_each_step_and_the_false_alarms():
	"""The p_value of a step outside the reference is the predictive t of its reference values (n - 1 degrees of
	freedom); inside it, the same without the step (leave-one-out). With few reference years |z| >= 1.5 is common
	without any change: false_alarm is 32 % with 3 years, 19 % with 10."""
	from monitoreo import trends
	values = [1.0, 2.0, 4.0, 3.0, 9.0]
	rows = [{'date': f'{2001 + i}-01-01', 'value': v} for i, v in enumerate(values)]
	a = anomalies.of_series(rows, 'annual', (dt.date(2001, 1, 1), dt.date(2004, 12, 31)), 1.5, 3)
	last = a['rows'][-1]
	ref = np.array(values[:4])
	t = (9 - ref.mean()) / (ref.std(ddof=1) * np.sqrt(1 + 1 / 4))
	assert not last['in_reference'] and last['p_value'] == pytest.approx(trends.student_p(t, 3))
	first = a['rows'][0]
	loo = np.array(values[1:4])
	t = (1 - loo.mean()) / (loo.std(ddof=1) * np.sqrt(1 + 1 / 3))
	assert first['in_reference'] and first['p_value'] == pytest.approx(trends.student_p(t, 2))
	assert a['summary']['reference_n_min'] == 4 and a['summary']['steps_in_reference'] == 4
	assert anomalies.false_alarm(1.5, 3) == pytest.approx(0.324, abs=1e-3)
	assert anomalies.false_alarm(1.5, 10) == pytest.approx(0.186, abs=1e-3)
	assert a['summary']['false_alarm'] == pytest.approx(anomalies.false_alarm(1.5, 4), abs=1e-4)
	# a simulation without any change: the share of the steps outside a reference of 3 years with |z| >= 1.5
	rng = np.random.default_rng(0)
	x = rng.normal(size=(20000, 4))
	z = (x[:, 3] - x[:, :3].mean(1)) / x[:, :3].std(1, ddof=1)
	assert np.mean(np.abs(z) >= 1.5) == pytest.approx(anomalies.false_alarm(1.5, 3), abs=0.01)


def test_the_warnings_of_a_short_reference_and_of_the_steps_inside_it():
	"""A reference of 3 years: the share of false alarms; and when it is the whole period, the bound of the z of its
	own steps, (n - 1) / sqrt(n) = 1.15, below the threshold 1.5."""
	rows = [{'date': f'{2001 + i}-01-01', 'value': v} for i, v in enumerate([1.0, 2.0, 4.0])]
	ref = (dt.date(2001, 1, 1), dt.date(2003, 12, 31))
	a = anomalies.of_series(rows, 'annual', ref, 1.5, 3)
	assert max(abs(r['z']) for r in a['rows']) <= 2 / np.sqrt(3) + 1e-12 and not a['episodes']
	w = anomalies.warnings_of({'x': a['summary']}, 'annual', 1.5, ref)
	assert len(w) == 2 and 'about 32 %' in w[0] and 'cannot exceed 1.15, below the threshold 1.5' in w[1]
	long = [{'date': f'{2001 + i}-01-01', 'value': float(i % 5)} for i in range(15)]
	b = anomalies.of_series(long, 'annual', (dt.date(2001, 1, 1), dt.date(2012, 12, 31)), 1.5, 3)
	assert anomalies.warnings_of({'x': b['summary']}, 'annual', 1.5, (dt.date(2001, 1, 1), dt.date(2012, 12, 31))) == []


def test_episodes_and_missing_values():
	rows = [{'date': f'{y}-01-01', 'value': v} for y, v in zip(range(2000, 2012),
	                                                          [1, 2, 1, 2, 1, 2, None, -5, -6, 9, 1, 1])]
	a = anomalies.of_series(rows, 'annual', (dt.date(2000, 1, 1), dt.date(2005, 12, 31)), 1.5, 3)
	assert [r['z'] is None for r in a['rows']][6] and a['rows'][0]['reference_n'] == 6
	eps = a['episodes']
	assert [(e['sign'], e['start'], e['end'], e['steps']) for e in eps] == [
		('negative', '2007-01-01', '2008-01-01', 2), ('positive', '2009-01-01', '2009-01-01', 1)]
	# without variation between the reference years, no z
	flat = anomalies.of_series([{'date': f'{y}-01-01', 'value': 1} for y in range(2000, 2006)], 'annual',
	                           (dt.date(2000, 1, 1), dt.date(2005, 12, 31)))
	assert all(r['z'] is None for r in flat['rows']) and flat['episodes'] == []


@pytest.mark.parametrize('args, message', [
	(('weekly', '2001-01-01', '2010-12-31'), 'step of the anomalies'),
	(('monthly', '2001-01-01', '2010-12-31', ['2020-01-01', '2021-12-31']), 'must end inside the period'),
	(('monthly', '2001-01-01', '2010-12-31', ['2001-01-01', '2002-12-31']), 'fewer than 3 years'),
	(('monthly', '2001-01-01', '2010-12-31', None, 0), 'above 0'),
	(('monthly', '2001-01-01', '2010-12-31', None, 1.5, 1), 'at least 2'),
	(('monthly', '2001-01-01', '2010-12-31', '2001'), r'\[first day, last day\]'),
])
def test_the_arguments_are_checked_before_earth_engine(args, message):
	with pytest.raises(ValueError, match=message):
		anomalies.check(*args)


@pytest.mark.parametrize('reference', [[2001, 2005], ['2001', '2005'], (2001.0, 2005.0), ['2001-01-01', 2005]])
def test_a_reference_of_two_years(reference):
	"""From the first day of the first year to the last one of the last (2001.0: as R writes a number)."""
	assert anomalies.check('monthly', '2001-01-01', '2010-12-31', reference)[1] == (dt.date(2001, 1, 1),
	                                                                                 dt.date(2005, 12, 31))
	with pytest.raises(ValueError, match='or two years, not "2001", "20O5"$'):
		anomalies.check('monthly', '2001-01-01', '2010-12-31', ['2001', '20O5'])


def test_the_service(monkeypatch, tmp_path):
	rng = np.random.default_rng(2)
	noise = rng.normal(0, 0.02, 12 * 12)
	rows = [dict(r, region='park', n_pixels=10, n_images=2) for r in _monthly(
		2005, 12, lambda i: 0.5 + noise[i] - (0.4 if i == 12 * 10 + 6 else 0))]

	def series(spec, regions, step, metric, stat, scale, progress=None, steps=None, **kw):
		return rows, 250
	monkeypatch.setattr(timeseries, 'series', series)
	monkeypatch.setattr(services.areas, 'region', lambda r: None)
	path = str(tmp_path / 'anomalies.csv')
	res = services.anomalies({'wdpa_id': 1}, 'NDVI', 'Modis', '2005-01-01', '2016-12-31',
	                         reference=['2005-01-01', '2014-12-31'], threshold=4, csv=path)
	assert [(e['region'], e['start'], e['sign']) for e in res['episodes']] == [('park', '2015-07-01', 'negative')]
	assert res['summary']['park']['negative_steps'] == 1 and res['reference'] == ['2005-01-01', '2014-12-31']
	assert res['episode_maps'] == [{'region': 'park', 'start': '2015-07-01', 'end': '2015-07-01', 'map': {
		'start': '2005-01-01', 'end': '2014-12-31', 'other_start': '2015-01-01', 'other_end': '2015-12-31',
		'season': ['07-01', '07-31'], 'z': True, 'metric': 'mean'}}]
	with open(path, encoding='utf-8') as f:
		assert next(csv.reader(f))[:len(services.ANOMALY_COLUMNS)] == services.ANOMALY_COLUMNS
	with open(res['episodes_csv'], encoding='utf-8') as f:
		assert next(csv.reader(f))[:len(services.EPISODE_COLUMNS)] == services.EPISODE_COLUMNS
	assert {'gorelick2017', 'monitoreo'} <= {r['id'] for r in res['references']}
	with open(res['readme'], encoding='utf-8') as f:
		text = f.read()
	assert 'standardized anomaly: (value - reference_mean) / reference_std' in text
	assert 'anomalies_episodes.csv' in text and 'Z of the trend test' not in text
	with pytest.raises(ValueError, match='fewer than 3 years'):
		services.anomalies({'wdpa_id': 1}, 'NDVI', 'Modis', '2005-01-01', '2016-12-31',
		                   reference=['2005-01-01', '2006-12-31'])


def test_the_z_of_compare_map_is_checked_before_earth_engine():
	with pytest.raises(ValueError, match='at least 3 years'):
		services.compare_map({'wdpa_id': 1}, 'NDVI', 'Modis', '2020-01-01', '2021-12-31', '2023-01-01', '2023-12-31',
		                     z=True)
	with pytest.raises(ValueError, match='give no temporal'):
		services.download_comparison({'wdpa_id': 1}, 'NDVI', 'Modis', '2001-01-01', '2015-12-31', '2023-01-01',
		                             '2023-12-31', temporal='monthly', z=True)


def test_readme_report_mcp_and_command_line(capsys):
	assert 'anomalies' in report.METHODS and 'anomalies' in references.EARTH_ENGINE
	args = {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Modis', 'start': '2001-01-01',
	        'end': '2024-12-31', 'step': 'annual', 'reference': ['2001-01-01', '2015-12-31'], 'threshold': 2}
	facts = dict(report.item_facts('anomalies', args, {'scale': 250, 'reference': ['2001-01-01', '2015-12-31']}))
	assert '2001' in facts['Reference'] and '|z| ≥ 2' in facts['Episodes'] and facts['Step'] == report.STEPS['annual']
	z = dict(args, other_start='2023-01-01', other_end='2023-12-31', z=True)
	assert report.item_title('compare_map', z).startswith('Standardized anomaly (z) of NDVI')
	assert 'standard deviation' in dict(report.item_facts('compare_map', z, {}))['Standardized anomaly']
	assert readme.BAND_UDUNITS['z'] == '1'
	from monitoreo import mcp_server
	assert callable(getattr(mcp_server, 'anomalies', None))
	with pytest.raises(SystemExit):
		cli.main(['anomalies', '--help'])
	text = ' '.join(capsys.readouterr().out.split())
	assert '--reference' in text and '--threshold' in text and '--min-years' in text and '--season' in text


def test_parts_of_the_year_of_leap_years_seasons_and_gaps():
	"""The 16-day periods start on the first day of the season each year (2020 is leap: the same period as 2018), and an
	episode does not go across the months outside a season."""
	from monitoreo import composite
	season = ['03-05', '06-30']
	wins = composite.windows(('2018-01-01', '2020-12-31'), season)
	assert anomalies.part(dt.date(2018, 3, 5), '16-day', wins, season) == \
		anomalies.part(dt.date(2020, 3, 5), '16-day', wins, season) == 0
	assert anomalies.part(dt.date(2020, 3, 21), '16-day', wins, season) == 1
	# a season that starts and ends in October: its two parts of October apart
	assert anomalies.part(dt.date(2019, 10, 15), 'monthly', (), ['10-15', '10-14']) == '10-15'
	assert anomalies.part(dt.date(2019, 10, 1), 'monthly', (), ['10-15', '10-14']) == 10
	rows = [{'date': d, 'z': z} for d, z in (('2018-08-01', -2), ('2018-09-01', -2), ('2019-06-01', -2))]
	eps = anomalies._episodes(rows, 1.5, 'monthly')
	assert [(e['start'], e['end']) for e in eps] == [('2018-08-01', '2018-09-01'), ('2019-06-01', '2019-06-01')]


def test_features_of_the_same_name_stay_apart(monkeypatch):
	rows = []
	for i, v in enumerate((0.5, 0.6, 0.5, 0.6, 0.5, 0.6)):
		for name, off in (('park', 0), ('park', 10)):
			rows.append({'region': name, 'date': f'{2010 + i}-01-01', 'value': v + off})
	monkeypatch.setattr(timeseries, 'series', lambda *a, **k: (rows, 30))
	monkeypatch.setattr(services.areas, 'region', lambda r: None)
	res = services.anomalies({'wdpa_id': 1}, 'NDVI', 'Modis', '2010-01-01', '2015-12-31', step='annual')
	assert set(res['summary']) == {'park', 'park (2)'}
	assert all(r['reference_mean'] < 1 for r in res['rows'] if r['region'] == 'park')
	with pytest.raises(ValueError, match='give no interannual'):
		services.compare_map({'wdpa_id': 1}, 'NDVI', 'Modis', '2001-01-01', '2015-12-31', '2023-01-01', '2023-12-31',
		                     interannual='max', z=True)


def test_daily_anomalies_use_the_days_around_the_same_date():
	# a daily step: its reference, the days of the reference years within DAY_WINDOW days of the same date (one day a
	# year is too few), across the new year too; z of a hot day against them
	import datetime as dt
	rows = []
	for y in (2018, 2019, 2020, 2021):
		for k in range(-10, 11):
			d = dt.date(y, 7, 15) + dt.timedelta(days=k)
			rows.append({'date': d.isoformat(), 'value': 30.0 + (k % 3)})
	rows.append({'date': '2022-07-15', 'value': 40.0})
	out = anomalies.of_series(rows, 'daily', (dt.date(2018, 1, 1), dt.date(2021, 12, 31)), threshold=1.5)
	hot = next(r for r in out['rows'] if r['date'] == '2022-07-15')
	assert hot['reference_n'] == 4 * (2 * anomalies.DAY_WINDOW + 1) and hot['z'] > 10
	near = next(r for r in out['rows'] if r['date'] == '2019-07-08')  # 7 days before: its window reaches 1 July
	assert near['reference_n'] == 4 * (anomalies.DAY_WINDOW + 1 + 3)
	ny = anomalies._daily_reference([(dt.date(2019, 12, 30), 1.0), (dt.date(2020, 1, 3), 2.0)],
	                                dt.date(2019, 1, 1), dt.date(2020, 12, 31), {'01-01'})
	assert sorted(v for _, v in ny['01-01']) == [1.0, 2.0]  # across the new year
	assert anomalies.check('daily', '2018-01-01', '2022-12-31')[0] == 'daily'


@pytest.mark.parametrize('episode, step, season, map_', [
	(('2020-05-01', '2020-07-01'), 'monthly', None, ('2020', ['05-01', '07-31'])),
	(('2020-02-01', '2020-02-01'), 'monthly', None, ('2020', ['02-01', '02-29'])),  # a leap year
	(('2020-12-18', '2020-12-18'), '16-day', None, ('2020', ['12-18', '12-31'])),  # the last 16 days, short
	(('2020-07-03', '2020-07-05'), 'daily', None, ('2020', ['07-03', '07-05'])),
	(('2018-01-01', '2019-01-01'), 'annual', ['06-01', '09-30'], ('2018', ['06-01', '09-30'])),
	(('2018-01-01', '2018-01-01'), 'annual', None, ('2018', None)),
	(('2021-11-01', '2022-01-01'), 'monthly', None, None),  # across the new year
])
def test_the_map_of_an_episode(episode, step, season, map_):
	"""The map of the standardized anomaly of an episode on each pixel: its days of the year in its years, against the
	reference (compare_map with z)."""
	got = anomalies.episode_map({'start': episode[0], 'end': episode[1]}, step, ['2010-01-01', '2014-12-31'], season)
	if map_ is None:
		assert got is None
		return
	assert got['start'] == '2010-01-01' and got['end'] == '2014-12-31' and got['z'] is True
	assert got['other_start'][:4] == map_[0] and got['other_end'][:4] == episode[1][:4] and got['season'] == map_[1]


def test_the_map_of_an_episode_in_the_season_and_its_reference():
	"""The days of the map are those of the series: within its season, of the seasons across the new year of its years,
	the whole year as without a season (leap or not), and no map with a reference too short for z."""
	ref = ['2010-01-01', '2014-12-31']
	m = anomalies.episode_map({'start': '2017-11-01', 'end': '2017-11-01'}, 'annual', ref, ['11-01', '03-31'])
	assert (m['other_start'], m['other_end'], m['start'], m['end']) == ('2017-11-01', '2018-03-31', '2010-11-01',
	                                                                     '2015-03-31')
	from monitoreo import composite  # its windows: one season, whole, in the episode; five in the reference
	assert [(w[1].isoformat(), w[2].isoformat()) for w in composite.windows((m['other_start'], m['other_end']),
	                                                                         m['season'])] == [('2017-11-01', '2018-04-01')]
	assert len(composite.windows((m['start'], m['end']), m['season'])) == 5
	m = anomalies.episode_map({'start': '2020-09-21', 'end': '2020-09-21'}, '16-day', ref, ['06-01', '09-30'])
	assert m['season'] == ['09-21', '09-30']
	m = anomalies.episode_map({'start': '2020-09-01', 'end': '2020-09-01'}, 'monthly', ref, ['06-01', '09-15'])
	assert m['season'] == ['09-01', '09-15']
	for y in (2019, 2020):
		m = anomalies.episode_map({'start': f'{y}-01-01', 'end': f'{y}-12-01'}, 'monthly', ref)
		assert m['season'] is None and m['other_start'] == f'{y}-01-01'
	assert anomalies.episode_map({'start': '2020-05-01', 'end': '2020-05-01'}, 'monthly', ['2018-01-01', '2019-12-31']) is None


@pytest.mark.parametrize('ref, first, last, seasons', [
	(('2000-10-01', '2020-05-31'), '2000-10-01', '2020-05-31', 20),
	(('2000-10-01', '2020-09-30'), '2000-10-01', '2020-05-31', 20),  # a hydrological year: before, until May 2021
	(('2000-10-01', '2020-12-31'), '2000-10-01', '2021-05-31', 21),  # that of October 2020 starts within it
	(('2001-01-01', '2020-12-31'), '2001-10-01', '2021-05-31', 20),
	(('2000-11-15', '2020-09-30'), '2001-10-01', '2020-05-31', 19),  # that of October 2000 started before it
])
def test_the_reference_of_the_map_of_an_episode_across_the_new_year(ref, first, last, seasons):
	"""The reference of the map of an annual episode with a season across the new year is the seasons that start within
	the reference: the years of the z of the series, whose steps are dated on the first day of each season (but a first season
	cut by the start of the series, which the map leaves out)."""
	from monitoreo import composite, timeseries
	season = ['10-01', '05-31']
	m = anomalies.episode_map({'start': '2022-10-01', 'end': '2023-10-01'}, 'annual', ref, season)
	assert (m['start'], m['end'], m['other_start'], m['other_end']) == (first, last, '2022-10-01', '2024-05-31')
	wins = composite.windows((m['start'], m['end']), season)
	assert len(wins) == seasons
	steps = timeseries.bins({'period': ('2000-10-01', '2026-05-31'), 'season': season}, 'annual')
	assert [a for a, _ in steps if ref[0] <= a <= ref[1]] == [w[1].isoformat() for w in wins]


def test_the_map_of_an_episode_across_the_new_year_at_its_ends():
	"""A series that starts inside a season: its first step is that season, not the next one; a season until 29 February
	has a last day in common years; and two seasons of reference are too few."""
	season = ['10-01', '05-31']
	m = anomalies.episode_map({'start': '2001-01-01', 'end': '2001-01-01'}, 'annual', ['2005-01-01', '2020-12-31'], season)
	assert (m['other_start'], m['other_end']) == ('2001-01-01', '2001-05-31')
	m = anomalies.episode_map({'start': '2021-11-01', 'end': '2021-11-01'}, 'annual', ['2005-11-01', '2014-12-31'],
	                          ['11-01', '02-29'])
	assert (m['other_end'], m['end']) == ('2022-02-28', '2015-02-28')
	assert anomalies.episode_map({'start': '2021-10-01', 'end': '2021-10-01'}, 'annual', ['2010-10-01', '2012-09-30'],
	                             season) is None


def test_the_title_of_the_chart_is_not_cut(monkeypatch):
	from monitoreo import charts
	made = []
	monkeypatch.setattr(charts, '_png', lambda fig, path: made.append(fig))
	rows = [{'region': 'park', 'date': f'{y}-10-01', 'z': (-1) ** y * 1.7} for y in range(2001, 2027)]
	charts.anomalies_png(rows, 1.5, title='Standardized anomalies of Total precipitation (PRECIP, ERA5-Land; only '
	                     'forest, CORINE 2018) | annual sum, spatial mean, reference 2000-10-01 / 2020-09-30, |z| ≥ 1.5')
	fig, = made
	fig.canvas.draw()
	box, first = fig._suptitle.get_window_extent(), fig.axes[0]
	assert box.x0 >= 0 and box.x1 <= fig.bbox.x1 and box.y1 <= fig.bbox.y1
	assert box.y0 >= first._left_title.get_window_extent().y1  # nor over the name of the region


def test_the_warning_of_the_steps_inside_the_reference_with_unequal_years():
	"""One part of the year with 3 years in the reference and others with 10: the steps of the parts with 10 years can
	still be anomalous (|z| up to 2.85), so the warning does not say that none can."""
	ref = (dt.date(2015, 1, 1), dt.date(2024, 12, 31))
	summary = {'x': {'reference_n_min': 3, 'reference_n_max': 10, 'steps_in_reference': 100, 'steps_with_z': 100}}
	text = ' '.join(anomalies.warnings_of(summary, 'monthly', 1.5, ref))
	assert 'none of them can be anomalous' not in text and 'parts of the year with few years' in text
	assert '(2.85 with 10 years)' in text
	summary['x']['reference_n_max'] = 3
	assert 'none of them can be anomalous' in ' '.join(anomalies.warnings_of(summary, 'monthly', 1.5, ref))
