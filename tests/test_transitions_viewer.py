"""The changes of a land cover map from a year to another (area_by_class with other_year) in a published report: the
viewer draws them itself (charts.js in Node), by region and in the language of the report, a bar per broad land cover
of the first year split by the one it has in the other year, instead of the Sankey diagram of Python of the first
region. Without Earth Engine: a CSV as the tool writes it."""

import json
import shutil
import subprocess
import warnings

import pytest

from monitoreo import classes, publish, timeseries

from test_doy_profile_viewer import CHARTS_JS, VIEWER

ARGS = {'region': {'wdpa_id': 389011}, 'landcover': 'CORINE', 'year': 2006, 'other_year': 2018}
# the viewer in Spanish (MO.es and MO.L of common.js) when the input says so
VIEWER_LANG = VIEWER.replace('global.MO = {el: el,',
                             'global.MO = {el: el, es: input.es, L: input.es ? function (en, es) { return es; } : null,')


def _rows():
	pair = lambda region, a, la, fa, b, lb, fb, ha: {  # noqa: E731
		'region': region, 'map': 'CORINE Land Cover', 'year': 2006, 'other_year': 2018, 'from_class': a,
		'from_label': la, 'from_landcover': fa, 'to_class': b, 'to_label': lb, 'to_landcover': fb, 'ha': ha}
	rows = [pair('park', 311, '311 Broad-leaved forest', 'trees', 311, '311 Broad-leaved forest', 'trees', 60),
	        pair('park', 312, '312 Coniferous forest', 'trees', 333, '333 Sparsely vegetated areas', 'bare', 15),
	        pair('park', 311, '311 Broad-leaved forest', 'trees', 333, '333 Sparsely vegetated areas', 'bare', 5),
	        pair('park', 321, '321 Natural grasslands', 'grassland', 321, '321 Natural grasslands', 'grassland', 20),
	        pair('park', 321, '321 Natural grasslands', 'grassland', 324, '324 Transitional woodland-shrub', 'trees', 0),
	        pair('lake', 512, '512 Water bodies', 'water', 512, '512 Water bodies', 'water', 8)]
	for r in rows:
		total = sum(q['ha'] for q in rows if q['region'] == r['region'])
		r['percent'] = 100 * r['ha'] / total
	return rows


def _report(tmp_path, lang='en'):
	path = timeseries.write_csv(_rows(), str(tmp_path / 'changes.csv'), {'scale_m': 100},
	                            classes.COLUMNS['transitions'])
	png = tmp_path / 'sankey.png'
	pytest.importorskip('PIL.Image').new('RGB', (40, 20), 'white').save(png)
	result = {'mode': 'transitions', 'csv': path, 'chart': str(png), 'scale': 100.0, 'unit': '',
	          'title': 'Changes of the classes of CORINE Land Cover from 2006 to 2018',
	          'classes': publish.transition_classes()}
	spec = {'lang': lang, 'title': 'Changes', 'summary': 'Forest to bare ground', 'region': {'name': 'Sierra Nevada'},
	        'results': [{'tool': 'area_by_class', 'args': ARGS, 'result': result}]}
	folder = tmp_path / f'changes-{lang}'
	folder.mkdir()
	with warnings.catch_warnings():
		warnings.simplefilter('error', publish.EnglishTextWarning)  # no image with English texts: the viewer draws it
		rep = publish.build(spec, 'changes', str(tmp_path), [], None, str(folder))
	return rep, publish.check_report(rep, str(folder)), folder


@pytest.mark.parametrize('lang', ['en', 'es'])
def test_the_changes_have_their_land_covers_in_the_language_of_the_report(tmp_path, lang):
	rep, problems, _ = _report(tmp_path, lang)
	assert problems == []
	(r,) = rep['results']
	assert r['chart'] == 'transitions' and r['years'] == [2006, 2018]
	names = {c['class']: c['label'] for c in r['classes']}
	assert names['trees'] == ('Trees' if lang == 'en' else 'Árboles')
	assert {c['class']: c['colour'] for c in r['classes']}['trees'] == classes.LANDCOVER_COLOURS['trees']
	assert r['png'] is None  # the chart of the viewer, not the Sankey diagram of Python (in English, of one region)


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
@pytest.mark.parametrize('lang', ['en', 'es'])
def test_the_viewer_draws_the_changes_of_each_region(tmp_path, lang):
	rep, _, folder = _report(tmp_path, lang)
	result = rep['results'][0]
	with open(folder / result['csv'], encoding='utf-8') as f:
		csv = f.read()
	run = subprocess.run(['node', '-e', VIEWER_LANG, CHARTS_JS], capture_output=True, text=True, timeout=60,
	                     input=json.dumps({'result': result, 'csv': csv, 'regions': ['lake'], 'es': lang == 'es'}))
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['options'] == ['park', 'lake']  # a region at a time, not the first one only
	park, lake = out['specs']
	trees, bare = ('Trees', 'Bare ground') if lang == 'en' else ('Árboles', 'Suelo desnudo')
	got = {(d['from'], d['to']): d for d in park['data']['values']}
	assert got[(trees, trees)]['ha'] == 60 and got[(trees, bare)]['ha'] == 20  # the pairs of classes summed
	assert got[(trees, bare)]['percent'] == pytest.approx(20) and len(got) == 3  # without the pairs without area
	assert {d['from'] for d in lake['data']['values']} == {'Water' if lang == 'en' else 'Agua'}
	enc = park['encoding']
	assert enc['y']['title'] == ('Land cover in 2006' if lang == 'en' else 'Cubierta del suelo en 2006')
	assert enc['color']['legend']['title'].endswith('2018')
	colours = dict(zip(enc['color']['scale']['domain'], enc['color']['scale']['range']))
	assert colours[trees] == '#' + classes.LANDCOVER_COLOURS['trees']
	assert park['params'][0]['bind'] == 'legend'  # a click on the legend keeps a land cover
	assert [t['field'] for t in enc['tooltip']] == ['from', 'to', 'kind', 'ha', 'percent']
