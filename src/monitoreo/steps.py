"""The maps of each step of a result: its years, months or periods of 16 days, or the parts of the year of a trend.
The assistant offers them in its page and the QGIS plugin in the windows of its results: only the steps with images of
the data (see monitoreo.coverage), as the tools refuse the map of a step without them."""

import datetime as dt

from . import composite
from .publish import MONTHS, period_text

PERIOD_MAP = ('time_series', 'region_stats', 'compare_series', 'trend_table', 'area_by_class')  # with the map of their period
VARIABLE_MAPS = ('map_layer', 'rgb_map')  # maps of a variable: of its values, or of the true colour of its images
COMPARISONS = ('compare_series', 'compare_map')  # of two periods: with the map of each one (see period_steps)
MAX_MAP_STEPS = 400  # maps of the steps of a result that are offered (the last ones)
UNITS = {'annual': 'years', 'monthly': 'months', '16-day': '16-day periods'}


def without_images(args):
	"""A function of the first and last day (ISO) of a step that tells whether the data of ARGS have no images then,
	so that its map would be refused (coverage.refused: a step before their first image, in a gap between their
	collections or after today); None if their dates are not known (they are checked when the map is made)."""
	from . import assets, catalog, coverage
	try:
		if args.get('variable'):
			entry, data = catalog.find(args['variable'], args.get('sensor'), args.get('collection'), args.get('ref')), {}
		elif args.get('collection'):
			entry, data = None, {'collection': assets.normalize(args['collection'])}
		else:
			return None
	except (ValueError, KeyError, TypeError):
		return None
	return lambda first, last: bool(coverage.refused(dict(data, period=[first, last]), entry))


def period_steps(args):
	"""The maps of the two whole periods of a comparison of ARGS: [{'key': 'reference' or 'other', 'label', 'start',
	'end', 'whole': True}], the reference one first; [] without its two periods."""
	if not all(args.get(k) for k in ('start', 'end', 'other_start', 'other_end')):
		return []
	return [{'key': key, 'label': f'{name} period ({period_text(first, last)})', 'start': first, 'end': last, 'whole': True}
	        for key, name, first, last in (('reference', 'Reference', args['start'][:10], args['end'][:10]),
	                                       ('other', 'Compared', args['other_start'][:10], args['other_end'][:10]))]


def map_steps(tool, args):
	"""[{'key', 'label', 'start', 'end'}] of the maps of each step of a result: its years, months or periods of 16
	days (its step, or the temporal aggregation of its map; years for a whole period), with its season, but those
	without images of its data (e.g. 2016 for Sentinel-2, whose images start in 2017, or the months after today). []
	if it is not a map of a variable (map_layer, or rgb_map: the true colour of its images) nor a result over regions,
	or if it has only one step. Those of a trend are its parts of the year (the trend of each month or 16 days, key
	'part:N'). Those of a comparison of two periods: of compare_series, whose map is that of the compared period, the
	whole reference period and the steps of both periods, by date; of compare_map, whose map is the difference, the two
	whole periods (see period_steps)."""
	if tool == 'compare_map':
		return period_steps(args)
	if tool in ('trend_table', 'trend_map'):
		n = {'monthly': 12, '16-day': 23}.get(args.get('step'), 0)
		return [{'key': f'part:{p}', 'label': f'Trend of {MONTHS[p - 1]}' if n == 12 else
		         f'Trend of 16-day period {p}', 'part': p} for p in range(1, n + 1)]
	if tool == 'area_by_class':  # the map of its classes: of each step, or of each year of the changes of a land cover map
		if args.get('landcover') and args.get('other_year') not in (None, ''):
			return [{'key': f'year:{y}', 'label': str(y), 'year': int(y)} for y in (args.get('year'), args['other_year']) if y]
		if not args.get('breaks') or not args.get('step'):
			return []
	if tool not in PERIOD_MAP + VARIABLE_MAPS or not args.get('start') or not args.get('end'):
		return []
	unit = args.get('temporal') if tool in VARIABLE_MAPS + ('region_stats',) else args.get('step')
	unit = 'monthly' if unit == 'daily' else unit if unit in UNITS else 'annual'
	both = period_steps(args) if tool == 'compare_series' else []
	try:  # the periods of a comparison may overlap: each window once
		wins = sorted({win for first, last in ([(s['start'], s['end']) for s in both] or
		                                       [(args['start'][:10], args['end'][:10])])
		               for win in composite.windows((first, last), args.get('season'))})
	except (ValueError, TypeError):
		return []
	parts = [(ws, we) for _, ws, we in wins] if unit == 'annual' else \
	        [(bs, be) for win in wins for _, bs, be in composite.bins(win, unit)]
	parts = sorted(set(parts))
	empty = without_images(args)
	if empty:  # their maps would be refused (and Play of the assistant would stop at them)
		parts = [(a, b) for a, b in parts if not empty(a.isoformat(), (b - dt.timedelta(days=1)).isoformat())]
	steps = []
	for first, after in parts[-MAX_MAP_STEPS:]:
		last = after - dt.timedelta(days=1)
		label = composite.step_name(first, unit, args.get('season')) if unit == 'annual' and (
			first.year == last.year or composite.crosses_year(args.get('season'))) else \
		        f'{MONTHS[first.month - 1][:3]} {first.year}' if unit == 'monthly' else \
		        period_text(first.isoformat(), last.isoformat())
		steps.append({'key': f'{first.isoformat()}/{last.isoformat()}', 'label': label, 'start': first.isoformat(),
		              'end': last.isoformat()})
	return both[:1] + steps if len(steps) > 1 else both[:1]
