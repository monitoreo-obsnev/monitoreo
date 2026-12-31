"""Tests with Earth Engine: run with EE_PROJECT set (pytest -m ee), after `earthengine authenticate`."""

import os

import ee
import pytest

from monitoreo import services

pytestmark = [pytest.mark.ee, pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')]

GUAJARES = {'bbox': [-3.62, 36.86, -3.50, 36.93]}  # a small box in Granada, Spain


@pytest.fixture(scope='module', autouse=True)
def connect():
	services.init()


def test_time_series(tmp_path):
	res = services.time_series(GUAJARES, 'NDVI', 'Sentinel-2', '2021-05-01', '2021-07-31', step='monthly',
	                           csv=str(tmp_path / 'ts.csv'), chart=str(tmp_path / 'ts.png'))
	assert [r['date'] for r in res['rows']] == ['2021-05-01', '2021-06-01', '2021-07-01']
	assert all(0 < r['value'] < 1 and r['n_images'] > 0 and r['n_pixels'] > 0 for r in res['rows'])
	assert os.path.getsize(res['csv']) > 0 and os.path.getsize(res['chart']) > 0
	assert res['bars'] is False  # a line, as every variable but the snow cover days


def test_two_regions_and_landsat():
	region = {'geojson': {'type': 'FeatureCollection', 'features': [
		{'type': 'Feature', 'properties': {'name': 'west'}, 'geometry': {'type': 'Polygon', 'coordinates': [[[-3.62, 36.86], [-3.56, 36.86], [-3.56, 36.93], [-3.62, 36.93], [-3.62, 36.86]]]}},
		{'type': 'Feature', 'properties': {'name': 'east'}, 'geometry': {'type': 'Polygon', 'coordinates': [[[-3.56, 36.86], [-3.50, 36.86], [-3.50, 36.93], [-3.56, 36.93], [-3.56, 36.86]]]}},
	]}}
	res = services.time_series(region, 'LST', 'Landsat', '2020-01-01', '2021-12-31', step='annual', metric='max', stat='median')
	assert res['regions'] == ['east', 'west'] and len(res['rows']) == 4
	assert all(20 < r['value'] < 70 for r in res['rows'])  # degrees Celsius


def test_boxes_with_their_names(tmp_path):
	"""Two boxes in one region (issue 476): a series each with its name, at the same scale, and affected and control."""
	region = {'boxes': {'Casa de Campo': [-3.77, 40.405, -3.72, 40.435], 'Coca': [-4.55, 41.2, -4.5, 41.24]}}
	res = services.time_series(region, 'NDVI', 'Modis', '2020-06-01', '2021-09-15', step='annual', season=['06-01', '09-15'])
	assert res['regions'] == ['Casa de Campo', 'Coca'] and len(res['rows']) == 4
	rec = services.recovery_metrics(region, 'NDVI', 'Modis', '2015-01-01', '2024-12-31', '2021-01-08', step='annual',
	                                season=['06-01', '09-15'], affected='Casa de Campo', control='Coca')
	assert [r['region'] for r in rec['rows']] == ['Casa de Campo', 'Coca', 'Casa de Campo - Coca']


def test_map_layer_and_thumbnail(tmp_path):
	m = services.map_layer(GUAJARES, 'NDVI', 'Sentinel-2', '2021-01-01', '2021-12-31', metric='median',
	                       thumbnail=str(tmp_path / 'map.png'))
	assert m['url'].startswith('https://') and '{z}' in m['url'] and m['min'] < m['max']
	w, s, e, n = m['bounds']
	assert abs(w + 3.62) < 1e-3 and abs(n - 36.93) < 1e-3
	assert open(m['thumbnail'], 'rb').read(4) == b'\x89PNG'


def test_region_stats():
	res = services.region_stats(GUAJARES, 'NDVI', 'Sentinel-2', '2021-01-01', '2021-12-31')
	row = res['rows'][0]
	assert row['min'] <= row['p50'] <= row['max'] and row['n_pixels'] > 0


def test_protected_areas():
	parks = services.find_protected_areas('Sierra Nevada', 10)
	assert any(p['SITE_ID'] == 389011 for p in parks)


def test_cloud_frequency():
	"""The % of the observations with clouds: between 0 and 100, in MODIS (daily), Sentinel-2 and Landsat."""
	modis = services.time_series(GUAJARES, 'CF', 'Modis', '2023-01-01', '2023-12-31', step='monthly')['rows']
	assert len(modis) == 12 and all(0 <= r['value'] <= 100 and r['n_images'] >= 25 for r in modis)
	assert max(r['value'] for r in modis) > min(r['value'] for r in modis)  # more clouds in winter than in summer
	s2 = services.time_series(GUAJARES, 'CF', 'Sentinel-2', '2023-01-01', '2023-03-31', step='monthly')['rows']
	landsat = services.time_series(GUAJARES, 'CF', 'Landsat', '2023-01-01', '2023-12-31', step='annual')['rows']
	assert all(0 <= r['value'] <= 100 for r in s2 + landsat) and landsat[0]['n_images'] > 10


def test_climate():
	"""Precipitation and temperature of ERA5-Land, TerraClimate and CHIRPS, and WorldClim, in their units."""
	rain = services.time_series(GUAJARES, 'PRECIP', 'ERA5-Land', '2023-01-01', '2023-12-31', step='annual',
	                            metric='sum')['rows'][0]
	assert 100 < rain['value'] < 1500 and rain['n_images'] == 12  # mm in the year
	july = services.time_series(GUAJARES, 'TMAX', 'TerraClimate', '2020-07-01', '2020-07-31', step='monthly')['rows']
	assert 20 < july[0]['value'] < 40  # °C
	chirps = services.time_series(GUAJARES, 'PRECIP', 'CHIRPS', '2023-01-01', '2023-12-31', step='annual',
	                              metric='sum')['rows'][0]
	assert 100 < chirps['value'] < 1500 and chirps['n_images'] > 300  # daily images
	bio = services.region_stats(GUAJARES, 'BIO01', 'WorldClim')['rows'][0]
	assert 5 < bio['mean'] < 20  # °C: the annual mean temperature, scaled from tenths of a degree


def test_coarse_data_weigh_as_their_area():
	"""The mean of ERA5-Land over a region of a few pixels: the mean of the data weighted by the area of each pixel in
	the region (17.76 °C in Ordesa in August 2026, from the areas of its pixels in the park), wherever the UTM grid
	falls, and also in a region much smaller than a pixel; region_stats gives the same."""
	august = ('2026-08-01', '2026-08-31')
	row = services.time_series({'wdpa_id': 893}, 'TMEAN', 'ERA5-Land', *august, min_coverage=0.5)['rows'][0]
	assert abs(row['value'] - 17.76) < 0.05 and row['n_pixels'] <= 2 and row['coverage'] == 1
	stats = services.region_stats({'wdpa_id': 893}, 'TMEAN', 'ERA5-Land', *august, metric='mean')['rows'][0]
	assert abs(stats['mean'] - row['value']) < 1e-6 and stats['n_pixels'] == row['n_pixels']
	total = services.time_series({'wdpa_id': 893}, 'TMEAN', 'ERA5-Land', *august, stat='sum')['rows'][0]['value']
	assert 17 < total < 50  # over the pixels of the data (1 or 2), not over the finer ones
	assert abs(services.region_stats({'wdpa_id': 893}, 'TMEAN', 'ERA5-Land', *august, metric='mean',
	                                 stats=['sum'])['rows'][0]['sum'] - total) < 1e-3
	cold = services.area_by_class({'wdpa_id': 893}, 'TMEAN', 'ERA5-Land', *august, metric='mean', breaks=[17])['rows'][0]
	assert abs(cold['percent'] - 44.8) < 1.5  # below 17 °C, from the areas of the pixels of the data in the park
	small = {'bbox': [0.028, 42.658, 0.032, 42.662]}
	tiny = services.time_series(small, 'TMEAN', 'ERA5-Land', *august)['rows'][0]
	assert abs(tiny['value'] - 15.73) < 0.01 and tiny['n_pixels'] == 1


def test_only_the_pixels_where():
	"""Conditions on variables (where): fewer pixels, all of them within the limits, in series, statistics, trends
	and comparisons; the fixed layers filter each other; a burn severity keeps only its pixels."""
	high = [{'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 800}]
	elev = services.region_stats(GUAJARES, 'ELEVATION', 'Copernicus', scale=90)['rows'][0]
	only = services.region_stats(GUAJARES, 'ELEVATION', 'Copernicus', scale=90, where=high)['rows'][0]
	assert elev['min'] < 800 <= only['min'] and only['n_pixels'] < elev['n_pixels']
	flat = services.region_stats(GUAJARES, 'SLOPE', 'Copernicus', scale=90,
	                             where=[{'variable': 'SLOPE', 'sensor': 'Copernicus', 'max': 10}])['rows'][0]
	assert flat['max'] <= 10
	full = services.time_series(GUAJARES, 'NDVI', 'Modis', '2021-01-01', '2021-12-31', step='annual')['rows'][0]
	part = services.time_series(GUAJARES, 'NDVI', 'Modis', '2021-01-01', '2021-12-31', step='annual',
	                            where=high)['rows'][0]
	assert 0 < part['n_pixels'] < full['n_pixels']
	green = services.region_stats(GUAJARES, 'NDVI', 'Modis', '2021-01-01', '2021-12-31', metric='mean',
	                              where=[{'variable': 'NDVI', 'sensor': 'Modis', 'min': 0.4}])['rows'][0]
	assert green['min'] >= 0.4 - 1e-6  # the condition is the mean of the period, as this map
	rain = services.region_stats(GUAJARES, 'PRECIP', 'TerraClimate', '2020-01-01', '2020-12-31', metric='sum',
	                             where=[{'variable': 'PRECIP', 'sensor': 'TerraClimate', 'metric': 'sum',
	                                     'min': 0}])['rows'][0]
	assert rain['n_pixels'] > 0
	cmp = services.compare_series(GUAJARES, 'NDVI', 'Modis', '2018-01-01', '2018-12-31', '2020-01-01', '2020-12-31',
	                              step='annual', where=high)
	assert cmp['profile'] and cmp['profile'][0]['reference'] is not None
	with pytest.raises(Exception, match='needs a period'):
		services.region_stats(GUAJARES, 'ELEVATION', 'Copernicus', where=[{'variable': 'NDVI', 'sensor': 'Modis',
		                                                                   'min': 0.3}])


def test_ramsar_sites():
	sites = services.find_protected_areas('Doñana', 10, designation='ramsar')
	assert sites and all('Ramsar' in s['DESIG_ENG'] for s in sites) and any(s['SITE_ID'] == 68175 for s in sites)
	with pytest.raises(ValueError, match='ramsar'):
		services.find_protected_areas('Doñana', 10, designation='unesco')


def test_administrative_units_and_islands():
	units = services.find_admin_units('Granada', level=2, country='ESP')
	granada = next(u for u in units if u['GAUL2_NAME'] == 'Granada')
	assert granada['level'] == 2 and granada['ISO3_CODE'] == 'ESP' and 'Andaluc' in granada['DISP_EN']
	res = services.region_stats({'admin2': granada['GAUL2_CODE']}, 'ELEVATION', 'Copernicus', scale=1000)
	row = res['rows'][0]
	assert row['region'] == granada['DISP_EN'] and 0 <= row['min'] < 100 and 3000 < row['max'] < 3500  # Mulhacén
	assert services.find_admin_units('Andalucía', level=1, country='ESP')[0]['GAUL1_NAME'] == 'Andalucía'
	spain = services.region_stats({'country': 'ESP'}, 'ELEVATION', 'Copernicus', scale=5000)['rows'][0]
	assert spain['region'] == 'Spain' and spain['max'] > 3000
	mallorca = services.region_stats({'island_at': [2.9, 39.6]}, 'ELEVATION', 'Copernicus', scale=1000)['rows'][0]
	assert mallorca['region'] == 'Majorca' and 1000 < mallorca['max'] < 1500


def test_wdpa_region_fetched_once():
	import time
	from monitoreo import areas
	areas._wdpa.clear()
	t = time.time()
	park = areas.region({'wdpa_id': 389011})  # WDPA has it as a geometry collection with 3 lines
	first = time.time() - t
	t = time.time()
	areas.region({'wdpa_id': 389011})
	assert time.time() - t < 0.5 < first
	geom = park.first().geometry()
	assert geom.type().getInfo() == 'MultiPolygon' and park.first().get('name').getInfo() == 'Sierra Nevada'
	assert abs(geom.area(100).getInfo() / 1e6 - 859) < 5


RECIPE = {'study': {'resolution': 250, 'buffer': 500}, 'ecoregion': {'resolution': 10000},
          'period': ['2021-01-01', '2021-12-31'],
          'variables': [{'index': 'NDVI', 'sensor': 'Modis', 'metric': 'median'},
                        {'name': 'temp', 'image': 'WORLDCLIM/V1/BIO', 'band': 'bio01', 'scale': 0.1}]}


def _values(path):
	from osgeo import gdal
	ds = gdal.Open(path)
	a = ds.GetRasterBand(1).ReadAsArray()
	return a[a != -9999], a.size, ds.GetGeoTransform()


def test_download_variables(tmp_path):
	out = str(tmp_path / 'vars')
	plan = services.download_variables(RECIPE, GUAJARES, out, dry_run=True)
	assert set(plan['grids']) == {'study', 'ecoregion'} and plan['ecoregions'][0]['ECO_ID'] == 793
	assert [f['file'] for f in plan['files']] == ['1_NDVI_MODIS_median.tif', '2_temp.tif']
	assert plan['files'][0]['images'] == 23 and plan['files'][1]['images'] is None
	res = services.download_variables(RECIPE, GUAJARES, out)
	assert res['done'] and res['folders']['ecoregion'] == os.path.join(out, 'ecoregion')
	ndvi, n, gt = _values(os.path.join(out, '1_NDVI_MODIS_median.tif'))
	assert 0.9 * n < len(ndvi) and 0.1 < ndvi.mean() < 0.8 and gt[1] == 250 and gt[0] % 250 == 0  # sea: NoData
	temp, n, _ = _values(os.path.join(out, 'ecoregion', '2_temp.tif'))
	assert 0 < len(temp) < n and 5 < temp.mean() < 20  # NoData outside the ecoregion; degrees Celsius
	from osgeo import ogr
	ds = ogr.Open(os.path.join(out, 'ecoregion', 'ecoregions.gpkg'))
	feats = list(ds.GetLayer(0))
	assert [f.GetField('ECO_ID') for f in feats] == [793]
	assert all(f.GetGeometryRef().GetGeometryType() == ogr.wkbMultiPolygon for f in feats)
	log = []
	again = services.download_variables(RECIPE, GUAJARES, out, log=log.append)
	assert again['done'] and sum('up to date' in m for m in log) == 4


def test_download_variables_vector_file(tmp_path):
	w, s, e, n = GUAJARES['bbox']
	area = tmp_path / 'area.geojson'
	area.write_text('{"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": '
	                f'{{"type": "Polygon", "coordinates": [[[{w}, {s}], [{e}, {s}], [{e}, {n}], [{w}, {n}], [{w}, {s}]]]}}}}]}}')
	plan = services.download_variables(dict(RECIPE, ecoregion=None), str(area), str(tmp_path), dry_run=True)
	g = plan['grids']['study']
	assert list(plan['grids']) == ['study'] and g['crs'] == 'EPSG:32630' and plan['area'] == 'area.geojson'
	assert 40 < g['width'] < 60 and 30 < g['height'] < 50  # 11 x 8 km at 250 m, plus 500 m and 2 pixels


def test_download_image(tmp_path):
	res = services.download_image(GUAJARES, 'NDVI', 'Modis', '2021-01-01', '2021-12-31', resolution=250,
	                              path=str(tmp_path / 'ndvi.tif'))
	values, n, gt = _values(res['file'])
	assert res['images'] == 23 and res['grid']['crs'] == 'EPSG:32630' and gt[1] == 250
	assert 0 < len(values) <= n and 0.1 < values.mean() < 0.8
	assert res['native_resolution'] == 250 and 0 < res['min'] < res['max'] < 1 and len(res['palette']) > 2
	small = services.download_image(GUAJARES, 'NDVI', 'Sentinel-2', '2021-06-01', '2021-08-31', max_pixels=10000,
	                                path=str(tmp_path / 's2.tif'))
	g = small['grid']
	assert small['resolution'] % 10 == 0 and small['resolution'] > 10 and g['width'] * g['height'] <= 10000


@pytest.mark.parametrize('test', ['mk', 'mk-ar1', 'hamed-rao', 'tfpw'])
def test_trend_on_a_pixel_as_in_python(test):
	"""The trend of a pixel (Earth Engine) is that of its yearly values computed in Python, with each trend test."""
	from monitoreo import trends
	spec = services.make_spec('NDVI', 'Modis', '2014-01-01', '2021-12-31', metric='mean')
	pt = ee.Geometry.Point(-3.55, 36.9)
	col = trends.yearly_collection(spec, pt, 250, 'monthly', 7)
	vals = col.getRegion(pt, 250).getInfo()
	head = vals[0]
	years = [r[head.index('t')] for r in vals[1:]]
	values = [r[head.index('value')] for r in vals[1:]]
	img = trends.trend_image(spec, pt, 250, 'monthly', 7, test=test)
	got = img.reduceRegion(ee.Reducer.first(), pt, 250).getInfo()
	t = trends.trend_test(years, values, test)
	n, tau, z, p = t['n'], t['tau'], t['z'], t['p_value']
	slope, intercept = trends.sen(years, values, 2014)
	assert got['n'] == n == 8
	for k, v in (('tau', tau), ('z', z), ('p_value', p), ('slope', slope), ('intercept', intercept)):
		assert abs(got[k] - v) < 1e-4 * max(1, abs(v)), (k, got[k], v)


def test_trend_with_tied_values_as_in_python():
	"""With tied yearly values (days, counts, classes), the S, tau and Z of a pixel are those of the trends of a series:
	S counted pair by pair, not from the tau-b of ee.Reducer.kendallsCorrelation (0.371 here instead of 0.321)."""
	from monitoreo import trends
	years, values = list(range(2001, 2009)), [1, 2, 2, 3, 1, 3, 3, 2]
	series = {y: ee.Image.constant(v).rename('value').toDouble() for y, v in zip(years, values)}
	n = ee.Image.constant(len(values)).toDouble()
	s = trends._s_image(series)
	got = ee.Image.cat([s.rename('s'), trends._tau_of(s, n).rename('tau'), trends._z_of(s, n).rename('z')]).reduceRegion(
		ee.Reducer.first(), ee.Geometry.Point(0, 0), 1000).getInfo()
	_, tau, z, _ = trends.mann_kendall(years, values)
	assert got['s'] == 9 and got['tau'] == pytest.approx(tau) and got['z'] == pytest.approx(z)


def test_trend_table_and_maps(tmp_path):
	res = services.trend_table(GUAJARES, 'NDVI', 'Modis', '2014-01-01', '2021-12-31', step='annual',
	                           csv=str(tmp_path / 't.csv'), chart=str(tmp_path / 't.png'))
	(row,) = res['rows']
	assert row['key'] == 'all' and row['n'] == 8 and -1 <= row['tau'] <= 1 and 0 <= row['p_value'] <= 1
	assert len(res['yearly']) == 8 and os.path.getsize(res['csv']) > 0 and os.path.getsize(res['chart']) > 0
	monthly = services.trend_table(GUAJARES, 'NDVI', 'Modis', '2016-01-01', '2021-12-31', step='monthly')
	assert [r['key'] for r in monthly['rows']] == [f'm{m:02d}' for m in range(1, 13)]
	m = services.trend_map(GUAJARES, 'NDVI', 'Modis', '2014-01-01', '2021-12-31', step='monthly', part=7)
	assert '{z}' in m['url'] and m['min'] == -m['max'] and m['unit'].endswith('/ year')
	d = services.download_trend(GUAJARES, 'NDVI', 'Modis', '2014-01-01', '2021-12-31', step='annual',
	                            path=str(tmp_path / 'trend.tif'))
	from osgeo import gdal
	ds = gdal.Open(d['file'])
	assert ds.RasterCount == 6 and ds.GetRasterBand(1).GetDescription() == 'slope'
	n = ds.GetRasterBand(6).ReadAsArray()
	assert n.max() == 8 and d['min'] == -d['max']


def test_comparison(tmp_path):
	res = services.compare_series(GUAJARES, 'NDVI', 'Modis', '2016-01-01', '2018-12-31', '2021-01-01', '2021-12-31',
	                              step='monthly', csv=str(tmp_path / 'c.csv'), chart=str(tmp_path / 'c.png'))
	assert len(res['profile']) == 12 and all(r['n_reference'] == 3 and r['n_other'] == 1 for r in res['profile'])
	r = res['profile'][6]
	assert r['label'] == 'July' and abs(r['difference'] - (r['other'] - r['reference'])) < 1e-12  # tools in English
	assert {x['period'] for x in res['rows']} == {'reference', 'other'} and os.path.getsize(res['chart']) > 0
	m = services.compare_map(GUAJARES, 'NDVI', 'Modis', '2016-01-01', '2018-12-31', '2021-01-01', '2021-12-31')
	assert '{z}' in m['url'] and m['min'] == -m['max']
	d = services.download_comparison(GUAJARES, 'NDVI', 'Modis', '2016-01-01', '2018-12-31', '2021-01-01',
	                                 '2021-12-31', path=str(tmp_path / 'cmp.tif'))
	from osgeo import gdal
	ds = gdal.Open(d['file'])
	b = [ds.GetRasterBand(i).ReadAsArray() for i in (1, 2, 3)]
	ok = (b[0] != -9999) & (b[1] != -9999) & (b[2] != -9999)
	assert ds.GetRasterBand(1).GetDescription() == 'difference' and ok.any()
	assert abs((b[2][ok] - b[1][ok]) - b[0][ok]).max() < 1e-5


def _bands_of(path):
	"""(arrays of the bands, nodata, names) of a GeoTIFF."""
	from osgeo import gdal
	gdal.UseExceptions()
	ds = gdal.Open(path)
	bands = [ds.GetRasterBand(i + 1) for i in range(ds.RasterCount)]
	out = [b.ReadAsArray() for b in bands], bands[0].GetNoDataValue(), [b.GetDescription() for b in bands]
	ds = None
	return out


def test_true_colour_on_the_pixels_of_the_variable(tmp_path):
	"""The true colour of the images of a variable (issue #24): three bands of reflectance on the same grid and the same
	pixels as the map of the variable with the same arguments, and a stretch between its percentiles 2 and 98."""
	args = dict(region=GUAJARES, variable='NDVI', sensor='Sentinel-2', start='2021-06-01', end='2021-08-31',
	            metric='median', max_pixels=40000)
	idx = services.download_image(path=str(tmp_path / 'ndvi.tif'), **args)
	rgb = services.download_rgb(path=str(tmp_path / 'rgb.tif'), **args)
	(value,), nodata, _ = _bands_of(idx['file'])
	colours, nodata_rgb, names = _bands_of(rgb['file'])
	assert names == ['red', 'green', 'blue'] and nodata_rgb == nodata and rgb['grid'] == idx['grid']
	for band in colours:
		assert band.shape == value.shape
		assert ((band == nodata) == (value == nodata)).all()  # the same pixels
		valid = band[band != nodata]
		assert valid.size and -0.05 < valid.mean() < 0.6  # surface reflectance
	assert rgb['images'] == idx['images'] and rgb['bands'] == ['red', 'green', 'blue']
	assert 0 <= rgb['min'] < rgb['max'] < 1 and rgb['unit'] == '[unitless]'
	assert 'tucker' not in str(rgb['references']).lower() and rgb['readme'].endswith('.README.txt')


def test_true_colour_metrics_and_sensors(tmp_path):
	"""The maximum is the colour of the image of the highest NDVI of each pixel; Landsat by years; the SCF (with its
	own masks) and the tiles of the map."""
	box = {'bbox': [-3.58, 36.88, -3.55, 36.90]}
	top = services.download_rgb(box, 'NDVI', 'Sentinel-2', '2021-04-01', '2021-09-30', metric='max',
	                            path=str(tmp_path / 'max.tif'))
	assert 0 <= top['min'] < top['max'] < 1
	landsat = services.download_rgb(box, 'NBR', 'Landsat', '2018-01-01', '2020-12-31', metric='median',
	                                temporal='annual', interannual='mean', path=str(tmp_path / 'landsat.tif'))
	assert landsat['resolution'] == 30 and landsat['min'] < landsat['max']
	scf = services.rgb_map(GUAJARES, 'SCF', 'Landsat', '2020-01-01', '2020-03-31', metric='mean')
	assert '{z}' in scf['url'] and scf['bands'] == ['red', 'green', 'blue'] and scf['min'] < scf['max']
	m = services.rgb_map(GUAJARES, 'NDVI', 'Sentinel-2', '2021-06-01', '2021-08-31', thumbnail=str(tmp_path / 'rgb.png'))
	assert m['url'].startswith('https://') and open(m['thumbnail'], 'rb').read(4) == b'\x89PNG'
	quick = services.rgb_map(GUAJARES, 'NDVI', 'Sentinel-2', '2021-06-01', '2021-08-31', quick=True)
	assert (quick['min'], quick['max']) == (0.0, 0.3)


def test_snow_of_sentinel2_as_that_of_landsat():
	"""The SCF and the snow cover days of Sentinel-2 (the rules of those of Landsat, its clouds from Cloud Score+) over
	the high Sierra Nevada in a season: close to those of Landsat, and the days of each month within its days."""
	lakes = {'bbox': [-3.40, 37.03, -3.33, 37.07]}
	scf = {sensor: services.time_series(lakes, 'SCF', sensor, '2021-10-01', '2022-05-31', step='annual', metric='mean',
	                                    season=['10-01', '05-31'])['rows'][0] for sensor in ('Sentinel-2', 'Landsat')}
	assert scf['Sentinel-2']['n_images'] > scf['Landsat']['n_images']
	assert abs(scf['Sentinel-2']['value'] - scf['Landsat']['value']) < 10
	days = services.time_series(lakes, 'SCD', 'Sentinel-2', '2021-10-01', '2022-05-31', step='monthly', metric='days')
	assert [r['date'] for r in days['rows']][:2] == ['2021-10-01', '2021-11-01']
	assert all(0 <= r['value'] <= 31 for r in days['rows']) and max(r['value'] for r in days['rows']) > 15
	assert days['bars'] is True  # drawn with a bar per step
	daily = services.time_series(lakes, 'SCD', 'Landsat', '2022-02-01', '2022-02-28', step='daily', metric='days')
	assert daily['bars'] is True and all(0 <= r['value'] <= 1 for r in daily['rows'] if r['value'] is not None)


def test_snow_melt_out_day():
	"""The snow melt-out day over the high Sierra Nevada (below the Mulhacén, 2800-3400 m): in late spring or summer
	every year, a little later with Landsat (fewer images) than with Sentinel-2, the same in a map of the period and in
	its series, and the day of the first image without snow after the last with snow on a pixel."""
	import datetime as dt
	from monitoreo import composite, variable
	lakes = {'bbox': [-3.40, 37.03, -3.33, 37.07]}
	s2 = services.time_series(lakes, 'SMOD', 'Sentinel-2', '2019-01-01', '2021-12-31', step='annual', metric='melt')
	assert [r['date'] for r in s2['rows']] == ['2019-01-01', '2020-01-01', '2021-01-01']  # the default season
	assert all(120 < r['value'] < 230 for r in s2['rows']) and not s2['bars']
	assert s2['ylabel'] == 'Snow Melt-Out Day (SMOD) [day of year]'
	landsat = services.time_series(lakes, 'SMOD', 'Landsat', '2019-01-01', '2021-12-31', step='annual', metric='melt')
	assert all(abs(a['value'] - b['value']) < 30 for a, b in zip(s2['rows'], landsat['rows']))
	mean = services.region_stats(lakes, 'SMOD', 'Sentinel-2', '2019-01-01', '2021-12-31', metric='melt',
	                             stats=['mean'])
	value = (mean['rows'] if isinstance(mean, dict) else mean)[0]['mean']
	assert abs(value - sum(r['value'] for r in s2['rows']) / 3) < 5  # the mean of the years, pixel by pixel
	# on one pixel: the day of the first clear image without snow after the last one with snow
	point = ee.Geometry.Point([-3.3655, 37.0505])
	spec = services.make_spec('SMOD', 'Sentinel-2', '2020-01-01', '2020-12-31', metric='melt')
	col = variable.collection(spec, point.buffer(100), 20).filterDate('2020-01-01', '2020-09-01')
	proj = ee.Image(col.first()).select('value').projection()  # the same pixel in every image and in the day
	obs = col.map(lambda i: ee.Feature(None, {'t': i.get('system:time_start'), 'v': i.select('value').reduceRegion(
		ee.Reducer.first(), point, crs=proj).get('value')})).filter(ee.Filter.notNull(['v'])).getInfo()['features']
	seen = sorted((dt.datetime.utcfromtimestamp(f['properties']['t'] / 1000).date(), f['properties']['v'])
	              for f in obs)
	last = max(d for d, v in seen if v >= 50)
	first = min(d for d, v in seen if v < 50 and d > last)
	got = composite.melt(variable.collection(spec, point.buffer(100), 20), '2020-01-01', '2020-09-01').reduceRegion(
		ee.Reducer.first(), point, crs=proj).get('value').getInfo()
	assert got == first.timetuple().tm_yday
	with pytest.raises(ValueError, match="use the step 'annual'"):
		services.time_series(lakes, 'SMOD', 'Sentinel-2', '2020-01-01', '2020-12-31', step='monthly', metric='melt')


def test_animation(tmp_path):
	"""An animation of three years: a frame per year with its images, the colours of the map of the period, a GIF
	with its texts and its README."""
	PIL = pytest.importorskip('PIL.Image')
	res = services.timelapse(GUAJARES, 'NDVI', 'Sentinel-2', '2021-01-01', '2023-12-31', step='annual',
	                         dimensions=300, path=str(tmp_path / 'ndvi.gif'))
	assert [f['label'] for f in res['frames']] == ['2021', '2022', '2023'] and all(f['images'] > 0 for f in
	                                                                               res['frames'])
	assert 0 <= res['min'] < res['max'] <= 1 and (res['min'], res['max']) != (0.0, 1.0)  # those of the map
	gif = PIL.open(res['gif'])
	assert gif.n_frames == 3 and gif.size[0] in (300, 301) and os.path.exists(res['readme'])


def test_area_by_class(tmp_path):
	"""The hectares of each class of a land cover map, of the elevation cut at some values and of the trend of the NDVI:
	the same area of the region in the three, about that of the box."""
	lc = services.area_by_class(GUAJARES, landcover='CORINE', year=2018, csv=str(tmp_path / 'lc.csv'))
	bands = services.area_by_class(GUAJARES, 'ELEVATION', 'Copernicus', breaks=[500, 1000, 1500])
	trend = services.area_by_class(GUAJARES, 'NDVI', 'Modis', '2005-01-01', '2024-12-31', trend=True)
	totals = [sum(r['ha'] for r in res['rows']) for res in (lc, bands, trend)]
	assert all(7500 < t < 8800 for t in totals), totals  # the box: about 10.7 x 7.8 km
	assert abs(sum(r['percent'] for r in lc['rows']) - 100) < 1e-6 and lc['by_landcover']
	assert [r['label'] for r in bands['rows']] == ['below 500 m', '500 to 1000 m', '1000 to 1500 m', '1500 m or more']
	assert {r['class'] for r in trend['rows']} == {-1, 0, 1} and os.path.exists(lc['readme'])


def test_the_water_of_a_reservoir_each_september():
	"""The hectares above the break in each year are those of a call for that year alone, with its key figures; a drought
	(2023) after a wetter year (2018)."""
	box, season = {'bbox': [-4.21, 36.845, -4.13, 36.915]}, ['09-01', '09-30']
	res = services.area_by_class(box, 'NDWI', 'Sentinel-2', '2021-01-01', '2023-12-31', season=season, breaks=[0], step='annual')
	water = {r['date'][:4]: r['ha'] for r in res['rows'] if r['class'] == 1}
	assert list(water) == ['2021', '2022', '2023'] and 100 < water['2023'] < 150 < water['2021'] < 260
	one = services.area_by_class(box, 'NDWI', 'Sentinel-2', '2023-09-01', '2023-09-30', breaks=[0])['rows']
	assert abs(next(r['ha'] for r in one if r['class'] == 1) - water['2023']) < 0.01
	key = next(s for s in res['summary'] if s['class'] == 1)
	assert key['lowest']['name'] == '2023' and key['highest']['name'] == '2021'


def test_changes_of_a_land_cover_map(tmp_path):
	"""The changes of CORINE from 2006 to 2018 over the box: the pairs of classes sum its area, and the changed and
	unchanged area too, with the Sankey diagram."""
	res = services.area_by_class(GUAJARES, landcover='CORINE', year=2006, other_year=2018,
	                             chart=str(tmp_path / 'sankey.png'))
	total = sum(r['ha'] for r in res['rows'])
	assert 7500 < total < 8800 and abs(res['changed_ha']['bbox'] + res['unchanged_ha']['bbox'] - total) < 1e-6
	assert abs(sum(r['ha'] for r in res['by_landcover']) - total) < 1e-6
	assert res.get('chart') is None or os.path.getsize(res['chart']) > 0


def test_gradients(tmp_path):
	"""The NDVI of each elevation band of the box, and the profile of the LST along a line up the Sierra Nevada with the
	elevation: higher, cooler."""
	z = services.region_stats(GUAJARES, 'NDVI', 'Modis', '2023-06-01', '2023-08-31', stats=['p50'],
	                          zones={'variable': 'ELEVATION', 'sensor': 'Copernicus', 'breaks': [500, 1000]})
	assert [r['zone_label'] for r in z['rows']] == ['below 500 m', '500 to 1000 m', '1000 m or more']
	assert all(r['n_pixels'] > 0 and 0 < r['p50'] < 1 for r in z['rows'])
	p = services.transect([[-3.60, 37.15], [-3.39, 37.06]], 'LST', 'Modis', '2023-07-01', '2023-08-31',
	                      csv=str(tmp_path / 'p.csv'))
	rows = [r for r in p['rows'] if r['value'] is not None]
	assert len(p['rows']) == 22 and len(rows) > 15  # 21.2 km, every km and rows[0]['elevation'] < rows[-1]['elevation']
	assert rows[0]['value'] > rows[-1]['value'] and os.path.exists(p['readme'])


def test_map_figure(tmp_path):
	"""A figure of the map of the box: a PDF and a PNG with the range of the map."""
	pytest.importorskip('matplotlib')
	res = services.map_figure(GUAJARES, 'NDVI', 'Sentinel-2', '2023-06-01', '2023-08-31', path=str(tmp_path / 'f.pdf'))
	assert open(res['file'], 'rb').read(4) == b'%PDF' and 0 < res['min'] < res['max'] < 1 and os.path.exists(res['readme'])


def test_time_series_by_day_of_the_year(tmp_path):
	"""A line per year over the days of the year: the year and the day of the year of each step, and its chart."""
	res = services.time_series(GUAJARES, 'NDVI', 'Modis', '2022-01-01', '2023-12-31', step='monthly', doy=True,
	                           chart=str(tmp_path / 'doy.png'))
	assert {r['year'] for r in res['rows']} == {2022, 2023} and res['rows'][1]['doy'] == 32
	assert res['title'].endswith('by day of the year') and (res['chart'] is None or os.path.getsize(res['chart']) > 0)


def test_seasonal_profile_of_two_indices(tmp_path):
	"""The NDSI and the NDVI of Sentinel-2 by month of the year, the median of two years, on two axes, each from the
	values of its own variable: the snow of the winter and the green of the summer, with its CSV, README and chart."""
	res = services.time_series(GUAJARES, 'NDSI', 'Sentinel-2', '2022-01-01', '2023-12-31', step='monthly', doy=True,
	                           interannual='median', other_variable='NDVI', csv=str(tmp_path / 'profile.csv'),
	                           chart=str(tmp_path / 'profile.png'))
	assert res['variables'] == ['NDSI Sentinel-2', 'NDVI Sentinel-2'] and res['interannual'] == 'median'
	assert res['ylim'] is None and res['other_ylim'] is None  # no range given: each axis from its own values
	assert len(res['profile']) == 24 and {r['n_years'] for r in res['profile']} <= {0, 1, 2}
	values = [r['value'] for r in res['profile'] if r['value'] is not None]
	assert len(values) > 12
	for name in res['variables']:  # the values of each variable within their own range, that of its axis
		own = [r['value'] for r in res['profile'] if r['variable'] == name and r['value'] is not None]
		assert own and -1 <= min(own) <= max(own) <= 1, name
	assert os.path.getsize(res['csv']) > 0 and (res['chart'] is None or os.path.getsize(res['chart']) > 0)


def test_the_evapotranspiration_before_2021_and_after_the_gap_filled_version():
	"""MOD16A2.061 begins on 2021-01-01: before it, the images of MOD16A2GF.061 (sensors.GAP_FILLED); after the last
	of them, those of MOD16A2.061."""
	for start, end in (('2010-06-01', '2010-07-31'), ('2026-03-01', '2026-04-30')):
		res = services.time_series(GUAJARES, 'ET', 'Modis', start, end, step='monthly')
		assert len(res['rows']) == 2 and all(r['n_images'] > 0 and r['value'] is not None for r in res['rows']), res['rows']


def test_the_last_image_of_the_gap_filled_version_is_that_of_the_catalog():
	"""The images of ET and LE of MODIS are those of MOD16A2GF up to the date of catalog.json (sensors.GAP_FILLED), the
	date the references cite: when Earth Engine adds a year of it, this fails, and catalog.json and gee/catalog.js get
	the new date (the values and their citation change together)."""
	from monitoreo import catalog, sensors
	for col, filled in sensors.GAP_FILLED.items():
		last = ee.Date(ee.ImageCollection(filled).aggregate_max('system:time_start')).format('YYYY-MM-dd').getInfo()
		assert last == catalog.load()['collections'][filled]['end'], (filled, last)


def test_a_municipality_of_spain_from_the_public_table():
	"""The municipalities of Spain (level 3, monitoreo.municipalities): the public table of Earth Engine, read by any
	account; Monachil has 88.6 km² (88.65 in its polygon of the IGN, simplified to about 10 m)."""
	from monitoreo import areas
	fc = areas.region({'admin3': ['18134', '04001']})
	rows = fc.map(lambda f: ee.Feature(None, {'name': f.get('name'), 'km2': f.geometry().area(10).divide(1e6)}))
	got = {r['properties']['name']: r['properties']['km2'] for r in rows.getInfo()['features']}
	assert set(got) == {'Monachil (Granada)', 'Abla (Almería)'} and abs(got['Monachil (Granada)'] - 88.65) < 0.5


def test_the_seas_from_the_public_table():
	"""The oceans and seas (monitoreo.seas): the public table of Earth Engine, read by any account, with the 101 sea
	areas of the IHO of the index of the package; a sea by its name or MRGID and the sea at a point; their areas within
	4 % of those of Marine Regions (the polygons are simplified, see monitoreo.seas)."""
	from monitoreo import areas, seas
	table = ee.FeatureCollection(seas.ASSET)
	assert table.size().getInfo() == 101
	assert sorted(table.aggregate_array('mrgid').getInfo()) == sorted(r[0] for r in seas.load()['rows'])
	fc = areas.region({'sea': ['Alboran Sea', 3363]})
	rows = fc.map(lambda f: ee.Feature(None, {'name': f.get('name'), 'km2': f.geometry().area(100).divide(1e6),
	                                         'search': f.get('search')}))
	got = {r['properties']['name']: r['properties'] for r in rows.getInfo()['features']}
	assert set(got) == {'Alboran Sea', 'Ligurian Sea'} and got['Alboran Sea']['search'] == 'alboran sea'
	for name, row in got.items():
		mr = seas.area_of(seas.codes(name)[0])
		assert abs(row['km2'] - mr) < 0.04 * mr, (name, row['km2'], mr)
	assert areas.region({'sea_at': [-2.5, 36.0]}).aggregate_array('name').getInfo() == ['Alboran Sea']
	assert areas.region({'sea_at': [-3.6, 37.2]}).size().getInfo() == 0  # Granada: no sea on land


def test_the_chlorophyll_of_the_alboran_sea_on_its_pixels():
	"""A month of the Chl-a of MODIS (Aqua) over the Alboran Sea (54,482 km², not a large area): on the 4.6 km of the
	data, without the warning of the variables of the land, citing Marine Regions."""
	out = services.time_series({'sea': 3324}, 'Chl-a', 'Modis', '2020-06-01', '2020-06-30', step='monthly')
	assert out['scale'] == 4616 and len(out['rows']) == 1 and 0.05 < out['rows'][0]['value'] < 5, out['rows']
	assert not any('open sea' in w for w in out.get('warnings') or [])
	assert any(r['doi'] == '10.14284/699' for r in out['references'])



def test_a_region_wider_than_40_degrees_in_the_global_crs():
	"""The time series of a region wider than a UTM zone (the box of the Mediterranean, 42.5 degrees of longitude) in
	areas.GLOBAL_CRS: with the code EPSG:6933, Earth Engine answered "Projection: The CRS of a map projection could not
	be parsed" (a user, 2026-11-18); with its WKT, the same values as in a UTM zone."""
	from monitoreo import areas
	box = {'bbox': [-6, 30, 36.5, 46]}
	out = services.time_series(box, 'Chl-a', 'Modis', '2021-01-01', '2021-01-31', step='monthly')
	assert len(out['rows']) == 1 and 0.05 < out['rows'][0]['value'] < 5 and out['rows'][0]['n_pixels'] > 0, out['rows']
	assert areas.auto_crs(areas.region(box).geometry()) == areas.GLOBAL_CRS


def test_the_whole_mediterranean_sea_is_one_region():
	"""{"sea": 1905}: the Mediterranean Sea as one feature, the union of its 10 sea areas of the table, with their
	area (within 4 %), and a monthly series of the chlorophyll of MODIS over it with one line (one region)."""
	from monitoreo import areas, seas
	fc = areas.region({'sea': 'Mediterranean Sea'})
	got = fc.map(lambda f: ee.Feature(None, {'name': f.get('name'), 'km2': f.geometry().area(1000).divide(1e6)}))
	rows = [r['properties'] for r in got.getInfo()['features']]
	assert len(rows) == 1 and rows[0]['name'] == 'Mediterranean Sea', rows
	assert abs(rows[0]['km2'] - seas.area_of(1905)) < 0.04 * seas.area_of(1905), rows
	out = services.time_series({'sea': 1905}, 'Chl-a', 'Modis', '2021-01-01', '2021-01-31', step='monthly')
	assert out['regions'] == ['Mediterranean Sea'] and len(out['rows']) == 1, out['rows']
	assert 0.05 < out['rows'][0]['value'] < 5 and out['rows'][0]['n_pixels'] > 0


SIERRA_NEVADA = {'bbox': [-3.45, 37.0, -3.3, 37.1]}  # the high Sierra Nevada, below the Mulhacén


def test_the_aspect_and_the_faces_across_the_north():
	"""The aspect of the Copernicus DEM: angles of 0 to 360 without the flat pixels; a condition of where with min
	greater than max keeps the angles across the north (315 to 45) and nothing in between; on pixels of 1 km, the
	circular mean of its pixels stays between 0 and 360."""
	aspect = services.region_stats(SIERRA_NEVADA, 'ASPECT', 'Copernicus', scale=30)['rows'][0]
	assert 0 <= aspect['min'] and aspect['max'] < 360 and aspect['n_pixels'] > 100000
	north = [{'variable': 'ASPECT', 'sensor': 'Copernicus', 'min': 315, 'max': 45}]
	faces = services.region_stats(SIERRA_NEVADA, 'ASPECT', 'Copernicus', scale=30, stats=['min', 'max', 'p5', 'p95'],
	                              where=north)['rows'][0]
	assert 0 < faces['n_pixels'] < aspect['n_pixels'] and faces['p5'] < 45 and faces['p95'] > 315
	# none of the angles between 45 and 315: the north faces within the south ones are none
	between = north + [{'variable': 'ASPECT', 'sensor': 'Copernicus', 'min': 45.5, 'max': 314.5}]
	assert services.region_stats(SIERRA_NEVADA, 'ASPECT', 'Copernicus', scale=30, where=between)['rows'][0][
		'n_pixels'] == 0
	coarse = services.region_stats(SIERRA_NEVADA, 'ASPECT', 'Copernicus', scale=1000)['rows'][0]
	assert 0 <= coarse['min'] and coarse['max'] < 360 and coarse['n_pixels'] > 100


def test_the_ndwi_and_lswi_of_the_8_day_reflectance_of_modis():
	"""The NDWI (bands 2 and 5) and the LSWI (bands 2 and 6) of MOD09A1 and MYD09A1: the normalized differences of the
	reflectance of the pixels that pass the filters of StateQA, as a direct computation in Earth Engine; a value per
	month with 3 or 4 images of 8 days."""
	region = ee.Geometry.Rectangle(SIERRA_NEVADA['bbox'])
	for index, b in (('NDWI', 'sur_refl_b05'), ('LSWI', 'sur_refl_b06')):
		for col in ('MODIS/061/MOD09A1', 'MODIS/061/MYD09A1'):
			rows = services.time_series(SIERRA_NEVADA, index, 'Modis', '2024-06-01', '2024-06-30', step='monthly',
			                            collection=col)['rows']
			assert len(rows) == 1 and 3 <= rows[0]['n_images'] <= 5 and -0.5 < rows[0]['value'] < 0.6, (index, col)

			def direct(img):
				qa = img.select('StateQA')
				state = qa.bitwiseAnd(3)
				keep = state.eq(0).Or(state.eq(3)).And(qa.rightShift(2).bitwiseAnd(1).eq(0)) \
					.And(qa.rightShift(10).bitwiseAnd(1).eq(0)).And(qa.rightShift(3).bitwiseAnd(7).eq(1)) \
					.And(qa.rightShift(15).bitwiseAnd(1).eq(0)).And(qa.rightShift(6).bitwiseAnd(3).neq(3))
				refl = img.select(['sur_refl_b02', b]).multiply(0.0001).updateMask(keep)
				return refl.normalizedDifference(['sur_refl_b02', b])

			mean = ee.ImageCollection(col).filterDate('2024-06-01', '2024-07-01').map(direct).mean()
			want = mean.reduceRegion(ee.Reducer.mean(), region, 500).values().get(0).getInfo()
			assert abs(rows[0]['value'] - want) < 0.01, (index, col, rows[0]['value'], want)


def test_primary_production_drought_and_burn_date():
	"""The yearly GPP and NPP of MODIS without their fill values (kg C/m²/year, NPP below GPP), the PDSI and the SPEI of
	the dry 2022 of the Iberian Peninsula (negative), and the burn date of the fire of Sierra Bermeja (8 September 2021,
	day 251) only on the burned pixels."""
	gpp = services.time_series(SIERRA_NEVADA, 'GPP', 'Modis', '2020-01-01', '2021-12-31', step='annual')['rows']
	npp = services.time_series(SIERRA_NEVADA, 'NPP', 'Modis', '2020-01-01', '2021-12-31', step='annual')['rows']
	assert len(gpp) == 2 and all(0.1 < g['value'] < 2 and 0 < n['value'] < g['value'] for g, n in zip(gpp, npp))
	iberia = {'bbox': [-9.0, 37.0, -1.0, 42.5]}
	for index, sensor in (('PDSI', 'TerraClimate'), ('SPEI3', 'SPEIbase'), ('SPEI12', 'SPEIbase')):
		dry = services.time_series(iberia, index, sensor, '2022-07-01', '2022-07-31', step='monthly')['rows'][0]
		assert -5 < dry['value'] < -0.5, (index, dry)
	bermeja = {'bbox': [-5.23, 36.47, -5.10, 36.57]}
	fire = services.region_stats(bermeja, 'BURNDATE', 'Modis', '2021-09-01', '2021-09-30', metric='min')['rows'][0]
	assert 245 <= fire['p50'] <= 262 and fire['min'] >= 244 and fire['n_pixels'] > 100
	cci = services.region_stats({'bbox': [-4.9, 36.5, -4.6, 36.75]}, 'BURNDATE', 'Modis', '2012-01-01', '2012-12-31',
	                            metric='min', collection='ESA/CCI/FireCCI/5_1')['rows'][0]
	assert 240 <= cci['p50'] <= 255 and cci['min'] >= 1  # the fire of Coín and Mijas of 30 August 2012 (day 243)


def test_anomalies_with_their_p_values_and_the_warnings_of_their_reference():
	"""Each step has its p_value and in_reference; a reference of 3 years warns of its false alarms and of the bound of
	the z of its own steps (below the threshold 1.5), one of 10 years before the studied years does not."""
	short = services.anomalies(GUAJARES, 'NDVI', 'Modis', '2016-01-01', '2018-12-31', step='annual')
	assert all(r['in_reference'] for r in short['rows']) and all(r['p_value'] is not None for r in short['rows'])
	assert not short['episodes'] and any('cannot exceed 1.15' in w for w in short.get('warnings', []))
	assert any('about 32 %' in w for w in short.get('warnings', []))
	long = services.anomalies(GUAJARES, 'NDVI', 'Modis', '2005-01-01', '2016-12-31', step='annual',
	                          reference=['2005-01-01', '2014-12-31'])
	after = [r for r in long['rows'] if not r['in_reference']]
	assert [r['date'][:4] for r in after] == ['2015', '2016'] and all(0 < r['p_value'] <= 1 for r in after)
	assert not any('reference' in w for w in long.get('warnings', []))
