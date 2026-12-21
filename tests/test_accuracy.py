"""The accuracy of a map of classes and its adjusted areas (monitoreo.accuracy, Olofsson et al. 2014), its stratified
random sample, and the calibration of the thresholds of the severity of a fire with field plots of the CBI, without
Earth Engine: the worked example of Olofsson et al. (2014), the services on a GeoTIFF and points written here, and a
calibration on simulated plots whose true thresholds are known."""

import json
import os

import numpy as np
import pytest

from monitoreo import accuracy, services

# Olofsson et al. (2014), their section 5 (Tables 8 and 9): deforestation, forest gain, stable forest, stable
# non-forest; the counts of the sample (map rows, reference columns) and the pixels of 30 m of each map class
EXAMPLE = {1: [66, 0, 5, 4], 2: [0, 55, 8, 12], 3: [1, 0, 153, 11], 4: [2, 1, 9, 313]}
EXAMPLE_PIXELS = {1: 200000, 2: 150000, 3: 3200000, 4: 6450000}


def _pairs(matrix):
	return [(i, j + 1) for i, row in matrix.items() for j, c in enumerate(row) for _ in range(c)]


def test_the_worked_example_of_olofsson_2014():
	"""Their adjusted areas (deforestation 21,158 ± 6,158 ha, forest gain 11,686 ± 3,756 ha), accuracies (user's of
	deforestation 0.88, producer's 0.75 ± 0.21) and overall accuracy (0.95)."""
	r = accuracy.olofsson(_pairs(EXAMPLE), EXAMPLE_PIXELS, 0.09)
	d, g = r['area'][1], r['area'][2]
	assert round(d['adjusted']) == 21158 and round(d['ci95']) == 6158 and d['mapped'] == 18000
	assert round(g['adjusted']) == 11686 and round(g['ci95']) == 3756
	assert d['user'] == 0.88 and round(d['producer'], 2) == 0.75 and round(Z := 1.96 * d['producer_se'], 2) == 0.21
	assert round(r['overall'], 2) == 0.95 and r['notes'] == []
	total = sum(a['adjusted'] for a in r['area'].values())
	assert total == pytest.approx(sum(EXAMPLE_PIXELS.values()) * 0.09)  # the adjusted areas keep the total
	perfect = accuracy.olofsson([(1, 1)] * 60 + [(2, 2)] * 60, {1: 100, 2: 300})
	assert perfect['area'][1]['adjusted'] == 100 and perfect['area'][1]['se'] == 0 and perfect['overall'] == 1
	with pytest.raises(ValueError, match='have no point'):
		accuracy.olofsson([(1, 1)] * 60, {1: 100, 2: 300})


def test_the_allocation_and_the_sample():
	assert accuracy.allocate({1: 1000, 2: 9000, 3: 20}, 200) == {1: 58, 2: 122, 3: 20}
	classes = np.full((50, 50), np.nan)
	classes[:10] = 1
	classes[10:] = 2
	pts = accuracy.sample(classes, {1: 30, 2: 40}, seed=1)
	assert len(pts) == 70 and all(classes[r, c] == k for r, c, k in pts)
	assert len({(r, c) for r, c, _ in pts}) == 70 and pts == accuracy.sample(classes, {1: 30, 2: 40}, seed=1)


def _tif(path, arr, nodata=-9999):
	from osgeo import gdal, osr
	ds = gdal.GetDriverByName('GTiff').Create(str(path), arr.shape[1], arr.shape[0], 1, gdal.GDT_Float32)
	ds.SetGeoTransform((500000, 30, 0, 4100000, 0, -30))
	srs = osr.SpatialReference()
	srs.ImportFromEPSG(25830)
	ds.SetProjection(srs.ExportToWkt())
	b = ds.GetRasterBand(1)
	b.SetNoDataValue(nodata)
	b.WriteArray(np.where(np.isfinite(arr), arr, nodata))
	ds = None
	return str(path)


def test_the_sample_and_the_adjusted_areas_of_a_map(tmp_path):
	"""A map of two classes (900 and 1600 pixels of 30 m), its sample written, labelled (a tenth of the class 2 is truly
	1) and read back: the area of 1 is adjusted upwards."""
	from osgeo import ogr
	arr = np.full((50, 50), 2.0)
	arr[:18] = 1
	arr[0, 0] = np.nan
	tif = _tif(tmp_path / 'map.tif', arr)
	s = services.accuracy_sample(tif, path=str(tmp_path / 'sample.gpkg'), seed=3)
	assert s['points'] == 200 and s['per_class'] == {1: 85, 2: 115} and s['mapped_ha'][1] == pytest.approx(899 * 0.09)
	ds = ogr.Open(s['file'], 1)
	lyr = ds.GetLayer(0)
	k = 0
	for f in lyr:
		ref = f.GetField('map_class')
		if ref == 2:
			k += 1
			ref = 1 if k % 10 == 0 else 2
		f.SetField('reference_class', ref)
		lyr.SetFeature(f)
	ds = None
	res = services.adjusted_area(tif, s['file'])
	rows = {r['class']: r for r in res['rows']}
	assert rows[1]['adjusted_ha'] > rows[1]['mapped_ha'] and rows[2]['user'] == pytest.approx(104 / 115)
	assert res['points'] == 200 and res['unlabelled'] == 0 and 0.9 < res['overall'] < 1
	assert sum(r['adjusted_ha'] for r in res['rows']) == pytest.approx(sum(r['mapped_ha'] for r in res['rows']))


def _plots(path, cbi, index):
	from osgeo import ogr, osr
	ds = ogr.GetDriverByName('GPKG').CreateDataSource(str(path))
	srs = osr.SpatialReference()
	srs.ImportFromEPSG(25830)
	lyr = ds.CreateLayer('plots', srs, ogr.wkbPoint)
	lyr.CreateField(ogr.FieldDefn('CBI', ogr.OFTReal))
	lyr.CreateField(ogr.FieldDefn('rdnbr', ogr.OFTReal))
	for c, v in zip(cbi, index):
		f = ogr.Feature(lyr.GetLayerDefn())
		f.SetField('CBI', float(c))
		f.SetField('rdnbr', float(v))
		g = ogr.Geometry(ogr.wkbPoint)
		g.AddPoint_2D(500000, 4100000)
		f.SetGeometry(g)
		lyr.CreateFeature(f)
	ds = None
	return str(path)


def test_the_calibration_finds_known_thresholds(tmp_path):
	"""Plots whose index follows 0.05 + 0.1 exp(0.8 CBI) with noise: the thresholds at CBI 0.1, 1.25 and 2.25 are
	within their intervals, the leave-one-out error is above that of the fit, and the areas of a map of the index move
	with the thresholds."""
	rng = np.random.default_rng(0)
	cbi = rng.uniform(0, 3, 80)
	index = 0.05 + 0.1 * np.exp(0.8 * cbi) + rng.normal(0, 0.03, 80)
	plots = _plots(tmp_path / 'plots.gpkg', cbi, index)
	values = rng.uniform(-0.1, 1.2, (40, 40))
	tif = _tif(tmp_path / 'rdnbr.tif', values)
	res = services.calibrate_severity(plots, 'rdnbr', 'CBI', 'RdNBR', bootstrap=200, index_map=tif)
	for name, c in accuracy.CBI_LIMITS.items():
		true = 0.05 + 0.1 * np.exp(0.8 * c)
		t = res['thresholds'][name]
		assert t['ci95'][0] <= true <= t['ci95'][1] and abs(t['value'] - true) < 0.03, (name, t, true)
	assert res['loo_rmse'] >= res['rmse'] and res['r2'] > 0.9 and res['notes'] == []
	assert res['default_thresholds'] == [0.069, 0.316, 0.641] and len(res['areas']['default']) == 4
	assert sum(res['areas']['calibrated']) == pytest.approx(1600 * 0.09)
	shifts = res['sensitivity']
	assert [s['shift'] for s in shifts] == list(accuracy.SHIFTS)
	assert shifts[0]['areas'][-1] > shifts[-1]['areas'][-1]  # lower thresholds: more high severity
	with pytest.raises(ValueError, match='10 plots'):
		accuracy.calibrate([1, 2], [0.1, 0.2])
	few = accuracy.calibrate(cbi[:15], index[:15], boot=50)
	assert any('few for thresholds' in n for n in few['notes'])
	assert os.path.exists(plots)


def test_the_commands_of_the_accuracy_and_the_calibration(tmp_path, capsys):
	"""monitoreo accuracy-sample, adjusted-area and calibrate-severity, without Earth Engine, and their --json."""
	from osgeo import ogr
	from monitoreo import cli
	arr = np.full((50, 50), 2.0)
	arr[:18] = 1
	tif = _tif(tmp_path / 'map.tif', arr)
	cli.main(['accuracy-sample', tif, '--out', str(tmp_path / 's.gpkg'), '--points', '120', '--json'])
	files = json.loads(capsys.readouterr().out)['files']
	assert files[0]['file'] == str(tmp_path / 's.gpkg') and files[0]['references']
	ds = ogr.Open(files[0]['file'], 1)
	lyr = ds.GetLayer(0)
	for f in lyr:
		f.SetField('reference_class', f.GetField('map_class'))
		lyr.SetFeature(f)
	ds = None
	cli.main(['adjusted-area', tif, files[0]['file'], '--csv', str(tmp_path / 'a.csv')])
	out = capsys.readouterr().out
	assert 'overall accuracy 1' in out and os.path.exists(tmp_path / 'a.csv')
	cli.main(['adjusted-area', tif, files[0]['file'], '--json'])
	rows = json.loads(capsys.readouterr().out)['rows']
	assert {r['class'] for r in rows} == {1, 2} and all(r['user'] == 1 for r in rows)
	rng = np.random.default_rng(1)
	cbi = rng.uniform(0, 3, 40)
	plots = _plots(tmp_path / 'plots.gpkg', cbi, 0.05 + 0.1 * np.exp(0.8 * cbi) + rng.normal(0, 0.03, 40))
	index = _tif(tmp_path / 'rdnbr.tif', rng.uniform(-0.1, 1.2, (20, 20)))
	cli.main(['calibrate-severity', plots, '--index-field', 'rdnbr', '--index', 'RdNBR', '--index-map', index,
	          '--bootstrap', '50', '--json'])
	res = json.loads(capsys.readouterr().out)
	assert [r['class'] for r in res['thresholds']] == list(accuracy.CBI_LIMITS)
	assert len(res['sensitivity']) == len(accuracy.SHIFTS) and res['areas'][0]['class'] == 'unchanged'
	with pytest.raises(SystemExit, match='ERROR'):
		cli.main(['calibrate-severity', plots, '--index-field', 'nope'])


def test_the_band_of_the_classes_and_the_strata_of_one_point(tmp_path):
	"""A GeoTIFF of burn_severity (dnbr first, severity second): the sample takes the band severity; a continuous band
	is refused; a stratum with one labelled point gives no standard errors (unknown, not 0); plots of one CBI and a
	fit at the end of the range of c are said."""
	from osgeo import gdal, osr
	path = str(tmp_path / 'burn.tif')
	ds = gdal.GetDriverByName('GTiff').Create(path, 30, 30, 2, gdal.GDT_Float32)
	ds.SetGeoTransform([500000, 30, 0, 4100000, 0, -30])
	srs = osr.SpatialReference()
	srs.ImportFromEPSG(25830)
	ds.SetProjection(srs.ExportToWkt())
	rng = np.random.default_rng(0)
	ds.GetRasterBand(1).WriteArray(rng.uniform(-0.2, 1, (30, 30)))
	ds.GetRasterBand(1).SetDescription('dnbr')
	ds.GetRasterBand(2).WriteArray(np.repeat(np.arange(3), 300).reshape(30, 30).astype(float))
	ds.GetRasterBand(2).SetDescription('severity')
	ds = None
	s = services.accuracy_sample(path, path=str(tmp_path / 's.gpkg'))
	assert set(s['per_class']) == {0, 1, 2}
	with pytest.raises(ValueError, match='not class codes'):
		services.accuracy_sample(path, band='dnbr', path=str(tmp_path / 's2.gpkg'))
	res = accuracy.olofsson([(1, 1), (2, 2), (2, 2), (2, 1)], {1: 100, 2: 900}, 0.09)
	assert res['area'][1]['se'] is None and res['overall_se'] is None and 'single labelled point' in res['notes'][0]
	with pytest.raises(ValueError, match='several'):
		accuracy.calibrate([1.0] * 12 + [1.2] * 3, list(range(15)))
	cbi = np.linspace(0, 3, 40)
	steep = accuracy.calibrate(cbi, np.exp(5 * cbi) / 1e4, boot=20)
	assert any('end of its range' in n for n in steep['notes'])
