"""Maps of a variable: colour ramp, Earth Engine map tiles (XYZ, for QGIS, Leaflet, ...) and PNG thumbnails.

The tiles are computed by Earth Engine as they are viewed, so a map shows without downloading anything. Their URL
is valid for some hours (then ask for a new one).

The true colour of the images of a variable (bands red, green and blue, surface reflectance) is shown with the three
bands stretched together between the lowest of their percentiles 2 and the highest of their percentiles 98 over the
region (rgb_vis): one range for the three, so that the colours keep their balance (a stretch of each band would tint
them).

The colour ramp of every other map (vis_params) is stretched between the percentiles 1 and 99 of its values over the
region (STRETCH), each map with its own. The frames of an animation share theirs (union), or have each its own
(frame_ranges). The user can give other percentiles, or the minimum and the maximum (vmin, vmax). The maps of classes
(land cover, ecoregions, burn severity) keep the colour of each class.

The variables of the catalog that spread over several orders of magnitude (log_ramp: the chlorophyll of the ocean
colour, log-normal in the sea: Campbell 1995, doi 10.1029/95JC00458) have their colours on a logarithmic scale when the
range of the map is wide (is_log): the values of the pixels do not change, only the colours, which log_colours spreads
so that any tool that paints a palette evenly between two values (Earth Engine, QGIS, a web map) shows them so.

The ramp of the greenness indices (NDVI, EVI, MSAVI2, LAI, CLre and CLreB7) begins with the blue of the water, whose
values are below 0 (it reflects more red than near infrared). That blue is only for the values below 0 (blue_below in
the catalog, blue_colours): the lowest values of a map without water, as a lava field, are the brown of the bare ground.

The PNG previews (thumbnail) are computed by Earth Engine in a single request, which has to end in some minutes. Data
coarser than the pixels of the preview are computed on their own grid (coarse): the mean of 25 years of daily MODIS
(1 km) over an island of 40 km took more than 5 minutes at 768 pixels, and Earth Engine answered HTTP Error 400.
"""

import http.client
import json
import math
import re
import urllib.error
import urllib.request

import ee

from .sensors import RGB_BANDS

DEFAULT_PALETTE = ['000080', '0000FF', '0080FF', '00FFFF', '80FFFF', 'FFFFFF', 'FFFF00', 'FF8000', 'FF0000', '800000']
STRETCH = (1, 99)  # percentiles of the values of a map between which its colour ramp is stretched (default)
RGB_STRETCH = (2, 98)  # percentiles of the reflectance of the true colour between which it is stretched
RGB_RANGE = (0.0, 0.3)  # the reflectance of the true colour when it is not computed (quick) or cannot be
LOG_RATIO = 10  # a map of a variable with log_ramp has a logarithmic ramp when its maximum is this many times its minimum
LOG_COLOURS = (50, 256)  # colours of the palette of a logarithmic ramp, at least and at most (see log_size)
WATER = ['0000ff', '6baed6']  # the values below blue_below, from the lowest one to that value (see blue_colours)
BLUE_COLOURS = 101  # colours of a ramp with values below blue_below: the blue ends in the last 2 % of the range below that value
NO_DATA = 'd9d9d9'  # the pixels of the region without data, under a map (with_outline, animation.frames): never white
PREVIEW_PIXELS = 768  # width or height of the PNG previews
PREVIEW_TIMEOUT = 300  # seconds that Earth Engine has to make a PNG preview


def ramp(entry=None, colours=None):
	"""Colours (hex, without #) of the ramp of a catalog ENTRY (pm), or COLOURS, or DEFAULT_PALETTE."""
	return [str(c).lstrip('#') for c in (colours or (entry or {}).get('pm') or DEFAULT_PALETTE)]


def is_log(entry, vmin, vmax, palette=None):
	"""Whether the colours of a map of the catalog ENTRY from VMIN to VMAX are on a logarithmic scale: a variable with
	log_ramp, both ends above 0 and the maximum LOG_RATIO times the minimum or more (one order of magnitude). Not with a
	PALETTE of the user, which is painted as it was given."""
	return bool((entry or {}).get('log_ramp') and not palette and vmin is not None and vmax is not None
	            and vmin > 0 and vmax >= LOG_RATIO * vmin)


def _colour_at(palette, t):
	"""The colour (hex) at T (0 to 1) of PALETTE, whose colours are evenly spaced (as Earth Engine interpolates it)."""
	x = max(0.0, min(1.0, t)) * (len(palette) - 1)
	i = min(int(x), max(len(palette) - 2, 0))
	a, b = palette[i].lstrip('#'), palette[min(i + 1, len(palette) - 1)].lstrip('#')
	return ''.join(f'{int(int(a[k:k + 2], 16) + (int(b[k:k + 2], 16) - int(a[k:k + 2], 16)) * (x - i) + 0.5):02x}'
	               for k in (0, 2, 4))


def log_size(vmin, vmax):
	"""The colours of log_colours from VMIN to VMAX: enough for the second one to be at 3 times VMIN or less, as they are
	painted evenly between them (up to 500 times VMIN; beyond, the lowest values have less contrast, and the bar of the
	legend shows it), within LOG_COLOURS."""
	return int(min(max(math.ceil(vmax / vmin / 2), LOG_COLOURS[0]), LOG_COLOURS[1]))


def log_colours(palette, vmin, vmax):
	"""Colours (log_size) evenly spaced from VMIN to VMAX (as Earth Engine, QGIS or a web map paint a palette) that show PALETTE on
	a logarithmic scale: the colour of a value v is that of PALETTE at log(v / VMIN) / log(VMAX / VMIN)."""
	span, n = math.log(vmax / vmin), log_size(vmin, vmax)
	return [_colour_at(palette, math.log((vmin + (vmax - vmin) * i / (n - 1)) / vmin) / span) for i in range(n)]


def legend_colours(palette, vmin, vmax, n=LOG_COLOURS[0]):
	"""The colours of the bar of a map whose PALETTE is that of log_colours, on a logarithmic axis from VMIN to VMAX: N,
	evenly spaced in it. They are those that the map paints for each value, read from its palette."""
	ratio = vmax / vmin
	return [_colour_at(palette, (vmin * ratio ** (i / (n - 1)) - vmin) / (vmax - vmin)) for i in range(n)]


def blue_colours(palette, vmin, vmax, value=0):
	"""Colours evenly spaced from VMIN to VMAX (as Earth Engine, QGIS or a web map paint a palette) of a PALETTE whose first
	colour is the blue of the water: WATER for the values below VALUE, and the rest of PALETTE from VALUE (or VMIN, if it is
	higher) to VMAX. Without values below VALUE (or less than a step of BLUE_COLOURS), that rest as it is, without blue."""
	above = palette[1:]
	if vmin >= value:
		return above
	if vmax <= value:
		return list(WATER)
	n = BLUE_COLOURS
	first = int(math.floor((value - vmin) / (vmax - vmin) * (n - 1) + 1e-9))  # the first colour that is not blue
	if first == 0:
		return above
	return ([_colour_at(WATER, i / (first - 1) if first > 1 else 0) for i in range(first)]
	        + [_colour_at(above, (i - first) / (n - 1 - first) if first < n - 1 else 1) for i in range(first, n)])


def other_ends(palette, ends, new, value=0):
	"""The colours of a map from the two values NEW with the ramp of PALETTE, which blue_colours made for those of ENDS (the
	maps of QGIS whose range the user changes); PALETTE as it is if all of it was water."""
	(vmin, vmax), n = ends, len(palette)
	if vmax <= value:
		return palette
	first = int(math.floor((value - vmin) / (vmax - vmin) * (n - 1) + 1e-9)) if vmin < value and n == BLUE_COLOURS else 0
	return blue_colours([WATER[0]] + list(palette[first:]), *new, value)


def neutral(entry):
	"""The catalog ENTRY for the colours of values that are not those of its variable (its spread, a count of images): on a
	linear scale and without the colours with a meaning (class_colours, the blue of the water of blue_below)."""
	if entry is None:
		return None
	out = dict(entry, log_ramp=False, class_colours=None, blue_below=None)
	return dict(out, pm=ramp(entry)[1:]) if entry.get('blue_below') is not None else out


def ramp_between(entry, vmin, vmax, palette=None):
	"""(the colours of a map of the catalog ENTRY from VMIN to VMAX, or PALETTE; whether they are on a logarithmic
	scale: see is_log). Those of an entry with blue_below, with the blue only below that value (blue_colours)."""
	colours, log = ramp(entry, palette), is_log(entry, vmin, vmax, palette)
	blue = (entry or {}).get('blue_below')
	if blue is not None and not palette:
		return blue_colours(colours, vmin, vmax, blue), False
	return (log_colours(colours, vmin, vmax) if log else colours), log


def check_percentiles(percentiles, default=None):
	"""The two percentiles (lo, hi) of PERCENTILES (a list or tuple of two numbers, or a text such as '1,99' or '2 98')
	between which a colour ramp is stretched, 0 <= lo < hi <= 100; DEFAULT (STRETCH if None) without them. ValueError
	otherwise."""
	if percentiles is None or percentiles == '' or percentiles == []:
		return tuple(default or STRETCH)
	if isinstance(percentiles, str):
		percentiles = [x for x in re.split(r'[\s,;]+', percentiles.strip()) if x]
	try:
		lo, hi = (float(x) for x in percentiles)
	except (TypeError, ValueError):
		raise ValueError(f'percentiles must be two numbers between 0 and 100, e.g. [1, 99], not {percentiles!r}') from None
	if not (0 <= lo < hi <= 100):
		raise ValueError(f'percentiles must be two numbers 0 <= low < high <= 100, e.g. [1, 99], not [{lo:g}, {hi:g}]')
	return (int(lo) if lo == int(lo) else lo, int(hi) if hi == int(hi) else hi)


def _reducer(lo_p, hi_p):
	"""The percentiles LO_P and HI_P, named lo and hi (value_lo, value_hi: those of Earth Engine for a percentile with
	decimals are not obvious)."""
	return ee.Reducer.percentile([lo_p, hi_p], ['lo', 'hi'])


def stretch_of(computed, percentiles, vmin_given, vmax_given, catalog=False, symmetric=False, log=False,
               union=None):
	"""How a colour ramp was stretched, for the legend and the README: {'method' ('percentiles', 'given', 'catalog' or
	'mixed': one end given), 'percentiles' ([lo, hi], when they were used), 'given' ('min' or 'max', when mixed),
	'catalog' (mixed: the other end from the range of the catalog), 'symmetric' (around 0, up to the largest of the
	percentiles in absolute value: trends and differences), 'union' (UNION, 'frame' or 'map': from the lowest of the first
	percentiles to the highest of the second ones of all of them, see union), 'log' (LOG: on a logarithmic scale, see is_log), 'over' (COMPUTED: what the percentiles are of), 'text'}
	(see stretch_text)."""
	lo_p, hi_p = percentiles
	if vmin_given and vmax_given:
		out = {'method': 'given'}
	elif vmin_given or vmax_given:
		out = {'method': 'mixed', 'given': 'min' if vmin_given else 'max'}
		if catalog:
			out['catalog'] = True
		else:
			out['percentiles'] = [lo_p, hi_p]
	elif catalog:
		out = {'method': 'catalog'}
	else:
		out = {'method': 'percentiles', 'percentiles': [lo_p, hi_p]}
	if symmetric and out.get('percentiles'):
		out['symmetric'] = True
	if union and out.get('percentiles'):
		out['union'] = union
	if log:
		out['log'] = True
	if computed is not None:
		out['over'] = computed
	out['text'] = stretch_text(out)
	return out


CATALOG_TEXT = ('the range of the variable in the catalog of MonitorEO (the percentiles of the map were not computed: '
                'quick map, or Earth Engine could not compute them)')


LOG_TEXT = ', on a logarithmic scale'


SAME = ', over the region: the same colours for every {}'  # those of union


def stretch_text(stretch):
	"""The range of a colour ramp in words, from STRETCH (see stretch_of), e.g. «stretched between the percentiles 1
	and 99 of the values of the map over the region», and that its scale is logarithmic if it is; '' without it."""
	text = _range_text(stretch)
	return text + LOG_TEXT if text and stretch.get('log') else text


def _range_text(stretch):
	"""The range of stretch_text, without its scale."""
	if not isinstance(stretch, dict):
		return ''
	m, (lo, hi) = stretch.get('method'), (stretch.get('percentiles') or [None, None])
	over = stretch.get('over') or 'the values of the map over the region'
	symmetric = (f'symmetric around 0, up to the largest in absolute value of the percentiles {lo:g} and {hi:g} of '
	             f'{over}' if stretch.get('symmetric') and lo is not None else '')
	if m == 'given':
		return 'range given by the user (vmin and vmax)'
	if m == 'catalog':
		return CATALOG_TEXT[len('the '):]
	if m == 'mixed':
		end = 'minimum' if stretch.get('given') == 'min' else 'maximum'
		if stretch.get('catalog'):
			return f'{end} given by the user, the other end from {CATALOG_TEXT}'
		if symmetric:
			return f'{end} given by the user, the other end {symmetric}'
		if stretch.get('union'):
			which = f'highest of the percentiles {hi:g}' if stretch.get('given') == 'min' else \
				f'lowest of the percentiles {lo:g}'
			return f"{end} given by the user, the other end the {which} of the {stretch['union']}s" + SAME.format(stretch['union'])
		other = f'percentile {hi:g}' if stretch.get('given') == 'min' else f'percentile {lo:g}'
		return f'{end} given by the user, the other end the {other} of {over}'
	if m == 'percentiles' and lo is not None and stretch.get('union'):
		return (f"stretched from the lowest of the percentiles {lo:g} to the highest of the percentiles {hi:g} of the "
		        f"{stretch['union']}s" + SAME.format(stretch['union']))
	if m == 'percentiles' and lo is not None:
		return symmetric or f'stretched between the percentiles {lo:g} and {hi:g} of {over}'
	return ''


def ordered(vmin, vmax, given=(False, False), what='the map'):
	"""(VMIN, VMAX) of a colour ramp, the maximum above the minimum: with only one end given by the user (GIVEN: whether
	each one was) that crosses the other, from the percentiles, a ValueError that says so (the ramp would be painted
	the other way round); the same values otherwise, VMAX a little above VMIN when they are equal."""
	if vmin is not None and vmax is not None and vmax <= vmin and given[0] != given[1]:
		end, value, other = ('minimum', vmin, vmax) if given[0] else ('maximum', vmax, vmin)
		raise ValueError(f'the {end} of the colours given, {value:g}, is beyond the other end of the colours of '
		                 f'{what} ({other:g}): give both the minimum and the maximum (vmin and vmax), or other '
		                 'percentiles')
	if vmin is not None and vmax is not None and vmax == vmin:
		vmax = vmin + 1e-6
	return vmin, vmax


def no_data_share(stats):
	"""The fraction (0 to 1) of the pixels counted in STATS ('value_count' of 'all_count', see count_pixels) without data, or
	None without them."""
	every = (stats or {}).get('all_count')
	return max(0.0, 1 - ((stats or {}).get('value_count') or 0) / every) if every else None


def _with_all(image, kept):
	"""IMAGE (a single band, 'value') with the band all: the pixels that it may have, those of KEPT (the mask of the conditions of
	where: monitoreo.variable.mask) or, if None, every one."""
	every = ee.Image.constant(1)
	return ee.Image(image).rename('value').addBands((every if kept is None else every.updateMask(kept)).rename('all'))


def count_pixels(image, region_geom, scale=None, kept=None):
	"""{'value_count', 'all_count'}: the pixels of SCALE metres of REGION_GEOM with data in the single band IMAGE, and all of them
	(those of KEPT, see _with_all), bigger ones if they are too many; {} if Earth Engine cannot count them."""
	try:
		got = _with_all(image, kept).reduceRegion(ee.Reducer.count(), region_geom, scale, bestEffort=True,
		                                          maxPixels=int(1e6), tileScale=4).getInfo() or {}
		return {f'{k}_count': v for k, v in got.items()}
	except ee.EEException:
		return {}


def vis_params(image, region_geom, entry=None, scale=None, vmin=None, vmax=None, palette=None, compute=True,
               percentiles=None, describe=False, counted=None, kept=None):
	"""Colour ramp of a single band image ('value'): from the PERCENTILES (by default STRETCH, 1 and 99) of the image
	over REGION_GEOM, or VMIN and VMAX (either of them, the other end from its percentile), with the palette of the
	catalog entry ENTRY (pm) or PALETTE. Without COMPUTE, or if Earth Engine cannot compute them (big regions and long
	periods run out of memory), the range of ENTRY. The colours of a variable that spreads over orders of magnitude are
	on a logarithmic scale in a wide range (see is_log). With DESCRIBE, (the ramp, how it was stretched: see stretch_of).
	COUNTED (a dict) gets in the same request the pixels with data and all those of the region (KEPT: see count_pixels)."""
	lo_p, hi_p = check_percentiles(percentiles)
	catalog = False
	if vmin is None or vmax is None:
		st = {}
		if compute:
			try:
				# tileScale 4, as the Earth Engine app (gee/core.js): without it, the median of some years of
				# Sentinel-2 over a few km runs out of memory, and the ramp was that of the catalog
				reducer = _reducer(lo_p, hi_p)
				if counted is not None:
					image, reducer = _with_all(image, kept), reducer.combine(ee.Reducer.count(), None, True)
				st = ee.Image(image).reduceRegion(reducer, region_geom, scale,
				                                  bestEffort=True, maxPixels=int(1e6), tileScale=4).getInfo() or {}
			except ee.EEException:
				st = {}
				if counted is not None:  # no other request for them
					counted['failed'] = True
		if counted is not None:
			counted.update({k: st[k] for k in ('value_count', 'all_count') if st.get(k) is not None})
		lo, hi = st.get('value_lo'), st.get('value_hi')
		if lo is None or hi is None:
			catalog = True
			lo = (entry or {}).get('minp', 0) if isinstance((entry or {}).get('minp'), (int, float)) else 0
			hi = (entry or {}).get('maxp', 1) if isinstance((entry or {}).get('maxp'), (int, float)) else 1
		given = (vmin is not None, vmax is not None)
		vmin = lo if vmin is None else vmin
		vmax = hi if vmax is None else vmax
	else:
		given = (True, True)
	vmin, vmax = ordered(vmin, vmax, given)
	colours, log = ramp_between(entry, vmin, vmax, palette)
	vis = {'min': float(vmin), 'max': float(vmax), 'palette': colours}
	if describe:
		return vis, stretch_of(None, (lo_p, hi_p), *given, catalog=catalog, log=log)
	return vis


def frame_ranges(images, region_geom, scale=None, percentiles=None):
	"""The percentiles (lo, hi) of each single band image of IMAGES ('value') over REGION_GEOM, in a single request
	(the colour ramp of each frame of an animation, of each step of a series): [(lo, hi) or (None, None) for an image
	without values]; [(None, None), ...] if Earth Engine cannot compute them."""
	lo_p, hi_p = check_percentiles(percentiles)
	reducer = _reducer(lo_p, hi_p)
	stats = ee.List([ee.Image(img).reduceRegion(reducer, region_geom, scale, bestEffort=True, maxPixels=int(1e6),
	                                            tileScale=4) for img in images])
	try:
		got = stats.getInfo()
	except ee.EEException:
		return [(None, None)] * len(images)
	return [((d or {}).get('value_lo'), (d or {}).get('value_hi')) for d in got]


def union(images, region_geom, entry=None, scale=None, vmin=None, vmax=None, palette=None, percentiles=None,
          what='frame'):
	"""(the colour ramp of all the maps of IMAGES, the frames of an animation or, with WHAT 'map', the dates of a time
	slider; how it was stretched), as vis_params with DESCRIBE: from the lowest of their first PERCENTILES to the highest of
	their second ones (frame_ranges), so that no map is left out of the colours. The map of the whole period hid a
	disturbance: with 2 years before a lava flow and 3 after it, its median was the lava, and the vegetation before it had
	the last colour. None if Earth Engine cannot compute them, or without values."""
	pct = check_percentiles(percentiles)
	if vmin is not None and vmax is not None:
		return vis_params(None, None, entry, scale, vmin, vmax, palette, percentiles=pct, describe=True)
	found = [(lo, hi) for lo, hi in frame_ranges(images, region_geom, scale, pct) if lo is not None and hi is not None]
	if not found:
		return None
	given = (vmin is not None, vmax is not None)
	lo, hi = ordered(vmin if given[0] else min(lo for lo, _ in found), vmax if given[1] else max(hi for _, hi in found),
	                 given, f'the {what}s')
	colours, log = ramp_between(entry, lo, hi, palette)
	return {'min': float(lo), 'max': float(hi), 'palette': colours}, stretch_of(None, pct, *given, log=log, union=what)


def frame_stretch(ranges, percentiles, vmin_given, vmax_given, what='frame', log=False):
	"""How the colours of the frames (or maps of each step) with their RANGES (see frame_ranges) were stretched: each
	between the PERCENTILES of its own values (stretch_of, per_frame), those without them (a frame without values, or
	all if Earth Engine could not compute them) with the range of the catalog: 'catalog' for all, or the frames that
	took it (catalog_frames, numbered from 1) and said in its text; log_frames with LOG: those with a wide range are on
	a logarithmic scale (is_log)."""
	missing = [i + 1 for i, (lo, hi) in enumerate(ranges) if lo is None or hi is None]
	every = bool(ranges) and len(missing) == len(ranges)
	out = stretch_of(f'the values of each {what} over the region', percentiles, vmin_given, vmax_given,
	                 catalog=every)
	out['per_frame'] = True
	if not out['method'] == 'given':
		if every:
			out['text'] += f' (for every {what})'
		else:
			out['text'] += f': each {what} has its own range, written next to it'
			if missing:
				out['catalog_frames'] = missing
				out['text'] += (f"; {what}s {', '.join(map(str, missing))} (without values) have the range of the "
				                'variable in the catalog')
	if log:
		out['log_frames'] = True
		out['text'] += f'; the {what}s whose maximum is {LOG_RATIO} times their minimum or more, on a logarithmic scale'
	return out


def rgb_vis(image, region_geom, scale=None, vmin=None, vmax=None, compute=True, percentiles=None, describe=False):
	"""Visualization of the true colour IMAGE (bands red, green and blue: reflectance): the three bands stretched
	together between VMIN and VMAX, by default the lowest of their PERCENTILES low and the highest of their PERCENTILES
	high over REGION_GEOM (by default RGB_STRETCH, 2 and 98). Without COMPUTE, or if Earth Engine cannot compute them,
	RGB_RANGE. Returns {'bands', 'min', 'max'} (the min and max of the three bands); with DESCRIBE, (that, how it was
	stretched: see stretch_of)."""
	lo_p, hi_p = check_percentiles(percentiles, RGB_STRETCH)
	catalog = False
	given = (vmin is not None, vmax is not None)
	if vmin is None or vmax is None:
		st = {}
		if compute:
			try:
				# tileScale 4, as the Earth Engine app (gee/core.js rgbPercentiles): the percentiles of Earth Engine are
				# approximate, and the tiles change them a little; smaller tiles also need less memory (four bands)
				st = ee.Image(image).select(RGB_BANDS).reduceRegion(_reducer(lo_p, hi_p), region_geom,
				                                                    scale, bestEffort=True, maxPixels=int(1e6),
				                                                    tileScale=4).getInfo() or {}
			except ee.EEException:
				st = {}
		lows = [st.get(f'{b}_lo') for b in RGB_BANDS]
		highs = [st.get(f'{b}_hi') for b in RGB_BANDS]
		if any(v is None for v in lows + highs):
			lo, hi = RGB_RANGE
			catalog = True
		else:
			lo, hi = min(lows), max(highs)
		vmin = lo if vmin is None else vmin
		vmax = hi if vmax is None else vmax
	vmin, vmax = ordered(vmin, vmax, given, 'the true colour')
	if vmax <= vmin:
		vmax = vmin + 1e-6
	vis = {'bands': list(RGB_BANDS), 'min': float(vmin), 'max': float(vmax)}
	if describe:
		stretch = stretch_of('the red, green and blue reflectance of the map over the region (one range for the '
		                     'three bands)', (lo_p, hi_p), *given)
		if catalog and not all(given):
			fixed = (f'reflectance from {RGB_RANGE[0]:g} to {RGB_RANGE[1]:g} (the percentiles were not computed: quick '
			         'map, or Earth Engine could not compute them)')
			stretch = {'method': 'catalog', 'text': fixed} if not any(given) else {
				'method': 'mixed', 'given': 'min' if given[0] else 'max', 'catalog': True,
				'text': f"{'minimum' if given[0] else 'maximum'} given by the user, the other end that of the "
				        f'{fixed}'}
		return vis, stretch
	return vis


def tile_url(image, vis):
	"""URL template of the Earth Engine map tiles of IMAGE with VIS ({z}/{x}/{y}, web Mercator)."""
	return ee.Image(image).getMapId(vis)['tile_fetcher'].url_format


def with_outline(image, vis, regions, color='000000', width=2, grey=None):
	"""IMAGE coloured with VIS and the outline of REGIONS drawn on top (an RGB image); with GREY (the image of filled), over it:
	the pixels of the region without data show its colour."""
	outline = ee.Image().byte().paint(regions, 1, width).visualize(palette=[color])
	drawn = ee.Image(image).visualize(**vis)
	return (drawn if grey is None else grey.blend(drawn)).blend(outline)


def filled(regions, kept=None, scale=None, bounds=None, dimensions=PREVIEW_PIXELS):
	"""REGIONS in the colour NO_DATA (an RGB image), transparent outside them and where KEPT (the mask of the conditions of a map:
	monitoreo.variable.mask) leaves the pixels out on purpose: they do not lack data. KEPT on the pixels of the map (see coarse)."""
	image = ee.Image.constant(0)
	if kept is not None:
		image = coarse(image.updateMask(kept), scale, bounds, dimensions)
	return image.clipToCollection(regions).visualize(palette=[NO_DATA])


def coarse(image, scale, bounds, dimensions=PREVIEW_PIXELS):
	"""IMAGE computed on a grid of SCALE metres (the pixels of its data) when they are bigger than the pixels of a
	preview of DIMENSIONS over BOUNDS ([w, s, e, n], degrees): Earth Engine then computes each pixel of the data once,
	instead of each pixel of the preview (hundreds of times fewer for MODIS or ERA5-Land over a small region), and the
	preview shows the pixels of the data. IMAGE as it is otherwise, or without SCALE or BOUNDS. IMAGE should not be
	clipped to the region yet: its clip would be computed on that grid too (a region smaller than a pixel would get a
	faint pixel); clip what this returns instead, on the pixels of the preview."""
	if not scale or not bounds:
		return image
	w, s, e, n = bounds
	size = max((e - w) * 111320 * math.cos(math.radians((s + n) / 2)), (n - s) * 110574)  # metres
	if float(scale) * int(dimensions) <= size:
		return image
	return ee.Image(image).reproject(ee.Projection('EPSG:4326').atScale(float(scale)))


def earth_engine_error(error):
	"""The message of Earth Engine in the HTTPError ERROR of a request of its PNG (its body: {"error": {"message"}}),
	or the error itself."""
	try:
		body = error.read().decode('utf-8', 'replace')
	except (OSError, ValueError, AttributeError, http.client.HTTPException):  # a body cut short, too
		body = ''
	try:
		message = json.loads(body)['error']['message']
	except (ValueError, KeyError, TypeError):
		message = body.strip()[:300]
	return message or str(error)


def thumbnail(image, region_geom, vis=None, dimensions=PREVIEW_PIXELS, path=None, crs=None):
	"""PNG (bytes) of IMAGE over REGION_GEOM, coloured with VIS (None if IMAGE is already RGB), in CRS (by default that
	of Earth Engine for thumbnails). ee.EEException with the message of Earth Engine if it cannot make it, or does not
	in PREVIEW_TIMEOUT seconds."""
	img = ee.Image(image).visualize(**vis) if vis else ee.Image(image)
	params = {'region': region_geom, 'dimensions': int(dimensions), 'format': 'png'}
	if crs:
		params['crs'] = crs
	url = img.getThumbURL(params)
	png = fetch(url, 'the PNG preview')
	if path:
		with open(path, 'wb') as f:
			f.write(png)
	return png


def fetch(url, what='the PNG preview', timeout=PREVIEW_TIMEOUT):
	"""The bytes of a picture that Earth Engine makes at URL (a thumbnail, or the GIF of an animation: WHAT, for the
	messages). ee.EEException with the message of Earth Engine if it cannot make it, or does not in TIMEOUT seconds."""
	if not url.startswith('https://'):
		raise ValueError(f'Earth Engine gave a thumbnail URL that is not https: {url}')
	try:
		# only https (checked above): the warning of Bandit about file:/ and other schemes does not apply
		with urllib.request.urlopen(url, timeout=timeout) as r:  # nosec B310
			return r.read()
	except urllib.error.HTTPError as e:  # before OSError (an HTTPError is one): its body says why
		raise ee.EEException(f'Earth Engine could not make {what}: {earth_engine_error(e)}') from e
	except http.client.HTTPException as e:  # the connection cut while the picture came (IncompleteRead, BadStatusLine)
		raise ee.EEException(f'Earth Engine could not send {what}: {e!r}') from e
	except (TimeoutError, urllib.error.URLError) as e:
		if isinstance(e, TimeoutError) or isinstance(getattr(e, 'reason', None), TimeoutError):
			raise ee.EEException(f'Earth Engine did not make {what} in {timeout // 60} minutes') from e
		raise
