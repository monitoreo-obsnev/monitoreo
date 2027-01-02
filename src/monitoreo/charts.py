"""Charts of the time series (PNG), with matplotlib but without pyplot, so they can be drawn inside QGIS too. Each one
says under it where its values come from, with a line «Data: SOURCE» (the data_source of the answers of the services,
see monitoreo.coverage), when it is given."""

import contextlib
import contextvars
import datetime as dt
import io
import re
import statistics
import textwrap

from . import composite, timeseries

SOURCE_SIZE = 7  # points of the line «Data: ...» under a chart
SOURCE_COLOUR = '#555555'


# the words of the charts of the areas by class and of the trends in Spanish, for the page and the report of the assistant (language)
SPANISH = {'Data': 'Datos', 'classes': 'clases', 'regions': 'regiones', ' and ': ' y ', 'in the table': 'en la tabla',
           '/year': '/año', 'changes about': 'cambia hacia',
           'only part of the region or of the days seen, unlike the other steps: do not compare':
           'solo se ve parte de la región o de los días, no como en los demás pasos: no comparar',
           'only a part of the days or images of the step: do not compare':
           'solo una parte de los días o imágenes del paso: no comparar',
           'data on part of the region (under 50 %, or 80 % of its best step) or of its days':
           'datos en parte de la región (menos del 50 %, o del 80 % de su mejor paso) o de sus días'}
_lang = contextvars.ContextVar('monitoreo_charts_language', default='en')


@contextlib.contextmanager
def language(lang):
	"""The charts of the areas by class and of the trends drawn inside it have their own words and numbers in LANG ('en' or
	'es'); their title and the names of their classes, parts of the year and axes are those given (report_es.areas_chart,
	trends_chart)."""
	token = _lang.set(lang)
	try:
		yield
	finally:
		_lang.reset(token)


def _words(text):
	return SPANISH.get(text, text) if _lang.get() == 'es' else text


def _figures(text):
	"""The numbers of TEXT (12,345.6) as the language of the chart writes them (report.number_es: 12 345,6)."""
	if _lang.get() != 'es':
		return text
	from .report import number_es
	return re.sub(r'\d[\d,]*(\.\d+)?', lambda m: number_es(m[0]), text)


def _number_axis(axis):
	"""The numbers of AXIS (of values, not of years) as the language of the chart writes them."""
	if _lang.get() != 'es':
		return
	from matplotlib.ticker import ScalarFormatter

	class Spanish(ScalarFormatter):
		def __call__(self, x, pos=None):
			return _figures(super().__call__(x, pos))

		def get_offset(self):
			return _figures(super().get_offset())
	axis.set_major_formatter(Spanish())


def source_line(source):
	"""The line under a chart that says where its values come from: 'Data: SOURCE', or None without SOURCE."""
	return f"{_words('Data')}: {source}" if source else None


def _with_source(fig, source):
	"""Write the line «Data: SOURCE» (see source_line) at the bottom left of FIG, in as many lines as its width needs,
	and return the fraction of the height of FIG that the chart leaves free for it (rect of tight_layout); 0 without
	SOURCE."""
	text = source_line(source)
	if not text:
		return 0
	lines = textwrap.wrap(text, max(40, int(fig.get_figwidth() * 17)))  # some 17 characters of 7 points per inch
	fig.text(0.01, 0.01, '\n'.join(lines), fontsize=SOURCE_SIZE, color=SOURCE_COLOUR, ha='left', va='bottom')
	return min(0.3, (len(lines) * SOURCE_SIZE * 1.3 + 6) / 72 / fig.get_figheight())


def bar_width(dates):
	"""Width in days of the bars of a series with DATES (dt.date, those of its steps): 80 % of the shortest gap between
	two of them (1 day for a single date), so that the bars of the steps do not touch."""
	days = sorted(set(dates))
	gaps = [(b - a).days for a, b in zip(days, days[1:])]
	return 0.8 * (min(gaps) if gaps else 1)


# the points drawn hollow (timeseries.hollow): the two rules, so that they are not taken for the steps cut by the period (PARTIAL_LABEL)
HOLLOW_LABEL = 'data on part of the region (under 50 %, or 80 % of its best step) or of its days'


# the hollow points of the hectares of a class (area_steps_png)
LOW_AREA_LABEL = 'only part of the region or of the days seen, unlike the other steps: do not compare'
PARTIAL_LABEL = 'only a part of the days or images of the step: do not compare'  # hollow diamonds (timeseries.partial)


def _hollow(ax, rows, x, colour, size, zorder=4):
	"""Draw hollow, over those of a line, the points of ROWS (their X, a function of the row, and their value) of COLOUR
	and SIZE (points) with the value of a part of their region (timeseries.hollow) and, as diamonds, those of the
	steps with only a part of their days (timeseries.partial); the set of labels of those drawn."""
	drawn = set()
	for label, marker, which in ((HOLLOW_LABEL, 'o', lambda r: timeseries.hollow(r) and not timeseries.partial(r)),
	                             (PARTIAL_LABEL, 'D', timeseries.partial)):
		points = [(x(r), r['value']) for r in rows if which(r)]
		if points:
			drawn.add(label)
			ax.plot([p[0] for p in points], [p[1] for p in points], color=colour, linestyle='none', marker=marker,
			        markersize=size, markerfacecolor='white', markeredgecolor=colour, markeredgewidth=0.9, zorder=zorder)
	if any(timeseries.hollow(r) and timeseries.partial(r) for r in rows):  # both reasons: a diamond, and both notes
		drawn.add(HOLLOW_LABEL)
	return drawn


def _hollow_keys(drawn):
	"""The handles of the legend that say what the hollow points DRAWN (labels: see _hollow) are."""
	from matplotlib.lines import Line2D
	return [Line2D([], [], linestyle='none', marker=marker, markersize=4, markerfacecolor='white',
	               markeredgecolor='#555555', markeredgewidth=0.9, label=_words(label))
	        for label, marker in ((HOLLOW_LABEL, 'o'), (LOW_AREA_LABEL, 'o'), (PARTIAL_LABEL, 'D')) if label in drawn]


def time_series_png(rows, path=None, title=None, ylabel=None, width=10, height=4.5, dpi=150, source=None, bars=False,
                    season=None, step=None):
	"""PNG (bytes) of the time series ROWS ([{region, date, value, ...}]): a line per region, with gaps where a step
	has no value and hollow points for the values of a part of the region (timeseries.hollow, rows with
	coverage). With BARS (the snow cover days, metric days), a bar per step from 0, those of the regions side by
	side, and none where a step has no value. Hollow diamonds (hollow bars), the steps with only a part of their days
	(timeseries.partial). With the STEP 'annual', the label of each year is under its point, whatever its day (a season of
	July to October is on 1 July, not on the 1 January of the axis of dates); with the SEASON of an annual series that
	crosses the new year (composite.season_of), each step has its name, '2022-23'. It is also written to PATH if given."""
	from matplotlib.figure import Figure

	fig = Figure(figsize=(width, height), dpi=dpi)
	ax = fig.add_subplot()
	regions = []
	for r in rows:
		if r['region'] not in regions:
			regions.append(r['region'])
	wide = bar_width([dt.date.fromisoformat(r['date']) for r in rows]) / max(len(regions), 1) if bars else 0
	low = set()  # the labels of the hollow points
	partial = False  # whether there are hollow bars
	for i, name in enumerate(regions):
		pts = sorted((dt.date.fromisoformat(r['date']), r.get('value')) for r in rows if r['region'] == name)
		if bars:  # each bar at its date, moved so that those of the regions sit side by side around it
			shift = dt.timedelta(days=wide * (i - (len(regions) - 1) / 2))
			pts = [(dt.datetime.combine(d, dt.time()) + shift, v) for d, v in pts if v is not None]
			cut = {r['date'] for r in rows if r['region'] == name and timeseries.partial(r)}
			drawn = ax.bar([p[0] for p in pts], [p[1] for p in pts], width=wide, label=name, color=f'C{i % 10}')
			for (d, _), bar in zip(pts, drawn):
				if (d - shift).date().isoformat() in cut:
					bar.set(facecolor='white', edgecolor=f'C{i % 10}', linewidth=0.9)
			partial |= bool(cut)
			continue
		x = [p[0] for p in pts]
		y = [p[1] if p[1] is not None else float('nan') for p in pts]
		line = ax.plot(x, y, marker='o', markersize=3, linewidth=1.2, label=name)[0]
		low |= _hollow(ax, [r for r in rows if r['region'] == name], lambda r: dt.date.fromisoformat(r['date']),
		               line.get_color(), 4)
	if bars or season or step == 'annual':
		_step_labels(ax, sorted({dt.date.fromisoformat(r['date']) for r in rows}), season=season, step=step)
	if title:
		ax.set_title(textwrap.fill(title, 90), fontsize=11)
	if ylabel:
		ax.set_ylabel(ylabel)
	ax.grid(alpha=0.3)
	if len(regions) > 1 or low or partial:
		from matplotlib.patches import Patch
		handles = [Patch(color=f'C{i % 10}', label=g) for i, g in enumerate(regions)] if bars else \
			ax.get_legend_handles_labels()[0]  # the first bar of a region may be hollow
		ax.legend(handles=(handles if len(regions) > 1 else []) + _hollow_keys(low) +
		          ([Patch(facecolor='white', edgecolor='#555555', label=PARTIAL_LABEL)] if partial else []),
		          fontsize=8, frameon=False)
	if season or step != 'annual':  # the years alone are short: level, each centred under its point
		fig.autofmt_xdate()
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def _step_labels(ax, dates, most=None, season=None, step=None):
	"""Under the points or the bars of the steps DATES, the label of each step (of one in every few, so that there are at most MOST,
	by default as many as fit for the length of the label):
	its year ('2022-23' with the SEASON of an annual series, see composite.season_of), its month or its day, as the steps
	are (STEP 'annual', or the gaps between them: a first year that the period cuts is nearer to the second one)."""
	if not dates:
		return
	gap = min(((b - a).days for a, b in zip(dates, dates[1:])), default=1)
	step = 'annual' if season or step == 'annual' or gap >= 360 else 'monthly' if gap >= 28 else 'daily'
	most = most or {'annual': 16 if season else 18, 'monthly': 16}.get(step, 12)  # the longer the label, the fewer
	shown = dates[::-(-len(dates) // most)]
	if step == 'annual' and len(shown) > 2 and (most + 1) * (shown[1] - shown[0]) < shown[-1] - shown[0]:
		shown = shown[1:]  # a first year cut by the period, without room for its label before the next one
	ax.set_xticks([dt.datetime.combine(d, dt.time()) for d in shown],
	              [d.strftime('%Y-%m') if step == 'monthly' else composite.step_name(d, step, season) for d in shown])


def _year_axis(ax, season, nbins, **kw):
	"""Whole years on the x axis of AX, at most NBINS, or its seasons by their names ('2022-23') with the SEASON of the
	series if it crosses the new year."""
	from matplotlib.ticker import FuncFormatter, MaxNLocator
	ax.xaxis.set_major_locator(MaxNLocator(nbins=nbins, integer=True, **kw))
	if composite.crosses_year(season):
		ax.xaxis.set_major_formatter(FuncFormatter(lambda y, _: composite.year_name(round(y), season)))


def _png(fig, path=None):
	from matplotlib.backends.backend_agg import FigureCanvasAgg
	buf = io.BytesIO()
	FigureCanvasAgg(fig).print_png(buf)
	png = buf.getvalue()
	if path:
		with open(path, 'wb') as f:
			f.write(png)
	return png


LEGEND_INSIDE = 3  # regions (or zones) named in the legend inside the axes of a chart of trends; with more, it is under them


def trends_png(yearly, trends, path=None, title=None, ylabel=None, dpi=120, source=None, season=None):
	"""PNG (bytes) of the yearly values of each part of the year (YEARLY: [{region, part, year, value}]) with the Sen
	line of its trend (TRENDS: rows of monitoreo.trends.trend_rows), dashed, and where the trend changes within the period, the
	line of each part of it, solid (trends.change_lines); a panel per part and a colour per region; hollow,
	the values of a part of the region (timeseries.hollow, with coverage in YEARLY). With the SEASON of the series,
	if it crosses the new year, its years are seasons ('2022-23'). The legend is under the axes with more than LEGEND_INSIDE
	regions."""
	from matplotlib.figure import Figure

	from .composite import year_name
	from .trends import change_lines

	parts = sorted({t['part'] for t in trends})
	regions = []
	for t in trends:
		if t['region'] not in regions:
			regions.append(t['region'])
	cols = min(len(parts), 4)
	rows_n = -(-len(parts) // cols)
	width = max(3.2 * cols + 0.5, 8)
	fig = Figure(figsize=(width, 2.5 * rows_n + 0.8 + (0.6 if cols == 1 else 0)), dpi=dpi)
	low = set()  # the labels of the hollow points
	for i, part in enumerate(parts):
		ax = fig.add_subplot(rows_n, cols, i + 1)
		label = ''
		for j, region in enumerate(regions):
			color = f'C{j % 10}'
			pts = sorted((r['year'], r['value']) for r in yearly
			             if r['region'] == region and r['part'] == part and r['value'] is not None)
			if pts:
				ax.plot([p[0] for p in pts], [p[1] for p in pts], 'o', ms=3, color=color, label=region)
				low |= _hollow(ax, [r for r in yearly if r['region'] == region and r['part'] == part],
				               lambda r: r['year'], color, 4)
			t = next((t for t in trends if t['region'] == region and t['part'] == part), None)
			if t and t['slope'] is not None and pts:
				x0, x1 = pts[0][0], pts[-1][0]
				# Sen's intercept (trends.sen) at the first year with a value: that of the row is at the first year of the
				# period, which may have none (the line came out moved)
				y0 = statistics.median(v - t['slope'] * (x - x0) for x, v in pts)
				ax.plot([x0, x1], [y0, y0 + t['slope'] * (x1 - x0)], '--', color=color, lw=1)
				for a, b, slope, at, _ in change_lines(t):
					ax.plot([a, b], [at + slope * (x - t['change_year']) for x in (a, b)], '-', color=color, lw=1.6)
				label = label or t['label']
				if len(regions) == 1:
					label += f"  {_figures(format(t['slope'], '+.3g'))}{_words('/year')}, p={_figures(format(t['p_value'], '.2g'))}"
					if t.get('change_year') is not None:
						label += f"; {_words('changes about')} {year_name(t['change_year'], season)}"
		ax.set_title(label, fontsize=8)
		_year_axis(ax, season, 5)
		_number_axis(ax.yaxis)
		ax.tick_params(labelsize=7)
		ax.grid(alpha=0.3)
	if len(regions) > 1 or low:
		handles = fig.axes[0].get_legend_handles_labels()[0] if len(regions) > 1 else []
		if len(regions) <= LEGEND_INSIDE:
			fig.axes[0].legend(handles=handles + _hollow_keys(low), fontsize=7, frameon=False)
	if title:
		fig.suptitle(textwrap.fill(title, int(width * 11)), fontsize=10)
	if ylabel:
		fig.supylabel(ylabel, fontsize=9)
	if len(regions) > LEGEND_INSIDE:  # it covered the points of the last years
		_legend_below(fig, handles + _hollow_keys(low), source)
	else:
		fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def comparison_png(profile, labels, path=None, title=None, ylabel=None, names=('reference period', 'other period'),
                   width=10, height=4.5, dpi=150, source=None, rows=None, season=None):
	"""PNG (bytes) of the comparison of two periods (PROFILE: rows of monitoreo.trends.profile): the mean of each part
	of the year in the reference period (blue, circles, solid) and in the other (red, squares, dashed), or a colour per
	region if there are several. LABELS: {part: name}. With a single part (the step annual) and ROWS (the values of each
	year, services.compare_series), the value of each year and the mean of each period (see _comparison_years), whose years
	are seasons ('2022-23') if the SEASON of the series crosses the new year."""
	from matplotlib.figure import Figure

	regions = list(dict.fromkeys(r['region'] for r in profile))
	parts = sorted({r['part'] for r in profile})
	if len(parts) == 1 and any(r.get('value') is not None for r in rows or []):
		return _comparison_years(profile, rows, regions, path, title, ylabel, names, width, height, dpi, source, season)
	fig = Figure(figsize=(width, height), dpi=dpi)
	ax = fig.add_subplot()
	x = list(range(len(parts)))
	for j, region in enumerate(regions):
		mine = {r['part']: r for r in profile if r['region'] == region}
		for k, (key, style, marker, name) in enumerate((('reference', '-', 'o', names[0]), ('other', '--', 's', names[1]))):
			y = [mine[p][key] if p in mine and mine[p][key] is not None else float('nan') for p in parts]
			color = ('C0', 'C3')[k] if len(regions) == 1 else f'C{j % 10}'
			lab = name if len(regions) == 1 else f'{region} · {name}'
			ax.plot(x, y, style, marker=marker, ms=4 if len(parts) > 1 else 7, lw=1.4, color=color, label=lab)
			if len(parts) == 1 and y[0] == y[0]:
				ax.annotate(f'{y[0]:.4g}', (0, y[0]), textcoords='offset points', xytext=(10, -3), fontsize=8, color=color)
	if len(parts) == 1:
		ax.set_xlim(-1, 1)
	ax.set_xticks(x)
	ax.set_xticklabels([labels.get(p, str(p)) for p in parts], rotation=45 if len(parts) > 12 else 0, fontsize=8)
	if title:
		ax.set_title(textwrap.fill(title, 90), fontsize=11)
	if ylabel:
		ax.set_ylabel(ylabel)
	ax.grid(alpha=0.3)
	ax.legend(fontsize=8, frameon=False)
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def _short(name, most):
	"""NAME in at most MOST characters: its beginning and its end, where names tell each other apart."""
	name = str(name)
	return name if len(name) <= most else f'{name[:most - most // 3 - 1].rstrip()}…{name[-(most // 3):].lstrip()}'


COMPARISON_PANELS = 24  # regions drawn at most in the comparison of a single part, a panel each


def _comparison_years(profile, rows, regions, path, title, ylabel, names, width, height, dpi, source, season=None):
	"""PNG (bytes) of the comparison of two periods with a single part of the year (comparison_png): the value of each
	year (ROWS), a point of the colour of its period (blue circles, red squares), and the mean of each period (PROFILE),
	a line over its years with its value; a panel per region (at most COMPARISON_PANELS), on the same y axis. Hollow, the
	years with data on a part of the region (timeseries.hollow)."""
	from matplotlib.figure import Figure
	from matplotlib.lines import Line2D
	from matplotlib.patheffects import withStroke

	left, regions = len(regions) - COMPARISON_PANELS, regions[:COMPARISON_PANELS]
	cols = 1 if len(regions) < 4 else 2 if len(regions) < 9 else 3
	lines = -(-len(regions) // cols)
	fig = Figure(figsize=(width, height if lines == 1 else 0.9 + 2.4 * lines), dpi=dpi)
	axes = fig.subplots(lines, cols, sharex=True, sharey=True, squeeze=False)
	low = set()
	look = (('reference', 'C0', 'o', '-'), ('other', 'C3', 's', '--'))
	for i, ax in enumerate(axes.flat):
		if i >= len(regions):
			ax.set_visible(False)
			continue
		mean = next(r for r in profile if r['region'] == regions[i])
		used = [{r['year'] for r in rows if r['region'] == regions[i] and r['period'] == p[0] and r.get('value') is not None}
		        for p in look]
		both = used[0] & used[1]  # periods that overlap: the points of a year in both, one beside the other
		for (period, color, marker, style), aside in zip(look, (-0.12, 0.12)):
			mine = [r for r in rows if r['region'] == regions[i] and r['period'] == period and r.get('value') is not None]
			if not mine:
				continue
			years = [r['year'] for r in mine]
			ax.plot([y + aside * (y in both) for y in years], [r['value'] for r in mine], color=color, linestyle='none', marker=marker, ms=6)
			low |= _hollow(ax, mine, lambda r, by=aside: r['year'] + by * (r['year'] in both), color, 6)
			if mean[period] is not None:
				ends = (min(years) - 0.4, max(years) + 0.4)
				ax.plot(ends, [mean[period]] * 2, style, color=color, lw=1.6, zorder=1)
				ax.annotate(f'{mean[period]:.4g}', (ends[1], mean[period]), textcoords='offset points', xytext=(3, 3),
				            fontsize=8, color=color, zorder=6, path_effects=[withStroke(linewidth=3, foreground='white')])
		if len(regions) > 1:
			ax.set_title(_short(regions[i], 130 // cols), fontsize=9, loc='left')
		if ylabel and i % cols == 0:
			ax.set_ylabel(ylabel)
		if i + cols >= len(regions):  # the last panel of its column
			ax.tick_params(labelbottom=True)
		ax.margins(x=0.06, y=0.12)
		_year_axis(ax, season, 12 if cols == 1 else 6 if cols == 2 or not season else 4)
		ax.grid(alpha=0.3)
	keys = [Line2D([], [], color=color, marker=marker, linestyle=style, ms=6, lw=1.6, label=f'{name}: years and mean')
	        for (_, color, marker, style), name in zip(look, names)]
	heading = textwrap.fill(title, 100) if title else ''
	if left > 0:
		heading += f'\n(the first {COMPARISON_PANELS} regions; {left} more in the table)'
	if heading:
		fig.suptitle(heading.strip(), fontsize=11 if len(regions) == 1 else 10)
	_legend_below(fig, keys + _hollow_keys(low), source)
	return _png(fig, path)


def _legend_below(fig, handles, source, size=8):
	"""Lay out FIG with the legend of HANDLES under its charts, in as many rows as its width needs, over the line of
	its SOURCE (_with_source), never over their data."""
	from matplotlib.backends.backend_agg import FigureCanvasAgg

	base = _with_source(fig, source)
	renderer = FigureCanvasAgg(fig).get_renderer()
	for ncol in range(max(1, min(len(handles), 6)), 0, -1):  # the most columns that fit in the width
		legend = fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.5, base), ncol=ncol, fontsize=size,
		                    frameon=False)
		box = legend.get_window_extent(renderer)
		if ncol == 1 or box.width <= 0.98 * fig.bbox.width:
			break
		legend.remove()
	fig.tight_layout(rect=(0, base + box.height / fig.bbox.height, 1, 1))


def areas_png(rows, colours=None, path=None, title=None, dpi=120, max_regions=6, source=None):
	"""PNG (bytes) of the hectares of each class (ROWS: [{region, label, ha, percent}], see monitoreo.classes): a panel
	of horizontal bars per feature (the first MAX_REGIONS; also for features with the same name), each class with its
	colour (COLOURS: {label: 'rrggbb'}) and its %, the classes without area left out."""
	from matplotlib.figure import Figure

	features = []  # the rows of each feature: a new one where the region changes or a class comes again
	for r in rows:
		if not features or r['region'] != features[-1][0]['region'] or any(r['label'] == q['label'] for q in features[-1]):
			features.append([])
		features[-1].append(r)
	features = features[:max_regions]
	shown = [[r for r in f if r.get('ha')] for f in features]
	n = max(1, max((len(v) for v in shown), default=1))
	fig = Figure(figsize=(9, 1.2 + 0.32 * n * len(features)), dpi=dpi)
	for i, f in enumerate(features):
		ax = fig.add_subplot(len(features), 1, i + 1)
		rs = list(reversed(shown[i]))
		ax.barh([textwrap.shorten(str(r['label']), 45) for r in rs], [r['ha'] for r in rs],
		        color=[f"#{(colours or {}).get(r['label'], '6baed6')}" for r in rs], edgecolor='#555', linewidth=0.4)
		for y, r in enumerate(rs):
			if r.get('percent') is not None:
				ax.text(r['ha'], y, _figures(f" {r['percent']:.1f} %"), va='center', fontsize=8)
		ax.set_xlabel('ha' if i == len(features) - 1 else '')
		ax.tick_params(labelsize=8)
		ax.grid(axis='x', alpha=0.3)
		ax.margins(x=0.15)
		if len(features) > 1:
			ax.set_title(str(f[0]['region']), fontsize=9, loc='left')
	if title:
		fig.suptitle(textwrap.fill(title, 100), fontsize=10)
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def area_steps_png(rows, colours=None, path=None, title=None, dpi=120, source=None, step='annual', season=None, max_classes=8,
                   max_regions=10):
	"""PNG (bytes) of the hectares of each class through time (ROWS: [{region, date, label, ha, coverage, partial}], see
	monitoreo.classes.step_rows): a panel per class (the first MAX_CLASSES), each with its own axis from 0, so that a small
	class (the water of a reservoir) is seen beside a big one (the land around it), with a line per region (the first
	MAX_REGIONS); with a single region, a dark line over the colour of the class (COLOURS: {label: 'rrggbb'}), which may be almost
	white. Gaps where a step has no data,
	hollow points where it sees less of the region than the others or few of its days (low_coverage: its hectares are not comparable), hollow diamonds in
	the incomplete steps (partial).
	The steps are named as STEP and SEASON say (composite.step_name)."""
	from matplotlib.figure import Figure

	labels = list(dict.fromkeys(r['label'] for r in rows))
	regions = list(dict.fromkeys(r['region'] for r in rows))
	shown, drawn = labels[:max_classes], regions[:max_regions]
	fig = Figure(figsize=(9, 1.4 + 1.9 * len(shown)), dpi=dpi)
	day = lambda r: dt.date.fromisoformat(r['date'])  # noqa: E731
	low, first = set(), None
	for i, label in enumerate(shown):
		ax = fig.add_subplot(len(shown), 1, i + 1, **({'sharex': first} if first is not None else {}))
		first = first or ax
		for k, name in enumerate(drawn):
			pts = [dict(r, value=r['ha']) for r in rows if r['label'] == label and r['region'] == name]
			colour = '#404040' if len(regions) == 1 else f'C{k % 10}'
			values = [r['value'] if r['value'] is not None else float('nan') for r in pts]
			if len(regions) == 1:
				ax.fill_between([day(r) for r in pts], values, color=f"#{(colours or {}).get(label, '6baed6')}", alpha=0.75, linewidth=0)
			ax.plot([day(r) for r in pts], values, marker='o', markersize=4, linewidth=1.4, color=colour, label=name)
			for text, marker, which in ((LOW_AREA_LABEL, 'o', lambda r: r.get('low_coverage') and not r.get('partial')),
			                            (PARTIAL_LABEL, 'D', lambda r: r.get('partial'))):
				hollow = [r for r in pts if r['value'] is not None and which(r)]
				if hollow:
					low.add(text)
					ax.plot([day(r) for r in hollow], [r['value'] for r in hollow], color=colour, linestyle='none', marker=marker,
					        markersize=5, markerfacecolor='white', markeredgecolor=colour, markeredgewidth=0.9, zorder=4)
		top = max((r['ha'] for r in rows if r['label'] == label and r['region'] in drawn and r['ha'] is not None), default=0)
		ax.set_ylim(0, 1.12 * top or 1)
		ax.set_title(str(label), fontsize=9, loc='left')
		ax.set_ylabel('ha', fontsize=8)
		ax.tick_params(labelsize=8, labelbottom=i == len(shown) - 1)
		ax.grid(alpha=0.3)
	dates = sorted({day(r) for r in rows})
	most = {'annual': 12 if composite.crosses_year(season) else 18, 'monthly': 12}.get(step, 10)
	ticks = dates[::max(1, -(-len(dates) // most))]
	first.set_xticks(ticks, [composite.step_name(d, step, season) for d in ticks])
	more = '{0} {1} más' if _lang.get() == 'es' else '{0} more {1}'
	left = [more.format(len(v) - len(s), _words(what)) for v, s, what in ((labels, shown, 'classes'), (regions, drawn, 'regions'))
	        if len(v) > len(s)]
	if title:
		fig.suptitle(textwrap.fill(title + (f" ({_words(' and ').join(left)} {_words('in the table')})" if left else ''), 100), fontsize=10)
	handles = (first.get_legend_handles_labels()[0] if len(regions) > 1 else []) + _hollow_keys(low)
	if handles:
		_legend_below(fig, handles, source)
	else:
		fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def sankey_png(flows, colours=None, path=None, title=None, names=('', ''), dpi=120, source=None, note=None):
	"""PNG (bytes) of a Sankey diagram of FLOWS ([(from, to, hectares)]): the classes of the first year on the left and
	those of the other on the right, each with its colour (COLOURS: {class: 'rrggbb'}), with a band of each flow
	between them, as wide as its hectares; NAMES, the titles of both columns (the years); NOTE, a line under the TITLE (what to
	know to read it: see classes.chart_note)."""
	from matplotlib.figure import Figure
	from matplotlib.patches import PathPatch, Rectangle
	from matplotlib.path import Path

	flows = [(a, b, h) for a, b, h in flows if h and h > 0]
	order = list(colours or {})  # both columns in the order of the classes of COLOURS, then the others
	pos = lambda n: (order.index(n) if n in order else len(order), str(n))
	left = sorted(dict.fromkeys(a for a, _, _ in flows), key=pos)
	right = sorted(dict.fromkeys(b for _, b, _ in flows), key=pos)
	total = sum(h for _, _, h in flows) or 1.0
	gap = 0.02
	# the height of all the classes, without the gaps of the longest column: the same hectares, the same height in both
	# columns and in the bands
	k = 1 - gap * (max(len(left), len(right), 1) - 1)
	fig = Figure(figsize=(9, 5.5), dpi=dpi)
	ax = fig.add_subplot()

	def column(nodes, side):
		out, y = {}, 1.0
		for n in nodes:
			h = sum(f[2] for f in flows if f[side] == n) / total * k
			out[n] = [y - h, y]
			y -= h + gap
		return out

	ly, ry = column(left, 0), column(right, 1)
	colour = lambda n: f"#{(colours or {}).get(n, '9e9e9e')}"
	lpos, rpos = {n: v[1] for n, v in ly.items()}, {n: v[1] for n, v in ry.items()}
	for a, b, h in sorted(flows, key=lambda f: (left.index(f[0]), right.index(f[1]))):
		w = h / total * k
		y0, y1 = lpos[a], rpos[b]
		lpos[a] -= w
		rpos[b] -= w
		verts = [(0.1, y0), (0.5, y0), (0.5, y1), (0.9, y1), (0.9, y1 - w), (0.5, y1 - w), (0.5, y0 - w), (0.1, y0 - w),
		         (0.1, y0)]
		codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4,
		         Path.CLOSEPOLY]
		ax.add_patch(PathPatch(Path(verts, codes), facecolor=colour(a), alpha=0.45, edgecolor='none'))
	for nodes, x, align in ((ly, 0.08, 'right'), (ry, 0.92, 'left')):
		for n, (lo, hi) in nodes.items():
			ax.add_patch(Rectangle((0.08 if x < 0.5 else 0.9, lo), 0.02, hi - lo, facecolor=colour(n), edgecolor='#444',
			                       linewidth=0.4))
			ha_ = sum(f[2] for f in flows if f[0 if x < 0.5 else 1] == n)
			ax.text(x - 0.005 if x < 0.5 else x + 0.005, (lo + hi) / 2, f"{n} ({_figures(f'{ha_:,.0f}')} ha)", ha=align, va='center',
			        fontsize=8)
	ax.text(0.09, 1.03, names[0], ha='center', fontsize=10, fontweight='bold')
	ax.text(0.91, 1.03, names[1], ha='center', fontsize=10, fontweight='bold')
	ax.set_xlim(-0.35, 1.35)
	ax.set_ylim(-0.02, 1.08)
	ax.axis('off')
	if note:  # under the title, over the years
		ax.text(0.5, 1.0, textwrap.fill(note, 130), transform=ax.transAxes, ha='center', va='bottom', fontsize=8, color='#555555')
	if title:
		ax.set_title(textwrap.fill(title, 100), fontsize=10, pad=6 + (12 * len(textwrap.wrap(note, 130)) if note else 0))
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def zones_png(rows, stats, path=None, title=None, ylabel=None, xlabel=None, dpi=120, source=None):
	"""PNG (bytes) of the statistics of each zone (ROWS of region_stats with zones: zone_label and STATS): the median
	(or else the mean, or the first statistic) of each zone with the band of its percentiles 25 and 75 (or else 5 and
	95) when they are there, named in the legend, a line per region."""
	from matplotlib.figure import Figure

	mid = next((s for s in ('p50', 'median', 'mean') if s in stats), stats[0])
	lo, hi = ('p25', 'p75') if {'p25', 'p75'} <= set(stats) else ('p5', 'p95') if {'p5', 'p95'} <= set(stats) else \
		(None, None)
	fig = Figure(figsize=(9, 4.5), dpi=dpi)
	ax = fig.add_subplot()
	regions = list(dict.fromkeys(r['region'] for r in rows))
	labels = list(dict.fromkeys(r['zone_label'] for r in rows))
	for g in regions:
		rs = [r for r in rows if r['region'] == g]
		x = [labels.index(r['zone_label']) for r in rs]
		y = [r.get(mid) if r.get(mid) is not None else float('nan') for r in rs]
		line = ax.plot(x, y, marker='o', linewidth=1.4, label=f'{g}: {mid}' if len(regions) > 1 else mid)[0]
		if lo:
			ax.fill_between(x, [r.get(lo) if r.get(lo) is not None else float('nan') for r in rs],
			                [r.get(hi) if r.get(hi) is not None else float('nan') for r in rs],
			                color=line.get_color(), alpha=0.18, label=f'{lo} to {hi}' if g == regions[0] else None)
	ax.set_xticks(range(len(labels)))
	ax.set_xticklabels([textwrap.shorten(str(l), 22) for l in labels], rotation=20, ha='right', fontsize=8)
	if xlabel:
		ax.set_xlabel(xlabel)
	if ylabel:
		ax.set_ylabel(ylabel)
	ax.grid(alpha=0.3)
	ax.legend(fontsize=8, frameon=False)
	if title:
		ax.set_title(textwrap.fill(title, 100), fontsize=10)
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def flat_at_sea_level(rows):
	"""Whether no segment of ROWS (of transect) has an elevation other than 0: a line over the sea (0, or no data far
	from the coast), whose elevation says nothing."""
	return bool(rows) and not any(r.get('elevation') for r in rows)


def transect_png(rows, path=None, title=None, ylabel=None, dpi=120, source=None):
	"""PNG (bytes) of a profile along a line (ROWS of transect: distance_m, value, elevation): the variable against the
	distance, and the elevation in grey on a second axis (not over the sea: see flat_at_sea_level)."""
	from matplotlib.figure import Figure

	fig = Figure(figsize=(9, 4.2), dpi=dpi)
	ax = fig.add_subplot()
	x = [r['distance_m'] / 1000 for r in rows]
	if any(r.get('elevation') is not None for r in rows) and not flat_at_sea_level(rows):
		ax2 = ax.twinx()
		z = [r['elevation'] if r.get('elevation') is not None else float('nan') for r in rows]
		ax2.fill_between(x, z, min((v for v in z if v == v), default=0), color='#bdbdbd', alpha=0.5, linewidth=0)
		ax2.set_ylabel('Elevation (m)', color='#777')
		ax2.tick_params(colors='#777', labelsize=8)
		ax.set_zorder(ax2.get_zorder() + 1)
		ax.patch.set_visible(False)
	ax.plot(x, [r['value'] if r.get('value') is not None else float('nan') for r in rows], color='#1f77b4',
	        linewidth=1.5, marker='.', markersize=3)
	ax.set_xlabel('Distance along the line (km)')
	if ylabel:
		ax.set_ylabel(ylabel)
	ax.grid(alpha=0.3)
	if title:
		ax.set_title(textwrap.fill(title, 100), fontsize=10)
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


MONTH_STARTS = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]  # day of the year of the first of each month


MONTH_LABELS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
PROFILE_COLOURS = ('#1f77b4', '#d62728')  # the line of the left axis and that of the right axis of doy_profile_png


def _days_axis(ax):
	"""The x axis of a chart by day of the year: 1 to 366, with the first day of each month."""
	ax.set_xlim(1, 366)
	ax.set_xticks(MONTH_STARTS)
	ax.set_xticklabels(MONTH_LABELS, fontsize=8)


def doy_png(rows, path=None, title=None, ylabel=None, width=10, height=4.8, dpi=150, ylim=None, source=None):
	"""PNG (bytes) of a time series (ROWS with year and doy: see timeseries.with_doy) with a line per year over the days
	of the year, from the oldest year (light) to the newest (dark, thicker), as the day-of-year charts of geemap; a panel
	per region (the first 4). Hollow, the values of a part of the region (timeseries.hollow). YLIM: (min, max)
	of the y axis (default: from the data)."""
	from matplotlib import colormaps
	from matplotlib.figure import Figure

	regions = list(dict.fromkeys(r['region'] for r in rows))[:4]
	years = sorted({r['year'] for r in rows})
	cmap = colormaps['viridis_r']
	low = {label for label, which in ((HOLLOW_LABEL, timeseries.hollow), (PARTIAL_LABEL, timeseries.partial))
	       if any(which(r) for r in rows if r['region'] in regions)}
	fig = Figure(figsize=(width, height * (1 if len(regions) == 1 else 0.6 * len(regions))), dpi=dpi)
	for i, g in enumerate(regions):
		ax = fig.add_subplot(len(regions), 1, i + 1)
		for k, y in enumerate(years):
			pts = sorted((r['doy'], r.get('value')) for r in rows if r['region'] == g and r['year'] == y)
			newest = k == len(years) - 1
			colour = cmap(0.15 + 0.85 * k / max(len(years) - 1, 1))
			ax.plot([p[0] for p in pts], [p[1] if p[1] is not None else float('nan') for p in pts], marker='o',
			        markersize=2.5 if newest else 1.5, linewidth=2.2 if newest else 1.0,
			        color=colour, label=str(y), zorder=3 if newest else 2)
			_hollow(ax, [r for r in rows if r['region'] == g and r['year'] == y], lambda r: r['doy'], colour, 4)
		_days_axis(ax)
		if ylim:
			ax.set_ylim(*ylim)
		ax.grid(alpha=0.3)
		if ylabel:
			ax.set_ylabel(ylabel, fontsize=8)
		if len(regions) > 1:
			ax.set_title(str(g), fontsize=9, loc='left')
		if i == 0:
			handles = ax.get_legend_handles_labels()[0] + _hollow_keys(low)
			ax.legend(handles=handles, fontsize=7, frameon=False, ncol=min(len(years), 8), loc='best')
	if title:
		fig.suptitle(textwrap.fill(title, 110), fontsize=10)
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def doy_profile_png(profile, path=None, title=None, ylabel=None, other_ylabel=None, ylim=None, other_ylim=None,
                    width=10, height=4.8, dpi=150, source=None):
	"""PNG (bytes) of the seasonal profile of one or two variables (PROFILE: rows of timeseries.doy_profile) over the
	days of the year: the first variable on the left axis (blue, YLABEL, YLIM) and the other, if there is one, on a right
	axis (red, OTHER_YLABEL, OTHER_YLIM), each axis title in the colour of its line, both named in the legend, with a
	line at 0 where an axis has it; a panel per region (the first 4). YLIM, OTHER_YLIM: (min, max) of each axis
	(default: from the data)."""
	from matplotlib.figure import Figure

	regions = list(dict.fromkeys(r['region'] for r in profile))[:4]
	names = list(dict.fromkeys(r['variable'] for r in profile))[:2]
	fig = Figure(figsize=(width, height * (1 if len(regions) <= 1 else 0.6 * len(regions))), dpi=dpi)
	for i, g in enumerate(regions):
		ax = fig.add_subplot(max(len(regions), 1), 1, i + 1)
		axes = [ax, ax.twinx()] if len(names) > 1 else [ax]
		lines = []
		for k, (name, a) in enumerate(zip(names, axes)):
			# by day only: the values of two steps of the same day (one may be None) are not compared
			pts = sorted(((r['doy'], r.get('value')) for r in profile if r['region'] == g and r['variable'] == name),
			             key=lambda p: p[0])
			lines += a.plot([p[0] for p in pts], [p[1] if p[1] is not None else float('nan') for p in pts],
			                marker='o', markersize=3, linewidth=1.6, color=PROFILE_COLOURS[k], label=str(name))
			lim, label = ((ylim, ylabel), (other_ylim, other_ylabel))[k]
			if lim:
				a.set_ylim(*lim)
			if label:
				a.set_ylabel(label, fontsize=8)
			if len(names) > 1:  # each axis in the colour of its line
				a.yaxis.label.set_color(PROFILE_COLOURS[k])
				a.tick_params(axis='y', colors=PROFILE_COLOURS[k], labelsize=8)
			low, high = a.get_ylim()
			if low < 0 < high and (k == 0 or tuple(a.get_ylim()) != tuple(ax.get_ylim())):
				a.axhline(0, color='#888888' if k == 0 else PROFILE_COLOURS[k], linewidth=0.8,
				          linestyle='-' if k == 0 else ':', alpha=0.7, zorder=1)
		_days_axis(ax)
		ax.grid(alpha=0.3)
		if len(regions) > 1:
			ax.set_title(str(g), fontsize=9, loc='left')
		if i == 0:
			ax.legend(lines, [ln.get_label() for ln in lines], fontsize=8, frameon=False, ncol=len(lines),
			          loc='lower right', bbox_to_anchor=(1, 1))  # above the axes: it covers no point of either
	if title:
		fig.suptitle(textwrap.fill(title, 110), fontsize=10)
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


FILLED_LABEL = 'no data: filled by interpolation'  # the thin dashed lines of the charts of the recovery


def _plot_measured(ax, s, values, event, dot=2.5, **style):
	"""Draw in AX the VALUES of the series S (the '_series' of recovery.of_series: dates and observed) with the STYLE of
	the line: the steps with data as they are, a point of DOT where one has none at its sides, and the steps filled by
	interpolation as a thin dashed line without points, none across the EVENT (nobody measured what happened between the last
	value before it and the first one after it). The step that holds the event counts as after it, whatever its date (S
	'after', recovery.first_after): the summer of a fire of August is on 1 July and is burnt already. If that date is
	before the event, the whole line breaks there too: it would fall before the event. Returns whether it drew any dashed line."""
	import numpy as np

	dates, v = list(s['dates']), np.asarray(values, dtype=float)
	seen = np.ones(len(v), dtype=bool) if s.get('observed') is None else np.asarray(s['observed'], dtype=bool)
	k = s.get('after')  # the first step that is not whole before the event
	cut = k is not None and 0 < k < len(v) and bool(seen[k - 1] and seen[k]) and dates[k] < event
	x, y = list(dates), np.where(seen, v, np.nan)
	if cut:
		x.insert(k, dates[k])
		y = np.insert(y, k, np.nan)
	line = ax.plot(x, y, **style)[0]
	at = np.flatnonzero(seen)
	tied = {i for i in at[1:] if seen[i - 1] and not (cut and i == k)}  # those with a line from the one before
	lone = [i for i in at if i not in tied and i + 1 not in tied]
	if lone and not style.get('marker'):
		ax.plot([dates[i] for i in lone], v[lone], ls='none', marker='o', ms=dot, color=line.get_color(), alpha=style.get('alpha'))
	filled = False
	for i, j in zip(at[:-1], at[1:]):
		if j > i + 1 and not dates[i] <= event <= dates[j] and not (k is not None and i < k <= j):
			ax.plot(dates[i:j + 1], v[i:j + 1], color=line.get_color(), lw=0.7, ls=(0, (4, 3)), alpha=0.7, zorder=1)
			filled = True
	return filled


def _filled_key():
	"""The handle of the legend of the steps filled by interpolation (_plot_measured)."""
	from matplotlib.lines import Line2D
	return Line2D([], [], color='#777777', lw=0.7, ls=(0, (4, 3)), label=FILLED_LABEL)


def recovery_png(affected, difference, event, path=None, title=None, ylabel=None, names=('affected', 'control'),
                 control=None, dpi=150, source=None, annual=False, season=None):
	"""PNG (bytes) of the recovery metrics (monitoreo.recovery): above, the series of the affected area (and of the
	control, thin), its deseasonalized series and its STL trend, the reference interval (median ± MAD) and the times
	tINF, tREF and tEQ; below, the same for the difference affected - control, if there is one, and the legend under
	both. ANNUAL (the step annual, without seasonality nor STL): a single line, the value of each year. AFFECTED, CONTROL
	and DIFFERENCE are the metrics of recovery.of_series (with their '_series'); EVENT a date. SEASON: that of an annual
	series that crosses the new year (composite.season_of), whose steps are named '2022-23'. The steps without data, filled
	by interpolation, are a thin dashed line without points, never across the event (_plot_measured). Written to PATH if
	given."""
	from matplotlib.figure import Figure

	names = [_short(name, 45) for name in names]  # of the legend: the title and the table have them whole
	panels = 2 if difference else 1
	fig = Figure(figsize=(10, 7 if panels == 2 else 5), dpi=dpi)
	axes = fig.subplots(panels, 1, sharex=True, squeeze=False, gridspec_kw={'height_ratios': [3, 2][:panels]})[:, 0]
	of = ' (of the median of 3 years)' if annual else ''  # what they are read on (recovery.metrics), not the line drawn
	marks = (('tINF', '#e69f00', f'tINF{of}'), ('tREF', '#009e73', f'tREF{of}'), ('tEQ', '#56b4e9', 'tEQ'))

	filled = []

	def draw(ax, m, colour, label, raw=True):
		s = m.get('_series') or {}
		if annual:
			if s.get('values') is not None:
				filled.append(_plot_measured(ax, s, s['values'], event, color=colour, lw=1.8, marker='o', ms=4, label=label))
		else:
			if raw and s.get('values') is not None:
				filled.append(_plot_measured(ax, s, s['values'], event, color=colour, lw=0.6, alpha=0.5, label=f'{label} (series)'))
			if s.get('deseasonalized') is not None and s.get('trend') is not None:
				filled.append(_plot_measured(ax, s, s['deseasonalized'], event, color=colour, lw=1,
				                             label=f'{label}, without seasonality'))
				filled.append(_plot_measured(ax, s, s['trend'], event, color='black' if not raw else '#7f1d1d', lw=2,
				                             label=f'{label}, trend (STL)'))
		if m.get('reference'):
			lo, hi = m['reference']['interval']
			if hi > lo:
				ax.axhspan(lo, hi, color='#999999', alpha=0.25, label='reference (median ± MAD)')
			else:  # a year alone, or all with the same value: an interval without width would not be seen
				ax.axhline(lo, color='#999999', lw=1, label='reference (median; its MAD is 0)')
		for key, c, text in marks:
			if m.get(key):
				ax.axvline(dt.date.fromisoformat(m[key]), color=c, ls='--', lw=1.2, label=text)
		ax.axvline(event, color='black', lw=1.5, label='event')

	draw(axes[0], affected, '#c0504d', names[0])
	if control and (control.get('_series') or {}).get('values') is not None:
		filled.append(_plot_measured(
			axes[0], control['_series'], control['_series']['values'], event, color='#4f81bd', lw=1.2 if annual else 0.6,
			alpha=0.9 if annual else 0.6, marker='o' if annual else None, ms=3, label=names[1] if annual else f'{names[1]} (series)'))
	if ylabel:
		axes[0].set_ylabel(ylabel)
	if title:
		axes[0].set_title(textwrap.fill(title, 90), fontsize=11)
	if difference:
		draw(axes[1], difference, '#555555', f'{names[0]} − {names[1]}', raw=False)
		axes[1].axhline(0, color='#bbbbbb', lw=0.8)
		axes[1].set_ylabel('difference')
	if annual or season:
		_step_labels(axes[-1], sorted((affected.get('_series') or {}).get('dates') or []), season=season, step='annual')
	for ax in axes:
		ax.grid(alpha=0.3)
	keys = {}  # one legend for both charts: the lines of the first, those only in the second, then the marks of both
	for ax in axes:
		for handle, label in zip(*ax.get_legend_handles_labels()):
			keys.setdefault(label, handle)
	if any(filled):
		keys[FILLED_LABEL] = _filled_key()
	last = ['reference (median ± MAD)', 'reference (median; its MAD is 0)', 'event'] + [text for _, _, text in marks]
	order = [k for k in keys if k not in last] + [k for k in last if k in keys]
	_legend_below(fig, [keys[k] for k in order], source)
	return _png(fig, path)


def anomalies_png(rows, threshold, path=None, title=None, dpi=150, source=None, max_regions=4,
                  colours=('8c510a', '01665e'), season=None, step=None):
	"""PNG (bytes) of the standardized anomalies ROWS ([{region, date, z}], monitoreo.anomalies): the z of each step as
	bars of COLOURS ('rrggbb': those below 0 and those above, see trends.signs), a panel per region (at most
	MAX_REGIONS), with the lines of ± THRESHOLD; hollow, those of the steps with data on a part of the region (timeseries.hollow).
	With the STEP 'annual', the label of each year is under its bar; with the SEASON of an annual series that crosses the
	new year (composite.season_of), each step has its name, '2022-23'. Written to PATH if given."""
	from matplotlib.figure import Figure

	names = list(dict.fromkeys(r['region'] for r in rows))[:max_regions]
	fig = Figure(figsize=(10, 2.6 * len(names) + 0.8), dpi=dpi)
	axes = fig.subplots(len(names), 1, sharex=True, squeeze=False)[:, 0]
	low = False  # whether there are hollow bars
	for ax, name in zip(axes, names):
		mine = [r for r in rows if r['region'] == name and r['z'] is not None]
		dates = [dt.date.fromisoformat(r['date']) for r in mine]
		zs = [r['z'] for r in mine]
		width = bar_width(dates) if dates else 1
		ink = [f'#{colours[0 if z < 0 else 1]}' for z in zs]
		thin = [timeseries.hollow(r) for r in mine]
		ax.bar(dates, zs, width=width, color=['white' if h else c for c, h in zip(ink, thin)], edgecolor=ink,
		       linewidth=[0.9 if h else 0 for h in thin])
		low |= any(thin)
		for y in (threshold, -threshold):
			ax.axhline(y, color='#999999', ls='--', lw=0.8)
		ax.axhline(0, color='#333333', lw=0.8)
		ax.set_ylabel('z')
		ax.set_title(str(name), fontsize=9, loc='left')
		ax.grid(alpha=0.3)
	if season or step == 'annual':
		_step_labels(axes[-1], sorted({dt.date.fromisoformat(r['date']) for r in rows}), season=season, step=step)
	if low:
		from matplotlib.patches import Patch
		axes[0].legend(handles=[Patch(facecolor='white', edgecolor='#555555', label=HOLLOW_LABEL)], fontsize=7,
		               frameon=False)
	if title:
		fig.suptitle(textwrap.fill(title, 110), fontsize=10)
	fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)


def recovery_pairs_png(pairs, event, path=None, title=None, ylabel=None, dpi=150, source=None, season=None,
                       step=None):
	"""PNG (bytes) of the recovery of several pairs (recovery_metrics with pairs): the deseasonalized difference
	affected - control of each pair (PAIRS: [(label, metrics of the difference, with its '_series')]), a line each, and
	the date of the EVENT. SEASON: as recovery_png; STEP: 'annual', a label under each
	year. The steps without data as in recovery_png. Written to PATH if given."""
	from matplotlib.figure import Figure

	fig = Figure(figsize=(10, 4.8), dpi=dpi)
	ax = fig.subplots()
	filled = False
	for label, m in pairs:
		s = (m or {}).get('_series') or {}
		values = s.get('deseasonalized') if s.get('deseasonalized') is not None else s.get('values')
		if s.get('dates') and values is not None:
			filled |= _plot_measured(ax, s, values, event, lw=1.1, label=_short(label, 90))
	ax.axhline(0, color='#bbbbbb', lw=0.8)
	ax.axvline(event, color='black', lw=1.5)
	if season or step == 'annual':
		_step_labels(ax, sorted({d for _, m in pairs for d in ((m or {}).get('_series') or {}).get('dates') or []}), season=season,
		             step=step)
	ax.set_ylabel(f'difference, {ylabel}' if ylabel else 'difference')
	if title:
		ax.set_title(textwrap.fill(title, 90), fontsize=11)
	ax.grid(alpha=0.3)
	handles = ax.get_legend_handles_labels()[0]
	if handles and len(pairs) > 12:
		handles = []  # too many names
	handles += [_filled_key()] if filled else []
	if handles:
		_legend_below(fig, handles, source)
	else:
		fig.tight_layout(rect=(0, _with_source(fig, source), 1, 1))
	return _png(fig, path)
