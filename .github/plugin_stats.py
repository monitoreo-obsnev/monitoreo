"""The downloads of the QGIS plugin of MonitorEO in the official repository (plugins.qgis.org), compared with the plugins
of the same age, day after day. The workflow plugin-stats.yml runs it every day and keeps its files in the branch
plugin-stats (never in main), where its README.md shows the last report.

    python .github/plugin_stats.py collect stats/     # today's snapshot: the catalog, the versions and the summary
    python .github/plugin_stats.py report stats/      # the figures and README.md of stats/ (needs matplotlib)

Why not just the total of downloads: plugins.qgis.org counts a download each time someone installs or updates a
version, so a plugin with a release every few days adds downloads from the same users. The summary therefore keeps,
besides the total, the downloads per version, and places the total within the plugins published about as many days
ago (its percentile), which is what the counter alone cannot say.

What it writes in the folder it is given:

- catalog/<YYYY-MM-DD>.csv.gz: the plugins of the repository of that day (the catalogs plugins.xml of the versions of
  QGIS in QGIS_VERSIONS, merged by plugin_id), only those that the cohorts can need: published at most
  KEEP_FACTOR times the age of MonitorEO plus KEEP_MARGIN days ago (--all keeps them all).
- versions.csv: the downloads of each version of MonitorEO, from its page, one row per version and day.
- summary.csv: one row per day, with the total, the downloads per version and the cohort (columns in SUMMARY).
- README.md and report/*.png, made by `report`.

Only the standard library for `collect` (it runs in a bare runner); `report` also needs matplotlib.
"""

import argparse
import csv
import datetime as dt
import gzip
import html
import io
import math
import os
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET

SITE = 'https://plugins.qgis.org'
PLUGIN = 'monitoreo_qgis'  # the package name of the plugin in plugins.qgis.org
QGIS_VERSIONS = ('3.40', '3.44', '4.0')  # catalogs merged: a plugin is listed only for the versions of QGIS it supports
COHORT = 0.25  # the cohort: plugins published within ±25 % of the age of MonitorEO...
COHORT_MIN = 7  # ...and never less than ±7 days
KEEP_FACTOR, KEEP_MARGIN = 1.5, 30  # the plugins kept in the daily catalog (see the docstring)
THEMATIC = re.compile(r'earth ?engine|\bgee\b|remote sensing|teledetec|ndvi|sentinel|landsat|modis|time ?series',
                      re.I)  # the plugins of the same theme, by name and tags
CATALOG = ('plugin_id', 'name', 'created', 'updated', 'downloads', 'experimental', 'deprecated', 'tags')
VERSIONS = ('date', 'version', 'experimental', 'uploaded', 'downloads')
SUMMARY = ('date', 'collected_at', 'age_days', 'downloads', 'days_since_previous', 'new_downloads',
           'new_downloads_per_day', 'version_sum', 'versions', 'downloads_per_version',
           'median_version_downloads', 'latest_version', 'latest_version_downloads', 'cohort_from_days',
           'cohort_to_days', 'cohort_n', 'cohort_p10', 'cohort_p25', 'cohort_median', 'cohort_p75', 'cohort_p90',
           'percentile', 'thematic_n', 'thematic_median', 'thematic_percentile')
AGENT = 'MonitorEO plugin-stats (+https://github.com/monitoreo-obsnev/monitoreo)'


# --- Reading the repository ------------------------------------------------------------------------------------------

def fetch(url, tries=4):
	"""The text of url, trying again after 30, 60 and 120 s if the site fails."""
	for attempt in range(tries):
		try:
			request = urllib.request.Request(url, headers={'User-Agent': AGENT})
			with urllib.request.urlopen(request, timeout=120) as response:
				return response.read().decode('utf-8')
		except OSError:
			if attempt == tries - 1:
				raise
			time.sleep(30 * 2 ** attempt)


def parse_catalog(text):
	"""The plugins of a plugins.xml, as dicts with the keys of CATALOG (downloads as int, dates as they come)."""
	plugins = []
	for node in ET.fromstring(text.encode('utf-8')).iter('pyqgis_plugin'):
		def tag(name):
			value = node.findtext(name)
			return (value or '').strip()
		plugins.append({
			'plugin_id': node.get('plugin_id'), 'name': node.get('name', ''), 'created': tag('create_date'),
			'updated': tag('update_date'), 'downloads': int(tag('downloads') or 0),
			'experimental': tag('experimental') == 'True', 'deprecated': tag('deprecated') == 'True',
			'tags': tag('tags'),
		})
	return plugins


def merge(*catalogs):
	"""The plugins of several catalogs by plugin_id. The downloads are those of the plugin, whatever the version of QGIS
	of the catalog, so the largest value is kept (a catalog may be a little older in the cache of the site)."""
	merged = {}
	for catalog in catalogs:
		for plugin in catalog:
			old = merged.get(plugin['plugin_id'])
			if old is None or plugin['downloads'] > old['downloads']:
				merged[plugin['plugin_id']] = plugin
	return list(merged.values())


ROW = re.compile(r'<tr\b[^>]*>(.*?)</tr>', re.S)
CELL = re.compile(r'<td[^>]*>(.*?)</td>', re.S)


def parse_versions(text):
	"""The versions of the page of a plugin (its table versions-list-table): version, experimental, uploaded (the date,
	UTC) and downloads."""
	start = text.find('versions-list-table')
	if start < 0:
		raise ValueError('the page has no table of versions (versions-list-table): did plugins.qgis.org change?')
	table = text[start:text.find('</table>', start)]
	versions = []
	for row in ROW.findall(table):
		cells = CELL.findall(row)
		if len(cells) < 7:
			continue
		plain = [html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in cells]
		try:
			when(plain[6])
		except ValueError:
			raise ValueError(f'the date of version {plain[0]} is not ISO 8601 ({plain[6]!r}): did plugins.qgis.org change?')
		versions.append({'version': plain[0], 'experimental': plain[1] not in ('', '-'), 'uploaded': plain[6],
		                 'downloads': int(re.sub(r'[^\d]', '', plain[4]) or 0)})
	if not versions:
		raise ValueError('the table of versions is empty: did plugins.qgis.org change?')
	return versions


# --- Statistics ------------------------------------------------------------------------------------------------------

def when(text):
	"""A date of the repository (ISO 8601, with or without time zone) as an aware datetime in UTC."""
	value = dt.datetime.fromisoformat(text.strip().replace('Z', '+00:00'))
	return value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)


def age(plugin, now):
	return (now - when(plugin['created'])).total_seconds() / 86400


def quantile(values, q):
	"""The quantile q of values, interpolated linearly between the order statistics (numpy's default, type 7 of
	Hyndman & Fan, 1996)."""
	values = sorted(values)
	if not values:
		return None
	i = q * (len(values) - 1)
	lo, hi = math.floor(i), math.ceil(i)
	return values[lo] + (values[hi] - values[lo]) * (i - lo)


def percentile(value, values):
	"""The percentile rank of value among values: the share below it, counting the ties as half (mid-rank)."""
	if not values:
		return None
	below = sum(v < value for v in values)
	ties = sum(v == value for v in values)
	return 100 * (below + 0.5 * ties) / len(values)


def window(days):
	"""The ages of the cohort of a plugin that is days old."""
	half = max(COHORT * days, COHORT_MIN)
	return max(days - half, 0), days + half


def cohort(plugins, me, now):
	"""The plugins (not deprecated, MonitorEO left out) published about as long ago as MonitorEO."""
	lo, hi = window(age(me, now))
	return lo, hi, [p for p in plugins if p['plugin_id'] != me['plugin_id'] and not p['deprecated']
	                and lo <= age(p, now) <= hi]


def summarize(plugins, versions, me, now, previous=None):
	"""The row of summary.csv of one day. previous is the row of the last day before, for the new downloads."""
	days = age(me, now)
	lo, hi, peers = cohort(plugins, me, now)
	counts = [p['downloads'] for p in peers]
	theme = [p['downloads'] for p in peers if THEMATIC.search(p['name'] + ' ' + p['tags'])]
	per_version = [v['downloads'] for v in versions]
	latest = max(versions, key=lambda v: when(v['uploaded']))
	gap = (now - when(previous.get('collected_at') or previous['date'] + 'T12:00:00')).total_seconds() / 86400 \
		if previous else None
	new = me['downloads'] - int(previous['downloads']) if previous else None
	row = {
		'date': now.date().isoformat(), 'collected_at': now.isoformat(timespec='seconds'), 'age_days': days,
		'downloads': me['downloads'], 'days_since_previous': gap, 'new_downloads': new,
		'new_downloads_per_day': new / gap if gap else None,
		'version_sum': sum(per_version),  # should equal downloads: the check that <downloads> is the plugin's total
		'versions': len(versions), 'downloads_per_version': me['downloads'] / len(versions),
		'median_version_downloads': quantile(per_version, 0.5), 'latest_version': latest['version'],
		'latest_version_downloads': latest['downloads'], 'cohort_from_days': lo, 'cohort_to_days': hi,
		'cohort_n': len(counts), 'percentile': percentile(me['downloads'], counts),
		'thematic_n': len(theme), 'thematic_median': quantile(theme, 0.5),
		'thematic_percentile': percentile(me['downloads'], theme),
	}
	for name, q in (('p10', .1), ('p25', .25), ('median', .5), ('p75', .75), ('p90', .9)):
		row['cohort_' + name] = quantile(counts, q)
	return {k: ('' if v is None else round(v, 2) if isinstance(v, float) else v) for k, v in row.items()}


# --- Files -----------------------------------------------------------------------------------------------------------

def read_csv(path):
	if not os.path.exists(path):
		return []
	opener = gzip.open if path.endswith('.gz') else open
	with opener(path, 'rt', newline='', encoding='utf-8') as f:
		return list(csv.DictReader(f))


def write_csv(path, fields, rows):
	os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
	if path.endswith('.gz'):
		buffer = io.StringIO()
		writer = csv.DictWriter(buffer, fields, lineterminator='\n')
		writer.writeheader()
		writer.writerows(rows)
		with gzip.GzipFile(path, 'wb', mtime=0) as f:  # mtime=0: the same day gives the same bytes
			f.write(buffer.getvalue().encode('utf-8'))
		return
	with open(path, 'w', newline='', encoding='utf-8') as f:
		writer = csv.DictWriter(f, fields, lineterminator='\n')
		writer.writeheader()
		writer.writerows(rows)


def replace_day(rows, day, new):
	"""rows without those of day, plus new, ordered by date: running twice a day keeps only the last run."""
	return sorted([r for r in rows if r['date'] != day] + new, key=lambda r: r['date'])


def collect(folder, now=None, keep_all=False, catalogs=None, page=None):
	"""Today's snapshot in folder. catalogs (texts of plugins.xml) and page (the HTML of the page of the plugin) are
	read from plugins.qgis.org when not given (the tests give them)."""
	now = now or dt.datetime.now(dt.timezone.utc)
	day = now.date().isoformat()
	if catalogs is None:
		catalogs = [fetch(f'{SITE}/plugins/plugins.xml?qgis={v}') for v in QGIS_VERSIONS]
	if page is None:
		page = fetch(f'{SITE}/plugins/{PLUGIN}/')
	plugins = merge(*(parse_catalog(c) for c in catalogs))
	versions = parse_versions(page)
	pid = plugin_id(page)
	me = next((p for p in plugins if p['plugin_id'] == pid), None) if pid else None
	me = me or next((p for p in plugins if p['name'] == 'MonitorEO'), None)
	if me is None:
		raise SystemExit(f'{PLUGIN} is not in the catalogs of QGIS {", ".join(QGIS_VERSIONS)}')

	limit = KEEP_FACTOR * age(me, now) + KEEP_MARGIN
	kept = sorted((p for p in plugins if keep_all or age(p, now) <= limit or p is me),
	              key=lambda p: int(p['plugin_id']))
	write_csv(os.path.join(folder, 'catalog', day + '.csv.gz'), CATALOG,
	          [{**p, 'experimental': int(p['experimental']), 'deprecated': int(p['deprecated'])} for p in kept])

	path = os.path.join(folder, 'versions.csv')
	write_csv(path, VERSIONS, replace_day(read_csv(path), day, [
		{'date': day, **v, 'experimental': int(v['experimental'])} for v in versions]))

	path = os.path.join(folder, 'summary.csv')
	rows = read_csv(path)
	before = [r for r in rows if r['date'] < day]
	row = summarize(plugins, versions, me, now, before[-1] if before else None)
	write_csv(path, SUMMARY, replace_day(rows, day, [row]))
	return row


def plugin_id(page):
	match = re.search(r'Plugin ID:\s*(?:<[^>]+>\s*)*(\d+)', page)
	return match.group(1) if match else None


# --- Report ----------------------------------------------------------------------------------------------------------

BINS = 10  # days of each bin of age in the envelope of the cohorts


def envelope(plugins, now, until):
	"""The quantiles 10, 25, 50, 75 and 90 of the downloads of the plugins of each bin of age (BINS days), up to until
	days: how many downloads the plugins of each age have today."""
	bins = []
	for start in range(0, int(until) + BINS, BINS):
		counts = [int(p['downloads']) for p in plugins if p['deprecated'] in ('0', False)
		          and start <= age(p, now) < start + BINS]
		if len(counts) >= 10:
			bins.append((start + BINS / 2, *(quantile(counts, q) for q in (.1, .25, .5, .75, .9))))
	return bins


def report(folder):
	"""report/*.png and README.md of folder, from its files."""
	import matplotlib
	matplotlib.use('Agg')
	import matplotlib.pyplot as plt

	summary = read_csv(os.path.join(folder, 'summary.csv'))
	if not summary:
		raise SystemExit(f'{folder}/summary.csv is empty: run collect first')
	last = summary[-1]
	day = last['date']
	now = when(last['collected_at'])  # the ages of the envelope at the time of the snapshot
	plugins = read_csv(os.path.join(folder, 'catalog', day + '.csv.gz'))
	versions = [v for v in read_csv(os.path.join(folder, 'versions.csv')) if v['date'] == day]
	out = os.path.join(folder, 'report')
	os.makedirs(out, exist_ok=True)
	ink, accent, band = '#333333', '#c0392b', '#2c7fb8'

	# 1. MonitorEO among the plugins of its age
	fig, ax = plt.subplots(figsize=(8, 4.5))
	env = envelope(plugins, now, KEEP_FACTOR * float(last['age_days']) + KEEP_MARGIN)
	if env:
		x, p10, p25, p50, p75, p90 = zip(*env)
		ax.fill_between(x, p10, p90, color=band, alpha=.15, lw=0, label='Plugins of that age: 10–90 %')
		ax.fill_between(x, p25, p75, color=band, alpha=.3, lw=0, label='25–75 %')
		ax.plot(x, p50, color=band, lw=1.5, label='Median')
	ages = [float(r['age_days']) for r in summary]
	ax.plot(ages, [int(r['downloads']) for r in summary], color=accent, lw=2, marker='o', ms=3,
	        label='MonitorEO (one point per day)')
	ax.set_yscale('log')
	ax.set_xlabel('Days since the plugin was published')
	ax.set_ylabel('Downloads (all versions)')
	ax.set_title(f'MonitorEO among the plugins of plugins.qgis.org, {day}', fontsize=11)
	ax.legend(frameon=False, fontsize=8, loc='lower right')
	ax.grid(alpha=.3, which='both')
	fig.tight_layout()
	fig.savefig(os.path.join(out, 'cohort.png'), dpi=150)
	plt.close(fig)

	# 2. The downloads of each version
	fig, ax = plt.subplots(figsize=(8, 3.5))
	versions.sort(key=lambda v: when(v['uploaded']))
	ax.bar(range(len(versions)), [int(v['downloads']) for v in versions], color=band)
	ax.set_xticks(range(len(versions)))
	ax.set_xticklabels([f"{v['version']}\n{v['uploaded'][5:10]}" for v in versions], fontsize=7)
	ax.axhline(float(last['median_version_downloads']), color=accent, lw=1, ls='--',
	           label=f"Median: {float(last['median_version_downloads']):g} downloads per version")
	ax.set_ylabel('Downloads')
	ax.set_title('Downloads of each version of MonitorEO (version and date of upload)', fontsize=11)
	ax.legend(frameon=False, fontsize=8)
	fig.tight_layout()
	fig.savefig(os.path.join(out, 'versions.png'), dpi=150)
	plt.close(fig)

	# 3. Day by day: the new downloads and the percentile in the cohort
	fig, (top, bottom) = plt.subplots(2, 1, figsize=(8, 5), sharex=True)
	dates = [dt.date.fromisoformat(r['date']) for r in summary]
	new = [float(r['new_downloads_per_day']) if r['new_downloads_per_day'] != '' else None for r in summary]
	days = [d for d, n in zip(dates, new) if n is not None]
	top.bar(days, [n for n in new if n is not None], color=band, label='New downloads per day since the day before')
	top.plot(days, weekly(summary), color=accent, lw=1.5, label='Last 7 days (downloads / days)')
	top.set_ylabel('Downloads per day')
	top.legend(frameon=False, fontsize=8)
	bottom.plot(dates, [float(r['percentile']) if r['percentile'] else None for r in summary], color=accent, lw=2,
	            label='All the plugins')
	thematic = [float(r['thematic_percentile']) if r['thematic_percentile'] else None for r in summary]
	bottom.plot(dates, thematic, color=band, lw=1.5, ls='--', label='Same theme (remote sensing, Earth Engine...)')
	bottom.set_ylim(0, 100)
	bottom.set_ylabel('Percentile in its cohort')
	bottom.legend(frameon=False, fontsize=8)
	for line in bottom.lines:
		line.set_marker('o')
		line.set_markersize(3)
	if not any(n is not None for n in new):
		top.text(.5, .5, 'The new downloads of each day appear from the second day of collect', ha='center',
		         va='center', transform=top.transAxes, color=ink, fontsize=9)
	for axis in (top, bottom):
		axis.grid(alpha=.3)
		axis.set_xlim(dates[0] - dt.timedelta(days=1), dates[-1] + dt.timedelta(days=1))
	fig.autofmt_xdate()
	fig.tight_layout()
	fig.savefig(os.path.join(out, 'daily.png'), dpi=150)
	plt.close(fig)

	with open(os.path.join(folder, 'README.md'), 'w', encoding='utf-8') as f:
		f.write(readme(summary))


def weekly(summary):
	"""For each day with new downloads, those of the last 7 days divided by the days they span (a day without data
	does not lower it)."""
	out = []
	for i, r in enumerate(summary):
		if r['new_downloads'] == '':
			continue
		end = when(r['collected_at'])
		week = [s for s in summary[:i + 1] if s['new_downloads'] != ''
		        and (end - when(s['collected_at'])).total_seconds() < 7 * 86400 - 3600]
		days = sum(float(s['days_since_previous']) for s in week)
		out.append(sum(int(s['new_downloads']) for s in week) / days if days else None)
	return out


def readme(summary):
	last = summary[-1]
	mean = weekly(summary)
	per_day = mean[-1] if mean else None

	def number(value, digits=0):
		return '—' if value in ('', None) else f'{float(value):,.{digits}f}'

	return f"""# Downloads of the QGIS plugin of MonitorEO

Made by `.github/plugin_stats.py` (workflow plugin-stats.yml of main) on {last['date']}, from
[plugins.qgis.org/plugins/{PLUGIN}]({SITE}/plugins/{PLUGIN}/) and the catalogs `plugins.xml` of QGIS
{', '.join(QGIS_VERSIONS)}. This branch only keeps these files: it is never merged into main.

| | {last['date']} |
|---|---|
| Days since it was published | {number(last['age_days'], 1)} |
| Downloads (all versions) | {number(last['downloads'])} |
| New downloads per day, last 7 days | {number(per_day, 1)} |
| Versions published (sum of their downloads) | {last['versions']} ({last['version_sum']}) |
| Downloads per version (total / versions) | {number(last['downloads_per_version'], 1)} |
| Median of the downloads of a version | {number(last['median_version_downloads'], 1)} |
| Latest version and its downloads | {last['latest_version']}: {last['latest_version_downloads']} |
| Cohort: plugins published {number(last['cohort_from_days'])}–{number(last['cohort_to_days'])} days ago | {last['cohort_n']} plugins |
| Downloads in the cohort: P10 · P25 · median · P75 · P90 | {' · '.join(number(last['cohort_' + q]) for q in ('p10', 'p25', 'median', 'p75', 'p90'))} |
| **Percentile of MonitorEO in its cohort** | **{number(last['percentile'], 1)}** |
| Same theme in the cohort: plugins, median, percentile of MonitorEO | {last['thematic_n']}, {number(last['thematic_median'])}, {number(last['thematic_percentile'], 1)} |

![MonitorEO among the plugins of its age](report/cohort.png)

![Downloads of each version](report/versions.png)

![Day by day](report/daily.png)

## How to read it

- **A download is not a user.** plugins.qgis.org counts each install and each update. A release every few days makes
  the same users download again, so the total grows with the pace of releases. The downloads of one version (median
  above) are a rough upper bound of the users who were active while it was the latest one, and still include the
  downloads of the team and of robots.
- **The cohort** is the plugins (not deprecated) published within ±{COHORT:.0%} of the age of MonitorEO (at least
  ±{COHORT_MIN} days). Its percentile says which share of them has fewer downloads. The other plugins do not
  necessarily publish as often, so the comparison favours a plugin with many releases.
- **The envelope** of the first figure is a cross-section: the plugins of each age today, not the path of one plugin.
  Older cohorts lived other times (e.g. before QGIS 4), so it is a reference, not a forecast.
- **Same theme** means a name or tags with {THEMATIC.pattern!r}: a small group, whose percentile moves a lot.
- `catalog/` keeps each day the plugins that the cohorts can need, to rebuild any comparison later;
  `versions.csv` the downloads of each version per day; `summary.csv` this table, one row per day.
"""


def main(argv=None):
	parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
	commands = parser.add_subparsers(dest='command', required=True)
	c = commands.add_parser('collect', help="today's snapshot of plugins.qgis.org in a folder")
	c.add_argument('folder')
	c.add_argument('--all', action='store_true', help='keep all the plugins in the catalog of the day')
	r = commands.add_parser('report', help='the figures and README.md of a folder (needs matplotlib)')
	r.add_argument('folder')
	args = parser.parse_args(argv)
	if args.command == 'collect':
		row = collect(args.folder, keep_all=args.all)
		print(', '.join(f'{k}={v}' for k, v in row.items()))
	else:
		report(args.folder)
		print(f'{args.folder}/README.md and {args.folder}/report/*.png')


if __name__ == '__main__':
	sys.exit(main())
