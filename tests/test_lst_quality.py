"""The quality filter of the land surface temperature of MODIS, its only entry of Terra by day (ref 30 is ref 15) and the
coverage of the results in words (issue 492, the daily check of 30 December 2026), without Earth Engine."""
import json
import os
import shutil
import subprocess
import warnings

import pytest

from monitoreo import catalog, coverage, sensors, services, trends, variable, warnings_es

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
node = pytest.mark.skipif(not shutil.which('node'), reason='needs node')
PRODUCTS = {'MODIS/061/MOD11A1': 'QC_Day', 'MODIS/061/MOD11A1#night': 'QC_Night', 'MODIS/061/MYD11A1': 'QC_Day',
            'MODIS/061/MYD11A1#night': 'QC_Night'}
REFS = {15: 'QC_Day', 16: 'QC_Day', 190: 'QC_Night', 191: 'QC_Night'}


class Band(int):
	"""A pixel of a QA band, with the operations of ee.Image that the filters use."""

	def rightShift(self, n):
		return Band(int(self) >> n)

	def bitwiseAnd(self, n):
		return Band(int(self) & n)

	def eq(self, n):
		return Band(int(self) == n)

	def Or(self, other):
		return Band(bool(self) or bool(other))

	def And(self, other):
		return Band(bool(self) and bool(other))


class Image:
	def __init__(self, qa, value):
		self.qa, self.value = qa, value

	def select(self, band):
		assert band == self.qa  # each product with its own band
		return Band(self.value)


def _kept(code):
	"""The rule, apart from the code: good quality, or other quality with an error of 1 K or less (bits 6-7 = 0)."""
	return code % 4 == 0 or (code % 4 == 1 and code < 64)


@pytest.mark.parametrize('product, qa', PRODUCTS.items())
def test_the_quality_filter_keeps_an_error_up_to_1_degree(product, qa):
	keep = sensors.PRODUCTS[product]['clouds']
	got = {code: bool(keep(Image(qa, code))) for code in range(256)}
	assert got == {code: _kept(code) for code in range(256)}
	assert got[0] and got[17]  # good; other quality, error <= 1 K, emissivity error <= 0.02 (most dry land)
	assert not got[65] and not got[81]  # an error up to 2 K: colder in the mountains and more often with clouds
	assert not got[2] and not got[3]  # not produced


CORE = ("var fs = require('fs'), vm = require('vm'); global.ee = {};"
        "['catalog.js', 'core.js'].forEach(function (f) { vm.runInThisContext(fs.readFileSync(f, 'utf8')); });"
        'var mo = global.MonitorEO, given = JSON.parse(fs.readFileSync(0, "utf8"));')


def _node(code, given=None, folder=GEE):
	run = subprocess.run(['node', '-e', CORE + 'process.stdout.write(JSON.stringify(' + code + '));'], input=json.dumps(given),
	                     capture_output=True, text=True, cwd=folder, timeout=60)
	assert run.returncode == 0, run.stderr[-2000:]
	return json.loads(run.stdout)


@node
def test_the_apps_keep_the_same_pixels():
	"""The rule of core.js, taken from its source (it is not exported), in the app and in the field app."""
	campo = os.path.join(os.path.dirname(GEE), 'campo', 'app', 'src', 'main', 'assets', 'www', 'lib')
	for folder in (GEE, campo):
		with open(os.path.join(folder, 'core.js'), encoding='utf-8') as f:
			text = f.read()
		start = text.index('function lstOf(')
		code = text[start:text.index('\n\t}', start) + 3]
		run = subprocess.run(['node', '-e', """
			function B(v) { return {v: Number(v), rightShift: function (n) { return B(v >> n); }, eq: function (n) { return B(v == n); },
				or: function (o) { return B(!!Number(v) || !!o.v); }, and: function (o) { return B(!!Number(v) && !!o.v); }}; }
			function bits(b, first, last) { return B((b.v >> first) & ((1 << (last - first + 1)) - 1)); }
			function modisSnowOfDay() {}
			""" + code + """
			var out = [];
			for (var c = 0; c < 256; c++) out.push(!!lstOf('Q', 'S').clouds({select: function () { return B(c); }}).v);
			process.stdout.write(JSON.stringify(out));"""], capture_output=True, text=True, timeout=60)
		assert run.returncode == 0, run.stderr[-2000:]
		assert json.loads(run.stdout) == [_kept(c) for c in range(256)]


def test_the_notes_say_the_filter():
	for ref, qa in REFS.items():
		note = catalog.find(None, ref=ref)['notes']['ft']
		assert 'an error of 1 °C or less' in note and f'{qa} bits 0-1 = 0, or bits 0-1 = 1 with bits 6-7 = 0' in note
		assert 'also under a clear sky' in note  # what the assistant says of the gaps


def test_the_lst_of_terra_is_once():
	lst = [e['ref'] for e in catalog.variables() if e['index'] == 'LST' and e['sensor'] == 'Modis']
	assert lst == [15, 16]
	assert catalog.find(None, ref=30)['ref'] == 15 and catalog.find(None, ref='30')['ref'] == 15 and catalog.find(None, ref=15)['ref'] == 15
	assert variable.entry_of(services.make_spec(ref=30, start='2020-01-01', end='2020-12-31'))['ref'] == 15
	with pytest.raises(KeyError):
		catalog.find(None, ref=9999)


@node
def test_the_lst_of_terra_is_once_in_the_app():
	assert _node('[mo.entryOf(mo.spec({ref: 30, period: ["2020-01-01", "2020-12-31"]})).ref, '
	             'CATALOG.variables.filter(function (e) { return e.ref === 30; }).length]') == [15, 0]


# the coverage in words -------------------------------------------------------------------------------------------------

STEPS = [(f'{y}-06-15', f'{y}-09-16') for y in (2018, 2019, 2020)]


def _spec(**more):
	return services.make_spec('LST', 'Modis', '2018-06-15', '2020-09-15', metric='mean', **more)


def _rows(**cover):
	return [{'region': r, 'date': a, 'value': 40, 'coverage': c, 'n_images': 90, 'n_pixels': 9} for r, c in cover.items()
	        for a, _ in STEPS]


def _said(spec, rows, least=None):
	with coverage.collect() as notes, warnings.catch_warnings():
		warnings.simplefilter('ignore')
		coverage.seen_in_part(spec, rows, STEPS, 'annual', least)
	return [w for w in notes.warnings if w.startswith('No step of')]


def test_a_region_never_seen_whole_is_said():
	text, = _said(_spec(), _rows(Tabernas=.12, Ejido=.64, Baza=1))
	assert 'has data on more than 12% of Tabernas, 64% of Ejido: ' in text and 'Baza' not in text
	assert 'also under a clear sky if their quality flag is not good enough' in text
	# keeping every step (0), or with a coverage given, only those under a half, unless they are all left out
	assert _said(_spec(), _rows(Tabernas=.12, Ejido=.64), 0)[0].count('% of ') == 1
	assert not _said(_spec(), _rows(Ejido=.64), 0) and not _said(_spec(), _rows(Tabernas=.12), .5)
	assert not _said(_spec(), _rows(Baza=.9))
	burned = services.make_spec('BURNDATE', 'Modis', '2018-06-15', '2020-09-15')  # its pixels without data: not burned
	assert not _said(burned, _rows(Baza=.03), 0) and not _said(burned, _rows(Baza=.03))
	# without pixel filters, they are not the cause
	text, = _said(_spec(quality={'clouds': False, 'snow': False}), _rows(Tabernas=.12))
	assert 'pixel filter' not in text and 'no data in the images' in text


def test_the_statistics_of_a_small_part_are_said():
	def said(spec, cover):
		with coverage.collect() as notes, warnings.catch_warnings():
			warnings.simplefilter('ignore')
			coverage.low_coverage_warning(spec, cover)
		return notes.warnings
	text, = said(_spec(), [('Tabernas', .08), ('Ejido', .49), ('Baza', .5), ('empty', 0), ('none', None)])
	assert text.startswith('LST (Modis) has data only on 8% of Tabernas, 49% of Ejido: ')
	assert not said(_spec(), [('Baza', .5)])
	many, = said(_spec(), [(f'r{i}', .1 + i / 100) for i in range(9)])
	assert ' more regions: ' in many
	es = [warnings_es.spanish(t) for t in (text, many)]
	assert 'LST (Modis) solo tiene datos en el 8 % de Tabernas, 49 % de Ejido: ' in es[0]
	assert 'regiones más: ' in es[1] and not any('pixel filter' in t for t in es)
	never, = _said(_spec(), _rows(Tabernas=.12))
	assert warnings_es.spanish(never).startswith('Ningún paso de LST (Modis) tiene datos en más del 12 % de Tabernas: ')


def test_the_comparison_has_the_coverage_of_each_period():
	def year(y, value, cover):
		return {'region': 'r', 'part': 0, 'year': y, 'value': value, 'coverage': cover}
	row, = trends.profile([year(2001, 1, .2), year(2002, 2, .4), year(2003, None, 0)], [year(2020, 3, 1)])
	assert row['coverage_reference'] == pytest.approx(.3) and row['coverage_other'] == 1  # of the years with a value
	row, = trends.profile([{'region': 'r', 'part': 0, 'year': 2001, 'value': 1}], [])
	assert 'coverage_reference' not in row  # rows without coverage
	assert {'coverage_reference', 'coverage_other'} <= set(services.COMPARISON_COLUMNS)


@node
def test_the_app_says_the_same():
	covers = [[['Tabernas', .08], ['Ejido', .49], ['Baza', .5]], [[f'r{i}', .1 + i / 100] for i in range(9)], [['Baza', .9]]]
	want = []
	for cover in covers:
		with coverage.collect() as notes, warnings.catch_warnings():
			warnings.simplefilter('ignore')
			coverage.low_coverage_warning(_spec(), cover)
		want.append(list(notes.warnings))
	got = _node('given.map(function (cover) { mo.resetNotes(); mo.lowCoverageOf(mo.spec({ref: 15, period: ["2018-06-15", '
	            '"2020-09-15"], metric: "mean"}), cover.map(function (c) { return {region: c[0], coverage: c[1]}; })); '
	            'return mo.notes().warnings; })', covers)
	assert got == want
	rows = [[{'region': 'r', 'part': 0, 'year': y, 'value': v, 'coverage': c} for y, v, c in p] for p in
	        ([(2001, 1, .2), (2002, 2, .4), (2003, None, 0)], [(2020, 3, 1)])]
	got, = _node('mo.profile(given[0], given[1])', rows)
	py, = trends.profile(*rows)
	assert (got['coverage_reference'], got['coverage_other']) == pytest.approx((py['coverage_reference'], py['coverage_other']))


def test_the_tables_of_the_statistics_show_the_coverage(monkeypatch, capsys):
	from monitoreo import cli, report
	res = {'rows': [{'region': 'Tabernas', 'mean': 40.0, 'n_pixels': 9, 'coverage': .12}], 'stats': ['mean'], 'unit': '[°C]', 'title': 't', 'scale': 1000}
	labels, body = report.item_table('region_stats', res, {'variable': 'LST', 'sensor': 'Modis'})
	assert labels[-1] == 'Coverage' and '0.12' in str(body[0][-1])
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(services, 'region_stats', lambda *a, **k: json.loads(json.dumps(res)))
	for more in ([], ['--json']):
		cli.main(['stats', 'LST', '--sensor', 'Modis', '--region', '{"wdpa_id": 1}', '--start', '2020-06-15', '--end', '2020-09-15']
		         + more)
		out = capsys.readouterr().out
		assert 'coverage' in out and '0.12' in out
