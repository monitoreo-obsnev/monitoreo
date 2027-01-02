"""The part of a region without data in its burn severity (issue 603): its hectares and percentage in the table, a warning from
5 %, and the same in every tool. The fire of La Gomera of 2012 with Landsat 7 had 1,463.6 ha in its classes of a perimeter of
2,306 ha, and nothing said so. Without Earth Engine."""
import json
import re
import shutil
import subprocess

import pytest

from monitoreo import assistant, fire, report, report_es, services, warnings_es
from test_rgb_gee import _read

GROUPS = [{'class': -9999, 'sum': 842.1}, {'class': 0, 'sum': 201.8}, {'class': 2, 'sum': 1261.8}]


def _result(groups=GROUPS, region='Fire', index='RdNBR', **more):
	rows = fire.table(groups, region, index)
	return {'index': index, 'classes': rows, 'burned_ha': {region: sum(r['ha'] for r in rows if r['class'] >= 1)}, **more}


def test_the_table_has_the_hectares_without_data():
	rows = fire.table(GROUPS, 'Fire', 'RdNBR')
	assert [r['class'] for r in rows] == [0, 1, 2, 3]  # not a class of its own
	assert all(r['no_data_ha'] == 842.1 and r['no_data_percent'] == pytest.approx(36.52, abs=0.01) for r in rows)
	assert sum(r['ha'] for r in rows) + rows[0]['no_data_ha'] == pytest.approx(2305.7)
	assert fire.no_data_lines(_result()) == [('Fire', '842.1 ha of 2,305.7 ha (37%)')]
	assert fire.no_data_lines(_result(GROUPS[1:])) == [('Fire', '0 ha')]
	(row, *_), none = fire.table([], 'x'), fire.table([{'class': -9999, 'sum': 10.0}], 'x')
	assert row['no_data_percent'] is None and none[0]['no_data_percent'] == 100
	assert fire.no_data_lines({'classes': [{'region': 'old', 'class': 0, 'ha': 3}]}) == []  # of a version before them


def test_the_warning_from_5_percent():
	assert fire.no_data_warning(_result([{'class': -9999, 'sum': 4.9}, {'class': 1, 'sum': 95.1}])) is None
	assert fire.no_data_warning(_result([{'class': -9999, 'sum': 5.0}, {'class': 1, 'sum': 95.0}]))
	text = fire.no_data_warning(_result(), ['clouds', 'snow'], True)
	assert 'Fire (37%, 842 of its 2,306 ha)' in text and 'clouds, snow' in text and 'stripes' in text and '0 ha does not' not in text
	assert 'The hectares of each class and the burned area are those of the rest' in text
	assert ', the burned area and its perimeter are' in fire.no_data_warning(_result(perimeter='x.gpkg'))
	assert '0 ha does not mean that nothing burnt' in fire.no_data_warning(_result(GROUPS[:1]))
	stats = {'stats': [{'region': 'A', 'ha': 50.0, 'no_data_ha': 50.0, 'no_data_percent': 50.0}]}
	assert 'The statistics are those of the rest' in fire.no_data_warning(stats)


@pytest.mark.parametrize('result, filters, stripes', [
	(_result(), ['clouds', 'snow'], True), (_result(), ['water'], False), (_result(), [], False), (_result(GROUPS[:1]), [], True),
	(_result(perimeter='x.gpkg'), ['clouds'], False),
	({'stats': [{'region': f'R{i}', 'ha': 50.0, 'no_data_ha': 1e6, 'no_data_percent': 99.9} for i in range(7)]}, ['clouds'], False)])
def test_the_warning_in_spanish(result, filters, stripes):
	out = warnings_es.spanish(fire.no_data_warning(result, filters, stripes))
	assert out.startswith('La severidad del incendio no tiene datos en una parte de: ')
	assert not re.search(r'\b(the|there|more|less|than|of|data|burnt|its)\b', out), out


def test_the_assistant_and_the_report_say_them():
	result = _result()
	assert 'without data 842.1 ha of 2,305.7 ha (37%)' in assistant.told_burn(result, 5000)
	assert 'without data 0 ha' in assistant.told_burn(_result(GROUPS[1:]), 5000)
	args = {'region': {'effis_id': 8639}, 'index': 'RdNBR', 'sensor': 'Landsat', 'start': '2011-06-01', 'end': '2011-09-30',
	        'other_start': '2013-06-01', 'other_end': '2013-09-30'}
	facts = dict(report.item_facts('burn_severity', args, result))
	assert facts['Hectares without data'] == '842.1 ha (36.5 %)'
	assert report_es.fact('Hectares without data', facts['Hectares without data'], args, result) == ('Hectáreas sin datos', '842,1 ha (36,5 %)')
	assert {'no_data_ha', 'no_data_percent'} <= {k for k, _ in report.TABLES['burn_severity'][1]}


@pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
def test_the_app_has_the_same_table_and_warning(tmp_path):
	"""gee/core.js: severityTable, burnNoData and the text of burnNoDataWarning, with the same numbers."""
	core = _read('core.js')

	def part(start, end):
		i = core.index(start)
		return core[i:core.index(end, i)]
	cases = [GROUPS, GROUPS[:1], GROUPS[1:], [{'class': -9999, 'sum': 1234567.0}, {'class': 1, 'sum': 1000.0}]]
	code = ('var NO_DATA = -9999; function noteWarning(t) { return t; }\n'
	        'function removable() { return ["clouds", "view_zenith"]; } function entryOf() { return {col: "LANDSAT"}; }\n'
	        'function landsat7Mode() { return true; }\n'
	        + part('	var SEVERITY = [', '	// services.BURN_INDICES') + part('	function classesOf(', '	// fire.legend:')
	        + part('	function withShare(', '	function burnRatio(') + part('	function severityTable(', '	// burned_ha of')
	        + part('	function burnNoData(', '	// fire.PERIMETER_MIN_HA: the burned')
	        + f'console.log(JSON.stringify({json.dumps(cases)}.map(function (g) {{ var t = severityTable(g, "Fire", "en", "RdNBR");'
	        ' return [t, burnNoDataWarning({quality: {}}, t)]; })));')
	(tmp_path / 'x.js').write_text(code, encoding='utf-8')
	out = json.loads(subprocess.run(['node', str(tmp_path / 'x.js')], capture_output=True, text=True, check=True).stdout)
	for groups, (rows, text) in zip(cases, out):
		assert rows == fire.table(groups, 'Fire', 'RdNBR')
		assert text == fire.no_data_warning(_result(groups), ['clouds', 'view zenith'], True)
	for name, columns in (('BURN', services.BURN_COLUMNS), ('RDNBR', services.RDNBR_COLUMNS)):
		assert f"var {name}_COLUMNS = {json.dumps(columns)};".replace('"', "'") in core
