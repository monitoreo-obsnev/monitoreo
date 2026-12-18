"""The label of the Sen slope in the viewer: 'change per year' ('cambio por año') for data without a unit (issue #236),
the unit per year otherwise."""
import json
import os
import shutil
import subprocess

import pytest

VIEWER = r"""
var fs = require('fs'), vm = require('vm');
var spec = null, args = JSON.parse(process.argv[process.argv.length - 1]);
function el(tag, attrs) {
	var kids = Array.prototype.slice.call(arguments, 2);
	return {tag: tag, attrs: attrs, kids: kids, clientWidth: 800, append: function () {}, replaceChildren: function () {}};
}
global.window = {matchMedia: function () { return {matches: false, addEventListener: function () {}}; }};
global.document = {documentElement: {}};
global.getComputedStyle = function () { return {colorScheme: 'light', getPropertyValue: function () { return ''; }}; };
global.MO = {el: el, css: function () { return '#000000'; }, num: function (v) { return String(v); },
	L: args.lang === 'es' ? function (en, es) { return es; } : function (en) { return en; },
	MONTHS: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
	text: async function () { return 'region,key,label,slope,p_value,significant,tau,n\nA,1,Jan,0.01,0.01,True,0.5,20\n' +
		'A,2,Feb,-0.02,0.4,False,-0.1,20\n'; }};
global.vega = {read: function (text) {
	var lines = text.trim().split('\n'), head = lines[0].split(',');
	return lines.slice(1).map(function (l) {
		var r = {};
		l.split(',').forEach(function (v, i) { r[head[i]] = v; });
		return r;
	});
}};
global.vegaEmbed = async function (box, s) { spec = s; return {}; };
vm.runInThisContext(fs.readFileSync(args.path, 'utf8'));
MO.chart.render(el('div'), {id: 'r', chart: 'trends', csv: 't.csv', step: 'monthly', slope_unit: args.unit}, '')
	.then(function () { console.log(JSON.stringify(spec.layer[0].encoding.y.title)); });
"""


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
@pytest.mark.parametrize('lang, unit, title', [
	('es', 'por año', 'Pendiente de Sen (cambio por año)'),
	('en', 'per year', "Sen's slope (change per year)"),
	('es', '°C/año', 'Pendiente de Sen (°C/año)'),
	('es', None, 'Pendiente de Sen (cambio por año)'),  # a report without slope_unit
])
def test_the_viewer_names_the_slope_unit(lang, unit, title):
	from monitoreo import publish
	path = os.path.join(os.path.dirname(publish.__file__), 'viewer', 'assets', 'charts.js')
	run = subprocess.run(['node', '-e', VIEWER, json.dumps({'path': path, 'lang': lang, 'unit': unit})],
	                     capture_output=True, text=True, timeout=60)
	assert run.returncode == 0, run.stderr
	assert json.loads(run.stdout.strip().splitlines()[-1]) == title


def test_the_map_names_the_slope_unit():
	"""The legend and the band selector of a trend map: the band slope of data without a unit has the unit 'per year'
	('por año'), shown as 'change per year' ('cambio por año')."""
	from monitoreo import publish
	with open(os.path.join(os.path.dirname(publish.__file__), 'viewer', 'assets', 'map.js'), encoding='utf-8') as f:
		js = f.read()
	assert "T('change per year', 'cambio por año')" in js
	assert js.count('bandTitle(') == 3 and '`${band.label} (${band.unit})`' not in js
