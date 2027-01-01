"""Land cover masks (a condition of where that leaves out some land covers, or keeps only some, after a land cover map of a year), without
Earth Engine: the table of correspondences of the maps, the conditions, their text in the READMEs and reports, their
references, the tools that list the maps and the same answers in the Earth Engine app (gee/core.js)."""

import contextlib
import datetime as dt
import inspect
import io
import json
import os
import shutil
import subprocess

import pytest

from monitoreo import catalog, cli, landcover, references, report, services, variable

GEE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gee')
NO_WATER = {'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}
ONLY_TREES = {'landcover': 'CORINE', 'year': 2018, 'classes': ['trees']}
ABOVE = {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 1500}


def spec(*where):
	return services.make_spec('NDVI', 'Sentinel-2', '2020-01-01', '2021-12-31', where=list(where))


# The table of correspondences -------------------------------------------------------------------------------------

def test_every_class_of_every_map_is_a_broad_land_cover():
	keys = {c['key'] for c in landcover.classes()}
	assert keys == {'water', 'trees', 'grassland', 'wetland', 'cropland', 'shrubland', 'built', 'bare', 'snow'}
	for c in landcover.classes():
		assert c['en'] and c['es'] and c['help'] and c['help_es'], c['key']
	for m in landcover.maps():
		assert set(m['classes']) == set(m['names']), m['key']  # every class of the map has its name and land cover
		assert set(m['classes'].values()) <= keys, m['key']
		assert set(m['classes'].values()) == keys, m['key']  # every broad land cover is in every map
		assert all(code.isdigit() for code in m['classes']), m['key']
		assert m['band'] and float(m['m']) > 0 and m['coverage'] and m['how'], m['key']
		assert m.get('years') or m.get('first_year'), m['key']


def test_the_classes_of_each_map():
	corine = landcover.find('CORINE')
	assert len(corine['classes']) == 44
	assert {c for c, k in corine['classes'].items() if k == 'water'} == {'511', '512', '521', '522', '523'}
	assert {c for c, k in corine['classes'].items() if k == 'built'} == {
		'111', '112', '121', '122', '123', '124', '131', '132', '133', '141', '142'}  # the artificial surfaces
	assert landcover.codes(corine, ['wetland']) == [411, 412, 421, 422, 423]
	dw = landcover.find('Dynamic World')
	assert dw['classes'] == {'0': 'water', '1': 'trees', '2': 'grassland', '3': 'wetland', '4': 'cropland',
	                         '5': 'shrubland', '6': 'built', '7': 'bare', '8': 'snow'}
	wc = landcover.find('worldcover')
	assert landcover.codes(wc, ['water', 'built']) == [50, 80]
	assert landcover.codes(wc, ['wetland']) == [90, 95]  # herbaceous wetland and mangroves (Venter et al. 2022)
	assert landcover.codes(wc, ['bare']) == [60, 100]  # bare / sparse vegetation and moss and lichen
	assert corine['classes']['324'] == 'trees' and corine['classes']['244'] == 'cropland'  # as MAES
	modis = landcover.find('MODIS')
	assert len(modis['classes']) == 17 and landcover.codes(modis, ['trees']) == [1, 2, 3, 4, 5, 8]


def test_the_datasets_of_the_maps_are_cited():
	known, bib = catalog.load()['datasets'], references.bibliography()
	for m in landcover.maps():
		for d in landcover.all_datasets(m):
			assert known.get(d, {}).get('references'), d
			assert all(r in bib and (bib[r].get('doi') or bib[r].get('url')) for r in known[d]['references']), d
		assert all(r in bib for r in m['crosswalk_references']), m['key']
		assert m['crosswalk'], m['key']
	assert len(landcover.all_datasets(landcover.find('CORINE'))) == 5  # an image (and a DOI) per year
	assert bib['venter2022']['doi'] == '10.3390/rs14164101'
	assert landcover.find('WorldCover')['crosswalk_references'] == ['venter2022']
	assert landcover.find('CORINE')['crosswalk_references'] == ['bise2023']


def test_years():
	today = dt.date(2026, 11, 13)
	dw = landcover.find('DynamicWorld')
	assert landcover.years(dw, today)[0] == 2016 and landcover.years(dw, today)[-1] == 2026
	assert landcover.years(landcover.find('MODIS')) == list(range(2001, 2026))
	assert landcover.default_year(dw, today) == 2025  # the last whole year
	assert landcover.years(landcover.find('WorldCover')) == [2020, 2021]
	assert landcover.default_year(landcover.find('CORINE')) == 2018


# The conditions ---------------------------------------------------------------------------------------------------

def test_a_condition_checked():
	m, year, exclude = landcover.check(NO_WATER)
	assert (m['key'], year, exclude) == ('CORINE', 2018, ['water', 'built'])
	m, year, exclude = landcover.check({'landcover': 'worldcover', 'exclude': 'WATER'})  # its last year, one land cover
	assert (m['key'], year, exclude) == ('WorldCover', 2021, ['water'])
	assert not landcover.keeps(NO_WATER) and landcover.keeps(ONLY_TREES)
	m, year, kept = landcover.check(ONLY_TREES)
	assert (m['key'], year, kept) == ('CORINE', 2018, ['trees'])
	assert landcover.check(dict(ONLY_TREES, classes='Trees'))[2] == ['trees']  # one land cover, in any case
	assert landcover.check(dict(ONLY_TREES, exclude=[]))[2] == ['trees']  # an empty exclude is none
	assert landcover.check(dict(NO_WATER, exclude={'water'}))[2] == ['water']  # a set too


def test_a_land_cover_that_the_map_does_not_have(monkeypatch):
	"""Keeping only a land cover without classes in the map would leave no pixel: an error, not an empty result. With
	another one that the map has, it is kept; to leave it out is harmless."""
	m = dict(landcover.find('CORINE'), classes={'311': 'trees', '511': 'water'})
	monkeypatch.setattr(landcover, 'find', lambda key: m)
	with pytest.raises(ValueError, match='CORINE Land Cover has no class of snow: no pixel would be kept'):
		landcover.check(dict(ONLY_TREES, classes=['snow']))
	assert landcover.check(dict(ONLY_TREES, classes=['snow', 'trees']))[2] == ['snow', 'trees']
	assert landcover.check(dict(NO_WATER, exclude=['snow']))[2] == ['snow']


class _Image:
	"""An ee.Image that is the share of a pixel covered by the land covers of a condition: only what landcover.keep does."""

	def __init__(self, value):
		self.value = value

	def remap(self, codes, ones, default):
		self.codes = codes
		return self

	def reduceResolution(self, *args):
		return _Image(self.value)

	def updateMask(self, other):
		return self

	mask = updateMask = lambda self, *args: self

	def gte(self, x):
		return _Image(self.value >= x)

	def lt(self, x):
		return _Image(self.value < x)

	def And(self, other):
		return _Image(bool(self.value) and bool(other.value))


@pytest.mark.parametrize('share, kept, left', [(0.49, False, True), (0.5, True, False), (0.51, True, False),
                                               (0.0, False, True), (1.0, True, False)])
def test_half_of_the_pixel_or_more(monkeypatch, share, kept, left):
	"""classes keeps a pixel that its land covers cover in half or more; exclude leaves out the same pixels: one is the
	other the other way round, also at exactly half."""
	import ee
	monkeypatch.setattr(ee, 'Image', _Image)
	monkeypatch.setattr(ee, 'Reducer', type('R', (), {'mean': staticmethod(lambda: 'mean')}))
	monkeypatch.setattr(landcover, 'source', lambda m, year, region: _Image(share))
	assert landcover.keep(ONLY_TREES, None, 1000).value is kept
	assert landcover.keep({'landcover': 'CORINE', 'year': 2018, 'exclude': ['trees']}, None, 1000).value is left


def test_the_classes_of_the_map_by_their_codes(monkeypatch):
	"""classes and exclude take the codes of the map, alone or with broad land covers: the conifers of CORINE without the
	transitional woodland-shrub (324) of its trees."""
	check = lambda **k: landcover.check(dict({'landcover': 'CORINE', 'year': 2000}, **k))[2]
	assert check(classes=[312]) == check(classes=['312']) == check(classes=[312.0]) == check(classes=312) == [312]
	assert check(classes=[312, ' 312', 313]) == [312, 313]  # each once
	assert check(classes=[324, 'Trees', 322]) == ['trees', 322]  # 324 is of the trees already
	assert check(exclude=[324, 'water']) == [324, 'water']
	corine = landcover.find('CORINE')
	assert landcover.codes(corine, [312]) == [312] and landcover.codes(corine, [324, 'wetland']) == [324, 411, 412, 421, 422, 423]
	zero = {'landcover': 'DynamicWorld', 'year': 2020, 'classes': 0}  # its water: a class, not an empty option
	assert landcover.check(zero)[2] == [0] and landcover.keeps(zero)
	seen = []
	import ee

	class Remapped(_Image):
		def remap(self, codes, ones, default):
			seen.append(codes)
			return self
	monkeypatch.setattr(ee, 'Image', _Image)
	monkeypatch.setattr(landcover, 'source', lambda m, year, region: Remapped(1))
	assert landcover.keep({'landcover': 'CORINE', 'classes': [312]}, None, 30).value and seen == [[312]]


def test_the_classes_in_the_texts():
	conifers, no324 = dict(ONLY_TREES, classes=[312]), dict(ONLY_TREES, classes=None, exclude=[324, 'water'])
	assert landcover.text(conifers) == 'the land cover is 312 Coniferous forest (CORINE Land Cover 2018)'
	assert landcover.short(conifers) == 'only 312 Coniferous forest, CORINE 2018'
	assert landcover.short(no324, 'es') == 'sin 324 Transitional woodland-shrub ni agua, CORINE 2018'
	args = {'region': {'bbox': [-3.6, 36.8, -3.5, 36.9]}, 'variable': 'NDVI', 'sensor': 'Sentinel-2',
	        'start': '2020-01-01', 'end': '2020-12-31'}
	facts = lambda c: dict(report.item_facts('map_layer', dict(args, where=[ABOVE, c])))
	assert facts(ONLY_TREES)['Classes of the land cover map'] == (
		'kept, of CORINE Land Cover 2018: 311 Broad-leaved forest; 312 Coniferous forest; 313 Mixed forest; '
		'324 Transitional woodland-shrub')  # what its trees are
	assert facts(conifers)['Classes of the land cover map'] == 'kept, of CORINE Land Cover 2018: 312 Coniferous forest'
	assert facts(no324)['Classes of the land cover map'].startswith('left out, of CORINE Land Cover 2018: 324 ')
	assert 'Classes of the land cover map' not in dict(report.item_facts('map_layer', dict(args, where=[ABOVE])))
	from monitoreo import readme, report_es
	assert '324 Transitional woodland-shrub' in ' '.join(readme.text('map_layer', dict(args, where=[ONLY_TREES]), {}).split())
	two = dict(ONLY_TREES, classes=[312, 'shrubland', 313, 121])
	assert report_es.fact('Pixels of the region', 'only where ' + landcover.text(two))[1] == (
		'solo donde la cubierta del suelo es 312 Bosques de coníferas, matorral, 313 Bosque mixto o 121 Zonas industriales '
		'y comerciales (CORINE Land Cover 2018)')


@pytest.mark.parametrize('condition, message', [
	({'landcover': 'SIOSE', 'exclude': ['water']}, 'unknown land cover map'),
	({'landcover': 'CORINE', 'year': 2019, 'exclude': ['water']}, 'has no map of 2019'),
	({'landcover': 'CORINE', 'year': 'last', 'exclude': ['water']}, 'is a number'),
	({'landcover': 'CORINE', 'year': 2018}, r'needs classes \(the land covers to keep\) or exclude \(those to leave out\), of'),
	({'landcover': 'CORINE', 'year': 2018, 'classes': []}, 'needs classes'),
	({'landcover': 'CORINE', 'year': 2018, 'classes': ['trees'], 'exclude': ['water']}, 'exclude .*, not both, of water'),
	({'landcover': 'CORINE', 'year': 2018, 'classes': ['forest']}, "unknown land cover 'forest'"),
	({'landcover': 'CORINE', 'year': 2018, 'classes': [312, 325]}, 'CORINE Land Cover has no class 325: its classes are 111, 112'),
	({'landcover': 'CORINE', 'year': 2018, 'classes': [31]}, 'has no class 31'),
	({'landcover': 'WorldCover', 'year': 2021, 'classes': [312]}, 'ESA WorldCover has no class 312'),
	({'landcover': 'CORINE', 'year': 2018, 'classes': [True]}, 'unknown land cover True: .*, or the codes of the classes of CORINE'),
	({'landcover': 'CORINE', 'year': 2018, 'classes': [31.5]}, 'unknown land cover 31.5'),
	({'landcover': 'CORINE', 'year': 2018, 'exclude': ['urban']}, "unknown land cover 'urban'"),
	({'landcover': 'CORINE', 'year': 2018, 'exclude': ['water'], 'min': 1}, 'unknown keys min'),
])
def test_wrong_conditions(condition, message):
	with pytest.raises(ValueError, match=message):
		landcover.check(condition)
	with pytest.raises(ValueError, match=message):  # also before Earth Engine, in every tool (services.make_spec)
		spec(condition)


def test_with_the_conditions_on_variables():
	s = spec(ABOVE, NO_WATER)
	assert [cs['index'] for cs, _, _ in variable.where_specs(s)] == ['ELEVATION']  # the variables only
	assert variable.landcover_conditions(s) == [NO_WATER]
	# a fixed layer (no period) can be masked too, and so can the data of Earth Engine by their ID
	assert variable.landcover_conditions(services.make_spec('ELEVATION', 'Copernicus', where=[NO_WATER]))
	assert variable.landcover_conditions(services.make_spec(image='USGS/SRTMGL1_003', band='elevation',
	                                                        where=NO_WATER))


def test_the_same_pixels_in_every_period():
	"""The map of a year has no period: the other period of a comparison and the steps of a series keep it."""
	pinned = variable.pin_where([ABOVE, NO_WATER, dict(ABOVE, variable='NDVI', sensor='Modis')], '2020-01-01',
	                            '2020-12-31')
	assert pinned[1] == NO_WATER and 'period' not in pinned[1]
	assert pinned[2]['period'] == ['2020-01-01', '2020-12-31']
	assert services.same_area({'where': [NO_WATER]}, '2020-01-01', '2020-12-31')['where'] == [NO_WATER]


def test_text_and_facts():
	assert landcover.text(NO_WATER) == 'the land cover is not water or built-up (CORINE Land Cover 2018)'
	assert landcover.text(NO_WATER, 'es') == 'el uso del suelo no es agua ni urbano y artificial (CORINE Land Cover 2018)'
	two = dict(ONLY_TREES, classes=['trees', 'shrubland'])
	assert landcover.text(ONLY_TREES) == 'the land cover is trees (CORINE Land Cover 2018)'
	assert landcover.text(two) == 'the land cover is trees or shrubland (CORINE Land Cover 2018)'
	assert landcover.text(two, 'es') == 'el uso del suelo es árboles o matorral (CORINE Land Cover 2018)'
	assert landcover.short(ONLY_TREES) == 'only trees, CORINE 2018'
	assert landcover.short(two, 'es') == 'solo árboles o matorral, CORINE 2018'
	many = [c['key'] for c in landcover.classes() if c['key'] != 'water']  # more kept than left out: still those kept
	assert landcover.short(dict(ONLY_TREES, classes=many)).startswith('only trees, grassland')
	text = report.where_text([ABOVE, NO_WATER])
	assert text.startswith('ELEVATION (Copernicus) ≥ 1,500 m') and text.endswith('; the land cover is not water or '
	                                                                             'built-up (CORINE Land Cover 2018)')
	facts = dict(report.item_facts('map_layer', {'region': {'bbox': [-3.6, 36.8, -3.5, 36.9]}, 'variable': 'NDVI',
	                                             'sensor': 'Sentinel-2', 'start': '2020-01-01', 'end': '2020-12-31',
	                                             'where': [NO_WATER]}))
	assert facts['Pixels of the region'] == 'only where the land cover is not water or built-up (CORINE Land Cover 2018)'


def test_references_of_the_land_cover_map():
	def ids(where):
		return [r['id'] for r in references.cite('map_layer', {'variable': 'NDVI', 'sensor': 'Sentinel-2',
		                                                        'start': '2020-01-01', 'end': '2020-12-31',
		                                                        'where': where})['references']]
	corine = ids([NO_WATER])
	assert 'clc2018' in corine and 'bise2023' in corine and 'clc2012' not in corine  # the map of the year only
	wc2020 = ids([{'landcover': 'WorldCover', 'year': 2020, 'exclude': ['water']}])
	assert 'zanaga2021' in wc2020 and 'venter2022' in wc2020
	assert 'zanaga2022' not in wc2020  # the map of 2021 (v200) is not that of 2020 (v100)
	assert 'brown2022' in ids([{'landcover': 'DynamicWorld', 'year': 2020, 'exclude': ['built']}])
	assert 'friedl2022' in ids([{'landcover': 'MODIS', 'year': 2020, 'exclude': ['built']}])
	credits = references.cite('map_layer', {'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2020-01-01',
	                                        'end': '2020-12-31', 'where': [NO_WATER]})['credits']
	assert catalog.load()['datasets']['COPERNICUS/CORINE/V20/100m/2018']['credit'] in credits
	assert 'Copernicus Land Monitoring Service' in ' '.join(credits)


# The tools ------------------------------------------------------------------------------------------------------

def test_landcover_maps():
	d = services.landcover_maps()
	assert [m['key'] for m in d['maps']] == ['WorldCover', 'DynamicWorld', 'CORINE', 'MODIS']
	corine = d['maps'][2]
	assert corine['years'] == [1990, 2000, 2006, 2012, 2018] and corine['default_year'] == 2018
	assert corine['classes']['water'][0] == '511 Water courses'
	assert d['maps'][1]['years'].startswith('2016-')
	assert 'half' in d['rule']
	assert 'NDVI' in d['caution'] and 'lava' in d['caution']  # bare dark surfaces taken for water or trees
	assert services.landcover_maps('es')['caution'].startswith('Los mapas de usos del suelo')
	ids = [r['id'] for r in d['references']]
	assert {'venter2022', 'bise2023', 'brown2022', 'friedl2022', 'zanaga2021', 'zanaga2022', 'clc1990'} <= set(ids)
	assert len(ids) == len(set(ids)) and d['credits']
	assert all(m['crosswalk'] for m in d['maps'])
	assert services.landcover_maps('es')['classes'][0]['name'] == 'Agua'


def test_every_tool_explains_it():
	from monitoreo import assistant, mcp_server
	assert 'landcover' in mcp_server.WHERE_DOC and 'landcover_maps' in mcp_server.WHERE_DOC
	assert '"landcover": "CORINE"' in mcp_server.INSTRUCTIONS
	for text in (mcp_server.INSTRUCTIONS, mcp_server.LANDCOVER_DOC, assistant.PROMPT, cli.WHERE_HELP):
		assert '"classes": ["trees"]' in text
	assert '"landcover": "CORINE"' in mcp_server.map_layer.__doc__  # every tool with where (tests/test_where.py)
	assert json.loads(mcp_server.landcover_maps('en'))['maps'][0]['key'] == 'WorldCover'
	assert 'landcover_maps' in assistant.ADVICE and 'landcover_maps' in mcp_server.NO_QUOTA_WARNING
	assert 'landcover' in assistant.PROMPT and 'landcover_maps' in assistant.LABELS
	assert 'landcover' in cli.WHERE_HELP
	assert 'landcover' in inspect.getsource(services.make_spec)


def test_command_line():
	out = io.StringIO()
	with contextlib.redirect_stdout(out):
		cli.main(['landcover'])
	text = out.getvalue()
	assert 'CORINE' in text and 'DynamicWorld' in text and 'built' in text
	out = io.StringIO()
	with contextlib.redirect_stdout(out):
		cli.main(['landcover', '--map', 'corine'])
	assert '511 Water courses' in out.getvalue()
	with pytest.raises(SystemExit, match='unknown land cover map'):
		cli.main(['landcover', '--map', 'SIOSE'])


# The Earth Engine app -------------------------------------------------------------------------------------------

ONLY_BUILT = {'landcover': 'CORINE', 'year': 2018, 'exclude': [c['key'] for c in landcover.classes() if c['key'] != 'built']}


def test_the_titles_name_the_filter():
	"""Two results that differ only in where have different titles, in the services and in the assistant, the reports and
	the READMEs, with the land covers kept when most of them are left out."""
	from monitoreo import publish, report, services
	assert landcover.short(ONLY_BUILT) == 'only built-up, CORINE 2018'
	assert landcover.short({'landcover': 'CORINE', 'year': 2018, 'exclude': ['water', 'built']}) == \
		'without water or built-up, CORINE 2018'
	where = [ONLY_BUILT, {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'min': 540},
	         {'variable': 'ELEVATION', 'sensor': 'Copernicus', 'max': 760}]
	text = 'only built-up, CORINE 2018; ELEVATION 540 to 760 m'
	assert report.short_where(where) == text and report.short_where(None) == ''
	assert report.short_where({'variable': 'NDVI', 'sensor': 'Sentinel-2', 'max': 0.3, 'metric': 'max'}) == 'NDVI (max) ≤ 0.3'
	assert report.short_where([{'variable': 'BIOME', 'sensor': 'RESOLVE', 'exclude': [12]}]) == 'BIOME not 12'
	assert report.short_where([], [80]) == 'without ESA WorldCover 80'
	args = {'variable': 'LST', 'sensor': 'Modis', 'start': '2001-01-01', 'end': '2020-12-31'}
	for tool in ('trend_table', 'trend_map', 'map_layer', 'region_stats', 'time_series', 'compare_series', 'anomalies'):
		given = dict(args, other_start='2021-01-01', other_end='2021-12-31') if tool == 'compare_series' else args
		plain = report.item_title(tool, given, {'title': 'Anomalies'})
		if tool != 'anomalies':  # its title is that of the services, below
			assert report.item_title(tool, dict(given, where=where)) == f'{plain} ({text})'
	assert publish.default_title('trend_table', dict(args, where=where), 'es').endswith(
		'(solo urbano y artificial, CORINE 2018; ELEVATION 540 a 760 m)')
	spec = services.make_spec('LST', 'Modis', '2001-01-01', '2020-12-31', metric='mean', where=where)
	assert services._title(spec, 'annual', 'mean', 'mean') == \
		f'LST Modis ({text}) | 2001-01-01 / 2020-12-31 | annual mean, spatial mean'
	assert services._series_name(spec) == 'LST Modis'  # the name of the variable in the tables, without them


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_same_in_the_app():
	"""gee/core.js with the table of catalog.js gives the same checks, classes, years and texts as this package."""
	conditions = [NO_WATER, ONLY_TREES, {'landcover': 'DynamicWorld', 'year': 2020, 'classes': ['trees', 'shrubland', 'bare']},
	              dict(ONLY_TREES, classes=['Trees', 'trees ', 'Bare']),  # in any case, each once
	              {'landcover': 'MODIS', 'year': 2010, 'classes': [c['key'] for c in landcover.classes()][1:]}, {'landcover': 'worldcover', 'exclude': ['water']},
	              {'landcover': 'Dynamic World', 'year': 2020, 'exclude': ['built', 'snow']},
	              {'landcover': 'MODIS', 'year': 2010, 'exclude': ['cropland', 'trees']}, ONLY_BUILT,
	              {'landcover': 'MODIS', 'year': 2010, 'exclude': ['water', 'grassland', 'wetland', 'shrubland', 'built', 'snow', 'bare']},
	              # the classes of the map, by their codes
	              dict(ONLY_TREES, classes=[312]), dict(ONLY_TREES, classes=312), dict(ONLY_TREES, classes=['313', 312, 'shrubland', 324]),
	              dict(ONLY_TREES, classes=['trees', 324, 322]), dict(ONLY_TREES, classes=None, exclude=[324, 'water']),
	              {'landcover': 'DynamicWorld', 'year': 2020, 'classes': 0}, {'landcover': 'DynamicWorld', 'year': 2020, 'classes': [0]}]
	script = """
	var fs = require('fs'), vm = require('vm'), path = require('path');
	global.ee = {};
	['catalog.js', 'core.js'].forEach(function (f) {
		vm.runInThisContext(fs.readFileSync(path.join(%r, f), 'utf8'), {filename: f});
	});
	var mo = global.MonitorEO, cases = %s;
	var out = cases.map(function (c) {
		var x = mo.landcoverCheck(c);
		return {map: x[0].key, year: x[1], exclude: x[2], codes: mo.landcoverCodes(x[0], x[2]),
			years: mo.landcoverYears(x[0]), text: mo.landcoverText(c, 'en'), es: mo.landcoverText(c, 'es'),
			short: [mo.landcoverShort(c, 'en'), mo.landcoverShort(c, 'es')]};
	});
	var errors = [{landcover: 'CORINE', year: 2019, exclude: ['water']}, {landcover: 'CORINE', exclude: []},
		{landcover: 'CORINE', exclude: ['urban']}, {landcover: 'CORINE', classes: ['trees'], exclude: ['water']},
		{landcover: 'CORINE', classes: ['urban']}, {landcover: 'CORINE', year: 2018, classes: [999]},
		{landcover: 'WorldCover', year: 2021, classes: [312]}, {landcover: 'CORINE', year: 2018, classes: [true]}].map(function (c) {
		try { mo.landcoverCheck(c); return null; } catch (e) { return e.message; }
	});
	var pinned = mo.pinWhere(cases.slice(0, 1).concat([{ref: 27, min: 0.3}]), '2020-01-01', '2020-12-31');
	console.log(JSON.stringify({out: out, errors: errors, pinned: pinned,
		maps: mo.landcoverMaps().length, classes: mo.landcoverClasses().length}));
	""" % (GEE, json.dumps(conditions))
	run = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	app = json.loads(run.stdout)
	for c, a in zip(conditions, app['out']):
		m, year, exclude = landcover.check(c)
		assert (a['map'], a['year'], a['exclude']) == (m['key'], year, exclude)
		assert a['codes'] == landcover.codes(m, exclude)
		assert a['years'] == landcover.years(m)
		assert (a['text'], a['es']) == (landcover.text(c), landcover.text(c, 'es'))
		assert a['short'] == [landcover.short(c), landcover.short(c, 'es')]
	assert all(app['errors'])
	assert app['errors'][5].startswith('CORINE Land Cover has no class 999: its classes are 111, 112, 121')
	assert 'period' not in app['pinned'][0] and app['pinned'][1]['period'] == ['2020-01-01', '2020-12-31']
	assert (app['maps'], app['classes']) == (len(landcover.maps()), len(landcover.classes()))



@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_half_of_the_pixel_or_more_in_the_app():
	"""landcoverKeep of gee/core.js with a fake ee: the same pixels as landcover.keep above, also at exactly half."""
	script = """
	var fs = require('fs'), vm = require('vm'), path = require('path');
	function image(v) {
		var o = {value: v};
		['remap', 'reduceResolution', 'updateMask', 'mask', 'select', 'mode'].forEach(function (f) {
			o[f] = function () { return o; };
		});
		o.gte = function (x) { return image(v >= x); };
		o.lt = function (x) { return image(v < x); };
		o.and = function (other) { return image(Boolean(v) && Boolean(other.value)); };
		return o;
	}
	var share;
	global.ee = {Image: function (x) { return image(typeof x === 'number' ? x : share); }, Reducer: {mean: function () {}}};
	['catalog.js', 'core.js'].forEach(function (f) {
		vm.runInThisContext(fs.readFileSync(path.join(%r, f), 'utf8'), {filename: f});
	});
	console.log(JSON.stringify([0, 0.49, 0.5, 0.51, 1].map(function (s) {
		share = s;
		return ['classes', 'exclude'].map(function (use) {
			var c = {landcover: 'CORINE', year: 2018};
			c[use] = ['trees'];
			return global.MonitorEO.landcoverKeep(c, null, 1000).value;
		});
	})));
	""" % GEE
	run = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	assert json.loads(run.stdout) == [[False, True], [False, True], [True, False], [True, False], [True, False]]


STEPS = r"""
var out = {};
var lc = 'Leave out some land covers or keep only them';
out.order = texts(controls);
out.before = {on: check(lc).opts.value, maps: find(controls, 'Select', function (w) {
	return (w.opts.items || []).some(function (i) { return i.value === 'CORINE'; });
}).length};
check(lc).opts.onChange(true);
out.worldcover = {map: selectWith('CORINE').opts.value, year: selectWith(2021).opts.value,
	years: selectWith(2021).opts.items.map(function (i) { return i.value; })};
selectWith('CORINE').opts.onChange('CORINE');
out.corine = {year: selectWith(2018).opts.value, years: selectWith(2018).opts.items.map(function (i) { return i.value; }),
	checks: find(controls, 'Checkbox').map(function (w) { return [w.opts.label, w.opts.value]; })};
// a region (the view of the map) and the map of the NDVI without water and built-up areas
answer = {info: {area: 8e7, centroid: [-3.56, 36.9], total: 8e7, boundsArea: 9e7}, n: 1};
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
answer = {value_lo: 0.1, value_hi: 0.8};
button('Add to the map').opts.onClick();
out.map = {layer: layers[layers.length - 1], results: last()};
// without land covers: what to do
check('Water (511, 512, 521, 522, 523)').opts.onChange(false);
check('Built-up (111, 112, 121, 122, 123, 124, 131, 132, 133, 141, 142)').opts.onChange(false);
button('Add to the map').opts.onClick();
out.none = last();
// to keep only some: apart from those to leave out (none checked at first), which come back
selectWith('classes').opts.onChange('classes');
out.keepChecked = find(controls, 'Checkbox').filter(function (w) { return /\(\d/.test(w.opts.label) && w.opts.value; }).length;
button('Add to the map').opts.onClick();
out.keepNone = last();
check('Trees (311, 312, 313, 324)').opts.onChange(true);
answer = {value_lo: 0.1, value_hi: 0.8};
button('Add to the map').opts.onClick();
out.keep = layers[layers.length - 1];
// its classes, one by one: without the transitional woodland-shrub, only the conifers, all of them again
function on() {
	return find(controls, 'Checkbox').filter(function (w) { return /^\d+ |\(\d/.test(w.opts.label) && w.opts.value; })
		.map(function (w) { return w.opts.label; });
}
out.trees = on();
check('324 Transitional woodland-shrub').opts.onChange(false);
out.no324 = on();
out.label = find(controls, 'Checkbox').map(function (w) { return w.opts.label; }).filter(function (x) { return /^Trees/.test(x); });
check('311 Broad-leaved forest').opts.onChange(false);
check('313 Mixed forest').opts.onChange(false);
answer = {value_lo: 0.1, value_hi: 0.8};
button('Add to the map').opts.onClick();
out.conifers = layers[layers.length - 1];
['311 Broad-leaved forest', '313 Mixed forest', '324 Transitional woodland-shrub'].forEach(function (x) {
	check(x).opts.onChange(true);
});
out.again = on();
check(out.again[0]).opts.onChange(false);
check('312 Coniferous forest').opts.onChange(true);
check('Shrubland (322, 323)').opts.onChange(true);
selectWith('CORINE').opts.onChange('MODIS');  // another map: 312 is not one of its classes
out.modis = on();
selectWith('CORINE').opts.onChange('CORINE');
check('Show the classes of the map in each').opts.onChange(false);
out.folded = find(controls, 'Checkbox').filter(function (w) { return /^\d+ /.test(w.opts.label); }).length;
check(lc).opts.onChange(false);
answer = {value_lo: 0.1, value_hi: 0.8};
button('Add to the map').opts.onClick();
out.off = layers[layers.length - 1];
console.log(JSON.stringify(out));
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_panel_of_the_app():
	"""The land cover mask of the app (gee/ui.js) in Node, as a user drives it (the ui and ee of tests/test_themes.py,
	which compute nothing): in Pixel filters (after the theme), unfolded when checked, the years of each map, the classes of the map in
	each land cover, the title of the map with the land covers left out, and the error without land covers."""
	from test_themes import PANEL, _build
	script = PANEL[:PANEL.index('var out = {};')] + STEPS
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': {}}
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps(data), capture_output=True, text=True,
	                     timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['order'].index('Theme') < out['order'].index('Land cover mask')  # in the section Pixel filters
	assert out['before'] == {'on': False, 'maps': 1}  # folded: only the map of Area by class, further down
	assert out['worldcover'] == {'map': 'WorldCover', 'year': 2021, 'years': [2021, 2020]}
	assert out['corine']['year'] == 2018 and out['corine']['years'] == [2018, 2012, 2006, 2000, 1990]
	checks = dict(out['corine']['checks'])
	assert checks['Water (511, 512, 521, 522, 523)'] and checks['Cropland (211, 212, 213, 221, 222, 223, 241, 242, '
	                                                           '243, 244)'] is False
	assert '(without water or built-up, CORINE 2018)' in out['map']['layer']
	message = 'Land cover mask: check the land covers to leave out or to keep (or uncheck the mask).'
	assert out['none']['texts'][-1].endswith(message)
	assert out['keepChecked'] == 0 and out['keepNone']['texts'][-1].endswith(message)
	assert '(only trees, CORINE 2018)' in out['keep']
	each = ['311 Broad-leaved forest', '312 Coniferous forest', '313 Mixed forest', '324 Transitional woodland-shrub']
	assert out['trees'] == ['Trees (311, 312, 313, 324)'] + each == out['again']
	assert out['no324'] == each[:3] and out['label'] == ['Trees (311, 312, 313, 324): only 311, 312, 313']
	assert '(only 312 Coniferous forest, CORINE 2018)' in out['conifers']
	assert [x.split(' (')[0] for x in out['modis'] if '(' in x and not x[0].isdigit()] == ['Shrubland'] and out['folded'] == 0
	assert 'land cover' not in out['off']
