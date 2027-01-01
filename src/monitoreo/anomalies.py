"""Standardized anomalies (z) of a time series against a reference period, and their episodes, without Earth Engine.

The z of each step (a day, a month, 16 days or a year) is its value minus the mean of the same part of the year (that
month, those 16 days; the year, in an annual series; for a day, the days within DAY_WINDOW days of the same date, as
one day of each year is too few and too often cloudy: its standard deviation is then that of those days, within and
between years, and its reference_n their number) in the years of the REFERENCE period, divided by their standard deviation
(sample, n - 1): how many standard deviations of the usual variation between years the step is above (z > 0) or below
(z < 0) the usual value of that time of the year. A part of the year needs at least MIN_YEARS values in the reference;
with fewer, or with no variation between them, its z has no value.

An episode is a run of consecutive steps with z at or beyond the THRESHOLD of the same sign (at most -THRESHOLD, a
negative episode, e.g. a drought or a defoliation; at least THRESHOLD, a positive one): its first and last step, its
number of steps, its peak (the most extreme z), its intensity (the sum of its z) and its mean z. A step without a z
(no image, too few reference years) ends an episode, and so does a gap between two steps (the months outside a
season: GAP_DAYS).

The parts of the year are those of the profiles (timeseries._part_of): with a season, the 16-day periods start on its
first day each year. A season across the new year makes the first and last years of a period partial (e.g. reference
2018-2020 with a season from November to March: January-March 2018, two whole seasons and November-December 2020):
their values count as those of their years; give a reference that starts and ends with the season.

How unusual a z is depends on the number n of reference values of its part of the year: their mean and standard
deviation are estimates. Without any change (independent, normal values), the z of a step outside the reference is
sqrt(1 + 1/n) times a Student's t with n - 1 degrees of freedom, so that |z| >= 1.5 happens in 32 % of the steps with
3 reference years, 19 % with 10 and 13 % with many (the normal distribution); and a step inside the reference is part
of its own mean and standard deviation, so that its |z| cannot exceed (n - 1) / sqrt(n) (1.15 with 3 years: below
the default threshold, those steps are never anomalous). So each step also gets:
  p_value       the two-sided probability of a value at least as far from the reference mean without any change, of
                the predictive t of the value, (value - mean) / (sd sqrt(1 + 1/n)), with n - 1 degrees of freedom
                (p_value); a step inside the reference is left out of it (leave-one-out: n - 1 values, n - 2
                degrees of freedom). None for a daily step, whose reference days are within and between years.
  in_reference  whether the step is inside the reference period
and the summary of each feature, reference_n_min (the fewest reference values of a part of the year with z),
steps_in_reference and false_alarm (the expected share of the steps outside the reference with |z| >= THRESHOLD
without any change, with reference_n_min values: see false_alarm). The answers warn (warnings_of) of a reference of
fewer than FEW_YEARS years and of steps whose z the reference bounds below the threshold.

References: the standardized anomaly (z-score) of a variable against its reference years, as in the anomalies of
recovery_metrics (Marcos et al. 2023, https://doi.org/10.1016/j.rse.2022.113441).
"""

import datetime as dt
import math

import numpy as np

STEPS = ('daily', 'monthly', '16-day', 'annual')
DAY_WINDOW = 7  # a daily step: its reference, the days within these days of the same date (15 days a year)
THRESHOLD = 1.5  # |z| from which a step is anomalous (as the default of the episodes)
MIN_YEARS = 3  # the values of the reference years that a part of the year needs for its z
FEW_YEARS = 10  # fewer reference years than these: a warning, as their mean and standard deviation are unsure


def _date(x):
	if isinstance(x, dt.date):
		return x if not isinstance(x, dt.datetime) else x.date()
	return dt.date.fromisoformat(str(x)[:10])


def _year(x):
	"""The year that X is (2001, '2001', or 2001.0 as R writes it), or None if it is something else."""
	if isinstance(x, float) and x.is_integer():
		x = int(x)
	text = '' if isinstance(x, bool) else str(x).strip()
	return int(text) if len(text) == 4 and text.isascii() and text.isdigit() and int(text) else None


def reference_days(reference):
	"""The first and the last day (dates) of the REFERENCE period, two dates or two years ([2001, 2020] is from
	2001-01-01 to 2020-12-31); ValueError, with what was given, if it is neither."""
	given = list(reference) if isinstance(reference, (list, tuple)) else [reference]
	try:
		first, last = given
		years = _year(first), _year(last)
		return (dt.date(years[0], 1, 1) if years[0] else _date(first),
		        dt.date(years[1], 12, 31) if years[1] else _date(last))
	except (TypeError, ValueError):
		raise ValueError('reference is the reference period, [first day, last day] (YYYY-MM-DD) or two years, not '
		                 + ', '.join(f'"{x}"' for x in given)) from None


def check(step, start, end, reference=None, threshold=THRESHOLD, min_years=MIN_YEARS):
	"""(step, reference (first, last day as dates), threshold, min_years) after checking them without Earth Engine;
	REFERENCE (two dates or two years, see reference_days) None is the whole period START to END, and one that begins
	before START needs the series from its first day (extended). ValueError otherwise."""
	if step not in STEPS:
		raise ValueError(f"step of the anomalies: {', '.join(STEPS)}, not {step!r}")
	try:
		first, last = _date(start), _date(end)
	except (TypeError, ValueError):
		raise ValueError('give the period: start and end, YYYY-MM-DD') from None
	if reference is None:
		ref = (first, last)
	else:
		ref = reference_days(reference)
		if ref[0] > ref[1]:
			raise ValueError('reference: its first day is after its last day')
		if ref[1] > last:
			raise ValueError(f'the reference period {ref[0]} / {ref[1]} must end inside the period {first} / {last}, as the '
			                 f'series must cover it: give an end of {ref[1]} or later')
	try:
		threshold = float(threshold)
	except (TypeError, ValueError):
		threshold = math.nan
	if not threshold > 0 or math.isinf(threshold):
		raise ValueError(f'threshold is the |z| of an anomalous step, a number above 0, not {threshold!r}')
	try:
		min_years = int(min_years)
	except (TypeError, ValueError):
		min_years = 0
	if min_years < 2:
		raise ValueError('min_years: at least 2 reference years (a standard deviation needs two values)')
	if ref[1].year - ref[0].year + 1 < min_years:
		raise ValueError(f'the reference period {ref[0]} / {ref[1]} has fewer than {min_years} years (min_years): '
		                 'give a longer one')
	return step, ref, threshold, min_years


def _first_day(start, season):
	"""The first day of the series of a period from START with SEASON (composite.windows), a date: that of its first season, or
	START in the middle of one or without SEASON."""
	from . import composite
	return composite.windows((start, dt.date(start.year + 2, 12, 31)), season)[0][1]


def extended(start, reference, season=None):
	"""The text of the note of a REFERENCE ([first, last day], of check) that begins before the START of the period: the
	series begins with it. None otherwise, also if no day of SEASON is between both: from 1 January or from 1 June, the
	first summer is the same."""
	first = _date(start)
	if reference[0] >= first or _first_day(reference[0], season) == _first_day(first, season):
		return None
	return (f'the reference starts before the period ({first}), so the series starts on {reference[0]}: its steps and '
	        'episodes before the period are in the result too (in_reference says which steps are of the reference)')


def strongest_first(episodes):
	"""The positions of EPISODES (of of_series) from the strongest one: that of the greatest intensity, the sum of its z,
	which counts how long it lasted; its peak alone puts a short episode before a long one almost as extreme."""
	return sorted(range(len(episodes)), key=lambda i: -abs(episodes[i].get('intensity') or 0))


def part(date, step, wins=(), season=None):
	"""The part of the year of DATE, the first day of a step of STEP: as the profiles by day of the year (see
	timeseries._part_of: the month, or the part of a month split by a SEASON that starts and ends in it; the 16-day
	period from the start of its window of WINS, composite.windows, so that leap years and seasons keep their periods),
	or 0 in an annual series."""
	if step == 'annual':
		return 0
	from . import timeseries
	return timeseries._part_of(date, step, list(wins), season)


GAP_DAYS = {'daily': 3, 'monthly': 45, '16-day': 24, 'annual': 400}  # daily: up to 2 cloudy days inside an episode  # more days between two steps: not consecutive (an off-season)


def of_series(rows, step, reference, threshold=THRESHOLD, min_years=MIN_YEARS, wins=(), season=None):
	"""The anomalies of the time series ROWS of one feature ([{'date', 'value', ...}], sorted or not), whose parts of
	the year come from the windows WINS of its period and its SEASON (see part): {'rows':
	[{date, value, part, reference_mean, reference_std, reference_n, z, p_value, in_reference, coverage (that of ROWS), and low_coverage in those that have it}],
	'episodes': [{sign, start, end, steps,
	peak, intensity, mean_z}], 'summary': {steps, steps_with_z, negative_steps, positive_steps, episodes,
	negative_episodes, positive_episodes, longest_steps, most_intense}}."""
	pts = sorted(((_date(r['date']), r.get('value')) for r in rows), key=lambda p: p[0])
	covers = {_date(r['date']): r.get('coverage') for r in rows}
	less = {_date(r['date']) for r in rows if r.get('low_coverage')}
	first, last = reference
	ref = {}
	for d, v in pts:
		if first <= d <= last and v is not None and math.isfinite(float(v)):
			ref.setdefault(part(d, step, wins, season), []).append(float(v))
	if step == 'daily':  # the days of the reference within DAY_WINDOW days of the same date (see _daily_reference)
		ref = _daily_reference(pts, first, last, {part(d, step, wins, season) for d, _ in pts})
	stats, values = {}, {}
	for k, vals in ref.items():
		years = len({y for y, _ in vals}) if step == 'daily' else len(vals)
		vals = [v for _, v in vals] if step == 'daily' else vals
		if years >= min_years and len(vals) >= 2:
			a = np.array(vals)
			sd = float(np.std(a, ddof=1))
			stats[k] = (float(a.mean()), sd, len(vals))
			values[k] = vals
	out = []
	for d, v in pts:
		k = part(d, step, wins, season)
		mean, sd, n = stats.get(k, (None, None, len(ref.get(k, []))))
		z = p = None
		inside = first <= d <= last
		if v is not None and math.isfinite(float(v)) and mean is not None and sd and sd > 0:
			z = (float(v) - mean) / sd
			if step != 'daily':
				p = p_value(float(v), values[k], inside)
		out.append({'date': d.isoformat(), 'value': v, 'part': k, 'reference_mean': mean, 'reference_std': sd,
		            'reference_n': n, 'z': z, 'p_value': p, 'in_reference': inside,
		            'coverage': covers[d], **({'low_coverage': 1} if d in less else {})})
	episodes = _episodes(out, threshold, step)
	neg = [e for e in episodes if e['sign'] == 'negative']
	pos = [e for e in episodes if e['sign'] == 'positive']
	summary = {'steps': len(out), 'steps_with_z': sum(r['z'] is not None for r in out),
	           'negative_steps': sum(r['z'] is not None and r['z'] <= -threshold for r in out),
	           'positive_steps': sum(r['z'] is not None and r['z'] >= threshold for r in out),
	           'episodes': len(episodes), 'negative_episodes': len(neg), 'positive_episodes': len(pos),
	           'longest_steps': max((e['steps'] for e in episodes), default=0),
	           'most_intense': max(episodes, key=lambda e: abs(e['intensity']))['start'] if episodes else None}
	ns = [r['reference_n'] for r in out if r['z'] is not None]
	summary['reference_n_min'] = min(ns) if ns else None
	summary['reference_n_max'] = max(ns) if ns else None
	summary['steps_in_reference'] = sum(r['z'] is not None and r['in_reference'] for r in out)
	summary['false_alarm'] = (round(false_alarm(threshold, min(ns)), 4) if ns and step != 'daily' else None)
	return {'rows': out, 'episodes': episodes, 'summary': summary}


def p_value(value, reference, inside):
	"""The two-sided probability of a value at least as far from the reference mean as VALUE, without any change (the
	values of the reference years REFERENCE and VALUE independent and normal): the predictive t of VALUE,
	(value - m) / (s sqrt(1 + 1/n)), with n - 1 degrees of freedom (m, s: mean and sample standard deviation of the n
	values). A step INSIDE the reference is one of its values: it is left out of them (leave-one-out), so that it is not
	part of its own mean, and the test has n - 2 degrees of freedom. None with too few values (or none that vary)."""
	vals = list(reference)
	if inside:
		for i, x in enumerate(vals):
			if x == value:
				del vals[i]
				break
	n = len(vals)
	if n < 2:
		return None
	m = sum(vals) / n
	sd = math.sqrt(sum((x - m) ** 2 for x in vals) / (n - 1))
	if not sd > 0:
		return None
	from .trends import student_p
	return student_p((value - m) / (sd * math.sqrt(1 + 1 / n)), n - 1)


def false_alarm(threshold, n):
	"""The expected share of the steps outside a reference of N years with |z| at or beyond THRESHOLD without any
	change (normal, independent values): (value - mean) / sd is sqrt(1 + 1/n) times a Student's t with n - 1 degrees of
	freedom, so P(|t| >= threshold / sqrt(1 + 1/n)); e.g. 32 % with 3 years and 19 % with 10 for |z| >= 1.5, 13 %
	with many years (the normal distribution)."""
	from .trends import student_p
	return student_p(threshold / math.sqrt(1 + 1 / n), n - 1)


def warnings_of(summary, step, threshold, reference):
	"""The warnings of the anomalies of the SUMMARY of each feature ({name: summary of of_series}) of STEP with
	THRESHOLD against REFERENCE ([first, last day]): a short reference (fewer than FEW_YEARS years), and the steps
	inside it, whose z it bounds (|z| <= (n - 1) / sqrt(n)), when every step is inside it (the reference by default,
	the whole period) or that bound is below THRESHOLD."""
	out = []
	ns = [s['reference_n_min'] for s in summary.values() if s.get('reference_n_min')]
	if not ns:
		return out
	n = min(ns)
	years = n if step != 'daily' else reference[1].year - reference[0].year + 1
	if years < FEW_YEARS:
		if step == 'daily':
			out.append(f'the reference has {years} years (fewer than {FEW_YEARS}): the mean and the standard deviation '
			           'of each day are unsure, and |z| reaches the threshold more often than without change')
		else:
			out.append(f'the reference has {n} values of some part of the year (fewer than {FEW_YEARS} years): their '
			           f'mean and standard deviation are unsure, so that about {100 * false_alarm(threshold, n):.0f} % of '
			           f'the steps outside it reach |z| >= {threshold:g} without any change '
			           f'({100 * math.erfc(threshold / math.sqrt(2)):.0f} % with many years); see p_value, and give a '
			           'longer reference if you can')
	bound = (n - 1) / math.sqrt(n)
	top = max(s.get('reference_n_max') or n for s in summary.values())  # the parts with most years
	top_bound = (top - 1) / math.sqrt(top)
	only_inside = all(s.get('steps_in_reference') == s.get('steps_with_z') for s in summary.values())
	if step != 'daily' and any(s.get('steps_in_reference') for s in summary.values()) and (
			only_inside or bound < threshold):
		text = (f'the steps inside the reference ({reference[0]} / {reference[1]}) are part of their own mean and '
		        f'standard deviation: with {n} years their |z| cannot exceed {bound:.2f}' +
		        (f' ({top_bound:.2f} with {top} years)' if top != n else ''))
		if top_bound < threshold:
			text += f', below the threshold {threshold:g}, so that none of them can be anomalous'
		elif bound < threshold:
			text += (f', below the threshold {threshold:g}, so that those of the parts of the year with few years '
			         'cannot be anomalous')
		out.append(text + '; their p_value leaves each one out of the reference. Give a reference before the years you '
		                  'study (reference) to compare them with it')
	return out


def _daily_reference(pts, first, last, parts):
	"""{'MM-DD': [(year, value)]}: for each calendar day of PARTS, the values of the points PTS [(date, value)] of the
	reference FIRST to LAST within DAY_WINDOW days of that date (across the new year), with their year."""
	vals = [(d, float(v)) for d, v in pts if first <= d <= last and v is not None and math.isfinite(float(v))]
	out = {}
	for k in parts:
		m, dd = int(k[:2]), int(k[3:])
		out[k] = []
		for d, v in vals:
			best = None
			for y in (d.year - 1, d.year, d.year + 1):  # the same date in the year before, that one and the next
				try:
					c = dt.date(y, m, dd)
				except ValueError:  # 29 February of a common year: the 28th
					c = dt.date(y, m, 28)
				gap = abs((d - c).days)
				best = gap if best is None else min(best, gap)
			if best <= DAY_WINDOW:
				out[k].append((d.year, v))
	return out


def _episodes(rows, threshold, step='monthly'):
	"""The runs of consecutive ROWS with z at or beyond THRESHOLD of the same sign (see the docstring): two steps more
	than GAP_DAYS apart (the months outside a season) are not consecutive."""
	out, run, sign = [], [], None

	def close():
		if run:
			zs = [r['z'] for r in run]
			peak = min(zs) if sign == 'negative' else max(zs)
			out.append({'sign': sign, 'start': run[0]['date'], 'end': run[-1]['date'], 'steps': len(run),
			            'peak': round(peak, 3), 'intensity': round(sum(zs), 3), 'mean_z': round(sum(zs) / len(zs), 3)})

	last = None
	for r in rows:
		if step == 'daily' and r['z'] is None:  # a cloudy day does not end an episode: a gap of GAP_DAYS does
			continue
		z = r['z']
		s = None if z is None else 'negative' if z <= -threshold else 'positive' if z >= threshold else None
		day = _date(r['date'])
		gap = last is not None and (day - last).days > GAP_DAYS.get(step, 45)
		last = day
		if s != sign or s is None or gap:
			close()
			run = []
		sign = s
		if s is not None:
			run.append(r)
	close()
	return out


def episode_map(episode, step, reference, season=None):
	"""The arguments of the map of the standardized anomaly on each pixel of an EPISODE (one of of_series, of STEP)
	against the years of REFERENCE ([first, last day]), for compare_map and download_comparison with z: the same days of
	the year (the season of the episode: its steps, from the first day of the first to the last day of the last, within
	the SEASON of the series; an annual step, the SEASON or the whole year), the mean of the years of the episode
	against those of the reference. Its values are those of each pixel, not those of the region (the spatial statistic
	of the series): the map shows where the episode was. None for an episode across the new year (its days are not
	those of one year: the map of each year), and for a reference of less than MIN_YEARS years (the map in z needs
	them). With an annual step and a season across the new year, the reference of the map is the whole seasons that
	start within REFERENCE, the last of which may end after its last day. A season that started before its first day is left
	out: the series, when it begins in it, does count that cut season (its reference_n may be one more). The steps of a
	daily episode are its days (the z of the series compares each with the days within DAY_WINDOW of it in the reference
	years: the map, only with the same days)."""
	from .composite import _md
	first, last = _date(episode['start']), _date(episode['end'])
	r0, r1 = _date(reference[0]), _date(reference[1])
	if r1.year - r0.year + 1 < MIN_YEARS:
		return None
	ref = [r0.isoformat(), r1.isoformat()]
	other = [f'{first.year}-01-01', f'{last.year}-12-31']
	if step == 'annual':
		days = tuple(season) if season else None
		if season and _md(2001, season[1]) < _md(2001, season[0]):  # across the new year: the seasons of its years
			started = lambda d: d.year if d >= _md(d.year, season[0]) else d.year - 1  # noqa: E731  the season of a day
			y0, y1 = r0.year if _md(r0.year, season[0]) >= r0 else r0.year + 1, started(r1)
			if y1 - y0 + 1 < MIN_YEARS:
				return None
			ends = lambda y: _md(y + 1, season[1]).isoformat()  # noqa: E731
			other = [first.isoformat(), ends(started(last))]  # the first step may start after its season, with the series
			ref = [_md(y0, season[0]).isoformat(), ends(y1)]
	else:
		if step == 'monthly':
			nxt = dt.date(last.year + (last.month == 12), last.month % 12 + 1, 1)
			last = nxt - dt.timedelta(days=1)
		elif step == '16-day':
			last = min(last + dt.timedelta(days=15), dt.date(last.year, 12, 31))
		if season and _md(2001, season[1]) >= _md(2001, season[0]):  # within the season of the series
			first, last = max(first, _md(first.year, season[0])), min(last, _md(last.year, season[1]))
		if first.year != last.year:
			return None
		days = (first.strftime('%m-%d'), last.strftime('%m-%d'))
		if days == ('01-01', '12-31'):
			days = None
	return {'start': ref[0], 'end': ref[1], 'other_start': other[0], 'other_end': other[1],
	        'season': list(days) if days else None, 'z': True}
