"""The key above of a collection given by its ID: each image 1 at or above a number, 0 below (monitoreo.variable)."""

import json

import pytest

from monitoreo import recipe, variable

RAIN = {'name': 'wet', 'collection': 'ECMWF/ERA5_LAND/DAILY_AGGR', 'band': 'total_precipitation_sum',
        'scale': 1000, 'unit': 'mm', 'above': 1, 'metric': 'sum', 'temporal': 'annual',
        'period': ['2020-01-01', '2020-12-31'], 'season': ['01-01', '01-31']}


def test_above_is_a_key_of_a_collection_and_says_what_it_is():
	spec, = variable.specs(dict(RAIN))
	assert spec['above'] == 1
	d = variable.describe(spec)
	assert d['above'] == 1 and d['udunits'] == '1'
	assert d['indicator'].startswith('each image 1 where its value is 1 mm or more, 0 below')
	assert 'above' not in recipe.KEYS  # a key of each variable, not of the whole recipe


@pytest.mark.parametrize('change, error', [
	({'above': 'one'}, 'give a number'),
	({'above': True}, 'give a number'),
	({'above': float('nan')}, 'give a number'),
	({'collection': None, 'image': 'WORLDCLIM/V1/BIO', 'band': 'bio12', 'above': 500}, 'for a collection'),
	({'collection': None, 'index': 'NDVI', 'sensor': 'Sentinel-2', 'band': None, 'scale': None, 'unit': None},
	 'for a collection'),
])
def test_above_is_refused_where_it_does_not_apply(change, error):
	var = {k: v for k, v in {**RAIN, **change}.items() if v is not None}
	with pytest.raises(ValueError, match=error):
		variable.specs(var)


def test_without_above_nothing_changes():
	var = {k: v for k, v in RAIN.items() if k != 'above'}
	spec, = variable.specs(var)
	d = variable.describe(spec)
	assert 'above' not in spec and 'indicator' not in d and d['udunits'] == 'mm'


def test_above_takes_any_number_and_the_same_number_is_the_same_file():
	import numpy as np
	specs = [variable.specs(dict(RAIN, above=a))[0] for a in (1, 1.0, np.int64(1), np.float32(1))]
	assert all(s['above'] == 1.0 and isinstance(s['above'], float) for s in specs)
	assert len({json.dumps(recipe.spec_key(s), sort_keys=True) for s in specs}) == 1  # 1 to 1.0: no new download


def test_the_mcp_server_says_it():
	from monitoreo import mcp_server
	doc = (getattr(mcp_server.download_variables, '__doc__', None) or '')
	assert '"above"' in doc
