"""The seasonal Kendall test (Hirsch et al. 1982; Hirsch & Slack 1984) and the regional Kendall test (Helsel & Frans
2006) of the trend tables (monitoreo.trends.combined_kendall and combined_rows)."""
import math
import random

import pytest

from monitoreo import trends


def _series(seed=3, years=12, parts=12, trend=0.08, common=0.8):
	rng = random.Random(seed)
	shocks = [rng.gauss(0, 1) * common for _ in range(years)]  # a value of each year for all the parts: correlated
	return {p: {2000 + y: rng.gauss(0, 1) + trend * y + shocks[y] for y in range(years)} for p in range(parts)}


def test_the_variance_and_the_covariance():
	"""The covariance of a series with itself is its variance, also with missing years; without ties n (n - 1)
	(2 n + 5) / 18."""
	s = _series()[0]
	years = sorted(s)
	assert trends.kendall_covariance(s, s, years) == pytest.approx(12 * 11 * 29 / 18)
	gaps = {y: v for y, v in s.items() if y % 3}
	assert trends.kendall_covariance(gaps, gaps, years) == pytest.approx(trends._kendall_var(list(gaps.values())))
	assert trends._kendall_var([1.0, 1.0, 2.0, 3.0]) == pytest.approx((4 * 3 * 13 - 2 * 1 * 9) / 18)


def test_the_seasonal_kendall_test():
	"""S and the variance of independent series as the seasonal test of pyMannKendall 1.4.3 (S 222, var 2552 of this
	series, computed there), and the variance with the covariances as its correlated_seasonal_test (10249.33; z with
	the correction for continuity here); the correlated months make the corrected test less significant."""
	import numpy as np
	rng = np.random.default_rng(3)
	x = rng.normal(size=(12, 12)) + np.arange(12)[:, None] * 0.08 + rng.normal(size=(12, 1)) * 0.8
	series = {m: {2000 + y: float(x[y, m]) for y in range(12)} for m in range(12)}
	c = trends.combined_kendall(series)
	assert c['S'] == 222 and c['series'] == 12 and c['n'] == 144 and c['years'] == 12
	assert c['z'] == pytest.approx(221 / math.sqrt(2552))
	assert c['z_corrected'] == pytest.approx(221 / math.sqrt(10249.333333333334))
	assert c['p_corrected'] > c['p_independent'] and c['slope'] == pytest.approx(0.14564233239390317)
	assert c['tau'] == pytest.approx(222 / (12 * 66))


def test_the_combined_rows_of_a_table():
	"""combined_rows: a seasonal row per region (monthly step) and a regional row per month (two regions); one part
	or one region: none; a series with too few years is left out."""
	yearly = []
	for region, seed in (('a', 1), ('b', 2)):
		for p, s in _series(seed, parts=3).items():
			yearly += [{'region': region, 'part': p + 1, 'year': y, 'value': v} for y, v in s.items()]
	yearly.append({'region': 'c', 'part': 1, 'year': 2000, 'value': 1.0})
	out = trends.combined_rows(yearly, 'monthly')
	assert [r['region'] for r in out['seasonal']] == ['a', 'b'] and all(r['series'] == 3 for r in out['seasonal'])
	assert [r['key'] for r in out['regional']] == ['m01', 'm02', 'm03'] and out['regional'][0]['series'] == 2
	assert all(isinstance(r['significant'], bool) for r in out['seasonal'] + out['regional'])
	annual = [dict(r, part=0) for r in yearly if r['part'] == 1 and r['region'] == 'a']
	assert trends.combined_rows(annual, 'annual') == {'seasonal': [], 'regional': []}


def test_no_trend_is_rarely_significant():
	"""Without a trend and with correlated months, the corrected seasonal test keeps its size near 5 % (12 years,
	200 simulations: at most 10 %), while the test of independent series rejects far more often."""
	import numpy as np
	rng = np.random.default_rng(7)
	naive = corrected = 0
	for _ in range(200):
		x = rng.normal(size=(12, 12)) + rng.normal(size=(12, 1)) * 1.5
		c = trends.combined_kendall({m: {2000 + y: float(x[y, m]) for y in range(12)} for m in range(12)})
		naive += c['p_independent'] < 0.05
		corrected += c['p_corrected'] < 0.05
	assert corrected <= 20 and naive > 2 * corrected


@pytest.mark.ee
@pytest.mark.skipif(not __import__('os').environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_tests_in_earth_engine(tmp_path):
	"""The monthly NDVI of MODIS of two boxes of Sierra Nevada, 2005-2020: a seasonal row of each box and a regional
	row of each month, consistent with the table of the trends of each month, and their references."""
	import json
	from monitoreo import services
	services.init()
	boxes = {'west': [-3.45, 37.02, -3.38, 37.07], 'east': [-3.10, 37.05, -3.03, 37.10]}
	fc = {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': {'name': k},
		 'geometry': {'type': 'Polygon', 'coordinates': [[[a, b], [c, b], [c, d], [a, d], [a, b]]]}}
		for k, (a, b, c, d) in boxes.items()]}
	path = tmp_path / 'boxes.geojson'
	path.write_text(json.dumps(fc))
	res = services.trend_table({'file': str(path), 'name_field': 'name'}, 'NDVI', 'Modis', '2005-01-01',
	                           '2020-12-31', step='monthly')
	assert sorted(r['region'] for r in res['seasonal']) == ['east', 'west']
	both = {r['key'] for r in res['rows'] if r['region'] == 'west' and r['n'] >= 2} & \
		{r['key'] for r in res['rows'] if r['region'] == 'east' and r['n'] >= 2}
	assert {r['key'] for r in res['regional']} == both and all(r['series'] == 2 for r in res['regional'])
	for r in res['seasonal']:
		months = [x for x in res['rows'] if x['region'] == r['region'] and x['n'] >= 2]
		assert r['series'] == len(months) and r['years'] == 16
		assert 0 <= r['p_independent'] <= 1 and 0 <= r['p_corrected'] <= 1
	dois = {x.get('doi') for x in res['references']}
	assert {'10.1029/WR018i001p00107', '10.1029/WR020i006p00727', '10.1021/es051650b'} <= dois


def test_a_warning_with_few_years():
	"""8 years: the covariances are noisy, and p_corrected may even be below p_independent."""
	def table(years, regions=('a', 'b')):
		return trends.combined_rows([{'region': r, 'part': m, 'year': 2000 + y, 'value': (y * m * 7) % 11 + y / 5}
		                             for r in regions for m in range(1, 13) for y in range(years)], 'monthly')
	few = trends.combined_warning(table(8))
	assert 'the seasonal and the regional Kendall tests have 8 years (fewer than 10)' in few
	assert 'the seasonal Kendall test has 8 years' in trends.combined_warning(table(8, ('a',)))
	assert trends.combined_warning(table(10)) is None
	assert trends.combined_warning({'seasonal': [], 'regional': []}) is None


def test_the_chi_square_and_the_quadratic_form():
	"""The tail of the chi-square at its critical values of 5 % (tables), and y' M^-1 y of a matrix by hand."""
	for df, x in ((1, 3.8415), (2, 5.9915), (3, 7.8147), (4, 9.4877), (7, 14.0671), (11, 19.6751), (22, 33.9244)):
		assert trends.chi2_p(x, df) == pytest.approx(0.05, abs=1e-5)
	assert trends.chi2_p(0, 3) == 1 and trends.chi2_p(2000, 3) == pytest.approx(0, abs=1e-12)
	assert trends._quadratic([[2.0, 1.0], [1.0, 2.0]], [1.0, 3.0]) == pytest.approx(14 / 3)
	assert trends._quadratic([[1.0, 1.0], [1.0, 1.0]], [1.0, 3.0]) is None


def test_the_homogeneity_test():
	"""van Belle & Hughes (1984): the sum of Z^2 minus k times the mean Z squared, without the correction for continuity;
	with uncorrelated series the corrected one is the same, and with series that go together it is more sensitive."""
	scores, variances = [30, 10, -20], [100.0, 100.0, 400.0]
	z = [3.0, 1.0, -1.0]
	none = trends.homogeneity(scores, variances, lambda i, j: 0.0, 20)
	assert none['chi2_homogeneity'] == pytest.approx(sum(v * v for v in z) - 3 * (sum(z) / 3) ** 2)
	assert none['p_homogeneity'] == pytest.approx(math.exp(-8 / 2))  # 2 degrees of freedom
	assert none['p_homogeneity_corrected'] == pytest.approx(none['p_homogeneity'])
	two = trends.homogeneity([30, 10], [100.0, 100.0], lambda i, j: 50.0, 20)  # r = 0.5: (3 - 1)^2 / (2 (1 - 0.5))
	assert two['p_homogeneity'] == pytest.approx(trends.chi2_p(2, 1))
	assert two['p_homogeneity_corrected'] == pytest.approx(trends.chi2_p(4, 1))
	same = trends.homogeneity([30, 30], [100.0, 100.0], lambda i, j: 100.0, 20)  # the same series twice: no inverse
	assert same['p_homogeneity'] == 1 and same['p_homogeneity_corrected'] is None
	assert trends.homogeneity([5, 0], [100.0, 0.0], None, 20)['p_homogeneity'] is None  # a series of tied values


def _regions(slopes, years=40, seed=5, common=0.7):
	rng = random.Random(seed)
	shocks = [rng.gauss(0, common) for _ in range(years)]
	return [{'region': f'r{i}', 'part': 0, 'year': 1985 + y, 'value': rng.gauss(0, 0.7) + s * y + shocks[y]}
	        for i, s in enumerate(slopes) for y in range(years)]


def test_a_region_that_rises_beside_one_that_does_not():
	"""The case of El Ejido and Tabernas: the regional test alone finds a common trend, and the homogeneity test says that
	the regions differ, with a warning; two regions that rise alike have none."""
	differ = trends.combined_rows(_regions((0.12, 0.0)), 'annual')
	row = differ['regional'][0]
	assert row['significant'] and row['homogeneous'] is False and row['p_homogeneity_corrected'] < 0.01
	text = trends.homogeneity_warning(differ)
	assert text.startswith('the regions do not share the trend that the regional Kendall test combines: ')
	alike = trends.combined_rows(_regions((0.12, 0.12)), 'annual')
	assert alike['regional'][0]['significant'] and alike['regional'][0]['homogeneous'] is True
	assert trends.homogeneity_warning(alike) is None


def test_the_size_of_the_homogeneity_test():
	"""Regions that share the trend, or have none, and go together: the corrected test finds a difference in about 5 % or
	less (300 simulations of 3 regions and 20 years: at most 9 %)."""
	for slope in (0.0, 0.1):
		found = sum(trends.combined_rows(_regions((slope,) * 3, 20, seed), 'annual')['regional'][0]['homogeneous'] is False
		            for seed in range(300))
		assert found <= 27


def test_many_regions_and_few_years():
	"""With fewer than 3 years per series the correlations are badly estimated: the test of independent series decides,
	and finds the regions that go in opposite directions."""
	flat = trends.combined_rows(_regions((0.0,) * 6, 17), 'annual')['regional'][0]
	assert flat['p_homogeneity_corrected'] is None and flat['homogeneous'] == (flat['p_homogeneity'] >= 0.05)
	assert trends.combined_rows(_regions((0.0,) * 6, 18), 'annual')['regional'][0]['p_homogeneity_corrected'] is not None
	opposite = trends.combined_rows(_regions((0.25,) * 6 + (-0.25,) * 6, 12), 'annual')['regional'][0]
	assert opposite['homogeneous'] is False and not opposite['significant']


def test_the_trend_table_warns_that_the_regions_differ(monkeypatch):
	from monitoreo import coverage, services
	rows = _regions((0.12, 0.0))
	monkeypatch.setattr(services, '_seasonal_rows', lambda *a, **k: (rows, 250))
	monkeypatch.setattr(services.areas, 'region', lambda r: r)
	call = lambda: services.trend_table({'bbox': [0, 0, 1, 1]}, 'NDVI', 'Landsat', '1985-01-01', '2024-12-31')  # noqa: E731
	with pytest.warns(coverage.CombinedKendallWarning, match='the trends of the regions differ: that of their yearly difference is significant'):
		res = call()
	assert any('the trends of the regions differ: that of their yearly difference is significant' in w for w in res['warnings'])
	assert '10.1029/WR020i001p00127' in {r.get('doi') for r in res['references']}
	monkeypatch.setattr(services, '_app', 'assistant')  # it does not show these tests
	assert not any('the trends of the regions differ: that of their yearly difference is significant' in w for w in call().get('warnings') or [])


def test_the_trend_table_gives_the_warning(monkeypatch):
	from monitoreo import coverage, services
	rows = [{'region': 'a', 'part': m, 'year': 2018 + y, 'value': float((y * m * 7) % 11)}
	        for m in range(1, 13) for y in range(8)]
	monkeypatch.setattr(services, '_seasonal_rows', lambda *a, **k: (rows, 250))
	monkeypatch.setattr(services.areas, 'region', lambda r: r)
	with pytest.warns(coverage.CombinedKendallWarning, match='has 8 years'):
		res = services.trend_table({'bbox': [0, 0, 1, 1]}, 'NDVI', 'Modis', '2018-01-01', '2025-12-31', step='monthly')
	assert any('p_corrected' in w for w in res['warnings'])
	monkeypatch.setattr(services, '_app', 'qgis')  # the plugin does not show these tests
	res = services.trend_table({'bbox': [0, 0, 1, 1]}, 'NDVI', 'Modis', '2018-01-01', '2025-12-31', step='monthly')
	assert not any('p_corrected' in w for w in res.get('warnings') or [])
