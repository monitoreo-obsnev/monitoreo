# Downloads of the QGIS plugin of MonitorEO

Made by `.github/plugin_stats.py` (workflow plugin-stats.yml of main) on 2026-12-24, from
[plugins.qgis.org/plugins/monitoreo_qgis](https://plugins.qgis.org/plugins/monitoreo_qgis/) and the catalogs `plugins.xml` of QGIS
3.40, 3.44, 4.0. This branch only keeps these files: it is never merged into main.

| | 2026-12-24 |
|---|---|
| Days since it was published | 54.7 |
| Downloads (all versions) | 1,248 |
| New downloads per day, last 7 days | 30.5 |
| Versions published (sum of their downloads) | 21 (1248) |
| Downloads per version (total / versions) | 59.4 |
| Median of the downloads of a version | 62.0 |
| Latest version and its downloads | 0.3.152: 18 |
| Cohort: plugins published 41–68 days ago | 251 plugins |
| Downloads in the cohort: P10 · P25 · median · P75 · P90 | 151 · 207 · 296 · 484 · 796 |
| **Percentile of MonitorEO in its cohort** | **96.4** |
| Same theme in the cohort: plugins, median, percentile of MonitorEO | 30, 318, 96.7 |

![MonitorEO among the plugins of its age](report/cohort.png)

![Downloads of each version](report/versions.png)

![Day by day](report/daily.png)

## How to read it

- **A download is not a user.** plugins.qgis.org counts each install and each update. A release every few days makes
  the same users download again, so the total grows with the pace of releases. The downloads of one version (median
  above) are a rough upper bound of the users who were active while it was the latest one, and still include the
  downloads of the team and of robots.
- **The cohort** is the plugins (not deprecated) published within ±25% of the age of MonitorEO (at least
  ±7 days). Its percentile says which share of them has fewer downloads. The other plugins do not
  necessarily publish as often, so the comparison favours a plugin with many releases.
- **The envelope** of the first figure is a cross-section: the plugins of each age today, not the path of one plugin.
  Older cohorts lived other times (e.g. before QGIS 4), so it is a reference, not a forecast.
- **Same theme** means a name or tags with 'earth ?engine|\\bgee\\b|remote sensing|teledetec|ndvi|sentinel|landsat|modis|time ?series': a small group, whose percentile moves a lot.
- `catalog/` keeps each day the plugins that the cohorts can need, to rebuild any comparison later;
  `versions.csv` the downloads of each version per day; `summary.csv` this table, one row per day.
