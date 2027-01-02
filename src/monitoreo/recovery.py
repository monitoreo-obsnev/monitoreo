"""Severity and recovery after a disturbance from a time series: the metrics of the post-fire trajectories of Marcos
et al. (2023, Remote Sensing of Environment 286:113441, doi:10.1016/j.rse.2022.113441, sections 2.3 and 2.4), the
standardized anomalies of the steps after the event and the trends before and after it, of a series of an affected
area and, with a control area, of the control and of their difference (a BACI design), which separates the effect of
the disturbance from the variability of the climate of the region. Used by services.recovery_metrics.

The series (rows of time_series, a step monthly, 16-day or annual) is put on a regular grid, its gaps filled by linear
interpolation (their share is in the answer). Then:

- STL (Cleveland et al. 1990, robust; monitoreo.stl) with windows of the seasonal and the trend smoothers equal to the
  smallest odd number greater than the steps per year (13 monthly, 25 of 16 days), fitted apart on the steps before
  the event and on those from the step that holds it (split_stl): a loess across the event spreads its fall over the
  window of the trend, so that the trend of a single fit begins to fall months before the event (it moved tINF and
  DIT, and lowered the reference; until v0.3.146). A part shorter than two years takes the seasonal component of the
  other (the mean of each month, or 16 days) and, as its trend, the running median of a year of its deseasonalized
  values (a note says so). The deseasonalized series is the series minus its seasonal component. An annual series
  has no seasonality: its trend is a running median of 3 years.
- The reference: the median ± 1 MAD of the deseasonalized series in the REFERENCE_YEARS before the event, of the steps
  that end on the event or before it (the step that holds the event, a month with images before and after it, is in
  neither the reference nor the steps after the event, as the year of an annual series: annual_masks).
- S95, the near-maximum impact of Marcos et al. (2023, section 2.4 and figures 2 and 3a): the extreme of the
  deseasonalized series in the first year after the event (percentile 5 in a drop, the 95 % of the change; percentile
  95 in a rise) minus the reference median: negative in a drop. The direction of the change is that of the median of that year, or the one given
  (DIRECTIONS: a series whose first year is dominated by some extreme steps, as a winter with snow, can have a median
  on the wrong side; a note tells when the median of that year disagrees with the direction given). The impact is
  S95 in the unit of the variable (the same value), in % of the median and in MADs: negative in a drop, all three with
  the same sign (up to package 0.3.147, changed in 0.3.148, the impact in the unit was the median minus the extreme, positive in a drop).
- The minimum effect, the mildest one of that year: median - percentile 95 in a drop, percentile 5 - median in a rise:
  positive when at least 95 % of the first year moved in the direction of the change, whatever it is. As S95 is an
  extreme, it is far from 0 (about 3 MADs) also without any event: a minimum effect above 1 MAD tells a change from the
  noise. Up to package 0.3.165 it was the column severity and, in a drop, what was called S95.
- tINF, the first inflection of the trend after the event (its first local maximum of distance from the reference
  median, with a quarter of a year on each side); DIT = tINF - event.
- tREF, the first step from tINF when both the trend and the running median of a year of the deseasonalized series are
  in the reference interval; RRT = tREF - event (the recovery time).
- tEQ, the first of at least two consecutive medians of windows of a year (from tINF) whose relative change is below
  EQUILIBRIUM (5 %); RET = tEQ - event (the time to a new equilibrium). In the difference (affected - control), whose
  value is about 0, a relative change has no meaning: a change below 1 MAD of the reference instead.
- impact_mad, tREF, RRT and the share recovered need a reference that can tell a recovery: LEAST_REFERENCE years with
  data (not filled) and a MAD above 0. With a year alone the MAD is 0 and the interval has no width, so that no series
  is ever back in it. Without such a reference they are empty, and reference_reason says why (with the RET of the
  difference, which is read in MADs).
- The share of the initial loss recovered in the last year with data; none when the impact is within 1 MAD of the
  reference median (little_impact): there is no loss to recover, and dividing by about 0 gives any number (a control that
  hardly changed had 1030 % recovered).
- The standardized anomalies (z) of each step after the event against the steps of the same month (or 16 days) of
  every year before it; their extremes in the first year and the steps with |z| > 2.
- The Mann-Kendall test and the Sen slope of the yearly means before and after the year of the event, of the years with
  data (LEAST_STEPS of their steps at least), never of those filled by interpolation: a straight line between two years
  is a trend that nobody measured (until package 0.3.176). The mean of a year with some steps without data is that of
  the steps it has without their seasonal component, so that the months that are missing do not move it.
- The seasonal amplitude (maximum - minimum of the seasonal component of STL in each year), its median in the years
  with data before and after the event: a change of the phenology (e.g. from an evergreen to a deciduous canopy).

It ports herramientas/metricas_recuperacion.py of the EVEREST case studies (2026-11), which used pandas and statsmodels.
"""

import calendar
import datetime as dt
import math
import warnings

import numpy as np

from . import stl, trends

STEPS_PER_YEAR = {'monthly': 12, '16-day': 23, 'annual': 1}
REFERENCE_YEARS = 3
EQUILIBRIUM = 0.05
LEAST_REFERENCE = 3  # years of the reference with data: fewer cannot tell a recovery (reference_reason)
LEAST_STEPS = 0.25  # share of the steps of a year with a value (3 months, 6 periods of 16 days) of a year with data


DIRECTIONS = ('decrease', 'increase')  # the direction of the change, when it is known (None: that of the first year)


def check_direction(direction):
	"""DIRECTION checked, before Earth Engine: None (the direction of the median of the first year after the event),
	'decrease' or 'increase'."""
	if direction is None or direction == '':
		return None
	if direction not in DIRECTIONS:
		raise ValueError(f"direction: 'decrease' or 'increase' (the direction of the change caused by the disturbance), "
		                 f"or none to take that of the first year after the event, not {direction!r}")
	return direction


def check(step, event, start, end, reference_years=REFERENCE_YEARS, equilibrium=EQUILIBRIUM, season=None):
	"""(step, event date, reference years, equilibrium) checked, before Earth Engine: ValueError if the step is daily,
	the event is not a date inside the period, there are not REFERENCE_YEARS before it (in an annual series, as many whole
	calendar years or, with a SEASON, complete seasons: reference_start), or a SEASON goes with a monthly or 16-day step
	(the rest of each year would have no values, filled by interpolation)."""
	if step not in STEPS_PER_YEAR:
		raise ValueError(f'the recovery metrics need a series of step monthly (the best), 16-day or annual, not {step}')
	if season and step != 'annual':
		raise ValueError('a season with a monthly or 16-day step leaves the rest of each year without values, which the '
		                 'recovery metrics would fill by interpolation: no season, or step annual with the season')
	try:
		ev = dt.date.fromisoformat(str(event)[:10])
	except ValueError:
		raise ValueError(f'event: the date of the disturbance, YYYY-MM-DD, not {event!r}') from None
	s, e = dt.date.fromisoformat(str(start)[:10]), dt.date.fromisoformat(str(end)[:10])
	try:
		reference_years = int(reference_years)
		equilibrium = float(equilibrium)
	except (TypeError, ValueError):
		raise ValueError('reference_years is a whole number of years and equilibrium a fraction (e.g. 0.05)') from None
	if reference_years < 1 or not 0 < equilibrium < 1:
		raise ValueError('reference_years is at least 1, and equilibrium a fraction between 0 and 1 (e.g. 0.05)')
	if not s < ev <= e:
		raise ValueError(f'event {ev} is not inside the period {s} to {e}: the series has to cover the years before and '
		                 'after it')
	from .composite import check_season
	season = check_season(season)
	first = reference_start(ev, reference_years, season, step)
	if first < s:
		what = (f'seasons ({season[0]} to {season[1]}) before the event' if season else
		        f'whole years ({first.year} to {first.year + reference_years - 1}) before the event' if step == 'annual' else
		        f'years before the event ({first} to {ev})')
		raise ValueError(f'the period starts {s}: the reference needs the {reference_years} {what}: start on {first} or '
		                 'before')
	return step, ev, reference_years, equilibrium


def add_years(d, n):
	"""The date D plus N years (29 February: 28 February in a common year)."""
	y = d.year + n
	return d.replace(year=y, day=min(d.day, calendar.monthrange(y, d.month)[1]))


def years_between(a, b):
	return round((b - a).days / 365.25, 2)


def year_window(year, season=None):
	"""(first day, day after the last) of the window of the value of YEAR of an annual series: the calendar year, or
	the SEASON (['MM-DD', 'MM-DD']) of that year (into the next one when it crosses the new year)."""
	if not season:
		return dt.date(year, 1, 1), dt.date(year + 1, 1, 1)
	from .composite import _md
	a, b = _md(year, season[0]), _md(year, season[1])
	if b < a:
		b = _md(year + 1, season[1])
	return a, b + dt.timedelta(days=1)


def reference_start(event, reference_years, season=None, step='annual'):
	"""The first day that the reference of REFERENCE_YEARS before the EVENT needs in a series of STEP: the same day so many
	years before or, in an annual one, the first day of the first of its years or SEASONs (those of annual_masks: they end
	on the event or before it). The same day would leave a part of the first calendar year, as a value of its own (one day
	of 2018 for an event of 31 December 2021), and it is more than the seasons need: a summer is complete with a period
	that begins in April."""
	since = add_years(event, -reference_years)
	if step != 'annual':
		return since
	wins = (year_window(y, season) for y in range(since.year - 1, event.year + 1))
	return [a for a, b in wins if since < b <= event][-reference_years]


def annual_masks(dates, event, reference_years, season=None):
	"""(pre, post, year1) of the values of an annual series of DATES (1 July of each year): pre, the years whose window
	(year_window with SEASON) ends on the EVENT or before it and after REFERENCE_YEARS before it (the last REFERENCE_YEARS
	of them: from 29 February, a winter more would fit); post, those whose
	window begins on the event or after it; year1, the first of them. The year whose window holds the event is in
	neither: part of its images are before the event and part after it, so that it would lower the reference or hide
	part of the impact (until v0.3.135 a value dated 1 July before the event was in the reference, one after it was
	the first year)."""
	wins = [year_window(x.year, season) for x in dates]
	since = add_years(event, -reference_years)
	pre = np.array([b <= event and b > since for a, b in wins], dtype=bool)
	pre[np.flatnonzero(pre)[:-reference_years]] = False
	post = np.array([a >= event for a, b in wins], dtype=bool)
	year1 = np.zeros(len(wins), dtype=bool)
	if post.any():
		year1[np.argmax(post)] = True
	return pre, post, year1


def _grid(rows, step):
	"""(dates, values) of ROWS ([{date, value}]) on the regular grid of STEP (see regular), NaN in the steps without a
	value (the mean of the values of a step)."""
	pts = {}
	for r in rows:
		if r.get('value') is None or (isinstance(r['value'], float) and math.isnan(r['value'])):
			continue
		d = dt.date.fromisoformat(str(r['date'])[:10])
		k = d.year * 12 + d.month - 1 if step == 'monthly' else d.year * 23 + (d.timetuple().tm_yday - 1) // 16 \
			if step == '16-day' else d.year
		pts.setdefault(k, []).append(float(r['value']))
	if not pts:
		return [], np.array([])
	keys = np.arange(min(pts), max(pts) + 1)
	vals = np.array([np.mean(pts[k]) if k in pts else np.nan for k in keys])
	if step == 'monthly':
		dates = [dt.date(int(k // 12), int(k % 12) + 1, 1) for k in keys]
	elif step == '16-day':
		dates = [dt.date(int(k // 23), 1, 1) + dt.timedelta(days=int(k % 23) * 16) for k in keys]
	else:
		dates = [dt.date(int(k), 7, 1) for k in keys]
	return dates, vals


def regular(rows, step):
	"""(dates, values, share of gaps) of ROWS ([{date, value}]) on the regular grid of STEP (the first day of each month,
	the start of each 16 days from 1 January, 1 July of each year), the steps without value filled by linear
	interpolation and, before the first or after the last value, with the nearest one."""
	dates, vals = _grid(rows, step)
	if not dates:
		return [], np.array([]), 1.0
	gaps = float(np.isnan(vals).mean())
	have = ~np.isnan(vals)
	keys = np.arange(len(vals))
	vals = np.interp(keys, keys[have], vals[have])
	return dates, vals, gaps


def observed(rows, step):
	"""{date of the regular grid of STEP: value} of the steps of ROWS with a value (not filled)."""
	dates, vals = _grid(rows, step)
	return {x: float(v) for x, v in zip(dates, vals) if not np.isnan(v)}


def gaps(rows_a, rows_b, step):
	"""The gaps of the affected area A and the control B on the steps of the regular grid of STEP from the first to the
	last step with a value in either: {'affected', 'control' (the share of those steps without a value in each),
	'union' (without a value in one of them at least: the steps that their difference fills)}."""
	a, b = observed(rows_a, step), observed(rows_b, step)
	every = sorted(set(_grid(rows_a, step)[0]) | set(_grid(rows_b, step)[0]))
	if not every:
		return {'affected': 1.0, 'control': 1.0, 'union': 1.0}
	n = len(every)
	return {'affected': round(sum(x not in a for x in every) / n, 3), 'control': round(sum(x not in b for x in every) / n, 3),
	        'union': round(sum(x not in a or x not in b for x in every) / n, 3)}


GAPS_APART = 0.1  # a warning when the shares of gaps of the affected area and of its control differ by more


def gaps_warning(g, affected='affected', control='control'):
	"""The text of the warning of the gaps G (gaps) of AFFECTED and CONTROL, or None."""
	if not g or abs(g['affected'] - g['control']) <= GAPS_APART:
		return None
	return (f"the series of {affected} has {100 * g['affected']:.0f} % of gaps and that of its control {control} "
	        f"{100 * g['control']:.0f} %: their difference uses only the steps with a value in both, and fills the rest "
	        f"({100 * g['union']:.0f} %) by interpolation; gaps that differ so much (snow, clouds, a min_coverage that one "
	        'area does not reach) make the control a weak reference of the same dates')


def step_ends(dates):
	"""The day after the last of the step of each of DATES (a regular grid, see regular): the date of the next step, and
	for the last one, its date plus the length of the step before it."""
	d = list(dates)
	if len(d) < 2:
		return np.array(d)
	return np.array(d[1:] + [d[-1] + (d[-1] - d[-2])])


def first_after(dates, event, step, season=None):
	"""The position in DATES (the regular grid of a series of STEP) of the first step that is not whole before the EVENT: the
	one that holds it, which may be dated before it (a summer, on 1 July) and have its effect already, or the next one. The
	length of DATES, if all are before. SEASON: that of an annual series (year_window)."""
	ends = [year_window(x.year, season)[1] for x in dates] if step == 'annual' else step_ends(dates)
	return sum(bool(e <= event) for e in ends)


def _position(dates, per):
	"""The position in the year of each of DATES of a series of PER steps a year: the month (0 to 11) or the 16 days (0 to
	22)."""
	return np.array([x.month - 1 if per == 12 else (x.timetuple().tm_yday - 1) // 16 for x in dates])


def split_stl(dates, y, event, per, window):
	"""STL (see the module) of Y on DATES fitted apart before the EVENT (the steps that end on it or before it) and from
	the step that holds it: (seasonal, trend, notes). A part shorter than two years and a step takes the seasonal
	component of the other (its mean at each position of the year) and, as its trend, the running median of WINDOW steps
	of its deseasonalized values; with both parts that short, a single fit of the whole series (and a note)."""
	y = np.asarray(y, dtype=float)
	k = int((step_ends(dates) <= event).sum())  # the steps before the event come first: a regular grid
	parts = [(0, k), (k, len(y))]
	fits = {}
	for a, b in parts:
		if b - a >= 2 * per + 1:
			season, tr, _ = stl.stl(y[a:b], per, seasonal=window, trend=window, robust=True)
			fits[a] = (season, tr)
	if not fits:
		season, tr, _ = stl.stl(y, per, seasonal=window, trend=window, robust=True)
		return season, tr, ['STL of the whole series: fewer than two years before and after the event, so its trend '
		                    'begins to change before the event']
	pos = _position(dates, per)
	notes = []
	season, tr = np.zeros(len(y)), np.zeros(len(y))
	for (a, b), name in zip(parts, ('before', 'after')):
		if b <= a:
			continue
		if a in fits:
			season[a:b], tr[a:b] = fits[a]
			continue
		other_a = [x for x in fits][0]
		other_b = dict(parts)[other_a]
		other = fits[other_a][0]
		clim = {p: float(np.mean(other[pos[other_a:other_b] == p])) for p in set(pos[other_a:other_b].tolist())}
		season[a:b] = [clim.get(p, 0.0) for p in pos[a:b]]
		tr[a:b] = _rolling_median(y[a:b] - season[a:b], window)
		notes.append(f'fewer than two years {name} the event: the seasonal component there is that of the other years, '
		             'and its trend a running median of a year')
	return season, tr, notes


def reference_years_seen(dates, event, reference_years, per, observed=None, season=None):
	"""Which of the REFERENCE_YEARS before the EVENT have data in a regular series of PER steps a year on DATES:
	[(first day, day after the last, whether it has, the steps it lacks for it)] from the first to the last. An annual value is of a year or SEASON
	(annual_masks); with finer steps, a year needs LEAST_STEPS of them. OBSERVED: as in metrics."""
	d = np.array(dates)
	seen = np.ones(len(d), dtype=bool) if observed is None else np.asarray(observed, dtype=bool)
	if per == 1:
		have = {x.year for x, v in zip(dates, seen) if v}
		since = add_years(event, -reference_years)
		wins = [(y, year_window(y, season)) for y in range(since.year - 1, event.year + 1)]
		return [(a, b, y in have, 0 if y in have else 1) for y, (a, b) in wins if since < b <= event][-reference_years:]
	ends, out = step_ends(dates), []
	for k in range(reference_years, 0, -1):
		a, b = add_years(event, -k), add_years(event, 1 - k)
		n = int(((d >= a) & (d < b) & (ends <= event) & seen).sum())
		lacks = max(0, math.ceil(LEAST_STEPS * per) - n)
		out.append((a, b, not lacks, lacks))
	return out


def years_with_data(n, asked):
	"""'only 1 of the 8 reference years has data'."""
	return (f"{'none' if not n else f'only {n}'} of the {asked} reference years {'has' if n < 2 else 'have'} data"
	        if asked > 1 else 'the reference year has no data' if not n else 'the reference is one year')


def reference_reason(n, asked, mad=None, size=0.0):
	"""Why a reference of N years with data of the ASKED ones, with a MAD (of values of SIZE at most: that of values all
	equal is some rounding), cannot tell a recovery, or None."""
	if n < LEAST_REFERENCE:
		if n == asked and n > 1:
			return f'the reference is of {n} years (fewer than {LEAST_REFERENCE})'
		return f'{years_with_data(n, asked)} (fewer than {LEAST_REFERENCE})'
	if mad is not None and mad <= NO_MAD * size:
		return 'the MAD of the reference is 0'
	return None


NO_MAD = 1e-9  # a MAD below this share of the greatest value is 0


def little_impact(impact, mad):
	"""Whether the IMPACT (a number or an array, in the unit of the variable) is within 1 MAD of the reference median: no
	change to recover from. Without a MAD (0, a reference of one year) only an impact of 0 is."""
	return np.abs(impact) <= mad


def _rolling_median(x, window):
	"""The centred running median of WINDOW steps of X, with at least WINDOW // 2 values at its ends (as pandas)."""
	half, least = window // 2, max(1, window // 2)
	out = np.empty(len(x))
	for i in range(len(x)):
		part = x[max(0, i - half):i + half + 1]
		out[i] = np.median(part) if len(part) >= least else np.nan
	return out


FIRST_YEAR_EMPTY = ('no values in the first year after the event: no impact, nor the recovery from it (if the year was left out '
                    'for its coverage, min_coverage keeps it and landsat7 "fill" may complete it)')


def metrics(dates, y, event, per, reference_years=REFERENCE_YEARS, equilibrium=EQUILIBRIUM, relative=True,
            season=None, direction=None, observed=None):
	"""The metrics of Marcos et al. (2023) of a regular series (see the module): a dictionary with notes on what could
	not be computed, and '_series' (the deseasonalized series, the trend and the seasonal component) for the chart.
	An annual series (PER 1) has its reference, its values after the event and its first year from the windows of its
	years (annual_masks, with SEASON). DIRECTION: 'decrease' or 'increase', the direction of the change when it is known
	(None: that of the median of the first year after the event). OBSERVED: whether each value is of the data (default: all),
	not filled by interpolation (regular): a filled year of an annual series is neither of the reference nor the first after
	the event, and with a finer STEP a first year without any observed value has no impact."""
	direction = check_direction(direction)
	out = {'notes': []}
	months = season  # the season of the values (the name season is that of the seasonal component below)
	y = np.asarray(y, dtype=float)
	out['_reference_years'] = reference_years_seen(dates, event, reference_years, per, observed, months)
	window = per + 1 if per % 2 == 0 else per + 2  # the smallest odd number greater than the steps per year
	if per > 1:
		if len(y) < 2 * per + 1:
			out['notes'].append('the series is too short for STL (two years at least)')
			return out
		season, tr, notes = split_stl(dates, y, event, per, window)
		out['notes'] += notes
		tr = np.where(np.isfinite(tr), tr, y - season)  # the ends of a running median of a short part
		sa = y - season
	else:  # annual: no seasonality
		season = np.zeros(len(y))
		sa, tr = y.copy(), _rolling_median(y, 3)
		window = 1
	out['_series'] = {'dates': dates, 'deseasonalized': sa, 'trend': tr, 'seasonal': season}
	d = np.array(dates)
	if per == 1:
		in_ref, post, in_year1 = annual_masks(dates, event, reference_years, months)
		if observed is not None:
			in_ref, in_year1 = in_ref & observed, in_year1 & observed
	else:  # the step that holds the event (it ends after it, begins before it) is in neither
		in_ref = (step_ends(dates) <= event) & (d >= add_years(event, -reference_years))
		post = d >= event
		in_year1 = post & (d < add_years(event, 1))
		if observed is not None and in_year1.any():
			n = int((in_year1 & observed).sum())
			if not n:
				in_year1 = in_year1 & observed
			elif 2 * n < in_year1.sum():
				out['notes'].append(f'only {n} of the {int(in_year1.sum())} steps of the first year after the event have a value: '
				                    'the others are filled by interpolation, and the impact depends on them')
	pre = sa[in_ref]
	if len(pre) < max(3, per):
		out['notes'].append(f"{f'only {len(pre)}' if len(pre) else 'no'} value{'' if len(pre) == 1 else 's'} in the "
		                    f"{f'{reference_years} years' if reference_years > 1 else 'year'} before the event")
	n = sum(x[2] for x in out['_reference_years'])
	if len(pre) == 0:
		out['reference_reason'] = reference_reason(0, reference_years)
		return out
	med = float(np.median(pre))
	mad = float(np.median(np.abs(pre - med)))
	first = d[in_ref]
	out['reference'] = {'median': med, 'mad': mad, 'interval': [med - mad, med + mad], 'from': str(first.min()),
	                    'to': str(first.max()), 'years': n, 'years_asked': reference_years}
	reason = reference_reason(n, reference_years, mad, float(np.abs(sa).max()))
	if reason:  # no interval to come back to, nor MADs to count
		out['reference_reason'] = reason
		out['notes'].append(f"{'impact_mad, RRT and recovered_pct' if relative else 'impact_mad, RRT, RET and recovered_pct'} "
		                    f'left empty: {reason}')
	if not post.any():
		out['notes'].append('no values after the event')
		return out
	year1 = sa[in_year1]
	if not len(year1):
		out['notes'].append(FIRST_YEAR_EMPTY)
		return out
	p95, p05 = float(np.percentile(year1, 95)), float(np.percentile(year1, 5))
	seen = -1 if np.median(year1) < med else 1  # -1: the disturbance lowers the variable
	sign = seen if direction is None else -1 if direction == 'decrease' else 1
	if sign != seen:
		out['notes'].append(f"the median of the first year after the event is {'below' if seen < 0 else 'above'} the "
		                    f"reference median, against the direction given ({direction})")
	extreme = p05 if sign < 0 else p95
	out.update(S95=extreme - med, minimum_effect=med - p95 if sign < 0 else p05 - med,
	           direction='decrease' if sign < 0 else 'increase', impact=extreme - med,
	           impact_pct=round(100 * (extreme - med) / abs(med), 1) if relative and abs(med) > 1e-9 else None,
	           impact_mad=None if reason else round((extreme - med) / mad, 2))
	# tINF: the first local maximum of the distance of the trend from the reference median, after the event
	idx = np.where(post)[0]
	away = (tr[idx] - med) * sign
	h = max(1, per // 4)
	tinf = None
	for i in range(len(away)):
		lo, hi = max(0, i - h), min(len(away), i + h + 1)
		if hi - i > h and away[i] >= away[lo:hi].max():  # the maximum around it, with values after it
			tinf = idx[i]
			break
	out['tINF'] = str(d[tinf]) if tinf is not None else None
	out['DIT_years'] = years_between(event, d[tinf]) if tinf is not None else None
	if tinf is None:
		out['notes'].append('no inflection of the trend: the series still moves away from the reference, or is short')
		return out
	# tREF: the trend and the running median of a year inside the reference interval
	lo_i, hi_i = med - mad, med + mad
	running = _rolling_median(sa, window)
	tref = None if reason else next((i for i in range(tinf, len(sa)) if lo_i <= tr[i] <= hi_i and lo_i <= running[i] <= hi_i), None)
	out['tREF'] = str(d[tref]) if tref is not None else None
	out['RRT_years'] = years_between(event, d[tref]) if tref is not None else None
	if tref is None and not reason:
		out['notes'].append('not back in the reference interval yet')
	# tEQ: the medians of consecutive windows of a year from tINF
	since = sa[tinf:]
	medians = [(d[tinf + k], float(np.median(since[k:k + per]))) for k in range(0, len(since) - per + 1, per)]
	rates = []
	for j in range(1, len(medians)):
		prev, cur = medians[j - 1][1], medians[j][1]
		rates.append(abs(cur - prev) / max(abs(prev), 1e-9) if relative else
		             (float('inf') if reason else abs(cur - prev) / mad))
	limit = equilibrium if relative else 1
	teq = next((medians[j + 1][0] for j in range(len(rates) - 1) if rates[j] < limit and rates[j + 1] < limit), None)
	out['tEQ'] = str(teq) if teq is not None else None
	out['RET_years'] = years_between(event, teq) if teq is not None else None
	out['yearly_medians_from_tINF'] = [[str(a), b] for a, b in medians]
	if teq is None and (relative or not reason):
		out['notes'].append('no equilibrium: fewer than two stable yearly windows in a row after tINF')
	# the share of the initial loss recovered in the last year with data
	last = sa[d > add_years(d[-1], -1)]
	little = little_impact(extreme - med, mad)
	if little and not reason:
		out['notes'].append('the impact is within 1 MAD of the reference median: no share recovered')
	if len(last):
		out['recovered_pct'] = None if little or reason else round(100 * (1 - (float(np.median(last)) - med) / (extreme - med)), 1)
		out['last_year'] = str(d[-1])
	return out


def anomalies(dates, y, event, step, season=None, observed=None):
	"""The standardized anomalies (z) of the steps after the event against those of the same part of the year (month,
	16 days; the year, in an annual series) of every year before it (annual: the years whose window ends before the
	event, see annual_masks). OBSERVED: as in metrics (the filled years of an annual series do not count)."""
	d = np.array(dates)
	y = np.asarray(y, dtype=float)
	if step == 'monthly':
		key = np.array([x.month for x in dates])
	elif step == '16-day':
		key = np.array([(x.timetuple().tm_yday - 1) // 16 for x in dates])
	else:
		key = np.zeros(len(dates), dtype=int)
	z = np.full(len(y), np.nan)
	if step == 'annual':
		before, post, year1 = annual_masks(dates, event, len(dates) + 1, season)
		if observed is not None:
			before, post, year1 = before & observed, post & observed, year1 & observed
	else:  # the step that holds the event is in neither
		before = step_ends(dates) <= event
		post = d >= event
		year1 = post & (d < add_years(event, 1))
	least = 3 if step == 'annual' else 2  # as the script: more than 2 years before an annual series
	for k in set(key.tolist()):
		ref = y[before & (key == k)]
		if len(ref) >= least and np.std(ref, ddof=1) > 0:
			z[key == k] = (y[key == k] - ref.mean()) / np.std(ref, ddof=1)
	out_z = post & (np.abs(z) > 2)
	return {'z_min_first_year': round(float(np.nanmin(z[year1])), 2) if np.isfinite(z[year1]).any() else None,
	        'z_max_first_year': round(float(np.nanmax(z[year1])), 2) if np.isfinite(z[year1]).any() else None,
	        'steps_abs_z_over_2_after': int(out_z.sum()),
	        'last_abs_z_over_2': str(d[out_z].max()) if out_z.any() else None,
	        'reference_years': sorted({x.year for x in d[before]})}


def _trend(years, values):
	"""The Mann-Kendall test, with its continuity correction (z = (S - sign S) / sqrt(var S), as the script; few yearly
	values are the rule here), and the Sen slope (monitoreo.trends.sen) of yearly VALUES: {n, tau, p_value,
	sen_per_year, significant}, or None with fewer than 4 years."""
	if len(values) < 4:
		return None
	pts = sorted(zip(years, values))
	n = len(pts)
	s = sum((pts[j][1] > pts[i][1]) - (pts[j][1] < pts[i][1]) for i in range(n) for j in range(i + 1, n))
	var = n * (n - 1) * (2 * n + 5) / 18
	z = 0.0 if s == 0 else (s - math.copysign(1, s)) / math.sqrt(var)
	p = math.erfc(abs(z) / math.sqrt(2))
	tau = s / (n * (n - 1) / 2)
	slope, _ = trends.sen(years, values)
	return {'n': n, 'tau': round(tau, 3), 'p_value': round(p, 4), 'sen_per_year': slope, 'significant': p < 0.05}


def _tied(values, size):
	"""The VALUES with those that differ only in the rounding of sums of numbers up to SIZE (NO_MAD of it) made equal: the
	Mann-Kendall test counts every rise, even one of 1e-17, and a flat series would have a trend."""
	out, start = list(values), None
	for i in sorted(range(len(out)), key=lambda i: values[i]):
		start = values[i] if start is None or values[i] - start > NO_MAD * size else start
		out[i] = start
	return out


def yearly_trends(dates, y, event, observed=None, seasonal=None, per=None, season=None):
	"""The trends of the yearly means before the year of the event and after it. OBSERVED (as in metrics): the years
	with fewer than LEAST_STEPS of their PER steps of the data have no mean, and that of a year with some steps filled by
	interpolation is that of the others, each without its SEASONAL component (which the mean of the year has again).
	SEASON: that of an annual series (year_window): one across the new year that holds the event is not before it."""
	y = np.asarray(y, dtype=float)
	seen = np.ones(len(y), dtype=bool) if observed is None else np.asarray(observed, dtype=bool)
	part = np.zeros(len(y)) if seasonal is None else np.asarray(seasonal, dtype=float)
	by = {}
	for i, x in enumerate(dates):
		by.setdefault(x.year, []).append(i)
	means = []
	for k in sorted(by):
		have = [i for i in by[k] if seen[i]]
		whole = len(by[k]) == (per or len(by[k]))  # not a year that the series begins or ends
		if not have or len(have) < LEAST_STEPS * (per or 0):
			continue
		means.append((k, float(np.mean(y[have])) if whole and len(have) == len(by[k]) else
		              float(np.mean((y - part)[have]) + (np.mean(part[by[k]]) if whole else 0))))
	means = list(zip([k for k, _ in means], _tied([m for _, m in means], float(np.abs(y).max()) if len(y) else 0)))
	pre = [(k, m) for k, m in means if k < event.year and (per != 1 or year_window(k, season)[1] <= event)]
	post = [(k, m) for k, m in means if k > event.year]
	return {'before': _trend([k for k, _ in pre], [m for _, m in pre]),
	        'after': _trend([k for k, _ in post], [m for _, m in post]),
	        'years_before': [pre[0][0], pre[-1][0]] if pre else None,
	        'years_after': [post[0][0], post[-1][0]] if post else None}


def seasonal_amplitude(dates, season, event, observed=None, per=0):
	"""The median of the yearly amplitude (maximum - minimum) of the seasonal component in the whole years before and
	after the year of the event: {'before', 'after'} (None without them). OBSERVED and PER: only the years with data
	(yearly_trends)."""
	seen = np.ones(len(season), dtype=bool) if observed is None else observed
	by, have = {}, {}
	for x, s, v in zip(dates, season, seen):
		by.setdefault(x.year, []).append(s)
		have[x.year] = have.get(x.year, 0) + bool(v)
	amp = {k: max(v) - min(v) for k, v in by.items() if len(v) > 1 and have[k] >= max(1, LEAST_STEPS * per)}
	pre = [a for k, a in amp.items() if k < event.year]
	post = [a for k, a in amp.items() if k > event.year]
	return {'before': float(np.median(pre)) if pre else None, 'after': float(np.median(post)) if post else None}


def clean(m):
	"""The metrics M without their series, with the floats rounded to 4 decimals."""
	return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in m.items() if not k.startswith('_')}


def of_series(rows, step, event, reference_years=REFERENCE_YEARS, equilibrium=EQUILIBRIUM, relative=True,
              season=None, direction=None):
	"""Every metric of the series ROWS: those of Marcos et al. (2023), the anomalies, the trends and the seasonal
	amplitude, and 'gaps' (the share of steps filled), with '_series' for the chart. SEASON: that of the values of an
	annual series (see annual_masks). DIRECTION: that of the change, when it is known (metrics)."""
	dates, y, gaps = regular(rows, step)
	if not dates:
		return {'notes': ['no values'], 'gaps': 1.0}
	seen = ~np.isnan(_grid(rows, step)[1])  # the others are filled
	m = metrics(dates, y, event, STEPS_PER_YEAR[step], reference_years, equilibrium, relative, season, direction, seen)
	m['gaps'] = round(gaps, 3)
	m['anomalies'] = anomalies(dates, y, event, step, season, seen)
	per = STEPS_PER_YEAR[step]
	m['trends'] = yearly_trends(dates, y, event, seen, (m.get('_series') or {}).get('seasonal'), per, season)
	if '_series' in m and per > 1:
		m['seasonal_amplitude'] = seasonal_amplitude(dates, m['_series']['seasonal'], event, seen, per)
	m.setdefault('_series', {'dates': dates, 'deseasonalized': y, 'trend': None, 'seasonal': None})
	m['_series']['values'] = y
	m['_series']['observed'] = seen
	m['_series']['after'] = first_after(dates, event, step, season)
	return m


# The null events (placebos in time): the metrics of fictitious events on the same day of each year before the event
PLACEBO_METRICS = ('S95', 'minimum_effect', 'impact', 'impact_pct', 'impact_mad', 'DIT_years', 'RRT_years', 'RET_years')
PLACEBO_TWO_SIDED = ('S95', 'impact', 'impact_pct', 'impact_mad')  # p-values of |value| (both directions)
PLACEBO_TIMES = ('DIT_years', 'RRT_years', 'RET_years')  # years: compared with the null events that had as many after
PLACEBO_MIN = 19  # fewer null events cannot give an empirical p-value of 0.05 or less ((1 + 0) / (1 + 19))


def placebo(rows, step, event, observed=None, reference_years=REFERENCE_YEARS, equilibrium=EQUILIBRIUM, relative=True,
            season=None, direction=None, start=None):
	"""The metrics of the series ROWS (of STEP) with null events, a placebo in time: the same day as the EVENT in each
	year before it with REFERENCE_YEARS of series before it, each on the series that ends before the step that holds the
	real event and at most as many whole years after the null event as the series has after the real one (at least 1),
	so that the real disturbance never enters them. They are the distribution of each metric without a disturbance, as
	the series varies: an observed value inside it is not told apart from a year without any event (e.g. a short
	defoliation in a 16-day series with snow), as the placebo studies of Abadie et al. (2010), here in time. OBSERVED: the metrics of the real event (of_series). Returns
	{'events': [null events], 'years_after': [years of series after each], 'n', 'metrics': {metric of PLACEBO_METRICS:
	{'observed', 'null' (a value per null event, None where it has none: no recovery within its years), 'percentile'
	(the % of the null values below the observed one), 'p_value' (the impacts: (1 + the null values with |value| at
	least |observed|) / (1 + those with a value), North et al. 2002), 'compared' (the null values it is compared with)}}},
	or None when no null event fits. Each null event has REFERENCE_YEARS before it and the years after it up to the
	real event (years_after): a time (DIT, RRT, RET) is compared only with the null events with at least as many years
	after them as its value, those without a value (not reached in their years) counted as later; not those whose
	reference cannot tell it (reference_reason) nor those without data in their first year. DIRECTION: that of
	the real event, given to each null event too (of_series). START: the first day of the period of an annual series: a
	window of the reference that begins before it is cut, and its null event does not count."""
	dates, _ = _grid(rows, step)
	if not dates:
		return None
	start = dt.date.fromisoformat(str(start)[:10]) if start else None
	ends = step_ends(dates)
	held = [d for d, e in zip(dates, ends) if d <= event < e]
	cut = held[0] if held else event  # the start of the step that holds the event
	after = max(1, int((ends[-1] - event).days // 365.25))
	first = dates[0]
	events, years, got = [], [], []
	k = 1
	while True:
		e = add_years(event, -k)
		if step == 'annual':  # its values are of whole years or seasons, dated on 1 July on the grid
			wins = (year_window(y, season) for y in range(e.year - reference_years - 1, first.year))
			if any(add_years(e, -reference_years) < b <= e for _, b in wins):  # one before the first year of the series
				break
			if start and year_window(first.year, season)[0] < start and annual_masks([first], e, reference_years, season)[0][0]:
				break  # the first window of its reference is cut
		elif add_years(e, -reference_years) < first:
			break
		end = min(add_years(e, after), cut)
		part = [r for r in rows if _before(r, end, event, step, season)]
		m = of_series(part, step, e, reference_years, equilibrium, relative, season, direction)
		events.append(str(e))
		years.append(years_between(e, end))
		got.append(m)
		k += 1
	if not events:
		return None
	out = {'events': events[::-1], 'years_after': years[::-1], 'n': len(events), 'metrics': {}}
	got = got[::-1]
	window = years[::-1]
	for name in PLACEBO_METRICS:
		null = [m.get(name) for m in got]
		null = [None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), 4) for v in null]
		obs = (observed or {}).get(name)
		item = {'observed': None if obs is None else round(float(obs), 4), 'null': null, 'percentile': None,
		        'p_value': None, 'compared': 0}
		if obs is not None and name in PLACEBO_TIMES:
			# a time: only against the null events with at least as many years after them, where one without a value
			# (no inflection, recovery or equilibrium in its years) is later than the observed one (right-censored)
			blind = name == 'RRT_years' or (name == 'RET_years' and not relative)  # not known is not later
			pool = [math.inf if v is None else v for v, w, m in zip(null, window, got)
			        if w >= obs and m.get('impact') is not None and not (blind and m.get('reference_reason'))]
		else:
			pool = [v for v in null if v is not None]
		item['compared'] = len(pool)
		if obs is not None and pool:
			item['percentile'] = round(100 * sum(v < obs for v in pool) / len(pool), 1)
			if name in PLACEBO_TWO_SIDED:
				item['p_value'] = round((1 + sum(abs(v) >= abs(obs) for v in pool)) / (1 + len(pool)), 4)
		out['metrics'][name] = item
	return out


def _before(row, end, event, step, season):
	"""Whether the ROW of a series of STEP is in the series of a null event that ends on END: dated before END and,
	in an annual series, of a year whose window (year_window with SEASON) ends on the real EVENT or before it (a row of
	an annual series is dated at the start of its window: that of the year of a fire of September begins before the
	start of its step on the grid, 1 July)."""
	d = dt.date.fromisoformat(str(row['date'])[:10])
	if d >= end:
		return False
	return step != 'annual' or year_window(d.year, season)[1] <= event


def placebo_warning(p, series='the series'):
	"""The text of the warning of a PLACEBO (placebo) of SERIES, or None: an impact that the null events reach, or
	too few null events to tell it apart from them at 0.05."""
	if not p:
		return None
	item, unit = p['metrics'].get('impact_mad') or {}, ' MAD'
	if item.get('p_value') is None:  # a reference that gives no MADs (reference_reason): the impact in the unit
		item, unit = p['metrics'].get('impact') or {}, ''
	if item.get('p_value') is None:
		return None
	if item['compared'] < PLACEBO_MIN:
		return (f"only {item['compared']} null events in {series}: the p-value of its impact ({item['observed']:+.3g}{unit}) "
		        f"among them is {item['p_value']:.2f}, and cannot go below {1 / (1 + item['compared']):.2f}; a "
		        'longer series before the event gives more')
	if item['p_value'] > 0.05:
		return (f"the impact of {series} ({item['observed']:+.3g}{unit}) is within those of {item['compared']} null "
		        f"events on the same day of the years before (p {item['p_value']:.2f}): its severity and recovery times "
		        'are not told apart from a year without any disturbance')
	return None


def common(rows_a, rows_b, step):
	"""The rows of B on the steps of the regular grid of STEP with a value in both A and B (not filled): the control
	with the gaps of the affected area too, so that both are filled alike."""
	a, b = observed(rows_a, step), observed(rows_b, step)
	return [{'date': str(x), 'value': v} for x, v in sorted(b.items()) if x in a]


def difference(rows_a, rows_b, step):
	"""The rows of the difference A - B on the steps of the regular grid of STEP with a value in both (not filled: the
	metrics fill the gaps of the difference, not those of each series before subtracting them, which made peaks
	where only one of them had a gap)."""
	a, b = observed(rows_a, step), observed(rows_b, step)
	return [{'date': str(x), 'value': v - b[x]} for x, v in sorted(a.items()) if x in b]


def pre_fit(rows_a, rows_b, step, event, season=None):
	"""How the control B followed the affected area A before the EVENT (the assumption of a BACI design, Stewart-Oaten
	et al. 1986, doi 10.2307/1939815: before it, their difference is stable), on the steps of the regular grid of STEP
	with a value in both (not filled), of the years before that of the event: {'steps', 'r' (Pearson's correlation of
	their anomalies, each value minus the mean of the same month or 16 days of those years in its series; the values
	themselves in an
	annual series: the seasons alone would correlate any two series), 'difference_sd' (the standard deviation of the
	difference A - B: the noise against which its change after the event is seen), 'trend' (the Mann-Kendall test and
	the Sen slope of the yearly means of the difference, as yearly_trends (SEASON: that of an annual series), each month
	or 16 days without its usual difference, so that those missing do not move their year: a significant trend is a control that did not follow the
	affected area)}, the values None where they cannot be computed (r with fewer than 3 steps)."""
	a, b = observed(rows_a, step), observed(rows_b, step)
	keep = [(x, v, b[x]) for x, v in sorted(a.items()) if x in b and x.year < event.year]
	out = {'steps': len(keep), 'r': None, 'difference_sd': None, 'trend': None}
	if not keep:
		return out
	d = [x for x, _, _ in keep]
	a = np.array([v for _, v, _ in keep], dtype=float)
	c = np.array([w for _, _, w in keep], dtype=float)
	if step != 'annual':
		key = np.array([x.month if step == 'monthly' else (x.timetuple().tm_yday - 1) // 16 for x in d])
		for k in set(key.tolist()):
			a[key == k] -= a[key == k].mean()
			c[key == k] -= c[key == k].mean()
	if len(a) >= 3 and np.std(a) > 0 and np.std(c) > 0:
		out['r'] = round(float(np.corrcoef(a, c)[0, 1]), 3)
	diff = np.array([v - w for _, v, w in keep], dtype=float)
	if len(diff) >= 2:
		out['difference_sd'] = float(np.std(diff, ddof=1))
	cycle = None
	if step != 'annual':
		usual = {k: float(diff[key == k].mean()) for k in set(key.tolist())}
		cycle = np.array([usual[k] for k in key.tolist()]) - np.mean(list(usual.values()))
	out['trend'] = yearly_trends(d, diff, event, None, cycle, STEPS_PER_YEAR[step], season)['before']
	return out


def pre_fit_warning(fit, affected='affected', control='control'):
	"""The text of the warning of a PRE_FIT (pre_fit) of AFFECTED and CONTROL, or None: a significant trend of the
	difference before the event (at 0.05), or anomalies that do not go together (r of 0 or less)."""
	if not fit:
		return None
	problems = []
	t = fit.get('trend')
	if t and t.get('significant'):
		problems.append(f"their difference had a trend before the event ({t['sen_per_year']:+.3g} per year, Mann-Kendall p "
		                f"{t['p_value']:.3g}, {t['n']} years)")
	if fit.get('r') is not None and fit['r'] <= 0:
		problems.append(f"their anomalies before the event do not go together (r {fit['r']:+.2f})")
	if not problems:
		return None
	return (f'the control {control} did not follow the affected area {affected}: ' + '; '.join(problems) + ', so that '
	        'the difference affected - control after the event mixes the effect of the disturbance with that of the '
	        'divergence (a BACI design assumes a stable difference before it); give another control or a ring with '
	        'conditions of where')


CONTROL_ALPHA = 0.1  # the one-sided p of the change of a control from which control_change says that it changed too
CONTROL_SHARE = 10  # and its least impact, in % of that of the affected area: a smaller one hardly moves the difference


def _year_means(m, step, event, reference_years, season=None):
	"""The means of the deseasonalized series of the metrics M (of_series) in each of the REFERENCE_YEARS before the EVENT
	and in the first year after it: ([mean of each year with half of its steps at least], mean or None). In an annual
	series, its values (annual_masks, with SEASON). Only the steps with a value: the filled ones lie between their
	neighbours, and as years they would shrink the variation of the reference."""
	s = m.get('_series') or {}
	if s.get('deseasonalized') is None or not len(s.get('dates') or []):
		return [], None
	d, y = np.array(s['dates']), np.asarray(s['deseasonalized'], dtype=float)
	seen = np.asarray(s['observed'], dtype=bool) if s.get('observed') is not None else np.ones(len(y), dtype=bool)
	if step == 'annual':
		pre, _, year1 = annual_masks(list(d), event, reference_years, season)
		return y[pre & seen].tolist(), float(y[year1][0]) if (year1 & seen).any() else None
	ends, need = step_ends(list(d)), STEPS_PER_YEAR[step] / 2

	def mean(mask):
		mask = mask & seen
		return float(y[mask].mean()) if mask.sum() >= need else None
	before = [mean((d >= add_years(event, -k - 1)) & (ends <= event) & (d < add_years(event, -k)))
	          for k in range(reference_years)]
	return [v for v in before if v is not None], mean((d >= event) & (d < add_years(event, 1)))


def control_change(affected, control, step, event, reference_years=REFERENCE_YEARS, season=None):
	"""Whether the CONTROL changed too after the EVENT, in the direction of the AFFECTED area (the metrics of both, of
	of_series, of a series of STEP): the mean of its first year against those of its reference years, with the one-sided
	predictive t of anomalies.p_value (a new value against n of them, n - 1 degrees of freedom). {'changed' (p below
	CONTROL_ALPHA and a change of at least CONTROL_SHARE % of that of the affected area), 'p_value', 'reference_years'
	(those with a mean), 'share_of_affected' (the change of the control in % of that of the affected area, both of the same
	means, not of S95, an extreme that the noise alone moves; None if that is 0)}, or None when it cannot be told (fewer
	than two reference years, or no first year, with values).

	The impact in MADs has no limit that serves here: with 3 reference years 20 % of the annual controls without any
	change are more than 3 MADs below the median (13 % with 5 years: the MAD of a few values can be near 0), and the
	impact of a monthly series is an extreme of its year. The t gives the same 10 % with any number of years. That is more
	than the usual 5 %, as not seeing a control that the disturbance reached is worse than a caution too many; with few
	years, moderate changes still go unseen."""
	if affected.get('impact') is None or control.get('impact') is None:
		return None
	from .anomalies import p_value
	before, after = _year_means(control, step, event, reference_years, season)
	before_a, after_a = _year_means(affected, step, event, reference_years, season)
	p = p_value(after, before, False) if after is not None and len(before) > 1 else None
	if p is None or after_a is None or not before_a:
		return None
	down = affected['direction'] == 'decrease'
	same = (after < np.mean(before)) == down
	p = p / 2 if same else 1 - p / 2
	fell = after_a - np.mean(before_a)
	share = float(100 * (after - np.mean(before)) / fell) if fell and (fell < 0) == down else None
	return {'changed': bool(p < CONTROL_ALPHA and share is not None and share >= CONTROL_SHARE),
	        'p_value': round(float(p), 4), 'reference_years': len(before),
	        'share_of_affected': None if share is None else round(share, 1)}


def map_control_change(stack, years, affected, control, event, reference_years=REFERENCE_YEARS, equilibrium=EQUILIBRIUM,
                       season=None):
	"""(control_change, the metrics of the control) of a map: the medians of each of the YEARS of the STACK (years x rows
	x columns) on the pixels of the masks AFFECTED and CONTROL, as two annual series; None without them."""
	def of(mask):
		rows = []
		for y, layer in zip(years, stack):
			v = layer[mask]
			v = v[np.isfinite(v)]
			if len(v):
				rows.append({'date': f'{y}-07-01', 'value': float(np.median(v))})
		return of_series(rows, 'annual', event, reference_years, equilibrium, season=season)
	b = of(control)
	got = control_change(of(affected), b, 'annual', event, reference_years, season)
	return None if got is None else (got, b)


def control_change_warning(change, control, name='control', of_map=False):
	"""The text of the warning of the CHANGE (control_change) of the control NAME, whose metrics are CONTROL, or None; OF_MAP:
	that of recovery_map, whose null distribution is that of its pixels."""
	if not change or not change['changed']:
		return None
	size = [f"{control['impact_pct']:+.1f} %"] if control.get('impact_pct') is not None else []
	size += [f"{control['impact_mad']:+.1f} MAD"] if control.get('impact_mad') is not None else []
	share = change['share_of_affected']
	return (f'the control {name} changed too, in the direction of the affected area (impact '
	        f"{', '.join(size) or format(control['impact'], '+.3g')}"
	        f'; the mean of its first year changed {share:.0f} % as much as that of the affected area; one-sided p '
	        f"{change['p_value']:.2f} against its {change['reference_years']} reference years): the "
	        'disturbance, or the weather, may have reached it. If it was the disturbance (a storm, a drought, a frost), '
	        + ('its pixels are not a distribution without it, and beyond_null leaves out affected pixels'
	           if of_map else 'the difference affected - control underestimates the impact')
	        + '; give a control farther away, of the same vegetation, that it did not reach')


# The metrics of each pixel of a stack of yearly images (services.recovery_map): the bands of its GeoTIFF
PIXEL_BANDS = ['reference_median', 'reference_mad', 'S95', 'impact', 'impact_pct', 'impact_mad', 'direction',
               'DIT_years', 'RRT_years', 'RET_years', 'recovered_pct', 'n_years', 'n_reference']


NULL_PERCENTILES = (2.5, 97.5)  # the impact of the control pixels between which an impact is not beyond them


def null_of_control(bands, affected, control):
	"""The metrics of pixel_metrics BANDS ({band: array}) of the pixels of the affected area (the mask AFFECTED) and,
	from those of the CONTROL (pixels without the disturbance), their distribution without it: (the bands of the
	affected area only, with the band beyond_null: 1 where the impact is outside the NULL_PERCENTILES of that of the
	control, 0 inside, NaN without impact; the summary {pixels, recovered_share (with an RRT, of those whose reference can tell it: with an impact_mad), RRT_p50, RRT_p90,
	impact_p2_5, impact_p97_5, impact_pct_p2_5, impact_pct_p97_5}, or None without control pixels with an impact)."""
	have = control & np.isfinite(bands['impact'])
	out = {b: np.where(affected, v, np.nan) for b, v in bands.items()}
	if not have.any():
		out['beyond_null'] = np.full(affected.shape, np.nan)
		return out, None
	lo, hi = np.percentile(bands['impact'][have], NULL_PERCENTILES)
	impact = out['impact']
	with np.errstate(invalid='ignore'):
		out['beyond_null'] = np.where(np.isfinite(impact), ((impact < lo) | (impact > hi)).astype(float), np.nan)
	rrt = bands['RRT_years'][have & np.isfinite(bands['impact_mad'])]  # with a reference that can tell it
	back = rrt[np.isfinite(rrt)]
	pct = bands['impact_pct'][have]
	pct = pct[np.isfinite(pct)]

	def q(v, p):
		return float(np.percentile(v, p)) if len(v) else None
	null = {'pixels': int(have.sum()), 'recovered_share': float(np.isfinite(rrt).mean()) if len(rrt) else None, 'RRT_p50': q(back, 50),
	        'RRT_p90': q(back, 90), 'impact_p2_5': float(lo), 'impact_p97_5': float(hi),
	        'impact_pct_p2_5': q(pct, 2.5), 'impact_pct_p97_5': q(pct, 97.5)}
	return out, null


PIXELS_AT_ONCE = 100_000  # pixels of pixel_metrics at a time: some arrays of pixels x years of float64 in memory


def _round(values, digits):
	"""VALUES (an array) rounded as round() of Python (to the nearest decimal of their exact value), NaN kept."""
	out = np.full(values.shape, np.nan)
	ok = np.isfinite(values)
	out[ok] = [round(float(v), digits) for v in values[ok]]
	return out


def _first(cond):
	"""The index of the first True of each row of COND (pixels x steps), and whether there is one."""
	return np.argmax(cond, axis=1), cond.any(axis=1)


def _group_metrics(y, seen, dates, event, reference_years, equilibrium, season=None):
	"""The bands of pixel_metrics of the pixels Y (pixels x steps: their years DATES, from the first to the last year
	with a value of all of them, the gaps filled), as metrics computes them, step by step, for an annual series (one
	value per year, without seasonality; its trend the running median of 3 years), on all the pixels at once:
	{band: array of the pixels}, or None where none of them has a value in the first year after the event. SEEN (as Y): the
	values that are not filled, the only ones of the reference and of the first year after the event (metrics, OBSERVED)."""
	n, steps = y.shape
	d = np.array(dates)
	pre, post, year1 = annual_masks(list(dates), event, reference_years, season)
	if not year1.any() or not pre.any():
		return None
	padded = np.pad(y, ((0, 0), (1, 1)), constant_values=np.nan)
	trend = np.nanmedian(np.stack([padded[:, :-2], padded[:, 1:-1], padded[:, 2:]]), axis=0)  # _rolling_median(y, 3)
	real = np.where(seen, y, np.nan)
	whole = bool(seen[:, pre | year1].all())  # the functions for NaN are slower
	median, percentile = (np.median, np.percentile) if whole else (np.nanmedian, np.nanpercentile)
	with warnings.catch_warnings():  # the pixels without any value in them: NaN
		warnings.simplefilter('ignore', RuntimeWarning)
		med = median(real[:, pre], axis=1)
		mad = median(np.abs(real[:, pre] - med[:, None]), axis=1)
		first = real[:, year1]
		p95, p05 = percentile(first, 95, axis=1), percentile(first, 5, axis=1)
		sign = np.where(median(first, axis=1) < med, -1, 1)
	extreme = np.where(sign < 0, p05, p95)
	with np.errstate(divide='ignore', invalid='ignore'):
		pct = np.where(np.abs(med) > 1e-9, 100 * (extreme - med) / np.abs(med), np.nan)
		# reference_reason: a reference that cannot tell a recovery
		able = (seen[:, pre].sum(axis=1) >= LEAST_REFERENCE) & (mad > NO_MAD * np.abs(y).max(axis=1))
		in_mad = np.where(able, (extreme - med) / mad, np.nan)
	out = {'reference_median': med, 'reference_mad': mad, 'S95': extreme - med, 'impact': extreme - med,
	       'impact_pct': _round(pct, 1), 'impact_mad': _round(in_mad, 2), 'direction': sign.astype(float)}
	since = np.array([years_between(event, x) for x in dates])  # the years from the event to each date
	# tINF: the first step after the event whose distance from the median is at least that of its neighbours, with a
	# step after it
	idx = np.where(post)[0]
	away = (trend[:, idx] - med[:, None]) * sign[:, None]
	peak = np.zeros(away.shape, dtype=bool)
	if away.shape[1] > 1:
		peak[:, :-1] = away[:, :-1] >= away[:, 1:]
		peak[:, 1:-1] &= away[:, 1:-1] >= away[:, :-2]
	k, has = _first(peak)
	tinf = np.where(has, idx[k], -1)
	out['DIT_years'] = np.where(has, since[np.maximum(tinf, 0)], np.nan)
	at = np.arange(steps)[None, :]
	after = has[:, None] & (at >= tinf[:, None])
	# tREF: the trend and the value (the running median of one year) inside the reference interval
	lo, hi = (med - mad)[:, None], (med + mad)[:, None]
	k, back = _first(able[:, None] & after & (lo <= trend) & (trend <= hi) & (lo <= y) & (y <= hi))
	out['RRT_years'] = np.where(back, since[k], np.nan)
	# tEQ: the second of two changes in a row, from tINF, below EQUILIBRIUM of the value before
	if steps > 2:
		rate = np.abs(np.diff(y, axis=1)) / np.maximum(np.abs(y[:, :-1]), 1e-9)
		calm = (rate[:, :-1] < equilibrium) & (rate[:, 1:] < equilibrium) & after[:, :steps - 2]
		k, eq = _first(calm)
		out['RET_years'] = np.where(eq, since[np.minimum(k + 1, steps - 1)], np.nan)
	else:
		out['RET_years'] = np.full(n, np.nan)
	# the share of the loss recovered in the last year (its value), from tINF on
	loss = extreme - med
	with np.errstate(divide='ignore', invalid='ignore'):
		rec = 100 * (1 - (np.median(y[:, d > add_years(d[-1], -1)], axis=1) - med) / loss)
	out['recovered_pct'] = _round(np.where(has & able & ~little_impact(loss, mad), rec, np.nan), 1)
	none = ~(seen[:, pre].any(axis=1) & seen[:, year1].any(axis=1))
	return out if not none.any() else {b: np.where(none, np.nan, v) for b, v in out.items()}


def pixel_metrics(stack, years, event, reference_years=REFERENCE_YEARS, equilibrium=EQUILIBRIUM, progress=None,
                  season=None):
	"""The metrics of Marcos et al. (2023) of each pixel of STACK (an array of yearly values: years x rows x columns, NaN
	without value) of the YEARS, as of_series computes them for an annual series (metrics with a step of one value per
	year, dated on 1 July, its gaps filled by linear interpolation): {band of PIXEL_BANDS: array rows x columns} (NaN where
	the pixel has no reference, no year after the event or fewer than 3 years with a value; direction -1 for a decrease,
	1 for an increase; RRT and RET NaN where they did not happen; impact_mad, RRT and recovered_pct NaN where the
	reference cannot tell them, see reference_reason: n_reference, its years with a value, says where). With NumPy, PIXELS_AT_ONCE pixels at a time (the
	memory: some arrays of pixels x years) and, among them, those with the same first and last year with a value at
	once (their series are as long). PROGRESS(done, total, 'groups of pixels') after each PIXELS_AT_ONCE. The reference
	and the first year after the event have only years with a value, not filled (without the first year, no metrics), and are
	those of the windows of the years (the calendar year, or SEASON): the year
	whose window holds the event is in neither (see annual_masks)."""
	stack = np.asarray(stack, dtype=float)
	n_years, rows, cols = stack.shape
	dates = [dt.date(int(y), 7, 1) for y in years]
	flat = stack.reshape(n_years, -1)
	out = {b: np.full(rows * cols, np.nan) for b in PIXEL_BANDS}
	chunks = range(0, rows * cols, PIXELS_AT_ONCE)
	for done, k in enumerate(chunks, 1):
		part = slice(k, k + PIXELS_AT_ONCE)
		for band, values in _chunk_metrics(flat[:, part].T, dates, event, reference_years, equilibrium, season).items():
			out[band][part] = values
		if progress:
			progress(done, len(chunks), 'groups of pixels')
	return {b: v.reshape(rows, cols) for b, v in out.items()}


def _chunk_metrics(y, dates, event, reference_years, equilibrium, season=None):
	"""The bands of pixel_metrics of the pixels Y (pixels x years of DATES, NaN without value): {band: array of the
	pixels}."""
	n_years = y.shape[1]
	pre, post, _ = annual_masks(list(dates), event, reference_years, season)
	have = np.isfinite(y)
	count = have.sum(axis=1)
	out = {b: np.full(len(y), np.nan) for b in PIXEL_BANDS}
	out['n_years'][count > 0] = count[count > 0]  # outside the region, no value: NoData
	out['n_reference'][count > 0] = (have & pre).sum(axis=1)[count > 0]
	ok = (have & pre).any(axis=1) & (have & post).any(axis=1) & (count >= 3)
	at = np.arange(n_years)
	first = np.where(have, at, n_years).min(axis=1)
	last = np.where(have, at, -1).max(axis=1)
	# the gaps filled by linear interpolation between the years with a value around them, in the order of the operations
	# of np.interp (the slope times the distance, plus the value before), so that the values are the same to the last bit
	before = np.maximum.accumulate(np.where(have, at, -1), axis=1)
	behind = np.minimum.accumulate(np.where(have, at, n_years)[:, ::-1], axis=1)[:, ::-1]
	pix = np.arange(len(y))[:, None]
	a, b = y[pix, np.clip(before, 0, n_years - 1)], y[pix, np.clip(behind, 0, n_years - 1)]
	with np.errstate(divide='ignore', invalid='ignore'):
		filled = np.where(have, y, np.where(behind > before, (b - a) / (behind - before) * (at - before) + a, a))
	for f, l in sorted({(f, l) for f, l in zip(first[ok].tolist(), last[ok].tolist())}):
		mine = np.where(ok & (first == f) & (last == l))[0]
		got = _group_metrics(filled[mine, f:l + 1], have[mine, f:l + 1], dates[f:l + 1], event, reference_years, equilibrium, season)
		if got is not None:
			for band, values in got.items():
				out[band][mine] = values
	return out
