"""The maps of the greatest change of each pixel (breaks_map, LandTrendr) in a published report: the pixels with a model
and no change (NoData in the band shown, a value in n_segments) are grey and not the first colour of the ramp, and the
years are whole numbers with a ramp of their own. Without Earth Engine: a GeoTIFF with the bands of the tool; the style
and the texts are those of map.js, run in Node."""

import json
import os
import shutil
import subprocess

import pytest

gdal = pytest.importorskip('osgeo.gdal')
np = pytest.importorskip('numpy')

from monitoreo import breaks, publish, trends  # noqa: E402

MAP_JS = os.path.join(publish.VIEWER, 'assets', 'map.js')
ND = publish.NODATA
ARGS = {'region': {'wdpa_id': 349461}, 'variable': 'LSWI', 'sensor': 'Landsat', 'start': '1985-01-01',
        'end': '2026-12-31', 'season': ['07-01', '08-31']}
# the pixels: outside the region, a model without a change, a change of the first year, one of 1994, one of the last
PIXELS = {'year': [ND, ND, 1986, 1994, 2026], 'magnitude': [ND, ND, -0.1, -0.2, -0.3],
          'duration_years': [ND, ND, 1, 12, 1], 'pre_value': [ND, ND, 0.3, 0.3, 0.3], 'rate': [ND, ND, -0.1, -0.02, -0.3],
          'rmse': [ND, 0.02, 0.02, 0.02, 0.02], 'n_segments': [ND, 1, 2, 3, 2]}
GREY = [201, 200, 194, 1]  # NOT_SIGNIFICANT of map.js


def _tif(path, pixels):
	ds = gdal.GetDriverByName('GTiff').Create(str(path), 5, 4, len(pixels), gdal.GDT_Float32)
	ds.SetGeoTransform([500000, 60, 0, 4130000, 0, -60])
	from osgeo import osr
	srs = osr.SpatialReference()
	srs.ImportFromEPSG(32630)
	ds.SetProjection(srs.ExportToWkt())
	for i, (name, values) in enumerate(pixels.items(), 1):
		b = ds.GetRasterBand(i)
		b.SetDescription(name)
		b.SetNoDataValue(ND)
		b.WriteArray(np.tile(np.array(values, dtype='float32'), (4, 1)))
	ds = None
	return str(path)


def _publish(tmp_path, pixels=PIXELS, lang='en', summary=None, **args):
	tif = _tif(tmp_path / 'breaks.tif', pixels)
	spec = {'id': 'breaks', 'lang': lang, 'title': 'When did it change?', 'summary': 'In 1994.',
	        'region': {'name': 'Baza'}, 'results': [{'tool': 'breaks_map', 'args': dict(ARGS, **args),
	                                                 'result': {'file': tif, 'bands': list(pixels), 'unit': '', 'summary': summary}}]}
	site = tmp_path / 'site'
	rep = publish.publish(spec, site, tmp_path, log='')
	folder = site / 'reports' / rep['id']
	assert publish.check_report(rep, str(folder)) == []
	return rep['results'][0], folder


# the style that map.js gives to OpenLayers evaluated on the pixels (the expressions it uses), its legends and the texts of
# the click
VIEWER = r"""
var fs = require('fs'), vm = require('vm');
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
function element(tag, attrs) {
	return {tag: tag, attrs: attrs || {}, children: [].slice.call(arguments, 2).flat(Infinity),
		replaceChildren: function () { this.children = [].slice.call(arguments).flat(Infinity); }};
}
function text(n) { return n && typeof n === 'object' ? n.children.map(text).filter(Boolean).join('|') : String(n); }
var es = input.lang === 'es', nf = function (o) { return new Intl.NumberFormat(es ? 'es-ES' : 'en-GB', o); };
global.MO = {el: element, L: function (a, b) { return es ? b : a; }, pValue: String, num: function (v, sig) {
	return nf({maximumSignificantDigits: sig || 4, useGrouping: 'always'}).format(v).replace(/^-/, '−'); }};
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8').replace('MO.map = ', 'globalThis.MOmap = '));
function ev(x, px) {
	if (!Array.isArray(x) || typeof x[0] === 'number') return x;
	var a = x.slice(1), i;
	switch (x[0]) {
		case 'band': return px[a[0] - 1];
		case '==': return ev(a[0], px) === ev(a[1], px);
		case '>=': return ev(a[0], px) >= ev(a[1], px);
		case '<': return ev(a[0], px) < ev(a[1], px);
		case 'case': for (i = 0; i + 1 < a.length; i += 2) if (ev(a[i], px)) return ev(a[i + 1], px); return ev(a[a.length - 1], px);
		case 'match': for (i = 1; i + 1 < a.length; i += 2) if (ev(a[0], px) === a[i]) return ev(a[i + 1], px); return a[a.length - 1];
		case 'interpolate':
			var v = ev(a[1], px), s = a.slice(2);
			if (v <= s[0]) return s[1];
			for (i = 0; i + 3 < s.length; i += 2) if (v <= s[i + 2]) return s[i + 1].map(function (c, k) {
				return c + (s[i + 3][k] - c) * (v - s[i]) / (s[i + 2] - s[i]); });
			return s[s.length - 1];
	}
	throw new Error('expression ' + x[0]);
}
var r = input.result, out = {};
r.bands.forEach(function (b) {
	var box = element('div');
	MOmap.legend(box, r, b, false, null);
	out[b.name] = {colours: input.pixels.map(function (px) { return ev(MOmap.style(r, b, false).color, px); }), legend: text(box),
		click: input.pixels.map(function (px) { return MOmap.cell(r, b, px.map(function (v) { return v === r.nodata ? null : v; })); })};
});
process.stdout.write(JSON.stringify(out));
"""


def _viewer(result, pixels=PIXELS, lang='en'):
	rows = [list(px) for px in zip(*pixels.values())]
	rows = [px + [255] for px in rows]  # the alpha band that OpenLayers adds: 0 only outside the image
	run = subprocess.run(['node', '-e', VIEWER, MAP_JS], capture_output=True, text=True, timeout=60,
	                     input=json.dumps({'result': result, 'pixels': rows, 'lang': lang}))
	assert run.returncode == 0, run.stderr
	return json.loads(run.stdout)


needs_node = pytest.mark.skipif(not shutil.which('node'), reason='no Node')


def test_the_ramp_and_the_range_of_the_years(tmp_path):
	"""From the first to the last year, whole numbers, with the ramp of the years of the charts (light to dark), not that of
	the variable, which begins in white."""
	r, folder = _publish(tmp_path)
	bands = {b['name']: b for b in r['bands']}
	assert list(bands) == [b for b in breaks.BANDS if b != 'year_latest'] and r['band'] == 'year'
	year = bands['year']['legend']
	assert (year['type'], year['min'], year['max']) == ('continuous', 1986, 2026)
	assert year['palette'] == ['#' + c for c in trends.YEARS] and year['how'] == 'from the first to the last year with a change'
	# the image of the catalogue: transparent outside, grey without a change, the colours of the years
	png = gdal.Open(str(folder / 'thumbnail.png'))
	rgba = np.dstack([png.GetRasterBand(i).ReadAsArray() for i in (1, 2, 3, 4)])
	row = rgba[0, [int((k + 0.5) * rgba.shape[1] / 5) for k in range(5)]].tolist()
	assert row[0][3] == 0 and row[1] == [0xdc, 0xdb, 0xd6, 255]
	assert row[2] == [0xfd, 0xe7, 0x25, 255] and row[4] == [0x44, 0x01, 0x54, 255]


def test_the_two_bands_of_years_share_their_colours(tmp_path):
	"""The latest year in which the change can have started (year_latest, where the images have a gap): the same range, so
	that a colour is the same year on both sides of the swipe."""
	r, _ = _publish(tmp_path, dict(PIXELS, year_latest=[ND, ND, 1986, 1996, 2028]))
	legends = {b['name']: b['legend'] for b in r['bands']}
	assert legends['year'] == legends['year_latest'] and (legends['year']['min'], legends['year']['max']) == (1986, 2028)


def test_a_map_with_changes_of_a_single_year(tmp_path):
	r, _ = _publish(tmp_path, dict(PIXELS, year=[ND, ND, 1994, 1994, 1994]))
	assert r['bands'][0]['legend']['classes'] == [{'value': 1994, 'label': '1994', 'color': '#' + trends.YEARS[-1]}]


@needs_node
@pytest.mark.parametrize('lang, words', [('en', 'that year or before'), ('es', 'ese año o antes')])
def test_the_first_year_whose_start_was_not_seen(tmp_path, lang, words):
	"""«≤ 1986» in the legend of the band year when the summary says that those changes start at the first year with data."""
	summary = {'starts': [{'years': '1986', 'pixels': 1, 'from_first': 1}, {'years': '1994', 'pixels': 1, 'from_first': 0}]}
	r, _ = _publish(tmp_path, lang=lang, summary=summary)
	legend = r['bands'][0]['legend']
	assert legend['open_start'] and words in legend['how']
	assert '≤ 1986' in _viewer(r, lang=lang)['year']['legend']
	(tmp_path / 'plain').mkdir()
	assert '≤ 1986' not in _viewer(_publish(tmp_path / 'plain', lang=lang)[0], lang=lang)['year']['legend']


@needs_node
def test_the_pixels_without_a_change_are_grey(tmp_path):
	r, _ = _publish(tmp_path)
	out = _viewer(r)
	for name in ('year', 'magnitude', 'duration_years', 'pre_value', 'rate'):
		colours = out[name]['colours']
		assert colours[0] == [0, 0, 0, 0] and colours[1] == GREY and GREY not in colours[2:], name
		assert 'No change detected' in out[name]['legend'] and out[name]['click'][:2] == ['no data', 'no change detected']
	assert out['year']['colours'][2] == [0xfd, 0xe7, 0x25, 1] and out['year']['colours'][4] == [0x44, 0x01, 0x54, 1]
	# the bands of the model have a value there: their own colours, and nothing about the change
	assert out['rmse']['colours'][1] != GREY and 'No change' not in out['rmse']['legend'] + out['n_segments']['legend']


def test_the_source_gives_the_nodata_of_each_band():
	"""With the NoData of the file, OpenLayers gives 0 to a band without a value where another band has one, and the style
	cannot see it (seen in the browser: the pixels without a change stayed in the colour of the first year)."""
	with open(MAP_JS, encoding='utf-8') as f:
		js = f.read()
	assert 'sources: [{url, nodata: NaN}]' in js and 'nodata: result.nodata' not in js


@needs_node
def test_the_smallest_change_asked_for(tmp_path):
	"""With min_magnitude the smaller changes have no value either: the legend says it."""
	out = _viewer(_publish(tmp_path, min_magnitude=0.1)[0])
	assert 'No change of at least 0.1 detected' in out['year']['legend']
	assert out['year']['click'][1] == 'no change of at least 0.1 detected'


@needs_node
def test_the_years_are_whole_numbers(tmp_path):
	out = _viewer(_publish(tmp_path)[0])['year']
	assert '|1986|2026|' in out['legend'] and '≤' not in out['legend'] and '1,9' not in out['legend']
	assert out['click'][2:] == ['1986', '1994', '2026']


@needs_node
def test_the_years_of_a_report_published_before(tmp_path):
	"""Its legend has the percentiles 1 and 99 of the years: they stay, with ≤ and ≥, without a separator nor 3 figures."""
	r, _ = _publish(tmp_path)
	r['bands'][0]['legend'].update(min=1987.0, max=2024.4)
	assert '|≤ 1987|≥ 2024|' in _viewer(r)['year']['legend']


@needs_node
def test_a_change_inside_a_gap_and_the_texts_in_spanish(tmp_path):
	pixels = dict(PIXELS, year=[ND, ND, 1986, 2011, 2026], year_latest=[ND, ND, 1986, 2013, 2026])
	out = _viewer(_publish(tmp_path, pixels, 'es')[0], pixels, 'es')
	assert out['year']['click'] == ['sin datos', 'sin cambio detectado', '1986', '2011-2013', '2026']
	assert out['year_latest']['click'][3] == '2013' and 'Sin cambio detectado' in out['year_latest']['legend']


@needs_node
def test_a_band_without_a_value_in_another_map(tmp_path):
	"""In any map of several bands, a pixel without a value in the band shown is not painted (the recovery time of a pixel
	that has not recovered had the colour of 0 years)."""
	pixels = {'impact': [ND, -0.2, -0.2, -0.3, -0.3], 'RRT_years': [ND, ND, 1, 2, 3]}
	tif = _tif(tmp_path / 'recovery.tif', pixels)
	arrays = publish._read_map(tif)[1]
	bands = publish._bands('recovery_map', dict(ARGS, event='2005-09-22'), {}, arrays, None, '')
	out = _viewer({'bands': bands, 'nodata': ND, 'tool': 'recovery_map'}, pixels)
	assert out['RRT_years']['colours'][1] == [0, 0, 0, 0] and out['RRT_years']['colours'][2][3] == 1
	assert out['RRT_years']['click'][1] == 'no data' and 'No change' not in out['RRT_years']['legend']
