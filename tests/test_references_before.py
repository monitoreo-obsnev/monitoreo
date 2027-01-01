"""The references of the recovery and of the anomalies (issue 474, the daily check of 30 December 2026), without Earth
Engine: the complete seasons of the reference of a recovery, the warning of a control that changed too, a reference of
the anomalies before their period and the strongest of their episodes."""

import datetime as dt
import json
import os
import shutil
import subprocess
import warnings

import numpy as np
import pytest

from monitoreo import anomalies, cli, coverage, recovery, services, timeseries

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')
SUMMER = ['06-01', '09-15']
FILOMENA = '2021-01-08'

# the NDVI of the trees of the Casa de Campo (Madrid) and of its control ring, the summers of 2017 to 2025 (Sentinel-2,
# Earth Engine, 30 December 2026): the storm Filomena broke the trees of both
CASA = [0.4234, 0.4759, 0.4473, 0.4560, 0.3711, 0.3672, 0.3814, 0.4030, 0.3994]
RING = [0.4666, 0.5002, 0.4703, 0.4879, 0.4375, 0.4300, 0.4430, 0.4599, 0.4587]


def _yearly(values, first=2017, day='06-01', **more):
	return [dict({'date': f'{first + i}-{day}', 'value': v}, **more) for i, v in enumerate(values)]


# the complete seasons of the reference -----------------------------------------------------------------------------

CHECKS = [('annual', FILOMENA, '2017-04-01', '2025-12-31', 4, 0.05, SUMMER),  # the four summers of 2017 to 2020
          ('annual', FILOMENA, '2017-06-01', '2025-12-31', 4, 0.05, SUMMER),
          ('annual', FILOMENA, '2017-06-02', '2025-12-31', 4, 0.05, SUMMER),  # the summer of 2017 is cut
          ('annual', FILOMENA, '2017-04-01', '2025-12-31', 5, 0.05, SUMMER),
          ('annual', '2021-08-01', '2018-08-01', '2025-12-31', 3, 0.05, SUMMER),  # 2018 to 2020: that of 2018 is cut
          ('annual', '2021-08-01', '2018-06-01', '2025-12-31', 3, 0.05, SUMMER),
          ('annual', FILOMENA, '2017-11-01', '2025-12-31', 3, 0.05, ['11-01', '03-31']),  # the winters across the new year
          ('annual', FILOMENA, '2017-11-02', '2025-12-31', 3, 0.05, ['11-01', '03-31']),
          ('annual', FILOMENA, '2017-04-01', '2025-12-31', 4, 0.05, None),
          ('annual', '2020-02-29', '2017-12-01', '2025-12-31', 3, 0.05, ['12-01', '02-28']),  # three whole winters
          ('monthly', FILOMENA, '2017-04-01', '2025-12-31', 4, 0.05, None),
          ('annual', '2021-12-31', '2018-12-31', '2025-12-31', 3, 0.05, None),  # the 2018 of the reference would be one day
          ('annual', '2021-12-31', '2018-01-01', '2025-12-31', 3, 0.05, None),
          ('annual', FILOMENA, '2017-01-08', '2025-12-31', 4, 0.05, None),  # 2017 without its first week
          ('annual', FILOMENA, '2017-01-01', '2025-12-31', 4, 0.05, []),
          ('annual', '2021-01-01', '2018-01-01', '2025-12-31', 3, 0.05, None),
          ('monthly', FILOMENA, '2017-01-08', '2025-12-31', 4, 0.05, None)]


def _checked(args):
	try:
		return list(recovery.check(*args))
	except ValueError as e:
		return f'error: {e}'


def test_the_reference_counts_the_complete_seasons():
	got = [_checked(c) for c in CHECKS]
	assert [isinstance(x, list) for x in got] == [True, True, False, False, False, True, True, False, False, True, False,
	                                               False, True, False, True, True, True]
	assert 'the 4 seasons (06-01 to 09-15) before the event' in got[2] and got[2].endswith('start on 2017-06-01 or before')
	assert got[3].endswith('start on 2016-06-01 or before') and got[4].endswith('start on 2018-06-01 or before')
	assert got[7].endswith('start on 2017-11-01 or before')
	assert 'the 4 whole years (2017 to 2020) before the event' in got[8]  # the values of an annual series: calendar years
	assert got[8].endswith('start on 2017-01-01 or before')
	assert 'the 4 years before the event (2017-01-08 to 2021-01-08)' in got[10]  # a monthly one: to the day
	assert got[10].endswith('start on 2017-01-08 or before')
	assert '(2018 to 2020)' in got[11] and got[11].endswith('start on 2018-01-01 or before')


def test_the_start_of_the_error_works():
	for c in CHECKS:
		got = _checked(c)
		if isinstance(got, str):
			start = got.split('start on ')[1].split()[0]
			assert isinstance(_checked((*c[:2], start, *c[3:])), list), c


def test_the_seasons_checked_are_those_of_the_reference():
	"""With the first start that works, the reference has as many whole seasons as years asked."""
	for season in (None, SUMMER, ['01-01', '03-31'], ['11-01', '03-31'], ['10-01', '12-31'], ['12-01', '02-28']):
		for event in (FILOMENA, '2020-02-29', '2021-08-01', '2021-12-31'):
			ev = dt.date.fromisoformat(event)
			first = recovery.reference_start(ev, 3, season, 'annual')
			dates = [dt.date(y, 7, 1) for y in range(2010, 2024)]
			pre, _, _ = recovery.annual_masks(dates, ev, 3, season)
			assert pre.sum() == 3
			assert first == min(recovery.year_window(d.year, season)[0] for d, p in zip(dates, pre) if p)


def test_a_season_that_is_not_one_is_told():
	with pytest.raises(ValueError, match='MM-DD'):
		recovery.check('annual', FILOMENA, '2017-04-01', '2025-12-31', 3, season=['06-31', '09-15'])


def test_the_map_of_the_recovery_counts_the_seasons_too(monkeypatch):
	"""recovery_map with the same summers: the check lets it pass (it stops later, without Earth Engine)."""
	monkeypatch.setattr(services.areas, 'need_gdal', lambda: None)
	monkeypatch.setattr(services.areas, 'region', lambda *a, **k: (_ for _ in ()).throw(RuntimeError('no EE')))
	with pytest.raises(RuntimeError, match='no EE'):
		services.recovery_map({'bbox': [0, 0, 1, 1]}, 'NDVI', 'Sentinel-2', '2017-04-01', '2025-12-31', event=FILOMENA,
		                      season=SUMMER, reference_years=4)


def test_the_null_events_count_the_seasons_too():
	"""Nine summers and an event of January: the null event of January 2020 has its three summers (2017 to 2019)."""
	rows = _yearly(CASA)
	p = recovery.placebo(rows, 'annual', dt.date(2021, 1, 8), season=SUMMER)
	assert p['events'] == ['2020-01-08']
	assert p['metrics']['impact']['null'][0] is not None
	rows = _yearly(CASA, day='01-01')  # the whole years too
	assert recovery.placebo(rows, 'annual', dt.date(2021, 1, 8))['events'] == ['2020-01-08']


# a control that changed too ----------------------------------------------------------------------------------------

def _of(values, n=4, step='annual', season=SUMMER, event=dt.date(2021, 1, 8)):
	return recovery.of_series(values, step, event, n, season=season)


def test_the_control_of_filomena_changed_too():
	event = dt.date(2021, 1, 8)
	a, c = _of(_yearly(CASA)), _of(_yearly(RING))
	got = recovery.control_change(a, c, 'annual', event, 4, SUMMER)
	assert got['changed'] and got['reference_years'] == 4 and 0.02 < got['p_value'] < 0.1
	text = recovery.control_change_warning(got, c, 'ring')
	assert 'the control ring changed too' in text and '-8.7 %' in text and 'underestimates the impact' in text
	assert 'farther away' in text and 'weather' in text


def test_a_control_that_did_not_change_or_went_the_other_way():
	event = dt.date(2021, 1, 8)
	a = _of(_yearly(CASA))
	for values in ([0.4666, 0.5002, 0.4703, 0.4879, 0.4750, 0.48, 0.47, 0.48, 0.48],  # as its other years
	               [0.4666, 0.5002, 0.4703, 0.4879, 0.5900, 0.59, 0.59, 0.59, 0.59]):  # it rose, the affected area fell
		c = _of(_yearly(values))
		got = recovery.control_change(a, c, 'annual', event, 4, SUMMER)
		assert not got['changed'] and recovery.control_change_warning(got, c, 'ring') is None
	assert recovery.control_change(a, _of(_yearly(RING), 1), 'annual', event, 1, SUMMER) is None  # one year: no variation
	assert recovery.control_change(a, {'notes': ['no values'], 'gaps': 1.0}, 'annual', event, 4, SUMMER) is None


def test_a_change_of_the_control_that_hardly_matters_has_no_warning():
	"""A control almost without noise that falls 0.1 %: beyond its reference, but it does not move the difference."""
	event = dt.date(2021, 1, 8)
	c = _of(_yearly([0.48, 0.4801, 0.4799, 0.48, 0.4795, 0.48, 0.48, 0.48, 0.48]))
	got = recovery.control_change(_of(_yearly(CASA)), c, 'annual', event, 4, SUMMER)
	assert got['p_value'] < recovery.CONTROL_ALPHA and got['share_of_affected'] < 1 and not got['changed']


def test_the_warning_has_few_false_alarms():
	"""Annual controls without any change, 3 and 5 reference years: about 10 % have the warning (ALPHA, one-sided); a
	fixed 3 MAD, 20 and 13 %. And a monthly one, whose S95 is an extreme, is judged by the mean of its year."""
	rng = np.random.default_rng(4)
	event = dt.date(2021, 1, 1)
	fell = recovery.of_series(_yearly([0.5] * 5 + [0.49] * 2, 2016), 'annual', event, 5)  # as much as the noise
	fell['impact'], fell['direction'] = -0.01, 'decrease'
	for n, mads in ((3, 0.204), (5, 0.128)):
		x = 0.5 + rng.normal(0, 0.02, (3000, n + 2))
		dates = [dt.date(2021 - n + i, 7, 1) for i in range(n + 2)]
		fixed = alarms = 0
		for y in x:
			m = recovery.metrics(dates, y, event, 1, n, direction='decrease')
			fixed += (m['impact_mad'] or 0) < -3
			alarms += recovery.control_change(fell, m, 'annual', event, n)['changed']
		assert alarms / 3000 == pytest.approx(recovery.CONTROL_ALPHA, abs=0.02)
		assert fixed / 3000 == pytest.approx(mads, abs=0.025)
	alarms = 0
	fell = recovery.of_series([{'date': str(dt.date(2016 + i // 12, i % 12 + 1, 1)), 'value': 0.5 - 0.01 * (i >= 60)}
	                           for i in range(84)], 'monthly', event, 5, direction='decrease')
	for k in range(150):
		y = 0.5 + 0.1 * np.sin(np.arange(84) * np.pi / 6) + rng.normal(0, 0.02, 84) + np.repeat(rng.normal(0, 0.01, 7), 12)
		rows = [{'date': str(dt.date(2016 + i // 12, i % 12 + 1, 1)), 'value': v} for i, v in enumerate(y)]
		m = recovery.of_series(rows, 'monthly', event, 5, direction='decrease')
		alarms += recovery.control_change(fell, m, 'monthly', event, 5)['changed']
	assert alarms / 150 < 0.18


def _service(monkeypatch, rows):
	monkeypatch.setattr(timeseries, 'series', lambda *a, **k: (rows, 10))
	monkeypatch.setattr(services.areas, 'region', lambda r: None)
	monkeypatch.setattr(services, '_gaps', lambda *a, **k: [])
	monkeypatch.setattr(services, '_left_out', lambda *a, **k: [])


def test_the_service_warns_of_the_control(monkeypatch):
	rows = _yearly(CASA, region='casa') + _yearly(RING, region='ring') + \
		_yearly([0.47, 0.5, 0.47, 0.49, 0.48, 0.48, 0.47, 0.48, 0.48], region='far')
	_service(monkeypatch, rows)
	args = dict(start='2017-04-01', end='2025-12-31', event=FILOMENA, step='annual', season=SUMMER, reference_years=4)
	for control, warned in (('ring', True), ('far', False)):
		with warnings.catch_warnings(record=True) as caught:
			warnings.simplefilter('always')
			res = services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', affected='casa', control=control, **args)
		assert any(issubclass(w.category, coverage.ControlChangeWarning) for w in caught) == warned
		assert res['control_change']['changed'] == warned
		assert any('changed too' in w for w in res['warnings']) == warned
	with pytest.warns(coverage.ControlChangeWarning, match='the control ring changed too'):
		res = services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', pairs=[['casa', 'ring'], ['casa', 'far']], **args)
	assert [p['control_change']['changed'] for p in res['pairs']] == [True, False]


def test_the_control_of_a_map_that_changed_too():
	"""The pixels of the control ring of a map: the median of each year, as an annual series."""
	years = list(range(2017, 2026))
	noise = np.random.default_rng(1).normal(0, 0.01, (9, 20, 20))
	zone = np.full((20, 20), 2)
	zone[5:15, 5:15] = 1
	stack = np.where((zone == 1)[None], np.array(CASA)[:, None, None], np.array(RING)[:, None, None]) + noise
	got = recovery.map_control_change(stack, years, zone == 1, zone == 2, dt.date(2021, 1, 8), 4, 0.05, SUMMER)
	assert got[0]['changed'] and 'beyond_null' in recovery.control_change_warning(*got, 'ring', True)
	flat = np.where((zone == 1)[None], np.array(CASA)[:, None, None], 0.47 + 0.01 * (np.arange(9) % 3)[:, None, None]) + noise
	assert not recovery.map_control_change(flat, years, zone == 1, zone == 2, dt.date(2021, 1, 8), 4, 0.05, SUMMER)[0]['changed']
	assert recovery.map_control_change(stack, years, zone == 1, zone == 3, dt.date(2021, 1, 8), 4, 0.05, SUMMER) is None


def _without(rows, *years):
	return [r for r in rows if int(r['date'][:4]) not in years]


def test_a_year_without_images_is_not_a_reference_year():
	"""The steps filled by interpolation are no observations: they lie between their neighbours, and would count as years."""
	event = dt.date(2021, 1, 8)
	a = _of(_yearly(CASA))
	got = recovery.control_change(a, _of(_without(_yearly(RING), 2019)), 'annual', event, 4, SUMMER)
	alone = anomalies.p_value(RING[4], [RING[0], RING[1], RING[3]], False) / 2
	assert got['reference_years'] == 3 and got['p_value'] == pytest.approx(alone, abs=1e-4)
	assert recovery.control_change(a, _of(_without(_yearly(RING), 2021)), 'annual', event, 4, SUMMER) is None
	rows = [{'date': str(dt.date(2015 + i // 12, i % 12 + 1, 1)), 'value': 0.5 + 0.01 * ((i * 7) % 5)} for i in range(120)]
	event = dt.date(2021, 1, 1)
	whole = recovery.of_series(rows, 'monthly', event, 4)
	assert recovery.control_change(whole, whole, 'monthly', event, 4)['reference_years'] == 4
	less = recovery.of_series(_without(rows, 2018), 'monthly', event, 4)
	assert recovery.control_change(whole, less, 'monthly', event, 4)['reference_years'] == 3
	assert recovery.control_change(whole, recovery.of_series(_without(rows, 2021), 'monthly', event, 4), 'monthly', event, 4) is None


def test_the_share_is_that_of_the_means_of_the_test():
	event = dt.date(2021, 1, 8)
	got = recovery.control_change(_of(_yearly(CASA)), _of(_yearly(RING)), 'annual', event, 4, SUMMER)
	want = 100 * (RING[4] - np.mean(RING[:4])) / (CASA[4] - np.mean(CASA[:4]))
	assert got['share_of_affected'] == pytest.approx(want, abs=0.1)


def test_the_null_events_need_their_whole_reference():
	"""The period begins in the middle of the first window of the reference of the null event: there is none."""
	event = dt.date(2021, 1, 8)
	for start, season, n in (('2017-08-20', SUMMER, 0), ('2017-04-01', SUMMER, 1), ('2017-11-01', None, 0), ('2017-01-01', None, 1)):
		p = recovery.placebo(_yearly(CASA), 'annual', event, season=season, start=start)
		assert (p['n'] if p else 0) == n, (start, season)


def test_the_service_gives_the_start_to_the_null_events(monkeypatch):
	_service(monkeypatch, _yearly(CASA, region='casa'))
	seen = []
	monkeypatch.setattr(recovery, 'placebo', lambda *a, **k: seen.append(k.get('start')))
	services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', affected='casa', start='2017-04-01', end='2025-12-31',
	                          event=FILOMENA, step='annual', season=SUMMER, reference_years=3, placebo=True)
	_service(monkeypatch, _yearly(CASA, region='casa') + _yearly(RING, region='ring'))
	services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', pairs=[['casa', 'ring']], start='2017-04-01',
	                          end='2025-12-31', event=FILOMENA, step='annual', season=SUMMER, reference_years=3, placebo=True)
	assert len(seen) == 4 and all(str(x)[:10] == '2017-04-01' for x in seen)


def test_a_season_of_one_day_and_one_across_the_new_year():
	with pytest.raises(ValueError, match='the season is two days'):
		recovery.check('annual', FILOMENA, '2017-04-01', '2025-12-31', 3, season=['06-01'])


def test_the_map_refuses_a_winter_before_asking_for_another_start(monkeypatch):
	monkeypatch.setattr(services.areas, 'need_gdal', lambda: None)
	with pytest.raises(ValueError, match='a season inside the calendar year'):
		services.recovery_map({'bbox': [0, 0, 1, 1]}, 'NDVI', 'Sentinel-2', '2018-04-01', '2025-12-31', event=FILOMENA,
		                      season=['11-01', '03-31'], reference_years=3)


# a reference of the anomalies before their period ------------------------------------------------------------------

def test_a_reference_before_the_period_extends_the_series(monkeypatch):
	asked = {}

	def series(spec, *a, **k):
		asked.update(period=spec['period'])
		return _yearly(CASA, region='casa'), 10
	_service(monkeypatch, [])
	monkeypatch.setattr(timeseries, 'series', series)
	args = dict(step='annual', season=SUMMER, min_years=3)
	with pytest.warns(coverage.AnomalyReferenceWarning, match='starts on 2017-01-01'):
		res = services.anomalies({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', '2021-01-01', '2025-12-31',
		                         reference=['2017-01-01', '2020-12-31'], **args)
	assert str(asked['period'][0])[:10] == '2017-01-01' and res['reference'] == ['2017-01-01', '2020-12-31']
	assert res['start'] == '2017-01-01'
	assert any('the reference starts before the period' in w for w in res['warnings'])
	assert [r['in_reference'] for r in res['rows']] == [True] * 4 + [False] * 5
	same = services.anomalies({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', '2017-01-01', '2025-12-31',
	                          reference=['2017-01-01', '2020-12-31'], **args)
	assert same['rows'] == res['rows'] and same['episodes'] == res['episodes']
	assert not any('starts before the period' in w for w in same['warnings'])


FIRST_STEPS = [  # start, first day of the reference, season, whether the reference adds steps
	('1985-06-01', '1985-01-01', SUMMER, False), ('1985-01-01', '1984-09-16', SUMMER, False),
	('1985-07-01', '1985-01-01', SUMMER, True), ('1985-06-01', '1984-08-31', SUMMER, True),
	('1985-06-01', '1985-01-01', None, True), ('1985-06-01', '1985-06-01', None, False),
	('1985-10-01', '1985-07-01', ['10-01', '06-30'], False), ('1985-10-01', '1985-06-30', ['10-01', '06-30'], True)]


@pytest.mark.parametrize('start, first, season, adds', FIRST_STEPS)
def test_a_reference_that_adds_no_step_is_not_told(start, first, season, adds):
	said = anomalies.extended(start, (dt.date.fromisoformat(first), dt.date(2014, 12, 31)), season)
	assert bool(said) == adds


def test_the_service_does_not_tell_a_reference_with_the_same_first_summer(monkeypatch):
	_service(monkeypatch, [])
	monkeypatch.setattr(timeseries, 'series', lambda *a, **k: (_yearly(CASA, region='casa'), 10))
	res = services.anomalies({'wdpa_id': 1}, 'NDVI', 'Sentinel-2', '2017-06-01', '2025-12-31', step='annual', season=SUMMER,
	                         min_years=3, reference=['2017-01-01', '2020-12-31'])
	assert not any('starts before the period' in w for w in res['warnings'])
	assert [r['in_reference'] for r in res['rows']] == [True] * 4 + [False] * 5


def test_a_reference_after_the_period_gives_the_end_that_works():
	with pytest.raises(ValueError, match='must end inside the period.*give an end of 2021-12-31 or later'):
		anomalies.check('monthly', '2001-01-01', '2010-12-31', ['2018-01-01', '2021-12-31'])


# the strongest episode ---------------------------------------------------------------------------------------------

EPISODES = [{'region': 'casa', 'sign': 'negative', 'start': '2022-06-01', 'end': '2022-11-01', 'steps': 6, 'peak': -8.2,
             'intensity': -31.3, 'mean_z': -5.2},
            {'region': 'casa', 'sign': 'negative', 'start': '2024-07-01', 'end': '2024-10-01', 'steps': 4, 'peak': -9.5,
             'intensity': -21.0, 'mean_z': -5.3},
            {'region': 'casa', 'sign': 'negative', 'start': '2022-12-01', 'end': '2023-08-01', 'steps': 9, 'peak': -7.0,
             'intensity': -40.0, 'mean_z': -4.4}]


def _maps(*without):
	return [{'region': e['region'], 'start': e['start'], 'end': e['end'], 'map': None if i in without else {
		'start': '2017-01-01', 'end': '2020-12-31', 'other_start': e['start'], 'other_end': e['end'], 'season': None,
		'z': True, 'metric': 'mean'}} for i, e in enumerate(EPISODES)]


def test_the_strongest_episode_is_that_of_the_greatest_intensity(monkeypatch, capsys):
	def anomalies_(*a, **k):
		return {'episodes': EPISODES[:n], 'episode_maps': _maps(2)[:n], 'rows': [], 'summary': {}, 'threshold': 1.5,
		        'csv': None, 'episodes_csv': None, 'chart': None, 'title': 't', 'scale': 10}
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(services, 'anomalies', anomalies_)
	command = ['anomalies', 'NDVI', '--sensor', 'Sentinel-2', '--region', '{"wdpa_id": 1}', '--start', '2021-01-01',
	           '--end', '2025-12-31']
	n = 2
	cli.main(command)
	error = capsys.readouterr().err
	assert 'the strongest negative episode by intensity (casa, 2022-06-01 to 2022-11-01, peak -8.20, intensity -31.30)' in error
	assert 'positive' not in error
	n = 3  # the strongest one crosses the new year: it has no map, and the next one is not called the strongest
	cli.main(command)
	assert 'the strongest negative episode by intensity with a map (casa, 2022-06-01 to 2022-11-01,' in capsys.readouterr().err


def test_the_strongest_negative_and_the_strongest_positive(monkeypatch, capsys):
	"""A long wet episode does not hide the drought, the most extreme year: each sign has its episode and its map."""
	episodes = [{'region': 'baza', 'sign': s, 'start': a, 'end': b, 'steps': n, 'peak': p, 'intensity': i, 'mean_z': i / n}
	            for s, a, b, n, p, i in (('positive', '1992-01-01', '1993-01-01', 2, 1.9, 3.5),
	                                     ('negative', '2005-01-01', '2005-01-01', 1, -1.7, -1.7),
	                                     ('negative', '2016-01-01', '2016-01-01', 1, -3.03, -3.03))]
	maps = [{'region': 'baza', 'start': e['start'], 'end': e['end'], 'map': {
		'start': '2000-01-01', 'end': '2025-12-31', 'other_start': e['start'], 'other_end': e['end'][:4] + '-12-31',
		'season': ['07-01', '08-31'], 'z': True, 'metric': 'median'}} for e in episodes]
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(services, 'anomalies', lambda *a, **k: {
		'episodes': episodes, 'episode_maps': maps, 'rows': [], 'summary': {}, 'threshold': 1.5, 'csv': None,
		'episodes_csv': None, 'chart': None, 'title': 't', 'scale': 30})
	command = ['anomalies', 'LSWI', '--sensor', 'Landsat', '--region', '{"wdpa_id": 349461}', '--start', '1985-01-01',
	           '--end', '2026-12-31', '--step', 'annual']
	cli.main(command)
	lines = [x for x in capsys.readouterr().err.splitlines() if 'episode' in x]
	assert len(lines) == 2 and 'strongest negative' in lines[0] and '--other-start 2016-01-01 ' in lines[0]
	assert 'strongest positive' in lines[1] and '--other-start 1992-01-01 ' in lines[1]
	assert all('monitoreo compare-map LSWI --sensor Landsat' in x and x.endswith('--z') for x in lines)
	episodes[1].update(start='2005-01-01', end='2006-01-01', steps=2, intensity=-3.4, peak=-1.8)  # longer than 2016, not so dry
	cli.main(command)
	lines = [x for x in capsys.readouterr().err.splitlines() if 'episode' in x]
	assert lines[0] == 'The negative episode with the most extreme step is another one: baza, 2016-01-01 to 2016-01-01, peak -3.03'
	assert '--other-start 2005-01-01 ' in lines[1] and 'strongest positive' in lines[2] and len(lines) == 3
	episodes[1].update(end='2005-01-01', steps=1, intensity=-1.7, peak=-1.7)
	maps[0]['map'] = None  # one across the new year has no map: it says so, and the other one keeps its own
	cli.main(command)
	lines = [x for x in capsys.readouterr().err.splitlines() if 'episode' in x]
	assert '--other-start 2016-01-01 ' in lines[0]
	assert lines[1] == 'The strongest positive episode by intensity (baza, 1992-01-01 to 1993-01-01, peak +1.90) has no map on each pixel'


# the Earth Engine app ----------------------------------------------------------------------------------------------

APP = r"""
var fs = require('fs'), path = require('path'), vm = require('vm'), input = JSON.parse(fs.readFileSync(0, 'utf8'));
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f}); });
var mo = MonitorEO;
process.stdout.write(JSON.stringify({check: input.check.map(function (c) {
	try { return mo.recoveryCheck.apply(null, c); } catch (e) { return 'error: ' + e.message; } }),
of: input.of.map(function (c) {
	var r = mo.recoveryOf(c[0], c[1], ['casa', 'ring'], c[2], c[3], c[4], undefined, c[5]);
	return [r.control_change, r.control_change_warning]; }),
strongest: mo.strongestFirst(input.episodes).map(function (e) { return e.start; }),
before: input.before.map(function (c) { return mo.anomalyStart(c[0], c[1]); }),
extended: input.extended.map(function (c) { return mo.anomalyExtended(c[0], c[1], c[2]); })}));
"""


@node
def test_the_app_does_the_same():
	rng = np.random.default_rng(3)
	month = lambda drop: [{'date': str(dt.date(2015 + i // 12, i % 12 + 1, 1)), 'value': float(
		0.5 + 0.1 * np.sin(i * np.pi / 6) + rng.normal(0, 0.01) - (drop if i >= 72 else 0))} for i in range(120)]
	a, c, flat = month(0.2), month(0.1), month(0)
	cases = [(_yearly(CASA), _yearly(RING), 'annual', FILOMENA, 4, SUMMER),
	         (_yearly(CASA), _yearly(RING), 'annual', FILOMENA, 1, SUMMER),
	         (a, c, 'monthly', FILOMENA, 5, None), (a, flat, 'monthly', FILOMENA, 5, None),
	         (a, c, 'monthly', '2021-02-28', 3, None), (_yearly(CASA), _without(_yearly(RING), 2019), 'annual', FILOMENA, 4, SUMMER),
	         (_yearly(CASA), _without(_yearly(RING), 2021), 'annual', FILOMENA, 4, SUMMER),
	         (a, _without(c, 2018), 'monthly', FILOMENA, 5, None), (a, _without(c, 2021), 'monthly', FILOMENA, 5, None)]
	run = subprocess.run(['node', '-e', APP, GEE], input=json.dumps({
		'check': CHECKS, 'of': cases, 'episodes': EPISODES,
		'before': [['2021-01-01', ['2017-01-01', '2020-12-31']], ['2017-01-01', ['2018-01-01', '2020-12-31']]],
		'extended': [[a, [b, '2014-12-31'], season] for a, b, season, _ in FIRST_STEPS]}),
		capture_output=True, text=True, encoding='utf-8')
	assert run.returncode == 0, run.stderr[-2000:]
	got = json.loads(run.stdout)
	want = [[x[0], str(x[1]), *x[2:]] if isinstance(x, list) else x for x in map(_checked, CHECKS)]
	assert got['check'] == want
	assert got['strongest'] == ['2022-12-01', '2022-06-01', '2024-07-01']
	assert got['before'] == ['2017-01-01', '2017-01-01']
	assert got['extended'] == [anomalies.extended(a, (dt.date.fromisoformat(b), dt.date(2014, 12, 31)), season)
	                           for a, b, season, _ in FIRST_STEPS]
	changed = []
	for (a, c, step, event, n, season), (change, text) in zip(cases, got['of']):
		ev = dt.date.fromisoformat(event)
		ma = recovery.of_series(a, step, ev, n, season=season)
		mc = recovery.of_series(recovery.common(a, c, step), step, ev, n, season=season)
		mine = recovery.control_change(ma, mc, step, ev, n, season)
		assert (change is None) == (mine is None)
		if mine:
			assert change['changed'] == mine['changed'] and change['reference_years'] == mine['reference_years']
			assert change['p_value'] == pytest.approx(mine['p_value'], abs=2e-4)
			assert change['share_of_affected'] == pytest.approx(mine['share_of_affected'], abs=0.11)
		assert text == recovery.control_change_warning(mine, mc, 'ring')
		changed.append(bool(mine and mine['changed']))
	assert changed[:4] == [True, False, True, False]


# the season that a variable has when none is given -------------------------------------------------------------------

def test_the_melt_out_day_keeps_its_own_season(monkeypatch):
	"""The snow melt-out day is of January to August without a season: an event of October has the windows of its own year."""
	monkeypatch.setattr(services.areas, 'need_gdal', lambda: None)
	monkeypatch.setattr(services.areas, 'region', lambda *a, **k: (_ for _ in ()).throw(RuntimeError('no EE')))
	assert services.season_used('SMOD', 'Modis', None) == ['01-01', '08-31']
	assert services.season_used('SMOD', 'Modis', ['03-01', '07-31']) == ['03-01', '07-31']
	assert services.season_used('NDVI', 'Modis', None) is None and services.season_used(None, None, None) is None
	args = dict(end='2025-12-31', event='2021-10-01', reference_years=3)
	for call, more in ((services.recovery_map, {}), (services.recovery_metrics, {'step': 'annual'})):
		with pytest.raises(RuntimeError, match='no EE'):
			call({'bbox': [0, 0, 1, 1]}, 'SMOD', 'Modis', '2018-10-01', metric='melt', **args, **more)
		with pytest.raises(ValueError, match=r'3 seasons \(01-01 to 08-31\).*start on 2019-01-01 or before'):
			call({'bbox': [0, 0, 1, 1]}, 'SMOD', 'Modis', '2019-02-01', metric='melt', **args, **more)
		with pytest.raises(ValueError, match='start on 2018-01-01 or before'):
			call({'bbox': [0, 0, 1, 1]}, 'NDVI', 'Modis', '2018-10-01', **args, **more)


@node
def test_the_app_knows_the_season_of_the_melt_out_day():
	code = APP.split('process.stdout')[0] + """process.stdout.write(JSON.stringify([mo.seasonUsed({metric: 'melt'}, null),
	mo.seasonUsed({metric: 'melt'}, ['03-01', '07-31']), mo.seasonUsed({}, null)]));"""
	run = subprocess.run(['node', '-e', code, GEE], input='{}', capture_output=True, text=True, encoding='utf-8')
	assert run.returncode == 0, run.stderr[-2000:]
	assert json.loads(run.stdout) == [['01-01', '08-31'], ['03-01', '07-31'], None]
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		assert 'mo.seasonUsed(' in f.read()
