"""The tide in the series of Sentinel-2 and Landsat, and the yearly values without it (tide 'm2' of time_series and trend_table).

These satellites pass over a place at about the same solar hour. The main solar tide (S2, of 12 h) is then at the same phase
in every image, and the main lunar one (M2, of 12.42 h) moves a little in each: in the images it goes round in 14.77 days, the
cycle of the spring and neap tides (Eleveld et al. 2014). The value of a marsh or a tidal flat in each image depends on how much
of it is under the water, so the mean of a year depends on the tides that its few clear images happened to catch.

The correction (years) takes the mean of the region in each image, and fits to the images of all the years together

    value = mean of its year + season + a cos(2 pi t / 14.77) + b sin(2 pi t / 14.77)

and takes a cos + b sin out of each image before the mean of the year: the values are those of images spread evenly over the
cycle. It needs no tide data. The season is a parabola of the day of the season or, in seasons of more than half a year, two
harmonics of the year; it is fitted so that it does not pass for tide, and it stays in the values.

It is not always right to apply it, so it is tested in each region (fit): the R2 of the tide in images left out of the fit
(r2_out, each image predicted from the others), which a fit of noise does not raise, and whether the images of each year are
spread over the cycle enough to tell the tide from the year (spread). Without them the values are left as they were, and it is said.

Checked on 2027-01-01 with Sentinel-2 (July to September, 2017 to 2026): in seven tidal wetlands between Cadiz and Mont-Saint-Michel
r2_out of the WAVI was 0.44 to 0.92; in eight places without tide, of the same dates or in wetlands inland and of the
Mediterranean, 0.02 at most. Between two halves of the images of each year, the yearly values differed 20 to 70 % less with the correction.

References:
    Eleveld, M. A., van der Wal, D., & van Kessel, T. (2014). Estuarine suspended particulate matter concentrations from
    sun-synchronous satellite remote sensing: Tidal and meteorological effects and biases. Remote Sensing of Environment,
    143, 204-215. https://doi.org/10.1016/j.rse.2013.12.019

    Bishop-Taylor, R., Sagar, S., Lymburner, L., & Beaman, R. J. (2019). Between the tides: Modelling the elevation of Australia's
    exposed intertidal zone at continental scale. Estuarine, Coastal and Shelf Science, 223, 115-128.
    https://doi.org/10.1016/j.ecss.2019.03.006
"""

import datetime as dt
import math
import re

M2_HOURS = 12.4206012  # the period of the main lunar tide
PERIOD = 1 / abs(24 / M2_HOURS - 2)  # days: that of M2 in images of the same hour, 14.765
ORIGIN = dt.date(2000, 1, 1)
TIDES = ('m2',)
SENSORS = ('Sentinel-2', 'Landsat')  # of a fixed hour (MODIS, with wide swaths and composites, is not; for Landsat, see check_hours)
# Conventions of ours, from the check above
COVERAGE = 0.8  # the images that see less than this fraction of what the best one sees are left out: another place, not another tide
MIN_IMAGES = 3  # a year: with 2, the correction added 8 to 16 % of error where there is no tide
MIN_TOTAL = 30  # images in all the years
# r2_out, by the days between the images: where there is no cycle, the images shuffled pass 0.1 in 0 to 4 % of the series (the tidal
# wetlands of the check, 0.44 or more). A single Landsat passes every 16 days and sees the 14.77 days as a slow wave of 191, which a
# summer that changes slowly can imitate: in simulated series without tide, 10 to 22 % passed 0.1 (3 to 9 % with independent noise), and up to 5 % pass 0.3
MIN_R2 = {'Sentinel-2': 0.1, 'Landsat': 0.3}
MIN_SPREAD = 0.3  # 1: the images of each year spread evenly over the cycle; 0: all at one point of it
COLUMNS = ('value_images', 'tide_applied', 'tide_r2_out', 'tide_amplitude')  # of the CSV of a series, after its own
HALF_YEAR = 184  # days: in longer seasons, harmonics of the year


def check(tide):
	"""TIDE in lower case ('m2'), None when it is not asked, or ValueError."""
	if tide is None or tide is False or str(tide).strip().lower() in ('', 'none', 'no', 'off', 'false'):
		return None
	if str(tide).strip().lower() in TIDES + ('true',):
		return TIDES[0]
	raise ValueError(f'unknown tide {tide!r}: use m2, the cycle of 14.77 days of the main lunar tide in images of the same hour')


def check_call(tide, sensor, step, metric, **others):
	"""check(TIDE) and, if it is asked, that the rest of the call allows it: a variable of SENSOR (SENSORS), the annual STEP, the METRIC
	mean and none of OTHERS ({name of an option: its value}); ValueError if not (without Earth Engine)."""
	tide = check(tide)
	if not tide:
		return None
	if sensor not in SENSORS:
		raise ValueError(f"tide: only for the variables of {' and '.join(SENSORS)} of the catalog, which pass at the same hour")
	if step != 'annual':
		raise ValueError(f'tide gives a value per year, from all its images: use the step annual, not {step}')
	if str(metric).strip().lower() != 'mean':
		raise ValueError(f'tide gives the mean of the images of each year: use the metric mean, not {metric}')
	given = [k for k, v in others.items() if v is not None and v is not False]
	if given:
		raise ValueError(f"tide cannot be combined with {', '.join(given)}")
	return tide


def check_hours(hours, limit):
	"""ValueError if Landsat passed at different hours in the years of HOURS (coverage.landsat_hours: {year: minutes}), by LIMIT minutes
	or more: an hour moves the phase of M2 by 29 degrees, and the solar tide (S2), which is constant at a fixed hour, by 30, so the
	years drift with it. In simulated series without trend, 4 % of false trends at a fixed hour, 7 % with a drift of 15 minutes in 25
	years and 12 % with one of 30."""
	moved = round(max(hours.values()) - min(hours.values())) if hours else 0
	if moved >= limit:
		raise ValueError(f'tide: Landsat passed at hours up to {moved} minutes apart in the years of the period, so its images do not '
		                 'see the same cycle of the tide: use the years from 2013 (or from 2005, until 2019)')


def _solve(a, b):
	"""The solution x of A x = B (a square system), or None if A is singular."""
	n = len(b)
	m = [list(row) + [v] for row, v in zip(a, b)]
	size = max((abs(v) for row in a for v in row), default=0)
	for i in range(n):
		p = max(range(i, n), key=lambda k: abs(m[k][i]))
		if abs(m[p][i]) <= 1e-10 * size:
			return None
		m[i], m[p] = m[p], m[i]
		for k in range(n):
			if k != i:
				f = m[k][i] / m[i][i]
				m[k] = [u - f * v for u, v in zip(m[k], m[i])]
	return [m[i][n] / m[i][i] for i in range(n)]


def _dot(u, v):
	return sum(x * y for x, y in zip(u, v))


def _ols(cols, y, ones):
	"""Least squares of Y on COLS (both without the mean of their group): (coefficients, residuals of each image predicted from the
	others, residuals); ONES: 1 / the images of the group of each one, its part of the leverage. None if it cannot be solved."""
	gram = [[_dot(u, v) for v in cols] for u in cols]
	b = _solve(gram, [_dot(u, y) for u in cols])
	if b is None:
		return None
	res = [v - sum(k * c[i] for k, c in zip(b, cols)) for i, v in enumerate(y)]
	out = []
	for i, e in enumerate(res):
		x = [c[i] for c in cols]
		lev = ones[i] + _dot(x, _solve(gram, x))
		if lev >= 1 - 1e-9:
			return None
		out.append(e / (1 - lev))
	return b, out, res


def fit(images, long=False, least=MIN_R2['Sentinel-2']):
	"""The tide in IMAGES [(date, year, value)] of a region: {n, years, r2 (the fraction of the variance within the years and
	without the season that the cycle explains), r2_out (the same in images left out of the fit), amplitude (half the range of the
	cycle, in the unit of the values), spread, cos, sin (the coefficients), applied, reason}. LONG: a season of more than HALF_YEAR.
	Only the years with MIN_IMAGES or more count. LEAST: the r2_out that it needs (MIN_R2). REASON, when it is not applied: few, spread or no_cycle."""
	groups = {}
	for d, y, v in images:
		groups.setdefault(y, []).append((d, v))
	kept = [(d, y, v) for d, y, v in images if len(groups[y]) >= MIN_IMAGES]
	years = sorted({y for _, y, _ in kept})
	info = {'n': len(kept), 'years': len(years), 'r2': None, 'r2_out': None, 'amplitude': None, 'spread': None, 'applied': False}
	if len(kept) < MIN_TOTAL or len(years) < 2:
		return dict(info, reason='few')
	days = [(d - ORIGIN).days for d, _, _ in kept]
	if long:
		season = [[f(2 * math.pi * k * t / 365.25) for t in days] for k in (1, 2) for f in (math.cos, math.sin)]
	else:
		first = {y: min((d - dt.date(y, 1, 1)).days for d, k, _ in kept if k == y) for y in years}
		of_year = [(d - dt.date(y, 1, 1)).days for d, y, _ in kept]
		mid = (min(first.values()) + max(of_year)) / 2
		season = [[((u - mid) / 45) ** k for u in of_year] for k in (1, 2)]
	tide = [[f(2 * math.pi * t / PERIOD) for t in days] for f in (math.cos, math.sin)]
	n = {y: len(groups[y]) for y in years}

	def within(c):  # without the mean of its year
		mean = {y: 0.0 for y in years}
		for (_, y, _), v in zip(kept, c):
			mean[y] += v / n[y]
		return [v - mean[y] for (_, y, _), v in zip(kept, c)]
	season, tide, values = [within(c) for c in season], [within(c) for c in tide], within([v for _, _, v in kept])
	ones = [1 / n[y] for _, y, _ in kept]
	base, whole = _ols(season, values, ones), _ols(season + tide, values, ones)
	if base is None or whole is None:
		return dict(info, reason='spread')
	# what is left of the cosine and the sine without the years and the season: the smallest variance of any phase, against that of a whole cycle
	c, s = (_ols(season, t, ones)[2] for t in tide)
	cc, ss, cs = _dot(c, c), _dot(s, s), _dot(c, s)
	spread = ((cc + ss) / 2 - math.sqrt(((cc - ss) / 2) ** 2 + cs ** 2)) / (len(kept) / 2)
	e0, e1 = _dot(base[2], base[2]), _dot(whole[2], whole[2])
	o0, o1 = _dot(base[1], base[1]), _dot(whole[1], whole[1])
	if not e0:
		return dict(info, reason='no_cycle')
	b = whole[0][-2:]
	info.update(r2=1 - e1 / e0, r2_out=1 - o1 / o0, amplitude=math.hypot(*b), spread=spread, cos=b[0], sin=b[1])
	reason = 'spread' if spread < MIN_SPREAD else 'no_cycle' if info['r2_out'] < least else None
	return dict(info, applied=reason is None, **({'reason': reason} if reason else {}))


def at(info, day):
	"""The tide of INFO (fit) in the image of DAY."""
	t = 2 * math.pi * (day - ORIGIN).days / PERIOD
	return info['cos'] * math.cos(t) + info['sin'] * math.sin(t)


def years(rows, windows, least=MIN_R2['Sentinel-2'], names=()):
	"""The yearly values of the daily ROWS of timeseries.series (with coverage) in WINDOWS ([(year, first day, day after the last)]
	of composite.windows), without the tide where it is applied (fit): (rows [{region, year, date (the first day of the window),
	value, value_images (the mean of the same images with their tide), seen ([first, last day] of its images), n_pixels (their mean), n_images (those used), coverage (their
	mean)}], [{region, **fit}]). A year with fewer than MIN_IMAGES has no value. LEAST: see fit; NAMES: the regions, when no image
	sees some of them."""
	long = max((b - a).days for _, a, b in windows) > HALF_YEAR
	regions, out, found = {n: [] for n in names}, [], []
	for r in rows:
		regions.setdefault(r['region'], []).append(r)
	for name, mine in regions.items():
		best = max((r.get('coverage') or 0 for r in mine), default=0)
		used = []
		for r in mine:
			day = dt.date.fromisoformat(str(r['date'])[:10])
			year = next((y for y, a, b in windows if a <= day < b), None)
			if year is not None and r.get('value') is not None and (r.get('coverage') or 0) >= COVERAGE * best:
				used.append((day, year, r))
		info = fit([(d, y, r['value']) for d, y, r in used], long, least)
		found.append({'region': name, **info})
		for y, a, _ in windows:
			of = [(d, r) for d, k, r in used if k == y]
			mean = lambda xs: sum(xs) / len(xs)
			row = {'region': name, 'year': y, 'date': a.isoformat(), 'value': None, 'value_images': None, 'n_pixels': 0,
			       'n_images': len(of), 'coverage': 0}
			if of:
				row['seen'] = [min(d for d, _ in of).isoformat(), max(d for d, _ in of).isoformat()]
				row.update(n_pixels=round(mean([r.get('n_pixels') or 0 for _, r in of])), coverage=mean([r['coverage'] for _, r in of]))
			if len(of) >= MIN_IMAGES:
				row['value_images'] = mean([r['value'] for _, r in of])
				row['value'] = mean([r['value'] - at(info, d) for d, r in of]) if info['applied'] else row['value_images']
			out.append(row)
	return out, found


def text(info, lang='en'):
	"""What was done with the tide in the region of INFO (years), in a sentence in LANG (en or es)."""
	name, es = info['region'], lang == 'es'
	pct = lambda v: max(0, round(100 * v))
	if info['applied']:
		r2, out, size = pct(info['r2']), pct(info['r2_out']), f"{info['amplitude']:.2g}"
		if es:
			return (f'{name}: se ha quitado la marea de los valores anuales. Su ciclo de 14,8 días explica el {r2} % de la varianza de las '
			        f"{info['n']} imágenes dentro de los años ({out} % en imágenes que no se usaron en el ajuste), con una amplitud de {size.replace('.', ',')}.")
		return (f'{name}: the tide was taken out of the yearly values. Its cycle of 14.8 days explains {r2} % of the '
		        f"variance of the {info['n']} images within the years ({out} % in images left out of the fit), with an amplitude of {size}.")
	out = None if info.get('r2_out') is None else pct(info['r2_out'])
	if es:
		why = {'few': f"solo hay {info['n']} imágenes en los años con {MIN_IMAGES} o más, y hacen falta {MIN_TOTAL}",
		       'spread': 'las imágenes de cada año caen en la misma parte de su ciclo, así que no se puede separar de los cambios entre años',
		       'no_cycle': 'las imágenes no muestran su ciclo de 14,8 días'
		                   + (f' ({out} % de la varianza en imágenes que no se usaron en el ajuste)' if out is not None else '')}
		return f"{name}: no se ha quitado la marea de los valores anuales: {why[info['reason']]}. Son las medias de las imágenes de cada año."
	why = {'few': f"only {info['n']} images in the years with {MIN_IMAGES} or more, and {MIN_TOTAL} are needed",
	       'spread': 'the images of each year fall in the same part of its cycle, so it cannot be told from the changes between years',
	       'no_cycle': 'the images do not show its cycle of 14.8 days'
	                   + (f' ({out} % of the variance in images left out of the fit)' if out is not None else '')}
	return f"{name}: the tide was not taken out of the yearly values: {why[info['reason']]}. They are the means of the images of each year."


def note(found, lang='en'):
	"""What was done with the tide in the regions of FOUND (years) where it was taken out, in words in LANG; None without any."""
	done = [text(i, lang) for i in found or [] if i['applied']]
	if not done:
		return None
	return ' '.join(done + ['Los valores son los de imágenes repartidas por igual en ese ciclo, si fue el mismo todos los años; una subida del mar '
	                        'o del suelo sigue en ellos.' if lang == 'es' else
	                        'The values are those of images spread evenly over that cycle, if it was the same in all the years; a rise of the '
	                        'sea or of the ground stays in them.'])


def warning(found, rows):
	"""The warning of the regions of FOUND whose tide was not taken out, and of the years of ROWS without a value for their few images
	(years); None without any."""
	parts = [text(i) for i in found if not i['applied']]
	short = {}
	for r in rows:
		if 0 < r['n_images'] < MIN_IMAGES:
			short.setdefault(r['region'], []).append(str(r['year']))
	if short:
		named = '; '.join((f'{k}: ' if len(found) > 1 else '') + ', '.join(v) for k, v in short.items())
		parts.append(f'Years without a value, with fewer than {MIN_IMAGES} images that see enough of the region: {named}.')
	return ' '.join(parts) or None


def warning_es(text):
	"""TEXT, a warning (warning), in Spanish."""
	for a, b in ((r': the tide was not taken out of the yearly values: ', ': no se ha quitado la marea de los valores anuales: '),
	             (r'only (\d+) images in the years with (\d+) or more, and (\d+) are needed', r'solo hay \1 imágenes en los años con \2 o más, y hacen falta \3'),
	             ('the images of each year fall in the same part of its cycle, so it cannot be told from the changes between years',
	              'las imágenes de cada año caen en la misma parte de su ciclo, así que no se puede separar de los cambios entre años'),
	             (r'the images do not show its cycle of 14\.8 days', 'las imágenes no muestran su ciclo de 14,8 días'),
	             (r'\((\d+) % of the variance in images left out of the fit\)', r'(\1 % de la varianza en imágenes que no se usaron en el ajuste)'),
	             (r'They are the means of the images of each year\.', 'Son las medias de las imágenes de cada año.'),
	             (r'Years without a value, with fewer than (\d+) images that see enough of the region: ',
	              r'Años sin valor, con menos de \1 imágenes que ven bastante de la región: ')):
		text = re.sub(a, b, text)
	return text


def title(found):
	"""The end of the title of a result with the tide taken out (FOUND, of years), or ''."""
	done = [i['region'] for i in found or [] if i['applied']]
	if not done:
		return ''
	return ' | without the tide (M2)' + ('' if len(done) == len(found) else ' in ' + ', '.join(done))


def columns(rows, found):
	"""ROWS of a series with the columns of its CSV that say what was done with the tide (COLUMNS)."""
	of = {i['region']: i for i in found}
	digits = lambda v, n: None if v is None else round(v, n)
	return [dict(r, tide_applied=int(of[r['region']]['applied']), tide_r2_out=digits(of[r['region']]['r2_out'], 3),
	             tide_amplitude=digits(of[r['region']]['amplitude'], 5)) for r in rows]
