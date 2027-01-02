"""Where the values of a variable come from, and the dates of its images: the Earth Engine datasets of each variable,
named with their product level (e.g. COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))), and the
first and last dates of their images, from the copy of the index of the Earth Engine data catalog that MonitorEO keeps
(monitoreo.eecatalog), without Earth Engine.

Every period is checked before Earth Engine computes it (variable.specs calls check for each spec, also for those of
the conditions of where, whose warnings say so, and of the recipes): a period that ends before the first image of its
data, falls in a gap between its collections or begins after today is an error (ValueError); one that begins before the
first image, or ends (or even begins) after the last image of data that ended in the copy of the index (e.g.
IDAHO_EPSCOR/TERRACLIMATE, which Earth Engine may extend after that copy), gives a warning, in the answer of the
services ('warnings') and as a Python warning (DataDatesWarning). The answers also say which data their values come
from ('data_source'), and their charts say it in a line «Data: ...».

A variable of Landsat that is not harmonized (it cannot be, as the NDSI, or quality harmonize is false; see
sensors.no_harmonize) whose values in a call come from Landsat 5 or 7 (TM, ETM+) and from Landsat 8 or 9 (OLI), in
one period with images of both (one that crosses 2013, or any after it with Landsat 7 after 2003) or in two periods
of a comparison, one before and one after, gives a warning too (LandsatSensorsWarning, see sensors_warning): part of a
change or a trend may come from the sensor. Not for the counts of images (metric count).

The dates are those of the copy of the index (eecatalog.load()['downloaded']), which its maintainers refresh at each
release (python -m monitoreo.eecatalog): a collection that goes on has no last date. The Landsat of the catalog
(LANDSAT) is Landsat 5, 7 (only until 2003-05-31, see sensors.LANDSAT), 8 and 9, so its images have a gap between
the last of Landsat 5 and the first of Landsat 8, except with quality landsat7 (Landsat 7 until its last image, see
sensors.LANDSAT7), which fills it. The data of Earth Engine given by their ID (collection=) have the
dates of their record of the index, if they have one (else no date is checked: asking Earth Engine would cost a call
for each one), their last image the day before the end of its extent (that of a yearly collection is the end of its
last year: ESA/WorldCover/v200, of 2021, ends on 2022-01-01); the fixed layers (elevation, slope, an image) have no
dates.

dates(entry) gives the first and last day of the images of a variable of the catalog (e.g. to limit the period of a
form to them), refused whether a period has no images (e.g. to offer only the maps of the steps that have them), and
of_entry and of_asset what a chart says of its data.
"""

import contextlib
import contextvars
import datetime as dt
import math
import re
import warnings

LANDSAT = 'LANDSAT'  # the collection of the catalog with Landsat 5, 7, 8 and 9 (sensors.LANDSAT)
# the product level in the subtitle of a title of the Earth Engine data catalog, e.g. 'Level-2A (SR)', 'Level-1C (TOA)'
LEVEL = re.compile(r'\bLevel[- ]?\d[A-Za-z0-9]*(?: \([A-Za-z]+\))?')
LONG_TITLE = 70  # characters: a longer title is shortened to the part before its subtitle (see title)
STEP_DAYS = {'daily': 1, 'monthly': 31, 'yearly': 366, 'annual': 366}  # the days that an image of each 'tr' covers
WHOLE_SUM = 0.95  # a sum with a smaller fraction of its images on each pixel is incomplete (see mark_partial): a convention
WHOLE_IMAGES = 0.8  # another metric with a smaller fraction of the images of its step has a gap (see thin): a convention
CUT_DAYS = 5  # the days that a period takes from a year to leave its mean out (WMO-No. 1203, 4.4.1: 5 consecutive ones)
# the sensors, and the collection of swaths, whose number of images changes with the satellites in orbit, the latitude and
# the clouds: a step with fewer of them has no gap for that (see dates_of_images)
ALL_IMAGES = 10 ** 9  # more images than a step has: none is enough (least_of_map)
IRREGULAR = ('Landsat', 'Sentinel-2', 'ECOSTRESS', 'MODIS/061/MCD19A2_GRANULES')
# A step with data on a smaller fraction of a region than this, of the pixels that its best step sees, is that of a part of the
# region: the anomalies, the trend tables, the comparisons and the recovery leave it out unless min_coverage says another
# thing (see seen_in_part). In July and August of 2008 a single image of Landsat 5 saw 49 % of the forests of the Sierra de Baza, its
# wettest part: a dry year (z = -1.3 with all of it) came out as a wet one (+0.7). A convention, not a test
MIN_COVERAGE = 0.8
PART_NAMED = 6  # the steps that its warning names, those of the smallest coverage; the others are in partial_steps
LESS_COVERAGE = 0.5  # the min_coverage that the warning suggests when the analysis loses more than half of its steps (most_left_out)
# the coverage jumps at a date (jump) when all the steps left out are before it and the others after it, or the other way round, with
# steps of at least these different years on each side: by chance, one time in 10 with 3 and 3 independent years, and fewer with
# more (the months of a cloudy winter are not independent). A convention, not a test
JUMP_YEARS = 3
# A year or a season whose data, from the first day to the last one, take less than this fraction of its days is that of a part of
# them (days_in_part): the summer of 2011 of El Ejido has images of Landsat only on 19 and 28 June, before its roofs are whitened,
# so its albedo looks like a fall. A convention: in simulated summers, springs and years of 2014-2026 of Landsat in five places of
# Spain (albedo, NDVI and LST, leaving out dates at random), the error was the greatest with very few days and fell up to about 40 % of the
# days in the summers, and up to 50-60 % in the springs and the years. It tested the fraction of the step itself, not that of the best one
MIN_DAYS = 0.5
# and not in the seasons shorter than these days: with an image every 16 days, they have less than half of them between the first and
# the last one without missing any
SHORT_SEASON = 59
SATELLITES_OF = 200  # the steps in part, at most, whose images and satellites are asked to Earth Engine
LATE = 180  # days: the images of a step that ended before are not expected any more (ERA5-Land comes months later)
ASSET_STEP = 31  # days: the images of the data given by their ID may each cover up to a month (their step is unknown)


class DataDatesWarning(UserWarning):
	"""The period asked for begins before the first image of its data, or ends after the last image of data that
	ended: those days have no data (see check)."""


class LandsatSensorsWarning(DataDatesWarning):
	"""The values of a variable of Landsat that is not harmonized come from Landsat 5 or 7 and from Landsat 8 or 9 (see
	sensors_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class OrbitDriftWarning(DataDatesWarning):
	"""A trend, a comparison or the anomalies of the land surface temperature or of the cloud frequency of MODIS reach the
	years in which its satellite passes at another hour (see drift_warning): a DataDatesWarning, so that the tools show it
	with the warnings of the periods."""


class RecoveryReferenceWarning(DataDatesWarning):
	"""The reference of the recovery (recovery_metrics, or recovery_map on each pixel) is short: its interval median ± MAD
	is unsure (see services._short_reference): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class Landsat7Warning(DataDatesWarning):
	"""The values of a variable of Landsat come in part from images of Landsat 7 after the failure of its scan line
	corrector (2003-05-31, quality landsat7), with stripes without data (see landsat7_warning): a DataDatesWarning, so
	that the tools show it with the warnings of the periods."""


class FaultyScenesWarning(DataDatesWarning):
	"""The period of a variable of Landsat has days whose scenes of Landsat 5 are left out, as its shutter is in the images
	(see faulty_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class GapWarning(DataDatesWarning):
	"""Steps of a series, or years of a map, with a gap of the collection (see thin): a DataDatesWarning, so that the tools
	show it with the warnings of the periods."""


class PartialCoverageWarning(DataDatesWarning):
	"""Steps of a series with data on only a part of their region (see seen_in_part): a DataDatesWarning, so that the tools
	show it with the warnings of the periods."""


class BurntAreasWarning(DataDatesWarning):
	"""A search of the burnt areas of EFFIS did not cover all the years asked for (see perimeters.find_burnt_areas): a
	DataDatesWarning, so that the tools show it with the warnings of the periods."""


class BurnNoDataWarning(DataDatesWarning):
	"""The hectares of a burn severity are those of only a part of the region: the rest has no data (see fire.no_data_warning):
	a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class FewYearsWarning(DataDatesWarning):
	"""A map of a trend leaves out the pixels with a value in few years (see trends.few_years_text): a DataDatesWarning, so
	that the tools show it with the warnings of the periods."""


class PixelFilterWarning(DataDatesWarning):
	"""A pixel filter on removes what the variable measures (e.g. the snow filter for the NDSI: see
	sensors.conflicts): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class ValidAreaWarning(DataDatesWarning):
	"""A variable whose formula is calibrated only for some waters is computed outside them (the Chl-a of Sentinel-2: see
	services.valid_area_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class OpenWaterMeanWarning(DataDatesWarning):
	"""The values of a region are the mean or the median of the open-water NDWI, which is not the surface of its water (see
	open_water_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class LandInRegionWarning(DataDatesWarning):
	"""The land of a region in the values of an index of the water, the NDCI (see land_warning): a DataDatesWarning, so that
	the tools show it with the warnings of the periods."""


class TideWarning(DataDatesWarning):
	"""Part of a region is land that the tide can cover, in the images of Sentinel-2 or Landsat (see tide_warning), or the tide could not
	be taken out of the yearly values (monitoreo.tides): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class AnomalyReferenceWarning(DataDatesWarning):
	"""The reference of the standardized anomalies is short, or bounds the z of its own steps (see
	anomalies.warnings_of): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class CombinedKendallWarning(DataDatesWarning):
	"""The seasonal or regional Kendall test has few years, so its p corrected for the correlation is unsure (see
	trends.combined_warning), or combines series that do not share the trend (trends.homogeneity_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class SmallZonesWarning(DataDatesWarning):
	"""Zones of a trend table too small to be compared with the others (trends.small_zones_warning): a DataDatesWarning, so
	that the tools show it with the warnings of the period."""


class AutocorrelationWarning(DataDatesWarning):
	"""A trend is not significant when the test takes into account that each year depends on the one before (see
	trends.ar1_warning), or the test chosen does not mend that with few years (trends.test_warning): a DataDatesWarning, so
	that the tools show it with the warnings of the periods."""


class TrendChangeWarning(DataDatesWarning):
	"""The slope of a trend changes within the period, e.g. a rise that stopped years ago (see trends.change_warning): a
	DataDatesWarning, so that the tools show it with the warnings of the periods."""


class MetricWarning(DataDatesWarning):
	"""A trend depends on the metric of each year, the mean or the median (see trends.metric_warning), or that could not be
	checked: a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class FewPixelsWarning(DataDatesWarning):
	"""A region covers few pixels of coarse data, as those of the climate (see timeseries.few_pixels): a
	DataDatesWarning, so that the tools show it with the warnings of the periods."""


class DustWarning(DataDatesWarning):
	"""Steps of the aerosols of MODIS without data, or with few, where an episode of dust or smoke may be missing (see
	timeseries.dust_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class ControlBalanceWarning(DataDatesWarning):
	"""The pixels of the control ring differ from those of the affected area in a covariate (elevation, slope,
	northness: an |SMD| above control.SMD_LIMIT): a DataDatesWarning, so that the tools show it with the warnings of the
	periods."""


class ControlPixelsWarning(DataDatesWarning):
	"""The control ring has few pixels at the scale of the series, or a gap smaller than them (control.pixels_text,
	control.gap_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class ControlFiresWarning(DataDatesWarning):
	"""Other fires of EFFIS are inside the control ring, or were left out of it (control.fires_text): a
	DataDatesWarning, so that the tools show it with the warnings of the periods."""


class BreaksWarning(DataDatesWarning):
	"""The breaks of LandTrendr (services.breaks_map) are unsure: a short series, many pixels whose model has no
	vertex, or whose change starts at the first year with data (see monitoreo.breaks): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class NothingSignificantWarning(DataDatesWarning):
	"""A map with only its significant pixels (alpha or fdr) has none (see trends.nothing_text): a DataDatesWarning, so
	that the tools show it with the warnings of the periods."""


class SampleSizeWarning(DataDatesWarning):
	"""A class of the sample of the accuracy of a map (services.accuracy_sample) has fewer points than the minimum (see
	monitoreo.accuracy): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class DaysInPartWarning(DataDatesWarning):
	"""Years or seasons of a series with data on only a part of their days (see days_in_part): a DataDatesWarning, so that the
	tools show it with the warnings of the periods."""


class LowCoverageWarning(DataDatesWarning):
	"""The areas by class of a region of which a good part has no data (classes.low_coverage); a DataDatesWarning, so
	that the tools show it."""


class LandcoverMethodWarning(DataDatesWarning):
	"""The changes between two years of a land cover map mix changes on the ground with changes of its method (see
	classes.method_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


class PlaceboWarning(DataDatesWarning):
	"""The impact after the event is within those of null events, the same day of the years before it
	(recovery.placebo), or there are too few of them; a DataDatesWarning, so that the tools show it."""


class ControlFitWarning(DataDatesWarning):
	"""The difference affected - control has a trend before the event (recovery.pre_fit): the control did not follow
	the affected area, as a BACI design assumes; a DataDatesWarning, so that the tools show it with the warnings of the
	periods."""


class ControlChangeWarning(DataDatesWarning):
	"""The control changed too after the event, in the direction of the affected area (recovery.control_change): the
	disturbance may have reached it; a DataDatesWarning, so that the tools show it with the warnings of the periods."""


def filters_warning(entry, quality, condition=False):
	"""Warn (PixelFilterWarning, and in 'warnings' of the answer) of each pixel filter on, with QUALITY, that removes
	what the variable of the catalog ENTRY measures, with how to turn it off (CONDITION: that of a condition of where,
	whose own quality turns it off). The messages."""
	from . import sensors
	out = []
	for f in sensors.conflicts(entry, quality):
		if f == 'aerosols' and entry['index'] in sensors.MEASURES['water']:
			off = "give the condition quality {'aerosols': false}" if condition else (
				"quality {'aerosols': false} (command line: --no-aerosols; the QGIS plugin and the Earth Engine app turn it "
				'off themselves)')
			out.append(_warn(f"the aerosols filter, on, may remove much of the water that {entry['index']} measures: the "
			                 'quality band of Landsat 8 and 9 often flags open water as high aerosol, and that of Landsat 5 '
			                 f'and 7 does not, so a series may change in 2013 because of it. To keep it, turn it off: {off}',
			                 PixelFilterWarning))
			continue
		how = (f"give the condition quality {{'{f}': false}}" if condition else
		       f"quality {{'{f}': false}} (command line: --no-{f}; the QGIS plugin and the Earth Engine app turn it off "
		       'themselves)')
		out.append(_warn(f"the {f} filter, on, removes the pixels of what {entry['index']} measures ({f}): its values "
		                 f'leave them out. To keep them, turn it off: {how}', PixelFilterWarning))
	return out


_by_id = None  # (the copy of the index, its records by ID)


def _records():
	"""The records of the copy of the index of the Earth Engine data catalog by their ID (monitoreo.eecatalog)."""
	global _by_id
	from . import eecatalog
	snap = eecatalog.load()
	if _by_id is None or _by_id[0] is not snap:  # also after a new copy (eecatalog.update)
		_by_id = (snap, {d['id']: d for d in snap['datasets']})
	return _by_id[1]


def checked():
	"""The day of the copy of the index of the Earth Engine data catalog whose dates the tools use (YYYY-MM-DD)."""
	from . import eecatalog
	return eecatalog.load().get('downloaded')


def short_title(title):
	"""TITLE of a dataset of the Earth Engine data catalog, short for a chart: without the subtitle after ': ' when it
	has the product level ('Harmonized Sentinel-2 MSI: MultiSpectral Instrument, Level-2A (SR)' is 'Harmonized
	Sentinel-2 MSI, Level-2A (SR)') or when the title is longer than LONG_TITLE characters ('TerraClimate: Monthly
	Climate and ...' is 'TerraClimate'); else as it is."""
	title = ' '.join(str(title or '').split())
	if ': ' not in title:
		return title or None
	head, tail = title.split(': ', 1)
	level = LEVEL.search(tail)
	if level:
		return f'{head}, {level.group(0)}'
	return head if len(title) > LONG_TITLE else title


def title(asset):
	"""The short title (see short_title) of the Earth Engine dataset ASSET: of its record in the Earth Engine data
	catalog or in the GEE Community Catalog, or None if neither has it."""
	rec = _records().get(asset)
	if rec is None:
		from . import community
		rec = community.record(asset)
	return short_title(rec.get('title')) if rec else None


def join(words):
	"""WORDS in a sentence: 'a', 'a and b', 'a, b and c'."""
	words = [str(w) for w in words]
	return ' and '.join(words) if len(words) < 3 else f"{', '.join(words[:-1])} and {words[-1]}"


def join_titles(titles):
	"""One title for the titles of several datasets of a family, with what they share said once: 'USGS Landsat 8 Level
	2, Collection 2, Tier 1' and 'USGS Landsat 9 Level 2, ...' are 'USGS Landsat 8 and 9 Level 2, Collection 2, Tier
	1'; titles that share nothing are joined with '; '."""
	titles = list(dict.fromkeys(t for t in titles if t))
	if len(titles) < 2:
		return titles[0] if titles else None
	words = [t.split(' ') for t in titles]
	n = min(len(w) for w in words)
	head = 0
	while head < n - 1 and all(w[head] == words[0][head] for w in words):
		head += 1
	tail = 0
	while tail < n - head - 1 and all(w[-1 - tail] == words[0][-1 - tail] for w in words):
		tail += 1
	if not head and not tail:
		return '; '.join(titles)
	middles = [' '.join(w[head:len(w) - tail]) for w in words]
	return ' '.join(words[0][:head] + [join(middles)] + (words[0][len(words[0]) - tail:] if tail else []))


def text(ids, name):
	"""The data of the datasets IDS named NAME (their title), as the charts and warnings say it: 'COPERNICUS/S2_SR_
	HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))'."""
	return f'{join(ids)} ({name})' if name else join(ids)


def parts(entry, quality=None):
	"""The Earth Engine collections of the images of the variable of the catalog ENTRY, with the dates of their images
	as MonitorEO reads them with QUALITY: [(ID, first day, last day or None if it goes on)] (a day None if the index does
	not have it). The Landsat of the catalog is its four collections, Landsat 7 only until 2003-05-31 (sensors.LANDSAT;
	until its last image with quality landsat7, and also in the gap between Landsat 5 and 8 with landsat7 'gap', a
	second part of Landsat 7: see sensors.landsat_parts); a
	collection with a gap-filled version (sensors.GAP_FILLED: ET and LE of MODIS) is that version up to the date of
	catalog.json and the collection after it; one of END_AFTER ends on the day of its last image (_month_of_the_last)."""
	if entry.get('col') == LANDSAT:
		from . import sensors
		out = []
		seven = sensors.landsat7_mode(quality) or entry.get('landsat7_slc_off')  # see used
		steps = (quality or {}).get(sensors.LANDSAT7_STEPS) or entry.get(sensors.LANDSAT7_STEPS)
		for col, _, first, last in sensors.landsat_parts({'landsat7': seven, sensors.LANDSAT7_STEPS: steps}):
			rec = _records().get(col) or {}
			start, end = rec.get('start'), rec.get('end')
			if last:  # its images until the day before LAST
				stop = (dt.date.fromisoformat(last) - dt.timedelta(days=1)).isoformat()
				end = min(end, stop) if end else stop
			if first:  # and from FIRST
				start = max(start, first) if start else first
			out.append((col, start, end))
		return out
	from . import sensors
	if entry.get('col') in sensors.GAP_FILLED:  # its gap-filled version up to the date of the catalog, then itself
		from . import catalog
		filled = sensors.GAP_FILLED[entry['col']]
		dates = catalog.load()['collections'][filled]  # the date of sensors.raw_collection and references.datasets
		after = (dt.date.fromisoformat(dates['end']) + dt.timedelta(days=1)).isoformat()
		rec = _records().get(entry['col']) or {}
		return [(filled, dates['start'], dates['end']), (entry['col'], max(after, rec.get('start') or after), rec.get('end'))]
	rec = _records().get(entry['col']) or {}
	end = _month_of_the_last(rec) if entry['col'] in END_AFTER else rec.get('end')
	return [(entry['col'], rec.get('start'), end)]


# the monthly collections whose end in the Earth Engine data catalog is that of the time that their last image covers, and
# not the day of that image, as in the others (checked in Earth Engine on 2026-12-30 and 2027-01-01: the last SPEI is that
# of 2024-12-01 and its record ends on 2025-01-01)
END_AFTER = ('CSIC/SPEI/2_11',)


def _month_of_the_last(rec):
	"""The day of the last image of a monthly collection of END_AFTER with the record REC of the index, the first one of
	its month: 2024-12-01 for an end of 2025-01-01. None if it goes on."""
	last = _last_image(rec)
	return last and f'{last[:7]}-01'


def _overlaps(part, first, last):
	"""Whether PART (ID, first day, last day) has images between FIRST and LAST (ISO days)."""
	return (not part[1] or part[1] <= last) and (not part[2] or part[2] >= first)


def _in(found, periods):
	"""The parts of FOUND with images in any of PERIODS ([(first, last)]), or all of them if none has or without
	PERIODS."""
	inside = [p for p in found if any(_overlaps(p, a, b) for a, b in periods)] if periods else []
	return inside or list(found)


def _dates_of(found):
	"""(first day, last day or None if one of them goes on) of the images of the parts FOUND."""
	starts = [p[1] for p in found if p[1]]
	ends = [p[2] for p in found]
	return (min(starts) if starts else None), (None if not ends or None in ends else max(ends))


def dates(entry):
	"""{'start', 'end'}: the first and last day (YYYY-MM-DD) of the images of the variable of the catalog ENTRY, end
	None if they go on, both None for a fixed layer without dates (elevation, slope, WorldClim) or if the index does
	not have them. See checked for the day of the index."""
	if entry.get('static'):
		return {'start': None, 'end': None}
	start, end = _dates_of(parts(entry))
	return {'start': start, 'end': end}


def record(entry):
	"""(first day, last day) of the whole record of the variable of the catalog ENTRY, YYYY-MM-DD, the last one None if
	it goes on, or None without dates: those of dates, with the month or the year of the last image whole (the GPP of
	2025, of 2025-01-01, until 2025-12-31)."""
	found = dates(entry)
	start, end = found['start'], found['end']
	if not start:
		return None
	if end and entry.get('tr') == 'yearly':
		end = f'{end[:4]}-12-31'
	elif end and entry.get('tr') == 'monthly':
		first = dt.date.fromisoformat(end).replace(day=1)
		end = ((first + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)).isoformat()
	return start, end


def record_of_asset(asset):
	"""record of the data of Earth Engine ASSET, given by its ID, after its record of the Earth Engine data catalog."""
	rec = _records().get(asset) or {}
	return (rec['start'], _last_image(rec)) if rec.get('start') else None


def of_entry(entry, periods=()):
	"""What the values of the variable of the catalog ENTRY come from, in PERIODS ([(first, last day)]; all its
	collections without them): {'collections': [IDs], 'title' (their title, or None), 'start', 'end' (see dates),
	'text' (e.g. 'COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))')}."""
	found = _in(parts(entry), [] if entry.get('static') else periods)
	ids = list(dict.fromkeys(p[0] for p in found))  # Landsat 7 once, also in two parts (quality landsat7 'gap')
	name = join_titles([title(i) for i in ids])
	return dict({'collections': ids, 'title': name, 'text': text(ids, name)}, **dates(entry))


def of_asset(asset, dated=True):
	"""What the values of the data of Earth Engine ASSET (given by its ID) come from: {'collections', 'title', 'start',
	'end', 'text'} as of_entry; its dates those of its record of the Earth Engine data catalog (None without one, or
	without DATED: an image, a fixed layer)."""
	rec = (_records().get(asset) or {}) if dated else {}
	name = title(asset)
	return {'collections': [asset], 'title': name, 'start': rec.get('start'), 'end': rec.get('end'),
	        'text': text([asset], name)}


# The notes of a call of the services: its warnings and the data of its values ------------------------------------

class Notes:
	"""What a call of the services noted: the warnings of its periods (texts, in their order, each once), the data of
	its values ({key: [entry or None, asset or None, periods]}, see used) and the sensors of Landsat of the values of
	its variables of Landsat that are not harmonized ({the warning of sensors_warning: {'TM/ETM+', 'OLI'}})."""

	def __init__(self):
		self.warnings = []
		self.kinds = {}  # {a warning: its class}, for their order (in_order)
		self.data = {}
		self.landsat = {}
		self.zones = None  # the Zones of the computation that is running (by_zones)

	def warn(self, message, category=None):
		if message not in self.warnings:
			self.warnings.append(message)
			self.kinds[message] = category or DataDatesWarning
			return True
		return False

	def merge(self, other):
		for w in other.warnings:
			self.warn(w, other.kinds.get(w))
		for key, (entry, asset, periods) in other.data.items():
			mine = self.data.setdefault(key, [entry, asset, []])
			if entry and entry.get('landsat7_steps'):  # those of 'fill' (used), of both calls
				both = {tuple(s) for s in list(entry['landsat7_steps']) + list(mine[0].get('landsat7_steps') or [])}
				mine[0] = dict(entry, landsat7_steps=sorted(both))
			mine[2].extend(periods)
		for message, seen in other.landsat.items():  # two calls inside this one, one before 2013 and one after
			mine = self.landsat.setdefault(message, set())
			mine |= seen
			if len(mine) > 1 and self.warn(message, LandsatSensorsWarning):
				warnings.warn(message, LandsatSensorsWarning, stacklevel=2)

	def source(self):
		"""The data of the values of the call, as its charts say it (see source), or None."""
		texts = []
		for entry, asset, periods in self.data.values():
			t = of_entry(entry, periods)['text'] if entry else of_asset(asset, dated=False)['text']
			if t not in texts:
				texts.append(t)
		return '; '.join(texts) or None


class Quiet(Notes):
	"""Notes of a computation made only to check another one, whose warnings are already given: it gives none."""

	def warn(self, message, category=None):
		return False


_notes = contextvars.ContextVar('monitoreo_coverage_notes', default=None)
_label = contextvars.ContextVar('monitoreo_coverage_label', default='')  # the start of the warnings (see labelled)


def apart():
	"""New Notes for a computation inside another one; Quiet inside a Quiet one."""
	return Quiet() if isinstance(_notes.get(), Quiet) else Notes()


@contextlib.contextmanager
def silent():
	"""While it lasts, no warning is shown: its caller has given them, or gives them later. Nothing to do inside Quiet, whose
	computation runs in another thread: warnings.catch_warnings changes the filters of the whole process, and two threads that
	enter it at once may leave them all ignored for good."""
	if isinstance(_notes.get(), Quiet):
		yield
		return
	with warnings.catch_warnings():
		warnings.simplefilter('ignore')
		yield


@contextlib.contextmanager
def collect():
	"""Note, while it lasts, the warnings of the periods (check) and the data of the values (used) of a call of the
	services: yields its Notes. A call inside another notes them for both."""
	notes = apart()
	token = _notes.set(notes)
	try:
		yield notes
	finally:
		_notes.reset(token)
		outer = _notes.get()
		if outer is not None:
			outer.merge(notes)


def running():
	"""The Notes of the call of the services that is running, or None."""
	return _notes.get()


def noted(fn, *args, **kwargs):
	"""(FN(*ARGS, **KWARGS), the warnings of its periods [texts]) (see collect): for the tools that take no answer of
	the services with them, e.g. the spec of make_spec with those of the conditions of its where (R: mo_image)."""
	with collect() as notes:
		out = fn(*args, **kwargs)
	return out, list(notes.warnings)


@contextlib.contextmanager
def labelled(label):
	"""While it lasts, the warnings of check begin with LABEL, e.g. 'where, the condition on NDVI (Sentinel-2): ' (as
	the errors of the conditions of where: variable.where_specs), so that they do not read as those of the result."""
	token = _label.set(_label.get() + label)
	try:
		yield
	finally:
		_label.reset(token)


def used(spec, entry=None):
	"""Note that the values of the call come from the data of SPEC (a spec of monitoreo.variable; ENTRY, that of the
	catalog if it is one of its variables), in its period."""
	notes = _notes.get()
	if notes is None:
		return
	asset = None if entry else spec.get('collection') or spec.get('image')
	if not entry and not asset:
		return
	from . import sensors
	if entry and entry.get('col') == LANDSAT and sensors.landsat7(spec.get('quality')):  # Landsat 7 after 2003 too
		entry = dict(entry, landsat7_slc_off=sensors.landsat7_mode(spec.get('quality')))  # 'all', 'gap' or 'fill' (see parts)
		mine = spec['quality'].get(sensors.LANDSAT7_STEPS)
		if mine is not None:  # the steps of 'fill', known after the check of the period: with those of the other calls
			before = (notes.data.get(('entry', entry['col'], 'fill')) or [{}])[0].get(sensors.LANDSAT7_STEPS) or []
			entry[sensors.LANDSAT7_STEPS] = sorted({tuple(s) for s in list(before) + list(mine)})
	key = (('entry', entry['col'], entry.get('landsat7_slc_off')) if entry else ('asset', asset))
	period = spec.get('period')
	periods = [(str(period[0])[:10], str(period[1])[:10])] if period and not (entry or {}).get('static') else []
	noted = notes.data.setdefault(key, [entry, asset, []])
	if entry and entry.get(sensors.LANDSAT7_STEPS):
		noted[0] = entry
	noted[2].extend(periods)


def source():
	"""The data of the values of the call of the services that is running (see used), as its charts say it, or None."""
	notes = _notes.get()
	return notes.source() if notes else None


def _warn(message, category=DataDatesWarning):
	message = _label.get() + message
	notes = _notes.get()
	if notes is None or notes.warn(message, category):  # once in a call
		warnings.warn(message, category, stacklevel=2)
	return message


# The warnings of a result, in order and once for all its zones ------------------------------------------------------

def order_of(category):
	"""The place of a warning of the class CATEGORY among those of a result: 0, it may change its conclusion (FIRST); 1, how much
	of the region and of the period has data, and any other one; 2, a note about the sensors and their images (LAST)."""
	for place, kinds in ((0, FIRST), (2, LAST)):
		if any(issubclass(category, k) for k in kinds):
			return place
	return 1


def in_order(texts, kinds):
	"""(The warnings TEXTS of a result in the order of their KINDS ({text: its class}; see order_of; those of FIRST in its order,
	the others as they came), how many of them may change its conclusion)."""
	def key(text):
		category = kinds.get(text) or DataDatesWarning
		place = order_of(category)
		return place, next(i for i, k in enumerate(FIRST) if issubclass(category, k)) if place == 0 else 0
	return sorted(texts, key=key), sum(key(t)[0] == 0 for t in texts)


class Zones:
	"""What the checks of the zones of a result found, one zone after another, to say it once for all of them (by_zones).
	NAMES: {the name of each zone in the rows, 'Somiedo: Trees': the one that the warnings give}."""

	def __init__(self, names):
		self.names = dict(names)
		self.found = {}  # {the function that writes a warning: [the arguments of each zone]}


@contextlib.contextmanager
def by_zones(names):
	"""While it lasts, the warnings of the checks of each zone of a result (those given with _tell) wait, and at the end there is
	one of each kind for all the zones NAMES (see Zones)."""
	notes = _notes.get()
	if notes is None or isinstance(notes, Quiet) or len(names) < 2:  # with one zone, the warnings are those of a region
		yield
		return
	notes.zones = zones = Zones(names)
	try:
		yield
	finally:
		notes.zones = None
	for write, found in zones.found.items():
		write(found, zones.names)


def _tell(write, **found):
	"""Give the warning that WRITE([what was FOUND], the names of the zones or None) writes: now or, inside by_zones, at its end with
	what was found in every zone. The text, if it is given now."""
	notes = _notes.get()
	if notes is not None and notes.zones is not None:
		notes.zones.found.setdefault(write, []).append(found)
		return None
	return write([found], None)


def _some(several, zones):
	"""Where a warning is true: in the region or, with SEVERAL, in some of the regions (or of the ZONES)."""
	return ('some of the zones' if zones else 'some of the regions') if several else 'the region'


def _by_zone(days, label):
	"""(The days that all the zones share, or all of them if they share none; whether they are shared; the sentence with the others
	of each zone, '' without them) of DAYS ({zone: {first day of a step}}, every zone), with the steps written by LABEL. The zones
	with the same steps go together: «Also in some zones: 1988, 1995 in Trees; 1992 in Grassland, Cropland.»."""
	shared = set.intersection(*map(set, days.values()))
	groups = {}
	for zone, mine in days.items():
		if set(mine) - shared:
			groups.setdefault(tuple(sorted(set(mine) - shared)), []).append(zone)
	order = sorted(groups, key=lambda g: (-len(g), g))

	def first(items, more=''):
		left = len(items) - PART_NAMED
		return ', '.join(items[:PART_NAMED]) + (f' and {left} more{more}' if left > 0 else '')
	said = [f'{first([label(d) for d in g])} in {first(groups[g])}' for g in order[:PART_NAMED]]
	rest = sum(len(groups[g]) for g in order[PART_NAMED:])
	text = (f"{'Also in some zones' if shared else 'By zones'}: {'; '.join(said)}"
	        f"{f'; and others in {rest} more' if rest else ''}. ") if said else ''
	return shared or set().union(*days.values()), bool(shared), text


# The mean of the open-water NDWI ------------------------------------------------------------------------------------

REGION_STATS = {'mean': 'mean', 'median': 'median', 'p50': 'median'}  # the statistics of a region that depend on its water and its land
NOT_VALUES = ('std', 'cv', 'count')  # the metrics of a step whose values are not those of the variable


def open_water_warning(entry, stat='mean', metric=None):
	"""The warning that the statistic STAT of the pixels of a region (the mean or the median) of the variable of the catalog
	ENTRY, with METRIC in each step, is not the surface of its water, when it is the open-water NDWI (sensors.dark_water: Sentinel-2 and Landsat; that
	of MODIS is of the vegetation); else None. The mean of a region with a fraction f of water is f W + (1 - f) L, with W
	and L the means of its water and of its land: it changes with f, but also with the turbidity and the depth of the water
	(W) and with the vegetation and the moisture of the land (L)."""
	from . import sensors
	stat = REGION_STATS.get(str(stat or 'mean').strip().lower())
	if not entry or not sensors.dark_water(entry) or not stat or str(metric).strip().lower() in NOT_VALUES:
		return None
	return (f'Over a region with water and land, the {stat} NDWI depends on both: it also changes with the land around the water, so '
	        'it does not say how much water there is. For the hectares of the open water of a reservoir or a lake in each period, use '
	        'Area by class (area_by_class; command line: areas) with the break 0 (water: an NDWI of 0 or more). Turbid or very shallow '
	        'water and flooded crops can stay below 0: for the paddies, use the LSWI in the weeks of the flooding, without the water '
	        'filter, together with the NDVI, since green vegetation also has a high LSWI.')


# The land in the region of an index of the water ------------------------------------------------------------------------

LAND_COUNTS = ('NDCI',)  # the indices of the catalog that only mean something on water and have a value on land too (the Chl-a has its own mask)
LAND_SHARE = 0.05  # the fraction of a region without water from which the warning is given (our convention)
# the condition of where that keeps the water: the mean NDWI of the whole period, a fixed mask. Not one of each image: a
# dense bloom at the surface reflects more near infrared than green (an NDWI below 0), and would be left out of its own date
KEEP_WATER = {'variable': 'NDWI', 'sensor': 'Sentinel-2', 'min': 0}


def land_counts(entry, metric=None):
	"""Whether the values of the variable of the catalog ENTRY, with METRIC, take in the land of a region (LAND_COUNTS)."""
	return bool(entry) and entry.get('index') in LAND_COUNTS and str(metric).strip().lower() != 'count'


def keeps_water(where):
	"""Whether the conditions WHERE already keep only the water: an open-water NDWI (Sentinel-2 or Landsat) of 0 or more."""
	for c in [where] if isinstance(where, dict) else where or []:
		if not isinstance(c, dict) or c.get('min') is None:
			continue
		if str(c.get('variable')).upper() == 'NDWI' and c.get('sensor') in ('Sentinel-2', 'Landsat') and float(c['min']) >= 0:
			return True
	return False


def land_warning(entry, water):
	"""The warning that a region has land, in the values of the variable ENTRY (land_counts), from WATER, the fraction of its pixels
	that KEEP_WATER keeps: None above 1 - LAND_SHARE; without WATER (Earth Engine did not give it), that it is not known."""
	if water is not None and 1 - water <= LAND_SHARE:
		return None
	name = entry['index']
	head = (f'It could not be checked whether the region has land, and the {name} counts it' if water is None else
	        f'About {max(round(100 * (1 - water)), 1)} % of the region is not water (a mean NDWI of Sentinel-2 below 0 in the period), and the '
	        f'{name} counts it')
	return (f'{head}: on land its values are not of the chlorophyll of the water, and they can change which year is the highest or the '
	        'lowest. Keep only the water with the condition where NDWI (Sentinel-2) >= 0, [{"variable": "NDWI", "sensor": "Sentinel-2", '
	        '"min": 0}], one mask for the whole period, or give the outline of the water.')


# The land that the tide covers ------------------------------------------------------------------------------------------

# the map of the tidal wetlands of the world (tidal flats, salt marshes and mangroves, 1999-2019, 30 m, 60 N to 60 S) of Murray et al. 2022:
# BAND, the probability (%) that a pixel was one in the last of its periods, 2017-2019. The limit of 50 is our convention
TIDAL_LAND = {'image': 'JCU/Murray/GIC/global_tidal_wetland_change/2019', 'band': 'twprobabilityEnd', 'min': 50}  # pragma: allowlist secret (an ID of Earth Engine)
TIDAL_SHARE = 0.05  # the fraction of a region of that land from which the warning is given (our convention)
# not those whose values are only of the open water or of the snow
NO_TIDE = ('Chl-a', 'NDSI', 'SCF', 'SCD', 'SMOD', 'CF')


def tide_counts(entry, metric=None):
	"""Whether the tide of each image changes the values of the variable of the catalog ENTRY, with METRIC, over tidal land: those of the
	surface of Sentinel-2 and Landsat (tides.SENSORS), which pass at a fixed hour (not NO_TIDE)."""
	from . import tides
	return bool(entry) and not entry.get('static') and entry.get('sensor') in tides.SENSORS and entry.get('index') not in NO_TIDE \
		and str(metric).strip().lower() != 'count'


def tide_warning(share):
	"""The warning that the tide of each image is in the changes of a region, from SHARE, the fraction of its pixels that are tidal
	land (TIDAL_LAND): None under TIDAL_SHARE, or without it."""
	if share is None or share < TIDAL_SHARE:
		return None
	return (f'About {round(100 * share)} % of the region is land that the tide can cover (tidal flats, salt marshes and mangroves of the map of '
	        'Murray et al. 2022). Sentinel-2 and Landsat pass at about the same hour, so the tide of their images goes round every 14.8 days, and '
	        'each year or step has the tides that its clear images caught: part of a change can be of the water and not of the vegetation. The '
	        'median and the percentile 90 do not correct it. In an annual series or trend table of the metric mean, the option tide m2 '
	        'estimates that cycle and takes it out; else, look at the daily series. Where there is hardly any tide (most of the '
	        'Mediterranean, land behind a dyke), ignore this.')


# The hour of the satellites of MODIS --------------------------------------------------------------------------------

# Terra and Aqua no longer keep the hour of their passes (Terra's last manoeuvre of inclination was in 2020; neither has
# them since 2022: Wilson et al. 2023), so that of the images of MODIS moves away from that of the years before: Terra
# passes earlier and Aqua later. The surface warms and cools along the day, so an LST of another hour is another LST
# (Julien & Sobrino 2021, for the drift of the AVHRR). 'last': the last year whose passes keep their hour (within about 0.1 h);
# 'day', 'night': [the hour until then, that of the summer of 2026], in hours of local solar time: the means of
# Day_view_time and Night_view_time of June to August over Granada and the Picos de Europa (37 and 43° N), computed on
# 2026-12-23. They change a little with the latitude.
ORBIT_DRIFT = {'MOD': {'satellite': 'Terra', 'last': 2021, 'day': ['11:00', '9:15'], 'night': ['22:00', '20:20']},
               'MYD': {'satellite': 'Aqua', 'last': 2022, 'day': ['13:05', '15:05'], 'night': ['2:05', '4:00']}}
LST_OF_MODIS = re.compile(r'(?:^|/)(MOD|MYD)(?:11|21)[A-Z]')  # the products of LST of MODIS, by their ID
# those of its cloud frequency (CF), whose images are of the day: clouds have a daily cycle too, so their frequency at another
# hour is another one (Devasthale et al. 2012, for the drift of the AVHRR; Norris & Evan 2015)
CLOUDS_OF_MODIS = re.compile(r'(?:^|/)(MOD|MYD)09GA$')
# the tools whose result is a change between years, where the drift of the hour passes for a change of the surface
CHANGES = ('trend_table', 'trend_map', 'download_trend', 'compare_series', 'compare_map', 'download_comparison',
           'anomalies', 'recovery_metrics', 'recovery_map', 'breaks_map')


def drift_of(collection, name):
	"""The drift (ORBIT_DRIFT) of the hour of the data of COLLECTION (its ID) and whether they are of the night, (drift,
	night), if NAME (the index of the variable, or the band) is a land surface temperature of MODIS; else None."""
	name = name[0] if isinstance(name, (list, tuple)) and name else name  # several bands: the first one
	m = LST_OF_MODIS.search(str(collection or ''))
	if not m or not str(name or '').upper().startswith('LST'):
		return None
	# the products 21A1D and 21A1N, of the day and of the night, have the same band, LST_1KM
	return ORBIT_DRIFT[m.group(1)], 'NIGHT' in str(name).upper() or bool(re.search(r'21A1N\b', str(collection)))


def clouds_drift_of(collection, name):
	"""The drift (ORBIT_DRIFT) of the hour of the data of COLLECTION (its ID), if NAME (the index of the variable) is the cloud
	frequency of MODIS; else None. Apart from drift_of, which also says that the data are a temperature (services.diverging)."""
	m = CLOUDS_OF_MODIS.search(str(collection or ''))
	return ORBIT_DRIFT[m.group(1)] if m and name == 'CF' else None


def _clouds_drift(drift, year):
	"""The warning of drift_warning for the cloud frequency, whose satellite has the DRIFT, of a change that reaches YEAR. It does not
	say the direction of the false change, which depends on the daily cycle of the clouds of the place."""
	terra = drift['satellite'] == 'Terra'
	other, product = ('Aqua', 'MYD09GA') if terra else ('Terra', 'MOD09GA')
	before, now = drift['day']
	return (f"The orbit of {drift['satellite']} drifts since {drift['last'] + 1}, so MODIS sees the clouds "
	        f"{'earlier' if terra else 'later'} each year: about {now} local solar time in the summer of 2026, instead of {before} until "
	        f"{drift['last']}. Clouds have a daily cycle, so part of a change that reaches {year} can come from the hour, not from the "
	        'climate; whether it adds or takes away clouds depends on the place and the season. End the period in '
	        f"{drift['last']}, and compare it with {other} ({product}, until {ORBIT_DRIFT[product[:3]]['last']}), which passes at another "
	        'hour: a change that is only in the years after those, or only in one of the two, is not proof of a change of the climate.')


def drift_warning(collection, name, periods, season=None, quality=None):
	"""The warning that a change between years (a trend, a comparison of periods, anomalies) of the land surface
	temperature of MODIS (COLLECTION and NAME: see drift_of) or of its cloud frequency (clouds_drift_of) over PERIODS
	([[start, end], ...], with SEASON) reaches the years in which its satellite passes at another hour (ORBIT_DRIFT), so that
	part of it comes, or can come, from the hour; None if not."""
	from . import composite
	clouds = clouds_drift_of(collection, name)
	found = (clouds, False) if clouds else drift_of(collection, name)
	if not found:
		return hour_warning(collection, name, periods, season, quality)
	drift, night = found
	last = max(composite.windows(p, season)[-1][2] - dt.timedelta(days=1) for p in periods)
	if last.year <= drift['last']:
		return None
	if clouds:
		return _clouds_drift(drift, last.year)
	before, now = drift['night' if night else 'day']
	why = {('Terra', True): ', when the surface has cooled less, which adds a false warming',
	       ('Terra', False): ', when the surface has warmed less, which adds a false cooling',
	       ('Aqua', True): ', when the surface has cooled more, which adds a false cooling'}.get(
		(drift['satellite'], night), '')
	band = 'View_Time' if re.search(r'21A1[DN]\b', str(collection)) else f"{'Night' if night else 'Day'}_view_time"
	return (f"The orbit of {drift['satellite']} drifts since {drift['last'] + 1}, so MODIS sees the surface "
	        f"{'earlier' if drift['satellite'] == 'Terra' else 'later'} each year: about {now} local solar time in the "
	        f"summer of 2026, instead of {before} until {drift['last']}{why}. Part of a change that reaches {last.year} comes "
	        f"from the hour, not from the surface: end the period in {drift['last']}, or compare with the result that does. "
	        f'The hour is in the band {band} of {collection} (band_scale 0.1). The difference between two nearby areas '
	        'changes less with the hour.')


# The hour of Landsat ------------------------------------------------------------------------------------------------

# The minutes between the passes of Landsat 5 and 7 and those of Landsat 8, by year (below 0: earlier). Landsat 8 and 9 keep
# theirs (within 2 minutes, about 10:11 of local solar time at the equator); Landsat 5 drifted all its life (Zhang & Roy 2016)
# and Landsat 7 drifts since its last manoeuvre in 2017 (Qiu et al. 2021). The surface warms along the morning, so the trends of
# the LST of Landsat are biased by it (Gök et al. 2024). Medians over 18 places of all the continents, from 65° N to 45° S, of
# the median of the images of each year minus that of Landsat 8 at the same place, computed on 2026-12-30: the places differ
# by some 5 minutes, and the difference does not depend on the latitude.
LANDSAT_HOUR = {'LT05': {1984: -31, 1985: -31, 1986: -37, 1987: -34, 1988: -29, 1989: -33, 1990: -40, 1991: -37, 1992: -37,
                         1993: -38, 1994: -42, 1995: -54, 1996: -46, 1997: -29, 1998: -22, 1999: -22, 2000: -23, 2001: -20,
                         2002: -24, 2003: -23, 2004: -18, 2005: -12, 2006: -7, 2007: -7, 2008: -14, 2009: -12, 2010: -10,
                         2011: -11},
                'LE07': {1999: -7, 2000: -9, 2001: -11, 2002: -12, 2003: -11, 2004: -11, 2005: -11, 2006: -10, 2007: -10,
                         2008: -10, 2009: -10, 2010: -8, 2011: -6, 2012: -5, 2013: -4, 2014: -3, 2015: 0, 2016: 2, 2017: 3,
                         2018: -1, 2019: -11, 2020: -29, 2021: -57, 2022: -92, 2023: -129}}
# In the summers of 2020 to 2023, when both passed at different hours, the LST of Landsat 7 was below that of Landsat 8 by 4.4 to
# 10.2 °C in Tabernas (Almería), and by 1.7 to 6.6 in the greenhouses of El Ejido: some 5 and 3 °C an hour.
# The warning is given from these minutes on (conventions) between the means of two periods, or that the linear trend of the hours
# moves over a single one (HOUR_OF_PERIODS), or between its two most different years (HOUR_OF_YEARS). From 2000 to 2024, without
# the images of Landsat 7 after 2003, the hours still move some 21 minutes, almost as fast as since 1997: beginning in 2000 is not enough.
HOUR_OF_PERIODS, HOUR_OF_YEARS = 15, 25
LST_OF_LANDSAT = re.compile(r'(?:^|/)(LT05|LE07|LC08|LC09)/C02/T[12]_L2$')


class LandsatHourWarning(DataDatesWarning):
	"""A trend, a comparison or the anomalies of the land surface temperature of Landsat mix years in which its satellites
	passed at different hours (see hour_warning): a DataDatesWarning, so that the tools show it with the warnings of the
	periods."""


def is_landsat_lst(collection, name):
	"""Whether NAME (the index of the variable, or the band) of COLLECTION (its ID) is a surface temperature of Landsat."""
	name = name[0] if isinstance(name, (list, tuple)) and name else name
	name = str(name or '').upper()
	return (collection == LANDSAT and name == 'LST') or (
		bool(LST_OF_LANDSAT.search(str(collection or ''))) and bool(re.match(r'ST_B\d', name)))


def landsat_hours(collection, period, season=None, quality=None):
	"""{year: the mean minutes between the images of Landsat and those of Landsat 8 (LANDSAT_HOUR)} of the years of PERIOD
	([start, end], with SEASON) of COLLECTION (LANDSAT, read with QUALITY, or one of its collections by its ID): each
	satellite with the days of the year in which it has images. The steps of 'fill' are not known here: they do not go past
	2019 (sensors.LANDSAT7_LST), when Landsat 7 kept its hour."""
	from . import composite
	if collection == LANDSAT:
		from . import catalog, sensors
		entry = catalog.find('LST', 'Landsat')
		found = parts(entry, None if sensors.landsat7_mode(quality) == 'fill' else quality)
	else:
		rec = _records().get(collection) or {}
		found = [(collection, rec.get('start'), rec.get('end'))]
	out = {}
	for _, a, b in composite.windows(period, season):
		middle = (a + (b - a) / 2).year  # that of most of its days, also of a season across the new year
		total = days = 0
		for col, first, last in found:
			start = max(a, dt.date.fromisoformat(first)) if first else a
			stop = min(b, dt.date.fromisoformat(last) + dt.timedelta(days=1)) if last else b
			n = (stop - start).days
			sat = re.search(r'/(LT05|LE07|LC08|LC09)/', col)
			if n <= 0 or not sat:
				continue
			table = LANDSAT_HOUR.get(sat[1])
			total += n * (0 if table is None else table[min(max(middle, min(table)), max(table))])
			days += n
		if days:
			out[middle] = total / days
	return out


def hour_warning(collection, name, periods, season=None, quality=None):
	"""The warning that a change between years (a trend, a comparison of periods, anomalies) of the land surface
	temperature of Landsat (COLLECTION and NAME: see is_landsat_lst; read with QUALITY) over PERIODS ([[start, end], ...], with
	SEASON) mixes images of different hours: the means of two periods differ by HOUR_OF_PERIODS minutes, the linear trend of the
	hours of a single one moves them by as many, or two of its years differ by HOUR_OF_YEARS; None if not. It says the sense of the
	false change over the years, that of the hours, except when only two years of a period differ (it depends on them)."""
	if not is_landsat_lst(collection, name):
		return None
	hours = [h for h in (landsat_hours(collection, p, season, quality) for p in periods) if h]
	if not hours:
		return None
	if len(hours) > 1:
		sides = sorted((sum(h.values()) / len(h), min(h), sum(h) / len(h), h) for h in hours[:2])
		(low, _, x, one), (high, _, y, other) = sides
		moved = (high - low) * ((y > x) - (y < x))  # over the years, whatever the period of reference
		enough = round(high - low) >= HOUR_OF_PERIODS
	else:
		h = hours[0]
		low, first = min((m, y) for y, m in h.items())
		high, last = max((m, y) for y, m in h.items())
		one, other = {first: low}, {last: high}
		x, y = sum(h) / len(h), sum(h.values()) / len(h)
		square = sum((k - x) ** 2 for k in h)
		moved = sum((k - x) * (m - y) for k, m in h.items()) / square * (max(h) - min(h)) if square else 0
		moved = moved if round(abs(moved)) >= HOUR_OF_PERIODS else 0
		enough = moved or round(high - low) >= HOUR_OF_YEARS
	if not enough:
		return None

	def label(h):
		return f'{min(h)}-{max(h)}' if len(h) > 1 else str(min(h))
	old = min(one, key=one.get) < 2012  # Landsat 5; else Landsat 7
	sense = f", a false {'warming' if moved > 0 else 'cooling'} over the years," if moved else ''
	return (f"The satellites of Landsat did not always pass at the same hour: the images of {label(one)} are about "
	        f"{round(high - low)} minutes earlier than those of {label(other)} "
	        f"({'the orbit of Landsat 5 drifted' if old else 'the orbit of Landsat 7 drifts since 2017'}). The surface warms along the "
	        f'morning, by several degrees an hour in summer, so part of the change{sense} comes from the hour, not from the surface. '
	        'Compare it with the change of a nearby control area of the same land cover (bare soil warms faster than vegetation), '
	        f"{'or use the years from 2013, with Landsat 8 and 9 alone' if old else 'or leave out the images of Landsat 7 after 2019'}.")


# The check of a period ----------------------------------------------------------------------------------------------

def step_days(entry):
	"""The days that each image of the variable of the catalog ENTRY covers (its temporal resolution, 'tr': daily 1,
	'8-days' 8, monthly 31): a period may end that many days after the date of the last image without missing data."""
	tr = str(entry.get('tr') or '').strip().lower()
	m = re.match(r'(\d+)\s*-?\s*days?$', tr)
	return int(m.group(1)) if m else STEP_DAYS.get(tr, 1)


def _how_long(days):
	"""DAYS in words: '1 day', '20 days', '15 months', '4 years'."""
	n, unit = (days, 'day') if days < 31 else (round(days / 30.4375), 'month') if days < 730 else \
		(round(days / 365.25), 'year')
	return f'{n} {unit}' if n == 1 else f'{n} {unit}s'


def _missing(which, days):
	"""'its first 15 months have no data', or 'its last day has no data'."""
	length = _how_long(days)
	return f"its {which} {length.split(' ', 1)[1] if length.startswith('1 ') else length} " \
	       f"{'has' if length.startswith('1 ') else 'have'} no data"


def _last_image(rec):
	"""The day of the last image of the data given by their ID with the record REC of the index (None if they go on):
	the day before the end of its extent, which is that of the time its last image covers (ESA/WorldCover/v200, of
	2021, ends on 2022-01-01), not before its first day."""
	end = rec.get('end')
	if not end:
		return None
	day = (dt.date.fromisoformat(end[:10]) - dt.timedelta(days=1)).isoformat()
	return max(day, rec.get('start') or day)


def is_sum(metric):
	"""Whether METRIC is a total of the days of a step: the sum of the images, which grows with them, or the snow cover
	days (composite.DAYS)."""
	from . import composite
	return str(metric).strip().lower() == 'sum' or composite.is_days(metric)


def _is_scf(spec, metric):
	"""Whether METRIC of SPEC is the mean of the snow cover frequency (SCF)."""
	return spec.get('index') == 'SCF' and str(metric).strip().lower() == 'mean'


def _name_of(spec):
	"""The variable of SPEC in a warning: 'SCD (Modis)', or the ID and the band of the data of Earth Engine."""
	from . import variable
	if variable.kind(spec) != 'catalog':
		return variable.data_name(spec)
	entry = variable.entry_of(spec)
	return f"{entry['index']} ({entry['sensor']})"


def _step_names(steps):
	"""The first four STEPS ([(first day, day after the last)]) in a warning: 'A to B, C to D and others'."""
	names = ', '.join(f'{a} to {(dt.date.fromisoformat(b) - dt.timedelta(days=1)).isoformat()}' for a, b in steps[:4])
	return names + (' and others' if len(steps) > 4 else '')


def partial_sums(spec, steps, metric, left_out=False, today=None, step=None, named=None):
	"""The STEPS ([(first day, day after the last)]) of the total METRIC (is_sum) of SPEC with data in only a part of
	their days, [(first day, day after the last)]: the images of the data start or end inside the step, or it is not over
	yet, or the period cuts its season, month or 16 days (whole_start, whole_end). A sum is then lower than that of a whole step, which looks like a dry year (the rain of October to May of
	2024-25 in Fuente de Piedra was 219 mm with TerraClimate, which ends in December 2024), and the snow cover days are
	only from the days seen (composite.days spreads them over the days of the step in the period): in December, a season with the little snow of
	autumn (2.5 days in Sierra Nevada, z = -3.58), and so has a past one in a period that ends on 31 December (2024-25 in
	Aigüestortes: 33 days, not 156). A warning names them (LEFT_OUT: they are left out of the anomalies, the
	recovery, the trends and the comparisons). The mean of the SCF of a month or 16 days has the same problem, but only a
	warning. The seasons that the period cuts, or that are not over, are in the answer in every other METRIC too, with the
	rule of the years (cut_years): the NDVI of May is not that of May to September. The snow melt-out day (composite.melt) of a season without its end is that of the snow seen until
	then (at 31 December, day 364 in a season from October to August, not 145 as usual): left out too, but not that of one
	without its start, as the last snow comes later. With STEP 'annual' and no season, the years that the period cuts, or
	that are not over, are in the answer in every METRIC (cut_years): the mean temperature of January to March is not that
	of a year. Nothing else for another metric, nor for the data without known dates. NAMED: a list that gets every step
	that a warning names, whose points the charts draw hollow (timeseries.partial)."""
	from . import composite, variable
	total, melt = is_sum(metric), composite.is_melt(metric)
	seasonal = total or melt or _is_scf(spec, metric)  # the metrics with the rules of the seasons
	if not seasonal and step != 'annual':
		return []
	entry = variable.entry_of(spec) if variable.kind(spec) == 'catalog' else None
	found, start, stop = _days_with_data(spec, entry, today)
	if not start:
		return []
	seen = [(a, b) for a, b in steps if a <= stop and b > start]
	yearly = _image_a_year(spec)  # e.g. the GPP and the NPP: the value of 1 January is that of the whole year
	whole = {s: (s[0] if yearly or melt else whole_start(spec, steps, step, s), whole_end(spec, steps, step, s)) for s in seen}
	cut = [] if yearly else cut_years(spec, seen if len(steps) > 1 else [], step, metric, (start, stop), today)
	means, cut = (cut, []) if spec.get('season') else ([], cut)  # the seasons cut, whose mean is that of another season
	by_data = [s for s in seen if whole[s][0] < start and not melt or _day_before(whole[s][1]) > stop]
	short = [s for s in by_data if seasonal and (total or melt or s not in cut + means)]
	cut = [s for s in cut if s not in short]
	means_short = [s for s in means if s in by_data]
	if str((_calendar_entry(spec) or {}).get('tr') or '').strip().lower() == 'monthly':  # the image of a month, of its day 1
		whole.update({s: _with_its_months(s, whole[s]) for s in seen if s not in short + means_short})
	parts_ = [] if yearly or not seasonal else [s for s in seen if s not in short and whole[s] != s]  # by the period: the first or the last
	if step == 'annual' and not (total or melt) and len(steps) > 1:  # of the SCF, nothing for a few days less
		parts_ = []
	means_cut = [s for s in means if s not in means_short]
	out = [s for s in seen if s in short or s in parts_]
	if short:
		what = f'{_step_names([whole[s] for s in short])} has only a part of its days with data of {_text_of(found)}'
		if melt:
			_warn(f'{_name_of(spec)} over {what}, and its snow melt-out day is that of the snow seen until then'
			      + (': it is left out.' if left_out else ': do not read it as a change.'))
		elif not total:
			_warn(f'{_name_of(spec)} over {what}, and the snow changes along the year: do not compare its mean with that of a '
			      'whole step.')
		elif not composite.is_days(metric):
			_warn(f'The sum of {_name_of(spec)} over {what}, so it is lower than that of the whole step'
			      + (': it is left out.' if left_out else ': do not read it as a decrease.'))
		else:
			_warn(f'{_name_of(spec)} over {what}, and its snow cover days come only from that part'
			      + (': it is left out.' if left_out else ': do not read it as a change.'))
	if parts_:
		_warn(_cut_text(spec, metric, parts_, whole, left_out))
	if means_short:
		_warn(f'{_name_of(spec)} over {_step_names([whole[s] for s in means_short])} has only a part of its days with data of '
		      f'{_text_of(found)}, and its value comes only from that part: '
		      + ('it is left out.' if left_out else 'do not compare it with that of a whole season.'))
	if means_cut:
		_warn(_cut_text(spec, metric, means_cut, whole, left_out, season=True))
	if cut:
		many = len(cut) > 1
		of = f"{'the sum of ' if total and not composite.is_days(metric) else ''}{_name_of(spec)}"
		seen_ = [(a, min(b, (dt.date.fromisoformat(stop) + dt.timedelta(days=1)).isoformat())) for a, b in cut]
		_warn(f"The period has only a part of {'some years' if many else 'a year'} of {of} ({_step_names(seen_)}): "
		      + (f"{'they are' if many else 'it is'} left out" if left_out else
		         f"do not compare {'their values' if many else 'its value'} with those of whole years")
		      + '. Choose a period of whole years, or a season with the same months of every year.')
	if named is not None:
		named += out + cut + means
	return [s for s in seen if s in cut + means or s in out and (total or melt)]


def _image_a_year(spec):
	"""Whether the data of SPEC have one image per year (composite.is_yearly), also those by their ID that the index of the
	Earth Engine data catalog tags so ('yearly', without another cadence, or 'Annual' or 'Yearly' in their title)."""
	from . import composite, variable
	entry = _calendar_entry(spec)
	if entry is not None or variable.kind(spec) == 'catalog':
		return composite.is_yearly(entry)
	rec = _records().get(spec.get('collection')) or {}
	tags = set(rec.get('keywords') or [])
	return bool(re.search(r'\b(?:annual|yearly)\b', str(rec.get('title') or ''), re.I)) or (
		bool(tags & {'annual', 'yearly'}) and not tags & {'daily', 'monthly', 'weekly', 'hourly', '8-day', '16-day'})


def _day_before(day):
	return (dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()


def _with_its_months(bounds, whole):
	"""WHOLE (first day, day after the last) of the step BOUNDS of data with an image a month, of its day 1 and with the value of
	the whole month, or that of BOUNDS on the side where the period leaves no day 1 out: until 15 May, May is whole."""
	def months(a, b):
		a, b = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
		return any((a + dt.timedelta(days=k)).day == 1 for k in range((b - a).days))
	return (whole[0] if months(whole[0], bounds[0]) else bounds[0]), (whole[1] if months(bounds[1], whole[1]) else bounds[1])


def _cut_text(spec, metric, steps, whole, left_out, season=False):
	"""The warning of the STEPS (one or two: the first and the last) of the total METRIC, or of the mean SCF, of SPEC that the
	period cuts, WHOLE of their first day and the day after the last, with the period that has them whole. With SEASON, of
	the seasons of any other METRIC (the mean of the NDVI)."""
	from . import composite
	names, advice = [], []
	for a, b in steps:
		first, after = whole[(a, b)]
		seen = ([f'from {a}'] if first < a else []) + ([f'until {_day_before(b)}'] if after > b else [])
		names.append(f"{first} to {_day_before(after)} (only {' '.join(seen)})")
		advice += ([f'start the period on {first}'] if first < a else []) + (
			[f'end the period on {_day_before(after)}'] if after > b else [])
	it, them = ('they are', 'them') if len(steps) > 1 else ('it is', 'it')
	if composite.is_melt(metric):
		end = (f'so the snow melt-out day of {_name_of(spec)} is that of the snow seen until then: '
		       + (f'{it} left out' if left_out else f'do not read {them} as a change'))
	elif season:
		end = (f'so the value of {_name_of(spec)} comes only from that part: '
		       + (f'{it} left out' if left_out else f'do not compare {them} with a whole season'))
	elif not is_sum(metric):
		end = (f'and the snow changes along the year: do not compare the mean of {_name_of(spec)} over {them} with that of a '
		       'whole step')
	elif composite.is_days(metric):
		end = (f"so the snow cover days of {_name_of(spec)} come only from that part: "
		       + (f'{it} left out' if left_out else f'do not read {them} as a change'))
	else:
		end = (f'so the sum of {_name_of(spec)} is lower than that of the whole step: '
		       + (f'{it} left out' if left_out else f'do not read {them} as a decrease'))
	return f"The period has only a part of {' and of '.join(names)}, {end}. To have {them} whole, {' and '.join(advice)}."


def _calendar_entry(spec):
	"""The variable of the catalog whose calendar SPEC has: its own or, for a collection given by its ID, the first one of
	that collection; None for other data."""
	from . import catalog, variable
	if variable.kind(spec) == 'catalog':
		return variable.entry_of(spec)
	return next((e for e in catalog.variables() if e['col'] == spec.get('collection') and not e.get('static')), None)


def in_dates(spec, start, end, today=None):
	"""Whether the step from START to END (END excluded) of SPEC has some day in the dates of its data (until TODAY): False
	before their first image, after the last one of data that ended and between Landsat 5 and 8. True without known dates."""
	entry = _calendar_entry(spec)
	found, first, stop = _days_with_data(spec, entry, today)
	last = (dt.date.fromisoformat(end) - dt.timedelta(days=1)).isoformat()
	return not first or (start <= stop and last >= first and (
		(entry or {}).get('col') != LANDSAT or any(_overlaps(p, start, last) for p in found)))


def dates_of_images(spec, start, end):
	"""How many images the collection of SPEC should have between START and END ('YYYY-MM-DD', END excluded), from its
	calendar: one a day, a month or every 4, 8 or 16 days of the year (those of MODIS start again each 1 January). For the
	sum of images of several days (variable.sum_days), those with some of their days in it. None without a known calendar:
	IRREGULAR, one image a year, the fixed layers and the data given by an ID that is not in the catalog."""
	from . import variable
	entry = _calendar_entry(spec)
	if entry is None or entry.get('static') or entry['sensor'] in IRREGULAR or entry['col'] in IRREGULAR:
		return None
	a, b = dt.date.fromisoformat(start), dt.date.fromisoformat(end)
	tr = str(entry.get('tr') or '').strip().lower()
	if tr == 'monthly':
		return sum(d.day == 1 for d in (a + dt.timedelta(days=k) for k in range((b - a).days)))
	every = step_days(entry)
	if not (tr == 'daily' or every in (4, 8, 16)):
		return None
	first = dates(entry)['start']
	phase = (dt.date.fromisoformat(first).timetuple().tm_yday - 1) % every if first else 0
	days = variable.sum_days(spec) or 1

	def seen(d):  # an image of this date, with a day in the step: the last one of a year ends with it
		until = min(d + dt.timedelta(days=days), dt.date(d.year + 1, 1, 1))
		return (d.timetuple().tm_yday - 1) % every == phase and until > a
	return sum(seen(a + dt.timedelta(days=k)) for k in range(1 - days, (b - a).days))


def _whole_share(spec):
	return WHOLE_SUM if str(spec.get('metric')).strip().lower() == 'sum' else WHOLE_IMAGES


def least_images(spec, start, end, today=None):
	"""The fewest images with which the step from START to END (END excluded) of SPEC has no gap: WHOLE_SUM of its dates
	(dates_of_images, until TODAY) for a sum, WHOLE_IMAGES for another metric (or all but one, of 3 or 4: a composite of 8
	days fewer does not make a month another season); None if it has no known calendar, for a count and for the days of a
	single image."""
	if counts(spec):
		return None
	after = ((today or dt.date.today()) + dt.timedelta(days=1)).isoformat()
	n = dates_of_images(spec, start, min(end, after)) if start < after else None
	if not n:
		return None
	least = math.ceil(n * _whole_share(spec) - 1e-9)
	return min(least, n - 1) if n > 2 and _whole_share(spec) == WHOLE_IMAGES else least


def _days_seen(spec, start, end, today=None):
	"""(the days between START and END, END excluded, in the dates of the data of SPEC, all its days until TODAY) for those
	whose number of images says nothing (IRREGULAR), or None for other data: Landsat 5 ended in May 2012 and Landsat 8 began
	in March 2013 (see parts), and the Sentinel-2 of MonitorEO begins on 28 March 2017."""
	entry = _calendar_entry(spec)
	if entry is None or entry.get('static') or counts(spec) or not (
			entry['sensor'] in IRREGULAR or entry['col'] in IRREGULAR) or (step_days(entry) or 1) > 31:
		return None
	a = dt.date.fromisoformat(start)
	b = min(dt.date.fromisoformat(end), (today or dt.date.today()) + dt.timedelta(days=1))
	days = [(a + dt.timedelta(days=k)).isoformat() for k in range((b - a).days)]
	found = parts(entry, spec.get('quality'))
	return sum(any(_overlaps(p, d, d) for p in found) for d in days), len(days)


def thin(spec, steps, images=None, today=None):
	"""The STEPS ([(first day, day after the last)]) of SPEC with a gap of its collection: {(first day, day after the last):
	text}, those with fewer images (IMAGES: {first day: how many}) than least_images, e.g. '275 of its 365 images', or, for
	the data without a regular calendar (IRREGULAR), with fewer days in their dates, e.g. '126 of its 366 days'. MODIS-Aqua
	has no ocean colour in Earth Engine from July to 24 August 2021, for example, so the mean of that year is without most of
	the minimum of the summer. A step without any image is here only inside the data: not before their first image nor after
	the last one (check says it), nor if they may still come (no later step has any, and it ended less than LATE days ago). Of
	any data, also those without a regular calendar: Landsat has images of the summer of 2011, but none over the Sierra de
	Baza (NO_IMAGES)."""
	out = {}
	some = max([a for a, n in (images or {}).items() if n], default='')
	late = ((today or dt.date.today()) - dt.timedelta(days=LATE)).isoformat()
	for a, b in steps:
		n, least = (images or {}).get(a), least_images(spec, a, b, today)
		inside = in_dates(spec, a, b, today)
		if n == 0 and not ((inside or _between(spec, a, today)) and (a < some or b <= late)):
			continue
		if n == 0 and inside and not least and not counts(spec):
			out[(a, b)] = NO_IMAGES
			continue
		if n is not None and least and n < least:
			after = ((today or dt.date.today()) + dt.timedelta(days=1)).isoformat()
			out[(a, b)] = f'{n} of its {dates_of_images(spec, a, min(b, after))} images'
			continue
		days = _days_seen(spec, a, b, today)
		if days and days[1] and days[0] < _whole_share(spec) * days[1] and (days[0] or _between(spec, a, today)):
			out[(a, b)] = f'{days[0]} of its {days[1]} days'
	return out


NO_IMAGES = '0 images over the region'  # what thin says of a step without any


def _between(spec, start, today=None):
	"""Whether START is after the first image of SPEC and not after the last one (between Landsat 5 and 8)."""
	_, first, stop = _days_with_data(spec, _calendar_entry(spec), today)
	return bool(first) and first < start <= stop


def least_of_map(spec, start, end):
	"""The fewest images with which a map takes the year or the month from START to END (END excluded) of SPEC (thin on each
	step, in the graph of Earth Engine): least_images, or more than any has for those with few days in the dates of their
	data (_days_seen); None if any number will do."""
	return ALL_IMAGES if thin(spec, [(start, end)]) else least_images(spec, start, end)


# what thin_warning says of the steps, by its LEFT_OUT
GAP_ADVICE = {True: ': it is left out.', False: ': do not compare it with the others.',
              'map': ': the map takes it with the others.',
              'period': ': the period has fewer images of that time of the year, so a part of the difference may be of the '
                        'season.'}


MANY_STEPS = 8  # the steps without images that a warning names


def _fill_advice(spec, steps):
	"""What to try for the STEPS of Landsat that its images see in part or not at all, after 2003 and without Landsat 7 yet."""
	return f' The images of Landsat 7 may fill them: {FILL_ON}.' if not_filled(spec, steps) else ''


# how to ask for quality landsat7 'fill' in the tools with a window, and in code
FILL_ON = ("check 'Also Landsat 7 after 2003', only in the steps that the others see in part (QGIS plugin, Earth Engine app); in code, "
           'quality landsat7: "fill" (command line: --landsat7-fill)')


def not_filled(spec, steps):
	"""Those of STEPS of SPEC that quality landsat7 'fill' may fill (fillable), when it is a variable of Landsat without the images
	of Landsat 7 after 2003 yet; else []."""
	from . import sensors, variable
	if variable.kind(spec) != 'catalog' or variable.entry_of(spec).get('col') != LANDSAT or sensors.landsat7(spec.get('quality')):
		return []
	return fillable(variable.entry_of(spec), steps)


LANDSAT7_LAST = '2024-01-19'  # its last image


def fillable(entry, steps, every=False):
	"""Those of STEPS ([(first day, day after the last)]) of the variable of Landsat ENTRY that quality landsat7 'fill' may fill:
	after the failure of the scan line corrector and until the last image of Landsat 7, or, for the LST (unless EVERY), until the
	end of sensors.LANDSAT7_LST, the last year in which it kept its hour."""
	from . import sensors
	last = sensors.LANDSAT7_LST if entry.get('index') == 'LST' and not every else None
	return [(a, b) for a, b in steps if b > sensors.LANDSAT7['slc_failure'] and a <= LANDSAT7_LAST and (
		not last or (dt.date.fromisoformat(b) - dt.timedelta(days=1)).isoformat() <= last)]


def unfilled_warning(entry, steps):
	"""The warning that quality landsat7 'fill' fills none of the STEPS of the LST of Landsat (ENTRY) after sensors.LANDSAT7_LST
	(see fillable), or None if there are none."""
	from . import sensors
	if len(fillable(entry, steps, True)) == len(fillable(entry, steps)):
		return None
	return _warn(f'The LST does not take the images of Landsat 7 after {sensors.LANDSAT7_LST} (quality landsat7: fill): since then it '
	             'passes earlier each year, when the surface has warmed less, so they would add a false cooling.', Landsat7Warning)


def thin_warning(spec, found, left_out=False):
	"""Warn of the steps FOUND (thin) of SPEC (GapWarning): LEFT_OUT of the analysis (True) or not (False), or in a map
	of the mean of the steps ('map') or of all the images of two periods ('period'): GAP_ADVICE."""
	if not found:
		return None
	return _tell(_gap_warning, spec=spec, found=found, left_out=left_out)


def _gap_warning(each, zones):
	"""The warnings of thin_warning: EACH and ZONES as in _tell. The gaps are those of the collection, the same for all the zones (one
	without a value in a step does not name it)."""
	from . import composite
	spec, left_out, found = each[0]['spec'], each[0]['left_out'], {}
	for x in each:
		for s, t in x['found'].items():
			found.setdefault(s, t)
	metric = str(spec.get('metric')).strip().lower()
	what = _name_of(spec) if composite.is_days(metric) or composite.is_melt(metric) else f'The {metric} of {_name_of(spec)}'

	def named(steps):
		return ', '.join(f'{_step_names([s])} ({found[s]})' for s in steps[:4]) + (' and others' if len(steps) > 4 else '')
	# without any image, so without a value to compare: none over the region, or none of the collection on those dates
	local = sorted(s for s, t in found.items() if t == NO_IMAGES)
	none = sorted(s for s, t in found.items() if t.startswith('0 of'))
	steps = sorted(s for s in found if s not in local and s not in none)
	text = None
	if local:
		many = len(local) > 1
		names = ', '.join(_step_names([s]) for s in local[:MANY_STEPS]) + (
			f' and {len(local) - MANY_STEPS} more' if len(local) > MANY_STEPS else '')
		every = not zones or len(each) == len(zones) and all(x['found'].get(s) == NO_IMAGES for x in each for s in local)
		where = 'the region' if not zones else 'every zone' if every else 'some of the zones'
		text = _warn(f'{_name_of(spec)} has no images over {where} in {len(local)} step{"s" if many else ""}, which '
		             f'{"have" if many else "has"} no value: {names}.{_fill_advice(spec, local)}', GapWarning)
	if none:
		text = _warn(f'{what} over {named(none)} has no value: the collection has no images on those dates.'
		             f'{_fill_advice(spec, none)}', GapWarning)
	if not steps:
		return text
	low = 'so it is lower than the total' if metric == 'sum' else 'so its value is that of the other days, maybe of another season'
	return _warn(f'{what} over {named(steps)} misses a part of its images: the collection has none on those dates, {low}'
	             + GAP_ADVICE[left_out], GapWarning)


def _filters_text(spec):
	from . import variable
	names = {'view_zenith': 'view zenith angle', 'scene_clouds': 'clouds of the scene'}
	on = [names.get(f, f) for f in variable.filtered_sum(variable.with_metric(spec, 'sum'))]
	return f"the pixel filter{'s' if len(on) > 1 else ''} ({', '.join(on)})"


FILTERED_ADVICE = ' Use the mean, or turn the filters off if the images are good without them.'


def _sum_in_part(each, zones):
	"""The warning of the sums of a part of the images (mark_partial): EACH and ZONES as in _tell."""
	spec, steps = each[0]['spec'], sorted({s for x in each for s in x['steps']})
	some = each[0]['some'] if not zones else len({low for x in each for low in x['low'] if low[0] in zones}) < len(zones) * len(steps)
	_warn(f"The sum of {_name_of(spec)} over {_step_names(steps)} adds only a part of its "
	      f"images{(' in some zones' if zones else ' in some regions') if some else ''} ({min(x['least'] for x in each):.0%} of those of each pixel in the "
	      f"lowest): {_filters_text(spec)} removed the others, so it is lower than the total"
	      f"{': it is left out.' if each[0]['left_out'] else ': do not read it as a decrease.'}{FILTERED_ADVICE}")


def mark_partial(spec, rows, steps, left=(), left_out=False, today=None):
	"""The ROWS of a series of SPEC over STEPS ([(first day, day after the last)]) with partial (1) in those that are
	incomplete: the steps of LEFT (their first days: those of partial_sums), those with a gap of the collection (thin, from
	their n_images) and those whose pixel filters leave less than WHOLE_SUM of the images of the sum (observed, see
	timeseries.table), which a warning names; with LEFT_OUT (the anomalies, the recovery, the trends and the comparisons),
	without their value. The other rows as they are."""
	images, without = {}, {}  # {first day: images}, those of the region with the most: of the steps with a value, and of the others
	for r in rows:
		if r.get('n_images') is not None:
			day, those = str(r['date'])[:10], images if r.get('value') is not None else without
			those[day] = max(those.get(day, 0), r['n_images'])
	images.update({day: 0 for day, n in without.items() if not n and day not in images})  # without any image in any region
	gaps = thin(spec, [s for s in steps if s[0] in images and s[0] not in left], images, today)
	thin_warning(spec, gaps, left_out)
	left = set(left) | {a for a, _ in gaps}
	low = [r for r in rows if r.get('observed') is not None and r['observed'] < WHOLE_SUM
	       and str(r['date'])[:10] not in left and r.get('value') is not None]
	if low:
		dates = {str(r['date'])[:10] for r in low}
		some = len({(r['region'], str(r['date'])[:10]) for r in low}) < len(
			{(r['region'], str(r['date'])[:10]) for r in rows if str(r['date'])[:10] in dates})
		# without STEPS (the days with images), those of the rows
		named = [s for s in steps if s[0] in dates] or [
			(d, (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()) for d in sorted(dates)]
		_tell(_sum_in_part, spec=spec, steps=named, some=some, low={(r['region'], str(r['date'])[:10]) for r in low}, least=min(r['observed'] for r in low), left_out=left_out)
	marked = {id(r) for r in low}
	empty = {a for a, _ in gaps if not images[a]}  # no point to mark
	return [dict(r, partial=1, **({'value': None} if left_out else {}))
	        if id(r) in marked or str(r['date'])[:10] in left - empty else r for r in rows]


def masks_are_data(spec, metric=None, stat=None):
	"""Whether the pixels without data of SPEC are a result, not a gap: the snow melt-out day (no snow on them), the burned
	area (not burned), the water of each image (the Chl-a of Sentinel-2: a reservoir that shrinks), a count, and the data given by their ID, whose mask MonitorEO does not know (e.g. the days of a
	fire). A step with few pixels is then not left out unless min_coverage asks for it."""
	from . import composite, variable
	return (counts(dict(spec, metrics=None, metric=metric or spec.get('metric'))) or composite.is_melt(metric or spec.get('metric'))
	        or str(stat).strip().lower() == 'count' or variable.kind(spec) != 'catalog'
	        or variable.entry_of(spec)['index'] == 'BURNDATE' or bool(variable.entry_of(spec).get('water_only')))


def check_least(min_coverage):
	"""(the smallest coverage of a step as a fraction or None, whether it is the default) of the MIN_COVERAGE of an analysis
	that compares steps (anomalies, trends, comparisons, recovery): None or '', MIN_COVERAGE by default; 0 or false, none."""
	from . import timeseries
	if min_coverage is None or (isinstance(min_coverage, str) and min_coverage.strip().lower() in ('', 'none', 'null')):
		return MIN_COVERAGE, True
	return timeseries.check_min_coverage(min_coverage), False


def share_text(share, least):
	"""The SHARE of a region (0 to 1), under LEAST, in a warning that says it is: '64%', or with a decimal where the whole
	number would be that of LEAST ('less than 80%: 2017 (79.7%)', not (80%))."""
	for digits in (0, 1):
		text = f'{100 * share:.{digits}f}'
		if share >= least or float(text) < 100 * least - 1e-9:
			return text + '%'
	return f'{math.ceil(1000 * least - 1e-6) / 10 - 0.1:.1f}%'  # 79.96: 79.9


def step_label(a, b, step=None, season=None):
	"""The step from A to B (END excluded) in few words (composite.step_name): '2008' (an annual STEP), '2008-09' (that of
	a SEASON that crosses the new year), '2008-07' (a month) or its first day."""
	from . import composite
	return composite.step_name(a, step, season)


def seen_in_part(spec, rows, steps, step, min_coverage=None, stat=None, left_out=True, region=None, today=None, scale=None,
                 common=False):
	"""(ROWS, partial_steps): the steps of the ROWS of a series of SPEC ([{region, date, value, coverage, n_images}], over STEPS
	[(first day, day after the last)] of STEP) whose value is that of a part of their region, without their value (LEFT_OUT: the
	analyses that compare steps) or with it (the time series), and a PartialCoverageWarning that names them. MIN_COVERAGE
	(see check_least): by default the steps with data on less than coverage.MIN_COVERAGE of the pixels that the best step of
	the region sees, so that the sea, the water or the shadow, where no step ever has data, do not count; a number given, on
	less than that fraction of all its pixels, as in time_series. Not left out by default when the mask is a result
	(masks_are_data). Partial_steps: [{region, step (its first day), label, coverage, n_images, satellites (names, only of
	Landsat and Sentinel-2), left_out}], also those without any image inside the dates of the data (coverage 0); n_images and
	satellites of the images over each region, with REGION (the ee.FeatureCollection), which also lets the warnings of the lowest
	step seen in part and of a region that no step sees whole name the pixel filter that removes most of it (in Earth Engine, on
	pixels of SCALE metres: timeseries.filter_losses). The rows named that keep their value have low_coverage (1): the charts draw
	their points hollow (timeseries.hollow). COMMON: whether the rows are those of common_pixels, which the warning then does not
	suggest."""
	from . import variable
	least, default = check_least(min_coverage)
	covered = [r for r in rows if r.get('coverage') is not None]
	if not covered or variable.is_static(spec):
		return rows, []
	metric = spec.get('metric')
	if counts(dict(spec, metrics=None)) and (default or least is None):
		return rows, []
	keep = not left_out or (default and masks_are_data(spec, metric, stat))
	name = _names_of(rows)  # of the feature of each row
	end = dict(steps)

	def dates(day):
		return day, end.get(day) or (dt.date.fromisoformat(day) + dt.timedelta(days=1)).isoformat()
	best, best_step = {}, {}
	for r in covered:
		n = name[id(r)]
		if r['coverage'] > best.get(n, 0):
			best_step[n] = dates(str(r['date'])[:10])
		best[n] = max(best.get(n, 0), r['coverage'])
	if not masks_are_data(spec, metric, stat):
		never_whole_warning(spec, best, least, default, region, best_step, scale)
	if least is None:
		return rows, []
	images = {}
	for r in rows:
		if r.get('n_images') is not None:
			day = str(r['date'])[:10]
			images[day] = max(images.get(day, 0), r['n_images'])
	bounds = {d: dates(d) for d in {str(r['date'])[:10] for r in covered}}
	empty = {a for a, _ in thin(spec, [bounds[d] for d in bounds if images.get(d) == 0], images, today)}

	def low(r):
		return r['coverage'] < least * (best[name[id(r)]] if default else 1) - 1e-9
	found = [r for r in covered if (low(r) and images.get(str(r['date'])[:10]) != 0) or str(r['date'])[:10] in empty]
	some = [r for r in found if r.get('value') is not None]
	nothing = [] if masks_are_data(spec, metric, stat) else [r for r in found if not r['coverage'] and r.get('value') is None
	                                                         and str(r['date'])[:10] not in empty]
	if some:
		_tell(_part_warning, spec=spec, found=some, covered=covered, bounds=bounds, step=step, least=least, default=default, keep=keep,
		      left_out=left_out, name=name, stat=stat, common=common, region=region, scale=scale)
	if nothing:
		_tell(_no_data_warning, spec=spec, found=nothing, bounds=bounds, step=step, name=name)
	out = [_partial_step(r, name[id(r)], bounds[str(r['date'])[:10]], step, not keep or r.get('value') is None, spec.get('season'))
	       for r in found]
	_add_satellites(spec, out, bounds, region, {name[id(r)] for r in rows if name[id(r)] != r['region']})
	if keep:
		named = {id(r) for r in some}
		return ([dict(r, low_coverage=1) if id(r) in named else r for r in rows] if named else rows), out
	drop = {id(r) for r in found}
	return [dict(r, value=None) if id(r) in drop else r for r in rows], out


def sees_days(spec, steps):
	"""Whether days_in_part says something of the STEPS of SPEC: some are long (long_steps), of a variable of the
	catalog whose images do not come every day (IRREGULAR, but for the swaths of MODIS, which do), and not the number of its images nor
	the day of the last snow."""
	from . import composite, variable
	if variable.kind(spec) != 'catalog' or not steps or counts(spec) or composite.is_melt(spec.get('metric')):
		return False
	entry = variable.entry_of(spec)
	return entry['sensor'] in IRREGULAR and entry['col'] not in IRREGULAR and not entry.get('static') and not composite.is_yearly(
		entry) and bool(long_steps(steps))


def long_steps(steps):
	"""Those of STEPS of SHORT_SEASON days or more: the first or the last year or season may be shorter, if the period cuts it."""
	return [(a, b) for a, b in steps if (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days >= SHORT_SEASON]


DAYS_NOT_SEEN = 'Earth Engine could not compute on which days '  # how that warning begins


def days_not_seen_warning(spec, fill=False):
	"""The warning that Earth Engine could not say when the steps of SPEC have data (timeseries.days_seen), so days_in_part says
	nothing of them; with FILL, that quality landsat7 'fill' only looked at the region seen (variable.filled)."""
	what = 'season' if spec.get('season') else 'year'
	return _warn(f'{DAYS_NOT_SEEN}each {what} of {_name_of(spec)} has data, so '
	             + ("landsat7 'fill' only looked at how much of the region is seen: repeat the analysis, or try a smaller region or fewer years."
	                if fill else f'a {what} seen only on a few days would not be named here: look at n_images, or try a smaller region or fewer years.'),
	             DaysInPartWarning)


def days_share(seen, bounds):
	"""(the days from the first to the last of SEEN ([first day, last day] with data), those of the step BOUNDS (first day, day after
	the last), and their fraction)."""
	first, last, a, b = (dt.date.fromisoformat(d) for d in (*seen, *bounds))
	n, of = (last - first).days + 1, (b - a).days
	return n, of, n / of


def short_spans(spans):
	"""The steps of a region with data on few of their days, from SPANS ({step: the fraction of days_share}): (those with less than
	MIN_DAYS of what its best step has, or none if that one has less than MIN_DAYS of its own days, whether that is so). Against the
	best one, as in seen_in_part: where the snow hides the ground half of each year, all the years are seen on the same part."""
	best = max(spans.values(), default=0)
	return ([], True) if spans and best < MIN_DAYS else ([s for s, x in spans.items() if x < MIN_DAYS * best - 1e-9], False)


# what days_in_part says of the steps, by its LEFT_OUT
DAYS_ADVICE = {False: 'do not compare {it} with the others.', True: '{it_is} in the analysis with the others.',
               'map': 'the map takes {it} with the others.',
               'period': 'a part of the difference between the periods may be of the season.'}


def days_in_part(spec, rows, steps, step, left_out=False):
	"""(ROWS without their seen, partial_steps): the years or seasons of the ROWS of a series of SPEC ([{region, date, value, seen}], over
	STEPS [(first day, day after the last)] of STEP) whose data are of a part of their days: seen, [first day, last day] with data of
	most of the pixels of the region (timeseries.days_seen), takes less than half of the days that its best step has (short_spans). A
	DaysInPartWarning names them with their dates, and they have low_coverage (1), so the charts draw their points hollow; they keep
	their value, also in the analyses (LEFT_OUT: see DAYS_ADVICE). Not of the steps already incomplete (partial), nor of two dates at
	both ends of a season without any between them. Partial_steps: as in seen_in_part, with data_from and data_to."""
	if not any(r.get('seen') for r in rows):
		return rows, []
	name, end, by = _names_of(rows), dict(steps), {}
	for r in rows:
		day = str(r['date'])[:10]
		if r.get('seen') and r.get('value') is not None and not r.get('partial') and day in end:
			by.setdefault(name[id(r)], {})[id(r)] = (r, *days_share(r['seen'], (day, end[day])))
	found, never = {}, []
	for n, mine in by.items():
		short, none = short_spans({i: x[3] for i, x in mine.items()})
		found.update({i: mine[i] for i in short})
		if none:
			never.append((n, max(mine.values(), key=lambda x: x[3])))
	if found:
		_tell(_days_warning, spec=spec, step=step, end=end, left_out=left_out, regions=list(by), name=name, found=list(found.values()),
		      steps={str(x[0]['date'])[:10] for mine in by.values() for x in mine.values()})
	if never:
		_tell(_never_half, spec=spec, never=never)
	out = [dict({k: v for k, v in r.items() if k != 'seen'}, **({'low_coverage': 1} if id(r) in found else {})) for r in rows]
	return out, [dict(_partial_step(r, name[id(r)], (str(r['date'])[:10], end[str(r['date'])[:10]]), step, False, spec.get('season')),
	                  data_from=r['seen'][0], data_to=r['seen'][1]) for r in rows if id(r) in found]


def _days_warning(each, zones):
	"""The warning of the steps found with data on a part of their days (days_in_part): EACH and ZONES as in _tell. Those of several
	zones are one: the steps that all the zones share, with the dates of the zone that sees the fewest days, and the others of each
	zone (_by_zone)."""
	x = each[0]
	spec, step, end = x['spec'], x['step'], x['end']
	what = 'season' if spec.get('season') else 'year'
	of, seen, mine = {}, {}, {n: set() for n in (zones or {}).values()}
	for y in each:
		for r, n, days, share in y['found']:
			day, name = str(r['date'])[:10], y['name'][id(r)]
			if day not in of or share < of[day][3]:  # of each step, the region that sees the fewest of its days
				of[day] = (r, n, days, share, zones[name] if zones else name)
			seen.setdefault(day, set()).add(tuple(r['seen']))
			if zones:
				mine[zones[name]].add(day)

	def label(day):
		return step_label(day, end[day], step, spec.get('season'))
	shown, shared, others = _by_zone(mine, label) if zones else (of, False, '')
	several = len(x['regions']) > 1
	total = len(set().union(*(y['steps'] for y in each)))
	first = sorted(shown, key=lambda d: (of[d][3], d))[:PART_NAMED]

	def named(day):
		r, n, days, _, name = of[day]
		prefix = f'{name}: ' if several or zones and len(seen[day]) > 1 else ''  # (the same dates in every zone: those of all of them)
		return f"{label(day)} ({prefix}{r['seen'][0]} to {r['seen'][1]}, {n} of its {days} days)"
	more = f', and {len(shown) - PART_NAMED} more with more days' if len(shown) > PART_NAMED else ''
	where = ' in all the zones' if shared else f' in {_some(True, zones)}' if several or zones else ''
	has, one = len(shown) == 1, len(of) == 1
	advice = DAYS_ADVICE[x['left_out']].format(it='it' if one else 'them', it_is='it is' if one else 'they are')
	_warn(f'{len(shown)} of the {total} steps of {_name_of(spec)} {"has" if has else "have"} data on only a part of {"its" if has else "their"} '
	      f'{what}{"" if has else "s"}{where}: {", ".join(named(d) for d in sorted(first))}{more}. {others}{"Its value is that" if one else "Their values are those"} '
	      f'of those days, maybe of another time of the year, and may look like a change: {advice}{_fill_advice(spec, [(d, end[d]) for d in of])}',
	      DaysInPartWarning)


def _never_half(each, zones):
	"""The warning of the regions none of whose steps has data on half of its days (days_in_part): EACH and ZONES as in _tell."""
	spec = each[0]['spec']
	what = 'season' if spec.get('season') else 'year'
	never = sorted((y for x in each for y in x['never']), key=lambda y: (y[1][3], y[0]))
	n, (_, days, of, _) = never[0]
	_warn(f'No step of {_name_of(spec)} has data on half of its {what} in {zones[n] if zones else n}{f" and {len(never) - 1} more" if len(never) > 1 else ""} (at most on {days} of '
	      f'{of} days, from the first to the last one): the values are those of a part of the {what}, maybe not the same one in every step.',
	      DaysInPartWarning)


# With the filter of aerosols, a warning when the steps of Landsat 8 and 9 see on average this fraction of a region less than
# those of Landsat 5 and 7, which have no such filter (a convention: see aerosols_warning)
AEROSOLS_LOST = 0.03


class AerosolsFilterWarning(DataDatesWarning):
	"""The filter of aerosols, that only Landsat 8 and 9 have, may leave their steps with less of the region than those of
	Landsat 5 and 7 (see aerosols_warning): a DataDatesWarning, so that the tools show it with the warnings of the periods."""


# The warnings that may change what is concluded from a result, in the order in which the tools give them: first those of its test and
# of how its values are summarized, then those of what it is compared with, and those of a change that is not of the surface
FIRST = (AutocorrelationWarning, MetricWarning, TrendChangeWarning, CombinedKendallWarning, NothingSignificantWarning, BreaksWarning,
         ControlFitWarning, ControlChangeWarning, PlaceboWarning, ControlBalanceWarning, ControlPixelsWarning, ControlFiresWarning,
         RecoveryReferenceWarning, AnomalyReferenceWarning, SampleSizeWarning, LowCoverageWarning, BurnNoDataWarning, LandcoverMethodWarning, LandsatSensorsWarning, OrbitDriftWarning,
         LandsatHourWarning, TideWarning, ValidAreaWarning, OpenWaterMeanWarning, LandInRegionWarning, PixelFilterWarning)
LAST = (Landsat7Warning, FaultyScenesWarning)  # the notes about the sensors


def aerosols_warning(spec, rows, steps):
	"""The warning that the steps of Landsat 8 and 9 of the ROWS of a series of SPEC ([{region, date, coverage, n_images}], over
	STEPS [(first day, day after the last)]) have data on less of a region than those of Landsat 5 and 7, by more than
	AEROSOLS_LOST on average, with the filter of aerosols on: only Landsat 8 and 9 have it (SR_QA_AEROSOL), and it removes for
	good some covers (salt pans, greenhouses, water, shaded slopes: in El Ejido, 4 % of the municipality), so the two groups see
	different pixels. Not of the steps with images of both groups, nor of those without images. None if not."""
	from . import sensors, variable
	if variable.kind(spec) != 'catalog' or counts(dict(spec, metrics=None)) or all(r.get('coverage') is None for r in rows):
		return None
	entry = variable.entry_of(spec)
	if entry.get('col') != LANDSAT or entry.get('static') or not sensors.filters(entry, spec.get('quality') or {})['aerosols']:
		return None
	new = {c for c, bands, _ in sensors.LANDSAT if bands is sensors.LANDSAT_89}
	found, end, group = parts(entry, spec.get('quality')), dict(steps), {}
	for a, b in end.items():
		last = (dt.date.fromisoformat(b) - dt.timedelta(days=1)).isoformat()
		seen = {p[0] in new for p in found if _overlaps(p, a, last)}
		if len(seen) == 1:
			group[a] = seen.pop()
	name, by = _names_of(rows), {}
	for r in rows:
		day = str(r['date'])[:10]
		if day in group and r.get('coverage') is not None and r.get('n_images') != 0:
			by.setdefault(name[id(r)], {True: [], False: []})[group[day]].append(r['coverage'])
	lost = []
	for n, g in by.items():
		if g[True] and g[False]:
			old, now = (sum(g[k]) / len(g[k]) for k in (False, True))
			if old - now > AEROSOLS_LOST:
				lost.append((now - old, n, old, now))
	return _tell(_aerosols_lost, spec=spec, lost=lost) if lost else None


def _aerosols_lost(each, zones):
	"""The warning of aerosols_warning: EACH and ZONES as in _tell."""
	lost = [y for x in each for y in x['lost']]
	_, n, old, now = min(lost)
	more = f" (and less also in {len(lost) - 1} more {'zone' if zones else 'region'}{'s' if len(lost) > 2 else ''})" if len(lost) > 1 else ''
	return _warn(f"The steps of Landsat 8 and 9 of {_name_of(each[0]['spec'])} have data on {now:.0%} of {zones[n] if zones else n} on average, and those of Landsat 5 "
	      f'and 7 on {old:.0%}{more}. The aerosols filter, on, may be the cause: only Landsat 8 and 9 have it, and it also '
	      'removes some land covers (greenhouses, salt pans, water, shaded slopes), so a part of a change between both may come '
	      f"from the pixels lost. See if the result holds without it: {how_off('aerosols')}.", AerosolsFilterWarning)


def _of_water(spec):
	"""Whether the variable of SPEC is of the water itself (sensors.of_water): what the warnings say of its pixels."""
	from . import sensors, variable
	return variable.kind(spec) == 'catalog' and sensors.of_water(variable.entry_of(spec))


def _other_cover(spec):
	"""The cover without data of SPEC that the warnings give as an example: the land in a variable of the water."""
	return 'land' if _of_water(spec) else 'water'


def _why_no_data(spec):
	"""Why the other pixels of a region may have no data, for the warnings of a small coverage: the pixel filters of SPEC that are
	on, which also remove pixels under a clear sky (the quality flag of the LST of MODIS), and the water or the edge of the
	images."""
	from . import sensors, variable
	entry = variable.entry_of(spec) if variable.kind(spec) == 'catalog' else None
	on = [f for f, yes in sensors.filters(entry, spec.get('quality')).items() if yes] if entry else []
	if not on:
		return f'The others have no data in the images (e.g. {_other_cover(spec)}, or the edge of the images).'
	return (f"The pixel filter{'s' if len(on) > 1 else ''} ({', '.join(on)}) may have removed the others, also under a clear sky if "
	        f'their quality flag is not good enough, or they have no data in the images (e.g. {_other_cover(spec)}, or their edge): compare with '
	        'the result without the filters.')


def no_data(spec, share, compared=None):
	"""What a map of SPEC says of the SHARE (0 to 1) of the pixels of its region without data, which it does not paint: {'percent'
	(0 to 100), 'of' ('region', or 'kept': the pixels that where and exclude_landcover keep), 'why' (None without any: 'value', the
	data have no value there as a result, see masks_are_data; 'filters', its pixel FILTERS or the images; 'images'), 'filters'
	(their names), 'compared' (None, 'periods' in the difference of two, 'z' in their standardized anomaly, 'trend'), 'sum' (of the
	images: a pixel without most of them has none, see composite.WHOLE_SUM), 'text'}."""
	on = [f.replace('_', ' ') for f in removable(spec)]
	why = None if share <= 0 else 'value' if masks_are_data(spec) else 'filters' if on else 'images'
	out = {'percent': round(100 * share, 3), 'of': 'kept' if spec.get('where') or spec.get('exclude_landcover') else 'region',
	       'why': why, 'filters': on, 'compared': compared, 'sum': spec.get('metric') == 'sum'}
	return dict(out, text=no_data_text(out))


def no_data_percent(percent):
	"""PERCENT (0 to 100) of the pixels without data as the maps write it: '3.3%', '12%', 'less than 0.1%', never 0 % nor 100 % of
	a map with some pixels of each."""
	if percent < 0.1:
		return 'less than 0.1%'
	if 99.5 <= percent < 100:
		return 'more than 99%'
	return f'{percent:.1f}%' if percent < 9.95 else f'{percent:.0f}%'


def no_data_text(said):
	"""The sentence of SAID (see no_data), or None without pixels without data."""
	if not said.get('why'):
		return None
	kept = said['of'] == 'kept'
	has, them = ('have', 'them') if kept else ('has', 'it')
	pct = no_data_percent(said['percent'])
	part = f"{pct[0].upper()}{pct[1:]} of {'the pixels that the conditions keep' if kept else 'the region'} {has}"
	if said['why'] == 'value':
		return f'{part} no value in the map.'
	text = f"{part} no data in {'one of the two periods, or in both' if said.get('compared') == 'periods' else 'the map'}: "
	many = 's' if len(said['filters']) > 1 else ''
	few = {'z': ', or too few years of the reference do', 'trend': ', or too few years do'}.get(said.get('compared'), '')
	if said['why'] == 'images':
		return f'{text}no image has a value there{few}.'
	return (f"{text}the pixel filter{many} ({', '.join(said['filters'])}) removed {them} from every image, or {'from too many for a whole sum, or ' if said.get('sum') else ''}no image has a value "
	        f"there{few}. Compare with the map without the filter{many}.")


LOSS_DAYS = 5 * 366  # over more days than these the filters are not counted: too many images for a warning (_lost_text)
FILTER_LOSS = 0.05  # the fraction of a region from which the pixels that a filter removes are named (lost_text)
# filter: (its option in Python, that of the command line, how to turn it off in the QGIS plugin and the Earth Engine app): how_off
FILTER_OFF = {**{f: (f"{{'{f}': false}}", f'--no-{f}', f"uncheck '{f}' in 'Remove pixels with'")
                 for f in ('clouds', 'water', 'snow', 'aerosols')},
              'view_zenith': ("{'view_zenith': false}", '--view-zenith off', "uncheck the view zenith angle")}


def how_off(name):
	"""How to turn the pixel filter NAME off, in the warnings: first in the tools with a window, for who does not write code. The
	assistant says it in its own words (assistant.in_words)."""
	option, command, box = FILTER_OFF[name]
	return f'{box} (QGIS plugin, Earth Engine app); in code, quality {option} (command line: {command})'


def removable(spec):
	"""The pixel filters of SPEC that are on and that the user can turn off (not the fixed ones, as those of the SCF), the ones
	that filter_losses counts and the warnings of a small coverage name."""
	from . import sensors, variable
	if variable.kind(spec) != 'catalog':
		return []
	entry, quality = variable.entry_of(spec), spec.get('quality')
	if sensors.fixed_filters(entry) is not None:
		return []
	return [f for f, on in sensors.filters(entry, quality).items() if on] + (
		['view_zenith'] if sensors.view_zenith_of(entry, quality) is not None else [])


def lost_text(spec, name, lost):
	"""Which of the pixel filters of SPEC leaves the region NAME with data on a part of it, and how to turn it off, from LOST
	(timeseries.filter_losses of the region: the coverage 'now', with 'none' of them and without each one)."""
	from . import sensors
	on = removable(spec)
	names = ', '.join(f.replace('_', ' ') for f in on)
	many = 's' if len(on) > 1 else ''
	now, none = lost['now'], lost['none']
	if none - now < FILTER_LOSS:
		return (f'Its pixel filter{many} ({names}) {"do" if many else "does"} not explain it: without {"them" if many else "it"}, '
		        f'{none:.0%} of {name} has data. The rest has none in the images (e.g. {_other_cover(spec)}, or their edge).')
	main = max(on, key=lambda f: lost.get(f, now))  # the first one, if two are equal
	gain = lost.get(main, now) - now
	if gain < FILTER_LOSS:
		return (f'Its pixel filters ({names}) remove {none - now:.0%} of {name} ({none:.0%} has data without them), but several of them '
		        'the same pixels: turning off only one changes little. Compare with the result without them.')
	text = (f"The {main.replace('_', ' ')} filter removes {gain:.0%} of {name}{', the most of its filters' if many else ''}: without "
	        f'it, {lost[main]:.0%} has data. To turn it off: {how_off(main)}.')
	if main == 'water':
		return text + ('' if sensors.water_permanent(spec.get('quality')) else
		               " Or remove only the permanent water: quality {'water': 'permanent'} (command line: --water permanent).")
	return text + ' But that brings back the pixels that it flags as bad: a longer step or another season is safer.'


def _losses(spec, name, region, steps, scale=None):
	"""What each pixel filter of SPEC takes from the region NAME over STEPS ([(first day, day after the last)]), in Earth Engine
	with REGION (the ee.FeatureCollection): timeseries.filter_losses of it, or None if it cannot be computed (a warning never
	stops the result), without a filter to turn off or over more than LOSS_DAYS."""
	from . import timeseries
	days = sum((dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days for a, b in steps or [])
	if region is not None and 0 < days <= LOSS_DAYS and removable(spec):
		before = _notes.set(apart())  # the images again: their own warnings are already given
		try:
			with silent():
				lost = timeseries.filter_losses(spec, region, steps, scale).get(name, {})
			return lost if 'now' in lost and 'none' in lost else None
		except Exception:  # e.g. too many pixels for one request
			return None
		finally:
			_notes.reset(before)
	return None


def _lost_text(spec, low, region, steps, scale=None, zones=None):
	"""lost_text of the first region of LOW ([(name, fraction with data)], the lowest one first) over STEPS ({name: [(first
	day, day after the last)]}), in Earth Engine with REGION (the ee.FeatureCollection); or _why_no_data if it cannot be
	computed (_losses). ZONES: the names of the zones in the text."""
	name = low[0][0]
	lost = _losses(spec, name, region, steps.get(name), scale)
	return lost_text(spec, zones[name] if zones else name, lost) if lost else _why_no_data(spec)


def _lowest_text(spec, found, bounds, step, name, region, scale=None, zones=None, one=None):
	"""What the warning of the steps FOUND (rows) seen in part adds of the lowest one alone, a request to Earth Engine: the pixel
	filter that removes most of its region and how to turn it off (lost_text). '' without an answer (_losses), or when the
	filters are not what its coverage depends on (another cause: the pixels without a mean of common_pixels, a sum without
	enough images, or a mask that is a result: masks_are_data). ZONES: the names of the zones in the text; ONE: whether the warning
	names only one step (by default, those of FOUND)."""
	if masks_are_data(spec):
		return ''
	seen = [r for r in found if r['coverage'] > 0]
	if not seen:
		return ''
	r = min(seen, key=lambda r: (r['coverage'], str(r['date'])[:10], name[id(r)]))
	window = bounds[str(r['date'])[:10]]
	lost = _losses(spec, name[id(r)], region, [window], scale)
	if not lost or abs(lost['now'] - r['coverage']) >= FILTER_LOSS:
		return ''
	text = lost_text(spec, zones[name[id(r)]] if zones else name[id(r)], lost)
	one = len({str(x['date'])[:10] for x in found}) == 1 if one is None else one
	return f" In {step_label(*window, step, spec.get('season'))}{'' if one else ', the lowest one'}: {text[0].lower()}{text[1:]}"


def _low_names(low, zones=None):
	"""The regions of LOW ([(name, fraction with data)]) in a warning: '11% of Tabernas, 40% of Baza and 2 more regions'; or its
	ZONES, with their names."""
	more = len(low) - PART_NAMED
	return ', '.join(f'{c:.0%} of {zones[n] if zones else n}' for n, c in low[:PART_NAMED]) + (
		f" and {more} more {'zone' if zones else 'region'}{'s' if more > 1 else ''}" if more > 0 else '')


def never_whole_warning(spec, best, least, default, region=None, steps=None, scale=None):
	"""Warn of the regions of BEST ({name: the coverage of its best step}) that no step sees whole: under LEAST (DEFAULT: see
	check_least); with a coverage given, or none, under timeseries.LOW_COVERAGE, unless LEAST leaves all their steps out, which has
	its own warning. With REGION (the ee.FeatureCollection) and STEPS ({name: its best step, (first day, day after the last)}), it
	names the pixel filter that removes most (lost_text)."""
	from . import timeseries
	top = least if default else timeseries.LOW_COVERAGE
	low = sorted(((n, c) for n, c in best.items() if 0 < c < top and (default or c >= (least or 0))), key=lambda x: (x[1], x[0]))
	if low:
		_tell(_never_whole, spec=spec, low=low, default=default, region=region, steps={n: [s] for n, s in (steps or {}).items()}, scale=scale)


def _never_whole(each, zones):
	"""The warning of never_whole_warning: EACH and ZONES as in _tell."""
	x = min(each, key=lambda x: (x['low'][0][1], x['low'][0][0]))  # that of the lowest one
	low = sorted((y for x in each for y in x['low']), key=lambda y: (y[1], y[0]))
	_warn(f"No step of {_name_of(x['spec'])} has data on more than {_low_names(low, zones)}: the values are those of that part, and may "
	      f"not be those of the whole {'zone' if zones else 'region'}{', and the coverage of each step is compared with it' if x['default'] else ''}. "
	      + _lost_text(x['spec'], x['low'], x['region'], x['steps'], x['scale'], zones), PartialCoverageWarning)


def low_coverage_warning(spec, cover, region=None, scale=None):
	"""Warn of the regions of COVER ([(name, fraction of its pixels with data)]) whose statistics (region_stats) are those of less
	than timeseries.LOW_COVERAGE of them; not when the mask of the variable is a result (masks_are_data). With REGION (the
	ee.FeatureCollection), it names the pixel filter that removes most (lost_text), on pixels of SCALE metres."""
	from . import composite, timeseries, variable
	seen, numbered = {}, []  # the regions of the same name, as in _names_of
	for n, c in cover:
		seen[n] = seen.get(n, 0) + 1
		numbered.append((n if seen[n] == 1 else f'{n} ({seen[n]})', c))
	low = sorted(((n, c) for n, c in numbered if c is not None and 0 < c < timeseries.LOW_COVERAGE), key=lambda x: (x[1], x[0]))
	if low and not variable.is_static(spec) and not masks_are_data(spec):
		days = [(a.isoformat(), b.isoformat()) for _, a, b in composite.windows(spec['period'], spec.get('season'))] if spec.get('period') else []
		_warn(f'{_name_of(spec)} has data only on {_low_names(low)}: the statistics are those of that part, and may not be those '
		      f'of the whole region. {_lost_text(spec, low, region, {low[0][0]: days}, scale)}', PartialCoverageWarning)


def _names_of(rows):
	"""{id of each of ROWS (of a series): the name of its feature}, those of the same name numbered from the second one, as in
	the analyses: 'Baza', 'Baza (2)'. The rows of the two periods of a comparison (period) are apart."""
	seen, out = {}, {}
	for r in rows:
		key = (r['region'], str(r['date'])[:10], r.get('period'))
		seen[key] = seen.get(key, 0) + 1
		out[id(r)] = r['region'] if seen[key] == 1 else f"{r['region']} ({seen[key]})"
	return out


def _partial_step(row, name, bounds, step, left, season=None):
	return {'region': name, 'step': bounds[0], 'label': step_label(*bounds, step, season),
	        'coverage': None if row.get('coverage') is None else round(row['coverage'], 4), 'n_images': row.get('n_images'), 'left_out': bool(left),
	        **({'period': row['period']} if row.get('period') else {})}


def _no_data_warning(each, zones):
	"""The warning of the rows found without any pixel with data over their region, in steps with images of others or with images
	whose pixels the filters removed (seen_in_part): EACH and ZONES as in _tell."""
	spec, step, bounds, of = each[0]['spec'], each[0]['step'], {}, {}
	for x in each:
		bounds.update(x['bounds'])
		for r in x['found']:
			n = x['name'][id(r)]
			of.setdefault(str(r['date'])[:10], []).append(zones[n] if zones else n)
	every = sorted(zones.values() if zones else set(each[0]['name'].values()))

	def where(names):
		names = sorted(set(names))
		return '' if len(every) == 1 else f" ({', '.join(names[:3])}{f' and {len(names) - 3} more' if len(names) > 3 else ''})"
	days = sorted(of)
	many = len(days) > 1
	_warn(f"{_name_of(spec)} has no data over {_some(len(every) > 1, zones)} in {len(days)} "
	        f"step{'s' if many else ''}, which {'have' if many else 'has'} no value: "
	        + ', '.join(step_label(*bounds[d], step, spec.get('season')) + where(of[d]) for d in days[:MANY_STEPS])
	        + (f' and {len(days) - MANY_STEPS} more' if len(days) > MANY_STEPS else '')
	        + '. There are no images of it, or the pixel filters removed all their pixels.'
	        + _fill_advice(spec, [bounds[d] for d in days]), PartialCoverageWarning)


def jump(found, covered, name):
	"""(The first day from which the coverage is another, whether it is greater) when the coverage of the regions jumps at a date: in
	each region with steps left out (FOUND, of the rows COVERED; NAME: {id of a row: its region}) they are all its steps with a value
	before that date, or all those from it, with JUMP_YEARS or more different years on each side, and it is the same date in all of them. Else None.
	It is what a change of the images or of their processing does (the Chl-a of MODIS in the Mar Menor: 3 pixels until 2021, 8 from
	2022), or a lasting change of the ground that a pixel filter removes (the lava, taken for water), and not the clouds or the snow,
	which come and go."""
	left, by = {id(r) for r in found}, {}
	for r in covered:
		if r.get('value') is not None:
			by.setdefault(name[id(r)], []).append((str(r['date'])[:10], id(r) in left))
	dates = set()
	for steps in by.values():
		steps.sort()
		low = [x for _, x in steps]
		if not any(low):
			continue
		k = next((i for i, x in enumerate(low) if x != low[0]), 0)
		if min(len({d[:4] for d, _ in part}) for part in (steps[:k], steps[k:])) < JUMP_YEARS or len(set(low[k:])) > 1:
			return None
		dates.add((steps[k][0], low[0]))
	return dates.pop() if len(dates) == 1 else None


def _most_left_out(found, covered, bounds, step, least, default, name, can_common, common, season=None):
	"""What the warning of the steps FOUND (rows) left out adds on how to keep more of them: when the coverage jumps at a date (jump),
	the common pixels, or only one side of it if the analysis cannot compare them (CAN_COMMON; not in a comparison, whose periods are
	its sides); else, when they are more than half of
	the steps with a value, what this analysis does not use yet: a longer STEP than the annual one does not exist, a smaller
	min_coverage only if it keeps more, and the common pixels if they are not on (COMMON)."""
	valued = [r for r in covered if r.get('value') is not None]
	most = 2 * len({str(r['date'])[:10] for r in found}) > len({str(r['date'])[:10] for r in valued})
	text = ' That is more than half of the steps with a value' if most else ''
	at = None if common else jump(found, covered, name)
	if at and (can_common or not any(r.get('period') for r in found)):
		label = step_label(*bounds[at[0]], step, season)
		return (f"{text}{'.' if text else ''} From {label} on, the steps see {'more' if at[1] else 'less'} of the region than before, as when "
		        'the images, their processing or what the pixel filters remove changes: '
		        + ('compare the common pixels (common_pixels true, with min_coverage 0) and look whether their values jump on that date too.' if can_common else
		           'compare only the steps of one side of that date.'))
	if not most:
		return ''
	left = {id(r) for r in found}
	ways = [] if step == 'annual' else ['a longer step (e.g. annual, with a season)']
	if (default or least > LESS_COVERAGE) and sum(r['coverage'] >= LESS_COVERAGE for r in valued) > sum(id(r) not in left for r in valued):
		ways.append(f'a smaller min_coverage (e.g. {LESS_COVERAGE})')
	if can_common and not common:
		ways.append('common_pixels with min_coverage 0')
	if common:  # the smaller one is not needed: each step is compared with the same pixels
		ways = [w for w in ways if 'min_coverage' not in w] + ['min_coverage 0, as the common pixels are on,']
	return text + (f": {' or '.join([', '.join(ways[:-1]), ways[-1]] if len(ways) > 1 else ways)} would keep more of them" if ways else '') + '.'


def _part_warning(each, zones):
	"""The warning of the steps found (rows) seen in part (seen_in_part): EACH and ZONES as in _tell. Those of several zones are one:
	the steps that all the zones share, the others of each zone (_by_zone), and the advice once, for the lowest step of all."""
	x = each[0]
	spec, step, least, default, keep = (x[k] for k in ('spec', 'step', 'least', 'default', 'keep'))
	bounds, by, of = {}, {}, {n: set() for n in (zones or {}).values()}
	for y in each:
		bounds.update(y['bounds'])
		for r in y['found']:
			day = str(r['date'])[:10]
			by[day] = min(by.get(day, 1), r['coverage'])
			if zones:
				of[zones[y['name'][id(r)]]].add(day)

	def label(day):
		return step_label(*bounds[day], step, spec.get('season'))
	days, shared, others = _by_zone(of, label) if zones else (by, False, '')
	first = sorted(days, key=lambda d: (by[d], d))[:PART_NAMED]
	named = ', '.join(f'{label(d)} ({share_text(by[d], least)})' for d in sorted(first))
	more = f', and {len(days) - PART_NAMED} more with a greater coverage' if len(days) > PART_NAMED else ''
	regions = {y['name'][id(r)] for y in each for r in y['covered']}
	where = 'every zone' if shared else _some(zones or len(regions) > 1, zones)
	total = len({str(r['date'])[:10] for y in each for r in y['covered']})
	text = (f'{len(days)} of the {total} steps of {_name_of(spec)} {"has" if len(days) == 1 else "have"} data on less than {round(100 * least, 1):g}% of '
	        f'{where}{" (of what its best step sees)" if default else ""}: {named}{more}. {others}')
	one = len(by) == 1
	its = 'Its value is that' if one else 'Their values are those'
	unlike = 'which may not be like the others' if _of_water(spec) else 'which may be the driest or the greenest ones'
	if not keep:
		text += (f'{its} of the pixels seen, {unlike}, so {"it is" if one else "they are"} left '
		         'out (min_coverage: another fraction, of all the pixels, or 0 to keep them all).')
		text += _half_text(each, zones)
		if step == 'monthly':  # e.g. the winter of a mountain with snow
			apart = _apart(each) if zones else each
			gone = [_months_gone(y) for y in apart]
			months = sorted(set().union(*gone))
			if months:
				every = not zones or len(apart) == len(zones) and all(g == set(months) for g in gone)
				text += f" No year is left of month{'s' if len(months) > 1 else ''} {', '.join(months)}{'' if every else ' in some of the zones'}."
	elif x['left_out']:  # an analysis that compares steps, of data whose mask may be a result
		text += (f'{"It is" if one else "They are"} not left out, because here a pixel without data may be a result, not a gap: '
		         'give min_coverage to leave them out.')
	else:
		text += f'{its} of the pixels seen, {unlike}: do not compare {"it" if one else "them"} with the others.'
	seen = [y for y in each if any(r['coverage'] > 0 for r in y['found'])]
	low = min(seen, key=lambda y: min(r['coverage'] for r in y['found'] if r['coverage'] > 0)) if seen else x  # that of the lowest step
	_warn(text + _fill_advice(spec, [bounds[d] for d in by])
	      + _lowest_text(low['spec'], low['found'], low['bounds'], step, low['name'], low['region'], low['scale'], zones, one), PartialCoverageWarning)


def _apart(each):
	"""What _part_warning found in EACH call, one for each zone: a call has that of several regions."""
	out = []
	for x in each:
		for n in dict.fromkeys(x['name'][id(r)] for r in x['found']):
			out.append(dict(x, **{k: [r for r in x[k] if x['name'][id(r)] == n] for k in ('found', 'covered')}))
	return out


def _months_gone(found):
	"""The months ('01') of the rows covered of what _part_warning FOUND in which no year is left."""
	left = {id(r) for r in found['found']}
	valued = [r for r in found['covered'] if r.get('value') is not None]
	return {str(r['date'])[5:7] for r in valued} - {str(r['date'])[5:7] for r in valued if id(r) not in left}


def _half_text(each, zones):
	"""_most_left_out of what _part_warning found: EACH and ZONES as in _tell. Of several zones, that of the one that loses most of
	its steps, with its name and how many more have such a text."""
	said = []
	for x in _apart(each) if zones else each:
		text = _most_left_out(x['found'], x['covered'], x['bounds'], x['step'], x['least'], x['default'], x['name'],
		                      str(x['stat'] or 'mean').strip().lower() == 'mean' and x['step'] != 'daily', x['common'], x['spec'].get('season'))
		if text:
			said.append((-len(x['found']) / len(x['covered']), x['name'][id(x['found'][0])], text))
	if not said or not zones:
		return said[0][2] if said else ''
	_, name, text = min(said)
	more = len(said) - 1
	text = text.strip()
	return f" In {zones[name]}{f' and {more} more' if more else ''}: {text[0].lower()}{text[1:]}"


def _add_satellites(spec, items, bounds, region, numbered=()):
	"""Into ITEMS (partial_steps) the number of the images over each region and the satellites that took them (Landsat and
	Sentinel-2: variable.satellites), of the SATELLITES_OF with the smallest coverage. Not of the regions that share
	their name (NUMBERED: 'Baza (2)'), whose images cannot be told apart."""
	from . import variable
	if not items or region is None:
		return
	shared = {n for n in numbered} | {n.rsplit(' (', 1)[0] for n in numbered}
	items = [x for x in items if x['region'] not in shared]
	asked = sorted(items, key=lambda x: x['coverage'])[:SATELLITES_OF]
	got = variable.satellites(spec, region, [(x['region'], *bounds[x['step']]) for x in asked])
	for x, names in zip(asked, got or []):
		x['n_images'], x['satellites'] = sum(names.values()), sorted(names)


def filtered_warning(spec, left_out=False):
	"""Warn that a map of the sum of SPEC adds only the images that its pixel filters leave on each pixel
	(variable.filtered_sum), or, with LEFT_OUT, that each pixel is without the steps with less than WHOLE_SUM of them (the
	maps of the trends, the comparisons, the recovery and the breaks); nothing if no filter takes images out."""
	from . import variable
	if not variable.filtered_sum(spec):
		return None
	if left_out:
		return _warn(f'The sum of {_name_of(spec)} leaves out, on each pixel, the steps in which {_filters_text(spec)} removed '
		             f'more than {1 - WHOLE_SUM:.0%} of the images: a pixel without enough steps left has no value.{FILTERED_ADVICE}')
	return _warn(f'The sum of {_name_of(spec)} adds only the images that {_filters_text(spec)} left on each pixel, so it is '
	             f'lower than the total where more were removed.{FILTERED_ADVICE}')


def _days_with_data(spec, entry, today=None):
	"""(the data of SPEC, with the ENTRY of the catalog or None, their first day, their last day until TODAY), 'YYYY-MM-DD';
	the days None without known dates."""
	if entry is not None:
		found, days = ([], 1) if entry.get('static') else (parts(entry, spec.get('quality')), step_days(entry))
	else:
		rec = _records().get(spec.get('collection')) or {}
		found, days = [(spec.get('collection'), rec.get('start'), _last_image(rec))] if rec else [], ASSET_STEP
	start, end = _dates_of(found)
	if not start:
		return found, None, None
	stop = today or dt.date.today()
	if end:
		stop = min(stop, dt.date.fromisoformat(end) + dt.timedelta(days=days - 1))
	return found, start, stop.isoformat()


def _after(spec):
	"""The day after the last one ('YYYY-MM-DD') of the period of SPEC."""
	return (dt.date.fromisoformat(str(spec['period'][1])[:10]) + dt.timedelta(days=1)).isoformat()


def whole_end(spec, steps, step, bounds):
	"""The day after the last one ('YYYY-MM-DD') of the whole step BOUNDS (first day, day after the last) of STEPS: that
	of its season, month or 16 days when the period of SPEC ends inside it, so that a season is not over also if the
	period ends today; else that of BOUNDS. Without a season, neither for an annual STEP (see cut_years) nor for a
	single step (some days chosen on purpose, e.g. to compare the same ones of two years)."""
	from . import composite
	a, b = bounds
	if not step or not spec.get('period'):
		return b
	season, first = spec.get('season'), dt.date.fromisoformat(a)
	if b != _after(spec) or not season and (step == 'annual' or len(steps) < 2):
		return b
	if step == '16-day' and _from_january(spec, steps):
		return max(b, _part_of_16(a, season)[1])
	# the window of the year or of the season with the first day, not cut by the period
	window = composite.windows([a, (first + dt.timedelta(days=366)).isoformat()], season)[0]
	end = window[2] if step == 'annual' else composite.bins(window, step)[0][2]
	return max(b, end.isoformat())


def _from_january(spec, steps):
	"""Whether the 16 days of STEPS of SPEC count from 1 January (trends.seasonal_bins), and not from the first day of the
	period, or of the season of each year (timeseries.bins)."""
	from . import trends
	spec = dict(spec, season=spec.get('season'))
	return {tuple(s) for s in steps} <= {(a, b) for _, _, a, b in trends.seasonal_bins(spec, '16-day')}


def _part_of_16(day, season):
	"""(first day, day after the last) of the 16 days of the year (trends.seasonal_bins) with DAY, within its year and SEASON."""
	from . import composite, trends
	first = dt.date.fromisoformat(day)
	begin = composite.windows([(first - dt.timedelta(days=366)).isoformat(), day], season)[-1][1]
	end = composite.windows([day, (first + dt.timedelta(days=366)).isoformat()], season)[0][2]
	a, b = trends._part_span('16-day', trends.part_of('16-day', first), first.year)
	return max(a, begin).isoformat(), min(b, end).isoformat()


def whole_start(spec, steps, step, bounds):
	"""The first day ('YYYY-MM-DD') of the whole step BOUNDS (first day, day after the last) of STEPS, when the period of
	SPEC starts inside it, as whole_end for its last day: that of its season, its month or, in the trends (whose 16 days
	count from 1 January: trends.seasonal_bins), its 16 days; else that of BOUNDS."""
	from . import composite
	a, _ = bounds
	if not step or not spec.get('period') or a != str(spec['period'][0])[:10]:
		return a
	season, first = spec.get('season'), dt.date.fromisoformat(a)
	if not season and (step == 'annual' or len(steps) < 2):
		return a
	if step == '16-day':
		return _part_of_16(a, season)[0] if _from_january(spec, steps) else a
	begin = composite.windows([(first - dt.timedelta(days=366)).isoformat(), a], season)[-1][1]  # its season or its year
	if step == 'monthly':
		begin = max(begin, first.replace(day=1))
	return begin.isoformat()


def whole_period(spec, steps, step, today=None):
	"""The period [first day, last day] of SPEC without those of its STEPS (of STEP, in order) that partial_sums leaves
	out, with its warnings; that of SPEC if there are none. ValueError if no step is whole."""
	from . import variable
	left = partial_sums(spec, steps, spec['metric'], True, today, step)
	if not left:
		return spec['period']
	entry = variable.entry_of(spec) if variable.kind(spec) == 'catalog' else None
	_, start, stop = _days_with_data(spec, entry, today)
	kept = [(a, b) for a, b in steps if (a, b) not in left and a <= stop and b > start]
	if not kept:
		cut = any(whole_start(spec, steps, step, s) != s[0] or whole_end(spec, steps, step, s) != s[1] for s in left)
		raise ValueError(f"the period {spec['period'][0]} to {spec['period'][1]} of {_name_of(spec)} has no "
		                 f"{'season' if spec.get('season') else 'year' if step == 'annual' else 'step'} with data in all its days"
		                 + (f" ({' to '.join(spec['season'])}): choose a period of whole seasons, or a season with only the days that you want to compare"
		                    if cut and spec.get('season') else ': choose a period of whole years, or a season with the same months of '
		                    'every year' if step == 'annual' and not spec.get('season') else ''))
	return [kept[0][0], (dt.date.fromisoformat(kept[-1][1]) - dt.timedelta(days=1)).isoformat()]


def cut_years(spec, steps, step, metric, data, today=None):
	"""The annual STEPS ([(first day, day after the last)], those with some day of the DATA: their first and last day) of
	SPEC that are only a part of a year, or of its season, as its period cuts it or as it is not over yet: in the METRICS that
	add up (is_sum) or look for the end of the snow, any day less; in the others, from CUT_DAYS days less, as in a monthly
	mean of WMO-No. 1203 (4.4.1), whose year has no value either without one of its months (4.3.3), as those of the data
	with an image a month. The days before the
	first image, or after the last one of data that ended, are not of the period: a mean has them in the rule of the gaps
	(thin), and here only when the period cuts the year too, so that a period from the first image and another from that 1
	January keep the same years. None for another STEP, nor for the total or the snow melt-out day of a season, with their own
	rule (partial_sums)."""
	from . import composite
	total, melt = is_sum(metric), composite.is_melt(metric)
	if step != 'annual' or spec.get('season') and (total or melt):
		return []
	start, stop = (dt.date.fromisoformat(d) for d in data)
	today = today or dt.date.today()
	monthly = str((_calendar_entry(spec) or {}).get('tr') or '').strip().lower() == 'monthly'
	out = []
	for s in steps:
		a = dt.date.fromisoformat(s[0])
		year = ((whole_start(spec, steps, step, s), whole_end(spec, steps, step, s)) if spec.get('season') else
		        (f'{a.year}-01-01', f'{a.year + 1}-01-01'))
		first, after = (dt.date.fromisoformat(d) for d in year)
		end = dt.date.fromisoformat(s[1])
		over = min(end, today + dt.timedelta(days=1))
		if monthly:  # an image a month, of its day 1 and of the whole month: any of them less, or a December that is not over
			months = [d for d in (dt.date(first.year + k // 12, k % 12 + 1, 1) for k in range(24)) if first <= d < after]
			if not months:  # a season of some days without a day 1: no image at all
				continue
			lost = [d for d in months if not a <= d < over and (total or start <= d and (stop >= today or d <= stop))]
			days = sum(max(a, start) <= d < over and d <= stop for d in months)
			if lost or after > today + dt.timedelta(days=1) and stop >= today or not total and s != year and days / len(months) < WHOLE_IMAGES:
				out.append(s)
			continue
		if total or melt:
			lost = (0 if melt else (a - first).days) + (after - over).days
			if lost > 0:
				out.append(s)
			continue
		last = after if stop >= today else min(after, stop + dt.timedelta(days=1))  # of the data
		lost = max(0, (a - max(first, start)).days) + max(0, (last - over).days)
		share = (min(last, over) - max(a, start)).days / (after - first).days
		if lost >= CUT_DAYS or s != year and share < WHOLE_IMAGES:
			out.append(s)
	return out


def _yearly(entry, wins, season):
	"""(the error or None, [the texts of its warnings]) of the windows WINS (composite.windows) of the period, with its
	SEASON, of a variable of the catalog ENTRY with one image per year (composite.is_yearly), dated on its 1 January: a
	window without a 1 January has no data."""
	def dated(first, after):
		return any(first <= dt.date(y, 1, 1) < after for y in (first.year, first.year + 1))

	def days(w):
		return f'{w[1].isoformat()} to {(w[2] - dt.timedelta(days=1)).isoformat()}'
	what = (f"{entry['index']} ({entry['sensor']}) has one image per year, dated on its 1 January, with the value of the "
	        'whole year')
	without = [w for w in wins if not dated(w[1], w[2])]
	if len(without) == len(wins):
		y = wins[0][1].year
		return f'{what}: ' + ('the season asked for has no 1 January, so it has no data. Compute it without a season.'
		                      if season else f'the period asked for, {days((None, wins[0][1], wins[-1][2]))}, has no 1 January, so it '
		                      f'has no data. Choose whole years, e.g. {y}-01-01 to {y}-12-31.'), []
	out = []
	if without:
		out.append(f"{what}: {', '.join(days(w) for w in without)} has no 1 January, so it has no data.")
	if season:
		out.append(f'{what}: the value of each season is that of the whole year of its 1 January, not that of the season.')
	return None, out


def _verdict(spec, entry=None, today=None):
	"""(the error of the period of SPEC or None, [the texts of its warnings]): see check."""
	from . import composite, sensors
	if entry is not None:
		if entry.get('static'):
			return None, []
		quality = spec.get('quality')
		if sensors.landsat7_mode(quality) == 'fill' and sensors.LANDSAT7_STEPS not in quality:
			quality = dict(quality, landsat7=True)  # any day may take the images of Landsat 7: its steps are not known yet
		found, step = parts(entry, quality), step_days(entry)
	else:
		asset = spec.get('collection')
		rec = _records().get(asset) if asset else None
		if not rec or rec.get('type') != 'image_collection':
			return None, []
		found, step = [(asset, rec.get('start'), _last_image(rec))], ASSET_STEP
	if not any(p[1] for p in found):
		return None, []
	wins = composite.windows(spec['period'], spec.get('season'))
	first, last = wins[0][1], wins[-1][2] - dt.timedelta(days=1)
	a, b = first.isoformat(), last.isoformat()
	season = ' (in its season)' if spec.get('season') else ''
	today = today or dt.date.today()
	if first > today:  # whatever the data: also those that ended (the warning below would say they may have images)
		return (f'The period asked for{season}, {a} to {b}, begins after today ({today.isoformat()}): there are no '
		        f'images of {_text_of(found)} for it yet.'), []
	yearly = []
	if composite.is_yearly(entry):
		error, yearly = _yearly(entry, wins, spec.get('season'))
		if error:
			return error, []
	start, end = _dates_of(found)
	inside = [p for p in found if _overlaps(p, a, b)]
	if not inside:
		data = _text_of(found)
		if start and b < start:
			return (f'The images of {data} start on {start}: the period asked for{season}, {a} to {b}, ends before them '
			        f'and has no data. Choose a period from {start} on.'), []
		if end and a > end:  # a warning, not an error: the copy of the index may be older than their last images
			return None, [f'The images of {data} end on {end} (in the copy of the Earth Engine data catalog of '
			              f'{checked()}): the period asked for{season}, {a} to {b}, begins after them, so it may have no '
			              'data, unless Earth Engine has added images since.']
		before = max((p[2] for p in found if p[2] and p[2] < a), default=None)
		after = min((p[1] for p in found if p[1] and p[1] > b), default=None)
		if before and after:
			gap = ((dt.date.fromisoformat(before) + dt.timedelta(days=1)).isoformat(),
			       (dt.date.fromisoformat(after) - dt.timedelta(days=1)).isoformat())
			seven = ('' if entry is None or entry.get('col') != LANDSAT else ' Or add Landsat 7 after 2003, with the '
			         'gaps of its scan line corrector, which has images then (quality landsat7: "gap", only from 2011-11-18 to '
			         '2013-03-17, "fill", only in the steps that the others see on less than 80 % of the region or on few of their days, or true).')
			return (f'The images of {data} have none from {gap[0]} to {gap[1]}: the period asked for{season}, {a} to '
			        f'{b}, has no data. Choose a period before or after those days.{seven}'), []
		return None, []
	out = []
	data = _text_of(inside)
	if start and a < start:
		days = (dt.date.fromisoformat(start) - first).days
		out.append(f'The images of {data} start on {start}: the period asked for{season} begins on {a}, so '
		           f"{_missing('first', days)}.")
	if end:
		covered = dt.date.fromisoformat(end) + dt.timedelta(days=step - 1)
		if last > covered:
			out.append(f'The images of {data} end on {end}: the period asked for{season} ends on {b}, so '
			           f"{_missing('last', (last - covered).days)}.")
	return None, out + yearly


def check(spec, entry=None, today=None):
	"""Check the period of SPEC (a spec of monitoreo.variable with period and season; ENTRY, its entry of the catalog
	if it is one of its variables, else the data given by its ID, spec['collection']) against the dates of its images
	(see parts and of_asset), without Earth Engine: ValueError if it has no image of them (it ends before the first,
	falls in a gap between collections, or begins after TODAY, by default today); otherwise the warnings of the days
	without data, [texts] (empty if none), each also noted for the answer of the call (see collect) and given as a
	Python warning (DataDatesWarning): the period begins before the first image, or ends after the last image of data
	that ended (and the days it covers, step_days), or begins after it (Earth Engine may have added images since the
	copy of the index). Nothing for the fixed layers and the data without known dates. With them, the warning of a
	variable of Landsat that is not harmonized, if the call takes its values from Landsat 5 or 7 and from Landsat 8 or 9
	(see sensors_warning), and that of the scenes of Landsat 5 left out (see faulty_warning)."""
	error, found = _verdict(spec, entry, today)
	if error:
		raise ValueError(error)
	out = [_warn(w) for w in found]
	crossed = sensors_warning(spec, entry)
	stripes = landsat7_warning(spec, entry)
	faulty = faulty_warning(spec, entry)
	provisional = not_filled_warning(spec, entry)
	return out + [w for w in (crossed, stripes, faulty, provisional) if w]


def not_filled_warning(spec, entry):
	"""The warning that a part of the period of SPEC of the variable ENTRY has images whose gaps are not filled yet (the ET
	and the LE of MODIS after the last image of MOD16A2GF: sensors.GAP_FILLED), whose values will change a little; None if
	not."""
	from . import composite, sensors
	if entry is None or entry.get('col') not in sensors.GAP_FILLED or not spec.get('period'):
		return None
	(filled, _, last), (recent, _, _) = parts(entry)
	after = min(dt.date.fromisoformat(last) + dt.timedelta(days=step_days(entry)), dt.date(int(last[:4]) + 1, 1, 1))
	if all(b <= after for _, _, b in composite.windows(spec['period'], spec.get('season'))):
		return None
	return _warn(f"The values of {entry['index']} ({entry['sensor']}) from {after.isoformat()} on are provisional: they come from "
	             f'{recent}, without the gaps left by the clouds filled, and those before from {filled}, with them filled, which '
	             'is made once a year. Their annual value may change by some 5 %, and that of a month by more: do not read a '
	             'small change there as real.')


def landsat7_warning(spec, entry):
	"""The warning that the values of the variable of Landsat ENTRY in the period of SPEC (with its season and quality
	landsat7) come in part from images of Landsat 7 after the failure of its scan line corrector, with about 22 % of
	their pixels without data, in stripes (see sensors.LANDSAT7): noted for the answer of the call and given as a Python
	warning (Landsat7Warning), once in a call; None if its period has none of them."""
	from . import composite, sensors
	if entry is None or entry.get('col') != LANDSAT or entry.get('static') or not spec.get('period'):
		return None
	mode = sensors.landsat7_mode(spec.get('quality'))
	if mode is None or mode == 'fill':  # its steps are not known yet (variable.filled, which warns of them)
		return None
	wins = composite.windows(spec['period'], spec.get('season'))
	a, b = wins[0][1].isoformat(), (wins[-1][2] - dt.timedelta(days=1)).isoformat()
	failure = sensors.LANDSAT7['slc_failure']
	after = (dt.date.fromisoformat(failure) + dt.timedelta(days=1)).isoformat()
	seven = [p for p in parts(entry, spec.get('quality')) if p[0] == sensors.LANDSAT7['collection'] and
	         (p[2] is None or p[2] > failure)]  # its parts after the failure
	used = [(max(p[1] or after, after, a), min(p[2] or b, b)) for p in seven if _overlaps(p, a, b)]
	used = [u for u in used if u[0] <= u[1]]
	if not used:
		return None
	days = ', '.join(f'{u[0]} to {u[1]}' for u in used)
	late = max(u[1] for u in used)
	hour = ''
	if entry.get('index') == 'LST' and late > sensors.LANDSAT7_LST:
		table = LANDSAT_HOUR['LE07']
		year = min(int(late[:4]), max(table))
		hour = (f' In {year} it passed about {-table[year]} minutes earlier than Landsat 8, when the surface has warmed less, so its '
		        'LST is lower.')
	return _warn(f"Part of the values come from Landsat 7 after the failure of its scan line corrector on {failure} "
	             f"(quality landsat7{': gap' if mode == 'gap' else ''}): its images of {days} have about "
	             f"{round(100 * sensors.LANDSAT7['no_data'])} % of their pixels without data, in stripes that widen "
	             'towards the edges of the scene, so a step with few images may have no value in those stripes, or show '
	             'them. Its reflectance is that of ETM+, not that of OLI (Landsat 8 and 9; Roy et al. 2016, '
	             f'https://doi.org/10.1016/j.rse.2015.12.024).{hour}', Landsat7Warning)


def faulty_warning(spec, entry):
	"""The warning that the period of SPEC (with its season) of the variable of Landsat ENTRY has days of sensors.FAULTY,
	whose scenes of Landsat 5 are left out, as its shutter is in the images; the snow and the albedo keep most of them
	(all but those of sensors.FAULTY_SNOW and those that USGS flags), and their warning says so: noted for the answer of the call and given as a Python warning
	(FaultyScenesWarning), once in a call; None if it has none of them."""
	from . import composite, sensors
	if entry is None or entry.get('col') != LANDSAT or entry.get('static') or not spec.get('period'):
		return None
	(days,) = sensors.FAULTY.values()
	wins = composite.windows(spec['period'], spec.get('season'))
	days = [d for d in days if any(a.isoformat() < d[1] and b.isoformat() > d[0] for _, a, b in wins)]
	if not days:
		return None
	named = join([f'{a} to {(dt.date.fromisoformat(z) - dt.timedelta(days=1)).isoformat()}' for a, z in days])
	stripes = ('the shutter of its calibration in them, as two bands of dark stripes '
	           '(https://www.usgs.gov/landsat-missions/shutter-synchronization-anomalies)')
	return _warn(f'Some images of Landsat 5 of {named} may have {stripes}. The variables of the snow and the albedo need every '
	             'date, so they only leave out those that USGS flags (March to May 2002) and those of 2002-04-05: take the values '
	             'of those days with care.' if entry['index'] in sensors.KEEP_SATURATED else
	             f'All the images of Landsat 5 of {named} are left out, also the good ones (not in the variables of the snow nor in '
	             f'the albedo): many of them have {stripes}. Those days only have the images of Landsat 7, so a step with them has '
	             'fewer images and may have less data: look at its number of images and its coverage.', FaultyScenesWarning)


def filled_warning(spec, found, step=None):
	"""The warning of the steps FOUND ({(first day, day after the last): (coverage without Landsat 7, with it), or a text of
	thin}) of SPEC that take the images of Landsat 7 after 2003 (quality landsat7 'fill': variable.filled)."""
	from . import sensors
	if not found:
		return None

	days = any(isinstance(c, str) and ' to ' in c for c in found.values())  # those seen on few of their days (days_in_part)

	def text(s):
		c = found[s]
		name = step_label(*s, step, spec.get('season'))
		return f'{name} ({share_text(c[0], sensors.LANDSAT7_FILL)} to {c[1]:.0%})' if isinstance(c, tuple) else f'{name} ({c})'
	steps = sorted(found)
	named = ', '.join(text(s) for s in steps[:MANY_STEPS]) + (
		f' and {len(steps) - MANY_STEPS} more' if len(steps) > MANY_STEPS else '')
	return _warn(f'{_name_of(spec)} also takes the images of Landsat 7 after {sensors.LANDSAT7["slc_failure"]} (quality landsat7: '
	             f'fill) in {len(steps)} step{"s" if len(steps) > 1 else ""}, which Landsat 5, 8 and 9 see on less than '
	             f'{sensors.LANDSAT7_FILL:.0%} of the region{f" or on less than {MIN_DAYS:.0%} of their days" if days else ""} (in brackets, '
	             f'the region{" or the days" if days else ""} seen without it and with it): {named}. About '
	             f'{round(100 * sensors.LANDSAT7["no_data"])} % of the pixels of each of its images have no data, in stripes, and '
	             'its reflectance is that of ETM+, not that of OLI (Roy et al. 2016, '
	             'https://doi.org/10.1016/j.rse.2015.12.024).', Landsat7Warning)


def landsat_sensors(spec, entry):
	"""The sensors of Landsat whose images MonitorEO reads for the period of SPEC (with its season and its quality) of
	the variable of Landsat ENTRY: a set of 'TM/ETM+' (Landsat 5 and 7) and 'OLI' (Landsat 8 and 9); empty for the
	variables of other data."""
	if entry is None or entry.get('col') != LANDSAT or entry.get('static') or not spec.get('period'):
		return set()
	from . import composite, sensors
	sensor = {c: 'OLI' if bands is sensors.LANDSAT_89 else 'TM/ETM+' for c, bands, _ in sensors.LANDSAT}
	wins = composite.windows(spec['period'], spec.get('season'))
	a, b = wins[0][1].isoformat(), (wins[-1][2] - dt.timedelta(days=1)).isoformat()
	return {sensor[p[0]] for p in parts(entry, spec.get('quality')) if p[0] in sensor and _overlaps(p, a, b)}


def counts(spec):
	"""Whether SPEC only counts the images or the valid observations of its variable (all its metrics, 'metrics' or
	'metric', are count, as image_count): counts that do not depend on the reflectance of each sensor."""
	m = spec.get('metrics') or spec.get('metric')
	ms = m if isinstance(m, (list, tuple)) else [m]
	return bool(ms) and all(str(x).strip().lower() == 'count' for x in ms)


def unharmonized(spec, entry):
	"""The warning that the variable of Landsat ENTRY is not harmonized with the quality of SPEC (a spec of
	monitoreo.variable, whose quality has harmonize when it is on; see sensors.no_harmonize), for when its values come
	from Landsat 5 or 7 and from Landsat 8 or 9; None if it is harmonized or is not of Landsat."""
	from . import sensors
	if entry is None or entry.get('col') != LANDSAT:
		return None
	why = sensors.no_harmonize(entry)
	if not why and sensors.harmonize(spec.get('quality')):
		return None
	cause = (f'It cannot be harmonized: {why}.' if why else
	         'Its harmonization, on by default, is off (quality harmonize: false).')
	return (f"{entry.get('index')} ({entry.get('sensor')}) is not harmonized between Landsat 5 and 7 (TM, ETM+) and "
	        'Landsat 8 and 9 (OLI), and its values come from both: each sensor sees the same surface a little '
	        'differently, so part of a change or a trend may come from the change of sensor (Landsat 8 began in 2013), '
	        f'not from the surface. {cause}')


def sensors_warning(spec, entry):
	"""The warning of a variable of Landsat that is not harmonized (see unharmonized), if the call takes its values
	from Landsat 5 or 7 and from Landsat 8 or 9: in the period of SPEC (it crosses 2013), or in it and in another period
	of the same call (the call notes the sensors of each variable, see Notes; a comparison of a period before 2013 with
	one after). Noted for the answer of the call and given as a Python warning (LandsatSensorsWarning), once in a call;
	None if not, nor for a spec that only counts images or valid observations (see counts)."""
	text = None if counts(spec) else unharmonized(spec, entry)
	seen = landsat_sensors(spec, entry) if text else set()
	if not seen:
		return None
	notes = _notes.get()
	if notes is not None:
		mine = notes.landsat.setdefault(_label.get() + text, set())
		mine |= seen
		seen = mine
	return _warn(text, LandsatSensorsWarning) if len(seen) > 1 else None


def refused(spec, entry=None, today=None):
	"""The error of check for the period of SPEC (see check), or None if it has images; without warnings."""
	return _verdict(spec, entry, today)[0]


def _text_of(found):
	ids = list(dict.fromkeys(p[0] for p in found))  # Landsat 7 once, also in two parts (quality landsat7 'gap')
	return text(ids, join_titles([title(i) for i in ids]))


def app_index():
	"""The collections of the variables of the catalog with the dates and short titles of their images, for the Earth
	Engine app (gee/build.py, catalog.js): {'checked' (the day of the index), 'collections': {col of the catalog:
	[[ID, first day, last day, short title]]}, 'landsat7': those of LANDSAT with quality landsat7} (see parts and title), so that it checks the periods and names the data
	as the package does."""
	from . import catalog
	cols = {}
	landsat7 = None
	for e in catalog.variables():
		if e['col'] not in cols:
			cols[e['col']] = [[p[0], p[1], p[2], title(p[0])] for p in parts(e)]
		if e['col'] == LANDSAT and landsat7 is None:  # with quality landsat7: Landsat 7 until its last image
			landsat7 = [[p[0], p[1], p[2], title(p[0])] for p in parts(e, {'landsat7': True})]
	return {'checked': checked(), 'collections': cols, 'landsat7': landsat7}
