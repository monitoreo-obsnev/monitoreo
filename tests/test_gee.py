"""The app of the Earth Engine Code Editor (gee/core.js) against this package: the same cases, computed by both, must
give the same values. Needs Earth Engine (EE_PROJECT, pytest -m ee) and Node with the packages of gee/package.json
(npm install in gee)."""

import json
import math
import os
import shutil
import subprocess

import ee
import pytest

from monitoreo import areas, catalog, coverage, maps, services, timeseries, trends
from monitoreo import variable as variables

GEE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gee')

pytestmark = [pytest.mark.ee, pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set'),
              pytest.mark.skipif(not shutil.which('node') or not os.path.isdir(os.path.join(GEE, 'node_modules')),
                                 reason='no Node, or no npm install in gee')]

GUAJARES = {'bbox': [-3.62, 36.86, -3.50, 36.93]}  # a small box in Granada, Spain
TWO = {'geojson': {'type': 'FeatureCollection', 'features': [
	{'type': 'Feature', 'properties': {'name': 'west'}, 'geometry': {'type': 'Polygon', 'coordinates': [[[-3.62, 36.86], [-3.56, 36.86], [-3.56, 36.93], [-3.62, 36.93], [-3.62, 36.86]]]}},
	{'type': 'Feature', 'properties': {'name': 'east'}, 'geometry': {'type': 'Polygon', 'coordinates': [[[-3.56, 36.86], [-3.50, 36.86], [-3.50, 36.93], [-3.56, 36.93], [-3.56, 36.86]]]}},
]}}
SIERRA_BERMEJA = {'bbox': [-5.23, 36.47, -5.10, 36.57]}  # fire of September 2021
GARAJONAY = {'bbox': [-17.30, 28.08, -17.20, 28.15]}  # fire of August 2012 in La Gomera
BAZA = {'bbox': [-2.95, 37.28, -2.75, 37.40]}  # Sierra de Baza: a single image of Landsat 5 in the summer of 2008, none in 2011
EL_EJIDO = {'bbox': [-2.90, 36.70, -2.70, 36.80]}  # greenhouses: few MODIS LST of good quality in winter
LAGUNAS = {'bbox': [-3.40, 37.03, -3.33, 37.07]}  # the glacial lakes of Sierra Nevada, below the Mulhacén

ABOVE_800 = {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'ref': 106, 'min': 800}  # where: the app takes the ref
FLAT = {'variable': 'SLOPE', 'sensor': 'Copernicus', 'ref': 107, 'max': 20}
GREEN = {'variable': 'NDVI', 'sensor': 'Sentinel-2', 'ref': 27, 'min': 0.3}
WET = {'variable': 'TWI', 'sensor': 'MERIT Hydro', 'ref': 148, 'min': 10}  # the topographic wetness index: wet bottoms
MEDITERRANEAN = {'variable': 'BIOME', 'sensor': 'RESOLVE', 'ref': 150, 'classes': [12]}  # a categorical layer
NORTH_FACES = {'variable': 'ASPECT', 'sensor': 'Copernicus', 'ref': 184, 'min': 315, 'max': 45}  # across the north
COIN = {'bbox': [-4.9, 36.5, -4.6, 36.75]}  # the fire of Coín and Mijas, 30 August 2012
COAST = {'bbox': [-4.6, 36.2, -4.0, 36.75]}  # the coast of Málaga, in the sea of Alborán
RESERVOIR = {'bbox': [-4.21, 36.845, -4.13, 36.915]}  # the reservoir of La Viñuela (Málaga)
TWO_PLACES = {'geojson': {'type': 'FeatureCollection', 'features': [
	{'type': 'Feature', 'properties': {'name': name}, 'geometry': {'type': 'Polygon', 'coordinates': [
		[[x, y], [x + 0.02, y], [x + 0.02, y + 0.02], [x, y + 0.02], [x, y]]]}}
	for name, x, y in (('Santoña', -3.46, 43.42), ('Viñuela', -4.18, 36.87))]}}
CHLA = {'ref': 17, 'period': ['2003-01-01', '2025-12-31'], 'season': ['02-01', '04-30']}

NDWI_S2 = catalog.find('NDWI', 'Sentinel-2')['ref']
LAVA = {'geojson': {'type': 'FeatureCollection', 'features': [{'type': 'Feature', 'properties': {'name': 'Lava 2021'}, 'geometry': {
	'type': 'Polygon', 'coordinates': [[[-17.873, 28.616], [-17.885, 28.620], [-17.900, 28.618], [-17.912, 28.617], [-17.925, 28.614],
	                                    [-17.920, 28.605], [-17.905, 28.603], [-17.890, 28.606], [-17.876, 28.610], [-17.873, 28.616]]]}}]}}
LAVA_LST = {'ref': 14, 'period': ['2018-01-01', '2026-12-31'], 'season': ['06-01', '08-31'], 'metric': 'mean'}
ALBEDO = {'ref': 11, 'period': ['2004-01-01', '2015-12-31'], 'season': ['06-01', '08-31'], 'metric': 'mean'}
LSWI = {'ref': 3, 'period': ['2005-01-01', '2013-12-31'], 'season': ['07-01', '08-31'], 'metric': 'median'}
CASES = {
	# what measures water, without quality: its filter of water is off, and the Chl-a of Sentinel-2 has data only on water
	'series_chla_s2_bay_of_malaga': {'kind': 'series', 'region': {'bbox': [-4.45, 36.66, -4.35, 36.74]}, 'step': 'monthly',
	                                 'metric': 'mean', 'stat': 'mean', 'spec': {'ref': 19, 'period': ['2025-04-01', '2025-04-30']}},
	'series_ndwi_s2_default': {'kind': 'series', 'region': {'bbox': [-3.70, 37.265, -3.66, 37.285]}, 'step': 'monthly',
	                           'metric': 'mean', 'stat': 'mean', 'spec': {'ref': NDWI_S2, 'period': ['2023-06-01', '2023-06-30']}},
	# two places far from each other: the images of each one (issue 590)
	'series_s2_two_places': {'kind': 'series', 'region': TWO_PLACES, 'step': 'annual', 'metric': 'mean', 'stat': 'mean',
	                         'spec': {'ref': NDWI_S2, 'period': ['2020-01-01', '2021-12-31'], 'season': ['07-01', '08-31']}},
	'areas_water_two_places': {'kind': 'area_steps', 'region': TWO_PLACES, 'breaks': [0], 'step': 'annual', 'metric': 'median',
	                           'spec': {'ref': NDWI_S2, 'period': ['2020-01-01', '2021-12-31'], 'season': ['07-01', '08-31']}},
	# the sum of the ET and the LE of MODIS, whose images are of 8 days (sensors.image_days), and a sum that its pixel filters
	# leave incomplete (coverage.mark_partial)
	'series_et_sum': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'sum', 'stat': 'mean',
	                  'spec': {'ref': 1, 'period': ['2019-12-01', '2020-03-31']}},
	'series_le_sum_season': {'kind': 'series', 'region': GUAJARES, 'step': 'annual', 'metric': 'sum', 'stat': 'mean',
	                         'spec': {'ref': 2, 'period': ['2018-10-01', '2021-05-31'], 'season': ['10-01', '05-31']}},
	'series_ndvi_sum': {'kind': 'series', 'region': GUAJARES, 'step': 'annual', 'metric': 'sum', 'stat': 'mean',
	                    'spec': {'ref': 25, 'period': ['2019-01-01', '2021-12-31']}},
	'trends_ndvi_sum': {'kind': 'trends', 'region': GUAJARES, 'step': 'annual', 'metric': 'sum', 'stat': 'mean',
	                    'spec': {'ref': 25, 'period': ['2010-01-01', '2021-12-31']}},
	'trend_image_ndvi_sum': {'kind': 'trend_image', 'region': GUAJARES, 'step': 'annual', 'part': 0, 'metric': 'sum',
	                         'spec': {'ref': 25, 'period': ['2010-01-01', '2021-12-31']}},
	# the change map of LandTrendr: the fire of September 2021 (seen in 2022), a small part of Sierra Bermeja
	**{f'changes_{name}': {'kind': 'changes', 'region': {'bbox': [-5.21, 36.49, -5.18, 36.51]}, 'metric': 'median',
	                       'options': options, 'spec': {
		'ref': catalog.find('NBR', 'Landsat')['ref'], 'period': ['2005-01-01', '2025-12-31'],
		'season': ['06-15', '09-05']}}
	   for name, options in (('greatest', {}), ('fastest', {'sort': 'fastest', 'min_magnitude': 0.1,
	                                                       'recovery_threshold': 1}),
	                         ('newest_increase', {'sort': 'newest', 'direction': 'increase', 'max_duration': 6,
	                                              'change_years': [2008, 2023], 'min_magnitude': 0.02}))},
	'map_et_sum_annual': {'kind': 'percentiles', 'region': GUAJARES, 'spec': {
		'ref': 1, 'period': ['2019-01-01', '2020-12-31'], 'metric': 'sum', 'temporal': 'annual'}},
	'map_et_sum_period': {'kind': 'percentiles', 'region': GUAJARES, 'spec': {
		'ref': 1, 'period': ['2019-10-15', '2020-03-20'], 'metric': 'sum'}},
	# the CLre, without data where B5 is near 0: the shadow of the slopes of Peneda-Gerês in winter
	'series_clre_s2_shadow': {'kind': 'series', 'region': {'bbox': [-8.18, 41.78, -8.12, 41.82]}, 'step': 'monthly',
	                          'metric': 'mean', 'stat': 'mean', 'spec': {'ref': 158, 'period': ['2021-12-01', '2021-12-31']}},
	# the EVI, without data where its denominator is near 0 or below: the snow in the shadow of the high Sierra Nevada
	'series_evi_s2_snow_in_the_shadow': {'kind': 'series', 'region': LAGUNAS, 'step': 'daily', 'metric': 'mean',
	                                     'stat': 'mean', 'spec': {'ref': 23, 'period': ['2021-11-24', '2021-11-30']}},
	# only the pixels of the region that pass conditions on variables (where): fixed layers and one with dates
	'series_s2_where_elevation': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean',
	                              'stat': 'mean', 'spec': {'ref': 27, 'period': ['2021-05-01', '2021-07-31'],
	                                                       'where': [ABOVE_800]}},
	'map_s2_where_ndvi_and_slope': {'kind': 'percentiles', 'region': GUAJARES,
	                                'spec': {'ref': 27, 'period': ['2021-01-01', '2021-12-31'], 'metric': 'median',
	                                         'where': [GREEN, FLAT]}},
	'compare_modis_where_ndvi': {'kind': 'compare', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean',
	                             'stat': 'mean', 'spec': {'ref': 25, 'period': ['2018-01-01', '2018-12-31'],
	                                                      'where': [dict(GREEN, sensor='Modis', ref=25)]},
	                             'other': ['2020-01-01', '2020-12-31']},
	# the topographic correction SCS+C of the surface reflectance of Landsat (sensors.TOPOGRAPHIC), in the steep slopes
	# below the Mulhacén: a series and a map
	'series_landsat_topographic': {'kind': 'series', 'region': LAGUNAS, 'step': 'monthly', 'metric': 'mean',
	                               'stat': 'mean', 'spec': {'ref': 24, 'period': ['2021-07-01', '2021-09-30'],
	                                                        'quality': {'topographic': True}}},
	'map_landsat_topographic': {'kind': 'percentiles', 'region': LAGUNAS,
	                            'spec': {'ref': 24, 'period': ['2021-07-01', '2021-09-30'], 'metric': 'median',
	                                     'quality': {'topographic': True}}},
	'map_elevation_where_slope': {'kind': 'percentiles', 'region': GUAJARES, 'spec': {'ref': 106, 'where': [FLAT]}},
	# the topographic wetness index of MERIT Hydro (from two bands of its image), and as a condition of a variable
	'map_twi': {'kind': 'percentiles', 'region': GUAJARES, 'spec': {'ref': 148}},
	# the night land surface temperature: of ECOSTRESS (only its images of 22 h to 4 h of solar time) and of MODIS
	'series_lst_night_ecostress': {'kind': 'series', 'region': LAGUNAS, 'step': 'monthly', 'metric': 'mean',
	                               'stat': 'mean', 'spec': {'ref': 192, 'period': ['2021-01-01', '2021-12-31']}},
	'series_lst_night_modis': {'kind': 'series', 'region': LAGUNAS, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                           'spec': {'ref': 190, 'period': ['2021-01-01', '2021-06-30']}},
	# the structure of the canopy (images of the GEE Community Catalog and of Hansen), and the NDVI only in the forest
	'map_canopy_height': {'kind': 'percentiles', 'region': GUAJARES, 'spec': {'ref': 188}},
	'map_tree_cover': {'kind': 'percentiles', 'region': GUAJARES, 'spec': {'ref': 189}},
	'series_s2_where_tree_cover': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean',
	                               'stat': 'mean', 'spec': {'ref': 27, 'period': ['2021-05-01', '2021-07-31'],
	                                                        'where': [{'variable': 'TREE_COVER', 'sensor': 'Hansen',
	                                                                   'ref': 189, 'min': 30}]}},
	# the aspect of the Copernicus DEM (without the flat pixels), and the NDVI only on the slopes that face north (a
	# condition of where across 0: from 315 to 45)
	'map_aspect': {'kind': 'percentiles', 'region': LAGUNAS, 'spec': {'ref': 184}},
	'map_s2_where_aspect_north': {'kind': 'percentiles', 'region': LAGUNAS,
	                              'spec': {'ref': 27, 'period': ['2021-07-01', '2021-08-31'], 'metric': 'median',
	                                       'where': [NORTH_FACES]}},
	# MSI and MSAVI2; the NDWI and the LSWI of the 8-day reflectance of MODIS (the filters of StateQA); the yearly GPP
	# and NPP of MODIS (without their fill values); the PDSI of TerraClimate and the SPEI of SPEIbase; the burn date
	'map_msi_s2': {'kind': 'percentiles', 'region': GUAJARES,
	               'spec': {'ref': 166, 'period': ['2021-06-01', '2021-08-31'], 'metric': 'median'}},
	'series_msavi2_landsat': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                          'spec': {'ref': 167, 'period': ['2021-05-01', '2021-07-31']}},
	'series_ndwi_mod09a1': {'kind': 'series', 'region': LAGUNAS, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                        'spec': {'ref': 169, 'period': ['2024-06-01', '2024-08-31']}},
	'series_lswi_myd09a1': {'kind': 'series', 'region': LAGUNAS, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                        'spec': {'ref': 172, 'period': ['2024-06-01', '2024-08-31']}},
	'series_gpp_npp_modis': {'kind': 'series', 'region': GUAJARES, 'step': 'annual', 'metric': 'mean', 'stat': 'mean',
	                         'spec': {'ref': 176, 'period': ['2019-01-01', '2021-12-31']}},
	'map_gpp_modis': {'kind': 'percentiles', 'region': GUAJARES,
	                  'spec': {'ref': 173, 'period': ['2020-01-01', '2020-12-31'], 'metric': 'mean'}},
	'series_pdsi': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                'spec': {'ref': 177, 'period': ['2022-01-01', '2022-06-30']}},
	'series_spei3': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                 'spec': {'ref': 179, 'period': ['2022-01-01', '2022-06-30']}},
	'series_burndate_mcd64a1': {'kind': 'series', 'region': SIERRA_BERMEJA, 'step': 'monthly', 'metric': 'min',
	                            'stat': 'mean', 'spec': {'ref': 182, 'period': ['2021-08-01', '2021-10-31'],
	                                                     'metric': 'min'}},
	'map_burndate_firecci': {'kind': 'percentiles', 'region': COIN,
	                         'spec': {'ref': 183, 'period': ['2012-01-01', '2012-12-31'], 'metric': 'min'}},
	'map_s2_where_twi': {'kind': 'percentiles', 'region': GUAJARES,
	                     'spec': {'ref': 27, 'period': ['2021-01-01', '2021-12-31'], 'metric': 'median',
	                              'where': [WET]}},
	# the categorical layers of RESOLVE (monitoreo.categorical): the map of the biomes (their codes), the area of each
	# ecoregion of a protected area, and the NDVI of the pixels of the Mediterranean biome only (where with classes)
	'map_biome_categorical': {'kind': 'percentiles', 'region': GUAJARES, 'spec': {'ref': 150}},
	'areas_ecoregion_sierra_nevada': {'kind': 'class_areas', 'region': {'wdpa_id': 389011}, 'variable': 'ECOREGION',
	                                  'sensor': 'RESOLVE', 'spec': {'ref': 149}},
	# the hectares of water of a reservoir each September (NDWI above 0), and a 16-day series with steps that see less of it
	'areas_water_september': {'kind': 'area_steps', 'region': RESERVOIR, 'breaks': [0], 'step': 'annual', 'metric': 'median',
	                          'spec': {'ref': NDWI_S2, 'period': ['2021-01-01', '2023-12-31'], 'season': ['09-01', '09-30']}},
	'areas_water_16day': {'kind': 'area_steps', 'region': RESERVOIR, 'breaks': [-0.1, 0.1], 'step': '16-day', 'metric': 'median',
	                      'spec': {'ref': NDWI_S2, 'period': ['2018-01-01', '2018-05-08']}},
	# the areas of the trend of the NDVI of MODIS each year, and those significant at a false discovery rate
	'areas_trend': {'kind': 'area_trend', 'region': GUAJARES, 'step': 'annual', 'part': 0, 'metric': 'mean', 'test': 'mk',
	                'spec': {'ref': 25, 'period': ['2005-01-01', '2020-12-31']}},
	'areas_trend_fdr': {'kind': 'area_trend', 'region': GUAJARES, 'step': 'annual', 'part': 0, 'metric': 'mean',
	                    'test': 'mk-ar1', 'fdr': 0.1, 'spec': {'ref': 25, 'period': ['2005-01-01', '2020-12-31']}},
	'map_s2_where_biome': {'kind': 'percentiles', 'region': GUAJARES,
	                       'spec': {'ref': 27, 'period': ['2021-01-01', '2021-12-31'], 'metric': 'median',
	                                'where': [MEDITERRANEAN]}},
	# a biome as a region (the union of its ecoregions in the table of classes) within another region (only its part
	# inside it, as the app clips it to the map view): by its code and at a point
	'series_modis_biome_within': {'kind': 'series', 'region': {'biome_id': 12, 'within': GUAJARES}, 'step': 'annual',
	                              'metric': 'mean', 'stat': 'mean', 'spec': {'ref': 25, 'period': ['2020-01-01',
	                                                                                              '2020-12-31']}},
	'map_elevation_biome_at_within': {'kind': 'percentiles', 'region': {'biome_at': [-3.56, 36.9], 'within': GUAJARES},
	                                  'spec': {'ref': 106}},
	# land cover masks (a condition of where): CORINE at 10 m (the class of each pixel) and Dynamic World under MODIS
	# (the share of each pixel of 250 m), with a series that keeps the same pixels in every step
	'map_s2_landcover_corine': {'kind': 'percentiles', 'region': GUAJARES,
	                            'spec': {'ref': 27, 'period': ['2021-01-01', '2021-12-31'], 'metric': 'median',
	                                     'where': [{'landcover': 'CORINE', 'year': 2018,
	                                                'exclude': ['built', 'cropland']}]}},
	# only the land covers chosen (classes), by their share of each pixel of 250 m
	'map_modis_landcover_corine_classes': {'kind': 'percentiles', 'region': GUAJARES,
	                                       'spec': {'ref': 25, 'period': ['2021-06-01', '2021-08-31'], 'metric': 'mean',
	                                                'where': [{'landcover': 'CORINE', 'year': 2018,
	                                                           'classes': ['trees', 'shrubland']}]}},
	# only one class of the map, by its code (the conifers of CORINE)
	'map_s2_landcover_corine_312': {'kind': 'percentiles', 'region': GUAJARES,
	                                'spec': {'ref': 27, 'period': ['2021-06-01', '2021-08-31'], 'metric': 'median',
	                                         'where': [{'landcover': 'CORINE', 'year': 2018, 'classes': [312]}]}},
	'series_modis_landcover_dynamic_world': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean',
	                                         'stat': 'mean',
	                                         'spec': {'ref': 25, 'period': ['2021-05-01', '2021-07-31'],
	                                                  'where': [{'landcover': 'DynamicWorld', 'year': 2021,
	                                                             'exclude': ['built']}, FLAT]}},
	# cloud frequency (CF) of MODIS Terra, Sentinel-2 and Landsat; precipitation of ERA5-Land; WorldClim (an image)
	'series_cf_modis': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                    'spec': {'ref': 108, 'period': ['2023-01-01', '2023-03-31']}},
	'series_cf_s2': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                 'spec': {'ref': 110, 'period': ['2023-01-01', '2023-02-28']}},
	'series_cf_landsat': {'kind': 'series', 'region': GUAJARES, 'step': 'annual', 'metric': 'mean', 'stat': 'mean',
	                      'spec': {'ref': 111, 'period': ['2023-01-01', '2023-12-31']}},
	'series_precip_era5': {'kind': 'series', 'region': GUAJARES, 'step': 'annual', 'metric': 'sum', 'stat': 'mean',
	                       'spec': {'ref': 112, 'period': ['2023-01-01', '2023-12-31']}},
	'series_tmean_era5_small_region': {'kind': 'series', 'region': {'wdpa_id': 893}, 'step': 'monthly', 'metric': 'mean',
	                                   'stat': 'mean', 'spec': {'ref': 113, 'period': ['2023-06-01', '2023-08-31']}},
	'trends_tmean_era5': {'kind': 'trends', 'region': {'wdpa_id': 893}, 'step': 'annual', 'metric': 'mean',
	                      'stat': 'mean', 'spec': {'ref': 113, 'period': ['2001-01-01', '2020-12-31']}},
	'map_bio01_worldclim': {'kind': 'percentiles', 'region': GUAJARES, 'spec': {'ref': 125}},
	'series_s2_monthly': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                      'spec': {'ref': 27, 'period': ['2021-05-01', '2021-07-31']}},
	# the coefficient of variation (cv, %): of the images of each year and of the pixels of each region; between the
	# years on each pixel; and the standard deviation of the pixels
	'series_modis_cv': {'kind': 'series', 'region': TWO, 'step': 'annual', 'metric': 'cv', 'stat': 'cv',
	                    'spec': {'ref': 25, 'period': ['2018-01-01', '2020-12-31']}},
	'series_modis_std_of_means': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean',
	                              'stat': 'std', 'spec': {'ref': 25, 'period': ['2020-05-01', '2020-07-31']}},
	'map_modis_cv_between_years': {'kind': 'percentiles', 'region': GUAJARES,
	                               'spec': {'ref': 25, 'period': ['2015-01-01', '2020-12-31'], 'metric': 'mean',
	                                        'temporal': 'annual', 'interannual': 'cv'}},
	'series_landsat_two_regions': {'kind': 'series', 'region': TWO, 'step': 'annual', 'metric': 'max', 'stat': 'median',
	                               'spec': {'ref': 14, 'period': ['2020-01-01', '2021-12-31']}},
	'series_modis_snow_season': {'kind': 'series', 'region': GUAJARES, 'step': '16-day', 'metric': 'max', 'stat': 'p90',
	                             'spec': {'ref': 6, 'period': ['2019-11-01', '2021-02-28'], 'season': ['11-01', '02-28'],
	                                      'quality': {'snow': False}}},
	'series_s2_daily_scl': {'kind': 'series', 'region': GUAJARES, 'step': 'daily', 'metric': 'mean', 'stat': 'mean',
	                        'spec': {'ref': 10, 'period': ['2022-03-01', '2022-03-31'],
	                                 'quality': {'cloud_score': None, 'water': False}}},
	'series_wdpa_modis': {'kind': 'series', 'region': {'wdpa_id': 389011}, 'step': 'annual', 'metric': 'mean',
	                      'stat': 'mean', 'spec': {'ref': 25, 'period': ['2018-01-01', '2020-12-31']}},
	'trends_modis_monthly': {'kind': 'trends', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                         'spec': {'ref': 21, 'period': ['2010-01-01', '2020-12-31']}},
	'compare_modis_monthly': {'kind': 'compare', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean',
	                          'stat': 'mean', 'spec': {'ref': 25, 'period': ['2018-01-01', '2018-12-31']},
	                          'other': ['2020-01-01', '2020-12-31']},
	'map_s2_median': {'kind': 'percentiles', 'region': GUAJARES,
	                  'spec': {'ref': 27, 'period': ['2021-01-01', '2021-12-31'], 'metric': 'median'}},
	'map_landsat_annual': {'kind': 'percentiles', 'region': GUAJARES,
	                       'spec': {'ref': 24, 'period': ['2015-01-01', '2020-12-31'], 'metric': 'max',
	                                'temporal': 'annual', 'interannual': 'median'}},
	'map_landsat_albedo': {'kind': 'percentiles', 'region': GUAJARES,
	                       'spec': {'ref': 11, 'period': ['2002-01-01', '2003-12-31'], 'metric': 'p25'}},
	'map_modis_lst_monthly': {'kind': 'percentiles', 'region': GUAJARES,
	                          'spec': {'ref': 15, 'period': ['2019-01-01', '2020-12-31'], 'metric': 'p90',
	                                   'temporal': 'monthly', 'interannual': 'mean'}},
	'map_modis_lai_16day': {'kind': 'percentiles', 'region': GUAJARES,
	                        'spec': {'ref': 32, 'period': ['2020-03-01', '2020-10-31'], 'metric': 'mean',
	                                 'temporal': '16-day', 'interannual': 'max', 'season': ['03-01', '10-31']}},
	'map_difference': {'kind': 'percentiles', 'region': GUAJARES, 'difference': ['2020-01-01', '2022-12-31'],
	                   'spec': {'ref': 21, 'period': ['2005-01-01', '2007-12-31'], 'metric': 'median'}},
	# the standardized anomaly (z) of the summer of 2023 against the summers of 2005-2015 (compare_map with z)
	'map_z': {'kind': 'percentiles', 'region': GUAJARES, 'difference': ['2023-01-01', '2023-12-31'], 'z': True,
	          'spec': {'ref': 25, 'period': ['2005-01-01', '2015-12-31'], 'metric': 'mean',
	                   'season': ['06-01', '09-30']}},
	'trend_map_july': {'kind': 'trend_image', 'region': GUAJARES, 'step': 'monthly', 'part': 7, 'metric': 'mean',
	                   'spec': {'ref': 25, 'period': ['2005-01-01', '2020-12-31']}},
	# the years with data that each pixel of the map of a trend needs, at the coast of Alborán, where some have few, and
	# the gap of the ocean colour of MODIS-Aqua in the summer of 2021 (coverage.thin)
	'trend_map_chla': {'kind': 'trend_image', 'region': COAST, 'step': 'annual', 'part': 0, 'metric': 'mean', 'spec': CHLA},
	'trend_map_chla_2_years': {'kind': 'trend_image', 'region': COAST, 'step': 'annual', 'part': 0, 'metric': 'mean',
	                           'min_years': 2, 'spec': CHLA},
	# the test for years that depend on the one before, without and with missing years
	'trend_map_july_mk_ar1': {'kind': 'trend_image', 'region': GUAJARES, 'step': 'monthly', 'part': 7, 'metric': 'mean',
	                          'test': 'mk-ar1', 'spec': {'ref': 25, 'period': ['2005-01-01', '2020-12-31']}},
	'trend_map_chla_mk_ar1': {'kind': 'trend_image', 'region': COAST, 'step': 'annual', 'part': 0, 'metric': 'mean',
	                          'min_years': 2, 'test': 'mk-ar1', 'spec': CHLA},
	'few_years_chla': {'kind': 'few_years', 'region': COAST, 'step': 'annual', 'part': 0, 'metric': 'mean', 'spec': CHLA},
	'few_years_chla_sample': {'kind': 'few_years', 'region': COAST, 'step': 'annual', 'part': 0, 'metric': 'mean',
	                          'min_years': 20, 'sample': 500, 'spec': CHLA},
	'gaps_chla_annual': {'kind': 'gaps', 'region': COAST, 'step': 'annual', 'metric': 'mean',
	                     'spec': dict(CHLA, period=['2019-01-01', '2024-12-31'], season=None)},
	'gaps_chla_monthly': {'kind': 'gaps', 'region': COAST, 'step': 'monthly', 'metric': 'mean',
	                      'spec': dict(CHLA, period=['2021-01-01', '2022-12-31'], season=None)},
	'trends_chla_gap': {'kind': 'trends', 'region': COAST, 'step': 'annual', 'metric': 'mean', 'stat': 'mean',
	                    'spec': dict(CHLA, period=['2018-01-01', '2024-12-31'], season=None)},
	# the steps that see a part of the region (coverage.seen_in_part), the images of Landsat 7 only in them (quality landsat7
	# 'fill': variable.filled) and the comparison on common pixels (timeseries.common_reference)
	'region_stats_lst_winter': {'kind': 'region_stats', 'region': EL_EJIDO, 'spec': {
		'ref': 15, 'period': ['2020-01-01', '2020-02-15'], 'metric': 'mean'}},
	'region_stats_lst_night_where': {'kind': 'region_stats', 'region': TWO, 'spec': {
		'ref': 191, 'period': ['2020-07-01', '2020-07-31'], 'metric': 'mean', 'where': [ABOVE_800]}},
	'region_stats_trees': {'kind': 'region_stats', 'region': BAZA, 'spec': {
		'ref': 25, 'period': ['2020-07-01', '2020-07-31'], 'metric': 'mean',
		'where': [{'landcover': 'CORINE', 'year': 2018, 'classes': [312]}]}},
	'seen_in_part': {'kind': 'seen_in_part', 'region': BAZA, 'metric': 'median', 'spec': LSWI},
	'seen_in_part_kept_common': {'kind': 'seen_in_part', 'region': BAZA, 'metric': 'median', 'spec': LSWI, 'common': True,
	                             'min_coverage': 0},
	'seen_in_part_filled': {'kind': 'seen_in_part', 'region': BAZA, 'metric': 'median',
	                        'spec': dict(LSWI, quality={'landsat7': 'fill'})},
	# the summer of 2011 of the greenhouses of El Ejido has images only on 19 and 28 June (coverage.days_in_part)
	'seen_in_part_days': {'kind': 'seen_in_part', 'region': EL_EJIDO, 'metric': 'mean', 'spec': ALBEDO},
	'seen_in_part_days_filled': {'kind': 'seen_in_part', 'region': EL_EJIDO, 'metric': 'mean', 'spec': dict(ALBEDO, quality={'landsat7': 'fill'})},
	# the period cuts its first summer, which has few days to look at; and where keeps the season of the variable
	'gaps_days_cut': {'kind': 'gaps', 'region': EL_EJIDO, 'step': 'annual', 'metric': 'mean', 'spec': dict(ALBEDO, period=['2005-08-01', '2015-12-31'])},
	'seen_in_part_days_where': {'kind': 'seen_in_part', 'region': EL_EJIDO, 'metric': 'mean', 'spec': dict(
		ALBEDO, period=['2005-01-01', '2015-12-31'], where=[{'variable': 'NDVI', 'sensor': 'Landsat', 'ref': 24, 'max': 0.3}])},
	'gaps_days': {'kind': 'gaps', 'region': EL_EJIDO, 'step': 'annual', 'metric': 'mean', 'spec': ALBEDO},
	'compare_days': {'kind': 'compare', 'region': EL_EJIDO, 'step': 'annual', 'metric': 'mean', 'stat': 'mean', 'warned': True,
	                 'other': ['2010-01-01', '2015-12-31'], 'spec': dict(ALBEDO, period=['2004-01-01', '2009-12-31'])},
	'areas_days': {'kind': 'area_steps', 'region': EL_EJIDO, 'breaks': [0.3], 'unit': '', 'step': 'annual', 'metric': 'mean', 'warned': True,
	               'spec': ALBEDO},
	# the summers of the lava of La Palma of 2021, whose dark rock the water filter takes for water: the filter that the warning names
	'seen_in_part_lava': {'kind': 'seen_in_part', 'region': LAVA, 'metric': 'mean', 'spec': LAVA_LST},
	'areas_lava': {'kind': 'area_steps', 'region': LAVA, 'breaks': [45], 'unit': '°C', 'step': 'annual', 'metric': 'mean', 'warned': True,
	               'spec': LAVA_LST},
	'compare_lava': {'kind': 'compare', 'region': LAVA, 'step': 'annual', 'metric': 'mean', 'stat': 'mean', 'warned': True,
	                 'other': ['2023-01-01', '2025-12-31'], 'spec': dict(LAVA_LST, period=['2018-01-01', '2020-12-31'])},
	# the Julys, not the whole years: 2008 and 2012; and a region without data in a step
	'trend_map_july_filled': {'kind': 'trend_image', 'region': BAZA, 'step': 'monthly', 'part': 7, 'metric': 'median',
	                          'spec': dict(LSWI, quality={'landsat7': 'fill'}, season=None)},
	'gaps_landsat': {'kind': 'gaps', 'region': BAZA, 'step': 'annual', 'metric': 'median', 'spec': LSWI},
	'trends_common': {'kind': 'trends', 'region': BAZA, 'step': 'annual', 'metric': 'median', 'stat': 'mean', 'common': True,
	                  'spec': LSWI},
	'compare_common': {'kind': 'compare', 'region': BAZA, 'step': 'annual', 'metric': 'median', 'stat': 'mean', 'common': True,
	                   'other': ['2013-01-01', '2015-12-31'], 'spec': LSWI},
	'burn_severity': {'kind': 'burn', 'region': SIERRA_BERMEJA, 'after': ['2021-09-20', '2021-10-31'],
	                  'spec': {'ref': 102, 'period': ['2021-07-15', '2021-08-31'], 'metric': 'median'}},
	'burn_rbr': {'kind': 'burn_rbr', 'region': SIERRA_BERMEJA, 'after': ['2021-09-20', '2021-10-31'],
	             'spec': {'ref': 103, 'period': ['2021-07-15', '2021-08-31'], 'metric': 'median'}},
	# the RdNBR of Miller & Thode 2007 with its classes: Sentinel-2 (144, B8A and B12) and the daily surface reflectance
	# of MODIS Terra (146, MOD09GA, the default collection) and Aqua (147, MYD09GA, given as collection), 500 m
	'burn_rdnbr': {'kind': 'burn_rdnbr', 'region': SIERRA_BERMEJA, 'after': ['2021-09-20', '2021-10-31'],
	               'sensor': 'Sentinel-2',
	               'spec': {'ref': 144, 'period': ['2021-07-15', '2021-08-31'], 'metric': 'median'}},
	'burn_rdnbr_modis_terra': {'kind': 'burn_rdnbr', 'region': SIERRA_BERMEJA, 'after': ['2021-09-20', '2021-10-31'],
	                           'sensor': 'Modis',
	                           'spec': {'ref': 146, 'period': ['2021-07-15', '2021-08-31'], 'metric': 'median'}},
	'burn_rdnbr_modis_aqua': {'kind': 'burn_rdnbr', 'region': SIERRA_BERMEJA, 'after': ['2021-09-20', '2021-10-31'],
	                          'sensor': 'Modis', 'collection': 'MODIS/061/MYD09GA',
	                          'spec': {'ref': 147, 'period': ['2021-07-15', '2021-08-31'], 'metric': 'median'}},
	# the pixels without data: Landsat 7 alone (the summers of 2011 and 2013 in La Gomera), with the stripes of its broken
	# scan line corrector; of those that a condition keeps, in the second
	'burn_no_data': {'kind': 'burn_rdnbr', 'region': GARAJONAY, 'after': ['2013-06-01', '2013-09-30'], 'sensor': 'Landsat', 'warned': True,
	                 'spec': {'ref': 145, 'period': ['2011-06-01', '2011-09-30'], 'metric': 'median', 'quality': {'landsat7': True}}},
	'burn_no_data_where': {'kind': 'burn_rdnbr', 'region': GARAJONAY, 'after': ['2013-06-01', '2013-09-30'], 'sensor': 'Landsat',
	                       'warned': True,
	                       'spec': {'ref': 145, 'period': ['2011-06-01', '2011-09-30'], 'metric': 'median', 'quality': {'landsat7': True},
	                                'where': [dict(ABOVE_800, min=700)]}},
	# the perimeter of the burned area: the dNBR from its classes (0.1) with the smallest patch of 1 ha, and the RBR
	# from a value given, with 2 ha
	'burn_perimeter': {'kind': 'burn_perimeter', 'region': SIERRA_BERMEJA, 'after': ['2021-09-20', '2021-10-31'],
	                   'index': 'dNBR', 'spec': {'ref': 102, 'period': ['2021-07-15', '2021-08-31'], 'metric': 'median'}},
	'burn_perimeter_rbr': {'kind': 'burn_perimeter', 'region': SIERRA_BERMEJA, 'after': ['2021-09-20', '2021-10-31'],
	                       'index': 'RBR', 'burned_min': 0.1, 'min_ha': 2,
	                       'spec': {'ref': 103, 'period': ['2021-07-15', '2021-08-31'], 'metric': 'median'}},
	# the saturated pixels of Landsat (sensors.saturated) and the faulty scenes of Landsat 5 (FAULTY)
	**{f'series_saturated_{i.lower()}': {'kind': 'series', 'region': {'bbox': [-6.0, 39.80, -5.92, 39.86]}, 'step': 'monthly',
	                                     'metric': 'mean', 'stat': 'mean', 'spec': {
		'ref': catalog.find(i, 'Landsat')['ref'], 'period': ['2002-03-01', '2002-05-31']}} for i in ('NDVI', 'ALBEDO', 'LST')},
	# snow cover frequency: Landsat 8 and 9 in winter (shadow of the relief) and Landsat 5 (TOA bands B2 and B5)
	'series_scf_winter': {'kind': 'series', 'region': LAGUNAS, 'step': 'monthly', 'metric': 'mean', 'stat': 'mean',
	                      'spec': {'ref': 105, 'period': ['2021-11-01', '2022-03-31']}},
	'map_scf_seasons': {'kind': 'percentiles', 'region': LAGUNAS,
	                    'spec': {'ref': 105, 'period': ['2008-10-01', '2011-05-31'], 'metric': 'mean',
	                             'temporal': 'annual', 'interannual': 'mean', 'season': ['10-01', '05-31']}},
	# the snow melt-out day (composite.melt): a series of Sentinel-2 by years (its default season) and the map of the
	# mean day of the years of Landsat, with a season of its own
	'series_smod_s2': {'kind': 'series', 'region': LAGUNAS, 'step': 'annual', 'metric': 'melt', 'stat': 'mean',
	                   'spec': {'ref': 164, 'period': ['2019-01-01', '2021-12-31'], 'metric': 'melt'}},
	'map_smod_landsat': {'kind': 'percentiles', 'region': LAGUNAS,
	                     'spec': {'ref': 161, 'period': ['2015-01-01', '2020-12-31'], 'metric': 'melt',
	                              'season': ['03-01', '08-31']}},
	# the true colour of the images of a variable (rgb_map): the percentiles 2 and 98 of its bands red, green and blue
	'rgb_s2_median': {'kind': 'rgb_percentiles', 'region': GUAJARES,
	                  'spec': {'ref': 27, 'period': ['2021-06-01', '2021-08-31'], 'metric': 'median'}},
	'rgb_landsat_annual': {'kind': 'rgb_percentiles', 'region': GUAJARES,
	                       'spec': {'ref': 24, 'period': ['2019-01-01', '2020-12-31'], 'metric': 'median',
	                                'temporal': 'annual', 'interannual': 'mean', 'quality': {'snow': False}}},
	'rgb_scf_mean': {'kind': 'rgb_percentiles', 'region': LAGUNAS,
	                 'spec': {'ref': 105, 'period': ['2021-11-01', '2022-03-31'], 'metric': 'mean'}},
	'rgb_s2_ndvi_max': {'kind': 'rgb_percentiles', 'region': GUAJARES,  # the colours of the date of the highest NDVI
	                    'spec': {'ref': 27, 'period': ['2021-06-01', '2021-08-31'], 'metric': 'max'}},
	'rgb_cf_modis': {'kind': 'rgb_percentiles', 'region': GUAJARES,
	                 'spec': {'ref': 108, 'period': ['2023-01-01', '2023-01-31'], 'metric': 'mean'}},
	# data of Earth Engine outside the catalog, by their ID (custom: collection= or image=, band=, band_scale=, unit=):
	# the precipitation of TerraClimate (images with dates, a monthly series) and the mean annual temperature of
	# WorldClim 1.4 (a fixed image, stored in tenths of a degree: the statistics of its map)
	'series_custom_terraclimate': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly', 'metric': 'mean',
	                               'stat': 'mean',
	                               'spec': {'custom': {'asset': 'IDAHO_EPSCOR/TERRACLIMATE', 'band': 'pr',
	                                                   'use': 'collection', 'unit': 'mm'},
	                                        'period': ['2020-01-01', '2020-12-31']}},
	'map_custom_worldclim_bio01': {'kind': 'percentiles', 'region': GUAJARES,
	                               'spec': {'custom': {'asset': 'WORLDCLIM/V1/BIO', 'band': 'bio01', 'use': 'image',
	                                                   'scale': 0.1, 'unit': 'degC'}}},
	# the slope of the Copernicus DEM, a collection of tiles given as an image: the mosaic of its tiles, in degrees
	'map_custom_dem_slope': {'kind': 'percentiles', 'region': GUAJARES,
	                         'spec': {'custom': {'asset': 'COPERNICUS/DEM/GLO30', 'band': 'DEM', 'use': 'image',
	                                             'terrain': 'slope'}}},
	# several bands combined on each pixel (band_reducer): the sum of the actual evapotranspiration and the climatic
	# water deficit of TerraClimate (each stored in tenths of mm), a monthly series, and the mean of the maximum
	# temperature of the warmest month and the minimum temperature of the coldest month of WorldClim 1.4
	'series_custom_terraclimate_aet_plus_def': {'kind': 'series', 'region': GUAJARES, 'step': 'monthly',
	                                            'metric': 'mean', 'stat': 'mean',
	                                            'spec': {'custom': {'asset': 'IDAHO_EPSCOR/TERRACLIMATE',
	                                                                'band': ['aet', 'def'], 'reducer': 'sum',
	                                                                'use': 'collection', 'scale': 0.1, 'unit': 'mm'},
	                                                     'period': ['2020-01-01', '2020-12-31']}},
	# a map of classes (categorical): ESA WorldCover (10 m) at its own pixels, as stored, never interpolated
	'map_custom_worldcover_categorical': {'kind': 'percentiles', 'region': GUAJARES,
	                                      'spec': {'custom': {'asset': 'ESA/WorldCover/v200', 'band': 'Map',
	                                                          'use': 'image', 'categorical': True}}},
	'map_custom_worldclim_bio05_bio06_mean': {'kind': 'percentiles', 'region': GUAJARES,
	                                          'spec': {'custom': {'asset': 'WORLDCLIM/V1/BIO',
	                                                              'band': ['bio05', 'bio06'], 'reducer': 'mean',
	                                                              'use': 'image', 'scale': 0.1, 'unit': 'degC'}}},
}


def _spec_args(s):
	"""The arguments of the services for the spec S of a case: a variable of the catalog (ref) or, with custom, data of
	Earth Engine by its ID (collection or image, band, band_reducer, band_scale, band_offset, unit, terrain,
	categorical)."""
	out = {'metric': s.get('metric', 'mean'), 'season': s.get('season'), 'quality': s.get('quality'),
	       'where': s.get('where')}
	c = s.get('custom')
	if c:
		out.update({c['use']: c['asset'], 'band': c['band'], 'band_reducer': c.get('reducer'),
		            'band_scale': c.get('scale'), 'band_offset': c.get('offset'), 'unit': c.get('unit'),
		            'terrain': c.get('terrain'), 'categorical': c.get('categorical')})
	else:
		out['ref'] = s['ref']
	return out


def python(c):
	"""The result of the case C with this package."""
	s, region = c['spec'], c['region']
	start, end = s.get('period') or (None, None)  # none for the fixed layers (WorldClim, elevation)
	# the dates by their names (as the tools that need them take them: keyword-only in the MCP server)
	if c['kind'] == 'series':
		out = services.time_series(region, start=start, end=end, step=c['step'], stat=c['stat'],
		                           **dict(_spec_args(s), metric=c['metric']))
		return {'rows': out['rows'], 'scale': out['scale']}
	if c['kind'] == 'seen_in_part':
		out = services.anomalies(region, start=start, end=end, step='annual', min_coverage=c.get('min_coverage'),
		                         common_pixels=c.get('common', False), **dict(_spec_args(s), metric=c['metric']))
		reference = 'the steps inside the reference', 'the reference has'  # the app writes them in its panel
		return {'rows': out['rows'], 'partial_steps': out.get('partial_steps', []),
		        'warnings': [w for w in out['warnings'] if not w.startswith(reference)]}
	if c['kind'] == 'trends':
		out = services.trend_table(region, start=start, end=end, step=c['step'], stat=c['stat'],
		                           common_pixels=c.get('common', False),
		                           **dict(_spec_args(s), metric=c['metric']))
		return {'rows': out['rows'], 'yearly': out['yearly']}
	if c['kind'] == 'compare':
		out = services.compare_series(region, start=start, end=end, other_start=c['other'][0],
		                              other_end=c['other'][1], step=c['step'], stat=c['stat'],
		                              common_pixels=c.get('common', False),
		                              **dict(_spec_args(s), metric=c['metric']))
		if c.get('warned'):  # those of the steps in part
			return {'profile': out['profile'], 'warnings': [w for w in out['warnings'] if ' steps of ' in w]}
		return {'profile': out['profile']}
	if c['kind'] == 'burn':
		out = services.burn_severity(region, 'Sentinel-2', start=start, end=end, other_start=c['after'][0],
		                             other_end=c['after'][1])
		return {'classes': out['classes']}
	if c['kind'] == 'burn_rbr':
		out = services.burn_severity(region, 'Sentinel-2', start=start, end=end, other_start=c['after'][0],
		                             other_end=c['after'][1], index='RBR')
		return {'stats': out['stats']}
	if c['kind'] == 'region_stats':
		out = services.region_stats(region, start=start, end=end, **_spec_args(s))
		return {'rows': out['rows'], 'warnings': [w for w in out.get('warnings') or [] if 'has data only on' in w]}
	if c['kind'] == 'burn_perimeter':
		import tempfile
		with tempfile.TemporaryDirectory() as folder:
			out = services.burn_severity(region, 'Sentinel-2', start=start, end=end, other_start=c['after'][0],
			                             other_end=c['after'][1], index=c['index'],
			                             perimeter=os.path.join(folder, 'perimeter.gpkg'),
			                             burned_min=c.get('burned_min'), min_ha=c.get('min_ha'))
		return {'perimeter_ha': out['perimeter_ha'], 'perimeter_patches': out['perimeter_patches']}
	if c['kind'] == 'class_areas':  # the area of each class of a categorical layer
		out = services.area_by_class(region, c['variable'], c['sensor'])
		return {'rows': out['rows'], 'scale': out['scale']}
	if c['kind'] == 'area_steps':  # the area of each class of the breaks in each step
		out = services.area_by_class(region, start=start, end=end, breaks=c['breaks'], step=c['step'],
		                             **dict(_spec_args(s), metric=c['metric']))
		of = {k: out[k] for k in ('rows', 'summary', 'scale')}
		return dict(of, warnings=[w for w in out['warnings'] if ' steps of ' in w]) if c.get('warned') else of
	if c['kind'] == 'area_trend':  # the area of each class of a trend, and what chance alone would give
		out = services.area_by_class(region, start=start, end=end, trend=True, step=c['step'], test=c['test'], fdr=c.get('fdr'),
		                             **dict(_spec_args(s), metric=c['metric']))
		return {'rows': out['rows'], 'p_star': (out.get('fdr') or {}).get('p_star'), 'text': out['by_chance']['text']}
	if c['kind'] == 'burn_rdnbr':
		out = services.burn_severity(region, c['sensor'], start=start, end=end, other_start=c['after'][0],
		                             other_end=c['after'][1], index='RdNBR', collection=c.get('collection'),
		                             quality=s.get('quality'), where=s.get('where'))
		of = {k: out[k] for k in ('classes', 'burned_ha', 'stats')}
		return dict(of, warnings=[w for w in out['warnings'] if 'has no data in' in w]) if c.get('warned') else of
	args = _spec_args(s)
	spec = services.make_spec(start=start, end=end, temporal=s.get('temporal', 'period'),
	                          interannual=s.get('interannual', 'mean'), **args)
	regions = areas.region(region)
	geom = regions.geometry()
	native = variables.native_scale(spec)
	if c['kind'] == 'few_years':
		years = trends.years_of(spec, c['step'], c['part'])
		return services._few_years(trends.trend_image(spec, geom, native, c['step'], c['part'], c['metric'], 1), regions, native,
		                           trends.check_min_years(c.get('min_years'), years), years, sample=c.get('sample'))['few_years']
	if c['kind'] == 'gaps':
		with coverage.collect() as notes:
			found = services._gaps(spec, geom, services.timeseries.bins(spec, c['step']), c['metric'])
		return {'steps': sorted(found), 'warnings': list(notes.warnings)}
	if c['kind'] == 'trend_image':
		variables.filled(spec, geom, [(a, b) for p, _, a, b in trends.seasonal_bins(spec, c['step']) if p == c['part']])  # _gaps
		img = trends.trend_image(spec, geom, native, c['step'], c['part'], c['metric'], c.get('min_years'),
		                         c.get('test', 'mk'))
		return img.reduceRegion(ee.Reducer.mean(), geom, native, bestEffort=True).getInfo()
	if c['kind'] == 'changes':
		from monitoreo import breaks
		o = c['options']
		spec = dict(spec, metric=c['metric'])
		col, every = variables.collection(spec, geom, native), variables.unfiltered(spec, geom, native)
		checked = breaks.check(o.get('direction'), o.get('min_magnitude'), o.get('max_segments'), 40,
		                       o.get('recovery_threshold'), o.get('pval_threshold'))
		img = breaks.image([(int(a[:4]), variables.step_image(spec, col, a, b, every)) for a, b in
		                    timeseries.bins(spec, 'annual', geom)], *checked, *breaks.check_filters(
			o.get('sort'), o.get('max_duration'), o.get('change_years')))
		kept, args = img.select('kept').eq(1), dict(crs='EPSG:32630', scale=native, maxPixels=1e9, tileScale=4)
		bands = ee.Image.cat([img.select(b).updateMask(kept) if b in breaks.CHANGE_BANDS else img.select(b)
		                      for b in breaks.BANDS])
		means = bands.reduceRegion(ee.Reducer.mean(), geom, **args).getInfo()
		area = ee.Image.pixelArea().divide(1e4)
		abrupt = img.select('shortest').lte(breaks.ABRUPT_YEARS)
		groups = area.addBands([area.multiply(abrupt), area.multiply(img.select('from_first')), img.select('year'),
		                        img.select('year_latest')]).updateMask(
			kept).reduceRegion(ee.Reducer.sum().repeat(3).group(3, 'year').group(4, 'latest'), geom, **args).getInfo()
		starts = sorted((g['year'], late['latest'], *g['sum']) for late in groups['groups'] for g in late['groups'])
		one = img.select('n_segments').eq(1)
		total = area.updateMask(img.select('kept').mask()).addBands(area.updateMask(one)).rename(['all', 'one']).reduceRegion(
			ee.Reducer.sum(), geom, **args).getInfo()
		return {'bands': means, 'ha': sum(s[2] for s in starts), 'no_vertex_ha': total['one'] or 0,
		        'modelled_ha': total['all'], 'from_first_ha': sum(s[4] for s in starts),
		        'starts': [{'years': breaks.years_label(a, b), 'ha': ha, 'abrupt_ha': fast, 'gradual_ha': ha - fast,
		                    'from_first_ha': first} for a, b, ha, fast, first in starts]}
	if c['kind'] == 'rgb_percentiles':
		img = variables.image(spec, geom, native, rgb=True).clipToCollection(regions)
		return img.reduceRegion(ee.Reducer.percentile(list(maps.RGB_STRETCH), ['lo', 'hi']), geom, native,
		                        bestEffort=True, maxPixels=int(1e6), tileScale=4).getInfo()  # as maps.rgb_vis
	if c.get('difference'):
		img = services._comparison(region, None, None, start, end, c['difference'][0], c['difference'][1],
		                           args['metric'], s.get('temporal', 'period'), s.get('interannual', 'mean'),
		                           args['season'], args['quality'], None,
		                           {'ref': s['ref'], 'where': s.get('where')},
		                           z=bool(c.get('z')))[2].select('z' if c.get('z') else 'difference')
	else:
		img = variables.image(spec, geom, native).clipToCollection(regions)
	return img.rename('value').reduceRegion(ee.Reducer.percentile(list(maps.STRETCH), ['lo', 'hi']), geom, native,
	                                        bestEffort=True, maxPixels=int(1e6), tileScale=4).getInfo()  # as maps


def same(py, js, where='result'):
	"""Assert that the values of JS (the app) are those of PY (the package)."""
	if isinstance(js, dict):
		assert isinstance(py, dict), where
		for k, v in js.items():
			assert k in py, f'{where}: {k} only in the app'
			same(py[k], v, f'{where}.{k}')
	elif isinstance(js, list):
		assert isinstance(py, list) and len(py) == len(js), f'{where}: {len(py)} rows in Python, {len(js)} in the app'
		for i, (a, b) in enumerate(zip(py, js)):
			same(a, b, f'{where}[{i}]')
	elif isinstance(js, (int, float)) and not isinstance(js, bool) and py is not None:
		assert math.isclose(py, js, rel_tol=1e-6, abs_tol=1e-9), f'{where}: {py} in Python, {js} in the app'
	else:
		assert py == js, f'{where}: {py!r} in Python, {js!r} in the app'


@pytest.fixture(scope='module')
def app():
	"""The results of all the cases with the app (gee/parity.js)."""
	import google.auth.transport.requests

	project = services.init()
	credentials = ee.data.get_persistent_credentials()
	credentials.refresh(google.auth.transport.requests.Request())
	env = dict(os.environ, EE_ACCESS_TOKEN=credentials.token, EE_PROJECT=project)
	run = subprocess.run(['node', 'parity.js'], input=json.dumps(CASES), capture_output=True, text=True, cwd=GEE,
	                     env=env, timeout=1800)
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout)


@pytest.mark.parametrize('name', sorted(CASES))
def test_same_as_python(app, name):
	js = app[name]
	assert 'error' not in js, js.get('error')
	same(python(CASES[name]), js, name)
