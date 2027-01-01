"""The label of each year under its point in the annual charts, the breaks of the command line separated by spaces, and
the names of the protected areas given by their WDPA ID, without Earth Engine."""

import asyncio
import datetime as dt
import json
import os
import shutil

import pytest
from matplotlib.dates import num2date

from monitoreo import areas, assistant, charts, cli, publish, report, services
from test_annual_charts import figures  # noqa: F401
from test_assistant import ARGS, TOOLS, FakeAssistant
from test_season_names import _viewer

node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')
YEARS = list(range(2017, 2027))
# a season of July to October: each year is on 1 July
ROWS = [{'region': 'Mar Menor', 'date': f'{y}-07-01', 'value': 0.01 * (y % 4), 'z': (-1) ** y * 1.2} for y in YEARS]


def _labels(ax):
	"""{the day of each mark of the axis of dates AX: its label}"""
	return {num2date(t.get_loc()).date(): t.label1.get_text() for t in ax.xaxis.get_major_ticks()}


@pytest.mark.parametrize('bars', [False, True])
def test_the_label_of_each_year_is_under_its_point(figures, bars):  # noqa: F811
	charts.time_series_png(ROWS, step='annual', bars=bars)
	charts.anomalies_png(ROWS, 1.5, step='annual')
	for fig in figures:
		assert _labels(fig.axes[-1]) == {dt.date(y, 7, 1): str(y) for y in YEARS}


def test_a_first_year_cut_by_the_period_is_a_year(figures):  # noqa: F811
	rows = [{'region': 'a', 'date': d, 'value': 1} for d in ('2000-02-24', '2001-01-01', '2002-01-01')]  # MODIS
	charts.time_series_png(rows, step='annual', bars=True)
	assert list(_labels(figures[-1].axes[0]).values()) == ['2000', '2001', '2002']


def test_the_recovery_has_the_label_of_each_year(figures):  # noqa: F811
	dates = [dt.date(y, 7, 1) for y in YEARS]
	metrics = {'_series': {'dates': dates, 'values': [float(y) for y in YEARS]}}
	charts.recovery_png(metrics, None, dt.date(2020, 8, 1), annual=True)
	charts.recovery_pairs_png([('a - b', metrics)], dt.date(2020, 8, 1), step='annual')
	for fig in figures:
		assert _labels(fig.axes[-1]) == {d: str(d.year) for d in dates}


def test_the_other_steps_keep_the_axis_of_dates(figures):  # noqa: F811
	rows = [{'region': 'a', 'date': f'2020-{m:02d}-01', 'value': m} for m in range(1, 13)]
	charts.time_series_png(rows, step='monthly')
	charts.time_series_png(rows)
	assert figures[0].axes[0].get_xticks().tolist() == figures[1].axes[0].get_xticks().tolist()


@node
def test_the_viewer_puts_each_year_under_its_point():
	result = {'id': 'r1', 'title': 't', 'step': 'annual', 'unit': '', 'chart': 'series', 'call': {'tool': 'time_series', 'args': {}}}
	table = 'region,date,value,n_images,n_pixels\n' + ''.join(f"a,{r['date']},{r['value']},9,9\n" for r in ROWS)
	axis = _viewer(result, table)['specs'][0]['layer'][0]['encoding']['x']['axis']
	assert axis['values'] == [dt.datetime(y, 7, 1, tzinfo=dt.timezone.utc).timestamp() * 1000 for y in YEARS]
	assert axis['labelExpr'] == "utcFormat(datum.value, '%Y')" and axis['labelFlush'] is False


# the breaks of the command line -------------------------------------------------------------------------------------

@pytest.mark.parametrize('given, text', [
	(['0', '0.05', '0.1'], '0,0.05,0.1'), (['-0.1', '0', '.1'], '-0.1,0,.1'), (['0,', '0.05,', '0.1'], '0,0.05,0.1'),
	(['-0.2', '-0.1'], '-0.2,-0.1'), (['0,0.05,0.1'], '0,0.05,0.1'), (['0,05;0,1'], '0,05;0,1')])
def test_the_breaks_with_spaces(given, text):
	out = ['areas', 'NDCI', f'--breaks={text}', '--season', '07-01', '10-31']
	assert cli._list_args(['areas', 'NDCI', '--breaks', *given, '--season', '07-01', '10-31']) == out
	assert cli._list_args(['areas', 'NDCI', f'--breaks={given[0]}', *given[1:], '--season', '07-01', '10-31']) == out


def test_the_breaks_mixed_are_refused():
	with pytest.raises(SystemExit, match='in the same way'):  # two decimal numbers or four whole ones?
		cli._list_args(['areas', 'NDCI', '--breaks', '0,05', '0,1'])


def test_the_variable_after_the_breaks():
	assert cli._list_args(['areas', '--breaks', '0', '1', 'NDCI']) == ['areas', '--breaks=0,1', 'NDCI']


# the names of the protected areas -----------------------------------------------------------------------------------

class Named(FakeAssistant):
	"""It finds the protected area of a WDPA ID by its number; FOUND: its answer."""
	found = [{'SITE_ID': 389011, 'NAME': 'Mar Menor', 'DESIG': 'ZEC'}]
	searched = 0

	async def call(self, name, args):
		if name == 'find_protected_areas':
			self.searched += 1
			if self.found is None:
				return 'RuntimeError: no connection', [], []
			return None, [json.dumps(self.found)], []
		return await super().call(name, args)


def _asked(a, times=1):
	a.tools = assistant.model_tools(TOOLS)
	a.messages.append({'role': 'user', 'content': 'NDCI of the WDPA 389011'})

	async def run():
		out = []
		for _ in range(times):
			out += [e async for e in a.run_tool({'name': 'time_series', 'arguments': dict(ARGS)})]
		return out
	return asyncio.run(run())


def test_the_assistant_names_the_area_given_by_its_number(monkeypatch):
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)
	a = Named({**assistant.DEFAULTS, 'project': 'p'})
	events = _asked(a, 2)
	assert next(e for e in events if e['type'] == 'running')['text'].endswith('Mar Menor (ZEC) (WDPA 389011)…')
	assert a.results[0]['title'].endswith(' · Mar Menor (ZEC) (WDPA 389011)')
	assert a.results[0]['title_es'].endswith(' · Mar Menor (ZEC) (WDPA 389011)')
	assert a.searched == 1  # once


@pytest.mark.parametrize('found', [None, []])
def test_without_its_name_the_number_stays(monkeypatch, found):
	monkeypatch.setattr(assistant, 'signed_in', lambda: True)
	a = Named({**assistant.DEFAULTS, 'project': 'p'})
	a.found = found
	_asked(a, 2)
	assert a.results[0]['title'].endswith(' · WDPA 389011') and a.searched == 1


def _item(tmp_path, region, name='Mar Menor', **result):
	path = tmp_path / 's.csv'
	path.write_text(f'region,date,value\n{name},2020-01-01,1\n{name},2021-01-01,2\n', encoding='utf-8')
	return {'args': {'region': region}, 'result': {'csv': str(path), **result}}


def test_the_area_of_a_report_without_region(tmp_path, monkeypatch):
	wdpa = {'wdpa_id': 555524031}
	assert publish._region({}, [_item(tmp_path, wdpa)]) == {'wdpa_id': 555524031, 'name': 'Mar Menor'}
	assert publish._region({}, [_item(tmp_path, {'admin2': 1}, 'Murcia')])['name'] == 'Murcia'
	assert publish._region({}, [_item(tmp_path, {'bbox': [0, 0, 1, 1]}, '0')])['name'] == 'Region'  # only a number
	assert publish._region({'region': 'Lagoon'}, [_item(tmp_path, wdpa)])['name'] == 'Lagoon'  # that of the YAML
	only_map = [{'args': {'region': wdpa}, 'result': {}}]
	assert publish._region({}, only_map)['name'] == 'Protected area WDPA 555524031'  # without Earth Engine
	assert publish._region({}, only_map, 'es')['name'] == 'Espacio protegido WDPA 555524031'
	monkeypatch.setattr(areas, 'wdpa_names', lambda ids: ['Mar Menor'])
	assert publish._region({}, only_map)['name'] == 'Mar Menor'


def test_the_name_of_an_area_in_memory(monkeypatch):
	monkeypatch.setattr(areas, '_wdpa', {json.dumps({'wdpa_id': [7]}): [{'geometry': {}, 'name': 'Mar Menor'}] * 2})
	assert areas.wdpa_names(7) == areas.wdpa_names([7]) == ['Mar Menor']


# the files of the tests ---------------------------------------------------------------------------------------------

def test_the_tests_do_not_write_in_the_home_folder(tmp_path):
	path = report.write([], title='t')
	home = os.path.expanduser('~')
	assert str(path).startswith(str(tmp_path)) and os.path.isfile(path)
	assert services.USER_FILE.startswith(str(tmp_path)) and not services.USER_FILE.startswith(os.path.join(home, '.config'))


@pytest.mark.ee
def test_the_area_of_a_number_in_earth_engine():
	"""The site of the Mar Menor by its number: its name, in the search and for the viewer."""
	services.init()
	found = services.find_protected_areas('WDPA 555524031')
	assert [f['SITE_ID'] for f in found] == [555524031] and 'Mar Menor' in found[0]['NAME']
	assert areas.wdpa_names(555524031) == [found[0]['NAME']]
