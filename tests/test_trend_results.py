"""The results of the trends in the viewer, the chart of Python and the command line (issue #569), without Earth Engine: the
card says whether a significant trend holds with MK-AR1, the warnings of a report in Spanish are in Spanish, Sen's line is
at its place when the first year has no value, and the command line leaves out the warning of Google about grpcio."""
import json
import os
import shutil
import subprocess
import sys
import warnings

import pytest

from monitoreo import charts, cli, publish, trends, warnings_es

ASSETS = os.path.join(os.path.dirname(publish.__file__), 'viewer', 'assets')
CARD = r"""
var fs = require('fs'), vm = require('vm');
var args = JSON.parse(process.argv[process.argv.length - 1]), made = [];
function el(tag, attrs) {
	var kids = Array.prototype.slice.call(arguments, 2).flat(Infinity).filter(Boolean);
	var node = {tag: tag, kids: kids, clientWidth: 800, append: function () { kids.push.apply(kids, arguments); },
		replaceChildren: function () { kids.push.apply(kids, arguments); }};
	return node;
}
function texts(n) { return typeof n === 'string' ? [n] : Array.isArray(n) ? n.flatMap(texts) : n && n.kids ? n.kids.flatMap(texts) : []; }
global.window = {matchMedia: function () { return {matches: false, addEventListener: function () {}}; }};
global.document = {documentElement: {}};
global.getComputedStyle = function () { return {colorScheme: 'light', getPropertyValue: function () { return ''; }}; };
global.MO = {el: el, css: function () { return '#000000'; }, num: function (v) { return String(v); }, signed: String,
	pValue: function (p) { return p < 0.001 ? '< 0.001' : String(p); },
	L: args.lang === 'es' ? function (en, es) { return es; } : function (en) { return en; },
	MONTHS: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
	text: async function () { return args.csv; }};
global.vega = {read: function (text) {
	var lines = text.trim().split('\n'), head = lines[0].split(',');
	return lines.slice(1).map(function (l) {
		var r = {};
		l.split(',').forEach(function (v, i) { r[head[i]] = v; });
		return r;
	});
}};
global.vegaEmbed = async function () { return {}; };
vm.runInThisContext(fs.readFileSync(args.path, 'utf8'));
var box = el('div');
MO.chart.render(box, {id: 'r', chart: 'trends', csv: 't.csv', step: 'annual', slope_unit: 'x', alpha: 0.05, test: args.test}, '')
	.then(function () { console.log(JSON.stringify(texts(box))); });
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
@pytest.mark.parametrize('lang, test, significant, p_ar1, said', [
	('en', 'mk', True, '0.09', 'but not if each year depends on the one before (MK-AR1, p = 0.09)'),
	('es', 'mk', True, '0.09', 'pero no si cada año depende del anterior (MK-AR1, p = 0.09)'),
	('en', 'mk', True, '0.0001', 'also if each year depends on the one before (MK-AR1, p < 0.001)'),
	('en', 'mk', False, '0.5', None),  # not significant: nothing to add
	('en', 'mk', True, '', None),  # fewer than 8 years
	('en', 'mk-ar1', True, '0.01', None),  # the test of the card already
])
def test_the_card_of_a_trend_says_the_result_of_mk_ar1(lang, test, significant, p_ar1, said):
	csv = ('region,part,key,label,n,tau,z,p_value,significant,slope,intercept,first_year,last_year,p_ar1\n'
	       f'A,0,all,year,41,0.49,4.5,0.0000067,{significant},0.0026,0.25,1985,2026,{p_ar1}\n')
	args = {'path': os.path.join(ASSETS, 'charts.js'), 'lang': lang, 'csv': csv, 'test': test}
	run = subprocess.run(['node', '-e', CARD, json.dumps(args)], capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout.strip().splitlines()[-1])
	assert [t for t in out if 'MK-AR1, ' in t] == ([said] if said else []), out


def test_the_warnings_of_a_report_in_spanish_are_in_spanish():
	known = ('the common trend of the regional Kendall test is not significant when each year depends on the one before '
	         '(p_ar1 >= 0.05): it rests on taking the years as independent')
	res = {'warnings': [known, 'A warning without a translation.', known]}
	assert publish._provenance(res)['warnings'] == [known, 'A warning without a translation.']
	assert publish._provenance(res, 'es')['warnings'] == [warnings_es.spanish(known), 'A warning without a translation.']
	assert 'si cada año depende del anterior' in warnings_es.spanish(known)
	with open(os.path.join(ASSETS, 'report.js'), encoding='utf-8') as f:
		assert 'detalle en inglés' not in f.read()


def test_the_sen_line_of_the_chart_begins_at_the_first_year_with_a_value(monkeypatch):
	"""The intercept of a trend is at the first year of the period: without a value there, the line came out moved."""
	figure = pytest.importorskip('matplotlib.figure')
	drawn = []
	monkeypatch.setattr(charts, '_png', lambda fig, path=None: drawn.append(fig) or b'')
	assert figure
	yearly = [{'region': 'A', 'part': 0, 'year': y, 'value': None if y < 2003 else 0.1 * (y - 2000)} for y in range(2000, 2011)]
	charts.trends_png(yearly, trends.trend_rows(yearly, 'annual', 2000))
	line = next(x for x in drawn[0].axes[0].lines if x.get_linestyle() == '--')
	assert list(line.get_xdata()) == [2003, 2010]
	assert list(line.get_ydata()) == pytest.approx([0.3, 1.0])


GOOGLE = ('Package google.api_core depends on grpcio, currently installed at version 1.82.3. grpcio < 1.83.0 does not support '
          'Post-Quantum Cryptography (PQC).')


def test_the_command_line_leaves_out_only_the_warning_of_grpcio(monkeypatch):
	monkeypatch.setattr(cli, '_main', lambda argv: [warnings.warn(t, c) for t, c in (
		(GOOGLE, FutureWarning), (GOOGLE.replace('grpcio', 'google.protobuf', 1), FutureWarning), ('Another.', FutureWarning))])
	with warnings.catch_warnings(record=True) as seen:
		warnings.simplefilter('always')
		cli.main([])
	assert [str(w.message).split(',')[0] for w in seen] == ['Package google.api_core depends on google.protobuf', 'Another.']


def test_earth_engine_is_not_imported_before_that_filter():
	"""google.api_core warns when it is imported: the filter of cli.main has to be there before."""
	run = subprocess.run([sys.executable, '-c', 'import sys, monitoreo.cli; print("google.api_core" in sys.modules)'],
	                     capture_output=True, text=True, timeout=60, env={**os.environ, 'PYTHONPATH': os.path.dirname(os.path.dirname(cli.__file__))})
	assert run.stdout.strip() == 'False', run.stderr
