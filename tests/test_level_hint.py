"""A search of an administrative unit at level 1 or 2 (FAO GAUL) that finds nothing says when a municipality of Spain has
the name, at level 3, in every tool; and small obstacles of the command line: the size of the pixels as --scale or
--resolution in every command, and a line of progress while Earth Engine draws a figure. Without Earth Engine."""

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess

import pytest

from monitoreo import assistant, cli, mcp_server, municipalities, services
from test_municipalities_gee import GEE, STALE, _build, _ui_texts
from test_municipalities_qgis import _panel, plugin  # noqa: F401 - plugin is a fixture

ISLA = 'There is a municipality of Spain with that name: use level 3 (Isla Mayor, 41902)'


@pytest.fixture
def nothing(monkeypatch):
	"""No unit of FAO GAUL has the name; Earth Engine is taken as connected."""
	monkeypatch.setattr(services, 'find_admin_units', lambda *args: [])
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(mcp_server, '_ready', lambda *a, **k: None)


def test_the_hint():
	hint = municipalities.level_hint
	assert hint('Isla Mayor', 1) == hint('isla  MAYOR', 2, 'esp') == ISLA
	assert hint('41902', 1) == ISLA.replace('name', 'code')
	assert hint('Isla Mayor', 3) is None and hint('Isla Mayor', 1, 'PRT') is None  # there already; another country
	assert hint('zzzz', 1) is None and hint('41', 1) is None and hint(' ', 1) is None
	assert hint('Castejon', 2) == ('There are 2 municipalities of Spain with that name: use level 3 (Castejón (Cuenca), '
	                               '16067; Castejón (Navarra), 31070)')  # the very name, not Castejón de Sos...
	many = hint('Isla', 1)  # no municipality has that very name
	n = sum('isla' in municipalities._plain(r[1]) for r in municipalities.load()['rows'])
	assert many.startswith(f'There are {n} municipalities of Spain with that text in their names: use level 3 (')
	assert '...). For a whole' in many and len(re.findall(r', \d{5}', many)) == 3


WHOLE = '. For a whole island, use the region {"island_at": [lon, lat]} (a point in it)'


def test_a_whole_island_is_another_region():
	hint = municipalities.level_hint
	assert hint('La Gomera', 1) == ('There is a municipality of Spain with that text in its name: use level 3 (San Sebastián de '
	                                'la Gomera, 38036)' + WHOLE)
	assert hint('Eivissa', 1).endswith('(Eivissa, 07026)' + WHOLE)  # a municipality with the name of its island
	for name in ('Monachil', 'Isla Mayor', '38036'):  # the very name of one out of the islands, a code
		assert 'island' not in hint(name, 1)
	assert services.level_hint([], 'La Gomera', island='mo_island(lon, lat)').endswith('use the region mo_island(lon, lat)')


def test_an_island_without_a_municipality_of_its_name(nothing, capsys):
	cli.main(['units', 'Lanzarote'])
	assert f"'Lanzarote' in its name, nor a similar one: try another spelling{WHOLE}\n" in capsys.readouterr().err
	assert 'island_at' in assistant.units_text([])
	with pytest.MonkeyPatch.context() as m:  # only the closest names: suggestions, and the island
		near = {'ADMIN3_CODE': '43081', 'NAME': 'Masllorenç', 'DISP_EN': 'Masllorenç (Tarragona)', 'level': 3, 'closest': True}
		m.setattr(services, 'find_admin_units', lambda *args: [near])
		cli.main(['units', 'Mallorca', '--level', '3'])
		assert f"'Mallorca' in its name: the closest names{WHOLE}\n" in capsys.readouterr().err
		answer = mcp_server.find_admin_units('Mallorca', level=3)
		assert json.loads(answer) == {'units': [near], 'note': WHOLE[2:]}
		note, units = assistant.units_note(answer)
		assert note is None and json.loads(units) == [near] and 'island_at' in assistant.units_text([near])
	assert services.island_hint([{'GAUL1_CODE': 1}], 'Lanzarote') is None and services.island_hint([], '99999') is None


def test_only_when_no_unit_has_the_name():
	near = {'GAUL1_CODE': 1, 'GAUL1_NAME': 'Isla', 'closest': True}
	assert services.level_hint([], 'Isla Mayor') == services.level_hint([near], 'Isla Mayor') == ISLA
	assert services.level_hint([{'GAUL1_CODE': 1}], 'Isla Mayor') is None


def test_the_command_line(nothing, capsys, monkeypatch):
	cli.main(['units', 'Isla Mayor'])
	err = capsys.readouterr().err
	assert f"No administrative unit of level 1 has 'Isla Mayor' in its name. {ISLA}\n" in err and 'spelling' not in err
	cli.main(['units', 'zzzz'])
	assert "'zzzz' in its name, nor a similar one: try another spelling" in capsys.readouterr().err
	near = {'GAUL1_CODE': 1, 'DISP_EN': 'Isla, X', 'ISO3_CODE': 'XXX', 'closest': True}
	monkeypatch.setattr(services, 'find_admin_units', lambda *args: [near])
	cli.main(['units', 'Isla Mayor'])
	out = capsys.readouterr()
	assert f'{ISLA}. The closest names of this level:' in out.err and 'Isla, X' in out.out


def test_the_mcp_server(nothing):
	assert json.loads(mcp_server.find_admin_units('Isla Mayor')) == {'units': [], 'note': ISLA}
	island = WHOLE[2:]
	assert json.loads(mcp_server.find_admin_units('Lanzarote')) == {'units': [], 'note': island}
	assert json.loads(mcp_server.find_admin_units('Isla Mayor', country='PRT')) == {'units': [], 'note': island}
	assert json.loads(mcp_server.find_admin_units('99999')) == []  # a code


def test_the_assistant(nothing, monkeypatch):
	"""The model is told to search again at level 3; the user is not asked, nor shown an empty list."""
	from test_assistant import TOOLS, FakeAssistant
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)

	class Units(FakeAssistant):
		async def call(self, name, args):
			if name != 'find_admin_units':
				return await super().call(name, args)
			return None, [mcp_server.find_admin_units(**args)], []

	a = Units({**assistant.DEFAULTS, 'project': 'p'})
	schema = {'type': 'object', 'properties': {'text': {'type': 'string'}, 'level': {'type': 'integer'}}}
	a.tools = assistant.model_tools([*TOOLS, {'name': 'find_admin_units', 'description': 'Units.', 'inputSchema': schema}])
	a.messages.append({'role': 'user', 'content': 'NDVI de Isla Mayor'})

	async def run():
		return [e async for e in a.run_tool({'name': 'find_admin_units', 'arguments': {'text': 'Isla Mayor'}})]

	events = asyncio.run(run())
	assert not [e for e in events if e['type'] == 'units'] and not a.waiting
	assert ISLA in a.messages[-1]['content'] and 'find_admin_units again' in a.messages[-1]['content']


def test_the_assistant_offers_the_whole_island(nothing):
	from test_assistant import FakeAssistant

	class Units(FakeAssistant):
		async def call(self, name, args):
			return None, [mcp_server.find_admin_units(**args)], []

	a = Units({**assistant.DEFAULTS, 'project': 'p'})
	schema = {'type': 'object', 'properties': {'text': {'type': 'string'}}}
	a.tools = assistant.model_tools([{'name': 'find_admin_units', 'description': 'Units.', 'inputSchema': schema}])
	a.messages.append({'role': 'user', 'content': 'NDVI de La Gomera'})

	async def run():
		return [e async for e in a.run_tool({'name': 'find_admin_units', 'arguments': {'text': 'La Gomera'}})]

	asyncio.run(run())
	assert '"island_at": [lon, lat]' in a.messages[-1]['content']
	assert a.messages[-1]['content'].endswith('or use that region if it is the whole island.')


def test_the_qgis_plugin_and_an_island(plugin, nothing):  # noqa: F811
	dock = plugin.dock
	assert dock.ISLAND_REGION.strip('«»') in [label for label, _ in dock.REGIONS]
	for text in ('La Gomera', 'Lanzarote'):
		panel = _panel(dock, text, level=1)
		dock.MonitorEODock.search_admin(panel)
		_, work, done = panel.tasks[0]
		done(work())
		assert panel.messages[0][1].endswith('For a whole island, use the region «Island at the center of the map»')


def test_the_qgis_plugin(plugin, nothing):  # noqa: F811
	dock = plugin.dock
	panel = _panel(dock, 'Isla Mayor', level=1)
	dock.MonitorEODock.search_admin(panel)
	_, work, done = panel.tasks[0]
	done(work())
	assert panel.messages == [('Warning', 'No administrative unit of this level has "Isla Mayor" in its name. ' + ISLA)]


LEVEL3 = STALE[:STALE.index("// level 3, then level 1 before")] + r"""
var isla = {code: '41902', name: 'Isla Mayor', province: 'Sevilla', level: 3, order: '0isla mayor 41902'};
var other = {code: '99999', name: 'Isla Mayor de X', province: 'Y', level: 3, order: '1isla mayor de x 99999'};
function said() {
	return all(root.children[0]).map(function (w) { return w.opts.value; }).filter(function (v) {
		return /^No unit/.test(v);
	})[0];
}
search(1, 'Isla Mayor');
held.shift()({features: []});
held.shift()({features: [{properties: isla}, {properties: other}]});
out.same = said();
search(2, 'Isla');
held.shift()({features: []});
isla.order = '1isla mayor 41902';  // the name begins with the text
held.shift()({features: [{properties: isla}, {properties: other}]});
out.contains = said();
search(1, 'La Gomera');
held.shift()({features: []});
held.shift()({features: [{properties: {code: '38036', name: 'San Sebastián de la Gomera', province: 'Santa Cruz de Tenerife',
	level: 3, order: '2san sebastian de la gomera 38036'}}]});
out.island = said();
search(1, 'zzzz');
held.shift()({features: []});
held.shift()({features: []});
out.none = said();
search(1, 'zzzz');
held.shift()({features: []});
held.shift()(null, 'Earth Engine failed');
out.error = said();
search(1, 'Isla Mayor');  // the level changed before the second answer: left out
held.shift()({features: []});
find('Select', levels)[0].opts.onChange(3);
held.shift()({features: [{properties: isla}]});
out.changed = said() || null;
search(3, 'zzzz');  // level 3 itself: one search
held.shift()({features: []});
out.level3 = said();
search(1, '41');  // the beginning of a code: no second search
held.shift()({features: []});
out.code = said();
out.held = held.length;
process.stdout.write(JSON.stringify(out));
"""


def test_the_earth_engine_app():
	if not shutil.which('node'):
		pytest.skip('no Node')
	from test_themes import PANEL
	data = _build().read_catalog()
	data = {'community': data['community'], 'other_themes': data['other_themes'], 'assets': {},
	        'countryHint': _ui_texts('en')['countryHint']}
	run = subprocess.run(['node', '-e', PANEL[:PANEL.index('var controls = root.children[0]')] + LEVEL3, GEE],
	                     input=json.dumps(data), capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	out = json.loads(run.stdout)
	assert out['same'].endswith('a municipality of Spain has it: use level 3 (Isla Mayor, 41902).')
	whole = ' ' + _ui_texts('en')['wholeIsland']
	assert out['contains'].endswith('use level 3 (Isla Mayor (Sevilla), 41902; Isla Mayor de X (Y), 99999).' + whole)
	assert out['island'].endswith('use level 3 (San Sebastián de la Gomera, 38036).' + whole)
	none = _ui_texts('en')['noUnit']
	assert out['none'] == out['error'] == out['level3'] == out['code'] == none
	assert out['changed'] is None and out['held'] == 0


def _commands(monkeypatch):
	"""The parsers of the subcommands of monitoreo."""
	found = {}
	add = argparse._SubParsersAction.add_parser
	monkeypatch.setattr(argparse._SubParsersAction, 'add_parser',
	                    lambda self, name, **k: found.setdefault(name, add(self, name, **k)))
	with pytest.raises(SystemExit):
		cli.main(['--version'])
	return found


def test_the_size_of_the_pixels_has_both_names(monkeypatch, capsys):
	"""--scale and --resolution are the same option in every command that has one of them."""
	having = {}
	for name, p in _commands(monkeypatch).items():
		for action in p._actions:
			if {'--scale', '--resolution'} & set(action.option_strings):
				having[name] = action
	assert {'compare-map', 'compare', 'series', 'trend', 'trend-map', 'image', 'areas', 'stats', 'anomalies'} <= set(having)
	for name, action in having.items():
		assert set(action.option_strings) == {'--scale', '--resolution'}, name


@pytest.mark.parametrize('option', ['--scale', '--resolution'])
def test_compare_map_and_stats_take_both(option, monkeypatch, capsys):
	got = {}

	def stop(name):
		def f(*args, **kwargs):
			got[name] = kwargs
			raise ValueError('enough')
		return f
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(services, 'download_comparison', stop('compare-map'))
	monkeypatch.setattr(services, 'region_stats', stop('stats'))
	common = ['NDVI', '--sensor', 'Modis', '--region', '{"admin3": "41902"}', option, '500']
	with pytest.raises(SystemExit):
		cli.main(['compare-map', *common, '--reference', '2005', '2006', '--other', '2020', '2021', '--out', 'x.tif'])
	with pytest.raises(SystemExit):
		cli.main(['stats', *common, '--start', '2020-01-01', '--end', '2020-12-31'])
	assert got['compare-map']['resolution'] == 500 and got['stats']['scale'] == 500


def test_figure_says_that_the_map_is_being_drawn(monkeypatch, capsys):
	said = []

	def figure(*args, **kwargs):
		said.append(capsys.readouterr().err)  # before the map, not after it
		return {'file': 'x.png', 'name': 'NDVI', 'min': 0, 'max': 1, 'unit': ''}
	monkeypatch.setattr(services, 'init', lambda *a, **k: 'p')
	monkeypatch.setattr(services, 'map_figure', figure)
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', False)
	cli.main(['figure', 'NDVI', '--sensor', 'Modis', '--region', '{"admin3": "41902"}', '--start', '2020-01-01', '--end',
	          '2020-12-31', '--out', 'x.png'])
	assert 'Earth Engine is drawing the map' in said[-1]
	assert os.linesep.join(capsys.readouterr().out.splitlines()).startswith('x.png: NDVI')
