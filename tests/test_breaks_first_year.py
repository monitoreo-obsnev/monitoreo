"""The changes of LandTrendr that start at the first year with a value of their pixels, whose start was not seen: how the
summary counts them, when they give a warning, the change_years to give, and «≤ 1986» in the legends and the texts. Without
Earth Engine, but for the last test."""

import os

import numpy as np
import pytest

from monitoreo import breaks, report, report_es, services, trends, warnings_es


def _found(rows, ha=1.0):
	"""The summary of ROWS, [(year, year_latest, pixels, whether they start at the first year with a value)]."""
	year, latest, first = (np.concatenate([np.full(r[2], float(r[i])) for r in rows]) for i in (0, 1, 3))
	n = len(year)
	return breaks.summary({'year': year, 'year_latest': latest, 'duration_years': np.ones(n), 'magnitude': np.full(n, .2)},
	                      {'modelled': n, 'no_vertex': 0}, ha, from_first=first)


SOMIEDO = [(1986, 1986, 72, 1), (1993, 1993, 20, 0), (2001, 2001, 8, 0)]


def test_the_summary_counts_them():
	s = _found(SOMIEDO)
	assert (s['from_first'], s['from_first_share']) == (72, 0.72)
	assert [r['from_first_ha'] for r in s['starts']] == [72, 0, 0]
	assert breaks.main_years(s)[0] == ('≤ 1986', 72) and s['starts'][0]['years'] == '1986'
	assert breaks.sentences(s)[-1].startswith('start not seen: 72 ha (72 %)')
	none = _found([(1993, 1993, 20, 0)])
	assert none['from_first'] == 0 and 'from_first' not in none['starts'][0] and 'start not seen' not in ' '.join(breaks.sentences(none))


def test_the_warning_and_its_limit():
	text = breaks.first_text(_found(SOMIEDO), 'increase', 2026)
	assert '72 % of the area' in text and 'dated in 1986)' in text and 'low first year' in text and '[1987, 2026]' in text
	assert 'high first year' in breaks.first_text(_found(SOMIEDO), 'decrease', 2026)
	assert breaks.first_text(_found([(1986, 1986, 20, 1), (1993, 1993, 80, 0)]), 'increase', 2026) is None  # 20 %: not above
	assert breaks.first_text(_found([(1986, 1986, 21, 1), (1993, 1993, 79, 0)]), 'increase', 2026)
	assert breaks.first_text({'starts': []}, 'increase', 2026) is None  # a summary of before
	only = breaks.first_text(_found([(1986, 1986, 5, 1)]), 'increase', 2026)
	assert 'change_years' not in only and only.endswith('if there are images')
	for t in (text, only):
		es = warnings_es.spanish(t)
		assert 'no se vio el inicio' in es and 'primer año bajo' in es and ('[1987, 2026]' in es) == (t is text), es


def test_the_years_to_give_follow_the_pixels_seen_later():
	"""A series from 1984, of which the images saw a part of the region from 1985 or 1986: the change of those pixels is of
	1986 or 1987, and change_years from 1986 would keep it."""
	assert breaks.first_seen(_found([(1985, 1985, 25, 1), (1986, 1986, 27, 1), (2001, 2001, 48, 0)])) == 1987
	# change_years keeps a change in a gap by its latest year
	assert breaks.first_seen(_found([(1986, 1988, 30, 1), (2001, 2001, 70, 0)])) == 1989
	# a few pixels seen much later do not move it
	assert breaks.first_seen(_found([(1986, 1986, 40, 1), (2001, 2001, 58, 0), (2014, 2014, 2, 1)])) == 1987
	assert breaks.years_text(_found([(1986, 1988, 30, 1)])['starts'][0]) == '≤ 1988'


def test_a_year_with_both_kinds_is_not_open():
	s = _found([(1986, 1986, 10, 1), (1986, 1986, 1, 0)])
	assert not breaks.open_start(s) and breaks.main_years(s)[0][0] == '1986'
	nearly = _found([(1986, 1986, 96, 1), (1986, 1986, 4, 0)])  # a few pixels seen a year earlier do not hide the rest
	assert breaks.open_start(nearly) and breaks.main_years(nearly)[0][0] == '≤ 1986'
	# in a gap, the change may have started after the year of the colour: «≤ 1988» in the texts, 1986 in the legend
	gap = _found([(1986, 1988, 30, 1), (2001, 2001, 70, 0)])
	assert not breaks.open_start(gap) and not breaks.open_start(_found([(1986, 1986, 30, 1), (1986, 1988, 30, 1)]))
	assert breaks.open_start(_found(SOMIEDO)) and not breaks.open_start({}) and not breaks.open_start(None)


def test_the_legend_and_the_table():
	result = {'bands': list(breaks.BANDS), 'unit': '', 'summary': _found(SOMIEDO)}
	style = report.map_style('breaks_map', {}, result)
	assert style['open_start'] and '<span>≤ 1986</span>' in report._legend(style)
	assert 'no se vio el inicio' in report._legend(style, report_es) and style['palette'] == trends.YEARS
	plain = report.map_style('breaks_map', {}, dict(result, summary=_found([(1993, 1993, 20, 0), (2001, 2001, 8, 0)])))
	assert 'open_start' not in plain and '<span>1993</span>' in report._legend(plain)
	facts = dict(report._breaks_facts({}, result))
	assert facts['Start not seen'].startswith('72 ha (72 %)')


def test_the_years_to_give_are_those_of_the_user_and_keep_what_was_seen():
	s = _found([(1986, 1986, 60, 1), (1992, 1992, 40, 0)])
	assert '[1987, 1995]' in breaks.first_text(s, 'decrease', 1995)
	assert 'change_years' not in breaks.first_text(s, 'decrease', 1986)
	# without the 25 of 2001, whose start was seen, the advice would keep 5
	s = _found([(1986, 1986, 40, 1), (2001, 2001, 25, 0), (2014, 2014, 30, 1), (2020, 2020, 5, 0)])
	assert breaks.first_seen(s) is None and 'change_years' not in breaks.first_text(s, 'decrease', 2026)


def _breaks_map(monkeypatch, tmp_path, rows, **kw):
	"""services.breaks_map without Earth Engine, whose downloaded bands are ROWS, {band: values of its pixels}."""
	from monitoreo import areas, coverage, grid, timeseries, variable
	n = len(rows['year'])
	bands = dict({b: [1.0] * n for b in breaks.BANDS + services.INTERNAL_BANDS}, n_segments=[3.0] * n, **rows)

	class Nothing:
		def __getattr__(self, name):
			return lambda *args, **kwargs: None
	monkeypatch.setattr(areas, 'region', lambda region: Nothing())
	monkeypatch.setattr(services, '_fit_grid', lambda *args: (grid.Grid('EPSG:25830', 100, 440000, 4470000, n, 1), 100))
	monkeypatch.setattr(services, '_left_out', lambda *args: set())
	monkeypatch.setattr(services, '_gaps', lambda *args: set())
	monkeypatch.setattr(timeseries, 'bins', lambda *args: [(f'{y}-01-01', f'{y + 1}-01-01') for y in range(1985, 2027)])
	monkeypatch.setattr(coverage, 'filtered_warning', lambda *args: None)
	monkeypatch.setattr(breaks, 'image', lambda *args: Nothing())
	for name in ('collection', 'unfiltered', 'step_image'):
		monkeypatch.setattr(variable, name, lambda *args: None)
	monkeypatch.setattr(areas, 'pixel_ha', lambda grid: 1.0)
	monkeypatch.setattr(services, 'download', lambda *args, **kwargs: None)
	monkeypatch.setattr(services, '_read_stack', lambda path: (
		np.array([[bands[b]] for b in breaks.BANDS + services.INTERNAL_BANDS], dtype=float), None, None))
	monkeypatch.setattr(services, '_write_bands', lambda *args: None)
	with pytest.warns(coverage.BreaksWarning) as said:
		res = services.breaks_map({'wdpa_id': 1}, 'NDVI', 'Landsat', '1985-01-01', '2026-12-31', direction='increase',
		                          min_magnitude=.1, path=str(tmp_path / 'b.tif'), **kw)
	return res, [str(w.message) for w in said]


def test_breaks_map_counts_them_and_warns(monkeypatch, tmp_path):
	rows = {'year': [1986, 1986, 1993, 2001], 'year_latest': [1986, 1988, 1993, 2001], 'from_first': [1, 1, 0, 0]}
	res, said = _breaks_map(monkeypatch, tmp_path, rows)
	assert res['summary']['from_first'] == 2
	text, gap = ([t for t in said if words in t] for words in ('was not seen on 50 %', 'is not known'))
	assert len(text) == len(gap) == 1 and '[1989, 2026]' in text[0] and gap[0].endswith('or before where its start was not seen')
	assert 'o antes donde no se vio su inicio' in warnings_es.spanish(gap[0])
	res, said = _breaks_map(monkeypatch, tmp_path, rows, change_years=[1986, 1995])
	assert any('[1989, 1995]' in t for t in said), said
	rows['from_first'] = [0, 0, 0, 0]
	res, said = _breaks_map(monkeypatch, tmp_path, rows)
	assert [t for t in said if 'not seen' in t] == [] and warnings_es.spanish(said[-1]).endswith('year_latest)')


def test_the_card_of_the_assistant_marks_them():
	from monitoreo import assistant
	result = {'bands': list(breaks.BANDS), 'unit': '', 'file': '/x/b.tif', 'summary': _found(SOMIEDO)}
	card = assistant.Assistant({**assistant.DEFAULTS}).card({
		'id': 1, 'tool': 'breaks_map', 'title': 't', 'image': None, 'result': result, 'args': {
			'region': {'wdpa_id': 1}, 'variable': 'NDVI', 'sensor': 'Landsat', 'start': '1985-01-01', 'end': '2026-12-31'}})
	assert card['legend']['open_start'] and '≤' in card['legend']['stretch'] and 'antes' in card['legend']['stretch_es']


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_first_vertex_in_earth_engine():
	"""A low first year and a rise of 2011, in a series from 1985: the band from_first says which of the two starts at the
	first year, also on a pixel first seen in 1987; change_years finds the other."""
	import ee
	services.init()

	def change(values, **kw):
		return breaks.image([(y, ee.Image.constant(v or 0).updateMask(0 if v is None else 1)) for y, v in values.items()],
		                    'increase', **kw).reduceRegion(ee.Reducer.first(), ee.Geometry.Point([-6.2, 43.1]), 30).getInfo()
	noise = {y: 0.004 * ((y * 7) % 3 - 1) for y in range(1985, 2027)}
	low = {y: n + (0.3 if y == 1985 else 0.6 if y < 2011 else 0.8) for y, n in noise.items()}
	got = change(low)
	assert (got['kept'], got['year'], got['from_first']) == (1, 1986, 1)
	got = change(low, change_years=[1987, 2026])
	assert (got['kept'], got['year'], got['from_first']) == (1, 2011, 0)
	late = {y: None if y < 1987 else n + (0.3 if y == 1987 else 0.6) for y, n in noise.items()}
	got = change(late)
	assert (got['year'], got['from_first']) == (1988, 1)
