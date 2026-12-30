"""The images and the valid observations of each step (services.image_count) in a published report: a chart of their
own, images (not a table), and its Vega-Lite spec in the viewer (charts.js in Node): the observations as bars and
the coverage of the region as a line on a right axis, a region at a time. Without Earth Engine: a CSV as the tool
writes it."""

import json
import shutil
import subprocess

import pytest

from monitoreo import publish, services, timeseries

from test_doy_profile_viewer import CHARTS_JS, VIEWER

ARGS = {'region': {'wdpa_id': 389011}, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': '1990-01-01',
        'end': '1992-12-31', 'step': 'annual'}


def _rows():
	rows = []
	for region, cover in (('park', (0.9, 0.0, 0.6)), ('buffer', (1.0, 0.5, 0.25))):
		for year, c in zip((1990, 1991, 1992), cover):
			rows.append({'region': region, 'date': f'{year}-01-01', 'n_images': 12 if c else 0,
			             'observations': round(8 * c, 3) if c else None, 'coverage': c, 'n_pixels': int(1000 * c)})
	return rows


def _report(tmp_path):
	path = timeseries.write_csv(_rows(), str(tmp_path / 'image_count.csv'),
	                            {'variable': 'NDVI', 'sensor': 'Landsat', 'step': 'annual', 'scale_m': 30},
	                            services.IMAGE_COUNT_COLUMNS)
	result = {'csv': path, 'title': 'Images and valid observations of NDVI (Landsat) | annual, 1990-01-01 / 1992-12-31',
	          'scale': 30.0, 'unit': '[count]'}
	spec = {'title': 'Clear images', 'summary': 'Few in 1991', 'region': {'name': 'Sierra Nevada'},
	        'results': [{'tool': 'image_count', 'args': ARGS, 'result': result}]}
	folder = tmp_path / 'images'
	folder.mkdir()
	rep = publish.build(spec, 'images', str(tmp_path), [], None, str(folder))
	return rep, publish.check_report(rep, str(folder)), folder


def test_the_count_of_images_is_a_chart_of_its_own(tmp_path):
	rep, problems, _ = _report(tmp_path)
	assert problems == []
	(r,) = rep['results']
	assert r['chart'] == 'images' and r['step'] == 'annual' and r['kind'] == 'chart'
	assert publish._chart_type('image_count', str(tmp_path / 'image_count.csv')) == 'images'
	assert [a['id'] for a in rep['analyses']] == ['images']


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_viewer_draws_the_observations_and_the_coverage(tmp_path):
	rep, _, folder = _report(tmp_path)
	result = rep['results'][0]
	with open(folder / result['csv'], encoding='utf-8') as f:
		csv = f.read()
	run = subprocess.run(['node', '-e', VIEWER, CHARTS_JS], capture_output=True, text=True, timeout=60,
	                     input=json.dumps({'result': result, 'csv': csv, 'regions': ['park']}))
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['options'] == ['park', 'buffer']  # a region at a time, as the other charts
	first, park = out['specs']
	assert {r['region'] for r in first['data']['values']} == {'park'}
	assert {r['region'] for r in park['data']['values']} == {'park'}
	assert first['resolve'] == {'scale': {'y': 'independent'}}
	bars, line = first['layer']
	assert bars['mark']['type'] == 'bar' and bars['encoding']['y']['field'] == 'observations'
	assert line['mark']['type'] == 'line' and line['encoding']['y']['field'] == 'coverage'
	assert line['encoding']['y']['scale'] == {'domain': [0, 1]} and line['encoding']['y']['axis']['orient'] == 'right'
	assert first['encoding']['x']['scale']['domain'] == ['1990', '1991', '1992']  # the year of each annual step
	values = {r['step']: r for r in first['data']['values']}
	assert values['1991']['observations'] is None and values['1991']['coverage'] == 0  # an empty place, not a bar
	assert out['heads'] == ['Region', 'Date', 'Images', 'Valid observations per pixel with data', 'Coverage', 'Valid pixels']
