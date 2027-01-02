"""The themes of the menus (catalog.THEMES, and catalog.OTHER_THEMES for the data of Earth Engine outside the catalog,
also in the app of the Earth Engine Code Editor: gee/core.js and gee/ui.js) and the links to suggest a change or report
an error (about.feedback), without Earth Engine."""

import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import urllib.parse

import pytest

from monitoreo import about, assets, catalog, community, sensors, services, variable

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_every_variable_has_one_theme():
	for e in catalog.variables():
		themes = [t['key'] for t in catalog.THEMES if e['index'] in t['indices']]
		assert len(themes) == 1, (e['index'], themes)
		assert e['theme'] == themes[0]
	assert all(t['en'] and t['es'] for t in catalog.THEMES)
	assert len({t['key'] for t in catalog.THEMES}) == len(catalog.THEMES)
	indices = {e['index'] for e in catalog.variables()}
	for t in catalog.THEMES:  # no theme lists a variable the catalog does not have
		assert set(t['indices']) <= indices, (t['key'], set(t['indices']) - indices)


def test_the_analyses_of_a_theme_are_tools():
	from monitoreo import mcp_server
	for t in catalog.THEMES:
		for name in t.get('analyses') or []:
			assert hasattr(services, name) and hasattr(mcp_server, name), name
	assert catalog.theme_of('NBR')['analyses'] == ['burn_severity']


def test_list_variables_by_theme():
	fire = services.list_variables(theme='fire')
	assert {v['variable'] for v in fire} == {'NBR', 'RBR', 'RdNBR', 'BURNDATE'} and fire[0]['theme'] == 'Fire'
	assert services.list_variables(theme='Nieve', lang='es')[0]['theme'] == 'Nieve'
	assert {v['variable'] for v in services.list_variables(theme='terrain')} == {'ELEVATION', 'SLOPE', 'ASPECT', 'TWI'}
	with pytest.raises(ValueError, match='unknown theme'):
		services.list_variables(theme='mountains')
	assert services.describe_variable('LST', 'Modis')['theme'] == 'Energy and temperature'
	assert [t['key'] for t in services.themes()][:2] == ['vegetation', 'water']


def test_the_app_has_the_themes():
	with open(os.path.join(ROOT, 'gee', 'catalog.js'), encoding='utf-8') as f:
		text = f.read()
	data = json.loads(text[text.index('{'):text.rstrip().rindex('}') + 1])
	assert [t['key'] for t in data['themes']] == [t['key'] for t in catalog.THEMES]
	assert all(v['theme'] for v in data['variables'])
	links = data['about']['feedback']['links']
	assert 'tool=Earth+Engine+app' in links['issue'] and about.FORM in links['form']


def test_feedback_links():
	links = about.feedback('qgis', '0.3.15')
	issue = urllib.parse.urlparse(links['issue'])
	assert links['issue'].startswith(about.REPOSITORY + '/issues/new/choose?')
	assert urllib.parse.parse_qs(issue.query) == {'tool': ['QGIS plugin'], 'version': ['0.3.15']}
	form = urllib.parse.parse_qs(urllib.parse.urlparse(links['form']).query)
	assert form[about.FORM_FIELDS['tool']] == ['QGIS plugin / Complemento de QGIS']
	assert form[about.FORM_FIELDS['version']] == ['0.3.15'] and form['usp'] == ['pp_url']
	assert set(about.FEEDBACK['en']) == set(about.FEEDBACK['es']) == {'button', 'issue', 'form'}
	for name in ('error.yml', 'suggestion.yml', 'config.yml'):  # the templates the links open
		assert os.path.exists(os.path.join(ROOT, '.github', 'ISSUE_TEMPLATE', name))
	with open(os.path.join(ROOT, '.github', 'ISSUE_TEMPLATE', 'error.yml'), encoding='utf-8') as f:
		template = f.read()
	assert 'id: tool' in template and 'id: version' in template and about.FORM in template


# The data of Earth Engine outside the catalog in the app of the Code Editor (gee/core.js and gee/ui.js) ------------

GEE = os.path.join(ROOT, 'gee')


def _build():
	"""gee/build.py as a module (it writes catalog.js; here only its functions, without Earth Engine)."""
	spec = importlib.util.spec_from_file_location('monitoreo_gee_build', os.path.join(GEE, 'build.py'))
	build = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(build)
	return build


def _catalog_js():
	with open(os.path.join(GEE, 'catalog.js'), encoding='utf-8') as f:
		text = f.read()
	return json.loads(text[text.index('{'):text.rstrip().rindex('}') + 1])


def test_the_app_has_the_themes_of_the_data_of_earth_engine():
	"""gee/catalog.js carries the themes of catalog.OTHER_THEMES and the copy of the index of the GEE Community
	Catalog (community.json.gz) that build.py makes of them: run python gee/build.py --project ... after changing them."""
	data = _catalog_js()
	assert data.get('other_themes') == catalog.OTHER_THEMES, 'run gee/build.py: the app has other themes'
	assert data.get('community') == _build().community_index(), 'run gee/build.py: the app has another community index'


def test_the_slim_community_index_of_the_app():
	"""The copy of the index in the app has every image and collection of the package, with its title, type, theme,
	page and licence, in a valid JSON (one dataset per line)."""
	build = _build()
	index = build.community_index()
	datasets = community.datasets()
	assert len(index['datasets']) == len(datasets) > 1000
	assert [n for n, _ in index['themes']] == [t for t, _ in community.THEMES]
	for row, d in zip(index['datasets'], datasets):
		assert row[0] == d['id'] and row[1] == d['title'] and row[2] == (d['type'] == 'image_collection')
		assert index['themes'][row[3]][0] == d['theme']
		page = row[4] if row[4].startswith('http') else index['docs'] + row[4]
		assert page == d['docs']
		licence = d.get('license_text') if d.get('license') == 'custom' else d.get('license')
		assert (index['licences'][row[5]] if row[5] is not None else None) == licence
	text = build.catalog_text({'themes': catalog.THEMES, 'other_themes': catalog.OTHER_THEMES, 'community': index})
	assert json.loads(text)['community'] == json.loads(json.dumps(index))
	assert text.count('\n') < 1250  # the datasets one per line, not a line per value (the themes: a line per index)


NODE = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
// an object ee that computes nothing: it logs every call of a function or method, [name, arguments] (its objects are
// '<ee>'), runs the function of map on one of its objects and answers evaluate with input.evaluate
var log = [], TAG = '__ee__', answer = null;
function arg(a) {
	if (a && (typeof a === 'object' || typeof a === 'function') && a[TAG]) return '<ee>';
	if (typeof a === 'function') return '<function>';
	if (Array.isArray(a)) return a.map(arg);
	return a === undefined ? null : a;
}
function object() {
	return new Proxy({}, {get: function (t, p) {
		return p === TAG ? true : typeof p === 'symbol' ? undefined : call(p);
	}});
}
function call(name) {
	return new Proxy(function () {
		var args = Array.prototype.slice.call(arguments);
		log.push([name].concat(args.map(arg)));
		if (name === 'map') args[0](object());
		if (name === 'evaluate') args[0](answer, answer === null && input.failed ? 'failed' : undefined);
		return object();
	}, {get: function (t, p) { return p === TAG ? true : typeof p === 'symbol' ? undefined : call(name + '.' + p); }});
}
var assetsOf = input.assets;
var data = {getAsset: function (id, done) { done(assetsOf[id] || null, assetsOf[id] ? undefined : 'not found'); }};
global.ee = new Proxy({}, {get: function (t, p) { return p === 'data' ? data : call(p); }});
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[1], f), 'utf8'), {filename: f});
});
CATALOG.community = input.community;  // those of the package, whatever the catalog.js there is
CATALOG.other_themes = input.other_themes;
// the topographic wetness index as gee/build.py writes it from the package (fk and fb: the kind of its formula and
// its bands), whatever the catalog.js there is
if (input.twi) {
	CATALOG.variables = CATALOG.variables.filter(function (v) { return v.ref !== input.twi.ref; }).concat([input.twi]);
}
if (input.aspect) {  // the aspect of the Copernicus DEM, as gee/build.py writes it from the package
	CATALOG.variables = CATALOG.variables.filter(function (v) { return v.ref !== input.aspect.ref; })
		.concat([input.aspect]);
}
var mo = global.MonitorEO;
function attempt(f) {
	try {
		return {value: f()};
	} catch (e) {
		return {error: e.message};
	}
}
var out = {};
out.ids = input.ids.map(mo.assetId);
out.units = input.units.map(function (u) {
	return input.metrics.map(function (m) {
		return attempt(function () {
			return mo.unitOf(mo.customEntry({asset: 'A/B', band: 'b', m: 30, unit: u[0]}), m);
		});
	});
});
out.catalogUnits = input.catalogUnits.map(function (u) { return mo.unitOf({unit: u[0]}, u[1]); });
out.chains = input.chains.map(function (c) {
	log = [];
	var e = mo.customEntry(c.entry);
	var s = mo.spec({entry: e, period: c.period, metric: 'mean'});
	if (e.static) mo.image(s, object(), c.res);
	else mo.collection(s, object(), c.res);
	return log.slice();
});
log = [];
var image = mo.spec({entry: mo.customEntry({asset: 'WORLDCLIM/V1/BIO', type: 'image', band: 'bio01', use: 'image',
	m: 927.67, scale: 0.1, unit: 'degC'})});
var collection = mo.spec({entry: mo.customEntry({asset: 'IDAHO_EPSCOR/TERRACLIMATE', type: 'image_collection',
	band: 'pr', m: 4638.3, unit: 'mm'}), period: ['2020-01-01', '2020-12-31']});
var slope = mo.spec({entry: mo.customEntry({asset: 'COPERNICUS/DEM/GLO30', type: 'image_collection', dated: true,
	band: 'DEM', use: 'image', m: 30, terrain: 'slope'})});
out.names = [mo.entryName(mo.entryOf(image)), mo.entryName(mo.entryOf(collection)), mo.entryName(mo.entryOf(slope))];
// several bands combined on each pixel: their names in the titles, the sentences and the files
out.combined = input.combined.map(function (o) {
	var e = mo.customEntry(o);
	return {name: mo.entryName(e), words: mo.bandWords(e), stem: mo.dataStem(e), band: e.band, bands: e.bands,
		reducer: e.reducer, checkDates: attempt(function () { mo.checkDates(mo.spec({entry: e}), 'time series'); })};
});
out.slopeUnit = mo.entryOf(slope).unit;
out.unitTables = {units: mo.UNITS, words: mo.UNIT_WORDS, dimensionless: mo.DIMENSIONLESS};
out.checkDates = attempt(function () { mo.checkDates(image, 'time series'); });
out.checkRgb = attempt(function () { mo.checkRgb(collection); });
// the only metric of the SCF (the mean) also for each step of a series and each year of the trends
var scf = mo.spec({ref: 105, period: ['2020-01-01', '2021-12-31']});
out.onlyMetric = [attempt(function () { mo.spec({ref: 105, period: ['2020-01-01', '2021-12-31'], metric: 'max'}); }),
	attempt(function () { mo.series(scf, object(), 1, 'max', 'mean', 30, 'EPSG:32630', [['2020-01-01', '2020-02-01']]); }),
	attempt(function () { mo.trendImage(scf, object(), 'monthly', 7, 'max'); })];
out.filters = mo.filters(mo.entryOf(collection), {});
out.fixed = mo.fixedFilters(mo.entryOf(collection));
out.rgb = mo.rgbOf(mo.customEntry({asset: 'MODIS/061/MOD09GA', type: 'image_collection', band: 'sur_refl_b01',
	m: 500}));
out.errors = input.errors.map(function (o) { return attempt(function () { return mo.customEntry(o); }); });
out.themes = {en: mo.communityThemes('en'), es: mo.communityThemes('es')};
out.datasets = input.themes.map(function (th) { return mo.communityDatasets(th); });
out.all = mo.communityDatasets().length;
out.unknownTheme = attempt(function () { return mo.communityDatasets('mountains'); });
out.records = input.records.map(mo.communityRecord);
out.sources = input.sources.map(function (id) { return mo.assetSource(id, assetsOf[id] || {}); });
out.info = input.infos.map(function (c) {
	answer = c.evaluate;
	var got = null;
	mo.assetInfo(c.asset, function (error, info) { got = error ? {error: error.message} : info; });
	return got;
});
out.otherThemes = mo.otherThemes().map(function (th) { return th.key; });
out.twi = (input.twiRes || []).map(function (res) {
	var s = mo.spec({ref: input.twi.ref});
	log = [];
	mo.image(s, object(), res);
	return log.slice();
});
out.twiConstants = mo.TWI;
out.aspect = (input.aspectRes || []).map(function (res) {
	var s = mo.spec({ref: input.aspect.ref});
	log = [];
	mo.image(s, object(), res);
	return log.slice();
});
out.acrossZero = (input.acrossZero || []).map(function (c) { return mo.acrossZero(mo.byRef(c[0]), c[1], c[2]); });
process.stdout.write(JSON.stringify(out));
"""


class _Call:
	"""A function or method of the fake ee of _python_chain: its call is logged, [name, arguments]."""

	def __init__(self, rec, name):
		self._rec, self._name = rec, name

	def __call__(self, *args):
		self._rec.append([self._name] + [_arg(a) for a in args])
		if self._name == 'map':
			args[0](_Obj(self._rec))
		return _Obj(self._rec)

	def __getattr__(self, attr):
		if attr.startswith('__'):
			raise AttributeError(attr)
		return _Call(self._rec, f'{self._name}.{attr}')


class _Obj:
	"""An object of the fake ee (an image, a collection, a reducer...): its methods are logged."""

	def __init__(self, rec):
		self._rec = rec

	def __getattr__(self, attr):
		if attr.startswith('__'):
			raise AttributeError(attr)
		return _Call(self._rec, attr)


class _Root(_Obj):
	def __getattr__(self, attr):
		if attr.startswith('__'):
			raise AttributeError(attr)
		return _Call(self._rec, attr)


def _arg(a):
	if isinstance(a, (_Call, _Obj)):
		return '<ee>'
	if callable(a):
		return '<function>'
	if isinstance(a, (list, tuple)):
		return [_arg(x) for x in a]
	return a


# The images of the data of Earth Engine as the package and the app build them: a collection (on the pixels of the
# data and on finer ones: bilinear), an image (stored scaled, on bigger pixels: their mean) and a collection of tiles
# given as an image, with the slope of its band (in degrees: no unit given)
CHAINS = [
	{'entry': {'asset': 'IDAHO_EPSCOR/TERRACLIMATE', 'type': 'image_collection', 'band': 'pr', 'use': 'collection',
	           'm': 4638.3, 'unit': 'mm'}, 'period': ['2020-01-01', '2020-12-31'], 'res': 4638.3},
	{'entry': {'asset': 'IDAHO_EPSCOR/TERRACLIMATE', 'type': 'image_collection', 'band': 'tmmx', 'use': 'collection',
	           'm': 4638.3, 'scale': 0.1, 'offset': -2, 'unit': 'degC'}, 'period': ['2019-03-01', '2021-02-28'],
	 'res': 1000},
	{'entry': {'asset': 'WORLDCLIM/V1/BIO', 'type': 'image', 'band': 'bio01', 'use': 'image', 'm': 927.67,
	           'scale': 0.1, 'unit': 'degC'}, 'period': None, 'res': 927.67},
	{'entry': {'asset': 'WORLDCLIM/V1/BIO', 'type': 'image', 'band': 'bio12', 'use': 'image', 'm': 927.67},
	 'period': None, 'res': 5000},
	{'entry': {'asset': 'projects/sat-io/open-datasets/FABDEM', 'type': 'image_collection', 'band': 'b1',
	           'use': 'image', 'm': 30, 'terrain': 'slope'}, 'period': None, 'res': 10},
	# several bands combined on each pixel (band_reducer): a collection (their sum, on finer pixels: bilinear), an
	# image (their mean, on bigger pixels) and a collection of tiles given as an image (the mosaic of both bands)
	{'entry': {'asset': 'IDAHO_EPSCOR/TERRACLIMATE', 'type': 'image_collection', 'band': ['aet', 'def'],
	           'reducer': 'sum', 'use': 'collection', 'm': 4638.3, 'scale': 0.1, 'unit': 'mm'},
	 'period': ['2020-01-01', '2020-12-31'], 'res': 1000},
	{'entry': {'asset': 'WORLDCLIM/V1/BIO', 'type': 'image', 'band': 'bio05, bio06', 'reducer': 'mean', 'use': 'image',
	           'm': 927.67, 'scale': 0.1, 'unit': 'degC'}, 'period': None, 'res': 5000},
	{'entry': {'asset': 'projects/sat-io/open-datasets/FABDEM', 'type': 'image_collection', 'band': ['b1', 'b2'],
	           'reducer': 'sum', 'use': 'image', 'm': 30}, 'period': None, 'res': 30},
]


def _python_spec(c):
	e = c['entry']
	start, end = c['period'] or (None, None)
	return services.make_spec(None, None, start, end, **{e['use']: e['asset']}, band=e['band'],
	                          band_scale=e.get('scale'), band_offset=e.get('offset'), unit=e.get('unit'),
	                          terrain=e.get('terrain'), band_reducer=e.get('reducer'))


def _python_chain(c, monkeypatch):
	"""The calls of Earth Engine of variable.collection or variable.image for the case C of CHAINS."""
	e = c['entry']
	spec = _python_spec(c)
	band = spec['band']  # several: their tuple (variable.native_scale)
	monkeypatch.setitem(variable._native, (e['asset'], tuple(band) if isinstance(band, list) else band), e['m'])
	monkeypatch.setitem(variable._types, e['asset'], 'IMAGE' if e['type'] == 'image' else 'IMAGE_COLLECTION')
	# what Earth Engine says of the ID (variable.check_asset): its type, and the date of its first image (those given
	# as a collection have dates)
	monkeypatch.setattr(assets, 'asset_type', lambda asset: e['type'])
	monkeypatch.setattr(assets, 'first_date', lambda asset: '2000-01-01' if e['use'] == 'collection' else None)
	rec = []
	monkeypatch.setattr(variable, 'ee', _Root(rec))
	if e['use'] == 'image':
		variable.image(spec, _Obj(rec), c['res'])
	else:
		variable.collection(spec, _Obj(rec), c['res'])
	return rec


IDS = ['IDAHO_EPSCOR/TERRACLIMATE', ' ee.ImageCollection("IDAHO_EPSCOR/TERRACLIMATE"); ', "'WORLDCLIM/V1/BIO'",
       "ee.Image('WORLDCLIM/V1/BIO')", 'projects/earthengine-public/assets/COPERNICUS/DEM/GLO30',
       'projects/sat-io/open-datasets/FABDEM', '"users/someone/an_image"']
# as written in UDUNITS, blank (not given), without dimensions, as the STAC records write them (and the pages of the
# datasets), rates per day, per N days and per hour, the code of a variable (not a unit), and not UDUNITS
UNITS = ['mm', ' mm ', '1', 'unitless', 'degC', '°C', 'º', 'mm month-1', 'mm day-1', 'kg m-2 s-1', '', '   ', None,
         'm²', 'mm/día', 'Fraction', 'INDEX', 'Dimensionless', 'C', '°F', 'deg C', 'deg', 'W/m^2', 'mm/d',
         'mm/pentad', 'kg/m^2/8day', 'mm d-1', 'mm (5 day)-1', 'kg m-2 (8 day)-1', 'mm h-1', 'NDVI', 'ndvi', 'Chl-a',
         "it's", 'constructor']
CATALOG_UNITS = [['[mm/month]', 'sum'], ['[mm/month]', 'mean'], ['[mm/day]', 'Sum'], ['[°C]', 'sum'],
                 ['[kg/m²/8 days]', 'sum'], ['[kg/m²/8 days]', 'max'], ['[J/m²/day]', 'sum']]
METRICS = ['mean', 'sum', 'SUM', 'max']
COMMUNITY_THEMES = ['Hydrology', 'Tiempo y clima', 'soil properties']
INFOS = [  # what ee.data.getAsset and the evaluate of mo.assetInfo answer
	{'asset': 'WORLDCLIM/V1/BIO', 'evaluate': {'bands': ['bio01', 'bio12'], 'scales': {'bio01': 927.67, 'bio12': 927.67},
	                                           'dated': False}},
	{'asset': 'IDAHO_EPSCOR/TERRACLIMATE', 'evaluate': {'bands': ['aet', 'pr'], 'scales': {'aet': 4638.3, 'pr': 4638.3},
	                                                    'dated': True}},
	{'asset': 'projects/sat-io/open-datasets/FABDEM', 'evaluate': {'bands': ['b1'], 'scales': {'b1': 30.0},
	                                                               'dated': False}},
	{'asset': 'projects/someone/assets/empty', 'evaluate': None},
	{'asset': 'projects/someone/assets/regions', 'evaluate': None},
	{'asset': 'projects/someone/assets/folder', 'evaluate': None},
	{'asset': 'projects/someone/assets/missing', 'evaluate': None},
]
ASSETS = {'WORLDCLIM/V1/BIO': {'type': 'Image', 'properties': {'system:title': 'WorldClim BIO Variables V1'}},
          'IDAHO_EPSCOR/TERRACLIMATE': {'type': 'ImageCollection', 'properties': {}},
          'projects/sat-io/open-datasets/FABDEM': {'type': 'ImageCollection', 'properties': {}},
          'projects/someone/assets/empty': {'type': 'ImageCollection'},
          'projects/someone/assets/regions': {'type': 'Table'},
          'projects/someone/assets/folder': {'type': 'Folder'},
          'users/someone/an_image': {'type': 'Image', 'properties': {}}}


# The topographic wetness index of MERIT Hydro (ref 148) on its pixels (90 m), on finer ones (bilinear, after the
# index) and on bigger ones (the mean of the index of its pixels)
TWI_RES = [90, 30, 1000]
# The aspect of the Copernicus DEM (ref 184) on its pixels (30 m), on finer ones and on bigger ones (the circular mean)
ASPECT_RES = [30, 10, 1000]
# conditions of where (ref, min, max): across the north only for the aspect with min greater than max
ACROSS_ZERO = [[184, 315, 45], [184, 45, 315], [184, 315, None], [107, 30, 10], [184, '300', '20']]


def _aspect_entry():
	"""The entry of the aspect in gee/catalog.js, as gee/build.py writes it (entries)."""
	build = _build()
	e = catalog.find('ASPECT', 'Copernicus')
	kind, bands = sensors.parse_formula(e)
	return dict({k: e.get(k) for k in build.FIELDS}, fk=kind, fb=bands)


def _python_aspect_chain(res, monkeypatch):
	"""The calls of Earth Engine of variable.image of the aspect on pixels of RES metres."""
	spec = services.make_spec('ASPECT', 'Copernicus')
	monkeypatch.setitem(variable._types, 'COPERNICUS/DEM/GLO30_2024_1', 'IMAGE_COLLECTION')  # its tiles: a mosaic
	rec = []
	monkeypatch.setattr(variable, 'ee', _Root(rec))
	variable.image(spec, _Obj(rec), res)
	return rec


def _twi_entry():
	"""The entry of the topographic wetness index in gee/catalog.js, as gee/build.py writes it (entries): its FIELDS,
	and the kind of its formula and its bands (sensors.parse_formula, which needs no Earth Engine for it)."""
	build = _build()
	e = catalog.find('TWI', 'MERIT Hydro')
	kind, bands = sensors.parse_formula(e)
	return dict({k: e.get(k) for k in build.FIELDS}, fk=kind, fb=bands)


def _python_twi_chain(res, monkeypatch):
	"""The calls of Earth Engine of variable.image of the topographic wetness index on pixels of RES metres."""
	spec = services.make_spec('TWI', 'MERIT Hydro')
	rec = []
	monkeypatch.setattr(variable, 'ee', _Root(rec))
	variable.image(spec, _Obj(rec), res)
	return rec


# several bands of the data by their ID, combined on each pixel (band_reducer: reducer in the app)
MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
COMBINED = [{'asset': 'IDAHO_EPSCOR/TERRACLIMATE', 'type': 'image_collection', 'band': ['aet', 'def'], 'reducer': 'sum',
             'use': 'collection', 'm': 4638.3, 'scale': 0.1, 'unit': 'mm'},
            {'asset': 'WORLDCLIM/V1/BIO', 'type': 'image', 'band': 'bio05, bio06, bio07', 'reducer': 'MEAN',
             'use': 'image', 'm': 927.67, 'scale': 0.1, 'unit': 'degC'},
            {'asset': 'users/someone/rain', 'type': 'image', 'band': MONTHS, 'reducer': 'sum', 'use': 'image', 'm': 1000,
             'unit': 'mm'},
            {'asset': 'WORLDCLIM/V1/BIO', 'type': 'image', 'band': ['bio12'], 'use': 'image', 'm': 927.67},
            {'asset': 'WORLDCLIM/V1/BIO', 'type': 'image', 'band': ' bio12, ', 'use': 'image', 'm': 927.67}]
# what customEntry refuses of several bands, in the words of variable.check_bands and in its order
BAND_ERRORS = [{'asset': 'A/B', 'band': ['a', 'b'], 'm': 30}, {'asset': 'A/B', 'band': 'a', 'reducer': 'sum', 'm': 30},
               {'asset': 'A/B', 'band': 'a,b', 'reducer': 'median', 'm': 30},
               {'asset': 'A/B', 'band': ['a', 'b', 'a'], 'reducer': 'sum', 'm': 30},
               {'asset': 'A/B', 'band': 'a,b', 'use': 'image', 'terrain': 'slope', 'm': 30},
               {'asset': 'A/B', 'band': ' , ', 'm': 30}]


@pytest.fixture(scope='module')
def app():
	"""The answers of gee/core.js (with catalog.js) in Node, with an object ee that computes nothing, and the themes
	and the community index of the package."""
	if not shutil.which('node'):
		pytest.skip('no Node')
	legacy = 'projects/earthengine-legacy/assets/' + next(d['id'] for d in community.datasets()
	                                                      if d['id'].startswith('projects/sat-io/'))
	data = {'ids': IDS, 'units': [[u] for u in UNITS], 'metrics': METRICS, 'chains': CHAINS,
	        'catalogUnits': CATALOG_UNITS,
	        'errors': [{'asset': 'A/B', 'band': '', 'm': 30},
	                   {'asset': 'WORLDCLIM/V1/BIO', 'type': 'image', 'band': 'bio01', 'use': 'collection', 'm': 927.67},
	                   {'asset': 'A/B', 'band': 'b', 'm': 30, 'unit': 'm²'},
	                   {'asset': 'A/B', 'band': 'b', 'use': 'image', 'm': 30, 'terrain': 'curvature'},
	                   {'asset': 'A/B', 'band': 'b'}, {'asset': ' ', 'band': 'b', 'm': 30},
	                   {'asset': 'projects/sat-io/open-datasets/FABDEM', 'type': 'image_collection', 'dated': False,
	                    'band': 'b1', 'use': 'collection', 'm': 30},
	                   {'asset': 'COPERNICUS/DEM/GLO30', 'type': 'image_collection', 'dated': True, 'band': 'DEM',
	                    'use': 'image', 'm': 30, 'terrain': 'slope', 'unit': 'm'},
	                   {'asset': 'A/B', 'band': 'b', 'use': 'collection', 'm': 30, 'terrain': 'slope'}] + BAND_ERRORS,
	        'combined': COMBINED,
	        'themes': COMMUNITY_THEMES, 'records': [legacy, 'projects/someone/assets/nothing'],
	        'sources': ['IDAHO_EPSCOR/TERRACLIMATE', 'projects/sat-io/open-datasets/FABDEM', 'users/someone/an_image'],
	        'infos': INFOS, 'assets': ASSETS, 'community': _build().community_index(),
	        'other_themes': catalog.OTHER_THEMES, 'twi': _twi_entry(), 'twiRes': TWI_RES, 'aspect': _aspect_entry(),
	        'aspectRes': ASPECT_RES, 'acrossZero': ACROSS_ZERO}
	run = subprocess.run(['node', '-e', NODE, GEE], input=json.dumps(data), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout)


def test_the_app_builds_the_images_of_the_data_of_earth_engine_as_the_package(app, monkeypatch):
	"""fromCollection and staticImage of gee/core.js call Earth Engine as variable._from_collection and variable._fixed:
	the band, its scale and offset, bilinear on finer pixels, the mean on pixels more than twice as big, the mosaic of
	the tiles, the terrain and the date of each image; no pixel filters."""
	for c, js in zip(CHAINS, app['chains']):
		assert js == _python_chain(c, monkeypatch), c
	assert ['resample', 'bilinear'] in app['chains'][1] and ['resample', 'bilinear'] not in app['chains'][0]
	assert ['Reducer.mean'] in app['chains'][3] and ['Terrain.slope', '<ee>'] in app['chains'][4]
	assert ['mosaic'] in app['chains'][4] and ['copyProperties', '<ee>', ['system:time_start']] in app['chains'][0]
	# several bands: each times the scale plus the offset, then only where all have data, their sum or mean on the
	# pixels of the first band, before the resampling and the mean of bigger pixels
	aet, bio, tiles = app['chains'][5:8]
	assert ['select', ['aet', 'def']] in aet and ['select', 'aet'] in aet and ['Reducer.min'] in aet
	assert aet.index(['add', 0.0]) < aet.index(['Reducer.min']) < aet.index(['Reducer.sum']) < \
		aet.index(['setDefaultProjection', '<ee>']) < aet.index(['resample', 'bilinear'])
	assert [['filter', '<ee>']] * 2 == [x for x in aet if x[0] == 'filter']  # only the images with both bands
	assert ['select', ['bio05', 'bio06']] in bio and ['select', 'bio05'] in bio and ['Reducer.mean'] in bio
	assert bio.index(['reduce', '<ee>'], bio.index(['Reducer.mean'])) < bio.index(['reduceResolution', '<ee>', True,
	                                                                                 65535])
	assert ['mosaic'] in tiles and ['select', 'b1'] in tiles and ['Reducer.sum'] in tiles
	assert app['filters'] == {f: False for f in ('clouds', 'water', 'snow', 'aerosols')} and app['fixed'] == []
	assert app['rgb'] is None  # not even for a collection of the catalog given by its ID


def test_the_app_builds_the_twi_as_the_package(app, monkeypatch):
	"""staticImage and twiImage of gee/core.js call Earth Engine as variable._fixed and variable._twi for the
	topographic wetness index of MERIT Hydro: the same calls, in the same order, with the same constants (sensors.TWI):
	the index on the grid of MERIT Hydro, and only then bilinear on finer pixels or the mean on bigger ones, with no
	scale, offset or terrain after it."""
	assert _twi_entry()['fk'] == 'twi' and _twi_entry()['fb'] == ['elv', 'upa'] and _twi_entry()['image_asset']
	assert app['twiConstants'] == sensors.TWI
	for res, js in zip(TWI_RES, app['twi']):
		assert js == _python_twi_chain(res, monkeypatch), res
	twi = [['Image', 'MERIT/Hydro/v1_0_1'], ['select', 'elv'], ['Image.pixelArea'], ['select', 'upa'],
	       ['multiply', 1e6], ['max', '<ee>'], ['sqrt'], ['divide', '<ee>'], ['Terrain.slope', '<ee>'],
	       ['multiply', math.pi / 180], ['tan'], ['max', 0.001], ['divide', '<ee>'], ['log'], ['projection'],
	       ['setDefaultProjection', '<ee>']]
	native, finer, coarser = app['twi']
	# on the pixels of the data (the default) and finer ones, interpolated from the TWI of the grid of MERIT Hydro, not
	# computed on the output pixels with the slope and the area of their own
	assert native == finer == twi + [['resample', 'bilinear'], ['toFloat'], ['rename', 'value']]
	assert coarser == twi + [['Reducer.mean'], ['reduceResolution', '<ee>', True, 65535], ['toFloat'],
	                         ['rename', 'value']]


def test_the_app_builds_the_aspect_as_the_package(app, monkeypatch):
	"""staticImage of gee/core.js calls Earth Engine as variable._fixed for the aspect of the Copernicus DEM: the
	mosaic of its tiles, the aspect of the DEM without its flat pixels (slope 0) and, on pixels more than twice as big,
	the circular mean of its pixels (the angle of the mean of their sines and cosines, from 0 to 360), not their mean;
	and the conditions of where across the north (min greater than max) only for a circular variable."""
	e = _aspect_entry()
	assert (e['terrain'], e['circular'], e['static'], e['unit']) == ('aspect', True, True, '[°]')
	for res, js in zip(ASPECT_RES, app['aspect']):
		assert js == _python_aspect_chain(res, monkeypatch), res
	native, finer, coarser = app['aspect']
	aspect = [['Terrain.aspect', '<ee>'], ['Terrain.slope', '<ee>'], ['gt', 0], ['updateMask', '<ee>']]
	assert native[-len(aspect) - 2:] == aspect + [['toFloat'], ['rename', 'value']]
	assert ['resample', 'bilinear'] in finer and ['resample', 'bilinear'] not in native
	circular = [['multiply', math.pi / 180], ['sin'], ['cos'], ['Image.cat', ['<ee>', '<ee>']], ['Reducer.mean'],
	            ['reduceResolution', '<ee>', True, 65535], ['select', 1], ['select', 0], ['atan2', '<ee>'],
	            ['multiply', 180 / math.pi], ['add', 360], ['mod', 360], ['toFloat'], ['rename', 'value']]
	assert coarser[-len(circular):] == circular and coarser[:-len(circular)] == native[:-2]
	assert app['acrossZero'] == [variable.across_zero(catalog.find(None, ref=r), lo, hi) for r, lo, hi in ACROSS_ZERO]
	assert app['acrossZero'] == [True, False, False, False, True]


def test_the_app_takes_the_ids_and_units_as_the_package(app):
	assert app['ids'] == [assets.normalize(i) for i in IDS]
	for u, row in zip(UNITS, app['units']):
		for m, js in zip(METRICS, row):
			try:
				spec = services.make_spec(None, None, '2020-01-01', '2020-12-31', collection='A/B', band='b', unit=u,
				                          metric=m)
			except ValueError as error:
				assert js == {'error': str(error)}, (u, m)
				continue
			assert js == {'value': services._unit(spec)}, (u, m)
	def value(unit, metric='mean'):
		return app['units'][UNITS.index(unit)][METRICS.index(metric)].get('value', 'error')

	assert value('1') == value('Fraction') == value('INDEX') == '[unitless]'
	assert value('') == value('   ') == value(None) == ''  # blank: not given, not dimensionless
	assert value('C') == value('°C') == value('deg C') == 'degC' and value('°F') == 'degF'
	assert (value('W/m^2'), value('deg'), value('mm/d')) == ('W m-2', 'degree', 'mm day-1')
	assert value('NDVI') == value('ndvi') == value('m²') == 'error'  # a variable of the catalog is no unit
	# the sum of a rate per month, per day or per N days is a total; per hour it stays a rate
	assert value('mm month-1', 'sum') == value('mm d-1', 'sum') == value('mm/pentad', 'sum') == 'mm'
	assert value('mm (5 day)-1', 'SUM') == 'mm' and value('kg m-2 (8 day)-1', 'sum') == 'kg m-2'
	assert value('mm (5 day)-1', 'max') == 'mm (5 day)-1' and value('mm h-1', 'sum') == 'mm h-1'
	assert app['catalogUnits'] == [catalog.unit_of(u, m) for u, m in CATALOG_UNITS]
	# the tables of the units given in other words: those of the package
	assert app['unitTables'] == {'units': assets.UNITS, 'words': variable.UNIT_WORDS,
	                             'dimensionless': list(variable.DIMENSIONLESS)}


def test_the_app_refuses_the_data_of_earth_engine_as_the_package(app, monkeypatch):
	"""The same names in the titles, and the same messages for a fixed image given for a time series, the true colour
	of data outside the catalog, an image given as a collection and a unit that is not UDUNITS."""
	image = _python_spec(CHAINS[2])
	collection = _python_spec(CHAINS[0])
	slope = services.make_spec(image='COPERNICUS/DEM/GLO30', band='DEM', terrain='slope')
	assert app['names'] == [services._title(image), services._title(collection).split(' | ')[0], services._title(slope)]
	assert app['names'] == ['WORLDCLIM/V1/BIO bio01', 'IDAHO_EPSCOR/TERRACLIMATE pr', 'COPERNICUS/DEM/GLO30 DEM slope']
	assert app['slopeUnit'] == services._unit(slope) == 'degree'  # the slope is in degrees, whatever the band
	with pytest.raises(ValueError) as error:
		variable.check_dates(image, 'time series')
	assert app['checkDates'] == {'error': str(error.value)}
	with pytest.raises(ValueError) as error:
		variable.check_rgb(collection)
	assert app['checkRgb'] == {'error': str(error.value)}
	# the only metric of the SCF, the mean: also for the steps of a series and the years of the trends
	assert app['onlyMetric'] == [{'error': "SCF (Landsat) only takes the metric 'mean'"}] * 3
	no_band, image_as_collection, bad_unit, bad_terrain, no_size, no_id, tiles_as_collection, slope_in_metres, \
		terrain_of_collection = app['errors'][:9]
	assert 'give the band of A/B' in no_band['error']
	monkeypatch.setattr(variable, '_types', {})
	monkeypatch.setattr(assets, 'asset_type', lambda asset: 'image')
	spec = services.make_spec(None, None, '2020-01-01', '2020-12-31', collection='WORLDCLIM/V1/BIO', band='bio01')
	with pytest.raises(ValueError) as error:
		variable.check_asset(spec)
	assert image_as_collection == {'error': str(error.value)}
	# a collection of tiles without dates (FABDEM), given as a collection: the period would leave it without images
	monkeypatch.setattr(assets, 'asset_type', lambda asset: 'image_collection')
	monkeypatch.setattr(assets, 'first_date', lambda asset: None)
	spec = services.make_spec(None, None, '2020-01-01', '2020-12-31', collection='projects/sat-io/open-datasets/FABDEM',
	                          band='b1')
	with pytest.raises(ValueError) as error:
		variable.check_asset(spec)
	assert tiles_as_collection == {'error': str(error.value)}
	assert 'give it as an image (their mosaic' in tiles_as_collection['error']
	with pytest.raises(ValueError) as error:  # the slope of a DEM is in degrees, not in the metres of its band
		services.make_spec(image='COPERNICUS/DEM/GLO30', band='DEM', terrain='slope', unit='m')
	assert slope_in_metres == {'error': str(error.value)}
	with pytest.raises(ValueError) as error:
		services.make_spec(None, None, '2020-01-01', '2020-12-31', collection='A/B', band='b', terrain='slope')
	assert terrain_of_collection == {'error': str(error.value)}
	with pytest.raises(ValueError) as error:
		services.make_spec(None, None, '2020-01-01', '2020-12-31', collection='A/B', band='b', unit='m²')
	assert bad_unit == {'error': str(error.value)}
	assert bad_terrain == {'error': 'unknown terrain curvature: use slope, aspect'}
	assert 'read its ID first' in no_size['error'] and 'give the ID' in no_id['error']


def test_the_app_combines_bands_as_the_package(app, monkeypatch):
	"""Several bands of the data by their ID in the app (customEntry with reducer): the same bands, names of titles,
	sentences and files and the same errors as the package (variable.check_bands, band_text, band_words, band_stem)."""
	monkeypatch.setattr(assets, 'asset_type', lambda asset: 'image')
	for o, js in zip(COMBINED, app['combined']):
		spec = services.make_spec(None, None, '2020-01-01', '2020-12-31', **{o['use']: o['asset']}, band=o['band'],
		                          band_reducer=o.get('reducer'), band_scale=o.get('scale'), unit=o.get('unit'))
		assert js['name'] == services._title(spec).split(' | ')[0], o
		assert js['words'] == variable.band_words(spec), o
		assert js['stem'] == services._what(None, None, {o['use']: o['asset'], 'band': o['band'],
		                                                 'band_reducer': o.get('reducer')}), o
		assert (js['band'], js['bands'], js['reducer']) == (spec['band'], variable.bands_of(spec),
		                                                   spec.get('band_reducer')), o
		if o['use'] == 'image':
			with pytest.raises(ValueError) as error:
				variable.check_dates(spec, 'time series')
			assert js['checkDates'] == {'error': str(error.value)}, o
	assert [c['name'] for c in app['combined'][:3]] == ['IDAHO_EPSCOR/TERRACLIMATE sum of aet, def',
	                                                    'WORLDCLIM/V1/BIO mean of bio05, bio06, bio07',
	                                                    'users/someone/rain sum of ' + ', '.join(MONTHS)]
	assert [c['stem'] for c in app['combined']] == ['TERRACLIMATE_sum_aet_def', 'BIO_mean_bio05_bio06_bio07',
	                                                'rain_sum12_jan-dec', 'BIO_bio12', 'BIO_bio12']
	assert app['combined'][3]['band'] == app['combined'][4]['band'] == 'bio12' and app['combined'][3]['reducer'] is None
	for o, js in zip(BAND_ERRORS, app['errors'][9:]):
		with pytest.raises(ValueError) as error:
			services.make_spec(None, None, '2020-01-01', '2020-12-31', **{o.get('use', 'collection'): o['asset']},
			                   band=o['band'], band_reducer=o.get('reducer'), terrain=o.get('terrain'))
		if o['band'] == ' , ':  # no band: the words of each (the package names the describe_asset of its tools)
			assert js['error'] == 'give the band of A/B (one, or several with band_reducer)'
			assert 'give the band of A/B (one, or several with band_reducer' in str(error.value)
		else:
			assert js == {'error': str(error.value)}, o
	assert app['errors'][13] == {'error': variable.TERRAIN_BANDS}


def test_the_app_reads_the_ids_as_the_package(app, monkeypatch):
	"""assetInfo: the type, bands and pixel sizes of an ID, its use (collection only if its images have dates, as
	assets.describe), where it comes from, and the messages of assets._asset for tables, folders and empty
	collections."""
	import ee

	worldclim, terraclimate, fabdem, empty, table, folder, missing = app['info']
	assert worldclim == {'asset': 'WORLDCLIM/V1/BIO', 'type': 'image', 'dated': False, 'use': 'image',
	                     'bands': ['bio01', 'bio12'], 'scales': {'bio01': 927.67, 'bio12': 927.67},
	                     'source': 'Earth Engine data catalog', 'title': 'WorldClim BIO Variables V1',
	                     'page': assets.page('WORLDCLIM/V1/BIO'), 'licence': None}
	assert (terraclimate['type'], terraclimate['use'], terraclimate['dated']) == ('image_collection', 'collection', True)
	rec = community.record('projects/sat-io/open-datasets/FABDEM')
	assert (fabdem['use'], fabdem['source'], fabdem['title'], fabdem['page'], fabdem['theme']) == \
		('image', 'GEE Community Catalog', rec['title'], rec['docs'], rec['theme'])
	assert fabdem['licence'] == (rec.get('license_text') if rec.get('license') == 'custom' else rec.get('license'))
	assert empty == {'error': 'the collection projects/someone/assets/empty has no images'}
	assert missing['error'].startswith('Earth Engine has no image or collection projects/someone/assets/missing, or')
	for got, kind in ((table, 'TABLE'), (folder, 'FOLDER')):
		monkeypatch.setattr(assets, '_info', {})
		monkeypatch.setattr(ee.data, 'getAsset', lambda asset, kind=kind: {'type': kind})
		with pytest.raises(ValueError) as error:
			assets.asset_type(got['error'].split(' ')[0])
		assert got == {'error': str(error.value)}
	sources = app['sources']
	assert sources[0]['source'] == 'Earth Engine data catalog' and sources[0]['page'] == \
		assets.page('IDAHO_EPSCOR/TERRACLIMATE')
	assert sources[1]['source'] == 'GEE Community Catalog'
	assert sources[2] == {'source': 'Earth Engine asset', 'title': 'users/someone/an_image', 'licence': None,
	                      'page': 'https://code.earthengine.google.com/?asset=users/someone/an_image'}


def test_the_app_lists_the_community_catalog_as_the_package(app):
	assert app['themes'] == {'en': community.themes('en'), 'es': community.themes('es')}
	assert app['all'] == len(community.datasets())
	for theme, js in zip(COMMUNITY_THEMES, app['datasets']):
		expected = [{'id': d['id'], 'title': d['title'], 'type': d['type'], 'theme': d['theme'], 'docs': d['docs'],
		             'license': d.get('license_text') if d.get('license') == 'custom' else d.get('license')}
		            for d in community.datasets(theme)]
		assert js == expected and len(js) > 3, theme
	with pytest.raises(ValueError) as error:
		community.datasets('mountains')
	assert app['unknownTheme'] == {'error': str(error.value)}
	legacy, nothing = app['records']
	assert legacy['id'].startswith('projects/sat-io/') and nothing is None  # with or without the old prefix
	assert app['otherThemes'] == [t['key'] for t in catalog.OTHER_THEMES] == ['earth_engine', 'community']


def _ui_texts(ui, lang):
	"""The texts of LANG of the dictionary T of gee/ui.js."""
	es, en = ui.index('\tes: {'), ui.index('\ten: {')
	block = ui[es:en] if lang == 'es' else ui[en:ui.index('var METRICS')]
	return dict(re.findall(r"""['"]?([\w-]+)['"]?: '((?:[^'\\]|\\.)*)'""", block))


def test_the_app_offers_the_data_of_earth_engine():
	"""The widgets of the two themes of catalog.OTHER_THEMES have the names of the QGIS plugin, in both languages."""
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		ui = f.read()
	en, es = _ui_texts(ui, 'en'), _ui_texts(ui, 'es')
	assert {k: en[k] for k in ('assetId', 'read', 'band', 'useAs', 'use_collection', 'use_image', 'bandScale',
	                           'bandOffset', 'unit', 'communityTheme', 'dataset')} == {
		'assetId': 'Earth Engine ID', 'read': 'Read', 'band': 'Band', 'useAs': 'Use as',
		'use_collection': 'Images with dates (collection)', 'use_image': 'Fixed image (image)',
		'bandScale': 'Band scale', 'bandOffset': 'Band offset', 'unit': 'Unit (UDUNITS)',
		'communityTheme': 'Theme of the catalog', 'dataset': 'Dataset'}
	assert set(en) == set(es)


# The panel of the app (gee/ui.js, with catalog.js and core.js) in Node, driven as a user would: the themes, an ID read,
# its band, scale, offset, unit and use, then the map, its GeoTIFF, the time series, the comparison of periods, the
# trends, a condition (where), the errors, the same data as a fixed image, an image, a table, an ID that is not there,
# the GEE Community Catalog in Spanish and back to a variable. Its ui and ee compute nothing (see the comments).
PANEL = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
// an object ee that computes nothing: its objects answer every method; evaluate answers ANSWER (or, for 'rows', a row
// of each ee.Feature made since the last evaluate, as seriesTable makes them); getDownloadURL gives a link and keeps
// the name of the file; ee.data.getAsset answers input.assets
var TAG = '__ee__', answer = null, features = [], files = [];
function object() {
	return new Proxy({}, {get: function (t, p) {
		return p === TAG ? true : typeof p === 'symbol' ? undefined : call(p);
	}});
}
function call(name) {
	return new Proxy(function () {
		var args = Array.prototype.slice.call(arguments);
		if (name === 'Feature' && args[1] && args[1].date) features.push(args[1]);
		if (name === 'map' && typeof args[0] === 'function') args[0](object());
		// the share of tidal land of the region, asked beside the analyses (noteTide): none, without taking the rows
		if (name === 'Dictionary' && args[0] && args[0].tidal) return {evaluate: function (f) { f({tidal: [input.tidal || 0]}); }};
		if (name === 'evaluate') {
			var a = answer === 'rows' ? {features: features.map(function (p, i) {
				return {properties: {region: 'Map view', date: p.date, value: 10 + i % 7 + i / 10, n_pixels: 4, n_images: 1}};
			})} : answer;
			features = [];
			args[0](a, undefined);
		}
		if (name === 'getDownloadURL') {
			files.push(typeof args[0] === 'object' ? args[0].name : args[2]);
			args[args.length - 1]('https://example.org/download', undefined);
		}
		return object();
	}, {get: function (t, p) { return p === TAG ? true : typeof p === 'symbol' ? undefined : call(name + '.' + p); }});
}
var later = [];  // the answers of ee.data.getAsset held back, for the IDs of input.later (a slow read)
var data = {getAsset: function (id, done) {
	function answer() { return input.assets[id] ? done(input.assets[id]) : done(null, 'Asset ' + id + ' not found'); }
	if ((input.later || []).indexOf(id) >= 0) return later.push(answer);
	return answer();
}};
global.ee = new Proxy({}, {get: function (t, p) { return p === 'data' ? data : call(p); }});
// a ui that draws nothing: each widget keeps its options, its widgets and whether it is greyed out
function Widget(kind, opts) {
	this.kind = kind;
	this.opts = opts || {};
	this.children = [];
	this.disabled = false;
}
Widget.prototype.style = function () {  // the style given and set (shown: whether a section is unfolded)
	var self = this;
	self.styles = self.styles || {};
	return {set: function (k, v) { self.styles[k] = v; }};
};
Widget.prototype.setLabel = function (v) { this.opts.label = v; };
Widget.prototype.add = function (w) { this.children.push(w); };
Widget.prototype.clear = function () { this.children = []; };
Widget.prototype.setDisabled = function (v) { this.disabled = Boolean(v); };
Widget.prototype.setValue = function (v) { this.opts.value = v; };
Widget.prototype.getValue = function () { return this.opts.value; };
Widget.prototype.setLayout = function () {};
function widgets() {  // only the panels have widgets (disable in ui.js greys out those of a panel, or the widget)
	var self = this;
	return {forEach: function (f) { self.children.forEach(f); }, reset: function () {}, remove: function () {},
		set: function (i, w) { self.children[i] = w; }};
}
var map = new Widget('Map'), layers = [];
function nothing() {}
var drawing = {setShown: nothing, setLinked: nothing, setDrawModes: nothing, onDraw: nothing, setShape: nothing,
	layers: function () { return {reset: nothing}; }};
map.setOptions = map.setCenter = map.centerObject = map.onClick = function () {};
map.drawingTools = function () { return drawing; };
map.layers = function () { return {remove: function () {}, add: function (l) { layers.push(l.name); }}; };
map.setControlVisibility = function () {};
map.addLayer = function (img, vis, name) { layers.push(name); return {}; };
map.getBounds = function () { return [-3.62, 36.86, -3.50, 36.93]; };
var root = new Widget('root');
root.widgets = widgets;
global.ui = {
	Map: Object.assign(function () { return map; }, {
		Layer: function (img, vis, name) {
			var l = {name: name};
			l.setEeObject = nothing;
			l.setName = function (n) { l.name = n; };
			return l;
		},
		Linker: nothing}),
	Slider: function (o) { return new Widget('Slider', o); },
	SplitPanel: function (o) { return new Widget('SplitPanel', o); },
	Panel: Object.assign(function (items, layout, style) {
		var w = new Widget('Panel');
		w.widgets = widgets;
		w.styles = Object.assign({}, style);
		if (Array.isArray(items)) w.children = items.slice();
		return w;
	}, {Layout: {flow: function () {}}}),
	Label: function (value, style, url) {
		return new Widget('Label', typeof value === 'object' ? value : {value: value, url: url});
	},
	Select: function (o) { return new Widget('Select', o); },
	Textbox: function (o) { return new Widget('Textbox', o); },
	Button: function (o) { return new Widget('Button', o); },
	Checkbox: function (o) { return new Widget('Checkbox', o); },
	Chart: function (table, type, options) { return new Widget('Chart', {table: table, type: type, options: options}); },
	Thumbnail: function (o) { return new Widget('Thumbnail', o); },
	root: root
};
var GEE = process.argv[process.argv.length - 1];
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(GEE, f), 'utf8'), {filename: f});
});
CATALOG.community = input.community;  // those of the package, whatever the catalog.js there is
CATALOG.other_themes = input.other_themes;
// the topographic wetness index as gee/build.py writes it from the package (fk and fb: the kind of its formula and
// its bands), whatever the catalog.js there is
if (input.twi) {
	CATALOG.variables = CATALOG.variables.filter(function (v) { return v.ref !== input.twi.ref; }).concat([input.twi]);
}
vm.runInThisContext(fs.readFileSync(path.join(GEE, 'ui.js'), 'utf8'), {filename: 'ui.js'});

var controls = root.children[0], results = root.children[2], legend = map.children[0];
function all(w, out) {
	out = out || [];
	out.push(w);
	w.children.forEach(function (c) { all(c, out); });
	return out;
}
function find(panel, kind, test) {
	return all(panel).filter(function (w) { return w.kind === kind && (!test || test(w)); });
}
function texts(panel) {
	return find(panel, 'Label').map(function (w) { return w.opts.value; }).filter(function (v) { return v; });
}
function button(label) {
	return find(controls, 'Button', function (w) { return w.opts.label === label; })[0];
}
function selectWith(value) {
	return find(controls, 'Select', function (w) {
		return (w.opts.items || []).some(function (i) { return i.value === value; });
	})[0];
}
function textbox(test) {
	return find(controls, 'Textbox', test)[0];
}
function idBox() {
	return textbox(function (w) { return w.opts.placeholder === 'e.g. IDAHO_EPSCOR/TERRACLIMATE'; });
}
function field(placeholder) {
	return textbox(function (w) { return w.opts.placeholder === placeholder; });
}
function check(label) {
	return find(controls, 'Checkbox', function (w) { return w.opts.label === label; })[0];
}
function read(id, evaluated) {
	idBox().opts.value = id;
	answer = evaluated;
	button('Read').opts.onClick();
}
function last() {  // what the results say: the bold title, the charts and the last message
	var charts = find(results, 'Chart');
	return {texts: texts(results).slice(1), charts: charts.map(function (c) {
		return {type: c.opts.type, title: c.opts.options && c.opts.options.title,
			axis: c.opts.options && c.opts.options.vAxis && c.opts.options.vAxis.title,
			head: c.opts.type === 'Table' ? c.opts.table[0] : null};
	})};
}
function legendTitle() {
	return texts(legend)[0];
}
var out = {};
out.themes = selectWith('earth_engine').opts.items.map(function (i) { return i.value; });
selectWith('earth_engine').opts.onChange('earth_engine');
out.empty = texts(controls);
button('Add to the map').opts.onClick();
out.mapBeforeReading = last();
// a region: the view of the map
answer = {info: {area: 8e7, centroid: [-3.56, 36.9], total: 8e7, boundsArea: 9e7}, n: 1};
selectWith('view').opts.onChange('view');
button('Use the map view').opts.onClick();
// TerraClimate, as the Code Editor writes it
read(' ee.ImageCollection("IDAHO_EPSCOR/TERRACLIMATE") ', {bands: ['aet', 'pr'], scales: {aet: 4638.3, pr: 4638.3},
	dated: true});
out.read = {texts: texts(controls), use: selectWith('collection').opts.value,
	useDisabled: selectWith('collection').disabled,
	bands: selectWith('pr').opts.items.map(function (i) { return i.value; }), band: selectWith('pr').opts.value,
	id: idBox().opts.value};
selectWith('pr').opts.onChange('pr');
field('1').opts.onChange('0.5');
field('0').opts.onChange('2');
field('e.g. mm, degC, kg m-2, 1').opts.onChange('mm month-1');
selectWith('pr').opts.onChange('pr');  // the same band: what was written stays
out.sameBand = [field('1').opts.value, field('0').opts.value, field('e.g. mm, degC, kg m-2, 1').opts.value];
selectWith('pr').opts.onChange('aet');  // another band: its own scale, offset and unit, unknown
out.otherBand = [field('1').opts.value, field('0').opts.value, field('e.g. mm, degC, kg m-2, 1').opts.value];
selectWith('pr').opts.onChange('pr');
field('e.g. mm, degC, kg m-2, 1').opts.onChange('mm month-1');
out.filters = ['clouds and shadows', 'water', 'snow', 'aerosols'].map(function (f) {
	return [check(f).opts.value, check(f).disabled];
});
out.controls = texts(controls);
// the map, its GeoTIFF, the time series and its CSV
answer = {value_lo: 2, value_hi: 80};
button('Add to the map').opts.onClick();
out.map = {layer: layers[layers.length - 1], legend: legendTitle(), results: last()};
find(results, 'Button', function (w) { return w.opts.label === 'Download GeoTIFF'; })[0].opts.onClick();
answer = 'rows';
button('Compute the time series').opts.onClick();
out.series = last();
find(results, 'Button', function (w) { return w.opts.label === 'Download CSV'; })[0].opts.onClick();
// the comparison of two periods: its map and its series
check('Compare with another period').opts.onChange(true);
answer = {value_lo: -5, value_hi: 5};
button('Add to the map').opts.onClick();
out.compareMap = {layer: layers[layers.length - 1], results: last()};
answer = 'rows';
button('Compute the time series').opts.onClick();
out.compareSeries = last();
check('Compare with another period').opts.onChange(false);
// the trends of 2015-2025
textbox(function (w) { return w.opts.value === '2025-01-01'; }).opts.onChange('2015-01-01');
answer = 'rows';
button('Trend table').opts.onClick();
out.trendTable = last();
answer = {value_lo: -1, value_hi: 1};
button('Trend map').opts.onClick();
out.trendMap = {layer: layers[layers.length - 1], legend: legendTitle(), results: last()};
// only the pixels above 1500 m
check('a variable is between two values').opts.onChange(true);
answer = {value_lo: 2, value_hi: 80};
button('Add to the map').opts.onClick();
out.where = {layer: layers[layers.length - 1], results: last()};
check('a variable is between two values').opts.onChange(false);
// a scale that is not a number, a unit that is not UDUNITS
field('1').opts.onChange('abc');
button('Add to the map').opts.onClick();
out.badScale = last();
field('1').opts.onChange('0.1');
field('e.g. mm, degC, kg m-2, 1').opts.onChange('m²');
button('Compute the time series').opts.onClick();
out.badUnit = last();
field('e.g. mm, degC, kg m-2, 1').opts.onChange('mm');
// several bands combined on each pixel: Combine bands, the band chosen checked first, then another one
var combine = selectWith('one');
out.combine = {items: combine.opts.items.map(function (i) { return i.value; }), value: combine.opts.value};
combine.opts.onChange('sum');
function bandChecks() {
	return find(controls, 'Checkbox', function (w) { return / · [0-9.,]+ m$/.test(w.opts.label); });
}
out.combine.checks = bandChecks().map(function (w) { return [w.opts.label, w.opts.value]; });
out.combine.bandSelect = Boolean(selectWith('pr'));
out.combine.controls = texts(controls);
button('Add to the map').opts.onClick();
out.combine.one = last();  // one band checked: not yet
bandChecks()[0].opts.onChange(true);  // aet
answer = {value_lo: 2, value_hi: 80};
button('Add to the map').opts.onClick();
out.combine.map = {layer: layers[layers.length - 1], legend: legendTitle()};
selectWith('one').opts.onChange('one');
out.combine.back = {band: selectWith('pr').opts.value, checks: bandChecks().length};
// the same collection as a fixed image (the mosaic of its images): no dates
selectWith('image').opts.onChange('image');
out.fixed = {controls: texts(controls), series: button('Compute the time series').disabled,
	trends: [button('Trend table').disabled, button('Trend map').disabled],
	compare: check('Compare with another period').disabled, metric: selectWith('median').disabled};
answer = {value_lo: 2, value_hi: 80};
button('Add to the map').opts.onClick();
out.fixed.layer = layers[layers.length - 1];
out.fixed.legend = legendTitle();
find(results, 'Button', function (w) { return w.opts.label === 'Download GeoTIFF'; })[0].opts.onClick();
button('Compute the time series').opts.onClick();  // greyed out: what if it were not
out.fixed.seriesAnyway = last();
// an image, a table and an ID that is not there
read('WORLDCLIM/V1/BIO', {bands: ['bio01', 'bio12'], scales: {bio01: 927.67, bio12: 927.67}, dated: false});
out.image = {use: selectWith('image').opts.value, disabled: selectWith('image').disabled, texts: texts(controls)};
read('projects/someone/assets/regions', null);
out.table = last();
read('projects/someone/assets/missing', null);
out.missing = last();
// the GEE Community Catalog, in Spanish
button('Español').opts.onClick();
selectWith('community').opts.onChange('community');
out.community = {themes: selectWith('Hydrology').opts.items};
selectWith('Hydrology').opts.onChange('Elevation and Bathymetry');
var datasets = find(controls, 'Select', function (w) {
	return w.opts.placeholder === 'Elige el conjunto de datos';
})[0];
out.community.datasets = datasets.opts.items;
answer = {bands: ['b1'], scales: {b1: 30}, dated: false};
datasets.opts.onChange('projects/sat-io/open-datasets/FABDEM');
out.community.id = find(controls, 'Textbox', function (w) {
	return w.opts.placeholder === 'p. ej. IDAHO_EPSCOR/TERRACLIMATE';
})[0].opts.value;
out.community.texts = texts(controls);
out.community.page = find(controls, 'Label', function (w) {
	return w.opts.value === 'Página del conjunto de datos';
}).map(function (w) { return w.opts.url; });
out.community.use = selectWith('image').opts.value;
out.community.useDisabled = selectWith('image').disabled;  // tiles without dates: only their mosaic, a fixed image
// back to a variable of the catalog
button('English').opts.onClick();
selectWith('vegetation').opts.onChange('vegetation');
out.back = {variables: Boolean(selectWith(27)), clouds: [check('clouds and shadows').opts.value,
	check('clouds and shadows').disabled]};
function theme(key) {
	selectWith('earth_engine').opts.onChange(key);
}
function metricSelects() {  // of the map, of each step of the series and of each year of the trends
	return find(controls, 'Select', function (w) {
		return (w.opts.items || []).some(function (i) { return i.value === 'count'; });
	});
}
// an ID whose reading fails late, after the map of a variable was computed: the map keeps the results panel, and the
// error is under the ID
theme('earth_engine');
read('projects/someone/assets/slow', null);
theme('vegetation');
answer = {value_lo: 0.1, value_hi: 0.8};
button('Add to the map').opts.onClick();
out.late = {map: last()};
later.shift()();
out.late.after = last();
theme('earth_engine');
out.late.controls = texts(controls);
// a big region (50,000 km²): Sentinel-2 by its ID only for regions up to 5,000 km², as in the catalog; a band of
// bigger pixels and the same collection as a fixed image are computed
answer = {info: {area: 5e10, centroid: [-3.56, 36.9], total: 5e10, boundsArea: 6e10}, n: 1};
button('Use the map view').opts.onClick();
read('COPERNICUS/S2_SR_HARMONIZED', {bands: ['B4', 'B1'], scales: {B4: 10, B1: 60}, dated: true});
answer = {value_lo: 0, value_hi: 3000};
button('Add to the map').opts.onClick();
out.fine = {s2: last()};
answer = 'rows';
button('Compute the time series').opts.onClick();
out.fine.series = last();
selectWith('B4').opts.onChange('B1');
answer = {value_lo: 0, value_hi: 3000};
button('Add to the map').opts.onClick();
out.fine.coarse = last();
selectWith('B4').opts.onChange('B4');
selectWith('image').opts.onChange('image');
button('Add to the map').opts.onClick();
out.fine.fixed = last();
answer = {info: {area: 8e7, centroid: [-3.56, 36.9], total: 8e7, boundsArea: 9e7}, n: 1};
button('Use the map view').opts.onClick();
// a fixed image keeps the unit given, whatever the metric its select greyed out holds (a sum would make a total of a
// rate per month)
read('IDAHO_EPSCOR/TERRACLIMATE', {bands: ['aet', 'pr'], scales: {aet: 4638.3, pr: 4638.3}, dated: true});
selectWith('pr').opts.onChange('pr');
field('e.g. mm, degC, kg m-2, 1').opts.onChange('mm month-1');
metricSelects()[0].opts.onChange('sum');
selectWith('image').opts.onChange('image');
answer = {value_lo: 2, value_hi: 80};
button('Add to the map').opts.onClick();
out.fixedRate = legendTitle();
// SCF (Snow) takes only the mean: the data of Earth Engine let the metrics change, and back in Snow they are the mean
theme('snow');
selectWith(105).opts.onChange(105);
answer = {value_lo: 0, value_hi: 100};
button('Make the animation').opts.onClick();  // the variable chosen: its frames are the mean too
out.scfAnimation = last();
theme('earth_engine');
read('IDAHO_EPSCOR/TERRACLIMATE', {bands: ['aet', 'pr'], scales: {aet: 4638.3, pr: 4638.3}, dated: true});
out.scf = {enabled: metricSelects().map(function (w) { return !w.disabled; })};
metricSelects()[0].opts.onChange('median');
metricSelects()[1].opts.onChange('max');
metricSelects()[2].opts.onChange('max');
theme('snow');
out.scf.selects = metricSelects().map(function (w) { return [w.opts.value, w.disabled]; });
answer = {value_lo: 0, value_hi: 100};
button('Add to the map').opts.onClick();
out.scf.map = last();
answer = 'rows';
button('Compute the time series').opts.onClick();
out.scf.series = last();
answer = 'rows';
button('Trend table').opts.onClick();
out.scf.trends = last();
// each frame between the percentiles of its own values (one request: a list with those of each frame)
answer = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(function (i) { return {value_lo: i, value_hi: 50 + i}; });
button('Make the animation').opts.onClick();
out.scf.animation = last();
out.files = files;
process.stdout.write(JSON.stringify(out));
"""


def test_the_panel_of_the_app_computes_the_data_of_earth_engine():
	"""The data read feed the maps, series, trends and comparisons of the variables, named by their ID and band and
	with their unit, without pixel filters; as a fixed image they have only the map; each band has its own scale,
	offset and unit; the errors are those of the package."""
	if not shutil.which('node'):
		pytest.skip('no Node')
	with open(os.path.join(GEE, 'ui.js'), encoding='utf-8') as f:
		en = _ui_texts(f.read(), 'en')
	data = {'community': _build().community_index(), 'other_themes': catalog.OTHER_THEMES, 'assets': {
		'IDAHO_EPSCOR/TERRACLIMATE': {'type': 'IMAGE_COLLECTION', 'properties': {'title': 'TerraClimate'}},
		'WORLDCLIM/V1/BIO': {'type': 'IMAGE', 'properties': {}},
		'projects/sat-io/open-datasets/FABDEM': {'type': 'IMAGE_COLLECTION', 'properties': {}},
		'COPERNICUS/S2_SR_HARMONIZED': {'type': 'IMAGE_COLLECTION', 'properties': {}},
		'projects/someone/assets/regions': {'type': 'TABLE'}}, 'later': ['projects/someone/assets/slow']}
	run = subprocess.run(['node', '-e', PANEL, GEE], input=json.dumps(data), capture_output=True, text=True,
	                     timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['themes'] == [t['key'] for t in catalog.THEMES] + ['earth_engine', 'community', 'all']
	assert en['readFirst'] in out['empty'] and out['mapBeforeReading']['texts'] == [en['readFirst']]
	# what was read: a collection with dates, its bands and its source
	read = out['read']
	assert (read['id'], read['use'], read['useDisabled'], read['bands'], read['band']) == \
		('IDAHO_EPSCOR/TERRACLIMATE', 'collection', False, ['aet', 'pr'], 'aet')  # the first band, as describe_asset
	assert f"TerraClimate · {en['src_data']} · {en['type_image_collection']} · {en['licenceInPage']}" in read['texts']
	assert out['sameBand'] == ['0.5', '2', 'mm month-1'] and out['otherBand'] == ['', '', '']
	assert out['filters'] == [[False, True]] * 4  # no pixel filters: greyed out, off
	assert any(t.startswith(en['customFilters']) for t in out['controls'])
	# the map, the series, the comparison and the trends: named by the ID and the band, with the unit given
	name = 'IDAHO_EPSCOR/TERRACLIMATE pr · Map view'
	assert out['map']['layer'] == f'{name} · Median · 2025-01-01/2025-12-31'
	assert out['map']['legend'] == out['map']['layer'] + ' [mm month-1]'
	series, = out['series']['charts']
	assert series['title'].startswith(name) and series['axis'] == 'pr [mm month-1]'
	assert out['compareMap']['layer'] == f'{name} · Median · 2020-01-01/2020-12-31 − 2025-01-01/2025-12-31'
	assert out['compareSeries']['charts'][0]['axis'] == 'pr [mm month-1]'
	table = out['trendTable']['charts'][0]
	assert table['type'] == 'Table' and table['head'][-1] == 'Sen ([mm month-1]/year)'
	assert out['trendMap']['legend'].endswith('[mm month-1] / year')
	assert out['where']['layer'].startswith(f'{name} (ELEVATION ≥ 1500 [m])')
	# the errors of what was written, as the package says them
	assert out['badScale']['texts'] == ['Band scale: "abc" is not a number.']
	with pytest.raises(ValueError) as error:
		services.make_spec(None, None, '2025-01-01', '2025-12-31', collection='IDAHO_EPSCOR/TERRACLIMATE', band='pr',
		                   unit='m²')
	assert out['badUnit']['texts'] == [str(error.value)]
	# several bands combined on each pixel (Combine bands): the band chosen checked first, the bands with their pixel
	# size, the note; one band checked is not enough; the result named by the reducer and the bands, in their order
	combined = out['combine']
	assert combined['items'] == ['one', 'sum', 'mean'] and combined['value'] == 'one'
	assert combined['checks'] == [['aet · 4638.3 m', False], ['pr · 4638.3 m', True]]
	assert not combined['bandSelect'] and any(t.startswith(en['combineNote']) for t in combined['controls'])
	assert not any(t.startswith(en['combineScales'][:30]) for t in combined['controls'])  # the same pixel size
	assert combined['one']['texts'] == [en['combineTwo']]
	assert combined['map']['layer'].startswith('IDAHO_EPSCOR/TERRACLIMATE sum of aet, pr · Map view · Median')
	assert combined['map']['legend'].endswith('[mm]')
	assert combined['back'] == {'band': 'pr', 'checks': 0}  # one band again, the one chosen
	assert {'combine', 'combine_one', 'combine_sum', 'combine_mean', 'combineNote', 'combineTwo',
	        'combineScales'} <= set(en)
	# as a fixed image (the mosaic of its images): only the map, without dates
	fixed = out['fixed']
	assert fixed['series'] and fixed['trends'] == [True, True] and fixed['compare'] and fixed['metric']
	assert any(t.startswith(en['staticNote']) for t in fixed['controls'])
	assert fixed['layer'] == name and fixed['legend'] == name + ' [mm]'
	with pytest.raises(ValueError) as error:
		variable.check_dates(services.make_spec(image='IDAHO_EPSCOR/TERRACLIMATE', band='pr'))
	assert fixed['seriesAnyway']['texts'] == [str(error.value)]
	assert out['files'] == ['TERRACLIMATE_pr_Map_view_Median_2025-01-01_2025-12-31',
	                        'TERRACLIMATE_pr_Map_view_Mean_monthly_mean', 'TERRACLIMATE_pr_Map_view']
	# an image is only a fixed image; a table and an ID that is not there say so
	assert out['image']['use'] == 'image' and out['image']['disabled']
	assert out['table']['texts'][0].startswith('projects/someone/assets/regions is a table (ee.FeatureCollection)')
	assert out['missing']['texts'][0].startswith('Earth Engine has no image or collection projects/someone/assets/'
	                                             'missing, or this app cannot read it')
	# the GEE Community Catalog, in Spanish: its themes and datasets, and the one chosen read
	com = out['community']
	assert com['themes'] == [{'value': t['theme'], 'label': f"{t['name']} ({t['datasets']})"}
	                         for t in community.themes('es')]
	kinds = {'image_collection': 'colección', 'image': 'imagen'}
	assert com['datasets'] == [{'value': d['id'], 'label': f"{d['title']} · {kinds[d['type']]}"}
	                           for d in community.datasets('Elevation and Bathymetry')]
	rec = community.record('projects/sat-io/open-datasets/FABDEM')
	assert com['id'] == rec['id'] and com['page'] == [rec['docs']] and com['use'] == 'image' and com['useDisabled']
	assert any(rec['title'] in t and 'Catálogo de la comunidad de GEE' in t and rec['license'] in t
	           for t in com['texts'])
	# back to a variable of the catalog, with its pixel filters
	assert out['back'] == {'variables': True, 'clouds': [True, False]}
	# a read that fails after a computation started leaves its result, and says why under the ID
	late = out['late']
	# over it, the warning of its period (Sentinel-2 SR from 2017-03-28: see monitoreo.coverage), under it its data
	assert late['map']['texts'][0] == ('⚠ The images of COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, '
	                                   'Level-2A (SR)) start on 2017-03-28: the period asked for begins on 2015-01-01, '
	                                   'so its first 2 years have no data.')
	assert late['map']['texts'][1] == 'NDVI Sentinel-2 · Map view · Median · 2015-01-01/2025-12-31'
	assert late['map']['texts'][-2] == 'Data: COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))'
	assert late['map']['texts'][-1].startswith('Disclaimer: ')  # monitoreo.about.DISCLAIMER
	assert late['after'] == late['map']
	assert any(t.startswith('Earth Engine has no image or collection projects/someone/assets/slow, or this app cannot')
	           for t in late['controls'])
	# Sentinel-2 by its ID: only for regions up to 5,000 km² (pixels of 20 m or less), but not as a fixed image
	fine = out['fine']
	too_big = ('COPERNICUS/S2_SR_HARMONIZED B4 has pixels of 10 m: collections of images with pixels of 20 m or less, '
	           'like Sentinel-2, are only available for regions up to 5,000 km² (this one has 50,000).')
	assert fine['s2']['texts'] == [too_big] and fine['series']['texts'] == [too_big]
	assert fine['coarse']['texts'][0] == 'COPERNICUS/S2_SR_HARMONIZED B1 · Map view · Median · 2015-01-01/2025-12-31'
	assert fine['fixed']['texts'][0] == 'COPERNICUS/S2_SR_HARMONIZED B4 · Map view'
	# a fixed image has no metric: its unit is the one given, as services._unit (make_spec gives it no metric)
	assert out['fixedRate'] == 'IDAHO_EPSCOR/TERRACLIMATE pr · Map view [mm month-1]'
	assert services._unit(services.make_spec(image='IDAHO_EPSCOR/TERRACLIMATE', band='pr', unit='mm month-1',
	                                         metric='sum')) == 'mm month-1'
	# SCF takes only the mean again after the data of Earth Engine changed the metrics
	scf = out['scf']
	# the metric of the map, of the animation, of the time series and of the trends
	assert scf['enabled'] == [True] * 5 and scf['selects'] == [['mean', True]] * 5
	assert scf['map']['texts'][0] == 'SCF Landsat · Map view · Mean · 2015-01-01/2025-12-31'
	assert scf['series']['charts'][0]['title'] == 'SCF Landsat · Map view · Mean monthly · mean'
	assert 'Trends (Mann-Kendall and Sen) · mean' in ' '.join(scf['trends']['texts'] +
	                                                           [c.get('title') or '' for c in scf['trends']['charts']])
	# its animation too, a frame per year of the mean (the select of the animation, greyed out, cannot change it)
	assert out['scfAnimation']['texts'][0] == 'SCF Landsat · Map view · Mean · 2015-01-01/2025-12-31'
	assert scf['animation']['texts'][0] == 'SCF Landsat · Map view · Mean · 2015-01-01/2025-12-31'
	assert scf['animation']['texts'][1].startswith('11 frames, with the same colours (from 0 to 60): 2015, 2016, 2017')
	# (from the lowest to the highest of the percentiles of its frames)
	assert scf['animation']['texts'][2].startswith('Colours: from the lowest of the percentiles 1 to the highest')
