// Runs cases with the core of the app (catalog.js and core.js) in Node, for tests/test_gee.py, which runs the same
// cases with the Python package: reads the cases (JSON) from stdin and writes their results (JSON) to stdout.
// Earth Engine: an access token in EE_ACCESS_TOKEN and the project in EE_PROJECT.

var fs = require('fs');
var path = require('path');
var vm = require('vm');

global.ee = require('@google/earthengine');
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(__dirname, f), 'utf8'), {filename: f});
});
var mo = global.MonitorEO;

// The region R of a case (as areas.region): a box, GeoJSON, a protected area, a biome by its code or at a point and,
// with within, only its part inside another region (INSIDE: the geometry of that region, for the biomes)
function regionOf(r, done, inside) {
	if (r.within) {
		return regionOf(r.within, function (error, w) {
			if (error) return done(error);
			var geom = w.geometry(mo.WITHIN_MAX_ERROR), rest = {};
			for (var k in r) if (k !== 'within') rest[k] = r[k];
			regionOf(rest, function (err, fc) { done(err, err ? null : mo.withinRegion(fc, geom)); }, geom);
		});
	}
	if (r.biome_id !== undefined) return done(null, mo.biomeRegion(r.biome_id, inside));
	if (r.biome_at) return done(null, mo.biomeAt(r.biome_at[0], r.biome_at[1], inside));
	if (r.bbox) return done(null, mo.bboxRegion(r.bbox, r.name));
	if (r.geojson) {
		return done(null, ee.FeatureCollection(r.geojson.features.map(function (f) {
			return ee.Feature(ee.Geometry(f.geometry), {name: f.properties.name});
		})));
	}
	mo.wdpaGeometries([r.wdpa_id]).evaluate(function (info, error) {
		if (error) return done(error);
		done(null, mo.wdpaRegion(info));
	});
}

// The spec of the case C: a variable of the catalog (ref) or, with custom ({asset, band, reducer, use, scale, offset,
// unit, terrain, categorical}: band, one or a list of several combined with reducer), data of Earth Engine by its ID, whose entry
// (mo.customEntry) needs the type of the asset and the pixel size of the band (of the first one: mo.assetInfo, as
// variable.native_scale): done(error), with C.spec carrying that entry
function prepare(c, done) {
	var custom = c.spec.custom;
	if (!custom) return done(null);
	mo.assetInfo(custom.asset, function (error, info) {
		if (error) return done(error);
		var s = {};
		for (var k in c.spec) if (k !== 'custom') s[k] = c.spec[k];
		try {
			s.entry = mo.customEntry({asset: info.asset, type: info.type, dated: info.dated, band: custom.band,
				reducer: custom.reducer, use: custom.use, m: info.scales[mo.bandsOf(custom.band)[0]],
				scale: custom.scale, offset: custom.offset, unit: custom.unit, terrain: custom.terrain,
				categorical: custom.categorical});
		} catch (e) {
			return done(e);
		}
		c.spec = s;
		done(null);
	});
}

// Scale, CRS and number of the regions, as the Python package chooses them
function setup(entry, regions, done) {
	ee.Dictionary({info: mo.regionInfo(regions), n: regions.size()}).evaluate(function (d, error) {
		if (error) return done(error);
		done(null, {scale: mo.autoScale(entry, d.info.area), crs: mo.regionCrs(d.info), n: d.n, area: d.info.area});
	});
}

// (REFERENCE: the spec whose years give the mean of each pixel on common pixels, or null)
function seasonalRows(s, regions, step, metric, stat, scale, crs, n, done, area, reference) {
	var sbins = mo.seasonalBins(s, step), left = mo.partialStarts(s, sbins, metric, step);
	var common = reference ? mo.commonParts(mo.withMetric(s, metric), mo.withMetric(reference, metric), step) : null;
	mo.series(s, regions, n, metric, stat, scale, crs, sbins.map(function (b) { return [b[2], b[3]]; }),
		function (error, rows) {
			if (error) return done(error);
			done(null, mo.withParts(rows, sbins, left, s), sbins.map(function (b) { return [b[2], b[3]]; }));
		}, null, null, true, area, common);
}

// The spec of the burn indices: with the burn quality (fire.burn_quality, core.burnQuality: water as the permanent
// water of the JRC, not the water flag of each image, which takes burned land for water), as services.burn_severity
// and the app (ui.js) build it
function burnSpec(spec) {
	var s = {};
	for (var k in spec) s[k] = spec[k];
	s.quality = mo.burnQuality(spec.quality);
	return s;
}

var CASES = {
	series: function (c, regions, done) {
		var s = mo.spec(c.spec), entry = mo.entryOf(s);
		setup(entry, regions, function (error, g) {
			if (error) return done(error);
			function run(steps) {
				mo.series(s, regions, g.n, c.metric, c.stat, g.scale, g.crs, steps, function (err, rows) {
					done(err, {rows: rows, scale: g.scale});
				}, null, null, false, g.area);
			}
			if (c.step !== 'daily') return run(mo.seriesBins(s, c.step));
			mo.dailyDays(s, regions.geometry()).evaluate(function (days, err) {
				if (err) return done(err);
				run(mo.dailyBins(days));
			});
		});
	},
	trends: function (c, regions, done) {
		var s = mo.spec(c.spec), entry = mo.entryOf(s);
		setup(entry, regions, function (error, g) {
			if (error) return done(error);
			seasonalRows(s, regions, c.step, c.metric, c.stat, g.scale, g.crs, g.n, function (err, yearly, steps) {
				if (err) return done(err);
				yearly = mo.seenInPart(mo.withMetric(s, c.metric), yearly, steps, c.step, null, c.stat, true).rows;
				done(null, {rows: mo.trendRows(yearly, c.step, mo.windows(s.period, s.season)[0][0], 'en'), yearly: yearly});
			}, g.area, c.common ? s : null);
		});
	},
	compare: function (c, regions, done) {
		var ref = mo.spec(c.spec), other = mo.spec(c.spec);
		other.period = c.other;
		other.where = mo.pinWhere(ref.where, ref.period[0], ref.period[1]);  // services.same_area
		setup(mo.entryOf(ref), regions, function (error, g) {
			if (error) return done(error);
			seasonalRows(ref, regions, c.step, c.metric, c.stat, g.scale, g.crs, g.n, function (e1, a, sa) {
				if (e1) return done(e1);
				seasonalRows(other, regions, c.step, c.metric, c.stat, g.scale, g.crs, g.n, function (e2, b, sb) {
					if (e2) return done(e2);
					a.forEach(function (r) { r.period = 'reference'; });
					b.forEach(function (r) { r.period = 'other'; });
					var spec = mo.bothPeriods(ref, other), rows = a.concat(b), steps = sa.concat(sb), noted = mo.noNotes();
					// as the app (ui.js compareSeries): the filter of the lowest step of both
					mo.withLowest(spec, c.metric, rows, steps, {}, regions, g.scale, g.crs, g.area, function () {
						mo.withNotes(noted, function () {
							var both = mo.seenInPart(mo.withMetric(spec, c.metric), rows, steps, c.step, null, c.stat, true).rows;
							var out = {profile: mo.profile(both.slice(0, a.length), both.slice(a.length))};
							if (c.warned) out.warnings = noted.warnings;
							done(null, out);
						});
					});
				}, g.area, c.common ? ref : null);
			}, g.area, c.common ? ref : null);
		});
	},
	// the annual series of the anomalies (services.anomalies) without the steps that see a part of the region, with c.common
	// on common pixels, and its warnings
	seen_in_part: function (c, regions, done) {
		mo.resetNotes();
		var s = mo.withMetric(mo.spec(c.spec), c.metric), steps = mo.seriesBins(s, 'annual'), parts = {}, noted = mo.notes();
		steps.forEach(function (st) { parts[st[0]] = 0; });
		var common = c.common ? mo.commonOf(s, steps, steps, parts, 'annual') : null;
		setup(mo.entryOf(s), regions, function (error, g) {
			if (error) return done(error);
			mo.withNotes(noted, function () {
				mo.series(s, regions, g.n, c.metric, 'mean', g.scale, g.crs, steps, function (err, rows) {
					if (err) return done(err);
					mo.withNotes(noted, function () {
						rows = mo.markPartial(s, rows, steps, [], true);
						var out = mo.seenInPart(s, rows, steps, 'annual', c.min_coverage, 'mean', true);
						done(null, {rows: out.rows.map(function (r) {
							return {region: r.region, date: r.date, value: r.value, coverage: r.coverage};
						}), partial_steps: out.partial.map(function (p) {
							var o = {region: p.region, step: p.step, label: p.label, coverage: p.coverage, left_out: p.left_out};
							if (p.data_from) { o.data_from = p.data_from; o.data_to = p.data_to; }
							return o;
						}), warnings: noted.warnings});
					});
				}, null, null, true, g.area, common, {left: [], least: c.min_coverage});
			});
		});
	},
	// services.region_stats without zones: the statistics of the map, its coverage and its warnings
	region_stats: function (c, regions, done) {
		var s = mo.spec(c.spec), entry = mo.entryOf(s);
		setup(entry, regions, function (error, g) {
			if (error) return done(error);
			var img = mo.image(s, regions.geometry());
			mo.regionStats(img, regions, g.scale, g.crs, entry, g.area, s).evaluate(function (fc, err) {
				if (err) return done(err);
				var rows = mo.regionStatsRows(fc.features);
				mo.resetNotes();
				mo.lowCoverageOf(s, rows);
				done(null, {rows: rows, warnings: mo.notes().warnings});
			});
		});
	},
	percentiles: function (c, regions, done) {
		var s = mo.spec(c.spec), geom = regions.geometry();
		var img = c.difference ? (function () {
			var other = mo.spec(c.spec);
			other.period = c.difference;
			other.where = mo.pinWhere(s.where, s.period[0], s.period[1]);  // services.same_area
			return c.z ? mo.zComparisonImage(s, other, geom).select('z') :
				mo.comparisonImage(s, other, geom).select('difference');
		})() : mo.image(s, geom);
		mo.percentiles(img.clipToCollection(regions), geom, Number(mo.entryOf(s).m)).evaluate(function (st, error) {
			done(error, st);
		});
	},
	// the area of each class of a categorical layer (services.area_by_class without breaks): the classes with area, the
	// ecoregions with their biome, on the grid of classes.scale_for in the CRS of the regions (timeseries.region_crs)
	class_areas: function (c, regions, done) {
		var s = mo.spec(c.spec), e = mo.entryOf(s), geom = regions.geometry();
		ee.Dictionary({info: mo.regionInfo(regions)}).evaluate(function (d, error) {
			if (error) return done(error);
			var scale = mo.areaScale(Number(e.m), d.info.area);
			mo.classHectares(mo.image(s, geom).rename('class'), regions, scale, mo.regionCrs(d.info))
				.evaluate(function (fc, err) {
					if (err) return done(err);
					var legend = mo.classAreaLegend(e, fc.features, 'en');
					done(null, {rows: mo.areaRows(fc.features, legend, {}), scale: scale});
				});
		});
	},
	// the area of each class of the breaks in each step (services.area_by_class with breaks and step, areasByStep of ui.js)
	area_steps: function (c, regions, done) {
		var s = mo.withMetric(mo.spec(c.spec), c.metric), e = mo.entryOf(s), geom = regions.geometry();
		ee.Dictionary({info: mo.regionInfo(regions)}).evaluate(function (d, error) {
			if (error) return done(error);
			var scale = mo.areaScale(Number(e.m), d.info.area), steps = mo.seriesBins(s, c.step);
			var legend = mo.breakClasses(c.breaks, c.unit || '', 'en').map(function (k) { return [k[0], k[1], {value_from: k[2], value_to: k[3]}]; });
			var images = mo.classImages(s, geom, steps, c.breaks, mo.whereMask(s, geom, scale));
			var left = mo.partialSums(s, steps, c.metric, false, null, c.step);
			mo.regionCounts(s, regions, steps, function (n, err) {
				if (err) return done(err);
				mo.classSteps(images, legend.map(function (k) { return k[0]; }), regions, mo.reductionPixel(e, scale, d.info.area),
					mo.regionCrs(d.info), function (fault, byStep) {
						if (fault) return done(fault);
						var rows = mo.stepAreaRows(steps, byStep, legend, n);
						var noted = {warnings: [], data: [], landsat: {}};
						mo.withLowest(s, c.metric, mo.areaSeries(rows, legend.length), steps, {}, regions, scale, mo.regionCrs(d.info), d.info.area,
							function () {
								mo.withNotes(noted, function () { mo.markAreas(s, rows, legend.length, steps, c.step, left); });
								var out = {rows: rows, summary: mo.areaSummary(rows, c.step, s.season), scale: scale};
								if (c.warned) out.warnings = noted.warnings.filter(function (w) { return w.indexOf(' steps of ') > 0; });
								done(null, out);
							});
					});
			});
		});
	},
	// the area of each class of the trend (services.area_by_class with trend), with p < 0.05 or a false discovery rate (fdr), and
	// the hectares expected by chance (areaByClass of ui.js)
	area_trend: function (c, regions, done) {
		var s = mo.spec(c.spec), e = mo.entryOf(s), geom = regions.geometry(), m = Number(e.m);
		var trend = mo.trendImage(s, geom, c.step, c.part, c.metric, null, c.test);
		ee.Dictionary({info: mo.regionInfo(regions)}).evaluate(function (d, error) {
			if (error) return done(error);
			var scale = mo.areaScale(m, d.info.area);
			if (!c.fdr) return areas(null);
			mo.fdrHistogram(trend, geom, m).evaluate(function (h, err) {
				if (err) return done(err);
				areas(mo.bhThreshold(mo.fdrCounts(h), c.fdr));
			});
			function areas(info) {
				var img = mo.withNoData(mo.classifyTrend(trend, 0.05, info), mo.whereMask(s, geom, scale));
				mo.classHectares(img, regions, mo.reductionPixel(e, scale, d.info.area), mo.regionCrs(d.info))
					.evaluate(function (fc, fault) {
						if (fault) return done(fault);
						mo.splitNoData(fc.features);
						var rows = mo.areaRows(fc.features, mo.TREND_CLASSES.map(function (k) { return [k[0], k[1], {}]; }), {});
						var chance = mo.byChance(rows, 0.05, c.test, mo.trendYears(s, c.step, c.part), info);
						done(null, {rows: info ? rows : mo.addChance(rows, chance ? chance.share : 0.05), p_star: info && info.p_star, text: mo.chanceText(chance, 'en')});
					});
			}
		});
	},
	// the true colour of the images of a variable (services.rgb_map): the percentiles 2 and 98 of its bands
	rgb_percentiles: function (c, regions, done) {
		var s = mo.spec(c.spec), geom = regions.geometry();
		var img = mo.image(s, geom, null, true).clipToCollection(regions);
		mo.rgbPercentiles(img, geom, Number(mo.entryOf(s).m)).evaluate(function (st, error) {
			done(error, st);
		});
	},
	trend_image: function (c, regions, done) {
		var s = mo.spec(c.spec), geom = regions.geometry();
		mo.trendImage(s, geom, c.step, c.part, c.metric, c.min_years, c.test).reduceRegion({reducer: ee.Reducer.mean(), geometry: geom,
			scale: Number(mo.entryOf(s).m), bestEffort: true}).evaluate(function (st, error) { done(error, st); });
	},
	// the change map of LandTrendr (services.breaks_map): the mean of its bands, and the hectares of its summary
	changes: function (c, regions, done) {
		var s = mo.spec(c.spec), geom = regions.geometry(), m = Number(mo.entryOf(s).m);
		var span = s.period.map(function (d) { return Number(d.slice(0, 4)); });
		var img = mo.changeImage(mo.yearlyImages(s, geom, 'annual', 0, c.metric), mo.checkChanges(c.options, span[0], span[1]));
		mo.changeBands(img).reduceRegion({reducer: ee.Reducer.mean(), geometry: geom, scale: m, crs: 'EPSG:32630',
			maxPixels: 1e9, tileScale: 4}).evaluate(function (st, error) {
			if (error) return done(error);
			mo.classHectares(mo.changeCodes(img), ee.FeatureCollection([ee.Feature(geom)]), m, 'EPSG:32630')
				.evaluate(function (fc, err) {
					if (err) return done(err);
					var f = mo.changeSummary(fc.features);
					done(null, {bands: st, ha: f.ha, no_vertex_ha: f.no_vertex_ha, modelled_ha: f.modelled_ha, from_first_ha: f.from_first_ha,
						starts: f.starts});
				});
		});
	},
	// the pixels that the map of a trend leaves out for their few years (services._few_years)
	few_years: function (c, regions, done) {
		var s = mo.spec(c.spec), m = Number(mo.entryOf(s).m), least = mo.checkMinYears(c.min_years, mo.trendYears(s, c.step, c.part));
		mo.fewYears(mo.trendImage(s, regions.geometry(), c.step, c.part, c.metric, 1), regions, m, least, c.sample)
			.evaluate(function (counts, error) { done(error, mo.fewYearsInfo(counts, least, m, c.sample)); });
	},
	// the steps with a gap of the collection, for a map (services._gaps)
	gaps: function (c, regions, done) {
		var s = mo.spec(c.spec);
		s.metric = c.metric;
		mo.resetNotes();
		mo.gapsOf(s, regions.geometry(), mo.seriesBins(s, c.step), true, function (found) {
			done(null, {steps: found.map(function (st) { return st[0]; }), warnings: mo.notes().warnings});
		});
	},
	burn: function (c, regions, done) {
		var before = mo.spec(burnSpec(c.spec)), after = mo.spec(burnSpec(c.spec));
		after.period = c.after;
		var entry = mo.entryOf(before);
		setup(entry, regions, function (error, g) {
			if (error) return done(error);
			mo.burnSeverity(before, after, regions, Number(entry.m), g.crs).hectares.evaluate(function (fc, err) {
				if (err) return done(err);
				var rows = [];
				fc.features.forEach(function (f) {
					rows = rows.concat(mo.severityTable(f.properties.groups, String(f.properties.name), 'en'));
				});
				done(null, {classes: rows});
			});
		});
	},
	burn_rbr: function (c, regions, done) {
		var before = mo.spec(burnSpec(c.spec)), after = mo.spec(burnSpec(c.spec));
		after.period = c.after;
		var entry = mo.entryOf(before);
		setup(entry, regions, function (error, g) {
			if (error) return done(error);
			mo.burnRatio(before, after, regions, Number(entry.m), g.crs).stats.evaluate(function (fc, err) {
				if (err) return done(err);
				done(null, {stats: mo.rbrTable(fc.features)});
			});
		});
	},
	// the perimeter of the burned area (services.burn_severity with perimeter, mo.burnPerimeter) of the index of the
	// case (dNBR, or the RBR with its burned_min): its hectares and patches in each region
	burn_perimeter: function (c, regions, done) {
		var before = mo.spec(burnSpec(c.spec)), after = mo.spec(burnSpec(c.spec));
		after.period = c.after;
		var entry = mo.entryOf(before);
		setup(entry, regions, function (error, g) {
			if (error) return done(error);
			var scale = Number(entry.m), rbr = c.index === 'RBR';
			var out = rbr ? mo.burnRatio(before, after, regions, scale, g.crs) :
				mo.burnSeverity(before, after, regions, scale, g.crs);
			var value = out.image.select(rbr ? 'rbr' : 'dnbr');
			mo.burnPerimeter(value, mo.burnedMin(c.index, c.burned_min), regions, scale, g.crs, c.min_ha).evaluate(
				function (fc, err) {
					if (err) return done(err);
					var ha = {}, patches = {};
					fc.features.forEach(function (f) {
						ha[String(f.properties.name)] = f.properties.ha;
						patches[String(f.properties.name)] = f.properties.patches;
					});
					done(null, {perimeter_ha: ha, perimeter_patches: patches});
				});
		});
	},
	// the RdNBR of Miller & Thode 2007 (services._rdnbr), of the entry of the spec (Sentinel-2, Landsat, MODIS Terra
	// or Aqua): the hectares of its classes, the changed area and the statistics of the RdNBR of each region
	burn_rdnbr: function (c, regions, done) {
		var before = mo.spec(burnSpec(c.spec)), after = mo.spec(burnSpec(c.spec));
		after.period = c.after;
		var entry = mo.entryOf(before);
		setup(entry, regions, function (error, g) {
			if (error) return done(error);
			var out = mo.burnSeverity(before, after, regions, Number(entry.m), g.crs, 'RdNBR');
			// one evaluate for each collection, as the app: in an ee.Dictionary, a FeatureCollection has no features
			out.hectares.evaluate(function (hectares, err) {
				if (err) return done(err);
				out.stats.evaluate(function (st, err2) {
					if (err2) return done(err2);
					var rows = [];
					hectares.features.forEach(function (f) {
						rows = rows.concat(mo.severityTable(f.properties.groups, String(f.properties.name), 'en', 'RdNBR'));
					});
					var answer = {classes: rows, burned_ha: mo.burnedHa(rows), stats: mo.rdnbrTable(st.features)};
					if (c.warned) answer.warnings = [mo.burnNoDataWarning(before, rows)];  // the pixels without data
					done(null, answer);
				});
			});
		});
	}
};

function main(cases) {
	var results = {};
	var names = Object.keys(cases);
	function next(i) {
		if (i === names.length) {
			process.stdout.write(JSON.stringify(results));
			return;
		}
		var c = cases[names[i]];
		regionOf(c.region, function (error, regions) {
			if (error) {
				results[names[i]] = {error: String(error)};
				return next(i + 1);
			}
			prepare(c, function (err) {
				if (err) {
					results[names[i]] = {error: String(err)};
					return next(i + 1);
				}
				(function run(again) {
					try {
						CASES[c.kind](c, regions, function (e, out) {
							results[names[i]] = e ? {error: String(e)} : out;
							next(i + 1);
						});
					} catch (e) {
						if (e.fill && again) {  // quality landsat7 'fill', as fillFirst in the panel
							return mo.filled(e.fill.spec, e.fill.region, 1, e.fill.steps, {}, function (failed) {
								if (!failed) return run(false);
								results[names[i]] = {error: String(failed)};
								next(i + 1);
							});
						}
						results[names[i]] = {error: String(e.stack || e)};
						next(i + 1);
					}
				}(true));
			});
		});
	}
	next(0);
}

var input = fs.readFileSync(0, 'utf8');
ee.data.setAuthToken(null, 'Bearer', process.env.EE_ACCESS_TOKEN, 3600, [], function () {
	ee.initialize(null, null, function () { main(JSON.parse(input)); }, function (e) {
		process.stderr.write('cannot connect to Earth Engine: ' + e + '\n');
		process.exit(1);
	}, null, process.env.EE_PROJECT);
}, false);
