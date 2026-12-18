"""The downloads of the QGIS plugin (.github/plugin_stats.py), with small copies of plugins.xml and of the page of the
plugin in plugins.qgis.org (their structure as of 2026-12-05), without network or Earth Engine."""

import datetime as dt
import importlib.util
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load():
	spec = importlib.util.spec_from_file_location('plugin_stats', os.path.join(ROOT, '.github', 'plugin_stats.py'))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


stats = load()
NOW = dt.datetime(2026, 12, 5, 10, tzinfo=dt.timezone.utc)


def plugin(pid, name, created, downloads, tags='', deprecated='False'):
	return f"""    <pyqgis_plugin name="{name}" version="1.0" plugin_id="{pid}">
        <description><![CDATA[A plugin]]></description>
        <create_date>{created}</create_date>
        <update_date>{created}</update_date>
        <experimental>False</experimental>
        <deprecated>{deprecated}</deprecated>
        <tags><![CDATA[{tags}]]></tags>
        <downloads>{downloads}</downloads>
    </pyqgis_plugin>"""


def catalog(*plugins):
	return "<?xml version = '1.0' encoding = 'UTF-8'?>\n<plugins>\n" + '\n'.join(plugins) + '\n</plugins>\n'


ME = plugin(6796, 'MonitorEO', '2026-10-30T18:38:40.379431+00:00', 580, 'earth engine,ndvi')
PEERS = [plugin(7000 + i, f'Peer {i}', '2026-11-0%dT10:00:00+00:00' % (1 + i % 7), 100 * (i + 1),
                'sentinel' if i % 3 == 0 else 'vector') for i in range(10)]
OLD = plugin(11, 'QuickWKT', '2011-05-19T05:53:59.287786+00:00', 201464)
GONE = plugin(7100, 'Deprecated', '2026-11-01T10:00:00+00:00', 99999, deprecated='True')


def row(version, downloads, date):
	return f"""<tr> <td class="has-text-centered"> <a href="/plugins/monitoreo_qgis/version/{version}/">{version}</a> </td>
<td class="has-text-centered"> - </td> <td class="has-text-centered">4.0.3</td> <td class="has-text-centered">4.99.0</td>
<td class="downloads">{downloads}</td> <td class="has-text-centered"> Token </td>
<td class="has-text-centered" data-order="x"><span class="user-timezone">{date}</span></td> </tr>"""


PAGE = ('<div>Plugin ID: <span>6796</span></div><table class="table versions-list-table"> <thead> <tr> <th>Version</th>'
        '</tr> </thead> <tbody> <form> </form>'
        + row('0.3.103', 12, '2026-12-05T00:18:31.534308+00:00') + row('0.3.98', 31, '2026-12-01T22:15:00+00:00')
        + row('0.3.7', 60, '2026-11-03T10:47:00+00:00') + '</tbody></table>')


def test_catalog_and_merge():
	a = stats.parse_catalog(catalog(ME, OLD))
	b = stats.parse_catalog(catalog(ME.replace('<downloads>580', '<downloads>570'), *PEERS))
	assert a[0] == {'plugin_id': '6796', 'name': 'MonitorEO', 'created': '2026-10-30T18:38:40.379431+00:00',
	                'updated': '2026-10-30T18:38:40.379431+00:00', 'downloads': 580, 'experimental': False,
	                'deprecated': False, 'tags': 'earth engine,ndvi'}
	merged = {p['plugin_id']: p for p in stats.merge(a, b)}
	assert len(merged) == 12 and merged['6796']['downloads'] == 580  # the largest count of the plugin


def test_versions():
	versions = stats.parse_versions(PAGE)
	assert [(v['version'], v['downloads'], v['experimental']) for v in versions] == [
		('0.3.103', 12, False), ('0.3.98', 31, False), ('0.3.7', 60, False)]
	assert versions[0]['uploaded'] == '2026-12-05T00:18:31.534308+00:00'
	assert stats.plugin_id(PAGE) == '6796'
	with pytest.raises(ValueError):
		stats.parse_versions('<html>no table</html>')
	other = PAGE.replace('<tr> <td', '<tr class="odd"> <td', 1).replace('>60</td>', '>1,060</td>')
	assert [v['downloads'] for v in stats.parse_versions(other)] == [12, 31, 1060]
	with pytest.raises(ValueError, match='ISO 8601'):
		stats.parse_versions(PAGE.replace('2026-12-05T00:18:31.534308+00:00', 'Dec. 5, 2026'))


def test_quantile_and_percentile():
	assert stats.quantile([1, 2, 3, 4], .5) == 2.5  # as numpy.quantile
	assert stats.quantile([10, 20, 30, 40, 50], .9) == pytest.approx(46)
	assert stats.percentile(3, [1, 2, 3, 4]) == 62.5  # the tie counts half
	assert stats.percentile(5, []) is None


def test_cohort_window():
	assert stats.window(35.6) == pytest.approx((26.7, 44.5))
	assert stats.window(10) == (3, 17)  # never less than ±7 days
	assert stats.window(2) == (0, 9)


def test_summary():
	plugins = stats.parse_catalog(catalog(ME, OLD, GONE, *PEERS))
	me = plugins[0]
	row = stats.summarize(plugins, stats.parse_versions(PAGE), me, NOW,
	                      {'downloads': '550', 'collected_at': '2026-12-02T10:00:00+00:00'})
	assert row['cohort_n'] == 10  # neither the old plugin, nor the deprecated one, nor MonitorEO
	assert row['new_downloads'] == 30 and row['days_since_previous'] == 3 and row['new_downloads_per_day'] == 10
	assert row['version_sum'] == 103
	assert row['versions'] == 3 and row['latest_version'] == '0.3.103' and row['median_version_downloads'] == 31
	assert row['downloads_per_version'] == pytest.approx(193.33)
	assert row['percentile'] == 50  # 100..1000: five below 580
	assert row['thematic_n'] == 4  # Peer 0, 3, 6, 9 (sentinel)


def test_collect_twice_a_day(tmp_path):
	catalogs, page = [catalog(ME, OLD, GONE, *PEERS)], PAGE
	stats.collect(str(tmp_path), NOW - dt.timedelta(days=1), catalogs=catalogs, page=page)
	stats.collect(str(tmp_path), NOW, catalogs=[catalogs[0].replace('<downloads>580', '<downloads>600')], page=page)
	row = stats.collect(str(tmp_path), NOW, catalogs=[catalogs[0].replace('<downloads>580', '<downloads>610')],
	                    page=page)
	summary = stats.read_csv(str(tmp_path / 'summary.csv'))
	assert [r['date'] for r in summary] == ['2026-12-04', '2026-12-05'] and row['new_downloads'] == 30
	assert len(stats.read_csv(str(tmp_path / 'versions.csv'))) == 6
	kept = stats.read_csv(str(tmp_path / 'catalog' / '2026-12-05.csv.gz'))
	assert '11' not in [p['plugin_id'] for p in kept]  # too old for any cohort


def test_report(tmp_path):
	pytest.importorskip('matplotlib')
	for days in (2, 1, 0):
		stats.collect(str(tmp_path), NOW - dt.timedelta(days=days), catalogs=[catalog(ME, *PEERS)], page=PAGE)
	stats.report(str(tmp_path))
	text = (tmp_path / 'README.md').read_text()
	assert '**Percentile of MonitorEO in its cohort**' in text
	assert all((tmp_path / 'report' / f).exists() for f in ('cohort.png', 'versions.png', 'daily.png'))


def test_a_missing_day_is_spread_over_its_days(tmp_path):
	"""Three days without a run: their downloads are divided by three, not counted as one day."""
	page = PAGE
	for days, count in ((4, 500), (3, 510), (0, 570)):
		stats.collect(str(tmp_path), NOW - dt.timedelta(days=days),
		              catalogs=[catalog(ME.replace('<downloads>580', f'<downloads>{count}'), *PEERS)], page=page)
	summary = stats.read_csv(str(tmp_path / 'summary.csv'))
	assert float(summary[-1]['new_downloads_per_day']) == 20
	assert stats.weekly(summary) == [10, pytest.approx(70 / 4)]


def test_an_empty_cohort(tmp_path):
	pytest.importorskip('matplotlib')
	stats.collect(str(tmp_path), NOW, catalogs=[catalog(ME, OLD)], page=PAGE)
	assert stats.read_csv(str(tmp_path / 'summary.csv'))[-1]['percentile'] == ''
	stats.report(str(tmp_path))
