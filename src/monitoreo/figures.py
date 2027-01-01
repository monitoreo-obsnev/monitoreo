"""Figures of the maps of MonitorEO for reports and papers (PNG, PDF or SVG), as the maps of cartoee of geemap (Wu,
2020), with matplotlib and without cartopy: the map that Earth Engine makes of the variable (with the outline of the
region) on its geographic extent, with a grid of longitudes and latitudes, a scale bar, a north arrow, the colour ramp
with its unit (or, for a categorical layer, the legend of its classes), the title and the credits of the data. The pixels
of the region without data are hatched in grey, with their share of it: blank, they look like the end of a pale ramp.

The map is a thumbnail of Earth Engine in geographic coordinates (EPSG:4326) of the bounds of the region and a margin,
drawn with the aspect of its mean latitude (a degree of longitude is cos(latitude) of a degree of latitude), so that
the shapes and the scale bar are right in the middle of the map (and nearly so in a region of some tens of km).

    Wu, Q. (2020). geemap: A Python package for interactive mapping with Google Earth Engine. Journal of Open Source
      Software, 5(51), 2305. https://doi.org/10.21105/joss.02305
"""

import io
import math
import os
import textwrap

from . import coverage
from .maps import NO_DATA, legend_colours

FORMATS = ('.png', '.pdf', '.svg')
KM_PER_DEGREE = 111.32  # of latitude, and of longitude at the equator
NO_DATA_STRIPE = '8c8c8c'  # the stripes over NO_DATA of the pixels of the region without data (hatch)
CREDIT_LINE = 5.5 * 1.25 / 72  # inches of a line of the credits (5.5 points)
LEGEND_CLASSES = 11  # classes of a categorical layer in the legend of a figure (then «and N more classes»)


def check(path, dpi=None):
	"""ValueError, before Earth Engine, for a file that is not PNG, PDF or SVG, or a resolution out of 72-600 dpi."""
	if path and os.path.splitext(str(path))[1].lower() not in FORMATS:
		raise ValueError(f'{path}: a figure is a PNG (.png), PDF (.pdf) or SVG (.svg)')
	if dpi is not None and not 72 <= int(dpi) <= 600:
		raise ValueError(f'dpi {dpi}: from 72 to 600')


def padded(bounds, margin=0.04):
	"""BOUNDS ([w, s, e, n], degrees) grown by MARGIN of their size on every side."""
	w, s, e, n = bounds
	dx, dy = (e - w) * margin or 0.001, (n - s) * margin or 0.001
	return [w - dx, s - dy, e + dx, n + dy]


def nice(x):
	"""The number 1, 2 or 5 × 10^k closest below X (for the length of a scale bar)."""
	if x <= 0:
		return 1.0
	k = 10 ** math.floor(math.log10(x))
	return max(m * k for m in (1, 2, 5) if m * k <= x)


def log_values(vmin, vmax, most=7):
	"""The values written on a logarithmic colour ramp from VMIN to VMAX: its 1, 2 and 5 × 10^k, or only the 1 × 10^k if
	they are more than MOST."""
	tens = range(math.floor(math.log10(vmin)), math.ceil(math.log10(vmax)) + 1)
	every = [float(f'{m}e{k}') for k in tens for m in (1, 2, 5) if vmin <= float(f'{m}e{k}') <= vmax]
	return every if len(every) <= most else [v for v in every if float(f'{v:e}'.split('e')[0]) == 1]


def log_ticks(bar, vmin, vmax):
	"""Write the values of log_values on the colour bar BAR (matplotlib), as numbers and not as powers of 10."""
	values = log_values(vmin, vmax)
	bar.set_ticks(values, labels=[f'{v:g}' for v in values])
	bar.ax.minorticks_off()


def scale_bar(bounds, share=0.25):
	"""(length in km, length in degrees of longitude) of a scale bar of about SHARE of the width of BOUNDS, at their
	mean latitude."""
	w, s, e, n = bounds
	per_degree = KM_PER_DEGREE * math.cos(math.radians((s + n) / 2))
	km = nice((e - w) * per_degree * share)
	return km, km / per_degree


def decimals(step, least=2):
	"""The decimals that tell apart the lines of a grid every STEP (and write them exactly), at least LEAST: 2 for 0.1
	or 0.05, 3 for 0.005 or 0.002, 4 for 0.0025."""
	d = least
	while d < 10 and abs(step * 10 ** d - round(step * 10 ** d)) > 1e-6:
		d += 1
	return d


def degrees(x, axis, digits=2):
	"""A longitude (AXIS 'x') or latitude ('y') as 3.45° W, 37.10° N, with DIGITS decimals."""
	sign = ('E' if x >= 0 else 'W') if axis == 'x' else ('N' if x >= 0 else 'S')
	return f'{abs(x):.{digits}f}° {sign}'


def hatch(img, region, stripes=True):
	"""(IMG with its pixels without data hatched, whether there are any): IMG (an array of height x width x RGBA, 0 to 1) is a map
	and REGION (the same size) the thumbnail of maps.filled of its region: no data, where the region is opaque and the map is not.
	Grey stripes, not one grey: the pale middle of some ramps is close to any grey, and none of them has stripes. Without STRIPES,
	one grey: where having no value is a result (a pixel that did not burn), most of the map may have none."""
	import numpy as np
	img, region = np.array(img, dtype=float), np.asarray(region, dtype=float)
	if img.shape != region.shape or img.shape[-1] != 4:
		return img, False
	empty = (region[..., 3] > 0.5) & (img[..., 3] < 0.5)
	rows, cols = np.indices(empty.shape)
	size = max(8, round(max(empty.shape) / 130))  # pixels from one stripe to the next one
	stripe = (rows + cols) % size < max(2, size // 4)
	for where, colour in ((empty, NO_DATA), (empty & stripe & stripes, NO_DATA_STRIPE)):
		img[where] = [int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4)] + [1]
	return img, bool(empty.any())


def map_figure(png, bounds, vis, unit='', title='', credits=(), path=None, dpi=300, width=7.0, classes=None, log=False,
               region_png=None, no_data='no data', percent=None, of='region'):
	"""Write to PATH (.png, .pdf or .svg) the figure of the map PNG (bytes of a thumbnail of Earth Engine of BOUNDS,
	[w, s, e, n], in EPSG:4326) coloured with VIS ({'min', 'max', 'palette'}), with its grid, scale bar, north arrow,
	colour ramp with UNIT, TITLE and CREDITS (lines); with CLASSES ([{'value', 'label', 'color'}], those of a categorical
	layer), the legend of the classes instead of the colour ramp (at most LEGEND_CLASSES, then how many more). With LOG, the
	palette of VIS is that of maps.log_colours and the colour ramp has a logarithmic axis. With REGION_PNG (the thumbnail of
	maps.filled of the region, as PNG), its pixels without data are hatched in grey, and the legend says so: NO_DATA (the words
	of the legend; 'no value' has no stripes) and PERCENT (OF the region, or of the pixels that its conditions keep; None: not said). Returns PATH."""
	from matplotlib.backends.backend_agg import FigureCanvasAgg
	from matplotlib.colorbar import ColorbarBase
	from matplotlib.colors import LinearSegmentedColormap, LogNorm, Normalize
	from matplotlib.figure import Figure
	from matplotlib.image import imread
	from matplotlib.patches import Patch, Rectangle
	from matplotlib.ticker import FuncFormatter, MaxNLocator
	from matplotlib.transforms import offset_copy

	w, s, e, n = bounds
	lat0 = (s + n) / 2
	aspect = 1 / max(math.cos(math.radians(lat0)), 0.05)
	img, empty = imread(io.BytesIO(png), format='png'), []
	if region_png:
		gap = no_data == 'no data'
		img, some = hatch(img, imread(io.BytesIO(region_png), format='png'), gap)
		if some or percent:  # also a few pixels that the thumbnail does not show
			share = f' ({coverage.no_data_percent(percent)} of the {of})' if percent else ''
			empty = [Patch(facecolor='#' + NO_DATA, edgecolor='#' + NO_DATA_STRIPE, linewidth=0.4, hatch='//////' if gap else None,
			               label=no_data + share)]
	ratio = (n - s) * aspect / max(e - w, 1e-9)  # height / width of the map on the page
	map_h = min(width * 0.86 * ratio, 9.0)
	lines = [textwrap.fill(c, 140) for c in credits if c]
	foot = sum(x.count('\n') + 1 for x in lines) * CREDIT_LINE  # inches of the credits, under the colour ramp
	height = map_h + 1.85 + foot
	fig = Figure(figsize=(width, height))
	FigureCanvasAgg(fig)
	top = 1 - 0.5 / height
	bottom = (1.25 + foot) / height
	ax = fig.add_axes([0.1, bottom, 0.86, top - bottom])
	ax.imshow(img, extent=[w, e, s, n], interpolation='nearest', zorder=1)
	ax.set_xlim(w, e)
	ax.set_ylim(s, n)
	ax.set_aspect(aspect)
	for axis, name in ((ax.xaxis, 'x'), (ax.yaxis, 'y')):  # the decimals of the labels from the step of the grid
		axis.set_major_locator(MaxNLocator(5))
		ticks = axis.get_major_locator()()
		digits = decimals(min(b - a for a, b in zip(ticks, ticks[1:]))) if len(ticks) > 1 else 2
		axis.set_major_formatter(FuncFormatter(lambda v, _, name=name, digits=digits: degrees(v, name, digits)))
	ax.tick_params(labelsize=7)
	ax.grid(color='#555', linestyle=':', linewidth=0.5, alpha=0.7, zorder=2)
	# the north arrow, top right, of the same size whatever the map (33 points with its N), smaller in a map lower than
	# it (a strip of 20:1), to fit in it: the N, and the arrow under it
	k = max(0.1, min(1.0, (ax.get_position().height * height * 72 - 2) / 33))
	ax.annotate('N', xy=(0.95, 1), xycoords='axes fraction', xytext=(0, -3 * k), textcoords='offset points',
	            ha='center', va='top', fontsize=10 * k, fontweight='bold', zorder=5)
	ax.annotate('', xy=(0.95, 1), xycoords=offset_copy(ax.transAxes, fig, y=-15 * k, units='points'),
	            xytext=(0, -18 * k), textcoords='offset points', zorder=5,
	            arrowprops={'facecolor': 'black', 'edgecolor': 'black', 'width': 2.5 * k, 'headwidth': 9 * k,
	                        'headlength': 9 * k})
	# the scale bar, bottom left: two halves, black and white
	km, deg = scale_bar(bounds)
	x0, y0, h = w + (e - w) * 0.04, s + (n - s) * 0.05, (n - s) * 0.012
	for i, colour in enumerate(('black', 'white')):
		ax.add_patch(Rectangle((x0 + i * deg / 2, y0), deg / 2, h, facecolor=colour, edgecolor='black', linewidth=0.6,
		                       zorder=5))
	label = f'{km:g} km' if km >= 1 else f'{km * 1000:g} m'
	ax.text(x0 + deg / 2, y0 + h * 1.8, label, ha='center', va='bottom', fontsize=7, zorder=5,
	        bbox={'facecolor': 'white', 'edgecolor': 'none', 'alpha': 0.7, 'pad': 1})
	if classes:  # the classes of a categorical layer: a patch of the colour of each, under the map
		shown = list(classes)[:LEGEND_CLASSES]
		handles = [Patch(facecolor=c['color'], edgecolor='#555', linewidth=0.4,
		                 label=textwrap.shorten(str(c['label']), 50, placeholder='…')) for c in shown]
		if len(classes) > len(shown):
			handles.append(Patch(facecolor='none', edgecolor='none', label=f'and {len(classes) - len(shown)} more classes'))
		handles += empty
		fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(0.53, bottom - 0.3 / height), fontsize=6,
		           ncol=min(3, len(handles)), frameon=False, handlelength=1.2, columnspacing=1.2)
	else:  # the colour ramp, under the map
		cax = fig.add_axes([0.25, bottom - 0.62 / height, 0.56, 0.16 / height])
		colours = legend_colours(vis['palette'], vis['min'], vis['max']) if log else vis['palette']
		cmap = LinearSegmentedColormap.from_list('ramp', ['#' + str(c).lstrip('#') for c in colours])
		norm = LogNorm if log else Normalize  # on a logarithmic scale, see maps.is_log
		bar = ColorbarBase(cax, cmap=cmap, norm=norm(vis['min'], vis['max']), orientation='horizontal')
		if log:
			log_ticks(bar, vis['min'], vis['max'])
		bar.ax.tick_params(labelsize=7)
		if unit:
			bar.set_label(unit, fontsize=8)
		if empty:  # under the left end of the ramp
			fig.legend(handles=empty, loc='upper left', bbox_to_anchor=(0.09, bottom - 0.86 / height), fontsize=7, frameon=False,
			           handlelength=1.6, borderaxespad=0)
	if title:
		fig.suptitle(textwrap.fill(title, 95), fontsize=10, y=1 - 0.12 / height, va='top')
	if lines:  # at the foot, in the space kept for them
		fig.text(0.02, 0.08 / height, '\n'.join(lines), fontsize=5.5, color='#444', va='bottom', ha='left')
	fig.savefig(path, dpi=int(dpi))
	return path
