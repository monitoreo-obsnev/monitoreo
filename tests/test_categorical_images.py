"""An image of class codes given by its ID (categorical: true, e.g. ESA WorldCover): never interpolated nor averaged,
the majority class on bigger pixels, its statistic over a region the mode, in the spec, the services, the command line,
the MCP server, the R package and the Earth Engine app, without Earth Engine (the services refuse before it, or are
faked). tests/test_gee.py compares its map with the Earth Engine app (map_custom_worldcover_categorical)."""

import json
import os

import pytest

from monitoreo import recipe, services
from monitoreo import variable as variables

WORLDCOVER = {'image': 'ESA/WorldCover/v200', 'band': 'Map'}
REGION = {'bbox': [-3.62, 36.86, -3.50, 36.93]}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def no_ee(monkeypatch):
	"""The bands of the data are not read in Earth Engine."""
	monkeypatch.setattr(variables, 'check_bands', lambda spec, asset: None)


def test_the_spec_of_a_map_of_classes():
	[s] = variables.specs(dict(WORLDCOVER, categorical='true'))
	assert s['categorical'] is True and 'unit' not in s and variables.has_classes(s)
	assert not variables.is_categorical(s)  # not a layer of the catalog: no table of its classes
	d = variables.describe(s)
	assert d['categorical'] is True and d['classes'] == variables.CATEGORICAL_TEXT
	for off in (False, 'false', None, ''):  # off: left out, so that the records of the files before it stay the same
		[s] = variables.specs(dict(WORLDCOVER, categorical=off))
		assert 'categorical' not in s and not variables.has_classes(s)
	for ok in ({'resample': 'nearest'}, {'aggregate': 'mode'}, {'aggregate': 'none'}):
		variables.specs(dict(WORLDCOVER, categorical=True, **ok))


@pytest.mark.parametrize('extra, words', [
	({'resample': 'bilinear'}, 'class codes are never interpolated'),
	({'aggregate': 'mean'}, 'class codes are never averaged'),
	({'scale': 0.1}, 'scale: not for class codes'),
	({'unit': 'm'}, 'unit: not for class codes'),
	({'terrain': 'slope'}, 'terrain: not for class codes'),
	({'band': ['Map', 'Other'], 'band_reducer': 'sum'}, 'several bands, band_reducer: not for class codes'),
	({'categorical': 'maybe'}, 'categorical: give true or false'),
])
def test_what_a_map_of_classes_does_not_take(extra, words):
	with pytest.raises(ValueError, match=words):
		variables.specs(dict(WORLDCOVER, **dict({'categorical': True}, **extra)))


def test_only_for_an_image_by_its_id():
	with pytest.raises(ValueError, match='not for a collection of images with dates'):
		variables.specs({'collection': 'IDAHO_EPSCOR/TERRACLIMATE', 'band': 'pr', 'categorical': True,
		                 'metric': 'mean', 'period': ['2020-01-01', '2020-12-31']})
	with pytest.raises(ValueError, match='which knows its categorical layers'):
		variables.specs({'index': 'NDVI', 'sensor': 'Sentinel-2', 'categorical': True, 'metric': 'mean',
		                 'period': ['2020-01-01', '2020-12-31']})
	with pytest.raises(ValueError, match='not for a collection of images with dates'):
		services.make_spec(collection='IDAHO_EPSCOR/TERRACLIMATE', band='pr', categorical=True,
		                   start='2020-01-01', end='2020-12-31')
	with pytest.raises(ValueError, match='categorical: only for the data of Earth Engine given by their ID'):
		services.make_spec('NDVI', 'Sentinel-2', '2020-01-01', '2020-12-31', categorical=True)
	assert services.make_spec(**WORLDCOVER, categorical=True)['categorical'] is True
	assert 'categorical' not in services.make_spec(**WORLDCOVER, categorical=False)


def test_a_recipe_takes_it_for_each_variable_only():
	assert 'categorical' in variables.KEYS and 'categorical' not in recipe.KEYS  # not a default of every variable
	assert 'categorical: true' in recipe.__doc__


def test_its_statistic_over_a_region_is_the_majority_class():
	with pytest.raises(ValueError, match=r'has class codes \(categorical\): its statistic over a region is the '
	                                     r'majority class \(mode\) or count, not mean'):
		services.region_stats(REGION, **WORLDCOVER, categorical=True, stats=['mode', 'mean'])


def test_no_profile_along_a_line():
	with pytest.raises(ValueError, match=r'has class codes \(categorical\): no profile along a line'):
		services.transect([[-3.6, 36.9], [-3.5, 36.9]], **WORLDCOVER, categorical=True)


def test_the_command_line(monkeypatch, tmp_path):
	from monitoreo import cli
	calls = []
	monkeypatch.setattr(services, 'init', lambda *a, **k: None)
	monkeypatch.setattr(services, 'region_stats', lambda region, **kw: calls.append(kw) or {
		'rows': [{'region': 'a', 'mode': 10, 'n_pixels': 3}], 'stats': ['mode'], 'scale': 10, 'unit': None,
		'title': 'ESA/WorldCover/v200 Map'})
	cli.main(['stats', '--image', 'ESA/WorldCover/v200', '--band', 'Map', '--categorical', '--region',
	          json.dumps(REGION)])
	assert calls[-1]['categorical'] is True and calls[-1]['image'] == 'ESA/WorldCover/v200'
	with pytest.raises(SystemExit):
		cli.main(['stats', '--collection', 'IDAHO_EPSCOR/TERRACLIMATE', '--band', 'pr', '--categorical', '--region',
		          json.dumps(REGION), '--start', '2020-01-01', '--end', '2020-12-31'])
	cli.main(['stats', '--image', 'COPERNICUS/DEM/GLO30', '--band', 'DEM', '--region', json.dumps(REGION)])
	assert 'categorical' not in calls[-1]  # not given: not passed


def test_the_mcp_server_and_the_assistant():
	from monitoreo import assistant, mcp_server
	assert mcp_server._source(None, None, image='ESA/WorldCover/v200', band='Map', categorical=True)['categorical']
	assert 'categorical' not in mcp_server._source(None, None, image='ESA/WorldCover/v200', band='Map')
	with pytest.raises(ValueError, match='categorical is for a fixed image of class codes'):
		mcp_server._source(None, None, collection='IDAHO_EPSCOR/TERRACLIMATE', band='pr', categorical=True)
	assert 'categorical: true for an image of class codes' in mcp_server.TERRAIN_DOC
	assert 'categorical' in assistant.SOURCE and 'takes categorical true' in ' '.join(assistant.instructions().split())


def test_the_r_package_and_the_earth_engine_app():
	with open(os.path.join(ROOT, 'r', 'monitoreo', 'R', 'monitoreo.R'), encoding='utf-8') as f:
		r = f.read()
	assert r.count('categorical = NULL') >= 9 and '@param categorical' in r
	assert r.count('terrain = terrain, categorical = categorical') + r.count('terrain = terrain,\n') >= 8
	with open(os.path.join(ROOT, 'gee', 'core.js'), encoding='utf-8') as f:
		js = f.read()
	assert 'categorical: categorical' in js and "img.reduceResolution(ee.Reducer.mode(), false, 65535)" in js
