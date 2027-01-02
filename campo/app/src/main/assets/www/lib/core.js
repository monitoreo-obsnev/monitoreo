/*
 * MonitorEO in JavaScript: the core of the Python package monitoreo (src/monitoreo) ported to the Earth Engine
 * JavaScript API, for the app of the Code Editor (ui.js) and for the tests that compare both (tests/test_gee.py).
 *
 * It uses the globals ee and CATALOG (catalog.js, written by build.py from catalog.json with the formulas already
 * resolved to band names). ES5 only, as the Code Editor. Every function keeps the name and the behaviour of the
 * Python function it ports (module.function in the comments): change both together.
 *
 * A spec names a variable of the catalog by its ref, or carries the entry of the data of Earth Engine outside the
 * catalog that it computes (spec.entry, see customEntry): any image or collection of images given by its ID.
 */

var MonitorEO = (function () {

	// Catalog (catalog.py) ------------------------------------------------------------------------------------------

	function variables() {
		return CATALOG.variables;
	}

	// catalog.SAME_REFS: the refs of entries that left the catalog because they computed the same as another one
	var SAME_REFS = {30: 15};

	function byRef(ref) {
		var entries = variables(), wanted = SAME_REFS[ref] || Number(ref);
		for (var i = 0; i < entries.length; i++) {
			if (entries[i].ref === wanted) return entries[i];
		}
		throw new Error('no entry with ref ' + ref + ' in the catalog of MonitorEO');
	}

	// The short name of the Earth Engine collection COL in the lists of variables (dock.collection_label of the QGIS
	// plugin): its last part (MOD13Q1), or its last two when another collection of the catalog ends as it does
	// (MODIS-Aqua/L3SMI and MODIS-Terra/L3SMI: the Chl-a of Aqua and of Terra)
	function colLabel(col) {
		var parts = String(col || '').replace(/\/+$/, '').split('/'), last = parts[parts.length - 1];
		var shared = variables().some(function (e) {
			return e.col && e.col !== col && String(e.col).replace(/\/+$/, '').split('/').pop() === last;
		});
		return shared && parts.length > 1 ? parts.slice(-2).join('/') : last;
	}

	// catalog.name_key: NAME (of a variable or a sensor) as the catalog compares it, in lower case and without spaces
	function nameKey(name) {
		return String(name).toLowerCase().replace(/ /g, '');
	}

	// catalog.OTHER_NAMES: other names of the variables in the literature, the same formula: the LSWI (Xiao et al. 2004) is
	// the NDMI (Wilson & Sader 2002) and the NDII (Hardisky et al. 1983)
	var OTHER_NAMES = {NDMI: 'LSWI', NDII: 'LSWI'};

	// catalog.other_names: the other names of the variable INDEX: ['NDMI', 'NDII'] of the LSWI
	function otherNames(index) {
		return Object.keys(OTHER_NAMES).filter(function (name) { return nameKey(OTHER_NAMES[name]) === nameKey(index); });
	}

	// catalog.find: the entry of a variable by REF, or by INDEX and SENSOR and, when several collections have them
	// (MOD13Q1 and MYD13Q1), COLLECTION (without it, the first entry); an Error with the options if there is none
	// catalog.DEFAULT_COLLECTIONS: the collection of a variable without collection when the first one has ended
	var DEFAULT_COLLECTIONS = {'ndwi modis': 'MODIS/061/MOD09A1'};
	function findEntry(index, sensor, collection, ref) {
		if (ref !== null && ref !== undefined) return byRef(ref);
		var none = function (x) { return x === null || x === undefined; };
		var matches = variables().filter(function (e) {
			return nameKey(e.index) === nameKey(index) && (none(sensor) || nameKey(e.sensor) === nameKey(sensor)) &&
				(none(collection) || e.col === collection);
		});
		if (!matches.length) {
			var options = [];
			variables().forEach(function (e) {
				var o = e.index + ' (' + e.sensor + ')';
				if (nameKey(e.index) === nameKey(index) && options.indexOf(o) < 0) options.push(o);
			});
			var same = options.length ? [] : Object.keys(OTHER_NAMES).filter(function (o) { return nameKey(o) === nameKey(index); });
			// (the package also says the closest variables, catalog.closest: here they are chosen from a menu)
			throw new Error((none(index) ? 'None' : index) + (sensor ? ' with sensor ' + sensor : '') +
				(collection ? ' and collection ' + collection : '') + ' is not in the catalog of MonitorEO. ' +
				(options.length ? 'Options: ' + options.sort().join(', ') :
					same.length ? 'It is the ' + OTHER_NAMES[same[0]] + ' of the catalog, the same formula with another name' :
					'See the list of variables (list_variables; command line: monitoreo list)'));
		}
		if (none(collection) && matches.length > 1) {  // the default of a variable whose first collection has ended
			var col = DEFAULT_COLLECTIONS[nameKey(matches[0].index) + ' ' + nameKey(matches[0].sensor)];
			return matches.filter(function (e) { return e.col === col; })[0] || matches[0];
		}
		return matches[0];
	}

	// catalog.number: number of a field of the catalog ('#' or missing = DEFAULT)
	function number(v, def) {
		var x = parseFloat(v);
		return isNaN(x) ? def : x;
	}

	// Dates (client side, in UTC) -----------------------------------------------------------------------------------

	function date(text) {
		var p = String(text).split('-');
		return new Date(Date.UTC(Number(p[0]), Number(p[1]) - 1, Number(p[2])));
	}

	// Whether TEXT is a day that exists, as YYYY-MM-DD (composite._date: date.fromisoformat refuses 2025-02-30, which
	// date() would take as 2 March)
	function isDate(text) {
		text = String(text);
		if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return false;
		var d = date(text);
		return !isNaN(d.getTime()) && iso(d) === text;
	}

	// Whether TEXT is a day of the year that exists, as MM-DD (29 February too: composite._md takes it as the 28th in
	// common years)
	function isMonthDay(text) {
		text = String(text);
		if (!/^\d{2}-\d{2}$/.test(text)) return false;
		var p = text.split('-'), m = Number(p[0]), d = Number(p[1]);
		return m >= 1 && m <= 12 && d >= 1 && d <= daysInMonth(2000, m);
	}

	function ymd(y, m, d) {
		return new Date(Date.UTC(y, m - 1, d));
	}

	function iso(d) {
		return d.toISOString().slice(0, 10);
	}

	function addDays(d, n) {
		return new Date(d.getTime() + n * 86400000);
	}

	function daysInMonth(y, m) {
		return new Date(Date.UTC(y, m, 0)).getUTCDate();
	}

	function minDate(a, b) {
		return a < b ? a : b;
	}

	function maxDate(a, b) {
		return a > b ? a : b;
	}

	// Temporal aggregation (composite.py) ---------------------------------------------------------------------------

	var TEMPORAL = ['period', 'annual', 'monthly', '16-day'];
	var METRICS = 'mean, median, mode, min, max, sum, std (standard deviation), cv (coefficient of variation, %), ' +
		'count or pN (percentile N, e.g. p95, p2.5)';
	var SIMPLE = ['mean', 'median', 'mode', 'min', 'max', 'sum', 'std', 'cv', 'count'];
	var DAYS = 'days';  // composite.DAYS: the snow cover days, the only metric of the variable SCD (see days)
	var MELT = 'melt';  // composite.MELT: the snow melt-out day, the only metric of the variable SMOD (see melt)
	var MELT_SEASON = ['01-01', '08-31'];  // composite.MELT_SEASON: its season when none is given
	// composite.ONLY: the metrics of one variable, that the others do not take, and what each one is
	var ONLY = {days: 'that of the snow cover days (variable SCD)', melt: 'that of the snow melt-out day (variable SMOD)'};
	// composite.CV: the coefficient of variation, 100 × the standard deviation / the mean, in % (Pearson 1896), of the
	// images of each pixel or of the pixels of a region, computed from the reducers of the mean and of the standard
	// deviation (population), without a value where the mean is 0; composite.SPREAD: the metrics whose values are not in
	// the range of the variable (their colour ramp comes from the map, see rampEntry)
	var CV = 'cv';
	var SPREAD = ['std', 'cv'];
	// composite.RGB_METRICS: the metrics of the true colour (RGB) of the images of a variable: each band with the
	// metric (mean, median or pN), or, with max and min, the bands of the image where the variable is highest or lowest
	// on each pixel (composite.MOSAICS: Earth Engine qualityMosaic), so that the colours are those of one date
	var RGB_METRICS = 'mean, median, min, max or pN';
	var MOSAICS = ['max', 'min'];

	// composite.is_cv
	function isCv(metric) {
		return String(metric || '').trim().toLowerCase() === CV;
	}

	// composite.is_days
	function isDays(metric) {
		return typeof metric === 'string' && metric.trim().toLowerCase() === DAYS;
	}

	// composite.is_melt
	function isMelt(metric) {
		return typeof metric === 'string' && metric.trim().toLowerCase() === MELT;
	}

	// composite.is_yearly: whether the variable of the entry E has one image per year (GPP, NPP), dated on its 1 January
	function isYearly(e) {
		return String((e || {}).tr || '').trim().toLowerCase() === 'yearly';
	}

	// composite.check_step: error if METRIC is that of the snow melt-out day ('melt'), one per season of each year, or the
	// entry E of the variable has one image per year (isYearly), and STEP (of a series, a trend, an animation, or the
	// temporal aggregation of a map) is shorter than a year
	function checkStep(metric, step, e) {
		var several = step === 'daily' && String(metric).trim().toLowerCase() === 'sum' ? imageDays(e) : null;
		if (several) {
			throw new Error('each image of ' + e.index + ' (' + e.sensor + ') covers ' + several[0] + ' days, so it has no ' +
				"sum by day: use the step '16-day', 'monthly' or 'annual', or the metric mean");
		}
		if (isYearly(e) && step !== 'annual' && step !== 'period') {
			throw new Error(e.index + ' (' + e.sensor + ") has one image per year: use the step 'annual' (temporal " +
				"'annual' or 'period' for a map; a trend without deseasonalize), not '" + step + "'");
		}
		if (isMelt(metric) && step !== 'annual' && step !== 'period') {
			throw new Error("the snow melt-out day (metric '" + MELT + "') is one per year (or season of each year): " +
				"use the step 'annual' (temporal 'annual' or 'period' for a map), not '" + step + "'");
		}
	}

	// variable.check_step: the same for the spec S, with METRIC (by default its own)
	function checkSpecStep(s, step, metric) {
		checkStep(metric || s.metric, step, s.entry || s.ref !== undefined && s.ref !== null ? entryOf(s) : null);
	}

	// composite.reducer (that of the coefficient of variation: of the mean and the standard deviation, outputs mean and
	// stdDev, from which cv and cvValue compute it)
	function reducer(metric) {
		var m = String(metric).trim().toLowerCase();
		var simple = {mean: 'mean', median: 'median', mode: 'mode', min: 'min', max: 'max', sum: 'sum', std: 'stdDev',
			count: 'count'};
		if (simple[m]) return ee.Reducer[simple[m]]();
		if (m === CV) return ee.Reducer.mean().combine(ee.Reducer.stdDev(), '', true);
		var p = /^p(\d+(?:\.\d+)?)$/.exec(m);
		if (p && Number(p[1]) <= 100) return ee.Reducer.percentile([Number(p[1])]);
		throw new Error('unknown metric ' + metric + ': use ' + METRICS);
	}

	// composite.check_metric: error if METRIC is not valid (without Earth Engine)
	function checkMetric(metric) {
		var m = String(metric).trim().toLowerCase();
		if (SIMPLE.indexOf(m) >= 0 || ONLY[m]) return;
		var p = /^p(\d+(?:\.\d+)?)$/.exec(m);
		if (!(p && Number(p[1]) <= 100)) throw new Error('unknown metric ' + metric + ': use ' + METRICS);
	}

	// composite.cv: image of the coefficient of variation (%) from the images of the mean and of the standard
	// deviation, masked where the mean is 0 (Earth Engine would give 0 there)
	function cv(mean, std) {
		mean = ee.Image(mean);
		return ee.Image(std).divide(mean).multiply(100).updateMask(mean.neq(0));
	}

	// composite.ee_value_of: the statistic STAT of a region from the feature F of the result of reducer(STAT) over it:
	// the output OUT, or, for the coefficient of variation, 100 × stdDev / mean (null without them or with a mean of 0)
	function statValue(f, stat, out, prefix) {
		f = ee.Feature(f);
		prefix = prefix || '';
		if (!isCv(stat)) return f.get(ee.String(prefix).cat(out));
		var mean = f.get(prefix + 'mean'), std = f.get(prefix + 'stdDev');
		return ee.Algorithms.If(mean, ee.Algorithms.If(std, ee.Number(std).multiply(100).divide(mean), 0), null);
	}

	// composite.cv_number: the coefficient of variation (%) of the evaluated MEAN and STD, or null
	function cvNumber(mean, std) {
		if (mean === null || mean === undefined || std === null || std === undefined || mean === 0) return null;
		return 100 * std / mean;
	}

	// composite.check_rgb_metric: error if METRIC does not give the true colour of the images (see RGB_METRICS)
	function checkRgbMetric(metric) {
		checkMetric(metric);
		var m = String(metric).trim().toLowerCase();
		if (['mean', 'median', 'min', 'max'].indexOf(m) < 0 && m.charAt(0) !== 'p') {
			throw new Error('the true colour of the images takes the metrics ' + RGB_METRICS + ', not ' + metric +
				': the ' + m + ' of the red, green and blue bands is not a colour');
		}
	}

	// composite._md: date of MM-DD in YEAR (29 February is the 28th in common years)
	function md(year, text) {
		var p = String(text).split('-');
		var month = Number(p[0]);
		return ymd(year, month, Math.min(Number(p[1]), daysInMonth(year, month)));
	}

	// The names of the steps in every chart, table and text (the CSV keep the date), those of composite.crosses_year, season_of,
	// year_name, step_name and years_name: a season that crosses the new year, from October 2022 to June 2023, is '2022-23'
	function crossesYear(season) { return Boolean(season && season.length === 2 && season[1] < season[0]); }
	function seasonOf(step, season) { return step === 'annual' && crossesYear(season) ? season : null; }
	function yearName(year, season) {
		return crossesYear(season) ? year + '-' + ('0' + (Number(year) + 1) % 100).slice(-2) : String(year);
	}
	function stepName(day, step, season) {
		day = String(day).slice(0, 10);
		if (step === 'annual') {
			var year = Number(day.slice(0, 4));
			return yearName(crossesYear(season) && day.slice(5) < season[0] ? year - 1 : year, season);
		}
		return step === 'monthly' && day.slice(8) === '01' ? day.slice(0, 7) : day;
	}
	// TO: the word between the first and the last season (' to ')
	function yearsName(period, season, to) {
		var years = crossesYear(season) ? windows(period, season).map(function (w) { return w[0]; }) :
			period.map(function (d) { return String(d).slice(0, 4); });
		var first = yearName(years[0], season), last = yearName(years[years.length - 1], season);
		return first === last ? first : first + (crossesYear(season) ? to || ' to ' : '-') + last;
	}

	// composite.windows: [year, first day, day after the last] of each year of PERIOD, or of each season of each year
	function windows(period, season) {
		[period[0], period[1]].forEach(function (d) {
			if (!isDate(d)) throw new Error('not a valid date (YYYY-MM-DD): ' + d);
		});
		if (season && (typeof season === 'string' || season.length !== 2)) {  // composite.check_season
			throw new Error('the season is two days, the first and the last one (MM-DD), e.g. ["06-01", "08-31"], not ' +
				JSON.stringify(season));
		}
		(season || []).forEach(function (d) {
			if (!isMonthDay(d)) throw new Error('not a valid day of the season (MM-DD): ' + d);
		});
		var start = date(period[0]), end = date(period[1]);
		if (end < start) throw new Error('period ' + period.join(' / ') + ': the end is before the start');
		var out = [];
		for (var y = start.getUTCFullYear() - (season ? 1 : 0); y <= end.getUTCFullYear(); y++) {
			var ws, we;
			if (season) {
				ws = md(y, season[0]);
				we = md(y, season[1]);
				if (we < ws) we = md(y + 1, season[1]);
			} else {
				ws = ymd(y, 1, 1);
				we = ymd(y, 12, 31);
			}
			ws = maxDate(ws, start);
			we = minDate(we, end);
			if (ws <= we) out.push([y, ws, addDays(we, 1)]);
		}
		if (!out.length) throw new Error('no day of the season ' + season + ' in the period ' + period.join(' / '));
		return out;
	}

	// composite.bins: [month, first day, day after the last] of the months or 16 days periods of a window
	function bins(win, temporal) {
		var out = [];
		var d = win[1], we = win[2];
		while (d < we) {
			var nxt = temporal === 'monthly' ? ymd(d.getUTCFullYear(), d.getUTCMonth() + 2, 1) : addDays(d, 16);
			out.push([d.getUTCMonth() + 1, d, minDate(nxt, we)]);
			d = nxt;
		}
		return out;
	}

	// composite._reduce: image of COL reduced with RED (a metric, or an ee.Reducer), with the bands BANDS (one, 'value',
	// by default), all masked if COL is empty. With MOSAIC ('max' or 'min'), the bands of the image where the first band
	// is highest or lowest on each pixel instead (the true colour of the date of the maximum or minimum of the variable)
	function reduce(col, red, bands, mosaic) {
		bands = bands || ['value'];
		var empty = ee.Image.constant(bands.length > 1 ? bands.map(function () { return 0; }) : 0).toFloat()
			.rename(bands).updateMask(0);
		var out;
		if (typeof red === 'string' && isCv(red)) {  // one band: the true colour refuses it (checkRgbMetric)
			var both = col.reduce(reducer(CV));  // bands <band>_mean and <band>_stdDev
			return ee.Image(ee.Algorithms.If(col.size().gt(0), cv(both.select(0), both.select(1)).rename(bands), empty));
		}
		if (typeof red === 'string') red = reducer(red);
		if (mosaic === 'max') {
			out = col.qualityMosaic(bands[0]).select(bands);
		} else if (mosaic === 'min') {
			var low = col.map(function (i) {
				return ee.Image(i).addBands(ee.Image(i).select(bands[0]).multiply(-1).rename('_low'));
			});
			out = low.qualityMosaic('_low').select(bands);
		} else {
			out = col.reduce(red).rename(bands);
		}
		return ee.Image(ee.Algorithms.If(col.size().gt(0), out, empty));
	}

	function asDate(d) {
		return d instanceof Date ? d : date(d);
	}

	// composite.days: image ('value') of the snow cover days of the images of COL (100 = snow, 0 = no snow) between
	// START and END (dates or 'YYYY-MM-DD', END excluded): the sum over the calendar months of the window of the mean of
	// the images of each month / 100 x the days of that month in the window; a month without images on a pixel takes
	// the mean of the others weighted by their days; masked where no month has an image
	function days(col, start, end) {
		start = asDate(start);
		end = asDate(end);
		var snow = [], seen = [];
		bins([null, start, end], 'monthly').forEach(function (b) {
			var n = Math.round((b[2] - b[1]) / 86400000);
			var mean = reduce(col.filterDate(iso(b[1]), iso(b[2])), 'mean');
			snow.push(mean.multiply(n / 100));
			seen.push(ee.Image.constant(n).toFloat().rename('value').updateMask(mean.mask()));
		});
		var weighted = ee.ImageCollection.fromImages(snow).sum();
		var observed = ee.ImageCollection.fromImages(seen).sum();
		return weighted.divide(observed).multiply(Math.round((end - start) / 86400000)).updateMask(observed.gt(0))
			.toFloat().rename('value');
	}

	// composite.SNOW: an image of the snow (100 = snow, 0 = no snow) has snow from 50 up (not SNOW: that name is the
	// table of the snow products below, and a second var of the same name in this scope would replace this one)
	var SNOW_FROM = 50;

	// composite.melt: image ('value') of the snow melt-out day of the images of COL (100 = snow, 0 = no snow) between
	// START and END (dates or 'YYYY-MM-DD', END excluded): the day of the year (1 = 1 January of the year of the last day
	// of the window) of the first image without snow after the last image with snow; with no image with snow, that of
	// the first image without snow; masked where the snow does not go in the window or no image is clear
	function melt(col, start, end) {
		start = asDate(start);
		end = asDate(end);
		var jan1 = ee.Date(iso(ymd(addDays(end, -1).getUTCFullYear(), 1, 1)));
		col = col.filterDate(iso(start), iso(end));
		var daysOf = col.map(function (img) {
			img = ee.Image(img);
			var value = img.select('value');
			var doy = ee.Image.constant(ee.Date(img.get('system:time_start')).difference(jan1, 'day').floor().add(1))
				.toFloat();
			return doy.updateMask(value.gte(SNOW_FROM)).rename('snow').addBands(doy.updateMask(value.lt(SNOW_FROM)).rename('free'));
		});
		var last = daysOf.select('snow').max().unmask(-1e6);  // no image with snow: before every image
		var after = daysOf.select('free').map(function (i) { return ee.Image(i).updateMask(ee.Image(i).gt(last)); });
		var empty = ee.Image.constant(0).toFloat().rename('value').updateMask(0);
		return ee.Image(ee.Algorithms.If(col.size().gt(0), after.min().toFloat().rename('value'), empty));
	}

	// composite.spans: [first day, day after the last] of the spans over which the snow cover days of PERIOD are
	// averaged with temporal 'period': its seasons, or, without a season, the spans of 12 months from its first day
	function spans(period, season) {
		if (season) return windows(period, season).map(function (w) { return [w[1], w[2]]; });
		var start = date(period[0]), end = addDays(date(period[1]), 1);
		var out = [], d = start, k = 1;
		while (d < end) {
			var y = start.getUTCFullYear() + k, m = start.getUTCMonth() + 1;
			var nxt = ymd(y, m, Math.min(start.getUTCDate(), daysInMonth(y, m)));
			out.push([d, minDate(nxt, end)]);
			d = nxt;
			k++;
		}
		return out;
	}

	// composite.per_day: the images of COL ('value'), each of DAYS days from its date (fewer in the last one of the year,
	// until 31 December), as their amount per day: divided by their days if they are their TOTAL. With the property
	// until, the end of their days (see shared)
	function perDay(col, days, total) {
		return col.map(function (img) {
			img = ee.Image(img);
			var start = ee.Date(img.get('system:time_start'));
			var n = ee.Date.fromYMD(start.get('year').add(1), 1, 1).difference(start, 'day').min(days);
			var out = total ? img.divide(ee.Image.constant(n)) : img;
			return out.toFloat().rename('value').copyProperties(img, ['system:time_start'])
				.set('until', start.advance(n, 'day').millis());
		});
	}

	// composite.sharing: the images of COL (of perDay, with DAYS) with some of their days between START and END (END
	// excluded). First by their dates, which Earth Engine knows without computing the images
	function sharing(col, start, end, days) {
		var first = asDate(start);
		return col.filterDate(iso(addDays(first, 1 - days)), iso(asDate(end)))
			.filter(ee.Filter.gt('until', ee.Date(iso(first)).millis()));
	}

	// composite.shared: those images, each times its days between START and END: their sum is the total of these days
	function shared(col, start, end, days) {
		var a = ee.Date(iso(asDate(start))).millis(), b = ee.Date(iso(asDate(end))).millis();
		return sharing(col, start, end, days).map(function (img) {
			img = ee.Image(img);
			var n = ee.Number(img.get('until')).min(b).subtract(ee.Number(img.get('system:time_start')).max(a))
				.divide(86400000);
			return img.multiply(ee.Image.constant(n)).toFloat().rename('value');
		});
	}

	// composite.share: image ('value') of the fraction (0 to 1) of the images of each pixel between START and END (END
	// excluded) that have a value in COL: those of EVERY, the same collection without its pixel filters; or, with SEVERAL
	// (images of perDay), the fraction of the days. Masked where COL has none
	function share(col, every, start, end, several) {
		if (several) {
			var ones = col.map(function (i) {
				return ee.Image(i).mask().selfMask().toFloat().rename('value')
					.copyProperties(ee.Image(i), ['system:time_start', 'until']);
			});
			return reduce(shared(ones, start, end, several), 'sum').divide((asDate(end) - asDate(start)) / 86400000)
				.rename('value');
		}
		var n = [col, every].map(function (c) {
			return reduce(c.filterDate(iso(asDate(start)), iso(asDate(end))), 'count');
		});
		return n[0].updateMask(n[0].gt(0)).divide(n[1]).toFloat().rename('value');
	}

	// composite.whole: IMG, the sum of the images of COL between START and END, masked where less than WHOLE_SUM of them
	// have a value (see share); IMG as it is without EVERY
	function wholeSum(img, col, every, start, end, several) {
		return every ? img.updateMask(share(col, every, start, end, several).gte(WHOLE_SUM)) : img;
	}

	// composite.enough: IMG, the reduction of the images of COL between START and END, masked where they are fewer than
	// LEAST (leastOfMap: a gap of the collection); IMG as it is without LEAST
	function enough(img, col, start, end, least, several) {
		if (!least) return img;
		var mine = several ? sharing(col, start, end, several) :
			col.filterDate(iso(asDate(start)), iso(asDate(end)));
		return img.updateMask(ee.Image.constant(mine.size().gte(least)));
	}

	// composite.reduce_span: image of the images of COL between START and END (dates or 'YYYY-MM-DD', END excluded)
	// reduced with RED (see reduce), or, for the snow cover days ('days'), their days (see days), and for the snow
	// melt-out day ('melt'), its day (see melt). With SEVERAL, COL is of perDay (images of several days each), and its
	// sum that of the days of the window (see shared)
	function reduceSpan(col, red, start, end, bands, mosaic, several) {
		if (several && String(red).trim().toLowerCase() === 'sum') return reduce(shared(col, start, end, several), 'sum');
		if (isDays(red) || isMelt(red)) {
			if (bands && bands.length > 1) {
				throw new Error(isDays(red) ? 'the snow cover days have no true colour' :
					'the snow melt-out day has no true colour');
			}
			return isDays(red) ? days(col, start, end) : melt(col, start, end);
		}
		return reduce(col.filterDate(iso(asDate(start)), iso(asDate(end))), red, bands, mosaic);
	}

	// composite.date_filter
	function dateFilter(wins) {
		var filters = wins.map(function (w) {
			return ee.Filter.date(iso(w[1]), iso(w[2]));
		});
		return filters.length === 1 ? filters[0] : ee.Filter.or.apply(null, filters);
	}

	// composite._mosaic: the mosaic of METRIC for an image with BANDS (see reduce): only for the true colour, whose
	// first band is the variable
	function mosaic(metric, bands) {
		var m = String(metric).trim().toLowerCase();
		return bands.length > 1 && MOSAICS.indexOf(m) >= 0 ? m : null;
	}

	// composite.composite: one image of the collection COL of images of PERIOD, with one band, 'value', or with BANDS,
	// the variable ('value') and its true colour (red, green, blue). SEVERAL: see reduceSpan. With EVERY (see share),
	// without the years or months of each pixel with less than WHOLE_SUM of their images. LEAST: a function of the first
	// day and the day after the last of each of them, the fewest images that they need (leastOfMap); those with fewer
	// are left out
	function composite(col, metric, temporal, interannual, period, season, bands, several, every, least) {
		bands = bands || ['value'];
		checkMetric(metric);
		checkStep(metric, temporal);
		season = season || (isMelt(metric) ? MELT_SEASON : null);
		var wins = windows(period, season);
		var red = metric, mos = mosaic(metric, bands);
		function part(a, b) {
			var img = wholeSum(reduceSpan(col, red, a, b, bands, mos, several), col, every, a, b, several);
			return least && temporal !== 'period' ? enough(img, col, a, b, least(iso(asDate(a)), iso(asDate(b))), several) : img;
		}
		if (temporal === 'period') {
			if (several && String(metric).trim().toLowerCase() === 'sum') {  // each season has its days
				return reduce(ee.ImageCollection.fromImages(wins.map(function (w) { return part(w[1], w[2]); })), 'sum');
			}
			if (isDays(metric) || isMelt(metric)) {  // the mean of those of each season or year
				return reduce(ee.ImageCollection.fromImages(spans(period, season).map(function (sp) {
					return reduceSpan(col, metric, sp[0], sp[1], bands);
				})), 'mean');
			}
			return reduce(col.filter(dateFilter(wins)), red, bands, mos);
		}
		checkMetric(interannual);
		var red2 = interannual, mos2 = mosaic(interannual, bands);
		if (temporal === 'annual') {
			var years = wins.map(function (w) {
				return part(w[1], w[2]);
			});
			return reduce(ee.ImageCollection.fromImages(years), red2, bands, mos2);
		}
		if (temporal !== 'monthly' && temporal !== '16-day') {
			throw new Error('unknown temporal aggregation ' + temporal + ': use ' + TEMPORAL.join(', '));
		}
		var parts = {};
		wins.forEach(function (w) {
			bins(w, temporal).forEach(function (b) {
				(parts[b[0]] = parts[b[0]] || []).push(part(b[1], b[2]));
			});
		});
		var months = Object.keys(parts).map(Number).sort(function (a, b) { return a - b; }).map(function (m) {
			return reduce(ee.ImageCollection.fromImages(parts[m]), red2, bands, mos2);
		});
		// the snow cover days of a season are those of its months, summed
		return reduce(ee.ImageCollection.fromImages(months), isDays(metric) ? 'sum' : 'mean', bands);
	}

	// Sensors: quality masks, scale and offset, formula (sensors.py) ------------------------------------------------

	var LANDSAT_57 = {SR_B1: 'blue', SR_B2: 'green', SR_B3: 'red', SR_B4: 'nir', SR_B5: 'swir1', SR_B7: 'swir2',
		ST_B6: 'st', QA_PIXEL: 'QA_PIXEL'};
	var LANDSAT_89 = {SR_B2: 'blue', SR_B3: 'green', SR_B4: 'red', SR_B5: 'nir', SR_B6: 'swir1', SR_B7: 'swir2',
		ST_B10: 'st', QA_PIXEL: 'QA_PIXEL', SR_QA_AEROSOL: 'SR_QA_AEROSOL'};
	// sensors.RADSAT_57 and RADSAT_89: the bit of QA_RADSAT of each band
	var RADSAT_57 = {blue: 0, green: 1, red: 2, nir: 3, swir1: 4, st: 5, swir2: 6};
	var RADSAT_89 = {blue: 1, green: 2, red: 3, nir: 4, swir1: 5, swir2: 6};
	// sensors.MAX_SR and KEEP_SATURATED (see saturated), and FAULTY and FAULTY_FLAG: the scenes of Landsat 5 with the
	// shutter in the image, and with it the thermal band and the clouds of QA_PIXEL wrong. FAULTY_SNOW: those that the variables of
	// KEEP_SATURATED leave out instead
	var MAX_SR = 43636;
	var FAULTY = {'LANDSAT/LT05/C02/T1_L2': [['2001-08-21', '2001-10-19'], ['2002-01-29', '2002-05-01']]};
	var FAULTY_SNOW = {'LANDSAT/LT05/C02/T1_L2': [['2002-04-05', '2002-04-06']]};
	var FAULTY_FLAG = ['SENSOR_ANOMALIES', 'SHUTTER_INTRUSION'];
	var KEEP_SATURATED = ['NDSI', 'SCF', 'SCD', 'SMOD', 'ALBEDO'];
	var LANDSAT = [  // collection, bands, last date
		['LANDSAT/LT05/C02/T1_L2', LANDSAT_57, null],
		['LANDSAT/LE07/C02/T1_L2', LANDSAT_57, '2003-06-01'],
		['LANDSAT/LC08/C02/T1_L2', LANDSAT_89, null],
		['LANDSAT/LC09/C02/T1_L2', LANDSAT_89, null]
	];
	var CLOUD_SCORE = 'GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED';
	// sensors.RGB: the true colour (RGB) of the images of a variable, the red, green and blue surface reflectance bands
	// of each sensor with their scale and offset (reflectance = raw value x scale + offset). Sentinel-2 L2A: B4, B3, B2;
	// Landsat Collection 2 Level-2: those named red, green and blue by rawCollection; MODIS daily surface reflectance
	// (MOD09GA, MYD09GA, those of the cloud frequency): sur_refl_b01, b04, b03. The other MODIS products, the climate
	// and the fixed layers have no true colour
	var RGB = {
		'Sentinel-2': [['B4', 'B3', 'B2'], 0.0001, 0.0],
		'Landsat': [['red', 'green', 'blue'], 2.75e-05, -0.2],
		'MODIS/061/MOD09GA': [['sur_refl_b01', 'sur_refl_b04', 'sur_refl_b03'], 0.0001, 0.0],
		'MODIS/061/MYD09GA': [['sur_refl_b01', 'sur_refl_b04', 'sur_refl_b03'], 0.0001, 0.0]
	};
	var RGB_BANDS = ['red', 'green', 'blue'];  // sensors.RGB_BANDS: the bands of the true colour, in this order
	var SCENE_CLOUDS ={'Sentinel-2': 'CLOUDY_PIXEL_PERCENTAGE', 'Landsat': 'CLOUD_COVER_LAND'};
	var QUALITY = {clouds: true, water: true, snow: true, aerosols: true, cloud_score: 0.6, scene_clouds: null};
	var FILTERS = ['clouds', 'water', 'snow', 'aerosols'];
	var MEASURES = {water: ['NDWI', 'Chl-a', 'NDCI', 'WAVI'], snow: ['NDSI', 'SCF', 'SCD', 'SMOD'], aerosols: ['ARSL']};
	var WATER_AS_AEROSOLS = ['Landsat'];  // sensors.WATER_AS_AEROSOLS: its filter of aerosols also removes open water
	var S2_SCL = {clouds: [3, 8, 9, 10], water: [6], snow: [11]};
	// sensors.PERMANENT_WATER (quality {water: 'permanent'})
	var PERMANENT_WATER = {image: 'JRC/GSW1_4/GlobalSurfaceWater', band: 'occurrence', min: 50};

	// sensors.water_permanent
	function waterPermanent(quality) {
		return String((quality || {}).water).toLowerCase() === 'permanent';
	}

	// sensors.WATER_MODES and water_mode: the three states of the water filter, 'qa' (the water flagged by the QA band
	// of each image), 'permanent' (the permanent water of the JRC Global Surface Water) or 'off', of QUALITY (true:
	// its default, 'qa', or 'permanent' with BURN, as burnQuality)
	var WATER_MODES = ['qa', 'permanent', 'off'];
	function waterMode(quality, burn) {
		var w = (quality || {}).water === undefined ? QUALITY.water : quality.water;
		if (isOff(w)) return 'off';
		if (String(w).toLowerCase() === 'permanent') return 'permanent';
		if (String(w).toLowerCase() === 'qa') return 'qa';
		return burn ? 'permanent' : 'qa';
	}
	// a filter turned off: false, or the words of off ('off', 'false', 'no', '0')
	function isOff(v) {
		return v === false || v === null || v === 0 || ['off', 'false', 'no', '0', ''].indexOf(String(v).toLowerCase()) >= 0;
	}

	// sensors.water_occurrence and OCEAN: the % of the observations of the JRC with water; COARSE (MODIS), its mean over the pixel
	// with the ocean as 100
	var OCEAN = {image: 'COPERNICUS/DEM/GLO30_2024_1', band: 'WBM', value: 1};
	function waterOccurrence(coarse) {
		var img = ee.Image(PERMANENT_WATER.image).select(PERMANENT_WATER.band).unmask(0);
		if (!coarse) return img;
		var ocean = ee.ImageCollection(OCEAN.image).select(OCEAN.band).mosaic().unmask(OCEAN.value).eq(OCEAN.value);
		return img.updateMask(ee.Image(1)).reduceResolution({reducer: ee.Reducer.mean(), bestEffort: true,
			maxPixels: 128}).where(ocean, 100);
	}
	// sensors._modis_land: LAND_WATER, LAND_WATER_LAI: [classes, the occurrence from which each one is water]; not the others
	var LAND_WATER = [[0, 1, 2, 3, 4], [10, 50, 50, 10, 10]];
	var LAND_WATER_LAI = [[0, 1, 2], [50, 50, 10]];
	function modisLand(flag, limits) {
		return waterOccurrence(true).lt(flag.remap(limits[0], limits[1], 0));
	}

	// sensors.permanent_land
	function permanentLand(coarse) {
		return waterOccurrence(coarse).lt(PERMANENT_WATER.min);
	}

	// fire.burn_quality
	function burnQuality(quality) {
		var q = {};
		Object.keys(quality || {}).forEach(function (k) { q[k] = quality[k]; });
		var water = q.water === undefined ? true : q.water;
		if (water === true || ['true', 'auto'].indexOf(String(water).toLowerCase()) >= 0) q.water = 'permanent';
		return q;
	}
	// sensors.SCF: the rules of the snow of the snow cover frequency (SCF) of Landsat and Sentinel-2
	var SCF = {ndsi: 0.35, green: 0.1, nir: 0.1, toa_green: 0.08, min_elevation: 1500, shadow_reach: 70,
		scene_clouds: 80, cloud_score: 0.6, dem: 'USGS/SRTMGL1_003'};
	var SCF_TOA = {  // sensors.SCF_TOA: TOA collection of each Landsat collection and of Sentinel-2, green and SWIR1
		'LANDSAT/LT05/C02/T1_L2': ['LANDSAT/LT05/C02/T1_TOA', ['B2', 'B5']],
		'LANDSAT/LE07/C02/T1_L2': ['LANDSAT/LE07/C02/T1_TOA', ['B2', 'B5']],
		'LANDSAT/LC08/C02/T1_L2': ['LANDSAT/LC08/C02/T1_TOA', ['B3', 'B6']],
		'LANDSAT/LC09/C02/T1_L2': ['LANDSAT/LC09/C02/T1_TOA', ['B3', 'B6']],
		'COPERNICUS/S2_SR_HARMONIZED': ['COPERNICUS/S2_HARMONIZED', ['B3', 'B11']]
	};
	// sensors.SCF_TOA_SCALE: TOA reflectance = raw value x it (the TOA of Landsat is reflectance already)
	var SCF_TOA_SCALE = {'COPERNICUS/S2_HARMONIZED': 0.0001};
	var SCF_FILTERS = ['clouds', 'water'];  // fixed: the SCF is the % of the clear observations (see fixedFilters)

	var CF_CLOUD_SCORE = 0.6;  // sensors.CF_CLOUD_SCORE

	// sensors.SNOW_NDSI: the bands of the NDSI of quality.snow_ndsi, (green, SWIR1) with their scale and offset to
	// surface reflectance: with the snow filter on, the pixels whose NDSI is that number or more are also removed
	var SNOW_NDSI = {'Sentinel-2': ['B3', 'B11', 0.0001, 0.0], 'Landsat': ['green', 'swir1', 2.75e-05, -0.2]};
	var SNOW_NDSI_DEFAULT = 0.4;  // sensors.SNOW_NDSI_DEFAULT: the threshold of the check boxes of the app and the plugin
	// sensors.VIEW_ZENITH: the band of the view zenith angle of the daily surface reflectance of MODIS and its factor to
	// degrees; quality.view_zenith keeps the pixels seen at that angle or less, VIEW_ZENITH_DEFAULT unless given
	var VIEW_ZENITH = {'MODIS/061/MOD09GA': ['SensorZenith', 0.01], 'MODIS/061/MYD09GA': ['SensorZenith', 0.01]};
	var VIEW_ZENITH_DEFAULT = 40;

	// sensors.TOPOGRAPHIC: the topographic correction SCS+C (Soenen et al. 2005) of the surface reflectance of Landsat
	// (quality.topographic): L (cos S cos Z + C) / (IC + C), with C of the regression of each band on the illumination
	// IC of each scene (see correctTopography); not for Sentinel-2, whose Level-2A (Sen2Cor) is already corrected
	var TOPOGRAPHIC = {dem: 'USGS/SRTMGL1_003', min_slope: 5, scale: 90, surroundings: 10000};
	// sensors.REFLECTANCE: the surface reflectance bands of each sensor that the correction applies to
	var REFLECTANCE = {'Landsat': ['blue', 'green', 'red', 'nir', 'swir1', 'swir2']};
	var TOPOGRAPHIC_S2 = 'its Level-2A surface reflectance (Sen2Cor) is already corrected for the relief: use Landsat';

	// sensors.HARMONIZE (quality.harmonize): Landsat 5 and 7 as Landsat 8 and 9, OLI = intercept + slope x TM or ETM+ on
	// the reflectance, with the functions that MonitorEO fitted on Collection 2 (harmonization/ of its repository):
	// {sensor: {band of rawCollection: [slope, intercept]}}
	var HARMONIZE = {
		'ETM+': {blue: [0.9663, -0.0032], green: [0.9669, 0.001], red: [0.9668, -0.0013], nir: [1.0225, 0.0048], swir1: [0.9883, 0.0018], swir2: [0.971, 0.0048]},
		TM: {blue: [0.9226, -0.0039], green: [0.9028, 0.0], red: [0.9707, -0.0052], nir: [1.0237, 0.0037], swir1: [0.9713, 0.0027], swir2: [0.9626, 0.0053]}
	};
	// sensors.HARMONIZE_OF: {collection: its sensor}
	var HARMONIZE_OF = {'LANDSAT/LT05/C02/T1_L2': 'TM', 'LANDSAT/LE07/C02/T1_L2': 'ETM+'};
	var LANDSAT_SR = [2.75e-05, -0.2];  // sensors.LANDSAT_SR: scale and offset of the surface reflectance
	// sensors.LANDSAT7: Landsat 7 after the failure of its scan line corrector too (quality.landsat7)
	// ('gap': only its images of the gap between Landsat 5 and Landsat 8, first and last days, quality.landsat7 'gap')
	var LANDSAT7 = {collection: 'LANDSAT/LE07/C02/T1_L2', slc_failure: '2003-05-31', gap: ['2011-11-18', '2013-03-17'],
		no_data: 0.22};
	var LANDSAT7_MODES = ['all', 'gap', 'fill'];
	// sensors.LANDSAT7_FILL: with quality landsat7 'fill', only its images of the steps that Landsat 5, 8 and 9 see on less
	// than this fraction of the region: filled() finds them and notes them in quality.landsat7_steps ([[first day, day after
	// the last]])
	var LANDSAT7_FILL = 0.8;
	var LANDSAT7_LAST = '2024-01-19';  // coverage.LANDSAT7_LAST: its last image
	// sensors.LANDSAT7_LST: 'fill' for the LST only until this day, as Landsat 7 passes earlier since then (LANDSAT_HOUR)
	var LANDSAT7_LST = '2019-12-31';

	// sensors.TWI: the topographic wetness index (TWI) of MERIT Hydro, ln(a / tan β): the upstream area of MERIT Hydro
	// is in km² (area_scale: m² in a km²), and tan β is at least min_tan_slope on the flats (see twiImage)
	var TWI = {area_scale: 1e6, min_tan_slope: 0.001};

	// catalog.THEMES: the themes of the menu, each with its variables (indices) and its own analyses
	function themes() {
		return CATALOG.themes || [];
	}

	// catalog.OTHER_THEMES: the themes of the menu for the data of Earth Engine outside the catalog, after those of the
	// catalog: any image or collection of images by its ID (earth_engine) and the GEE Community Catalog (community)
	function otherThemes() {
		return CATALOG.other_themes || [];
	}

	// catalog.RATE and catalog.RATE_UDUNITS: a rate per month or per day, whose sum is a total: in the catalog
	// ('[mm/month]', '[mm/day]') and in UDUNITS (the data of Earth Engine outside the catalog: 'mm month-1', 'mm day-1');
	// in UDUNITS also per period of its images, the total of N days of each one ('mm (5 day)-1' of CHIRPS PENTAD,
	// 'kg m-2 (8 day)-1' of an 8-day product, written '/N days' too) and 'd-1'. In the catalog, the ET of MODIS
	// ('[kg/m²/8 days]') and its LE ('[J/m²/day]') too: their sum counts the days of each image (imageDays)
	var RATE = /^(\[)(.+?)(?:\/(?:month|day|\d+ days)| (?:month|day)-1)(\])$/;
	var RATE_UDUNITS = /^()(.+?)(?:\/(?:month|day|d|\d+ ?days?|\(\d+ ?days?\))| (?:month|day|d|\(\d+ ?days?\))-1)()$/;

	// catalog.unit_of: the unit of the values of ENTRY aggregated with METRIC (and between the years with INTERANNUAL,
	// if they are), then over a region with STAT: the coefficient of variation of any of them is in % ('[%]', '%' in
	// UDUNITS); the sum of a rate (RATE, RATE_UDUNITS: '[mm/month]', e.g. the annual precipitation; 'mm month-1',
	// 'mm (5 day)-1') is a total ('[mm]', 'mm')
	function unitOf(entry, metric, interannual, stat) {
		var text = String(entry.unit || '');
		if (isCv(metric) || isCv(interannual) || isCv(stat)) return text.charAt(0) === '[' ? '[%]' : '%';
		var m = (text.charAt(0) === '[' ? RATE : RATE_UDUNITS).exec(text);
		return m && String(metric || '').toLowerCase() === 'sum' ? m[1] + m[2] + m[3] : entry.unit;
	}

	// sensors.is_cf: the cloud frequency
	function isCf(entry) {
		return entry.fk === 'cf';
	}

	// sensors.is_scf
	function isScf(entry) {
		return entry.fk === 'scf';
	}

	// sensors.rgb_of: [bands, scale, offset] of the true colour of the images of ENTRY (see RGB), or null if they have
	// none (fixed layers, climate, most MODIS products, the data of Earth Engine outside the catalog) or the variable
	// compares two periods (RBR and RdNBR: see burnSeverity)
	function rgbOf(entry) {
		if (!entry || entry.static || entry.two_periods || entry.custom) return null;
		return RGB[entry.sensor] || RGB[entry.col] || null;
	}

	// sensors._with_rgb: VALUE (the image 'value' of the variable of the image IMG) with the true colour of IMG, the
	// bands red, green and blue (surface reflectance), only on the pixels where VALUE has data, so that they are the
	// same pixels as those of the variable (its pixel filters, its own masks and its formula). Without the RESAMPLE of
	// Python (pixels finer than those of the data), which sensorCollection does not port either
	// With TOPO (the study area), with the topographic correction fitted in it, as the variable (see correctTopography)
	function withRgb(img, value, entry, topo) {
		var rgb = rgbOf(entry);
		var bands = ee.Image(img).select(rgb[0]).multiply(rgb[1]).add(rgb[2]);
		if (topo) bands = correctTopography(bands.updateMask(value.mask()), ee.Image(img), topo);
		return value.addBands(bands.toFloat().rename(RGB_BANDS).updateMask(value.mask()));
	}

	// sensors.no_topographic: why the topographic correction cannot be applied to the variable of ENTRY, or null
	function noTopographic(entry) {
		var name = entry.index + ' (' + entry.sensor + ')';
		if (entry.sensor === 'Sentinel-2' && !entry.custom) return name + ': ' + TOPOGRAPHIC_S2;
		if (!REFLECTANCE[entry.sensor] || entry.static || entry.custom) {
			return name + ' is not a surface reflectance of Landsat';
		}
		if (isScf(entry)) return name + ' has its own rules for the snow in the shadow of the relief';
		if (isCf(entry)) return name + ' counts clouds, not reflectances';
		var used = entry.fk === 'nd' ? entry.fb : Object.keys(entry.fb || {}).map(function (k) { return entry.fb[k]; });
		var ok = used.length > 0 && used.every(function (b) { return REFLECTANCE[entry.sensor].indexOf(b) >= 0; });
		return ok ? null : name + ' is not computed from surface reflectances';
	}

	// sensors.snow_ndsi: the NDSI threshold of QUALITY (a number greater than 0 and at most 1), or null
	function snowNdsi(quality) {
		var v = quality ? quality.snow_ndsi : null;
		if (v === null || v === undefined || v === false ||
			(typeof v === 'string' && ['', 'none', 'null', 'false', 'off'].indexOf(v.trim().toLowerCase()) >= 0)) return null;
		var x = Number(v);
		if (typeof v === 'boolean' || isNaN(x) || !(x > 0 && x <= 1)) {
			throw new Error('quality snow_ndsi: the NDSI threshold is greater than 0 and at most 1 (e.g. 0.4), not ' + v);
		}
		return x;
	}

	// sensors.snow_ndsi_of: the threshold that applies to ENTRY (snow filter on, Sentinel-2 or Landsat, not a variable
	// that measures water, whose open water has a high NDSI too), or null
	function snowNdsiOf(entry, quality) {
		var ndsi = snowNdsi(quality);
		if (ndsi === null || !SNOW_NDSI[entry.sensor] || (MEASURES.water || []).indexOf(entry.index) >= 0) return null;
		return filters(entry, quality).snow ? ndsi : null;
	}

	// sensors.view_zenith: the largest view zenith angle of QUALITY (degrees, more than 0 and at most 90), 'off' (false)
	// or null (not given)
	function viewZenith(quality) {
		if (!quality || !('view_zenith' in quality) || quality.view_zenith === null ||
			quality.view_zenith === undefined) return null;
		var v = quality.view_zenith;
		if (v === false || (typeof v === 'string' &&
			['', 'none', 'null', 'false', 'off', 'no'].indexOf(v.trim().toLowerCase()) >= 0)) return 'off';
		// a number, or its text as Python's float reads it (not [40] nor '0x1E', which Number takes)
		var x = typeof v === 'number' ? v :
			typeof v === 'string' && /^\s*[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?\s*$/.test(v) ? Number(v) : NaN;
		if (isNaN(x) || !(x > 0 && x <= 90)) {
			throw new Error('quality view_zenith: the largest view zenith angle is greater than 0 and at most 90 degrees ' +
				'(e.g. ' + VIEW_ZENITH_DEFAULT + '), or false, not ' + v);
		}
		return x;
	}

	// sensors.no_view_zenith: why the filter of the view zenith angle cannot be applied to ENTRY, or null
	function noViewZenith(entry) {
		if (!entry || entry.custom || !VIEW_ZENITH[entry.col]) {
			return (entry ? entry.index + ' (' + entry.sensor + (entry.col ? ', ' + entry.col : '') + ')' : 'the data') +
				' is not of the daily surface reflectance of MODIS of the catalog (MOD09GA, MYD09GA)';
		}
		return null;
	}

	// sensors.view_zenith_of: the largest view zenith angle of the pixels of ENTRY with QUALITY, or null (no limit)
	function viewZenithOf(entry, quality) {
		if (noViewZenith(entry)) return null;
		var v = viewZenith(quality);
		if (v === 'off') return null;
		return v === null ? VIEW_ZENITH_DEFAULT : v;
	}

	// sensors.check_view_zenith
	function checkViewZenith(entry, quality) {
		var v = viewZenith(quality);
		if (v !== null && v !== 'off' && noViewZenith(entry)) {
			throw new Error('quality view_zenith (the largest view zenith angle) is for the daily surface reflectance of ' +
				'MODIS: ' +
				noViewZenith(entry));
		}
	}

	// sensors.check_snow_ndsi
	function checkSnowNdsi(entry, quality) {
		if (snowNdsi(quality) !== null && !SNOW_NDSI[entry.sensor]) {
			throw new Error('quality snow_ndsi (snow by its NDSI) is for Sentinel-2 and Landsat, not for ' + entry.index +
				' of ' + entry.sensor);
		}
	}

	// sensors.check_topographic
	function checkTopographic(entry, quality) {
		if (!(quality && quality.topographic)) return;
		var why = noTopographic(entry);
		if (why) {
			throw new Error('the topographic correction (quality topographic) is for the surface reflectance of ' +
				'Landsat: ' + why + '. Leave it off');
		}
	}

	// sensors._yes: whether QUALITY asks for the option KEY: true, or a text such as 'true', 'yes', 'on' or '1'
	function yes(quality, key) {
		var v = quality && typeof quality === 'object' ? quality[key] : null;
		if (typeof v === 'string') return ['true', 'yes', 'on', '1'].indexOf(v.trim().toLowerCase()) >= 0;
		return Boolean(v);
	}

	// sensors.harmonize: whether QUALITY asks for the harmonization of Landsat 5 and 7 with Landsat 8 and 9 (HARMONIZE)
	function harmonize(quality) {
		return yes(quality, 'harmonize');
	}

	// sensors.landsat7_mode: 'all', 'gap', 'fill' or null, the images of Landsat 7 after the failure of its scan line corrector
	// that QUALITY asks for; an error for another text
	function landsat7Mode(quality) {
		var v = quality && typeof quality === 'object' ? quality.landsat7 : null;
		if (typeof v === 'string') {
			var t = v.trim().toLowerCase();
			if (LANDSAT7_MODES.indexOf(t) >= 0) return t;
			if (['true', 'yes', 'on', '1'].indexOf(t) >= 0) return 'all';
			if (['false', 'no', 'off', '0', '', 'none', 'null'].indexOf(t) >= 0) return null;
			throw new Error('quality landsat7: true (Landsat 7 after 2003-05-31, with the stripes of the failure of its ' +
				'scan line corrector), "gap" (only from ' + LANDSAT7.gap[0] + ' to ' + LANDSAT7.gap[1] + ', between ' +
				'Landsat 5 and Landsat 8), "fill" (only in the steps that Landsat 5, 8 and 9 see on less than ' +
				Math.round(100 * LANDSAT7_FILL) + "% of the region) or false, not '" + v + "'");
		}
		return v ? 'all' : null;
	}

	// sensors.landsat7: whether QUALITY asks for images of Landsat 7 after the failure of its scan line corrector
	function landsat7(quality) {
		return landsat7Mode(quality) !== null;
	}

	// sensors.NO_HARMONIZE_MEASURES: the variables of Landsat that measure water or snow are not harmonized
	var NO_HARMONIZE_MEASURES = {
		water: 'the functions of the harmonization were fitted on land without water (its pixels were left out of their ' +
			'sample), and on the dark reflectance of open water a small error of a function is a large change of the ' +
			'index (an NDWI of open water of 0.33 would become 0.25 or less)',
		snow: 'the functions of the harmonization were fitted on land without snow (its pixels were left out of their ' +
			'sample), and on the bright reflectance of snow a small error moves the NDSI across its threshold of snow ' +
			'(about 0.4)'
	};

	// sensors.no_harmonize: why ENTRY cannot have the harmonization of Landsat 5 and 7, or null (first the measures:
	// the SCF, SCD and SMOD are snow by its NDSI too)
	function noHarmonize(entry) {
		if (entry.sensor !== 'Landsat') return entry.index + ' (' + entry.sensor + ') is not a variable of Landsat';
		for (var m in NO_HARMONIZE_MEASURES) {
			if ((MEASURES[m] || []).indexOf(entry.index) >= 0) {
				return entry.index + ' (' + entry.sensor + ') measures ' + m + ': ' + NO_HARMONIZE_MEASURES[m];
			}
		}
		return noTopographic(entry);
	}

	// sensors.check_harmonize
	function checkHarmonize(entry, quality) {
		if (!harmonize(quality)) return;
		var why = noHarmonize(entry);
		if (why) {
			throw new Error('the harmonization of Landsat 5 and 7 with Landsat 8 and 9 (quality harmonize) is for the ' +
				'surface reflectance of Landsat: ' + why + '. Leave it off');
		}
	}

	// sensors.check_landsat7
	function checkLandsat7(entry, quality) {
		if (landsat7(quality) && entry.sensor !== 'Landsat') {
			throw new Error('quality landsat7 (Landsat 7 after the failure of its scan line corrector) is for the ' +
				'variables of Landsat, not for ' + entry.index + ' of ' + entry.sensor);
		}
	}

	// sensors.landsat_parts: LANDSAT as read with QUALITY, [[collection, bands, first date or null, date after the
	// last or null]] (with landsat7, Landsat 7 without its last date; with landsat7 'gap', also its part of the gap; with
	// 'fill', a part for each of its steps, none if they are not known yet)
	function landsatParts(quality) {
		var mode = landsat7Mode(quality), out = [];
		LANDSAT.forEach(function (l) {
			var seven = l[0] === LANDSAT7.collection;
			out.push([l[0], l[1], null, seven && mode === 'all' ? null : l[2]]);
			if (seven && mode === 'gap') out.push([l[0], l[1], LANDSAT7.gap[0], iso(addDays(date(LANDSAT7.gap[1]), 1))]);
			if (seven && mode === 'fill') {
				filledSpans(quality.landsat7_steps, l[2]).forEach(function (x) { out.push([l[0], l[1], x[0], x[1]]); });
			}
		});
		return out;
	}

	// sensors.filled_spans: STEPS ([[first day, day after the last]]) from SINCE on, in order and with those that touch joined
	function filledSpans(steps, since) {
		var out = [];
		(steps || []).filter(function (x) { return x[1] > since; }).map(function (x) {
			return [x[0] > since ? x[0] : since, x[1]];
		}).sort(function (a, b) { return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0; })
			.forEach(function (x) {
				var last = out[out.length - 1];
				if (last && x[0] <= last[1]) last[1] = x[1] > last[1] ? x[1] : last[1];
				else out.push(x);
			});
		return out;
	}

	// sensors._harmonized: the Landsat 5 or 7 collection COL of SENSOR ('TM' or 'ETM+', HARMONIZE_OF) harmonized
	// (HARMONIZE), still as raw values of LANDSAT_SR: raw' = raw x slope + (intercept + (slope - 1) offset) / scale
	function harmonized(col, sensor) {
		var scale = LANDSAT_SR[0], offset = LANDSAT_SR[1];
		var table = HARMONIZE[sensor];
		var bands = Object.keys(table);
		var slope = ee.Image.constant(bands.map(function (b) { return table[b][0]; }));
		var add = ee.Image.constant(bands.map(function (b) {
			return (table[b][1] + (table[b][0] - 1) * offset) / scale;
		}));
		return col.map(function (i) {
			i = ee.Image(i);
			return i.addBands(i.select(bands).multiply(slope).add(add).toFloat().rename(bands), null, true);
		});
	}

	// sensors._sun: [zenith, azimuth] of the sun of the Landsat scene IMG, in degrees
	function sun(img) {
		return [ee.Number(90).subtract(ee.Number(img.get('SUN_ELEVATION'))), ee.Number(img.get('SUN_AZIMUTH'))];
	}

	// sensors.correct_topography: the reflectance bands DATA of the Landsat scene IMG with the correction SCS+C, fitted
	// in REGION (the study area) and its surroundings
	function correctTopography(data, img, region) {
		var bands = data.bandNames();
		var deg = Math.PI / 180;
		var angles = sun(img);
		var zenith = angles[0].multiply(deg), azimuth = angles[1].multiply(deg);
		var dem = ee.Image(TOPOGRAPHIC.dem);
		var slopeDeg = ee.Terrain.slope(dem);
		var slope = slopeDeg.multiply(deg);
		var aspect = ee.Terrain.aspect(dem).multiply(deg);
		var flat = slope.cos().multiply(zenith.cos());  // cos S cos Z
		var ic = flat.add(slope.sin().multiply(zenith.sin()).multiply(aspect.multiply(-1).add(azimuth).cos()))
			.rename('ic');
		var valid = data.mask().reduce(ee.Reducer.min());
		var use = slopeDeg.gte(TOPOGRAPHIC.min_slope).and(ic.gte(0)).and(valid);
		var n = bands.size();
		var times = bands.map(function (b) { return ee.String(b).cat('_ic'); });
		var stack = ee.Image.cat([ic, ic.multiply(ic).rename('ic2'), data, data.multiply(ic).rename(times)])
			.updateMask(use);
		var area = ee.FeatureCollection(region).geometry().bounds(1000).buffer(TOPOGRAPHIC.surroundings, 1000);
		var means = stack.reduceRegion({reducer: ee.Reducer.mean(), geometry: area, scale: TOPOGRAPHIC.scale,
			maxPixels: 1e9, bestEffort: true, tileScale: 4});
		var mic = ee.Number(means.get('ic'));
		var variance = ee.Number(means.get('ic2')).subtract(mic.multiply(mic));
		var coefficients = bands.map(function (b) {  // C of each band, and 1 where its regression has a positive slope
			var mb = ee.Number(means.get(b));
			var cov = ee.Number(means.get(ee.String(b).cat('_ic'))).subtract(mic.multiply(mb));
			var m = ee.Number(ee.Algorithms.If(variance.gt(1e-12), cov.divide(variance), 0));
			var ok = m.gt(0);
			return ee.List([ee.Number(ee.Algorithms.If(ok, mb.subtract(m.multiply(mic)).divide(m), 0)), ok]);
		});
		var none = ee.List.repeat(ee.List([0, 0]), n);
		var coef = ee.List(ee.Algorithms.If(ee.Algorithms.IsEqual(means.get('ic'), null), none, coefficients));
		var c = ee.Image.constant(coef.map(function (x) { return ee.List(x).get(0); })).rename(bands);
		var ok = ee.Image.constant(coef.map(function (x) { return ee.List(x).get(1); })).rename(bands);
		var corrected = data.multiply(c.add(flat)).divide(c.add(ic));
		return data.where(use.and(ok).and(c.add(ic).gt(0)).unmask(0), corrected);
	}

	// sensors._no_rgb
	function noRgb(entry) {
		return new Error(entry.index + ' (' + entry.sensor + ') has no true colour: only the variables of Sentinel-2 and ' +
			'Landsat and the cloud frequency of MODIS (MOD09GA, MYD09GA) have images with red, green and blue bands');
	}

	// sensors.fixed_filters: pixel filters always on for ENTRY, whatever the quality, or null if they can be chosen;
	// none for the fixed layers without dates (elevation, slope, topographic wetness index, WorldClim), for the cloud
	// frequency and for the data of Earth Engine outside the catalog (they keep their own mask: see variable.py)
	function fixedFilters(entry) {
		if (entry.static || entry.custom || isCf(entry)) return [];
		return isScf(entry) ? FILTERS.filter(function (f) { return SCF_FILTERS.indexOf(f) >= 0; }) : null;
	}

	function bits(band, first, last) {
		last = last === undefined ? first : last;
		return band.rightShift(first).bitwiseAnd(Math.pow(2, last - first + 1) - 1);
	}

	function modisCloudState(qa) {
		var state = bits(qa, 3, 4);  // 0 clear, 1 cloudy, 2 mixed, 3 not set (assumed clear)
		return state.eq(0).or(state.eq(3));
	}

	// sensors._modis_09_clouds: MOD09GA, MYD09GA state_1km: bits 0-1 clear (0) or assumed clear (3), no cloud shadow
	// (bit 2) and no cloud of the internal algorithm (bit 10)
	function modis09Clouds(qa) {
		var state = bits(qa, 0, 1);
		return state.eq(0).or(state.eq(3)).and(bits(qa, 2).eq(0)).and(bits(qa, 10).eq(0));
	}

	function viClouds(i) {
		var qa = i.select('DetailedQA');
		return i.select('SummaryQA').neq(3).and(bits(qa, 8).eq(0)).and(bits(qa, 10).eq(0)).and(bits(qa, 15).eq(0));
	}

	var VI = {
		clouds: viClouds,
		water: function (i) { return modisLand(bits(i.select('DetailedQA'), 11, 13), LAND_WATER); },
		snow: function (i) { return i.select('SummaryQA').neq(2).and(bits(i.select('DetailedQA'), 14).eq(0)); },
		aerosols: function (i) { return bits(i.select('DetailedQA'), 6, 7).neq(3); }
	};
	// sensors._modis_snow_of_day: snow filter of the LST of MODIS (no snow flag of its own) from the daily snow
	// product of the same satellite SNOW_COL: keeps the pixels with NDSI_Snow_Cover under 35 that day (that of the SCF
	// of MODIS), with no snow image that day, or with one of its flags (200-255)
	// (any snow in the pixel of 1 km of the band QA of the LST, not only in the snow pixel of 500 m of its centre)
	function modisSnowOfDay(snowCol, qa) {
		return function (i) {
			var day = ee.Date(i.get('system:time_start'));
			var none = ee.Image.constant(0).rename('NDSI_Snow_Cover').toUint8();
			var v = ee.ImageCollection(snowCol).filterDate(day, day.advance(1, 'day')).select('NDSI_Snow_Cover')
				.merge(ee.ImageCollection([none])).max()
				.setDefaultProjection(ee.Projection('SR-ORG:6974').atScale(463.312716527917));  // the grid of MOD10A1
			var snow = v.gte(35).and(v.lte(100)).unmask(0)
				.reduceResolution({reducer: ee.Reducer.max(), maxPixels: 64}).reproject(i.select(qa).projection());
			return snow.not();
		};
	}
	// sensors._modis_lst_quality: the good quality (bits 0-1 = 0), or other quality (1) with an error up to 1 K (bits 6-7 = 0)
	function lstOf(qc, snowCol) {
		return {clouds: function (i) {
			var q = i.select(qc);
			return bits(q, 0, 1).eq(0).or(bits(q, 0, 1).eq(1).and(bits(q, 6, 7).eq(0)));
		}, snow: modisSnowOfDay(snowCol, qc)};
	}
	var LST = lstOf('QC_Day', 'MODIS/061/MOD10A1');
	var LST_AQUA = lstOf('QC_Day', 'MODIS/061/MYD10A1');
	// the night LST of the same images (the entry names this product, its field product), its own QC_Night
	var LST_NIGHT = lstOf('QC_Night', 'MODIS/061/MOD10A1');
	var LST_NIGHT_AQUA = lstOf('QC_Night', 'MODIS/061/MYD10A1');
	// ECOSTRESS LST of 70 m: its bands cloud (1 cloud) and water (1 water); LST out of 150-400 K has no value
	var ECOSTRESS = {valid: ['LST', 400, 150],
		clouds: function (i) { return i.select('cloud').eq(0); },
		water: function (i) { return i.select('water').eq(0); }};
	var SNOW = {
		valid: ['NDSI_Snow_Cover', 100],
		clouds: function (i) { return i.select('NDSI_Snow_Cover_Class').unmask(0).neq(250); },
		water: function (i) { return i.select('NDSI_Snow_Cover_Class').unmask(0).remap([237, 239], [0, 0], 1); }
	};
	// sensors._surface_reflectance: the pixel filters of the surface reflectance of MODIS from its state flags BAND
	// (state_1km of the daily MOD09GA and MYD09GA, the RdNBR of MODIS; StateQA of the 8-day MOD09A1 and MYD09A1, the NDWI
	// and the LSWI of MODIS): bits 0-1 cloud state (0 clear, 3 assumed clear), 2 cloud shadow, 3-5 land/water,
	// 6-7 aerosols (3 high), 10 internal cloud flag, 15 internal snow mask
	function surfaceReflectance(band) {
		return {
			clouds: function (i) { return modis09Clouds(i.select(band)); },
			water: function (i) { return modisLand(bits(i.select(band), 3, 5), LAND_WATER); },
			snow: function (i) { return bits(i.select(band), 15).eq(0); },
			aerosols: function (i) { return bits(i.select(band), 6, 7).neq(3); }
		};
	}
	var SURFACE = surfaceReflectance('state_1km');
	var SURFACE_8DAY = surfaceReflectance('StateQA');
	// the yearly GPP and NPP of MODIS: their fill values above the valid range of each band (no pixel filters)
	var PRIMARY_PRODUCTION = {valid: [['Gpp', 65500], ['Npp', 32700]]};
	// the monthly burned area (the burn date): BurnDate 1-366; 0 (unburned) and the negative flags have no data
	var BURNED_AREA = {valid: ['BurnDate', 366, 1]};
	// sensors.GAP_FILLED: collections with a gap-filled version, made once a year: its images up to its last one in the
	// catalog (CATALOG.collections, as the references), and those of the collection after it (MOD16A2.061 begins in
	// 2021, MOD16A2GF.061 covers 2000 to the end of last year). They have no filter of clouds: the values under them are
	// filled already, and without them the totals were too low (see sensors.GAP_FILLED)
	var GAP_FILLED = {'MODIS/061/MOD16A2': 'MODIS/061/MOD16A2GF'};
	// sensors.image_days: [the days of each image, whether its value is their total] of a variable whose images each cover
	// several days and whose sum is a total of days: [8, true] the ET of MODIS (kg/m²/8 days), [8, false] its LE
	// (J/m²/day, a mean rate); null for the others
	var SHARED_UNIT = /\/(?:(\d+) days|day)\]$/;
	function imageDays(e) {
		var unit = SHARED_UNIT.exec(String((e || {}).unit || ''));
		if (!unit || e.static || !/^\d+\s*-?\s*days?$/.test(String(e.tr || '').trim().toLowerCase())) return null;
		var n = stepDays(e);
		return n > 1 ? [n, Boolean(unit[1])] : null;
	}
	var PRODUCTS = {
		'MODIS/061/MOD13Q1': VI,
		'MODIS/061/MYD13Q1': VI,
		'MODIS/061/MOD11A1': LST,
		'MODIS/061/MYD11A1': LST_AQUA,
		'MODIS/061/MOD11A1#night': LST_NIGHT,
		'MODIS/061/MYD11A1#night': LST_NIGHT_AQUA,
		'NASA/ECOSTRESS/L2T_LSTE/V2': ECOSTRESS,
		'MODIS/061/MOD16A2': {valid: ['ET', 32700]},  // no filter of clouds: see GAP_FILLED
		'MODIS/061/MCD15A3H': {
			valid: ['Lai', 100],
			clouds: function (i) {
				return modisCloudState(i.select('FparLai_QC')).and(bits(i.select('FparExtra_QC'), 4, 6).eq(0));
			},
			water: function (i) { return modisLand(bits(i.select('FparExtra_QC'), 0, 1), LAND_WATER_LAI); },
			snow: function (i) { return bits(i.select('FparExtra_QC'), 2).eq(0); },
			aerosols: function (i) { return bits(i.select('FparExtra_QC'), 3).eq(0); }
		},
		'MODIS/061/MOD10A1': SNOW,
		'MODIS/061/MYD10A1': SNOW,
		'MODIS/061/MCD19A2_GRANULES': {
			clouds: function (i) { return bits(i.select('AOD_QA'), 0, 2).eq(1); },
			water: function (i) { return bits(i.select('AOD_QA'), 3, 4).neq(1); },
			snow: function (i) { return bits(i.select('AOD_QA'), 3, 4).lt(2); }
		},
		// 0 = full BRDF inversion, 1 = magnitude inversion (over snow, cloudy winters): both are retrievals
		'MODIS/061/MCD43A3': {clouds: function (i) {
			return i.select('BRDF_Albedo_Band_Mandatory_Quality_shortwave').lte(1);
		}},
		'MODIS/061/MOD09GA': SURFACE,
		'MODIS/061/MYD09GA': SURFACE,
		'MODIS/061/MOD09A1': SURFACE_8DAY,
		'MODIS/061/MYD09A1': SURFACE_8DAY,
		'MODIS/061/MOD17A3HGF': PRIMARY_PRODUCTION,
		'MODIS/061/MYD17A3HGF': PRIMARY_PRODUCTION,
		'MODIS/061/MCD64A1': BURNED_AREA,
		'ESA/CCI/FireCCI/5_1': BURNED_AREA
	};

	// sensors.valid_ranges: [[band, max raw value, min raw value or null]] of the valid of PRODUCT
	function validRanges(product) {
		var valid = product.valid;
		if (!valid) return [];
		return (typeof valid[0] === 'string' ? [valid] : valid).map(function (v) {
			return [v[0], v[1], v.length > 2 ? v[2] : null];
		});
	}

	// QUALITY with the options not given: those of QUALITY, but the filter of water off for ENTRY, if given, when it
	// measures water (sensors.defaults)
	function withQuality(quality, entry) {
		var q = {};
		for (var k in QUALITY) q[k] = QUALITY[k];
		if (entry && measures('water', entry)) q.water = false;
		for (k in quality || {}) q[k] = quality[k];
		return q;
	}

	// sensors.filters: {filter: true/false} of the pixel filters that apply to ENTRY with QUALITY
	function filters(entry, quality) {
		var out = {};
		var fixed = fixedFilters(entry);
		if (fixed) {
			FILTERS.forEach(function (f) { out[f] = fixed.indexOf(f) >= 0; });
			return out;
		}
		quality = withQuality(quality, entry);
		var available;
		if (entry.sensor === 'Sentinel-2') available = ['clouds', 'water', 'snow'];
		else if (entry.sensor === 'Landsat') available = FILTERS;
		else available = FILTERS.filter(function (f) { return (PRODUCTS[productOf(entry)] || {})[f]; });
		FILTERS.forEach(function (f) {
			var on = quality[f];
			if (String(on).toLowerCase() === 'auto') on = !measures(f, entry);
			out[f] = !isOff(on) && available.indexOf(f) >= 0;
		});
		return out;
	}

	// sensors.measures: whether the pixel filter NAME removes what the variable of ENTRY measures
	function measures(name, entry) {
		return (MEASURES[name] || []).indexOf(entry.index) >= 0 || (name === 'aerosols' &&
			MEASURES.water.indexOf(entry.index) >= 0 && WATER_AS_AEROSOLS.indexOf(entry.sensor) >= 0);
	}

	// sensors.conflicts: filters on for ENTRY that remove what its variable measures (e.g. snow for NDSI)
	function conflicts(entry, quality) {
		var on = filters(entry, quality);
		return FILTERS.filter(function (f) { return on[f] && measures(f, entry); });
	}

	// sensors.quality_mask
	function qualityMask(img, entry, quality) {
		var on = filters(entry, quality);
		var permanent = !fixedFilters(entry) && on.water && waterPermanent(quality);
		var masks = [];
		var ndsi = snowNdsiOf(entry, quality);
		if (ndsi !== null) {  // also the snow that the QA band misses
			var s = SNOW_NDSI[entry.sensor];
			masks.push(img.select([s[0], s[1]]).multiply(s[2]).add(s[3]).normalizedDifference([s[0], s[1]]).lt(ndsi));
		}
		var zenith = viewZenithOf(entry, quality);
		if (zenith !== null) {  // the pixels seen far from the nadir (the daily surface reflectance of MODIS)
			var z = VIEW_ZENITH[entry.col];
			masks.push(img.select(z[0]).multiply(z[1]).lte(zenith));
		}
		if (entry.sensor === 'Sentinel-2') {
			var scl = img.select('SCL');
			['clouds', 'water', 'snow'].forEach(function (f) {
				if (!on[f] || (f === 'water' && permanent)) return;
				if (f === 'clouds' && quality.cloud_score !== null && quality.cloud_score !== undefined) {
					masks.push(img.select('cs_cdf').gte(quality.cloud_score));
				} else {
					var classes = S2_SCL[f];
					masks.push(scl.remap(classes, classes.map(function () { return 0; }), 1));
				}
			});
		} else if (entry.sensor === 'Landsat') {
			var qa = img.select('QA_PIXEL');
			if (readsSaturated(entry)) masks.push(img.select('saturated').eq(0));
			if (on.clouds) masks.push(bits(qa, 1, 4).eq(0));  // dilated cloud, cirrus, cloud, cloud shadow
			if (on.snow) masks.push(bits(qa, 5).eq(0));
			if (on.water && !permanent) masks.push(bits(qa, 7).eq(0));
			if (on.aerosols) masks.push(bits(img.select('SR_QA_AEROSOL'), 6, 7).neq(3));  // level 3 = high
		} else {
			var product = PRODUCTS[productOf(entry)] || {};
			validRanges(product).forEach(function (v) {
				masks.push(img.select(v[0]).lte(v[1]));
				if (v[2] !== null) masks.push(img.select(v[0]).gte(v[2]));
			});
			FILTERS.forEach(function (f) {
				if (on[f] && !(f === 'water' && permanent)) masks.push(product[f](img));
			});
		}
		if (permanent) masks.push(permanentLand(entry.m >= 100));
		if (!masks.length) return null;
		var mask = masks[0];
		for (var i = 1; i < masks.length; i++) mask = mask.and(masks[i]);
		return mask;
	}

	// sensors._with_toa: images of COL with the bands toa_green and toa_swir1 (TOA reflectance) of the same scene in the
	// TOA collection
	function withToa(col, colId, region, start, end) {
		var toaId = SCF_TOA[colId][0], bands = SCF_TOA[colId][1], scale = SCF_TOA_SCALE[toaId];
		var toa = ee.ImageCollection(toaId).filterBounds(region).filterDate(start, end);
		var same = ee.Filter.equals({leftField: 'system:index', rightField: 'system:index'});
		return ee.ImageCollection(ee.Join.saveFirst('toa').apply(col, toa, same)).map(function (i) {
			i = ee.Image(i);
			var bandsToa = ee.Image(i.get('toa')).select(bands, ['toa_green', 'toa_swir1']);
			return i.addBands(scale ? bandsToa.multiply(scale) : bandsToa);
		});
	}

	// sensors.raw_collection
	// sensors.product_of: the key of PRODUCTS of ENTRY, its field product or its collection
	function productOf(entry) {
		return entry.product || entry.col;
	}

	// sensors.solar_hours: the images of COL between the local solar hours HOURS (across midnight when first > last)
	function solarHours(col, hours) {
		var first = Number(hours[0]), last = Number(hours[1]);
		col = col.map(function (img) {
			var lon = ee.Number(img.geometry().centroid(1000).coordinates().get(0));
			var h = ee.Number(ee.Date(img.get('system:time_start')).getFraction('day')).multiply(24).add(lon.divide(15));
			return img.set('solar_hour', h.add(48).mod(24));
		});
		if (first > last) {
			return col.filter(ee.Filter.or(ee.Filter.gte('solar_hour', first), ee.Filter.lt('solar_hour', last)));
		}
		return col.filter(ee.Filter.and(ee.Filter.gte('solar_hour', first), ee.Filter.lt('solar_hour', last)));
	}

	// sensors.DUPLICATED: the months of the aerosols of MODIS with granules (a tile of a day) of two productions in Earth
	// Engine, first and last; sensors.POLAR_TILES: the tiles of the poles, whose footprint is the whole globe
	var AEROSOLS_COL = 'MODIS/061/MCD19A2_GRANULES', ALBEDO_COL = 'MODIS/061/MCD43A3';
	var DUPLICATED = [['2003-04', '2003-12'], ['2004-02', '2004-02'], ['2008-01', '2008-04'], ['2022-01', '2022-06'],
		['2023-08', '2023-08']];
	var POLAR_TILES = [['v00_', 80, 90], ['v17_', -90, -80]];

	function nextMonth(month) {  // sensors._next_month
		var y = Number(month.slice(0, 4)), m = Number(month.slice(5, 7));
		var next = m % 12 + 1;
		return (y + Math.floor(m / 12)) + '-' + (next < 10 ? '0' : '') + next + '-01';
	}

	// sensors.duplicated_spans: the parts of the period from START to END (excluded): [[first day, day after the last,
	// whether it is of the months of DUPLICATED]]
	function duplicatedSpans(start, end) {
		var out = [], day = start;
		DUPLICATED.forEach(function (d) {
			var a = d[0] + '-01' > start ? d[0] + '-01' : start, last = nextMonth(d[1]), b = last < end ? last : end;
			if (a >= b) return;
			if (day < a) out.push([day, a, false]);
			out.push([a, b, true]);
			day = b;
		});
		if (day < end) out.push([day, end, false]);
		return out;
	}

	// sensors._newest_production: without the images of a granule (day and tile) that has a newer production
	function newestProduction(col) {
		col = col.map(function (img) {
			var parts = ee.String(img.get('system:index')).split('_');
			return img.set({granule: parts.slice(1, 3).join('_'), production: ee.Number.parse(parts.get(4))});
		});
		var newer = ee.Filter.and(ee.Filter.equals({leftField: 'granule', rightField: 'granule'}),
			ee.Filter.lessThan({leftField: 'production', rightField: 'production'}));
		return ee.ImageCollection(ee.Join.inverted().apply(col, col, newer));
	}

	// sensors.aerosols_collection
	function aerosolsCollection(region, start, end) {
		var col = ee.ImageCollection(AEROSOLS_COL).filterBounds(region);
		POLAR_TILES.forEach(function (t) {
			var reached = region.intersects(ee.Geometry.BBox(-180, t[1], 180, t[2]), 1000);
			// a text that no index has when the region reaches them: nothing is left out
			col = col.filter(ee.Filter.stringContains('system:index', ee.Algorithms.If(reached, 'none', t[0])).not());
		});
		var out = null;
		duplicatedSpans(start, end).forEach(function (s) {
			var part = col.filterDate(s[0], s[1]);
			if (s[2]) part = newestProduction(part);
			out = out === null ? part : out.merge(part);
		});
		return out === null ? col.filterDate(start, end) : out;
	}

	// sensors.saturated: IMG (of a Landsat collection, with its own band names; ALIASES, {band: name}) with the band
	// saturated, 1 in the pixels with a band of the formula of ENTRY saturated or with a surface reflectance above 1
	function saturated(img, aliases, entry) {
		var bit = aliases === LANDSAT_57 ? RADSAT_57 : RADSAT_89, band = {};
		Object.keys(aliases).forEach(function (b) { band[aliases[b]] = b; });
		var used = (entry.fk === 'nd' ? entry.fb : Object.keys(entry.fb).map(function (k) { return entry.fb[k]; }))
			.filter(function (b, i, a) { return a.indexOf(b) === i; }).sort();
		var out = img.select('QA_RADSAT').bitwiseAnd(used.reduce(function (a, n) {
			return a + (bit[n] === undefined ? 0 : Math.pow(2, bit[n]));
		}, 0)).neq(0);
		used.forEach(function (n) {
			if (n !== 'st') out = out.or(img.select(band[n]).gt(MAX_SR));
		});
		return img.addBands(out.toUint8().rename('saturated'));
	}

	// sensors.reads_saturated: not the snow, the albedo nor the cloud frequency
	function readsSaturated(entry) {
		return entry.sensor === 'Landsat' && !isCf(entry) && KEEP_SATURATED.indexOf(entry.index) < 0;
	}

	function rawCollection(entry, region, start, end, quality) {
		if (entry.col === AEROSOLS_COL) return aerosolsCollection(region, start, end);
		var prop = SCENE_CLOUDS[entry.sensor];
		var scene = quality.scene_clouds;
		function sceneFilter(col) {
			return prop && scene !== null && scene !== undefined ? col.filter(ee.Filter.lte(prop, scene)) : col;
		}
		if (entry.sensor === 'Landsat') {
			var scf = isScf(entry);
			var harm = harmonize(quality) && !noHarmonize(entry);
			var cols = [], parts = landsatParts(quality), spans = [];
			if (landsat7Mode(quality) === 'fill') {  // its steps, maybe many: one collection with a filter of dates
				var fill = parts.filter(function (l) { return l[0] === LANDSAT7.collection && l[2]; });
				parts = parts.filter(function (l) { return fill.indexOf(l) < 0; });
				spans = fill.map(function (l) {
					return [l[2] > start ? l[2] : start, l[3] < end ? l[3] : end];
				}).filter(function (x) { return x[0] < x[1]; });
				if (spans.length) parts.push([fill[0][0], fill[0][1], spans[0][0], spans[spans.length - 1][1]]);
			}
			parts.forEach(function (l, i) {
				var endL = l[3] && l[3] < end ? l[3] : end;
				var startL = l[2] && l[2] > start ? l[2] : start;
				if (endL <= startL) return;
				var c = sceneFilter(ee.ImageCollection(l[0]).filterBounds(region).filterDate(startL, endL));
				if (FAULTY[l[0]]) {
					c = c.filter(ee.Filter.eq(FAULTY_FLAG[0], FAULTY_FLAG[1]).not());
					(KEEP_SATURATED.indexOf(entry.index) < 0 ? FAULTY : FAULTY_SNOW)[l[0]].forEach(function (x) {
						if (startL < x[1] && endL > x[0]) c = c.filter(ee.Filter.date(x[0], x[1]).not());
					});
				}
				if (spans.length > 1 && i === parts.length - 1) {
					c = c.filter(ee.Filter.or.apply(null, spans.map(function (x) { return ee.Filter.date(x[0], x[1]); })));
				}
				if (scf) c = c.filter(ee.Filter.lt('CLOUD_COVER', SCF.scene_clouds));
				var own = readsSaturated(entry) ? ['saturated'] : [];
				if (own.length) c = c.map(function (i) { return saturated(ee.Image(i), l[1], entry); });
				c = c.select(Object.keys(l[1]).concat(own), Object.keys(l[1]).map(function (k) { return l[1][k]; }).concat(own));
				if (harm && HARMONIZE_OF[l[0]]) c = harmonized(c, HARMONIZE_OF[l[0]]);  // Landsat 5 and 7 as 8 and 9
				if (!l[1].SR_QA_AEROSOL) {  // Landsat 5 and 7 have no aerosol QA: nothing is removed
					c = c.map(function (i) {
						return i.addBands(ee.Image.constant(0).toUint8().rename('SR_QA_AEROSOL'));
					});
				}
				if (scf) c = withToa(c, l[0], region, startL, endL);
				cols.push(c);
			});
			var col = cols[0];
			for (var i = 1; i < cols.length; i++) col = col.merge(cols[i]);
			return col;
		}
		var out = sceneFilter(ee.ImageCollection(entry.col).filterBounds(region).filterDate(start, end));
		if (entry.hours) out = solarHours(out, entry.hours);  // only the images of some hours (the night of ECOSTRESS)
		if (GAP_FILLED[entry.col]) {  // the gap-filled images, and those of the collection after the last of them
			var last = ee.Date(CATALOG.collections[GAP_FILLED[entry.col]].end).millis();  // as the references
			out = sceneFilter(ee.ImageCollection(GAP_FILLED[entry.col]).filterBounds(region).filterDate(start, end))
				.filter(ee.Filter.lte('system:time_start', last)).merge(out.filter(ee.Filter.gt('system:time_start', last)));
		}
		if (entry.sensor === 'Sentinel-2' && isScf(entry)) {  // the SCF: its scene filter, Cloud Score+ always (its fixed
			// clouds), only the bands it reads (the scenes of 2017 do not all have them in the same order), the TOA bands
			var used = entry.fb.concat(RGB['Sentinel-2'][0], ['SCL', 'cs_cdf'])
				.filter(function (b, i, a) { return a.indexOf(b) === i; });
			out = out.filter(ee.Filter.lt(SCENE_CLOUDS['Sentinel-2'], SCF.scene_clouds))
				.linkCollection(ee.ImageCollection(CLOUD_SCORE), ['cs_cdf']).select(used);
			return withToa(out, entry.col, region, start, end);
		}
		if (entry.sensor === 'Sentinel-2' && filters(entry, quality).clouds && quality.cloud_score !== null &&
				quality.cloud_score !== undefined) {
			out = out.linkCollection(ee.ImageCollection(CLOUD_SCORE), ['cs_cdf']);
		}
		return out;
	}

	// sensors.dark_water: the reflectances below 0 count as 0 in the open-water NDWI (the near infrared of clear water),
	// which normalizedDifference leaves without data
	function darkWater(entry) {
		return entry.index === 'NDWI' && (entry.sensor === 'Sentinel-2' || entry.sensor === 'Landsat');
	}

	// sensors.of_water: whether the variable of ENTRY is of the water itself, so that the land has no meaning in it
	function ofWater(entry) {
		return Boolean(entry) && !entry.custom && measures('water', entry) && (entry.index !== 'NDWI' || darkWater(entry));
	}
	// coverage._other_cover: the cover without data of ENTRY that the warnings give as an example
	function otherCover(entry) { return ofWater(entry) ? 'land' : 'water'; }

	// sensors.OPEN_SEA_KM and open_sea_only: whether the variable of ENTRY is made for the open sea (the Chl-a of MODIS)
	var OPEN_SEA_KM = 5;
	function openSeaOnly(entry) {
		return Boolean(entry) && !entry.custom && entry.index === 'Chl-a' && entry.sensor === 'Modis';
	}

	// sensors.denominator_mask: the pixels where the denominator of the formula of ENTRY is at least its min_denominator
	// (the EVI: near 0 or below over snow and clouds that the filters miss; CLre, CLreB7, MSI and NDCI: dark pixels), or null
	function denominatorMask(entry, data, names) {
		if (entry.min_denominator === null || entry.min_denominator === undefined) return null;
		return data.expression(entry.denominator, names).gte(entry.min_denominator);
	}

	// sensors.water_only_mask: the pixels of the image IMG whose green is above their near infrared (an NDWI above 0:
	// water), for a formula that only has a meaning on it (the Chl-a of Sentinel-2), or null
	function waterOnlyMask(entry, img) {
		if (!entry.water_only) return null;
		return img.select(entry.water_only[0]).gt(img.select(entry.water_only[1]));
	}

	// sensors.collection: single band images ('value', float) of the variable of ENTRY between START and END (excluded);
	// with RGB, each image also has the bands red, green and blue of its true colour on the same pixels (see withRgb)
	function sensorCollection(entry, region, start, end, quality, rgb) {
		if (rgb && !rgbOf(entry)) throw noRgb(entry);
		quality = withQuality(quality, entry);
		checkHarmonize(entry, quality);  // before the SCF and the CF too: Landsat only, and its reflectances
		checkLandsat7(entry, quality);
		if (isScf(entry)) return scfCollection(entry, region, start, end, quality, rgb);
		if (isCf(entry)) return cfCollection(entry, region, start, end, quality, rgb);
		var scale = number(entry.scale, 1), offset = number(entry.offset, 0);
		var used = entry.fk === 'nd' ? entry.fb : Object.keys(entry.fb).map(function (k) { return entry.fb[k]; })
			.filter(function (b, i, a) { return a.indexOf(b) === i; }).sort();
		checkTopographic(entry, quality);
		checkSnowNdsi(entry, quality);
		checkViewZenith(entry, quality);
		var topo = !!quality.topographic;
		return rawCollection(entry, region, start, end, quality).map(function (img) {
			img = ee.Image(img);
			var data = img.select(used).multiply(scale).add(offset);
			var mask = qualityMask(img, entry, quality);
			if (mask) data = data.updateMask(mask);
			if (topo) data = correctTopography(data, img, region);
			var out, names = {};
			if (entry.fk === 'nd') {
				if (darkWater(entry)) data = data.max(0);
				entry.fb.forEach(function (b) { names[b] = data.select(b); });
				out = data.normalizedDifference(entry.fb);
			} else {
				for (var name in entry.fb) names[name] = data.select(entry.fb[name]);
				out = data.expression(entry.ft, names);
			}
			var valid = denominatorMask(entry, data, names);
			if (valid) out = out.updateMask(valid);
			var water = waterOnlyMask(entry, img);
			if (water) out = out.updateMask(water);
			out = out.toFloat().rename('value');
			if (rgb) out = withRgb(img, out, entry, topo ? region : null);
			return out.copyProperties(img, ['system:time_start']);
		});
	}

	// sensors.cf_collection: the clouds of the cloud frequency, 100 where the cloud flags of an image say cloud, 0
	// where they say clear, masked where it has no data (with RGB, also the true colour of each image on those pixels:
	// no pixel filters, the clouds are in it)
	function cfCollection(entry, region, start, end, quality, rgb) {
		var col, compute;
		if (entry.sensor === 'Sentinel-2') {
			col = ee.ImageCollection(entry.col).filterBounds(region).filterDate(start, end)
				.linkCollection(ee.ImageCollection(CLOUD_SCORE), ['cs_cdf']);
			compute = function (img) { return img.select('cs_cdf').lt(CF_CLOUD_SCORE).multiply(100); };
		} else if (entry.sensor === 'Landsat') {
			col = rawCollection(entry, region, start, end, quality);
			compute = function (img) {
				var qa = img.select('QA_PIXEL');
				return bits(qa, 3).eq(1).or(bits(qa, 9).eq(1)).multiply(100).updateMask(bits(qa, 0).eq(0));
			};
		} else {  // MODIS
			col = ee.ImageCollection(entry.col).filterBounds(region).filterDate(start, end);
			var zenith = viewZenithOf(entry, quality);  // the daily MOD09GA, MYD09GA: the pixels seen near the nadir
			compute = function (img) {
				var state = bits(img.select('state_1km'), 0, 1);
				var out = state.eq(1).or(state.eq(2)).multiply(100);
				if (zenith !== null) {
					out = out.updateMask(img.select(VIEW_ZENITH[entry.col][0]).multiply(VIEW_ZENITH[entry.col][1]).lte(zenith));
				}
				return out;
			};
		}
		return col.map(function (img) {
			img = ee.Image(img);
			var out = compute(img).toFloat().rename('value');
			if (rgb) out = withRgb(img, out, entry);
			return out.copyProperties(img, ['system:time_start']);
		});
	}

	// sensors.scf_collection: the snow of the SCF, 100 where a valid observation has snow, 0 where it has none (with
	// RGB, also its true colour on those pixels); Landsat and Sentinel-2 differ only in the sun of the scene and in the
	// bands of their clouds and water
	function scfCollection(entry, region, start, end, quality, rgb) {
		if (entry.sensor === 'Modis') return modisScfCollection(entry, region, start, end, quality, rgb);
		var s2 = entry.sensor === 'Sentinel-2';
		var green = entry.fb[0], nir = entry.fb[1], swir1 = entry.fb[2];
		var scale = number(entry.scale, 1), offset = number(entry.offset, 0);
		var dem = ee.Image(SCF.dem);
		var high = dem.gte(SCF.min_elevation);
		return rawCollection(entry, region, start, end, quality).map(function (img) {
			img = ee.Image(img);
			var sr = img.select([green, nir, swir1]).multiply(scale).add(offset);
			var toa = img.select(['toa_green', 'toa_swir1']);
			var g = sr.select(green), n = sr.select(nir), s = sr.select(swir1);
			var snowSun = g.subtract(s).divide(g.add(s)).gte(SCF.ndsi).and(g.gt(SCF.green)).and(n.gt(SCF.nir));
			var tg = toa.select('toa_green'), ts = toa.select('toa_swir1');
			var snowShade = tg.subtract(ts).divide(tg.add(ts)).gte(SCF.ndsi).and(tg.gte(SCF.toa_green));
			var azimuth, zenith, clear, dry;
			if (s2) {  // the mean sun of the scene; its fixed filters (SCF_FILTERS): Cloud Score+ and the water of the SCL
				azimuth = ee.Number(img.get('MEAN_SOLAR_AZIMUTH_ANGLE'));
				zenith = ee.Number(img.get('MEAN_SOLAR_ZENITH_ANGLE'));
				clear = img.select('cs_cdf').gte(SCF.cloud_score);
				dry = img.select('SCL').remap(S2_SCL.water, S2_SCL.water.map(function () { return 0; }), 1);
			} else {  // the sun of the scene; its fixed filters (SCF_FILTERS): the clouds and the water of QA_PIXEL
				azimuth = ee.Number(img.get('SUN_AZIMUTH'));
				zenith = ee.Number(90).subtract(ee.Number(img.get('SUN_ELEVATION')));
				var qa = img.select('QA_PIXEL');
				clear = bits(qa, 3).eq(0).and(bits(qa, 9).eq(0));
				dry = bits(qa, 7).eq(0);
			}
			var lit = ee.Terrain.hillShadow(dem, azimuth, zenith, SCF.shadow_reach, true);
			var shade = lit.not();
			var validSun = lit.and(clear).and(dry).and(snowSun.mask());
			var validShade = shade.and(high).and(clear.unmask(0)).and(snowShade.mask());
			var snow = snowSun.unmask(0).and(lit).or(snowShade.unmask(0).and(shade));
			var valid = validSun.unmask(0).or(validShade.unmask(0));
			var out = snow.multiply(100).updateMask(valid).toFloat().rename('value');
			if (rgb) out = withRgb(img, out, entry);
			return out.copyProperties(img, ['system:time_start']);
		});
	}

	// sensors._modis_scf_collection: the SCF of MODIS, 100 where NDSI_Snow_Cover >= 100 x SCF.ndsi, 0 below, masked
	// where the daily snow product has a flag (clouds, water, night...: its fixed filters and the valid range of SNOW)
	function modisScfCollection(entry, region, start, end, quality, rgb) {
		if (rgb) throw noRgb(entry);
		var band = entry.fb[0];
		return rawCollection(entry, region, start, end, quality).map(function (img) {
			img = ee.Image(img);
			var snow = img.select(band).gte(SCF.ndsi * 100).multiply(100);
			var mask = qualityMask(img, entry, quality);
			var out = (mask ? snow.updateMask(mask) : snow).toFloat().rename('value');
			return out.copyProperties(img, ['system:time_start']);
		});
	}

	// Data of Earth Engine outside the catalog (assets.py, community.py and variable.py) ------------------------------

	var ASSET_TYPES = {Image: 'image', IMAGE: 'image', ImageCollection: 'image_collection',
		IMAGE_COLLECTION: 'image_collection'};  // assets.TYPES, also with the names of ee.data.getAsset of the Code Editor
	var TABLES = ['Table', 'TABLE', 'FeatureView', 'FEATURE_VIEW'];
	var FOLDERS = ['Folder', 'FOLDER'];
	var DATA_CATALOG = 'Earth Engine data catalog', COMMUNITY_CATALOG = 'GEE Community Catalog',
		EE_ASSET = 'Earth Engine asset';  // the sources of assets.describe
	var CATALOG_PAGE = 'https://developers.google.com/earth-engine/datasets/catalog/';  // assets.PAGE
	var LEGACY = 'projects/earthengine-legacy/assets/';
	// catalog.UDUNITS_TEXT: a unit written in UDUNITS ('mm', 'degC', 'kg m-2', 'mm day-1', '1')
	var UDUNITS_TEXT = /^[A-Za-z0-9 ._^()*\/%+-]+$/;
	// assets.UNITS: the units of the bands of the STAC records of the Earth Engine data catalog (gee:units) in UDUNITS,
	// which the unit given is translated from too (the page of a dataset writes them so: 'W/m^2', '°C', 'mm/d')
	var UNITS = {
		'mm': 'mm', 'cm': 'cm', 'm': 'm', 'km': 'km', 'K': 'K', '&deg;C': 'degC', '°C': 'degC', 'C': 'degC',
		'&deg;F': 'degF', 'deg': 'degree', 'degrees': 'degree', 'rad': 'rad', '%': '%', 'Dimensionless': '1',
		'dimensionless': '1', 'unitless': '1', 'Fraction': '1', 'fraction': '1', 'Area fraction': '1',
		'Volume fraction': '1', 'Mass fraction': '1', 'Mol fraction': '1', 'Spectral reflectance': '1',
		'Reflectance factor': '1', 'index': '1', 'Coefficient of Variation': '1', 'count': '1', 'm/s': 'm s-1',
		'm/s^2': 'm s-2', 'm^2/s': 'm2 s-1', 'm^2/s^2': 'm2 s-2', 'm^2 s-2': 'm2 s-2', '1/s': 's-1', 's^-1': 's-1',
		'm^-1': 'm-1', '1/m': 'm-1', 'Pa': 'Pa', 'hPa': 'hPa', 'kPa': 'kPa', 'mbar': 'mbar', 'Pa/s': 'Pa s-1',
		'W/m^2': 'W m-2', 'J/m^2': 'J m-2', 'J/m^2/day': 'J m-2 day-1', 'MJ m^-2 day^-1': 'MJ m-2 day-1', 'J/kg': 'J kg-1',
		'kg/m^2': 'kg m-2', 'kg/m^2/s': 'kg m-2 s-1', 'kg/m^2/8day': 'kg m-2 (8 day)-1', 'kg/m^3': 'kg m-3',
		'g/m^2': 'g m-2', 'g/cm^3': 'g cm-3', 'g/kg': 'g kg-1', 'kg/kg': 'kg kg-1', 'mg/m^3': 'mg m-3',
		'mg/m^3/day': 'mg m-3 day-1', 'mol/m^2': 'mol m-2', 'mol/m^3': 'mol m-3', 'mmol/m^3': 'mmol m-3',
		'cm^3/cm^3': 'cm3 cm-3', 'm^2/m^3': 'm2 m-3', 'Mg/ha': 'Mg ha-1', 'tonnes/hectare': 'Mg ha-1', 'm^2': 'm2',
		'km^2': 'km2', 'ha': 'ha', 'm^3': 'm3', 'mm/d': 'mm day-1', 'mm/day': 'mm day-1', 'mm, daily total': 'mm day-1',
		'mm/hr': 'mm h-1', 'mm/h': 'mm h-1', 'm/h': 'm h-1', 'mm/month': 'mm month-1', 'mm/y': 'mm year-1',
		'mm/pentad': 'mm (5 day)-1', 'meter/year': 'm year-1', 'm of water equivalent': 'm', 'gpm': 'm', 'h': 'h',
		'min': 'min', 's': 's', 'seconds': 's', 'd': 'day', 'y': 'year', 'ppm': 'ppm', 'ppb': 'ppb', '&mu;m': 'um',
		'&micro;m': 'um', 'MW': 'MW', 'dB': 'dB'
	};
	// variable.UNIT_WORDS: units given in other words, in UDUNITS (before those of UNITS)
	var UNIT_WORDS = {'°C': 'degC', '°F': 'degF', '°': 'degree', 'deg C': 'degC', 'deg F': 'degF'};
	// variable.DIMENSIONLESS: the names of a unit without dimensions, in any case ('1' in UDUNITS)
	var DIMENSIONLESS = ['unitless', 'dimensionless', 'fraction', 'index'];
	var TERRAIN = ['slope', 'aspect'];  // variable.TERRAIN: of the band of an image (ee.Terrain), in degrees
	// variable.BAND_REDUCERS: how several bands of the data by their ID are combined on each pixel (their sum or mean)
	var BAND_REDUCERS = ['sum', 'mean'];
	var TERRAIN_BANDS = 'terrain is the slope or the aspect of one band (an elevation): give one band, without ' +
		'band_reducer';  // variable.TERRAIN_BANDS

	// assets.normalize: the ID of an asset as the tools take it, without quotes, spaces or a call of the Code Editor
	// around it (ee.ImageCollection("X") is X) and without the prefix of the public catalog
	function assetId(asset) {
		var text = String(asset === null || asset === undefined ? '' : asset).trim();
		var m = /^ee\.(?:Image|ImageCollection)\(\s*['"]([^'"]+)['"]\s*\)\s*;?$/.exec(text);
		if (m) text = m[1];
		text = text.trim().replace(/^['"]+|['"]+$/g, '').trim();
		return text.replace(/^projects\/earthengine-public\/assets\//, '');
	}

	// Python's repr of the text TEXT: the messages of the package quote so what was given ('m', "it's")
	function repr(text) {
		text = String(text);
		if (text.indexOf("'") >= 0 && text.indexOf('"') < 0) return '"' + text + '"';
		return "'" + text.replace(/\\/g, '\\\\').replace(/'/g, "\\'") + "'";
	}

	// variable._udunits_text: UNIT of the data of ASSET as given (not blank: a blank unit is not given, see
	// customEntry), in UDUNITS ('mm', 'degC', '1' if dimensionless), with the words of the STAC records translated ('C'
	// and '°C' are degC, 'W/m^2' is W m-2, 'unitless' or 'Fraction' is 1: see UNITS); an error if it cannot be one, as
	// the code of a variable of the catalog ('NDVI': a name, not a unit)
	function udunitsText(unit, asset) {
		var text = String(unit).replace(/º/g, '°').split(/\s+/).filter(function (x) { return x; }).join(' ');
		if (DIMENSIONLESS.indexOf(text.toLowerCase()) >= 0) return '1';
		if (UNIT_WORDS.hasOwnProperty(text)) text = UNIT_WORDS[text];
		else if (UNITS.hasOwnProperty(text)) text = UNITS[text];  // 'C' alone is coulomb in UDUNITS: here degC
		var code = variables().some(function (e) { return String(e.index).toUpperCase() === text.toUpperCase(); });
		if (code || !UDUNITS_TEXT.test(text)) {
			throw new Error('the unit of ' + asset + " is written in UDUNITS (the units of the CF conventions), e.g. 'mm', " +
				"'degC', 'kg m-2', 'mm day-1' or '1' (dimensionless), not " + repr(unit));
		}
		return text;
	}

	// catalog.custom_unit: the unit in UDUNITS of the data outside the catalog as the results give it, without the
	// brackets of the units of the catalog ('mm'; '[unitless]' if dimensionless, as in the catalog)
	function customUnit(unit) {
		unit = String(unit || '').trim();
		return unit === '1' ? '[unitless]' : unit;
	}

	// variable.bands_of: the bands of BAND, one ('pr'), a list (['aet', 'def']) or a text with commas ('aet, def'), as
	// a list of names without blanks ([] if none)
	function bandsOf(band) {
		if (band === null || band === undefined) return [];
		var items = Array.isArray(band) ? band : String(band).split(',');
		return items.map(function (b) { return String(b).trim(); }).filter(function (b) { return b; });
	}

	// The bands of the entry E (customEntry, or a fixed layer of the catalog: its band)
	function entryBands(e) {
		return e.bands || bandsOf(e.band);
	}

	// variable.band_text: the bands of the entry E in titles: the band ('pr'), or the reducer of several ('sum of aet,
	// def')
	function bandText(e) {
		var bands = entryBands(e);
		if (bands.length < 2) return bands.length ? bands[0] : '';
		return (e.reducer || '?') + ' of ' + bands.join(', ');
	}

	// variable.band_words: the bands of the entry E in sentences: 'band pr', or 'the sum of the bands aet and def'
	function bandWords(e) {
		var bands = entryBands(e);
		if (bands.length < 2) return 'band ' + (bands.length ? bands[0] : '?');
		return 'the ' + (e.reducer || '?') + ' of the bands ' + bands.slice(0, -1).join(', ') + ' and ' +
			bands[bands.length - 1];
	}

	// variable.band_stem: the bands of the entry E in file names: the band ('pr'), the reducer and the bands
	// ('sum_aet_def') or, for more than 3, the reducer, how many and the first and the last ('sum12_jan-dec')
	function bandStem(e) {
		var bands = entryBands(e);
		if (bands.length < 2) return bands.length ? bands[0] : '';
		var reducer = e.reducer || '';
		if (bands.length > 3) return reducer + bands.length + '_' + bands[0] + '-' + bands[bands.length - 1];
		return [reducer].concat(bands).join('_');
	}

	// variable.specs for the kinds collection and image: the entry of the data of Earth Engine of ID O.asset, computed
	// like a variable of the catalog. O.use: 'collection' (images with dates, aggregated in time: fromCollection) or
	// 'image' (a fixed layer without dates: staticImage, the mosaic of the tiles if O.type is 'image_collection'); O.band
	// (one, or several: a list or a text with commas, with O.reducer, 'sum' or 'mean', see variable.check_bands); O.scale
	// and O.offset of its stored values (of each band, before they are combined); O.unit of the values (in UDUNITS);
	// O.terrain ('slope' or 'aspect' of the band, image of one band only, in degrees); O.categorical (an image of class
	// codes: never interpolated nor averaged, the majority class on bigger pixels, see variable.check_categorical);
	// O.m, the pixel size of the band
	// (of the first band if several: m, as variable.native_scale, see assetInfo); O.dated, false for a collection whose
	// images have no dates (see assetInfo). An error with what is wrong (no band, several without a reducer, an image
	// or a collection of tiles given as a collection, a unit not in UDUNITS), in the words of the package. Its band is
	// that of variable.specs (a text, or the list of several), with bands (the list) and reducer (null for one band)
	function customEntry(o) {
		var asset = assetId(o.asset);
		if (!asset) throw new Error('give the ID of an image or a collection of images of Earth Engine');
		var bands = bandsOf(o.band);
		if (!bands.length) throw new Error('give the band of ' + asset + ' (one, or several with band_reducer)');
		// variable.check_bands, in its order
		var reducer = String(o.reducer === null || o.reducer === undefined ? '' : o.reducer).trim().toLowerCase();
		if (reducer && BAND_REDUCERS.indexOf(reducer) < 0) {
			throw new Error('unknown band_reducer ' + o.reducer + ': use ' + BAND_REDUCERS.join(', '));
		}
		bands.forEach(function (b, i) {
			if (bands.indexOf(b) < i) throw new Error('band ' + b + ' is given twice: give each band once');
		});
		if (bands.length > 1 && o.terrain) throw new Error(TERRAIN_BANDS);  // the slope of a sum is not of an elevation
		if (bands.length > 1 && !reducer) {
			throw new Error(asset + ": give band_reducer, 'sum' or 'mean', to combine its " + bands.length +
				' bands (' + bands.join(', ') + ') into one value on each pixel');
		}
		if (bands.length === 1 && reducer) {
			throw new Error('band_reducer combines several bands: give two or more in band (a list, or a text with ' +
				'commas)');
		}
		var several = bands.length > 1;
		var use = o.use === 'image' ? 'image' : 'collection';
		// variable.specs, in its order: the terrain, then the unit
		var terrain = o.terrain ? String(o.terrain) : null;  // only for an image, in degrees
		if (terrain && use !== 'image') throw new Error('terrain is for an image (image=, e.g. a DEM), not for a collection');
		if (terrain && TERRAIN.indexOf(terrain) < 0) {
			throw new Error('unknown terrain ' + terrain + ': use ' + TERRAIN.join(', '));
		}
		// variable.check_categorical: class codes, as stored, of one band of an image
		var categorical = o.categorical === true || ['true', 'yes', 'on', '1'].indexOf(
			String(o.categorical).trim().toLowerCase()) >= 0;
		if (categorical) {
			if (use !== 'image') {
				throw new Error('categorical is for a fixed image of class codes (image=, e.g. ESA/WorldCover/v200), not ' +
					'for a collection of images with dates: give the image of one date');
			}
			var extra = [];
			if (several) extra.push('several bands');
			if (reducer) extra.push('band_reducer');
			if (number(o.scale, 1) !== 1 && o.scale !== null && o.scale !== undefined && o.scale !== '') {
				extra.push('scale');
			}
			if (number(o.offset, 0) !== 0) extra.push('offset');
			if (o.unit !== null && o.unit !== undefined && String(o.unit).trim()) extra.push('unit');
			if (terrain) extra.push('terrain');
			if (extra.length) {
				throw new Error(extra.join(', ') + ': not for class codes; categorical takes one band, as stored');
			}
		}
		// variable.given_unit: '' or blank is not given (not dimensionless); with a terrain, degree, whatever the unit of
		// the band (ee.Terrain.slope and aspect give degrees)
		var given = o.unit === null || o.unit === undefined ? '' : String(o.unit).trim();
		var unit = given ? udunitsText(o.unit, asset) : '';
		if (terrain) {
			if (unit && unit !== 'degree') {
				throw new Error('the ' + terrain + ' of ' + asset + " is in degrees: give no unit, or 'degree' (not " +
					repr(o.unit) + ', the unit of its band)');
			}
			unit = 'degree';
		}
		// variable.check_asset, then: what Earth Engine says of the ID (O.type and O.dated, see assetInfo)
		if (use === 'collection' && o.type === 'image') {
			throw new Error(asset + ' is an image, not a collection of images: give it as an image (a fixed layer, ' +
				'without dates: maps, GeoTIFFs and statistics of the region)');
		}
		// the dates of its images filter them, so a collection of tiles without dates (a DEM) given as a collection
		// would have no images at all
		if (use === 'collection' && o.type === 'image_collection' && o.dated === false) {
			throw new Error(asset + ' is a collection of images without dates (tiles): give it as an image (their ' +
				'mosaic, a fixed layer, without dates)');
		}
		var m = Number(o.m);  // of the first band: the pixels of the result
		if (!(m > 0)) {
			throw new Error('the pixel size of the band ' + bands[0] + ' of ' + asset +
				' is unknown: read its ID first');
		}
		return {custom: true, static: use === 'image', image_asset: o.type === 'image', col: asset,
			band: several ? bands : bands[0], bands: bands, reducer: several ? reducer : null,
			scale: number(o.scale, 1) || 1, offset: number(o.offset, 0),  // variable._fixed: float(scale or 1)
			unit: unit ? customUnit(unit) : '', terrain: terrain, categorical: categorical, m: m, type: o.type || null,
			use: use};
	}

	// services._title: what names the data of the entry E in the titles: the variable and sensor of the catalog (NDVI
	// Sentinel-2), or the ID and band (or the reducer of its bands, see bandText) of the data of Earth Engine, and its
	// terrain (IDAHO_EPSCOR/TERRACLIMATE pr, IDAHO_EPSCOR/TERRACLIMATE sum of aet, def, COPERNICUS/DEM/GLO30 DEM slope)
	function entryName(e) {
		return e.custom ? [e.col, bandText(e), e.terrain].filter(function (x) { return x; }).join(' ') :
			e.index + ' ' + e.sensor;
	}

	// services._what: what names the data of Earth Engine of the entry E in the names of the files: the end of its ID,
	// its band (or the reducer of its bands, see bandStem) and its terrain (TERRACLIMATE_pr, TERRACLIMATE_sum_aet_def,
	// GLO30_DEM_slope)
	function dataStem(e) {
		return [String(e.col).replace(/\/+$/, '').split('/').pop(), bandStem(e), e.terrain]
			.filter(function (x) { return x; }).join('_');
	}

	// assets._not_readable, for the app: it computes with the Cloud project of the app
	function notReadable(asset, error) {
		return 'Earth Engine has no image or collection ' + asset + ', or this app cannot read it (' + error + '). Check ' +
			"the ID: it is the text between the quotes of ee.Image('...') or ee.ImageCollection('...') in the page of " +
			'the dataset (e.g. IDAHO_EPSCOR/TERRACLIMATE). The data of the Earth Engine catalog and of the GEE Community ' +
			'Catalog are public; private assets need to be shared so that anyone can read them.';
	}

	// assets._asset: an error for the assets that are not images or collections of images (TYPE of ee.data.getAsset)
	function notRaster(asset, type) {
		if (TABLES.indexOf(type) >= 0) {
			return asset + ' is a table (ee.FeatureCollection), not an image: MonitorEO computes images and collections ' +
				'of images (regions are given with region)';
		}
		if (FOLDERS.indexOf(type) >= 0) {
			return asset + ' is a folder: give the ID of an image or a collection of images in it';
		}
		return asset + ' is a ' + type + ', not an image or a collection of images';
	}

	// assets.describe, without the STAC record (the app cannot read it): where the asset ASSET comes from, with A, its
	// metadata of ee.data.getAsset: {source (DATA_CATALOG, COMMUNITY_CATALOG or EE_ASSET), title, page, licence (null if
	// not known: the page says it), theme (of the GEE Community Catalog)}. The IDs without users/ or projects/ are those
	// of the public catalog of Earth Engine
	function assetSource(asset, a) {
		var props = (a && a.properties) || {};
		var title = props['system:title'] || props.title;
		if (!/^(users|projects)\//.test(asset)) {
			return {source: DATA_CATALOG, title: title || asset, page: CATALOG_PAGE + asset.replace(/\//g, '_'),
				licence: null};
		}
		var rec = communityRecord(asset);
		if (rec) return {source: COMMUNITY_CATALOG, title: rec.title, page: rec.docs, licence: rec.license, theme: rec.theme};
		return {source: EE_ASSET, title: title || asset, page: 'https://code.earthengine.google.com/?asset=' + asset,
			licence: null};
	}

	// assets.info for the app: what Earth Engine says of the image or collection ASSET (metadata, without computing
	// pixels), to choose its band and use: done(error, {asset, type ('image' or 'image_collection'), dated (a collection
	// whose images have dates), use ('collection' or 'image', as assets.describe), bands (of the image or of the first
	// image of the collection), scales ({band: pixel size in m, as variable.native_scale}), source, title, page,
	// licence, theme (see assetSource)}). Asynchronous (ee.data.getAsset and evaluate): it never blocks the Code Editor
	function assetInfo(asset, done) {
		asset = assetId(asset);
		ee.data.getAsset(asset, function (a, error) {
			if (error || !a) return done(new Error(notReadable(asset, error || 'no such asset')));
			var type = ASSET_TYPES[a.type];
			if (!type) return done(new Error(notRaster(asset, a.type)));
			var src, size = null;
			if (type === 'image') {
				src = ee.Image(asset);
			} else {
				var col = ee.ImageCollection(asset).limit(1);
				src = ee.Image(col.first());
				size = col.size();
			}
			var names = src.bandNames();
			var meta = ee.Dictionary({
				bands: names,
				scales: ee.Dictionary.fromLists(names, names.map(function (b) {
					return src.select(ee.List([b])).projection().nominalScale();
				})),
				dated: src.propertyNames().contains('system:time_start')
			});
			var request = size ? ee.Algorithms.If(size.gt(0), meta, null) : meta;  // an empty collection has no bands
			request.evaluate(function (m, err) {
				if (err && size) {  // if Earth Engine computes both cases of If, an empty collection fails here (no image)
					return size.evaluate(function (n) {
						done(new Error(n === 0 ? 'the collection ' + asset + ' has no images' : notReadable(asset, err)));
					});
				}
				if (err) return done(new Error(notReadable(asset, err)));
				if (!m) return done(new Error('the collection ' + asset + ' has no images'));
				var dated = type === 'image_collection' && Boolean(m.dated);
				var out = {asset: asset, type: type, dated: dated, use: dated ? 'collection' : 'image', bands: m.bands || [],
					scales: m.scales || {}};
				var from = assetSource(asset, a);
				for (var k in from) out[k] = from[k];
				done(null, out);
			});
		});
	}

	// variable._with_band: the images of COL that have BAND, or all the bands of a list of them (Sentinel-1 has VV and
	// VH, or HH and HV)
	function withBand(col, band) {
		(Array.isArray(band) ? band : [band]).forEach(function (b) {
			col = col.filter(ee.Filter.listContains('system:band_names', b));
		});
		return col;
	}

	// variable._projection: the projection of IMG, that of the first of its BANDS if several (projection() of an image
	// whose bands have different projections fails)
	function projection(img, bands) {
		return bands.length > 1 ? img.select(bands[0]).projection() : img.projection();
	}

	// variable._combine: the bands of IMG combined on each pixel with REDUCER ('sum' or 'mean') into one band, only
	// where every band has data, with the projection PROJ of the first band
	function combine(img, reducer, proj) {
		img = img.updateMask(img.mask().reduce(ee.Reducer.min()));
		return img.reduce(ee.Reducer[reducer]()).setDefaultProjection(proj);
	}

	// variable._from_collection: single band images ('value', float) of the band of the collection of the entry E
	// (customEntry) over REGION between START and END (excluded), with the scale and offset of its stored values,
	// bilinear on output pixels of RES metres finer than those of the data (variable._resample), and the date of each
	// image; several bands: each with the scale and offset, then combined on each pixel (combine), only the images
	// with all of them. No pixel filters: the data keep their own mask
	function fromCollection(e, region, start, end, res) {
		var scale = number(e.scale, 1) || 1, offset = number(e.offset, 0);
		var bilinear = Boolean(res) && res < Number(e.m);
		var bands = entryBands(e);
		var col = e.col === AEROSOLS_COL ? aerosolsCollection(region, start, end) :  // each granule once, as the ARSL
			ee.ImageCollection(e.col).filterBounds(region).filterDate(start, end);
		return withBand(col, e.band).map(function (img) {
			img = ee.Image(img);
			var out = img.select(e.band).multiply(scale).add(offset);  // each band, before they are combined
			if (bands.length > 1) out = combine(out, e.reducer, projection(img, bands));
			if (bilinear) out = out.resample('bilinear');
			return out.toFloat().rename('value').copyProperties(img, ['system:time_start']);
		});
	}

	// The copy of the index of the GEE Community Catalog in CATALOG.community (build.py, from monitoreo.community):
	// its themes ([English, Spanish]) and licences once, and each dataset as [id, title, 1 if a collection of images (0:
	// an image), theme (its index), page (after community.docs, or the whole URL), licence (its index, or null)]
	function community() {
		return CATALOG.community || {themes: [], licences: [], datasets: [], docs: ''};
	}

	function communityRecordOf(r) {
		var c = community(), page = String(r[4] || '');
		return {id: r[0], title: r[1], type: r[2] ? 'image_collection' : 'image', theme: c.themes[r[3]][0],
			docs: page && !/^https?:\/\//.test(page) ? c.docs + page : page,
			license: r[5] === null || r[5] === undefined ? null : c.licences[r[5]]};
	}

	// community._theme: the index of the theme of the catalog named THEME (in English or in Spanish, case insensitive)
	function communityTheme(theme) {
		var low = String(theme || '').trim().toLowerCase(), names = community().themes;
		for (var i = 0; i < names.length; i++) {
			if (low === names[i][0].toLowerCase() || low === names[i][1].toLowerCase()) return i;
		}
		var found = [];
		names.forEach(function (n, j) {
			if (low && (n[0].toLowerCase().indexOf(low) >= 0 || n[1].toLowerCase().indexOf(low) >= 0)) found.push(j);
		});
		if (found.length === 1) return found[0];
		throw new Error('unknown theme ' + theme + ' of the GEE Community Catalog: use one of ' +
			names.map(function (n) { return n[0]; }).join('; '));
	}

	// community.themes: the themes of the catalog with images or collections of images: [{theme (its name in the
	// catalog), name (in LANG, 'en' or 'es'), datasets (how many)}]
	function communityThemes(lang) {
		var c = community(), counts = {};
		c.datasets.forEach(function (r) { counts[r[3]] = (counts[r[3]] || 0) + 1; });
		var out = [];
		c.themes.forEach(function (n, i) {
			if (counts[i]) out.push({theme: n[0], name: lang === 'es' ? n[1] : n[0], datasets: counts[i]});
		});
		return out;
	}

	// community.datasets of one THEME (its name, see communityTheme; all of them without it): [{id, title, type
	// ('image' or 'image_collection'), theme, docs (its page), license}], in the order of the index
	function communityDatasets(theme) {
		var wanted = theme === null || theme === undefined || theme === '' ? null : communityTheme(theme);
		return community().datasets.filter(function (r) { return wanted === null || r[3] === wanted; })
			.map(communityRecordOf);
	}

	// community.record: the record of the Earth Engine asset ASSET in the catalog (with or without the prefix of the
	// old API), or null
	function communityRecord(asset) {
		var id = String(asset || '').trim().replace(LEGACY, '');
		var rows = community().datasets;
		for (var i = 0; i < rows.length; i++) {
			if (rows[i][0].replace(LEGACY, '') === id) return communityRecordOf(rows[i]);
		}
		return null;
	}

	// Variables (variable.py): a spec is {ref (a variable of the catalog) or entry (data of Earth Engine outside it:
	// customEntry), metric, temporal, interannual, period, season, quality, where} ---------------------------------

	function spec(options) {
		var s = {metric: 'mean', temporal: 'period', interannual: 'mean', season: null, quality: {}};
		for (var k in options) s[k] = options[k];
		var asked = s.quality || {};
		var entry = s.entry ? s.entry : s.ref === undefined || s.ref === null ? null : byRef(s.ref);
		s.quality = withQuality(s.quality, entry);
		// variable.specs: harmonize on by default for the variables that can have it (sensors.OPTIONS), off when false
		if (entry && !('harmonize' in asked) && !noHarmonize(entry)) s.quality.harmonize = true;
		else if (asked.harmonize !== undefined && !harmonize(asked)) delete s.quality.harmonize;
		// variable.specs: the largest view zenith angle of the daily surface reflectance of MODIS, the default unless
		// given, false when off; none for the other variables
		if (entry && !noViewZenith(entry)) {
			var limit = viewZenithOf(entry, asked);
			s.quality.view_zenith = limit === null ? false : limit;
		} else {
			delete s.quality.view_zenith;
		}
		onlyMetric(entry || {}, s.metric);
		if (isMelt(s.metric)) {  // variable.specs: one per season of each year, by default MELT_SEASON
			checkStep(MELT, s.temporal);
			s.season = s.season || MELT_SEASON.slice();
		}
		checkStep(null, s.temporal || 'period', entry);  // one image per year (GPP, NPP)
		// variable.specs: a period without images of its data is an Error; one with days without them, a warning
		// (notes, for the results panel)
		if (s.period && (s.ref !== undefined && s.ref !== null || s.entry)) checkPeriod(s);
		return s;
	}

	// Dates and data of the variables (coverage.py): the Earth Engine collections of a variable of the catalog, with the
	// dates of their images and their short titles (CATALOG.coverage, written by build.py from the copy of the index of
	// the Earth Engine data catalog of the package), the check of a period against them and what the charts say of
	// their data («Data: ...»). The data of Earth Engine given by their ID are named by the titles of the indexes of
	// catalog.js, but their dates are not checked: catalog.js has only their years -----------------------------------

	var LEVEL = /\bLevel[- ]?\d[A-Za-z0-9]*(?: \([A-Za-z]+\))?/;  // coverage.LEVEL
	var LONG_TITLE = 70;  // coverage.LONG_TITLE
	var STEP_DAYS = {daily: 1, monthly: 31, yearly: 366, annual: 366};  // coverage.STEP_DAYS
	var NOTES = {warnings: [], data: [], landsat: {}};  // coverage.Notes: those of the computation of the panel (resetNotes)
	var LABEL = '';  // coverage._label: the start of the warnings of checkPeriod (those of a condition of where)

	// coverage.short_title: TITLE of a dataset, short for a chart
	function shortTitle(title) {
		title = String(title || '').split(/\s+/).filter(Boolean).join(' ');
		var i = title.indexOf(': ');
		if (i < 0) return title || null;
		var level = LEVEL.exec(title.slice(i + 2));
		if (level) return title.slice(0, i) + ', ' + level[0];
		return title.length > LONG_TITLE ? title.slice(0, i) : title;
	}

	// coverage.join: WORDS in a sentence, 'a', 'a and b', 'a, b and c'
	function joinWords(words) {
		return words.length < 3 ? words.join(' and ') : words.slice(0, -1).join(', ') + ' and ' + words[words.length - 1];
	}

	// coverage.join_titles: one title for the titles of several datasets of a family ('USGS Landsat 8 and 9 Level 2,
	// Collection 2, Tier 1'), or those that share nothing joined with '; '
	function joinTitles(titles) {
		var unique = [];
		titles.forEach(function (t) { if (t && unique.indexOf(t) < 0) unique.push(t); });
		if (unique.length < 2) return unique.length ? unique[0] : null;
		var words = unique.map(function (t) { return t.split(' '); });
		var n = Math.min.apply(null, words.map(function (w) { return w.length; }));
		var head = 0, tail = 0;
		while (head < n - 1 && words.every(function (w) { return w[head] === words[0][head]; })) head++;
		while (tail < n - head - 1 && words.every(function (w) {
			return w[w.length - 1 - tail] === words[0][words[0].length - 1 - tail];
		})) tail++;
		if (!head && !tail) return unique.join('; ');
		var middles = words.map(function (w) { return w.slice(head, w.length - tail).join(' '); });
		return words[0].slice(0, head).concat([joinWords(middles)], tail ? words[0].slice(words[0].length - tail) : [])
			.join(' ');
	}

	// coverage.text: the data of the datasets IDS named NAME, as the charts and warnings say it
	function dataText(ids, name) {
		return name ? joinWords(ids) + ' (' + name + ')' : joinWords(ids);
	}

	// coverage.title: the short title of the Earth Engine dataset ASSET, from the index of the Earth Engine data catalog
	// or of the GEE Community Catalog of catalog.js, or null
	function assetTitle(asset) {
		var rows = (CATALOG.eecatalog || {}).datasets || [];
		for (var i = 0; i < rows.length; i++) if (rows[i][0] === asset) return shortTitle(rows[i][1]);
		var c = CATALOG.community ? communityRecord(asset) : null;
		return c ? shortTitle(c.title) : null;
	}

	// coverage.parts: [[ID, first day, last day or null, short title]] of the collections of the images of the entry E
	// of the catalog as read with QUALITY (null if catalog.js has none): the Landsat of the catalog with Landsat 7 until
	// its last image with quality landsat7 (or an entry of used marked landsat7_slc_off), CATALOG.coverage.landsat7
	// (with landsat7 'gap', those of Landsat 7 until 2003-05-31 and also in the gap, LANDSAT7.gap; with 'fill', in its steps)
	function coverageParts(e, quality) {
		var cov = CATALOG.coverage || {};
		var mode = e.col === 'LANDSAT' ? landsat7Mode(quality) || e.landsat7_slc_off || null : null;
		if ((mode === 'gap' || mode === 'fill') && (cov.collections || {}).LANDSAT) {
			var out = [], steps = (quality || {}).landsat7_steps || e.landsat7_steps;
			var spans = mode === 'gap' ? [LANDSAT7.gap] : filledSpans(steps, iso(addDays(date(LANDSAT7.slc_failure), 1)))
				.map(function (x) { return [x[0], iso(addDays(date(x[1]), -1))]; });
			cov.collections.LANDSAT.forEach(function (p) {
				out.push(p);
				if (p[0] === LANDSAT7.collection) spans.forEach(function (x) { out.push([p[0], x[0], x[1], p[3]]); });
			});
			return out;
		}
		if (mode && cov.landsat7) return cov.landsat7;
		return (cov.collections || {})[e.col] || null;
	}

	// coverage._overlaps: whether PART has images between the days A and B (ISO)
	function overlaps(part, a, b) {
		return (!part[1] || part[1] <= b) && (!part[2] || part[2] >= a);
	}

	// coverage._dates_of: [first day, last day or null if one of them goes on] of the images of the parts FOUND
	function datesOf(found) {
		var starts = found.map(function (p) { return p[1]; }).filter(Boolean).sort();
		var ends = found.map(function (p) { return p[2]; });
		var open = ends.some(function (x) { return !x; });
		return [starts.length ? starts[0] : null, open || !ends.length ? null : ends.slice().sort()[ends.length - 1]];
	}

	function partsText(found) {  // Landsat 7 once, also in two parts (quality landsat7 'gap')
		var ids = [], names = [];
		found.forEach(function (p) {
			if (ids.indexOf(p[0]) < 0) {
				ids.push(p[0]);
				names.push(p[3]);
			}
		});
		return dataText(ids, joinTitles(names));
	}

	// coverage.of_entry (its text): the data of the values of the entry E of the catalog in PERIODS ([[first, last
	// day]]; all its collections without them), e.g. 'COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A
	// (SR))'; of the data of Earth Engine by their ID, their ID and title
	function dataSource(e, periods) {
		if (e.custom) return dataText([e.col], assetTitle(e.col));
		var found = coverageParts(e);
		if (!found) return e.col;
		var inside = e.static ? [] : found.filter(function (p) {
			return (periods || []).some(function (q) { return overlaps(p, q[0], q[1]); });
		});
		return partsText(inside.length ? inside : found);
	}

	// coverage.step_days: the days that each image of the entry E covers (its 'tr')
	function stepDays(e) {
		var tr = String(e.tr || '').trim().toLowerCase();
		var m = /^(\d+)\s*-?\s*days?$/.exec(tr);
		return m ? Number(m[1]) : (STEP_DAYS[tr] || 1);
	}

	// coverage._how_long and coverage._missing: 'its first 15 months have no data', 'its last day has no data'
	function howLong(days) {
		var n = days, unit = 'day';
		if (days >= 730) {
			n = Math.round(days / 365.25);
			unit = 'year';
		} else if (days >= 31) {
			n = Math.round(days / 30.4375);
			unit = 'month';
		}
		return n === 1 ? '1 ' + unit : n + ' ' + unit + 's';
	}

	function missing(which, days) {
		var length = howLong(days), one = length.indexOf('1 ') === 0;
		return 'its ' + which + ' ' + (one ? length.slice(2) : length) + ' ' + (one ? 'has' : 'have') + ' no data';
	}

	// KIND: the class of the warning in coverage.py without «Warning», if its order needs it (inOrder)
	function noteWarning(text, kind) {
		text = LABEL + text;
		if (NOTES.warnings.indexOf(text) < 0) NOTES.warnings.push(text);
		if (kind) KINDS[text] = kind;
		return text;
	}

	// TEXT (null without a warning), of the KIND: for a warning that is not noted (noteWarning), so that inOrder knows it
	function ofKind(text, kind) {
		if (text) KINDS[text] = kind;
		return text;
	}

	// coverage.FIRST and LAST (the names of their classes), and in_order: the warnings TEXTS of a result in the order in which the
	// tools give them: those that may change its conclusion, the others, and the notes about the sensors
	var FIRST = ['Autocorrelation', 'Metric', 'TrendChange', 'CombinedKendall', 'NothingSignificant', 'Breaks', 'ControlFit', 'ControlChange',
		'Placebo', 'ControlBalance', 'ControlPixels', 'ControlFires', 'RecoveryReference', 'AnomalyReference', 'SampleSize', 'LowCoverage',
		'BurnNoData', 'LandcoverMethod', 'LandsatSensors', 'OrbitDrift', 'LandsatHour', 'Tide', 'ValidArea', 'OpenWaterMean', 'LandInRegion', 'PixelFilter'];
	var LAST = ['Landsat7', 'FaultyScenes'];
	var KINDS = {};  // {a warning: its kind}
	function inOrder(texts) {
		function place(text) {
			var i = FIRST.indexOf(KINDS[text]);
			return i >= 0 ? i : FIRST.length + (LAST.indexOf(KINDS[text]) >= 0 ? 1 : 0);
		}
		return texts.map(function (text, i) { return [place(text), i, text]; }).sort(function (a, b) {
			return a[0] - b[0] || a[1] - b[1];
		}).map(function (x) { return x[2]; });
	}

	// coverage.by_zones: from now on, what the checks of each zone of a result find waits in NOTED (the notes of its computation) until
	// zonesDone, which gives one warning of each kind for all of them. NAMES: {the name of a zone in the rows: that in the warnings}
	function byZones(noted, names) {
		noted.zones = Object.keys(names).length < 2 ? null : {names: names, found: []};
	}
	function zonesDone(noted) {
		var zones = noted.zones;
		noted.zones = null;
		if (zones) withNotes(noted, function () { zones.found.forEach(function (f) { f[0](f[1], zones.names); }); });
	}
	// coverage._tell: the warning that WRITE([what was FOUND], the names of the zones or null) writes, now or in zonesDone
	function tell(write, found) {
		if (!NOTES.zones) return write([found], null);
		var mine = NOTES.zones.found.filter(function (f) { return f[0] === write; })[0];
		if (mine) mine[1].push(found); else NOTES.zones.found.push([write, [found]]);
		return null;
	}
	// coverage._some
	function someOf(several, zones) { return several ? (zones ? 'some of the zones' : 'some of the regions') : 'the region'; }
	// coverage._by_zone: {days: {first day: true} of the steps that all the zones of OF ({zone: {first day: true}}) share, or of all of them
	// if they share none, shared: whether they do, text: the sentence with the others of each zone}, the steps written by LABEL
	function byZone(of, label) {
		var zones = Object.keys(of), all = {}, groups = {}, rest = 0;
		zones.forEach(function (z) { Object.keys(of[z]).forEach(function (d) { all[d] = true; }); });
		var shared = Object.keys(all).filter(function (d) { return zones.every(function (z) { return of[z][d]; }); });
		zones.forEach(function (z) {
			var own = Object.keys(of[z]).filter(function (d) { return shared.indexOf(d) < 0; }).sort().join();
			if (own) (groups[own] = groups[own] || []).push(z);
		});
		function first(items) {
			return items.slice(0, PART_NAMED).join(', ') + (items.length > PART_NAMED ? ' and ' + (items.length - PART_NAMED) + ' more' : '');
		}
		var order = Object.keys(groups).sort(function (a, b) { return b.split(',').length - a.split(',').length || (a < b ? -1 : 1); });
		order.slice(PART_NAMED).forEach(function (g) { rest += groups[g].length; });
		var text = order.length ? (shared.length ? 'Also in some zones' : 'By zones') + ': ' + order.slice(0, PART_NAMED).map(function (g) {
			return first(g.split(',').map(label)) + ' in ' + first(groups[g]);
		}).join('; ') + (rest ? '; and others in ' + rest + ' more' : '') + '. ' : '';
		var days = {};
		(shared.length ? shared : Object.keys(all)).forEach(function (d) { days[d] = true; });
		return {days: days, shared: shared.length > 0, text: text};
	}

	// coverage.check: the period of the spec S of a variable of the catalog against the dates of its images, without
	// Earth Engine: an Error if it has no images (it ends before the first, falls in a gap between collections, or
	// begins after TODAY, by default today, whatever the data); else the warnings of its days without data (the period
	// begins before the first image, or ends, or even begins, after the last image of data that ended, and the days it
	// covers), [texts], each also noted for the results panel (notes). Nothing for the fixed layers and the data by
	// their ID. With them, the warning of a variable of Landsat that is not harmonized, if the computation takes its
	// values from Landsat 5 or 7 and from Landsat 8 or 9 (see sensorsWarning), and that of the scenes of Landsat 5 left
	// out (faultyWarning)
	function checkPeriod(s, today) {
		var out = periodDates(s, today), crossed = sensorsWarning(s), stripes = landsat7Warning(s);
		return out.concat([crossed, stripes, faultyWarning(s), notFilledWarning(s)].filter(Boolean));
	}

	// coverage.not_filled_warning: the warning that a part of the period of the spec S has images whose gaps are not filled
	// yet (the ET and the LE of MODIS after the last image of MOD16A2GF: GAP_FILLED), whose values will change; or null
	function notFilledWarning(s) {
		var e = entryOf(s);
		if (e.custom || !GAP_FILLED[e.col] || !s.period) return null;
		var found = coverageParts(e, s.quality), last = found[0][2];
		var after = iso(minDate(addDays(date(last), stepDays(e)), date((Number(last.slice(0, 4)) + 1) + '-01-01')));
		if (windows(s.period, s.season).every(function (w) { return iso(w[2]) <= after; })) return null;
		return noteWarning('The values of ' + e.index + ' (' + e.sensor + ') from ' + after + ' on are provisional: they come ' +
			'from ' + found[1][0] + ', without the gaps left by the clouds filled, and those before from ' + found[0][0] +
			', with them filled, which is made once a year. Their annual value may change by some 5 %, and that of a month by ' +
			'more: do not read a small change there as real.');
	}

	// coverage.landsat7_warning: the warning that the values of the variable of Landsat of the spec S come in part from
	// Landsat 7 after the failure of its scan line corrector (quality landsat7), with stripes without data; or null
	function landsat7Warning(s) {
		var e = entryOf(s), mode = landsat7Mode(s.quality);
		// the steps of 'fill' are not known yet (filled, which warns of them)
		if (!mode || mode === 'fill' || e.custom || e.col !== 'LANDSAT' || e.static || !s.period) return null;
		var wins = windows(s.period, s.season);
		var a = iso(wins[0][1]), b = iso(addDays(wins[wins.length - 1][2], -1));
		var failure = LANDSAT7.slc_failure, after = iso(addDays(date(failure), 1)), used = [];
		(coverageParts(e, s.quality) || []).forEach(function (p) {
			if (p[0] !== LANDSAT7.collection || (p[2] && p[2] <= failure) || !overlaps(p, a, b)) return;
			var from = [p[1] || after, after, a].sort()[2], to = p[2] && p[2] < b ? p[2] : b;
			if (from <= to) used.push(from + ' to ' + to);
		});
		if (!used.length) return null;
		var late = used[used.length - 1].slice(-10), hour = '';
		if (e.index === 'LST' && late > LANDSAT7_LST) {
			var year = Math.min(Number(late.slice(0, 4)), 2023);
			hour = ' In ' + year + ' it passed about ' + (-LANDSAT_HOUR.LE07[year]) + ' minutes earlier than Landsat 8, when the ' +
				'surface has warmed less, so its LST is lower.';
		}
		return noteWarning('Part of the values come from Landsat 7 after the failure of its scan line corrector on ' +
			failure + ' (quality landsat7' + (mode === 'gap' ? ': gap' : '') + '): its images of ' + used.join(', ') +
			' have about ' + Math.round(100 * LANDSAT7.no_data) + ' % of their pixels without data, in stripes that widen ' +
			'towards the edges of the scene, so a step with few images may have no value in those stripes, or show them. ' +
			'Its reflectance is that of ETM+, not that of OLI (Landsat 8 and 9; Roy et al. 2016, ' +
			'https://doi.org/10.1016/j.rse.2015.12.024).' + hour, 'Landsat7');
	}

	// coverage.faulty_warning: the warning that the period of the spec S of a variable of Landsat has days whose scenes of
	// Landsat 5 are left out, as its shutter is in the images (FAULTY; the snow and the albedo keep most of them); or null
	function faultyWarning(s) {
		var e = entryOf(s);
		if (e.custom || e.col !== 'LANDSAT' || e.static || !s.period) return null;
		var wins = windows(s.period, s.season), days = FAULTY['LANDSAT/LT05/C02/T1_L2'].filter(function (d) {
			return wins.some(function (w) { return iso(w[1]) < d[1] && iso(w[2]) > d[0]; });
		});
		if (!days.length) return null;
		var named = days.map(function (d) { return d[0] + ' to ' + iso(addDays(date(d[1]), -1)); }).join(' and ');
		var stripes = 'the shutter of its calibration in them, as two bands of dark stripes ' +
			'(https://www.usgs.gov/landsat-missions/shutter-synchronization-anomalies)';
		return noteWarning(KEEP_SATURATED.indexOf(e.index) >= 0 ? 'Some images of Landsat 5 of ' + named + ' may have ' + stripes +
			'. The variables of the snow and the albedo need every date, so they only leave out those that USGS flags (March to ' +
			'May 2002) and those of 2002-04-05: take the values of those days with care.' :
			'All the images of Landsat 5 of ' + named + ' are left out, also the good ones (not in the variables of the snow nor in ' +
			'the albedo): many of them have ' + stripes + '. Those days only have the images of Landsat 7, so a step with them has ' +
			'fewer images and may have less data: look at its number of images and its coverage.', 'FaultyScenes');
	}

	// coverage.landsat_sensors: the sensors of Landsat whose images are read for the period of the spec S (with its
	// season and quality) of a variable of Landsat: of 'TM/ETM+' (Landsat 5 and 7) and 'OLI' (Landsat 8 and 9); [] for
	// the variables of other data
	function landsatSensors(s) {
		var e = entryOf(s), out = [];
		if (e.custom || e.col !== 'LANDSAT' || e.static || !s.period) return out;
		var wins = windows(s.period, s.season);
		var a = iso(wins[0][1]), b = iso(addDays(wins[wins.length - 1][2], -1));
		(coverageParts(e, s.quality) || []).forEach(function (p) {
			var l = LANDSAT.filter(function (x) { return x[0] === p[0]; })[0];
			var sensor = l ? (l[1] === LANDSAT_89 ? 'OLI' : 'TM/ETM+') : null;
			if (sensor && overlaps(p, a, b) && out.indexOf(sensor) < 0) out.push(sensor);
		});
		return out;
	}

	// coverage.counts: whether the spec S only counts the images or the valid observations of its variable (all its
	// metrics are count, as the image count)
	function countsOnly(s) {
		var m = s.metrics || s.metric, ms = m instanceof Array ? m : [m];
		return ms.length > 0 && ms.every(function (x) { return String(x).trim().toLowerCase() === 'count'; });
	}

	// coverage.unharmonized: the warning that the variable of Landsat of the spec S is not harmonized with its quality
	// (see noHarmonize), for when its values come from Landsat 5 or 7 and from Landsat 8 or 9; null if it is harmonized
	// or is not of Landsat
	function unharmonized(s) {
		var e = entryOf(s);
		if (e.custom || e.col !== 'LANDSAT') return null;
		var why = noHarmonize(e);
		if (!why && harmonize(s.quality)) return null;
		var cause = why ? 'It cannot be harmonized: ' + why + '.' :
			'Its harmonization, on by default, is off (quality harmonize: false).';
		return e.index + ' (' + e.sensor + ') is not harmonized between Landsat 5 and 7 (TM, ETM+) and Landsat 8 and 9 ' +
			'(OLI), and its values come from both: each sensor sees the same surface a little differently, so part of a ' +
			'change or a trend may come from the change of sensor (Landsat 8 began in 2013), not from the surface. ' + cause;
	}

	// coverage.sensors_warning: the warning of a variable of Landsat that is not harmonized (unharmonized), if the
	// computation takes its values from Landsat 5 or 7 and from Landsat 8 or 9: in the period of the spec S (it crosses
	// 2013), or in it and in another period of the same computation (NOTES.landsat: a comparison of a period before 2013
	// with one after); noted for the results panel, once; null if not, nor for the counts of images (countsOnly)
	function sensorsWarning(s) {
		var text = countsOnly(s) ? null : unharmonized(s);
		var seen = text ? landsatSensors(s) : [];
		if (!seen.length) return null;
		var notes = NOTES.landsat || (NOTES.landsat = {});
		var mine = notes[LABEL + text] || (notes[LABEL + text] = []);
		seen.forEach(function (x) { if (mine.indexOf(x) < 0) mine.push(x); });
		return mine.length > 1 ? noteWarning(text, 'LandsatSensors') : null;
	}

	// catalog.SUMMED and is_summed: the variables whose sum is a total, for which the panel offers the metric Sum
	var SUMMED = ['ET', 'PRECIP', 'PET', 'AET', 'CWD'];
	function isSummed(e) { return !e.custom && SUMMED.indexOf(e.index) >= 0; }
	// coverage.is_sum: whether the METRIC is a total of the days of a step, the sum of the images or the snow cover days
	function isTotal(metric) {
		return String(metric).trim().toLowerCase() === 'sum' || isDays(metric);
	}

	// coverage._step_names
	function stepNames(list) {
		return list.slice(0, 4).map(function (st) { return st[0] + ' to ' + iso(addDays(date(st[1]), -1)); }).join(', ') +
			(list.length > 4 ? ' and others' : '');
	}

	// coverage.WHOLE_SUM: a sum with a smaller fraction of its images on each pixel is incomplete (markPartial)
	var WHOLE_SUM = 0.95;
	var FILTERED_ADVICE = ' Use the mean, or turn the filters off if the images are good without them.';

	// variable.filtered_sum: the pixel filters ([names]) that take images out of the sum of the spec S, which is then lower
	// than the total; [] for the other metrics and the data without pixel filters
	function filteredSum(s) {
		var e = entryOf(s);
		if (String(s.metric).trim().toLowerCase() !== 'sum' || e.custom || isStatic(s)) return [];
		var on = filters(e, s.quality), fixed = !fixedFilters(e) && on.water && waterPermanent(s.quality);
		var out = FILTERS.filter(function (f) { return on[f] && !(f === 'water' && fixed); });
		if (snowNdsiOf(e, s.quality) !== null && out.indexOf('snow') < 0) out.push('snow');
		if (viewZenithOf(e, s.quality) !== null) out.push('view_zenith');
		var scene = withQuality(s.quality).scene_clouds;  // whole scenes
		if (SCENE_CLOUDS[e.sensor] && !fixedFilters(e) && scene !== null && Number(scene) < 100) out.push('scene_clouds');
		return out;
	}

	// coverage._filters_text
	function filtersText(s) {
		var on = filteredSum(withMetric(s, 'sum')).map(function (f) {
			return {view_zenith: 'view zenith angle', scene_clouds: 'clouds of the scene'}[f] || f;
		});
		return 'the pixel filter' + (on.length > 1 ? 's' : '') + ' (' + on.join(', ') + ')';
	}

	// coverage.filtered_warning: warn that a map of the sum of the spec S adds only the images that its pixel filters leave
	// on each pixel, or, with LEFT_OUT, that each pixel is without the steps with less than WHOLE_SUM of them
	function filteredWarning(s, leftOut) {
		if (!filteredSum(s).length) return null;
		var e = entryOf(s), name = e.index + ' (' + e.sensor + ')';
		return noteWarning(leftOut ? 'The sum of ' + name + ' leaves out, on each pixel, the steps in which ' + filtersText(s) +
			' removed more than ' + Math.round((1 - WHOLE_SUM) * 100) + '% of the images: a pixel without enough steps left has no ' +
			'value.' + FILTERED_ADVICE :
			'The sum of ' + name + ' adds only the images that ' + filtersText(s) + ' left on each pixel, so it is lower than ' +
			'the total where more were removed.' + FILTERED_ADVICE);
	}

	// coverage.WHOLE_IMAGES: another metric with a smaller fraction of the images of its step has a gap (thin)
	var WHOLE_IMAGES = 0.8;
	var CUT_DAYS = 5;  // the days that a period takes from a year to leave its mean out (coverage.CUT_DAYS)
	var ALL_IMAGES = 1e9;  // coverage.ALL_IMAGES: more images than a step has
	// coverage.IRREGULAR: the sensors, and the collection of swaths, whose number of images changes with the satellites in
	// orbit, the latitude and the clouds
	var LATE = 180;  // coverage.LATE: days: the images of a step that ended before are not expected any more
	var IRREGULAR = ['Landsat', 'Sentinel-2', 'ECOSTRESS', 'MODIS/061/MCD19A2_GRANULES'];

	// coverage.dates_of_images: how many images the collection of the spec S should have between START and END (END
	// excluded), from its calendar; null without a known one
	function datesOfImages(s, start, end) {
		var e = calendarEntry(s);
		if (!e || e.static || IRREGULAR.indexOf(e.sensor) >= 0 || IRREGULAR.indexOf(e.col) >= 0) return null;
		var a = date(start), n = Math.round((date(end) - a) / 86400000), k, count = 0;
		var tr = String(e.tr || '').trim().toLowerCase();
		if (tr === 'monthly') {
			for (k = 0; k < n; k++) if (addDays(a, k).getUTCDate() === 1) count++;
			return count;
		}
		var every = stepDays(e);
		if (tr !== 'daily' && [4, 8, 16].indexOf(every) < 0) return null;
		function yearDay(d) { return Math.round((d - ymd(d.getUTCFullYear(), 1, 1)) / 86400000); }
		var found = coverageParts(e), first = found ? datesOf(found)[0] : null;
		var phase = first ? yearDay(date(first)) % every : 0, several = sumDays(s) || 1;
		for (k = 1 - several; k < n; k++) {
			var d = addDays(a, k), until = minDate(addDays(d, several), ymd(d.getUTCFullYear() + 1, 1, 1));
			if (yearDay(d) % every === phase && until > a) count++;
		}
		return count;
	}

	function wholeShare(s) {
		return String(s.metric).trim().toLowerCase() === 'sum' ? WHOLE_SUM : WHOLE_IMAGES;
	}

	// The day after TODAY (ISO; default: that of the computer)
	function afterToday(today) { return iso(addDays(date(today || iso(new Date())), 1)); }

	// coverage.least_images: the fewest images with which the step from START to END (END excluded) of the spec S has no
	// gap; null if it has no known calendar, and for a count and the days of a single image
	function leastImages(s, start, end, today) {
		if (countsOnly(s)) return null;
		var after = afterToday(today), n = start < after ? datesOfImages(s, start, end < after ? end : after) : null;
		if (!n) return null;
		var least = Math.ceil(n * wholeShare(s) - 1e-9);
		return n > 2 && wholeShare(s) === WHOLE_IMAGES ? Math.min(least, n - 1) : least;
	}

	// coverage._calendar_entry: the variable of the catalog whose calendar the spec S has (its own or, for a collection
	// given by its ID, the first one of that collection), or null
	function calendarEntry(s) {
		var e = entryOf(s);
		if (!e.custom) return e;
		return CATALOG.variables.filter(function (v) { return v.col === e.col && !v.static; })[0] || null;
	}

	// coverage.in_dates: whether the step from START to END (END excluded) of the spec S has some day in the dates of its data
	function inDates(s, start, end, today) {
		var e = calendarEntry(s), d = e ? daysWithData(s, today, e) : [null, null, null];
		if (!d[1]) return true;
		var last = iso(addDays(date(end), -1));
		return start <= d[2] && last >= d[1] && (e.col !== 'LANDSAT' ||
			d[0].some(function (p) { return overlaps(p, start, last); }));
	}

	// coverage._days_seen: [the days between START and END in the dates of the data of the spec S, all its days until
	// TODAY] for those whose number of images says nothing (IRREGULAR), or null for other data
	function daysSeen(s, start, end, today) {
		var e = calendarEntry(s);
		if (!e || e.static || countsOnly(s) || (IRREGULAR.indexOf(e.sensor) < 0 && IRREGULAR.indexOf(e.col) < 0) ||
			(stepDays(e) || 1) > 31) return null;
		var after = afterToday(today), found = coverageParts(e, s.quality) || [], a = date(start), seen = 0;
		var n = Math.max(0, Math.round((date(end < after ? end : after) - a) / 86400000));
		for (var k = 0; k < n; k++) {
			var d = iso(addDays(a, k));
			if (found.some(function (p) { return overlaps(p, d, d); })) seen++;
		}
		return [seen, n];
	}

	// coverage.thin: the STEPS of the spec S with a gap of its collection: [[first day, day after the last, text]], those
	// with fewer images (IMAGES: {first day: how many}) than leastImages, or with fewer days in the dates of the data without
	// a regular calendar (daysSeen); those without any image, only inside the data
	function thin(s, steps, images, today) {
		var out = [], after = afterToday(today), late = iso(addDays(date(after), -1 - LATE));
		var some = Object.keys(images || {}).filter(function (a) { return images[a]; }).sort().pop() || '';
		steps.forEach(function (st) {
			var n = (images || {})[st[0]], least = leastImages(s, st[0], st[1], today);
			var inside = inDates(s, st[0], st[1], today);
			if (n === 0 && !((inside || between(s, st[0], today)) && (st[0] < some || st[1] <= late))) return;
			if (n === 0 && inside && !least && !countsOnly(s)) {
				out.push([st[0], st[1], NO_IMAGES]);
				return;
			}
			if (n !== null && n !== undefined && least && n < least) {
				out.push([st[0], st[1], n + ' of its ' + datesOfImages(s, st[0], st[1] < after ? st[1] : after) + ' images']);
				return;
			}
			var days = daysSeen(s, st[0], st[1], today);
			if (days && days[1] && days[0] < wholeShare(s) * days[1] && (days[0] || between(s, st[0], today))) {
				out.push([st[0], st[1], days[0] + ' of its ' + days[1] + ' days']);
			}
		});
		return out;
	}

	var NO_IMAGES = '0 images over the region';  // coverage.NO_IMAGES: what thin says of a step without any
	var MANY_STEPS = 8;  // coverage.MANY_STEPS: the steps without images that a warning names

	// coverage._fill_advice: what to try for the STEPS of Landsat seen in part or not at all, after 2003
	function fillAdvice(s, steps) {
		var e = entryOf(s);
		if (e.custom || e.col !== 'LANDSAT' || landsat7(s.quality) || !fillable(e, steps).length) return '';
		return ' The images of Landsat 7 may fill them: ' + FILL_ON + '.';
	}
	// coverage.FILL_ON: how to ask for quality landsat7 'fill' in the tools with a window, and in code
	var FILL_ON = "check 'Also Landsat 7 after 2003', only in the steps that the others see in part (QGIS plugin, Earth Engine app); in code, " +
		'quality landsat7: "fill" (command line: --landsat7-fill)';

	// coverage.fillable: those of STEPS of the variable of Landsat E that quality landsat7 'fill' may fill: after the failure
	// of the scan line corrector and until the last image of Landsat 7, or, for the LST, until the end of LANDSAT7_LST (unless
	// EVERY)
	function fillable(e, steps, every) {
		return steps.filter(function (st) {
			return st[1] > LANDSAT7.slc_failure && st[0] <= LANDSAT7_LAST &&
				(every || e.index !== 'LST' || iso(addDays(date(st[1]), -1)) <= LANDSAT7_LST);
		});
	}

	// coverage._between: whether START is after the first image of the spec S and not after the last one
	function between(s, start, today) {
		var d = daysWithData(s, today, calendarEntry(s));
		return Boolean(d[1]) && d[1] < start && start <= d[2];
	}

	// coverage.least_of_map: the fewest images with which a map takes the year or the month from START to END of the spec S
	function leastOfMap(s, start, end) {
		return thin(s, [[start, end]]).length ? ALL_IMAGES : leastImages(s, start, end);
	}

	// coverage._name_of: the variable of the entry E in a warning: 'Chl-a (Modis)', or the ID and the band
	function dataName(e) { return e.custom ? entryName(e) : e.index + ' (' + e.sensor + ')'; }

	// coverage.GAP_ADVICE: what thinWarning says of the steps, by its LEFT_OUT
	var GAP_ADVICE = {'true': ': it is left out.', 'false': ': do not compare it with the others.',
		map: ': the map takes it with the others.', period: ': the period has fewer images of that time of the year, so a ' +
			'part of the difference may be of the season.'};

	// coverage.thin_warning: warn of the steps FOUND (thin) of the spec S, LEFT_OUT of the analysis (true) or not (false),
	// or in a map of the mean of the steps ('map') or of all the images of two periods ('period')
	function thinWarning(s, found, leftOut) {
		if (!found.length) return null;
		return found.length ? tell(gapWarning, {s: s, found: found, leftOut: leftOut}) : null;
	}
	// coverage._gap_warning: EACH and ZONES as in tell
	function gapWarning(each, zones) {
		var s = each[0].s, leftOut = each[0].leftOut, found = [], had = {};
		each.forEach(function (x) {
			x.found.forEach(function (st) { if (!had[st[0]]) { had[st[0]] = true; found.push(st); } });
		});
		var sorted = found.slice().sort(function (a, b) { return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0; });
		function named(of) {
			return of.slice(0, 4).map(function (st) { return stepNames([st]) + ' (' + st[2] + ')'; }).join(', ') +
				(of.length > 4 ? ' and others' : '');
		}
		var metric = String(s.metric).trim().toLowerCase(), name = dataName(entryOf(s));
		var what = isDays(metric) || isMelt(metric) ? name : 'The ' + metric + ' of ' + name;
		// without any image, so without a value to compare: none over the region, or none of the collection on those dates
		var local = sorted.filter(function (st) { return st[2] === NO_IMAGES; });
		var none = sorted.filter(function (st) { return st[2].indexOf('0 of') === 0; }), text = null;
		var steps = sorted.filter(function (st) { return local.indexOf(st) < 0 && none.indexOf(st) < 0; });
		if (local.length) {
			var many = local.length > 1;
			var whole = !zones || (each.length === Object.keys(zones).length && each.every(function (x) {
				return local.every(function (st) { return x.found.some(function (y) { return y[0] === st[0] && y[2] === NO_IMAGES; }); });
			}));
			text = noteWarning(name + ' has no images over ' + (!zones ? 'the region' : whole ? 'every zone' : 'some of the zones') + ' in ' + local.length + ' step' + (many ? 's' : '') +
				', which ' + (many ? 'have' : 'has') + ' no value: ' + local.slice(0, MANY_STEPS).map(function (st) {
					return stepNames([st]);
				}).join(', ') + (local.length > MANY_STEPS ? ' and ' + (local.length - MANY_STEPS) + ' more' : '') + '.' +
				fillAdvice(s, local));
		}
		if (none.length) {
			text = noteWarning(what + ' over ' + named(none) + ' has no value: the collection has no images on those dates.' +
				fillAdvice(s, none));
		}
		if (!steps.length) return text;
		return noteWarning(what + ' over ' + named(steps) +
			' misses a part of its images: the collection has none on those dates, ' + (metric === 'sum' ?
			'so it is lower than the total' : 'so its value is that of the other days, maybe of another season') +
			GAP_ADVICE[String(leftOut || false)]);
	}

	// variable.step_sizes: ee.List of the number of images of the spec S over REGION (ee.Geometry, also that of a feature inside
	// a map of Earth Engine) in each of STEPS, as the n_images of a series: in their own collection, that of REGION, since that
	// of several regions together has the images of all of them, and from the dates of its images, asked once
	var NO_TIME = -1e15;  // milliseconds since 1970, long before every image: Earth Engine has no empty arrays
	function stepSizes(s, region, steps) {
		if (!steps.length) return ee.List([]);  // e.g. the years of a period that cuts all of them
		var plain = {}, several = sumDays(s);
		for (var k in s) plain[k] = s[k];
		plain.where = null;
		var firsts = steps.map(function (st) { return st[0]; }).sort(), lasts = steps.map(function (st) { return st[1]; }).sort();
		// images of several days: from those that begin before the step (sharing)
		var first = several ? iso(addDays(asDate(firsts[0]), 1 - several)) : firsts[0];
		var col = collection(plain, region).filterDate(first, lasts[lasts.length - 1]);
		function times(name) { return ee.Array(ee.List([NO_TIME]).cat(col.aggregate_array(name))); }
		var start = times('system:time_start'), end = several ? times('until') : null;
		return ee.List(steps.map(function (st) {
			var a = ee.Date(st[0]).millis(), b = ee.Date(st[1]).millis();
			return (several ? end.gt(a) : start.gte(a)).and(start.lt(b)).reduce(ee.Reducer.sum(), [0]).get([0]).toInt();
		}));
	}

	// variable.region_counts: stepSizes of each feature of REGIONS (an ee.FeatureCollection) apart, in their order, to evaluate:
	// DONE([{first day: images}], error)
	function regionCounts(s, regions, steps, done) {
		regions.map(function (f) { return ee.Feature(null, {n: stepSizes(s, ee.Feature(f).geometry(), steps)}); })
			.evaluate(function (fc, error) {
				if (error) return done(null, error);
				done(fc.features.map(function (f) {
					var out = {};
					steps.forEach(function (st, i) { out[st[0]] = f.properties.n[i]; });
					return out;
				}));
			});
	}

	// services._gaps, for a map, which has no rows with their images: notes the warning of the STEPS of the spec S with a
	// gap of the collection or without any image over REGION, then calls DONE with them ([[first day, day after the last,
	// text]]). It asks Earth Engine for the number of images of each one, for the variables of the catalog and the data by
	// their ID whose calendar is known
	function gapsOf(s, region, steps, leftOut, done) {
		knownFill(s, region, steps);  // quality landsat7 'fill': of these steps, on the pixels of where (stepSizes has none)
		var noted = NOTES;
		function end(images) {
			withNotes(noted, function () {
				var found = thin(s, steps, images);
				thinWarning(s, found, leftOut);
				var left = found.map(function (st) { return st[0]; });
				daysOfMap(s, region, steps.filter(function (st) { return left.indexOf(st[0]) < 0; }), leftOut, function () { done(found); });
			});
		}
		var e = entryOf(s);
		if ((e.custom || countsOnly(s) || isStatic(s)) && !steps.some(function (st) { return leastImages(s, st[0], st[1]); })) {
			return end(null);
		}
		stepSizes(s, region, steps).evaluate(function (counts, error) {
			var images = {};
			if (counts) steps.forEach(function (st, i) { images[st[0]] = counts[i]; });
			end(counts ? images : null);  // the map leaves them out anyway
		});
	}

	// services._days_of_map: notes the warning of the years or seasons of STEPS of a map of S over REGION with data on a part of
	// their days (daysInPart), which the map takes, and calls DONE
	function daysOfMap(s, region, steps, leftOut, done) {
		if (!seesDays(s, steps)) return done();
		var noted = NOTES, regions = ee.FeatureCollection([ee.Feature(region, {name: 'the region'})]);
		regionInfo(regions).evaluate(function (info, error) {
			if (error || !info || !info.centroid) return done();
			datesWithData(s, regions, steps, null, regionCrs(info), info.area, function (seen) {
				withNotes(noted, function () {
					daysInPart(s, Object.keys(seen).map(function (k) { return {region: 'the region', date: k.split('|').pop(), value: 1, seen: seen[k]}; }),
						steps, 'annual', leftOut);
				});
				done();
			});
		});
	}

	// services._compared_gaps, for the map of a comparison: notes the warnings of the years (or months, with TEMPORAL) with a
	// gap of the collection of its periods SPECS (after wholePeriod), left out except with TEMPORAL 'period', then calls
	// DONE with null and the first days of those of each period, or with the error of a period that has no other ones (or
	// fewer than LEAST years, that of the reference of a z)
	function comparedGaps(specs, region, temporal, done, least) {
		var whole = Boolean(temporal) && temporal !== 'period', outs = [];
		function next(i) {
			if (i === specs.length) return done(null, outs);
			var s = specs[i];
			if (!s.period || isStatic(s)) return next(i + 1);
			var steps = seriesBins(s, whole ? temporal : 'annual');
			gapsOf(s, region, steps, whole || 'period', function (left) {
				var starts = left.map(function (st) { return st[0]; });
				var rest = steps.filter(function (st) { return inDates(s, st[0], st[1]) && starts.indexOf(st[0]) < 0; });
				outs.push(starts);
				var e = entryOf(s);
				if (whole && left.length && rest.length && rest.length < (i ? 1 : least || 1)) {
					return done(new Error('the period ' + s.period[0] + ' to ' + s.period[1] + ' of ' + dataName(e) +
						' has ' + rest.length + ' years without a gap of the collection, and the standardized anomaly needs at least ' +
						least + ' in the reference: choose a longer period, or a season without the gap'));
				}
				if (!whole || !left.length || rest.length) return next(i + 1);
				done(new Error('the period ' + s.period[0] + ' to ' + s.period[1] + ' of ' + dataName(e) + ' has no ' +
					'year or month with at least ' + Math.round(100 * wholeShare(s)) + '% of its images (a gap of the collection): ' +
					'choose another period, or a season without the gap'));
			});
		}
		next(0);
	}

	// coverage._sum_in_part: the warning of the sums of a part of the images (markPartial): EACH and ZONES as in tell
	function sumInPart(each, zones) {
		var s = each[0].s, e = entryOf(s), by = {};
		each.forEach(function (x) { x.steps.forEach(function (st) { by[st[0]] = st; }); });
		var steps = Object.keys(by).sort().map(function (d) { return by[d]; });
		var some = each[0].some, low = {};
		if (zones) {
			each.forEach(function (x) { x.low.forEach(function (r) { if (zones[r[0]]) low[r.join('|')] = true; }); });
			some = Object.keys(low).length < Object.keys(zones).length * steps.length;
		}
		noteWarning('The sum of ' + e.index + ' (' + e.sensor + ') over ' + stepNames(steps) + ' adds only a part of its images' +
			(some ? (zones ? ' in some zones' : ' in some regions') : '') + ' (' +
			Math.round(100 * Math.min.apply(null, each.map(function (x) { return x.least; }))) + '% of those of each pixel ' +
			'in the lowest): ' + filtersText(s) + ' removed the others, so it is lower than the total' +
			(each[0].leftOut ? ': it is left out.' : ': do not read it as a decrease.') + FILTERED_ADVICE);
	}

	// coverage.mark_partial: the ROWS of a series of the spec S over STEPS with partial (1) in those that are incomplete:
	// the steps LEFT ([[first day, day after the last]], of partialSums), those with a gap of the collection (thin, from
	// their n_images) and those whose pixel filters leave less than WHOLE_SUM of the images of the sum (observed, see
	// seriesTable), which a warning names; with LEFT_OUT (the anomalies, the recovery, the trends and the comparisons),
	// without their value
	function markPartial(s, rows, steps, left, leftOut, today) {
		var starts = {}, images = {}, without = {};  // {first day: images}, those of the region with the most
		(left || []).forEach(function (st) { starts[st[0]] = true; });
		function day(r) { return String(r.date).slice(0, 10); }
		function none(v) { return v === null || v === undefined; }
		rows.forEach(function (r) {  // of the steps with a value, and of the others
			var those = none(r.value) ? without : images;
			if (!none(r.n_images)) those[day(r)] = Math.max(those[day(r)] || 0, r.n_images);
		});
		Object.keys(without).forEach(function (d) {  // without any image in any region
			if (!without[d] && !images.hasOwnProperty(d)) images[d] = 0;
		});
		var gaps = thin(s, steps.filter(function (st) { return images.hasOwnProperty(st[0]) && !starts[st[0]]; }), images, today);
		thinWarning(s, gaps, leftOut);
		gaps.forEach(function (st) { if (images[st[0]]) starts[st[0]] = true; });  // without images, no point to mark
		var low = rows.filter(function (r) {
			return !none(r.observed) && r.observed < WHOLE_SUM && !starts[day(r)] && !none(r.value);
		});
		if (low.length) {
			var dates = {}, all = {}, mine = {};
			low.forEach(function (r) { dates[day(r)] = true; mine[r.region + '|' + day(r)] = true; });
			rows.forEach(function (r) { if (dates[day(r)]) all[r.region + '|' + day(r)] = true; });
			tell(sumInPart, {s: s, steps: steps.filter(function (st) { return dates[st[0]]; }), some: Object.keys(mine).length < Object.keys(all).length,
				low: low.map(function (r) { return [r.region, day(r)]; }),
				least: Math.min.apply(null, low.map(function (r) { return r.observed; })), leftOut: leftOut});
		}
		return rows.map(function (r) {
			if (!starts[day(r)] && low.indexOf(r) < 0) return r;
			var o = {};
			for (var k in r) o[k] = r[k];
			o.partial = 1;
			if (leftOut) o.value = null;
			return o;
		});
	}

	// coverage.partial_sums: the STEPS ([[first day, day after the last]], ISO) of the total METRIC (isTotal) of the spec
	// S with data in only a part of their days (the images start or end inside the step, it is not over yet, or the period
	// cuts its season, month or 16 days: wholeStart, wholeEnd): a sum is
	// lower than that of a whole step, and the snow cover days come only from that part. A warning
	// names them, noted for the results panel (LEFT_OUT: they are left out of the anomalies, the recovery, the trends and
	// the comparisons), and the snow melt-out day of a season without its end. The mean of the SCF of a month or 16 days has only the warning. With STEP 'annual',
	// the years or seasons that the period cuts or that are not over (cutYears) are in the answer in every metric. Nothing for the data by
	// their ID, whose dates it does not have
	// NAMED: a list that gets every step that a warning names, whose points the charts draw hollow (partial)
	function partialSums(s, steps, metric, leftOut, today, step, named) {
		var e = entryOf(s), total = isTotal(metric), days = isDays(metric), melt = isMelt(metric);
		var seasonal = total || melt || (e.index === 'SCF' && !e.custom && String(metric).trim().toLowerCase() === 'mean');
		if (!seasonal && step !== 'annual') return [];
		var data = daysWithData(s, today), found = data[0], first = data[1], stop = data[2];
		if (!first) return [];
		var name = e.index + ' (' + e.sensor + ')';
		var lastDay = function (st) { return iso(addDays(date(st[1]), -1)); };
		var yearly = isYearly(e);  // the GPP and the NPP: the value of 1 January is that of the whole year
		var whole = function (st) {
			return [yearly || melt ? st[0] : wholeStart(s, steps, step, st), wholeEnd(s, steps, step, st)];
		};
		var names = stepNames;
		var seen = steps.filter(function (st) { return st[0] <= stop && st[1] > first; });
		var cut = yearly || steps.length < 2 ? [] : cutYears(s, seen, step, metric, first, stop, today);
		var means = [];  // the seasons cut, whose mean is that of another season
		if (s.season && s.season.length) {
			means = cut;
			cut = [];
		}
		var byData = seen.filter(function (st) { return (whole(st)[0] < first && !melt) || lastDay(whole(st)) > stop; });
		var short = byData.filter(function (st) {
			return seasonal && (total || melt || (cut.indexOf(st) < 0 && means.indexOf(st) < 0));
		});
		var meansShort = means.filter(function (st) { return byData.indexOf(st) >= 0; });
		var meansCut = means.filter(function (st) { return byData.indexOf(st) < 0; });
		cut = cut.filter(function (st) { return short.indexOf(st) < 0; });
		var monthly = String(e.tr || '').trim().toLowerCase() === 'monthly';  // the image of a month, of its day 1
		var ofPeriod = function (st) { return monthly ? withItsMonths(st, whole(st)) : whole(st); };
		var parts = yearly || !seasonal ? [] : seen.filter(function (st) {  // by the period: the first or the last one
			var w = ofPeriod(st);
			return short.indexOf(st) < 0 && (w[0] !== st[0] || w[1] !== st[1]);
		});
		if (step === 'annual' && !total && !melt && steps.length > 1) parts = [];  // of the SCF, nothing for a few days less
		var out = seen.filter(function (st) { return short.indexOf(st) >= 0 || parts.indexOf(st) >= 0; });
		if (short.length) {
			var what = names(short.map(whole)) + ' has only a part of its days with data of ' + partsText(found);
			if (melt) {
				noteWarning(name + ' over ' + what + ', and its snow melt-out day is that of the snow seen until then' +
					(leftOut ? ': it is left out.' : ': do not read it as a change.'));
			} else if (!total) {
				noteWarning(name + ' over ' + what + ', and the snow changes along the year: do not compare its mean with ' +
					'that of a whole step.');
			} else if (!days) {
				noteWarning('The sum of ' + name + ' over ' + what + ', so it is lower than that of the whole step' +
					(leftOut ? ': it is left out.' : ': do not read it as a decrease.'));
			} else {
				noteWarning(name + ' over ' + what + ', and its snow cover days come only from that part' +
					(leftOut ? ': it is left out.' : ': do not read it as a change.'));
			}
		}
		if (parts.length) noteWarning(cutText(name, total, metric, parts, ofPeriod, leftOut));
		if (meansShort.length) {
			noteWarning(name + ' over ' + names(meansShort.map(whole)) + ' has only a part of its days with data of ' +
				partsText(found) + ', and its value comes only from that part: ' +
				(leftOut ? 'it is left out.' : 'do not compare it with that of a whole season.'));
		}
		if (meansCut.length) noteWarning(cutText(name, total, metric, meansCut, ofPeriod, leftOut, true));
		if (cut.length) {
			var many = cut.length > 1, next = iso(addDays(date(stop), 1));
			noteWarning('The period has only a part of ' + (many ? 'some years' : 'a year') + ' of ' +
				(total && !days ? 'the sum of ' : '') + name + ' (' +
				names(cut.map(function (st) { return [st[0], st[1] < next ? st[1] : next]; })) + '): ' +
				(leftOut ? (many ? 'they are' : 'it is') + ' left out' :
					'do not compare ' + (many ? 'their values' : 'its value') + ' with those of whole years') +
				'. Choose a period of whole years, or a season with the same months of every year.');
		}
		if (named) out.concat(cut, means).forEach(function (st) { named.push(st); });
		return seen.filter(function (st) {
			return cut.indexOf(st) >= 0 || means.indexOf(st) >= 0 || (out.indexOf(st) >= 0 && (total || melt));
		});
	}

	// coverage._with_its_months: WHOLE of the step ST of data with an image a month, of its day 1 and with the value of the
	// whole month, or that of ST on the side where the period leaves no day 1 out: until 15 May, May is whole
	function withItsMonths(st, whole) {
		function months(a, b) {
			for (var d = date(a); iso(d) < b; d = addDays(d, 1)) if (d.getUTCDate() === 1) return true;
			return false;
		}
		return [months(whole[0], st[0]) ? whole[0] : st[0], months(st[1], whole[1]) ? whole[1] : st[1]];
	}

	// coverage._cut_text: the warning of the STEPS (one or two: the first and the last) of the variable NAME that the period
	// cuts, WHOLE (a function) of each one, with the period that has them whole
	function cutText(name, total, metric, steps, whole, leftOut, season) {
		var names = [], advice = [];
		function before(day) { return iso(addDays(date(day), -1)); }
		steps.forEach(function (st) {
			var w = whole(st), seen = [];
			if (w[0] < st[0]) {
				seen.push('from ' + st[0]);
				advice.push('start the period on ' + w[0]);
			}
			if (w[1] > st[1]) {
				seen.push('until ' + before(st[1]));
				advice.push('end the period on ' + before(w[1]));
			}
			names.push(w[0] + ' to ' + before(w[1]) + ' (only ' + seen.join(' ') + ')');
		});
		var many = steps.length > 1, it = many ? 'they are' : 'it is', them = many ? 'them' : 'it', end;
		if (isMelt(metric)) {
			end = 'so the snow melt-out day of ' + name + ' is that of the snow seen until then: ' +
				(leftOut ? it + ' left out' : 'do not read ' + them + ' as a change');
		} else if (season) {
			end = 'so the value of ' + name + ' comes only from that part: ' +
				(leftOut ? it + ' left out' : 'do not compare ' + them + ' with a whole season');
		} else if (!total) {
			end = 'and the snow changes along the year: do not compare the mean of ' + name + ' over ' + them +
				' with that of a whole step';
		} else if (isDays(metric)) {
			end = 'so the snow cover days of ' + name + ' come only from that part: ' +
				(leftOut ? it + ' left out' : 'do not read ' + them + ' as a change');
		} else {
			end = 'so the sum of ' + name + ' is lower than that of the whole step: ' +
				(leftOut ? it + ' left out' : 'do not read ' + them + ' as a decrease');
		}
		return 'The period has only a part of ' + names.join(' and of ') + ', ' + end + '. To have ' + them + ' whole, ' +
			advice.join(' and ') + '.';
	}

	// coverage._days_with_data: [the data of the spec S, their first day, their last day until TODAY]
	function daysWithData(s, today, calendar) {
		var e = calendar || entryOf(s), found = e.static || e.custom ? null : coverageParts(e, s.quality);
		var dates = found ? datesOf(found) : [], stop = today || iso(new Date());
		if (!dates[0]) return [found, null, null];
		if (dates[1]) {
			var covered = iso(addDays(date(dates[1]), stepDays(e) - 1));
			if (covered < stop) stop = covered;
		}
		return [found, dates[0], stop];
	}

	// coverage.whole_end: the day after the last one of the whole step ST of STEPS: that of its season, month or 16 days
	// when the period of the spec S ends inside it. Without a season, neither for an annual STEP nor for a single step
	function wholeEnd(s, steps, step, st) {
		var season = s.season && s.season.length ? s.season : null;
		if (!step || st[1] !== iso(addDays(date(s.period[1]), 1)) ||
			(!season && (step === 'annual' || steps.length < 2))) return st[1];
		if (step === '16-day' && fromJanuary(s, steps)) {
			var last = partOf16(st[0], season)[1];
			return last > st[1] ? last : st[1];
		}
		var win = windows([st[0], iso(addDays(date(st[0]), 366))], season)[0];
		var end = iso(step === 'annual' ? win[2] : bins(win, step)[0][2]);
		return end > st[1] ? end : st[1];
	}

	// coverage._from_january: whether the 16 days of STEPS count from 1 January (seasonalBins), and not from the first day of
	// the period, or of the season of each year (seriesBins)
	function fromJanuary(s, steps) {
		var has = {};
		seasonalBins(s, '16-day').forEach(function (b) { has[b[2] + ',' + b[3]] = true; });
		return steps.every(function (st) { return has[st[0] + ',' + st[1]]; });
	}

	// coverage._part_of_16: the 16 days of the year (seasonalBins) with DAY, within its year and SEASON
	function partOf16(day, season) {
		var d = date(day), before = windows([iso(addDays(d, -366)), day], season), y = d.getUTCFullYear();
		var end = windows([day, iso(addDays(d, 366))], season)[0][2];
		var sp = partSpan('16-day', Math.floor(Math.round((d - ymd(y, 1, 1)) / 86400000) / 16) + 1, y);
		return [iso(maxDate(sp[0], before[before.length - 1][1])), iso(minDate(sp[1], end))];
	}

	// coverage.whole_start: the first day of the whole step ST of STEPS, when the period of the spec S starts inside it: that
	// of its season, its month or, in the trends (16 days from 1 January), its 16 days
	function wholeStart(s, steps, step, st) {
		var season = s.season && s.season.length ? s.season : null, a = st[0];
		if (!step || !s.period || a !== String(s.period[0]).slice(0, 10) ||
			(!season && (step === 'annual' || steps.length < 2))) return a;
		if (step === '16-day') return fromJanuary(s, steps) ? partOf16(a, season)[0] : a;
		var wins = windows([iso(addDays(date(a), -366)), a], season), begin = iso(wins[wins.length - 1][1]);
		var other = step === 'monthly' ? a.slice(0, 8) + '01' : begin;
		return other > begin ? other : begin;
	}

	// services._whole and coverage.whole_period: the spec S of a period of a comparison in the aggregation TEMPORAL,
	// without the first and the last steps that partialSums leaves out, on the same pixels (where). The sum of all the
	// images of a period, and the mean of the SCF, only have the warnings
	function wholePeriod(s, temporal, today) {
		if (isStatic(s) || !s.period) return s;
		if (temporal !== 'period') {  // nor those with a gap, nor, on each pixel, the sums without all their images
			var same = s;
			s = {whole: true};
			for (var key in same) s[key] = same[key];
		}
		var season = s.season && s.season.length ? s.season : null, step = temporal, steps;
		if (temporal === 'period') {
			step = season ? 'annual' : null;
			if (!isDays(s.metric) && !isMelt(s.metric)) {
				if (!isTotal(s.metric) && entryOf(s).index !== 'SCF') return s;  // the other means only by years or seasons
				partialSums(s, windows(s.period, season).map(function (w) { return [iso(w[1]), iso(w[2])]; }), s.metric,
					false, today, step);
				return s;
			}
			steps = spans(s.period, season).map(function (x) { return [iso(x[0]), iso(x[1])]; });
		} else {
			steps = seriesBins(s, temporal);
		}
		var left = partialSums(s, steps, s.metric, true, today, step);
		if (!left.length) return s;
		var data = daysWithData(s, today), kept = steps.filter(function (st) {
			return left.indexOf(st) < 0 && st[0] <= data[2] && st[1] > data[1];
		});
		if (!kept.length) {
			var e = entryOf(s), cut = season && left.some(function (st) {
				return wholeStart(s, steps, step, st) !== st[0] || wholeEnd(s, steps, step, st) !== st[1];
			});
			throw new Error('the period ' + s.period[0] + ' to ' + s.period[1] + ' of ' + e.index + ' (' + e.sensor +
				') has no ' + (season ? 'season' : step === 'annual' ? 'year' : 'step') + ' with data in all its days' + (cut ?
				' (' + season.join(' to ') + '): choose a period of whole seasons, or a season with only the days that you want to compare' :
				step === 'annual' && !season ? ': choose a period of whole years, or a season with the same months of every year' : ''));
		}
		var out = {};
		for (var k in s) out[k] = s[k];
		out.where = pinWhere(s.where, s.period[0], s.period[1]);
		out.period = [kept[0][0], iso(addDays(date(kept[kept.length - 1][1]), -1))];
		return out;
	}

	// coverage.cut_years: the annual STEPS of the spec S that are only a part of a year, or of its season, as its period cuts
	// it or as it is not over yet: any day less in the metrics that add up or look for the end of the snow, CUT_DAYS in the
	// others. The days without data (before FIRST, after STOP) only count for a mean when the period cuts the year too
	function cutYears(s, steps, step, metric, first, stop, today) {
		var total = isTotal(metric), melt = isMelt(metric), season = s.season && s.season.length;
		if (step !== 'annual' || (season && (total || melt))) return [];
		today = today || iso(new Date());
		var monthly = String(entryOf(s).tr || '').trim().toLowerCase() === 'monthly';
		function next(day) { return iso(addDays(date(day), 1)); }
		function between(a, b) { return Math.round((date(b) - date(a)) / 86400000); }
		function low(a, b) { return a < b ? a : b; }
		function high(a, b) { return a > b ? a : b; }
		return steps.filter(function (st) {
			var y = +st[0].slice(0, 4), year = season ?
				[wholeStart(s, steps, step, st), wholeEnd(s, steps, step, st)] : [y + '-01-01', (y + 1) + '-01-01'];
			var whole = year, over = low(st[1], next(today));
			if (monthly) {  // an image a month, of its day 1 and of the whole month: any of them less, or a December not over
				var lostMonth = false, months = 0, all = 0, y0 = +year[0].slice(0, 4);
				for (var m = 0; m < 24; m++) {
					var n = m % 12 + 1, d = (y0 + Math.floor(m / 12)) + '-' + (n < 10 ? '0' : '') + n + '-01';
					if (d < year[0] || d >= year[1]) continue;
					all++;
					var has = st[0] <= d && d < over;
					if (!has && (total || (first <= d && (stop >= today || d <= stop)))) lostMonth = true;
					if (has && first <= d && d <= stop) months++;
				}
				if (!all) return false;  // a season of some days without a day 1: no image at all
				return lostMonth || (year[1] > next(today) && stop >= today) ||
					(!total && (st[0] !== year[0] || st[1] !== year[1]) && months / all < WHOLE_IMAGES);
			}
			if (total || melt) return (melt ? 0 : between(whole[0], st[0])) + between(over, whole[1]) > 0;
			var last = stop >= today ? whole[1] : low(whole[1], next(stop));  // of the data
			var lost = Math.max(0, between(high(whole[0], first), st[0])) + Math.max(0, between(over, last));
			var share = between(high(st[0], first), low(last, over)) / between(whole[0], whole[1]);
			return lost >= CUT_DAYS || ((st[0] !== year[0] || st[1] !== year[1]) && share < WHOLE_IMAGES);
		});
	}

	// coverage._yearly: the period of a variable with one image per year (isYearly), dated on its 1 January: an Error if
	// none of its windows WINS has a 1 January, else the texts of its warnings
	function yearlyDates(e, wins, season) {
		function dated(w) {
			return [w[1].getUTCFullYear(), w[1].getUTCFullYear() + 1].some(function (y) {
				var d = y + '-01-01';
				return iso(w[1]) <= d && d < iso(w[2]);
			});
		}
		function days(first, after) { return iso(first) + ' to ' + iso(addDays(after, -1)); }
		var what = e.index + ' (' + e.sensor + ') has one image per year, dated on its 1 January, with the value of the ' +
			'whole year';
		var without = wins.filter(function (w) { return !dated(w); });
		if (without.length === wins.length) {
			var y = wins[0][1].getUTCFullYear();
			throw new Error(what + ': ' + (season ? 'the season asked for has no 1 January, so it has no data. Compute it ' +
				'without a season.' : 'the period asked for, ' + days(wins[0][1], wins[wins.length - 1][2]) + ', has no 1 ' +
				'January, so it has no data. Choose whole years, e.g. ' + y + '-01-01 to ' + y + '-12-31.'));
		}
		var out = [];
		if (without.length) {
			out.push(what + ': ' + without.map(function (w) { return days(w[1], w[2]); }).join(', ') +
				' has no 1 January, so it has no data.');
		}
		if (season) {
			out.push(what + ': the value of each season is that of the whole year of its 1 January, not that of the season.');
		}
		return out;
	}

	// coverage._verdict: the error of the period of the spec S (thrown) or the warnings of its days without data (see
	// checkPeriod)
	function periodDates(s, today) {
		var e = entryOf(s);
		var quality = s.quality;
		if (!e.custom && e.col === 'LANDSAT' && landsat7Mode(quality) === 'fill' && !quality.landsat7_steps) {
			quality = {landsat7: true};  // any day may take the images of Landsat 7: its steps are not known yet
		}
		var found = e.static || e.custom ? null : coverageParts(e, quality);
		if (!found || !found.some(function (p) { return p[1]; })) return [];
		var wins = windows(s.period, s.season);
		var first = wins[0][1], last = addDays(wins[wins.length - 1][2], -1);
		var a = iso(first), b = iso(last);
		var season = s.season ? ' (in its season)' : '';
		today = today || iso(new Date());
		if (a > today) {  // whatever the data: also those that ended (the warning below would say they may have images)
			throw new Error('The period asked for' + season + ', ' + a + ' to ' + b + ', begins after today (' + today +
				'): there are no images of ' + partsText(found) + ' for it yet.');
		}
		var yearly = isYearly(e) ? yearlyDates(e, wins, s.season) : [];
		var dates = datesOf(found), start = dates[0], end = dates[1];
		var inside = found.filter(function (p) { return overlaps(p, a, b); });
		if (!inside.length) {
			var data = partsText(found);
			if (start && b < start) {
				throw new Error('The images of ' + data + ' start on ' + start + ': the period asked for' + season + ', ' + a +
					' to ' + b + ', ends before them and has no data. Choose a period from ' + start + ' on.');
			}
			if (end && a > end) {  // a warning, not an error: the copy of the index may be older than their last images
				return [noteWarning('The images of ' + data + ' end on ' + end + ' (in the copy of the Earth Engine data ' +
					'catalog of ' + (CATALOG.coverage || {}).checked + '): the period asked for' + season + ', ' + a + ' to ' + b +
					', begins after them, so it may have no data, unless Earth Engine has added images since.')];
			}
			var before = found.map(function (p) { return p[2]; }).filter(function (x) { return x && x < a; }).sort();
			var after = found.map(function (p) { return p[1]; }).filter(function (x) { return x && x > b; }).sort();
			if (before.length && after.length) {
				var seven = e.col !== 'LANDSAT' ? '' : ' Or add Landsat 7 after 2003, with the gaps of its scan line ' +
					'corrector, which has images then (quality landsat7: "gap", only from 2011-11-18 to 2013-03-17, "fill", ' +
					'only in the steps that the others see on less than 80 % of the region or on few of their days, or true).';
				throw new Error('The images of ' + data + ' have none from ' + iso(addDays(date(before[before.length - 1]), 1)) +
					' to ' + iso(addDays(date(after[0]), -1)) + ': the period asked for' + season + ', ' + a + ' to ' + b +
					', has no data. Choose a period before or after those days.' + seven);
			}
			return [];
		}
		var out = [], what = partsText(inside);
		if (start && a < start) {
			out.push(noteWarning('The images of ' + what + ' start on ' + start + ': the period asked for' + season +
				' begins on ' + a + ', so ' + missing('first', Math.round((date(start) - first) / 86400000)) + '.'));
		}
		if (end) {
			var covered = addDays(date(end), stepDays(e) - 1);
			if (last > covered) {
				out.push(noteWarning('The images of ' + what + ' end on ' + end + ': the period asked for' + season +
					' ends on ' + b + ', so ' + missing('last', Math.round((last - covered) / 86400000)) + '.'));
			}
		}
		return out.concat(yearly.map(noteWarning));
	}

	// coverage.collect: the notes of a computation of the panel, from its first spec: resetNotes, then notes() gives
	// {warnings, data, landsat} (data: [[entry, periods]] of its variables, see used; landsat: the sensors of Landsat
	// of its variables that are not harmonized, see sensorsWarning); the panel keeps those of each computation (they are
	// another object after resetNotes)
	function noNotes() { return {warnings: [], data: [], landsat: {}}; }
	function resetNotes() {
		NOTES = noNotes();
	}

	function notes() {
		return NOTES;
	}

	// F() with the notes NOTED (those of the computation that called it, which a newer one may have replaced since:
	// the blocks of a series fetched later), or its error
	function withNotes(noted, f) {
		var current = NOTES;
		NOTES = noted;
		try {
			return f();
		} finally {
			NOTES = current;
		}
	}

	// coverage.used: the values of the computation come from the data of the spec S (in its period); the Landsat of the
	// catalog with quality landsat7 apart, marked landsat7_slc_off (Landsat 7 after 2003 too, see coverageParts)
	function used(s) {
		var e = entryOf(s), key = (e.custom ? 'asset ' : 'entry ') + e.col;
		if (!e.custom && e.col === 'LANDSAT' && landsat7(s.quality)) {
			var marked = {};
			for (var k in e) marked[k] = e[k];
			marked.landsat7_slc_off = landsat7Mode(s.quality);  // 'all', 'gap' or 'fill' (see coverageParts)
			e = marked;
			key += ' landsat7 ' + marked.landsat7_slc_off;
		}
		var item = NOTES.data.filter(function (d) { return d[0] === key; })[0];
		if (s.quality && s.quality.landsat7_steps && e.landsat7_slc_off === 'fill') {  // its steps, with those of before
			e.landsat7_steps = ((item && item[1].landsat7_steps) || []).concat(s.quality.landsat7_steps);
			if (item) item[1] = e;
		}
		if (!item) {
			item = [key, e, []];
			NOTES.data.push(item);
		}
		if (s.period && !e.static) item[2].push([String(s.period[0]).slice(0, 10), String(s.period[1]).slice(0, 10)]);
	}

	// coverage.source: the data of the values of the computation (of its notes NOTED, default those of now), as its
	// charts say it, or null
	function sourceText(noted) {
		var texts = [];
		(noted || NOTES).data.forEach(function (d) {
			var t = dataSource(d[1], d[2]);
			if (texts.indexOf(t) < 0) texts.push(t);
		});
		return texts.length ? texts.join('; ') : null;
	}

	// variable.specs: error if METRIC is not the only metric of the entry E, if it has one (SCF and CF: the mean of
	// their images). Also for the metric of each step of a series and of each year of the trends (series,
	// yearlyCollection), which the services of Python check as the metric of their spec
	function onlyMetric(e, metric) {
		if (e.metric && String(metric).trim().toLowerCase() !== e.metric) {
			throw new Error(e.index + ' (' + e.sensor + ") only takes the metric '" + e.metric + "'");
		}
		var m = String(metric).trim().toLowerCase();
		if (ONLY[m] && e.metric !== m) {  // composite.days, composite.melt: only for the variable of each
			throw new Error("the metric '" + m + "' is " + ONLY[m] + ': ' +
				(e.index ? e.index + ' (' + e.sensor + ')' : 'this variable') + ' does not take it');
		}
	}

	function entryOf(s) {
		return s.entry || byRef(s.ref);
	}

	function span(s) {
		var wins = windows(s.period, s.season);
		return [iso(wins[0][1]), iso(wins[wins.length - 1][2])];
	}

	// variable.is_static: a fixed layer without dates: a variable of the catalog without them (elevation, slope) or an
	// image of Earth Engine given as image (customEntry)
	function isStatic(s) {
		return Boolean(entryOf(s).static);
	}

	// variable.check_dates: error if S is a fixed layer without dates, for WHAT needs them
	function checkDates(s, what) {
		if (!isStatic(s)) return;
		var e = entryOf(s);
		what = what || 'time series, trends or comparisons';
		if (e.custom) {
			throw new Error(e.col + ' (' + bandWords(e) + ') is given as a fixed image, without dates (image=): it ' +
				'has maps, GeoTIFFs and statistics of the region (map_layer, download_image, region_stats), but no ' +
				what + '. A collection of images with dates is given as collection=');
		}
		throw new Error(e.index + ' (' + e.sensor + ') is a fixed layer, without dates: it has maps, GeoTIFFs and ' +
			'statistics of the region, but no ' + what);
	}

	// variable._twi: the topographic wetness index (TWI) of the entry E (MERIT Hydro, formula TWI(elv,upa), whose bands
	// are e.fb), ln(a / tan β): a, the upstream drainage area (km²) per metre of contour (at least the area of the
	// pixel, divided by the square root of its area: in m); β, the slope of the elevation (ee.Terrain.slope, in
	// degrees), tan β at least TWI.min_tan_slope (the flats). On the grid of the elevation, so that the bilinear
	// interpolation and the mean of the bigger pixels (staticImage) are those of the TWI, not of the upstream area. The
	// same calls of Earth Engine, in the same order, as the package (tests/test_themes.py compares them)
	function twiImage(e) {
		var src = ee.Image(e.col);
		var elv = src.select(e.fb[0]);
		var px = ee.Image.pixelArea();
		var a = src.select(e.fb[1]).multiply(TWI.area_scale).max(px).divide(px.sqrt());
		var tan = ee.Terrain.slope(elv).multiply(Math.PI / 180).tan().max(TWI.min_tan_slope);
		return a.divide(tan).log().setDefaultProjection(elv.projection());
	}

	// variable._fixed for the fixed layers of the catalog and the images of Earth Engine given as image (customEntry):
	// the image, or the mosaic of the tiles of its collection (several bands: each with the scale and offset, then
	// combined on each pixel, see combine), its terrain (slope or aspect, in degrees), bilinear on pixels RES finer than
	// those of the data and, on pixels RES more than twice as big, the mean of its pixels; the topographic wetness index
	// (formula kind 'twi') from two bands of its image instead (twiImage); an image of class codes (E.categorical), as
	// stored, never interpolated, and the majority class (mode) of its pixels on pixels more than twice as big
	function staticImage(e, res) {
		var img, proj = null, bands;
		if (e.fk === 'twi') {  // the topographic wetness index, from two bands: no scale, offset or terrain
			img = twiImage(e);
		} else {
			bands = entryBands(e);
			if (e.image_asset) {  // an image (WorldClim), not a collection
				img = ee.Image(e.col).select(e.band);
				if (bands.length > 1) proj = projection(img, bands);
			} else {
				var col = ee.ImageCollection(e.col);
				if (e.custom) col = withBand(col, e.band);  // data by its ID: only the tiles with the band
				col = col.select(e.band);
				img = col.mosaic();
				proj = projection(col.first(), bands);
				img = img.setDefaultProjection(proj);
			}
			if (e.categorical) {  // class codes (integers) as stored: no scale nor offset, never interpolated
				if ((res || Number(e.m)) > 2 * Number(e.m)) img = img.reduceResolution(ee.Reducer.mode(), false, 65535);
				return img.toInt().rename('value');
			}
			img = img.multiply(number(e.scale, 1)).add(number(e.offset, 0));  // e.g. WorldClim, in tenths of a degree
			if (bands.length > 1) img = combine(img, e.reducer, proj);
		}
		// variable._resample: pixels finer than the data; the TWI also on pixels up to twice as big (its default: those of
		// the data), interpolated from the TWI of the grid of MERIT Hydro, not computed on the output pixels
		if (e.fk === 'twi' ? (res || Number(e.m)) <= 2 * Number(e.m) : res && res < Number(e.m)) {
			img = img.resample('bilinear');
		}
		if (e.terrain === 'slope') {
			img = ee.Terrain.slope(img);
		} else if (e.terrain === 'aspect') {  // flat pixels have no aspect (ee.Terrain gives them 0, the north): no data
			var dem = img;
			img = ee.Terrain.aspect(dem).updateMask(ee.Terrain.slope(dem).gt(0));
		}
		if ((res || Number(e.m)) > 2 * Number(e.m)) {
			img = e.terrain === 'aspect' ? circularMean(img) : img.reduceResolution(ee.Reducer.mean(), true, 65535);
		}
		return img.toFloat().rename('value');
	}

	// variable._circular_mean: the circular mean of the angles IMG (degrees from the north, 0 to 360: the aspect) on
	// bigger pixels, the angle of the mean of the sines and cosines of its pixels, from 0 to 360 (the mean of 350 and 10
	// is 0, the north, not 180); the same calls of Earth Engine, in the same order, as the package
	function circularMean(img) {
		var rad = img.multiply(Math.PI / 180);
		var sc = ee.Image.cat([rad.sin(), rad.cos()]).reduceResolution(ee.Reducer.mean(), true, 65535);
		// Image.atan2: x.atan2(y) is the angle of the vector [x, y], atan2(y, x): here [cos, sin]
		return sc.select(1).atan2(sc.select(0)).multiply(180 / Math.PI).add(360).mod(360);
	}

	// variable.across_zero: whether a condition of where on the variable of the entry E between LO and HI is a range of
	// angles across 0, the north (a circular variable, ASPECT, with min greater than max: e.g. 315 to 45)
	function acrossZero(e, lo, hi) {
		var given = function (x) { return x !== null && x !== undefined && x !== ''; };
		return Boolean(e && e.circular) && given(lo) && given(hi) && Number(lo) > Number(hi);
	}

	// Land cover masks (landcover.py): the pixels of some broad land covers (water, built...) left out of a result,
	// or the only ones kept, after a land cover map of a year and the table of correspondences of its classes
	// (CATALOG.landcover): a condition of where, {landcover: map, year, exclude or classes: [broad land covers or codes]} ------

	var LANDCOVER_SHARE = 0.5;  // landcover.SHARE: left out when the land covers excluded cover this or more, kept when those of classes do

	function landcoverClasses() {
		return CATALOG.landcover.classes;
	}

	function landcoverMaps() {
		return CATALOG.landcover.maps;
	}

	// landcover.find: the map KEY (its key or its name, in any case, without spaces)
	function landcoverMap(key) {
		var low = function (x) { return String(x).toLowerCase().replace(/[ _-]/g, ''); };
		var maps = landcoverMaps();
		for (var i = 0; i < maps.length; i++) {
			if (low(key) === low(maps[i].key) || low(key) === low(maps[i].name)) return maps[i];
		}
		throw new Error('unknown land cover map ' + key + ': use one of ' +
			maps.map(function (m) { return m.key; }).join(', '));
	}

	// landcover.years: the years of the map M (those of its images, or from its first year to its last or this year)
	function landcoverYears(m) {
		if (m.years) return m.years.map(Number);
		var last = m.last_year || new Date().getFullYear(), out = [];
		for (var y = Number(m.first_year); y <= last; y++) out.push(y);
		return out;
	}

	// landcover.default_year: its last year; for a map of every year until now (Dynamic World), the last whole year
	function landcoverDefaultYear(m) {
		if (m.years || m.last_year) return landcoverYears(m).slice(-1)[0];
		return new Date().getFullYear() - 1;
	}

	function isLandcover(c) {
		return Boolean(c) && c.landcover !== undefined && c.landcover !== null;
	}

	// landcover.map_of: [map, year] of the land cover map C.landcover of its year (by default its last one), or an Error
	function landcoverMapOf(c) {
		var m = landcoverMap(c.landcover);
		var year = c.year === undefined || c.year === null || c.year === '' ? landcoverDefaultYear(m) : Number(c.year);
		if (landcoverYears(m).indexOf(year) < 0) throw new Error(m.name + ' has no map of ' + c.year);
		return [m, year];
	}

	// landcover.keeps: whether the land cover condition C keeps its land covers (classes) instead of leaving them out
	function landcoverKeeps(c) {
		return landcoverList(c.classes).length > 0;
	}

	// The land covers of a condition as a list: [] without them (0 is a class, the water of Dynamic World)
	function landcoverList(v) {
		return v === undefined || v === null || v === '' || v === false ? [] : [].concat(v);
	}

	// landcover._keys: the broad land covers NAMES, in any case, and the codes of the classes of the map M (numbers), each
	// once, without the codes of a broad land cover of NAMES, which has them already; or an Error
	function landcoverKeys(names, m) {
		var keys = landcoverClasses().map(function (k) { return k.key; }), out = [];
		names.forEach(function (name) {
			var k = String(name).trim().toLowerCase();
			if (typeof name !== 'boolean' && /^\d+$/.test(k)) {
				k = Number(k);
				if (!m.classes[String(k)]) {
					throw new Error(m.name + ' has no class ' + k + ': its classes are ' + landcoverCodes(m, keys).join(', '));
				}
			} else if (keys.indexOf(k) < 0) {
				throw new Error('unknown land cover ' + name + ': use ' + keys.join(', ') + ', or the codes of the classes of ' +
					m.name);
			}
			if (out.indexOf(k) < 0) out.push(k);
		});
		return out.filter(function (k) { return typeof k === 'string' || out.indexOf(m.classes[String(k)]) < 0; });
	}

	// landcover.check: [map, year, [broad land covers or codes of the map, excluded or kept]] of the land cover condition
	// C, or an Error
	function landcoverCheck(c) {
		var x = landcoverMapOf(c), m = x[0], year = x[1];
		var keys = landcoverClasses().map(function (k) { return k.key; });
		var exclude = landcoverList(c.exclude), kept = landcoverKeeps(c);
		if (kept === exclude.length > 0) {
			throw new Error('a land cover condition of where needs classes (the land covers to keep) or exclude (those to ' +
				'leave out)' + (kept ? ', not both' : '') + ', of ' + keys.join(', ') + ', or codes of the map');
		}
		var names = landcoverKeys(kept ? landcoverList(c.classes) : exclude, m);
		if (kept && !landcoverCodes(m, names).length) {
			throw new Error(m.name + ' has no class of ' + names.join(', ') + ': no pixel would be kept');
		}
		return [m, year, names];
	}

	// landcover.codes: the classes (codes) of the map M that are the broad land covers KEYS, or whose codes are in KEYS
	function landcoverCodes(m, keys) {
		return Object.keys(m.classes).filter(function (code) {
			return keys.indexOf(m.classes[code]) >= 0 || keys.indexOf(Number(code)) >= 0;
		}).map(Number).sort(function (a, b) { return a - b; });
	}

	// landcover.source: the image of the classes of the map M of YEAR
	function landcoverSource(m, year, region) {
		if (m.images) return ee.Image(m.images[String(year)]).select(m.band);
		if (m.collections) return ee.ImageCollection(m.collections[String(year)]).first().select(m.band);
		var col = ee.ImageCollection(m.collection).filterDate(year + '-01-01', (year + 1) + '-01-01').select(m.band);
		if (m.composite === 'mode') {  // the most frequent class of the images of the year (Dynamic World)
			if (region) col = col.filterBounds(region);
			return col.mode().setDefaultProjection(col.first().projection());
		}
		return ee.Image(col.first());  // the image of the year (MODIS MCD12Q1)
	}

	// landcover.keep: the image (1) of the pixels of RES metres kept by the land cover condition C: with exclude, 0
	// where those land covers cover LANDCOVER_SHARE of the pixel or more; with classes, 0 where they cover less; masked
	// where the map has no data
	function landcoverKeep(c, region, res) {
		var x = landcoverCheck(c), m = x[0];
		var codes = landcoverCodes(m, x[2]);
		var inside = landcoverSource(m, x[1], region).remap(codes, codes.map(function () { return 1; }), 0);
		if (res && res > 2 * Number(m.m)) inside = inside.reduceResolution(ee.Reducer.mean(), true, 65535);
		return ee.Image(1).updateMask(inside.mask()).and(landcoverKeeps(c) ? inside.gte(LANDCOVER_SHARE) :
			inside.lt(LANDCOVER_SHARE));
	}

	// landcover.zone: the image (band 'zone') of the broad land covers of the map M of YEAR, each its place, from 1, in
	// landcoverClasses(); on pixels of RES metres more than twice as big as those of the map, the most frequent one
	function landcoverZone(m, year, region, res) {
		var keys = landcoverClasses().map(function (k) { return k.key; });
		var codes = landcoverCodes(m, keys);
		var img = landcoverSource(m, year, region).remap(codes, codes.map(function (c) {
			return keys.indexOf(m.classes[String(c)]) + 1;
		}));
		if (res && res > 2 * Number(m.m)) img = img.reduceResolution(ee.Reducer.mode(), false, 65535);
		return img.toInt().rename('zone');
	}

	// landcover.zone_tiles: the tileScale of the statistics in the zones of the map M on pixels of RES metres
	function zoneTiles(m, res) {
		return res && res > 2 * Number(m.m) ? 16 : 4;
	}

	// landcover.zone_error: the text of the ERROR of Earth Engine when the pixels of the map M are too small for the zones
	// of pixels of RES metres over the region, with what to do; null for another error
	function zoneError(error, m, res) {
		if (!/Reprojection output too large|Too many input pixels|memory limit/.test(String(error))) return null;
		return 'Earth Engine cannot aggregate the ' + Number(m.m) + ' m pixels of ' + m.name + ' to ' +
			Number(Number(res).toPrecision(6)) + ' m over this region: use a land cover map with bigger pixels (CORINE, 100 m; ' +
			'MODIS, 500 m) or a smaller region (' + error + ')';
	}

	// landcover._item: the land cover K of a condition on the map M in words, in LANG: a broad land cover (trees), or a
	// class of the map with its code and its name in the map (312 Coniferous forest)
	function landcoverItem(m, k, lang) {
		if (typeof k === 'number') return k + ' ' + m.names[String(k)];
		var cl = landcoverClasses().filter(function (y) { return y.key === k; })[0];
		return (cl[lang] || cl.en).toLowerCase();
	}

	// landcover.text: the land cover condition C in words, in LANG
	function landcoverText(c, lang) {
		var x = landcoverCheck(c), kept = landcoverKeeps(c);
		var names = x[2].map(function (k) { return landcoverItem(x[0], k, lang); });
		var which = names.length > 1 ? names.slice(0, -1).join(', ') +
			(lang === 'es' ? (kept ? ' o ' : ' ni ') : ' or ') + names[names.length - 1] : names[0];
		return (lang === 'es' ? 'el uso del suelo ' + (kept ? '' : 'no ') + 'es ' :
			'the land cover is ' + (kept ? '' : 'not ')) + which + ' (' + x[0].name + ' ' +
			x[1] + ')';
	}

	// landcover.short: the land cover condition C in a few words, for the titles: «without water or built-up, CORINE
	// 2018»; with classes, or when it leaves out more land covers of the map than it keeps, those kept: «only built-up, CORINE 2018»
	function landcoverShort(c, lang) {
		var x = landcoverCheck(c), es = lang === 'es';
		var kept = landcoverKeeps(c) ? x[2] : landcoverClasses().map(function (y) { return y.key; }).filter(function (k) {
			return x[2].indexOf(k) < 0 && landcoverCodes(x[0], [k]).length;
		});
		// with a class of the map left out, the others of its broad land cover are kept: it says those left out
		var broad = x[2].every(function (k) { return typeof k === 'string'; });
		var only = landcoverKeeps(c) || broad && kept.length > 0 && kept.length < x[2].length;
		var names = (only ? kept : x[2]).map(function (k) { return landcoverItem(x[0], k, lang); });
		var join = es ? (only ? ' o ' : ' ni ') : ' or ';
		return (es ? (only ? 'solo ' : 'sin ') : (only ? 'only ' : 'without ')) +
			(names.length > 1 ? names.slice(0, -1).join(', ') + join + names[names.length - 1] : names[0]) + ', ' +
			x[0].name.replace(' Land Cover', '') + ' ' + x[1];
	}

	// Categorical layers (categorical.py): fixed layers whose values are class codes, not quantities (the field
	// classes of an entry, the key of its table in CATALOG.classes): the ecoregions (ECOREGION, the ECO_ID of each
	// pixel) and biomes (BIOME) of RESOLVE Ecoregions 2017. The polygons are rasterized once (the ECO_ID of the polygon
	// of each pixel) and the biome comes from it with the table, so both layers have the same boundaries; on pixels more
	// than twice as big as m, the majority class (mode); a condition of where keeps some classes ({ref, classes}) or
	// leaves them out ({ref, exclude}) ------------------------------------------------------------------------------

	var CLASS_SHARE = LANDCOVER_SHARE;  // categorical.SHARE: a pixel is kept when the classes kept cover this or more
	var CLASS_STATS = ['mode', 'count'];  // categorical.STATS: the statistics of a categorical layer over a region
	var CLASS_GAP = 'bdbdbd';  // categorical.GAP: the colour of the codes without a class in the palette of classVis
	var CLASS_EXAMPLE = '{"variable": "BIOME", "sensor": "RESOLVE", "classes": [12]}';  // categorical.EXAMPLE
	var classCache = {};

	// categorical.table: the table of classes KEY ('ecoregions' or 'biomes')
	function classTable(key) {
		return CATALOG.classes[key];
	}

	// categorical.is_categorical: whether the entry E is a categorical layer (it has a table of classes)
	function isCategorical(e) {
		return Boolean(e && e.classes);
	}

	// categorical._rows: {code: {field: value}} of the table KEY (read once)
	function classRows(key) {
		if (!classCache[key]) {
			var t = classTable(key), out = {};
			Object.keys(t.classes).forEach(function (code) {
				var row = {};
				t.fields.forEach(function (f, i) { row[f] = t.classes[code][i]; });
				out[Number(code)] = row;
			});
			classCache[key] = out;
		}
		return classCache[key];
	}

	function uniqueSorted(values) {
		var out = [];
		values.forEach(function (v) {
			v = Math.round(Number(v));
			if (out.indexOf(v) < 0) out.push(v);
		});
		return out.sort(function (a, b) { return a - b; });
	}

	// categorical.codes: the codes of the classes of the categorical entry E, from the lowest
	function classCodes(e) {
		return Object.keys(classRows(e.classes)).map(Number).sort(function (a, b) { return a - b; });
	}

	// categorical.name: the name of the class CODE of E (in Spanish with LANG 'es', if the table has it)
	function categoryName(e, code, lang) {
		var row = classRows(e.classes)[Number(code)];
		if (!row) return String(code);
		return (lang === 'es' && row.name_es) || row.name;
	}

	// categorical.label: the class CODE of E in a legend, «12 Mediterranean Forests, Woodlands & Scrub»
	function categoryLabel(e, code, lang) {
		return Math.round(Number(code)) + ' ' + categoryName(e, code, lang);
	}

	// categorical.colour: the colour of the class CODE of E (hex, without #), CLASS_GAP if it has none
	function categoryColour(e, code) {
		var row = classRows(e.classes)[Number(code)];
		return row ? row.colour : CLASS_GAP;
	}

	// categorical.group_of: the group of the class CODE of E (the biome of an ecoregion), or null
	function categoryGroupOf(e, code) {
		var row = classRows(e.classes)[Number(code)];
		return row && row.group !== undefined ? row.group : null;
	}

	// categorical.group_entry: the categorical entry of the groups of the classes of E (BIOME for ECOREGION), or null
	function categoryGroupEntry(e) {
		var key = classTable(e.classes).group;
		if (!key) return null;
		return variables().filter(function (v) { return v.classes === key && v.col === e.col; })[0] || null;
	}

	// categorical.classes: [{code, name, colour}] of the classes of E and, with groups, group and group_name
	function layerClasses(e, lang) {
		var group = categoryGroupEntry(e), rows = classRows(e.classes);
		return classCodes(e).map(function (code) {
			var row = rows[code];
			var c = {code: code, name: (lang === 'es' && row.name_es) || row.name, colour: row.colour};
			if (group) {
				c.group = row.group;
				c.group_name = categoryName(group, row.group, lang);
			}
			return c;
		});
	}

	// categorical._code: X as the code of a class (an integer), or an Error
	function classCode(x) {
		var text = String(x).trim(), f = Number(text);
		if (text === '' || !isFinite(f) || f !== Math.round(f)) {
			throw new Error('the codes of the classes are whole numbers, e.g. [12]; not ' +
				(typeof x === 'string' ? repr(x) : String(x)));
		}
		return f;
	}

	// categorical.check: VALUES (a code, a list of codes or a text with commas) as the codes of classes of E, each once,
	// in their order; an Error if one is not a code of its table, or if there are none (WHAT: classes or exclude)
	function checkClasses(e, values, what) {
		what = what || 'classes';
		if (typeof values === 'string') {
			values = values.replace(/;/g, ',').split(',').filter(function (v) { return v.trim(); });
		} else if (typeof values === 'number') {
			values = [values];
		}
		if (!Array.isArray(values) || !values.length) {
			throw new Error('the ' + what + ' of ' + e.index + ' (' + e.sensor + ') are a list of codes of its classes, ' +
				'e.g. [12]: list_classes gives them');
		}
		var out = [];
		values.forEach(function (v) {
			var c = classCode(v);
			if (out.indexOf(c) < 0) out.push(c);
		});
		var known = classRows(e.classes);
		var unknown = out.filter(function (c) { return !known.hasOwnProperty(c); });
		if (unknown.length) {
			throw new Error(e.index + ' (' + e.sensor + ') has no classes ' + unknown.join(', ') + ': list_classes gives ' +
				'the codes of its classes');
		}
		return out;
	}

	// The letters with accents, after the one that each has without them (its NFKD, without the marks), for unaccented
	var ACCENTED = ('AÀÁÂÃÄÅĀĂĄǍǞǠǺȀȂȦḀẠẢẤẦẨẪẬẮẰẲẴẶ BḂḄḆ CÇĆĈĊČḈ DĎḊḌḎḐḒ EÈÉÊËĒĔĖĘĚȄȆȨḔḖḘḚḜẸẺẼẾỀỂỄỆ FḞ GĜĞĠĢǦǴḠ HĤȞḢḤḦḨḪ ' +
		'IÌÍÎÏĨĪĬĮİǏȈȊḬḮỈỊ JĴ KĶǨḰḲḴ LĹĻĽĿḶḸḺḼ MḾṀṂ NÑŃŅŇǸṄṆṈṊ OÒÓÔÕÖŌŎŐƠǑǪǬȌȎȪȬȮȰṌṎṐṒỌỎỐỒỔỖỘỚỜỞỠỢ PṔṖ RŔŖŘȐȒṘṚṜṞ ' +
		'SŚŜŞŠȘṠṢṤṦṨ TŢŤȚṪṬṮṰ UÙÚÛÜŨŪŬŮŰŲƯǓǕǗǙǛȔȖṲṴṶṸṺỤỦỨỪỬỮỰ VṼṾ WŴẀẂẄẆẈ XẊẌ YÝŶŸȲẎỲỴỶỸ ZŹŻŽẐẒẔ ' +
		'aªàáâãäåāăąǎǟǡǻȁȃȧḁạảấầẩẫậắằẳẵặ bḃḅḇ cçćĉċčḉ dďḋḍḏḑḓ eèéêëēĕėęěȅȇȩḕḗḙḛḝẹẻẽếềểễệ fḟ gĝğġģǧǵḡ hĥȟḣḥḧḩḫẖ ' +
		'iìíîïĩīĭįǐȉȋḭḯỉị jĵǰ kķǩḱḳḵ lĺļľŀḷḹḻḽ mḿṁṃ nñńņňǹṅṇṉṋ oºòóôõöōŏőơǒǫǭȍȏȫȭȯȱṍṏṑṓọỏốồổỗộớờởỡợ pṕṗ rŕŗřȑȓṙṛṝṟ ' +
		'sśŝşšſșṡṣṥṧṩẛ tţťțṫṭṯṱẗ uùúûüũūŭůűųưǔǖǘǚǜȕȗṳṵṷṹṻụủứừửữự vṽṿ wŵẁẃẅẇẉẘ xẋẍ yýÿŷȳẏẙỳỵỷỹ zźżžẑẓẕ').split(' ');

	// TEXT (string) with its accents apart, as marks to take out (its NFKD). The scripts of the Code Editor have no
	// String.normalize, though the published app has it: there, the letters of ACCENTED without their accents
	function unaccented(text) {
		if (text.normalize) return text.normalize('NFKD');
		return text.replace(/[^\x00-\x7f]/g, function (c) {
			if (/\s/.test(c)) return ' ';  // e.g. the space that does not break, of a text pasted
			var of = ACCENTED.filter(function (letters) { return letters.indexOf(c) > 0; })[0];
			return of ? of.charAt(0) : c;
		});
	}

	// categorical._plain: TEXT in lower case without accents, to search the names
	function plainText(text) {
		var s = String(text).toLowerCase();
		return (s.normalize ? s.normalize('NFD') : unaccented(s)).replace(/[\u0300-\u036f]/g, '');
	}

	// categorical.find: the classes of E (layerClasses) with every word of TEXT at the start of a word of their code,
	// name (in English or Spanish) or group, at most LIMIT
	function findClasses(e, text, limit, lang) {
		var rows = layerClasses(e, lang);
		if (text !== undefined && text !== null && text !== '') {
			var words = plainText(text).split(/\s+/).filter(function (w) { return w; });
			var group = categoryGroupEntry(e);
			rows = rows.filter(function (c) {
				var names = [String(c.code), c.name, categoryName(e, c.code, 'en'), categoryName(e, c.code, 'es')];
				if (group) names = names.concat([c.group_name || '', categoryName(group, c.group, 'en'), String(c.group)]);
				var all = plainText(names.join(' '));
				return words.every(function (w) {
					return new RegExp('(^|[^a-z0-9])' + w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).test(all);
				});
			});
		}
		return limit ? rows.slice(0, Number(limit)) : rows;
	}

	// categorical.legend: [{value, label, color ('#rrggbb')}] of the classes VALUES of E (default: all of them), from
	// the lowest code, as the legend of the burn severity
	function categoryLegend(e, values, lang) {
		var codes = values === null || values === undefined ? classCodes(e) : uniqueSorted(values);
		return codes.map(function (v) {
			return {value: v, label: categoryLabel(e, v, lang), color: '#' + categoryColour(e, v)};
		});
	}

	// categorical.vis: {min (the lowest code), max (the highest), palette (the colour of each code from min to max)} of
	// the classes VALUES of E (default: all of them), so that each code gets the colour of its class
	function classVis(e, values) {
		var codes = values && values.length ? uniqueSorted(values) : classCodes(e);
		var lo = codes[0], hi = codes[codes.length - 1], palette = [];
		for (var c = lo; c <= hi; c++) palette.push(categoryColour(e, c));
		if (hi === lo) return {min: lo, max: lo + 1, palette: palette.concat(palette)};  // Earth Engine needs max > min
		return {min: lo, max: hi, palette: palette};
	}

	// categorical._ecoregions: the ECO_ID of each pixel of the dataset of E (the first polygon of the pixel), integer,
	// masked where there is none (ECO_ID 0, Rock and Ice, is a class)
	function ecoregionImage(e) {
		var base = classTable('ecoregions');
		return ee.FeatureCollection(e.col).reduceToImage([base.property], ee.Reducer.first()).toInt();
	}

	// categorical.image: the classes of the categorical entry E (band 'value', integer), rasterized at the output pixel
	// of RES metres and, on pixels more than twice as big as m, the majority class (mode) of its pixels of m
	function categoricalImage(e, res) {
		var img = ecoregionImage(e);
		if (e.classes !== 'ecoregions') {  // the groups of the ecoregions (the biomes), from the ECO_ID of each pixel
			if (classTable('ecoregions').group !== e.classes) {
				throw new Error('the classes of ' + e.index + ' are not those of the ecoregions nor their groups');
			}
			var rows = classRows('ecoregions');
			var ids = Object.keys(rows).map(Number).sort(function (a, b) { return a - b; });
			img = img.remap(ids, ids.map(function (i) { return rows[i].group; }));
		}
		var m = Number(e.m);
		if (res && Number(res) > 2 * m) {
			img = img.setDefaultProjection(ee.Projection('EPSG:4326').atScale(m)).reduceResolution(ee.Reducer.mode(), false,
				65535);
		}
		return img.toInt().rename('value');
	}

	// categorical.present, in two parts: the ee.List of the ECO_ID of the polygons that touch REGION, to evaluate
	// (classesIn), and the codes of the classes of E of those ECO_ID (presentCodes: for the biomes, those of the
	// ecoregions there), from the lowest
	function classesIn(e, region) {
		return ee.FeatureCollection(e.col).filterBounds(region).aggregate_array(classTable('ecoregions').property)
			.distinct();
	}

	function presentCodes(e, ids) {
		var got = uniqueSorted(ids || []);
		if (e.classes === 'ecoregions') return got;
		var rows = classRows('ecoregions');
		return uniqueSorted(got.filter(function (i) { return rows[i]; }).map(function (i) { return rows[i].group; }));
	}

	// categorical.condition: [entry, codes, keep] of the condition C of where on a categorical layer ({ref, classes}:
	// keep true, only the pixels of those classes; {ref, exclude}: keep false, without them); an Error if it is wrong
	function classCondition(c, e) {
		e = e || byRef(c.ref);
		var given = ['classes', 'exclude'].filter(function (k) { return c[k] !== undefined && c[k] !== null; });
		if (!isCategorical(e)) {
			throw new Error('classes and exclude are for a categorical layer (ECOREGION, BIOME): ' + e.index + ' (' +
				e.sensor + ') takes min and max');
		}
		if ((c.min !== undefined && c.min !== null) || (c.max !== undefined && c.max !== null)) {
			throw new Error(e.index + ' (' + e.sensor + ') is a categorical layer, whose values are class codes: a ' +
				'condition on it takes classes (the classes to keep) or exclude (those to leave out), not min or max');
		}
		if (given.length === 2) throw new Error('the condition on ' + e.index + ' of where takes classes or exclude, not both');
		if (!given.length) {
			throw new Error('the condition on ' + e.index + ' of where needs classes (the classes to keep) or exclude ' +
				'(those to leave out), e.g. ' + CLASS_EXAMPLE);
		}
		return [e, checkClasses(e, c[given[0]], given[0]), given[0] === 'classes'];
	}

	// categorical.keep: the image (1) of the pixels of RES metres kept by a condition on the categorical entry E: with
	// KEPT, where the classes VALUES cover CLASS_SHARE of the pixel or more; else, where they cover less; masked where the
	// layer has no data
	function classKeep(e, values, kept, res) {
		var inside = categoricalImage(e).remap(values, values.map(function () { return 1; }), 0);
		var m = Number(e.m);
		if (res && Number(res) > 2 * m) {
			inside = inside.setDefaultProjection(ee.Projection('EPSG:4326').atScale(m)).reduceResolution(ee.Reducer.mean(),
				true, 65535);
		}
		return ee.Image(1).updateMask(inside.mask()).and(kept ? inside.gte(CLASS_SHARE) : inside.lt(CLASS_SHARE));
	}

	// categorical.text: the condition C on a categorical layer in words, in LANG, e.g. «BIOME (RESOLVE) is 12
	// Mediterranean Forests, Woodlands & Scrub»
	function classText(c, lang) {
		var x;
		try {
			x = classCondition(c);
		} catch (err) {
			return JSON.stringify(c);
		}
		var names = x[1].map(function (v) { return categoryLabel(x[0], v, lang); });
		var or = lang === 'es' ? ' o ' : ' or ';
		var which = names.length > 1 ? names.slice(0, -1).join(', ') + or + names[names.length - 1] : names[0];
		if (lang === 'es') return x[0].index + ' (' + x[0].sensor + ') ' + (x[2] ? 'es' : 'no es') + ' ' + which;
		return x[0].index + ' (' + x[0].sensor + ') is ' + (x[2] ? '' : 'not ') + which;
	}

	// categorical.check_stats: an Error for a statistic over a region of the categorical entry E that is not one of
	// CLASS_STATS
	function checkClassStats(e, stats) {
		stats.forEach(function (s) {
			if (CLASS_STATS.indexOf(String(s).trim().toLowerCase()) < 0) {
				throw new Error(e.index + ' (' + e.sensor + ') is a categorical layer: its statistic over a region is the ' +
					'majority class (mode), not ' + s + '; for the area of each class, area_by_class');
			}
		});
	}

	// variable.class_conditions: [[entry, codes, keep]] of the conditions of S.where on a categorical layer
	function classConditions(s) {
		return (s.where || []).filter(function (c) {
			return !isLandcover(c) && !isStrata(c) && !isZone(c) && isCategorical(byRef(c.ref));
		}).map(function (c) { return classCondition(c); });
	}

	// variable.is_zone: whether the condition C of where is a zone of the trend table (trendZones): {zoneMask: a function
	// of the region and the pixel (m) that gives its image, 1 in the zone; zone: its code}
	function isZone(c) {
		return !!c && typeof c.zoneMask === 'function';
	}

	// variable.pin_where: the conditions WHERE with the period START to END for those without a period of their own
	// (a land cover condition has its year)
	function pinWhere(where, start, end) {
		return (where || []).map(function (c) {
			var out = {};
			for (var k in c) out[k] = c[k];
			if (!out.period && start && !isLandcover(c) && !isStrata(c) && !isZone(c)) out.period = [start, end];
			return out;
		});
	}

	// variable.where_specs: [[spec of its variable, min, max]] of each condition of S.where ({ref, min, max, and
	// optionally metric, temporal, interannual, quality, season, period}): the variable aggregated over the period of
	// S, or its own; the fixed layers have no period
	function whereSpecs(s) {
		return (s.where || []).filter(function (c) {
			if (isLandcover(c) || isStrata(c) || isZone(c)) return false;  // the strata of a control ring: strataMask
			var e = byRef(c.ref);
			if (isCategorical(e) || (c.classes !== undefined && c.classes !== null) ||
				(c.exclude !== undefined && c.exclude !== null)) {
				classCondition(c, e);  // checked (an error on a variable with values): see classConditions
				return false;
			}
			return true;
		}).map(function (c) {
			var e = byRef(c.ref);
			if ((c.min === null || c.min === undefined) && (c.max === null || c.max === undefined)) {
				throw new Error('the condition on ' + e.index + ' of where needs min, max or both');
			}
			var cs = {ref: c.ref, quality: c.quality || {}, temporal: c.temporal || 'period',
				interannual: c.interannual || 'mean', season: c.season !== undefined ? c.season : s.season};
			if (!e.static) {
				var period = c.period || s.period;
				if (!period) {
					throw new Error('the condition on ' + e.index + ' (' + e.sensor + ') needs a period: give it its own, ' +
						'or filter by other fixed layers (ELEVATION, SLOPE, TWI, the BIO variables of WorldClim)');
				}
				cs.period = period.slice();
				cs.metric = c.metric || e.metric || 'mean';
			}
			var label = 'where, the condition on ' + e.index + ' (' + e.sensor + '): ', outer = LABEL;
			LABEL = outer + label;  // its warnings, named as its errors: they are not about the result
			try {
				return [spec(cs), c.min, c.max];
			} catch (err) {  // e.g. a period without images of the variable of the condition (variable.where_specs)
				throw new Error(label + (err.message || String(err)));
			} finally {
				LABEL = outer;
			}
		});
	}

	// variable.mask: the image (1) of the pixels of S that pass its conditions (where, also those of land cover and
	// those on a categorical layer), masked elsewhere; null without conditions. A pixel where a condition has no data is
	// left out
	function whereMask(s, region, res) {
		// on the pixels RES of the result, by default those of its data (the package always computes a result on its
		// pixels): a condition on a fixed layer of bigger pixels (the TWI of 90 m under Sentinel-2) is then interpolated
		// as in the package, not taken from the nearest pixel of the layer
		res = res || (s.where && s.where.length ? Number(entryOf(s).m) : res);
		var masks = (s.where || []).filter(isLandcover).map(function (c) {
			return landcoverKeep(c, region, res);
		}).concat(classConditions(s).map(function (x) {
			return classKeep(x[0], x[1], x[2], res);
		})).concat((s.where || []).filter(isStrata).map(function (c) {
			return strataMask(c, function (name) {
				return image(spec({ref: findEntry(name, 'Copernicus').ref}), region, res);
			});
		})).concat((s.where || []).filter(isZone).map(function (c) {
			return c.zoneMask(region, res);
		})).concat(whereSpecs(s).map(function (w) {
			var value, outer = LABEL, of = entryOf(w[0]);
			LABEL = outer + 'where, the condition on ' + of.index + ' (' + of.sensor + '): ';  // e.g. what Landsat 7 fills
			try { value = image(w[0], region, res); } finally { LABEL = outer; }
			var m = ee.Image(1).updateMask(value.mask());
			if (acrossZero(entryOf(w[0]), w[1], w[2])) {  // an angle from min to 360 and from 0 to max (the north)
				return m.and(value.gte(Number(w[1])).or(value.lte(Number(w[2]))));
			}
			if (w[1] !== null && w[1] !== undefined) m = m.and(value.gte(Number(w[1])));
			if (w[2] !== null && w[2] !== undefined) m = m.and(value.lte(Number(w[2])));
			return m;
		}));
		if (!masks.length) return null;
		var out = masks[0];
		masks.slice(1).forEach(function (m) { out = out.and(m); });
		return out.selfMask();
	}

	// variable.check_rgb: error, without Earth Engine, if S has no true colour (see RGB): the data outside the catalog,
	// fixed layers, variables whose images have no red, green and blue bands, and the metrics that do not give colours
	// (see checkRgbMetric)
	function checkRgb(s) {
		var e = entryOf(s);
		if (e.custom) {
			throw new Error('only the variables of the catalog of MonitorEO have a true colour (of Sentinel-2, Landsat ' +
				'and the cloud frequency of MODIS)');
		}
		if (e.static) {
			throw new Error(e.index + ' (' + e.sensor + ') is a fixed layer, without dates: it has no images, nor true ' +
				'colour');
		}
		if (!rgbOf(e)) throw noRgb(e);
		checkRgbMetric(s.metric);
		if ((s.temporal || 'period') !== 'period') checkRgbMetric(s.interannual);
	}

	// variable.collection: the images of a variable of the catalog or of a collection of Earth Engine (fromCollection),
	// with the mask of the conditions of S (where) in every image, so the number of pixels and of images of each value
	// count only the pixels kept (with RGB, also the bands red, green and blue of their true colour: see
	// sensorCollection)
	function collection(s, region, res, rgb) {
		if (rgb) checkRgb(s);
		knownFill(s, region);
		checkDates(s);
		var sp = span(s), e = entryOf(s), several = sumDays(s);
		// the image that begins before the first day and has some of its days in the period
		if (several) sp = [iso(addDays(asDate(sp[0]), 1 - several)), sp[1]];
		var col = e.custom ? fromCollection(e, region, sp[0], sp[1], res) :
			sensorCollection(e, region, sp[0], sp[1], s.quality, rgb);
		if (several) col = perDay(col, several, imageDays(e)[1]);
		var m = whereMask(s, region, res);
		return m ? col.map(function (i) { return ee.Image(i).updateMask(m); }) : col;
	}

	// variable.filled: with quality landsat7 'fill', the steps of the spec S that take the images of Landsat 7 after the
	// failure of its scan line corrector: those of STEPS ([[first day, day after the last]]; default those of the
	// aggregation of S, or its years or seasons for a map of the period and a daily series) that Landsat 5, 8 and 9 see,
	// after the pixel filters, on less than LANDSAT7_FILL of what the best step sees (a single step: of the whole) of REGIONS (an ee.FeatureCollection of N
	// features, or an ee.Geometry: 1), or with images on less than that fraction of their days (between Landsat 5 and 8), or
	// with data on few of the days of a year or a season (daysInPart; none where no step has half of its days), and of which Landsat 7 sees more. They need Earth Engine: DONE(error) once they are in s.quality.landsat7_steps (its
	// copies share it), with their warning. OPTS: {area (m2, that of the biggest feature), crs, scale}, asked if not given
	var FILLED = {};  // {what filled asked Earth Engine: its answer}
	function needsFill(s) {
		return landsat7Mode(s.quality) === 'fill' && !entryOf(s).custom && !isStatic(s) && !s.quality.landsat7_steps;
	}
	function fillSteps(s, steps) {
		if (steps && !(steps.length && steps.every(function (x) { return iso(addDays(date(x[0]), 1)) === x[1]; }))) return steps;
		return seriesBins(s, ['annual', 'monthly', '16-day'].indexOf(s.temporal) >= 0 ? s.temporal : 'annual');
	}
	function fillKey(s, region, steps) {
		var q = {}, e = entryOf(s);
		for (var k in s.quality) if (k !== 'landsat7_steps') q[k] = s.quality[k];
		return JSON.stringify([region && region.serialize ? String(region.serialize()) : '', steps, e.ref, s.period, s.season,
			s.metric, s.where || null, q]);
	}
	// The answer of filled to KEY, if it has one: one without the days of the steps (found.failed) only for two minutes
	function answered(key) {
		var found = FILLED[key];
		return found && !(found.failed && Date.now() - found.failed > 120000) ? found : null;
	}
	function noteFill(s, found) {
		s.quality.landsat7_steps = found.map(function (x) { return [x[0], x[1]]; });
		used(s);
		if (found.failed) daysNotSeen(s, true);
		filledWarning(s, found);
		if (found.late) {  // coverage.unfilled_warning
			noteWarning('The LST does not take the images of Landsat 7 after ' + LANDSAT7_LST + ' (quality landsat7: fill): since then ' +
				'it passes earlier each year, when the surface has warmed less, so they would add a false cooling.', 'Landsat7');
		}
	}
	// The steps (of STEPS, default those of S) already asked for, or an Error with what filled needs (fill), which the panel computes before trying again
	function knownFill(s, region, steps) {
		if (!needsFill(s)) return;
		var found = answered(fillKey(s, region, fillSteps(s, steps)));
		if (found) return noteFill(s, found);
		var error = new Error('quality landsat7 "fill" needs the coverage of each step first');
		error.fill = {spec: s, region: region, steps: steps || null};
		throw error;
	}
	function filled(s, regions, n, steps, opts, done) {
		if (!needsFill(s)) return done(null);
		var noted = NOTES, key = fillKey(s, regions, fillSteps(s, steps));
		opts = opts || {};
		var asked = steps, kind = guessStep(fillSteps(s, steps));
		var alone = fillSteps(s, steps).length === 1;  // nothing to compare it with: the whole region
		steps = fillable(entryOf(s), fillSteps(s, steps));
		var late = fillable(entryOf(s), fillSteps(s, asked), true).length > steps.length;
		function end(found) {
			found.step = kind;
			found.late = late;
			if (failed) found.failed = Date.now();
			FILLED[key] = found;
			withNotes(noted, function () { noteFill(s, found); });
			done(null);
		}
		var failed = false;
		if (answered(key)) return end(answered(key));
		if (!steps.length) return end([]);
		if (!opts.scale && !opts.area) {
			return ee.Number(regions.geometry ? regions.geometry().area(100) : regions.area(100)).evaluate(function (area, error) {
				if (error) return done(error);
				filled(s, regions, n, asked, {area: area, crs: opts.crs}, done);
			});
		}
		var collected = regions.reduceColumns ? regions : ee.FeatureCollection([ee.Feature(regions, {name: 'region'})]);
		var scale = opts.scale || autoScale(entryOf(s), opts.area);
		function without(landsat) {  // S that counts, without Landsat 7 after 2003 or with all of it
			var out = {};
			for (var k in s) out[k] = s[k];
			out.metric = 'count';
			out.quality = {};
			for (k in s.quality) if (k !== 'landsat7') out.quality[k] = s.quality[k];
			if (landsat) out.quality.landsat7 = true;
			return out;
		}
		// {first day: [coverage of each feature]}, {first day: images}, {first day: [daysShare of each feature or null]}
		function seen(spec, of, then) {
			withNotes(noNotes(), function () {  // the call gives the warnings of its own result
				series(spec, collected, n || 1, 'count', 'mean', scale, opts.crs, of, function (error, rows) {
					if (error) return done(error);
					var got = {}, images = {};
					rows.forEach(function (r) {
						(got[r.date] = got[r.date] || []).push(r.coverage || 0);
						images[r.date] = Math.max(images[r.date] || 0, r.n_images || 0);
					});
					var names = namesOf(rows), ends = {}, days = {};
					of.forEach(function (x) { ends[x[0]] = x[1]; });
					withNotes(noNotes(), function () {
						datesWithData(withMetric(spec, s.metric), collected, of, scale, opts.crs, opts.area, function (dates, error) {
							failed = failed || Boolean(error);
							rows.forEach(function (r, i) {
								var x = dates[names[i] + '|' + r.date];
								(days[r.date] = days[r.date] || []).push(x ? daysShare(x, r.date, ends[r.date]) : null);
							});
							then(got, images, days);
						});
					});
				}, null, null, true);
			});
		}
		seen(without(false), steps, function (bare, images, days) {
			var plain = without(false), gaps = {};
			plain.metric = s.metric;
			thin(plain, steps, images).forEach(function (x) { gaps[x[0]] = x[2]; });
			var few = {};  // {first day: [the features with data on few of their days]} (daysInPart)
			for (var f = 0; f < (n || 1); f++) {
				var mine = {};
				Object.keys(days).forEach(function (d) { if (days[d][f]) mine[d] = days[d][f][2]; });
				shortSpans(mine)[0].forEach(function (d) { (few[d] = few[d] || []).push(f); });
			}
			var lacking = steps.filter(function (x) {
				return gaps[x[0]] || few[x[0]] || Math.min.apply(null, bare[x[0]] || [0]) < LANDSAT7_FILL;
			});
			if (!lacking.length) return end([]);
			seen(without(true), lacking, function (more, _, longer) {
				var best = [];  // of each feature
				[bare, more].forEach(function (of) {
					Object.keys(of).forEach(function (d) {
						of[d].forEach(function (c, i) { best[i] = Math.max(best[i] || 0, c); });
					});
				});
				var found = [];
				lacking.forEach(function (x) {
					var low = null, z = more[x[0]] || [];
					best.forEach(function (b, i) {
						var a = (bare[x[0]] || [])[i] || 0, c = z[i] || 0;
						if (c > a + 0.005 && a < LANDSAT7_FILL * (alone ? 1 : b) && (!low || a < low[0] || (a === low[0] && c < low[1]))) low = [a, c];
					});
					if (low) found.push([x[0], x[1], low]);
					else if (gaps[x[0]] && z.some(Boolean)) found.push([x[0], x[1], gaps[x[0]]]);
					else {
						var most = (few[x[0]] || []).map(function (i) { return [days[x[0]][i], (longer[x[0]] || [])[i]]; }).filter(function (d) {
							return d[1] && d[1][0] > d[0][0];
						}).sort(function (a, b) { return a[0][0] - b[0][0] || a[1][0] - b[1][0]; })[0];
						if (most) found.push([x[0], x[1], most[0][0] + ' to ' + most[1][0] + ' of its ' + most[0][1] + ' days']);
					}
				});
				end(found);
			});
		});
	}

	// coverage.filled_warning: the warning of the steps FOUND ([[first day, day after the last, [coverage without Landsat 7,
	// with it] or a text of thin]]) of the spec S that take the images of Landsat 7 after 2003
	function filledWarning(s, found) {
		if (!found.length) return null;
		var e = entryOf(s), step = found.step, percent = function (x) { return pyRound(100 * x, 0) + '%'; };
		var days = found.some(function (x) { return typeof x[2] === 'string' && x[2].indexOf(' to ') > 0; });  // (daysInPart)
		return noteWarning(dataName(e) + ' also takes the images of Landsat 7 after ' + LANDSAT7.slc_failure +
			' (quality landsat7: fill) in ' + found.length + ' step' + (found.length > 1 ? 's' : '') + ', which Landsat 5, 8 and 9 ' +
			'see on less than ' + percent(LANDSAT7_FILL) + ' of the region' + (days ? ' or on less than ' +
			percent(MIN_DAYS) + ' of their days' : '') + ' (in brackets, the region' + (days ? ' or the days' : '') + ' seen without it and with it): ' +
			found.slice(0, MANY_STEPS).map(function (x) {
				return stepLabel(x[0], x[1], step, s.season) + ' (' + (typeof x[2] === 'string' ? x[2] : shareText(x[2][0], LANDSAT7_FILL) + ' to ' +
					percent(x[2][1])) + ')';
			}).join(', ') + (found.length > MANY_STEPS ? ' and ' + (found.length - MANY_STEPS) + ' more' : '') + '. About ' +
			Math.round(100 * LANDSAT7.no_data) + ' % of the pixels of each of its images have no data, in stripes, and its ' +
			'reflectance is that of ETM+, not that of OLI (Roy et al. 2016, https://doi.org/10.1016/j.rse.2015.12.024).', 'Landsat7');
	}
	// The step of STEPS by their days: 'annual' (one in each year), 'monthly' or null
	function guessStep(steps) {
		var years = steps.map(function (x) { return x[0].slice(0, 4); });
		if (years.length > 1 && years.every(function (y, i) { return years.indexOf(y) === i; })) return 'annual';
		function days(x) { return Math.round((date(x[1]) - date(x[0])) / 86400000); }
		if (steps.every(function (x) { return x[0].slice(8) === '01' && days(x) <= 31; })) return 'monthly';
		return steps.every(function (x) { return days(x) > 31; }) ? 'annual' : null;
	}

	// Steps that see a part of the region (coverage.py) ---------------------------------------------------------------

	var MIN_COVERAGE = 0.8;  // coverage.MIN_COVERAGE: of the pixels that the best step of the region sees
	var PART_NAMED = 6;  // coverage.PART_NAMED
	var LESS_COVERAGE = 0.5, JUMP_YEARS = 3;  // coverage.LESS_COVERAGE, JUMP_YEARS

	// coverage.masks_are_data: whether the pixels without data of the spec S are a result, not a gap
	function masksAreData(s, metric, stat) {
		var e = entryOf(s);
		return countsOnly(withMetric(s, metric || s.metric)) || isMelt(metric || s.metric) ||
			String(stat).trim().toLowerCase() === 'count' || Boolean(e.custom) || e.index === 'BURNDATE' ||
			Boolean(e.water_only);
	}

	// coverage.check_least: [the smallest coverage of a step or null, whether it is the default] of MIN_COVERAGE
	function checkLeast(minCoverage) {
		if (minCoverage === null || minCoverage === undefined || (typeof minCoverage === 'string' &&
			['', 'none', 'null'].indexOf(minCoverage.trim().toLowerCase()) >= 0)) return [MIN_COVERAGE, true];
		return [checkMinCoverage(minCoverage), false];
	}

	// coverage.share_text: the SHARE of a region, under LEAST: '64%', or with a decimal where the whole number would be that of
	// LEAST ('less than 80%: 2017 (79.7%)', not (80%))
	function shareText(share, least) {
		for (var digits = 0; digits < 2; digits++) {
			var text = pyRound(100 * share, digits).toFixed(digits);
			if (share >= least || Number(text) < 100 * least - 1e-9) return text + '%';
		}
		return (Math.ceil(1000 * least - 1e-6) / 10 - 0.1).toFixed(1) + '%';
	}

	// coverage.step_label
	function stepLabel(a, b, step, season) { return stepName(a, step, season); }

	// coverage._names_of: the name of the feature of each of ROWS, those of the same name numbered from the second one
	function namesOf(rows) {
		var seen = {};
		return rows.map(function (r) {
			var key = JSON.stringify([r.region, String(r.date).slice(0, 10), r.period || null]);
			seen[key] = (seen[key] || 0) + 1;
			return seen[key] === 1 ? r.region : r.region + ' (' + seen[key] + ')';
		});
	}

	// coverage._no_data_warning: the warning of the rows found without any pixel with data over their region: EACH and ZONES as in tell
	function emptyRegions(each, zones) {
		var s = each[0].s, step = each[0].step, of = {}, bounds = {}, several = (zones ? Object.keys(zones) : each[0].every).length > 1;
		each.forEach(function (x) {
			x.found.forEach(function (r) {
				var d = String(r.date).slice(0, 10), n = x.name(r);
				if (zones) n = zones[n];
				of[d] = of[d] || [];
				bounds[d] = x.bounds[d];
				if (of[d].indexOf(n) < 0) of[d].push(n);
			});
		});
		var days = Object.keys(of).sort(), many = days.length > 1;
		noteWarning(dataName(entryOf(s)) + ' has no data over ' + someOf(several, zones) + ' in ' + days.length +
			' step' + (many ? 's' : '') + ', which ' + (many ? 'have' : 'has') + ' no value: ' + days.slice(0, MANY_STEPS).map(
			function (d) {
				var names = of[d].sort();
				return stepLabel(bounds[d][0], bounds[d][1], step, s.season) + (several ? ' (' + names.slice(0, 3).join(', ') +
					(names.length > 3 ? ' and ' + (names.length - 3) + ' more' : '') + ')' : '');
			}).join(', ') + (days.length > MANY_STEPS ? ' and ' + (days.length - MANY_STEPS) + ' more' : '') +
			'. There are no images of it, or the pixel filters removed all their pixels.' +
			fillAdvice(s, days.map(function (d) { return bounds[d]; })));
	}

	// coverage._why_no_data, _low_names, never_whole_warning and low_coverage_warning
	function whyNoData(s) {
		var e = entryOf(s), of = e.custom ? {} : filters(e, s.quality);
		var on = FILTERS.filter(function (f) { return of[f]; });
		return !on.length ? 'The others have no data in the images (e.g. ' + otherCover(e) + ', or the edge of the images).' :
			'The pixel filter' + (on.length > 1 ? 's' : '') + ' (' + on.join(', ') + ') may have removed the others, also under a ' +
			'clear sky if their quality flag is not good enough, or they have no data in the images (e.g. ' + otherCover(e) + ', or their edge): ' +
			'compare with the result without the filters.';
	}
	// coverage.FILTER_LOSS, FILTER_OFF, removable, lost_text and _lost_text. The losses of the regions of S (filterLosses) come
	// before, with a request to Earth Engine (withLosses), in s.lost: {name: {now, none, each filter}}
	var FILTER_LOSS = 0.05, LOSS_DAYS = 5 * 366;
	function removable(s) {
		var e = entryOf(s);
		if (e.custom || fixedFilters(e)) return [];
		var on = filters(e, s.quality);
		return FILTERS.filter(function (f) { return on[f]; }).concat(viewZenithOf(e, s.quality) !== null ? ['view_zenith'] : []);
	}
	// coverage.how_off: how to turn the pixel filter F off, first in the tools with a window
	function howOff(f) {
		var zenith = f === 'view_zenith';
		return 'uncheck ' + (zenith ? 'the view zenith angle' : "'" + f + "' in 'Remove pixels with'") + ' (QGIS plugin, Earth Engine app); in ' +
			"code, quality {'" + f + "': false} (command line: " + (zenith ? '--view-zenith off' : '--no-' + f) + ')';
	}
	function lostText(s, name, lost) {
		var on = removable(s), many = on.length > 1, now = lost.now, none = lost.none;
		function text(f) { return f.replace('_', ' '); }
		function of(f) { return lost[f] === undefined ? now : lost[f]; }
		function pct(x) { return pyRound(100 * x, 0) + '%'; }
		var names = on.map(text).join(', ');
		if (none - now < FILTER_LOSS) {
			return 'Its pixel filter' + (many ? 's' : '') + ' (' + names + ') ' + (many ? 'do' : 'does') + ' not explain it: without ' +
				(many ? 'them' : 'it') + ', ' + pct(none) + ' of ' + name + ' has data. The rest has none in the images (e.g. ' + otherCover(entryOf(s)) + ', or ' +
				'their edge).';
		}
		var main = on.reduce(function (a, f) { return of(f) > of(a) ? f : a; });
		var gain = of(main) - now;
		if (gain < FILTER_LOSS) {
			return 'Its pixel filters (' + names + ') remove ' + pct(none - now) + ' of ' + name + ' (' + pct(none) + ' has data without ' +
				'them), but several of them the same pixels: turning off only one changes little. Compare with the result without them.';
		}
		return 'The ' + text(main) + ' filter removes ' + pct(gain) + ' of ' + name + (many ? ', the most of its filters' : '') +
			': without it, ' + pct(of(main)) + " has data. To turn it off: " + howOff(main) + '.' + (main !== 'water' ? ' But that brings back the ' +
			'pixels that it flags as bad: a longer step or another season is safer.' : waterPermanent(s.quality) ? '' :
			" Or remove only the permanent water: quality {'water': 'permanent'} (command line: --water permanent).");
	}
	// coverage._lowest_text: what the warning of the steps FOUND (rows) seen in part adds of the lowest one alone: the filter that
	// removes most of its region (s.lostSteps, from series). '' without its losses, or when the filters are not what its coverage
	// depends on. ZONES: the names of the zones in the text; ONE: whether the warning names only one step (by default, those of FOUND)
	function lowestText(s, found, bounds, step, name, zones, one) {
		var x = lowestStep(found, name);
		var lost = x && (s.lostSteps || []).filter(function (l) {
			return l.name === x[0] && l.day === x[2] && Math.abs(l.lost.seen - x[1]) < 1e-9;
		})[0];
		if (!lost || Math.abs(lost.lost.now - x[1]) >= FILTER_LOSS || !removable(s).length) return '';
		if (one === undefined) one = found.every(function (r) { return String(r.date).slice(0, 10) === x[2]; });
		var text = lostText(s, zones ? zones[x[0]] : x[0], lost.lost);
		return ' In ' + stepLabel(bounds[x[2]][0], bounds[x[2]][1], step, s.season) + (one ? '' : ', the lowest one') + ': ' +
			text.charAt(0).toLowerCase() + text.slice(1);
	}
	// [name, coverage, first day] of the row of ROWS with the smallest coverage above 0 (NAME: a function of the row), or undefined
	function lowestStep(rows, name) {
		return rows.filter(function (r) { return r.coverage > 0; }).map(function (r) {
			return [name(r), r.coverage, String(r.date).slice(0, 10)];
		}).sort(function (a, b) {
			return a[1] - b[1] || (a[2] < b[2] ? -1 : a[2] > b[2] ? 1 : a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
		})[0];
	}
	function whyLow(s, low, zones) {  // (seen: the coverage of the region in the step of its losses)
		var x = low.slice().sort(byCoverage)[0], lost = (s.lost || {})[x[0]];
		return lost && lost.now !== undefined && lost.none !== undefined && Math.abs(lost.seen - x[1]) < 1e-9 && removable(s).length ?
			lostText(s, zones ? zones[x[0]] : x[0], lost) : whyNoData(s);
	}
	// timeseries.filter_losses: a feature per region with the fraction of its pixels with data in the images of STEPS, as one:
	// 'now', without any of the filters that can be turned off ('none') and without each one
	function filterLosses(s, regions, steps, scale, crs, area) {
		var on = removable(s), geom = regions.geometry(), sets = {now: [], none: on};
		on.forEach(function (f) { sets[f] = [f]; });
		var first = steps.map(function (st) { return st[0]; }).sort()[0], end = steps.map(function (st) { return st[1]; }).sort().pop();
		var base = {};
		for (var k in s) base[k] = s[k];
		base.metric = 'count';
		base.season = null;
		base.period = [first, iso(addDays(date(end), -1))];
		var dates = steps.length === 1 ? ee.Filter.date(steps[0][0], steps[0][1]) : ee.Filter.or.apply(null, steps.map(function (st) {
			return ee.Filter.date(st[0], st[1]);
		}));
		var img = ee.Image.cat(Object.keys(sets).map(function (name) {
			var out = {}, quality = {}, q;
			for (var k in base) out[k] = base[k];
			for (q in s.quality || {}) quality[q] = s.quality[q];
			sets[name].forEach(function (f) { quality[f] = false; });
			out.quality = quality;
			return collection(out, geom, scale).filter(dates).select('value').count().gt(0).unmask(0).rename(name);
		}));
		var kept = whereMask(s, geom, scale);
		return (kept ? img.updateMask(kept) : img).reduceRegions(withGrid({collection: regions, reducer: ee.Reducer.mean(),
			tileScale: 4}, gridArgs(entryOf(s), scale, crs, area)));
	}
	// Puts in s.lost the losses (filterLosses) of the region of COVERS ([[name, coverage, steps]], the names as in namesOf) of the
	// smallest coverage, under LEAST, and calls DONE; without them if none is under it or Earth Engine cannot compute them
	function withLosses(s, covers, least, regions, scale, crs, area, done) {
		var low = covers.filter(function (x) { return x[1] > 0 && x[1] < least; }).sort(byCoverage)[0];
		s.lost = null;
		lossesOf(s, low, regions, scale, crs, area, function (lost) {
			if (lost) {
				s.lost = {};
				s.lost[low[0]] = lost;
			}
			done();
		});
	}
	// The losses (filterLosses) of the region of LOW ([name, coverage, steps]), with its coverage (seen), to DONE; null without LOW
	// or when Earth Engine cannot compute them (coverage._losses)
	function lossesOf(s, low, regions, scale, crs, area, done) {
		var days = low ? low[2].reduce(function (n, st) { return n + (date(st[1]) - date(st[0])) / 864e5; }, 0) : 0;
		if (!days || days > LOSS_DAYS || isStatic(s) || masksAreData(s, s.metric) || !removable(s).length) return done(null);
		var losses;
		try {
			losses = withNotes(noNotes(), function () { return filterLosses(s, regions, low[2], scale, crs, area); });  // its warnings are already given
		} catch (e) {
			return done(null);
		}
		losses.evaluate(function (fc, error) {
			var found = null;
			if (!error && fc) {
				var names = namesOf(fc.features.map(function (f) { return {region: String(f.properties.name), date: ''}; }));
				fc.features.forEach(function (f, i) {
					if (names[i] !== low[0]) return;  // the step is that of this region
					found = f.properties;
					found.seen = low[1];
				});
			}
			done(found);
		});
	}
	// Puts in s.lostSteps the losses of the lowest step of ROWS (a series of the METRIC of S over STEPS) among those that the warning of seenInPart
	// names, for lowestText: [{name, day, lost}], and calls DONE. PART: {left: the first days of the steps that lose their value
	// afterwards (partialSums), least: min_coverage}. And in s.seenDates the days with data of each step (datesWithData), for daysInPart
	function withLowest(s, metric, rows, steps, part, regions, scale, crs, area, done) {
		s.seenDates = null;
		var noted = NOTES;
		lowestOf(s, metric, rows, steps, part, regions, scale, crs, area, function () {
			withNotes(noted, function () {
				datesWithData(withMetric(s, metric), regions, steps, scale, crs, area, function (seen) {
					s.seenDates = seen;
					done();
				});
			});
		});
	}
	function lowestOf(s, metric, rows, steps, part, regions, scale, crs, area, done) {
		s.lostSteps = null;
		var c, names = namesOf(rows), best = {}, left = part.left || [];
		try {
			c = checkLeast(part.least);
		} catch (e) {
			return done();  // its error comes with the warning
		}
		function name(r) { return names[rows.indexOf(r)]; }
		rows.forEach(function (r, i) { best[names[i]] = Math.max(best[names[i]] || 0, r.coverage || 0); });
		var low = c[0] === null ? null : lowestStep(rows.filter(function (r, i) {
			return r.value !== null && r.value !== undefined && r.n_images !== 0 && left.indexOf(String(r.date).slice(0, 10)) < 0 &&
				r.coverage < c[0] * (c[1] ? best[names[i]] : 1) - 1e-9;
		}), name);
		if (!low) return done();
		lossesOf(withMetric(s, metric), [low[0], low[1], steps.filter(function (st) { return st[0] === low[2]; })], regions, scale, crs, area,
			function (lost) {
				if (lost) s.lostSteps = [{name: low[0], day: low[2], lost: lost}];
				done();
			});
	}
	// withLosses for the ROWS of regionStats of S: the images of its whole period
	function statsLosses(s, rows, regions, scale, crs, area, done) {
		var days = s.period ? windows(s.period, s.season).map(function (w) { return [iso(w[1]), iso(w[2])]; }) : [];
		var names = namesOf(rows);
		withLosses(s, rows.map(function (r, i) { return [names[i], r.coverage, days]; }), days.length ? LOW_COVERAGE : 0, regions, scale, crs, area, done);
	}
	function byCoverage(a, b) { return a[1] - b[1] || (a[0] < b[0] ? -1 : 1); }
	function lowNames(low, zones) {
		var more = low.length - PART_NAMED;
		low.sort(byCoverage);
		return low.slice(0, PART_NAMED).map(function (x) { return pyRound(100 * x[1], 0) + '% of ' + (zones ? zones[x[0]] : x[0]); }).join(', ') +
			(more > 0 ? ' and ' + more + ' more ' + (zones ? 'zone' : 'region') + (more > 1 ? 's' : '') : '');
	}
	function neverWhole(s, best, least, byDefault) {
		var low = Object.keys(best).map(function (n) { return [n, best[n]]; }).filter(function (x) {
			return x[1] > 0 && x[1] < (byDefault ? least : LOW_COVERAGE) && (byDefault || x[1] >= (least || 0));
		});
		if (low.length) {
			tell(neverWholeText, {s: s, low: low.sort(byCoverage), byDefault: byDefault});
		}
	}
	// coverage._never_whole: EACH and ZONES as in tell
	function neverWholeText(each, zones) {
		var x = each.slice().sort(function (a, b) { return byCoverage(a.low[0], b.low[0]); })[0];  // that of the lowest one
		var low = each.reduce(function (a, y) { return a.concat(y.low); }, []);
		noteWarning('No step of ' + dataName(entryOf(x.s)) + ' has data on more than ' + lowNames(low, zones) + ': the values are those ' +
			'of that part, and may not be those of the whole ' + (zones ? 'zone' : 'region') + (x.byDefault ? ', and the coverage of each step is compared ' +
			'with it' : '') + '. ' + whyLow(x.s, x.low, zones));
	}
	function lowCoverageOf(s, rows) {
		var names = namesOf(rows);
		var low = rows.map(function (r, i) { return [names[i], r.coverage]; }).filter(function (x) {
			return x[1] > 0 && x[1] < LOW_COVERAGE;
		});
		if (low.length && !isStatic(s) && !masksAreData(s)) {
			noteWarning(dataName(entryOf(s)) + ' has data only on ' + lowNames(low) + ': the statistics are those of that part, and ' +
				'may not be those of the whole region. ' + whyLow(s, low));
		}
	}

	// coverage.seen_in_part: {rows, partial}: the steps of the ROWS of a series of the spec S (with coverage) over STEPS of
	// STEP whose value is that of a part of their region, without their value (LEFT_OUT: the analyses that compare steps)
	// or with it and low_coverage (1), and the warning that names them (COMMON: the rows are of common pixels; 'none': the tool has not got them, as the field app). partial: [{region, step, label, coverage, n_images, left_out}]
	// Then, those with data on a part of their days (daysInPart, with s.seenDates of withLowest), which keep their value
	function seenInPart(s, rows, steps, step, minCoverage, stat, leftOut, today, common) {
		var names = namesOf(rows), seen = s.seenDates || {}, spans = rows.map(function (r, i) {
			return seen[names[i] + '|' + String(r.date).slice(0, 10)];
		});
		var out = coverageInPart(s, rows, steps, step, minCoverage, stat, leftOut, today, common);
		if (!spans.some(Boolean)) return out;
		function key(p) { return [p.region, p.step, p.period || ''].join('|'); }
		var told = out.partial.map(key), few = daysInPart(s, out.rows.map(function (r, i) {
			return spans[i] ? copied(r, {seen: spans[i]}) : r;
		}), steps, step, leftOut);
		return {rows: few.rows, partial: out.partial.concat(few.partial.filter(function (p) { return told.indexOf(key(p)) < 0; }))};
	}
	function copied(r, more) {
		var o = {}, k;
		for (k in r) o[k] = r[k];
		for (k in more) o[k] = more[k];
		return o;
	}

	// The years and seasons with data on a part of their days -----------------------------------------------------------

	var MIN_DAYS = 0.5, SHORT_SEASON = 59, DAYS_PIXELS = 2000;  // coverage.MIN_DAYS, SHORT_SEASON; timeseries.DAYS_PIXELS

	// coverage.sees_days: whether daysInPart says something of the STEPS of the spec S
	function seesDays(s, steps) {
		var e = entryOf(s);
		return Boolean(!e.custom && steps.length && !countsOnly(s) && !isMelt(s.metric) && IRREGULAR.indexOf(e.sensor) >= 0 &&
			IRREGULAR.indexOf(e.col) < 0 && !e.static && !isYearly(e) && longSteps(steps).length);
	}
	// coverage.long_steps: those of STEPS of SHORT_SEASON days or more (the period may cut the first or the last one)
	function longSteps(steps) {
		return steps.filter(function (st) { return dayCount(st[0], st[1]) >= SHORT_SEASON; });
	}
	// coverage.days_not_seen_warning: FILL, that quality landsat7 'fill' only looked at the region seen
	function daysNotSeen(s, fill) {
		var what = s.season && s.season.length ? 'season' : 'year';
		return noteWarning('Earth Engine could not compute on which days each ' + what + ' of ' + dataName(entryOf(s)) + ' has data, so ' + (fill ?
			"landsat7 'fill' only looked at how much of the region is seen: repeat the analysis, or try a smaller region or fewer years." :
			'a ' + what + ' seen only on a few days would not be named here: look at n_images, or try a smaller region or fewer years.'));
	}
	function dayCount(a, b) { return Math.round((date(b) - date(a)) / 86400000); }

	// timeseries.days_seen: when each of STEPS of the spec S has data over each of REGIONS, after the pixel filters, to DONE: {name (as
	// in namesOf) + '|' + first day: [first day, last day]}, the medians of its pixels (a sample of them: DAYS_PIXELS). {} when it
	// does not apply (seesDays) or Earth Engine cannot compute it: then with its warning, and true as the second argument of DONE. AREA: that of the biggest region, or undefined (a small circle)
	function datesWithData(s, regions, steps, scale, crs, area, done) {
		if (!seesDays(s, steps)) return done({});
		steps = longSteps(steps);
		var noted = NOTES, native = Number(entryOf(s).m), whole = copied(withMetric(s, 'mean'), {season: null});
		function fail() {
			withNotes(noted, function () { daysNotSeen(s); });
			done({}, true);
		}
		if (s.where) {  // the conditions keep the period and the season of S, as in its values (whereSpecs)
			whole.where = [].concat(s.where).map(function (c) {
				var e = c.ref && byRef(c.ref);
				if (!e || e.static || isCategorical(e)) return c;
				return copied(c, {period: c.period || s.period, season: c.season !== undefined ? c.season : s.season});
			});
		}
		// (the steps may be of two periods: those of a comparison, bothPeriods)
		whole.period = [steps.map(function (st) { return st[0]; }).sort()[0], iso(addDays(date(steps.map(function (st) { return st[1]; }).sort().pop()), -1))];
		function request(some) {
			return withNotes(noNotes(), function () {  // the images again: their own warnings are already given
				var col = collection(whole, regions.geometry(), native);
				return ee.Image.cat(some.map(function (st, i) {
					// (an image without data, so that a step without images has its bands too)
					var none = ee.ImageCollection([ee.Image(0).toInt16().updateMask(0).rename('day')]);
					return col.filterDate(st[0], st[1]).map(function (img) {
						var n = ee.Image.constant(ee.Number(img.date().difference(ee.Date(st[0]), 'day')).floor()).toInt16();
						return n.updateMask(ee.Image(img).select('value').mask()).rename('day');
					}).merge(none).reduce(ee.Reducer.minMax()).rename(['first' + i, 'last' + i]);
				})).reduceRegions({collection: regions, reducer: ee.Reducer.median(), crs: crs, tileScale: 4,
					scale: Math.max(scale || native, Math.sqrt((area || 0) / DAYS_PIXELS))});
			});
		}
		var out = {};
		function ask(some, attempt, next) {  // in halves when they are too many for one request
			var found;
			try { found = request(some); } catch (e) { return fail(); }
			found.evaluate(function (fc, error) {
				if (error || !fc || !fc.features) {
					var msg = String(error).toLowerCase(), has = function (e) { return msg.indexOf(e) >= 0; };
					if (SPLIT_ERRORS.some(has) && some.length > 1) {
						var half = Math.floor(some.length / 2);
						return ask(some.slice(0, half), 0, function () { ask(some.slice(half), 0, next); });
					}
					if (attempt >= 3 || !RETRY_ERRORS.some(has)) return fail();
					return setTimeout(function () { ask(some, attempt + 1, next); }, Math.pow(2, attempt) * 5000);
				}
				var names = namesOf(fc.features.map(function (f) { return {region: String(f.properties.name), date: ''}; }));
				fc.features.forEach(function (f, j) {
					some.forEach(function (st, i) {
						var a = f.properties['first' + i], b = f.properties['last' + i];
						if (a === undefined || a === null || b === undefined || b === null) return;
						out[names[j] + '|' + st[0]] = [a, b].map(function (d) { return iso(addDays(date(st[0]), pyRound(d, 0))); });
					});
				});
				next();
			});
		}
		ask(steps, 0, function () { done(out); });
	}

	// coverage.days_share: [the days from the first to the last of SEEN, those of the step from START to END, their fraction]
	function daysShare(seen, start, end) {
		var n = dayCount(seen[0], seen[1]) + 1, of = dayCount(start, end);
		return [n, of, n / of];
	}

	// coverage.short_spans: [the keys of SPANS ({step: fraction}) with less than MIN_DAYS of what the best one has, whether that
	// one has less than MIN_DAYS of its own days (then, no step)]
	function shortSpans(spans) {
		var keys = Object.keys(spans), best = keys.reduce(function (b, k) { return Math.max(b, spans[k]); }, 0);
		return keys.length && best < MIN_DAYS ? [[], true] : [keys.filter(function (k) { return spans[k] < MIN_DAYS * best - 1e-9; }), false];
	}

	// coverage._days_warning: EACH and ZONES as in tell
	function daysWarning(each, zones) {
		var q = each[0], s = q.s, ends = q.ends, what = s.season && s.season.length ? 'season' : 'year', of = {}, seen = {}, mine = {}, steps = {};
		for (var z in zones || {}) mine[zones[z]] = {};
		each.forEach(function (y) {
			for (var d in y.steps) steps[d] = true;
			y.found.forEach(function (f) {  // of each step, the region that sees the fewest of its days
				if (!of[f.day] || f.x[2] < of[f.day].x[2]) of[f.day] = f;
				(seen[f.day] = seen[f.day] || {})[f.seen.join()] = true;
				if (zones) mine[zones[f.name]][f.day] = true;
			});
		});
		function label(d) { return stepLabel(d, ends[d], q.step, s.season); }
		var by = zones ? byZone(mine, label) : {days: of, shared: false, text: ''}, days = Object.keys(by.days).sort(), every = Object.keys(of).sort();
		var has = days.length === 1, one = every.length === 1, it = one ? 'it' : 'them', several = q.regions.length > 1;
		var first = days.slice().sort(function (a, b) { return of[a].x[2] - of[b].x[2] || (a < b ? -1 : 1); }).slice(0, PART_NAMED).sort();
		noteWarning(days.length + ' of the ' + Object.keys(steps).length + ' steps of ' + dataName(entryOf(s)) + ' ' + (has ? 'has' : 'have') + ' data on only a part of ' +
			(has ? 'its ' : 'their ') + what + (has ? '' : 's') + (by.shared ? ' in all the zones' : several || zones ? ' in ' + someOf(true, zones) : '') + ': ' + first.map(function (d) {
				var f = of[d], x = f.x;  // (the same dates in every zone: those of all of them)
				return label(d) + ' (' + (several || (zones && Object.keys(seen[d]).length > 1) ? (zones ? zones[f.name] : f.name) + ': ' : '') + f.seen[0] + ' to ' + f.seen[1] +
					', ' + x[0] + ' of its ' + x[1] + ' days)';
			}).join(', ') + (days.length > PART_NAMED ? ', and ' + (days.length - PART_NAMED) + ' more with more days' : '') + '. ' + by.text +
			(one ? 'Its value is that' : 'Their values are those') + ' of those days, maybe of another time of the year, and may look like a change: ' +
			(q.leftOut === 'map' ? 'the map takes ' + it + ' with the others.' : q.leftOut === 'period' ? 'a part of the difference between the periods ' +
			'may be of the season.' : q.leftOut ? (one ? 'it is' : 'they are') + ' in the analysis with the others.' : 'do not compare ' + it +
			' with the others.') + fillAdvice(s, every.map(function (d) { return [d, ends[d]]; })));
	}
	// coverage._never_half: EACH and ZONES as in tell
	function neverHalf(each, zones) {
		var s = each[0].s, what = s.season && s.season.length ? 'season' : 'year';
		var never = each.reduce(function (a, x) { return a.concat(x.never); }, []).sort(function (a, b) { return a[1][2] - b[1][2] || (a[0] < b[0] ? -1 : 1); });
		noteWarning('No step of ' + dataName(entryOf(s)) + ' has data on half of its ' + what + ' in ' + (zones ? zones[never[0][0]] : never[0][0]) +
			(never.length > 1 ? ' and ' + (never.length - 1) + ' more' : '') + ' (at most on ' + never[0][1][0] + ' of ' + never[0][1][1] +
			' days, from the first to the last one): the values are those of a part of the ' + what + ', maybe not the same one in every step.');
	}

	// coverage.days_in_part: {rows, partial}: the ROWS of a series of S (with seen: [first day, last day] with data), without it and
	// with low_coverage (1) in the years or seasons with data on a part of their days, and the warning that names them
	function daysInPart(s, rows, steps, step, leftOut) {
		var ends = {}, by = {}, names = namesOf(rows), all = {}, found = {}, never = [];
		function day(r) { return String(r.date).slice(0, 10); }
		steps.forEach(function (st) { ends[st[0]] = st[1]; });
		rows.forEach(function (r, i) {
			if (!r.seen || r.value === null || r.value === undefined || r.partial || !ends[day(r)]) return;
			(by[names[i]] = by[names[i]] || {})[i] = daysShare(r.seen, day(r), ends[day(r)]);
			all[day(r)] = true;
		});
		var regions = Object.keys(by);
		regions.forEach(function (n) {
			var spans = {};
			Object.keys(by[n]).forEach(function (i) { spans[i] = by[n][i][2]; });
			var short = shortSpans(spans);
			short[0].forEach(function (i) { found[i] = by[n][i]; });
			if (short[1]) {
				never.push([n, Object.keys(by[n]).map(function (i) { return by[n][i]; }).reduce(function (a, b) { return b[2] > a[2] ? b : a; })]);
			}
		});
		if (Object.keys(found).length) {
			tell(daysWarning, {s: s, step: step, ends: ends, leftOut: leftOut, regions: regions, steps: all, found: Object.keys(found).map(Number).map(function (i) {
				return {day: day(rows[i]), name: names[i], seen: rows[i].seen, x: found[i]};
			})});
		}
		if (never.length) tell(neverHalf, {s: s, never: never});
		function none(x) { return x === null || x === undefined; }
		return {
			rows: rows.map(function (r, i) {
				if (!r.seen) return r;
				var o = copied(r, found[i] ? {low_coverage: 1} : {});
				delete o.seen;
				return o;
			}),
			partial: rows.map(function (r, i) {
				if (!found[i]) return null;
				var p = {region: names[i], step: day(r), label: stepLabel(day(r), ends[day(r)], step, s.season), coverage: none(r.coverage) ? null :
					pyRound(r.coverage, 4), n_images: none(r.n_images) ? null : r.n_images, left_out: false, data_from: r.seen[0], data_to: r.seen[1]};
				if (r.period) p.period = r.period;
				return p;
			}).filter(Boolean)
		};
	}

	function coverageInPart(s, rows, steps, step, minCoverage, stat, leftOut, today, common) {
		var c = checkLeast(minCoverage), least = c[0], byDefault = c[1];
		function day(r) { return String(r.date).slice(0, 10); }
		function none(v) { return v === null || v === undefined; }
		aerosolsWarning(s, rows, steps);  // before it takes any step out (services._seen_in_part)
		var covered = rows.filter(function (r) { return !none(r.coverage); });
		if (!covered.length || isStatic(s) || (countsOnly(s) && (byDefault || least === null))) return {rows: rows, partial: []};
		var keep = !leftOut || (byDefault && masksAreData(s, s.metric, stat));
		var best = {}, ends = {}, images = {}, bounds = {}, empty = {};
		var names = namesOf(rows), every = [];
		function name(r) { return names[rows.indexOf(r)]; }
		names.forEach(function (n) { if (every.indexOf(n) < 0) every.push(n); });
		covered.forEach(function (r) { best[name(r)] = Math.max(best[name(r)] || 0, r.coverage); });
		if (!masksAreData(s, s.metric, stat)) neverWhole(s, best, least, byDefault);
		if (least === null) return {rows: rows, partial: []};
		steps.forEach(function (st) { ends[st[0]] = st[1]; });
		rows.forEach(function (r) {
			if (!none(r.n_images)) images[day(r)] = Math.max(images[day(r)] || 0, r.n_images);
		});
		covered.forEach(function (r) { bounds[day(r)] = [day(r), ends[day(r)] || iso(addDays(date(day(r)), 1))]; });
		thin(s, Object.keys(bounds).filter(function (d) { return images[d] === 0; }).map(function (d) { return bounds[d]; }),
			images, today).forEach(function (st) { empty[st[0]] = true; });
		var found = covered.filter(function (r) {
			return empty[day(r)] || (images[day(r)] !== 0 && r.coverage < least * (byDefault ? best[name(r)] : 1) - 1e-9);
		});
		var some = found.filter(function (r) { return !none(r.value); });
		if (some.length) {
			tell(partWarning, {s: s, found: some, covered: covered, bounds: bounds, step: step, least: least, byDefault: byDefault, keep: keep,
				leftOut: leftOut, name: name, stat: stat, common: common});
		}
		var nothing = masksAreData(s, s.metric, stat) ? [] : found.filter(function (r) {
			return !r.coverage && none(r.value) && !empty[day(r)];
		});
		if (nothing.length) tell(emptyRegions, {s: s, found: nothing, bounds: bounds, step: step, name: name, every: every});
		return {
			rows: rows.map(function (r) {
				if ((keep ? some : found).indexOf(r) < 0) return r;
				var o = {};
				for (var k in r) o[k] = r[k];
				if (keep) o.low_coverage = 1; else o.value = null;  // kept: its point is hollow
				return o;
			}),
			partial: found.map(function (r) {
				var b = bounds[day(r)], p = {region: name(r), step: b[0], label: stepLabel(b[0], b[1], step, s.season),
					coverage: pyRound(r.coverage, 4), n_images: none(r.n_images) ? null : r.n_images, left_out: !keep || none(r.value)};
				if (r.period) p.period = r.period;
				return p;
			})
		};
	}

	// coverage.aerosols_warning: the warning that the steps of Landsat 8 and 9 of the ROWS of a series of the spec S over STEPS
	// have data on less of a region than those of Landsat 5 and 7, by more than AEROSOLS_LOST on average, with the filter of
	// aerosols on, which only Landsat 8 and 9 have; or null
	var AEROSOLS_LOST = 0.03;
	function aerosolsWarning(s, rows, steps) {
		var e = entryOf(s);
		if (e.custom || e.col !== 'LANDSAT' || e.static || countsOnly(s) || !filters(e, s.quality).aerosols) return null;
		var found = coverageParts(e, s.quality) || [], group = {}, by = {}, names = namesOf(rows), lost = [];
		steps.forEach(function (st) {
			var seen = {}, last = iso(addDays(date(st[1]), -1));
			found.forEach(function (p) { if (overlaps(p, st[0], last)) seen[/\/LC0[89]\//.test(p[0]) ? 'now' : 'old'] = true; });
			var k = Object.keys(seen);
			if (k.length === 1) group[st[0]] = k[0];
		});
		rows.forEach(function (r, i) {
			var day = String(r.date).slice(0, 10);
			if (!group[day] || r.coverage === null || r.coverage === undefined || r.n_images === 0) return;
			var g = by[names[i]] || (by[names[i]] = {old: [], now: []});
			g[group[day]].push(r.coverage);
		});
		function mean(v) { return v.reduce(function (t, x) { return t + x; }, 0) / v.length; }
		Object.keys(by).forEach(function (n) {
			var g = by[n];
			if (g.old.length && g.now.length && mean(g.old) - mean(g.now) > AEROSOLS_LOST) lost.push([mean(g.now) - mean(g.old), n, mean(g.old), mean(g.now)]);
		});
		return lost.length ? tell(aerosolsLost, {s: s, lost: lost}) : null;
	}
	// coverage._aerosols_lost: EACH and ZONES as in tell
	function aerosolsLost(each, zones) {
		var lost = each.reduce(function (a, x) { return a.concat(x.lost); }, []);
		lost.sort(function (a, b) { return a[0] - b[0] || (a[1] < b[1] ? -1 : 1); });
		var n = lost[0][1];
		return noteWarning('The steps of Landsat 8 and 9 of ' + dataName(entryOf(each[0].s)) + ' have data on ' + pyRound(100 * lost[0][3], 0) +
			'% of ' + (zones ? zones[n] : n) + ' on average, and those of Landsat 5 and 7 on ' + pyRound(100 * lost[0][2], 0) + '%' +
			(lost.length > 1 ? ' (and less also in ' + (lost.length - 1) + ' more ' + (zones ? 'zone' : 'region') + (lost.length > 2 ? 's' : '') + ')' : '') +
			'. The aerosols filter, on, may be the cause: only Landsat 8 and 9 have it, and it also removes some land covers ' +
			'(greenhouses, salt pans, water, shaded slopes), so a part of a change between both may come from the pixels lost. See ' +
			'if the result holds without it: ' + howOff('aerosols') + '.');
	}

	// coverage.jump: [the first day from which the coverage is another, whether it is greater] when that of the regions jumps at
	// a date, the same in all of those with steps left out (FOUND, of the rows COVERED), with JUMP_YEARS or more different years on each side; or null
	function jump(found, covered, name) {
		function years(part) {
			var out = {};
			part.forEach(function (x) { out[x[0].slice(0, 4)] = true; });
			return Object.keys(out).length;
		}
		var by = {}, dates = {}, names, k;
		covered.forEach(function (r) {
			if (r.value === null || r.value === undefined) return;
			(by[name(r)] = by[name(r)] || []).push([String(r.date).slice(0, 10), found.indexOf(r) >= 0]);
		});
		names = Object.keys(by);
		for (var i = 0; i < names.length; i++) {
			var steps = by[names[i]].sort(function (a, b) { return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] - b[1]; });
			if (!steps.some(function (x) { return x[1]; })) continue;
			for (k = 0; k < steps.length && steps[k][1] === steps[0][1]; k++);
			if (k === steps.length) return null;
			for (var j = k; j < steps.length; j++) if (steps[j][1] === steps[0][1]) return null;
			if (Math.min(years(steps.slice(0, k)), years(steps.slice(k))) < JUMP_YEARS) return null;
			dates[steps[k][0] + steps[0][1]] = [steps[k][0], steps[0][1]];
		}
		var out = Object.keys(dates);
		return out.length === 1 ? dates[out[0]] : null;
	}

	// coverage._most_left_out: how to keep more of the steps FOUND left out: with the common pixels when the coverage jumps at a
	// date; else, if they are more than half, with what this analysis does not use yet (CANCOMMON, COMMON: whether it could and does
	// compare common pixels)
	function mostLeftOut(found, covered, bounds, step, least, byDefault, name, canCommon, common, season) {
		function days(rows) {
			var out = {};
			rows.forEach(function (r) { out[String(r.date).slice(0, 10)] = true; });
			return Object.keys(out).length;
		}
		var valued = covered.filter(function (r) { return r.value !== null && r.value !== undefined; });
		var most = 2 * days(found) > days(valued), text = most ? ' That is more than half of the steps with a value' : '';
		var at = common ? null : jump(found, covered, name);
		if (at && (canCommon || !found.some(function (r) { return r.period; }))) {
			return text + (text ? '.' : '') + ' From ' + stepLabel(bounds[at[0]][0], bounds[at[0]][1], step, season) + ' on, the steps see ' +
				(at[1] ? 'more' : 'less') + ' of the region than before, as when the images, their processing or what the pixel filters remove changes: ' + (canCommon ?
				'compare the common pixels (common_pixels true, with min_coverage 0) and look whether their values jump on that date too.' : 'compare only the steps of one side of that date.');
		}
		if (!most) return '';
		var ways = step === 'annual' ? [] : ['a longer step (e.g. annual, with a season)'];
		if ((byDefault || least > LESS_COVERAGE) && valued.filter(function (r) { return r.coverage >= LESS_COVERAGE; }).length >
			valued.filter(function (r) { return found.indexOf(r) < 0; }).length) {
			ways.push('a smaller min_coverage (e.g. ' + LESS_COVERAGE + ')');
		}
		if (canCommon && !common) ways.push('common_pixels with min_coverage 0');
		if (common) {  // the smaller one is not needed: each step is compared with the same pixels
			ways = ways.filter(function (w) { return w.indexOf('min_coverage') < 0; }).concat('min_coverage 0, as the common pixels are on,');
		}
		return text + (ways.length ? ': ' + (ways.length > 1 ? ways.slice(0, -1).join(', ') + ' or ' : '') + ways[ways.length - 1] +
			' would keep more of them' : '') + '.';
	}

	// coverage._part_warning: the warning of the steps found (rows) seen in part (seenInPart): EACH and ZONES as in tell
	function partWarning(each, zones) {
		var q = each[0], s = q.s, step = q.step, by = {}, bounds = {}, of = {}, regions = {}, all = {};
		function day(r) { return String(r.date).slice(0, 10); }
		for (var z in zones || {}) of[zones[z]] = {};
		each.forEach(function (y) {
			y.found.forEach(function (r) {
				var d = day(r);
				by[d] = Math.min(by[d] === undefined ? 1 : by[d], r.coverage);
				bounds[d] = y.bounds[d];
				if (zones) of[zones[y.name(r)]][d] = true;
			});
			y.covered.forEach(function (r) { regions[y.name(r)] = all[day(r)] = true; });
		});
		function label(d) { return stepLabel(bounds[d][0], bounds[d][1], step, s.season); }
		var shown = zones ? byZone(of, label) : {days: by, shared: false, text: ''}, days = Object.keys(shown.days), every = Object.keys(by).sort();
		var first = days.sort(function (a, b) { return by[a] - by[b] || (a < b ? -1 : 1); }).slice(0, PART_NAMED).sort(), one = every.length === 1;
		var its = one ? 'Its value is that' : 'Their values are those';
		var unlike = ofWater(entryOf(s)) ? 'which may not be like the others' : 'which may be the driest or the greenest ones';
		var text = days.length + ' of the ' + Object.keys(all).length + ' steps of ' + dataName(entryOf(s)) + ' ' +
			(days.length === 1 ? 'has' : 'have') + ' data on less than ' + pyRound(100 * q.least, 1) + '% of ' +
			(shown.shared ? 'every zone' : someOf(zones || Object.keys(regions).length > 1, zones)) +
			(q.byDefault ? ' (of what its best step sees)' : '') + ': ' + first.map(function (d) {
				return label(d) + ' (' + shareText(by[d], q.least) + ')';
			}).join(', ') + (days.length > PART_NAMED ? ', and ' + (days.length - PART_NAMED) + ' more with a greater coverage' : '') +
			'. ' + shown.text;
		if (!q.keep) {
			text += its + ' of the pixels seen, ' + unlike + ', so ' + (one ? 'it is' : 'they are') +
				' left out (min_coverage: another fraction, of all the pixels, or 0 to keep them all).' + halfText(each, zones);
			if (step === 'monthly') {  // e.g. the winter of a mountain with snow
				var parts = zones ? apartZones(each) : each, gone = parts.map(monthsGone), months = {};
				gone.forEach(function (g) { g.forEach(function (m) { months[m] = true; }); });
				months = Object.keys(months).sort();
				var whole = !zones || (parts.length === Object.keys(zones).length && gone.every(function (g) { return g.length === months.length; }));
				if (months.length) {
					text += ' No year is left of month' + (months.length > 1 ? 's ' : ' ') + months.join(', ') + (whole ? '' : ' in some of the zones') + '.';
				}
			}
		} else if (q.leftOut) {  // an analysis that compares steps, of data whose mask may be a result
			text += (one ? 'It is' : 'They are') + ' not left out, because here a pixel without data may be a result, not a gap: ' +
				'give min_coverage to leave them out.';
		} else {
			text += its + ' of the pixels seen, ' + unlike + ': do not compare ' +
				(one ? 'it' : 'them') + ' with the others.';
		}
		function least(y) { return Math.min.apply(null, y.found.map(function (r) { return r.coverage > 0 ? r.coverage : 2; })); }
		var low = each.slice().sort(function (a, b) { return least(a) - least(b); })[0];  // that of the lowest step
		noteWarning(text + fillAdvice(s, every.map(function (d) { return bounds[d]; })) +
			lowestText(low.s, low.found, low.bounds, step, low.name, zones, one));
	}
	// coverage._apart: what partWarning found in EACH call, one for each zone
	function apartZones(each) {
		var out = [];
		each.forEach(function (x) {
			var names = [];
			x.found.forEach(function (r) { if (names.indexOf(x.name(r)) < 0) names.push(x.name(r)); });
			names.forEach(function (n) {
				function mine(r) { return x.name(r) === n; }
				out.push(copied(x, {found: x.found.filter(mine), covered: x.covered.filter(mine)}));
			});
		});
		return out;
	}
	// coverage._months_gone: the months ('01') in which what partWarning FOUND leaves no year
	function monthsGone(found) {
		var months = {};
		found.covered.forEach(function (r) {
			if (r.value === null || r.value === undefined) return;
			var m = String(r.date).slice(5, 7);
			months[m] = months[m] || found.found.indexOf(r) < 0;
		});
		return Object.keys(months).filter(function (m) { return !months[m]; }).sort();
	}
	// coverage._half_text: mostLeftOut of what partWarning found; of several zones, that of the one that loses most of its steps
	function halfText(each, zones) {
		var said = (zones ? apartZones(each) : each).map(function (x) {
			return [-x.found.length / x.covered.length, x.name(x.found[0]), mostLeftOut(x.found, x.covered, x.bounds, x.step, x.least, x.byDefault, x.name,
				String(x.stat || 'mean').trim().toLowerCase() === 'mean' && x.step !== 'daily' && x.common !== 'none',
				Boolean(x.common) && x.common !== 'none', x.s.season)];
		}).filter(function (x) { return x[2]; });
		if (!said.length || !zones) return said.length ? said[0][2] : '';
		said.sort(function (a, b) { return a[0] - b[0] || (a[1] < b[1] ? -1 : 1); });
		var text = said[0][2].trim();
		return ' In ' + zones[said[0][1]] + (said.length > 1 ? ' and ' + (said.length - 1) + ' more' : '') + ': ' + text.charAt(0).toLowerCase() + text.slice(1);
	}

	// The spec REF of a reference period with the steps of Landsat 7 (quality landsat7 'fill') of the other period OTH too, for
	// seenInPart on the rows of both at once: the best step of the region may be of either (services.compare_series)
	function bothPeriods(ref, oth) {
		var steps = [ref, oth].reduce(function (a, s) { return a.concat((s.quality || {}).landsat7_steps || []); }, []);
		if (!steps.length && !oth.lost) return ref;
		var out = {}, q = {}, k;
		for (k in ref) out[k] = ref[k];
		out.lost = {};  // of each region, those of the period whose best step sees more of it (whyLow)
		[ref.lost, oth.lost].forEach(function (lost) {
			for (var n in lost || {}) if (!out.lost[n] || lost[n].seen > out.lost[n].seen) out.lost[n] = lost[n];
		});
		if (!steps.length) return out;
		for (k in ref.quality) q[k] = ref.quality[k];
		q.landsat7_steps = steps;
		out.quality = q;
		return out;
	}

	// timeseries.common_reference: what series needs to compare the steps on common pixels: each pixel minus its own mean of
	// the steps of the REFERENCE (of the period of the spec S) of the same part of the year, before the mean of the region,
	// plus the mean over the region of those means. PART_OF: {first day of a step: its part of the year}
	function commonReference(s, steps, reference, partOfStep) {
		var by = {};
		reference.forEach(function (st) { (by[partOfStep[st[0]]] = by[partOfStep[st[0]]] || []).push(st); });
		var missing = steps.filter(function (st) { return !by[partOfStep[st[0]]]; }).map(function (st) { return st[0]; }).sort();
		if (missing.length) {
			throw new Error('common_pixels: the reference has no step of the part of the year of ' + missing[0] + ', so its ' +
				'pixels have no mean to compare with: give a longer reference');
		}
		return {spec: s, reference: by, partOf: partOfStep};
	}
	// services._common: commonReference without the steps of the reference with a part of their days (partialSums)
	function commonOf(s, steps, reference, partOfStep, step) {
		var left = withNotes(noNotes(), function () { return partialSums(s, reference, s.metric, true, null, step); })
			.map(function (st) { return st[0]; });
		return commonReference(s, steps, reference.filter(function (st) { return left.indexOf(st[0]) < 0; }), partOfStep);
	}
	// services._common_parts: commonOf of the steps of STEP of the spec S (seasonalBins) against those of REFERENCE
	function commonParts(s, reference, step) {
		var bins = seasonalBins(s, step), of = seasonalBins(reference, step), partOfStep = {};
		function span(b) { return [b[2], b[3]]; }
		bins.concat(of).forEach(function (b) { partOfStep[b[2]] = b[0]; });
		return commonOf(reference, bins.map(span), of.map(span), partOfStep, step);
	}
	// timeseries.check_common
	function checkCommon(commonPixels, stat, step) {
		if (!commonPixels) return false;
		if (String(stat).trim().toLowerCase() !== 'mean') {
			throw new Error('common_pixels compares the mean of the region (stat mean), not its ' + stat + ': the ' + stat +
				' of the differences of the pixels is not a difference of the values of the region');
		}
		if (step === 'daily') {
			throw new Error('common_pixels needs steps of 16 days, a month or a year: the mean of each pixel on each calendar ' +
				'day has too few images');
		}
		return true;
	}
	// timeseries._own_mean: the mean on each pixel of the steps of the reference of COMMON of PART of the year
	function ownMean(common, part, geom, scale) {
		var s = common.spec, spans = common.reference[part];
		var col = collection(s, geom, scale), every = unfiltered(s, geom, scale);
		var means = ee.ImageCollection(spans.map(function (st) { return stepImage(s, col, st[0], st[1], every, true); }));
		return means.mean().updateMask(means.count().gte(Math.ceil(spans.length / 2)));
	}

	// variable.sum_days: the days of each image of the spec S when its metric is their sum and each covers several (8, the
	// ET and the LE of MODIS: imageDays), whose collection is then that of perDay; or null
	function sumDays(s) {
		if (String(s.metric).trim().toLowerCase() !== 'sum') return null;
		var e = entryOf(s), several = e.custom ? null : imageDays(e);
		return several ? several[0] : null;
	}

	// variable.with_metric: the spec S with METRIC, on which its collection depends (sumDays)
	function withMetric(s, metric) {
		if (s.metric === metric) return s;
		var out = {};
		for (var k in s) out[k] = s[k];
		out.metric = metric;
		return out;
	}

	// variable.unfiltered: the collection of the spec S without its pixel filters, to count the images of each pixel
	// (share), or null if they take none out of its sum (filteredSum)
	function unfiltered(s, region, res) {
		if (!filteredSum(s).length) return null;
		var out = {}, k;
		for (k in s) out[k] = s[k];
		out.quality = {};
		for (k in s.quality || {}) out.quality[k] = s.quality[k];
		FILTERS.forEach(function (f) { out.quality[f] = false; });
		out.quality.snow_ndsi = null;
		out.quality.scene_clouds = null;
		out.quality.view_zenith = 'off';
		if (noViewZenith(entryOf(s))) delete out.quality.view_zenith;
		out.where = null;
		return collection(out, region, res);
	}

	// variable.step_image: image ('value') of the metric of the spec S of the images of COL (its collection) between START
	// and END (END excluded); with EVERY (unfiltered), masked where the pixel filters leave less than WHOLE_SUM of them;
	// with GAPS, without any value if the collection has a gap (leastOfMap)
	function stepImage(s, col, start, end, every, gaps) {
		var several = sumDays(s);
		var img = wholeSum(reduceSpan(col, s.metric, start, end, null, null, several), col, every, start, end, several);
		return gaps ? enough(img, col, start, end, leastOfMap(s, start, end), several) : img;
	}

	// variable.image, for output pixels of RES metres (by default those of the data); with RGB, the true colour of its
	// images instead (bands red, green and blue: surface reflectance), on the same pixels and with the same metric
	function image(s, region, res, rgb) {
		if (rgb) {
			checkRgb(s);
			var col = collection(s, region, res, true);
			return composite(col, s.metric, s.temporal, s.interannual, s.period, s.season, ['value'].concat(RGB_BANDS))
				.select(RGB_BANDS);
		}
		if (isStatic(s)) {  // a categorical layer: its polygons rasterized (never interpolated), before staticImage
			var img = isCategorical(entryOf(s)) ? categoricalImage(entryOf(s), res) : staticImage(entryOf(s), res);
			var m = whereMask(s, region, res);
			return m ? img.updateMask(m) : img;
		}
		// a comparison (wholePeriod): without the years of each pixel with images missing, nor those with a gap
		var every = s.whole ? unfiltered(s, region, res) : null;
		filteredWarning(s, Boolean(every));
		return composite(collection(s, region, res), s.metric, s.temporal, s.interannual, s.period, s.season, null,
			sumDays(s), every, s.whole ? function (a, b) { return leastOfMap(s, a, b); } : null);
	}

	// Regions (areas.py) --------------------------------------------------------------------------------------------

	var ECOREGIONS = 'RESOLVE/ECOREGIONS/2017';
	var WDPA = 'WCMC/WDPA/current/polygons';
	var WDPA_FIELDS = ['SITE_ID', 'NAME', 'NAME_ENG', 'DESIG', 'DESIG_ENG', 'DESIG_TYPE', 'IUCN_CAT', 'ISO3', 'REP_AREA',
		'STATUS_YR'];
	var STRICT_IUCN = ['Ia', 'Ib', 'II'];  // areas.STRICT_IUCN
	var COARSE_SIDE = 0.15, OUTLINE_MAX_ERROR = 100;  // areas.COARSE_SIDE and OUTLINE_MAX_ERROR
	var DESIG_FIXES = {'Nacional Park': 'National Park'};  // areas.DESIG_FIXES
	var RAMSAR = 'Ramsar Site';  // in DESIG_ENG: «Wetland of International Importance (Ramsar Site)»
	var GAUL = {1: 'FAO/GAUL/2025/level1', 2: 'FAO/GAUL/2025/level2'};  // areas.GAUL
	var GAUL_FIELDS = {1: ['GAUL0_NAME', 'GAUL1_CODE', 'GAUL1_NAME', 'ISO3_CODE', 'DISP_EN'],
		2: ['GAUL0_NAME', 'GAUL1_NAME', 'GAUL2_CODE', 'GAUL2_NAME', 'ISO3_CODE', 'DISP_EN']};
	// municipalities.ASSET: the municipalities of Spain (the administrative units of level 3, of the Instituto
	// Geográfico Nacional), a public table with code (of the INE, 5 digits), name, province, region, national_code and
	// search (the name as municipalityPlain gives it)
	var MUNICIPALITIES = 'projects/ee-ugr-default-project/assets/monitoreo/municipalities_es';
	var MUNICIPALITY_FIELDS = ['code', 'name', 'province', 'region'];
	// the table of each level of the administrative units: FAO GAUL 2025 (1 and 2) and the municipalities of Spain (3)
	var ADMIN_DATASETS = {1: GAUL[1], 2: GAUL[2], 3: MUNICIPALITIES};
	var ISLANDS = 'projects/sat-io/open-datasets/shoreline/big_islands';  // areas.ISLANDS
	// seas.ASSET: the oceans and seas (the sea areas of the IHO, of Marine Regions), a public table with mrgid, name,
	// area_km2 and search (the name as seaPlain gives it)
	var SEAS = 'projects/ee-ugr-default-project/assets/monitoreo/seas_iho';
	var SEA_FIELDS = ['mrgid', 'name', 'area_km2'];
	// seas.GROUPS and GROUP_MAX_ERROR: the seas that the IHO divides into several sea areas, each a region of its own,
	// the union of its areas (metres: the tolerance of the union), by its MRGID in the gazetteer of Marine Regions: the
	// Mediterranean Sea, with the area of its sea areas (km², seas.area_of)
	var SEA_GROUPS = {1905: {name: 'Mediterranean Sea', parts: [4279, 4280, 3324, 3322, 3346, 3363, 3386, 3314, 3351, 3315], area_km2: 2515083}};
	var SEA_GROUP_MAX_ERROR = 100;
	// the tables of the regions whose credits and references the app shows under the region (adminCredits): the
	// administrative units by their level and the seas
	var CITED_REGIONS = {1: GAUL[1], 2: GAUL[2], 3: MUNICIPALITIES, sea: SEAS};
	// areas.LARGE_AREA_KM2, LARGE_PIXEL and NICE_SCALES: the large areas (more than 100,000 km²) are computed by
	// default on pixels of 1 to 10 km (defaultScale)
	var LARGE_AREA_KM2 = 100000;
	var LARGE_PIXEL = [1000, 10000];
	var NICE_SCALES = [];
	for (var ne = 1; ne < 6; ne++) [1, 2, 5].forEach(function (m) { NICE_SCALES.push(m * Math.pow(10, ne)); });
	var WDPA_MAX_ERROR = 10;
	var BIOME_MAX_ERROR = 100;  // areas.BIOME_MAX_ERROR: metres, the tolerance of the union of a biome's ecoregions
	var BIOME_CODES = '1 to 14 or 99 (Rock and Ice)';  // areas.BIOME_CODES: the codes of the biomes, in the messages
	var WITHIN_MAX_ERROR = 100;  // areas.WITHIN_MAX_ERROR: metres, the union of the region of within, the part inside
	// areas.GLOBAL_CRS and WIDE_DEGREES: the CRS (equal area, metres) of the regions whose bounds span more degrees of
	// longitude than that (or cross the antimeridian), too wide for a UTM zone: EPSG:6933 by its WKT, which Earth
	// Engine parses (not its code: "Projection: The CRS of a map projection could not be parsed")
	var GLOBAL_CRS = 'PROJCS["WGS 84 / NSIDC EASE-Grid 2.0 Global",GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433]],PROJECTION["Cylindrical_Equal_Area"],PARAMETER["standard_parallel_1",30],PARAMETER["central_meridian",0],PARAMETER["false_easting",0],PARAMETER["false_northing",0],UNIT["metre",1]]';
	var WIDE_DEGREES = 40;
	// areas.PACIFIC_CRS: the span of a region across the antimeridian (360 in EPSG:4326) is that of its bounds in a
	// Mercator centred on the Pacific, PACIFIC_M_PER_DEGREE metres of x per degree
	var PACIFIC_CRS = 'EPSG:3832';
	var PACIFIC_M_PER_DEGREE = 6378137 * 3.141592653589793 / 180;

	// areas.utm_of
	function utmOf(lon, lat) {
		var zone = Math.min(Math.floor((lon + 180) / 6) + 1, 60);
		return 'EPSG:' + ((lat >= 0 ? 32600 : 32700) + zone);
	}

	// areas.crs_for: the automatic CRS of a region from INFO (regionInfo: its centroid, the coordinates of its bounds
	// and, across the antimeridian, those of its bounds in PACIFIC_CRS): GLOBAL_CRS when it spans more than
	// WIDE_DEGREES of longitude (360 across the antimeridian without pacific), else the UTM zone of the centre (also
	// without bounds)
	function regionCrs(info) {
		var ring = (info.bounds || [[]])[0];
		var lons = ring.map(function (p) { return p[0]; });
		var span = lons.length ? Math.max.apply(null, lons) - Math.min.apply(null, lons) : 0;
		if (span > 359 && info.pacific) {  // across the antimeridian: its real span, in the Mercator of the Pacific
			var xs = info.pacific[0].map(function (p) { return p[0]; });
			span = (Math.max.apply(null, xs) - Math.min.apply(null, xs)) / PACIFIC_M_PER_DEGREE;
		}
		if (span > WIDE_DEGREES) return GLOBAL_CRS;
		return utmOf(info.centroid[0], info.centroid[1]);
	}

	function named(fc, field) {
		return fc.map(function (f) { return f.set('name', ee.String(f.get(field))); });
	}

	// monitoreo.placenames: the search of the names of WDPA and FAO GAUL whatever their accents and case. The letters
	// whose accents do not matter, with those accents; the apostrophes; and what separates two words
	var ACCENTS = {a: '\u00e1\u00e0\u00e2\u00e3\u00e4\u00e5', c: '\u00e7', e: '\u00e9\u00e8\u00ea\u00eb',
		i: '\u00ed\u00ec\u00ee\u00ef', n: '\u00f1', o: '\u00f3\u00f2\u00f4\u00f5\u00f6\u00f8', u: '\u00fa\u00f9\u00fb\u00fc'};
	var TWO_ACCENTS = {ca: '\u00e7\u00e3', co: '\u00e7\u00f5'};  // that go together
	var APOSTROPHES = '\'\u2019\u2018\u02bc\u00b4';
	var SEPARATORS = /[\x00-\x2f\x3a-\x40\x5b-\x60\x7b-\xbf\u2019\u2018\u02bc]+/;

	// placenames.fold: TEXT in lower case and without the accents of ACCENTS
	function fold(text) {
		return String(text).trim().toLowerCase().split('').map(function (c) {
			return Object.keys(ACCENTS).filter(function (k) { return ACCENTS[k].indexOf(c) >= 0; })[0] || c;
		}).join('');
	}

	// placenames.spellings: the ways a name may write WORD (in lower case): as it is, without accents, with one or with
	// those of the Portuguese -ção and -ções, in lower case, in capitals and with its first letter in capitals
	function spellings(word) {
		var plain = fold(word), marked = [word, plain], out = [];
		plain.split('').forEach(function (c, i) {
			(ACCENTS[c] || '').split('').forEach(function (x) { marked.push(plain.slice(0, i) + x + plain.slice(i + 1)); });
			var two = TWO_ACCENTS[plain.slice(i, i + 2)];
			if (two) marked.push(plain.slice(0, i) + two + plain.slice(i + 2));
		});
		marked.forEach(function (w) { out.push(w, w.toUpperCase(), w.charAt(0).toUpperCase() + w.slice(1)); });
		return out.filter(function (v, i) { return out.indexOf(v) === i; }).sort();
	}

	// placenames.pattern: the regular expression (with the flag i) of the names that contain TEXT, with any accents
	function namePattern(text) {
		return fold(String(text).trim().replace(/\s+/g, ' ')).split('').map(function (c) {
			if (ACCENTS[c]) return '[' + c + ACCENTS[c] + ACCENTS[c].toUpperCase() + ']';
			if (APOSTROPHES.indexOf(c) >= 0) return '[' + APOSTROPHES + ']';
			if (c === ' ') return '\\s+';
			if (c < '\x80') return /[a-z0-9]/.test(c) ? c : '\\' + c;
			return '[' + c + c.toUpperCase() + ']';
		}).join('');
	}

	// placenames.search: the features of FC with TEXT in one of their FIELDS, in any case and with or without accents:
	// those with the longest word of TEXT in any of its spellings (a filter), and of them those with the whole TEXT
	function searchNames(fc, fields, text) {
		var longest = String(text).toLowerCase().split(SEPARATORS).reduce(function (a, b) { return b.length > a.length ? b : a; }, '');
		if (longest) {
			var filters = [];
			fields.forEach(function (field) {
				spellings(longest).forEach(function (v) { filters.push(ee.Filter.stringContains(field, v)); });
			});
			fc = fc.filter(ee.Filter.or.apply(null, filters));
		}
		return fc.map(function (x) {
			var names = ee.List(fields.map(function (k) { return ee.Algorithms.If(x.get(k), x.get(k), ''); })).join(' | ');
			return x.set('MATCHES', ee.String(names).match(namePattern(text), 'i').size());
		}).filter(ee.Filter.gt('MATCHES', 0));
	}

	// areas.find_admin_units: ee.FeatureCollection (without geometries) of the administrative units of FAO GAUL 2025
	// of LEVEL (1 or 2) whose name contains TEXT, in any case and with or without accents, in COUNTRY (ISO3) if given
	// (without the closest names of the package when none does)
	function findAdminUnits(text, level, country, limit) {
		var fc = ee.FeatureCollection(GAUL[level]);
		if (country) fc = fc.filter(ee.Filter.eq('ISO3_CODE', String(country).trim().toUpperCase()));
		return searchNames(fc, ['GAUL' + level + '_NAME'], text).limit(limit || 20).map(function (x) {
			return ee.Feature(null, x.toDictionary(GAUL_FIELDS[level])).set('level', level);
		});
	}

	// areas.region of {admin1: CODE} or {admin2: CODE}: the unit, named by its full name (DISP_EN); of LEVEL 3, the
	// municipalities of Spain {admin3: CODE} (municipalityRegion)
	function adminRegion(level, code) {
		if (Number(level) === 3) return municipalityRegion(code);
		return named(ee.FeatureCollection(GAUL[level]).filter(ee.Filter.eq('GAUL' + level + '_CODE', code)), 'DISP_EN');
	}

	// municipalities._plain: TEXT in lower case, without accents (its NFKD, only the ASCII), with its apostrophes as
	// "'" (municipalities.APOSTROPHES: U+2019, U+2018, U+02BC and U+00B4, else "L'Hospitalet" typed with U+2019 would
	// be "lhospitalet"), and the separators of the bilingual names ('/', '-') as spaces, its words separated by one
	// space: the property search of the table of the municipalities (MUNICIPALITIES), so that they are found on the
	// server whatever the case and accents
	function municipalityPlain(text) {
		var s = unaccented(String(text === null || text === undefined ? '' : text).replace(/[\u2019\u2018\u02bc\u00b4]/g, "'"))
			.replace(/[^\x00-\x7f]/g, '');
		return s.toLowerCase().replace(/[\/\-]/g, ' ').split(/[\s\x1c-\x1f]+/).filter(Boolean).join(' ');
	}

	// areas.find_admin_units of level 3 (municipalities.find): ee.FeatureCollection (without geometries) of the
	// municipalities of Spain whose name contains TEXT (any case and accents: their property search) or whose code of the
	// INE begins with it, at most LIMIT: the very name first, then those that begin with it, then the others, each by
	// name and code; with their code, name, province, region and level 3
	function findMunicipalities(text, limit) {
		var t = municipalityPlain(text);
		var f = ee.Filter.or(ee.Filter.stringContains('search', t), ee.Filter.stringStartsWith('code', t));
		return ee.FeatureCollection(MUNICIPALITIES).filter(f).map(function (x) {
			var s = ee.String(x.get('search'));
			var rank = ee.Algorithms.If(s.equals(t), '0', ee.Algorithms.If(s.index(t).eq(0), '1', '2'));
			return ee.Feature(null, x.toDictionary(MUNICIPALITY_FIELDS)).set('level', 3)
				.set('order', ee.String(rank).cat(s).cat(' ').cat(x.get('code')));
		}).sort('order').limit(limit || 20);
	}

	// areas.municipality_codes, without the index of the package (the app has not got it, and finds them in the table):
	// V (the code of the INE of a municipality of Spain, or a list of them; '18134' or 18134) as codes of 5 digits (with
	// the zeros on the left, as str.zfill); an Error if one is not 5 digits, or if there are none
	function municipalityCodes(v) {
		var codes = (Array.isArray(v) ? v : [v]).map(function (x) {
			var s = String(x).trim(), sign = s.charAt(0) === '-' || s.charAt(0) === '+' ? s.charAt(0) : '';
			s = s.slice(sign.length);
			while (sign.length + s.length < 5) s = '0' + s;
			return sign + s;
		});
		var bad = codes.filter(function (c) { return !/^[0-9]{5}$/.test(c); });
		if (!codes.length || bad.length) {
			throw new Error("admin3 is the code of the INE of a municipality of Spain (5 digits, e.g. '18134'): " +
				(bad.join(', ') || 'none given') + ' is not one (find them with find_admin_units, level 3)');
		}
		return codes;
	}

	// areas.region of {admin3: V}: the municipalities of Spain of the codes V (municipalityCodes), each named
	// 'name (province)'
	function municipalityRegion(v) {
		var codes = municipalityCodes(v);
		var fc = ee.FeatureCollection(MUNICIPALITIES).filter(ee.Filter.inList('code', codes));
		return fc.map(function (f) {
			return f.set('name', ee.String(f.get('name')).cat(' (').cat(f.get('province')).cat(')'));
		});
	}

	// references._region and of_datasets for the administrative units of LEVEL (FAO GAUL 2025, 1 and 2; the
	// municipalities of Spain of the IGN, 3): {credits: the lines that the terms of use of its data ask for, references:
	// [{citation, url, text}]}, as catalog.json gives them (build.py writes them into catalog.js, regions)
	function adminCredits(level) {
		var d = (CATALOG.regions || {})[CITED_REGIONS[level]] || {};
		return {credits: d.credit ? [d.credit] : [], references: d.references || []};
	}

	// seas.plain: TEXT in lower case, without accents (its NFKD, only the ASCII), its apostrophes as "'" and every
	// other sign that is not a letter, a digit or "'" as a space, its words separated by one space ('Balearic (Iberian
	// Sea)' is 'balearic iberian sea'): the property search of the table of the seas (SEAS)
	function seaPlain(text) {
		var s = unaccented(String(text === null || text === undefined ? '' : text).replace(/[\u2019\u2018\u02bc\u00b4]/g, "'"))
			.replace(/[^\x00-\x7f]/g, '');
		return s.toLowerCase().replace(/[^a-z0-9']+/g, ' ').split(' ').filter(Boolean).join(' ');
	}

	// areas.find_seas (seas.find): ee.FeatureCollection (without geometries) of the seas whose name contains TEXT (any
	// case and accents: their property search) or whose MRGID is TEXT, at most LIMIT: the very name first, then those
	// that begin with it, then the others, each by name; with their mrgid, name and area_km2. The seas of SEA_GROUPS
	// (the Mediterranean Sea), which the table has not got, are added to it so (seaGroupsFound)
	function findSeas(text, limit) {
		var t = seaPlain(text);
		var f = /^[0-9]+$/.test(t) ? ee.Filter.or(ee.Filter.stringContains('search', t), ee.Filter.eq('mrgid', Number(t))) :
			ee.Filter.stringContains('search', t);
		var found = ee.FeatureCollection(SEAS).filter(f).map(function (x) {
			var s = ee.String(x.get('search'));
			var rank = ee.Algorithms.If(s.equals(t), '0', ee.Algorithms.If(s.index(t).eq(0), '1', '2'));
			return ee.Feature(null, x.toDictionary(SEA_FIELDS)).set('order', ee.String(rank).cat(s));
		});
		var groups = seaGroupsFound(t);
		if (groups.length) found = found.merge(ee.FeatureCollection(groups));
		return found.sort('order').limit(limit || 20);
	}

	// The seas of SEA_GROUPS that findSeas finds for T (seaPlain of its text): those whose name contains it, or whose
	// MRGID is T, as features without geometry with their mrgid, name, area_km2 and order
	function seaGroupsFound(t) {
		return Object.keys(SEA_GROUPS).filter(function (code) {
			var s = seaPlain(SEA_GROUPS[code].name);
			return s.indexOf(t) >= 0 || (/^[0-9]+$/.test(t) && Number(t) === Number(code));
		}).map(function (code) {
			var g = SEA_GROUPS[code], s = seaPlain(g.name);
			var rank = s === t ? '0' : s.indexOf(t) === 0 ? '1' : '2';
			return ee.Feature(null, {mrgid: Number(code), name: g.name, area_km2: g.area_km2, order: rank + s});
		});
	}

	// seas.codes, without the index of the package (the app has not got it, and finds the seas in the table): V (the
	// MRGID of a sea or its name, or a list of them) as {mrgids: [numbers], names: [names as seaPlain gives them],
	// groups: [the MRGIDs of those of SEA_GROUPS, by MRGID or name]}; an Error if there are none
	function seaCodes(v) {
		var values = Array.isArray(v) ? v : [v], out = {mrgids: [], names: [], groups: []};
		var named = {};
		Object.keys(SEA_GROUPS).forEach(function (code) { named[seaPlain(SEA_GROUPS[code].name)] = Number(code); });
		values.forEach(function (x) {
			var s = String(x === null || x === undefined ? '' : x).trim(), n = Number(s), p = seaPlain(s);
			if (/^[0-9]+(\.0*)?$/.test(s)) {
				if (SEA_GROUPS[n]) {
					if (out.groups.indexOf(n) < 0) out.groups.push(n);
				} else out.mrgids.push(n);
			} else if (named[p] !== undefined) {
				if (out.groups.indexOf(named[p]) < 0) out.groups.push(named[p]);
			} else if (p) out.names.push(p);
		});
		if (!out.mrgids.length && !out.names.length && !out.groups.length) {
			throw new Error("sea is the MRGID of a sea area of the IHO (e.g. 3324) or its name (e.g. 'Alboran Sea'): " +
				(values.join(', ') || 'none given') + ' is not one (find them with find_seas)');
		}
		return out;
	}

	// areas.region of {sea: V}: the seas of the MRGIDs or names V (seaCodes), each named by its name; each of SEA_GROUPS
	// (the Mediterranean Sea) as one feature, the union of its sea areas, with its mrgid, name, area_km2 and search
	// (areas._seas), the groups first
	function seaRegion(v) {
		var c = seaCodes(v), fc = ee.FeatureCollection(SEAS), filters = [];
		var whole = c.groups.map(function (code) {
			var g = SEA_GROUPS[code];
			var geom = fc.filter(ee.Filter.inList('mrgid', g.parts)).geometry(SEA_GROUP_MAX_ERROR)
				.dissolve(SEA_GROUP_MAX_ERROR);
			return ee.Feature(geom, {mrgid: code, name: g.name, area_km2: g.area_km2, search: seaPlain(g.name)});
		});
		var out = whole.length ? ee.FeatureCollection(whole) : null;
		if (c.mrgids.length) filters.push(ee.Filter.inList('mrgid', c.mrgids));
		if (c.names.length) filters.push(ee.Filter.inList('search', c.names));
		if (!filters.length) return out;
		var alone = fc.filter(filters.length > 1 ? ee.Filter.or(filters[0], filters[1]) : filters[0]);
		return out ? out.merge(alone) : alone;
	}

	// areas.region of {sea_at: [LON, LAT]}: the sea area of the IHO at that point (none on land)
	function seaAt(lon, lat) {
		return ee.FeatureCollection(SEAS).filterBounds(ee.Geometry.Point([lon, lat]));
	}

	// areas.is_sea: whether the region of the parameters SPEC is a sea (sea or sea_at) or within one
	function isSea(spec) {
		if (!spec || typeof spec !== 'object') return false;
		return (spec.sea !== null && spec.sea !== undefined) || (spec.sea_at !== null && spec.sea_at !== undefined) ||
			isSea(spec.within);
	}

	// coverage.LANDSAT_HOUR: the minutes between the passes of Landsat 5 and 7 and those of Landsat 8, by year (below 0:
	// earlier); and those from which hourWarning warns: between the means of two periods or along the trend of one, and between
	// two years of one
	var LANDSAT_HOUR = {
		LT05: {1984: -31, 1985: -31, 1986: -37, 1987: -34, 1988: -29, 1989: -33, 1990: -40, 1991: -37, 1992: -37,
			1993: -38, 1994: -42, 1995: -54, 1996: -46, 1997: -29, 1998: -22, 1999: -22, 2000: -23, 2001: -20,
			2002: -24, 2003: -23, 2004: -18, 2005: -12, 2006: -7, 2007: -7, 2008: -14, 2009: -12, 2010: -10,
			2011: -11},
		LE07: {1999: -7, 2000: -9, 2001: -11, 2002: -12, 2003: -11, 2004: -11, 2005: -11, 2006: -10, 2007: -10,
			2008: -10, 2009: -10, 2010: -8, 2011: -6, 2012: -5, 2013: -4, 2014: -3, 2015: 0, 2016: 2, 2017: 3,
			2018: -1, 2019: -11, 2020: -29, 2021: -57, 2022: -92, 2023: -129}};
	var HOUR_OF_PERIODS = 15, HOUR_OF_YEARS = 25;

	// coverage.is_landsat_lst
	function isLandsatLst(e) {
		if (!e) return false;
		if (!e.custom) return e.col === 'LANDSAT' && e.index === 'LST';
		var name = String((e.band instanceof Array ? e.band[0] : e.band) || '').toUpperCase();
		return /(?:^|\/)(LT05|LE07|LC08|LC09)\/C02\/T[12]_L2$/.test(String(e.col || '')) && /^ST_B\d/.test(name);
	}

	// coverage.landsat_hours: [[year, the mean minutes between the images of Landsat and those of Landsat 8]] of the years of
	// PERIOD (with SEASON) of the entry E, read with QUALITY; by its ID, its images are those of any day
	function landsatHours(e, period, season, quality) {
		var known = e.custom ? ((CATALOG.coverage || {}).landsat7 || []).filter(function (p) { return p[0] === e.col; }) : null;
		var found = known ? (known.length ? known : [[e.col, null, null]]) :
			coverageParts(e, landsat7Mode(quality) === 'fill' ? null : quality) || [];
		var out = [];
		windows(period, season).forEach(function (w) {
			var a = w[1], b = w[2], total = 0, days = 0;
			var middle = Number(iso(addDays(a, Math.floor((b - a) / 86400000 / 2))).slice(0, 4));
			found.forEach(function (p) {
				var from = p[1] && date(p[1]) > a ? date(p[1]) : a, to = p[2] && addDays(date(p[2]), 1) < b ? addDays(date(p[2]), 1) : b;
				var n = Math.round((to - from) / 86400000), sat = /\/(LT05|LE07|LC08|LC09)\//.exec(p[0]);
				if (n <= 0 || !sat) return;
				var table = LANDSAT_HOUR[sat[1]], years = table ? Object.keys(table).map(Number) : [];
				total += n * (table ? table[Math.min(Math.max(middle, Math.min.apply(null, years)), Math.max.apply(null, years))] : 0);
				days += n;
			});
			if (!days) return;
			out = out.filter(function (x) { return x[0] !== middle; });  // a season cut by the period, of the same year as another
			out.push([middle, total / days]);
		});
		return out;
	}

	// coverage.hour_warning: the warning that a change between years of the land surface temperature of Landsat mixes images of
	// different hours; or null
	function hourWarning(e, periods, season, quality) {
		if (!isLandsatLst(e)) return null;
		var hours = periods.map(function (p) { return landsatHours(e, p, season, quality); }).filter(function (h) { return h.length; });
		if (!hours.length) return null;
		function mean(values) { return values.reduce(function (t, v) { return t + v; }, 0) / values.length; }
		function col(h, k) { return h.map(function (x) { return x[k]; }); }
		function label(h) { return h.length > 1 ? h[0][0] + '-' + h[h.length - 1][0] : String(h[0][0]); }
		var low, high, moved = 0, enough;  // the sides: {mean, x: their mean year, h: their hours}
		function by(a, b) { return a.mean - b.mean || a.h[0][0] - b.h[0][0]; }
		if (hours.length > 1) {
			var sides = hours.slice(0, 2).map(function (h) { return {mean: mean(col(h, 1)), x: mean(col(h, 0)), h: h}; }).sort(by);
			low = sides[0];
			high = sides[1];
			moved = (high.mean - low.mean) * (high.x > low.x ? 1 : high.x < low.x ? -1 : 0);
			enough = pyRound(high.mean - low.mean, 0) >= HOUR_OF_PERIODS;
		} else {
			var h = hours[0], years = h.map(function (x) { return {mean: x[1], h: [x]}; }).sort(by);
			low = years[0];
			high = years[years.length - 1];
			var x = mean(col(h, 0)), y = mean(col(h, 1)), square = 0, both = 0;
			h.forEach(function (p) {
				square += (p[0] - x) * (p[0] - x);
				both += (p[0] - x) * (p[1] - y);
			});
			moved = square ? both / square * (Math.max.apply(null, col(h, 0)) - Math.min.apply(null, col(h, 0))) : 0;
			if (pyRound(Math.abs(moved), 0) < HOUR_OF_PERIODS) moved = 0;
			enough = moved || pyRound(high.mean - low.mean, 0) >= HOUR_OF_YEARS;
		}
		if (!enough) return null;
		var old = low.h.reduce(function (m, x) { return x[1] < m[1] ? x : m; })[0] < 2012;  // Landsat 5; else Landsat 7
		return 'The satellites of Landsat did not always pass at the same hour: the images of ' + label(low.h) + ' are about ' +
			pyRound(high.mean - low.mean, 0) + ' minutes earlier than those of ' + label(high.h) + ' (' + (old ?
				'the orbit of Landsat 5 drifted' : 'the orbit of Landsat 7 drifts since 2017') + '). The surface warms along the ' +
			'morning, by several degrees an hour in summer, so part of the change' + (moved ? ', a false ' + (moved > 0 ? 'warming' :
				'cooling') + ' over the years,' : '') + ' comes from the hour, not from the surface. Compare it with the change of a ' +
			'nearby control area of the same land cover (bare soil warms faster than vegetation), ' + (old ?
				'or use the years from 2013, with Landsat 8 and 9 alone' : 'or leave out the images of Landsat 7 after 2019') + '.';
	}

	// coverage.ORBIT_DRIFT: Terra and Aqua no longer keep the hour of their passes: 'last' year that keeps it, and the
	// hours of local solar time of 'day' and 'night' until then and in the summer of 2026
	var ORBIT_DRIFT = {MOD: {satellite: 'Terra', last: 2021, day: ['11:00', '9:15'], night: ['22:00', '20:20']},
		MYD: {satellite: 'Aqua', last: 2022, day: ['13:05', '15:05'], night: ['2:05', '4:00']}};

	// coverage.drift_of: [match, 'MOD' or 'MYD', name in capitals] if the entry E, of the catalog or by its ID, is a land
	// surface temperature of MODIS; or null
	function lstOfModis(e) {
		var m = /(?:^|\/)(MOD|MYD)(?:11|21)[A-Z]/.exec(String((e && e.col) || ''));
		var name = e && (e.custom ? e.band : e.index);
		name = String((name instanceof Array ? name[0] : name) || '').toUpperCase();
		return m && name.indexOf('LST') === 0 ? [m[0], m[1], name] : null;
	}

	// coverage.clouds_drift_of: 'MOD' or 'MYD' if the entry E is the cloud frequency of MODIS; or null
	function cloudsOfModis(e) {
		var m = e && !e.custom && e.index === 'CF' && /(?:^|\/)(MOD|MYD)09GA$/.exec(String(e.col || ''));
		return m ? m[1] : null;
	}

	// coverage._clouds_drift: the warning of driftWarning for the cloud frequency of the satellite OF ('MOD' or 'MYD'), of a change
	// that reaches YEAR; it does not say the direction of the false change, which depends on the place
	function cloudsDrift(of, year) {
		var drift = ORBIT_DRIFT[of], terra = of === 'MOD', other = ORBIT_DRIFT[terra ? 'MYD' : 'MOD'];
		return 'The orbit of ' + drift.satellite + ' drifts since ' + (drift.last + 1) + ', so MODIS sees the clouds ' +
			(terra ? 'earlier' : 'later') + ' each year: about ' + drift.day[1] + ' local solar time in the summer of 2026, instead of ' +
			drift.day[0] + ' until ' + drift.last + '. Clouds have a daily cycle, so part of a change that reaches ' + year +
			' can come from the hour, not from the climate; whether it adds or takes away clouds depends on the place and the season. ' +
			'End the period in ' + drift.last + ', and compare it with ' + other.satellite + ' (' + (terra ? 'MYD' : 'MOD') + '09GA, until ' +
			other.last + '), which passes at another hour: a change that is only in the years after those, or only in one of the two, is ' +
			'not proof of a change of the climate.';
	}

	// coverage.drift_warning: the warning that a change between years (a trend, a comparison of periods, anomalies) of
	// the land surface temperature of MODIS (that of the entry E, of the catalog or by its ID) or of its cloud frequency over
	// PERIODS ([[start, end], ...], with SEASON) reaches the years in which its satellite passes at another hour; that of
	// Landsat, read with QUALITY, is hourWarning; or null
	function driftWarning(e, periods, season, quality) {
		var clouds = cloudsOfModis(e), m = clouds ? [clouds, clouds, 'CF'] : lstOfModis(e);
		if (!m) return hourWarning(e, periods, season, quality);
		var name = String(m[2]);
		// the products 21A1D and 21A1N, of the day and of the night, have the same band, LST_1KM
		var drift = ORBIT_DRIFT[m[1]], night = name.indexOf('NIGHT') >= 0 || /21A1N\b/.test(e.col);
		var terra = drift.satellite === 'Terra';
		var last = Math.max.apply(null, periods.map(function (p) {
			var wins = windows(p, season);
			return Number(iso(addDays(wins[wins.length - 1][2], -1)).slice(0, 4));
		}));
		if (last <= drift.last) return null;
		if (clouds) return cloudsDrift(clouds, last);
		var hours = drift[night ? 'night' : 'day'];
		var why = terra ? (night ? ', when the surface has cooled less, which adds a false warming' :
			', when the surface has warmed less, which adds a false cooling') :
			night ? ', when the surface has cooled more, which adds a false cooling' : '';
		return 'The orbit of ' + drift.satellite + ' drifts since ' + (drift.last + 1) + ', so MODIS sees the surface ' +
			(terra ? 'earlier' : 'later') + ' each year: about ' + hours[1] + ' local solar time in the summer of 2026, ' +
			'instead of ' + hours[0] + ' until ' + drift.last + why + '. Part of a change that reaches ' + last +
			' comes from the hour, not from the surface: end the period in ' + drift.last + ', or compare with the result ' +
			'that does. The hour is in the band ' + (/21A1[DN]\b/.test(e.col) ? 'View_Time' : (night ? 'Night' : 'Day') +
			'_view_time') + ' of ' + e.col +
			' (band_scale 0.1). The difference between two nearby areas changes less with the hour.';
	}

	// services.sea_warning: the warning of a variable of the catalog ENTRY without data over the open sea (without sea)
	// computed over a sea (the region of the parameters SPEC, see isSea), or null
	function seaWarning(spec, entry) {
		if (!isSea(spec) || !entry || entry.custom || entry.sea) return null;
		var marine = CATALOG.variables.filter(function (e) { return e.sea; })
			.map(function (e) { return e.index + ' (' + e.sensor + ')'; });
		marine = marine.filter(function (m, i) { return marine.indexOf(m) === i; }).sort();
		if (measures('water', entry) && (entry.sensor === 'Sentinel-2' || entry.sensor === 'Landsat')) {  // they see it
			return entry.index + ' of ' + entry.sensor + ' may cover a sea only in part: its images are of the land and the ' +
				'coastal waters (those of Sentinel-2, up to 20 km from the shore, but the whole Mediterranean and the closed seas). ' +
				'Look at the coverage of the result. For the whole of a sea, use ' + marine.join(', ') + '.';
		}
		return entry.index + ' of ' + entry.sensor + ' has no data over the open sea: its data are of the land ' +
			'(Sentinel-2 and Landsat see the coastal waters only). Over a sea, use ' + marine.join(', ') + '.';
	}

	// coverage.open_water_warning: the warning that the statistic STAT of the pixels of a region (the mean or the median) of
	// the open-water NDWI (darkWater), with METRIC in each step, is not the surface of its water, or null
	function openWaterWarning(entry, stat, metric) {
		stat = {mean: 'mean', median: 'median', p50: 'median'}[String(stat || 'mean').trim().toLowerCase()];
		if (!entry || !darkWater(entry) || !stat || ['std', 'cv', 'count'].indexOf(String(metric)) >= 0) return null;
		return 'Over a region with water and land, the ' + stat + ' NDWI depends on both: it also changes with the land around the ' +
			'water, so it does not say how much water there is. For the hectares of the open water of a reservoir or a lake in each ' +
			'period, use Area by class (area_by_class; command line: areas) with the break 0 (water: an NDWI of 0 or more). Turbid or ' +
			'very shallow water and flooded crops can stay below 0: for the paddies, use the LSWI in the weeks of the flooding, ' +
			'without the water filter, together with the NDVI, since green vegetation also has a high LSWI.';
	}

	// coverage.LAND_COUNTS, LAND_SHARE and services.LAND_PIXELS; the ref of the NDWI of coverage.KEEP_WATER
	var LAND_COUNTS = ['NDCI'], LAND_SHARE = 0.05, LAND_PIXELS = 20000, WATER_REF = 10;

	// services.land_warning: whether the values of the spec S, with METRIC, take in the land of a region (coverage.land_counts), and
	// its conditions do not already keep only the water (coverage.keeps_water): the warning is then that of landWarning
	function landCounts(s, metric) {
		var e = entryOf(s);
		if (!e || e.custom || LAND_COUNTS.indexOf(e.index) < 0 || String(metric) === 'count') return false;
		return !(s.where || []).some(function (c) {
			var w = c.ref ? byRef(c.ref) : null;
			return Boolean(w) && darkWater(w) && given(c.min) && Number(c.min) >= 0;
		});
	}

	// services._water_share: the fraction of the pixels of GEOM (those of the conditions of S) with a mean NDWI of 0 or more
	// in the period and the season of S, on the server; null without any pixel with data
	function waterShare(s, geom) {
		return withNotes(noNotes(), function () {
			var w = whereSpecs({period: s.period, season: s.season, where: [{ref: WATER_REF, min: 0}]})[0];
			var water = image(w[0], geom, 10).select(0).gte(w[1]).rename('water');
			var mask = s.where && s.where.length ? whereMask(s, geom, 10) : null;
			if (mask) water = water.updateMask(mask);
			return water.reduceRegion({reducer: ee.Reducer.mean(), geometry: geom, scale: 10, maxPixels: LAND_PIXELS, bestEffort: true,
				tileScale: 4}).get('water');
		});
	}

	// coverage.land_warning: the warning that the region has land, in the values of ENTRY, from WATER (waterShare), or null;
	// without WATER (undefined: Earth Engine did not give it), that it is not known
	function landWarning(entry, water) {
		var known = typeof water === 'number';
		if (known && 1 - water <= LAND_SHARE) return null;
		return (known ? 'About ' + Math.max(pyRound(100 * (1 - water), 0), 1) + ' % of the region is not water (a mean NDWI of Sentinel-2 below 0 ' +
			'in the period), and the ' : 'It could not be checked whether the region has land, and the ') + entry.index + ' counts it: on land its ' +
			'values are not of the chlorophyll of the water, and they can change which year is the highest or the lowest. Keep only the ' +
			'water with the condition where NDWI (Sentinel-2) >= 0, [{"variable": "NDWI", "sensor": "Sentinel-2", "min": 0}], one mask ' +
			'for the whole period, or give the outline of the water.';
	}

	// coverage.TIDAL_LAND, TIDAL_SHARE and NO_TIDE: the map of the tidal wetlands of Murray et al. 2022
	var TIDAL_LAND = {image: 'JCU/Murray/GIC/global_tidal_wetland_change/2019', band: 'twprobabilityEnd', min: 50}, TIDAL_SHARE = 0.05,
		NO_TIDE = ['Chl-a', 'NDSI', 'SCF', 'SCD', 'SMOD', 'CF'];

	// coverage.tide_counts: whether the tide of each image changes the values of ENTRY, with METRIC, over tidal land
	function tideCounts(entry, metric) {
		return Boolean(entry) && !entry.custom && !entry.static && TIDE.sensors.indexOf(entry.sensor) >= 0 &&
			NO_TIDE.indexOf(entry.index) < 0 && String(metric) !== 'count';
	}

	// services._tidal_share: the fraction of the pixels of GEOM (those of the conditions of S) that are tidal land, on the server
	function tidalShare(s, geom) {
		return withNotes(noNotes(), function () {
			var tidal = ee.Image(TIDAL_LAND.image).select(TIDAL_LAND.band).unmask(0).gte(TIDAL_LAND.min).rename('tidal');
			var mask = s.where && s.where.length ? whereMask(s, geom, 30) : null;
			if (mask) tidal = tidal.updateMask(mask);
			return tidal.reduceRegion({reducer: ee.Reducer.mean(), geometry: geom, scale: 30, maxPixels: LAND_PIXELS, bestEffort: true,
				tileScale: 4}).get('tidal');
		});
	}

	// coverage.tide_warning: the warning that the tide of each image is in the changes of a region, from SHARE (tidalShare), or null
	function tideWarning(share) {
		if (typeof share !== 'number' || share < TIDAL_SHARE) return null;
		return 'About ' + pyRound(100 * share, 0) + ' % of the region is land that the tide can cover (tidal flats, salt marshes and mangroves of ' +
			'the map of Murray et al. 2022). Sentinel-2 and Landsat pass at about the same hour, so the tide of their images goes round every ' +
			'14.8 days, and each year or step has the tides that its clear images caught: part of a change can be of the water and not of ' +
			'the vegetation. The median and the percentile 90 do not correct it. In an annual series or trend table of the metric mean, the ' +
			'option tide m2 estimates that cycle and takes it out; else, look at the daily series. Where there is hardly any tide (most of ' +
			'the Mediterranean, land behind a dyke), ignore this.';
	}

	// monitoreo.tides: the yearly values of Sentinel-2 and Landsat without the cycle of 14.77 days of the main lunar tide (M2) in images of
	// the same hour (see there what it does, its limits and how it was checked). Its constants
	var TIDE = {sensors: ['Sentinel-2', 'Landsat'], period: 1 / Math.abs(24 / 12.4206012 - 2), coverage: 0.8, minImages: 3, minTotal: 30,
		minR2: {'Sentinel-2': 0.1, Landsat: 0.3}, minSpread: 0.3, halfYear: 184};

	// services.check_tide: an error if the yearly values without the tide are not for ENTRY, STEP, METRIC or the options GIVEN ({name: value}), nor
	// for the years of PERIOD (with SEASON and QUALITY) in which Landsat changed its hour
	function checkTide(entry, step, metric, given, period, season, quality) {
		if (!entry || entry.custom || TIDE.sensors.indexOf(entry.sensor) < 0) {
			throw new Error('tide: only for the variables of ' + TIDE.sensors.join(' and ') + ' of the catalog, which pass at the same hour');
		}
		if (!tideCounts(entry)) throw new Error('tide: not for ' + entry.index + ', whose values are not of the land that the tide covers');
		if (step !== 'annual') throw new Error('tide gives a value per year, from all its images: use the step annual, not ' + step);
		if (String(metric) !== 'mean') throw new Error('tide gives the mean of the images of each year: use the metric mean, not ' + metric);
		var with_ = Object.keys(given || {}).filter(function (k) {
			return given[k] !== null && given[k] !== undefined && given[k] !== false;
		});
		if (with_.length) throw new Error('tide cannot be combined with ' + with_.join(', '));
		if (entry.sensor !== 'Landsat' || !period) return;
		var hours = landsatHours(entry, period, season, quality).map(function (h) { return h[1]; });  // tides.check_hours
		var moved = hours.length ? pyRound(Math.max.apply(null, hours) - Math.min.apply(null, hours), 0) : 0;
		if (moved >= HOUR_OF_PERIODS) {
			throw new Error('tide: Landsat passed at hours up to ' + moved + ' minutes apart in the years of the period, so its images do not ' +
				'see the same cycle of the tide: use the years from 2013 (or from 2005, until 2019)');
		}
	}

	// services.with_tide: the QUALITY of ENTRY with the permanent water, one mask, where its filter of the water is on and in its
	// default state: the water flagged in each image is the tide itself
	function tideQuality(entry, quality) {
		var w = (quality || {}).water;
		if (!filters(entry, quality).water || ['true', 'auto', 'undefined', 'null'].indexOf(String(w).toLowerCase()) < 0) return quality;
		return copied(quality || {}, {water: 'permanent'});
	}

	// tides._solve: the solution x of A x = B, or null if A is singular
	function tideSolve(a, b) {
		var n = b.length, m = a.map(function (r, i) { return r.concat([b[i]]); }), size = 0;
		a.forEach(function (r) { r.forEach(function (v) { size = Math.max(size, Math.abs(v)); }); });
		for (var i = 0; i < n; i++) {
			var p = i;
			for (var k = i; k < n; k++) if (Math.abs(m[k][i]) > Math.abs(m[p][i])) p = k;
			if (Math.abs(m[p][i]) <= 1e-10 * size) return null;
			var row = m[i];
			m[i] = m[p];
			m[p] = row;
			for (k = 0; k < n; k++) {
				if (k === i) continue;
				var f = m[k][i] / m[i][i];
				for (var j = 0; j <= n; j++) m[k][j] -= f * m[i][j];
			}
		}
		return m.map(function (r, q) { return r[n] / r[q]; });
	}

	function tideDot(u, v) { return u.reduce(function (a, x, i) { return a + x * v[i]; }, 0); }

	// tides._ols: least squares of Y on COLS: [coefficients, residuals of each image predicted from the others, residuals], or null
	function tideOls(cols, y, ones) {
		var gram = cols.map(function (u) { return cols.map(function (v) { return tideDot(u, v); }); });
		var b = tideSolve(gram, cols.map(function (u) { return tideDot(u, y); }));
		if (!b) return null;
		var res = y.map(function (v, i) { return v - cols.reduce(function (a, c, k) { return a + b[k] * c[i]; }, 0); });
		var ok = true, out = res.map(function (e, i) {
			var x = cols.map(function (c) { return c[i]; }), lev = ones[i] + tideDot(x, tideSolve(gram, x));
			if (lev >= 1 - 1e-9) ok = false;
			return e / (1 - lev);
		});
		return ok ? [b, out, res] : null;
	}

	// tides.fit: the tide in IMAGES [[day (YYYY-MM-DD), year, value]] of a region; LONG: a season of more than half a year; LEAST: the r2_out it needs
	function tideFit(images, long, least) {
		var n = {};
		images.forEach(function (x) { n[x[1]] = (n[x[1]] || 0) + 1; });
		var kept = images.filter(function (x) { return n[x[1]] >= TIDE.minImages; });
		var years = Object.keys(n).filter(function (y) { return n[y] >= TIDE.minImages; });
		var info = {n: kept.length, years: years.length, r2: null, r2_out: null, amplitude: null, spread: null, applied: false};
		if (kept.length < TIDE.minTotal || years.length < 2) return copied(info, {reason: 'few'});
		function waves(k, period) {
			return [Math.cos, Math.sin].map(function (f) {
				return kept.map(function (x) { return f(2 * Math.PI * k * dayCount('2000-01-01', x[0]) / period); });
			});
		}
		var season;
		if (long) season = waves(1, 365.25).concat(waves(2, 365.25));
		else {
			var of = kept.map(function (x) { return dayCount(x[1] + '-01-01', x[0]); });
			var mid = (Math.min.apply(null, of) + Math.max.apply(null, of)) / 2;
			season = [1, 2].map(function (k) { return of.map(function (u) { return Math.pow((u - mid) / 45, k); }); });
		}
		function within(c) {
			var mean = {};
			kept.forEach(function (x, i) { mean[x[1]] = (mean[x[1]] || 0) + c[i] / n[x[1]]; });
			return c.map(function (v, i) { return v - mean[kept[i][1]]; });
		}
		season = season.map(within);
		var tide = waves(1, TIDE.period).map(within), values = within(kept.map(function (x) { return x[2]; }));
		var ones = kept.map(function (x) { return 1 / n[x[1]]; });
		var base = tideOls(season, values, ones), whole = tideOls(season.concat(tide), values, ones);
		if (!base || !whole) return copied(info, {reason: 'spread'});
		var c = tideOls(season, tide[0], ones)[2], s = tideOls(season, tide[1], ones)[2];
		var cc = tideDot(c, c), ss = tideDot(s, s), cs = tideDot(c, s);
		var spread = ((cc + ss) / 2 - Math.sqrt(Math.pow((cc - ss) / 2, 2) + cs * cs)) / (kept.length / 2);
		var e0 = tideDot(base[2], base[2]);
		if (!e0) return copied(info, {reason: 'no_cycle'});
		var b = whole[0].slice(-2);
		info = copied(info, {r2: 1 - tideDot(whole[2], whole[2]) / e0, r2_out: 1 - tideDot(whole[1], whole[1]) / tideDot(base[1], base[1]),
			amplitude: Math.sqrt(b[0] * b[0] + b[1] * b[1]), spread: spread, cos: b[0], sin: b[1]});
		var reason = spread < TIDE.minSpread ? 'spread' : info.r2_out < (least || TIDE.minR2['Sentinel-2']) ? 'no_cycle' : null;
		return copied(info, reason ? {reason: reason} : {applied: true});
	}

	// tides.years: {rows, tide}: the yearly values of the daily ROWS (with coverage) of S without the tide where it is applied; LEAST: see tideFit;
	// KNOWN: the names of the regions, when no image sees them
	function tideYears(rows, wins, least, known) {
		var names = namesOf(rows), regions = {}, out = [], found = [], long = wins.some(function (w) {
			return dayCount(iso(w[1]), iso(w[2])) > TIDE.halfYear;
		});
		(known || []).forEach(function (n) { regions[n] = []; });
		rows.forEach(function (r, i) { (regions[names[i]] = regions[names[i]] || []).push(r); });
		function mean(xs) { return xs.reduce(function (a, x) { return a + x; }, 0) / xs.length; }
		Object.keys(regions).sort().forEach(function (name) {
			var mine = regions[name], best = mine.reduce(function (b, r) { return Math.max(b, r.coverage || 0); }, 0), used = [];
			mine.forEach(function (r) {
				var day = String(r.date).slice(0, 10), w = wins.filter(function (x) { return iso(x[1]) <= day && day < iso(x[2]); })[0];
				if (w && r.value !== null && r.value !== undefined && (r.coverage || 0) >= TIDE.coverage * best) used.push([day, w[0], r]);
			});
			var info = tideFit(used.map(function (x) { return [x[0], x[1], x[2].value]; }), long, least);
			found.push(copied(info, {region: name}));
			wins.forEach(function (w) {
				var of = used.filter(function (x) { return x[1] === w[0]; });
				var row = {region: name, part: 0, year: w[0], date: iso(w[1]), value: null, value_images: null, n_pixels: 0, n_images: of.length, coverage: 0};
				if (of.length) {
					var days = of.map(function (x) { return x[0]; }).sort();
					row.seen = [days[0], days[days.length - 1]];
					row.n_pixels = pyRound(mean(of.map(function (x) { return x[2].n_pixels || 0; })), 0);
					row.coverage = mean(of.map(function (x) { return x[2].coverage; }));
				}
				if (of.length >= TIDE.minImages) {
					row.value_images = mean(of.map(function (x) { return x[2].value; }));
					row.value = !info.applied ? row.value_images : mean(of.map(function (x) {
						var a = 2 * Math.PI * dayCount('2000-01-01', x[0]) / TIDE.period;
						return x[2].value - info.cos * Math.cos(a) - info.sin * Math.sin(a);
					}));
				}
				out.push(row);
			});
		});
		return {rows: out, tide: found};
	}

	// services._tide_rows: {rows, tide}: tideYears of the daily ROWS of S, with its warnings; LEFT: the first days of the years and seasons
	// cut by the period or not over, without their value (LEFT_OUT: the trends) or partial
	function tideRows(s, rows, left, leftOut) {
		var wins = windows(s.period, s.season), got = tideYears(rows, wins, TIDE.minR2[entryOf(s).sensor]);
		var steps = wins.map(function (w) { return [iso(w[1]), iso(w[2])]; });
		var long = seesDays(s, steps) ? longSteps(steps).map(function (st) { return st[0]; }) : [];
		rows = got.rows.map(function (r) {
			if (left.indexOf(r.date) >= 0) r = copied(r, leftOut ? {partial: 1, value: null, value_images: null} : {partial: 1});
			if (long.indexOf(r.date) < 0) delete r.seen;
			return r;
		});
		rows = daysInPart(s, rows, steps, 'annual', leftOut).rows;
		var text = tideNotTaken(got.tide, rows);
		if (text) noteWarning(text, 'Tide');
		return {rows: rows, tide: got.tide};
	}

	// tides.text: what was done with the tide in the region of INFO (tideYears), in a sentence in LANG
	function tideText(info, lang) {
		var es = lang === 'es', name = info.region;
		function pct(v) { return Math.max(0, pyRound(100 * v, 0)); }
		var out = info.r2_out === null ? null : pct(info.r2_out);
		if (info.applied) {
			var r2 = pct(info.r2), size = String(Number(info.amplitude.toPrecision(2)));
			return es ? name + ': se ha quitado la marea de los valores anuales. Su ciclo de 14,8 días explica el ' + r2 + ' % de la varianza de las ' +
				info.n + ' imágenes dentro de los años (' + out + ' % en imágenes que no se usaron en el ajuste), con una amplitud de ' +
				size.replace('.', ',') + '.' :
				name + ': the tide was taken out of the yearly values. Its cycle of 14.8 days explains ' + r2 + ' % of the variance of the ' + info.n +
				' images within the years (' + out + ' % in images left out of the fit), with an amplitude of ' + size + '.';
		}
		var why = es ? {few: 'solo hay ' + info.n + ' imágenes en los años con ' + TIDE.minImages + ' o más, y hacen falta ' + TIDE.minTotal,
			spread: 'las imágenes de cada año caen en la misma parte de su ciclo, así que no se puede separar de los cambios entre años',
			no_cycle: 'las imágenes no muestran su ciclo de 14,8 días' + (out === null ? '' : ' (' + out + ' % de la varianza en imágenes que no se usaron en el ajuste)')} :
			{few: 'only ' + info.n + ' images in the years with ' + TIDE.minImages + ' or more, and ' + TIDE.minTotal + ' are needed',
				spread: 'the images of each year fall in the same part of its cycle, so it cannot be told from the changes between years',
				no_cycle: 'the images do not show its cycle of 14.8 days' + (out === null ? '' : ' (' + out + ' % of the variance in images left out of the fit)')};
		return es ? name + ': no se ha quitado la marea de los valores anuales: ' + why[info.reason] + '. Son las medias de las imágenes de cada año.' :
			name + ': the tide was not taken out of the yearly values: ' + why[info.reason] + '. They are the means of the images of each year.';
	}

	// tides.note: what was done in the regions of FOUND where the tide was taken out, in LANG, or null
	function tideNote(found, lang) {
		var done = found.filter(function (i) { return i.applied; }).map(function (i) { return tideText(i, lang); });
		return !done.length ? null : done.concat([lang === 'es' ? 'Los valores son los de imágenes repartidas por igual en ese ciclo, si fue el mismo todos ' +
			'los años; una subida del mar o del suelo sigue en ellos.' : 'The values are those of images spread evenly over that cycle, if it was the ' +
			'same in all the years; a rise of the sea or of the ground stays in them.']).join(' ');
	}

	// tides.warning: that of the regions of FOUND whose tide was not taken out, and of the years of ROWS with few images, or null
	function tideNotTaken(found, rows) {
		var parts = found.filter(function (i) { return !i.applied; }).map(function (i) { return tideText(i, 'en'); }), short = {};
		rows.forEach(function (r) {
			if (r.n_images > 0 && r.n_images < TIDE.minImages) (short[r.region] = short[r.region] || []).push(r.year);
		});
		if (Object.keys(short).length) {
			parts.push('Years without a value, with fewer than ' + TIDE.minImages + ' images that see enough of the region: ' + Object.keys(short)
				.map(function (k) { return (found.length > 1 ? k + ': ' : '') + short[k].join(', '); }).join('; ') + '.');
		}
		return parts.join(' ') || null;
	}

	// services.valid_area_warning: the warning of the variable of the catalog ENTRY when its formula is calibrated only
	// for some waters (valid_area: the Chl-a of Sentinel-2; openSeaOnly: that of MODIS) and the region is not INSIDE them, or null
	function validAreaWarning(entry, inside) {
		if (inside || !entry) return null;
		if (openSeaOnly(entry)) {
			return entry.index + ' of ' + entry.sensor + ' is made for the open sea: in lakes, coastal lagoons and waters within about ' +
				OPEN_SEA_KM + ' km of the land its values are not reliable (its pixels of 4.6 km mix water and land, and the sediments, the ' +
				'dissolved organic matter and the bottom can pass for chlorophyll). In turbid or productive waters, NDCI ' +
				'(Sentinel-2, since 2017) is an alternative: an index, not a concentration, that a shallow bottom also changes.';
		}
		if (!entry.valid_area) return null;
		return entry.index + ' of ' + entry.sensor + ' is calibrated only for the ' + entry.valid_area.name + ': elsewhere its ' +
			'values are not chlorophyll. In the open sea, use Chl-a (Modis); in other lakes, reservoirs and lagoons, NDCI (Sentinel-2), ' +
			'an index and not a concentration.';
	}

	// The variables of the catalog with a valid_area (validAreaWarning), by their ref: whether the geometry GEOM is
	// inside it, with geometries computed within 100 m (services._inside), on the server
	function inValidAreas(geom) {
		var out = {};
		CATALOG.variables.forEach(function (e) {
			if (e.valid_area) out[String(e.ref)] = ee.Geometry.Polygon([e.valid_area.polygon], null, false).contains(geom, 100);
		});
		return out;
	}

	// services.open_sea: on the server, whether most of the water of the geometry GEOM is sea with nothing else within OPEN_SEA_KM
	function openSea(geom) {
		var cover = ee.ImageCollection(OCEAN.image).select(OCEAN.band).mosaic().unmask(OCEAN.value);
		var sea = cover.neq(OCEAN.value).focalMax(1000 * OPEN_SEA_KM, 'circle', 'meters').not();
		var found = ee.Image.cat([sea.rename('sea'), cover.neq(0).rename('water')]).reduceRegion({
			reducer: ee.Reducer.sum(), geometry: geom, scale: geom.area(1000).divide(2e4).sqrt().max(300).min(2000),
			bestEffort: true, tileScale: 4
		});
		return ee.Number(found.get('sea')).multiply(2).gt(ee.Number(found.get('water')));
	}

	// Whether the point LON, LAT is inside the valid_area of ENTRY (without Earth Engine, for the field app)
	function pointInValidArea(entry, lon, lat) {
		var ring = entry.valid_area.polygon, inside = false;
		for (var i = 0, j = ring.length - 1; i < ring.length; j = i++) {
			if ((ring[i][1] > lat) !== (ring[j][1] > lat) && lon < (ring[j][0] - ring[i][0]) * (lat - ring[i][1]) /
				(ring[j][1] - ring[i][1]) + ring[i][0]) inside = !inside;
		}
		return inside;
	}

	// areas.region of {island_at: [LON, LAT]}: the island of more than 1 km² at that point
	function islandAt(lon, lat) {
		var label = 'Island at ' + lat.toFixed(5) + ', ' + lon.toFixed(5);
		return ee.FeatureCollection(ISLANDS).filterBounds(ee.Geometry.Point([lon, lat])).map(function (f) {
			return f.set('name', ee.Algorithms.If(ee.String(f.get('Name')).length().gt(0), f.get('Name'), label));
		});
	}

	// areas.find_protected_areas: ee.FeatureCollection (without geometries) of the protected areas whose name contains
	// TEXT, in any case and with or without accents (without the closest names of the package when none does); with
	// RAMSAR, only the Ramsar sites; with a WDPA ID as TEXT, the area of that number
	function findProtectedAreas(text, limit, ramsar) {
		var fc = ee.FeatureCollection(WDPA);
		if (ramsar) fc = fc.filter(ee.Filter.stringContains('DESIG_ENG', RAMSAR));
		var number = /^\s*(?:WDPA\s*)?(\d+)\s*$/i.exec(text);
		var ids = number ? [Number(number[1])] : [];
		var found = number ? fc.filter(ee.Filter.or(ee.Filter.inList('SITE_ID', ids), ee.Filter.inList('WDPAID', ids))) :
			searchNames(fc, ['NAME', 'NAME_ENG'], text);
		return found.map(function (x) { return x.set('RANK', wdpaRank(x)); })
			.sort('RANK').limit(limit || 20).map(function (x) {
				return ee.Feature(null, x.toDictionary(WDPA_FIELDS.concat(['GIS_AREA'])));
			});
	}

	// areas.with_outlines: an ee.FeatureCollection with the vertices, the perimeter and the area of the outline of each
	// protected area of IDS, to evaluate after the list of the search (1 or 2 s); then coarseOutlines
	function wdpaOutlines(ids) {
		return ee.FeatureCollection(WDPA).filter(ee.Filter.inList('SITE_ID', ids)).map(function (f) {
			var g = f.geometry();
			var rings = ee.List(ee.Algorithms.If(g.type().equals('GeometryCollection'), g.geometries().map(function (part) {
				part = ee.Geometry(part);  // of a collection, which has lines too: only the polygons
				return ee.Algorithms.If(ee.List(['Polygon', 'MultiPolygon']).contains(part.type()), part.coordinates(), []);
			}), g.coordinates()));
			return ee.Feature(null, {SITE_ID: f.get('SITE_ID'), vertices: rings.flatten().length().divide(2),
				perimeter: g.perimeter(OUTLINE_MAX_ERROR), area: g.area(OUTLINE_MAX_ERROR)});
		});
	}

	// {SITE_ID: vertices} of the areas of the evaluated wdpaOutlines with very few vertices for their size
	// (areas.is_coarse_outline): maybe an approximate outline
	function coarseOutlines(info) {
		var total = {}, out = {};
		info.features.forEach(function (f) {  // the parcels of an area are one region: their sum
			var p = f.properties, t = total[p.SITE_ID] = total[p.SITE_ID] || [0, 0, 0];
			t[0] += p.vertices || 0;
			t[1] += p.perimeter || 0;
			t[2] += p.area || 0;
		});
		Object.keys(total).forEach(function (id) {
			var t = total[id];
			if (t[0] && t[2] && t[1] / t[0] > COARSE_SIDE * Math.sqrt(t[2])) out[id] = t[0];
		});
		return out;
	}

	// areas.wdpa_rank: the strict reserves and national parks (IUCN Ia, Ib and II) first, each from the largest
	function wdpaRank(x) {
		var strict = ee.List(STRICT_IUCN).contains(x.get('IUCN_CAT'));
		var area = ee.Number(ee.Algorithms.If(x.get('GIS_AREA'), x.get('GIS_AREA'), 0));  // 0 without it
		return ee.Number(ee.Algorithms.If(strict, 0, 1)).multiply(1e8).subtract(area);
	}

	// areas.wdpa_row: REP_AREA from the polygons (GIS_AREA) when WDPA reports 0, and its misspellings of DESIG_ENG
	function wdpaRow(p) {
		var out = {};
		Object.keys(p).forEach(function (k) { if (k !== 'GIS_AREA') out[k] = p[k]; });
		if (!p.REP_AREA && p.GIS_AREA) {
			out.REP_AREA = p.GIS_AREA;
			out.AREA_FROM = 'GIS_AREA';
		}
		if (DESIG_FIXES[p.DESIG_ENG]) out.DESIG_ENG = DESIG_FIXES[p.DESIG_ENG];
		return out;
	}

	// The simplified geometries of the protected areas IDS (areas._fetched), to evaluate once: then wdpaRegion
	function wdpaGeometries(ids) {
		var f = ee.Filter.or(ee.Filter.inList('SITE_ID', ids), ee.Filter.inList('WDPAID', ids));
		return named(ee.FeatureCollection(WDPA).filter(f), 'NAME').map(function (x) {
			return ee.Feature(x.geometry(), {name: x.get('name'), id: x.get('SITE_ID')}).simplify(WDPA_MAX_ERROR);
		});
	}

	// areas._geojson_polygons: the polygons of a GeoJSON geometry (WDPA has collections with lines), or null
	function geojsonPolygons(geom) {
		if (geom.type === 'Polygon' || geom.type === 'MultiPolygon') return geom;
		if (geom.type !== 'GeometryCollection') return null;
		var coords = [];
		(geom.geometries || []).forEach(function (g) {
			if (g.type === 'Polygon') coords.push(g.coordinates);
			else if (g.type === 'MultiPolygon') coords = coords.concat(g.coordinates);
		});
		return coords.length ? {type: 'MultiPolygon', coordinates: coords} : null;
	}

	// areas.told_apart: the names of the protected areas ROWS ([{name, id}]), those repeated with their WDPA ID
	function wdpaToldApart(rows) {
		return rows.map(function (r) {
			var same = rows.filter(function (q) { return q.name === r.name; }).length;
			return same > 1 && r.id !== undefined && r.id !== null ? r.name + ' (WDPA ' + r.id + ')' : r.name;
		});
	}

	// ee.FeatureCollection of the evaluated wdpaGeometries
	function wdpaRegion(info) {
		var found = [];
		info.features.forEach(function (f) {
			var g = geojsonPolygons(f.geometry);
			if (g) found.push({geometry: g, name: f.properties.name, id: f.properties.id});
		});
		var names = wdpaToldApart(found);
		var feats = found.map(function (f, i) { return ee.Feature(ee.Geometry(f.geometry), {name: names[i]}); });
		if (!feats.length) throw new Error('no protected area of WDPA with that ID');
		return ee.FeatureCollection(feats);
	}

	function ecoregionAt(lon, lat) {
		return named(ee.FeatureCollection(ECOREGIONS).filterBounds(ee.Geometry.Point([lon, lat])), 'ECO_NAME');
	}

	// areas._whole: X as a whole number, or null if it is not one
	function wholeNumber(x) {
		var text = String(x).trim(), f = Number(text);
		return text !== '' && isFinite(f) && f === Math.round(f) ? f : null;
	}

	// catalog.biomes: the biomes of RESOLVE Ecoregions 2017 (the classes of BIOME), [{code, name (in Spanish with LANG
	// 'es'), colour}], from the lowest code
	function biomes(lang) {
		var rows = classRows('biomes');
		return Object.keys(rows).map(Number).sort(function (a, b) { return a - b; }).map(function (code) {
			var row = rows[code];
			return {code: code, name: (lang === 'es' && row.name_es) || row.name, colour: row.colour};
		});
	}

	// areas.biome_name: the name of the biome CODE (in Spanish with LANG 'es'), or null
	function biomeName(code, lang) {
		var c = wholeNumber(code), b = biomes(lang).filter(function (x) { return x.code === c; })[0];
		return b ? b.name : null;
	}

	// catalog.ecoregions_of_biome: the ECO_IDs of the ecoregions of the biome CODE in the table of classes (99, Rock
	// and Ice, is the ECO_ID 0), from the lowest
	function ecoregionsOfBiome(code) {
		var rows = classRows('ecoregions');
		return Object.keys(rows).map(Number).filter(function (eco) { return Number(rows[eco].group) === Number(code); })
			.sort(function (a, b) { return a - b; });
	}

	// areas.biome_codes: V (a code of a biome, a list of them or a text with commas) as the codes of the biomes, each
	// once, in their order; an Error if one is not a code of the table of the biomes, or if there are none
	function biomeCodes(v) {
		var values = typeof v === 'string' ? v.replace(/;/g, ',').split(',').filter(function (x) { return x.trim(); }) :
			Array.isArray(v) ? v : [v];
		if (!values.length) {
			throw new Error('biome_id takes the codes of the biomes of RESOLVE Ecoregions 2017, ' + BIOME_CODES +
				', e.g. 12: list_classes of BIOME gives them');
		}
		var known = biomes().map(function (b) { return b.code; }), out = [];
		values.forEach(function (x) {
			var c = wholeNumber(x);
			if (c === null || known.indexOf(c) < 0) {
				var shown = c !== null ? String(c) : typeof x === 'string' ? repr(x) : String(x);
				throw new Error('biome_id takes the codes of the biomes of RESOLVE Ecoregions 2017, ' + BIOME_CODES +
					', not ' + shown + ': list_classes of BIOME gives them');
			}
			if (out.indexOf(c) < 0) out.push(c);
		});
		return out;
	}

	// areas._biome: the biome CODE as a single feature named by its name (and with its code, biome): the union of the
	// ecoregions of its ECO_IDs in the table of classes, dissolved with a tolerance of BIOME_MAX_ERROR m; with INSIDE
	// (an ee.Geometry), only the ecoregions that touch it
	function biomeFeature(code, inside) {
		var eco = ee.FeatureCollection(ECOREGIONS).filter(ee.Filter.inList('ECO_ID', ecoregionsOfBiome(code)));
		if (inside) eco = eco.filterBounds(inside);
		var union = eco.geometry(BIOME_MAX_ERROR).dissolve(BIOME_MAX_ERROR);
		return ee.Feature(union, {name: biomeName(code), biome: code});
	}

	// areas.region of {biome_id: V}: a feature per biome of V (see biomeCodes), only their ecoregions that touch INSIDE
	// if given (then withinRegion keeps their part inside it)
	function biomeRegion(v, inside) {
		return ee.FeatureCollection(biomeCodes(v).map(function (c) { return biomeFeature(c, inside); }));
	}

	// areas._biome_at, the region {biome_at: [LON, LAT]}: the biome of the ecoregion at the point as biomeFeature
	// (two at a boundary; none in the sea); of each biome, its feature if one of its ecoregions is there (If: only that
	// one is joined)
	function biomeAt(lon, lat, inside) {
		var at = ee.FeatureCollection(ECOREGIONS).filterBounds(ee.Geometry.Point([lon, lat]));
		var feats = biomes().map(function (b) {
			return ee.Algorithms.If(at.filter(ee.Filter.inList('ECO_ID', ecoregionsOfBiome(b.code))).size(),
				biomeFeature(b.code, inside), null);
		});
		return ee.FeatureCollection(ee.List(feats).removeAll([null]));
	}

	// areas._within: the part of each feature of FC inside INSIDE (the geometry of the region of within, with the
	// tolerance WITHIN_MAX_ERROR: e.g. bboxRegion(bounds).geometry(WITHIN_MAX_ERROR)), with its properties; the
	// features outside it are left out
	function withinRegion(fc, inside) {
		return fc.filterBounds(inside).map(function (f) {
			return f.intersection(ee.Feature(inside), WITHIN_MAX_ERROR);
		});
	}

	function bboxRegion(bbox, name) {
		return ee.FeatureCollection([ee.Feature(ee.Geometry.Rectangle(bbox, null, false), {name: name || 'bbox'})]);
	}

	// Time series (timeseries.py) -----------------------------------------------------------------------------------

	var STEPS = ['daily', '16-day', 'monthly', 'annual'];
	var MAX_ROWS = 4000;
	var MAX_STEPS = 120;
	var TARGET_PIXELS = 1e6;
	var SPLIT_ERRORS = ['too many concurrent', 'memory limit', 'timed out', 'computation timed out'];
	var RETRY_ERRORS = ['429', 'quota', 'unavailable', '503', '500', 'deadline', 'internal error'];

	// The steps of timeseries.bins, except 'daily' (dailyDays)
	function seriesBins(s, step) {
		checkSpecStep(s, step);  // the snow melt-out day, the GPP: one per year (timeseries.table)
		var wins = windows(s.period, s.season);
		var out = [];
		if (step === 'annual') {
			wins.forEach(function (w) { out.push([w[1], w[2]]); });
		} else if (step === 'monthly' || step === '16-day') {
			wins.forEach(function (w) {
				bins(w, step).forEach(function (b) { out.push([b[1], b[2]]); });
			});
		} else {
			throw new Error('unknown step ' + step + ': use ' + STEPS.join(', '));
		}
		return out.map(function (b) { return [iso(b[0]), iso(b[1])]; });
	}

	// Animations (services.timelapse, monitoreo.animation): a frame per step of the period, the metric of its images
	// coloured with one colour ramp for every frame, on a light grey region (no data) over white, with its outline. The
	// app shows them as a ui.Thumbnail of the frames; the dates go in a label (the GIF of Python has them written)
	var ANIMATION_STEPS = ['annual', 'monthly', '16-day'];  // the days with images (daily) only in Python
	var MAX_FRAMES = 120;
	var TOTALS = ['sum', 'count', 'days'];  // metrics that grow with the images or the days: that of the period is that
	// of all its steps
	var FRAME_COLOURS = {noData: 'd9d9d9', outside: 'ffffff', outline: '000000'};
	var MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
		'October', 'November', 'December'];
	var MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
		'noviembre', 'diciembre'];

	// animation.label: the date of a frame of STEP from FIRST to the day before AFTER (in a SEASON that crosses the new year,
	// '2022-23')
	function frameLabel(step, first, after, lang, season) {
		var a = date(first), last = addDays(date(after), -1);
		if (step === 'annual') {
			if (crossesYear(season)) return stepName(first, step, season);
			return a.getUTCFullYear() === last.getUTCFullYear() ? String(a.getUTCFullYear()) :
				a.getUTCFullYear() + '-' + last.getUTCFullYear();
		}
		if (step === 'monthly') {
			return (lang === 'es' ? MESES : MONTH_NAMES)[a.getUTCMonth()] + (lang === 'es' ? ' de ' : ' ') +
				a.getUTCFullYear();
		}
		return iso(a) === iso(last) ? iso(a) : iso(a) + (lang === 'es' ? ' a ' : ' to ') + iso(last);
	}

	// The steps of the frames of S ([first day, day after the last]), at most MAX_FRAMES (animation.check)
	function animationSteps(s, step) {
		if (ANIMATION_STEPS.indexOf(step) < 0) {
			throw new Error('unknown step ' + step + ': use ' + ANIMATION_STEPS.join(', '));
		}
		var steps = seriesBins(s, step);
		if (steps.length > MAX_FRAMES) {
			throw new Error(steps.length + ' frames: an animation has at most ' + MAX_FRAMES + '; use a longer step ' +
				'(annual, monthly) or a shorter period');
		}
		if (!steps.length) throw new Error('the period (and season) has no time step');
		return steps;
	}

	// The images of the frames of S over REGIONS (the METRIC of the images of each of STEPS, cut to REGIONS)
	function frameImages(s, regions, steps, metric) {
		knownFill(s, regions.geometry(), steps);
		s = withMetric(s, metric);
		var col = collection(s, regions.geometry());
		filteredWarning(s);
		return steps.map(function (b) { return stepImage(s, col, b[0], b[1]).clipToCollection(regions); });
	}

	// maps.frame_ranges: ee.List of the percentiles PCTS of each frame of S over REGIONS ({value_lo, value_hi}, null
	// for a frame without values) on pixels of SCALE, to evaluate once: each frame stretched between those of its own
	// values (services.timelapse by default)
	function frameRanges(s, regions, steps, metric, scale, pcts) {
		var geom = regions.geometry();
		return ee.List(frameImages(s, regions, steps, metric).map(function (img) {
			return percentiles(img, geom, scale, pcts);
		}));
	}

	// The colour ramp of each frame (services.timelapse) from the evaluated RANGES of frameRanges: between the
	// percentiles of each frame, or VMIN and VMAX for the ends given; a frame without values (or all of them, if Earth
	// Engine could not compute them: RANGES not a list) has the range of the catalog of ENTRY
	function frameVis(ranges, entry, palette, vmin, vmax, n) {
		var out = [];
		for (var i = 0; i < n; i++) {
			out.push(visParams(Array.isArray(ranges) ? ranges[i] : null, entry, palette, vmin, vmax));
		}
		return out;
	}

	// The range of maps.union from the evaluated RANGES of frameRanges, {value_lo, value_hi} as that of a map: from the
	// lowest of the first percentiles of the frames to the highest of the second ones; null without values
	function frameUnion(ranges) {
		var found = (Array.isArray(ranges) ? ranges : []).filter(function (r) {
			return r && given(r.value_lo) && given(r.value_hi);
		});
		if (!found.length) return null;
		return {value_lo: Math.min.apply(null, found.map(function (r) { return r.value_lo; })),
			value_hi: Math.max.apply(null, found.map(function (r) { return r.value_hi; }))};
	}

	// ee.ImageCollection of the frames (animation.frames) of the variable S over REGIONS, a frame per STEPS, each the
	// METRIC of its images coloured with VIS (one for every frame, or a list with one per frame)
	function animationFrames(s, regions, steps, metric, vis) {
		var outside = ee.Image.constant(0).visualize({palette: [FRAME_COLOURS.outside]});
		var inside = ee.Image.constant(0).clipToCollection(regions).visualize({palette: [FRAME_COLOURS.noData]});
		var outline = ee.Image().byte().paint(regions, 1, 2).visualize({palette: [FRAME_COLOURS.outline]});
		var images = frameImages(s, regions, steps, metric);
		return ee.ImageCollection.fromImages(steps.map(function (b, i) {
			var v = Array.isArray(vis) ? vis[i] : vis;
			return outside.blend(inside).blend(images[i].visualize(v)).blend(outline)
				.set('system:time_start', date(b[0]).getTime());
		}));
	}

	// Area by class (services.area_by_class, monitoreo.classes): hectares and % of each class over each feature, of a
	// land cover map of a year, of the map of a variable cut at some values (breaks) or of its trend on each pixel
	var TREND_CLASSES = [[-1, 'significant decrease', 'd7191c', 'disminución significativa'],
		[0, 'no significant trend', 'bdbdbd', 'sin tendencia significativa'],
		[1, 'significant increase', '1a9641', 'aumento significativo']];
	var LANDCOVER_COLOURS = {water: '419bdf', trees: '397d49', grassland: '88b053', wetland: '7a87c6',
		cropland: 'e49635', shrubland: 'dfc35a', built: 'c4281b', bare: 'a59b8f', snow: 'b39fe1'};
	var AREA_TARGET_PIXELS = 1e7;

	// classes.check_breaks: an increasing list of numbers, from a list or a text with commas (or with semicolons, and
	// then a comma between two digits is decimal: '0,1; 0,2')
	function checkBreaks(breaks) {
		if (typeof breaks === 'string') {
			if (breaks.indexOf(';') >= 0) breaks = breaks.replace(/(\d),(\d)/g, '$1.$2').replace(/;/g, ',');
			breaks = breaks.split(',').filter(function (b) { return b.trim(); });
		}
		var out = (breaks || []).map(function (b) { return Number(b); });
		if (!out.length) throw new Error('give at least one break, e.g. [0.2, 0.4, 0.6]');
		if (out.some(function (b) { return !isFinite(b); })) {
			throw new Error('breaks are numbers, e.g. [0.2, 0.4, 0.6]; not ' + JSON.stringify(breaks));
		}
		for (var i = 1; i < out.length; i++) {
			if (out[i] <= out[i - 1]) throw new Error('breaks go from the lowest to the highest, each once: ' + out.join(', '));
		}
		return out;
	}

	function brk(x) {
		return String(Number(x.toPrecision(6)));
	}

	// classes.break_classes: [class, label, from, to] of the classes of BREAKS, the labels with UNIT
	function breakClasses(breaks, unit, lang) {
		var u = unit ? ' ' + unit : '', es = lang === 'es';
		var out = [[0, (es ? 'menos de ' : 'below ') + brk(breaks[0]) + u, null, breaks[0]]];
		for (var i = 1; i < breaks.length; i++) {
			out.push([i, brk(breaks[i - 1]) + (es ? ' a ' : ' to ') + brk(breaks[i]) + u, breaks[i - 1], breaks[i]]);
		}
		out.push([breaks.length, brk(breaks[breaks.length - 1]) + u + (es ? ' o más' : ' or more'),
			breaks[breaks.length - 1], null]);
		return out;
	}

	// classes.classify_breaks
	function classifyBreaks(value, breaks) {
		var out = ee.Image.constant(0).updateMask(ee.Image(value).mask().select(0));
		breaks.forEach(function (b) { out = out.add(ee.Image(value).gte(b)); });
		return out.toInt().rename('class');
	}

	// classes.trend_classes: those of TREND_CLASSES, with the colours of the changes of the entry E (diverging) if they
	// are not those of most of the variables (e.g. blue and red for a temperature)
	function trendClasses(e) {
		var ramp = diverging(e);
		if (ramp === DIVERGING) return TREND_CLASSES;
		var ends = {'-1': ramp[1], '1': ramp[ramp.length - 2]};
		return TREND_CLASSES.map(function (c) { return [c[0], c[1], ends[c[0]] || c[2], c[3]]; });
	}

	// classes.classify_trend: -1 significant decrease, 0 no significant trend, 1 significant increase (p < ALPHA or, with FDR, the
	// threshold of bhThreshold, p <= p*: none without it)
	function classifyTrend(trend, alpha, fdr) {
		trend = ee.Image(trend);
		var slope = trend.select('slope'), p = trend.select('p_value');
		var significant = !fdr ? p.lt(alpha || 0.05) : fdr.p_star ? p.lte(fdr.p_star) : p.multiply(0);
		return significant.multiply(slope.gt(0).subtract(slope.lt(0))).toInt().rename('class').updateMask(slope.mask());
	}

	// classes.by_chance and its line (classes.chance_text, report_es.chance_text): of the ROWS of the classes of a trend (areaRows),
	// the hectares that would be significant if no pixel had a trend (ALPHA of those tested, half in each direction) or, with FDR
	// (the threshold of bhThreshold), those of the significant ones expected to be false; null without any trend
	// classes.mk_size and chance_share: the share of the pixels without a trend with p < ALPHA in TEST, ALPHA or less with few YEARS
	function mkSize(n, alpha) {
		var share = [1], pairs = n * (n - 1) / 2, sd = Math.sqrt(n * (n - 1) * (2 * n + 5) / 18), out = 0;
		for (var k = 2; k <= n; k++) {
			var wider = [];
			for (var i = 0; i < share.length + k - 1; i++) wider.push(0);
			for (i = 0; i < share.length; i++) for (var j = 0; j < k; j++) wider[i + j] += share[i] / k;
			share = wider;
		}
		share.forEach(function (v, m) {
			if (pairs !== 2 * m && erfc((Math.abs(pairs - 2 * m) - 1) / sd / Math.SQRT2) < alpha) out += v;
		});
		return out;
	}
	function chanceShare(alpha, test, years) {
		if (!years || years < 2 || years > 60 || ['mk', 'mk-ar1'].indexOf(test || 'mk') < 0) return alpha;
		var size = mkSize(years, alpha);
		return size < 0.8 * alpha ? size : alpha;
	}
	function byChance(rows, alpha, test, years, fdr) {
		var sum = {'-1': 0, '0': 0, '1': 0};
		rows.forEach(function (r) { sum[r['class']] += r.ha || 0; });
		var tested = sum['-1'] + sum['0'] + sum['1'], both = sum['-1'] + sum['1'];
		if (!tested) return null;
		var out = {tested_ha: tested, decrease_ha: sum['-1'], increase_ha: sum['1'], test: test || 'mk', years: years || null};
		if (!fdr) {
			out.alpha = alpha;
			out.share = chanceShare(alpha, test, years);
			out.expected_ha = out.share * tested;
			return out;
		}
		out.fdr = fdr.q;
		out.p_star = fdr.p_star;
		out.m = fdr.m;
		out.false_ha = fdr.q * both;
		if (fdr.min_q !== undefined) out.min_q = fdr.min_q;
		return out;
	}
	function chanceText(info, lang) {
		var es = lang === 'es';
		function local(s) { return es ? s.replace('.', ',') : s; }
		function num(v) {  // in Spanish 1234 and, from 10 000 on, with a thin space (report.number_es)
			var s = v.toFixed(v >= 100 ? 0 : 1).split('.');
			var whole = es && s[0].length < 5 ? s[0] : s[0].replace(/\B(?=(\d{3})+(?!\d))/g, es ? '\u202f' : ',');
			return whole + (s[1] ? (es ? ',' : '.') + s[1] : '');
		}
		function plain(v, digits) {  // as %.3g of Python (or of DIGITS), for these values
			var s = Number(Number(v).toPrecision(digits || 3)), e;
			if (s && Math.abs(s) < 1e-4) {
				e = s.toExponential().split('e-');
				return local(e[0]) + 'e-' + (e[1].length < 2 ? '0' : '') + e[1];
			}
			return local(String(s));
		}
		var ar1 = info.test === 'mk-ar1', down = num(info.decrease_ha), up = num(info.increase_ha), tested = num(info.tested_ha);
		if (info.fdr !== undefined) {
			var q = plain(info.fdr, 6), least = info.min_q ? plain(info.min_q) : null, both = info.decrease_ha + info.increase_ha;
			if (info.m === 0) {
				return es ? 'Tasa de falsos descubrimientos q = ' + q + ' (Benjamini-Hochberg): ningún píxel con un valor p que comparar.' :
					'False discovery rate q = ' + q + ' (Benjamini-Hochberg): no pixel with a p-value to compare.';
			}
			if (!both) {
				return es ? 'Ningún píxel es significativo con la tasa de falsos descubrimientos q = ' + q + ' (Benjamini-Hochberg)' +
					(least ? '; la menor q con alguno es ' + least : '') + '. Eso no prueba que no haya tendencia: con pocos años ' +
					'solo se ven las fuertes.' :
					'No pixel is significant at the false discovery rate q = ' + q + ' (Benjamini-Hochberg)' +
					(least ? '; the smallest q with any is ' + least : '') + '. That does not prove that there is no trend: few ' +
					'years only show the strong ones.';
			}
			var p = info.p_star ? ', p ≤ ' + plain(info.p_star) : '', part = plain(100 * info.fdr), wrong = num(info.false_ha);
			var fall = info.decrease_ha <= info.increase_ha, less = fall ? info.decrease_ha : info.increase_ha;
			var few = less > 0 && less < info.false_ha;  // the smaller class can be false as a whole
			return es ? 'Tasa de falsos descubrimientos q = ' + q + ' (Benjamini-Hochberg' + p + '): en muchas regiones parecidas, de ' +
				'media sería falso como mucho el ' + part + ' % de lo significativo; de las ' + num(both) + ' ha significativas de aquí, ' +
				'unas ' + wrong + ' ha, entre descensos y aumentos. Es una media, no un límite: en una sola región puede ser mucho más' +
				(ar1 ? ', y es algo más si cada año depende del anterior (mk-ar1 corrige la mayor parte, no todo)' :
					', y es más si cada año depende del anterior (la prueba mk-ar1 corrige la mayor parte)') + '.' +
				(few ? ' Las ' + num(less) + ' ha de ' + (fall ? 'descenso' : 'aumento') + ' son menos que esas: todas podrían ser falsas.' : '') :
				'False discovery rate q = ' + q + ' (Benjamini-Hochberg' + p + '): over many regions alike, on average at most ' + part +
				' % of what is significant would be false; of the ' + num(both) + ' ha significant here, about ' + wrong + ' ha, decreases ' +
				'and increases together. It is a mean, not a limit: in a single region it can be much more' +
				(ar1 ? ', and it is somewhat more if each year depends on the one before (mk-ar1 corrects most of that, not all)' :
					', and it is more if each year depends on the one before (the test mk-ar1 corrects most of that)') + '.' +
				(few ? ' The ' + num(less) + ' ha of ' + (fall ? 'decrease' : 'increase') + ' are fewer than those: all of them could be false.' : '');
		}
		var a = plain(info.alpha, 6), share = plain(100 * info.share, 2), every = num(info.expected_ha), half = num(info.expected_ha / 2);
		var short = info.share < info.alpha ? (es ? ', pues con ' + info.years + ' años la prueba da menos del ' :
			', as with ' + info.years + ' years the test passes less than ') + plain(100 * info.alpha, 6) + ' %' : '';
		return es ? 'Esperado por azar: si ningún píxel tuviera tendencia, unas ' + every + ' ha (el ' + share + ' % de las ' + tested +
			' ha analizadas' + short + ') tendrían igualmente p < ' + a + ', ' + half + ' ha de descenso y ' + half + ' ha de aumento; ' +
			'aquí son ' + down + ' ha y ' + up + ' ha. Es una media, no un límite: los píxeles vecinos cambian juntos, y en una sola ' +
			'región el azar puede dar mucho más o mucho menos' +
			(ar1 ? ', y da algo más si cada año depende del anterior (mk-ar1 corrige la mayor parte, no todo)' :
				', y da más si cada año depende del anterior (la prueba mk-ar1 corrige la mayor parte)') +
			'. La tasa de falsos descubrimientos (fdr) limita, de media, la parte falsa de lo significativo.' :
			'Expected by chance: if no pixel had a trend, about ' + every + ' ha (' + share + ' % of the ' + tested +
			' ha tested' + short + ') would still have p < ' + a + ', ' + half + ' ha as decreases and ' + half + ' ha as increases; ' +
			'here they are ' + down + ' ha and ' + up + ' ha. It is a mean, not a limit: neighbouring pixels change together, and in a ' +
			'single region chance can give much more or much less' +
			(ar1 ? ', and it gives somewhat more if each year depends on the one before (mk-ar1 corrects most of that, not all)' :
				', and it gives more if each year depends on the one before (the test mk-ar1 corrects most of that)') +
			'. The false discovery rate (fdr) limits, on average, the false share of what is significant.';
	}
	// classes.add_chance: the ROWS of the classes of a trend with by_chance_ha (null for the class without a significant trend)
	function addChance(rows, share) {
		var n = TREND_CLASSES.length, tested = {};
		rows.forEach(function (r, i) {  // the classes of each feature follow one another
			var k = Math.floor(i / n);
			tested[k] = (tested[k] || 0) + (r.ha || 0);
		});
		return rows.map(function (r, i) {
			var ha = tested[Math.floor(i / n)], out = {};
			Object.keys(r).forEach(function (k) { out[k] = r[k]; });
			out.by_chance_ha = r['class'] && ha ? share / 2 * ha : null;
			return out;
		});
	}

	// classes.scale_for, from the AREA of the biggest region (m²)
	function areaScale(native, area) {
		return defaultScale(native, area, AREA_TARGET_PIXELS);
	}

	// classes.hectares: the grouped sum of the true area of the pixels by class over each feature, to evaluate
	function classHectares(classesImg, regions, scale, crs) {
		return ee.Image.pixelArea().divide(1e4).updateMask(ee.Image(classesImg).mask()).addBands(classesImg)
			.reduceRegions({collection: regions, reducer: ee.Reducer.sum().group(1, 'class'), scale: scale, crs: crs,
				tileScale: 4});
	}

	// classes.NO_DATA, MIN_COVERAGE and with_no_data: the class of the pixels without data of CLASSESIMG, only on those
	// that the conditions of where keep (KEPT, or null)
	var NO_DATA = -9999, AREA_MIN_COVERAGE = 0.9;
	function withNoData(classesImg, kept) {
		var img = ee.Image(classesImg).unmask(NO_DATA, false);
		return kept ? img.updateMask(kept) : img;
	}

	// classes.split_no_data: takes the class NO_DATA out of the groups of the evaluated FEATURES of classHectares, whose
	// property coverage is then the fraction of their area with data (null without area)
	function splitNoData(features) {
		features.forEach(function (f) {
			var groups = f.properties.groups || [], sum = function (list) {
				return list.reduce(function (a, g) { return a + g.sum; }, 0);
			};
			var valid = groups.filter(function (g) { return Math.round(g['class']) !== NO_DATA; }), total = sum(groups);
			f.properties.groups = valid;
			f.properties.coverage = total ? sum(valid) / total : null;
		});
		return features;
	}

	// classes.low_coverage: the warning of the FEATURES of splitNoData with data in less than AREA_MIN_COVERAGE of their
	// area, noted for the results panel, or null
	function lowCoverage(features) {
		var low = features.filter(function (f) {
			var c = f.properties.coverage;
			return c !== null && c !== undefined && c < AREA_MIN_COVERAGE;
		});
		if (!low.length) return null;
		var names = low.slice(0, 5).map(function (f) {
			var c = f.properties.coverage;
			return String(f.properties.name) + ' (' + (!c ? 'no data' : c < 0.01 ? 'less than 1 %' : (100 * c).toFixed(0) + ' %') + ')';
		}).join(', ');
		return noteWarning('Only a part of the area has data in: ' + names + (low.length > 5 ? ' and others' : '') +
			'. The hectares are those of that part, not of the whole region: do not compare them with those of another ' +
			'period or region without looking at their coverage. A longer period or fewer pixel filters may give more ' +
			'data (image_count, count in the command line, tells how many images there are).', 'LowCoverage');
	}

	// The classes of the breaks through time (services.area_by_class with breaks and a step): AREA_STEPS, its steps
	var AREA_STEPS = ['annual', 'monthly', '16-day'], AREA_BANDS = 150, AREA_CONTRAST = 0.1;

	// parameters.check: whether the VERSION that saved some parameters is older than the first one whose area_by_class takes step
	// with breaks (parameters.AREA_STEPS), and is not this one: it saved the step of the trends, annual, without using it
	function unusedAreaStep(version) {
		if (!version || version === CATALOG.about.version) return false;
		var v = String(version).split('.').slice(0, 3).map(Number), first = [0, 3, 174];
		for (var i = 0; i < 3; i++) {
			if (isNaN(v[i])) return false;
			if (v[i] !== first[i]) return v[i] < first[i];
		}
		return false;
	}

	// classes._ramp_places: the place (0 to 1) of each class of BREAKS on the ramp of the entry E: the middle of its values
	// between minp and maxp, which close the open classes; those with almost the same colour are moved apart to AREA_CONTRAST
	// (apart); without a range, or with too many classes, the middles of as many equal parts of the ramp
	function rampPlaces(breaks, e) {
		var n = breaks.length + 1, even = [], lo = (e || {}).minp, hi = (e || {}).maxp;
		for (var i = 0; i < n; i++) even.push((i + 0.5) / n);
		if (!breaks.length) return even;
		if (typeof lo !== 'number' || typeof hi !== 'number' || hi <= lo) return even;
		var ends = [Math.min(lo, breaks[0])].concat(breaks, [Math.max(hi, breaks[n - 2])]);
		var places = ends.slice(1).map(function (b, j) {
			return Math.max(0, Math.min(1, ((ends[j] + b) / 2 - lo) / (hi - lo)));
		});
		return (n - 1) * AREA_CONTRAST > 1 ? even : apart(places, AREA_CONTRAST);
	}
	// classes._apart: the increasing PLACES, each at least GAP over the one before, moved as little as possible (isotonic regression)
	function apart(places, gap) {
		var blocks = [], flat = [], top = 1 - (places.length - 1) * gap;
		places.forEach(function (p, i) {
			blocks.push([p - i * gap, 1]);
			for (var k = blocks.length - 1; k > 0 && blocks[k - 1][0] / blocks[k - 1][1] > blocks[k][0] / blocks[k][1]; k--) {
				var last = blocks.pop();
				blocks[k - 1][0] += last[0];
				blocks[k - 1][1] += last[1];
			}
		});
		blocks.forEach(function (b) {
			for (var j = 0; j < b[1]; j++) flat.push(Math.max(0, Math.min(top, b[0] / b[1])));
		});
		return flat.map(function (f, i) { return f + i * gap; });
	}

	// classes.break_colours: the colour (hex, without #) of each class of BREAKS of the entry E (rampEntry), as its map has them,
	// or those of its class_colours (the open-water NDWI: blue from 0 up, the water, and neutral below)
	function breakColours(breaks, e) {
		var own = (e || {}).class_colours;
		if (own) {
			var above = Math.max(1, breaks.filter(function (b) { return b >= own.value; }).length);
			var along = function (colours, n) {
				var out = [];
				for (var i = 0; i < n; i++) out.push(rampColour(colours, n > 1 ? i / (n - 1) : 1));
				return out;
			};
			return along(own.below, breaks.length + 1 - above).concat(along(own.above, above));
		}
		if (e && given(e.blue_below)) {  // as in the map (blueColours): the classes wholly below that value, the blue of the water
			var k = breaks.filter(function (b) { return b <= e.blue_below; }).length, water = [], up = {maxp: e.maxp, minp: e.minp};
			if (typeof e.minp === 'number') up.minp = Math.max(e.minp, e.blue_below);
			for (var i = 0; i < k; i++) water.push(rampColour(WATER, k > 1 ? i / (k - 1) : 0));
			return water.concat(rampPlaces(breaks.slice(k), up).map(function (t) { return rampColour(ramp(e).slice(1), t); }));
		}
		return rampPlaces(breaks, e).map(function (t) { return rampColour(ramp(e), t); });
	}

	// services._areas_by_step: the image of the classes of BREAKS of the spec S (its metric, that of each step) in each of STEPS,
	// with the class NO_DATA where it has none (KEPT: whereMask, or null)
	function classImages(s, region, steps, breaks, kept) {
		knownFill(s, region, steps);
		var col = collection(s, region);
		filteredWarning(s);
		return steps.map(function (st) { return withNoData(classifyBreaks(stepImage(s, col, st[0], st[1]), breaks), kept); });
	}

	// classes.hectares_steps: the hectares of the classes CODES (and NO_DATA) of each of the images IMAGES over each feature of
	// REGIONS: DONE(error, [[[region, {class: ha}]] of each image]), PROGRESS(done, total) after each request
	function classSteps(images, codes, regions, scale, crs, done, progress) {
		codes = codes.concat([NO_DATA]);
		var area = ee.Image.pixelArea().divide(1e4), out = [], block = Math.max(1, Math.floor(AREA_BANDS / codes.length));
		function fetch(first, last, attempt, next) {  // the images from FIRST to the one before LAST
			var bands = [];
			for (var i = first; i < last; i++) {
				codes.forEach(function (c, k) { bands.push(area.multiply(ee.Image(images[i]).eq(c)).rename('s' + i + 'c' + k)); });
			}
			ee.Image.cat(bands).reduceRegions({collection: regions, reducer: ee.Reducer.sum(), scale: scale, crs: crs, tileScale: 4})
				.evaluate(function (fc, error) {
				if (!error) {
					for (var i = first; i < last; i++) {
						out[i] = fc.features.map(function (f) {
							var ha = {};
							codes.forEach(function (c, k) { ha[c] = f.properties['s' + i + 'c' + k] || 0; });
							return [String(f.properties.name), ha];
						});
					}
					return next();
				}
				var msg = String(error).toLowerCase(), has = function (e) { return msg.indexOf(e) >= 0; };
				if (SPLIT_ERRORS.some(has) && last - first > 1) {
					var half = Math.floor((first + last) / 2);
					return fetch(first, half, 0, function () { fetch(half, last, 0, next); });
				}
				if (attempt >= 3 || !(SPLIT_ERRORS.some(has) || RETRY_ERRORS.some(has))) return done(error);
				setTimeout(function () { fetch(first, last, attempt + 1, next); }, Math.pow(2, attempt) * 5000);
			});
		}
		function run(i) {
			if (i >= images.length) return done(null, out);
			var last = Math.min(i + block, images.length);
			fetch(i, last, 0, function () {
				if (progress) progress(last, images.length);
				run(last);
			});
		}
		run(0);
	}

	// classes.cut_steps: the STEPS of STEP that are not whole: the PERIOD cuts them, or they are not over TODAY
	function cutSteps(steps, step, period, season, today) {
		if (steps.length < 2) return [];
		var over = iso(addDays(date(today || iso(new Date())), 1)), whole = null;
		if (season && !season.length) season = null;
		if (step === 'annual' || step === 'monthly') {
			whole = {};
			windows([iso(addDays(date(period[0]), -366)), iso(addDays(date(period[1]), 366))], season).forEach(function (w) {
				(step === 'annual' ? [w] : bins(w, step)).forEach(function (b) { whole[iso(b[1]) + iso(b[2])] = true; });
			});
		}
		return steps.filter(function (st) { return st[1] > over || (whole && !whole[st[0] + st[1]]); });
	}

	// classes.cut_text: the warning of the STEPS that are not whole (cutSteps), noted for the results panel, or null
	function cutAreas(steps, step, season) {
		if (!steps.length) return null;
		return noteWarning('The areas by class of ' + steps.slice(0, 4).map(function (st) { return stepName(st[0], step, season); })
			.join(', ') + (steps.length > 4 ? ' and others' : '') + ' are those of a part of the step only (the period cuts it, or it ' +
			'is not over yet): they are left out of the key figures. Do not compare them with those of the whole steps; a period of ' +
			'whole years, or a season, avoids it.');
	}

	// classes.step_rows: the rows of the classes LEGEND ([class, label, {value_from, value_to}]) in each of STEPS, by region, date
	// and class, of BYSTEP (classSteps) and IMAGES (regionCounts: [{first day: images}] of each feature); the features of the same name numbered
	function stepAreaRows(steps, byStep, legend, images) {
		var out = [];
		(byStep[0] || []).forEach(function (first, i) {
			var same = byStep[0].slice(0, i).filter(function (r) { return r[0] === first[0]; }).length;
			var region = first[0] + (same ? ' (' + (same + 1) + ')' : '');
			steps.forEach(function (st, k) {
				var ha = byStep[k][i][1], none = ha[NO_DATA] || 0;
				var total = legend.reduce(function (a, c) { return a + (ha[c[0]] || 0); }, 0);
				legend.forEach(function (c) {
					var h = total ? ha[c[0]] || 0 : null;
					out.push({region: region, date: st[0], 'class': c[0], label: c[1], value_from: c[2].value_from,
						value_to: c[2].value_to, ha: h, percent: total ? 100 * h / total : null,
						coverage: total + none ? total / (total + none) : null, no_data_ha: none,
						n_images: images && images[i][st[0]] !== undefined ? images[i][st[0]] : null});
				});
			});
		});
		return out;
	}

	// The rows of a series of ROWS (stepAreaRows, of N classes): one per region and step, with its hectares with data as the value
	function areaSeries(rows, n) {
		var series = [];
		for (var i = 0; i < rows.length; i += n) {
			var g = rows.slice(i, i + n);
			series.push({region: g[0].region, date: g[0].date, coverage: g[0].coverage || 0, n_images: g[0].n_images,
				value: g[0].ha === null ? null : g.reduce(function (a, r) { return a + r.ha; }, 0)});
		}
		return series;
	}
	// services._areas_by_step: marks in ROWS (stepAreaRows, of the spec S and N classes) the steps that are not whole (partial) and
	// those that see less of their region than the others (low_coverage), with their warnings; LEFT: those of partialSums. Returns
	// the rows of a series, one per region and step ({region, date, value: the hectares with data, coverage, n_images})
	function markAreas(s, rows, n, steps, step, left) {
		var series = areaSeries(rows, n), key = function (r) { return r.region + '|' + (r.date || r.step); };
		var marked = markPartial(s, series, steps, left), low = {}, cut = {}, valued = {};
		seenInPart(s, marked, steps, step, null, null, false).partial.forEach(function (p) { low[key(p)] = true; });
		series.forEach(function (r) { if (r.value !== null) valued[key(r)] = valued[r.date] = true; });
		var names = (left || []).map(function (st) { return st[0]; });
		var ends = cutSteps(steps, step, s.period, s.season).filter(function (st) { return names.indexOf(st[0]) < 0; });
		cutAreas(ends.filter(function (st) { return valued[st[0]]; }), step, s.season);
		marked.forEach(function (r) { if (r.partial) cut[key(r)] = true; });
		ends.forEach(function (st) { series.forEach(function (r) { if (r.date === st[0]) cut[key(r)] = true; }); });
		rows.forEach(function (r) {
			if (cut[key(r)] && valued[key(r)]) r.partial = 1;
			if (low[key(r)] && valued[key(r)]) r.low_coverage = 1;
		});
		return series;
	}

	// classes.change and classes.summary: the first, lowest, highest and last step of each region and class of ROWS, and the
	// changes between them, without those marked partial or low_coverage
	function areaChange(a, b) {
		var d = b.ha - a.ha, hidden = [a, b].map(function (r) { return r.no_data_ha || 0; });
		return {ha: d, percent: a.ha ? 100 * d / a.ha : null,
			unsure: d > 0 ? hidden[0] >= d : d < 0 ? hidden[1] >= -d : Math.max(hidden[0], hidden[1]) > 0};
	}
	// classes.hectares_trend: the trend of the hectares of the rows USED of a region and class over the years, or null
	var AREA_TREND_YEARS = 10;
	function areaTrend(used, step) {
		if (step !== 'annual' || used.length < AREA_TREND_YEARS) return null;
		function of(key) {
			return trendRows(used.map(function (r) {
				return {region: '', part: 0, year: Number(r.date.slice(0, 4)), value: r[key]};
			}), 'annual', undefined, undefined, undefined, undefined, undefined, true)[0];
		}
		var t = of('ha'), unsure = false;
		if (used.some(function (r) { return r.no_data_ha; })) {
			var share = of('percent');
			unsure = t.significant !== share.significant || (t.significant && t.slope * share.slope < 0);
		}
		var out = {};
		['slope', 'tau', 'p_value', 'significant', 'p_ar1', 'phi', 'n', 'first_year', 'last_year'].forEach(function (k) { out[k] = t[k]; });
		out.unsure = unsure;
		return out;
	}
	function areaSummary(rows, step, season) {
		var groups = {}, order = [];
		rows.forEach(function (r) {
			var k = JSON.stringify([r.region, r['class']]);
			if (!groups[k]) order.push(k);
			(groups[k] = groups[k] || []).push(r);
		});
		return order.map(function (k) {
			var every = groups[k], used = every.filter(function (r) { return r.ha !== null && !r.partial && !r.low_coverage; });
			function one(r) {
				return {date: r.date, name: stepName(r.date, step, season), ha: r.ha, coverage: r.coverage, no_data_ha: r.no_data_ha};
			}
			var item = {region: every[0].region, 'class': every[0]['class'], label: every[0].label, first: null, lowest: null,
				highest: null, last: null, changes: null, trend: areaTrend(used, step), n_steps: used.length,
				left_out: every.filter(function (r) { return used.indexOf(r) < 0; }).map(function (r) { return r.date; })};
			if (!used.length) return item;
			var first = used[0], last = used[used.length - 1];
			var low = used.reduce(function (a, r) { return r.ha < a.ha ? r : a; }), high = used.reduce(function (a, r) {
				return r.ha > a.ha ? r : a;
			});
			item.first = one(first);
			item.lowest = one(low);
			item.highest = one(high);
			item.last = one(last);
			if (used.length > 1) {
				item.changes = {first_last: areaChange(first, last), first_lowest: areaChange(first, low),
					lowest_last: areaChange(low, last)};
			}
			return item;
		});
	}

	// classes.empty_steps and empty_text: why some STEPS of the spec S have no hectares in ROWS (stepAreaRows), those of the same
	// cause and regions together: [{regions (null: all of them), names, none (no images), fill (Landsat 7 may fill them),
	// scene (counted after the filter of clouds of the scene)}]
	function emptySteps(rows, steps, step, s) {
		var e = entryOf(s), may = {}, where = {}, dates = [], all = [], groups = {}, order = [];
		if (!e.custom && e.col === 'LANDSAT' && !landsat7(s.quality)) fillable(e, steps).forEach(function (st) { may[st[0]] = true; });
		rows.forEach(function (r) {
			if (all.indexOf(r.region) < 0) all.push(r.region);
			if (r.ha !== null) return;
			var w = r.date + (r.n_images ? '|0' : '|1');  // (those with images first, as classes.empty_text)
			if (!where[w]) {
				dates.push(w);
				where[w] = {none: !r.n_images, regions: []};
			}
			if (where[w].regions.indexOf(r.region) < 0) where[w].regions.push(r.region);
		});
		dates.sort().forEach(function (x) {
			var w = where[x], d = x.split('|')[0], regions = w.regions.length >= all.length ? null : w.regions;
			var k = JSON.stringify([regions, w.none, !!may[d]]);
			if (!groups[k]) order.push(k);
			(groups[k] = groups[k] || {regions: regions, names: [], none: w.none, fill: !!may[d]}).names.push(stepName(d, step, s.season));
		});
		var scene = !e.custom && (s.quality || {}).scene_clouds;
		return order.map(function (k) {
			groups[k].scene = scene !== undefined && scene !== null && scene !== false;
			return groups[k];
		});
	}

	// classes.rows: [{region, class, label, ..., ha, percent}] of the evaluated FEATURES of classHectares, for CLASSES
	// ([class, label, {more columns}]) and the columns of EXTRA
	function areaRows(features, classes, extra) {
		var out = [];
		features.forEach(function (f) {
			var ha = {};
			(f.properties.groups || []).forEach(function (g) { ha[Math.round(g['class'])] = g.sum; });
			var total = classes.reduce(function (a, c) { return a + (ha[c[0]] || 0); }, 0);
			classes.forEach(function (c) {
				var row = {region: String(f.properties.name)};
				Object.keys(extra || {}).forEach(function (k) { row[k] = extra[k]; });
				row['class'] = c[0];
				row.label = c[1];
				Object.keys(c[2] || {}).forEach(function (k) { row[k] = c[2][k]; });
				var covered = f.properties.coverage !== undefined;  // splitNoData: no hectares without data
				row.ha = covered && !total ? null : ha[c[0]] || 0;
				row.percent = total ? 100 * row.ha / total : null;
				if (covered) row.coverage = f.properties.coverage;
				out.push(row);
			});
		});
		return out;
	}

	// Gradients (services.region_stats with zones, services.transect): the statistics of a map in each band of another
	// variable, and its profile along a line with the elevation
	var ZONE_STATS = ['p25', 'p50', 'p75', 'mean'];

	// The grouped statistics (ZONE_STATS and the count) of the image VALUE in each zone of ZONE over each feature, to
	// evaluate
	// (ENTRY: that of VALUE, and AREA, that of the biggest region: for the grid, see gridArgs; TILES: the tileScale, 4 by
	// default, see zoneTiles)
	function zoneStats(value, zone, regions, scale, crs, entry, area, tiles) {
		var red = ee.Reducer.percentile([25, 50, 75]).combine(ee.Reducer.mean(), '', true)
			.combine(ee.Reducer.count(), '', true);
		return ee.Image(value).rename('value').addBands(zone).reduceRegions(withGrid({collection: regions,
			reducer: red.group(1, 'zone'), tileScale: tiles || 4}, gridArgs(entry, scale, crs, area)));
	}

	// services.region_stats without zones: REGION_STATS (mean, std, cv, min, p5, p50, p95, max) and the number of
	// pixels of the image VALUE over each feature of REGIONS
	// With the spec S of the map, also total_count, the pixels of each feature that its conditions keep (its coverage)
	function regionStats(value, regions, scale, crs, entry, area, s) {
		var red = ee.Reducer.count().combine(ee.Reducer.mean(), '', true).combine(ee.Reducer.stdDev(), '', true)
			.combine(ee.Reducer.min(), '', true).combine(ee.Reducer.percentile([5, 50, 95]), '', true)
			.combine(ee.Reducer.max(), '', true);
		if (s) {
			var total = (whereMask(s, regions.geometry()) || ee.Image(1)).rename('total');
			regions = regions.map(function (f) {
				return ee.Feature(f).set('total_count', total.reduceRegion(withGrid({reducer: red, tileScale: 4, maxPixels: 1e13,
					geometry: ee.Feature(f).geometry()}, gridArgs(entry, scale, crs, area))).get('total_count'));
			});
		}
		return ee.Image(value).rename('value').reduceRegions(withGrid({collection: regions, reducer: red, tileScale: 4},
			gridArgs(entry, scale, crs, area)));
	}

	// The rows of the evaluated FEATURES of regionStats: {region, mean, std, cv (100 std / mean, composite.cv_number:
	// null with a mean of 0), min, p5, p50, p95, max, n_pixels}
	function regionStatsRows(features) {
		return features.map(function (f) {
			var p = f.properties, v = function (k) { return p[k] === undefined ? null : p[k]; };
			var mean = v('mean'), sd = v('stdDev');
			var row = {region: String(p.name), mean: mean, std: sd,
				cv: mean === null || sd === null || mean === 0 ? null : 100 * sd / mean, min: v('min'), p5: v('p5'),
				p50: v('p50'), p95: v('p95'), max: v('max'), n_pixels: v('count')};  // (as region_stats: none without a count)
			if (v('total_count') && v('count') !== null) row.coverage = Math.min(v('count') / v('total_count'), 1);
			return row;
		});
	}

	// The rows of the evaluated FEATURES of zoneStats for the zones of LEGEND (breakClasses)
	function zoneRows(features, legend) {
		var out = [];
		features.forEach(function (f) {
			var by = {};
			(f.properties.groups || []).forEach(function (g) { by[Math.round(g.zone)] = g; });
			legend.forEach(function (z) {
				var g = by[z[0]] || {};
				var row = {region: String(f.properties.name), zone: z[0], zone_label: z[1], zone_from: z[2], zone_to: z[3]};
				ZONE_STATS.forEach(function (s) { row[s] = g[s] === undefined ? null : g[s]; });
				row.n_pixels = g.count || 0;
				out.push(row);
			});
		});
		return out;
	}

	// services._class_zone: the image of the zones of the categorical layer ZS (a spec; band 'zone': the code of the
	// class of each pixel), only of the classes CODES if given
	function classZone(zs, region, scale, codes) {
		var zone = image(zs, region, scale);
		if (codes && codes.length) zone = zone.remap(codes, codes);
		return zone.rename('zone');
	}

	// services.region_stats with the zones of the categorical entry ZE: the rows of the zones with pixels of the
	// evaluated FEATURES of zoneStats (zone: the code of the class; zone_label: its code and name, in LANG); without
	// ZE, those of a land cover map (landcoverZone; zone_label: the broad land cover). A zone without pixels of the
	// variable has no row (it exists in the region, but where, the pixel filters or the clouds leave it empty)
	function classZoneRows(features, ze, lang, empty) {
		var out = [];
		features.forEach(function (f) {
			(f.properties.groups || []).filter(function (g) { return empty ? !g.count : g.count > 0; }).sort(function (a, b) {
				return a.zone - b.zone;
			}).forEach(function (g) {
				var z = Math.round(g.zone);
				var row = {region: String(f.properties.name), zone: z,
					zone_label: ze ? categoryLabel(ze, z, lang) : landcoverName(landcoverClasses()[z - 1].key, lang),
					zone_from: null, zone_to: null};
				ZONE_STATS.forEach(function (s) { row[s] = g[s] === undefined ? null : g[s]; });
				row.n_pixels = g.count || 0;
				out.push(row);
			});
		});
		return out;
	}

	// The names of the zones of classZoneRows without pixels (empty_zones of services.region_stats): 'Trees', or with
	// several features 'A: Trees'
	function emptyZones(features, ze, lang) {
		return classZoneRows(features, ze, lang, true).map(function (r) {
			return (features.length > 1 ? r.region + ': ' : '') + r.zone_label;
		});
	}

	// services.area_by_class of the categorical entry E: the legend ([class, label, {group, group_label}]: the
	// ecoregions with their biome) of the classes with area in some evaluated feature of classHectares, in LANG
	function classAreaLegend(e, features, lang) {
		var present = [];
		features.forEach(function (f) {
			(f.properties.groups || []).forEach(function (g) {
				if (g.sum) present.push(Math.round(g['class']));
			});
		});
		var group = categoryGroupEntry(e);
		return uniqueSorted(present).map(function (c) {
			var more = {};
			if (group) {
				more.group = categoryGroupOf(e, c);
				more.group_label = categoryLabel(group, more.group, lang);
			}
			return [c, categoryLabel(e, c, lang), more];
		});
	}

	// classes.by_group: the hectares of the classes of LEGEND (classAreaLegend) in each evaluated feature of
	// classHectares summed by group (the biome of each ecoregion; GROUP, its entry): [{region, group, label, ha,
	// percent}], only those with area
	function classGroupRows(features, legend, group, lang) {
		var out = [];
		features.forEach(function (f) {
			var ha = {};
			(f.properties.groups || []).forEach(function (g) { ha[Math.round(g['class'])] = g.sum; });
			var total = legend.reduce(function (a, c) { return a + (ha[c[0]] || 0); }, 0);
			var acc = {};
			legend.forEach(function (c) {
				if (ha[c[0]]) acc[c[2].group] = (acc[c[2].group] || 0) + ha[c[0]];
			});
			uniqueSorted(Object.keys(acc)).forEach(function (g) {
				out.push({region: String(f.properties.name), group: g, label: categoryLabel(group, g, lang), ha: acc[g],
					percent: total ? 100 * acc[g] / total : null});
			});
		});
		return out;
	}

	// services.transect: the distances where the line of LENGTH metres is cut every STEP metres, none within a
	// millionth of a step of its end (with STEP = LENGTH / N, N × STEP may fall a hair short of LENGTH)
	function transectCuts(length, step) {
		var out = [];
		for (var i = 1; i * step < length - step * 1e-6; i++) out.push(i * step);
		return out;
	}

	// The mean of VALUE and of the elevation DEM over each segment of LINE cut at CUTS (each within half a pixel of
	// SCALE), with the centre of each segment, to evaluate: the segments that Earth Engine gives (one fewer if it
	// measures the line a hair shorter: transectRows leaves the last row empty)
	function transectStats(value, dem, line, cuts, scale, crs) {
		var segments = ee.List(ee.Geometry(line).cutLines(cuts, 1).geometries());
		var fc = ee.FeatureCollection(ee.List.sequence(0, segments.size().subtract(1)).map(function (i) {
			var g = ee.Geometry(segments.get(i));
			return ee.Feature(g.buffer(scale / 2, 1), {i: i, centre: g.centroid(1).coordinates()});
		}));
		return ee.Image.cat([ee.Image(value).rename('value'), ee.Image(dem).rename('elevation')]).reduceRegions({
			collection: fc, reducer: ee.Reducer.mean(), scale: scale, crs: crs, tileScale: 4});
	}

	// The rows {distance_m, lon, lat, value, elevation} of the evaluated FEATURES of transectStats
	function transectRows(features, cuts, length) {
		var by = {};
		features.forEach(function (f) { by[Math.round(f.properties.i)] = f.properties; });
		var out = [];
		for (var i = 0; i <= cuts.length; i++) {
			var p = by[i] || {}, a = i ? cuts[i - 1] : 0, b = i < cuts.length ? cuts[i] : length;
			var c = p.centre || [null, null];
			out.push({distance_m: (a + b) / 2, lon: c[0], lat: c[1], value: p.value === undefined ? null : p.value,
				elevation: p.elevation === undefined ? null : p.elevation});
		}
		return out;
	}

	// charts.flat_at_sea_level: whether no segment of ROWS has an elevation other than 0 (a line over the sea)
	function flatAtSeaLevel(rows) {
		return rows.length > 0 && !rows.some(function (r) { return Boolean(r.elevation); });
	}

	// The changes of a land cover map between two years (classes.pairs, transition_rows, broad_transitions)
	var PAIR = 1000;

	function pairs(first, other) {
		return ee.Image(first).multiply(PAIR).add(ee.Image(other)).toInt().rename('class');
	}

	// landcover.METHOD_CHANGES: the maps whose difference mixes changes on the ground with changes of their method
	var METHOD_CHANGES = ['CORINE'], STEP_BITS = 1000000, METHOD_WARNED = 3;

	// classes.maps_between: the years of M from YEAR to OTHER for the maps of METHOD_CHANGES, or [] for another map
	function mapsBetween(m, year, other) {
		if (METHOD_CHANGES.indexOf(m.key) < 0) return [];
		return landcoverYears(m).filter(function (y) { return y >= Math.min(year, other) && y <= Math.max(year, other); });
	}

	// classes.with_steps: IMG (pairs) with the pairs of consecutive images of MAPS whose class differs on each pixel
	function withSteps(img, maps) {
		var bits = ee.Image(0);
		for (var i = 0; i + 1 < maps.length; i++) {
			bits = bits.add(ee.Image(maps[i]).neq(ee.Image(maps[i + 1])).unmask(0, false).multiply(Math.pow(2, i)));
		}
		return ee.Image(img).add(bits.multiply(STEP_BITS)).toInt().rename('class');
	}

	// classes.split_steps: takes those pairs of maps out of the groups of the evaluated FEATURES, and gives the hectares that
	// differ between each two consecutive maps of YEARS: [{region, year, other_year, ha, percent}]
	function splitSteps(features, years) {
		var out = [], seen = {};
		features.forEach(function (f) {
			var name = String(f.properties.name), by = {}, steps = years.slice(1).map(function () { return 0; }), total = 0;
			seen[name] = (seen[name] || 0) + 1;
			(f.properties.groups || []).forEach(function (g) {
				var code = Math.round(g['class']), pair = code % STEP_BITS, bits = Math.floor(code / STEP_BITS);
				by[pair] = (by[pair] || 0) + g.sum;
				total += g.sum;
				steps.forEach(function (_, i) { if (Math.floor(bits / Math.pow(2, i)) % 2) steps[i] += g.sum; });
			});
			f.properties.groups = Object.keys(by).map(function (k) { return {'class': Number(k), sum: by[k]}; });
			steps.forEach(function (ha, i) {
				out.push({region: seen[name] > 1 ? name + ' (' + seen[name] + ')' : name, year: years[i], other_year: years[i + 1],
					ha: ha, percent: total ? 100 * ha / total : null});
			});
		});
		return out;
	}

	// classes.method_warning (and, in Spanish, warnings_es): the changes ROWS (transitionRows) of M mix changes on the ground with
	// changes of method, with the pair of consecutive maps of BYPAIR (splitSteps) with most change; null if nothing changed
	function methodWarning(m, year, other, byPair, rows, lang) {
		var es = lang === 'es', changed = {}, regions = [];
		rows.forEach(function (r) {
			if (!(r.region in changed)) { changed[r.region] = 0; regions.push(r.region); }
			if (r.from_class !== r.to_class) changed[r.region] += r.ha;
		});
		function figure(text) { return es ? text.replace('.', ',') : text; }
		function ha(v) {
			if (v && v < 0.01) return figure('<0.01');
			return v >= 10 || !v ? v.toFixed(0).replace(/\B(?=(\d{3})+$)/g, es ? '\u00a0' : ',') : figure(String(Number(v.toPrecision(2))));
		}
		function share(v) { return (es ? 'el ' : '') + (v >= 10 ? v.toFixed(0) : v < 0.01 ? figure('<0.01') : figure(String(Number(v.toPrecision(2))))) + ' %' +
			(es ? ' de la superficie' : ' of the area'); }
		var tops = regions.map(function (g) {
			var mine = byPair.filter(function (r) { return r.region === g; }), top = null;
			mine.forEach(function (r) { if (r.ha > 0 && (!top || r.ha > top.ha)) top = r; });
			return {region: g, top: top, rest: mine.filter(function (r) { return r !== top; })};
		}).filter(function (x) { return x.top; });
		if (METHOD_CHANGES.indexOf(m.key) < 0 || !tops.length) return null;
		tops = tops.map(function (x, i) { return [x, i]; }).sort(function (a, b) { return b[0].top.ha - a[0].top.ha || a[1] - b[1]; })
			.map(function (x) { return x[0]; });
		var said = tops.slice(0, METHOD_WARNED).map(function (x) {
			var rest = x.rest.map(function (r) { return r.year + '-' + r.other_year + ', ' + ha(r.ha) + ' ha'; }).join('; ');
			var pair = x.top.year + '-' + x.top.other_year, most = ha(x.top.ha) + ' ha, ' + share(x.top.percent);
			return x.region + ': ' + ha(changed[x.region]) + (es ? ' ha son distintas entre ' + year + ' y ' + other :
				' ha differ between ' + year + ' and ' + other) + (!rest ? ', ' + share(x.top.percent) :
				es ? '; los mapas seguidos que más difieren son los de ' + pair + ', con ' + most + ' (los demás: ' + rest + ')' :
				'; the consecutive maps that differ most are ' + pair + ', with ' + most + ' (the others: ' + rest + ')');
		}).join('. ');
		var more = tops.length - METHOD_WARNED, spain = Math.min(year, other) <= 2000 && Math.max(year, other) >= 2006;
		return es ? 'La diferencia entre dos mapas de ' + m.name + ' mezcla cambios del terreno con cambios de método y correcciones de ' +
			'los mapas. ' + said + '.' + (more > 0 ? ' ' + more + (more > 1 ? ' regiones' : ' región') + ' más en la tabla de los pares de ' +
			'mapas (by_pair).' : '') + (spain ? ' En España, el mapa de 2006 se rehízo con otro método (a partir del SIOSE, un mapa más ' +
			'detallado) y el de 2000 no; los de Earth Engine parecen llevar el rehecho, así que buena parte del cambio entre los dos puede ser del método.' : '') +
			' No la leas como una tasa de cambio: Copernicus recomienda para eso sus capas CLC-Change, que MonitorEO no tiene. ' +
			'Compruébala con una serie de satélite (p. ej. el NDVI) u ortofotos.' :
			'The difference between two maps of ' + m.name + ' mixes changes on the ground with changes of method and corrections of the ' +
			'maps. ' + said + '.' + (more > 0 ? ' ' + more + ' more region' + (more > 1 ? 's' : '') + ' in the table of the pairs of maps ' +
			'(by_pair).' : '') + (spain ? ' In Spain, the map of 2006 was remade with another method (from SIOSE, a more detailed map) and ' +
			'that of 2000 was not; those of Earth Engine seem to have the remade one, so much of the change between them may be of the method.' : '') +
			' Do not read it as a rate of change: Copernicus advises its CLC-Change layers for that, which MonitorEO does not have. ' +
			'Check it with a satellite series (e.g. the NDVI) or orthophotos.';
	}

	function transitionRows(features, m, year, otherYear) {
		var out = [], seen = {};
		features.forEach(function (f) {
			var name = String(f.properties.name);  // classes.numbered: those of the same name, 'Sierra Nevada (2)'
			seen[name] = (seen[name] || 0) + 1;
			var region = seen[name] > 1 ? name + ' (' + seen[name] + ')' : name;
			var by = (f.properties.groups || []).map(function (g) { return [Math.round(g['class']), g.sum]; });
			var total = by.reduce(function (a, g) { return a + g[1]; }, 0);
			by.sort(function (a, b) { return b[1] - a[1]; });
			by.forEach(function (g) {
				var a = Math.floor(g[0] / PAIR), b = g[0] % PAIR;
				out.push({region: region, map: m.name, year: year, other_year: otherYear,
					from_class: a, from_label: a + ' ' + (m.names[String(a)] || ''), from_landcover: m.classes[String(a)] || null,
					to_class: b, to_label: b + ' ' + (m.names[String(b)] || ''), to_landcover: m.classes[String(b)] || null,
					ha: g[1], percent: total ? 100 * g[1] / total : null});
			});
		});
		return out;
	}

	function broadTransitions(rows, lang) {
		var acc = {}, keys = [];
		var order = landcoverClasses().map(function (c) { return c.key; });
		rows.forEach(function (r) {
			var k = [r.region, r.from_landcover, r.to_landcover].join('|');
			if (!acc[k]) {
				keys.push(k);
				acc[k] = {region: r.region, from_landcover: r.from_landcover, to_landcover: r.to_landcover,
					from_label: landcoverName(r.from_landcover, lang), to_label: landcoverName(r.to_landcover, lang),
					ha: 0, percent: 0};
			}
			acc[k].ha += r.ha;
			acc[k].percent += r.percent || 0;
		});
		var pos = function (k) { var i = order.indexOf(k); return i < 0 ? order.length : i; };
		return keys.map(function (k) { return acc[k]; }).sort(function (a, b) {
			return a.region < b.region ? -1 : a.region > b.region ? 1 :
				pos(a.from_landcover) - pos(b.from_landcover) || pos(a.to_landcover) - pos(b.to_landcover);
		});
	}

	// The chart of the changes of the broad land covers of REGION (rows of broadTransitions): a stacked bar per broad land
	// cover of the first year, its hectares split by the one it has in the other year: {table: the data table of a
	// BarChart (its first column FIRST, the land cover of the first year; then a column per land cover of the other
	// year), colours: that of each of those columns (LANDCOVER_COLOURS)}, the land covers in the order of the menus;
	// null without hectares.
	function transitionChart(broad, region, first) {
		var mine = broad.filter(function (r) { return r.region === region && r.ha > 0; });
		if (!mine.length) return null;
		var order = landcoverClasses().map(function (c) { return c.key; });
		var pos = function (k) { var i = order.indexOf(k); return i < 0 ? order.length : i; };
		var keys = function (side) {
			var out = [];
			mine.forEach(function (r) { if (out.indexOf(r[side]) < 0) out.push(r[side]); });
			return out.sort(function (a, b) { return pos(a) - pos(b); });
		};
		var froms = keys('from_landcover'), tos = keys('to_landcover');
		var label = function (k, side) {
			return mine.filter(function (r) { return r[side] === k; })[0][side === 'from_landcover' ? 'from_label' : 'to_label'];
		};
		var table = [[first].concat(tos.map(function (k) { return label(k, 'to_landcover'); }))];
		froms.forEach(function (f) {
			table.push([label(f, 'from_landcover')].concat(tos.map(function (k) {
				return mine.filter(function (r) { return r.from_landcover === f && r.to_landcover === k; })
					.reduce(function (s, r) { return s + r.ha; }, 0);
			})));
		});
		return {table: table, colours: tos.map(function (k) { return '#' + (LANDCOVER_COLOURS[k] || '9e9e9e'); })};
	}

	// The colour (hex, without #) at T (0 to 1) of the ramp PALETTE, as Earth Engine interpolates it (animation.ramp of 101
	// colours, as classes.break_colours): see breakColours
	function rampColour(palette, t) {
		var cols = palette.map(function (c) {
			c = String(c).replace(/^#/, '');
			return [0, 2, 4].map(function (i) { return parseInt(c.substr(i, 2), 16); });
		});
		if (!cols.length) cols = [[0, 0, 0]];
		var i = pyRound(Math.max(0, Math.min(1, t)) * 100, 0);
		var rgb = cols[0];
		if (cols.length > 1) {
			var x = i / 100 * (cols.length - 1), j = Math.min(Math.floor(x), cols.length - 2), f = x - j;
			rgb = [0, 1, 2].map(function (k) { return pyRound(cols[j][k] + (cols[j + 1][k] - cols[j][k]) * f, 0); });
		}
		return rgb.map(function (v) { return ('0' + v.toString(16)).slice(-2); }).join('');
	}

	function landcoverName(key, lang) {
		var c = landcoverClasses().filter(function (x) { return x.key === key; })[0];
		return c ? (c[lang] || c.en) : key;
	}

	// The search of the Earth Engine data catalog (services.find_datasets, monitoreo.eecatalog), in its slim copy of
	// catalog.js (build.py: eecatalogIndex): the words of TEXT, at least half of them, in the title or ID (3 points
	// each) or the keywords (1), those with most words first; the collections of images with data in the years FIRST
	// to LAST (the images, fixed layers without dates, whatever their dates); at most LIMIT
	function catalogLow(text) {
		return unaccented(String(text || '')).replace(/[\u0300-\u036f]/g, '').toLowerCase()
			.replace(/[^a-z0-9.\-_/]+/g, ' ').trim();
	}

	function searchCatalog(text, first, last, limit) {
		var words = catalogLow(text).split(' ').filter(Boolean);
		var found = [];
		((CATALOG.eecatalog || {}).datasets || []).forEach(function (d, i) {
			if (d[2] && first && d[4] !== null && d[4] !== undefined && d[4] < first) return;
			if (d[2] && last && d[3] !== null && d[3] !== undefined && d[3] > last) return;
			var head = catalogLow(d[1] + ' ' + d[0]), tail = catalogLow(d[5]), n = 0, score = 0;
			words.forEach(function (w) {
				if (head.indexOf(w) >= 0) { n++; score += 3; } else if (tail.indexOf(w) >= 0) { n++; score += 1; }
			});
			if (words.length && n * 2 < words.length) return;
			found.push([n, score, i, d]);
		});
		found.sort(function (a, b) { return b[0] - a[0] || b[1] - a[1] || a[2] - b[2]; });
		return found.slice(0, limit || 20).map(function (f) {
			var d = f[3];
			return {id: d[0], title: d[1], type: d[2] ? 'image_collection' : 'image', first: d[3], last: d[4]};
		});
	}

	// animation.range_image: the map of S over REGIONS whose percentiles colour every frame (Same colours) when Earth
	// Engine cannot compute those of each frame (frameUnion), that of the whole
	// period or, for a METRIC of TOTALS (sum, count), which grows with the images, the median of the frames of STEPS
	// (that of the whole period would be that of all the steps, as many times bigger as they are)
	function animationRange(s, regions, steps, metric) {
		var geom = regions.geometry();
		knownFill(s, geom, steps);
		if (TOTALS.indexOf(String(metric).trim().toLowerCase()) < 0) return image(s, geom).clipToCollection(regions);
		s = withMetric(s, metric);
		var col = collection(s, geom);
		return ee.ImageCollection.fromImages(steps.map(function (b) {
			return stepImage(s, col, b[0], b[1]);
		})).median().rename('value').clipToCollection(regions);
	}

	// ee.List of the days with images ('YYYY-MM-dd') of the period of S, to evaluate: then dailyBins
	// (METRIC: that of the steps, if it is not that of S)
	function dailyDays(s, region, metric) {
		checkSpecStep(s, 'daily', metric);  // the snow melt-out day: one per year (timeseries.table)
		var wins = windows(s.period, s.season);
		var col = collection(s, region).filter(dateFilter(wins));
		return col.aggregate_array('system:time_start').map(function (t) {
			return ee.Date(t).format('YYYY-MM-dd');
		}).distinct().sort();
	}

	function dailyBins(days) {
		return days.map(function (d) { return [d, iso(addDays(date(d), 1))]; });
	}

	// What autoScale and the CRS need, to evaluate once: {area: of the biggest region (m²), centroid: [lon, lat] and
	// bounds: the coordinates of their bounding box (for regionCrs), total: area of all the regions and boundsArea: of
	// their bounding box (m²)}
	// the longitude of the corner I of the bounds of GEOM (0: west, 2: east), on the server
	function boundsLon(geom, i) {
		return ee.Number(ee.List(ee.List(ee.List(geom.bounds(1000).coordinates()).get(0)).get(i)).get(0));
	}

	function regionInfo(regions) {
		var geom = regions.geometry();
		return ee.Dictionary({
			area: regions.map(function (f) { return ee.Feature(null, {a: f.geometry().area(1)}); }).aggregate_max('a'),
			centroid: geom.centroid(1000).coordinates(),
			bounds: geom.bounds(1000).coordinates(),
			// areas.auto_crs: across the antimeridian (bounds of 360 degrees), its bounds in PACIFIC_CRS too, for its span
			pacific: ee.Algorithms.If(boundsLon(geom, 2).subtract(boundsLon(geom, 0)).gt(359),
				geom.bounds(1000, PACIFIC_CRS).coordinates(), null),
			total: geom.area(1000),
			boundsArea: geom.bounds(1000).area(1000)
		});
	}

	// areas.is_large: whether a region of AREA m² is a large area (more than LARGE_AREA_KM2)
	function isLarge(area) {
		return Boolean(area) && area > LARGE_AREA_KM2 * 1e6;
	}

	// areas.default_scale: the pixel (m) of the statistics of a region whose biggest feature has AREA m², with data of
	// NATIVE m: that of the data, or bigger so that it has about TARGET pixels (rounded up to NICE_SCALES); in a large
	// area (isLarge), 1 to 10 km (LARGE_PIXEL), never finer than the data
	function defaultScale(native, area, target) {
		native = Number(native);
		var need = area ? Math.sqrt(area / target) : 0, scale = native;
		if (need > native) {
			scale = NICE_SCALES.filter(function (n) { return n >= need; })[0] || NICE_SCALES[NICE_SCALES.length - 1];
		}
		if (isLarge(area)) scale = Math.max(native, Math.min(Math.max(scale, LARGE_PIXEL[0]), LARGE_PIXEL[1]));
		return scale;
	}

	// timeseries.auto_scale, from the AREA of the biggest region (m²)
	function autoScale(entry, area) {
		return defaultScale(entry.m, area, TARGET_PIXELS);
	}

	var MIN_COVERAGE_DEFAULT = 0.5;  // the minimum coverage of the check box of the app (min_coverage)

	// timeseries.check_min_coverage: MIN_COVERAGE as a number in (0, 1], or null (not asked); an Error otherwise
	function checkMinCoverage(minCoverage) {
		var v = minCoverage;
		if (v === null || v === undefined || v === false ||
			(typeof v === 'string' && ['', 'none', 'null', 'false', 'off'].indexOf(v.trim().toLowerCase()) >= 0)) return null;
		var shown = typeof v === 'string' ? "'" + v + "'" : v === true ? 'True' : JSON.stringify(v);  // as Python's repr
		var x = typeof v === 'boolean' ? Number(v) : typeof v === 'object' ? NaN : Number(v);
		if (isNaN(x)) {
			throw new Error('min_coverage: give the smallest fraction of valid pixels of a step, e.g. 0.5, not ' + shown);
		}
		if (typeof v === 'boolean' || !(x >= 0 && x <= 1)) {
			throw new Error('min_coverage: a fraction of the pixels of the region, from 0 to 1 (e.g. 0.5 for half), not ' +
				shown);
		}
		return x || null;
	}

	// timeseries.MODIS_CRS, MODIS_PIXEL, MODIS_ORIGIN and native_grid: at the resolution of the data, the statistics of a
	// variable of MODIS of the catalog on the sinusoidal grid of its products, each pixel once (not on pixels of 1000 m
	// of the UTM zone, 2-3 per MODIS pixel); null for other data or a coarser SCALE. ENTRY: the entry of the catalog
	var MODIS_CRS = 'SR-ORG:6974';
	var MODIS_PIXEL = {250: 231.656358263958, 500: 463.312716527917, 1000: 926.625433055833};
	var MODIS_ORIGIN = [-20015109.354, 10007554.677];
	function nativeGrid(entry, scale) {
		if (!entry || entry.custom || entry.sensor !== 'Modis' || String(entry.col || '').indexOf('MODIS/') !== 0) return null;
		var m = Number(entry.m), pixel = null;  // the nominal size (250, 500, 1000) or the real one (463) of the catalog
		Object.keys(MODIS_PIXEL).forEach(function (k) {
			if (Math.abs(m - Number(k)) < 1e-6 || Math.abs(m - MODIS_PIXEL[k]) < 1) pixel = MODIS_PIXEL[k];
		});
		if (!pixel || scale === null || scale === undefined || Math.abs(Number(scale) - m) > 1e-6) return null;
		return {crs: MODIS_CRS, crsTransform: [pixel, 0, MODIS_ORIGIN[0], 0, -pixel, MODIS_ORIGIN[1]]};
	}
	// timeseries.COARSE_PIXEL, FINE_DIVISIONS, is_coarse, fine_pixel and data_pixels: coarse data (the climate, of 1 km or
	// more) at their resolution are reduced on finer pixels, not interpolated, so that each pixel of the data weighs as its
	// area in the region (on UTM pixels of their size, the mean of a small region depended on where that grid fell).
	// AREA: that of the biggest region, in m² (none: a point or a small region)
	var COARSE_PIXEL = 900, FINE_DIVISIONS = 16;
	function isCoarse(entry, scale) {
		return Boolean(entry) && Number(scale) >= COARSE_PIXEL && !isCategorical(entry) && !entry.categorical &&
			!nativeGrid(entry, scale) && Math.abs(Number(scale) - Number(entry.m)) < 1e-6;
	}
	function finePixel(scale, area) {
		return Math.min(scale, Math.max(scale / FINE_DIVISIONS, Math.sqrt((area || 0) / TARGET_PIXELS)));
	}
	// the pixel (m) of a reduction at SCALE in the CRS of the region: finePixel for coarse data, else SCALE
	function reductionPixel(entry, scale, area) {
		return isCoarse(entry, scale) ? finePixel(scale, area) : scale;
	}
	function dataPixels(count, scale, pixel) {
		return count ? Math.max(1, Math.floor(count * Math.pow(pixel / scale, 2) + 0.5)) : count;
	}
	// the arguments of the grid of a reduction: the native grid of ENTRY at SCALE, or SCALE metres in CRS (coarse data: the
	// finer pixels of finePixel for regions of AREA m²)
	function gridArgs(entry, scale, crs, area) {
		return nativeGrid(entry, scale) || {scale: reductionPixel(entry, scale, area), crs: crs};
	}
	// The evaluated ROWS of regionStatsRows, zoneRows or classZoneRows with n_pixels in pixels of the data (dataPixels)
	function withDataPixels(rows, entry, scale, area) {
		if (isCoarse(entry, scale)) {
			rows.forEach(function (r) { r.n_pixels = dataPixels(r.n_pixels, scale, finePixel(scale, area)); });
		}
		return rows;
	}
	// timeseries.FEW_PIXELS, FEW_NAMED and few_pixels: the text of the warning of the regions of ROWS (region, n_pixels
	// and maybe date or zone_label) with data on fewer than FEW_PIXELS pixels of the coarse data of ENTRY (those of a finer
	// SCALE of n_pixels counted as pixels of the data), or null
	var FEW_PIXELS = 10, FEW_NAMED = 5;
	function fewPixels(rows, entry, scale) {
		var native = entry ? Number(entry.m) : 0;
		if (!isCoarse(entry, native)) return null;
		var steps = {};  // the features of the same name: that of fewer pixels
		rows.forEach(function (r) {
			if (!r.n_pixels) return;
			var name = r.region + (r.zone_label ? ', ' + r.zone_label : ''), date = String(r.date);
			var by = steps[name] = steps[name] || {};
			by[date] = by[date] === undefined ? r.n_pixels : Math.min(r.n_pixels, by[date]);
		});
		var few = Object.keys(steps).map(function (name) {
			var most = Object.keys(steps[name]).reduce(function (a, d) { return Math.max(a, steps[name][d]); }, 0);
			return [name, dataPixels(most, native, Math.min(scale, native))];
		}).filter(function (x) { return x[1] < FEW_PIXELS; }).sort(function (a, b) {
			return a[1] - b[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0);
		});
		if (!few.length) return null;
		return 'Fewer than ' + FEW_PIXELS + ' pixels of ' + (entry.custom ? 'the data' : entry.sensor) + ' (of about ' +
			pyG(Math.max(scale, native) / 1000, 3) + ' km) in: ' + few.slice(0, FEW_NAMED).map(function (x) {
				return x[0] + ' (about ' + x[1] + ')';
			}).join('; ') + (few.length > FEW_NAMED ? '; and ' + (few.length - FEW_NAMED) + ' more' : '') + '. The values ' +
			'are those of a few big pixels, which smooth the differences within them (e.g. ' +
			(ofWater(entry) ? 'between the shore and the open water' : 'the relief of a mountain area') + '): compare them with field measurements before using their absolute values';
	}
	// timeseries.LOW_COVERAGE and hollow: whether ROW of a series has its value on less than half of the pixels of its
	// region, or is of a step that a warning names because it sees less of it than the others (low_coverage: seenInPart),
	// whose point the charts draw hollow
	var LOW_COVERAGE = 0.5;
	function hollow(row) {
		return row.value !== null && row.value !== undefined && (Boolean(row.low_coverage) ||
			(row.coverage !== null && row.coverage !== undefined && row.coverage < LOW_COVERAGE));
	}
	// timeseries.partial: whether the point of ROW is drawn as a hollow diamond, because its total is incomplete (markPartial)
	function partial(row) { return row.value !== null && row.value !== undefined && Boolean(row.partial); }

	// timeseries.is_aerosols and sensors.is_optical_depth: the ARSL, or the bands of its collection by its ID that are
	// an optical depth (not e.g. its water vapour)
	function isAerosols(e) {
		if (!e || e.col !== AEROSOLS_COL) return false;
		if (!e.custom) return true;
		var bands = (e.band instanceof Array ? e.band : String(e.band || '').split(',')).map(function (b) { return b.trim(); });
		return bands.every(function (b) { return b.indexOf('Optical_Depth') === 0; });
	}
	// timeseries.dust_warning: the text of the warning of the steps of ROWS (date, value, n_pixels, n_images and maybe
	// coverage) of the aerosols of MODIS of ENTRY that have images but no data, or data on few pixels, or null
	function dustWarning(rows, entry) {
		if (!isAerosols(entry)) return null;
		var all = {}, few = {}, best = {};
		var seen = rows.filter(function (r) { return r.n_images; });
		seen.forEach(function (r) {  // of the best step of each region: the sea never has data
			all[String(r.date).slice(0, 10)] = true;
			best[r.region] = Math.max(best[r.region] || 0, r.coverage || 0);
		});
		var n = Object.keys(all).length;
		seen.forEach(function (r) {
			var none = r.value === null || r.value === undefined || !r.n_pixels;
			if (none || (r.coverage !== null && r.coverage !== undefined &&
				r.coverage < LOW_COVERAGE * (n < 2 ? 1 : best[r.region]))) few[String(r.date).slice(0, 10)] = true;
		});
		var dates = Object.keys(few).sort();
		if (!dates.length) return null;
		return dates.length + ' of the ' + n + ' steps with images have no data, or data on few pixels of the ' +
			'region (' + dates.slice(0, FEW_NAMED).join(', ') +
			(dates.length > FEW_NAMED ? ', ...' : '') + '). The cloud mask of the aerosols of MODIS can take dense dust or ' +
			'smoke for cloud, so an episode may be missing there, and the means and the maxima may be too low. Compare ' +
			'those dates with the dust of the reanalysis MERRA-2 (' + DUST_REANALYSIS + ', on pixels of about 55 km)';
	}
	var DUST_REANALYSIS = 'NASA/GSFC/MERRA/aer/2, band DUEXTTAU';  // timeseries.DUST_REANALYSIS
	// ARGS with the keys of GRID (gridArgs) added
	function withGrid(args, grid) {
		Object.keys(grid).forEach(function (k) { args[k] = grid[k]; });
		return args;
	}

	// timeseries._named_rows, _few_pixels_warning and _dust_warning: fewPixels and dustWarning of EACH of the ZONES, as in tell
	function namedRows(each, zones) {
		return !zones ? each[0].rows : each.reduce(function (a, x) {
			return a.concat(x.rows.filter(function (r) { return zones[r.region]; }).map(function (r) { return copied(r, {region: zones[r.region]}); }));
		}, []);
	}
	function fewPixelsOf(each, zones) {
		var text = fewPixels(namedRows(each, zones), entryOf(each[0].s), each[0].scale);
		if (text) noteWarning(text);
	}
	function dustOf(each, zones) {
		var text = dustWarning(namedRows(each, zones), entryOf(each[0].s));
		if (text) noteWarning(text);
	}

	// timeseries.table: ee.FeatureCollection with a row (region, date, value, n_pixels, n_images) per step of STEPS
	// and region of REGIONS, computed on pixels of SCALE metres in CRS; with MIN_COVERAGE, also coverage, and no value
	// below it; with COVERAGE, coverage without a minimum (image_count). The rows of a sum whose pixel filters take images
	// out (filteredSum) also have observed: the fraction of the images of each pixel that it adds (see markPartial)
	// COMMON (commonReference): each pixel minus its own mean of the reference, plus the mean of those of the region
	function seriesTable(s, regions, metric, stat, scale, steps, crs, tileScale, minCoverage, coverage, area, common) {
		minCoverage = checkMinCoverage(minCoverage);
		var covered = Boolean(coverage) || minCoverage !== null;
		var grid = gridArgs(entryOf(s), scale, crs, area);  // MODIS at its resolution: on its own grid; coarse data: finer
		s = withMetric(s, metric);
		var col = collection(s, regions.geometry(), scale);
		checkMetric(metric);
		// the statistic count is the number of pixels: once (Earth Engine refuses two outputs count)
		var onlyCount = String(stat).trim().toLowerCase() === 'count';
		var sred = onlyCount ? ee.Reducer.count() : reducer(stat).combine(ee.Reducer.count(), '', true);
		var out = ee.String(reducer(stat).getOutputs().get(0));
		var bands = steps.map(function (st, i) { return 's' + i; });
		var own = {}, used = [];
		if (common) {
			var reference = {spec: withMetric(common.spec, metric), reference: common.reference};
			steps.forEach(function (st) {
				var p = common.partOf[st[0]];
				if (used.indexOf(p) < 0) {
					used.push(p);
					own[p] = ownMean(reference, p, regions.geometry(), scale);
				}
			});
		}
		var img = ee.Image.cat(steps.map(function (st, i) {
			var step = stepImage(s, col, st[0], st[1]);
			return (common ? step.subtract(own[common.partOf[st[0]]]) : step).rename(bands[i]);
		}));
		if (common) {  // their mean over the region, a property of each feature, on all the pixels that have one
			regions = ee.Image.cat(used.map(function (p, k) { return own[p].rename('own' + k); }).concat([
				ee.Image(1).rename('own')])).reduceRegions(withGrid({collection: regions, reducer: ee.Reducer.mean(),
				tileScale: tileScale || 4}, grid));
		}
		var several = sumDays(s);  // images of several days: those with some of them in the step
		var every = unfiltered(s, regions.geometry(), scale);
		if (every) {  // the fraction of the images of its pixels that the sum of each step adds (observed), apart
			// (with a band more: the output of a single one would be called mean)
			regions = ee.Image.cat(steps.map(function (st, i) {
				return share(col, every, st[0], st[1], several).rename('observed' + i);
			}).concat([ee.Image(1).rename('observed')])).reduceRegions(withGrid({collection: regions,
				reducer: ee.Reducer.mean(), tileScale: tileScale || 4}, grid));
		}
		if (covered) {  // the pixels of each region (those that where and the land cover mask keep), apart:
			// a band more would change the names of the outputs of the steps (those of count are the names of the bands)
			var total = (whereMask(s, regions.geometry(), scale) || ee.Image(1)).rename('total');
			regions = regions.map(function (f) {
				f = ee.Feature(f);
				// with the reducer of the steps, which counts the pixels as they do (with mean or median, also those that
				// the region only touches): with count alone, the region would have fewer pixels than its steps
				var n = total.reduceRegion(withGrid({reducer: sred, geometry: f.geometry(), maxPixels: 1e13,
					tileScale: tileScale || 4}, grid)).get(onlyCount ? 'total' : 'total_count');
				return f.set('total_count', ee.Algorithms.If(n, n, 0));
			});
		}
		var stats = img.reduceRegions(withGrid({collection: regions, reducer: sred, tileScale: tileScale || 4},
			grid));
		var prefix = bands.map(function (b) { return bands.length > 1 ? b + '_' : ''; });
		// the output count of each step: with the reducer count alone over several bands, the name of its band (s0, s1...)
		var counted = bands.map(function (b, i) { return onlyCount && bands.length > 1 ? b : prefix[i] + 'count'; });
		var fine = isCoarse(entryOf(s), scale);
		function pixelsOf(n) {  // dataPixels, in Earth Engine
			if (!fine) return n;
			var whole = ee.Number(n).multiply(Math.pow(grid.scale / scale, 2)).add(0.5).floor().max(1);
			return ee.Algorithms.If(n, ee.Algorithms.If(ee.Number(n).gt(0), whole, 0), n);
		}
		return stats.map(function (f) {
			f = ee.Feature(f);
			var sizes = stepSizes(s, f.geometry(), steps);  // the images of this region, not those of all of them
			return ee.FeatureCollection(steps.map(function (st, i) {
				var n = pixelsOf(f.get(counted[i])), v = onlyCount ? n : statValue(f, stat, out, prefix[i]);
				if (common) {  // back to the unit and the level of the variable
					var level = f.get('own' + used.indexOf(common.partOf[st[0]]));
					v = ee.Algorithms.If(ee.Algorithms.IsEqual(v, null), null, ee.Algorithms.If(
						ee.Algorithms.IsEqual(level, null), null, ee.Number(v).add(level)));
				}
				if (fine && String(stat).trim().toLowerCase() === 'sum') {  // over the pixels of the data, not the finer ones
					v = ee.Algorithms.If(v, ee.Number(v).multiply(Math.pow(grid.scale / scale, 2)), v);
				}
				var props = {region: f.get('name'), date: st[0],
					value: v,
					n_pixels: n, n_images: sizes.get(i)};
				if (every) props.observed = f.get('observed' + i);
				if (covered) {  // the fraction of the pixels of the region with a value (none without its count)
					var all = ee.Number(f.get('total_count')), valid = f.get(counted[i]);
					var cover = ee.Algorithms.If(valid, ee.Algorithms.If(all.gt(0), ee.Number(valid).divide(all), 0), null);
					props.coverage = cover;
					if (minCoverage !== null) {
						props.value = ee.Algorithms.If(ee.Algorithms.IsEqual(cover, null), props.value,
							ee.Algorithms.If(ee.Number(cover).gte(minCoverage), props.value, null));
					}
				}
				return ee.Feature(null, props);
			}));
		}).flatten();
	}

	// timeseries.series (with timeseries._fetch): the rows of STEPS, requested in blocks of at most MAX_ROWS rows,
	// split in two when Earth Engine runs out of memory or time and repeated when it is busy.
	// done(error, rows), progress(done steps, total) after each block. With MIN_COVERAGE, also coverage in each row, and
	// no value in the steps below it (see seriesTable); with COVERAGE, coverage without a minimum. AREA: that of the
	// biggest region (m²), for the pixels of coarse data (finePixel); with it, a region of few of them notes a warning
	// (fewPixels; not the series of a click on the map, which gives no area), and so do the steps without data of the
	// aerosols of MODIS (dustWarning). COMMON: see commonReference. PART: that of withLowest, for the series whose warning of the
	// steps in part (seenInPart) comes next
	function series(s, regions, nRegions, metric, stat, scale, crs, steps, done, progress, minCoverage, coverage, area,
		common, part) {
		onlyMetric(entryOf(s), metric);
		if (needsFill(s)) {  // quality landsat7 'fill': its steps first, of all the series
			var mine = NOTES;
			return filled(s, regions, nRegions, steps, {scale: scale, crs: crs, area: area}, function (error) {
				if (error) return done(error);
				try {
					withNotes(mine, function () {
						series(s, regions, nRegions, metric, stat, scale, crs, steps, done, progress, minCoverage, coverage, area, common, part);
					});
				} catch (e) {
					done(e.message || String(e));
				}
			});
		}
		minCoverage = checkMinCoverage(minCoverage);
		var withArea = area !== undefined && area !== null;
		coverage = Boolean(coverage) || (withArea && isAerosols(entryOf(s)));  // for dustWarning
		var covered = coverage || minCoverage !== null;
		var block = Math.max(1, Math.min(Math.floor(MAX_ROWS / Math.max(nRegions, 1)), MAX_STEPS));
		var blocks = [];
		for (var i = 0; i < steps.length; i += block) blocks.push(steps.slice(i, i + block));
		var rows = [];
		var count = 0;
		var noted = NOTES;  // those of the computation of this series: its blocks note in them, whenever they come

		function fetch(part, attempt, next) {
			withNotes(noted, function () {
				return seriesTable(s, regions, metric, stat, scale, part, crs, null, minCoverage, coverage, area, common);
			}).evaluate(function (fc, error) {
				if (!error) {
					fc.features.forEach(function (f) {
						// Earth Engine leaves out the null properties: a step without images has no value
						var r = {value: null, n_pixels: 0};
						if (covered) r.coverage = 0;
						for (var k in f.properties) r[k] = f.properties[k];
						r.region = String(r.region);
						rows.push(r);
					});
					return next();
				}
				var msg = String(error).toLowerCase();
				var split = SPLIT_ERRORS.some(function (e) { return msg.indexOf(e) >= 0; });
				var retry = RETRY_ERRORS.some(function (e) { return msg.indexOf(e) >= 0; });
				if (split && part.length > 1) {
					var half = Math.floor(part.length / 2);
					return fetch(part.slice(0, half), 0, function () { fetch(part.slice(half), 0, next); });
				}
				if (attempt >= 3 || !(split || retry)) return done(error);
				setTimeout(function () { fetch(part, attempt + 1, next); }, Math.pow(2, attempt) * 5000);
			});
		}

		function run(k) {
			if (k === blocks.length) {
				rows.sort(function (a, b) {
					return a.region < b.region ? -1 : a.region > b.region ? 1 : a.date < b.date ? -1 : a.date > b.date ? 1 : 0;
				});
				if (withArea) withNotes(noted, function () {
					if (metric !== 'count') tell(fewPixelsOf, {rows: rows, s: s, scale: scale});
					tell(dustOf, {rows: rows, s: s});
				});
				if (!coverage || metric === 'count') return done(null, rows);
				var best = {}, names = namesOf(rows);  // which filter removes most of the region of the smallest coverage (neverWhole)
				rows.forEach(function (r, i) {
					var c = r.coverage || 0;
					if (!best[names[i]] || c > best[names[i]][1]) best[names[i]] = [names[i], c, String(r.date).slice(0, 10)];
				});
				return withLosses(s, Object.keys(best).map(function (n) {
					return [n, best[n][1], steps.filter(function (st) { return st[0] === best[n][2]; })];
				}), MIN_COVERAGE, regions, scale, crs, area, function () {
					if (!part) return done(null, rows);
					withNotes(noted, function () {
						withLowest(s, metric, rows, steps, part, regions, scale, crs, area, function () { done(null, rows); });
					});
				});
			}
			fetch(blocks[k], 0, function () {
				count += blocks[k].length;
				if (progress) progress(count, steps.length);
				run(k + 1);
			});
		}

		run(0);
	}

	// By day of the year (timeseries.with_doy and doy_profile): a line per year, or the seasonal profile, a metric
	// between the years (overYears) of the values of each step of the year, a line per variable -------------------

	var INTERANNUAL = ['mean', 'median', 'min', 'max', 'std', 'cv'];  // timeseries.INTERANNUAL, and pN
	var INTERANNUAL_TEXT = 'mean, median, min, max, std (sample standard deviation), cv (coefficient of variation, %) ' +
		'or pN (percentile N, e.g. p25)';
	var PROFILE_COLUMNS = ['region', 'variable', 'part', 'doy', 'label', 'value', 'n_years'];
	// timeseries.PROFILE_META: the columns of the CSV of a profile after PROFILE_COLUMNS
	var PROFILE_META = ['sensor', 'step', 'metric', 'stat', 'interannual', 'unit', 'scale_m'];
	var MONTH_ABBR = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
	var COMMON_YEAR = 2023;  // a year of 365 days, for the names of the days of the year
	var LEAP_YEAR = 2024;  // a year of 366 days, for the days of the year of the calendar days
	var MONTH_STARTS = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335];  // charts.MONTH_STARTS

	// The day of the year (1-366) of the date D (UTC)
	function dayOfYear(d) {
		return Math.round((d - Date.UTC(d.getUTCFullYear(), 0, 1)) / 864e5) + 1;
	}

	// timeseries.with_doy: ROWS with the year and the day of the year (1-366) of the first day of each step
	function withDoy(rows) {
		rows.forEach(function (r) {
			var d = date(String(r.date).slice(0, 10));
			r.year = d.getUTCFullYear();
			r.doy = dayOfYear(d);
		});
		return rows;
	}

	// timeseries.check_interannual: METRIC between the years in lower case, or an error
	function checkInterannual(metric) {
		var m = String(metric === null || metric === undefined ? '' : metric).trim().toLowerCase();
		var p = /^p(\d+(?:\.\d+)?)$/.exec(m);
		if (INTERANNUAL.indexOf(m) >= 0 || (p && Number(p[1]) >= 0 && Number(p[1]) <= 100)) return m;
		throw new Error('unknown metric between the years (interannual) ' + metric + ': use ' + INTERANNUAL_TEXT);
	}

	// timeseries.over_years: METRIC of VALUES (one per year; the null left out), or null without values: the mean;
	// the median (the mean of the two middle values when they are even); min; max; std, the sample standard deviation
	// (n - 1; null with fewer than 2 values); cv, 100 × std / |mean| (null with fewer than 2 values or a mean of 0); pN,
	// the percentile N with linear interpolation between the closest ranks. The sums add the values in their order,
	// one by one, as Python, so that both give the same numbers
	function overYears(values, metric) {
		var m = checkInterannual(metric);
		var xs = values.filter(function (v) { return v !== null && v !== undefined; }).map(Number);
		var n = xs.length;
		if (!n) return null;
		function mean() {
			var total = 0;
			for (var i = 0; i < n; i++) total += xs[i];
			return total / n;
		}
		function std() {
			var mu = mean(), total = 0;
			for (var i = 0; i < n; i++) {
				var d = xs[i] - mu;
				total += d * d;
			}
			return Math.sqrt(total / (n - 1));
		}
		if (m === 'mean') return mean();
		if (m === 'min' || m === 'max') return Math[m].apply(null, xs);
		if (m === 'std' || m === 'cv') {
			if (n < 2) return null;
			if (m === 'std') return std();
			var mu = mean();
			return mu === 0 ? null : 100 * std() / Math.abs(mu);
		}
		var s = xs.slice().sort(function (a, b) { return a - b; });
		if (m === 'median') return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
		var rank = Number(m.slice(1)) / 100 * (n - 1);
		var lo = Math.floor(rank), hi = Math.min(lo + 1, n - 1);
		return s[lo] + (s[hi] - s[lo]) * (rank - lo);
	}

	// timeseries.day_label: the name in English of the day of the year DOY in a common year ('Jan 17'; 366: 'Dec 31')
	function dayLabel(doy) {
		var d = addDays(ymd(COMMON_YEAR, 1, 1), Math.min(Math.max(Math.floor(Number(doy)), 1), 365) - 1);
		return MONTH_ABBR[d.getUTCMonth()] + ' ' + d.getUTCDate();
	}

	// timeseries._split_month: [month, first day] of the SEASON (['MM-DD', 'MM-DD']) when it starts and ends in the same
	// month and crosses the new year (15 October to 14 October), whose windows have two parts of that month; else null
	function splitMonth(season) {
		if (!season) return null;
		var a = String(season[0]).split('-').map(Number), b = String(season[1]).split('-').map(Number);
		return a[0] === b[0] && a[1] > b[1] ? a : null;
	}

	function pad2(n) {
		return (n < 10 ? '0' : '') + n;
	}

	// timeseries._part_of: the step of the year of the first day DAY of a step of STEP: the month (1-12), or 'MM-DD' for
	// the part of a month from the first day of a SEASON that starts and ends in it ('10-15'); the number of the 16-day
	// period from the start of its window of WINS (1 January, or the first day of the SEASON), 0, 1, 2, ..., the closest
	// one to DAY and none after the last one of the window; or the calendar day 'MM-DD'
	function partOf(day, step, wins, season) {
		if (step === 'monthly') {
			var split = splitMonth(season);
			if (split && day.getUTCMonth() + 1 === split[0] && day.getUTCDate() >= split[1]) {
				return pad2(split[0]) + '-' + pad2(split[1]);
			}
			return day.getUTCMonth() + 1;
		}
		if (step === 'daily') return iso(day).slice(5);
		var year = day.getUTCFullYear(), end = null;
		for (var i = 0; i < wins.length; i++) {
			if (wins[i][1] <= day && day < wins[i][2]) {
				year = wins[i][0];
				end = wins[i][2];
				break;
			}
		}
		var first = season ? md(year, season[0]) : ymd(year, 1, 1);
		var part = Math.floor(Math.round((day - first) / 864e5) / 16 + 0.5);
		return end ? Math.min(part, Math.floor((Math.round((end - first) / 864e5) - 1) / 16)) : part;
	}

	// timeseries._part_doy: the day of the year where the step of the year PART of STEP is drawn: monthly the median
	// (rounded, .5 up) of the days of the year DOYS of its rows; daily that of the calendar day in a leap year (29
	// February 60, 1 March 61); 16-day that of the first day of the period in a common year (the first day of the window
	// + 16 × PART days), which goes on after 31 December
	function partDoy(part, step, season, doys) {
		if (step === 'daily') return dayOfYear(ymd(LEAP_YEAR, Number(part.slice(0, 2)), Number(part.slice(3))));
		if (step === '16-day') {
			var first = season ? md(COMMON_YEAR, season[0]) : ymd(COMMON_YEAR, 1, 1);
			return (dayOfYear(first) - 1 + 16 * part) % 365 + 1;
		}
		doys = doys.slice().sort(function (a, b) { return a - b; });
		var k = doys.length;
		return Math.floor((k % 2 ? doys[(k - 1) / 2] : (doys[k / 2 - 1] + doys[k / 2]) / 2) + 0.5);
	}

	// timeseries._part_label: the name in English of the step of the year PART of STEP drawn on the day DOY: the month,
	// or its two parts in a season that starts and ends in it ('Oct 15-31', 'Oct 1-14'); the calendar day; the day of DOY
	function partName(part, step, season, doy) {
		if (step === 'monthly') {
			var split = splitMonth(season);
			if (typeof part === 'string') {
				return MONTH_ABBR[split[0] - 1] + ' ' + split[1] + '-' + daysInMonth(COMMON_YEAR, split[0]);
			}
			if (split && part === split[0]) return MONTH_ABBR[part - 1] + ' 1-' + (split[1] - 1);
			return MONTH_ABBR[part - 1];
		}
		if (step === 'daily') return MONTH_ABBR[Number(part.slice(0, 2)) - 1] + ' ' + Number(part.slice(3));
		return dayLabel(doy);
	}

	// timeseries.doy_profile: the seasonal profile of the time series ROWS ([{region, date, value, ...}], with variable
	// when they are of two variables, else VARIABLE, its name) of a STEP shorter than a year: [{region, variable, part,
	// doy, label, value, n_years}] (PROFILE_COLUMNS), a row per region, variable and step of the year (partOf), whose
	// value is INTERANNUAL (overYears) of its values in the years (n_years: how many are not null); doy is where it is
	// drawn (partDoy), label its name (partName). The features of the same name are numbered from the second one
	// ('Sierra Nevada (2)'): the rows of each date come in the order of the features (series). Sorted by region,
	// variable (in the order of ROWS), doy and part. S needs period and season only for the 16-day and monthly steps
	function doyProfile(rows, s, step, interannual, variable) {
		if (STEPS.indexOf(step) < 0 || step === 'annual') {
			throw new Error('the profile by day of the year needs a step shorter than a year: daily, 16-day or monthly, ' +
				'not ' + step);
		}
		interannual = checkInterannual(interannual);
		var season = step !== 'daily' && s ? s.season || null : null;
		var wins = step === '16-day' ? windows(s.period, season) : [];
		var groups = {}, keys = [], names = [], seen = {};
		rows.forEach(function (r) {
			var text = String(r.date).slice(0, 10), day = date(text);
			var name = r.variable || variable || '';
			if (names.indexOf(name) < 0) names.push(name);
			var region = String(r.region), id = [region, name, text].join('\u0000');
			seen[id] = (seen[id] || 0) + 1;
			if (seen[id] > 1) region += ' (' + seen[id] + ')';
			var part = partOf(day, step, wins, season);
			var key = [region, name, part].join('\u0000');
			if (!groups.hasOwnProperty(key)) {
				groups[key] = {region: region, name: name, part: part, items: []};
				keys.push(key);
			}
			groups[key].items.push([text, r.doy || dayOfYear(day), r.value === undefined ? null : r.value]);
		});
		var out = keys.map(function (key) {
			var g = groups[key];
			var items = g.items.slice().sort(function (a, b) { return a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0; });
			var doy = partDoy(g.part, step, season, items.map(function (x) { return x[1]; }));
			var values = items.map(function (x) { return x[2]; }).filter(function (v) { return v !== null; });
			return {region: g.region, variable: g.name, part: String(g.part), doy: doy,
				label: partName(g.part, step, season, doy), value: overYears(values, interannual), n_years: values.length};
		});
		out.sort(function (a, b) {
			return a.region < b.region ? -1 : a.region > b.region ? 1 :
				names.indexOf(a.variable) - names.indexOf(b.variable) || a.doy - b.doy ||
				(a.part < b.part ? -1 : a.part > b.part ? 1 : 0);
		});
		return out;
	}

	// catalog.UDUNITS and catalog.udunits (without per_year): the unit of the catalog (e.g. '[°C]') in UDUNITS ('degC'),
	// or '' if unknown; the units of the data of Earth Engine are already in UDUNITS ('mm day-1')
	var UDUNITS = {'[unitless]': '1', '[°C]': 'degC', '[kg/m²/8 days]': 'kg m-2 (8 day)-1', '[J/m²/day]': 'J m-2 day-1',
		'[kg/m²]': 'kg m-2', '[J/m²]': 'J m-2',  // the sums of ET and LE
		'[mg m⁻³]': 'mg m-3', '[%]': '%', '[m]': 'm', '[°]': 'degree', '[mm]': 'mm', '[mm/month]': 'mm month-1',
		'[mm/day]': 'mm day-1', '[kPa]': 'kPa', '[days]': 'day',  // [days]: the snow cover days
		'[day of year]': 'day',  // the snow melt-out day: days since the 31 December before (1 = 1 January)
		'[kg C/m²/year]': 'kg m-2 year-1',  // GPP and NPP: the carbon in the name (C is the coulomb in UDUNITS)
		'[class]': ''};  // [class]: class codes, without a unit (catalog.UDUNITS)

	function udunits(unit) {
		var text = String(unit || '').replace(/º/g, '°').trim();
		var u = UDUNITS.hasOwnProperty(text) ? UDUNITS[text] : '';
		return !u && text.charAt(0) !== '[' && UDUNITS_TEXT.test(text) ? text : u;
	}

	// Trends and comparisons (trends.py) ----------------------------------------------------------------------------

	var TREND_STEPS = ['monthly', '16-day', 'annual'];
	var OUTPUTS = ['slope', 'tau', 'z', 'p_value', 'intercept', 'n'];
	var MIN_YEARS = 2;
	var MIN_YEARS_MAP = 8;  // trends.MIN_YEARS_MAP: those of each pixel of a map (defaultMinYears)
	var TREND_TESTS = ['mk', 'mk-ar1', 'hamed-rao', 'tfpw'];  // trends.TESTS
	var AR1_YEARS = 8, AR1_MAX = 0.99, AR1_HIGH = 0.6;  // trends.AR1_YEARS, AR1_MAX, AR1_HIGH (mk-ar1)
	var CHANGE_YEARS = 20, CHANGE_SIDE = 8, CHANGE_MAX = 0.95, STEP_SIDE = 3;  // trends.slope_change: trends.CHANGE_YEARS, CHANGE_SIDE...
	var CHANGE_P = [0.5, 0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001];  // trends.CHANGE_P and CHANGE_T
	var CHANGE_T = {20: [0.97, 1.7, 2.34, 3.03, 3.91, 4.57, 5.22, 6.05, 6.58],
		22: [1.04, 1.78, 2.41, 3.07, 3.93, 4.58, 5.31, 6.11, 6.89],
		25: [1.12, 1.86, 2.48, 3.1, 3.95, 4.61, 5.24, 6.05, 6.7],
		30: [1.19, 1.93, 2.5, 3.08, 3.84, 4.44, 5.03, 5.77, 6.35],
		40: [1.28, 1.98, 2.5, 3.02, 3.68, 4.2, 4.71, 5.4, 5.96],
		55: [1.35, 2.01, 2.47, 2.91, 3.52, 3.97, 4.39, 4.93, 5.4],
		80: [1.43, 2.06, 2.46, 2.85, 3.34, 3.69, 4.03, 4.5, 4.81],
		110: [1.48, 2.08, 2.46, 2.81, 3.26, 3.58, 3.88, 4.32, 4.63]};
	var TEST_SHORT = {mk: 'Mann-Kendall', 'mk-ar1': 'MK-AR1', 'hamed-rao': 'Hamed-Rao', tfpw: 'TFPW'};  // trends.TEST_SHORT
	var LIBERAL = {mk: 13, 'mk-ar1': 6, 'hamed-rao': 16, tfpw: 14};  // trends.LIBERAL
	var Z_LAG = 1.96, TIE = 1e-6;
	var MONTHS = {
		es: ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
			'noviembre', 'diciembre'],
		en: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
			'November', 'December']
	};
	var DIVERGING = ['a50026', 'd73027', 'f46d43', 'fdae61', 'fee08b', 'ffffbf', 'd9ef8b', 'a6d96a', '66bd63', '1a9850',
		'006837'];
	// trends.DIVERGING_TEMPERATURE, TEMPERATURES and diverging: the colours of a change of the entry E, from blue (cooler)
	// to red (warmer) for a temperature, of the catalog or by its ID with its unit, and DIVERGING for the others
	var DIVERGING_TEMPERATURE = ['053061', '2166ac', '4393c3', '92c5de', 'd1e5f0', 'f7f7f7', 'fddbc7', 'f4a582', 'd6604d',
		'b2182b', '67001f'];
	// trends.DIVERGING_NEUTRAL, NEUTRAL and sensors.is_neutral: from purple (less) to orange (more), neither better nor worse
	var DIVERGING_NEUTRAL = ['2d004b', '542788', '8073ac', 'b2abd2', 'd8daeb', 'f7f7f7', 'fee0b6', 'fdb863', 'e08214',
		'b35806', '7f3b08'];
	var NEUTRAL = ['ARSL', 'ALBEDO', 'CF'];
	function isNeutral(e) {
		if (!e) return false;
		if (!e.custom) return NEUTRAL.indexOf(e.index) >= 0;
		return isAerosols(e) || (e.col === ALBEDO_COL && (e.band instanceof Array ? e.band : String(e.band || '').split(',')).every(
			function (b) { return b.trim().indexOf('Albedo_') === 0; }));
	}
	// trends.DIVERGING_CHLOROPHYLL and CHLOROPHYLL: from blue (less) to brown (more): more of it is not better
	var DIVERGING_CHLOROPHYLL = ['053061', '2166ac', '4393c3', '92c5de', 'd1e5f0', 'f5f5f5', 'f6e8c3', 'dfc27d', 'bf812d',
		'8c510a', '543005'];
	var CHLOROPHYLL = ['NDCI', 'Chl-a'];
	var SIGNS = ['8c510a', '01665e'];  // trends.SIGNS: the bars of the anomalies below and above 0 of the others
	var TEMPERATURES = ['LST', 'LST_NIGHT', 'TMEAN', 'TMIN', 'TMAX'];
	var TEMPERATURE_UNITS = ['°c', 'degc', 'celsius', 'degree_celsius', 'degrees_celsius', 'k', 'kelvin'];
	function diverging(e) {
		if (isNeutral(e)) return DIVERGING_NEUTRAL;
		if (e && !e.custom && CHLOROPHYLL.indexOf(e.index) >= 0) return DIVERGING_CHLOROPHYLL;
		var warm = e && (e.custom ? TEMPERATURE_UNITS.indexOf(String(e.unit || '').trim().replace(/^\[|\]$/g, '').toLowerCase()) >= 0 :
			TEMPERATURES.indexOf(e.index) >= 0);
		warm = warm || (e && e.custom && lstOfModis(e));  // by its ID, without its unit
		return warm ? DIVERGING_TEMPERATURE : DIVERGING;
	}
	// trends.signs: the colours (below 0, above 0) of the bars of the anomalies of the entry E
	function signs(e) {
		var ramp = diverging(e);
		return ramp === DIVERGING ? SIGNS : [ramp[1], ramp[ramp.length - 2]];
	}
	var P_VALUE = ['0571b0', '92c5de', 'f7f7f7'];
	var YEARS = ['fde725', '5ec962', '21918c', '3b528b', '440154'];

	function parts(step) {
		if (step === 'monthly') return [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
		if (step === '16-day') {
			var out = [];
			for (var i = 1; i <= 23; i++) out.push(i);
			return out;
		}
		if (step === 'annual') return [0];
		throw new Error('unknown step ' + step + ' for trends and comparisons: use ' + TREND_STEPS.join(', '));
	}

	function pad(n) {
		return (n < 10 ? '0' : '') + n;
	}

	function partKey(step, part) {
		return step === 'monthly' ? 'm' + pad(part) : step === '16-day' ? 'p' + pad(part) : 'all';
	}

	function partLabel(step, part, lang) {
		lang = lang === 'en' ? 'en' : 'es';
		if (step === 'monthly') return MONTHS[lang][part - 1];
		if (step === '16-day') {
			var first = (part - 1) * 16 + 1;
			return (lang === 'en' ? 'days ' : 'días ') + first + '-' + Math.min(first + 15, 366);
		}
		return lang === 'en' ? 'year' : 'año';
	}

	// trends._part_span
	function partSpan(step, part, year) {
		if (step === 'monthly') return [ymd(year, part, 1), ymd(year, part + 1, 1)];
		if (step === '16-day') {
			var first = addDays(ymd(year, 1, 1), (part - 1) * 16);
			return [first, minDate(addDays(first, 16), ymd(year + 1, 1, 1))];
		}
		return [ymd(year, 1, 1), ymd(year + 1, 1, 1)];
	}

	// trends.seasonal_bins: [part, year, first day, day after the last]
	function seasonalBins(s, step) {
		parts(step);
		var out = [];
		windows(s.period, s.season).forEach(function (w) {
			var year = w[0], ws = w[1], we = w[2];
			if (step === 'annual') {
				out.push([0, year, iso(ws), iso(we)]);
				return;
			}
			for (var y = ws.getUTCFullYear(); y <= we.getUTCFullYear(); y++) {
				parts(step).forEach(function (u) {
					var sp = partSpan(step, u, y);
					var a = maxDate(sp[0], ws), b = minDate(sp[1], we);
					if (a < b) out.push([u, year, iso(a), iso(b)]);
				});
			}
		});
		return out;
	}

	// The first days {date: true} of the SBINS (seasonalBins of STEP) of the spec S whose sum or
	// snow cover days have only a part of their days (partialSums), which the trends and the comparisons leave out
	function partialStarts(s, sbins, metric, step) {
		var out = {};
		partialSums(s, sbins.map(function (b) { return [b[2], b[3]]; }), metric, true, null,
			step).forEach(function (st) { out[st[0]] = true; });
		return out;
	}

	// trends.check_test
	function checkTest(test) {
		test = test ? String(test).toLowerCase() : 'mk';
		if (TREND_TESTS.indexOf(test) < 0) throw new Error('unknown trend test ' + test + ': use ' + TREND_TESTS.join(', '));
		return test;
	}

	// trends._yearly_images: [[year, image 'value']]
	function yearlyImages(s, region, step, part, metric) {
		onlyMetric(entryOf(s), metric || 'mean');
		var red = metric || 'mean';
		checkMetric(red);
		s = withMetric(s, red);
		knownFill(s, region, seasonalBins(s, step).filter(function (b) { return b[0] === part; }).map(function (b) {
			return [b[2], b[3]];
		}));
		var col = collection(s, region), every = unfiltered(s, region);
		filteredWarning(s, Boolean(every));
		checkSpecStep(s, step, red);  // the snow melt-out day: one per year
		var mine = seasonalBins(s, step).filter(function (b) { return b[0] === part; });
		if (!mine.length) throw new Error('the period has no ' + partLabel(step, part, 'en'));
		var left = partialStarts(s, mine, red, step);
		var out = mine.filter(function (b) { return !left[b[2]]; }).map(function (b) {
			return [b[1], stepImage(s, col, b[2], b[3], every, true)];
		});
		if (!out.length) throw new Error('the period has no ' + partLabel(step, part, 'en') + ' with data in all its days');
		return out;
	}

	// trends._deseasonalized_images: [[year, image 'value']] of each year on each pixel from the METRIC of its months
	// (trends.deseasonalized_years on each pixel): the mean of the means of its months over the years plus the mean of
	// the anomalies of its months with a value, masked where the year has fewer of them than half of the months with a
	// value in any year (rounded up)
	function deseasonalizedImages(s, region, metric) {
		onlyMetric(entryOf(s), metric || 'mean');
		var red = metric || 'mean';
		checkMetric(red);
		s = withMetric(s, red);
		knownFill(s, region, seasonalBins(s, 'monthly').map(function (b) { return [b[2], b[3]]; }));
		var col = collection(s, region), every = unfiltered(s, region);
		filteredWarning(s, Boolean(every));
		checkSpecStep(s, 'monthly', red);  // the snow melt-out day: one per year, not one per month
		var monthly = {}, months = {}, sbins = seasonalBins(s, 'monthly'), left = partialStarts(s, sbins, red, 'monthly');
		sbins.forEach(function (b) {
			if (left[b[2]]) return;
			monthly[b[1]] = monthly[b[1]] || {};
			monthly[b[1]][b[0]] = stepImage(s, col, b[2], b[3], every, true).rename('value').toDouble();
			months[b[0]] = true;
		});
		if (!Object.keys(monthly).length) throw new Error('the period has no month');
		return deseasonalize(monthly, Object.keys(months));
	}

	// The yearly images of deseasonalizedImages from the images MONTHLY ({year: {month: image 'value'}}) of the MONTHS
	// with a value in any year
	function deseasonalize(monthly, months) {
		var years = Object.keys(monthly).map(Number).sort(function (a, b) { return a - b; });
		var clim = {};
		months.forEach(function (u) {
			clim[u] = ee.ImageCollection.fromImages(years.filter(function (y) { return monthly[y][u]; })
				.map(function (y) { return monthly[y][u]; })).mean().rename('value');
		});
		var means = ee.ImageCollection.fromImages(Object.keys(clim).map(function (u) { return clim[u]; }));
		var base = means.mean().rename('value');
		var need = means.count().rename('value').toDouble().divide(2).ceil();  // 9 months: 5
		return years.map(function (y) {
			var anomalies = ee.ImageCollection.fromImages(Object.keys(monthly[y]).sort(function (a, b) { return a - b; })
				.map(function (u) { return monthly[y][u].subtract(clim[u]).rename('value'); }));
			var value = base.add(anomalies.mean().rename('value'));
			return [y, value.updateMask(anomalies.count().rename('value').gte(need)).rename('value')];
		});
	}

	// trends.deseasonalized_years: the yearly values of each region from its MONTHLY values ([{region, part 1-12, year,
	// value, n_pixels, n_images}]), each month weighing the same: [{region, part 0, year, value, n_months, n_pixels,
	// n_images}]
	function deseasonalizedYears(monthly, minMonths) {
		var byRegion = {}, out = [];
		monthly.forEach(function (r) {
			if (r.value !== null && r.value !== undefined && isFinite(Number(r.value))) {
				(byRegion[r.region] = byRegion[r.region] || []).push(r);
			}
		});
		Object.keys(byRegion).sort().forEach(function (region) {
			var rows = byRegion[region], months = {};
			rows.forEach(function (r) { (months[r.part] = months[r.part] || []).push(Number(r.value)); });
			var clim = {}, keys = Object.keys(months);
			keys.forEach(function (m) {
				clim[m] = months[m].reduce(function (a, b) { return a + b; }, 0) / months[m].length;
			});
			var base = keys.reduce(function (a, m) { return a + clim[m]; }, 0) / keys.length;
			var need = minMonths !== undefined && minMonths !== null ? minMonths : Math.ceil(keys.length / 2);
			var years = {};
			rows.forEach(function (r) { (years[r.year] = years[r.year] || []).push(r); });
			Object.keys(years).map(Number).sort(function (a, b) { return a - b; }).forEach(function (y) {
				var part = years[y];
				if (part.length < need) return;
				var anomaly = part.reduce(function (a, r) { return a + Number(r.value) - clim[r.part]; }, 0) / part.length;
				var pix = part.filter(function (r) { return r.n_pixels !== null && r.n_pixels !== undefined; })
					.map(function (r) { return r.n_pixels; });
				var imgs = part.filter(function (r) { return r.n_images !== null && r.n_images !== undefined; })
					.map(function (r) { return r.n_images; });
				out.push({region: region, part: 0, year: y, value: base + anomaly, n_months: part.length,
					n_pixels: pix.length ? Math.min.apply(null, pix) : null,
					n_images: imgs.length ? imgs.reduce(function (a, b) { return a + b; }, 0) : null});
			});
		});
		return out;
	}

	// trends.check_deseasonalize
	function checkDeseasonalize(deseasonalize, step) {
		if (deseasonalize && step !== 'annual') {
			throw new Error("deseasonalize is for step 'annual' (the year from its months); the monthly and 16-day " +
				'steps already compare each part of the year with itself');
		}
	}

	// trends._with_years
	function withYears(images) {
		return ee.ImageCollection.fromImages(images.map(function (y) {
			return ee.Image.constant(y[0]).toFloat().rename('t').updateMask(y[1].mask()).addBands(y[1]);
		}));
	}

	// trends.yearly_collection
	function yearlyCollection(s, region, step, part, metric) {
		return withYears(yearlyImages(s, region, step, part, metric));
	}

	// trends._s_image: S of Mann-Kendall of SERIES ({year: image}), pair by pair (the tau of Earth Engine is tau-b)
	function sImage(series) {
		var years = Object.keys(series).map(Number).sort(function (a, b) { return a - b; }), pairs = [];
		years.forEach(function (a, i) {
			years.slice(i + 1).forEach(function (b) { pairs.push(series[b].subtract(series[a]).signum()); });
		});
		return sumImages(pairs);
	}

	// trends._tau_of: S / (n (n - 1) / 2), masked with fewer than 2 years
	function tauOf(s, n) {
		return s.divide(n.multiply(n.subtract(1)).divide(2)).updateMask(n.gte(2));
	}

	// trends._z_of: with the continuity correction, (S - sign(S)) / sqrt(n (n - 1) (2 n + 5) / 18)
	function zOf(s, n) {
		var sd = n.multiply(n.subtract(1)).multiply(n.multiply(2).add(5)).divide(18).sqrt();
		return s.abs().subtract(1).max(0).multiply(s.gte(0).multiply(2).subtract(1)).divide(sd).updateMask(n.gte(2));
	}

	// trends._sum
	function sumImages(images) {
		return images.length ? ee.ImageCollection.fromImages(images.map(function (i) { return i.unmask(0); })).sum()
			: ee.Image.constant(0);
	}

	function yearsOf(series) {
		return Object.keys(series).map(Number).sort(function (a, b) { return a - b; });
	}

	// trends._lag_r
	function lagRImage(series, k, mean, den) {
		var terms = [];
		yearsOf(series).forEach(function (t) {
			if (series[t + k]) terms.push(series[t].subtract(mean).multiply(series[t + k].subtract(mean)));
		});
		return sumImages(terms).divide(den).where(den.eq(0), 0);
	}

	function detrendImages(series, slope, first) {
		var d = {};
		yearsOf(series).forEach(function (t) { d[t] = series[t].subtract(slope.multiply(t - first)); });
		return d;
	}

	// trends._hamed_rao_image
	function hamedRaoImage(series, slope, n, first) {
		var d = detrendImages(series, slope, first), years = yearsOf(d), ranks = {};
		years.forEach(function (t) {
			var below = [];
			years.forEach(function (u) {
				if (u === t) return;
				var tied = d[u].subtract(d[t]).abs().lte(d[u].abs().add(d[t].abs()).multiply(TIE));
				below.push(d[u].lt(d[t]).and(tied.not()).add(tied.multiply(0.5)));
			});
			ranks[t] = sumImages(below).add(1).updateMask(d[t].mask());
		});
		var mean = n.add(1).divide(2);
		var den = sumImages(years.map(function (t) { return ranks[t].subtract(mean).pow(2); }));
		var total = ee.Image.constant(0), bound = ee.Image.constant(Z_LAG).divide(n.sqrt());
		for (var k = 1; k <= years[years.length - 1] - years[0]; k++) {
			var r = lagRImage(ranks, k, mean, den);
			var weight = n.subtract(k).multiply(n.subtract(k + 1)).multiply(n.subtract(k + 2));
			total = total.add(weight.multiply(r).multiply(r.abs().gt(bound).and(n.gte(k + 3))));
		}
		var ratio = total.multiply(2).divide(n.multiply(n.subtract(1)).multiply(n.subtract(2))).add(1);
		return ratio.where(ratio.lte(0).or(n.lt(3)), 1);
	}

	// trends._ar1_image
	function ar1Image(series, slope, n, first) {
		var d = detrendImages(series, slope, first), years = yearsOf(d);
		var mean = sumImages(years.map(function (t) { return d[t]; })).divide(n);
		var den = sumImages(years.map(function (t) { return d[t].subtract(mean).pow(2); }));
		var top = ee.ImageCollection.fromImages(years.map(function (t) { return series[t].abs().rename('value'); })).max();
		var pairs = sumImages(years.filter(function (t) { return d[t + 1]; }).map(function (t) {
			return d[t].mask().and(d[t + 1].mask());
		}));
		var r = lagRImage(d, 1, mean, den).multiply(n.subtract(1)).divide(pairs.max(1));
		r = r.where(den.lte(top.multiply(TIE).pow(2).multiply(n)), 0);  // all on the line: what is left is rounding
		var phi = r.multiply(n).add(2).divide(n.subtract(4).max(1)).max(0).min(AR1_MAX);
		var total = ee.Image.constant(0).toDouble(), power = ee.Image.constant(1).toDouble();
		for (var k = 1; k < years.length - 2; k++) {
			power = power.multiply(phi);
			total = total.add(n.subtract(k).multiply(n.subtract(k + 1)).multiply(n.subtract(k + 2)).multiply(n.gte(k + 3))
				.multiply(power.divide(2).asin()));
		}
		return total.multiply(12 / Math.PI).divide(n.multiply(n.subtract(1)).multiply(n.subtract(2))).add(1);
	}

	// trends._tfpw_images
	function tfpwImages(series, slope, n, first) {
		var d = detrendImages(series, slope, first), years = yearsOf(d);
		var mean = sumImages(years.map(function (t) { return d[t]; })).divide(n);
		var den = sumImages(years.map(function (t) { return d[t].subtract(mean).pow(2); }));
		var r1 = lagRImage(d, 1, mean, den), blended = [];
		years.forEach(function (t) {
			if (d[t - 1]) blended.push([t, d[t].subtract(d[t - 1].multiply(r1)).add(slope.multiply(t - first)).rename('value')]);
		});
		return [blended, r1];
	}

	// trends.years_of: the years of the period (and season) of the spec S with PART of STEP
	// (without the steps LEFT, their first days, nor those out of the dates of the data; with DESEASONALIZE, those with half
	// of the months)
	function trendYears(s, step, part, left, deseasonalize) {
		var all = {}, years = {}, most = 0;
		seasonalBins(s, deseasonalize ? 'monthly' : step).forEach(function (b) {
			if (!deseasonalize && b[0] !== part) return;
			all[b[0]] = true;
			if ((left || []).indexOf(b[2]) < 0 && inDates(s, b[2], b[3])) (years[b[1]] = years[b[1]] || {})[b[0]] = true;
		});
		most = deseasonalize ? Math.ceil(Object.keys(all).length / 2) : 1;
		return Object.keys(years).filter(function (y) { return Object.keys(years[y]).length >= most; }).length;
	}

	// trends.default_min_years: the years with a value that each pixel of the map of a trend needs by default, in a
	// period of YEARS years
	function defaultMinYears(years) {
		return Math.max(Math.min(MIN_YEARS_MAP, Math.ceil(years / 2)), Math.min(3, years), MIN_YEARS);
	}

	// trends.check_min_years: MIN_YEARS of a map of a trend over YEARS years; without it, defaultMinYears
	function checkMinYears(minYears, years) {
		if (minYears === null || minYears === undefined || String(minYears).trim() === '') return defaultMinYears(years);
		var n = Number(minYears);
		if (typeof minYears === 'boolean' || !isFinite(n) || n !== Math.floor(n) || n < MIN_YEARS) {
			throw new Error('min_years is the years with data that each pixel needs, a whole number from ' + MIN_YEARS +
				' on, not ' + minYears);
		}
		if (n > Math.max(years, MIN_YEARS)) {
			throw new Error('min_years ' + n + ': the period has ' + years + ' years with data, so no pixel would have a trend');
		}
		return n;
	}

	// trends.few_years: the counts {left_out, m} (to evaluate; {sum: [left_out, m]} with SAMPLE) of the pixels of IMG
	// (trendImage with minYears 1, cut to REGIONS) with a value in fewer than MIN_YEARS years, and in some year
	function fewYears(img, regions, scale, minYears, sample) {
		var n = img.select('n');
		n = n.updateMask(n.gt(0));
		var bands = ee.Image.cat([n.lt(minYears).rename('left_out'), n.gt(0).rename('m')]).toFloat();
		if (sample) {
			var points = ee.FeatureCollection.randomPoints({region: regions.geometry(), points: sample, seed: 0, maxError: 1});
			return bands.sampleRegions({collection: points, scale: scale, geometries: false, tileScale: 4})
				.reduceColumns(ee.Reducer.sum().repeat(2), ['left_out', 'm']);
		}
		// the map, cut to the regions, has the pixels of their edges too
		return bands.clipToCollection(regions).reduceRegion({reducer: ee.Reducer.sum().unweighted(),
			geometry: regions.geometry().buffer(2 * scale, scale), scale: scale, maxPixels: 1e13, tileScale: 4});
	}
	// The {min_years, left_out, m, scale, sampled} of trends.few_years from the COUNTS of fewYears (null: not counted)
	function fewYearsInfo(counts, minYears, scale, sample) {
		if (!counts) return {min_years: minYears};
		var got = sample ? counts.sum || [0, 0] : [counts.left_out, counts.m];
		var out = {min_years: minYears, left_out: Math.round(got[0] || 0), m: Math.round(got[1] || 0), scale: scale};
		if (sample) out.sampled = true;
		return out;
	}
	var SHORT_TREND = 5;  // trends.SHORT_TREND
	// trends.short_text (in Spanish, as monitoreo.warnings_es), or null
	function shortTrendText(years, lang) {
		if (years >= SHORT_TREND) return null;
		return lang === 'es' ? 'La tendencia tiene como mucho ' + years + ' años con datos: la pendiente de tan pocos años es ' +
			'sobre todo ruido, y la prueba de Mann-Kendall no puede darla por significativa (p < 0,05) con menos de ' +
			SHORT_TREND + ', por fuerte que sea. Elige un periodo más largo.' : 'The trend has at most ' + years + ' years with ' +
			'data: the slope of so few years is mostly noise, and the Mann-Kendall test cannot find it significant (p < 0.05) ' +
			'with fewer than ' + SHORT_TREND + ', however strong it is. Choose a longer period.';
	}

	// trends.few_years_text (in Spanish, as monitoreo.warnings_es), or null if the map leaves out no pixel
	function fewYearsText(info, years, lang) {
		var es = lang === 'es', k = info.min_years, left = info.left_out;
		var why = es ? 'la pendiente de pocos años es sobre todo ruido, y ensancha los colores de un mapa. min_years cambia ' +
			'ese número (es ' + k + ')' : 'the slope of few years is mostly noise, and it stretches the colours of a map. ' +
			'min_years changes that number (it is ' + k + ')';
		if (left === null || left === undefined) {
			return es ? 'Los píxeles con valor en menos de ' + k + ' de los ' + years + ' años con datos, si los hay, quedan fuera ' +
				'(sin contar): ' + why + '.' : 'The pixels with a value in fewer than ' + k + ' of the ' + years + ' years with data, if any, ' +
				'are left out (not counted): ' + why + '.';
		}
		if (!left) return null;
		var share = 100 * left / info.m, tenth = share.toFixed(1);
		if (es) {
			return left + ' de los ' + info.m + ' píxeles con datos' + (info.sampled ? ' en puntos aleatorios de la región' : '') +
				' (' + (share < 0.1 ? 'menos del 0,1' : tenth.replace('.', ',')) + ' %) tienen valor en menos de ' + k + ' de los ' +
				years + ' años con datos y quedan fuera: ' + why + '.';
		}
		return left + ' of the ' + info.m + ' pixels with data' + (info.sampled ? ' under random points of the region' : '') +
			' (' + (share < 0.1 ? 'less than 0.1' : tenth) + ' %) have a value in fewer than ' + k + ' of the ' + years +
			' years with data and are left out: ' + why + '.';
	}

	// trends.trend_image; masked where there are fewer than MIN_YEARS years (default: defaultMinYears)
	function trendImage(s, region, step, part, metric, minYears, test, deseasonalize) {
		test = checkTest(test);
		checkDeseasonalize(deseasonalize, step);
		var years = trendYears(s, step, part, null, deseasonalize);
		if (test === 'mk-ar1' && years < AR1_YEARS) {
			throw new Error('the test mk-ar1 needs ' + AR1_YEARS + ' years with data, and the period has ' + years +
				': use the test mk or a longer period');
		}
		var images = deseasonalize ? deseasonalizedImages(s, region, metric) :
			yearlyImages(s, region, step, part, metric);
		var col = withYears(images);
		var first = windows(s.period, s.season)[0][0];
		var n = col.select('value').count().toDouble().rename('n');
		var sen = col.select(['t', 'value']).reduce(ee.Reducer.sensSlope());
		var slope = sen.select('slope');
		var series = {}, y0 = images[0][0], tau, z;
		images.forEach(function (y) { series[y[0]] = y[1].rename('value').toDouble(); });
		if (test === 'tfpw') {
			var blended = tfpwImages(series, slope, n, y0)[0], nb;
			if (blended.length) {
				nb = withYears(blended).select('value').count().toDouble();
				var bs = {};
				blended.forEach(function (y) { bs[y[0]] = y[1].rename('value').toDouble(); });
				var sb = sImage(bs);
				tau = tauOf(sb, nb);
				z = zOf(sb, nb).updateMask(nb.gte(2).and(n.gte(3)));
			} else {  // a single year: no blended values
				tau = z = ee.Image.constant(0).toDouble().updateMask(0);
			}
			tau = tau.updateMask(z.mask());
		} else {
			var sAll = sImage(series);
			tau = tauOf(sAll, n);
			z = zOf(sAll, n);
			if (test === 'hamed-rao') {
				z = z.divide(hamedRaoImage(series, slope, n, y0).sqrt()).updateMask(n.gte(3));
				tau = tau.updateMask(n.gte(3));
			} else if (test === 'mk-ar1') {
				z = z.divide(ar1Image(series, slope, n, y0).sqrt()).updateMask(n.gte(AR1_YEARS));
				tau = tau.updateMask(n.gte(AR1_YEARS));
			}
		}
		var p = ee.Image.constant(1).subtract(z.abs().divide(Math.sqrt(2)).erf());
		var intercept = sen.select('offset').add(slope.multiply(first));
		var out = ee.Image.cat([slope, tau, z, p, intercept, n.toFloat()]).rename(OUTPUTS);
		return out.updateMask(n.gte(minYears || defaultMinYears(trendYears(s, step, part))));
	}

	// When each pixel changed, with LandTrendr (monitoreo.breaks) ---------------------------------------------------

	var CHANGE_DIRECTIONS = ['decrease', 'increase'], CHANGE_SORTS = ['greatest', 'fastest', 'newest'];
	var CHANGE_BANDS = ['year', 'magnitude', 'duration_years', 'pre_value', 'rate', 'rmse', 'n_segments', 'year_latest'];
	// the parameters of LandTrendr, as Kennedy et al. (2018), table 1 (breaks.PARAMS)
	var LANDTRENDR = {maxSegments: 6, spikeThreshold: 0.9, vertexCountOvershoot: 3, preventOneYearRecovery: true,
		recoveryThreshold: 0.25, pvalThreshold: 0.05, bestModelProportion: 0.75, minObservationsNeeded: 6};
	var SHORT_SERIES = 15, NO_VERTEX_SHARE = 0.2, ABRUPT_YEARS = 3;  // breaks.SHORT_SERIES, NO_VERTEX_SHARE, ABRUPT_YEARS
	var FROM_FIRST_SHARE = 0.2, FROM_FIRST_LEFT = 0.05;  // breaks.FROM_FIRST_SHARE, FROM_FIRST_LEFT
	var CHANGE_PIXELS = 1e6;  // services.BREAKS_MAP_PIXELS: the pixels of the summary at most, bigger ones beyond

	function isGiven(v) { return v !== null && v !== undefined && String(v).trim() !== ''; }
	// X as a number, also with a decimal comma as the panel writes it (NaN if it is not one)
	function writtenNumber(x) { return typeof x === 'boolean' ? NaN : Number(String(x).trim().replace(',', '.')); }

	// breaks.check and breaks.check_filters: the options O of a change map (their names, those of services.breaks_map; those
	// not given or empty, the defaults) in a period of FIRST to LAST (years)
	function checkChanges(o, first, last) {
		var out = {direction: String(isGiven(o.direction) ? o.direction : 'decrease').toLowerCase(),
			sort: String(isGiven(o.sort) ? o.sort : 'greatest').toLowerCase(), min_magnitude: null, max_duration: null,
			change_years: null, max_segments: LANDTRENDR.maxSegments}, years = last - first + 1;
		if (CHANGE_DIRECTIONS.indexOf(out.direction) < 0) {
			throw new Error("direction: 'decrease' (the disturbance lowers the variable, e.g. the NDVI) or 'increase', not '" +
				out.direction + "'");
		}
		if (isGiven(o.min_magnitude)) {
			out.min_magnitude = writtenNumber(o.min_magnitude);
			if (!isFinite(out.min_magnitude)) {
				throw new Error('min_magnitude: the smallest change to keep, a positive number in the unit of the variable');
			}
			if (out.min_magnitude < 0) {
				throw new Error('min_magnitude: the smallest change to keep, as a positive number (its direction is that of ' +
					'direction)');
			}
		}
		if (isGiven(o.max_segments)) out.max_segments = Math.floor(writtenNumber(o.max_segments));
		if (!(out.max_segments >= 1 && out.max_segments <= 10)) throw new Error('max_segments: a whole number from 1 to 10');
		if (years < LANDTRENDR.minObservationsNeeded) {
			throw new Error('LandTrendr needs at least ' + LANDTRENDR.minObservationsNeeded + ' years with a value on each ' +
				'pixel: the period has ' + years + '; give a longer one');
		}
		function fraction(name, normal, text) {
			var v = isGiven(o[name]) ? writtenNumber(o[name]) : normal;
			if (!(v > 0 && v <= 1)) throw new Error(name + ': ' + text);
			out[name] = v;
		}
		fraction('recovery_threshold', LANDTRENDR.recoveryThreshold, 'a number above 0 and at most 1: a recovery faster than ' +
			'1 / recovery_threshold years is refused (0.25: 4 years at least; 1: a year)');
		fraction('pval_threshold', LANDTRENDR.pvalThreshold, 'a p-value above 0 and at most 1: the models whose F test has a ' +
			'greater p-value are refused (0.05; e.g. 0.1 with few years)');
		if (CHANGE_SORTS.indexOf(out.sort) < 0) {
			throw new Error("sort: the change of each pixel, 'greatest' (its magnitude; default), 'fastest' (the shortest, and " +
				"of those the greatest) or 'newest' (the last one), not '" + out.sort + "'");
		}
		if (isGiven(o.max_duration)) {
			out.max_duration = writtenNumber(o.max_duration);
			if (!(out.max_duration >= 1 && isFinite(out.max_duration) && out.max_duration === Math.floor(out.max_duration))) {
				throw new Error('max_duration: the most years that the change lasts, a whole number from 1 (e.g. 3, the abrupt ' +
					'changes)');
			}
		}
		if (o.change_years !== null && o.change_years !== undefined) {
			var words = 'change_years: the first and the last year in which the change starts, e.g. [2012, 2020]';
			var y = Array.isArray(o.change_years) && o.change_years.length === 2 ? o.change_years.map(function (x) {
				return /^\s*\d+\s*$/.test(String(x)) ? Number(x) : NaN;
			}) : [NaN, NaN];
			if (!isFinite(y[0]) || !isFinite(y[1])) throw new Error(words);
			if (y[0] > y[1]) throw new Error(words + ': ' + y[0] + ' is after ' + y[1]);
			if (y[1] <= first || y[0] > last) {
				throw new Error(words + ': no change can start in ' + y[0] + '-' + y[1] + ' in a series of ' + first + ' to ' + last +
					' (its first year is the one before the first change: ' + (first + 1) + ' to ' + last + ')');
			}
			out.change_years = y;
		}
		return out;
	}

	// breaks.image: the CHANGE_BANDS, 'shortest', 'from_first' and 'kept' of the change of each pixel of YEARLY ([[year, image of one band]]) with
	// the options O of checkChanges; masked where LandTrendr has no model
	function changeImage(yearly, o) {
		var sign = o.direction === 'decrease' ? -1 : 1;  // LandTrendr takes a disturbance as a rise of its first band
		var col = ee.ImageCollection.fromImages(yearly.map(function (y) {
			return ee.Image(y[1]).multiply(sign).rename('value').toFloat().set('system:time_start',
				ee.Date.fromYMD(y[0], 7, 1).millis());
		}));
		var args = {timeSeries: col};
		Object.keys(LANDTRENDR).forEach(function (k) { args[k] = LANDTRENDR[k]; });
		args.maxSegments = o.max_segments;
		args.recoveryThreshold = o.recovery_threshold;
		args.pvalThreshold = o.pval_threshold;
		var lt = ee.Algorithms.TemporalSegmentation.LandTrendr(args);
		var arr = lt.select('LandTrendr');  // rows: year, value, fitted value, is a vertex; a column per year with a value
		arr = arr.updateMask(arr.arrayLength(1).gte(LANDTRENDR.minObservationsNeeded));  // it fits also 3 years
		var observed = arr.arraySlice(0, 0, 1);
		var following = observed.arraySlice(1, 1, null).arrayCat(observed.arraySlice(1, -1, null), 1);
		var before = observed.arraySlice(1, 0, 1).arrayCat(observed.arraySlice(1, 0, -1), 1);  // the previous one with a value
		var vertices = arr.arrayCat(following, 0).arrayCat(before, 0).arrayMask(arr.arraySlice(0, 3, 4));
		vertices = vertices.updateMask(vertices.arrayLength(1).gte(2));
		var left = vertices.arraySlice(1, 0, -1), right = vertices.arraySlice(1, 1, null);
		var startYear = left.arraySlice(0, 0, 1), endYear = right.arraySlice(0, 0, 1);
		var startValue = left.arraySlice(0, 2, 3), endValue = right.arraySlice(0, 2, 3), latest = left.arraySlice(0, 4, 5);
		var change = endValue.subtract(startValue);  // positive: the disturbance (in the flipped series)
		var duration = endYear.subtract(startYear);
		// the shortest it can have been: from the latest year of its start to the year after the last value before its end
		var least = right.arraySlice(0, 5, 6).subtract(latest).add(2).max(1);
		var passes = change.gt(0);
		if (o.min_magnitude) passes = passes.and(change.gte(o.min_magnitude));
		if (o.max_duration) passes = passes.and(least.lte(o.max_duration));
		if (o.change_years) {
			passes = passes.and(latest.gte(o.change_years[0])).and(startYear.add(1).lte(o.change_years[1]));
		}
		var key;
		if (o.sort === 'fastest') {  // of the same duration, the greatest: its share of the greatest one, below 1 year
			var top = change.abs().arrayReduce(ee.Reducer.max(), [1]).arrayGet([0, 0]).max(1e-30);
			key = least.toDouble().subtract(change.toDouble().divide(top).multiply(0.5));
		} else if (o.sort === 'newest') key = startYear.toDouble().multiply(-1);
		else key = change.toDouble().multiply(-1);
		// the first column by whether it passes, then by the key (breaks._first)
		var failed = passes.not();
		var inside = failed.eq(0).or(failed.arrayReduce(ee.Reducer.min(), [1]).arrayGet([0, 0]).neq(0));
		var ranked = startYear.arrayCat(change, 0).arrayCat(duration, 0).arrayCat(startValue, 0).arrayCat(latest, 0)
			.arrayCat(least, 0).arrayCat(passes, 0).arrayMask(inside).arraySort(key.arrayMask(inside)).arraySlice(1, 0, 1);
		var flat = ranked.arrayProject([0]).arrayFlatten([['start', 'change', 'duration', 'pre', 'latest', 'least', 'passes']]);
		var magnitude = flat.select('change').multiply(sign), years = flat.select('duration');
		var out = ee.Image.cat([flat.select('start').add(1).rename('year'), magnitude.rename('magnitude'),
			years.rename('duration_years'), flat.select('pre').multiply(sign).rename('pre_value'),
			magnitude.divide(years).rename('rate'), lt.select('rmse').updateMask(vertices.arrayLength(1).mask()).rename('rmse'),
			vertices.arrayLength(1).subtract(1).rename('n_segments'), flat.select('latest').rename('year_latest')]).toFloat();
		// a vertex inside: two segments at least
		var keep = flat.select('passes').eq(1).and(vertices.arrayLength(1).gte(3));
		var fromFirst = flat.select('start').eq(observed.arrayGet([0, 0]));  // its start was not seen
		return out.addBands(flat.select('least').rename('shortest').toFloat())
			.addBands(fromFirst.rename('from_first').toFloat()).addBands(keep.rename('kept').toFloat());
	}

	// breaks.split on the image IMG of changeImage: its CHANGE_BANDS, rmse and n_segments on every pixel with a model, the
	// others only where the pixel has a change that passes the filters
	function changeBands(img) {
		var kept = img.select('kept').eq(1);
		return ee.Image.cat(CHANGE_BANDS.map(function (b) {
			var band = img.select(b);
			return b === 'rmse' || b === 'n_segments' ? band : band.updateMask(kept);
		}));
	}

	// A class of each pixel of the image IMG of changeImage for the hectares of its summary (classHectares): 1 without a
	// vertex, 0 without a change that passes, else the year of its change, those of its gap and, in its last digit, 1 if it is
	// abrupt and 2 more if it starts at the first year with a value
	function changeCodes(img) {
		var gap = img.select('year_latest').subtract(img.select('year'));
		var abrupt = img.select('shortest').lte(ABRUPT_YEARS);
		var code = img.select('year').toDouble().multiply(1000).add(gap.multiply(10)).add(abrupt)
			.add(img.select('from_first').multiply(2));
		return code.where(img.select('kept').neq(1), 0).where(img.select('n_segments').eq(1), 1).round().rename('class');
	}

	// breaks.summary in hectares, from the evaluated FEATURES of classHectares of changeCodes: {ha (with a change),
	// modelled_ha, no_vertex_ha, no_vertex_share, in_a_gap_ha, abrupt_ha, gradual_ha, from_first_ha (their start was not
	// seen), from_first_share, first and last (years), starts: [{years (2011-2013 in a gap), ha, abrupt_ha, gradual_ha,
	// from_first_ha}]}
	function changeSummary(features) {
		var out = {ha: 0, modelled_ha: 0, no_vertex_ha: 0, in_a_gap_ha: 0, abrupt_ha: 0, gradual_ha: 0, from_first_ha: 0, first: null,
			last: null, starts: []}, of = {};
		features.forEach(function (f) {
			(f.properties.groups || []).forEach(function (g) {
				var code = Math.round(g['class']), ha = g.sum;
				out.modelled_ha += ha;
				if (code === 1) out.no_vertex_ha += ha;
				if (code < 1000) return;
				var year = Math.floor(code / 1000), gap = Math.floor(code % 1000 / 10), kind = code % 2 ? 'abrupt_ha' : 'gradual_ha';
				var key = year * 100 + gap;
				of[key] = of[key] || {years: gap ? year + '-' + (year + gap) : String(year), ha: 0, abrupt_ha: 0, gradual_ha: 0,
					from_first_ha: 0};
				[of[key], out].forEach(function (x) {
					x.ha += ha;
					x[kind] += ha;
					if (code % 10 > 1) x.from_first_ha += ha;
				});
				if (gap) out.in_a_gap_ha += ha;
				out.first = out.first === null ? year : Math.min(out.first, year);
				out.last = out.last === null ? year : Math.max(out.last, year);
			});
		});
		out.starts = Object.keys(of).map(Number).sort(function (a, b) { return a - b; }).map(function (k) { return of[k]; });
		out.from_first_share = out.ha ? out.from_first_ha / out.ha : null;
		out.no_vertex_share = out.modelled_ha ? out.no_vertex_ha / out.modelled_ha : null;
		return out;
	}

	function lastYear(r) { return Number(r.years.split('-').pop()); }
	// breaks.years_text: the years of the row R of a summary, or '≤ 1986' when the start of its changes was not seen
	function changeYearsText(r) {
		return r.from_first_ha > 0 && r.ha - r.from_first_ha <= FROM_FIRST_LEFT * r.ha ? '≤ ' + lastYear(r) : r.years;
	}
	// breaks.open_start: whether the oldest year of the map is '≤ 1986': not with changes in a gap (1986-1988) in its colour
	function openStart(found) {
		var oldest = found.starts.filter(function (r) { return Number(r.years.split('-')[0]) === found.first; });
		var ha = 0, unseen = 0;
		oldest.forEach(function (r) {
			ha += r.ha;
			if (r.years.indexOf('-') < 0) unseen += r.from_first_ha;
		});
		return unseen > 0 && ha - unseen <= FROM_FIRST_LEFT * ha;
	}
	// breaks.first_seen: the first year to give for the changes whose start was seen, or null
	function firstSeen(found) {
		var years = found.starts.map(function (r) { return lastYear(r) + 1; }).sort(function (a, b) { return a - b; });
		for (var i = 0; i < years.length; i++) {
			var ha = 0, unseen = 0, seen = 0, lost = 0;
			found.starts.forEach(function (r) {
				seen += r.ha - r.from_first_ha;
				if (lastYear(r) < years[i]) {
					lost += r.ha - r.from_first_ha;
					return;
				}
				ha += r.ha;
				unseen += r.from_first_ha;
			});
			if (ha > 0 && unseen <= FROM_FIRST_LEFT * ha) return lost <= FROM_FIRST_SHARE * seen ? years[i] : null;
		}
		return null;
	}

	// breaks.main_years: the years with most hectares of KIND ('abrupt_ha' or 'gradual_ha') of the summary FOUND
	function mainYears(found, kind, most) {
		return found.starts.filter(function (r) { return r[kind] > 0; }).sort(function (a, b) {
			return b[kind] - a[kind] || (a.years < b.years ? -1 : 1);
		}).slice(0, most);
	}

	// The warnings of services.breaks_map (in Spanish, as monitoreo.warnings_es): before Earth Engine, that of a series of
	// YEARS years and that of the filters of O without min_magnitude; and with the summary FOUND, those of its pixels whose
	// change starts at their first year with data (LAST: the last year of the series), without a vertex and in a gap of the
	// images
	function changeWarnings(o, years, found, lang, last) {
		var es = lang === 'es', out = [];
		if (years < SHORT_SERIES) {
			out.push(es ? 'LandTrendr con ' + years + ' años: se diseñó y se probó con series de 20 años o más, y con menos de ' +
				SHORT_SERIES + ' su prueba F rechaza muchos modelos con un vértice (los píxeles sin vértice no tienen cambio); da un ' +
				'periodo más largo si las imágenes lo permiten, o un valor p de 0,1.' : 'LandTrendr on ' + years + ' years: it was ' +
				'built and tested on series of 20 years or more, and with fewer than ' + SHORT_SERIES + ' its F test refuses many ' +
				'models with a vertex (pixels with no vertex have no change); give a longer period if the images allow it, or a ' +
				'p-value of 0.1.');
		}
		if (!o.min_magnitude && (o.sort !== 'greatest' || o.max_duration || o.change_years)) {
			out.push(es ? 'Sin un cambio mínimo, el cambio de un píxel puede ser uno pequeño, de su ruido, en lugar del que importa: ' +
				'escribe el menor cambio que quieres conservar (positivo, en la unidad de la variable).' : 'Without a smallest ' +
				'change, the change of a pixel may be a small one, of its noise, instead of the one that matters: write the smallest ' +
				'change to keep (positive, in the unit of the variable).');
		}
		if (found && found.from_first_share > FROM_FIRST_SHARE) {
			var unseen = Math.round(100 * found.from_first_share), seen = firstSeen(found);
			if (o.change_years) last = Math.min(last, o.change_years[1]);
			if (seen > last) seen = null;
			var dated = found.starts.filter(function (r) { return r.from_first_ha > 0; }).sort(function (a, b) {
				return b.from_first_ha - a.from_first_ha;
			}).slice(0, 3).map(function (r) { return r.years; }).join(', ');
			out.push(es ? 'No se vio el inicio del cambio en el ' + unseen + ' % de la superficie con cambio (la mayoría, con fecha de ' +
				dated + '): empieza en el primer año con datos, donde LandTrendr siempre pone un vértice. Puede ser más antiguo, o venir ' +
				'de un primer año ' + (o.direction === 'increase' ? 'bajo' : 'alto') + ': no leas ese año como la fecha del cambio. Da un ' +
				'inicio anterior, si hay imágenes' + (seen ? ', o escribe ' + seen + ' y ' + last + ' en «Empezado entre los años», los ' +
				'cambios cuyo inicio se vio.' : '.') : 'The start of the change was not seen on ' + unseen + ' % of the area with a ' +
				'change (most dated in ' + dated + '): it starts at the first year with data, where LandTrendr always puts a vertex. It may ' +
				'be older, or come from a ' + (o.direction === 'increase' ? 'low' : 'high') + ' first year: do not read that year as the ' +
				'date of the change. Give an earlier start, if there are images' + (seen ? ', or write ' + seen + ' and ' + last +
				' in "Started between the years", the changes whose start was seen.' : '.'));
		}
		if (found && found.no_vertex_share > NO_VERTEX_SHARE) {
			var share = Math.round(100 * found.no_vertex_share);
			out.push(es ? 'El ' + share + ' % del área no tiene ningún vértice en el modelo de LandTrendr (una recta en todo el ' +
				'periodo, no una ruptura), así que no tiene cambio: su prueba F o la recuperación más lenta permitida rechazaron todos ' +
				'los modelos con un vértice. Con una recuperación rápida (un matorral después de un incendio) pon el umbral de ' +
				'recuperación en 1; con pocos años, el valor p en 0,1.' : share + ' % of the area has no vertex in the model of ' +
				'LandTrendr (a straight line over the whole period, not a break), so it has no change: its F test or its slowest ' +
				'recovery allowed refused every model with a vertex. With a fast recovery (a shrubland after a fire) set the recovery ' +
				'threshold to 1; with few years, the p-value to 0.1.');
		}
		if (found && found.in_a_gap_ha > 0 && found.in_a_gap_ha >= 0.01 * found.ha) {  // as services.breaks_map
			var part = Math.max(1, Math.round(100 * found.in_a_gap_ha / found.ha));
			var most = found.starts.filter(function (r) { return r.years.indexOf('-') > 0; }).sort(function (a, b) {
				return b.ha - a.ha;
			}).slice(0, 3).map(function (r) { return r.years; }).join(', ');
			var before = found.starts.some(function (r) { return r.years.indexOf('-') > 0 && r.from_first_ha > 0; });
			out.push(es ? 'No se sabe el año del cambio en el ' + part + ' % del área con cambio: no tiene ningún valor en algunos ' +
				'años antes de que se vea (la mayoría: ' + most + '); empezó en uno de esos años (de la banda year a la banda ' +
				'year_latest)' + (before ? ', o antes donde no se vio su inicio.' : '.') : 'The year of the change of ' + part + ' % of the area with a change is not known: it has no value in ' +
				'some years before it is seen (most: ' + most + '); it started in one of those years (from the band year to the band ' +
				'year_latest)' + (before ? ', or before where its start was not seen.' : '.'));
		}
		return out;
	}

	// trends.check_fdr, fdr_edges, bh_threshold, fdr_histogram, fdr_counts and fdr_mask: the pixels significant at
	// the false discovery rate Q of Benjamini & Hochberg (1995) over the region, from a histogram of log10 p (of every
	// pixel of the data, or of those under FDR_POINTS random points in a bigger region, as trends.FDR_PIXELS)
	var FDR_BINS = 1200, FDR_LOG_MIN = -12;
	function checkFdr(fdr, alpha) {
		if (fdr === null || fdr === undefined || fdr === false) return null;
		var q = Number(String(fdr).trim().replace(',', '.'));  // a decimal comma too, as the panel writes it
		if (String(fdr).trim() === '') q = NaN;
		if (!isFinite(q) || !(q > 0 && q < 1)) {
			throw new Error('fdr must be between 0 and 1 (e.g. 0.1; Wilks 2016: q = 2 alpha), not ' + fdr);
		}
		if (alpha) {
			throw new Error('give alpha (the pixels with p < alpha) or fdr (the false discovery rate of ' +
				'Benjamini-Hochberg), not both');
		}
		return q;
	}
	function fdrEdges(bins, logMin) {
		bins = bins || FDR_BINS;
		logMin = logMin === undefined ? FDR_LOG_MIN : logMin;
		var out = [];
		for (var k = 0; k < bins; k++) out.push(Math.pow(10, logMin + (k + 1) * (-logMin) / bins));
		return out;
	}
	function bhThreshold(counts, q, bins, logMin) {
		bins = bins || FDR_BINS;
		counts = counts.map(function (c) { return Math.round(c || 0); });
		if (!counts.length) return {q: q, p_star: null, m: 0, significant: 0};  // no pixel with a p-value (fdr_mask)
		if (counts.length !== bins) {
			throw new Error('the histogram of the p-values has ' + counts.length + ' bins, not ' + bins);
		}
		var m = counts.reduce(function (a, b) { return a + b; }, 0);
		if (!m) return {q: q, p_star: null, m: 0, significant: 0};
		var edges = fdrEdges(bins, logMin), pStar = 0, significant = 0, cumulative = 0;
		for (var k = 0; k < bins; k++) {
			cumulative += counts[k];
			if (counts[k] && edges[k] * m <= q * cumulative * (1 + 1e-12)) {  // the margin, for the rounding
				pStar = edges[k];
				significant = cumulative;
			}
		}
		var out = {q: q, p_star: pStar, m: m, significant: significant}, least = significant ? {} : smallest(counts, edges);
		Object.keys(least).forEach(function (k) { out[k] = least[k]; });
		return out;
	}
	// trends.round_up: X (above 0) with DIGITS significant digits (3), never below it
	function roundUp(x, digits) {
		digits = digits || 3;
		var unit = Math.pow(10, Math.floor(Math.log(x) / Math.LN10 + 1e-12) + 1 - digits), k = Math.ceil(x / unit);
		var out = Number((k * unit).toPrecision(digits));
		return out >= x ? out : Number(((k + 1) * unit).toPrecision(digits));
	}
	// trends._smallest: the smallest rate that keeps pixels (null: only 1) and the smallest p-value, of a map without any
	function smallest(counts, edges) {
		var m = counts.reduce(function (a, b) { return a + b; }, 0), cumulative = 0, lowest = null, rate = 1;
		for (var k = 0; k < edges.length; k++) {
			cumulative += counts[k];
			if (counts[k]) {
				if (lowest === null) lowest = edges[k];
				rate = Math.min(rate, edges[k] * m / cumulative);
			}
		}
		rate = roundUp(rate);
		return {min_q: rate < 1 ? rate : null, min_p: Math.min(1, roundUp(lowest))};
	}
	// trends.nothing_significant, from the counts of the histogram of the p-values with those below ALPHA in its first
	// bin (nothingHistogram): null when some pixel has it or none has a p-value
	function nothingHistogram(img, geometry, scale, alpha, sample) {
		var p = img.select('p_value');
		return fdrHistogram(p.where(p.lt(alpha), 0).rename('p_value'), geometry, scale, sample);
	}
	function nothingSignificant(counts, alpha, scale, sample) {
		counts = counts.map(function (c) { return Math.round(c || 0); });
		var m = counts.reduce(function (a, b) { return a + b; }, 0);
		if (!m || counts[0]) return null;
		var out = smallest(counts, fdrEdges());
		out.alpha = alpha;
		out.m = m;
		out.scale = scale;
		if (sample) out.sampled = true;
		return out;
	}
	// trends.nothing_text (in Spanish, as monitoreo.warnings_es); WHAT 'trend' or 'difference'
	function nothingText(info, lang, what) {
		var es = lang === 'es', alpha = info.alpha !== undefined && info.alpha !== null;
		var three = function (x) { return String(Number(x.toPrecision(3))); };
		what = what === 'difference' ? (es ? 'diferencia' : 'difference') : (es ? 'tendencia' : 'trend');
		var asked = alpha ? 'p < ' + info.alpha : 'FDR q = ' + info.q + ', Benjamini-Hochberg';
		var nearly = alpha && info.sampled;
		var out;
		if (es) {
			out = 'Ningún píxel tiene una ' + what + ' significativa (' + asked + '), de ' + info.m + ' píxeles con p-valor' +
				(info.sampled ? ' en puntos aleatorios de la región' : '') + ': el mapa está vacío' + (nearly ? ' o casi' : '') +
				'. ' + (alpha ? 'El menor p-valor es aproximadamente ' + three(info.min_p) + '. ' : '') + (info.min_q ?
				'La menor q que conserva píxeles es ' + three(info.min_q) + ', un mapa en el que se espera que hasta el ' +
				three(100 * info.min_q) + ' % de los píxeles conservados sean falsos' :
				'Ninguna q menor que 1 conserva píxeles') + '. Un umbral elegido para llenar el mapa ya no controla sus ' +
				'píxeles falsos, y un mapa vacío no prueba que no haya ' + what + ' (con pocos años solo se ven las fuertes).';
			return out.replace(/(\d)\.(\d)/g, '$1,$2');
		}
		return 'No pixel has a significant ' + what + ' (' + asked + '), of ' + info.m + ' pixels with a p-value' +
			(info.sampled ? ' under random points of the region' : '') + ': the map is empty' + (nearly ? ', or nearly' : '') +
			'. ' + (alpha ? 'The smallest p-value is about ' + three(info.min_p) + '. ' : '') + (info.min_q ?
			'The smallest q that keeps pixels is ' + three(info.min_q) + ', a map in which up to ' + three(100 * info.min_q) +
			' % of the pixels kept are expected to be false' : 'No q below 1 keeps any pixel') + '. A threshold chosen to ' +
			'fill the map no longer controls its false pixels, and an empty map does not prove that there is no ' + what +
			' (few years only show the strong ones).';
	}
	// with SAMPLE (a number of points), on the pixels of SCALE under that many random points (each the p-value of one
	// pixel of the data, not of bigger pixels nor averaged: trends.FDR_PIXELS), its histogram in 'histogram'
	var FDR_PIXELS = 250000, FDR_POINTS = 20000;
	function fdrHistogram(img, geometry, scale, sample) {
		var lp = img.select('p_value').max(Math.pow(10, FDR_LOG_MIN)).min(1 - 1e-9).log10();
		if (sample) {
			var points = ee.FeatureCollection.randomPoints({region: geometry, points: sample, seed: 0, maxError: 1});
			return lp.rename('lp').sampleRegions({collection: points, scale: scale, geometries: false, tileScale: 4})
				.filter(ee.Filter.notNull(['lp'])).reduceColumns(ee.Reducer.fixedHistogram(FDR_LOG_MIN, 0, FDR_BINS), ['lp']);
		}
		return lp.reduceRegion({reducer: ee.Reducer.fixedHistogram(FDR_LOG_MIN, 0, FDR_BINS).unweighted(),
			geometry: geometry, scale: scale, maxPixels: 1e13, tileScale: 4});
	}
	function fdrCounts(histogram) {
		var rows = (histogram || {}).p_value || (histogram || {}).histogram || [];
		return rows.map(function (row) { return row[1]; });
	}
	// IMG with only the pixels with p <= p* of the threshold INFO (bhThreshold)
	function fdrApply(img, info) {
		return img.updateMask(info.p_star ? img.select('p_value').lte(info.p_star) : ee.Image.constant(0));
	}
	// trends.fdr_note
	function fdrNote(info, lang) {
		var es = lang === 'es';
		var head = 'FDR q = ' + info.q + ' (Benjamini-Hochberg)';
		if (!info.m) return head + (es ? ': ningún píxel con p-valor' : ': no pixel with a p-value');
		if (!info.p_star) return head + (es ? ': ningún píxel significativo de ' : ': no significant pixel of ') + info.m;
		return head + ': p ≤ ' + Number(info.p_star.toPrecision(3)) + ', ' + info.significant + (es ? ' de ' : ' of ') +
			info.m + (es ? ' píxeles' : ' pixels') + (info.scale ? (es ? ' de ' : ' of ') + info.scale + ' m' : '') +
			(info.sampled ? (es ? ' (puntos aleatorios)' : ' (random points)') : '') + (info.z_star ? '; |z| ≥ ' +
			Math.ceil(info.z_star * 10) / 10 + (es ? ' con ' : ' with ') + info.years[0] + (es ? ' y ' : ' and ') +
			info.years[1] + (es ? ' años' : ' years') : '');
	}

	// trends.vis, with the colours PALETTE of a change (diverging)
	function trendVis(output, lo, hi, palette) {
		palette = palette || DIVERGING;
		if (output === 'tau') return {min: -1, max: 1, palette: palette};
		if (output === 'p_value') return {min: 0, max: 0.1, palette: P_VALUE};
		if (output === 'slope' || output === 'z' || output === 'difference') {
			var m = Math.max(Math.abs(lo || 0), Math.abs(hi || 0)) || (output === 'z' ? 1.96 : 1e-6);
			return {min: -m, max: m, palette: palette};
		}
		if (output === 'n') return {min: lo === null || lo === undefined ? 0 : lo,
			max: hi === null || hi === undefined ? 10 : hi, palette: YEARS};
		return null;
	}

	// math.erfc (W. J. Cody's rational approximations, relative error below 1e-15)
	function erfc(x) {
		var ax = Math.abs(x), r;
		if (ax < 0.5) {
			var t = ax * ax;
			var top = (((0.185777706184603153 * t + 3.16112374387056560) * t + 113.864154151050156) * t +
				377.485237685302021) * t + 3209.37758913846947;
			var bot = (((t + 23.6012909523441209) * t + 244.024637934444173) * t + 1282.61652607737228) * t +
				2844.23683343917062;
			r = 1 - ax * top / bot;
		} else if (ax < 4) {
			var c = [2.15311535474403846e-8, 0.564188496988670089, 8.88314979438837594, 66.1191906371416295,
				298.635138197400131, 881.952221241769090, 1712.04761263407058, 2051.07837782607147, 1230.33935479799725];
			var d = [1, 15.7449261107098347, 117.693950891312499, 537.181101862009858, 1621.38957456669019,
				3290.79923573345963, 4362.61909014324716, 3439.36767414372164, 1230.33935480374942];
			var num = c[0] * ax, den = ax;
			for (var i = 1; i < 8; i++) {
				num = (num + c[i]) * ax;
				den = (den + d[i]) * ax;
			}
			r = Math.exp(-ax * ax) * (num + c[8]) / (den + d[8]);
		} else {
			var p = [0.305326634961232344, 0.360344899949804439, 0.125781726111229246, 0.0160837851487422766,
				6.58749161529837803e-4, 0.0163153871373020978];
			var q = [2.56852019228982242, 1.87295284992346725, 0.527905102951428412, 0.0605183413124413191,
				0.00233520497626869185];
			var z = 1 / (ax * ax), pn = p[5] * z, qn = z;
			for (var j = 0; j < 4; j++) {
				pn = (pn + p[j]) * z;
				qn = (qn + q[j]) * z;
			}
			var frac = z * (pn + p[4]) / (qn + q[4]);
			r = Math.exp(-ax * ax) / ax * (1 / Math.sqrt(Math.PI) - frac);
		}
		return x < 0 ? 2 - r : r;
	}

	// trends.mann_kendall: [n, tau, z, p_value] of VALUES against YEARS (null values left out)
	function sortedPoints(years, values) {
		var pts = [];
		years.forEach(function (x, i) {
			if (values[i] !== null && values[i] !== undefined) pts.push([x, values[i]]);
		});
		return pts.sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
	}

	function mannKendall(years, values) {
		var pts = sortedPoints(years, values), n = pts.length;
		if (n < 2) return [n, null, null, null];
		var s = 0;
		for (var i = 0; i < n; i++) {
			for (var j = i + 1; j < n; j++) s += (pts[j][1] > pts[i][1]) - (pts[j][1] < pts[i][1]);
		}
		var tau = s / (n * (n - 1) / 2);
		var z = mkZ(s, n);
		return [n, tau, z, erfc(Math.abs(z) / Math.SQRT2)];
	}

	// trends.mk_z: the Mann-Kendall Z of S of N values, with the continuity correction
	function mkZ(s, n) {
		return s === 0 ? 0 : (s - (s > 0 ? 1 : -1)) / Math.sqrt(n * (n - 1) * (2 * n + 5) / 18);
	}

	// trends.lag_r: the autocorrelation of lag K (years) of SERIES ({year: value})
	function lagR(series, k) {
		var years = yearsOf(series), m = 0, den = 0, num = 0;
		years.forEach(function (t) { m += series[t] / years.length; });
		years.forEach(function (t) {
			den += Math.pow(series[t] - m, 2);
			if (series[t + k] !== undefined) num += (series[t] - m) * (series[t + k] - m);
		});
		return den ? num / den : 0;
	}

	// trends._ranks
	function ranks(values) {
		return values.map(function (v, i) {
			var r = 1;
			values.forEach(function (o, j) {
				if (j !== i) r += Math.abs(o - v) <= TIE * (Math.abs(o) + Math.abs(v)) ? 0.5 : o < v ? 1 : 0;
			});
			return r;
		});
	}

	// trends.hamed_rao_ratio
	function hamedRaoRatio(years, values, slope) {
		var pts = sortedPoints(years, values), n = pts.length;
		if (n < 3) return 1;
		var rk = ranks(pts.map(function (p) { return p[1] - slope * (p[0] - pts[0][0]); })), byYear = {}, total = 0;
		pts.forEach(function (p, i) { byYear[p[0]] = rk[i]; });
		for (var k = 1; k <= Math.min(n - 3, pts[n - 1][0] - pts[0][0]); k++) {
			var r = lagR(byYear, k);
			if (Math.abs(r) > Z_LAG / Math.sqrt(n)) total += (n - k) * (n - k - 1) * (n - k - 2) * r;
		}
		var ratio = 1 + 2 * total / (n * (n - 1) * (n - 2));
		return ratio > 0 ? ratio : 1;
	}

	// trends.ar1_ratio
	function ar1Ratio(n, phi) {
		var total = 0;
		for (var k = 1; k < n - 2; k++) total += (n - k) * (n - k - 1) * (n - k - 2) * Math.asin(Math.pow(phi, k) / 2);
		return 1 + 12 / Math.PI * total / (n * (n - 1) * (n - 2));
	}

	// trends.ar1_test (with trends.ar1_phi): {z, p_value, n_ratio, phi}
	function ar1Test(years, values, slope) {
		var pts = sortedPoints(years, values), n = pts.length, d = {}, m = 0, den = 0, pairs = 0, top = 0;
		if (n < AR1_YEARS) return {z: null, p_value: null, n_ratio: null, phi: null};
		pts.forEach(function (p) {
			d[p[0]] = p[1] - slope * (p[0] - pts[0][0]);
			top = Math.max(top, Math.abs(p[1]));
		});
		pts.forEach(function (p) {
			m += d[p[0]] / n;
			if (d[p[0] + 1] !== undefined) pairs += 1;
		});
		pts.forEach(function (p) { den += Math.pow(d[p[0]] - m, 2); });
		var flat = den <= n * Math.pow(TIE * top, 2);
		var r = flat || !pairs ? 0 : lagR(d, 1) * (n - 1) / pairs;
		var phi = Math.min(Math.max((n * r + 2) / (n - 4), 0), AR1_MAX), ratio = ar1Ratio(n, phi);
		var z = mannKendall(years, values)[2] / Math.sqrt(ratio);
		return {z: z, p_value: erfc(Math.abs(z) / Math.SQRT2), n_ratio: ratio, phi: phi};
	}

	// trends._hinges: [[T, rss, i, residuals]] of the line in two parts of YS against TS that meet in ts[i], or with a STEP after it
	function hinges(ts, ys, phi, step) {
		var n = ts.length;
		function white(v) {
			return v.map(function (x, j) {
				if (!j) return x;
				var r = Math.pow(phi, ts[j] - ts[j - 1]);
				return (x - r * v[j - 1]) / Math.sqrt(1 - r * r);
			});
		}
		function dot(a, b) { return a.reduce(function (s, x, j) { return s + x * b[j]; }, 0); }
		function minus(v, base) {
			base.forEach(function (b) {
				var k = dot(v, b) / dot(b, b);
				v = v.map(function (x, j) { return x - k * b[j]; });
			});
			return v;
		}
		var one = white(ts.map(function () { return 1; })), base = [one, minus(white(ts), [one])];
		var y = minus(white(ys), base), total = dot(y, y), out = [];
		var side = step ? STEP_SIDE : CHANGE_SIDE;
		for (var i = side - 1; i < n - side; i++) {
			var h = minus(white(ts.map(function (t) { return step ? (t > ts[i] ? 1 : 0) : Math.max(t - ts[i], 0); })), base);
			var hh = dot(h, h), hy = dot(h, y), rss = Math.max(total - hy * hy / hh, 0);
			out.push([rss === 0 ? (hy < 0 ? -Infinity : Infinity) : hy / Math.sqrt(hh * rss / (n - 3)), rss, i,
				y.map(function (a, j) { return a - hy / hh * h[j]; })]);
		}
		return out;
	}

	// trends.change_p
	function changeP(t, n) {
		t = Math.abs(t);
		var sizes = Object.keys(CHANGE_T).map(Number).sort(function (a, b) { return a - b; }), last = CHANGE_P.length - 1;
		n = Math.min(Math.max(n, sizes[0]), sizes[sizes.length - 1]);
		var b = sizes.filter(function (k) { return k >= n; })[0], a = sizes.filter(function (k) { return k <= n; }).pop();
		var w = a === b ? 0 : (1 / a - 1 / n) / (1 / a - 1 / b);
		var cuts = CHANGE_T[a].map(function (x, j) { return x + w * (CHANGE_T[b][j] - x); });
		if (t >= cuts[last]) return CHANGE_P[last];
		if (t <= cuts[0]) return 1 - (1 - CHANGE_P[0]) * t / cuts[0];
		var i = 1;
		while (t >= cuts[i]) i++;
		var low = Math.log(CHANGE_P[i - 1]), high = Math.log(CHANGE_P[i]);
		return Math.exp(low + (high - low) * (t - cuts[i - 1]) / (cuts[i] - cuts[i - 1]));
	}

	// trends.slope_change: {year, p_value, phi, step}, or null
	function slopeChange(years, values) {
		var pts = sortedPoints(years, values), n = pts.length;
		if (n < CHANGE_YEARS) return null;
		function total(xs) { return xs.reduce(function (s, x) { return s + x; }, 0); }
		var ts = pts.map(function (p) { return p[0] - pts[0][0]; }), mean = total(pts.map(function (p) { return p[1]; })) / n;
		var ys = pts.map(function (p) { return p[1] - mean; }), mt = total(ts) / n;
		var tiny = n * Math.pow(TIE * Math.max.apply(null, pts.map(function (p) { return Math.abs(p[1]); })), 2);
		var slope = total(ts.map(function (t, j) { return (t - mt) * ys[j]; })) / total(ts.map(function (t) { return (t - mt) * (t - mt); }));
		if (total(ts.map(function (t, j) { return Math.pow(ys[j] - slope * (t - mt), 2); })) <= tiny) return {year: null, p_value: 1, phi: 0};
		var best = hinges(ts, ys, 0).reduce(function (a, h) { return h[1] < a[1] ? h : a; });
		if (best[1] <= tiny) return {year: pts[best[2]][0], p_value: CHANGE_P[CHANGE_P.length - 1], phi: 0};
		var at = {}, pairs = [];
		ts.forEach(function (t, j) { at[t] = best[3][j]; });
		ts.forEach(function (t) { if (at[t + 1] !== undefined) pairs.push(at[t] * at[t + 1]); });
		var r = pairs.length ? total(pairs) / pairs.length * (n - 1) / best[1] : 0;
		var phi = Math.min(Math.max((n * r + 4) / (n - 8), 0), CHANGE_MAX);
		var top = hinges(ts, ys, phi).reduce(function (a, h) { return Math.abs(h[0]) > Math.abs(a[0]) ? h : a; });
		var other = hinges(ts, ys, phi, true).reduce(function (a, h) { return h[1] < a[1] ? h : a; });
		return {year: pts[top[2]][0], p_value: changeP(top[0], n), phi: phi, step: other[1] <= top[1] ? pts[other[2] + 1][0] : null};
	}

	// trends.change_columns
	function changeColumns(years, values, alpha) {
		var out = {p_change: null, change_year: null, slope_until: null, p_until: null, value_until: null, slope_since: null,
			p_since: null, value_since: null, step_year: null};
		var found = slopeChange(years, values);
		if (!found) return out;
		out.p_change = found.p_value;
		if (found.p_value >= alpha || found.year === null) return out;
		out.change_year = found.year;
		out.step_year = found.step === undefined ? null : found.step;
		var pts = sortedPoints(years, values);
		['until', 'since'].forEach(function (name) {
			var part = pts.filter(function (p) { return (p[0] <= found.year) === (name === 'until'); });
			var x = part.map(function (p) { return p[0]; }), y = part.map(function (p) { return p[1]; });
			var mk = mannKendall(x, y), line = sen(x, y, found.year);
			out['slope_' + name] = line[0];
			out['value_' + name] = line[1];
			out['p_' + name] = erfc(Math.abs(mk[2]) / Math.sqrt(ar1Ratio(mk[0], found.phi)) / Math.SQRT2);
		});
		return out;
	}

	// The value in the YEAR of the Sen line of the part of the trend ROW that it is in (trends.change_lines), or null without a change
	function changeLine(row, year) {
		if (!row || row.change_year === null || row.change_year === undefined) return null;
		var part = year <= row.change_year ? 'until' : 'since';
		return row['value_' + part] + row['slope_' + part] * (year - row.change_year);
	}

	// trends._signed
	function signedText(v, es) {
		if (!v) return '0';
		var rounded = Number(v.toExponential(1)), digits = Math.max(0, 1 - Math.floor(Math.log(Math.abs(rounded)) / Math.LN10 + 1e-9));
		var text = (rounded > 0 ? '+' : '') + rounded.toFixed(digits);
		return es ? text.replace('.', ',') : text;
	}

	// trends.change_text
	function changeText(row, unit, season, alpha, lang) {
		if (!row || row.change_year === null || row.change_year === undefined) return null;
		alpha = alpha || 0.05;
		var es = lang === 'es', year = yearName(row.change_year, season), a = row.slope_until, b = row.slope_since;
		var first = row.p_until < alpha && a !== 0, then = row.p_since < alpha && b !== 0, how = '';
		unit = (unit || '').replace(/^\[|\]$/g, '').replace('unitless', '');
		var per = (unit ? ' ' + unit : '') + (es ? ' por año' : ' per year');
		if (first && then && a * b > 0 && Math.abs(a) !== Math.abs(b)) {
			how = Math.abs(b) > Math.abs(a) ? (es ? ' más deprisa' : ' faster') : (es ? ' más despacio' : ' more slowly');
		}
		var step = row.step_year === null || row.step_year === undefined ? '' : (es ? ', pero un escalón brusco en ' + yearName(row.step_year, season) +
			' encaja al menos igual de bien' : ', but an abrupt step in ' + yearName(row.step_year, season) + ' fits at least as well');
		if (!first && !then) {
			return (es ? 'su pendiente cambia hacia ' + year + ', aunque ninguna de las dos partes tiene una tendencia significativa (' + signedText(a, es) + per +
				' hasta entonces, ' + signedText(b, es) + per + ' desde entonces)' : 'its slope changes about ' + year +
				', though neither part has a significant trend (' + signedText(a) + per + ' until then, ' + signedText(b) + per + ' since)') + step;
		}
		var at = '(' + signedText(a, es) + per + ')', bt = '(' + signedText(b, es) + per + ')';
		return es ? (first ? (a > 0 ? 'subió' : 'bajó') : 'no tiene tendencia significativa') + ' hasta alrededor de ' + year + ' ' + at + ' y ' +
			(then ? (b > 0 ? 'sube' : 'baja') + how : 'no tiene tendencia significativa') + ' desde entonces ' + bt + step :
			'it ' + (first ? (a > 0 ? 'rose' : 'fell') : 'has no significant trend') + ' until about ' + year + ' ' + at + ' and ' +
			(then ? (b > 0 ? 'rises' : 'falls') + how : 'has no significant trend') + ' since ' + bt + step;
	}

	// trends.change_warning (in Spanish, as monitoreo.warnings_es), or null
	function changeWarning(rows, alpha, unit, season, lang) {
		alpha = alpha || 0.05;
		var es = lang === 'es', found = rows.filter(function (r) { return r.change_year !== null && r.change_year !== undefined; });
		if (!found.length) return null;
		function dec(x) { return es ? String(x).replace('.', ',') : String(x); }
		var several = rows.some(function (r) { return r.region !== rows[0].region; });
		var said = found.slice(0, 3).map(function (r) {
			var name = (several ? [r.region] : []).concat(r.part ? [r.label] : []).join(' ');
			return (name ? name + ': ' : '') + changeText(r, unit, season, alpha, lang);
		});
		var tested = rows.filter(function (r) { return r.p_change !== null && r.p_change !== undefined; }).length;
		var chance = tested * alpha >= 0.5 ? Math.max(1, pyRound(tested * alpha)) : 0, more = found.length - 3;
		return (es ? 'la tendencia cambia dentro del periodo (p_change < ' : 'the trend changes within the period (p_change < ') + dec(alpha) +
			'): ' + said.join('; ') + (more > 0 ? (es ? '; y ' + more + ' más' : '; and ' + more + ' more') : '') +
			(es ? '. La pendiente de todo el periodo no dice qué pasa ahora. El año es aproximado, y que no haya una tendencia ' +
				'significativa no demuestra que nada cambie' : '. The slope of the whole period does not say what happens now. The year is ' +
				'approximate, and no significant trend is not proof that nothing changes') +
			(tested * alpha >= 0.5 ? (es ? '. Unas ' + chance + ' de las ' + tested + ' tendencias probadas pueden parecer que cambian por azar' :
				'. About ' + chance + ' of the ' + tested + ' trends tested may seem to change by chance') : '');
	}

	// trends.test_warning (in Spanish, as monitoreo.warnings_es): that of Hamed-Rao and TFPW, or null
	function testWarning(test, lang) {
		test = checkTest(test);
		if (test !== 'hamed-rao' && test !== 'tfpw') return null;
		var name = TEST_SHORT[test], p = LIBERAL[test];
		return lang === 'es' ? name + ' encuentra más tendencias falsas que Mann-Kendall en series tan cortas como las de los ' +
			'satélites: en simulaciones de 26 años que dependen del anterior (phi 0,3), un ' + p + ' % en vez de un 5 % (Mann-Kendall, un ' +
			LIBERAL.mk + ' %; MK-AR1, un ' + LIBERAL['mk-ar1'] + ' %). Mejor la prueba mk-ar1' :
			name + ' finds more false trends than Mann-Kendall in series as short as those of the satellites: in simulations of 26 ' +
			'years that depend on the one before (phi 0.3), ' + p + ' % instead of 5 % (Mann-Kendall ' + LIBERAL.mk + ' %, MK-AR1 ' +
			LIBERAL['mk-ar1'] + ' %). Better test mk-ar1';
	}

	// services._checked_metric: the metric with which the trend of the METRIC of each year of S is also computed, or null
	function checkedMetric(s, metric, step) {
		var e = entryOf(s), other = {mean: 'median', median: 'mean', p50: 'mean'}[String(metric).trim().toLowerCase()] || null;
		return step === 'annual' && other && !isYearly(e) && !e.metric && e.type_en !== 'Climate' ? other : null;
	}

	// The values of the OTHER metric of each year, asked while the main ones are computed, without their warnings (services._Beside):
	// add(the arguments of series up to its CRS, the AREA of the region, its steps, those of seasonalBins and common), then done(the rows with part and year, or null if
	// Earth Engine could not compute them, its error)
	function besideSeries() {
		var left = 0, rows = [], failed = null, waiting = null;
		function settle() {
			if (left || !waiting) return;
			var f = waiting;
			waiting = null;
			f(failed === null ? rows : null, failed);
		}
		return {
			add: function (s, regions, nRegions, metric, stat, scale, crs, area, steps, sbins, common) {
				left++;
				function end(error, found) {
					if (error) failed = String(error);
					else {
						var parts = {};
						sbins.forEach(function (b) { parts[b[2]] = b; });
						found.forEach(function (r) {
							var b = parts[String(r.date).slice(0, 10)];
							r.part = b[0];
							r.year = b[1];
						});
						rows = rows.concat(found);
					}
					left--;
					settle();
				}
				try {
					withNotes(noNotes(), function () {
						series(s, regions, nRegions, metric, stat, scale, crs, steps, end, null, null, false, area, common);
					});
				} catch (e) {
					end(e.message || String(e));
				}
			},
			done: function (f) {
				waiting = f;
				settle();
			}
		};
	}

	// services._with_other_metric: the trends ROWS with other_metric (OTHER), slope_other and p_other, from its values FOUND in the
	// regions, parts and years of UNITS with a value
	function otherMetricRows(rows, found, units, other, step, first, test, deseasonalize) {
		var kept = {}, by = {};
		function key(r) { return JSON.stringify([r.region, r.part, r.year]); }
		units.forEach(function (r) { if (r.value !== null && r.value !== undefined) kept[key(r)] = true; });
		found = found.filter(function (r) { return kept[key(r)]; });
		if (deseasonalize) found = deseasonalizedYears(found);
		trendRows(found, step, first, 'en', null, null, test, true).forEach(function (r) { by[JSON.stringify([r.region, r.part])] = r; });
		rows.forEach(function (r) {
			var o = by[JSON.stringify([r.region, r.part])] || {slope: null, p_value: null};
			r.other_metric = other;
			r.slope_other = o.slope;
			r.p_other = o.p_value;
		});
		return rows;
	}

	// The warning that the OTHER metric could not be computed, with its ERROR (services._with_other_metric)
	function otherMetricFailed(other, error, lang) {
		error = String(error).split(/\s+/).join(' ').replace(/\.+$/, '');
		return lang === 'es' ? 'no se pudo comprobar si la tendencia depende de la métrica: no se pudo calcular la ' + (other === 'mean' ? 'media' : 'mediana') +
			' de cada año (' + error + ')' : 'it could not be checked whether the trend depends on the metric: the ' + other + ' of each year could not be ' +
			'computed (' + error + ')';
	}

	// trends.metric_differs: 'sign', 'significance' or null
	function metricDiffers(r, alpha) {
		alpha = alpha || 0.05;
		if ([r.p_value, r.p_other, r.slope, r.slope_other].some(function (x) { return x === null || x === undefined; })) return null;
		var yes = (r.p_value < alpha ? 1 : 0) + (r.p_other < alpha ? 1 : 0);
		if (yes && r.slope * r.slope_other < 0) return 'sign';
		return yes === 1 ? 'significance' : null;
	}

	// trends.p_near
	function pNear(p, alpha, es) {
		var text = '0.001', tiny = p < 0.001 && alpha >= 0.001;
		if (!tiny) {
			for (var d = 2; d < 8; d++) {
				text = String(Number(p.toPrecision(d)));
				if (p === alpha || (Number(text) !== alpha && (Number(text) < alpha) === (p < alpha))) break;
			}
		}
		return 'p ' + (tiny ? '<' : '=') + ' ' + (es ? text.replace('.', ',') : text);
	}

	// trends.metric_warning (in Spanish, as monitoreo.warnings_es), or null
	function metricWarning(rows, metric, alpha, unit, lang) {
		alpha = alpha || 0.05;
		unit = (unit || '').replace(/^\[|\]$/g, '').replace('unitless', '');
		var es = lang === 'es', per = (unit ? ' ' + unit : '') + (es ? ' por año' : ' per year'), out = [];
		var several = rows.some(function (r) { return r.region !== rows[0].region; });
		var limit = es ? String(alpha).replace('.', ',') : String(alpha);
		function name(m) { return !es ? m : m === 'mean' ? 'media' : 'mediana'; }
		function said(found) {
			return found.slice(0, 3).map(function (r) {
				var who = (several ? [r.region] : []).concat(r.part ? [r.label] : []).join(' ');
				return (who ? who + ': ' : '') + name(r.other_metric === 'median' ? 'mean' : 'median') + ' ' + signedText(r.slope, es) + per + ' (' +
					pNear(r.p_value, alpha, es) + '), ' + name(r.other_metric) + ' ' + signedText(r.slope_other, es) + per + ' (' + pNear(r.p_other, alpha, es) + ')';
			}).join('; ') + (found.length > 3 ? (es ? '; y ' + (found.length - 3) + ' más' : '; and ' + (found.length - 3) + ' more') : '');
		}
		function of(kind) { return rows.filter(function (r) { return metricDiffers(r, alpha) === kind; }); }
		function many(found) {
			return rows.length < 2 ? '' : es ? ' (en ' + found.length + ' de ' + rows.length + ' tendencias)' : ' (in ' + found.length + ' of ' + rows.length + ' trends)';
		}
		var sign = of('sign'), near = of('significance');
		if (sign.length) {
			out.push(es ? 'el signo de la pendiente depende de cómo se resumen las imágenes de cada año' + many(sign) + ': ' + said(sign) + '. Una pendiente con ' +
				'p >= ' + limit + ' no es una tendencia en sentido contrario, pero la significativa depende de esa elección: algunas imágenes de ' +
				'cada año (nubes, bruma, la marea, una inundación) o sus fechas pueden crearla. No la tomes como un cambio de la región antes de ' +
				'mirar los valores de cada año y de cada día' :
				'the sign of the slope depends on how the images of each year are summarized' + many(sign) + ': ' + said(sign) + '. A slope ' +
				'with p >= ' + limit + ' is not a trend the other way, but the significant one rests on that choice: some images of each year ' +
				'(clouds, haze, the tide, a flood) or their dates may make it. Do not take it as a change of the region before looking at ' +
				'the values of each year and each day');
		}
		if (near.length) {
			out.push((es ? (out.length ? 'La' : 'la') + ' tendencia es significativa (p < ' + limit + ') con solo uno de los dos resúmenes de las imágenes de cada ' +
				'año, sin cambiar de signo' + many(near) + ': ' + said(near) + '. Es un indicio débil, no una contradicción: dos resúmenes de la misma tendencia ' +
				'difieren así a menudo por azar, sobre todo si es débil (hasta en la cuarta parte de las series de nuestras simulaciones). Da los dos, ' +
				'y no elijas la métrica por su valor p' :
				(out.length ? 'The' : 'the') + ' trend is significant (p < ' + limit + ') with only one of the two summaries of the images of each year, without a ' +
				'change of sign' + many(near) + ': ' + said(near) + '. This is weak evidence, not a contradiction: two summaries of the same trend often ' +
				'differ so by chance, above all if it is weak (up to a quarter of the series of our simulations). Give both, and do not ' +
				'choose the metric by its p-value'));
		}
		return out.length ? out.join('. ') : null;
	}

	// trends.ar1_warning (in Spanish, as monitoreo.warnings_es), or null
	function ar1Warning(rows, alpha, test, lang) {
		alpha = alpha || 0.05;
		var es = lang === 'es', name = TEST_SHORT[checkTest(test)], out = [];
		var several = rows.some(function (r) { return r.region !== rows[0].region; });
		function names(found) {
			var each = found.map(function (r) { return (several ? [r.region] : []).concat(r.part ? [r.label] : []).join(' '); });
			if (!each.some(Boolean)) return '';
			return ' (' + each.slice(0, 3).join(', ') + (each.length > 3 ? (es ? ' y ' : ' and ') + (each.length - 3) +
				(es ? ' más' : ' more') : '') + ')';
		}
		function dec(x) { return es ? String(x).replace('.', ',') : String(x); }
		var all = rows.filter(function (r) { return r.significant; });
		var yes = all.filter(function (r) { return r.p_ar1 !== null && r.p_ar1 !== undefined; });
		var lost = yes.filter(function (r) { return r.p_ar1 >= alpha; });
		var high = yes.filter(function (r) { return r.p_ar1 < alpha && r.phi > AR1_HIGH; });
		if (lost.length) {
			out.push(es ? (all.length === 1 ? 'la única tendencia significativa' : lost.length + ' de las ' + all.length + ' tendencias significativas') +
				names(lost) + ' no lo ' +
				(lost.length === 1 ? 'es' : 'son') + ' con MK-AR1 (p_ar1 >= ' + dec(alpha) + '), que tiene en cuenta que cada año depende del ' +
				'anterior: ' + name + ' puede ver una tendencia en unos pocos años buenos o malos seguidos. Un cambio brusco (un ' +
				'incendio, una corta) le parece lo mismo a MK-AR1: mira los valores de cada año antes de descartarla' :
				(all.length === 1 ? 'the only significant trend' : lost.length + ' of the ' + all.length + ' significant trends') + names(lost) + ' ' + (lost.length === 1 ? 'is' : 'are') +
				' not significant with MK-AR1 (p_ar1 >= ' + alpha + '), which takes into account that each year depends on the one before: ' +
				name + ' may see a trend in a few good or bad years in a row. An abrupt change (a fire, a felling) looks the same to ' +
				'MK-AR1: see the yearly values before ruling it out');
		}
		if (high.length) {
			out.push(es ? 'los años de ' + high.length + ' tendencia' + (high.length === 1 ? ' significativa' : 's significativas') +
				names(high) + ' dependen mucho del anterior (phi por encima de ' + dec(AR1_HIGH) + ', estimada con pocos años): si de verdad es así, ' +
				'MK-AR1 también encuentra demasiadas tendencias falsas (en simulaciones de 26 años, el 9 % con phi 0,6 y el 12 % con 0,8, en vez del 5 %)' :
				'the years of ' + high.length + ' significant trend' + (high.length === 1 ? '' : 's') + names(high) + ' depend much on the ' +
				'one before (phi above ' + AR1_HIGH + ', estimated from few years): if it is really so, MK-AR1 finds false trends too often too ' +
				'(in simulations of 26 years, 9 % with phi 0.6 and 12 % with 0.8, instead of 5 %)');
		}
		return out.length ? out.join('; ') : null;
	}

	// trends.tfpw_series: [years, blended values, r1]
	function tfpwSeries(years, values, slope) {
		var pts = sortedPoints(years, values), d = {}, x0 = pts.length ? pts[0][0] : 0, by = [], bv = [];
		pts.forEach(function (p) { d[p[0]] = p[1] - slope * (p[0] - x0); });
		var r1 = pts.length > 1 ? lagR(d, 1) : 0;
		pts.forEach(function (p) {
			if (d[p[0] - 1] !== undefined) {
				by.push(p[0]);
				bv.push(d[p[0]] - r1 * d[p[0] - 1] + slope * (p[0] - x0));
			}
		});
		return [by, bv, r1];
	}

	// trends.trend_test: {n, tau, z, p_value, n_ratio, r1}
	function trendTest(years, values, test) {
		test = checkTest(test);
		var mk = mannKendall(years, values);
		var out = {n: mk[0], tau: mk[1], z: mk[2], p_value: mk[3], n_ratio: null, r1: null};
		if (test === 'mk' || mk[1] === null) return out;
		if (mk[0] < 3) return {n: mk[0], tau: null, z: null, p_value: null, n_ratio: null, r1: null};
		var slope = sen(years, values)[0];
		if (test === 'mk-ar1') {
			var a = ar1Test(years, values, slope);
			return {n: mk[0], tau: a.z === null ? null : mk[1], z: a.z, p_value: a.p_value, n_ratio: a.n_ratio, r1: null};
		}
		if (test === 'hamed-rao') {
			var ratio = hamedRaoRatio(years, values, slope), z = mk[2] / Math.sqrt(ratio);
			return {n: mk[0], tau: mk[1], z: z, p_value: erfc(Math.abs(z) / Math.SQRT2), n_ratio: ratio, r1: null};
		}
		var b = tfpwSeries(years, values, slope), m = mannKendall(b[0], b[1]);
		return {n: mk[0], tau: m[1], z: m[2], p_value: m[3], n_ratio: null, r1: b[2]};
	}

	function median(xs) {
		xs = xs.slice().sort(function (a, b) { return a - b; });
		var m = Math.floor(xs.length / 2);
		return xs.length % 2 ? xs[m] : (xs[m - 1] + xs[m]) / 2;
	}

	// trends.sen: [slope, intercept] of the Sen line; the intercept is its value in FIRST
	function sen(years, values, first) {
		var pts = sortedPoints(years, values);
		if (pts.length < 2) return [null, null];
		var slopes = [];
		for (var i = 0; i < pts.length; i++) {
			for (var j = i + 1; j < pts.length; j++) {
				if (pts[j][0] !== pts[i][0]) slopes.push((pts[j][1] - pts[i][1]) / (pts[j][0] - pts[i][0]));
			}
		}
		var slope = median(slopes);
		first = first === null || first === undefined ? pts[0][0] : first;
		return [slope, median(pts.map(function (p) { return p[1] - slope * (p[0] - first); }))];
	}

	function groupBy(rows, key) {
		var groups = {}, order = [];
		rows.forEach(function (r) {
			var k = key(r);
			if (!groups[k]) {
				groups[k] = [];
				order.push(k);
			}
			groups[k].push(r);
		});
		return {groups: groups, order: order};
	}

	function compareRegionPart(a, b) {
		return a.region < b.region ? -1 : a.region > b.region ? 1 : a.part - b.part;
	}

	// trends.trend_rows
	function trendRows(yearly, step, first, lang, minYears, alpha, test, noChange) {
		test = checkTest(test);
		minYears = minYears || MIN_YEARS;
		alpha = alpha || 0.05;
		var g = groupBy(yearly, function (r) { return JSON.stringify([r.region, r.part]); });
		var out = g.order.map(function (k) {
			var rows = g.groups[k];
			var years = rows.map(function (r) { return r.year; });
			var values = rows.map(function (r) { return r.value; });
			var tt = trendTest(years, values, test), mk = [tt.n, tt.tau, tt.z, tt.p_value];
			var ok = mk[0] >= minYears && mk[1] !== null;
			var sl = mk[0] >= Math.max(minYears, 2) ? sen(years, values, first) : [null, null];
			var valid = years.filter(function (x, i) { return values[i] !== null && values[i] !== undefined; });
			var ar1 = sl[0] === null ? {p_value: null, phi: null} : ar1Test(years, values, sl[0]);
			var r0 = rows[0];
			var row = {region: r0.region, part: r0.part, key: partKey(step, r0.part), label: partLabel(step, r0.part, lang),
				n: mk[0], tau: ok ? mk[1] : null, z: ok ? mk[2] : null, p_value: ok ? mk[3] : null,
				significant: Boolean(ok && mk[3] < alpha), slope: sl[0], intercept: sl[1],
				first_year: valid.length ? Math.min.apply(null, valid) : null,
				last_year: valid.length ? Math.max.apply(null, valid) : null,
				n_ratio: ok ? tt.n_ratio : null, r1: ok ? tt.r1 : null, p_ar1: ar1.p_value, phi: ar1.phi};
			var change = noChange ? {} : changeColumns(years, values, alpha);
			Object.keys(change).forEach(function (k) { row[k] = change[k]; });
			return row;
		});
		return out.sort(compareRegionPart);
	}

	// trends.holm: the p-values PS (null: not tested, not counted) corrected for their number with Holm (1979)
	function holm(ps) {
		function none(p) { return p === null || p === undefined; }
		var order = ps.map(function (p, i) { return i; }).filter(function (i) { return !none(ps[i]); });
		order.sort(function (a, b) { return ps[a] - ps[b] || a - b; });
		var out = ps.map(function () { return null; }), last = 0;
		order.forEach(function (i, k) {
			last = Math.max(last, Math.min(1, ps[i] * (order.length - k)));
			out[i] = last;
		});
		return out;
	}

	// trends.zone_differences: the trend of the yearly difference between each pair of zones of each feature and part of
	// YEARLY ([{feature, zone, zone_label, part, year, value}]); p_adjusted: that of Holm over the pairs of its feature and
	// part, and significant, p_adjusted < ALPHA (a zone significant and another not are no evidence of a difference)
	function zoneDifferences(yearly, step, first, lang, minYears, alpha, test, deseasonalize) {
		alpha = alpha || 0.05;
		var g = groupBy(yearly.filter(function (r) { return r.value !== null && r.value !== undefined; }), function (r) {
			return JSON.stringify([r.feature, deseasonalize ? 0 : r.part]);
		});
		var groups = g.order.map(function (k) { return g.groups[k]; }).sort(function (a, b) {
			return a[0].feature < b[0].feature ? -1 : a[0].feature > b[0].feature ? 1 : a[0].part - b[0].part;
		});
		function tied(a, b) { return Math.abs(a - b) <= TIE * (Math.abs(a) + Math.abs(b)); }
		var out = [];
		groups.forEach(function (rows) {
			var zones = {}, labels = {};
			rows.forEach(function (r) {
				(zones[r.zone] = zones[r.zone] || {})[r.year * 100 + r.part] = r.value;  // (parts: 23 at most)
				labels[r.zone] = r.zone_label;
			});
			var codes = Object.keys(zones).map(Number).sort(function (a, b) { return a - b; }), mine = [];
			codes.forEach(function (a, i) {
				codes.slice(i + 1).forEach(function (b) {
					var pair = Object.keys(zones[a]).filter(function (y) { return zones[b][y] !== undefined; }).map(Number)
						.sort(function (x, y) { return x - y; }).map(function (y) {
							return {region: rows[0].feature, part: y % 100, year: Math.floor(y / 100),
								value: tied(zones[a][y], zones[b][y]) ? 0 : zones[a][y] - zones[b][y]};
						});
					if (deseasonalize) pair = deseasonalizedYears(pair);
					trendRows(pair, step, first, lang, minYears, alpha, test, true).forEach(function (t) {
						t.zone = a;
						t.zone_label = labels[a];
						t.other_zone = b;
						t.other_zone_label = labels[b];
						mine.push(t);
					});
				});
			});
			holm(mine.map(function (r) { return r.p_value; })).forEach(function (p, i) {
				mine[i].p_adjusted = p;
				mine[i].significant = Boolean(p !== null && p < alpha);
			});
			holm(mine.map(function (r) { return r.p_ar1; })).forEach(function (p, i) { mine[i].p_ar1_adjusted = p; });
			out = out.concat(mine);
		});
		return out;
	}

	// trends.zones_ar1_warning (in Spanish, as monitoreo.warnings_es), or null
	function zonesAr1Warning(differences, alpha, lang) {
		alpha = alpha || 0.05;
		var found = differences.filter(function (r) { return r.significant; });
		var k = found.filter(function (r) { return r.p_ar1_adjusted !== null && r.p_ar1_adjusted >= alpha; }).length;
		if (!k) return null;
		return lang === 'es' ? (found.length === 1 ? 'la única diferencia significativa' : k + ' de las ' + found.length + ' diferencias significativas') + ' entre las tendencias de las zonas no resiste' + (k === 1 ? '' : 'n') +
			' MK-AR1 (p_ar1_adjusted >= ' + String(alpha).replace('.', ',') + '), que tiene en cuenta que cada año depende del anterior' :
			(found.length === 1 ? 'the only significant difference' : k + ' of the ' + found.length + ' significant differences') + ' between the trends of the zones ' + (k === 1 ? 'does' : 'do') + ' not resist MK-AR1 ' +
			'(p_ar1_adjusted >= ' + alpha + '), which takes into account that each year depends on the one before';
	}

	// trends._too_few_years
	function tooFewYears(tested, alpha, together) {
		if (tested.some(function (r) { return typeof r.n_ratio === 'number' || typeof r.r1 === 'number'; })) return false;
		var g = groupBy(tested, function (r) { return JSON.stringify([r.region, together ? null : r.part]); });
		return g.order.every(function (k) {
			var years = [], n = Math.max.apply(null, g.groups[k].map(function (r) { return r.n; }));
			for (var i = 0; i < n; i++) years.push(i);
			return (mannKendall(years, years)[3] || 0) * g.groups[k].length >= alpha;
		});
	}

	// trends.region_differences: zoneDifferences between 2 to REGIONS_COMPARED regions of YEARLY ([{region, part, year, value}]),
	// of region minus other_region, Holm over all the pairs and parts of the year; [] with fewer, more or of the same name
	var REGIONS_COMPARED = 4;
	function regionDifferences(yearly, step, first, lang, minYears, alpha, test, deseasonalize) {
		var names = [];
		yearly.forEach(function (r) { if (names.indexOf(r.region) < 0) names.push(r.region); });
		names.sort();
		var once = {}, again = yearly.some(function (r) {
			var k = JSON.stringify([r.region, r.year, r.part]), had = once[k];
			once[k] = true;
			return had;
		});
		if (names.length < 2 || names.length > REGIONS_COMPARED || again) return [];
		var rows = zoneDifferences(yearly.map(function (r) {
			return {feature: '', region: r.region, zone: names.indexOf(r.region), zone_label: r.region, part: r.part, year: r.year, value: r.value};
		}), step, first, lang, minYears, alpha, test, deseasonalize);
		var ps = holm(rows.map(function (r) { return r.p_value; })), ar1 = holm(rows.map(function (r) { return r.p_ar1; }));
		return rows.map(function (r, i) {
			r.p_adjusted = ps[i];
			r.significant = ps[i] !== null && ps[i] < (alpha || 0.05);
			r.p_ar1_adjusted = ar1[i];
			var out = {region: r.zone_label, other_region: r.other_zone_label};
			Object.keys(r).forEach(function (k) {
				if (['region', 'zone', 'zone_label', 'other_zone', 'other_zone_label'].indexOf(k) < 0) out[k] = r[k];
			});
			return out;
		});
	}

	// trends.zone_sizes: of the hectares AREAS ({feature: {zone: ha}}) on a map of pixels of PIXEL m, {feature: {zone:
	// {zone_ha, zone_percent, small, compared}}}
	var ZONE_MIN_PERCENT = 1, ZONE_MIN_PIXELS = 30;
	function zoneSizes(areas, pixel) {
		var least = ZONE_MIN_PIXELS * (pixel * pixel / 1e4), out = {};
		Object.keys(areas).forEach(function (feature) {
			var zones = areas[feature], codes = Object.keys(zones), total = 0;
			codes.forEach(function (z) { total += zones[z]; });
			function small(z) { return zones[z] < least * (1 - 1e-6) || 100 * zones[z] < ZONE_MIN_PERCENT * total; }
			var keep = codes.filter(function (z) { return !small(z); }).length < 2;
			out[feature] = {};
			codes.forEach(function (z) {
				out[feature][z] = {zone_ha: zones[z], zone_percent: total ? 100 * zones[z] / total : null, small: small(z), compared: keep || !small(z)};
			});
		});
		return out;
	}

	// trends.small_zones_warning (in Spanish, as monitoreo.warnings_es) of the SMALL zones ([{region, zone_label, zone_ha,
	// zone_percent, compared}]), or null
	function smallZonesWarning(small, lang) {
		if (!small.length) return null;
		var es = lang === 'es', several = small.some(function (r) { return r.region !== small[0].region; });
		function size(v) {
			var text = v >= 100 ? String(Math.round(v)).replace(/\B(?=(\d{3})+$)/g, ',') : String(Number(v.toPrecision(v < 10 ? 2 : 3)));
			return es ? text.replace(/,/g, '\u00a0').replace('.', ',') : text;
		}
		var names = small.slice(0, MAX_PAIRS).map(function (r) {
			return (several ? r.region + ': ' : '') + r.zone_label + ' (' + size(r.zone_ha) + ' ha, ' + size(r.zone_percent) + ' %)';
		}).join('; ') + (small.length > MAX_PAIRS ? '; ' + (es ? 'y ' : 'and ') + (small.length - MAX_PAIRS) + (es ? ' más' : ' more') : '');
		var rule = es ? 'menos del ' + ZONE_MIN_PERCENT + ' % de la superficie de las zonas o de ' + ZONE_MIN_PIXELS + ' píxeles de su mapa' :
			'under ' + ZONE_MIN_PERCENT + ' % of the area of the zones or under ' + ZONE_MIN_PIXELS + ' pixels of their map';
		if (small.every(function (r) { return r.compared; })) {
			return es ? 'zonas pequeñas (' + rule + '): ' + names + '. Se comparan con las demás de todos modos: lee sus tendencias con cautela' :
				'small zones (' + rule + '): ' + names + '. They are compared with the others all the same: read their trends with care';
		}
		return es ? 'zonas pequeñas (' + rule + '), fuera de la comparación de las tendencias pero no de la tabla: ' + names + '. Cada zona más hace más ' +
			'estricta la corrección de los demás pares' : 'small zones (' + rule + '), left out of the comparison of the trends but not of the table: ' +
			names + '. Each zone more makes the correction of the other pairs stricter';
	}

	// trends._p_text: P with the digits that tell it from ALPHA
	function pText(p, alpha, es) {
		function number(v) { return es ? String(v).replace('.', ',') : String(v); }
		if (p < 0.001) return 'p < ' + number(0.001);
		for (var d = 2; d < 8; d++) {
			var r = Number(p.toPrecision(d));
			if (p === alpha || r !== alpha && (r < alpha) === (p < alpha)) break;
		}
		return 'p = ' + number(Number(Number(p.toPrecision(d)).toPrecision(6)));
	}

	// trends.zones_note and differences_note: what the trends of the zones, or of the regions (WHAT 'regions': the rows of
	// regionDifferences), let say of their DIFFERENCES, in LANG
	var MAX_PAIRS = 4;  // pairs of zones that the note names
	function zonesNote(differences, alpha, lang, what) {
		var es = lang === 'es', regions = what === 'regions';
		var one = es ? (regions ? 'región' : 'zona') : regions ? 'region' : 'zone';
		var many = es ? (regions ? 'regiones' : 'zonas') : regions ? 'regions' : 'zones';
		alpha = alpha || 0.05;
		if (regions) {  // as the pairs of zones of a single feature
			differences = differences.map(function (r) {
				var out = {};
				Object.keys(r).forEach(function (k) { out[k] = r[k]; });
				out.zone_label = r.region;
				out.other_zone_label = r.other_region;
				out.region = '';
				return out;
			});
		}
		var tested = differences.filter(function (r) { return r.p_adjusted !== null; });
		var level = es ? String(alpha).replace('.', ',') : String(alpha);
		if (!differences.length) {
			return es ? 'No hay dos zonas con valores en una misma región: no hay nada que comparar.' :
				'No region has two zones with values: there is nothing to compare.';
		}
		if (!tested.length) {
			return es ? 'Las tendencias de las ' + many + ' no se pueden comparar: no hay dos ' + many + ' con bastantes años en común.' :
				'The trends of the ' + many + ' cannot be compared: no two ' + many + ' have enough years in common.';
		}
		var found = tested.filter(function (r) { return r.significant; });
		var unknown = found.some(function (r) { return r.p_ar1_adjusted === null; });  // too few years for mk-ar1
		var lost = found.filter(function (r) { return r.p_ar1_adjusted !== null && r.p_ar1_adjusted >= alpha; });
		var groups = groupBy(tested, function (r) { return JSON.stringify([r.region, r.part]); }).order.length;
		var how = es ? 'prueba de la tendencia de su diferencia cada año, p corregida de Holm < ' + level :
			'test of the trend of their yearly difference, Holm-corrected p < ' + level;
		if (regions && tested.length === 1) {  // a place and its control: the p-value itself
			how = (es ? 'prueba de la tendencia de su diferencia cada año: ' : 'test of the trend of their yearly difference: ') +
				pText(tested[0].p_adjusted, alpha, es) + (es ? ', al nivel ' : ', at the level ') + level;
		}
		var of = es ? found.length + ' de ' + tested.length + (tested.length === 1 ? ' par' : ' pares') + ' de ' + many :
			found.length + ' of ' + tested.length + ' pair' + (tested.length === 1 ? '' : 's') + ' of ' + many;
		if (groups > 1) {  // the correction is of the pairs of each one
			of = found.length + (es ? ' de ' : ' of ') + tested.length + (es ? ' comparaciones' : ' comparisons');
		}
		if (!found.length && tooFewYears(tested, alpha, regions)) {
			return es ? 'Hay pocos años para saber si la tendencia cambia entre ' + many + ' (' + of + '): ni la diferencia más clara saldría ' +
				'significativa. Que una ' + one + ' tenga una tendencia significativa y otra no, no es prueba de una diferencia.' :
				'There are too few years to know whether the trend differs between ' + many + ' (' + of + '): not even the clearest ' +
				'difference would be significant. A significant trend in one ' + one + ' and not in another is not evidence of a difference.';
		}
		if (!found.length) {
			return es ? 'No se demuestra que la tendencia cambie entre ' + many + ' (' + of + '; ' + how + '). Que una ' + one + ' tenga una ' +
				'tendencia significativa y otra no, no es prueba de una diferencia; tampoco esto prueba que sean iguales.' :
				'The trend is not shown to differ between ' + many + ' (' + of + '; ' + how + '). A significant trend in one ' + one +
				' and not in another is not evidence of a difference; nor does this prove that they are equal.';
		}
		function several(key) { return tested.some(function (r) { return r[key] !== tested[0][key]; }); }
		function name(r) {  // of a pair: its feature and part of the year, if there are several
			var where = (several('region') ? [r.region] : []).concat(several('part') ? [r.label] : []);
			var pair = r.zone_label + (es ? ' y ' : ' and ') + r.other_zone_label;
			return where.length ? where.join(', ') + ': ' + pair : pair;
		}
		function listed(rows) {
			return rows.slice(0, MAX_PAIRS).map(name).join('; ') + (rows.length <= MAX_PAIRS ? '' : '; ' +
				(es ? 'y ' : 'and ') + (rows.length - MAX_PAIRS) + (es ? ' más' : ' more'));
		}
		var rest = found.length === tested.length ? '' : es ? ' De los demás pares no se demuestra, aunque una ' + one + ' tenga ' +
			'una tendencia significativa y la otra no.' : ' In the other pairs it is not shown, even if the trend of one ' + one + ' ' +
			'is significant and that of the other is not.';
		if (lost.length) {
			var p = found.length === 1 ? ', ' + pText(lost[0].p_ar1_adjusted, alpha, es) : '';
			var which = lost.length === found.length ? '' : ' (' + listed(lost) + ')';
			var some = !which ? '' : es ? ' en ' + lost.length + ' de ellos' : ' in ' + lost.length + ' of them';
			rest = (es ? ' Pero la diferencia no se sostiene' + some + ' si cada año depende del anterior (MK-AR1' + p + ')' + which +
				': tómala como un indicio, no como una diferencia demostrada.' : ' But the difference does not hold' + some +
				' when each year depends on the one before (MK-AR1' + p + ')' + which + ': take it as a hint, not as a difference shown.') + rest;
		}
		if (unknown) {
			rest = (es ? ' Con menos de ' + AR1_YEARS + ' años no se puede comprobar si se sostiene cuando cada año depende del anterior (MK-AR1).' :
				' With fewer than ' + AR1_YEARS + ' years, whether it holds when each year depends on the one before (MK-AR1) cannot be checked.') + rest;
		}
		if (groups > 1 && !regions) {
			var chance = String(Number((alpha * groups).toPrecision(2)));
			rest += es ? ' Cada polígono y parte del año se prueba aparte: de ' + groups +
				', en hasta unos ' + chance.replace('.', ',') + ' saldría alguna diferencia solo por azar.' :
				' Each feature and part of the year is tested apart: of ' + groups +
				', up to about ' + chance + ' would show some difference by chance alone.';
		}
		var head = lost.length && lost.length === found.length ? (es ? 'La tendencia podría ser distinta en ' : 'The trend may differ in ') :
			es ? 'La tendencia es distinta en ' : 'The trend differs in ';
		return head + of + ' (' + how + '): ' + listed(found) + '.' + rest;
	}

	// services._trend_zones: the zones of the trend table. OF: {cover: [the land cover map, the year]}, {spec: that of a
	// categorical layer} or {spec: that of a fixed layer, breaks, unit}. image(region, res): the code of the zone of each
	// pixel (band 'zone'); legend(codes): [[code, label, from, to]] of those of CODES, in LANG
	function trendZones(of, lang) {
		var e = of.spec && entryOf(of.spec);
		function image_(region, res) {
			if (of.cover) return landcoverZone(of.cover[0], of.cover[1], region, res);
			if (isCategorical(e)) return classZone(of.spec, region, res);
			return classifyBreaks(image(of.spec, region, res), of.breaks).rename('zone');
		}
		return {image: image_, tiles: of.cover ? function (res) { return zoneTiles(of.cover[0], res); } : null,
			legend: function (codes) {
				if (of.cover) {
					return codes.map(function (z) { return [z, landcoverName(landcoverClasses()[z - 1].key, lang), null, null]; });
				}
				if (isCategorical(e)) return codes.map(function (z) { return [z, categoryLabel(e, z, lang), null, null]; });
				return breakClasses(of.breaks, of.unit, lang).filter(function (c) { return codes.indexOf(c[0]) >= 0; });
			},
			// the condition of where of the zone of CODE
			condition: function (code) {
				return {zone: code, zoneMask: function (region, res) { return image_(region, res).eq(code); }};
			}};
	}

	// The zones of ZONES (trendZones) with pixels in each feature of REGIONS, of those that the conditions of S keep: an
	// ee.FeatureCollection with their hectares in zones ([{zone, sum}]; zonesFound reads it)
	// (AREA: that of its biggest feature: on the grid of the values, gridArgs, as those of coarse data on finer pixels)
	function zonesIn(zones, s, regions, scale, crs, area) {
		var geom = regions.geometry(), kept = whereMask(s, geom, scale), zone = zones.image(geom, scale);
		if (kept) zone = zone.updateMask(kept);
		return ee.Image.pixelArea().divide(1e4).updateMask(zone.mask()).addBands(zone).reduceRegions(withGrid({collection: regions,
			reducer: ee.Reducer.sum().group(1, 'zone'), tileScale: zones.tiles ? zones.tiles(scale) : 4},
			gridArgs(entryOf(s), scale, crs, area)))
			.map(function (f) { return ee.Feature(null, {name: ee.Algorithms.String(f.get('name')), zones: f.get('groups')}); });
	}

	// found, {feature: [its zones]}, and areas, {feature: {zone: ha}}, of the evaluated FEATURES of zonesIn (those of the same name numbered from the second one, as
	// numbered), codes, those of any feature, and names, those of the features in their order if some was numbered, or null
	function zonesFound(features) {
		var found = {}, areas = {}, codes = [], names = [], again = false;
		features.forEach(function (f) {
			var ha = {}, mine = (f.properties.zones || []).map(function (g) {
				var z = Math.round(Number(g.zone));
				ha[z] = g.sum;
				return z;
			});
			var name = String(f.properties.name), k = 1;
			while (found[name]) name = String(f.properties.name) + ' (' + (++k) + ')';
			again = again || k > 1;
			names.push(name);
			found[name] = mine;
			areas[name] = ha;
			codes = codes.concat(mine);
		});
		return {found: found, areas: areas, codes: uniqueSorted(codes), names: again ? names : null};
	}

	// services._named: REGIONS with the NAMES, in their order
	function renamed(regions, names) {
		var all = regions.toList(names.length);
		return ee.FeatureCollection(ee.List.sequence(0, names.length - 1).map(function (i) {
			return ee.Feature(all.get(i)).set('name', ee.List(names).get(i));
		}));
	}

	// Rows of seriesBins of seasonalBins with their part and year (services._seasonal_rows)
	// (LEFT: partialStarts, the steps without a value; with their spec S, nor those whose sum has not all its images:
	// markPartial)
	function withParts(rows, sbins, left, s) {
		var partYear = {};
		sbins.forEach(function (b) { partYear[b[2]] = [b[0], b[1]]; });
		if (s) {
			rows = markPartial(s, rows, sbins.map(function (b) { return [b[2], b[3]]; }),
				Object.keys(left || {}).map(function (a) { return [a]; }), true);
		}
		rows.forEach(function (r) {
			r.part = partYear[r.date][0];
			r.year = partYear[r.date][1];
			if (left && left[r.date]) r.value = null;
		});
		return rows;
	}

	// The ROWS of a series with the features of the same name numbered from the second one, as services.compare_series
	function numbered(rows) {
		var seen = {};
		return rows.map(function (r) {
			var k = JSON.stringify([r.region, r.date]);
			seen[k] = (seen[k] || 0) + 1;
			if (seen[k] > 1) r.region = r.region + ' (' + seen[k] + ')';
			return r;
		});
	}

	// trends.profile
	function profile(reference, other) {
		function none(v) { return v === null || v === undefined; }
		function covers(rows) {
			var acc = {};
			rows.forEach(function (r) {
				var k = JSON.stringify([r.region, r.part]);
				if (!none(r.value) && !none(r.coverage)) (acc[k] = acc[k] || []).push(r.coverage);
			});
			return function (k) {
				return acc[k] ? acc[k].reduce(function (a, b) { return a + b; }, 0) / acc[k].length : null;
			};
		}
		var seen = reference.concat(other).some(function (r) { return r.coverage !== undefined; }) ? [covers(reference),
			covers(other)] : null;
		function means(rows) {
			var acc = {};
			rows.forEach(function (r) {
				if (r.value === null || r.value === undefined) return;
				var k = JSON.stringify([r.region, r.part]);
				(acc[k] = acc[k] || []).push(r.value);
			});
			var out = {};
			for (var k in acc) {
				var n = acc[k].length, mean = acc[k].reduce(function (a, b) { return a + b; }, 0) / n;
				var squares = acc[k].reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0);
				out[k] = [mean, n, n > 1 ? Math.sqrt(squares / (n - 1)) : null];  // of the sample, from two years on
			}
			return out;
		}
		var ref = means(reference), oth = means(other);
		var keys = {};
		reference.concat(other).forEach(function (r) { keys[JSON.stringify([r.region, r.part])] = [r.region, r.part]; });
		var out = Object.keys(keys).map(function (k) {
			var a = ref[k] || [null, 0, null], b = oth[k] || [null, 0, null];
			var row = {region: keys[k][0], part: keys[k][1], reference: a[0], other: b[0],
				difference: a[0] === null || b[0] === null ? null : b[0] - a[0],
				std_reference: a[2], std_other: b[2], n_reference: a[1], n_other: b[1]};
			if (seen) {
				row.coverage_reference = seen[0](k);
				row.coverage_other = seen[1](k);
			}
			return row;
		});
		return out.sort(compareRegionPart);
	}

	// The comparison image of services._comparison: bands difference (other - reference), reference and other
	function comparisonImage(ref, other, region) {
		checkDates(ref, 'comparisons of periods');
		ref = wholePeriod(ref, ref.temporal || 'period');  // without the incomplete totals
		other = wholePeriod(other, other.temporal || 'period');
		var a = image(ref, region);
		var b = image(other, region);
		return ee.Image.cat([b.subtract(a), a, b]).rename(['difference', 'reference', 'other']);
	}

	// services._z_comparison: the standardized anomaly (z) of each pixel: the metric of each year of the other period
	// (in its season), their mean, minus the mean of those of the years of the reference period, divided by their
	// sample standard deviation (that of Earth Engine, of the population, x sqrt(n / (n - 1)), n the years with a value
	// on the pixel), masked where it is 0 or the pixel has fewer than ZMIN_YEARS years; bands Z_BANDS. services._z_check: at least ZMIN_YEARS years in
	// the reference, and no temporal (the years make it)
	var Z_BANDS = ['z', 'difference', 'reference', 'reference_std', 'other', 'p_value'];
	var ZMIN_YEARS = 3;  // anomalies.MIN_YEARS
	var DETREND_MIN_YEARS = 4;  // trends.DETREND_MIN_YEARS
	function checkZ(ref, detrend, other) {
		var min = detrend ? Math.max(ZMIN_YEARS, DETREND_MIN_YEARS) : ZMIN_YEARS;
		if ((ref.temporal || 'period') !== 'period') {
			throw new Error('z compares the other period with the variation between the years of the reference: each ' +
				'period is aggregated by years (temporal annual) already; give no temporal');
		}
		var years = Number(String(ref.period[1]).slice(0, 4)) - Number(String(ref.period[0]).slice(0, 4)) + 1;
		if (!(years >= min)) {
			throw new Error('z needs a reference period of at least ' + min + ' years (its standard deviation ' +
				'between years), not ' + ref.period[0] + ' / ' + ref.period[1]);
		}
		// services._z_check: the line of the reference years is carried to new years, not to years inside it
		if (detrend && other && other[0] && other[1] && String(other[0]) <= String(ref.period[1]) &&
			String(other[1]) >= String(ref.period[0])) {
			throw new Error('detrend compares the other period with the line of the reference years carried to it: the ' +
				'other period (' + other[0] + ' / ' + other[1] + ') must not overlap the reference (' + ref.period[0] +
				' / ' + ref.period[1] + ')');
		}
	}
	function zComparisonImage(ref, other, region, detrend) {
		checkZ(ref, detrend, other.period);
		checkDates(ref, 'comparisons of periods');
		var asked = ref.period;
		ref = wholePeriod(ref, 'annual');  // without the incomplete totals
		var least = detrend ? Math.max(ZMIN_YEARS, DETREND_MIN_YEARS) : ZMIN_YEARS;
		other = wholePeriod(other, 'annual');
		var years = windows(ref.period, ref.season);
		if (years.length < least) {  // without the seasons cut: the map would have no pixel
			throw new Error('z needs a reference period of at least ' + least + ' whole ' +
				(ref.season && ref.season.length ? 'seasons' : 'years') + ', and ' + asked[0] + ' to ' + asked[1] + ' has ' +
				years.length + ': choose a longer one');
		}
		if (detrend) {  // the line of the years of the reference (trends.detrended_z)
			return detrendedZ(yearlyCollection(ref, region, 'annual', 0, ref.metric),
				yearlyCollection(other, region, 'annual', 0, ref.metric), years[0][0], years.length - 2).rename(Z_BANDS);
		}
		function annual(s, interannual) {
			var c = JSON.parse(JSON.stringify(s));
			c.temporal = 'annual';
			c.interannual = interannual;
			return c;
		}
		var a = image(annual(ref, 'mean'), region);
		var sd = image(annual(ref, 'std'), region);
		var n = image(annual(ref, 'count'), region);
		var b = image(annual(other, 'mean'), region);
		var k = image(annual(other, 'count'), region);
		sd = sd.multiply(n.divide(n.subtract(1)).sqrt());  // population -> sample
		sd = sd.updateMask(sd.gt(0).and(n.gte(ZMIN_YEARS)));
		var diff = b.subtract(a);
		// the p-value of the difference of the means: Student's t, n - 1 degrees of freedom (services._z_comparison)
		var t = diff.divide(sd.multiply(k.pow(-1).add(n.pow(-1)).sqrt()));
		var p = studentPImage(t, n.subtract(1).round(), years.length - 1);
		return ee.Image.cat([diff.divide(sd), diff, a, sd, b, p]).rename(Z_BANDS);
	}

	// trends.detrended_z: the z of the other period against the least-squares line of the years of the reference (its
	// prediction for the mean year of the other period, the residual standard deviation, n - 2 degrees of freedom)
	function detrendedZ(ref, other, t0, maxDf) {
		var s = ee.ImageCollection(ref.map(function (img) {
			var t = img.select('t').toDouble().subtract(t0), y = img.select('value').toDouble();
			return ee.Image.cat([t.multiply(0).add(1), t, y, t.multiply(t), t.multiply(y), y.multiply(y)])
				.rename(['n', 'st', 'sy', 'stt', 'sty', 'syy']).updateMask(y.mask());
		})).sum();
		var n = s.select('n'), tbar = s.select('st').divide(n), ybar = s.select('sy').divide(n);
		var sxx = s.select('stt').subtract(s.select('st').multiply(tbar));
		var sxy = s.select('sty').subtract(s.select('st').multiply(ybar));
		var syy = s.select('syy').subtract(s.select('sy').multiply(ybar));
		var slope = sxy.divide(sxx);
		var sse = syy.subtract(slope.multiply(sxy));
		var exact = sse.lte(s.select('syy').multiply(1e-10));  // a line through every value: rounding is left
		var sd = sse.max(0).divide(n.subtract(2)).sqrt();
		sd = sd.updateMask(exact.not().and(n.gte(DETREND_MIN_YEARS)));
		var oth = ee.ImageCollection(other.map(function (img) {
			return ee.Image.cat([img.select('t').toDouble().subtract(t0), img.select('value').toDouble()])
				.rename(['t', 'value']).updateMask(img.select('value').mask());
		}));
		var k = oth.select('value').count().toDouble(), mean = oth.mean();
		var to = mean.select('t'), b = mean.select('value');
		var pred = ybar.add(slope.multiply(to.subtract(tbar)));
		var diff = b.subtract(pred);
		var se = sd.multiply(k.pow(-1).add(n.pow(-1)).add(to.subtract(tbar).pow(2).divide(sxx)).sqrt());
		var p = studentPImage(diff.divide(se), n.subtract(2).round(), maxDf);
		return ee.Image.cat([diff.divide(sd), diff, pred, sd, b, p]).updateMask(n.gte(DETREND_MIN_YEARS));
	}

	// trends._student_terms: the coefficients of the series in cos^2 of the two-sided Student's t of DF degrees of
	// freedom (Abramowitz & Stegun 1972, 26.7.3-4)
	function studentTerms(df) {
		var out = [1], c = 1, odd = df % 2 === 1, last = odd ? Math.floor((df - 1) / 2) : df / 2, j;
		for (j = 1; j < last; j++) {
			c *= odd ? (2 * j) / (2 * j + 1) : (2 * j - 1) / (2 * j);
			out.push(c);
		}
		return out;
	}
	// trends.student_p: the two-sided p-value of T for Student's t with DF (an integer >= 1) degrees of freedom
	function studentP(t, df) {
		var th = Math.atan(Math.abs(t) / Math.sqrt(df)), c2 = Math.pow(Math.cos(th), 2), terms = studentTerms(df);
		var series = 0, j, a;
		for (j = terms.length - 1; j >= 0; j--) series = series * c2 + terms[j];
		if (df % 2) a = df === 1 ? 2 / Math.PI * th : 2 / Math.PI * (th + Math.sin(th) * Math.cos(th) * series);
		else a = Math.sin(th) * series;
		return Math.min(1, Math.max(0, 1 - a));
	}
	// trends.student_t: the |t| whose two-sided p-value with DF degrees of freedom is P (bisection)
	function studentT(p, df) {
		var lo = 0, hi = 1, i, mid;
		while (studentP(hi, df) > p && hi < 1e6) hi *= 2;
		for (i = 0; i < 100; i++) {
			mid = (lo + hi) / 2;
			if (studentP(mid, df) > p) lo = mid; else hi = mid;
		}
		return hi;
	}
	// trends.z_threshold: the |z| that a pixel with N years of reference and K of the other period needs to pass P_STAR
	// (with LEVER, detrendLever: the map without the trend of the reference, n - 2 degrees of freedom)
	function zThreshold(pStar, n, k, lever) {
		var detrend = lever !== undefined && lever !== null;
		if (!pStar || k < 1 || n < (detrend ? DETREND_MIN_YEARS : 2)) return null;
		if (detrend) return studentT(pStar, n - 2) * Math.sqrt(1 / k + 1 / n + lever);
		return studentT(pStar, n - 1) * Math.sqrt(1 / k + 1 / n);
	}
	// trends.detrend_lever: (mean of OTHER - mean of REF)^2 / Sxx of the years REF
	function detrendLever(ref, other) {
		function mean(a) { return a.reduce(function (x, y) { return x + y; }, 0) / a.length; }
		var m = mean(ref), sxx = ref.reduce(function (x, y) { return x + (y - m) * (y - m); }, 0);
		return Math.pow(mean(other) - m, 2) / sxx;
	}
	// services._z_star: the years of the reference spec REF and of the other period OTHER (in its season), and z_star
	// LEFT: the first days of the years left out of each period (comparedGaps)
	function zStar(info, ref, other, detrend, left) {
		function first(w) { return w[0]; }
		function kept(i) { return function (w) { return !left || left[i].indexOf(iso(w[1])) < 0; }; }
		var n = windows(ref.period, ref.season).filter(kept(0)).map(first);
		var k = windows(other, ref.season).filter(kept(1)).map(first);
		info.years = [n.length, k.length];
		info.z_star = zThreshold(info.p_star, n.length, k.length, detrend ? detrendLever(n, k) : null);
		return info;
	}
	// trends.student_p_image: studentP of the image T with the degrees of freedom of the image DF (2 to MAX_DF)
	function studentPImage(t, df, maxDf) {
		var th = t.abs().divide(df.sqrt()).atan();
		var c2 = th.cos().pow(2), sin = th.sin(), cos = th.cos(), p = null, d, j;
		for (d = 2; d <= maxDf; d++) {
			var terms = studentTerms(d), series = ee.Image.constant(0);
			for (j = terms.length - 1; j >= 0; j--) series = series.multiply(c2).add(terms[j]);
			var a = d % 2 ? th.add(sin.multiply(cos).multiply(series)).multiply(2 / Math.PI) : sin.multiply(series);
			var pd = ee.Image.constant(1).subtract(a).max(0).min(1);
			// unmasked to begin with: where() does not unmask the pixels of its image (those of the other DF)
			p = (p === null ? ee.Image.constant(1) : p).where(df.eq(d), pd);
		}
		if (p === null) return t.multiply(0).updateMask(0).rename('p_value');
		return p.updateMask(t.mask()).updateMask(df.gte(2).and(df.lte(maxDf))).rename('p_value');
	}

	// gee/build.py: the module recovery begins here, a file of its own in the app that is published (Earth Engine takes files of
	// 512 KiB at most). Its functions compute without Earth Engine nor the catalog: no ee nor CATALOG until its end

	// STL (stl.py): the seasonal-trend decomposition by loess of Cleveland et al. (1990), as the Fortran of the
	// authors and statsmodels, on a series without missing values ----------------------------------------------------

	// stl._est: [value, ok], the loess value at XS (1-based) of Y (N values) from its points NLEFT..NRIGHT (1-based)
	function stlEst(y, n, length, ideg, xs, nleft, nright, userw, rw) {
		var rng = n - 1, h = Math.max(xs - nleft, nright - xs), j, a = 0, w = [];
		if (length > n) h += Math.floor((length - n) / 2);
		for (j = nleft; j <= nright; j++) {
			var r = Math.abs(j - xs), v = 0;
			if (r <= 0.999 * h) v = h > 0 && r > 0.001 * h ? Math.pow(1 - Math.pow(r / h, 3), 3) : 1;
			if (userw) v *= rw[j - 1];
			w.push(v);
			a += v;
		}
		if (a <= 0) return [0, false];
		for (j = 0; j < w.length; j++) w[j] /= a;
		if (h > 0 && ideg > 0) {
			var m = 0, c = 0;
			for (j = 0; j < w.length; j++) m += w[j] * (nleft + j);
			for (j = 0; j < w.length; j++) c += w[j] * Math.pow(nleft + j - m, 2);
			if (Math.sqrt(c) > 0.001 * rng) {
				for (j = 0; j < w.length; j++) w[j] *= (xs - m) / c * (nleft + j - m) + 1;
			}
		}
		var out = 0;
		for (j = 0; j < w.length; j++) out += w[j] * y[nleft - 1 + j];
		return [out, true];
	}

	// stl._ess: the loess smoothing of every point of Y (window of LENGTH points, degree IDEG, robustness weights RW
	// if USERW): a value that cannot be computed keeps that of Y
	function stlEss(y, length, ideg, userw, rw) {
		var n = y.length, out = [];
		if (n < 2) return y.slice();
		for (var i = 1; i <= n; i++) {
			var nleft = 1, width = n;
			if (length < n) {
				nleft = Math.min(Math.max(i - Math.floor((length + 1) / 2) + 1, 1), n - length + 1);
				width = length;
			}
			var h = Math.max(i - nleft, nleft + width - 1 - i), a = 0, w = [], k;
			if (length > n) h += Math.floor((length - n) / 2);
			for (k = 0; k < width; k++) {
				var r = Math.abs(nleft + k - i);
				var v = r <= 0.001 * h ? 1 : r <= 0.999 * h ? Math.pow(1 - Math.pow(r / h, 3), 3) : 0;
				if (userw) v *= rw[nleft + k - 1];
				w.push(v);
				a += v;
			}
			if (!(a > 0)) {
				out.push(y[i - 1]);
				continue;
			}
			for (k = 0; k < width; k++) w[k] /= a;
			if (ideg > 0) {
				var m = 0, c = 0;
				for (k = 0; k < width; k++) m += w[k] * (nleft + k);
				for (k = 0; k < width; k++) c += w[k] * Math.pow(nleft + k - m, 2);
				if (h > 0 && Math.sqrt(c) > 0.001 * (n - 1)) {
					var b = (i - m) / c;
					for (k = 0; k < width; k++) w[k] *= b * (nleft + k - m) + 1;
				}
			}
			var s = 0;
			for (k = 0; k < width; k++) s += w[k] * y[nleft + k - 1];
			out.push(s);
		}
		return out;
	}

	// stl._ma: the moving average of LENGTH points of X
	function stlMa(x, length) {
		var c = [0], out = [];
		for (var i = 0; i < x.length; i++) c.push(c[i] + x[i]);
		for (i = length; i < c.length; i++) out.push((c[i] - c[i - length]) / length);
		return out;
	}

	// stl._ss: the smoothing of the cycle-subseries of Y, each extended by one value at each end
	function stlSs(y, period, ns, isdeg, userw, rw) {
		var n = y.length, season = [];
		for (var j = 0; j < period; j++) {
			var sub = [], w = [], i;
			for (i = j; i < n; i += period) {
				sub.push(y[i]);
				w.push(userw ? rw[i] : 1);
			}
			var k = sub.length, smooth = stlEss(sub, ns, isdeg, userw, w);
			var first = stlEst(sub, k, ns, isdeg, 0, 1, Math.min(ns, k), userw, w);
			var end = stlEst(sub, k, ns, isdeg, k + 1, Math.max(1, k - ns + 1), k, userw, w);
			smooth = [first[1] ? first[0] : smooth[0]].concat(smooth, [end[1] ? end[0] : smooth[k - 1]]);
			for (i = 0; i < smooth.length; i++) season[j + i * period] = smooth[i];
		}
		return season;
	}

	// stl._robustness: the bisquare robustness weights of the residuals of FIT
	function stlRobustness(y, fit) {
		var r = y.map(function (v, i) { return Math.abs(v - fit[i]); });
		var s = r.slice().sort(function (a, b) { return a - b; }), n = r.length;
		var m1 = Math.floor(n / 2) + 1, m2 = n - m1 + 1, cmad = 3 * (s[m1 - 1] + s[m2 - 1]);
		return r.map(function (v) {
			return v <= 0.001 * cmad ? 1 : v <= 0.999 * cmad ? Math.pow(1 - Math.pow(v / cmad, 2), 2) : 0;
		});
	}

	// stl.stl: {seasonal, trend, residual} of the series Y with PERIOD values per cycle; SEASONAL (7), TREND and
	// LOW_PASS: the odd lengths of the loess windows; ROBUST: 2 inner and 15 outer iterations (else 5 and none)
	function stl(y, period, seasonal, trend, lowPass, robust, inner, outer) {
		var n = y.length;
		if (period < 2 || n < 2 * period) {
			throw new Error('STL needs a period of at least 2 and two cycles of values: ' + n + ' values, period ' + period);
		}
		if (y.some(function (v) { return v === null || !isFinite(v); })) {
			throw new Error('STL needs a series without missing values: fill its gaps first');
		}
		function odd(v) {
			v = Math.ceil(v);
			return v % 2 === 0 ? v + 1 : v;
		}
		seasonal = odd(Math.max(3, seasonal || 7));
		trend = odd(trend ? trend : 1.5 * period / (1 - 1.5 / seasonal));
		lowPass = odd(lowPass ? lowPass : period + 1);
		inner = inner !== null && inner !== undefined ? inner : robust ? 2 : 5;
		outer = outer !== null && outer !== undefined ? outer : robust ? 15 : 0;
		var rw = y.map(function () { return 1; }), season = rw.map(function () { return 0; }), tr = season.slice();
		var userw = false;
		function minus(a, b) { return a.map(function (v, i) { return v - b[i]; }); }
		for (var k = 0; k <= outer; k++) {
			for (var i = 0; i < inner; i++) {
				var c = stlSs(minus(y, tr), period, seasonal, 1, userw, rw);
				var low = stlEss(stlMa(stlMa(stlMa(c, period), period), 3), lowPass, 1, false, null);
				season = minus(c.slice(period, period + n), low);
				tr = stlEss(minus(y, season), trend, 1, userw, rw);
			}
			if (k === outer) break;
			rw = stlRobustness(y, season.map(function (v, j) { return v + tr[j]; }));
			userw = true;
		}
		return {seasonal: season, trend: tr, residual: y.map(function (v, j) { return v - season[j] - tr[j]; })};
	}

	// Recovery after a disturbance (recovery.py): the metrics of Marcos et al. (2023) of a time series, its anomalies,
	// trends and seasonal amplitude; the app computes the series (series) and these metrics in the browser -------------

	var STEPS_PER_YEAR = {monthly: 12, '16-day': 23, annual: 1};
	var REFERENCE_YEARS = 3;
	var EQUILIBRIUM = 0.05;
	// services.RECOVERY_COLUMNS
	var RECOVERY_COLUMNS = ['series', 'region', 'direction', 'n_reference', 'reference_median', 'reference_mad', 'S95', 'minimum_effect',
		'impact', 'impact_pct', 'impact_mad', 'tINF', 'DIT_years', 'tREF', 'RRT_years', 'tEQ', 'RET_years', 'recovered_pct',
		'z_min_first_year', 'z_max_first_year', 'steps_abs_z_over_2_after', 'sen_before', 'p_before',
		'sen_after', 'p_after', 'amplitude_before', 'amplitude_after', 'gaps'];

	// The standardized anomalies (z) of a time series and their episodes (monitoreo.anomalies) -----------------------
	var ANOMALY_STEPS = ['daily', 'monthly', '16-day', 'annual'];
	var ANOMALY_THRESHOLD = 1.5, ANOMALY_MIN_YEARS = 3, ANOMALY_DAY_WINDOW = 7, ANOMALY_FEW_YEARS = 10;
	var ANOMALY_GAP_DAYS = {daily: 3, monthly: 45, '16-day': 24, annual: 400};
	var ANOMALY_COLUMNS = ['region', 'date', 'value', 'reference_mean', 'reference_std', 'reference_n', 'z', 'p_value',
		'in_reference', 'coverage'];
	var EPISODE_COLUMNS = ['region', 'sign', 'start', 'end', 'steps', 'peak', 'intensity', 'mean_z'];

	// anomalies.reference_days: the first and the last day (YYYY-MM-DD) of a REFERENCE period of two dates or two years
	// (2001 and 2020: from 2001-01-01 to 2020-12-31); an Error, with what was given, if it is neither
	function referenceDays(reference) {
		var given = Array.isArray(reference) ? reference : [reference];
		var days = given.map(function (x, i) {
			x = String(x).trim();
			return /^\d{4}$/.test(x) && Number(x) ? x + (i ? '-12-31' : '-01-01') : x;
		});
		if (days.length !== 2 || !days.every(isDate)) {
			throw new Error('reference is the reference period, [first day, last day] (YYYY-MM-DD) or two years, not ' +
				given.map(function (x) { return '"' + x + '"'; }).join(', '));
		}
		return days;
	}

	// anomalies.check: [step, reference [first, last] (YYYY-MM-DD), threshold, min_years]; REFERENCE null or empty: the
	// whole period START to END; one that begins before START needs the series from its first day (anomalyStart)
	function anomalyCheck(step, start, end, reference, threshold, minYears) {
		if (ANOMALY_STEPS.indexOf(step) < 0) {
			throw new Error('step of the anomalies: ' + ANOMALY_STEPS.join(', ') + ', not ' + step);
		}
		if (!isDate(start) || !isDate(end)) throw new Error('give the period: start and end, YYYY-MM-DD');
		var ref;
		if (reference === null || reference === undefined) {
			ref = [start, end];
		} else {
			ref = referenceDays(reference);
			if (ref[0] > ref[1]) throw new Error('reference: its first day is after its last day');
			if (ref[1] > end) {
				throw new Error('the reference period ' + ref[0] + ' / ' + ref[1] + ' must end inside the period ' + start +
					' / ' + end + ', as the series must cover it: give an end of ' + ref[1] + ' or later');
			}
		}
		threshold = threshold === null || threshold === undefined ? ANOMALY_THRESHOLD :
			Number(String(threshold).replace(',', '.'));
		if (!(threshold > 0) || !isFinite(threshold)) {
			throw new Error('threshold is the |z| of an anomalous step, a number above 0, not ' + threshold);
		}
		minYears = minYears === null || minYears === undefined ? ANOMALY_MIN_YEARS : Math.trunc(Number(minYears)) || 0;
		if (minYears < 2) throw new Error('min_years: at least 2 reference years (a standard deviation needs two values)');
		if (Number(ref[1].slice(0, 4)) - Number(ref[0].slice(0, 4)) + 1 < minYears) {
			throw new Error('the reference period ' + ref[0] + ' / ' + ref[1] + ' has fewer than ' + minYears +
				' years (min_years): give a longer one');
		}
		return [step, ref, threshold, minYears];
	}

	function anomalyPart(day, step, wins, season) {
		return step === 'annual' ? 0 : partOf(day, step, wins || [], season);
	}

	function finite(v) {
		return v !== null && v !== undefined && isFinite(Number(v));
	}

	// anomalies._daily_reference: {'MM-DD': [[year, value]]}, the values of the reference within ANOMALY_DAY_WINDOW days
	// of each calendar day of PARTS
	function dailyReference(pts, first, last, parts) {
		var vals = pts.filter(function (p) { return p[2] >= first && p[2] <= last && finite(p[1]); });
		var out = {};
		Object.keys(parts).forEach(function (k) {
			var m = Number(k.slice(0, 2)), dd = Number(k.slice(3));
			out[k] = [];
			vals.forEach(function (p) {
				var d = p[0], best = null;
				[-1, 0, 1].forEach(function (dy) {
					var y = d.getUTCFullYear() + dy;
					var c = dd > daysInMonth(y, m) ? ymd(y, m, 28) : ymd(y, m, dd);  // 29 February of a common year: 28
					var gap = Math.abs(Math.round((d - c) / 864e5));
					best = best === null ? gap : Math.min(best, gap);
				});
				if (best <= ANOMALY_DAY_WINDOW) out[k].push([d.getUTCFullYear(), Number(p[1])]);
			});
		});
		return out;
	}

	// anomalies._episodes: the runs of consecutive ROWS with z at or beyond THRESHOLD of the same sign
	function anomalyEpisodes(rows, threshold, step) {
		var out = [], run = [], sign = null, last = null;
		function close() {
			if (!run.length) return;
			var zs = run.map(function (r) { return r.z; });
			var sum = zs.reduce(function (a, b) { return a + b; }, 0);
			var peak = sign === 'negative' ? Math.min.apply(null, zs) : Math.max.apply(null, zs);
			out.push({sign: sign, start: run[0].date, end: run[run.length - 1].date, steps: run.length,
				peak: pyRound(peak, 3), intensity: pyRound(sum, 3), mean_z: pyRound(sum / zs.length, 3)});
		}
		rows.forEach(function (r) {
			if (step === 'daily' && r.z === null) return;  // a cloudy day does not end an episode: a gap does
			var z = r.z;
			var s = z === null ? null : z <= -threshold ? 'negative' : z >= threshold ? 'positive' : null;
			var day = date(r.date);
			var gap = last !== null && Math.round((day - last) / 864e5) > (ANOMALY_GAP_DAYS[step] || 45);
			last = day;
			if (s !== sign || s === null || gap) {
				close();
				run = [];
			}
			sign = s;
			if (s !== null) run.push(r);
		});
		close();
		return out;
	}

	// anomalies.episode_map: the arguments of the map of the standardized anomaly on each pixel of the EPISODE (of STEP)
	// against the years of REFERENCE ([first, last]): {start, end, other_start, other_end, season (null: the whole
	// year), z}, for the comparison of periods with z; null for an episode across the new year or a reference of less
	// than ANOMALY_MIN_YEARS years
	function episodeMap(episode, step, reference, season) {
		var first = date(episode.start), last = date(episode.end), days = null;
		var r0 = date(reference[0]), r1 = date(reference[1]);
		function md(y, x) {  // MM-DD in the year Y (29 February: the 28th in common years)
			var m = Number(x.slice(0, 2));
			return ymd(y, m, Math.min(Number(x.slice(3, 5)), daysInMonth(y, m)));
		}
		if (r1.getUTCFullYear() - r0.getUTCFullYear() + 1 < ANOMALY_MIN_YEARS) return null;
		var ref = [iso(r0), iso(r1)], other = [first.getUTCFullYear() + '-01-01', last.getUTCFullYear() + '-12-31'];
		if (step === 'annual') {
			days = season ? [season[0], season[1]] : null;
			if (season && md(2001, season[1]) < md(2001, season[0])) {  // across the new year: the seasons of its years
				var started = function (d) {  // the year in which the season of a day started
					return d >= md(d.getUTCFullYear(), season[0]) ? d.getUTCFullYear() : d.getUTCFullYear() - 1;
				};
				var y0 = r0.getUTCFullYear() + (md(r0.getUTCFullYear(), season[0]) >= r0 ? 0 : 1), y1 = started(r1);
				if (y1 - y0 + 1 < ANOMALY_MIN_YEARS) return null;  // the whole seasons that start within the reference
				other = [iso(first), iso(md(started(last) + 1, season[1]))];
				ref = [iso(md(y0, season[0])), iso(md(y1 + 1, season[1]))];
			}
		} else {
			if (step === 'monthly') last = ymd(last.getUTCFullYear(), last.getUTCMonth() + 1,
				daysInMonth(last.getUTCFullYear(), last.getUTCMonth() + 1));
			else if (step === '16-day') last = minDate(addDays(last, 15), ymd(last.getUTCFullYear(), 12, 31));
			if (season && md(2001, season[1]) >= md(2001, season[0])) {  // within the season of the series
				first = maxDate(first, md(first.getUTCFullYear(), season[0]));
				last = minDate(last, md(last.getUTCFullYear(), season[1]));
			}
			if (first.getUTCFullYear() !== last.getUTCFullYear()) return null;
			days = [iso(first).slice(5), iso(last).slice(5)];
			if (days[0] === '01-01' && days[1] === '12-31') days = null;
		}
		return {start: ref[0], end: ref[1], other_start: other[0], other_end: other[1], season: days, z: true};
	}

	// anomalies.of_series: the anomalies of the series ROWS of one feature ([{date, value}]) against the REFERENCE
	// [first, last]: {rows: [{date, value, part, reference_mean, reference_std, reference_n, z}], episodes, summary}
	function anomalyOfSeries(rows, step, reference, threshold, minYears, wins, season) {
		threshold = threshold === undefined || threshold === null ? ANOMALY_THRESHOLD : threshold;
		minYears = minYears || ANOMALY_MIN_YEARS;
		var pts = rows.map(function (r) {
			var d = date(String(r.date).slice(0, 10));
			return [d, r.value, iso(d), r.coverage === undefined ? null : r.coverage, r.low_coverage];
		}).sort(function (a, b) { return a[0] - b[0]; });
		var first = reference[0], last = reference[1], ref = {}, k;
		if (step === 'daily') {
			var parts = {};
			pts.forEach(function (p) { parts[anomalyPart(p[0], step, wins, season)] = true; });
			ref = dailyReference(pts, first, last, parts);
		} else {
			pts.forEach(function (p) {
				if (p[2] >= first && p[2] <= last && finite(p[1])) {
					k = anomalyPart(p[0], step, wins, season);
					(ref[k] = ref[k] || []).push(Number(p[1]));
				}
			});
		}
		var stats = {}, values = {};
		Object.keys(ref).forEach(function (key) {
			var vals = ref[key], years;
			if (step === 'daily') {
				var ys = {};
				vals.forEach(function (v) { ys[v[0]] = true; });
				years = Object.keys(ys).length;
				vals = vals.map(function (v) { return v[1]; });
			} else {
				years = vals.length;
			}
			if (years >= minYears && vals.length >= 2) {
				var mean = vals.reduce(function (a, b) { return a + b; }, 0) / vals.length;
				var ss = vals.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0);
				stats[key] = [mean, Math.sqrt(ss / (vals.length - 1)), vals.length];
				values[key] = vals;
			}
		});
		var out = pts.map(function (p) {
			var part = anomalyPart(p[0], step, wins, season);
			var st = stats[part] || [null, null, (ref[part] || []).length];
			var z = finite(p[1]) && st[0] !== null && st[1] > 0 ? (Number(p[1]) - st[0]) / st[1] : null;
			var inside = p[2] >= first && p[2] <= last;
			var pv = z !== null && step !== 'daily' ? anomalyPValue(Number(p[1]), values[part], inside) : null;
			var row = {date: p[2], value: p[1], part: part, reference_mean: st[0], reference_std: st[1], reference_n: st[2],
				z: z, p_value: pv, in_reference: inside, coverage: p[3]};
			if (p[4]) row.low_coverage = 1;
			return row;
		});
		var episodes = anomalyEpisodes(out, threshold, step);
		var neg = episodes.filter(function (e) { return e.sign === 'negative'; });
		var withZ = out.filter(function (r) { return r.z !== null; });
		var mostIntense = null;
		episodes.forEach(function (e) {
			if (mostIntense === null || Math.abs(e.intensity) > Math.abs(mostIntense.intensity)) mostIntense = e;
		});
		return {rows: out, episodes: episodes, summary: {steps: out.length, steps_with_z: withZ.length,
			negative_steps: withZ.filter(function (r) { return r.z <= -threshold; }).length,
			positive_steps: withZ.filter(function (r) { return r.z >= threshold; }).length,
			episodes: episodes.length, negative_episodes: neg.length, positive_episodes: episodes.length - neg.length,
			longest_steps: episodes.reduce(function (a, e) { return Math.max(a, e.steps); }, 0),
			most_intense: mostIntense ? mostIntense.start : null,
			reference_n_min: withZ.length ? Math.min.apply(null, withZ.map(function (r) { return r.reference_n; })) : null,
			reference_n_max: withZ.length ? Math.max.apply(null, withZ.map(function (r) { return r.reference_n; })) : null,
			steps_in_reference: withZ.filter(function (r) { return r.in_reference; }).length,
			false_alarm: withZ.length && step !== 'daily' ? pyRound(anomalyFalseAlarm(threshold,
				Math.min.apply(null, withZ.map(function (r) { return r.reference_n; }))), 4) : null}};
	}

	// The first day of the series of the anomalies of a period from START against REFERENCE ([first, last day]): that of
	// the reference when it begins before
	function anomalyStart(start, reference) {
		return reference[0] < start ? reference[0] : start;
	}

	// anomalies._first_day: the first day of the series of a period from START with SEASON
	function firstDay(start, season) {
		return iso(windows([start, (Number(start.slice(0, 4)) + 2) + '-12-31'], season)[0][1]);
	}

	// anomalies.extended: the text of the note of a REFERENCE that begins before START, or null, also if no day of SEASON
	// is between both (the first summer is the same)
	function anomalyExtended(start, reference, season) {
		if (reference[0] >= start || firstDay(reference[0], season) === firstDay(start, season)) return null;
		return 'the reference starts before the period (' + start + '), so the series starts ' +
			'on ' + reference[0] + ': its steps and episodes before the period are in the result too (in_reference says ' +
			'which steps are of the reference)';
	}

	// anomalies.strongest_first: the EPISODES (objects with an intensity) from that of the greatest intensity
	function strongestFirst(episodes) {
		return episodes.map(function (e, i) { return [e, i]; }).sort(function (a, b) {
			return Math.abs(b[0].intensity) - Math.abs(a[0].intensity) || a[1] - b[1];
		}).map(function (p) { return p[0]; });
	}

	// anomalies.p_value: the two-sided predictive t of VALUE against the values REFERENCE (leave-one-out if INSIDE)
	function anomalyPValue(value, reference, inside) {
		var vals = reference.slice();
		if (inside) {
			var i = vals.indexOf(value);
			if (i >= 0) vals.splice(i, 1);
		}
		var n = vals.length;
		if (n < 2) return null;
		var m = vals.reduce(function (a, b) { return a + b; }, 0) / n;
		var sd = Math.sqrt(vals.reduce(function (a, b) { return a + (b - m) * (b - m); }, 0) / (n - 1));
		if (!(sd > 0)) return null;
		return studentP((value - m) / (sd * Math.sqrt(1 + 1 / n)), n - 1);
	}

	// anomalies.false_alarm: the expected share of the steps outside a reference of N years with |z| >= THRESHOLD
	function anomalyFalseAlarm(threshold, n) {
		return studentP(threshold / Math.sqrt(1 + 1 / n), n - 1);
	}

	// anomalies.warnings_of: the warnings of the SUMMARY of each feature ({name: summary}) against REFERENCE [first, last]
	function anomalyWarnings(summary, step, threshold, reference) {
		var out = [], names = Object.keys(summary);
		var ns = names.map(function (k) { return summary[k].reference_n_min; }).filter(function (n) { return n; });
		if (!ns.length) return out;
		var n = Math.min.apply(null, ns);
		var years = step !== 'daily' ? n : Number(reference[1].slice(0, 4)) - Number(reference[0].slice(0, 4)) + 1;
		if (years < ANOMALY_FEW_YEARS) {
			if (step === 'daily') {
				out.push('the reference has ' + years + ' years (fewer than ' + ANOMALY_FEW_YEARS + '): the mean and the ' +
					'standard deviation of each day are unsure, and |z| reaches the threshold more often than without change');
			} else {
				out.push('the reference has ' + n + ' values of some part of the year (fewer than ' + ANOMALY_FEW_YEARS +
					' years): their mean and standard deviation are unsure, so that about ' +
					(100 * anomalyFalseAlarm(threshold, n)).toFixed(0) + ' % of the steps outside it reach |z| >= ' +
					String(threshold) + ' without any change (' + (100 * erfc(threshold / Math.SQRT2)).toFixed(0) +
					' % with many years); see p_value, and give a longer reference if you can');
			}
		}
		var bound = (n - 1) / Math.sqrt(n);
		var top = Math.max.apply(null, names.map(function (k) { return summary[k].reference_n_max || n; }));
		var topBound = (top - 1) / Math.sqrt(top);
		var onlyInside = names.every(function (k) { return summary[k].steps_in_reference === summary[k].steps_with_z; });
		var someInside = names.some(function (k) { return summary[k].steps_in_reference; });
		if (step !== 'daily' && someInside && (onlyInside || bound < threshold)) {
			var text = 'the steps inside the reference (' + reference[0] + ' / ' + reference[1] + ') are part of their ' +
				'own mean and standard deviation: with ' + n + ' years their |z| cannot exceed ' + bound.toFixed(2) +
				(top !== n ? ' (' + topBound.toFixed(2) + ' with ' + top + ' years)' : '');
			if (topBound < threshold) {
				text += ', below the threshold ' + String(threshold) + ', so that none of them can be anomalous';
			} else if (bound < threshold) {
				text += ', below the threshold ' + String(threshold) + ', so that those of the parts of the year with ' +
					'few years cannot be anomalous';
			}
			out.push(text + '; their p_value leaves each one out of the reference. Give a reference before the years ' +
				'you study (reference) to compare them with it');
		}
		return out;
	}

	// round of Python: X to N decimals, of its exact binary value, the ties to the even digit
	function pyRound(x, n) {
		if (x === null || x === undefined || !isFinite(x)) return x;
		var s = x.toFixed(n), exact = x.toFixed(Math.min(20, n + 16)), dot = exact.indexOf('.');
		if (/^50*$/.test(exact.slice(dot + n + 1))) {  // a tie: the even of the two
			var down = exact.slice(0, n ? dot + n + 1 : dot);
			if (Number(down.charAt(down.length - 1)) % 2 === 0) s = down;
		}
		return Number(s);
	}

	// np.percentile (linear interpolation) of XS at Q (0-100)
	function percentile(xs, q) {
		xs = xs.slice().sort(function (a, b) { return a - b; });
		var v = q / 100 * (xs.length - 1), lo = Math.floor(v), t = v - lo;
		if (lo + 1 >= xs.length) return xs[xs.length - 1];
		var a = xs[lo], d = xs[lo + 1] - a;
		return t >= 0.5 ? xs[lo + 1] - d * (1 - t) : a + d * t;
	}

	function meanOf(xs) {
		var s = 0;
		xs.forEach(function (v) { s += v; });
		return s / xs.length;
	}

	var RECOVERY_DIRECTIONS = ['decrease', 'increase'];  // recovery.DIRECTIONS

	// recovery.check: [step, event, reference years, equilibrium] checked, before Earth Engine; an Error if the step is
	// daily, the event is not a date inside the period START to END or there are not REFERENCE_YEARS before it (with a
	// SEASON, as many complete seasons)
	function recoveryCheck(step, event, start, end, referenceYears, equilibrium, season) {
		if (!STEPS_PER_YEAR.hasOwnProperty(step)) {
			throw new Error('the recovery metrics need a series of step monthly (the best), 16-day or annual, not ' + step);
		}
		if (season && season.length && step !== 'annual') {
			throw new Error('a season with a monthly or 16-day step leaves the rest of each year without values, which the ' +
				'recovery metrics would fill by interpolation: no season, or step annual with the season');
		}
		var ev = String(event).slice(0, 10), s = String(start).slice(0, 10), e = String(end).slice(0, 10);
		if (!isDate(ev)) {
			throw new Error('event: the date of the disturbance, YYYY-MM-DD, not ' + (event === null || event === undefined ?
				'None' : typeof event === 'string' ? "'" + event + "'" : String(event)));
		}
		referenceYears = referenceYears === undefined ? REFERENCE_YEARS : referenceYears;
		equilibrium = equilibrium === undefined ? EQUILIBRIUM : equilibrium;
		var r = typeof referenceYears === 'string' && /^\s*[-+]?\d+\s*$/.test(referenceYears) ? parseInt(referenceYears, 10) :
			typeof referenceYears === 'number' && isFinite(referenceYears) ? (referenceYears < 0 ? Math.ceil(referenceYears) :
				Math.floor(referenceYears)) : null;
		var q = typeof equilibrium === 'number' ? equilibrium : typeof equilibrium === 'string' &&
			/^\s*[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?\s*$/.test(equilibrium) ? Number(equilibrium) : null;
		if (r === null || q === null) {
			throw new Error('reference_years is a whole number of years and equilibrium a fraction (e.g. 0.05)');
		}
		if (r < 1 || !(q > 0 && q < 1)) {
			throw new Error('reference_years is at least 1, and equilibrium a fraction between 0 and 1 (e.g. 0.05)');
		}
		if (!(s < ev && ev <= e)) {
			throw new Error('event ' + ev + ' is not inside the period ' + s + ' to ' + e + ': the series has to cover the ' +
				'years before and after it');
		}
		var seasonal = season && season.length, first = referenceStart(ev, r, season, step);
		if (first < s) {
			throw new Error('the period starts ' + s + ': the reference needs the ' + r + ' ' + (seasonal ? 'seasons (' +
				season[0] + ' to ' + season[1] + ') before the event' : step === 'annual' ? 'whole years (' +
				Number(first.slice(0, 4)) + ' to ' + (Number(first.slice(0, 4)) + r - 1) + ') before the event' :
					'years before the event (' + first + ' to ' + ev + ')') +
				': start on ' + first + ' or before');
		}
		return [step, ev, r, q];
	}

	// recovery.add_years: the day D (YYYY-MM-DD) plus N years (29 February: 28 February in a common year)
	function addYears(d, n) {
		var y = Number(d.slice(0, 4)) + n, m = Number(d.slice(5, 7));
		return y + '-' + pad2(m) + '-' + pad2(Math.min(Number(d.slice(8, 10)), daysInMonth(y, m)));
	}

	// recovery.years_between
	function yearsBetween(a, b) {
		return pyRound(Math.round((date(b) - date(a)) / 864e5) / 365.25, 2);
	}

	// recovery.regular: [days, values, share of gaps] of ROWS ([{date, value}]) on the regular grid of STEP (the first
	// day of each month, the start of each 16 days from 1 January, 1 July of each year), the steps without value filled
	// by linear interpolation and, before the first or after the last value, with the nearest one
	function regular(rows, step) {
		var g = recoveryGrid(rows, step), vals = g[1].slice(), have = [], gaps = 0, k;
		if (!g[0].length) return [[], [], 1];
		vals.forEach(function (v, i) { if (v === null) gaps += 1; else have.push(i); });
		for (var j = 0; j + 1 < have.length; j++) {  // np.interp between the steps with a value
			var a = have[j], b = have[j + 1], slope = (vals[b] - vals[a]) / (b - a);
			for (k = a + 1; k < b; k++) vals[k] = slope * (k - a) + vals[a];
		}
		return [g[0], vals, gaps / vals.length];
	}

	// recovery._grid: [dates, values] of ROWS on the regular grid of STEP, null in the steps without a value
	function recoveryGrid(rows, step) {
		var pts = {}, lo = Infinity, hi = -Infinity;
		rows.forEach(function (r) {
			if (r.value === null || r.value === undefined || (typeof r.value === 'number' && isNaN(r.value))) return;
			var d = String(r.date).slice(0, 10), y = Number(d.slice(0, 4));
			var k = step === 'monthly' ? y * 12 + Number(d.slice(5, 7)) - 1 : step === '16-day' ?
				y * 23 + Math.floor((dayOfYear(date(d)) - 1) / 16) : y;
			(pts[k] = pts[k] || []).push(Number(r.value));
			lo = Math.min(lo, k);
			hi = Math.max(hi, k);
		});
		if (lo === Infinity) return [[], []];
		var keys = [], vals = [];
		for (var k = lo; k <= hi; k++) {
			keys.push(k);
			vals.push(pts[k] ? meanOf(pts[k]) : null);
		}
		var dates = keys.map(function (x) {
			if (step === 'monthly') return Math.floor(x / 12) + '-' + pad2(x % 12 + 1) + '-01';
			if (step === '16-day') return iso(addDays(date(Math.floor(x / 23) + '-01-01'), (x % 23) * 16));
			return x + '-07-01';
		});
		return [dates, vals];
	}

	// recovery.observed: {date of the regular grid of STEP: value} of the steps of ROWS with a value (not filled)
	function recoveryObserved(rows, step) {
		var g = recoveryGrid(rows, step), out = {};
		g[0].forEach(function (x, i) { if (g[1][i] !== null) out[x] = g[1][i]; });
		return out;
	}

	// recovery.gaps: the shares of gaps of A, B and of either, on the steps from the first to the last of both
	function recoveryGaps(rowsA, rowsB, step) {
		var a = recoveryObserved(rowsA, step), b = recoveryObserved(rowsB, step), every = {};
		recoveryGrid(rowsA, step)[0].concat(recoveryGrid(rowsB, step)[0]).forEach(function (x) { every[x] = true; });
		var keys = Object.keys(every), n = keys.length;
		if (!n) return {affected: 1, control: 1, union: 1};
		function share(f) { return pyRound(keys.filter(f).length / n, 3); }
		return {affected: share(function (x) { return !a.hasOwnProperty(x); }),
			control: share(function (x) { return !b.hasOwnProperty(x); }),
			union: share(function (x) { return !a.hasOwnProperty(x) || !b.hasOwnProperty(x); })};
	}

	// recovery.GAPS_APART and gaps_warning: the text of the warning of the gaps G of AFFECTED and CONTROL, or null
	var GAPS_APART = 0.1;
	function gapsWarning(g, affected, control) {
		if (!g || Math.abs(g.affected - g.control) <= GAPS_APART) return null;
		return 'the series of ' + affected + ' has ' + (100 * g.affected).toFixed(0) + ' % of gaps and that of its ' +
			'control ' + control + ' ' + (100 * g.control).toFixed(0) + ' %: their difference uses only the steps with a ' +
			'value in both, and fills the rest (' + (100 * g.union).toFixed(0) + ' %) by interpolation; gaps that differ ' +
			'so much (snow, clouds, a min_coverage that one area does not reach) make the control a weak reference of the ' +
			'same dates';
	}

	// recovery._rolling_median: the centred running median of WINDOW steps of X, with at least WINDOW // 2 values
	function rollingMedian(x, window) {
		var half = Math.floor(window / 2), least = Math.max(1, half);
		return x.map(function (v, i) {
			var part = x.slice(Math.max(0, i - half), i + half + 1);
			return part.length >= least ? median(part) : NaN;
		});
	}

	function pick(xs, keep) {
		return xs.filter(function (v, i) { return keep(i); });
	}

	// recovery.year_window: [first day, day after the last] (YYYY-MM-DD) of the window of the value of YEAR of an annual
	// series: the calendar year, or the SEASON (['MM-DD', 'MM-DD']) of that year (into the next one across the new year)
	function yearWindow(year, season) {
		if (!season || !season.length) return [year + '-01-01', (year + 1) + '-01-01'];
		var a = md(year, season[0]), b = md(year, season[1]);
		if (b < a) b = md(year + 1, season[1]);
		return [iso(a), iso(addDays(b, 1))];
	}

	// services.season_used: the season that the series of the entry E has: SEASON or, without it, that of the snow melt-out day
	function seasonUsed(e, season) {
		return season && season.length ? season : isMelt((e || {}).metric) ? MELT_SEASON.slice() : null;
	}

	// recovery.reference_start: the first day that the reference of REFERENCE_YEARS before the EVENT needs in a series
	// of STEP: the same day so many years before or, in an annual one, the first day of the first of its whole years or
	// complete SEASONs (the last REFERENCE_YEARS)
	function referenceStart(event, referenceYears, season, step) {
		var since = addYears(event, -referenceYears), starts = [];
		if (step !== 'annual') return since;
		for (var y = Number(since.slice(0, 4)) - 1; y <= Number(event.slice(0, 4)); y++) {
			var w = yearWindow(y, season);
			if (w[1] > since && w[1] <= event) starts.push(w[0]);
		}
		return starts[starts.length - referenceYears];
	}

	// recovery.annual_masks: [pre, post, year1] (arrays of booleans) of the values of an annual series of DATES: pre,
	// the years whose window ends on the EVENT or before it and after REFERENCE_YEARS before it; post, those whose
	// window begins on the event or after it; year1, the first of them. The year whose window holds the event is in
	// neither
	function annualMasks(dates, event, referenceYears, season) {
		var since = addYears(event, -referenceYears), pre = [], post = [], year1 = [], found = false;
		dates.forEach(function (x) {
			var w = yearWindow(Number(x.slice(0, 4)), season);
			pre.push(w[1] <= event && w[1] > since);
			post.push(w[0] >= event);
			year1.push(w[0] >= event && !found);
			if (w[0] >= event) found = true;
		});
		for (var j = pre.length - 1, n = 0; j >= 0; j--) {  // the last REFERENCE_YEARS: from 29 February, one more would fit
			if (pre[j] && ++n > referenceYears) pre[j] = false;
		}
		return [pre, post, year1];
	}

	// recovery.step_ends: the day after the last of the step of each of DATES (a regular grid): the date of the next step,
	// and for the last one, its date plus the length of the step before it
	function stepEnds(dates) {
		if (dates.length < 2) return dates.slice();
		var a = date(dates[dates.length - 2]), b = date(dates[dates.length - 1]);
		return dates.slice(1).concat([iso(addDays(b, Math.round((b - a) / 864e5)))]);
	}

	// recovery.first_after: the position in DATES of the first step that is not whole before the EVENT (the one that holds
	// it, which may be dated before it, or the next one)
	function firstAfter(dates, event, step, season) {
		var ends = step === 'annual' ? dates.map(function (d) { return yearWindow(Number(d.slice(0, 4)), season)[1]; }) : stepEnds(dates);
		return ends.filter(function (e) { return e <= event; }).length;
	}

	// recovery.split_stl: STL of Y on DATES fitted apart before the EVENT (the steps that end on it or before it) and
	// from the step that holds it: {seasonal, trend, notes}; a part shorter than two years and a step takes the seasonal
	// component of the other (its mean at each position of the year) and, as its trend, the running median of WINDOW
	// steps of its deseasonalized values; with both parts that short, a single fit of the whole series (and a note)
	function splitStl(dates, y, event, per, window) {
		var ends = stepEnds(dates), k = ends.filter(function (e) { return e <= event; }).length;
		var parts = [[0, k], [k, y.length]], fits = {}, names = ['before', 'after'];
		parts.forEach(function (p) {
			if (p[1] - p[0] >= 2 * per + 1) fits[p[0]] = stl(y.slice(p[0], p[1]), per, window, window, null, true);
		});
		var have = Object.keys(fits);
		if (!have.length) {
			var dec = stl(y, per, window, window, null, true);
			return {seasonal: dec.seasonal, trend: dec.trend, notes: ['STL of the whole series: fewer than two years ' +
				'before and after the event, so its trend begins to change before the event']};
		}
		var pos = dates.map(function (x) {
			return per === 12 ? Number(x.slice(5, 7)) - 1 : Math.floor((dayOfYear(date(x)) - 1) / 16);
		});
		var seasonal = [], trend = [], notes = [];
		parts.forEach(function (p, n) {
			if (p[1] <= p[0]) return;
			if (fits[p[0]]) {
				seasonal = seasonal.concat(fits[p[0]].seasonal);
				trend = trend.concat(fits[p[0]].trend);
				return;
			}
			var oa = Number(have[0]), ob = oa === 0 ? k : y.length, other = fits[oa].seasonal, sums = {}, counts = {};
			for (var j = oa; j < ob; j++) {
				sums[pos[j]] = (sums[pos[j]] || 0) + other[j - oa];
				counts[pos[j]] = (counts[pos[j]] || 0) + 1;
			}
			var part = [];
			for (j = p[0]; j < p[1]; j++) part.push(counts[pos[j]] ? sums[pos[j]] / counts[pos[j]] : 0);
			seasonal = seasonal.concat(part);
			trend = trend.concat(rollingMedian(y.slice(p[0], p[1]).map(function (v, i) { return v - part[i]; }), window));
			notes.push('fewer than two years ' + names[n] + ' the event: the seasonal component there is that of the other ' +
				'years, and its trend a running median of a year');
		});
		return {seasonal: seasonal, trend: trend, notes: notes};
	}

	// recovery.LEAST_REFERENCE, LEAST_STEPS and NO_MAD: the years with data that a reference needs to tell a recovery, the
	// share of the steps of a year with data that have a value, and the share of the greatest value below which a MAD is 0
	var LEAST_REFERENCE = 3, LEAST_STEPS = 0.25, NO_MAD = 1e-9;

	// recovery.reference_years_seen: which of the REFERENCE_YEARS before the EVENT have data: [[first day, day after the
	// last, whether it has, the steps it lacks for it]]
	function referenceYearsSeen(dates, event, referenceYears, per, observed, season) {
		var out = [], since = addYears(event, -referenceYears), ends, k;
		function real(j) { return !observed || observed[j]; }
		if (per === 1) {
			var have = {};
			dates.forEach(function (x, j) { if (real(j)) have[x.slice(0, 4)] = true; });
			for (var y = Number(since.slice(0, 4)) - 1; y <= Number(event.slice(0, 4)); y++) {
				var w = yearWindow(y, season);
				if (since < w[1] && w[1] <= event) out.push([w[0], w[1], Boolean(have[y]), have[y] ? 0 : 1]);
			}
			return out.slice(-referenceYears);
		}
		ends = stepEnds(dates);
		function seenIn(a, b) {
			return dates.filter(function (x, j) { return x >= a && x < b && ends[j] <= event && real(j); }).length;
		}
		for (k = referenceYears; k > 0; k--) {
			var a = addYears(event, -k), b = addYears(event, 1 - k);
			var lacks = Math.max(0, Math.ceil(LEAST_STEPS * per) - seenIn(a, b));
			out.push([a, b, !lacks, lacks]);
		}
		return out;
	}

	// recovery.years_with_data and reference_reason: why a reference of N years with data of the ASKED ones, with a MAD (of
	// values of SIZE at most), cannot tell a recovery, or null
	function yearsWithData(n, asked) {
		return asked > 1 ? (n ? 'only ' + n : 'none') + ' of the ' + asked + ' reference years ' + (n < 2 ? 'has' : 'have') + ' data' :
			n ? 'the reference is one year' : 'the reference year has no data';
	}

	function referenceReason(n, asked, mad, size) {
		if (n < LEAST_REFERENCE) {
			return (n === asked && n > 1 ? 'the reference is of ' + n + ' years' : yearsWithData(n, asked)) + ' (fewer than ' +
				LEAST_REFERENCE + ')';
		}
		return mad !== undefined && mad <= NO_MAD * size ? 'the MAD of the reference is 0' : null;
	}

	// recovery.metrics: the metrics of Marcos et al. (2023) of a regular series (DATES, Y) after the day EVENT, with PER
	// steps per year: notes on what could not be computed, and _series (deseasonalized, trend, seasonal) for the chart
	function recoveryMetrics(dates, y, event, per, referenceYears, equilibrium, relative, months, direction, observed) {
		referenceYears = referenceYears || REFERENCE_YEARS;
		equilibrium = equilibrium || EQUILIBRIUM;
		relative = relative !== false;
		var out = {notes: []}, window = per % 2 === 0 ? per + 1 : per + 2, season, sa, tr, i;
		out._reference_years = referenceYearsSeen(dates, event, referenceYears, per, observed, months);
		if (per > 1) {
			if (y.length < 2 * per + 1) {
				out.notes.push('the series is too short for STL (two years at least)');
				return out;
			}
			var dec = splitStl(dates, y, event, per, window);
			season = dec.seasonal;
			out.notes = out.notes.concat(dec.notes);
			sa = y.map(function (v, j) { return v - season[j]; });
			tr = dec.trend.map(function (v, j) { return isFinite(v) ? v : sa[j]; });  // the ends of a running median
		} else {  // annual: no seasonality
			season = y.map(function () { return 0; });
			sa = y.slice();
			tr = rollingMedian(y, 3);
			window = 1;
		}
		out._series = {dates: dates, deseasonalized: sa, trend: tr, seasonal: season};
		var d = dates, since0 = addYears(event, -referenceYears), end1 = addYears(event, 1);
		var masks = per === 1 ? annualMasks(dates, event, referenceYears, months) : null;  // annual: the windows
		var ends = stepEnds(dates);  // the step that holds the event (it ends after it, begins before it) is in neither
		function real(j) { return !observed || observed[j]; }  // not filled by interpolation
		function inRef(j) { return masks ? masks[0][j] && real(j) : ends[j] <= event && d[j] >= since0; }
		function first1(j) { return masks ? masks[2][j] && real(j) : post(j) && d[j] < end1; }
		if (!masks) {
			var in1 = d.map(function (x, j) { return j; }).filter(first1), n1 = in1.filter(real).length;
			var none1 = in1.length > 0 && n1 === 0;
			if (n1 && 2 * n1 < in1.length) {
				out.notes.push('only ' + n1 + ' of the ' + in1.length + ' steps of the first year after the event have a value: ' +
					'the others are filled by interpolation, and the impact depends on them');
			}
		}
		var pre = pick(sa, inRef);
		if (pre.length < Math.max(3, per)) {
			out.notes.push((pre.length ? 'only ' + pre.length : 'no') + ' value' + (pre.length === 1 ? '' : 's') + ' in the ' +
				(referenceYears > 1 ? referenceYears + ' years' : 'year') + ' before the event');
		}
		var withData = out._reference_years.filter(function (x) { return x[2]; }).length;
		if (!pre.length) {
			out.reference_reason = referenceReason(0, referenceYears);
			return out;
		}
		var med = median(pre), mad = median(pre.map(function (v) { return Math.abs(v - med); }));
		var first = pick(d, inRef);
		out.reference = {median: med, mad: mad, interval: [med - mad, med + mad], from: first[0],
			to: first[first.length - 1], years: withData, years_asked: referenceYears};
		var reason = referenceReason(withData, referenceYears, mad, Math.max.apply(null, sa.map(Math.abs)));
		if (reason) {  // no interval to come back to, nor MADs to count
			out.reference_reason = reason;
			out.notes.push((relative ? 'impact_mad, RRT and recovered_pct' : 'impact_mad, RRT, RET and recovered_pct') +
				' left empty: ' + reason);
		}
		function post(j) { return masks ? masks[1][j] : d[j] >= event; }
		if (!d.some(function (x, j) { return post(j); })) {
			out.notes.push('no values after the event');
			return out;
		}
		var year1 = none1 ? [] : pick(sa, first1);
		if (!year1.length) {
			out.notes.push('no values in the first year after the event: no impact, nor the recovery from it (if the year was ' +
				'left out for its coverage, min_coverage keeps it and landsat7 "fill" may complete it)');
			return out;
		}
		var p95 = percentile(year1, 95), p05 = percentile(year1, 5);
		var seen = median(year1) < med ? -1 : 1;  // -1: the disturbance lowers the variable
		// recovery.metrics: the direction given (decrease, increase) when it is known, by default that of the first year
		var sign = !direction ? seen : direction === 'decrease' ? -1 : 1;
		if (sign !== seen) {
			out.notes.push('the median of the first year after the event is ' + (seen < 0 ? 'below' : 'above') +
				' the reference median, against the direction given (' + direction + ')');
		}
		var extreme = sign < 0 ? p05 : p95;
		out.S95 = extreme - med;  // the near-maximum impact of Marcos et al. (2023), as impact
		out.minimum_effect = sign < 0 ? med - p95 : p05 - med;  // the mildest effect of the first year
		out.direction = sign < 0 ? 'decrease' : 'increase';
		out.impact = extreme - med;
		out.impact_pct = relative && Math.abs(med) > 1e-9 ? pyRound(100 * (extreme - med) / Math.abs(med), 1) : null;
		out.impact_mad = reason ? null : pyRound((extreme - med) / mad, 2);
		// tINF: the first local maximum of the distance of the trend from the reference median, after the event
		var idx = [];
		d.forEach(function (x, j) { if (post(j)) idx.push(j); });
		var away = idx.map(function (j) { return (tr[j] - med) * sign; });
		var h = Math.max(1, Math.floor(per / 4)), tinf = null;
		for (i = 0; i < away.length && tinf === null; i++) {
			var lo = Math.max(0, i - h), hi = Math.min(away.length, i + h + 1);
			if (hi - i > h && away[i] >= Math.max.apply(null, away.slice(lo, hi))) tinf = idx[i];
		}
		out.tINF = tinf !== null ? d[tinf] : null;
		out.DIT_years = tinf !== null ? yearsBetween(event, d[tinf]) : null;
		if (tinf === null) {
			out.notes.push('no inflection of the trend: the series still moves away from the reference, or is short');
			return out;
		}
		// tREF: the trend and the running median of a year inside the reference interval
		var loI = med - mad, hiI = med + mad, running = rollingMedian(sa, window), tref = null;
		for (i = tinf; i < sa.length && tref === null && !reason; i++) {
			if (loI <= tr[i] && tr[i] <= hiI && loI <= running[i] && running[i] <= hiI) tref = i;
		}
		out.tREF = tref !== null ? d[tref] : null;
		out.RRT_years = tref !== null ? yearsBetween(event, d[tref]) : null;
		if (tref === null && !reason) out.notes.push('not back in the reference interval yet');
		// tEQ: the medians of consecutive windows of a year from tINF
		var since = sa.slice(tinf), medians = [], rates = [], teq = null;
		for (var k = 0; k <= since.length - per; k += per) medians.push([d[tinf + k], median(since.slice(k, k + per))]);
		for (var j = 1; j < medians.length; j++) {
			var prev = medians[j - 1][1], cur = medians[j][1];
			rates.push(relative ? Math.abs(cur - prev) / Math.max(Math.abs(prev), 1e-9) :
				reason ? Infinity : Math.abs(cur - prev) / mad);
		}
		var limit = relative ? equilibrium : 1;
		for (j = 0; j < rates.length - 1 && teq === null; j++) {
			if (rates[j] < limit && rates[j + 1] < limit) teq = medians[j + 1][0];
		}
		out.tEQ = teq;
		out.RET_years = teq !== null ? yearsBetween(event, teq) : null;
		out.yearly_medians_from_tINF = medians;
		if (teq === null && (relative || !reason)) out.notes.push('no equilibrium: fewer than two stable yearly windows in a row after tINF');
		// the share of the initial loss recovered in the last year with data
		var lastYear = addYears(d[d.length - 1], -1), last = pick(sa, function (j) { return d[j] > lastYear; });
		var little = Math.abs(extreme - med) <= mad;  // recovery.little_impact: no loss to recover
		if (little && !reason) out.notes.push('the impact is within 1 MAD of the reference median: no share recovered');
		if (last.length) {
			out.recovered_pct = little || reason ? null : pyRound(100 * (1 - (median(last) - med) / (extreme - med)), 1);
			out.last_year = d[d.length - 1];
		}
		return out;
	}

	// recovery.anomalies: the standardized anomalies (z) of the steps after the event against those of the same part
	// of the year (month, 16 days; the year, in an annual series) of every year before it
	function anomalies(dates, y, event, step, season, observed) {
		var key = dates.map(function (x) {
			return step === 'monthly' ? Number(x.slice(5, 7)) : step === '16-day' ?
				Math.floor((dayOfYear(date(x)) - 1) / 16) : 0;
		});
		var z = y.map(function () { return NaN; }), groups = {};
		var end1 = addYears(event, 1), m3 = step === 'annual' ? annualMasks(dates, event, dates.length + 1, season) : null;
		var ends = stepEnds(dates);  // the step that holds the event is in neither
		function real(i) { return !observed || observed[i]; }  // recovery.metrics: not filled
		function before(x, i) { return m3 ? m3[0][i] && real(i) : ends[i] <= event; }
		function after(x, i) { return m3 ? m3[1][i] && real(i) : x >= event; }
		function inYear1(x, i) { return m3 ? m3[2][i] && real(i) : x >= event && x < end1; }
		dates.forEach(function (x, i) { if (before(x, i)) (groups[key[i]] = groups[key[i]] || []).push(y[i]); });
		Object.keys(groups).forEach(function (k) {
			var ref = groups[k], m = meanOf(ref), sd = 0;
			if (ref.length < (step === 'annual' ? 3 : 2)) return;  // as the script: more than 2 years if annual
			ref.forEach(function (v) { sd += (v - m) * (v - m); });
			sd = Math.sqrt(sd / (ref.length - 1));
			if (sd > 0) key.forEach(function (x, i) { if (String(x) === k) z[i] = (y[i] - m) / sd; });
		});
		var first = [], over = [], years = [];
		dates.forEach(function (x, i) {
			if (before(x, i) && years.indexOf(Number(x.slice(0, 4))) < 0) years.push(Number(x.slice(0, 4)));
			if (!after(x, i)) return;
			if (inYear1(x, i) && isFinite(z[i])) first.push(z[i]);
			if (Math.abs(z[i]) > 2) over.push(x);
		});
		return {z_min_first_year: first.length ? pyRound(Math.min.apply(null, first), 2) : null,
			z_max_first_year: first.length ? pyRound(Math.max.apply(null, first), 2) : null,
			steps_abs_z_over_2_after: over.length, last_abs_z_over_2: over.length ? over[over.length - 1] : null,
			reference_years: years.sort(function (a, b) { return a - b; })};
	}

	// recovery._trend: Mann-Kendall and Sen of yearly VALUES, or null with fewer than 4 years
	function yearlyTrend(years, values) {
		if (values.length < 4) return null;
		var pts = years.map(function (x, i) { return [x, values[i]]; }).sort(function (a, b) { return a[0] - b[0]; });
		var n = pts.length, s = 0, i, j;
		for (i = 0; i < n; i++) for (j = i + 1; j < n; j++) s += (pts[j][1] > pts[i][1]) - (pts[j][1] < pts[i][1]);
		var z = s === 0 ? 0 : (s - (s > 0 ? 1 : -1)) / Math.sqrt(n * (n - 1) * (2 * n + 5) / 18);
		var p = erfc(Math.abs(z) / Math.SQRT2);  // the Mann-Kendall test with its continuity correction
		return {n: n, tau: pyRound(s / (n * (n - 1) / 2), 3), p_value: pyRound(p, 4), sen_per_year: sen(years, values)[0],
			significant: p < 0.05};
	}

	function byYear(dates, values) {
		var by = {};
		dates.forEach(function (x, i) { (by[x.slice(0, 4)] = by[x.slice(0, 4)] || []).push(values[i]); });
		return by;
	}

	// recovery._tied: VALUES with those that differ by LEAST or less, the rounding of their sums, made equal
	function tied(values, least) {
		var out = values.slice(), start = null;
		values.map(function (v, i) { return i; }).sort(function (a, b) { return values[a] - values[b]; }).forEach(function (i) {
			if (start === null || values[i] - start > least) start = values[i];
			out[i] = start;
		});
		return out;
	}

	// recovery.yearly_trends: the trends of the yearly means before the year of the event and after it, of the years with data
	// (OBSERVED: whether each value is of the data, not filled; LEAST_STEPS of the PER steps of the year); the mean of a year with
	// some steps filled is that of the others without their SEASONAL component, which the mean of the year has again
	// SEASON: that of an annual series: one across the new year that holds the event is not before it
	function yearlyTrends(dates, y, event, observed, seasonal, per, months) {
		var size = NO_MAD * Math.max.apply(null, y.map(Math.abs)), ks = [], means = [];
		var by = byYear(dates, dates.map(function (x, i) { return i; }));
		var year = Number(event.slice(0, 4)), pre = [[], []], after = [[], []];
		function season(i) { return seasonal ? seasonal[i] : 0; }
		Object.keys(by).sort().forEach(function (k) {
			var all = by[k];
			var have = all.filter(function (i) { return !observed || observed[i]; });
			var whole = all.length === (per || all.length);  // not a year that the series begins or ends
			if (!have.length || have.length < LEAST_STEPS * (per || 0)) return;
			ks.push(Number(k));
			means.push(whole && have.length === all.length ? meanOf(have.map(function (i) { return y[i]; })) :
				meanOf(have.map(function (i) { return y[i] - season(i); })) + (whole ? meanOf(all.map(season)) : 0));
		});
		means = tied(means, size);
		ks.forEach(function (k, i) {
			var part = k < year && (per !== 1 || yearWindow(k, months)[1] <= event) ? pre : k > year ? after : null;
			if (!part) return;
			part[0].push(k);
			part[1].push(means[i]);
		});
		return {before: yearlyTrend(pre[0], pre[1]), after: yearlyTrend(after[0], after[1]),
			years_before: pre[0].length ? [pre[0][0], pre[0][pre[0].length - 1]] : null,
			years_after: after[0].length ? [after[0][0], after[0][after[0].length - 1]] : null};
	}

	// recovery.seasonal_amplitude: the median of the yearly amplitude of the seasonal component in the whole years
	// with data (OBSERVED and PER: yearlyTrends) before and after the year of the event
	function seasonalAmplitude(dates, season, event, observed, per) {
		var by = byYear(dates, season), seen = byYear(dates, observed || season.map(function () { return true; })), year = Number(event.slice(0, 4)), pre = [], after = [];
		Object.keys(by).forEach(function (k) {
			if (by[k].length < 2 || seen[k].filter(Boolean).length < Math.max(1, LEAST_STEPS * (per || 0))) return;
			var a = Math.max.apply(null, by[k]) - Math.min.apply(null, by[k]);
			if (Number(k) < year) pre.push(a);
			else if (Number(k) > year) after.push(a);
		});
		return {before: pre.length ? median(pre) : null, after: after.length ? median(after) : null};
	}

	// recovery.clean: the metrics M without their series, the numbers rounded to 4 decimals
	function recoveryClean(m) {
		var out = {};
		Object.keys(m).forEach(function (k) {
			if (k.charAt(0) !== '_') out[k] = typeof m[k] === 'number' ? pyRound(m[k], 4) : m[k];
		});
		return out;
	}

	// recovery.of_series: every metric of the series ROWS ([{date, value}]) of STEP after the day EVENT, with gaps (the
	// share of steps filled) and _series for the chart
	function ofSeries(rows, step, event, referenceYears, equilibrium, relative, season, direction) {
		var g = regular(rows, step), dates = g[0], y = g[1];
		if (!dates.length) return {notes: ['no values'], gaps: 1};
		var have = recoveryObserved(rows, step), seen = dates.map(function (x) { return have.hasOwnProperty(x); });
		var m = recoveryMetrics(dates, y, event, STEPS_PER_YEAR[step], referenceYears, equilibrium, relative, season,
			direction, seen);
		m.gaps = pyRound(g[2], 3);
		m.anomalies = anomalies(dates, y, event, step, season, seen);
		var per = STEPS_PER_YEAR[step];
		m.trends = yearlyTrends(dates, y, event, seen, m._series && m._series.seasonal, per, season);
		if (m._series && per > 1) m.seasonal_amplitude = seasonalAmplitude(dates, m._series.seasonal, event, seen, per);
		m._series = m._series || {dates: dates, deseasonalized: y, trend: null, seasonal: null};
		m._series.values = y;
		m._series.observed = seen;  // the other steps are filled
		m._series.after = firstAfter(dates, event, step, season);
		return m;
	}

	// recovery.difference: the rows of the difference A - B on the steps that both have
	// recovery.common: the rows of B (its regular grid, filled) on the steps that A has too
	function recoveryCommon(rowsA, rowsB, step) {
		var a = recoveryObserved(rowsA, step), b = recoveryObserved(rowsB, step);
		return Object.keys(b).sort().filter(function (x) { return a.hasOwnProperty(x); }).map(function (x) {
			return {date: x, value: b[x]};
		});
	}

	function recoveryDifference(rowsA, rowsB, step) {
		var a = recoveryObserved(rowsA, step), b = recoveryObserved(rowsB, step);
		return Object.keys(a).sort().filter(function (x) { return b.hasOwnProperty(x); }).map(function (x) {
			return {date: x, value: a[x] - b[x]};
		});
	}

	// recovery.pre_fit: how the control B followed the affected area A before the event (the assumption of a BACI
	// design): {steps, r (of their anomalies), difference_sd, trend (of the yearly means of their difference)}
	function preFit(rowsA, rowsB, step, event, season) {
		var a = recoveryObserved(rowsA, step), of = recoveryObserved(rowsB, step), keep = [];
		var year = Number(event.slice(0, 4));
		Object.keys(a).sort().forEach(function (x) {
			if (of.hasOwnProperty(x) && Number(x.slice(0, 4)) < year) keep.push([x, a[x], of[x]]);
		});
		var out = {steps: keep.length, r: null, difference_sd: null, trend: null};
		if (!keep.length) return out;
		var d = keep.map(function (k) { return k[0]; });
		var va = keep.map(function (k) { return k[1]; }), vc = keep.map(function (k) { return k[2]; });
		var key, groups = {};
		if (step !== 'annual') {
			key = d.map(function (x) {
				return step === 'monthly' ? Number(x.slice(5, 7)) : Math.floor((dayOfYear(date(x)) - 1) / 16);
			});
			key.forEach(function (k, i) { (groups[k] = groups[k] || []).push(i); });
			Object.keys(groups).forEach(function (k) {
				var ma = meanOf(groups[k].map(function (i) { return va[i]; }));
				var mc = meanOf(groups[k].map(function (i) { return vc[i]; }));
				groups[k].forEach(function (i) { va[i] -= ma; vc[i] -= mc; });
			});
		}
		function sd(xs) {
			var m = meanOf(xs), s = 0;
			xs.forEach(function (v) { s += (v - m) * (v - m); });
			return Math.sqrt(s / xs.length);
		}
		if (va.length >= 3 && sd(va) > 0 && sd(vc) > 0) {
			var ma = meanOf(va), mc = meanOf(vc), sab = 0, saa = 0, scc = 0;
			va.forEach(function (v, i) {
				sab += (v - ma) * (vc[i] - mc);
				saa += (v - ma) * (v - ma);
				scc += (vc[i] - mc) * (vc[i] - mc);
			});
			out.r = pyRound(sab / Math.sqrt(saa * scc), 3);
		}
		var diff = keep.map(function (k) { return k[1] - k[2]; });
		if (diff.length >= 2) {
			var md = meanOf(diff), s2 = 0;
			diff.forEach(function (v) { s2 += (v - md) * (v - md); });
			out.difference_sd = Math.sqrt(s2 / (diff.length - 1));
		}
		var cycle = null;  // the usual difference of each month or 16 days, minus the mean of them
		if (step !== 'annual') {
			var usual = {};
			Object.keys(groups).forEach(function (k) { usual[k] = meanOf(groups[k].map(function (i) { return diff[i]; })); });
			var middle = meanOf(Object.keys(usual).map(function (k) { return usual[k]; }));
			cycle = key.map(function (k) { return usual[k] - middle; });
		}
		out.trend = yearlyTrends(d, diff, event, null, cycle, STEPS_PER_YEAR[step], season).before;
		return out;
	}

	// %g of Python with N significant digits (the numbers of the warnings)
	function pyG(x, n) {
		if (x === 0) return '0';
		var e = Math.floor(Math.log10(Math.abs(x)));
		if (e < -4 || e >= n) {
			var m = x.toExponential(n - 1).replace(/\.?0+e/, 'e');
			return m.replace(/e([+-])(\d)$/, 'e$10$2');
		}
		return String(Number(x.toFixed(Math.max(0, n - 1 - e))));
	}

	// recovery.pre_fit_warning: the text of the warning of a FIT (preFit) of AFFECTED and CONTROL, or null
	function preFitWarning(fit, affected, control) {
		if (!fit) return null;
		var problems = [], tr = fit.trend;
		if (tr && tr.significant) {
			problems.push('their difference had a trend before the event (' + (tr.sen_per_year >= 0 ? '+' : '') +
				pyG(tr.sen_per_year, 3) + ' per year, Mann-Kendall p ' + pyG(tr.p_value, 3) + ', ' + tr.n + ' years)');
		}
		if (fit.r !== null && fit.r <= 0) {
			problems.push('their anomalies before the event do not go together (r ' + (fit.r >= 0 ? '+' : '') +
				fit.r.toFixed(2) + ')');
		}
		if (!problems.length) return null;
		return 'the control ' + control + ' did not follow the affected area ' + affected + ': ' + problems.join('; ') +
			', so that the difference affected - control after the event mixes the effect of the disturbance with that ' +
			'of the divergence (a BACI design assumes a stable difference before it); give another control or a ring ' +
			'with conditions of where';
	}

	// recovery.CONTROL_ALPHA and CONTROL_SHARE; _year_means: the means of the deseasonalized series of the metrics M in each
	// of the REFERENCE_YEARS before the EVENT and in the first year after it, of the steps with a value: [[means], mean or null]
	var CONTROL_ALPHA = 0.1, CONTROL_SHARE = 10;

	function yearMeans(m, step, event, referenceYears, season) {
		var s = m._series || {}, d = s.dates || [], y = s.deseasonalized, seen = s.observed;
		if (!y || !d.length) return [[], null];
		if (step === 'annual') {
			var masks = annualMasks(d, event, referenceYears, season);
			var one = pick(y, function (j) { return masks[2][j] && seen[j]; });
			return [pick(y, function (j) { return masks[0][j] && seen[j]; }), one.length ? one[0] : null];
		}
		var ends = stepEnds(d), need = STEPS_PER_YEAR[step] / 2, before = [];
		function mean(test) {
			var v = pick(y, function (j) { return seen[j] && test(j); });
			return v.length >= need ? meanOf(v) : null;
		}
		function year(k) {
			var a = addYears(event, -k - 1), b = addYears(event, -k);
			return mean(function (j) { return d[j] >= a && ends[j] <= event && d[j] < b; });
		}
		for (var k = 0; k < referenceYears; k++) {
			var v = year(k);
			if (v !== null) before.push(v);
		}
		var end = addYears(event, 1);
		return [before, mean(function (j) { return d[j] >= event && d[j] < end; })];
	}

	// recovery.control_change: whether the CONTROL changed too, in the direction of the AFFECTED area (their metrics):
	// {changed, p_value (one-sided predictive t), reference_years, share_of_affected}, or null
	function controlChange(affected, control, step, event, referenceYears, season) {
		if (affected.impact === undefined || control.impact === undefined) return null;
		var v = yearMeans(control, step, event, referenceYears || REFERENCE_YEARS, season), before = v[0], after = v[1];
		var p = after !== null && before.length > 1 ? anomalyPValue(after, before, false) : null;
		var a = yearMeans(affected, step, event, referenceYears || REFERENCE_YEARS, season);
		if (p === null || a[1] === null || !a[0].length) return null;
		var down = affected.direction === 'decrease', fell = a[1] - meanOf(a[0]);
		var same = (after < meanOf(before)) === down;
		p = same ? p / 2 : 1 - p / 2;
		var share = fell && (fell < 0) === down ? 100 * (after - meanOf(before)) / fell : null;
		return {changed: p < CONTROL_ALPHA && share !== null && share >= CONTROL_SHARE, p_value: pyRound(p, 4),
			reference_years: before.length, share_of_affected: share === null ? null : pyRound(share, 1)};
	}

	// recovery.control_change_warning: the text of the warning of the CHANGE of the control NAME (its metrics: CONTROL)
	function controlChangeWarning(change, control, name) {
		if (!change || !change.changed) return null;
		function signed(v, n) { return (v >= 0 ? '+' : '') + pyRound(v, n).toFixed(n); }
		var size = [];
		if (control.impact_pct !== null) size.push(signed(control.impact_pct, 1) + ' %');
		if (control.impact_mad !== null) size.push(signed(control.impact_mad, 1) + ' MAD');
		return 'the control ' + name + ' changed too, in the direction of the affected area (impact ' + (size.join(', ') ||
			(control.impact >= 0 ? '+' : '') + pyG(control.impact, 3)) + '; the mean of its first year changed ' + pyRound(change.share_of_affected, 0).toFixed(0) +
			' % as much as that of the affected area; one-sided p ' + pyRound(change.p_value, 2).toFixed(2) + ' against its ' +
			change.reference_years + ' reference years): the disturbance, or the weather, may have reached it. If it was the ' +
			'disturbance (a storm, a drought, a frost), the difference affected - control underestimates the impact; give a ' +
			'control farther away, of the same vegetation, that it did not reach';
	}

	// services._short_reference (CONTROL: with one already; the app has no placebo): the text of the warning of a reference of YEARS years (fewer than RECOVERY_FEW_YEARS) of
	// the recovery with STEP, or null; RECOVERY_COVERAGE: the simulated share of the years without a change in median ± MAD
	var RECOVERY_FEW_YEARS = 5, RECOVERY_COVERAGE = {1: 0, 2: 33, 3: 28, 4: 33};

	function shortReference(years, step, control) {
		if (years >= RECOVERY_FEW_YEARS) return null;
		var head = 'a reference of ' + years + ' year' + (years !== 1 ? 's' : '') + ': ';
		if (years < LEAST_REFERENCE) {
			return head + 'fewer than ' + LEAST_REFERENCE + ' cannot tell how much the years vary, so impact_mad, RRT and the share ' +
				'recovered are left empty; give reference_years 5 or more if the images allow it';
		}
		if (step !== 'annual') {
			return head + 'its values are many, but of so few years that they hardly have the variability between them (a ' +
				'drought, a wet year), so that the interval median ± MAD is unsure, and with it impact_mad, RRT and the share ' +
				'recovered; give reference_years 5 or more if the images allow it, and placebo to compare the impact with ' +
				'those of the years without the disturbance';
		}
		return head + 'the interval median ± MAD of so few values is narrow and unsure, so that a series without any change ' +
			'is back in it only about ' + RECOVERY_COVERAGE[years] + ' % of the years (46 % with 20), and its RRT is partly ' +
			'chance; a MAD near 0, also by chance, makes impact_mad huge; give reference_years 5 or more if the images allow ' +
			'it' + (control ? '' : ', and ring to see the metrics of the pixels without the disturbance');
	}

	// services._missing_reference: the text of the warning of a reference of the recovery whose years are not all with data, or
	// whose MAD is 0, from the METRICS of recoveryOf, or null. PARTS: the steps left out for their coverage (partial of
	// seenInPart); AREAS: the names of the affected area and its control in them
	function missingReference(metrics, referenceYears, parts, areas) {
		function years(k) { return (metrics[k] || {})._reference_years || []; }
		function count(k) { return years(k).filter(function (x) { return x[2]; }).length; }
		var least = null;
		['affected', 'difference'].forEach(function (k) {
			if (years(k).length && (least === null || count(k) < count(least))) least = k;
		});
		if (least === null) return null;
		var n = count(least), both = least === 'difference' && count('difference') < count('affected');
		if (n >= referenceYears || n >= RECOVERY_FEW_YEARS) {
			var zero = ['affected', 'difference'].filter(function (k) {
				return metrics[k] && metrics[k].reference_reason && n >= LEAST_REFERENCE;
			});
			return !zero.length ? null : 'the MAD of the reference of ' + (zero[0] === 'difference' ? 'the difference' :
				'the affected area') + ' is 0 (half of its values or more are the same): impact_mad, RRT and the share recovered are ' +
				'left empty; give more reference_years';
		}
		var lost = years(least).filter(function (x) { return !x[2]; }), names = both ? areas : areas.slice(0, 1);
		var days = (parts || []).filter(function (p) {
			return p.left_out && p.coverage && names.indexOf(p.region) >= 0;
		}).map(function (p) { return String(p.step).slice(0, 10); });
		var low = lost.filter(function (x) {
			return days.filter(function (d) { return x[0] <= d && d < x[1]; }).length >= x[3];  // enough with them
		}).length, rest = lost.length - low, why = [];
		if (low) why.push(low + ' left out for ' + (low === 1 ? 'its' : 'their') + ' coverage');
		if (rest) why.push(rest + ' without enough images');
		return yearsWithData(n, referenceYears) + (both ? ' in both the affected area and its control' : '') + ' (' + why.join(', ') +
			'): ' + (low ? 'lower the minimum coverage (min_coverage) ' : 'give more reference_years ') + 'or use another sensor. ' +
			(n < LEAST_REFERENCE ? 'With fewer than ' + LEAST_REFERENCE + ', impact_mad, RRT and the share recovered are left empty' :
				n >= LEAST_REFERENCE && metrics[least].reference_reason ? 'The MAD of those years is 0: impact_mad, RRT and the share ' +
				'recovered are left empty' : 'The interval median ± MAD of so few years is unsure, and with it impact_mad, RRT and the share recovered');
	}

	// services._recovery_row: the row of the table (RECOVERY_COLUMNS) of the metrics M of SERIES (affected, control or
	// difference) of REGION
	function recoveryRow(series, region, m) {
		var ref = m.reference || {}, an = m.anomalies || {}, tr = m.trends || {}, amp = m.seasonal_amplitude || {};
		var before = tr.before || {}, after = tr.after || {};
		function v(x) { return x === undefined ? null : x; }
		return {series: series, region: region, direction: v(m.direction),
			n_reference: (m._reference_years || []).filter(function (x) { return x[2]; }).length, reference_median: v(ref.median),
			reference_mad: v(ref.mad), S95: v(m.S95), minimum_effect: v(m.minimum_effect), impact: v(m.impact),
			impact_pct: v(m.impact_pct), impact_mad: v(m.impact_mad),
			tINF: v(m.tINF), DIT_years: v(m.DIT_years), tREF: v(m.tREF), RRT_years: v(m.RRT_years), tEQ: v(m.tEQ),
			RET_years: v(m.RET_years), recovered_pct: v(m.recovered_pct), z_min_first_year: v(an.z_min_first_year),
			z_max_first_year: v(an.z_max_first_year), steps_abs_z_over_2_after: v(an.steps_abs_z_over_2_after),
			sen_before: v(before.sen_per_year), p_before: v(before.p_value), sen_after: v(after.sen_per_year),
			p_after: v(after.p_value), amplitude_before: v(amp.before), amplitude_after: v(amp.after), gaps: v(m.gaps)};
	}

	// services.recovery_metrics after its time series: the metrics of the rows AFFECTED of the affected area and, with
	// CONTROL (rows of a control area), of the control and of the difference affected - control (BACI), named NAMES
	// ([affected, control]), with DIRECTION ('decrease', 'increase' or none: that of the first year after the event):
	// {metrics: {affected, control, difference}, rows: the table (RECOVERY_COLUMNS)}
	function recoveryOf(affected, control, names, step, event, referenceYears, equilibrium, season, direction) {
		if (direction !== undefined && direction !== null && RECOVERY_DIRECTIONS.indexOf(direction) < 0) {
			throw new Error("direction: 'decrease' or 'increase' (the direction of the change caused by the disturbance), or " +
				'none to take that of the first year after the event, not ' + JSON.stringify(direction));
		}
		var m = {affected: ofSeries(affected, step, event, referenceYears, equilibrium, true, season, direction)},
			keys = ['affected'];
		if (control) {
			m.control = ofSeries(recoveryCommon(affected, control, step), step, event, referenceYears, equilibrium, true,
				season, direction);
			m.difference = ofSeries(recoveryDifference(affected, control, step), step, event, referenceYears, equilibrium,
				false, season, direction);
			keys.push('control', 'difference');
		}
		var region = {affected: names[0], control: names[1], difference: names[0] + ' - ' + names[1]};
		var fit = control ? preFit(affected, control, step, event, season) : null;
		var gaps = control ? recoveryGaps(affected, control, step) : null;
		var change = control ? controlChange(m.affected, m.control, step, event, referenceYears, season) : null;
		return {metrics: m, rows: keys.map(function (k) { return recoveryRow(k, region[k], m[k]); }), pre_fit: fit,
			pre_fit_warning: control ? preFitWarning(fit, names[0], names[1]) : null, gaps: gaps,
			gaps_warning: control ? gapsWarning(gaps, names[0], names[1]) : null, control_change: change,
			control_change_warning: control ? controlChangeWarning(change, m.control, names[1]) : null};
	}

	// The control area of a disturbance (control.py): a ring from gap to gap + width metres around the affected area,
	// its pixels matched with those of the affected area by elevation (a condition of where with its percentiles 5 and
	// 95 in the affected area, for both areas) ---------------------------------------------------------------------

	// control.DEFAULTS, MATCH, PERCENTILES, MAX_ERROR (metres, of the buffers of the ring) and NAMES; the strata of
	// elevation and aspect: control.MATCH_DEFAULT (without strata), ELEVATION_STEP, ASPECT_CLASSES, MAX_DROP, SEED
	var RING = {gap: 150, width: 1500, exclude: null, within: null, match: null, strata: true};
	var RING_MATCH_DEFAULT = ['ELEVATION'], RING_ELEVATION_STEP = 100, RING_ASPECT_CLASSES = 8, RING_MAX_DROP = 0.05;
	var RING_SEED = 0;
	var RING_MATCH = {ELEVATION: 'Copernicus', SLOPE: 'Copernicus'};
	var RING_PERCENTILES = [5, 95], RING_MAX_ERROR = 10, RING_NAMES = ['affected', 'control'];

	// repr() of Python of X (a value read from JSON), and str(), for the errors
	function pyRepr(x) {
		if (x === null || x === undefined) return 'None';
		if (typeof x === 'boolean') return x ? 'True' : 'False';
		if (typeof x === 'string') return repr(x);
		if (Array.isArray(x)) return '[' + x.map(pyRepr).join(', ') + ']';
		if (typeof x === 'object') {
			return '{' + Object.keys(x).map(function (k) { return repr(k) + ': ' + pyRepr(x[k]); }).join(', ') + '}';
		}
		return String(x);
	}

	function pyStr(x) {
		return typeof x === 'string' ? x : pyRepr(x);
	}

	// float() of Python: a number, a boolean or a text of a number (also inf and nan), or an Error
	function pyFloat(x) {
		if (typeof x === 'number' || typeof x === 'boolean') return Number(x);
		var s = typeof x === 'string' ? x.trim().toLowerCase() : '';
		if (/^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/.test(s)) return Number(s);
		if (/^[+-]?nan$/.test(s)) return NaN;
		if (/^[+-]?inf(inity)?$/.test(s)) return s[0] === '-' ? -Infinity : Infinity;
		throw new Error('not a number');
	}

	// control.check: the options of RING (true, or an object of the keys of RING) with their defaults, checked before
	// Earth Engine: an Error for an unknown key, a gap below 0, a width of 0 or less, or a variable of match that cannot
	// match
	function checkRing(ring) {
		var keys = Object.keys(RING).sort(), out = {}, k;
		var object = ring !== null && typeof ring === 'object' && !Array.isArray(ring);
		for (k in RING) out[k] = RING[k] && RING[k].slice ? RING[k].slice() : RING[k];
		if (ring === true) {
			ring = {};
			object = true;
		}
		if (!object) {
			throw new Error('ring: true, or the options of the control ring ' + pyRepr(keys) + ', not ' + pyRepr(ring));
		}
		var unknown = Object.keys(ring).filter(function (x) { return keys.indexOf(x) < 0; }).sort();
		if (unknown.length) {
			throw new Error('ring: unknown options ' + unknown.join(', ') + '; the options are ' + keys.join(', '));
		}
		for (k in ring) if (ring[k] !== null && ring[k] !== undefined) out[k] = ring[k];
		try {
			out.gap = pyFloat(out.gap);
			out.width = pyFloat(out.width);
		} catch (err) {
			throw new Error('ring: gap and width are distances in metres (e.g. 150 and 1500)');
		}
		if (out.gap < 0 || out.width <= 0) {
			throw new Error('ring: gap (the distance from the affected area) is 0 or more metres, and width (that of the ' +
				'ring) more than 0');
		}
		if (!out.exclude) {
			out.exclude = null;
		} else if (typeof out.exclude === 'string') {  // 'effis': the other fires, which the app does not look for
			if (out.exclude.trim().toLowerCase() !== 'effis') {
				throw new Error('ring: exclude is a region (e.g. {"effis_id": [203085]}), or "effis": the other burnt areas ' +
					'of EFFIS of the period in the ring, not ' + pyRepr(out.exclude));
			}
			out.exclude = 'effis';
		}
		var strata = out.strata;
		if (strata === true || strata === null || strata === undefined ||
			(strata && typeof strata === 'object' && !Array.isArray(strata) && !Object.keys(strata).length)) {
			strata = {};
		} else if (strata === false) {
			strata = null;
		} else if (strata && typeof strata === 'object' && !Array.isArray(strata)) {
			var odd = Object.keys(strata).filter(function (x) {
				return ['elevation_step', 'aspect_classes'].indexOf(x) < 0;
			}).sort();
			if (odd.length) throw new Error('ring: strata takes elevation_step (m) and aspect_classes, not ' + odd.join(', '));
		} else {
			throw new Error('ring: strata is true (the default), false, or {"elevation_step": 100, "aspect_classes": 8}, ' +
				'not ' + pyRepr(strata));
		}
		if (strata !== null) {
			var step, classes;
			try {
				step = strata.elevation_step === undefined ? RING_ELEVATION_STEP : pyFloat(strata.elevation_step);
				classes = strata.aspect_classes === undefined ? RING_ASPECT_CLASSES : pyFloat(strata.aspect_classes);
				if (!isFinite(classes)) throw new Error('not a number');
				classes = Math.trunc(classes);
			} catch (err) {
				throw new Error('ring: strata has elevation_step (metres, e.g. 100) and aspect_classes (0, 4 or 8)');
			}
			if (!(step > 0) || [0, 1, 4, 8].indexOf(classes) < 0) {
				throw new Error('ring: the elevation_step of strata is more than 0 metres, and aspect_classes 0 or 1 (no ' +
					'aspect), 4 or 8');
			}
			strata = {elevation_step: step, aspect_classes: Math.max(classes, 1)};
		}
		out.strata = strata;
		var given = out.match !== null && out.match !== undefined ? out.match : strata ? [] : RING_MATCH_DEFAULT;
		var match = typeof given === 'string' ? [given] : given ? [].concat(given) : [];
		var up = match.map(function (m) { return pyStr(m).toUpperCase(); });
		var wrong = match.filter(function (m, i) { return !RING_MATCH.hasOwnProperty(up[i]); });
		if (wrong.length) {
			throw new Error('ring: match takes ' + Object.keys(RING_MATCH).join(', ') + ' (fixed layers of the Copernicus ' +
				'DEM), not ' + wrong.map(pyStr).join(', ') + '; give other conditions in where');
		}
		out.match = up;
		return out;
	}

	// Whether the options OPTS of a ring (checkRing) are those the app takes: its gap and width, without exclude, within
	// nor match, with the strata by default
	function ringDefault(opts) {
		return !opts.exclude && !opts.within && !opts.match.length && !!opts.strata &&
			opts.strata.elevation_step === RING_ELEVATION_STEP && opts.strata.aspect_classes === RING_ASPECT_CLASSES;
	}

	// gee/build.py: the module recovery ends here

	// control.zones: ee.FeatureCollection of two features, the affected area (the union of the features of REGIONS) and
	// its control ring with the options OPTS (checkRing), named affected and control; EXCLUDE and WITHIN are the
	// ee.FeatureCollection of those options, or null (the app gives neither)
	function ringZones(regions, opts, exclude, within) {
		var affected = regions.geometry().dissolve(RING_MAX_ERROR), gap = opts.gap;
		var outer = affected.buffer(gap + opts.width, RING_MAX_ERROR);
		var inner = gap > 0 ? affected.buffer(gap, RING_MAX_ERROR) : affected;
		var ring = outer.difference(inner, RING_MAX_ERROR);
		if (exclude) {
			ring = ring.difference(gap > 0 ? exclude.geometry().buffer(gap, RING_MAX_ERROR) : exclude.geometry(),
				RING_MAX_ERROR);
		}
		if (within) ring = ring.intersection(within.geometry(), RING_MAX_ERROR);
		return ee.FeatureCollection([ee.Feature(affected, {name: RING_NAMES[0]}), ee.Feature(ring, {name: RING_NAMES[1]})]);
	}

	// services._ring, in Earth Engine: ee.Dictionary of the hectares of both areas of FC (ringZones), {ha: {affected,
	// control}}, and of the 5th and 95th percentiles of each fixed layer of MATCH over the affected area at 30 m, {match:
	// {ELEVATION: {value_lo, value_hi}}}, to evaluate and give to ringOf
	function ringInfo(fc, match, strata) {
		function part(n) {
			return fc.filter(ee.Filter.eq('name', n)).geometry();
		}
		var affected = part(RING_NAMES[0]), got = {}, more = {};
		if (strata) {  // services._strata: the lowest elevation of both areas, and the pixels of each stratum in each
			var geom = fc.geometry();
			var elev = image(spec({ref: findEntry('ELEVATION', 'Copernicus').ref}), geom, 30);
			var aspect = image(spec({ref: findEntry('ASPECT', 'Copernicus').ref}), geom, 30);
			var low = ee.Number(elev.reduceRegion({reducer: ee.Reducer.min(), geometry: geom, scale: 30, maxPixels: 1e13,
				tileScale: 4}).values().get(0));
			var base = low.divide(strata.elevation_step).floor().multiply(strata.elevation_step);
			var codes = strataCodes(elev, aspect, base, strata.elevation_step, strata.aspect_classes);
			more.strata = ee.Dictionary({base: base, histograms: codes.reduceRegions({collection: fc,
				reducer: ee.Reducer.frequencyHistogram(), scale: 30, tileScale: 4})
				.aggregate_array('histogram'), names: fc.aggregate_array('name')});
		}
		match.forEach(function (name) {
			var img = image(spec({ref: findEntry(name, RING_MATCH[name]).ref}), affected, 30);
			got[name] = img.reduceRegion({reducer: ee.Reducer.percentile(RING_PERCENTILES, ['lo', 'hi']),
				geometry: affected, scale: 30, maxPixels: 1e13, tileScale: 4});
		});
		return ee.Dictionary({ha: ee.Dictionary({affected: affected.area(RING_MAX_ERROR).divide(1e4),
			control: part(RING_NAMES[1]).area(RING_MAX_ERROR).divide(1e4)}), match: ee.Dictionary(got)}).combine(more);
	}

	// control.is_strata: whether the condition C of where is that of the strata of a control ring
	function isStrata(c) {
		return !!c && typeof c === 'object' && !Array.isArray(c) && 'strata' in c;  // control.is_strata
	}

	// control.strata_codes: ee.Image of the stratum of each pixel: its band of elevation from BASE in steps of STEP, times
	// CLASSES + 1, plus its sector of the aspect (CLASSES sectors centred on the north; CLASSES, the flat pixels without
	// aspect; 1: no aspect)
	function strataCodes(elevation, aspect, base, step, classes) {
		var band = elevation.subtract(base).divide(step).floor().max(0);
		if (classes <= 1) return band.toInt().rename('stratum');
		var width = 360 / classes;
		return band.multiply(classes + 1).add(aspect.add(width / 2).mod(360).divide(width).floor().unmask(classes))
			.toInt().rename('stratum');
	}

	// control.fractions: [{stratum: fraction} of the strata kept, {dropped_share, control_kept, control_share, strata,
	// strata_affected}] of AFFECTED and CONTROL ({stratum: pixels})
	function ringFractions(affected, control, maxDrop) {
		maxDrop = maxDrop === undefined ? RING_MAX_DROP : maxDrop;
		function total(x) { return Object.keys(x).reduce(function (a, k) { return a + x[k]; }, 0); }
		var na = total(affected), nc = total(control);
		var nAffected = Object.keys(affected).filter(function (k) { return affected[k]; }).length;
		if (!na || !nc) {
			return [{}, {dropped_share: 1, control_kept: 0, control_share: 0, strata: 0, strata_affected: nAffected}];
		}
		var ratio = {};
		Object.keys(affected).forEach(function (k) {
			if (affected[k] && control[k]) ratio[k] = (affected[k] / na) / (control[k] / nc);
		});
		var kept = Object.keys(ratio).sort(function (a, b) { return ratio[a] - ratio[b] || Number(a) - Number(b); });
		var covered = kept.reduce(function (a, k) { return a + affected[k] / na; }, 0);
		while (kept.length > 1 && 1 - (covered - affected[kept[kept.length - 1]] / na) <= maxDrop + 1e-12) {
			covered -= affected[kept.pop()] / na;
		}
		var top = kept.length ? Math.max.apply(null, kept.map(function (k) { return ratio[k]; })) : 1, out = {};
		var controlKept = 0;
		kept.forEach(function (k) {
			out[k] = ratio[k] / top;
			controlKept += control[k] * out[k];
		});
		return [out, {dropped_share: pyRound(1 - covered, 4), control_kept: pyRound(controlKept, 1),
			control_share: pyRound(controlKept / nc, 4), strata: kept.length, strata_affected: nAffected}];
	}

	// control.strata_mask: the mask (1) of the pixels kept by the condition C of the strata: those of the affected area
	// (C.affected, an ee.Geometry in the app) in a stratum kept, and those outside it (the control) in a stratum kept with
	// the probability of its fraction (a random number of its seed on a grid of 30 m); IMAGE(name): the fixed layer NAME
	function strataMask(c, image) {
		var st = c.strata, classes = Number(st.aspect_classes || 1);
		var codes = strataCodes(image('ELEVATION'), classes > 1 ? image('ASPECT') : null, Number(st.elevation_from),
			Number(st.elevation_step), classes);
		var keys = Object.keys(st.control).map(Number), frac = Object.keys(st.control).map(function (k) {
			return Number(st.control[k]);
		});
		if (!keys.length) return ee.Image(0).selfMask();
		var supported = codes.remap(keys, keys.map(function () { return 1; }), 0);
		var share = codes.remap(keys, frac, 0);
		var random = ee.Image.random(Number(st.seed || 0)).reproject(ee.Projection('EPSG:4326').atScale(30));
		var inside = ee.Image(0).paint(ee.FeatureCollection([ee.Feature(c.affected)]), 1);
		return inside.multiply(supported).add(inside.not().multiply(random.lt(share))).gt(0);
	}

	// control.BALANCE and SMD_LIMIT: the covariates of the balance of the pixels of both areas (NORTHNESS, the cosine
	// of the aspect) and the |SMD| above which they are not balanced
	var RING_BALANCE = ['ELEVATION', 'SLOPE', 'NORTHNESS'], RING_SMD_LIMIT = 0.25;

	// services._balance_stats, in Earth Engine: ee.FeatureCollection of the areas of FC (ringZones) with the mean and the
	// variance of each covariate of RING_BALANCE at 30 m on the pixels kept by the conditions of where of the spec S
	function ringBalance(fc, s) {
		var geom = fc.geometry();
		var bands = RING_BALANCE.map(function (name) {
			if (name === 'NORTHNESS') {
				return image(spec({ref: findEntry('ASPECT', 'Copernicus').ref}), geom, 30).multiply(Math.PI / 180).cos()
					.rename(name);
			}
			return image(spec({ref: findEntry(name, 'Copernicus').ref}), geom, 30).rename(name);
		});
		var img = ee.Image.cat(bands), m = s && s.where && s.where.length ? whereMask(s, geom, 30) : null;
		if (m) img = img.updateMask(m);
		var red = ee.Reducer.mean().combine({reducer2: ee.Reducer.variance(), sharedInputs: true});
		return img.reduceRegions({collection: fc, reducer: red, scale: 30, tileScale: 4});
	}

	// control.smd: the standardized mean difference of a covariate, or null
	function smd(ma, va, mc, vc) {
		if ([ma, va, mc, vc].some(function (x) { return x === null || x === undefined; })) return null;
		var pooled = Math.sqrt((va + vc) / 2);
		if (pooled === 0) return ma === mc ? 0 : null;
		return (ma - mc) / pooled;
	}

	// control.balance: [{covariate: {affected, control, smd}}, the covariates whose |SMD| is above RING_SMD_LIMIT] of
	// STATS ({name of the area: {'<covariate>_mean', '<covariate>_variance'}})
	function ringBalanceOf(stats) {
		var out = {}, off = [], a = stats[RING_NAMES[0]] || {}, c = stats[RING_NAMES[1]] || {};
		RING_BALANCE.forEach(function (name) {
			var ma = a[name + '_mean'], mc = c[name + '_mean'];
			ma = ma === undefined ? null : ma;
			mc = mc === undefined ? null : mc;
			var d = smd(ma, a[name + '_variance'], mc, c[name + '_variance']);
			out[name] = {affected: ma, control: mc, smd: d === null ? null : pyRound(d, 3)};
			if (d !== null && Math.abs(d) > RING_SMD_LIMIT) off.push(name);
		});
		return [out, off];
	}

	// services._ring, after it: of the evaluated INFO (ringInfo) and the options OPTS, {gap, width, ha: {affected,
	// control}, match: {variable: [p5, p95]}, where: the conditions of where that match the pixels of both areas}; an
	// Error if the ring is empty
	function ringOf(info, opts, affected) {
		var ha = {affected: info.ha.affected || 0, control: info.ha.control || 0}, where = [], matched = {}, strata = null;
		if (!ha.control) {
			throw new Error('the control ring is empty: give a larger width, a smaller gap, or fewer areas in exclude or a ' +
				'larger within');
		}
		opts.match.forEach(function (name) {
			var got = (info.match || {})[name] || {};
			var lo = got.value_lo, hi = got.value_hi;
			if (lo === null || lo === undefined || hi === null || hi === undefined) return;
			matched[name] = [lo, hi];
			where.push({ref: findEntry(name, RING_MATCH[name]).ref, min: lo, max: hi});
		});
		if (opts.strata && info.strata) {  // services._strata: the fractions of the control pixels of each stratum
			var counts = {};
			(info.strata.names || []).forEach(function (n, i) {
				var h = (info.strata.histograms || [])[i] || {}, c = {};
				Object.keys(h).forEach(function (k) { c[String(Math.round(Number(k)))] = h[k]; });
				counts[n] = c;
			});
			var f = ringFractions(counts[RING_NAMES[0]] || {}, counts[RING_NAMES[1]] || {}), control = {};
			Object.keys(f[0]).sort(function (a, b) { return Number(a) - Number(b); }).forEach(function (k) {
				control[k] = pyRound(f[0][k], 6);
			});
			where.push({strata: {elevation_from: info.strata.base, elevation_step: opts.strata.elevation_step,
				aspect_classes: opts.strata.aspect_classes, control: control, seed: RING_SEED}, affected: affected});
			strata = {elevation_step: opts.strata.elevation_step, aspect_classes: opts.strata.aspect_classes};
			for (var k in f[1]) strata[k] = f[1][k];
		}
		var out = {gap: opts.gap, width: opts.width, ha: ha, match: matched, where: where};
		if (strata) out.strata = strata;
		return out;
	}

	// control.MIN_PIXELS, WIDTHS (m), pixels, pixels_text and gap_warning: the pixels of the control with data in the series
	// ROWS, and the texts of a ring with few or none of them at the scale of the series, and of a gap smaller than the pixel
	var RING_MIN_PIXELS = 30, RING_WIDTHS = [2000, 3000, 4000, 5000, 6000, 8000, 10000, 15000, 20000];
	var RING_UNKNOWN = 'unknown', BETTER_SECONDS = 90;  // the search of a wider ring that did not end, and its time

	function ringPixels(rows) {
		return rows.reduce(function (n, r) {
			return r.region === RING_NAMES[1] && r.n_pixels > n ? Math.floor(r.n_pixels) : n;
		}, 0);
	}

	function ringPixelsText(n, scale, gap, width, better) {
		if (n >= RING_MIN_PIXELS) return null;
		var what = 'the control ring (' + pyG(width, 6) + ' m wide, ' + pyG(gap, 6) + ' m from the affected area) has ' +
			(!n ? 'no pixel of ' + pyG(scale, 6) + ' m with data' : n + ' pixel' + (n > 1 ? 's' : '') + ' of ' +
				pyG(scale, 6) + ' m (fewer than ' + RING_MIN_PIXELS + ')');
		what += !n ? ': there is no control to compare with; ' : ': its series is that of a few places, not of the unburnt ' +
			'land around, and may change by chance; ';
		if (better && better !== RING_UNKNOWN) {
			return what + 'give a wider ring, e.g. gap ' + pyG(better.gap, 6) + ' and width ' + pyG(better.width, 6) +
				' (about ' + better.pixels + ' pixels)';
		}
		if (better === RING_UNKNOWN) {
			return what + 'a wider ring with enough of them could not be looked for: try other widths, or use a variable of ' +
				'finer pixels';
		}
		return what + 'no ring of up to ' + RING_WIDTHS[RING_WIDTHS.length - 1] + ' m has ' + RING_MIN_PIXELS + ' of them: ' +
			'use a variable of finer pixels, fewer conditions of where, strata with a larger elevation_step or fewer ' +
			'aspect_classes, or a control area of your own';
	}

	function ringGapWarning(gap, scale) {
		if (!scale || gap >= scale) return null;
		return 'the gap of the control ring (' + pyG(gap, 6) + ' m) is smaller than the pixel (' + pyG(scale, 6) + ' m): the ' +
			'pixels at the edge mix land of the affected area and of the control, which brings their series closer; give a ' +
			'gap of ' + pyG(scale, 6) + ' m or more';
	}

	// services._better_ring: DONE({gap, width, pixels} of the narrowest ring of RING_WIDTHS, wider than that of OPTS
	// (checkRing) around REGIONS, with at least RING_MIN_PIXELS pixels of SCALE m with data in the step SPAN, null if none has,
	// or RING_UNKNOWN if some could not be tried).
	// SPECWITH(where): the spec of the analysis with those conditions too. Three rings at a time
	function betterRing(regions, opts, specWith, metric, scale, crs, span, done) {
		var gap = scale > opts.gap ? Math.ceil(scale / 50) * 50 : opts.gap;
		var widths = RING_WIDTHS.filter(function (w) { return w > opts.width; });
		var known = true, until = Date.now() + 1000 * BETTER_SECONDS;
		if (!widths.length) return done(RING_UNKNOWN);
		function count(width, then) {
			var mine = {};
			for (var k in opts) mine[k] = opts[k];
			mine.gap = gap;
			mine.width = width;
			var fc = ringZones(regions, mine);
			ringInfo(fc, mine.match, mine.strata).evaluate(function (info, error) {
				if (error || !info) return then(null);
				if (!info.ha || !(info.ha.control * 1e4 >= RING_MIN_PIXELS * scale * scale)) return then(0);  // too little land
				try {
					var r = ringOf(info, mine, fc.filter(ee.Filter.eq('name', RING_NAMES[0])).geometry());
					seriesTable(specWith(r.where), fc, metric, 'mean', scale, [span], crs).evaluate(function (got, failed) {
						then(failed || !got ? null : ringPixels(got.features.map(function (f) { return f.properties; })));
					});
				} catch (err) {  // not known
					then(null);
				}
			});
		}
		function batch(k) {
			var part = widths.slice(k, k + 3), got = [], left = part.length;
			if (!left) return done(known ? null : RING_UNKNOWN);
			if (Date.now() > until) return done(RING_UNKNOWN);
			part.forEach(function (width, i) {
				count(width, function (n) {
					got[i] = n;
					left -= 1;
					if (left) return;
					for (var j = 0; j < part.length; j++) {
						if (got[j] === null) known = false;
						else if (got[j] >= RING_MIN_PIXELS) return done({gap: gap, width: part[j], pixels: got[j]});
					}
					batch(k + 3);
				});
			});
		}
		batch(0);
	}

	// control.difference_rows: the rows of the difference affected - control of the series ROWS (those of both, by
	// region and date): a row per date with both values, region 'affected - control' and the value of their difference
	function ringDifference(rows) {
		var by = {}, dates = [], out = [];
		rows.forEach(function (r) {
			if (!by.hasOwnProperty(r.date)) {
				by[r.date] = {};
				dates.push(r.date);
			}
			by[r.date][r.region] = r;
		});
		function has(r) { return r && r.value !== null && r.value !== undefined; }
		function lower(x, y) {  // the coverage of the difference: that of the area with fewer data
			return x === null || x === undefined || y === null || y === undefined ? null : Math.min(x, y);
		}
		dates.sort().forEach(function (d) {
			var a = by[d][RING_NAMES[0]], c = by[d][RING_NAMES[1]];
			if (has(a) && has(c)) {
				var row = {region: RING_NAMES[0] + ' - ' + RING_NAMES[1], date: d, value: a.value - c.value, n_pixels: null,
					n_images: a.n_images === undefined ? null : a.n_images};
				var cover = lower(a.coverage, c.coverage);
				if (cover !== null) row.coverage = cover;
				if (a.partial || c.partial) row.partial = 1;  // the total of one of them is incomplete
				if (a.low_coverage || c.low_coverage) row.low_coverage = 1;  // a warning names the step of one of them
				out.push(row);
			}
		});
		return out;
	}

	// Burn severity (fire.py) ---------------------------------------------------------------------------------------

	var SEVERITY = [  // [class, lowest dNBR of the class, name es, name en]
		[-2, null, 'Rebrote alto', 'Enhanced regrowth, high'],
		[-1, -0.25, 'Rebrote bajo', 'Enhanced regrowth, low'],
		[0, -0.1, 'No quemado', 'Unburned'],
		[1, 0.1, 'Severidad baja', 'Low severity'],
		[2, 0.27, 'Severidad moderada-baja', 'Moderate-low severity'],
		[3, 0.44, 'Severidad moderada-alta', 'Moderate-high severity'],
		[4, 0.66, 'Severidad alta', 'High severity']
	];
	var BURNED = 0.1;
	// colours of the classes of UN-SPIDER (Recommended Practice: Burn Severity Mapping in Google Earth Engine), as
	// fire.COLOURS of the Python package
	var SEVERITY_COLOURS = ['7a8737', 'acbe4d', '0ae042', 'fff70b', 'ffaf38', 'ff641b', 'a41fd6'];

	// fire.RDNBR_SEVERITY: the classes of the RdNBR of Miller & Thode 2007 (their Table 4, without their factor 1000:
	// unchanged < 69, low 69-315, moderate 316-640, high >= 641 there), [class, lowest RdNBR of the class, name es,
	// name en]. 'Unchanged', not 'unburned': one year after the fire the area was indistinguishable from before it
	var RDNBR_SEVERITY = [
		[0, null, 'Sin cambios', 'Unchanged'],
		[1, 0.069, 'Severidad baja', 'Low severity'],
		[2, 0.316, 'Severidad moderada', 'Moderate severity'],
		[3, 0.641, 'Severidad alta', 'High severity']
	];
	var RDNBR_BURNED = 0.069;  // fire.RDNBR_BURNED: the RdNBR from which a pixel changed (class 1, low, and above)
	// fire.RDNBR_COLOURS, of the classes 0 to 3: the colours of UN-SPIDER of the classes of the dNBR of the same name
	// (unburned, low, moderate-high, high), so that both maps read alike (the article draws its classes in grey)
	var RDNBR_COLOURS = ['0ae042', 'fff70b', 'ff641b', 'a41fd6'];
	// fire.RDNBR_RANGE: the range of the colours of the map of the continuous RdNBR (the reversed diverging ramp, like
	// the RBR)
	var RDNBR_RANGE = [-1.2, 1.2];
	var RDNBR_MIN_NBR = 0.001;  // catalog.RDNBR_MIN_NBR: |NBR before| at least 0.001 (Howe et al. 2022)
	// services.BURN_COLUMNS and RDNBR_COLUMNS
	var BURN_COLUMNS = ['region', 'class', 'label', 'dnbr_min', 'dnbr_max', 'ha', 'no_data_ha', 'no_data_percent'];
	var RDNBR_COLUMNS = ['region', 'class', 'label', 'rdnbr_min', 'rdnbr_max', 'ha', 'no_data_ha', 'no_data_percent'];
	// fire.CLASSES: the burn indices with classes: their classes, colours, the value from which a pixel is burned (or
	// changed) and the name of the columns of the limits of their classes (dnbr_min and dnbr_max, rdnbr_min and
	// rdnbr_max)
	var CLASSES = {
		dNBR: {classes: SEVERITY, colours: SEVERITY_COLOURS, burned: BURNED, key: 'dnbr'},
		RdNBR: {classes: RDNBR_SEVERITY, colours: RDNBR_COLOURS, burned: RDNBR_BURNED, key: 'rdnbr'}
	};
	// services.BURN_INDICES and services.BURN_SENSORS: the burn indices and the sensors of each (those of its entries
	// of the catalog: NBR, RBR, RdNBR); RDNBR_MODIS, the collections of MODIS of the RdNBR (COLLECTION of
	// services.burn_severity: Terra, the default, since 2000-02-24, or Aqua, since 2002-07-04)
	var BURN_INDICES = ['dNBR', 'RBR', 'RdNBR'];
	var BURN_SENSORS = {dNBR: ['Sentinel-2', 'Landsat'], RBR: ['Sentinel-2', 'Landsat'],
		RdNBR: ['Sentinel-2', 'Landsat', 'Modis']};
	var RDNBR_MODIS = ['MODIS/061/MOD09GA', 'MODIS/061/MYD09GA'];

	// services.burn_severity: the burn index INDEX ('dNBR' by default, any case) checked with SENSOR and COLLECTION, the
	// same errors without Earth Engine
	function burnIndex(index, sensor, collection) {
		var low = String(index || 'dNBR').toLowerCase();
		var found = BURN_INDICES.filter(function (i) { return i.toLowerCase() === low; })[0];
		if (!found) {
			throw new Error('unknown burn index: use ' + BURN_INDICES.slice(0, -1).join(', ') + ' or ' +
				BURN_INDICES[BURN_INDICES.length - 1]);
		}
		var known = BURN_SENSORS[found].map(function (s) { return s.toLowerCase().replace(/ /g, ''); });
		if (sensor !== null && sensor !== undefined && known.indexOf(String(sensor).toLowerCase().replace(/ /g, '')) < 0) {
			throw new Error('the burn index ' + found + ' is computed with the sensors ' + BURN_SENSORS[found].join(', ') +
				', not ' + sensor + (String(sensor).toLowerCase() === 'modis' ? ': MODIS only with index RdNBR' : ''));
		}
		if (collection && found !== 'RdNBR') {
			throw new Error('collection is only for the index RdNBR with sensor Modis (MODIS/061/MOD09GA, Terra, or ' +
				'MODIS/061/MYD09GA, Aqua)');
		}
		return found;
	}

	// The entry of the catalog that services.burn_severity computes for INDEX with SENSOR (and COLLECTION, the MODIS
	// of the RdNBR: Terra without it), as catalog.find finds it (the first one): the NBR for the dNBR (101 Landsat,
	// 102 Sentinel-2), the RBR (103 Sentinel-2, 104 Landsat) and the RdNBR (144 Sentinel-2, 145 Landsat, 146 MODIS
	// Terra, 147 MODIS Aqua)
	function burnEntry(index, sensor, collection) {
		index = burnIndex(index, sensor, collection);
		var name = index === 'dNBR' ? 'NBR' : index;
		var low = function (s) { return String(s).toLowerCase().replace(/ /g, ''); };
		var found = variables().filter(function (e) {
			return low(e.index) === low(name) && (sensor === null || sensor === undefined || low(e.sensor) === low(sensor)) &&
				(!collection || e.col === collection);
		});
		if (!found.length) {
			throw new Error(name + ' with sensor ' + sensor + (collection ? ' and collection ' + collection : '') +
				' is not in the catalog of MonitorEO');
		}
		return found[0];
	}

	// fire._classes: the classes of INDEX ('dNBR', the default, or 'RdNBR', any case)
	function classesOf(index) {
		var low = String(index || 'dNBR').toLowerCase();
		for (var k in CLASSES) {
			if (k.toLowerCase() === low) return CLASSES[k];
		}
		throw new Error('the burn index ' + index + ' has no classes: use ' + Object.keys(CLASSES).join(' or '));
	}

	// fire.limits of the class in the position I of the classes of INDEX (the dNBR by default): [lowest, highest]
	// value of the index (null at the ends)
	function severityLimits(i, index) {
		var classes = classesOf(index).classes;
		return [classes[i][1], i + 1 < classes.length ? classes[i + 1][1] : null];
	}

	// fire.legend: the classes of INDEX ('dNBR', the default, or 'RdNBR') with their colours, for the legends of the
	// maps: [{value, label (in LANG, 'en' by default, or 'es'), color ('#rrggbb'), <key>_min, <key>_max}] (key: dnbr or
	// rdnbr), from the lowest class to high severity
	function severityLegend(index, lang) {
		var c = classesOf(index);
		return c.classes.map(function (k, i) {
			var lim = severityLimits(i, index);
			var out = {value: k[0], label: lang === 'es' ? k[2] : k[3], color: '#' + c.colours[i]};
			out[c.key + '_min'] = lim[0];
			out[c.key + '_max'] = lim[1];
			return out;
		});
	}

	// fire.class_label: the label of a class C (one of severityLegend or of severityTable) in a legend, with the values
	// of its index: «Low severity (dNBR 0.1 to 0.27)», «High severity (RdNBR ≥ 0.641)»; in LANG 'es' with a decimal
	// comma and «a»: «Severidad baja (RdNBR 0,069 a 0,316)»
	function classLabel(c, lang) {
		var es = lang === 'es';
		function num(v) {  // as '%.4g' of Python, for these values
			var s = v === 0 ? '0' : String(Number(Number(v).toPrecision(4)));
			return es ? s.replace('.', ',') : s;
		}
		function given(v) {
			return v !== null && v !== undefined;
		}
		// a class without them (of a categorical layer, see categoryLegend): its label as it is
		if (!['dnbr_min', 'dnbr_max', 'rdnbr_min', 'rdnbr_max'].some(function (k) { return k in c; })) return c.label;
		var key = 'rdnbr_min' in c || 'rdnbr_max' in c ? 'rdnbr' : 'dnbr';
		var low = c[key + '_min'], high = c[key + '_max'];
		var values = !given(low) ? '< ' + num(high) : !given(high) ? '≥ ' + num(low) :
			num(low) + (es ? ' a ' : ' to ') + num(high);
		return c.label + ' (' + (key === 'rdnbr' ? 'RdNBR' : 'dNBR') + ' ' + values + ')';
	}

	// fire.classify: the class of each pixel of the image VALUE of INDEX ('dNBR', the default, classes -2 to 4; or
	// 'RdNBR', classes 0 to 3), masked as it
	function classify(value, index) {
		var classes = classesOf(index).classes;
		var cls = ee.Image.constant(classes[0][0]);
		classes.slice(1).forEach(function (c) { cls = cls.add(value.gte(c[1])); });
		return cls.updateMask(value.mask()).toInt8().rename('severity');
	}

	// fire.rdnbr: the relative dNBR of Miller & Thode 2007, RdNBR = dNBR / sqrt(|NBR before|), with |NBR before| at
	// least RDNBR_MIN_NBR, on the scale of the dNBR (the article multiplies the NBR by 1000: 0.641 here is 641 there)
	function rdnbr(dnbr, nbrBefore) {
		return dnbr.divide(nbrBefore.abs().max(RDNBR_MIN_NBR).sqrt()).rename('rdnbr');
	}

	// services.burn_severity: {dnbr, severity, nbr_before, nbr_after (an image with these bands), hectares
	// (ee.FeatureCollection of the regions with the grouped hectares of each class)}. With INDEX 'RBR', burnRatio;
	// with 'RdNBR', rdnbrSeverity (BEFORE and AFTER, then, specs of their entries of the catalog: see burnEntry).
	// OFFSET (a number, see burnOffset; null: none) is subtracted from the dNBR before its classes, the RBR and the RdNBR
	function burnSeverity(before, after, regions, scale, crs, index, offset) {
		index = burnIndex(index);
		if (index === 'RBR') return burnRatio(before, after, regions, scale, crs, offset);
		if (index === 'RdNBR') return rdnbrSeverity(before, after, regions, scale, crs, offset);
		var img = comparisonImage(before, after, regions.geometry()).clipToCollection(regions);
		var dnbr = lessOffset(img.select('reference').subtract(img.select('other')).rename('dnbr'), offset);
		var severity = classify(dnbr);
		// the class NO_DATA, the pixels without data: severityTable takes it out
		var stats = classHectares(withNoData(severity.toInt16(), whereMask(before, regions.geometry(), scale)), regions, scale, crs);
		var bands = ['dnbr', 'severity', 'nbr_before', 'nbr_after'];
		return {image: ee.Image.cat([dnbr, severity.toFloat(), img.select('reference'), img.select('other')]).rename(bands),
			hectares: stats};
	}

	// services.burn_severity with index RBR (services._rbr): {image (bands rbr, dnbr, nbr_before, nbr_after), stats
	// (ee.FeatureCollection of the regions with the statistics of the RBR and the hectares with values)}. BEFORE and
	// AFTER are specs of the entry RBR of the catalog (103 Sentinel-2, 104 Landsat)
	var RBR_OFFSET = 1.001;  // catalog.RBR_OFFSET: RBR = dNBR / (NBR before + 1.001)
	var RBR_COLUMNS = ['region', 'mean', 'median', 'std', 'cv', 'p10', 'p90', 'min', 'max', 'ha', 'no_data_ha', 'no_data_percent'];

	// The statistics of services._rbr and services._rdnbr over each region (fire.stats_reducer): mean, median, standard
	// deviation (and from it the coefficient of variation), percentiles 10 and 90, minimum and maximum of the index, and
	// the sum of the hectares with values. The percentiles
	// from a histogram of PERCENTILE_BUCKETS buckets (fire.PERCENTILE_BUCKETS), so that a few outliers do not make them
	// coarse: with the default of Earth Engine, the percentile 10 and the median could be the same value
	var PERCENTILE_BUCKETS = 65536;
	function burnStatsReducer() {
		var percentiles = ee.Reducer.percentile([10, 50, 90], ['p10', 'median', 'p90'], PERCENTILE_BUCKETS);
		return ee.Reducer.mean().combine(percentiles, '', true).combine(ee.Reducer.stdDev(), '', true)
			.combine(ee.Reducer.minMax(), '', true).combine(ee.Reducer.sum(), '', true);
	}

	// services._burn_stats: the burn index VALUE with the bands ha, the hectares of its pixels, and every, those of all the pixels
	// (that the conditions keep: KEPT, or null)
	function withAreas(value, kept) {
		var area = ee.Image.pixelArea().divide(1e4);
		return value.addBands(area.updateMask(value.mask()).rename('ha')).addBands((kept ? area.updateMask(kept) : area).rename('every'));
	}

	// fire.no_data_share: ROW with the hectares NONE without data and their percentage of TOTAL (null without area)
	function withShare(row, none, total) {
		row.no_data_ha = none;
		row.no_data_percent = total ? 100 * none / total : null;
		return row;
	}

	function burnRatio(before, after, regions, scale, crs, offset) {
		var img = comparisonImage(before, after, regions.geometry()).clipToCollection(regions);
		var pre = img.select('reference'), post = img.select('other');
		var dnbr = lessOffset(pre.subtract(post).rename('dnbr'), offset);
		var rbr = dnbr.divide(pre.add(RBR_OFFSET)).rename('rbr');  // fire.rbr
		var stats = withAreas(rbr, whereMask(before, regions.geometry(), scale)).reduceRegions({
			collection: regions, reducer: burnStatsReducer(), scale: scale, crs: crs, tileScale: 4});
		return {image: ee.Image.cat([rbr, dnbr, pre, post]).rename(['rbr', 'dnbr', 'nbr_before', 'nbr_after']),
			stats: stats};
	}

	// the rows of services._rbr from the features of the statistics of burnRatio
	function rbrTable(features) {
		return features.map(function (f) {
			var p = f.properties;
			return withShare({region: String(p.name), mean: p.rbr_mean, median: p.rbr_median, std: p.rbr_stdDev,
				cv: cvNumber(p.rbr_mean, p.rbr_stdDev), p10: p.rbr_p10, p90: p.rbr_p90, min: p.rbr_min, max: p.rbr_max,
				ha: p.ha_sum || 0}, Math.max(0, (p.every_sum || 0) - (p.ha_sum || 0)), p.every_sum);
		});
	}

	// services.burn_severity with index RdNBR (services._rdnbr): {image (bands rdnbr, severity, dnbr, nbr_before,
	// nbr_after), hectares (ee.FeatureCollection of the regions with the grouped hectares of each class of
	// RDNBR_SEVERITY: see severityTable and burnedHa), stats (ee.FeatureCollection of the regions with the statistics of
	// the RdNBR and the hectares with values: see rdnbrTable)}. BEFORE and AFTER are specs of the entry RdNBR of the
	// catalog (144 Sentinel-2, 145 Landsat, 146 MODIS Terra, 147 MODIS Aqua: see burnEntry). Without the offset of the
	// article (the dNBR of an unburned area outside the fire) unless OFFSET gives it (see burnOffset), as the dNBR and
	// the RBR
	function rdnbrSeverity(before, after, regions, scale, crs, offset) {
		var img = comparisonImage(before, after, regions.geometry()).clipToCollection(regions);
		var pre = img.select('reference'), post = img.select('other');
		var dnbr = lessOffset(pre.subtract(post).rename('dnbr'), offset);
		var value = rdnbr(dnbr, pre);
		var severity = classify(value, 'RdNBR');
		var kept = whereMask(before, regions.geometry(), scale);
		var hectares = classHectares(withNoData(severity.toInt16(), kept), regions, scale, crs);
		var stats = withAreas(value, kept).reduceRegions({collection: regions, reducer: burnStatsReducer(),
			scale: scale, crs: crs, tileScale: 4});
		var bands = ['rdnbr', 'severity', 'dnbr', 'nbr_before', 'nbr_after'];
		return {image: ee.Image.cat([value, severity.toFloat(), dnbr, pre, post]).rename(bands), hectares: hectares,
			stats: stats};
	}

	// the rows of the statistics of services._rdnbr (stats) from the features of the statistics of rdnbrSeverity
	function rdnbrTable(features) {
		return features.map(function (f) {
			var p = f.properties;
			return withShare({region: String(p.name), mean: p.rdnbr_mean, median: p.rdnbr_median, std: p.rdnbr_stdDev,
				cv: cvNumber(p.rdnbr_mean, p.rdnbr_stdDev), p10: p.rdnbr_p10, p90: p.rdnbr_p90, min: p.rdnbr_min,
				max: p.rdnbr_max, ha: p.ha_sum || 0}, Math.max(0, (p.every_sum || 0) - (p.ha_sum || 0)), p.every_sum);
		});
	}

	// services._offset: the offset of the dNBR (burnSeverity subtracts it with lessOffset), the median of the dNBR of
	// the pixels of OFFSET_REGIONS (an ee.FeatureCollection: an unburned area near the fire, of the same vegetation; also
	// outside the region of the fire) of SCALE metres in CRS, from the NBR of BEFORE and AFTER (the specs of the fire:
	// the same data, periods, pixel filters and conditions) computed over those regions (Miller & Thode 2007, Parks et
	// al. 2014): an ee.Number, null if they have no pixel with a dNBR (see OFFSET_NONE)
	var OFFSET_NONE = 'offset_region has no pixel with a dNBR (both periods with valid images): give an unburned area ' +
		'with vegetation near the fire, inside the data';
	function burnOffset(before, after, offsetRegions, scale, crs) {
		offsetRegions = ee.FeatureCollection(offsetRegions);
		var img = comparisonImage(before, after, offsetRegions.geometry()).clipToCollection(offsetRegions);
		var dnbr = img.select('reference').subtract(img.select('other')).rename('dnbr');
		return dnbr.reduceRegion({reducer: ee.Reducer.median(), geometry: offsetRegions.geometry(),
			scale: scale, crs: crs, maxPixels: 1e13, tileScale: 4}).get('dnbr');
	}

	// services._offset: the dNBR (an ee.Image) without OFFSET (a number; null or undefined: no offset)
	function lessOffset(dnbr, offset) {
		return offset === null || offset === undefined ? dnbr : dnbr.subtract(Number(offset)).rename('dnbr');
	}

	// fire.table: rows of every class of INDEX ('dNBR', the default, or 'RdNBR') of a region from the GROUPS of the
	// grouped sum of hectares: {region, class, label (in LANG), <key>_min, <key>_max, ha, no_data_ha, no_data_percent} (key: dnbr
	// or rdnbr), with the hectares without data of the region (the class NO_DATA) and their percentage of it in each row
	function severityTable(groups, region, lang, index) {
		var c = classesOf(index);
		var ha = {}, total = 0;
		(groups || []).forEach(function (g) { ha[Math.round(g['class'])] = g.sum; total += g.sum; });
		return c.classes.map(function (k, i) {
			var lim = severityLimits(i, index);
			var row = {region: region, 'class': k[0], label: lang === 'en' ? k[3] : k[2]};
			row[c.key + '_min'] = lim[0];
			row[c.key + '_max'] = lim[1];
			row.ha = ha[k[0]] || 0;
			return withShare(row, ha[NO_DATA] || 0, total);
		});
	}

	// burned_ha of services.burn_severity (dNBR and RdNBR) from the ROWS of severityTable: {region: hectares of the
	// classes from 1 up, burned (dNBR ≥ 0.1) or changed (RdNBR ≥ 0.069)}, every region (0 if none)
	function burnedHa(rows) {
		var out = {};
		rows.forEach(function (r) {
			out[r.region] = (out[r.region] || 0) + (r['class'] >= 1 ? r.ha : 0);
		});
		return out;
	}

	// fire.no_data_of: the hectares without data of each region of ROWS (severityTable, rbrTable or rdnbrTable): [{region, ha, percent,
	// total}]
	function burnNoData(rows) {
		var out = [], of = {};
		rows.forEach(function (r) {
			if (r.no_data_percent === null || r.no_data_percent === undefined) return;
			if (!of[r.region]) out.push(of[r.region] = {region: r.region, ha: r.no_data_ha, percent: r.no_data_percent, total: r.no_data_ha});
			of[r.region].total += r.ha || 0;
		});
		return out;
	}

	// coverage.no_data_percent: '3.3%', '12%', 'less than 0.1%'
	function burnShare(p) {
		return p < 0.1 ? 'less than 0.1%' : p >= 99.5 && p < 100 ? 'more than 99%' : p < 9.95 ? p.toFixed(1) + '%' : p.toFixed(0) + '%';
	}

	// fire.no_data_warning: the warning of the regions of ROWS without data in NO_DATA_WARNED of them or more, noted for the results
	// panel, or null; BEFORE, the spec of the period before the fire
	var NO_DATA_WARNED = 0.05;
	function burnNoDataWarning(before, rows) {
		function whole(x) { return x.toFixed(0).replace(/\B(?=(\d{3})+$)/g, ','); }
		var low = burnNoData(rows).filter(function (r) { return r.percent >= 100 * NO_DATA_WARNED; });
		if (!low.length) return null;
		var names = low.slice(0, 5).map(function (r) {
			return r.region + ' (' + burnShare(r.percent) + ', ' + whole(r.ha) + ' of its ' + whole(r.total) + ' ha)';
		}).join('; ') + (low.length > 5 ? '; and ' + (low.length - 5) + ' more' : '');
		var on = removable(before).map(function (f) { return f.replace('_', ' '); }), e = entryOf(before);
		var why = (on.length ? ['the pixel filter' + (on.length > 1 ? 's' : '') + ' (' + on.join(', ') + ') removed every image there'] : [])
			.concat(e.col === 'LANDSAT' && landsat7Mode(before.quality) ? ['the images of Landsat 7 have stripes without data'] : [], ['there is no image']);
		return noteWarning('The burn severity has no data in a part of: ' + names + ', in one of the two periods or in both: ' + why.join(', or ') + '. ' +
			('class' in rows[0] ? 'The hectares of each class and the burned area' : 'The statistics') +
			' are those of the rest, not of the whole region: more may have burnt there. ' +
			(low.some(function (r) { return r.percent >= 99.95; }) ? 'Where it has no data at all, 0 ha does not mean that nothing burnt. ' : '') +
			'Longer periods, another sensor or fewer pixel filters may give more data.', 'BurnNoData');
	}

	// fire.PERIMETER_MIN_HA: the burned patches of less than these hectares are left out of the perimeter of the burned
	// area, and the unburned islands of less than them inside a patch filled (a minimum mapping unit)
	var PERIMETER_MIN_HA = 1;

	// fire.burned_min: the value of the burn INDEX from which a pixel is in the perimeter: VALUE if given (a number),
	// else that of its classes (dNBR 0.1, RdNBR 0.069); the RBR, without classes, needs VALUE
	function burnedMin(index, value) {
		if (value !== null && value !== undefined && value !== '') return Number(value);
		index = burnIndex(index);
		if (!CLASSES[index]) {
			throw new Error('the ' + index + ' has no classes: give the ' + index + ' from which a pixel is burned, for ' +
				'the perimeter of the burned area');
		}
		return CLASSES[index].burned;
	}

	// fire._rings: the coordinates of POLYGON (a list of rings in the ee.Projection PIXELS) without its holes of less
	// than MIN_M2 square metres (in CRS)
	function perimeterRings(polygon, pixels, crs, minM2) {
		var rings = ee.List(polygon);
		var holes = rings.slice(1).map(function (ring) {
			var area = ee.Geometry.Polygon(ee.List([ring]), pixels, false).area(1, crs);
			return ee.Algorithms.If(area.gte(minM2), ring, null);
		}, true);
		return ee.List([rings.get(0)]).cat(holes);
	}

	// fire.check_keep: which burned patches the perimeter keeps (see burnPerimeter): null (all of them), 'largest' or
	// the point SEED [lon, lat]. An Error, before Earth Engine, with both or with a SEED that is not a point in degrees
	function checkKeep(seed, largest) {
		function truthy(x) {  // as Python: not an empty list, text or dictionary, 0, false, null
			return x !== null && typeof x === 'object' ? Object.keys(x).length > 0 : Boolean(x);
		}
		var none = seed === null || seed === undefined || (Array.isArray(seed) && !seed.length);
		if (!none && truthy(largest)) {
			throw new Error('seed or largest: the patch nearest to a point, or the largest one, not both');
		}
		if (truthy(largest)) return 'largest';
		if (none) return null;
		var point = Array.isArray(seed) && seed.length === 2 ? seed.map(function (v) {  // float(v) of Python
			if (typeof v === 'number' || typeof v === 'boolean') return Number(v);
			var s = typeof v === 'string' ? v.trim() : '';
			return /^[+-]?(\d+\.?\d*|\.\d+)(e[+-]?\d+)?$/i.test(s) ? Number(s) : NaN;
		}) : [NaN, NaN];
		if (isNaN(point[0]) || isNaN(point[1])) {
			throw new Error('seed: a point [lon, lat] in degrees inside or near the fire, e.g. [-3.42, 37.01], not ' +
				JSON.stringify(seed));
		}
		if (!(point[0] >= -180 && point[0] <= 180 && point[1] >= -90 && point[1] <= 90)) {
			throw new Error('seed: [lon, lat] in degrees (longitude -180 to 180, latitude -90 to 90), not ' +
				JSON.stringify(seed));
		}
		return point;
	}

	// fire.perimeter: the perimeter of the burned area of each feature of REGIONS, an ee.FeatureCollection of a
	// MultiPolygon (EPSG:4326) of the connected pixels (eight neighbours) of SCALE metres in CRS of the image VALUE (a
	// burn index) at least BURNED_MIN, without the patches of less than MIN_HA hectares and with the unburned islands of
	// less than MIN_HA filled, with the properties name, ha and patches. KEEP (checkKeep): only the largest patch
	// ('largest'), or that nearest to the point [lon, lat] (the one that contains it, if any)
	function burnPerimeter(value, burnedMinValue, regions, scale, crs, minHa, keep) {
		minHa = minHa === null || minHa === undefined ? PERIMETER_MIN_HA : Number(minHa);
		var burned = ee.Image(value).gte(burnedMinValue).selfMask().rename('burned');
		var minM2 = minHa * 1e4;
		var minPixels = minM2 / (scale * scale);
		// the polygons in the projection of the pixels (geometryInNativeProjection): CRS in units of SCALE metres
		var pixels = ee.Projection(crs).atScale(scale);
		function polygons(f) {
			var g = ee.Feature(f).geometry();
			var coords = ee.List(ee.Algorithms.If(ee.String(g.type()).equals('Polygon'), ee.List([g.coordinates()]),
				g.coordinates()));
			if (!(minM2 > 0)) return coords;  // with 0 ha, every island
			return coords.map(function (p) { return perimeterRings(p, pixels, crs, minM2); });
		}
		return ee.FeatureCollection(regions).map(function (region) {
			var geom = region.geometry();
			var patches = burned.clip(geom).reduceToVectors({geometry: geom, scale: scale, crs: crs,
				geometryType: 'polygon', eightConnected: true, maxPixels: 1e13, tileScale: 4,
				geometryInNativeProjection: true});
			var kept = patches.filter(ee.Filter.gte('count', minPixels));
			if (keep === 'largest') {
				kept = kept.sort('count', false).limit(1);
			} else if (keep) {  // the patch nearest to the point (0 m: the one that contains it)
				var point = ee.Geometry.Point(keep);
				kept = kept.map(function (f) { return f.set('distance', f.geometry().distance(point, scale)); })
					.sort('distance').limit(1);
			}
			var coords = ee.List(kept.iterate(function (f, acc) { return ee.List(acc).cat(polygons(f)); }, ee.List([])));
			var shape = ee.Geometry.MultiPolygon(coords, pixels, false);
			return ee.Feature(shape.transform('EPSG:4326', scale / 10), {name: region.get('name'),
				ha: shape.area(1, crs).divide(1e4), patches: coords.size()});
		});
	}

	// Maps (maps.py) ------------------------------------------------------------------------------------------------

	var DEFAULT_PALETTE = ['000080', '0000FF', '0080FF', '00FFFF', '80FFFF', 'FFFFFF', 'FFFF00', 'FF8000', 'FF0000',
		'800000'];

	function ramp(entry, colours) {
		return (colours || (entry || {}).pm || DEFAULT_PALETTE).map(function (c) { return String(c).replace(/^#/, ''); });
	}

	// maps.LOG_RATIO and LOG_COLOURS: the ramp of a variable with log_ramp is logarithmic when the maximum of the map is
	// LOG_RATIO times its minimum or more, with LOG_COLOURS colours at least and at most (maps.log_size)
	var LOG_RATIO = 10, LOG_COLOURS = [50, 256];

	// maps.is_log: whether the colours of a map of ENTRY from VMIN to VMAX are on a logarithmic scale
	function isLog(entry, vmin, vmax, palette) {
		return Boolean(entry && entry.log_ramp && !palette && vmin > 0 && vmax >= LOG_RATIO * vmin);
	}

	// maps.WATER and BLUE_COLOURS: the blue of the values below blue_below (the water, in the NDVI), and the colours of a
	// ramp with some of them
	var WATER = ['0000ff', '6baed6'], BLUE_COLOURS = 101;

	// maps.blue_colours: the colours from VMIN to VMAX of a PALETTE whose first one is the blue of the water: WATER below
	// VALUE, and the rest of PALETTE from VALUE (or VMIN, if it is higher) to VMAX
	function blueColours(palette, vmin, vmax, value) {
		var above = palette.slice(1), n = BLUE_COLOURS, out = [];
		if (vmin >= value) return above;
		if (vmax <= value) return WATER.slice();
		var first = Math.floor((value - vmin) / (vmax - vmin) * (n - 1) + 1e-9);  // the first colour that is not blue
		if (first === 0) return above;
		for (var i = 0; i < n; i++) {
			out.push(i < first ? colourAt(WATER, first > 1 ? i / (first - 1) : 0) :
				colourAt(above, first < n - 1 ? (i - first) / (n - 1 - first) : 1));
		}
		return out;
	}

	// maps.neutral: the entry E for the colours of values that are not those of its variable (its spread, a count of
	// images): on a linear scale and without the colours with a meaning
	function neutral(e) {
		var out = {};
		for (var k in e) out[k] = e[k];
		if (given(e.blue_below)) out.pm = ramp(e).slice(1);
		out.log_ramp = false;
		out.class_colours = null;
		out.blue_below = null;
		return out;
	}

	// maps.ramp_between: the colours of a map of ENTRY from VMIN to VMAX, or PALETTE
	function rampBetween(entry, vmin, vmax, palette) {
		var colours = ramp(entry, palette);
		if (entry && given(entry.blue_below) && !palette) return blueColours(colours, vmin, vmax, entry.blue_below);
		return isLog(entry, vmin, vmax, palette) ? logColours(colours, vmin, vmax) : colours;
	}

	// maps._colour_at: the colour (hex) at T (0 to 1) of PALETTE, whose colours are evenly spaced
	function colourAt(palette, t) {
		var x = Math.max(0, Math.min(1, t)) * (palette.length - 1);
		var i = Math.min(Math.floor(x), Math.max(palette.length - 2, 0));
		var a = palette[i], b = palette[Math.min(i + 1, palette.length - 1)];
		return [0, 2, 4].map(function (k) {
			var from = parseInt(a.substr(k, 2), 16), to = parseInt(b.substr(k, 2), 16);
			return ('0' + Math.floor(from + (to - from) * (x - i) + 0.5).toString(16)).slice(-2);
		}).join('');
	}

	// maps.log_colours: colours evenly spaced from VMIN to VMAX (as Earth Engine paints a palette) that show PALETTE on a
	// logarithmic scale, without changing the values of the pixels
	function logColours(palette, vmin, vmax) {
		var span = Math.log(vmax / vmin), out = [];
		var n = Math.min(Math.max(Math.ceil(vmax / vmin / 2), LOG_COLOURS[0]), LOG_COLOURS[1]);
		for (var i = 0; i < n; i++) {
			out.push(colourAt(palette, Math.log((vmin + (vmax - vmin) * i / (n - 1)) / vmin) / span));
		}
		return out;
	}

	// maps.legend_colours: the colours of the bar of a map whose PALETTE is that of logColours, evenly spaced on a
	// logarithmic axis from VMIN to VMAX: those that the map paints for each value
	function legendColours(palette, vmin, vmax) {
		var out = [];
		for (var i = 0; i < LOG_COLOURS[0]; i++) {
			out.push(colourAt(palette, (vmin * Math.pow(vmax / vmin, i / (LOG_COLOURS[0] - 1)) - vmin) / (vmax - vmin)));
		}
		return out;
	}

	// maps.STRETCH: the percentiles of the values of a map between which its colour ramp is stretched (default)
	var STRETCH = [1, 99];

	function given(x) {
		return x !== null && x !== undefined && x !== '';
	}

	// maps.check_percentiles: the two percentiles [lo, hi] of PCTS (a list of two numbers, or a text such as '1,99' or
	// '2 98') between which a colour ramp is stretched, 0 <= lo < hi <= 100; DEFAULT (STRETCH if none) without them
	function checkPercentiles(pcts, fallback) {
		if (!given(pcts) || (Array.isArray(pcts) && !pcts.length)) return (fallback || STRETCH).slice();
		var parts = typeof pcts === 'string' ? pcts.trim().split(/[\s,;]+/).filter(function (x) { return x; }) : pcts;
		var nums = Array.isArray(parts) && parts.length === 2 && parts.every(given) ? parts.map(Number) : [];
		if (nums.length !== 2 || !nums.every(isFinite)) {
			throw new Error('percentiles must be two numbers between 0 and 100, e.g. [1, 99], not ' +
				JSON.stringify(pcts));
		}
		if (!(nums[0] >= 0 && nums[0] < nums[1] && nums[1] <= 100)) {
			throw new Error('percentiles must be two numbers 0 <= low < high <= 100, e.g. [1, 99], not [' +
				nums[0] + ', ' + nums[1] + ']');
		}
		return nums;
	}

	// The minimum and maximum of a colour ramp given by the user ([vmin, vmax], null for an end not given): numbers
	// (a decimal comma too), the minimum lower than the maximum
	function checkRange(vmin, vmax) {
		function number(x, name) {
			if (!given(x) || String(x).trim() === '') return null;
			var v = Number(String(x).trim().replace(',', '.'));
			if (!isFinite(v)) throw new Error('the ' + name + ' of the colour range must be a number, not ' + JSON.stringify(x));
			return v;
		}
		var lo = number(vmin, 'minimum'), hi = number(vmax, 'maximum');
		if (lo !== null && hi !== null && hi <= lo) {
			throw new Error('the minimum of the colour range (' + lo + ') must be lower than its maximum (' + hi + ')');
		}
		return [lo, hi];
	}

	// The reducer of the percentiles LO and HI of PCTS, named lo and hi (value_lo, value_hi: those of Earth Engine for
	// a percentile with decimals are not obvious), as maps._reducer
	function stretchReducer(pcts) {
		return ee.Reducer.percentile(pcts, ['lo', 'hi']);
	}

	// The percentiles PCTS (default STRETCH, 1 and 99) of a single band image over REGION ({value_lo, value_hi}), to
	// evaluate: then visParams
	// With COUNTED, also the pixels with data and all those of REGION, or of KEPT (the mask whereMask of the conditions, or
	// null), for noData: {value_count, all_count} (without PCTS, only them: PCTS null)
	function percentiles(img, region, scale, pcts, counted, kept) {
		img = ee.Image(img).rename('value');
		var reducer = counted && pcts === null ? ee.Reducer.count() : stretchReducer(checkPercentiles(pcts));
		if (counted) {
			var every = ee.Image.constant(1);
			img = img.addBands((kept ? every.updateMask(kept) : every).rename('all'));
			if (pcts !== null) reducer = reducer.combine(ee.Reducer.count(), null, true);
		}
		return img.reduceRegion({reducer: reducer, geometry: region, scale: scale, bestEffort: true, maxPixels: 1e6,
			tileScale: 4});
	}

	// maps.no_data_share and coverage.no_data: the pixels of the region without data in a map of the spec S, from the evaluated
	// STATS (percentiles, COUNTED): {percent, of: 'region' or 'kept', why: null, 'value', 'filters' or 'images', filters,
	// compared: null, 'periods', 'z' or 'trend', sum}, or null if they were not counted
	function noData(s, stats, compared) {
		var has = stats && (stats.value_count === undefined ? stats.value : stats.value_count);
		var every = stats && (stats.all_count === undefined ? stats.all : stats.all_count);
		if (!every) return null;
		var percent = Math.max(0, 100 * (1 - (has || 0) / every)), on = removable(s).map(function (f) { return f.replace('_', ' '); });
		return {percent: percent, of: s.where && s.where.length ? 'kept' : 'region', compared: compared || null, filters: on, sum: s.metric === 'sum',
			why: percent <= 0 ? null : masksAreData(s) ? 'value' : on.length ? 'filters' : 'images'};
	}

	// coverage.no_data_text and report_es.no_data: the sentence of SAID (noData) in LANG ('en' or 'es'), or '' without any
	function noDataText(said, lang) {
		if (!said || !said.why) return '';
		var p = said.percent, kept = said.of === 'kept', many = said.filters.length > 1, z = said.compared === 'z', trend = said.compared === 'trend';
		var n = p < 9.95 ? p.toFixed(1) : p.toFixed(0), periods = said.compared === 'periods', out, few;
		if (lang === 'es') {
			out = (p < 0.1 ? 'Menos del 0,1' : p >= 99.5 && p < 100 ? 'Más del 99' : 'El ' + n.replace('.', ',')) + ' % de ' +
				(kept ? 'los píxeles que dejan las condiciones' : 'la región') + ' no tiene';
			if (said.why === 'value') return out + ' ningún valor en el mapa.';
			out += ' datos en ' + (periods ? 'uno de los dos periodos, o en ninguno' : 'el mapa') + ': ';
			few = z ? ', o lo tienen muy pocos años de la referencia' : trend ? ', o lo tienen muy pocos años' : '';
			if (said.why === 'images') return out + 'ninguna imagen tiene ahí un valor' + few + '.';
			var names = said.filters.map(function (f) { return FILTERS_ES[f] || f; }).join(', ');
			return out + (many ? 'los filtros por píxel (' + names + ') quitaron' : 'el filtro por píxel (' + names + ') quitó') +
				' esos píxeles de todas las imágenes, o ' + (said.sum ? 'de demasiadas para una suma completa, o ' : '') + 'ninguna imagen tiene ahí un valor' + few + '. Compáralo con el mapa sin ' +
				(many ? 'los filtros.' : 'el filtro.');
		}
		out = (p < 0.1 ? 'Less than 0.1' : p >= 99.5 && p < 100 ? 'More than 99' : n) + '% of ' +
			(kept ? 'the pixels that the conditions keep have' : 'the region has');
		if (said.why === 'value') return out + ' no value in the map.';
		out += ' no data in ' + (periods ? 'one of the two periods, or in both' : 'the map') + ': ';
		few = z ? ', or too few years of the reference do' : trend ? ', or too few years do' : '';
		if (said.why === 'images') return out + 'no image has a value there' + few + '.';
		return out + 'the pixel filter' + (many ? 's' : '') + ' (' + said.filters.join(', ') + ') removed ' + (kept ? 'them' : 'it') +
			' from every image, or ' + (said.sum ? 'from too many for a whole sum, or ' : '') + 'no image has a value there' + few + '. Compare with the map without the filter' + (many ? 's.' : '.');
	}
	var FILTERS_ES = {clouds: 'nubes', water: 'agua', snow: 'nieve', aerosols: 'aerosoles',
		'view zenith': 'ángulo cenital de visión'};

	// maps.vis_params from the evaluated percentiles STATS ({value_lo, value_hi}) or VMIN and VMAX (either of them, the
	// other end from its percentile); the range of the catalog (ENTRY: minp, maxp; 0 to 1 without them) when Earth
	// Engine could not compute them
	function visParams(stats, entry, palette, vmin, vmax) {
		var lo = stats ? stats.value_lo : null, hi = stats ? stats.value_hi : null;
		if (lo === null || lo === undefined || hi === null || hi === undefined) {
			lo = entry && typeof entry.minp === 'number' ? entry.minp : 0;
			hi = entry && typeof entry.maxp === 'number' ? entry.maxp : 1;
		}
		if (given(vmin)) lo = Number(vmin);
		if (given(vmax)) hi = Number(vmax);
		var ends = ordered(lo, hi, given(vmin), given(vmax));
		return {min: ends[0], max: ends[1], palette: rampBetween(entry, ends[0], ends[1], palette)};
	}

	// maps.ordered: [LO, HI] of a colour ramp, the maximum above the minimum: an error when only one end was given by
	// the user (VMIN_GIVEN, VMAX_GIVEN) and it crosses the other one (the ramp would be painted the other way round);
	// HI a little above LO when they are equal
	function ordered(lo, hi, vminGiven, vmaxGiven, what) {
		if (hi <= lo && Boolean(vminGiven) !== Boolean(vmaxGiven)) {
			throw new Error('the ' + (vminGiven ? 'minimum' : 'maximum') + ' of the colours given, ' +
				(vminGiven ? lo : hi) + ', is beyond the other end of the colours of ' + (what || 'the map') + ' (' +
				(vminGiven ? hi : lo) + '): give both the minimum and the maximum, or other percentiles');
		}
		if (hi === lo) hi = lo + 1e-6;
		return [lo, hi];
	}

	// maps.stretch_of: how a colour ramp was stretched (for its legend): {method: 'percentiles', 'given', 'mixed' (the
	// end GIVEN, 'min' or 'max', by the user, the other from its percentile) or 'catalog' (the percentiles could not be
	// computed), percentiles: PCTS (when they were used)}
	function stretchOf(pcts, vminGiven, vmaxGiven, catalog) {
		if (vminGiven && vmaxGiven) return {method: 'given'};
		if (catalog) return {method: 'catalog'};
		if (vminGiven || vmaxGiven) return {method: 'mixed', percentiles: pcts.slice(), given: vminGiven ? 'min' : 'max'};
		return {method: 'percentiles', percentiles: pcts.slice()};
	}

	// services.spread: whether the values of a map with METRIC (and INTERANNUAL between the years, unless TEMPORAL is
	// 'period') are a spread (SPREAD: standard deviation, coefficient of variation), not in the range of the variable
	function spread(metric, temporal, interannual) {
		var ms = [metric].concat(temporal && temporal !== 'period' ? [interannual] : []);
		return ms.some(function (m) { return SPREAD.indexOf(String(m || '').trim().toLowerCase()) >= 0; });
	}

	// services.ramp_entry: the entry E for the colour ramp of its map: its palette, and the range of its values when
	// Earth Engine cannot compute it, that of the variable or, for a spread, 0 to 100 % for the coefficient of variation
	// and 0 to half the range of the variable for the standard deviation; the data of Earth Engine outside the catalog
	// (e.custom) as they are, without a range in the catalog (0 to 1, as rangeNoteData says)
	function rampEntry(e, metric, temporal, interannual) {
		if (!e || e.custom) return e;
		var wide = spread(metric, temporal, interannual);
		if (!wide && !(metric === 'count' && (e.class_colours || given(e.blue_below)))) return e;
		var out = neutral(e);  // a spread or its images are not the variable
		if (!wide) return out;
		if (isCv(metric) || (temporal && temporal !== 'period' && isCv(interannual))) {
			out.minp = 0;
			out.maxp = 100;
		} else {
			out.minp = 0;
			out.maxp = typeof e.minp === 'number' && typeof e.maxp === 'number' ? (e.maxp - e.minp) / 2 : 1;
		}
		return out;
	}

	// The entry E with its colours on a linear scale, for the maps of a trend (services.trend_map)
	function linearEntry(e) {
		return neutral(e || {});
	}

	// maps.RGB_STRETCH: percentiles of the reflectance of the true colour between which it is stretched; maps.RGB_RANGE:
	// the reflectance of the true colour when they cannot be computed
	var RGB_STRETCH = [2, 98];
	var RGB_RANGE = [0.0, 0.3];

	// The percentiles PCTS (default RGB_STRETCH, 2 and 98) of the bands red, green and blue of a true colour image over
	// REGION ({red_lo, red_hi, green_lo...}; maps.rgb_vis), to evaluate: then rgbVis
	function rgbPercentiles(img, region, scale, pcts) {
		return ee.Image(img).select(RGB_BANDS).reduceRegion({reducer: stretchReducer(checkPercentiles(pcts, RGB_STRETCH)),
			geometry: region, scale: scale, bestEffort: true, maxPixels: 1e6, tileScale: 4});
	}

	// maps.rgb_vis from the evaluated percentiles STATS (or VMIN and VMAX): the three bands stretched together between
	// the lowest percentile low and the highest percentile high of the bands (one range for the three, so that the
	// colours keep their balance); RGB_RANGE without them. {bands, min, max}
	function rgbVis(stats, vmin, vmax) {
		if (vmin === null || vmin === undefined || vmax === null || vmax === undefined) {
			var lows = RGB_BANDS.map(function (b) { return stats ? stats[b + '_lo'] : null; });
			var highs = RGB_BANDS.map(function (b) { return stats ? stats[b + '_hi'] : null; });
			var lo = RGB_RANGE[0], hi = RGB_RANGE[1];
			if (!lows.concat(highs).some(function (v) { return v === null || v === undefined; })) {
				lo = Math.min.apply(null, lows);
				hi = Math.max.apply(null, highs);
			}
			vmin = vmin === null || vmin === undefined ? lo : vmin;
			vmax = vmax === null || vmax === undefined ? hi : vmax;
		}
		if (vmax <= vmin) vmax = vmin + 1e-6;
		return {bands: RGB_BANDS.slice(), min: Number(vmin), max: Number(vmax)};
	}

	// The parameters of an analysis as JSON (parameters.py) ---------------------------------------------------------

	// parameters.ANALYSES: the analyses, the functions of monitoreo.services that compute; PARAMETER_OUTPUTS
	// (readme.NOT_ARGS): the outputs and callbacks of a call, not parameters of what was computed; parameters.META
	var PARAMETER_ANALYSES = ['time_series', 'time_series_to_drive', 'map_layer', 'map_figure', 'rgb_map', 'timelapse',
		'region_stats', 'transect', 'area_by_class', 'export_image', 'download_image', 'download_rgb', 'trend_table',
		'trend_map', 'download_trend', 'compare_series', 'compare_map', 'download_comparison', 'burn_severity',
		'recovery_metrics', 'recovery_map', 'control_ring', 'anomalies', 'image_count', 'breaks_map'];
	var PARAMETER_OUTPUTS = ['csv', 'chart', 'path', 'thumbnail', 'progress', 'log', 'folder', 'tile', 'workers', 'record',
		'wait', 'drive_dir', 'overwrite', 'dry_run', 'quick'];
	var PARAMETER_META = ['monitoreo', 'analysis', 'parameters'];

	// parameters.read: the parameters of SOURCE, a JSON text or an object, as {monitoreo, analysis, parameters}; a flat
	// object ({"analysis": ..., "variable": ...}) is taken too: every key but monitoreo and analysis is a parameter. The
	// app reads no files: their text is pasted
	function readParameters(source) {
		if (typeof source === 'string') {
			var text = source.trim();
			if (text.charAt(0) !== '{') {
				throw new Error((text.length > 60 ? text.slice(0, 60) + '…' : text) + ': not a JSON object of parameters ' +
					'(the app reads no files: paste the text of the file)');
			}
			try {
				source = JSON.parse(text);
			} catch (e) {
				throw new Error('the parameters are not valid JSON: ' + e.message);
			}
		}
		if (!source || typeof source !== 'object' || Array.isArray(source)) {
			throw new Error('the parameters are a JSON object: {"monitoreo": ..., "analysis": ..., "parameters": {...}}');
		}
		var params = source.parameters, out = {}, k;
		if (!params || typeof params !== 'object' || Array.isArray(params)) {
			params = {};
			for (k in source) if (PARAMETER_META.indexOf(k) < 0) params[k] = source[k];
		}
		for (k in params) out[k] = params[k];
		return {monitoreo: source.monitoreo === undefined ? null : source.monitoreo,
			analysis: source.analysis === undefined ? null : source.analysis, parameters: out};
	}

	// json.dumps of VALUE as Python writes it (', ' and ': ' between the items), for parametersText
	function pyJson(value) {
		if (Array.isArray(value)) return '[' + value.map(pyJson).join(', ') + ']';
		if (value && typeof value === 'object') {
			return '{' + Object.keys(value).map(function (k) { return JSON.stringify(k) + ': ' + pyJson(value[k]); })
				.join(', ') + '}';
		}
		return value === undefined ? 'null' : JSON.stringify(value);
	}

	// parameters.text: the parameters that were not applied ([{name, value, reason}]), in a line: 'sensor ("MODIS"):
	// reason; ...'
	function parametersText(notApplied) {
		return (notApplied || []).map(function (p) {
			return p.name + ' (' + pyJson(p.value) + '): ' + p.reason;
		}).join('; ');
	}

	// wiki.HEADINGS: the section of the wiki (Conceptos, Concepts) that explains each variable, its heading in Spanish
	// and in English (DATA: the data of Earth Engine by their ID; dNBR: the burn severity); WIKI_SAME: the variables
	// explained in the section of another one
	var WIKI_HEADINGS = {
		'NDVI': ['NDVI: índice de vegetación de diferencia normalizada', 'NDVI: Normalized Difference Vegetation Index'],
		'EVI': ['EVI: índice de vegetación mejorado', 'EVI: Enhanced Vegetation Index'],
		'LAI': ['LAI: índice de área foliar', 'LAI: Leaf Area Index'],
		'CLre': ['CLre y CLreB7: índice de clorofila del borde rojo', 'CLre and CLreB7: Red-edge Chlorophyll Index'],
		'CLreB7': ['CLre y CLreB7: índice de clorofila del borde rojo', 'CLre and CLreB7: Red-edge Chlorophyll Index'],
		'WAVI': ['WAVI: índice de vegetación ajustado al agua', 'WAVI: Water Adjusted Vegetation Index'],
		'MSAVI2': ['MSAVI2: índice de vegetación ajustado al suelo modificado',
			'MSAVI2: Modified Soil Adjusted Vegetation Index'],
		'GPP': ['GPP y NPP: producción primaria bruta y neta', 'GPP and NPP: gross and net primary production'],
		'TCB': ['TCB, TCG y TCW: Tasseled Cap de Landsat', 'TCB, TCG and TCW: Tasseled Cap of Landsat'],
		'TCG': ['TCB, TCG y TCW: Tasseled Cap de Landsat', 'TCB, TCG and TCW: Tasseled Cap of Landsat'],
		'TCW': ['TCB, TCG y TCW: Tasseled Cap de Landsat', 'TCB, TCG and TCW: Tasseled Cap of Landsat'],
		'Chl-a': ['Chl-a: clorofila a en el agua', 'Chl-a: chlorophyll a in water'],
		'NDCI': ['NDCI: índice de clorofila de diferencia normalizada', 'NDCI: Normalized Difference Chlorophyll Index'],
		'NDWI': ['NDWI: índice de agua de diferencia normalizada', 'NDWI: Normalized Difference Water Index'],
		'LSWI': ['LSWI: índice de agua superficial terrestre', 'LSWI: Land Surface Water Index'],
		'MSI': ['MSI: índice de estrés hídrico', 'MSI: Moisture Stress Index'],
		'NDSI': ['NDSI: índice de nieve de diferencia normalizada', 'NDSI: Normalized Difference Snow Index'],
		'SCF': ['SCF: frecuencia de nieve', 'SCF: snow cover frequency'],
		'SCD': ['SCD: días de nieve', 'SCD: snow cover days'],
		'SMOD': ['SMOD: día de deshielo', 'SMOD: snow melt-out day'],
		'ET': ['ET y LE: evapotranspiración y calor latente', 'ET and LE: evapotranspiration and latent heat'],
		'LST': ['LST: temperatura de la superficie', 'LST: Land Surface Temperature'],
		'ALBEDO': ['ALBEDO', 'ALBEDO'],
		'ARSL': ['ARSL: profundidad óptica de aerosoles', 'ARSL: Aerosol Optical Depth'],
		'NBR': ['NBR y RBR: incendios', 'NBR and RBR: fires'],
		'RdNBR': ['RdNBR: dNBR relativo (incendios)', 'RdNBR: relative dNBR (fires)'],
		'BURNDATE': ['BURNDATE: fecha de quema', 'BURNDATE: burn date'],
		'ELEVATION': ['ELEVATION y SLOPE: elevación y pendiente', 'ELEVATION and SLOPE: elevation and slope'],
		'ASPECT': ['ASPECT: orientación', 'ASPECT: aspect'],
		'TWI': ['TWI: índice topográfico de humedad', 'TWI: topographic wetness index'],
		'CANOPY_HEIGHT': ['CANOPY_HEIGHT y TREE_COVER: altura del dosel y cobertura arbórea',
			'CANOPY_HEIGHT and TREE_COVER: canopy height and tree cover'],
		'CF': ['CF: frecuencia de nubes', 'CF: cloud frequency'],
		'CLIMATE': ['Clima: precipitación, temperatura y balance de agua', 'Climate: precipitation, temperature and water balance'],
		'PDSI': ['PDSI y SPEI: índices de sequía', 'PDSI and SPEI: drought indices'],
		'BIO': ['BIO01 a BIO19: variables bioclimáticas de WorldClim', 'BIO01 to BIO19: bioclimatic variables of WorldClim'],
		'ECOREGION': ['ECOREGION y BIOME: ecorregiones y biomas', 'ECOREGION and BIOME: ecoregions and biomes'],
		'DATA': ['Datos de Earth Engine por su ID', 'Earth Engine data by its ID'],
		'dNBR': ['Severidad de incendios (dNBR)', 'Burn severity (dNBR)']
	};
	var WIKI_SAME = {'LE': 'ET', 'RBR': 'NBR', 'SLOPE': 'ELEVATION', 'BIOME': 'ECOREGION', 'NPP': 'GPP',
		'TREE_COVER': 'CANOPY_HEIGHT', 'LST_NIGHT': 'LST', 'SPEI1': 'PDSI',
		'SPEI3': 'PDSI', 'SPEI6': 'PDSI', 'SPEI12': 'PDSI', 'PRECIP': 'CLIMATE',
		'TMAX': 'CLIMATE', 'TMIN': 'CLIMATE', 'TMEAN': 'CLIMATE', 'PET': 'CLIMATE', 'AET': 'CLIMATE', 'CWD': 'CLIMATE', 'SOILM': 'CLIMATE',
		'VPD': 'CLIMATE', 'BIO01': 'BIO', 'BIO02': 'BIO', 'BIO03': 'BIO', 'BIO04': 'BIO', 'BIO05': 'BIO', 'BIO06': 'BIO',
		'BIO07': 'BIO', 'BIO08': 'BIO', 'BIO09': 'BIO', 'BIO10': 'BIO', 'BIO11': 'BIO', 'BIO12': 'BIO', 'BIO13': 'BIO',
		'BIO14': 'BIO', 'BIO15': 'BIO', 'BIO16': 'BIO', 'BIO17': 'BIO', 'BIO18': 'BIO', 'BIO19': 'BIO'};

	// wiki.anchor: the anchor of a heading in GitHub ('NDVI: Normalized ...' -> 'ndvi-normalized-...')
	function wikiAnchor(title) {
		// the punctuation of the headings (GitHub drops every character that is not a letter, a digit, - or _)
		return String(title).trim().toLowerCase().replace(/[!-,.\/:-@[-^`{-~]/g, '').replace(/ /g, '-');
	}

	// wiki.variable_section: the section of the wiki of VARIABLE (null: the data of Earth Engine by their ID) in LANG
	// ('es' or 'en'): {variable, title, url}, or null
	function wikiSection(variable, lang) {
		var key = !variable ? 'DATA' : WIKI_SAME[variable] || variable;
		var h = WIKI_HEADINGS[key];
		if (!h) return null;
		var es = lang === 'es';
		return {variable: variable || 'Earth Engine data by its ID', title: h[es ? 0 : 1],
			url: CATALOG.about.manual + '/' + (es ? 'Conceptos' : 'Concepts') + '#' + wikiAnchor(h[es ? 0 : 1])};
	}

	return {
		WIKI_HEADINGS: WIKI_HEADINGS, WIKI_SAME: WIKI_SAME, wikiAnchor: wikiAnchor, wikiSection: wikiSection,
		CATALOG: CATALOG, variables: variables, byRef: byRef, nameKey: nameKey, findEntry: findEntry, otherNames: otherNames, number: number,
		unitOf: unitOf, themes: themes, otherThemes: otherThemes,
		PARAMETER_ANALYSES: PARAMETER_ANALYSES, PARAMETER_OUTPUTS: PARAMETER_OUTPUTS, PARAMETER_META: PARAMETER_META,
		readParameters: readParameters, parametersText: parametersText,
		DATA_CATALOG: DATA_CATALOG, COMMUNITY_CATALOG: COMMUNITY_CATALOG, EE_ASSET: EE_ASSET, assetId: assetId,
		UNITS: UNITS, UNIT_WORDS: UNIT_WORDS, DIMENSIONLESS: DIMENSIONLESS, udunitsText: udunitsText,
		customUnit: customUnit, customEntry: customEntry, entryName: entryName, dataStem: dataStem,
		BAND_REDUCERS: BAND_REDUCERS, bandsOf: bandsOf, bandText: bandText, bandWords: bandWords, bandStem: bandStem,
		assetSource: assetSource, assetInfo: assetInfo, fromCollection: fromCollection, communityTheme: communityTheme,
		communityThemes: communityThemes, communityDatasets: communityDatasets, communityRecord: communityRecord,
		staticImage: staticImage, TWI: TWI, twiImage: twiImage, iso: iso, date: date, isDate: isDate, isMonthDay: isMonthDay, windows: windows, bins: bins,
		reducer: reducer, DAYS: DAYS, isDays: isDays, days: days, MELT: MELT, MELT_SEASON: MELT_SEASON, seasonUsed: seasonUsed, isMelt: isMelt, isYearly: isYearly,
		melt: melt, checkStep: checkStep, spans: spans, reduceSpan: reduceSpan,
		composite: composite, TEMPORAL: TEMPORAL,
		QUALITY: QUALITY, FILTERS: FILTERS, MEASURES: MEASURES, measures: measures, filters: filters, fixedFilters: fixedFilters,
		conflicts: conflicts,
		sensorCollection: sensorCollection, spec: spec, entryOf: entryOf, isStatic: isStatic, checkDates: checkDates,
		shortTitle: shortTitle, joinWords: joinWords, joinTitles: joinTitles, dataText: dataText, assetTitle: assetTitle,
		coverageParts: coverageParts, dataSource: dataSource, stepDays: stepDays, checkPeriod: checkPeriod, partialSums: partialSums, markPartial: markPartial,
		datesOfImages: datesOfImages, leastImages: leastImages, thin: thin, thinWarning: thinWarning, gapsOf: gapsOf, comparedGaps: comparedGaps, isSummed: isSummed,
		filteredSum: filteredSum, filteredWarning: filteredWarning, notFilledWarning: notFilledWarning, WHOLE_SUM: WHOLE_SUM,
		imageDays: imageDays, sumDays: sumDays, withMetric: withMetric, unfiltered: unfiltered, stepImage: stepImage,
		partialStarts: partialStarts, wholePeriod: wholePeriod,
		landsatSensors: landsatSensors, unharmonized: unharmonized, sensorsWarning: sensorsWarning, countsOnly: countsOnly,
		filled: filled, filledSpans: filledSpans, filledWarning: filledWarning, seenInPart: seenInPart, withLowest: withLowest, daysInPart: daysInPart, seesDays: seesDays, howOff: howOff, checkLeast: checkLeast,
		masksAreData: masksAreData, MIN_COVERAGE: MIN_COVERAGE, LANDSAT7_FILL: LANDSAT7_FILL, commonOf: commonOf, bothPeriods: bothPeriods, anomalyPart: anomalyPart, referenceStart: referenceStart,
		commonParts: commonParts, checkCommon: checkCommon, commonReference: commonReference,
		checkMinCoverage: checkMinCoverage, MIN_COVERAGE_DEFAULT: MIN_COVERAGE_DEFAULT,
		resetNotes: resetNotes, notes: notes, noteWarning: noteWarning, inOrder: inOrder, ofKind: ofKind, FIRST: FIRST, LAST: LAST, byZones: byZones, zonesDone: zonesDone, withNotes: withNotes, used: used,
		sourceText: sourceText,
		collection: collection, image: image, pinWhere: pinWhere, whereSpecs: whereSpecs, whereMask: whereMask,
		acrossZero: acrossZero,
		LANDCOVER_SHARE: LANDCOVER_SHARE, landcoverClasses: landcoverClasses, landcoverMaps: landcoverMaps,
		landcoverMap: landcoverMap, landcoverYears: landcoverYears, landcoverDefaultYear: landcoverDefaultYear,
		isLandcover: isLandcover, landcoverKeeps: landcoverKeeps, landcoverCheck: landcoverCheck, landcoverCodes: landcoverCodes,
		landcoverMapOf: landcoverMapOf, landcoverZone: landcoverZone, zoneTiles: zoneTiles, zoneError: zoneError,
		landcoverSource: landcoverSource, landcoverKeep: landcoverKeep, landcoverText: landcoverText, landcoverShort: landcoverShort,
		CLASS_SHARE: CLASS_SHARE, CLASS_STATS: CLASS_STATS, CLASS_GAP: CLASS_GAP, classTable: classTable,
		isCategorical: isCategorical, classCodes: classCodes, categoryName: categoryName, categoryLabel: categoryLabel,
		categoryColour: categoryColour, categoryGroupOf: categoryGroupOf, categoryGroupEntry: categoryGroupEntry,
		layerClasses: layerClasses, checkClasses: checkClasses, findClasses: findClasses,
		categoryLegend: categoryLegend, classVis: classVis, categoricalImage: categoricalImage, classesIn: classesIn,
		presentCodes: presentCodes, classCondition: classCondition, classKeep: classKeep, classText: classText,
		checkClassStats: checkClassStats, classConditions: classConditions, classZone: classZone,
		classZoneRows: classZoneRows, emptyZones: emptyZones, classAreaLegend: classAreaLegend, classGroupRows: classGroupRows,
		utmOf: utmOf, spellings: spellings, namePattern: namePattern, referenceDays: referenceDays,
		findProtectedAreas: findProtectedAreas, wdpaRow: wdpaRow, wdpaOutlines: wdpaOutlines, coarseOutlines: coarseOutlines, wdpaGeometries: wdpaGeometries, wdpaRegion: wdpaRegion, wdpaToldApart: wdpaToldApart,
		ecoregionAt: ecoregionAt, bboxRegion: bboxRegion, findAdminUnits: findAdminUnits, adminRegion: adminRegion,
		MUNICIPALITIES: MUNICIPALITIES, ADMIN_DATASETS: ADMIN_DATASETS, municipalityPlain: municipalityPlain,
		findMunicipalities: findMunicipalities, municipalityCodes: municipalityCodes,
		municipalityRegion: municipalityRegion, adminCredits: adminCredits, SEAS: SEAS, SEA_GROUPS: SEA_GROUPS, SEA_GROUP_MAX_ERROR: SEA_GROUP_MAX_ERROR, CITED_REGIONS: CITED_REGIONS,
		seaPlain: seaPlain, findSeas: findSeas, seaCodes: seaCodes, seaRegion: seaRegion, seaAt: seaAt, isSea: isSea,
		seaWarning: seaWarning, validAreaWarning: validAreaWarning, openSeaOnly: openSeaOnly, openSea: openSea, landCounts: landCounts, waterShare: waterShare, landWarning: landWarning, tideCounts: tideCounts, tidalShare: tidalShare, tideWarning: tideWarning, checkTide: checkTide, tideQuality: tideQuality,
		tideFit: tideFit, tideYears: tideYears, tideRows: tideRows, tideNote: tideNote, tideNotTaken: tideNotTaken, openWaterWarning: openWaterWarning, pointInValidArea: pointInValidArea, waterOnlyMask: waterOnlyMask, inValidAreas: inValidAreas, driftWarning: driftWarning, aerosolsWarning: aerosolsWarning, LANDSAT_HOUR: LANDSAT_HOUR, AEROSOLS_LOST: AEROSOLS_LOST, HOUR_LIMITS: [HOUR_OF_PERIODS, HOUR_OF_YEARS], fillable: fillable, LARGE_AREA_KM2: LARGE_AREA_KM2, LARGE_PIXEL: LARGE_PIXEL, isLarge: isLarge,
		defaultScale: defaultScale, TARGET_PIXELS: TARGET_PIXELS,
		islandAt: islandAt, BIOME_MAX_ERROR: BIOME_MAX_ERROR, WITHIN_MAX_ERROR: WITHIN_MAX_ERROR,
		GLOBAL_CRS: GLOBAL_CRS, WIDE_DEGREES: WIDE_DEGREES, regionCrs: regionCrs, biomes: biomes, biomeName: biomeName,
		ecoregionsOfBiome: ecoregionsOfBiome, biomeCodes: biomeCodes, biomeFeature: biomeFeature,
		biomeRegion: biomeRegion, biomeAt: biomeAt, withinRegion: withinRegion,
		TREND_CLASSES: TREND_CLASSES, LANDCOVER_COLOURS: LANDCOVER_COLOURS, checkBreaks: checkBreaks,
		breakClasses: breakClasses, classifyBreaks: classifyBreaks, classifyTrend: classifyTrend, byChance: byChance, chanceShare: chanceShare, chanceText: chanceText, addChance: addChance, areaScale: areaScale,
		classHectares: classHectares, areaRows: areaRows, withNoData: withNoData,
		AREA_STEPS: AREA_STEPS, unusedAreaStep: unusedAreaStep, breakColours: breakColours, classImages: classImages, classSteps: classSteps, cutSteps: cutSteps,
		cutAreas: cutAreas, stepAreaRows: stepAreaRows, markAreas: markAreas, areaSeries: areaSeries, areaSummary: areaSummary, emptySteps: emptySteps,
		splitNoData: splitNoData, lowCoverage: lowCoverage, pairs: pairs, transitionRows: transitionRows, mapsBetween: mapsBetween,
		withSteps: withSteps, splitSteps: splitSteps, methodWarning: methodWarning,
		broadTransitions: broadTransitions, ZONE_STATS: ZONE_STATS, zoneStats: zoneStats, zoneRows: zoneRows, nativeGrid: nativeGrid,
		isCoarse: isCoarse, finePixel: finePixel, reductionPixel: reductionPixel, dataPixels: dataPixels, withDataPixels: withDataPixels, fewPixels: fewPixels,
		dustWarning: dustWarning, hollow: hollow, partial: partial, LOW_COVERAGE: LOW_COVERAGE, duplicatedSpans: duplicatedSpans,
		transectCuts: transectCuts, transectStats: transectStats, transectRows: transectRows, flatAtSeaLevel: flatAtSeaLevel,
		searchCatalog: searchCatalog,
		ANIMATION_STEPS: ANIMATION_STEPS, MAX_FRAMES: MAX_FRAMES, FRAME_COLOURS: FRAME_COLOURS, frameLabel: frameLabel,
		crossesYear: crossesYear, seasonOf: seasonOf, yearName: yearName, stepName: stepName, yearsName: yearsName, shareText: shareText,
		animationSteps: animationSteps, animationFrames: animationFrames, TOTALS: TOTALS,
		animationRange: animationRange, frameUnion: frameUnion,
		STEPS: STEPS, seriesBins: seriesBins, dailyDays: dailyDays, dailyBins: dailyBins, regionInfo: regionInfo,
		autoScale: autoScale, seriesTable: seriesTable, series: series,
		INTERANNUAL: INTERANNUAL, PROFILE_COLUMNS: PROFILE_COLUMNS, PROFILE_META: PROFILE_META, MONTH_ABBR: MONTH_ABBR,
		MONTH_STARTS: MONTH_STARTS, withDoy: withDoy, checkInterannual: checkInterannual, overYears: overYears,
		dayLabel: dayLabel, doyProfile: doyProfile, UDUNITS: UDUNITS, udunits: udunits,
		TREND_STEPS: TREND_STEPS, TREND_TESTS: TREND_TESTS, checkTest: checkTest, trendTest: trendTest, OUTPUTS: OUTPUTS, parts: parts, partKey: partKey, partLabel: partLabel,
		CHANGE_DIRECTIONS: CHANGE_DIRECTIONS, CHANGE_SORTS: CHANGE_SORTS, CHANGE_BANDS: CHANGE_BANDS, LANDTRENDR: LANDTRENDR,
		ABRUPT_YEARS: ABRUPT_YEARS, CHANGE_PIXELS: CHANGE_PIXELS, checkChanges: checkChanges, changeImage: changeImage, changeYearsText: changeYearsText, openStart: openStart,
		FROM_FIRST_SHARE: FROM_FIRST_SHARE, FROM_FIRST_LEFT: FROM_FIRST_LEFT, changeBands: changeBands,
		changeCodes: changeCodes, changeSummary: changeSummary, mainYears: mainYears, changeWarnings: changeWarnings,
		yearlyImages: yearlyImages,
		seasonalBins: seasonalBins, trendImage: trendImage, trendYears: trendYears, defaultMinYears: defaultMinYears,
		checkMinYears: checkMinYears, fewYears: fewYears, fewYearsInfo: fewYearsInfo, fewYearsText: fewYearsText, shortTrendText: shortTrendText,
		MIN_YEARS_MAP: MIN_YEARS_MAP, deseasonalizedImages: deseasonalizedImages,
		deseasonalizedYears: deseasonalizedYears, checkDeseasonalize: checkDeseasonalize, deseasonalize: deseasonalize,
		regionStats: regionStats, regionStatsRows: regionStatsRows, lowCoverageOf: lowCoverageOf, statsLosses: statsLosses, lostText: lostText,
		removable: removable, PRODUCTS: PRODUCTS, LAND_WATER: LAND_WATER, LAND_WATER_LAI: LAND_WATER_LAI, modisLand: modisLand, qualityMask: qualityMask,
		anomalyCheck: anomalyCheck, anomalyOfSeries: anomalyOfSeries, anomalyWarnings: anomalyWarnings, episodeMap: episodeMap,
		anomalyStart: anomalyStart, anomalyExtended: anomalyExtended, strongestFirst: strongestFirst, ANOMALY_COLUMNS: ANOMALY_COLUMNS,
		EPISODE_COLUMNS: EPISODE_COLUMNS, ANOMALY_THRESHOLD: ANOMALY_THRESHOLD, trendVis: trendVis, erfc: erfc, mannKendall: mannKendall,
		FDR_BINS: FDR_BINS, FDR_LOG_MIN: FDR_LOG_MIN, FDR_PIXELS: FDR_PIXELS, FDR_POINTS: FDR_POINTS, checkFdr: checkFdr, fdrEdges: fdrEdges, bhThreshold: bhThreshold,
		fdrHistogram: fdrHistogram, fdrCounts: fdrCounts, fdrApply: fdrApply, fdrNote: fdrNote, roundUp: roundUp,
		nothingHistogram: nothingHistogram, nothingSignificant: nothingSignificant, nothingText: nothingText,
		sen: sen, trendRows: trendRows, checkedMetric: checkedMetric, besideSeries: besideSeries, otherMetricRows: otherMetricRows, otherMetricFailed: otherMetricFailed,
		metricDiffers: metricDiffers, metricWarning: metricWarning, ar1Warning: ar1Warning, changeWarning: changeWarning, changeText: changeText, changeLine: changeLine, zonesAr1Warning: zonesAr1Warning, testWarning: testWarning, TEST_SHORT: TEST_SHORT, holm: holm, zoneDifferences: zoneDifferences, zonesNote: zonesNote, regionDifferences: regionDifferences, zoneSizes: zoneSizes, smallZonesWarning: smallZonesWarning,
		trendZones: trendZones, zonesIn: zonesIn, zonesFound: zonesFound, renamed: renamed, isZone: isZone, withParts: withParts, numbered: numbered, profile: profile,
		comparisonImage: comparisonImage,
		zComparisonImage: zComparisonImage, checkZ: checkZ, Z_BANDS: Z_BANDS, studentP: studentP, studentT: studentT, zThreshold: zThreshold, zStar: zStar,
		detrendLever: detrendLever, DETREND_MIN_YEARS: DETREND_MIN_YEARS, ZMIN_YEARS: ZMIN_YEARS, noNotes: noNotes, inDates: inDates,
		DIVERGING: DIVERGING, diverging: diverging, signs: signs, trendClasses: trendClasses, YEARS: YEARS, SEVERITY: SEVERITY, SEVERITY_COLOURS: SEVERITY_COLOURS, BURNED: BURNED,
		classify: classify, burnSeverity: burnSeverity, severityTable: severityTable, RBR_OFFSET: RBR_OFFSET,
		BURN_COLUMNS: BURN_COLUMNS, burnNoData: burnNoData, burnNoDataWarning: burnNoDataWarning, NO_DATA_WARNED: NO_DATA_WARNED,
		RBR_COLUMNS: RBR_COLUMNS, burnRatio: burnRatio, rbrTable: rbrTable,
		RDNBR_SEVERITY: RDNBR_SEVERITY, RDNBR_COLOURS: RDNBR_COLOURS, RDNBR_BURNED: RDNBR_BURNED,
		RDNBR_RANGE: RDNBR_RANGE, RDNBR_MIN_NBR: RDNBR_MIN_NBR, RDNBR_COLUMNS: RDNBR_COLUMNS, RDNBR_MODIS: RDNBR_MODIS,
		CLASSES: CLASSES, BURN_INDICES: BURN_INDICES, BURN_SENSORS: BURN_SENSORS, burnIndex: burnIndex,
		burnEntry: burnEntry, severityLimits: severityLimits, severityLegend: severityLegend, classLabel: classLabel,
		rdnbr: rdnbr, rdnbrSeverity: rdnbrSeverity, rdnbrTable: rdnbrTable, burnedHa: burnedHa,
		PERIMETER_MIN_HA: PERIMETER_MIN_HA, burnedMin: burnedMin, burnPerimeter: burnPerimeter, checkKeep: checkKeep,
		burnOffset: burnOffset, lessOffset: lessOffset, OFFSET_NONE: OFFSET_NONE,
		stepSizes: stepSizes, regionCounts: regionCounts, ramp: ramp, rampColour: rampColour, transitionChart: transitionChart, STRETCH: STRETCH, checkPercentiles: checkPercentiles, checkRange: checkRange,
		stretchReducer: stretchReducer, stretchOf: stretchOf, frameImages: frameImages, frameRanges: frameRanges,
		ordered: ordered, frameVis: frameVis, percentiles: percentiles, noData: noData, noDataText: noDataText, visParams: visParams, spread: spread,
		rampEntry: rampEntry, linearEntry: linearEntry, isLog: isLog, logColours: logColours, legendColours: legendColours,
		CV: CV, SPREAD: SPREAD, isCv: isCv, cv: cv, cvNumber: cvNumber, statValue: statValue,
		RGB: RGB, RGB_BANDS: RGB_BANDS, RGB_METRICS: RGB_METRICS, RGB_STRETCH: RGB_STRETCH, RGB_RANGE: RGB_RANGE,
		rgbOf: rgbOf, withRgb: withRgb, noTopographic: noTopographic, SNOW_NDSI: SNOW_NDSI,
		HARMONIZE: HARMONIZE, HARMONIZE_OF: HARMONIZE_OF,
		LANDSAT7: LANDSAT7, harmonize: harmonize, landsat7: landsat7, landsat7Mode: landsat7Mode, noHarmonize: noHarmonize,
		checkHarmonize: checkHarmonize, checkLandsat7: checkLandsat7, landsatParts: landsatParts,
		landsat7Warning: landsat7Warning, faultyWarning: faultyWarning,
		SNOW_NDSI_DEFAULT: SNOW_NDSI_DEFAULT, snowNdsi: snowNdsi, snowNdsiOf: snowNdsiOf, VIEW_ZENITH: VIEW_ZENITH,
		VIEW_ZENITH_DEFAULT: VIEW_ZENITH_DEFAULT, viewZenith: viewZenith, viewZenithOf: viewZenithOf,
		noViewZenith: noViewZenith, PERMANENT_WATER: PERMANENT_WATER, colLabel: colLabel,
		waterPermanent: waterPermanent, WATER_MODES: WATER_MODES, waterMode: waterMode, isOff: isOff, permanentLand: permanentLand, waterOccurrence: waterOccurrence, burnQuality: burnQuality, checkMetric: checkMetric, checkRgbMetric: checkRgbMetric, checkRgb: checkRgb,
		mosaic: mosaic, rgbPercentiles: rgbPercentiles, rgbVis: rgbVis,
		stl: stl, STEPS_PER_YEAR: STEPS_PER_YEAR, REFERENCE_YEARS: REFERENCE_YEARS, EQUILIBRIUM: EQUILIBRIUM,
		RECOVERY_COLUMNS: RECOVERY_COLUMNS, pyRound: pyRound, recoveryCheck: recoveryCheck, addYears: addYears,
		yearsBetween: yearsBetween, regular: regular, rollingMedian: rollingMedian, recoveryMetrics: recoveryMetrics,
		anomalies: anomalies, yearlyTrends: yearlyTrends, seasonalAmplitude: seasonalAmplitude,
		recoveryClean: recoveryClean, ofSeries: ofSeries, recoveryDifference: recoveryDifference, recoveryCommon: recoveryCommon, recoveryGaps: recoveryGaps,
		gapsWarning: gapsWarning,
		recoveryRow: recoveryRow, recoveryOf: recoveryOf, annualMasks: annualMasks, yearWindow: yearWindow,
		preFit: preFit, preFitWarning: preFitWarning,
		ringBalance: ringBalance, ringBalanceOf: ringBalanceOf, RING_SMD_LIMIT: RING_SMD_LIMIT,
		RING: RING, RING_MATCH: RING_MATCH, RING_NAMES: RING_NAMES, checkRing: checkRing, ringZones: ringZones,
		ringInfo: ringInfo, ringOf: ringOf, ringDifference: ringDifference, ringPixels: ringPixels,
		ringPixelsText: ringPixelsText, ringGapWarning: ringGapWarning, betterRing: betterRing,
		RING_MIN_PIXELS: RING_MIN_PIXELS, RING_WIDTHS: RING_WIDTHS, RING_UNKNOWN: RING_UNKNOWN, shortReference: shortReference,
		missingReference: missingReference,
		isStrata: isStrata, RECOVERY_DIRECTIONS: RECOVERY_DIRECTIONS, ringFractions: ringFractions, ringDefault: ringDefault, strataCodes: strataCodes, strataMask: strataMask
	};
})();
