"""The fit of the harmonization of Landsat 5 and 7 with Landsat 8 and 9 in Collection 2 (see README.md), from the
sample of sample_c2.py. It does not use Earth Engine.

For each pair of sensors (ETM+ to OLI, TM to ETM+) and each band, a weighted linear function y = a + b x by ordinary
least squares (OLS, y on x) and by reduced major axis (RMA). Weights: each biome weighs its land area, shared equally
by its points with data, and each point by its pairs. Rows whose blue reflectance differs by more than half of their
mean (residual clouds and haze, as Roy et al. 2016), or whose difference in any band lies more than 4 scaled median
absolute deviations from the median, are left out.

The method is chosen before seeing the results: the one whose mean absolute bias (OLI minus harmonized ETM+) over the
deciles (of the mean of both) of the NDVI and of the NBR of the held-out points (5-fold cross-validation by point)
is the lowest; RMA if the difference is below 0.002. TM to OLI is the composition of TM to ETM+ and ETM+ to OLI.

    python harmonization/fit_c2.py harmonization/samples.csv.gz harmonization/points_biome_area.csv
"""

import csv
import gzip
import json
import sys

import numpy as np

BANDS = ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']
ROY = {'blue': (0.8474, 0.0003), 'green': (0.8483, 0.0088), 'red': (0.9047, 0.0061),  # ETM+ to OLI, OLS, Table 2
       'nir': (0.8462, 0.0412), 'swir1': (0.8937, 0.0254), 'swir2': (0.9071, 0.0172)}  # {band: (slope, intercept)}
BIOMES = {1: 'Tropical & Subtropical Moist Broadleaf Forests', 2: 'Tropical & Subtropical Dry Broadleaf Forests',
          3: 'Tropical & Subtropical Coniferous Forests', 4: 'Temperate Broadleaf & Mixed Forests',
          5: 'Temperate Conifer Forests', 6: 'Boreal Forests/Taiga',
          7: 'Tropical & Subtropical Grasslands, Savannas & Shrublands',
          8: 'Temperate Grasslands, Savannas & Shrublands', 9: 'Flooded Grasslands & Savannas',
          10: 'Montane Grasslands & Shrublands', 11: 'Tundra', 12: 'Mediterranean Forests, Woodlands & Scrub',
          13: 'Deserts & Xeric Shrublands', 14: 'Mangroves'}
FOLDS = 5
BOOT = 300


def load(path, area_path):
	with (gzip.open(path, 'rt') if path.endswith('.gz') else open(path)) as f:
		rows = list(csv.DictReader(f))
	with open(area_path) as f:
		area = {int(r['biome']): float(r['km2']) for r in csv.DictReader(f)}
	return rows, area


def arrays(rows, pair):
	r = [x for x in rows if x['pair'] == pair]
	d = {'point': np.array([int(x['point']) for x in r]), 'biome': np.array([int(x['biome']) for x in r]),
	     'year': np.array([int(x['y_id'][-8:-4]) for x in r]),
	     'sun': np.array([(float(x['x_sun']) + float(x['y_sun'])) / 2 for x in r])}
	for s in 'xy':
		d[s] = np.array([[float(x[f'{s}_{b}']) for b in BANDS] for x in r])
	return d


def screen(d):
	"""The rows kept (see the module): the blue test, then the 4 MAD test of each band."""
	bx, by = d['x'][:, 0], d['y'][:, 0]
	keep = np.abs(by - bx) <= 0.5 * (bx + by) / 2
	diff = d['y'] - d['x']
	med = np.median(diff[keep], axis=0)
	mad = 1.4826 * np.median(np.abs(diff[keep] - med), axis=0)
	keep &= np.all(np.abs(diff - med) <= 4 * mad, axis=1)
	return keep


def weights(d, area):
	"""Each biome its land area, shared by its points, each point by its rows (see the module)."""
	w = np.zeros(len(d['point']))
	for b in np.unique(d['biome']):
		inb = d['biome'] == b
		pts = np.unique(d['point'][inb])
		for p in pts:
			m = inb & (d['point'] == p)
			w[m] = area[b] / len(pts) / m.sum()
	return w / w.sum()


def fit(x, y, w, method):
	"""(slope, intercept) of y = a + b x weighted by W."""
	mx, my = np.average(x, weights=w), np.average(y, weights=w)
	sxx = np.average((x - mx) ** 2, weights=w)
	syy = np.average((y - my) ** 2, weights=w)
	sxy = np.average((x - mx) * (y - my), weights=w)
	b = sxy / sxx if method == 'OLS' else np.sign(sxy) * np.sqrt(syy / sxx)
	return float(b), float(my - b * mx)


def fit_all(X, Y, w, method):
	return {band: fit(X[:, k], Y[:, k], w, method) for k, band in enumerate(BANDS)}


def apply(coef, X):
	return np.column_stack([coef[b][1] + coef[b][0] * X[:, k] for k, b in enumerate(BANDS)])


def indices(R):
	blue, green, red, nir, swir1, swir2 = R.T
	with np.errstate(divide='ignore', invalid='ignore'):
		return {'NDVI': (nir - red) / (nir + red), 'NBR': (nir - swir2) / (nir + swir2),
		        'NDMI': (nir - swir1) / (nir + swir1), 'EVI': 2.5 * (nir - red) / (nir + 6 * red - 7.5 * blue + 1)}


def decile_bias(ref, est, w):
	"""The weighted mean bias (ref - est) in each decile of the mean of REF and EST, and its overall weighted mean.
	The deciles are of the mean of both, not of REF: binning by one of them, whose noise is in its bin, would favour the
	regression on it (OLS of the other on it, or the inverse)."""
	ok = np.isfinite(ref) & np.isfinite(est)
	ref, est, w = ref[ok], est[ok], w[ok]
	mid = (ref + est) / 2
	edges = np.quantile(mid, np.linspace(0, 1, 11))
	out = []
	for k in range(10):
		m = (mid >= edges[k]) & (mid <= edges[k + 1]) if k == 9 else (mid >= edges[k]) & (mid < edges[k + 1])
		out.append(float(np.average(ref[m] - est[m], weights=w[m])) if m.any() else float('nan'))
	return out, float(np.average(ref - est, weights=w)), edges


def compose(first, then):
	"""then(first(x)): {band: (slope, intercept)}."""
	return {b: (then[b][0] * first[b][0], then[b][1] + then[b][0] * first[b][1]) for b in BANDS}


def crossval(d, w, methods, extra=None):
	"""Held-out estimates of Y for each method (5 folds by point), and of the EXTRA fixed functions."""
	rng = np.random.default_rng(2026)
	pts = np.unique(d['point'])
	fold_of = dict(zip(pts, rng.integers(0, FOLDS, len(pts))))
	fold = np.array([fold_of[p] for p in d['point']])
	est = {m: np.zeros_like(d['y']) for m in methods}
	for k in range(FOLDS):
		tr, te = fold != k, fold == k
		for m in methods:
			est[m][te] = apply(fit_all(d['x'][tr], d['y'][tr], w[tr], m), d['x'][te])
	est['none'] = d['x'].copy()
	for name, coef in (extra or {}).items():
		est[name] = apply(coef, d['x'])
	return est


def bootstrap(d, w, method):
	"""The 95 % intervals of the slope and intercept of each band (resampling points)."""
	rng = np.random.default_rng(1)
	pts = np.unique(d['point'])
	idx = {p: np.flatnonzero(d['point'] == p) for p in pts}
	got = {b: [] for b in BANDS}
	for _ in range(BOOT):
		sel = np.concatenate([idx[p] for p in rng.choice(pts, len(pts))])
		c = fit_all(d['x'][sel], d['y'][sel], w[sel], method)
		for b in BANDS:
			got[b].append(c[b])
	return {b: [list(np.percentile(np.array(got[b])[:, j], [2.5, 97.5])) for j in (0, 1)] for b in BANDS}


def table(rows, head):
	out = ['| ' + ' | '.join(head) + ' |', '|' + '---|' * len(head)]
	out += ['| ' + ' | '.join(str(c) for c in r) + ' |' for r in rows]
	return '\n'.join(out)


def main(path, area_path, out_json='harmonization/coefficients.json', out_md='harmonization/results.md'):
	rows, area = load(path, area_path)
	md, result = ['# Harmonization of Landsat Collection 2: results of fit_c2.py', ''], {}
	for pair in ('ETM+/OLI', 'TM/ETM+'):
		d = arrays(rows, pair)
		n0 = len(d['point'])
		keep = screen(d)
		d = {k: v[keep] for k, v in d.items()}
		w = weights(d, area)
		extra = {'Roy et al. 2016 (OLS)': ROY} if pair == 'ETM+/OLI' else None
		est = crossval(d, w, ('OLS', 'RMA'), extra)
		md += [f'## {pair}', '',
		       f'{n0} pairs one day apart, {len(d["point"])} kept after the screening, at {len(np.unique(d["point"]))} '
		       f'points of {len(np.unique(d["biome"]))} biomes; years {d["year"].min()}-{d["year"].max()}.', '']
		# bias by band (held out)
		brow = []
		for name, e in est.items():
			bias = np.average(d['y'] - e, axis=0, weights=w)
			rmsd = np.sqrt(np.average((d['y'] - e) ** 2, axis=0, weights=w))
			brow.append([name] + [f'{bi:+.4f} / {r:.4f}' for bi, r in zip(bias, rmsd)])
		md += ['Bias (y minus harmonized x) / RMSD of the reflectance, held-out points:', '',
		       table(brow, ['function'] + BANDS), '']
		# indices by decile
		score = {}
		for ix in ('NDVI', 'NBR', 'NDMI', 'EVI'):
			ref = indices(d['y'])[ix]
			irows = []
			for name, e in est.items():
				dec, overall, edges = decile_bias(ref, indices(e)[ix], w)
				if name == 'none':
					shown = edges
				irows.append([name, f'{overall:+.4f}', f'{np.nanmean(np.abs(dec)):.4f}'] + [f'{v:+.3f}' for v in dec])
				if ix in ('NDVI', 'NBR'):
					score[name] = score.get(name, 0) + np.nanmean(np.abs(dec)) / 2
			md += [f'{ix}: bias (y minus harmonized x) overall, mean absolute bias of the deciles, and by decile of their mean '
			       f'(each function by the deciles of the mean of y and of its own harmonized x, unweighted; the bias in '
			       f'each decile is weighted; the edges without harmonization: {", ".join(f"{v:.2f}" for v in shown)}):',
			       '',
			       table(irows, ['function', 'overall', 'mean |decile|'] + [f'd{k + 1}' for k in range(10)]), '']
		chosen = 'RMA' if score['RMA'] - score['OLS'] < 0.002 else 'OLS'
		coef = fit_all(d['x'], d['y'], w, chosen)
		ci = bootstrap(d, w, chosen)
		md += [f'Score (mean absolute bias of the deciles of NDVI and NBR): '
		       + ', '.join(f'{k} {v:.4f}' for k, v in score.items()) + f'. Chosen: **{chosen}**.', '',
		       table([[b, f'{coef[b][0]:.4f}', f'[{ci[b][0][0]:.4f}, {ci[b][0][1]:.4f}]', f'{coef[b][1]:+.4f}',
		               f'[{ci[b][1][0]:+.4f}, {ci[b][1][1]:+.4f}]'] for b in BANDS],
		             ['band', 'slope', '95 %', 'intercept', '95 %']), '']
		# by biome and by year, with the chosen function (held out)
		e = est[chosen]
		ndvi_y, ndvi_e, ndvi_x = indices(d['y'])['NDVI'], indices(e)['NDVI'], indices(d['x'])['NDVI']
		nbr_y, nbr_e, nbr_x = indices(d['y'])['NBR'], indices(e)['NBR'], indices(d['x'])['NBR']
		grow = []
		for b in sorted(np.unique(d['biome'])):
			m = d['biome'] == b
			grow.append([f'{b} {BIOMES[b]}', int(m.sum()), len(np.unique(d['point'][m])),
			             f'{np.mean(ndvi_y[m] - ndvi_x[m]):+.4f}', f'{np.mean(ndvi_y[m] - ndvi_e[m]):+.4f}',
			             f'{np.mean(nbr_y[m] - nbr_x[m]):+.4f}', f'{np.mean(nbr_y[m] - nbr_e[m]):+.4f}'])
		md += [f'By biome, NDVI and NBR bias without harmonization and with {chosen} (held out; unweighted means of '
		       f'the pairs):', '',
		       table(grow, ['biome', 'pairs', 'points', 'NDVI none', f'NDVI {chosen}', 'NBR none', f'NBR {chosen}']),
		       '']
		yrow = [[int(y), int((d['year'] == y).sum()), f'{np.mean(ndvi_y[d["year"] == y] - ndvi_x[d["year"] == y]):+.4f}',
		         f'{np.mean(ndvi_y[d["year"] == y] - ndvi_e[d["year"] == y]):+.4f}'] for y in np.unique(d['year'])]
		md += ['By year (unweighted means of the pairs):', '', table(yrow, ['year', 'pairs', 'NDVI none', f'NDVI {chosen}']), '']
		result[pair] = {'method': chosen, 'coefficients': {b: {'slope': round(coef[b][0], 4),
		                                                       'intercept': round(coef[b][1], 4)} for b in BANDS},
		                'ci95': ci, 'pairs': int(len(d['point'])), 'points': int(len(np.unique(d['point']))),
		                'score': score}
	c1 = {b: (result['TM/ETM+']['coefficients'][b]['slope'], result['TM/ETM+']['coefficients'][b]['intercept'])
	      for b in BANDS}
	c2 = {b: (result['ETM+/OLI']['coefficients'][b]['slope'], result['ETM+/OLI']['coefficients'][b]['intercept'])
	      for b in BANDS}
	tm = compose(c1, c2)
	result['TM/OLI'] = {'method': 'composition of TM/ETM+ and ETM+/OLI',
	                    'coefficients': {b: {'slope': round(tm[b][0], 4), 'intercept': round(tm[b][1], 4)}
	                                     for b in BANDS}}
	md += ['## TM/OLI (composition)', '',
	       table([[b, f'{tm[b][0]:.4f}', f'{tm[b][1]:+.4f}'] for b in BANDS], ['band', 'slope', 'intercept']), '']
	with open(out_json, 'w') as f:
		json.dump(result, f, indent=1)
	with open(out_md, 'w') as f:
		f.write('\n'.join(md))
	print('\n'.join(md))


if __name__ == '__main__':
	main(*sys.argv[1:3])
