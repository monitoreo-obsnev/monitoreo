"""The sample of the harmonization of Landsat 5 and 7 with Landsat 8 and 9 in Collection 2 (see README.md).

Pairs of Landsat Collection 2 Level-2 surface reflectance acquired one day apart, where the swaths of adjacent WRS-2
paths overlap (the method of Roy et al. 2016): Landsat 7 ETM+ and Landsat 8 OLI (2013-04-11 to 2016-12-31, before the
drift of the orbit of Landsat 7) and Landsat 5 TM and Landsat 7 ETM+ (1999-07-01 to 2011-11-18). The points are a
random sample stratified by the biomes of RESOLVE Ecoregions 2017 (Dinerstein et al. 2017), the same number in each.

Each value is the mean of the 3 x 3 pixels (90 m) around the point, only where the 9 pixels are clear in the image:
QA_PIXEL without fill, dilated cloud, cirrus, cloud, cloud shadow, snow or water, and with low cloud and cloud shadow
confidence; QA_RADSAT without saturation; surface reflectance between 0 and 1 in the six bands; no high aerosol
(SR_QA_AEROSOL of OLI) and no haze (SR_ATMOS_OPACITY of TM and ETM+ above 0.3).

It computes in Google Earth Engine with the shared account of MonitorEO (ee-ugr-default-project), or with the
project given by --project. The sample of harmonization/ was made with:

    PYTHONPATH=src python harmonization/sample_c2.py points --per-biome 150 --out harmonization/points.csv
    PYTHONPATH=src python harmonization/sample_c2.py values --points harmonization/points.csv \
        --out harmonization/samples.csv.gz --max-pairs 60 --workers 8
"""

import argparse
import csv
import datetime
import gzip
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import ee

BANDS = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']
SENSORS = {  # collection, its six surface reflectance bands in the order of BANDS
	'TM': ('LANDSAT/LT05/C02/T1_L2', ['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7']),
	'ETM+': ('LANDSAT/LE07/C02/T1_L2', ['SR_B1', 'SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B7']),
	'OLI': ('LANDSAT/LC08/C02/T1_L2', ['SR_B2', 'SR_B3', 'SR_B4', 'SR_B5', 'SR_B6', 'SR_B7']),
}
PAIRS = {  # pair: (sensor x, sensor y, first day, day after the last)
	'ETM+/OLI': ('ETM+', 'OLI', '2013-04-11', '2017-01-01'),
	'TM/ETM+': ('TM', 'ETM+', '1999-07-01', '2011-11-19'),
}
SCALE, OFFSET = 2.75e-05, -0.2  # surface reflectance of Collection 2 Level-2
SCENE_CLOUDS = 80  # % of CLOUD_COVER: scenes cloudier than this are not read
ECOREGIONS = 'RESOLVE/ECOREGIONS/2017'


def init(project):
	"""Earth Engine with PROJECT, or with the shared account of MonitorEO."""
	sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
	from monitoreo import services
	if project:
		services.init(project)
	else:
		services.init(shared=True)
	print(f'Earth Engine: {"project " + project if project else "the shared account (ee-ugr-default-project)"}',
	      file=sys.stderr)


def biomes():
	"""The image of the biome number of RESOLVE Ecoregions 2017 (BIOME_NUM), land only."""
	eco = ee.FeatureCollection(ECOREGIONS).filter(ee.Filter.lte('BIOME_NUM', 14))
	return eco.reduceToImage(['BIOME_NUM'], ee.Reducer.first()).toInt().rename('biome')


def points(per_biome, seed):
	"""PER_BIOME random points in each biome: [{id, biome, lon, lat}], and the land area of each biome (km2)."""
	img = biomes()
	globe = ee.Geometry.Rectangle([-180, -60, 180, 84], 'EPSG:4326', False)
	sample = img.stratifiedSample(numPoints=per_biome, classBand='biome', region=globe, scale=10000, seed=seed,
	                              geometries=True, tileScale=8)
	rows = sample.map(lambda f: f.set('lon', f.geometry().coordinates().get(0),
	                                  'lat', f.geometry().coordinates().get(1))).reduceColumns(
		ee.Reducer.toList(3), ['biome', 'lon', 'lat']).get('list').getInfo()
	area = ee.Image.pixelArea().divide(1e6).addBands(img).reduceRegion(
		ee.Reducer.sum().group(1, 'biome'), globe, 10000, maxPixels=1e10, tileScale=8).get('groups').getInfo()
	return ([{'id': i, 'biome': int(b), 'lon': round(x, 6), 'lat': round(y, 6)} for i, (b, x, y) in enumerate(rows)],
	        {int(g['biome']): g['sum'] for g in area})


def _date(index):
	"""The date of the system:index of a Landsat Collection 2 scene (e.g. LC08_044034_20130411)."""
	return datetime.date.fromisoformat(f'{index[-8:-4]}-{index[-4:-2]}-{index[-2:]}')


def scenes(pts, pair):
	"""{point id: ([ids of sensor x], [ids of sensor y])} of the scenes over each of PTS in the period of PAIR, with
	CLOUD_COVER below SCENE_CLOUDS (one request for all of PTS)."""
	sx, sy, start, end = PAIRS[pair]
	cols = {s: ee.ImageCollection(SENSORS[s][0]).filterDate(start, end).filter(ee.Filter.lt('CLOUD_COVER',
	                                                                                        SCENE_CLOUDS))
	        for s in (sx, sy)}
	fc = ee.FeatureCollection([ee.Feature(ee.Geometry.Point([p['lon'], p['lat']]), {'id': p['id']}) for p in pts])

	def one(f):
		return f.set('x', cols[sx].filterBounds(f.geometry()).aggregate_array('system:index'),
		             'y', cols[sy].filterBounds(f.geometry()).aggregate_array('system:index'))

	rows = fc.map(one).reduceColumns(ee.Reducer.toList(3), ['id', 'x', 'y']).get('list').getInfo()
	return {i: (x, y) for i, x, y in rows}


def one_day(xs, ys):
	"""The pairs (x, y) of scene ids acquired one day apart."""
	by_date = {}
	for y in ys:
		by_date.setdefault(_date(y), []).append(y)
	out = []
	for x in xs:
		d = _date(x)
		for dd in (d - datetime.timedelta(days=1), d + datetime.timedelta(days=1)):
			out += [(x, y) for y in by_date.get(dd, [])]
	return out


def bits(band, first, last=None):
	last = first if last is None else last
	return band.rightShift(first).bitwiseAnd((1 << (last - first + 1)) - 1)


def prepared(sensor, index):
	"""The image INDEX of SENSOR: its six bands as the mean surface reflectance of the 3 x 3 pixels around each pixel
	where the 9 are clear, its sun elevation (sun) and the number of clear pixels (n)."""
	col, bands = SENSORS[sensor]
	img = ee.Image(f'{col}/{index}')
	qa = img.select('QA_PIXEL')
	raw = img.select(bands, BANDS)
	ok = (bits(qa, 0, 5).eq(0).And(bits(qa, 7).eq(0))  # fill, dilated cloud, cirrus, cloud, shadow, snow; water
	      .And(bits(qa, 8, 9).lte(1)).And(bits(qa, 10, 11).lte(1))  # cloud and cloud shadow confidence
	      .And(img.select('QA_RADSAT').eq(0))
	      .And(raw.reduce(ee.Reducer.min()).gte(7273)).And(raw.reduce(ee.Reducer.max()).lte(43636)))
	if sensor == 'OLI':
		ok = ok.And(bits(img.select('SR_QA_AEROSOL'), 6, 7).neq(3))
	else:
		opacity = img.select('SR_ATMOS_OPACITY')
		ok = ok.And(opacity.lte(300).Or(opacity.lt(0)))  # -9999: not computed
	proj = img.select(bands[0]).projection()
	sr = raw.multiply(SCALE).add(OFFSET).updateMask(ok)
	kernel = ee.Kernel.square(1, 'pixels', False)  # not normalized: n counts the clear pixels
	mean = sr.reduceNeighborhood(ee.Reducer.mean(), kernel).rename(BANDS).toFloat()
	n = ok.unmask(0).reduceNeighborhood(ee.Reducer.sum(), kernel).rename('n').toFloat()
	sun = ee.Image.constant(img.get('SUN_ELEVATION')).rename('sun').toFloat()  # one type in all images
	return mean.addBands(n).reproject(proj).addBands(sun).set('system:index', index)


def values(p, pairs, pair):
	"""The rows of the sample of point P for its PAIRS of scene ids: the clear values of both."""
	sx, sy = PAIRS[pair][:2]
	ids = sorted({x for x, _ in pairs} | {y for _, y in pairs})
	sensor = {i: (sx if i in {x for x, _ in pairs} else sy) for i in ids}
	col = ee.ImageCollection([prepared(sensor[i], i) for i in ids])
	region = col.getRegion(ee.Geometry.Point([p['lon'], p['lat']]), 30).getInfo()
	head = region[0]
	got = {}
	for r in region[1:]:
		d = dict(zip(head, r))
		if d.get('n') == 9 and all(d.get(b) is not None for b in BANDS):
			got[d['id']] = d
	rows = []
	for x, y in pairs:
		if x in got and y in got:
			rows.append({'pair': pair, 'point': p['id'], 'biome': p['biome'], 'lon': p['lon'], 'lat': p['lat'],
			             'x_id': x, 'y_id': y, 'x_sun': got[x]['sun'], 'y_sun': got[y]['sun'],
			             **{f'x_{b}': round(got[x][b], 6) for b in BANDS},
			             **{f'y_{b}': round(got[y][b], 6) for b in BANDS}})
	return rows


FIELDS = (['pair', 'point', 'biome', 'lon', 'lat', 'x_id', 'y_id', 'x_sun', 'y_sun'] + [f'x_{b}' for b in BANDS]
          + [f'y_{b}' for b in BANDS])


class _Done:
	"""A call made in this thread, with the result() of a future."""

	def __init__(self, f, *a):
		self.f, self.a = f, a

	def result(self):
		return self.f(*self.a)


def retry(f, *a, tries=4):
	for k in range(tries):
		try:
			return f(*a)
		except ee.EEException as e:
			if k == tries - 1 or 'not found' in str(e).lower():
				raise
			time.sleep(5 * (k + 1))


def main():
	ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	sub = ap.add_subparsers(dest='cmd', required=True)
	a = sub.add_parser('points')
	a.add_argument('--per-biome', type=int, default=150)
	a.add_argument('--seed', type=int, default=2026)
	a.add_argument('--out', required=True)
	b = sub.add_parser('values')
	b.add_argument('--points', required=True)
	b.add_argument('--out', required=True)
	b.add_argument('--pairs', nargs='+', default=list(PAIRS))
	b.add_argument('--limit', type=int, default=None, help='only the first LIMIT points (a test)')
	b.add_argument('--max-pairs', type=int, default=40,
	               help='at most this many pairs of each point, chosen at random (the cost is that of their images)')
	b.add_argument('--workers', type=int, default=8)
	b.add_argument('--profile', action='store_true', help='print the EECU of the Earth Engine requests')
	for p in (a, b):
		p.add_argument('--project', default=None, help='Earth Engine project (default: the shared account)')
	args = ap.parse_args()
	init(args.project)

	if args.cmd == 'points':
		pts, area = points(args.per_biome, args.seed)
		with open(args.out, 'w', newline='') as f:
			w = csv.DictWriter(f, ['id', 'biome', 'lon', 'lat'])
			w.writeheader()
			w.writerows(pts)
		with open(os.path.splitext(args.out)[0] + '_biome_area.csv', 'w', newline='') as f:
			w = csv.writer(f)
			w.writerow(['biome', 'km2'])
			w.writerows(sorted(area.items()))
		print(f'{len(pts)} points, {len(area)} biomes', file=sys.stderr)
		return

	with open(args.points) as f:
		pts = [{'id': int(r['id']), 'biome': int(r['biome']), 'lon': float(r['lon']), 'lat': float(r['lat'])}
		       for r in csv.DictReader(f)]
	pts = pts[:args.limit] if args.limit else pts
	profile = ee.profilePrinting(sys.stderr) if args.profile else None
	if profile:
		profile.__enter__()
	t0 = time.time()
	n_rows = 0
	with gzip.open(args.out, 'wt', newline='') if args.out.endswith('.gz') else open(args.out, 'w', newline='') as f:
		w = csv.DictWriter(f, FIELDS)
		w.writeheader()
		for pair in args.pairs:
			found = {}
			for k in range(0, len(pts), 100):
				found.update(retry(scenes, pts[k:k + 100], pair))
			todo = [(p, one_day(*found.get(p['id'], ([], [])))) for p in pts]
			todo = [(p, sorted(random.Random(f'{pair}{p["id"]}').sample(pr, min(len(pr), args.max_pairs))))
			        for p, pr in todo if pr]
			print(f'{pair}: {len(todo)} of {len(pts)} points with pairs one day apart, '
			      f'{sum(len(pr) for _, pr in todo)} pairs', file=sys.stderr)
			with ThreadPoolExecutor(args.workers) as ex:  # one worker: in this thread (so that --profile sees it)
				futures = ([ex.submit(retry, values, p, pr, pair) for p, pr in todo] if args.workers > 1 else
				           [_Done(retry, values, p, pr, pair) for p, pr in todo])
				for k, fu in enumerate(as_completed(futures) if args.workers > 1 else futures, 1):
					try:
						rows = fu.result()
					except ee.EEException as e:
						print(f'  error: {e}', file=sys.stderr)
						continue
					w.writerows(rows)
					n_rows += len(rows)
					if k % 25 == 0:
						f.flush()
						print(f'  {k}/{len(todo)} points, {n_rows} rows, {time.time() - t0:.0f} s', file=sys.stderr)
	if profile:
		profile.__exit__(None, None, None)
	print(f'{n_rows} rows in {time.time() - t0:.0f} s', file=sys.stderr)


if __name__ == '__main__':
	main()
