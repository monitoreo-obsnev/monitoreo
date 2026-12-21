"""The control ring of an affected area (monitoreo.control, services.control_ring and the option ring of time_series
and recovery_metrics), without Earth Engine: its options, the difference of the series, the command line, the
references and the facts of the README. The test marked ee builds it around the fire of Lanjarón (2005)."""

import os

import pytest

from monitoreo import cli, control, references, report, services


def test_the_options_of_the_ring():
	default = control.check(True)
	assert default == dict(control.DEFAULTS, match=[], strata={'elevation_step': 100.0, 'aspect_classes': 8})
	assert control.check({}) == default
	opts = control.check({'gap': '0', 'width': 800, 'match': 'slope'})
	assert (opts['gap'], opts['width'], opts['match']) == (0.0, 800.0, ['SLOPE'])
	assert control.check({'match': []})['match'] == []
	# without strata, the percentiles of the elevation (the method until v0.3.146)
	assert control.check({'strata': False}) == dict(control.DEFAULTS, match=['ELEVATION'], strata=None)
	assert control.check({'strata': {'elevation_step': '50', 'aspect_classes': 8}})['strata'] == \
		{'elevation_step': 50.0, 'aspect_classes': 8}
	assert control.check({'strata': {'aspect_classes': 0}})['strata'] == {'elevation_step': 100.0, 'aspect_classes': 1}
	for bad, match in (({'strata': 'yes'}, 'strata is true'), ({'strata': {'step': 1}}, 'strata takes'),
	                   ({'strata': {'aspect_classes': 3}}, 'aspect_classes 0 or 1'),
	                   ({'strata': {'elevation_step': 0}}, 'more than 0 metres'),
	                   ({'strata': {'elevation_step': 'x'}}, 'elevation_step \\(metres')):
		with pytest.raises(ValueError, match=match):
			control.check(bad)
	for bad, match in (({'width': 0}, 'width'), ({'gap': -1}, 'gap'), ({'size': 3}, 'unknown options size'),
	                   ({'match': ['NDVI']}, 'match takes'), ('yes', 'true, or the options'),
	                   ({'width': 'wide'}, 'distances in metres')):
		with pytest.raises(ValueError, match=match):
			control.check(bad)


def test_the_difference_of_the_series():
	rows = [{'region': 'affected', 'date': '2020-01-01', 'value': 0.3, 'n_images': 2},
	        {'region': 'control', 'date': '2020-01-01', 'value': 0.5},
	        {'region': 'affected', 'date': '2020-02-01', 'value': None},
	        {'region': 'control', 'date': '2020-02-01', 'value': 0.4},
	        {'region': 'affected', 'date': '2020-03-01', 'value': 0.6}]
	assert control.difference_rows(rows) == [{'region': 'affected - control', 'date': '2020-01-01', 'value': -0.2,
	                                          'n_pixels': None, 'n_images': 2}]


def test_the_ring_is_refused_with_what_it_cannot_take(monkeypatch):
	with pytest.raises(ValueError, match='not for the chart by day of the year'):
		services.time_series({'wdpa_id': 1}, 'NDVI', 'Landsat', '2014-01-01', '2016-12-31', doy=True, ring=True)
	with pytest.raises(ValueError, match='without affected and control'):
		services.recovery_metrics({'wdpa_id': 1}, 'NDVI', 'Landsat', '2014-01-01', '2020-12-31', event='2018-08-01',
		                          affected='burned', ring=True)
	with pytest.raises(ValueError, match='width'):
		services.time_series({'wdpa_id': 1}, 'NDVI', 'Landsat', '2014-01-01', '2016-12-31', ring={'width': -5})


def test_references_and_facts():
	args = {'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': '2014-01-01',
	        'end': '2016-12-31', 'ring': {'within': {'wdpa_id': 2}}}
	ids = [r['id'] for r in references.cite('time_series', args)['references']]
	assert 'copernicus_dem' in ids or any('dem' in i for i in ids), ids  # the elevation that matches the pixels
	facts = dict(report.item_facts('time_series', args, {'scale': 30, 'ring': {'gap': 150, 'width': 1500,
	                                                                          'match': {'ELEVATION': [1300, 2292]}}}))
	assert facts['Control ring'].startswith('from 150 to 1650 m of the affected area') and '1300 to 2292' in facts[
		'Control ring']
	ids = [r['id'] for r in references.cite('control_ring', {'region': {'wdpa_id': 1}, 'match': [],
	                                                         'strata': False})['references']]
	assert not any('dem' in i for i in ids)  # nothing matched: no elevation
	ids = [r['id'] for r in references.cite('control_ring', {'region': {'wdpa_id': 1}})['references']]
	assert 'iacus2012' in ids and any('dem' in i for i in ids)  # the strata: CEM, and the DEM


def test_the_ring_command_runs(monkeypatch, capsys, tmp_path):
	"""monitoreo ring reaches the service with its options (it is not a command of a variable)."""
	got = {}

	def control_ring(region, gap, width, exclude, within, match, path=None, strata=True):
		got.update(region=region, gap=gap, width=width, exclude=exclude, within=within, match=match, path=path,
		           strata=strata)
		return {'ha': {'affected': 10.0, 'control': 20.0}, 'match': {'ELEVATION': [1000.0, 1500.0]},
		        'where': [{'variable': 'ELEVATION'}], 'file': path, 'title': 'Control ring'}
	monkeypatch.setattr(services, 'control_ring', control_ring)
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	cli.main(['ring', '--region', '{"wdpa_id": 1}', '--out', str(tmp_path / 'z.gpkg'), '--gap', '0', '--match', 'SLOPE'])
	assert got['gap'] == 0 and got['width'] == 1500 and got['match'] == ['SLOPE'] and got['path'].endswith('z.gpkg')
	assert got['strata'] is True and 'control: 20.0 ha' in capsys.readouterr().out
	cli.main(['ring', '--region', '{"wdpa_id": 1}', '--out', str(tmp_path / 'z.gpkg'), '--strata', '50', '8'])
	assert got['strata'] == {'elevation_step': 50.0, 'aspect_classes': 8}
	cli.main(['ring', '--region', '{"wdpa_id": 1}', '--out', str(tmp_path / 'z.gpkg'), '--no-strata'])
	assert got['strata'] is False


def test_the_balance_of_the_covariates():
	"""The standardized mean difference (Austin 2009) of each covariate: (mean a - mean c) / sqrt((var a + var c) / 2),
	without unit; an |SMD| above 0.25 is an imbalance."""
	assert control.smd(1500, 10000, 1400, 10000) == 1.0 and control.smd(1, 0, 1, 0) == 0.0
	assert control.smd(1, 0, 2, 0) is None and control.smd(None, 1, 2, 1) is None
	stats = {'affected': {'ELEVATION_mean': 1500, 'ELEVATION_variance': 10000, 'SLOPE_mean': 25, 'SLOPE_variance': 100,
	                      'NORTHNESS_mean': 0.1, 'NORTHNESS_variance': 0.4},
	         'control': {'ELEVATION_mean': 1490, 'ELEVATION_variance': 12000, 'SLOPE_mean': 20, 'SLOPE_variance': 100,
	                     'NORTHNESS_mean': 0.05, 'NORTHNESS_variance': 0.5}}
	bal, off = control.balance(stats)
	assert bal['SLOPE'] == {'affected': 25, 'control': 20, 'smd': 0.5} and off == ['SLOPE']
	assert bal['ELEVATION']['smd'] == 0.095 and bal['NORTHNESS']['smd'] == 0.075
	bal, off = control.balance({'affected': {}, 'control': {}})
	assert off == [] and all(v['smd'] is None for v in bal.values())


def test_the_ring_warns_of_an_imbalance(monkeypatch):
	"""services._ring with the balance of its pixels faked: a ControlBalanceWarning names the covariate."""
	import warnings
	from monitoreo import coverage
	monkeypatch.setattr(services, '_balance_stats', lambda fc, where: {
		'affected': {'ELEVATION_mean': 1500, 'ELEVATION_variance': 100, 'SLOPE_mean': 20, 'SLOPE_variance': 1},
		'control': {'ELEVATION_mean': 1400, 'ELEVATION_variance': 100, 'SLOPE_mean': 20, 'SLOPE_variance': 1}})
	monkeypatch.setattr(services.timeseries, 'get_info', lambda x: {'features': [
		{'properties': {'name': 'affected', 'ha': 10.0}, 'geometry': None},
		{'properties': {'name': 'control', 'ha': 20.0}, 'geometry': None}]})
	monkeypatch.setattr(services.ee.Filter, 'eq', staticmethod(lambda *a: None))
	monkeypatch.setattr(services.areas, 'region', lambda r: _FakeFC())
	monkeypatch.setattr(services.control, 'zones', lambda *a, **k: _FakeFC())
	with warnings.catch_warnings(record=True) as caught:
		warnings.simplefilter('always')
		_, where, info = services._ring({'wdpa_id': 1}, {'match': [], 'strata': False})
	got = [str(w.message) for w in caught if issubclass(w.category, coverage.ControlBalanceWarning)]
	assert info['balance']['ELEVATION']['smd'] == 10.0 and len(got) == 1
	assert got[0].startswith('the pixels of the control ring differ from those of the affected area in elevation '
	                         '(SMD +10.00: mean 1500 against 1400)')


def test_the_strata_of_elevation_and_aspect():
	"""control.fractions: the control of each stratum kept in the share of that stratum in the affected area (a
	coarsened exact matching by subsampling), the strata without control and the worst supported left out up to
	MAX_DROP of the affected pixels; the codes of the strata and the condition of where."""
	affected = {0: 50, 1: 30, 2: 20}
	control_ = {0: 500, 1: 100, 2: 400}
	keep, info = control.fractions(affected, control_)
	# ratios 0.5/0.5=1, 0.3/0.1=3, 0.2/0.4=0.5: divided by the greatest (3)
	assert keep == pytest.approx({0: 1 / 3, 1: 1.0, 2: 1 / 6}) and info['dropped_share'] == 0.0
	kept = {k: control_[k] * f for k, f in keep.items()}
	total = sum(kept.values())
	assert {k: v / total for k, v in kept.items()} == pytest.approx({0: 0.5, 1: 0.3, 2: 0.2})  # the shares matched
	# a stratum of 3 % of the affected area with almost no control is left out (3 % <= MAX_DROP): the rest keep more
	keep, info = control.fractions({0: 50, 1: 47, 2: 3}, {0: 500, 1: 470, 2: 1})
	assert set(keep) == {0, 1} and info['dropped_share'] == 0.03 and keep == pytest.approx({0: 1.0, 1: 1.0})
	# a stratum without control at all is left out of both, whatever its share (and said in dropped_share)
	keep, info = control.fractions({0: 80, 5: 20}, {0: 100})
	assert keep == {0: 1.0} and info['dropped_share'] == 0.2 and info['strata_affected'] == 2
	assert control.fractions({}, {0: 1}) == ({}, {'dropped_share': 1.0, 'control_kept': 0.0, 'control_share': 0.0,
	                                             'strata': 0, 'strata_affected': 0})
	assert control.stratum_text(16, 1200, 100, 4) == '1500-1600 m, east'  # band 3 of 5 codes: 4 sectors and flat
	assert control.stratum_text(19, 1200, 100, 4) == '1500-1600 m, flat' and control.stratum_text(3, 1200, 100, 1) == '1500-1600 m'
	c = control.strata_condition({'wdpa_id': 1}, 1200.0, 100.0, 4, {13: 0.5, 2: 1.0})
	assert control.is_strata(c) and not control.is_strata({'variable': 'ELEVATION'})
	assert c['strata']['control'] == {'2': 1.0, '13': 0.5} and c['affected'] == {'wdpa_id': 1}
	assert 'strata of elevation of 100 m (from 1200 m) and 4 sectors of aspect' in report.where_text([c])
	from monitoreo import variable
	assert variable.where_specs({'where': [c]}) == [] and variable.pin_where([c], '2020-01-01', '2020-12-31') == [c]
	assert variable.strata_conditions({'where': [c]}) == [c]
	with pytest.raises(ValueError, match='give the where that control_ring answers'):
		variable.strata_conditions({'where': [{'strata': {}}]})


class _FakeFC:
	def map(self, f):
		return self

	def filter(self, f):
		return self

	def geometry(self, *a):
		return self


def test_where_as_one_condition_and_a_gap_of_0():
	assert services._where_list({'variable': 'ELEVATION', 'min': 1}) == [{'variable': 'ELEVATION', 'min': 1}]
	assert services._where_list(None) == []
	facts = dict(report.item_facts('control_ring', {'region': {'wdpa_id': 1}, 'gap': 0, 'width': 1000},
	                               {'gap': 0.0, 'width': 1000.0, 'match': {}}))
	assert facts['Control ring'].startswith('from 0 to 1000 m')
	ids = [r['id'] for r in references.cite('control_ring', {'region': {'wdpa_id': 1}, 'match': 'SLOPE',
	                                                         'within': {'country': 'ESP'}})['references']]
	assert any('dem' in i for i in ids) and len(ids) > 3  # the DEM of the slope, and the region of within
	assert services._polygons({'type': 'GeometryCollection', 'geometries': [
		{'type': 'Polygon', 'coordinates': [[[0, 0], [1, 0], [1, 1], [0, 0]]]}, {'type': 'LineString', 'coordinates': []}]}) == \
		{'type': 'MultiPolygon', 'coordinates': [[[[0, 0], [1, 0], [1, 1], [0, 0]]]]}


def test_the_command_line(capsys):
	with pytest.raises(SystemExit):
		cli.main(['ring', '--help'])
	text = ' '.join(capsys.readouterr().out.split())
	assert '--gap' in text and '--width' in text and '--exclude' in text and '--within' in text
	for cmd in ('series', 'recovery'):
		with pytest.raises(SystemExit):
			cli.main([cmd, '--help'])
		text = ' '.join(capsys.readouterr().out.split())
		assert '--ring ' in text and '--ring-width' in text, cmd
	import argparse
	none = {'ring_strata': None, 'ring_no_strata': False}
	assert cli._ring(argparse.Namespace(ring=True, ring_gap=None, ring_width=1000.0, ring_exclude=None,
	                                    ring_within='{"wdpa_id": 3}', ring_match=None, **none)) == \
		{'width': 1000.0, 'within': {'wdpa_id': 3}}
	assert cli._ring(argparse.Namespace(ring=True, ring_gap=None, ring_width=None, ring_exclude=None,
	                                    ring_within=None, ring_match=None, **none)) is True
	assert cli._ring(argparse.Namespace(ring=True, ring_gap=None, ring_width=None, ring_exclude=None, ring_within=None,
	                                    ring_match=None, ring_strata=[200, 4], ring_no_strata=False)) == \
		{'strata': {'elevation_step': 200, 'aspect_classes': 4}}
	assert cli._ring(argparse.Namespace(ring=True, ring_gap=None, ring_width=None, ring_exclude=None, ring_within=None,
	                                    ring_match=None, ring_strata=None, ring_no_strata=True)) == {'strata': False}




@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_ring_of_the_fire_of_lanjaron(tmp_path):
	"""The ring around the burned area of Lanjarón (2005), from its perimeter burned with Landsat: some 5,000 ha, and
	the elevation of the burned area between about 1,000 and 2,300 m (the official perimeter, 1,300 to 2,292 m)."""
	services.init()
	fire = services.burn_severity({'bbox': [-3.60, 36.88, -3.36, 37.06]}, sensor='Landsat', start='2005-06-01',
	                              end='2005-09-15', other_start='2005-10-01', other_end='2005-11-30',
	                              perimeter=str(tmp_path / 'fire.gpkg'), largest=True)
	z = services.control_ring({'file': fire['perimeter'], 'name_field': 'region'}, path=str(tmp_path / 'zones.gpkg'),
	                          strata=False)
	assert 3000 < z['ha']['affected'] < 4500 and z['ha']['control'] > 3000
	lo, hi = z['match']['ELEVATION']
	assert 900 < lo < 1500 and 2000 < hi < 2500 and os.path.exists(z["file"])  # the perimeter of Landsat reaches lower
	# the balance of the matched pixels: elevation close (both cut to the same range), slope and northness measured
	assert set(z['balance']) == set(control.BALANCE) and all(v['smd'] is not None for v in z['balance'].values())
	assert abs(z['balance']['ELEVATION']['smd']) < 1 and -1 <= z['balance']['NORTHNESS']['control'] <= 1
	# the default: strata of 100 m and 8 sectors (2026-12-21: elevation SMD 0.01, northness -0.03; with 4 sectors the
	# northness was -0.24, worse than the range of elevation, -0.12), and at most 5 % of the burned pixels left out
	z = services.control_ring({'file': fire['perimeter'], 'name_field': 'region'}, path=str(tmp_path / 'zones.gpkg'))
	assert not z['match'] and z['strata']['aspect_classes'] == 8 and z['strata']['dropped_share'] <= 0.05
	assert all(abs(v['smd']) < 0.1 for k, v in z['balance'].items() if k != 'SLOPE')
	assert abs(z['balance']['SLOPE']['smd']) < 0.25 and z['strata']['control_kept'] > 1000
	res = services.time_series({'file': fire['perimeter'], 'name_field': 'region'}, 'NDVI', 'Modis', '2004-01-01',
	                           '2007-12-31', step='annual', ring=True)
	regions = {r['region'] for r in res['rows']}
	assert regions == {'affected', 'control', 'affected - control'}
	after = [r['value'] for r in res['rows'] if r['region'] == 'affected - control' and r['date'] == '2006-01-01']
	assert after and after[0] < -0.05  # the burned area below its control the year after the fire
	# the ring followed the burned area before the fire: anomalies together, no trend of their difference
	rec = services.recovery_metrics({'file': fire['perimeter'], 'name_field': 'region'}, 'NDVI', 'Modis', '2001-01-01',
	                                '2012-12-31', event='2005-09-22', ring=True)
	assert rec['pre_fit']['steps'] == 48 and rec['pre_fit']['r'] > 0.6 and not rec['pre_fit']['trend']['significant']


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_ring_outside_the_official_perimeter_of_sierra_bermeja(tmp_path):
	"""The ring around the official perimeter of EFFIS of the fire of Sierra Bermeja (Estepona, 2021-09-08, 9,296 ha):
	the affected area is the perimeter, the ring is outside it (150 m of gap) and within 150 + 1500 m of it, and the
	NDVI of MODIS of the burned area falls more than that of its ring after the fire."""
	import ee
	from monitoreo import areas
	services.init()
	z = services.control_ring({'effis_id': 55350}, path=str(tmp_path / 'zones.gpkg'))
	assert 9000 < z['ha']['affected'] < 9500 and z['ha']['control'] > 5000
	fire = areas.region({'effis_id': 55350}).geometry(10)
	ring = areas.region({'file': z['file'], 'name_field': 'region'}).filter(ee.Filter.eq('name', 'control')).geometry(10)
	got = ee.Dictionary({'inside': ring.intersection(fire, 10).area(10), 'distance': ring.distance(fire, 10),
	                     'beyond': ring.difference(fire.buffer(1700, 10), 10).area(10)}).getInfo()
	assert got['inside'] < 1 and 120 < got['distance'] < 180 and got['beyond'] < 1  # m²: slivers of the reprojection
	res = services.recovery_metrics({'effis_id': 55350}, 'NDVI', 'Modis', '2017-01-01', '2024-12-31',
	                                event='2021-09-08', ring=True)
	assert res['metrics']['affected']['impact_pct'] < res['metrics']['control']['impact_pct'] - 20
	assert res['pre_fit']['steps'] >= 48 and res['pre_fit']['r'] is not None and res['ring']['balance']
