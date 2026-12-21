"""The accuracy of a map of classes and the areas of its classes adjusted by it, with a stratified random sample (Olofsson
et al. 2014, doi 10.1016/j.rse.2014.02.015), and the calibration of the thresholds of the severity of a fire with field
plots of the composite burn index (CBI, Key & Benson 2006; GeoCBI, De Santis & Chuvieco 2009, doi
10.1016/j.rse.2008.10.011).

The pixels of each class of a map (its stratum) are counted, but a map has errors, and the area of a class counted on
it is biased by them (the omissions and commissions do not cancel). With a sample of points drawn at random inside
each class of the map (sample: a stratified random sample, MIN_PER_CLASS points at least in every class, the rest in
proportion to their area), labelled with their true class (the reference: from the field or from images of higher
resolution, without looking at the map), the error matrix in proportions of area p_ij = W_i n_ij / n_i. (W_i the share
of the map of class i, n_ij the points of map class i and reference class j) gives:

- the area of each reference class, A p.j (A: the area of the map), unbiased, with its standard error and its interval
  of 95 % (± 1.96 standard errors; their equations 9 and 10);
- the user's accuracy of each class (the share of its points that are of that class), the producer's (the share of
  the area of the class that the map finds) and the overall accuracy, with their standard errors (equations 5 to 7).

A sample that is not random inside each class, or reference labels that looked at the map, biases all of it. With few
points in a class (fewer than MIN_PER_CLASS), its intervals are wide and unsure.

The calibration (calibrate): the value of a burn index (dNBR, RdNBR...) at each field plot against its CBI (0 to 3),
fitted with the curve index = a + b exp(c CBI) (c of any sign: it bends up or down; a straight line when c is 0), and
the values of the index at the limits of the CBI classes of Miller & Thode 2007
(CBI_LIMITS: unchanged below 0.1, low below 1.25, moderate below 2.25, high): the thresholds of the classes for those
fires, with their intervals of 95 % from BOOTSTRAP resamples of the plots and the error of their prediction by
leave-one-out (an R² of the fit alone overstates how well it predicts a new plot). The thresholds of another region,
sensor or time after the fire are those of other plots.
"""

import math

import numpy as np

MIN_PER_CLASS = 50  # the points of a class of the sample at least (Olofsson et al. 2014, section 5.1.2)
Z95 = 1.959964  # the quantile 97.5 % of the normal: intervals of 95 %
CBI_LIMITS = {'low': 0.1, 'moderate': 1.25, 'high': 2.25}  # Miller & Thode 2007, their Table 2
BOOTSTRAP = 1000
C_GRID = np.linspace(-3, 3, 601)  # the exponents c of the fit (a and b by least squares for each)


def allocate(counts, total, min_per_class=MIN_PER_CLASS):
	"""The points of each class of COUNTS ({class: pixels of the map}) of a sample of TOTAL points: MIN_PER_CLASS at
	least (or all the pixels of a smaller class), the rest in proportion to their pixels; {class: points}."""
	classes = [k for k, v in counts.items() if v > 0]
	out = {k: min(int(counts[k]), int(min_per_class)) for k in classes}
	left = int(total) - sum(out.values())
	if left > 0:
		room = {k: counts[k] - out[k] for k in classes}
		weight = sum(room.values())
		if weight > 0:
			extra = {k: int(math.floor(left * room[k] / weight)) for k in classes}
			for k in sorted(classes, key=lambda k: -(left * room[k] / weight - extra[k]))[:left - sum(extra.values())]:
				extra[k] += 1
			out = {k: out[k] + min(extra[k], room[k]) for k in classes}
	return out


def sample(classes, n, seed=0):
	"""A stratified random sample of the array CLASSES (rows x columns of class codes, NaN or masked outside the map):
	N ({class: points}, see allocate) pixels drawn at random without replacement in each class: [(row, column, class)],
	reproducible with SEED."""
	rng = np.random.default_rng(seed)
	values = np.asarray(classes, dtype=float)
	out = []
	for k, m in sorted(n.items()):
		rows, cols = np.nonzero(values == k)
		pick = rng.choice(len(rows), size=min(int(m), len(rows)), replace=False)
		out += [(int(rows[i]), int(cols[i]), k) for i in sorted(pick)]
	return out


def olofsson(pairs, counts, pixel_area=1.0):
	"""The adjusted areas and accuracies (see the module) of the sample PAIRS ([(map class, reference class)]) of a map
	of COUNTS ({class: pixels}) of PIXEL_AREA (e.g. in ha): {'classes': [class], 'matrix': the counts n_ij (map rows,
	reference columns), 'proportions': p_ij, 'area': {class: {mapped, adjusted, se, ci95, user, user_se, producer,
	producer_se, points}}, 'overall', 'overall_se', 'notes'}. A class of the map without points is an error: its stratum
	cannot be estimated."""
	classes = sorted(set(counts) | {r for _, r in pairs}, key=lambda x: (str(type(x)), x))
	idx = {k: i for i, k in enumerate(classes)}
	q = len(classes)
	n = np.zeros((q, q))
	for m, r in pairs:
		if m not in idx:
			raise ValueError(f'a point of the sample has the map class {m!r}, which the map does not have')
		n[idx[m], idx[r]] += 1
	big_n = np.array([float(counts.get(k, 0)) for k in classes])  # pixels of each map class
	ni = n.sum(axis=1)
	empty = [classes[i] for i in range(q) if big_n[i] > 0 and ni[i] == 0]
	if empty:
		raise ValueError(f"the classes {', '.join(map(str, empty))} of the map have no point in the sample: every class "
		                 'of the map needs points to estimate its stratum')
	total = big_n.sum()
	w = big_n / total
	with np.errstate(invalid='ignore', divide='ignore'):
		share = np.where(ni[:, None] > 0, n / ni[:, None], 0.0)  # n_ij / n_i.
		p = w[:, None] * share
		col = p.sum(axis=0)
		var_term = np.where(ni[:, None] > 1, share * (1 - share) / (ni[:, None] - 1), 0.0)
		se_p = np.sqrt((w[:, None] ** 2 * var_term).sum(axis=0))
		user = np.diag(share)
		user_se = np.sqrt(np.where(ni > 1, user * (1 - user) / (ni - 1), np.nan))
		producer = np.where(col > 0, np.diag(p) / col, np.nan)
		est_n = (big_n[:, None] / np.where(ni[:, None] > 0, ni[:, None], np.nan) * n)
		est_n = np.nan_to_num(est_n).sum(axis=0)  # the estimated pixels of each reference class
	producer_se = np.full(q, np.nan)
	for j in range(q):
		if est_n[j] <= 0 or ni[j] < 2:
			continue
		first = big_n[j] ** 2 * (1 - producer[j]) ** 2 * user[j] * (1 - user[j]) / (ni[j] - 1)
		rest = sum(big_n[i] ** 2 * share[i, j] * (1 - share[i, j]) / (ni[i] - 1)
		           for i in range(q) if i != j and ni[i] > 1)
		producer_se[j] = math.sqrt((first + producer[j] ** 2 * rest) / est_n[j] ** 2)
	overall = float(np.trace(p))
	overall_se = float(math.sqrt(np.nansum(w ** 2 * np.where(ni > 1, user * (1 - user) / (ni - 1), 0.0))))
	area = total * pixel_area
	single = [classes[i] for i in range(q) if big_n[i] > 0 and ni[i] == 1]
	if single:  # the variance of a stratum of one point cannot be estimated: the standard errors are not 0 but unknown
		se_p = np.full(q, np.nan)
		producer_se = np.full(q, np.nan)
		overall_se = float('nan')
	notes = [f"the classes {', '.join(map(str, single))} of the map have a single labelled point: the variance of their "
	         'stratum cannot be estimated, so no standard error nor interval is given; label 2 or more (50 better)'
	         ] if single else []
	notes += [f"the class {classes[i]} has {int(ni[i])} points (fewer than {MIN_PER_CLASS}): its intervals are wide and "
	         'unsure' for i in range(q) if 0 < ni[i] < MIN_PER_CLASS]

	def num(x):
		return None if x is None or not np.isfinite(x) else float(x)
	return {'classes': classes, 'matrix': n.astype(int).tolist(), 'proportions': p.tolist(),
	        'area': {k: {'mapped': float(big_n[i] * pixel_area), 'adjusted': float(col[i] * area),
	                     'se': num(se_p[i] * area), 'ci95': num(Z95 * se_p[i] * area),
	                     'user': num(user[i]) if ni[i] else None, 'user_se': num(user_se[i]) if ni[i] else None,
	                     'producer': num(producer[i]), 'producer_se': num(producer_se[i]), 'points': int(ni[i])}
	                 for i, k in enumerate(classes)},
	        'overall': overall, 'overall_se': num(overall_se), 'notes': notes}


def _fit(cbi, index):
	"""(a, b, c, sum of squares) of index = a + b exp(c cbi): for each c of C_GRID, a and b by least squares; the c of
	the smallest sum of squares."""
	best = None
	for c in C_GRID:
		x = np.exp(c * cbi) if c else cbi  # c 0: the straight line (the limit of the exponential, rescaled)
		design = np.column_stack([np.ones_like(x), x])
		coef, *_ = np.linalg.lstsq(design, index, rcond=None)
		ss = float(((design @ coef - index) ** 2).sum())
		if best is None or ss < best[3]:
			best = (float(coef[0]), float(coef[1]), float(c), ss)
	return best


def _predict(a, b, c, cbi):
	return a + b * (np.exp(c * np.asarray(cbi, dtype=float)) if c else np.asarray(cbi, dtype=float))


def calibrate(cbi, index, boot=BOOTSTRAP, seed=0):
	"""The thresholds of a burn index from field plots (see the module): CBI and INDEX, the CBI (0 to 3, also the GeoCBI)
	and the value of the index of each plot: {'model': {a, b, c}, 'r2', 'rmse', 'loo_rmse' (the error of the prediction
	of a plot left out of the fit), 'plots', 'thresholds': {class: {value, ci95: [low, high]}} (the index at the limits
	of CBI_LIMITS), 'notes'}. Fewer than 10 plots are refused; fewer than 30, or none of a class, give notes."""
	cbi = np.asarray(cbi, dtype=float)
	index = np.asarray(index, dtype=float)
	ok = np.isfinite(cbi) & np.isfinite(index)
	cbi, index = cbi[ok], index[ok]
	if len(cbi) < 10:
		raise ValueError(f'the calibration needs 10 plots with a CBI and a value of the index at least: {len(cbi)} given')
	if cbi.min() < 0 or cbi.max() > 3:
		raise ValueError('the CBI (and the GeoCBI) goes from 0 to 3')
	if np.ptp(cbi) < 0.5:
		raise ValueError(f'the CBI of the plots spans {np.ptp(cbi):.2g} only: the calibration needs plots of several '
		                 'severities (unburned to high)')
	a, b, c, ss = _fit(cbi, index)
	tss = float(((index - index.mean()) ** 2).sum())
	loo = []
	for i in range(len(cbi)):
		keep = np.arange(len(cbi)) != i
		fa, fb, fc, _ = _fit(cbi[keep], index[keep])
		loo.append(float(_predict(fa, fb, fc, cbi[i]) - index[i]))
	rng = np.random.default_rng(seed)
	limits = np.array(list(CBI_LIMITS.values()))
	draws, edges = [], []
	for _ in range(int(boot)):
		k = rng.integers(0, len(cbi), len(cbi))
		if np.ptp(cbi[k]) == 0:
			continue
		fa, fb, fc, _ = _fit(cbi[k], index[k])
		draws.append(_predict(fa, fb, fc, limits))
		edges.append((fa, fb, fc, fc in (C_GRID[0], C_GRID[-1])))
	draws = np.array(draws)
	at = _predict(a, b, c, limits)
	thresholds = {name: {'value': float(at[i]),
	                     'ci95': [float(np.percentile(draws[:, i], 2.5)), float(np.percentile(draws[:, i], 97.5))]
	                     if len(draws) else None}
	              for i, name in enumerate(CBI_LIMITS)}
	notes = []
	if c in (C_GRID[0], C_GRID[-1]):
		notes.append(f'the exponent c of the fit is at the end of its range ({c:g}, of {C_GRID[0]:g} to {C_GRID[-1]:g}): '
		             'the curve does not describe these plots well; do not use its thresholds')
	edge = float(np.mean([d[3] for d in edges])) if edges else 0.0
	if edge > 0.05:
		notes.append(f'{100 * edge:.0f} % of the bootstrap fits have the exponent at the end of its range: the '
		             'intervals may be too narrow')
	if len(cbi) < 30:
		notes.append(f'{len(cbi)} plots: few for thresholds (wide intervals); the fit may follow these plots more than the '
		             'fires (overfitting): compare loo_rmse with rmse')
	bounds = [0] + list(CBI_LIMITS.values()) + [3.01]
	names = ['unchanged'] + list(CBI_LIMITS)
	for lo, hi, name in zip(bounds[:-1], bounds[1:], names):
		if not ((cbi >= lo) & (cbi < hi)).any():
			notes.append(f'no plot of the class {name} (CBI {lo:g} to {min(hi, 3):g}): its threshold is extrapolated')
	if not all(np.diff(at) > 0):
		notes.append('the thresholds do not rise with the CBI: the index does not separate the classes in these plots')
	return {'model': {'a': a, 'b': b, 'c': c}, 'r2': 1 - ss / tss if tss else None,
	        'rmse': math.sqrt(ss / len(cbi)), 'loo_rmse': math.sqrt(float(np.mean(np.square(loo)))),
	        'plots': int(len(cbi)), 'thresholds': thresholds, 'notes': notes}


SHIFTS = (-0.1, -0.05, 0.0, 0.05, 0.1)  # in the unit of the index (dNBR, RdNBR without the factor 1000)


def sensitivity(values, thresholds, pixel_area=1.0, shifts=SHIFTS):
	"""The area of each class of the continuous index VALUES (an array, NaN without value) with the THRESHOLDS ([lowest
	value of each class above the first], rising) moved together by each SHIFT (in the unit of the index), in units of
	PIXEL_AREA: [{shift, thresholds, areas: [the area of each class, from the first]}], the sensitivity of the areas of
	the classes to the choice of the thresholds."""
	v = np.asarray(values, dtype=float)
	v = v[np.isfinite(v)]
	out = []
	for s in shifts:
		t = [x + s for x in thresholds]
		edges = [-np.inf] + t + [np.inf]
		counts = [int(((v >= lo) & (v < hi)).sum()) for lo, hi in zip(edges[:-1], edges[1:])]
		out.append({'shift': float(s), 'thresholds': t, 'areas': [c * pixel_area for c in counts]})
	return out
