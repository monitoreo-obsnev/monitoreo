"""The recovery on each pixel (services.recovery_map, monitoreo.recovery.pixel_metrics), without Earth Engine: each pixel
gets the metrics that recovery_metrics gives to the same annual series, its gaps filled, the pixels without reference
or without years after left out, the README of its bands and the command line. The test marked ee maps the fire of
Lanjarón (2005)."""

import datetime as dt
import os
import warnings

import numpy as np
import pytest

from monitoreo import cli, coverage, publish, readme, recovery, references, report, services


def _series(drop, back, years=range(1999, 2021), noise=0.0, seed=0):
	rng = np.random.default_rng(seed)
	out = []
	for y in years:
		v = 0.6 - (drop * max(0.0, 1 - (y - 2006) / back) if y >= 2006 else 0.0)
		out.append(v + rng.normal(0, noise))
	return np.array(out)


def test_each_pixel_has_the_metrics_of_its_annual_series():
	years = list(range(1999, 2021))
	event = dt.date(2005, 9, 22)
	a, b = _series(0.3, 5, noise=0.02, seed=1), _series(0.1, 12, noise=0.02, seed=2)
	c = _series(0.2, 3, noise=0.02, seed=3)
	c[[3, 10]] = np.nan  # gaps, filled as of_series fills them
	d = np.full(len(years), np.nan)
	d[-5:] = 0.5  # no year before the event: no metrics
	stack = np.empty((len(years), 2, 2))
	stack[:, 0, 0], stack[:, 0, 1], stack[:, 1, 0], stack[:, 1, 1] = a, b, c, d
	got = recovery.pixel_metrics(stack, years, event)
	for (i, j), y in (((0, 0), a), ((0, 1), b), ((1, 0), c)):
		rows = [{'date': f'{yr}-01-01', 'value': None if np.isnan(v) else float(v)} for yr, v in zip(years, y)]
		m = recovery.of_series(rows, 'annual', event)
		assert got['reference_median'][i, j] == pytest.approx(m['reference']['median'])
		assert got['direction'][i, j] == (-1 if m['direction'] == 'decrease' else 1)
		for band in ('S95', 'impact', 'impact_pct', 'impact_mad', 'DIT_years', 'RRT_years', 'RET_years',
		             'recovered_pct'):
			want = m.get(band)
			assert (np.isnan(got[band][i, j]) if want is None else got[band][i, j] == pytest.approx(want)), (i, j, band)
	assert np.isnan(got['reference_median'][1, 1]) and got['n_years'][1, 1] == 5 and got['n_years'][1, 0] == 20
	assert set(got) == set(recovery.PIXEL_BANDS)


def _one_by_one(stack, years, event, reference_years=recovery.REFERENCE_YEARS, equilibrium=recovery.EQUILIBRIUM,
                season=None):
	"""The bands of pixel_metrics computed as before it used NumPy on all the pixels: metrics on each pixel."""
	stack = np.asarray(stack, dtype=float)
	_, rows, cols = stack.shape
	dates = [dt.date(int(y), 7, 1) for y in years]
	pre, post, _ = recovery.annual_masks(dates, event, reference_years, season)
	out = {b: np.full((rows, cols), np.nan) for b in recovery.PIXEL_BANDS}
	for i in range(rows):
		for j in range(cols):
			y = stack[:, i, j]
			have = np.isfinite(y)
			if have.any():
				out['n_years'][i, j] = have.sum()
				out['n_reference'][i, j] = (have & pre).sum()
			if not (have & pre).any() or not (have & post).any() or have.sum() < 3:
				continue
			k = np.where(have)[0]
			yy = np.interp(np.arange(k[0], k[-1] + 1), k, y[k])
			m = recovery.metrics(dates[k[0]:k[-1] + 1], yy, event, 1, reference_years, equilibrium, season=season,
			                     observed=have[k[0]:k[-1] + 1])
			if 'reference' not in m or 'direction' not in m:
				continue
			out['reference_median'][i, j] = m['reference']['median']
			out['reference_mad'][i, j] = m['reference']['mad']
			out['direction'][i, j] = -1 if m['direction'] == 'decrease' else 1
			for band in ('S95', 'impact', 'impact_pct', 'impact_mad', 'DIT_years', 'RRT_years', 'RET_years',
			             'recovered_pct'):
				if m.get(band) is not None:
					out[band][i, j] = m[band]
	return out


@pytest.mark.parametrize('seed', range(6))
def test_numpy_gives_the_metrics_of_each_pixel_one_by_one(seed):
	"""Simulated pixels: losses and gains, recoveries fast and slow or none, noise, gaps, pixels outside the region,
	series that start or end at different years, and events at the start or near the end of the period."""
	rng = np.random.default_rng(seed)
	years = list(range(1995 + seed, 2016 + seed))
	event = [dt.date(2003, 8, 1), dt.date(1997 + seed, 3, 1), dt.date(2013 + seed, 7, 1), dt.date(2005, 7, 1),
	         dt.date(2008, 12, 31), dt.date(2010, 1, 1)][seed]
	t = np.array(years)[:, None, None]
	n = 30
	base = rng.uniform(-0.2, 0.8, (1, n, n)) + rng.normal(0, rng.uniform(0, 0.05), (len(years), n, n))
	size = rng.uniform(-0.4, 0.4, (1, n, n))
	pace = rng.uniform(0.5, 15, (1, n, n))
	stack = base + np.where(t >= event.year + 1, size * np.exp(-(t - event.year - 1) / pace), 0)
	stack[rng.random(stack.shape) < rng.uniform(0, 0.4)] = np.nan
	stack[:, :3, :] = np.nan  # outside the region
	stack[:4, 3:6, :] = np.nan  # the first years without data
	stack[-6:, 6:9, :] = np.nan  # the last years without data
	stack[:, 9, :3] = 0.0  # a pixel of zeros: no impact in % nor in MADs
	got = recovery.pixel_metrics(stack, years, event)
	want = _one_by_one(stack, years, event)
	assert list(got) == recovery.PIXEL_BANDS
	for band in recovery.PIXEL_BANDS:
		np.testing.assert_allclose(got[band], want[band], rtol=0, atol=1e-12, equal_nan=True, err_msg=band)
	assert np.isfinite(got['reference_median']).sum() > n  # pixels with metrics


@pytest.mark.parametrize('seed', range(8))
def test_numpy_gives_the_same_values_with_ties(seed, monkeypatch):
	"""Values of a few levels (zeros, ties, constant pixels: a MAD of 0, rates of change equal to the equilibrium) and
	long gaps, filled to the last bit as np.interp fills them; a few pixels at a time, as a big grid."""
	monkeypatch.setattr(recovery, 'PIXELS_AT_ONCE', 37)
	rng = np.random.default_rng(100 + seed)
	years = list(range(2000, 2009 + seed))
	event = dt.date(2000 + seed % 5, 12 - seed, 2)
	stack = rng.choice([0.0, 0.1, 0.2, -0.2, 1.0, 3.0], size=(len(years), 12, 12))
	stack[rng.random(stack.shape) < 0.45] = np.nan
	stack[:, 0, :4] = 0.5  # constant pixels
	for reference_years, equilibrium in ((1, 0.2), (2, 0.5), (3, 0.05)):
		got = recovery.pixel_metrics(stack, years, event, reference_years, equilibrium)
		want = _one_by_one(stack, years, event, reference_years, equilibrium)
		for band in recovery.PIXEL_BANDS:
			np.testing.assert_array_equal(got[band], want[band], err_msg=f'{band} {reference_years} {equilibrium}')


def test_the_gaps_are_filled_as_np_interp():
	"""Two series where a value filled otherwise than np.interp (0.10000000000000002 for 0.1) changed the RRT and the
	RET of the loop of metrics on each pixel."""
	a = [0.1, 0.0, np.nan, np.nan, np.nan, np.nan, np.nan, 0.2, -0.2]
	got = recovery.pixel_metrics(np.array(a)[:, None, None], range(2000, 2009), dt.date(2001, 1, 1), 1, 0.2)
	want = _one_by_one(np.array(a)[:, None, None], range(2000, 2009), dt.date(2001, 1, 1), 1, 0.2)
	assert got['RET_years'][0, 0] == want['RET_years'][0, 0] or np.isnan(got['RET_years'][0, 0]) and np.isnan(want['RET_years'][0, 0])
	assert np.isnan(got['RRT_years'][0, 0]) and np.isnan(want['RRT_years'][0, 0])  # a reference of one year tells none
	# round values and a coarse equilibrium, so that many changes are just at the limit; the first year after the event
	# (2005) is always seen: a filled one gives no metrics
	rng = np.random.default_rng(5)
	many = np.where(rng.random((12, 20, 20)) < .5, np.nan, rng.integers(0, 4, (12, 20, 20)).astype(float))
	many[5] = rng.integers(0, 4, (20, 20))
	got = recovery.pixel_metrics(many, range(2000, 2012), dt.date(2005, 1, 1), 5, 0.5)
	want = _one_by_one(many, range(2000, 2012), dt.date(2005, 1, 1), 5, 0.5)
	assert np.isfinite(want['RET_years']).sum() > 20 and np.isfinite(want['RRT_years']).sum() > 20
	for band in ('RRT_years', 'RET_years', 'DIT_years'):
		assert np.array_equal(got[band], want[band], equal_nan=True), band
	many[5] = np.nan
	assert np.isnan(recovery.pixel_metrics(many, range(2000, 2012), dt.date(2005, 1, 1), 2, 0.5)['impact']).all()


def test_the_bands_are_documented():
	for band in recovery.PIXEL_BANDS:
		assert band in publish.BANDS, band
	assert readme.band_udunits('RRT_years', '1') == 'year' and readme.band_udunits('impact', 'degC') == 'degC'
	assert readme.band_udunits('n_years', '1') == '1'
	assert readme.band_udunits('y2005', '1') == '1' and readme.band_udunits('impact_pct', '1') == '%'
	assert 'recovery_map' in references.EARTH_ENGINE
	ids = [r['id'] for r in references.cite('recovery_map', {'region': {'wdpa_id': 1}, 'variable': 'NDVI',
	                                                          'sensor': 'Landsat', 'start': '1999-01-01',
	                                                          'end': '2020-12-31'})['references']]
	assert 'marcos2023' in ids
	facts = dict(report.item_facts('recovery_map', {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Landsat',
	                                                'start': '1999-01-01', 'end': '2020-12-31', 'event': '2005-09-22'},
	                               {'summary': {'pixels': 100, 'recovered_share': 0.25}}))
	assert facts['Temporal metric'] == 'median' and facts['Event'] == '2005-09-22' and '25 %' in facts['Pixels']


def test_the_arguments_and_the_command_line(capsys, monkeypatch):
	monkeypatch.setattr(services, 'init', lambda project=None, shared=False, warn=True: 'p')  # the command connects first
	with pytest.raises(ValueError, match='not inside the period'):
		services.recovery_map({'wdpa_id': 1}, 'NDVI', 'Landsat', '1999-01-01', '2004-12-31', event='2005-09-22')
	with pytest.raises(ValueError, match='across the new year'):
		services.recovery_map({'wdpa_id': 1}, 'NDSI', 'Modis', '2001-01-01', '2020-12-31', event='2010-01-15',
		                      season=['11-01', '03-31'])
	with pytest.raises(SystemExit, match='ERROR: event 2025-09-22 is not inside'):  # a message, not a traceback
		cli.main(['recovery-map', 'NDVI', '--sensor', 'Landsat', '--region', '{"wdpa_id": 1}', '--start', '1999-01-01',
		          '--end', '2004-12-31', '--event', '2025-09-22'])
	with pytest.raises(SystemExit):
		cli.main(['recovery-map', '--help'])
	text = ' '.join(capsys.readouterr().out.split())
	assert '--event' in text and '--season' in text and '--out' in text and '--ring' in text


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_map_of_the_fire_of_lanjaron(tmp_path):
	"""The Landsat perimeter of the fire of Lanjarón (2005), its summers of 1999 to 2025 at 60 m: most pixels lost NDVI,
	and both files are written with their bands."""
	services.init()
	fire = services.burn_severity({'bbox': [-3.60, 36.88, -3.36, 37.06]}, sensor='Landsat', start='2005-06-01',
	                              end='2005-09-15', other_start='2005-10-01', other_end='2005-11-30',
	                              perimeter=str(tmp_path / 'fire.gpkg'), largest=True)
	res = services.recovery_map({'file': fire['perimeter'], 'name_field': 'region'}, 'NDVI', 'Landsat', '1999-01-01',
	                            '2025-12-31', event='2005-09-22', season=['07-01', '09-30'], resolution=60,
	                            path=str(tmp_path / 'recovery.tif'))
	s = res['summary']
	assert s['pixels'] > 5000 and s['impact_pct_median'] < -20 and 0 < s['recovered_share'] < 1
	assert os.path.exists(res['file']) and os.path.exists(res['yearly']) and res['years'][0] == 1999
	assert res['bands'] == recovery.PIXEL_BANDS


def test_the_null_distribution_of_the_control_ring():
	"""The pixels of the control (2) have no disturbance: the percentiles 2.5 and 97.5 of their impact bound the impact
	without it, and beyond_null marks the pixels of the affected area (1) outside them; the other bands, of the affected
	area only."""
	rng = np.random.default_rng(3)
	years = list(range(2000, 2021))
	event = dt.date(2010, 8, 1)
	t = np.array(years)[:, None, None]
	stack = 0.6 + rng.normal(0, 0.02, (len(years), 20, 20))
	zone = np.full((20, 20), 2)
	zone[5:15, 5:15] = 1
	zone[:, 0] = 0  # outside both
	stack = np.where((zone == 1)[None] & (t >= 2011), stack - 0.3 * np.exp(-(t - 2011) / 3), stack)
	stack[:, 7, 7] = 0.6 + rng.normal(0, 0.02, len(years))  # an affected pixel without any change
	got = recovery.pixel_metrics(stack, years, event)
	bands, null = recovery.null_of_control(got, zone == 1, zone == 2)
	assert null['pixels'] == (zone == 2).sum() and null['impact_p2_5'] < 0 < null['impact_p97_5']
	assert null['impact_p97_5'] - null['impact_p2_5'] < 0.2 and 0 <= null['recovered_share'] <= 1
	assert np.isnan(bands['impact'][zone != 1]).all() and np.isfinite(bands['impact'][zone == 1]).all()
	beyond = bands['beyond_null']
	assert np.isnan(beyond[zone != 1]).all() and beyond[7, 7] == 0 and beyond[zone == 1].mean() > 0.95
	assert set(bands) == set(recovery.PIXEL_BANDS) | {'beyond_null'}
	# without control pixels with an impact: no null, beyond_null empty
	bands, null = recovery.null_of_control(got, zone == 1, np.zeros_like(zone, dtype=bool))
	assert null is None and np.isnan(bands['beyond_null']).all()


def test_a_short_reference_warns(monkeypatch):
	"""Fewer than RECOVERY_FEW_YEARS reference years: a RecoveryReferenceWarning with the share of the years of a pixel
	without change inside median ± MAD (simulated: about 28 % with 3 years, 46 % with 20)."""
	rng = np.random.default_rng(0)
	x = rng.normal(size=(200_000, 4))
	med = np.median(x[:, :3], axis=1)
	mad = np.median(np.abs(x[:, :3] - med[:, None]), axis=1)
	assert abs(np.mean(np.abs(x[:, 3] - med) <= mad) - services.RECOVERY_COVERAGE[3]) < 0.01
	monkeypatch.setattr(services.areas, 'region', lambda *a, **k: (_ for _ in ()).throw(RuntimeError('no EE')))
	for n, warned in ((3, True), (5, False)):
		with warnings.catch_warnings(record=True) as caught:
			warnings.simplefilter('always')
			with pytest.raises(Exception):
				services.recovery_map({'bbox': [-3.6, 36.9, -3.5, 37.0]}, 'NDVI', 'Landsat', '1999-01-01', '2020-12-31',
				                      event='2010-08-01', reference_years=n)
		got = [w for w in caught if issubclass(w.category, coverage.RecoveryReferenceWarning)]
		assert bool(got) == warned and (not got or '28 %' in str(got[0].message))


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_map_of_the_fire_of_lanjaron_with_its_control_ring(tmp_path):
	"""The fire of Lanjarón (2005) with a control ring of 1 km around it: the null distribution of its pixels (no fire)
	has an impact around 0 and most burned pixels are beyond it."""
	services.init()
	fire = services.burn_severity({'bbox': [-3.60, 36.88, -3.36, 37.06]}, sensor='Landsat', start='2005-06-01',
	                              end='2005-09-15', other_start='2005-10-01', other_end='2005-11-30',
	                              perimeter=str(tmp_path / 'fire.gpkg'), largest=True)
	with pytest.warns(coverage.RecoveryReferenceWarning):
		res = services.recovery_map({'file': fire['perimeter'], 'name_field': 'region'}, 'NDVI', 'Landsat',
		                            '1999-01-01', '2015-12-31', event='2005-09-22', season=['07-01', '09-30'],
		                            resolution=90, path=str(tmp_path / 'recovery.tif'), ring={'width': 1000})
	s, null = res['summary'], res['summary']['null']
	# 287 pixels since the ring keeps only its strata of elevation and aspect shared with the fire (package 0.3.147)
	assert null['pixels'] > 200 and null['impact_p2_5'] < 0.05 and null['impact_p97_5'] > -0.05
	assert s['beyond_null_share'] > 0.5 and s['impact_pct_median'] < -20
	assert res['bands'][-1] == 'beyond_null' and res['ring']['ha']
