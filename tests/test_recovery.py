"""The recovery metrics after a disturbance (monitoreo.recovery, services.recovery_metrics) and their STL in numpy
(monitoreo.stl), without Earth Engine: STL as statsmodels computes it (when it is installed), the metrics of a series
with a known drop and recovery, the arguments refused before Earth Engine, the service with the series faked, its CSV,
references and README facts, and the command line. The test marked ee computes the fire of Lanjarón (2005)."""

import csv
import datetime as dt
import os

import numpy as np
import pytest

from monitoreo import cli, coverage, readme, recovery, references, report, services, stl, timeseries


def _monthly(start_year, years, f):
	return [{'date': dt.date(start_year + i // 12, i % 12 + 1, 1).isoformat(), 'value': f(i)} for i in range(12 * years)]


def _season(i):
	return 0.1 * np.sin(2 * np.pi * i / 12)


def test_stl_is_that_of_statsmodels():
	statsmodels = pytest.importorskip('statsmodels.tsa.seasonal')
	rng = np.random.default_rng(1)
	t = np.arange(240)
	y = 0.5 + 0.2 * np.sin(2 * np.pi * t / 12) + 0.0005 * t + rng.normal(0, 0.03, len(t))
	y[100] -= 0.6
	y[120:] -= 0.15
	for robust in (True, False):
		for period, seasonal, trend in ((12, 13, 13), (12, 7, None), (23, 25, 25)):
			kw = {'period': period, 'seasonal': seasonal, 'robust': robust, **({'trend': trend} if trend else {})}
			ref = statsmodels.STL(y, **kw).fit()
			season, tr, res = stl.stl(y, period, seasonal=seasonal, trend=trend, robust=robust)
			assert np.allclose(season, ref.seasonal, atol=1e-9) and np.allclose(tr, ref.trend, atol=1e-9), kw
			assert np.allclose(season + tr + res, y)


def test_stl_refuses_what_it_cannot_decompose():
	with pytest.raises(ValueError, match='two cycles'):
		stl.stl(np.ones(20), 12)
	with pytest.raises(ValueError, match='without missing values'):
		stl.stl(np.r_[np.ones(30), np.nan], 12)


def test_the_metrics_of_a_drop_and_its_recovery():
	"""A monthly series of 0.6 with a season, which drops to 0.3 the month of the event (2010-07) and recovers
	linearly in 4 years, with a noise of 0.02: a decrease, S95 near -0.3, back in the reference in about 4 years, and
	recovered."""
	event = dt.date(2010, 7, 15)
	noise = np.random.default_rng(3).normal(0, 0.02, 144)

	def f(i):
		d = dt.date(2005 + i // 12, i % 12 + 1, 1)
		after = (d - dt.date(2010, 7, 1)).days / 365.25
		loss = 0 if after < 0 else max(0.0, 0.3 * (1 - after / 4))
		return 0.6 - loss + _season(i) + noise[i]
	m = recovery.of_series(_monthly(2005, 12, f), 'monthly', event)
	assert m['direction'] == 'decrease' and -0.45 < m['S95'] < -0.2 and m['impact_pct'] < -30
	# S95 of Marcos et al. (2023) is the near-maximum impact: the percentile 5 of the first year in a drop (negative),
	# the 95 in a rise, minus the median; the minimum effect is that of the other end of the year, always smaller
	year1 = m['_series']['deseasonalized'][[event <= d < recovery.add_years(event, 1) for d in m['_series']['dates']]]
	assert m['S95'] == m['impact'] == pytest.approx(np.percentile(year1, 5) - m['reference']['median'])
	assert m['minimum_effect'] == pytest.approx(m['reference']['median'] - np.percentile(year1, 95))
	assert m['S95'] < 0 and m['impact_mad'] < 0 and 0 < m['minimum_effect'] < abs(m['S95'])
	rise = recovery.of_series([dict(r, value=1.2 - r['value']) for r in _monthly(2005, 12, f)], 'monthly', event)
	assert rise['direction'] == 'increase' and rise['impact'] > 0 and rise['impact_pct'] > 0 and rise['S95'] == rise['impact']
	assert 0 < rise['minimum_effect'] < rise['S95']
	assert 0 <= m['DIT_years'] < 1 and 3 < m['RRT_years'] < 5 and m['recovered_pct'] > 90
	assert m['reference']['from'] >= '2007-07-01' and m['gaps'] == 0
	assert m['trends']['before']['n'] == 5 and m['anomalies']['z_min_first_year'] < -2
	assert 0.15 < m['seasonal_amplitude']['before'] < 0.22  # the 0.1 * sin of the season, smoothed by STL


def test_the_difference_uses_the_steps_of_both():
	"""The same seasonal series in both areas, the affected one without its winters (snow): their difference is 0 on
	every step, without the winter peaks of subtracting two series filled each on its own, and the gaps are told."""
	import math
	months = [dt.date(2010 + i // 12, i % 12 + 1, 1) for i in range(120)]
	value = {d: 0.5 + 0.3 * math.sin(2 * math.pi * (d.month - 4) / 12) for d in months}
	control = [{'date': str(d), 'value': value[d]} for d in months]
	affected = [{'date': str(d), 'value': None if d.month in (12, 1, 2) else value[d]} for d in months]
	diff = recovery.difference(affected, control, 'monthly')
	assert len(diff) == 90 and max(abs(r['value']) for r in diff) < 1e-12
	assert [r['date'] for r in recovery.common(affected, control, 'monthly')] == [r['date'] for r in diff]
	m = recovery.of_series(diff, 'monthly', dt.date(2015, 7, 1), relative=False)
	assert max(abs(v) for v in m['_series']['values']) < 1e-12
	g = recovery.gaps(affected, control, 'monthly')
	assert g['control'] == 0 and g['affected'] == g['union'] > 0.2
	assert 'fills the rest' in recovery.gaps_warning(g) and recovery.gaps_warning(recovery.gaps(control, control, 'monthly')) is None


def test_the_null_events():
	"""A monthly series of 25 years with a drop of 0.3 the month of the event (2025-07) and one without it: 21 null
	events on 15 July of 2004 to 2024, each with 3 years before it and at most a year after it, all before the month of
	the event; the drop is beyond all of them (p 1/22), the series without it is not (and warns)."""
	event = dt.date(2025, 7, 15)
	noise = np.random.default_rng(7).normal(0, 0.02, 12 * 27)

	def f(drop):
		def value(i):
			d = dt.date(2001 + i // 12, i % 12 + 1, 1)
			return 0.6 - (drop if dt.date(2025, 7, 1) <= d < dt.date(2026, 7, 1) else 0) + _season(i) + noise[i]
		return value
	for drop in (0.3, 0.0):
		rows = _monthly(2001, 26, f(drop))
		m = recovery.of_series(rows, 'monthly', event)
		p = recovery.placebo(rows, 'monthly', event, m)
		assert p['n'] == 21 and p['events'][0] == '2004-07-15' and p['events'][-1] == '2024-07-15'
		assert p['years_after'][-1] == pytest.approx(0.96, abs=0.01) and max(p['years_after']) <= 1.01
		item = p['metrics']['impact_mad']
		assert item['observed'] == round(m['impact_mad'], 4) and len(item['null']) == 21
		if drop:
			assert item['p_value'] == pytest.approx(1 / 22, abs=1e-4) and item['percentile'] == 0
			assert recovery.placebo_warning(p) is None
		else:
			assert item['p_value'] > 0.05 and 'null events' in recovery.placebo_warning(p, 'the flat one')
	short = _monthly(2018, 8, f(0.3))
	few = recovery.placebo(short, 'monthly', event, recovery.of_series(short, 'monthly', event))
	assert few['n'] == 4 and 'cannot go below 0.20' in recovery.placebo_warning(few)
	assert recovery.placebo(_monthly(2023, 3, f(0.3)), 'monthly', event) is None


def test_the_null_events_of_an_annual_series():
	"""An annual series dated on 1 January of each year and a fire of September: the year of the fire (its window holds
	it) is never in a null event, so that no null event sees the drop; and a recovery time is compared only with the
	null events with as many years after them."""
	rng = np.random.default_rng(2)
	rows = [{'date': f'{y}-01-01', 'value': 0.6 + rng.normal(0, 0.01) - (0.3 if y in (2015, 2016) else 0)}
	        for y in range(1995, 2024)]
	event = dt.date(2015, 9, 15)
	p = recovery.placebo(rows, 'annual', event, recovery.of_series(rows, 'annual', event))
	impact = p['metrics']['impact_mad']
	assert p['events'][-1] == '2014-09-15' and impact['null'][-1] is None  # its first year would be that of the fire
	assert max(abs(v) for v in impact['null'] if v is not None) < 50 < abs(impact['observed'])
	assert impact['p_value'] == pytest.approx(1 / 17, abs=1e-4) and impact['compared'] == 16
	rrt = p['metrics']['RRT_years']
	if rrt['observed'] is not None:
		assert rrt['compared'] == sum(w >= rrt['observed'] for w in p['years_after'])


def test_the_trend_does_not_fall_before_the_event():
	"""A monthly series of 0.6 with a season that falls to 0.15 the month of a fire (8 September 2022) and recovers in
	2 years: a single STL spreads the fall over its window of 13 months, so that its trend fell months before the event
	(the end-to-end test of 2026-12, Los Guájares); fitted apart before and after it, the trend before the event stays at
	0.6, the reference is that of the steps that end before it (not September 2022, which holds the event), and tINF is
	at most 2 months after it."""
	event = dt.date(2022, 9, 8)
	noise = np.random.default_rng(7).normal(0, 0.01, 96)

	def f(i):
		d = dt.date(2018 + i // 12, i % 12 + 1, 1)
		after = (d - dt.date(2022, 9, 1)).days / 365.25
		loss = 0 if after < 0 else max(0.0, 0.45 * (1 - after / 2))
		return 0.6 - loss + _season(i) + noise[i]
	rows = _monthly(2018, 8, f)
	dates, y, _ = recovery.regular(rows, 'monthly')
	season, tr, notes = recovery.split_stl(dates, y, event, 12, 13)
	before = np.array([d < dt.date(2022, 9, 1) for d in dates])
	assert notes == [] and np.all(np.abs(tr[before] - 0.6) < 0.03), tr[before][-6:]
	single = stl.stl(y, 12, seasonal=13, trend=13, robust=True)[1]
	assert single[before][-3:].min() < 0.5  # the single fit falls before the event
	m = recovery.of_series(rows, 'monthly', event)
	assert m['reference']['to'] == '2022-08-01' and m['reference']['median'] == pytest.approx(0.6, abs=0.01)
	assert m['tINF'] <= '2022-11-01' and m['DIT_years'] < 0.2
	# a part shorter than two years takes the seasonal component of the other, and says so
	short = recovery.split_stl(dates[:66], y[:66], event, 12, 13)
	assert 'fewer than two years after the event' in short[2][0] and np.all(np.isfinite(short[0]))


def test_gaps_differences_and_annual_series():
	rows = _monthly(2000, 6, lambda i: 1.0 + i)
	rows[5]['value'] = None
	dates, y, gaps = recovery.regular(rows, 'monthly')
	assert y[5] == 6.0 and round(gaps, 4) == round(1 / 72, 4)  # filled by linear interpolation
	diff = recovery.difference(rows, _monthly(2000, 6, lambda i: 0.5), 'monthly')
	assert diff[0] == {'date': '2000-01-01', 'value': 0.5}
	yearly = [{'date': f'{y}-01-01', 'value': 1.0 + 0.01 * (y % 3) if y < 2010 else 0.5 + 0.1 * (y - 2010)} for y in range(2000, 2021)]
	m = recovery.of_series(yearly, 'annual', dt.date(2010, 3, 1))
	assert m['direction'] == 'decrease' and 'seasonal_amplitude' not in m and m['RRT_years'] is not None


def test_the_arguments_are_checked_before_earth_engine():
	assert recovery.check('monthly', '2005-09-22', '1995-01-01', '2020-12-31')[1] == dt.date(2005, 9, 22)
	for args, match in ((('daily', '2005-09-22', '1995-01-01', '2020-12-31'), 'monthly'),
	                    (('monthly', '22/09/2005', '1995-01-01', '2020-12-31'), 'YYYY-MM-DD'),
	                    (('monthly', '2025-09-22', '1995-01-01', '2020-12-31'), 'not inside the period'),
	                    (('monthly', '2005-09-22', '2004-01-01', '2020-12-31'), 'the 3 years before')):
		with pytest.raises(ValueError, match=match):
			recovery.check(*args)
	with pytest.raises(ValueError, match='equilibrium'):
		recovery.check('monthly', '2005-09-22', '1995-01-01', '2020-12-31', equilibrium=5)
	with pytest.raises(ValueError, match='season'):  # the rest of each year would be filled by interpolation
		recovery.check('monthly', '2005-09-22', '1995-01-01', '2020-12-31', season=['06-01', '09-30'])
	assert recovery.check('annual', '2005-09-22', '1995-01-01', '2020-12-31', season=['06-01', '09-30'])[0] == 'annual'


def test_the_trends_have_the_continuity_correction_of_the_script():
	"""Four rising yearly means: p 0.0894 with the continuity correction (not significant; 0.0415 without it)."""
	t = recovery._trend([2001, 2002, 2003, 2004], [1.0, 2.0, 3.0, 4.0])
	assert t['tau'] == 1.0 and t['p_value'] == 0.0894 and not t['significant'] and t['sen_per_year'] == 1.0
	assert recovery._trend([2001, 2002, 2003, 2004, 2005], [1.0, 2.0, 3.0, 4.0, 5.0])['p_value'] == 0.0275


def test_the_service(monkeypatch, tmp_path):
	event = dt.date(2010, 7, 15)

	noise = np.random.default_rng(5).normal(0, 0.01, 144)  # without it the reference has a MAD of 0, an empty interval

	def affected(i):
		d = dt.date(2005 + i // 12, i % 12 + 1, 1)
		return 0.6 - (0.3 if dt.date(2010, 7, 1) <= d < dt.date(2012, 1, 1) else 0) + _season(i) + noise[i]
	rows = [dict(r, region='burned', n_pixels=10, n_images=2) for r in _monthly(2005, 12, affected)] + \
		[dict(r, region='ring', n_pixels=10, n_images=2) for r in _monthly(2005, 12, lambda i: 0.6 + _season(i))]
	got = {}

	def series(spec, regions, step, metric, stat, scale, progress=None, steps=None, **kw):
		got.update(step=step, kw=kw)
		return rows, 30
	monkeypatch.setattr(timeseries, 'series', series)
	monkeypatch.setattr(services.areas, 'region', lambda r: None)
	path = str(tmp_path / 'recovery.csv')
	res = services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2005-01-01', '2016-12-31', event=str(event),
	                                affected='burned', control='ring', csv=path)
	assert [r['series'] for r in res['rows']] == ['affected', 'control', 'difference']
	assert res['rows'][2]['region'] == 'burned - ring' and res['metrics']['control'].get('direction') is not None
	assert res['rows'][0]['direction'] == 'decrease' and res['rows'][0]['RRT_years'] < 3
	with open(path, encoding='utf-8') as f:
		assert next(csv.reader(f))[:len(services.RECOVERY_COLUMNS)] == services.RECOVERY_COLUMNS
	ids = [r['id'] for r in res['references']]
	assert {'marcos2023', 'cleveland1990', 'mann1945', 'sen1968', 'stewartoaten1986'} <= set(ids)
	assert set(res['pre_fit']) == {'steps', 'r', 'difference_sd', 'trend'} and res['pre_fit']['steps'] > 0
	gap = pytest.approx(10 / 132, abs=1e-3)  # May 2012 to February 2013, without Landsat 5 nor 8
	assert res['gaps'] == {'affected': gap, 'control': gap, 'union': gap} and 'placebo' not in res
	with pytest.warns(coverage.PlaceboWarning, match='only 2 null events in burned - ring'):
		res = services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2005-01-01', '2016-12-31',
		                                event=str(event), affected='burned', control='ring', placebo=True)
	assert set(res['placebo']) == {'affected', 'control', 'difference'}
	assert res['placebo']['difference']['events'] == ['2008-07-15', '2009-07-15']
	assert {'abadie2010', 'north2002'} <= {r['id'] for r in res['references']}
	# the direction given (e2e N3): to the three series and the null events, a note where the first year disagrees
	with pytest.warns(coverage.PlaceboWarning):
		res = services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2005-01-01', '2016-12-31',
		                                event=str(event), affected='burned', control='ring', placebo=True,
		                                direction='increase', csv=path)
	assert [r['direction'] for r in res['rows']] == ['increase'] * 3 and res['direction'] == 'increase'
	assert any('against the direction given (increase)' in n for n in res['metrics']['affected']['notes'])
	assert res['title'].endswith('direction given: increase')
	with open(path, encoding='utf-8') as f:
		table = list(csv.DictReader(f))
	assert {r['direction_given'] for r in table} == {'increase'}
	# the null events take it too: their impact is the percentile 95 of their first year, not that of their own median
	burned = [r for r in rows if r['region'] == 'burned']
	null = res['placebo']['affected']['metrics']['impact']['null']
	assert null == recovery.placebo(burned, 'monthly', event, direction='increase')['metrics']['impact']['null']
	assert null != recovery.placebo(burned, 'monthly', event)['metrics']['impact']['null']
	with pytest.raises(ValueError, match="direction: 'decrease' or 'increase'"):
		recovery.of_series(rows[:120], 'monthly', event, direction='Decrease')
	given = services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2005-01-01', '2016-12-31', event=str(event),
	                                  affected='burned', control='ring', direction='decrease')
	auto = services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2005-01-01', '2016-12-31', event=str(event),
	                                 affected='burned', control='ring')
	assert given['rows'][0] == auto['rows'][0] and auto['direction'] is None  # the same as that of the first year
	calls = []
	monkeypatch.setattr(timeseries, 'series', lambda *a, **k: calls.append(1))
	with pytest.raises(ValueError, match="direction: 'decrease' or 'increase'"):
		services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2005-01-01', '2016-12-31', event=str(event),
		                          direction='down')
	assert calls == []  # before Earth Engine
	monkeypatch.setattr(timeseries, 'series', series)
	with pytest.raises(ValueError, match='one of burned, ring'):
		services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2005-01-01', '2016-12-31', event=str(event))
	with pytest.raises(ValueError, match='another feature'):
		services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2005-01-01', '2016-12-31', event=str(event),
		                          affected='burned', control='burned')


def test_pairs_the_baci_of_several_affected_areas(monkeypatch, tmp_path):
	"""Several fenced plots (or treated stands) and their controls in one call: the three series of each pair."""
	event = dt.date(2018, 6, 1)

	def plot(gain):
		def f(i):
			d = dt.date(2014 + i // 12, i % 12 + 1, 1)
			return 0.3 + (gain if d >= event else 0) + _season(i)
		return f
	rows = []
	for name, f in (('fence1', plot(0.2)), ('around1', plot(0)), ('fence2', plot(0.05)), ('around2', plot(0))):
		rows += [dict(r, region=name, n_pixels=10, n_images=2) for r in _monthly(2014, 10, f)]
	monkeypatch.setattr(timeseries, 'series', lambda *a, **k: (rows, 10))
	monkeypatch.setattr(services.areas, 'region', lambda r: None)
	res = services.recovery_metrics({'file': 'plots.gpkg'}, 'MSAVI2', 'Sentinel-2', '2014-01-01', '2023-12-31',
	                                event=str(event), pairs=[['fence1', 'around1'], {'affected': 'fence2',
	                                                                                 'control': 'around2'}],
	                                csv=str(tmp_path / 'pairs.csv'), chart=str(tmp_path / 'pairs.png'))
	assert [r['region'] for r in res['rows']] == ['fence1', 'around1', 'fence1 - around1', 'fence2', 'around2',
	                                              'fence2 - around2']
	assert set(res['metrics']) == {'fence1 | around1', 'fence2 | around2'} and len(res['pairs']) == 2
	assert all(p['pre_fit']['steps'] > 0 for p in res['pairs'])
	assert res['rows'][2]['direction'] == 'increase' and res['affected'] == ['fence1', 'fence2']
	given = services.recovery_metrics({'file': 'plots.gpkg'}, 'MSAVI2', 'Sentinel-2', '2014-01-01', '2023-12-31',
	                                  event=str(event), pairs=[['fence1', 'around1'], ['fence2', 'around2']],
	                                  direction='decrease')
	assert {r['direction'] for r in given['rows']} == {'decrease'} and given['direction'] == 'decrease'
	assert os.path.exists(res['csv']) and (res['chart'] is None or os.path.exists(res['chart']))
	facts = dict(report.item_facts('recovery_metrics', {'region': {'file': 'plots.gpkg'}, 'variable': 'MSAVI2',
	                                                    'sensor': 'Sentinel-2', 'start': '2014-01-01',
	                                                    'end': '2023-12-31', 'event': str(event),
	                                                    'pairs': [['fence1', 'around1'], ['fence2', 'around2']]}, {}))
	assert facts['Areas'].startswith('2 pairs') and 'fence2 and around2' in facts['Areas']
	for bad, message in (([['fence1', 'fence1']], 'two features'), ([['fence1']], r'each pair is \[affected'),
	                     ([], 'a list of'), ([['fence1', 'around1'], ['fence1', 'around1']], 'repeated')):
		with pytest.raises(ValueError, match=message):
			services.recovery_metrics({'file': 'plots.gpkg'}, 'MSAVI2', 'Sentinel-2', '2014-01-01', '2023-12-31',
			                          event=str(event), pairs=bad)
	with pytest.raises(ValueError, match='give no affected, control nor ring'):
		services.recovery_metrics({'file': 'plots.gpkg'}, 'MSAVI2', 'Sentinel-2', '2014-01-01', '2023-12-31',
		                          event=str(event), pairs=[['fence1', 'around1']], ring=True)
	twice = rows + [dict(r, region='around1') for r in rows if r['region'] == 'around2']
	monkeypatch.setattr(timeseries, 'series', lambda *a, **k: (twice, 10))
	with pytest.raises(ValueError, match='several features named around1'):
		services.recovery_metrics({'file': 'plots.gpkg'}, 'MSAVI2', 'Sentinel-2', '2014-01-01', '2023-12-31',
		                          event=str(event), pairs=[['fence1', 'around1']])
	monkeypatch.setattr(timeseries, 'series', lambda *a, **k: (rows, 10))
	assert [k for k, _ in report.TABLES['recovery_metrics'][1]][:2] == ['series', 'region']
	with pytest.raises(ValueError, match='fence9 is not a feature'):
		services.recovery_metrics({'file': 'plots.gpkg'}, 'MSAVI2', 'Sentinel-2', '2014-01-01', '2023-12-31',
		                          event=str(event), pairs=[['fence9', 'around1']])


def test_the_command_line_gives_the_direction(monkeypatch):
	"""monitoreo recovery --direction reaches services.recovery_metrics; without it, None (that of the first year)."""
	calls = []

	def fake(region, **kw):
		calls.append(kw)
		return {'rows': [], 'metrics': {}, 'title': 't', 'csv': None, 'chart': None, 'pre_fit': None, 'gaps': None,
		        'affected': 'a', 'control': None, 'unit': '', 'scale': 30, 'event': '2017-04-27'}
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(services, 'recovery_metrics', fake)
	base = ['recovery', 'NDVI', '--sensor', 'Landsat', '--region', '{"bbox": [-4.9, 43.1, -4.8, 43.2]}', '--start',
	        '2013-01-01', '--end', '2021-12-31', '--event', '2017-04-27']
	for extra in ([], ['--direction', 'decrease']):
		try:
			cli.main(base + extra)
		except SystemExit as e:
			assert not e.code, e.code
	assert [c['direction'] for c in calls] == [None, 'decrease']
	with pytest.raises(SystemExit):
		cli.main(base + ['--direction', 'down'])


def test_readme_report_and_command_line(capsys):
	assert 'S95' in readme.COLUMNS and 'recovery_metrics' in report.METHODS and 'recovery_metrics' in references.EARTH_ENGINE
	args = {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': '1995-01-01',
	        'end': '2020-12-31', 'event': '2005-09-22', 'affected': 'burned', 'control': 'ring', 'reference_years': 10}
	facts = dict(report.item_facts('recovery_metrics', args, {'scale': 30}))
	assert facts['Event'] == '2005-09-22' and 'control ring' in facts['Areas'] and '10 years' in facts['Reference']
	with pytest.raises(SystemExit):
		cli.main(['recovery', '--help'])
	text = ' '.join(capsys.readouterr().out.split())
	assert '--event' in text and '--control' in text and '--reference-years' in text and '--pairs' in text
	assert '--placebo' in text and 'null events' in text


ZONES = '/Users/javier/Downloads/Claude/everest/resultados/sierra_nevada/zonas.gpkg'


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT') or not os.path.exists(ZONES), reason='EE_PROJECT or the zones')
def test_the_fire_of_lanjaron():
	"""The NDVI of Landsat of the fire of Lanjarón (2005-09-22) and its control, with the arguments of the EVEREST case
	study: the same metrics as the script that this module ports (checked on 2026-11-27, 23 minutes)."""
	services.init()
	where = [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1300, 'max': 2292},
	         {'landcover': 'CORINE', 'year': 2000, 'exclude': ['water', 'built', 'cropland', 'bare']}]
	res = services.recovery_metrics({'file': ZONES, 'name_field': 'region'}, 'NDVI', 'Landsat', '1984-03-16',
	                                '2026-10-31', event='2005-09-22', affected='afectada', control='control',
	                                reference_years=10, scale=60, quality={'water': False}, where=where)
	a, d = res['metrics']['affected'], res['metrics']['difference']
	assert a['direction'] == 'decrease' and abs(a['minimum_effect'] - 0.1524) < 0.0005 and a['S95'] == a['impact'] < 0 and a['impact_pct'] == -61.3
	assert (a['DIT_years'], a['RRT_years'], a['RET_years'], a['recovered_pct']) == (0.52, 6.61, 8.52, 95.4)
	assert abs(d['minimum_effect'] - 0.1493) < 0.0005 and d['RRT_years'] is None and d['RET_years'] == 15.52


def test_the_year_of_the_event_is_neither_reference_nor_first_year():
	"""Annual values dated 1 July: the year whose window (the calendar year, or the season) holds the event is out of
	the reference and of the first year after it, as part of its images are before the event and part after it."""
	d = [dt.date(y, 7, 1) for y in range(2010, 2021)]
	pre, post, year1 = recovery.annual_masks(d, dt.date(2015, 8, 10), 3)
	assert [x.year for x, k in zip(d, pre) if k] == [2012, 2013, 2014]
	assert [x.year for x, k in zip(d, post) if k][0] == 2016 and [x.year for x, k in zip(d, year1) if k] == [2016]
	# a summer season (06-01 to 08-31) that holds the event: 2015 out; one after it (09-01 to 10-31): 2015 is the first
	pre, post, year1 = recovery.annual_masks(d, dt.date(2015, 8, 10), 3, ['06-01', '08-31'])
	assert [x.year for x, k in zip(d, pre) if k] == [2012, 2013, 2014] and [x.year for x, k in zip(d, year1) if k] == [2016]
	pre, post, year1 = recovery.annual_masks(d, dt.date(2015, 8, 10), 3, ['09-01', '10-31'])
	assert [x.year for x, k in zip(d, pre) if k] == [2012, 2013, 2014] and [x.year for x, k in zip(d, year1) if k] == [2015]
	# a spring season (03-01 to 05-31) before the event: 2015 is in the reference
	pre, _, year1 = recovery.annual_masks(d, dt.date(2015, 8, 10), 3, ['03-01', '05-31'])
	assert [x.year for x, k in zip(d, pre) if k] == [2013, 2014, 2015] and [x.year for x, k in zip(d, year1) if k] == [2016]
	# a season across the new year (11-01 to 03-31): the window of 2014 ends on 1 April 2015
	pre, _, year1 = recovery.annual_masks(d, dt.date(2015, 8, 10), 3, ['11-01', '03-31'])
	assert [x.year for x, k in zip(d, pre) if k] == [2012, 2013, 2014] and [x.year for x, k in zip(d, year1) if k] == [2015]
	assert recovery.year_window(2015, ['11-01', '03-31']) == (dt.date(2015, 11, 1), dt.date(2016, 4, 1))


def test_an_annual_series_has_not_the_year_of_the_event_in_its_reference():
	"""A drop in August 2010 seen in the yearly values of 2010 (half of the year after it): the reference is 2007-2009
	(not 2008-2010, lowered by the drop) and the impact is that of 2011, the first whole year after it."""
	values = {y: 1.0 for y in range(2000, 2021)}
	values.update({2010: 0.7, 2011: 0.4, 2012: 0.6, 2013: 0.8, 2014: 1.0})
	rows = [{'date': f'{y}-01-01', 'value': v} for y, v in values.items()]
	m = recovery.of_series(rows, 'annual', dt.date(2010, 8, 1))
	assert m['reference']['from'] == '2007-07-01' and m['reference']['to'] == '2009-07-01'
	assert m['reference']['median'] == 1.0 and m['impact'] == pytest.approx(-0.6) and m['direction'] == 'decrease'
	assert m['anomalies']['reference_years'] == list(range(2000, 2010))
def test_how_the_control_followed_the_affected_area_before_the_event():
	"""pre_fit: the correlation of the anomalies (the seasons out: two series with the same season and independent
	noise have r near 0, not near 1), the standard deviation of the difference and its trend; a warning when the
	difference had a trend before the event (a control that diverged) or when the anomalies do not go together."""
	rng = np.random.default_rng(5)
	n = 12 * 8
	common_ = rng.normal(0, 0.05, n)  # the weather of the region, in both
	a = _monthly(2010, 8, lambda i: 0.5 + _season(i) + common_[i] + rng.normal(0, 0.01))
	c = _monthly(2010, 8, lambda i: 0.4 + _season(i) + common_[i] + rng.normal(0, 0.01))
	event = dt.date(2016, 8, 1)
	fit = recovery.pre_fit(a, c, 'monthly', event)
	assert fit['steps'] == 72 and fit['r'] > 0.9 and fit['difference_sd'] < 0.03
	assert not fit['trend']['significant'] and recovery.pre_fit_warning(fit) is None
	noise = _monthly(2010, 8, lambda i: 0.4 + _season(i) + rng.normal(0, 0.05))
	assert abs(recovery.pre_fit(a, noise, 'monthly', event)['r']) < 0.3  # the season alone does not correlate them
	drift = _monthly(2010, 8, lambda i: 0.4 + _season(i) + common_[i] + 0.002 * i)  # the control rises before the event
	fit = recovery.pre_fit(a, drift, 'monthly', event)
	text = recovery.pre_fit_warning(fit, 'burned', 'ring')
	assert fit['trend']['significant'] and fit['trend']['sen_per_year'] < 0
	assert text.startswith('the control ring did not follow the affected area burned: their difference had a trend '
	                       'before the event (-0.0243 per year, Mann-Kendall p ')
	opposite = _monthly(2010, 8, lambda i: 0.4 + _season(i) - common_[i])
	assert 'do not go together (r -' in recovery.pre_fit_warning(recovery.pre_fit(a, opposite, 'monthly', event))
	assert recovery.pre_fit(a, c, 'monthly', dt.date(2010, 3, 1)) == {'steps': 0, 'r': None, 'difference_sd': None,
	                                                                    'trend': None}
