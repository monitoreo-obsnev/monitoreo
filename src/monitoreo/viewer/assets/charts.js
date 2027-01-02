// Charts of the reports, made with Vega-Lite from the CSV of each result: time series (with the Sen lines of their
// trends, or a line per year over the days of the year), the seasonal profile of one or two variables by day of the
// year (on two y axes), trends of each part of the year, comparison of two periods and burn severity (the area of each
// class), the images and the valid observations of each step (image_count), the changes of the broad land covers
// from a year to another (area_by_class with other_year), each with its table; or only a table (the statistics of the
// RBR of each region).
'use strict';

MO.chart = (() => {
	const {el} = MO;
	const L = MO.L || ((en) => en);  // the text in the language of the page (common.js), English without it
	const NUMERIC = new Set(['value', 'n_pixels', 'n_images', 'n', 'tau', 'z', 'p_value', 'slope', 'intercept', 'first_year',
		'last_year', 'reference', 'other', 'difference', 'std_reference', 'std_other', 'n_reference', 'n_other',
		'class', 'dnbr_min', 'dnbr_max',
		'rdnbr_min', 'rdnbr_max', 'ha', 'scale_m', 'mean', 'median', 'std', 'cv', 'p10', 'p90', 'min', 'max', 'percent',
		'value_from', 'value_to', 'year', 'zone', 'zone_from', 'zone_to', 'zone_ha', 'zone_percent', 'p25', 'p50', 'p75', 'p5', 'p95', 'distance_m',
		'lon', 'lat', 'elevation', 'n_pixels', 'doy', 'n_years', 'mode', 'group', 'count', 'n_ratio', 'r1', 'p_ar1', 'phi', 'p_change', 'change_year',
		'slope_until', 'p_until', 'value_until', 'slope_since', 'p_since', 'value_since', 'step_year', 'slope_other', 'p_other', 'observations', 'observations_all',
		'coverage', 'coverage_reference', 'coverage_other', 'partial', 'low_coverage', 'no_data_ha', 'no_data_percent', 'by_chance_ha', 'reference_median', 'reference_mad', 'S95', 'minimum_effect', 'impact', 'impact_pct', 'impact_mad',
		'DIT_years', 'RRT_years', 'RET_years', 'recovered_pct', 'z_min_first_year', 'z_max_first_year',
		'steps_abs_z_over_2_after', 'sen_before', 'p_before', 'sen_after', 'p_after', 'amplitude_before',
		'amplitude_after', 'gaps', 'equilibrium']);  // those of the recovery (services.RECOVERY_COLUMNS)
	const COLUMNS = MO.es ? {
		region: 'Región', date: 'Fecha', value: 'Valor', n_images: 'Imágenes', n_pixels: 'Píxeles válidos',
		label: 'Parte del año', n: 'Años', tau: 'τ', z: 'Z', p_value: 'Valor p', significant: 'Significativa',
		slope: 'Pendiente', intercept: 'Valor inicial', first_year: 'Primer año', last_year: 'Último año',
		reference: 'Referencia', other: 'Otro periodo', difference: 'Diferencia', n_reference: 'Años (ref.)',
		std_reference: 'Desv. típica entre años (ref.)', std_other: 'Desv. típica entre años (otro)',
		n_other: 'Años (otro)', class: 'Clase', dnbr_min: 'dNBR desde', dnbr_max: 'dNBR hasta', rdnbr_min: 'RdNBR desde',
		rdnbr_max: 'RdNBR hasta', ha: 'Hectáreas', mean: 'Media', median: 'Mediana', std: 'Desviación típica',
		cv: 'Coeficiente de variación (%)', p10: 'Percentil 10',
		p90: 'Percentil 90', min: 'Mínimo', max: 'Máximo', percent: '% de la superficie con clases',
		landcover: 'Cubierta del suelo', value_from: 'Desde', value_to: 'Hasta', map: 'Mapa', year: 'Año',
		from_label: 'Desde (primer año)', to_label: 'A (otro año)', other_year: 'Otro año',
		zone_label: 'Zona', zone_ha: 'Superficie de la zona (ha)', zone_percent: '% de la superficie', p25: 'Percentil 25', p50: 'Mediana (percentil 50)', p75: 'Percentil 75',
		p5: 'Percentil 5', p95: 'Percentil 95', distance_m: 'Distancia (m)', lon: 'Longitud', lat: 'Latitud',
		elevation: 'Altitud (m)', variable: 'Variable', part: 'Paso del año', doy: 'Día del año',
		n_years: 'Años', mode: 'Clase mayoritaria', mode_label: 'Clase mayoritaria (nombre)', group: 'Bioma (código)',
		group_label: 'Bioma', count: 'Píxeles', n_ratio: 'n/n*', r1: 'r1 (TFPW)', p_ar1: 'p (MK-AR1)', phi: 'φ',
		p_change: 'p del cambio de pendiente', change_year: 'Cambia hacia', slope_until: 'Pendiente hasta entonces', p_until: 'p hasta entonces',
		slope_since: 'Pendiente desde entonces', p_since: 'p desde entonces', step_year: 'O un escalón en',
		other_metric: 'Otra métrica', slope_other: 'Pendiente con ella', p_other: 'p con ella',
		observations: 'Observaciones válidas por píxel con datos', observations_all: 'Observaciones válidas por píxel de la región', coverage: 'Cobertura',
		coverage_reference: 'Cobertura (ref.)', coverage_other: 'Cobertura (otro)', partial: 'Paso incompleto (1)',
		no_data_ha: 'Hectáreas sin datos', no_data_percent: '% sin datos', by_chance_ha: 'Hectáreas esperadas por azar', low_coverage: 'Ve menos región, o menos días, que los demás pasos (1)',
		series: 'Serie', direction: 'Cambio', reference_median: 'Mediana de referencia', reference_mad: 'MAD de referencia',
		S95: 'S95', minimum_effect: 'Efecto mínimo', impact: 'Impacto', impact_pct: 'Impacto (%)', impact_mad: 'Impacto (MAD)',
		tINF: 'tINF', DIT_years: 'DIT (años)', tREF: 'tREF', RRT_years: 'RRT (años)', tEQ: 'tEQ', RET_years: 'RET (años)',
		recovered_pct: 'Recuperado (%)', z_min_first_year: 'z mínimo del primer año', z_max_first_year: 'z máximo del primer año',
		steps_abs_z_over_2_after: 'Pasos con |z| > 2 después', sen_before: 'Pendiente de Sen antes', p_before: 'p antes del suceso',
		sen_after: 'Pendiente de Sen después', p_after: 'p después del suceso', amplitude_before: 'Amplitud anual antes',
		amplitude_after: 'Amplitud anual después', gaps: 'Parte de pasos rellenados', sensor: 'Sensor', event: 'Suceso', step: 'Paso',
		metric: 'Métrica', stat: 'Estadístico', reference_years: 'Años de referencia', equilibrium: 'Umbral de equilibrio',
		direction_given: 'Cambio dado', unit: 'Unidad', scale_m: 'Tamaño de píxel (m)',
	} : {
		region: 'Region', date: 'Date', value: 'Value', n_images: 'Images', n_pixels: 'Valid pixels',
		label: 'Part of the year', n: 'Years', tau: 'τ', z: 'Z', p_value: 'p-value', significant: 'Significant',
		slope: 'Slope', intercept: 'Initial value', first_year: 'First year', last_year: 'Last year',
		reference: 'Reference', other: 'Other period', difference: 'Difference', n_reference: 'Years (ref.)',
		std_reference: 'SD between years (ref.)', std_other: 'SD between years (other)',
		n_other: 'Years (other)', class: 'Class', dnbr_min: 'dNBR from', dnbr_max: 'dNBR to', rdnbr_min: 'RdNBR from',
		rdnbr_max: 'RdNBR to', ha: 'Hectares', mean: 'Mean', median: 'Median', std: 'Standard deviation',
		cv: 'Coefficient of variation (%)', p10: 'Percentile 10',
		p90: 'Percentile 90', min: 'Minimum', max: 'Maximum', percent: '% of the area with classes',
		landcover: 'Land cover', value_from: 'From', value_to: 'To', map: 'Map', year: 'Year',
		from_label: 'From (first year)', to_label: 'To (other year)', other_year: 'Other year',
		zone_label: 'Zone', zone_ha: 'Area of the zone (ha)', zone_percent: '% of the area', p25: 'Percentile 25', p50: 'Median (percentile 50)', p75: 'Percentile 75',
		p5: 'Percentile 5', p95: 'Percentile 95', distance_m: 'Distance (m)', lon: 'Longitude', lat: 'Latitude',
		elevation: 'Elevation (m)', variable: 'Variable', part: 'Step of the year', doy: 'Day of the year',
		n_years: 'Years', mode: 'Majority class', mode_label: 'Majority class (name)', group: 'Biome (code)',
		group_label: 'Biome', count: 'Pixels', n_ratio: 'n/n*', r1: 'r1 (TFPW)', p_ar1: 'p (MK-AR1)', phi: 'φ',
		p_change: 'p of the change of slope', change_year: 'Changes about', slope_until: 'Slope until then', p_until: 'p until then',
		slope_since: 'Slope since then', p_since: 'p since then', step_year: 'Or a step in',
		other_metric: 'Other metric', slope_other: 'Slope with it', p_other: 'p with it',
		observations: 'Valid observations per pixel with data', observations_all: 'Valid observations per pixel of the region', coverage: 'Coverage',
		coverage_reference: 'Coverage (ref.)', coverage_other: 'Coverage (other)', partial: 'Incomplete step (1)',
		no_data_ha: 'Hectares without data', no_data_percent: '% without data', by_chance_ha: 'Hectares expected by chance', low_coverage: 'Sees less of the region, or of its days, than the other steps (1)',
		series: 'Series', direction: 'Change', reference_median: 'Reference median', reference_mad: 'Reference MAD',
		S95: 'S95', minimum_effect: 'Minimum effect', impact: 'Impact', impact_pct: 'Impact (%)', impact_mad: 'Impact (MAD)',
		tINF: 'tINF', DIT_years: 'DIT (years)', tREF: 'tREF', RRT_years: 'RRT (years)', tEQ: 'tEQ', RET_years: 'RET (years)',
		recovered_pct: 'Recovered (%)', z_min_first_year: 'Lowest z of the first year', z_max_first_year: 'Highest z of the first year',
		steps_abs_z_over_2_after: 'Steps with |z| > 2 after', sen_before: "Sen's slope before", p_before: 'p before the event',
		sen_after: "Sen's slope after", p_after: 'p after the event', amplitude_before: 'Yearly amplitude before',
		amplitude_after: 'Yearly amplitude after', gaps: 'Share of steps filled', sensor: 'Sensor', event: 'Event', step: 'Step',
		metric: 'Metric', stat: 'Statistic', reference_years: 'Reference years', equilibrium: 'Equilibrium threshold',
		direction_given: 'Change given', unit: 'Unit', scale_m: 'Pixel size (m)',
	};
	// columns of some trend tests only, and of the tables made since the coverage: left out when they are empty
	const OPTIONAL = ['n_ratio', 'r1', 'p_ar1', 'phi', 'other_metric', 'slope_other', 'p_other', 'p_change', 'change_year', 'slope_until', 'p_until', 'slope_since', 'p_since', 'step_year', 'observations_all', 'coverage', 'coverage_reference', 'coverage_other', 'partial', 'low_coverage'];
	// the trend tests (monitoreo.trends.TEST_SHORT)
	const TESTS = {mk: 'Mann-Kendall', 'mk-ar1': 'MK-AR1', 'hamed-rao': 'Hamed-Rao', tfpw: 'TFPW'};
	const TABLES = {
		series: ['region', 'date', 'value', 'n_images', 'n_pixels', 'coverage', 'partial', 'low_coverage'],
		trends: ['region', 'label', 'slope', 'p_value', 'significant', 'p_ar1', 'phi', 'tau', 'z', 'n', 'intercept', 'first_year', 'last_year',
			'n_ratio', 'r1', 'other_metric', 'slope_other', 'p_other', 'p_change', 'change_year', 'slope_until', 'p_until', 'slope_since', 'p_since', 'step_year'],
		comparison: ['region', 'label', 'reference', 'other', 'difference', 'std_reference', 'std_other', 'n_reference',
			'n_other', 'coverage_reference', 'coverage_other'],
		burn_severity: ['region', 'label', 'class', 'dnbr_min', 'dnbr_max', 'rdnbr_min', 'rdnbr_max', 'ha', 'no_data_ha', 'no_data_percent'],
		areas: ['region', 'date', 'label', 'group_label', 'landcover', 'value_from', 'value_to', 'ha', 'percent', 'by_chance_ha', 'coverage', 'no_data_ha',
			'n_images', 'partial', 'low_coverage'],
		transitions: ['region', 'from_label', 'to_label', 'ha', 'percent'],
		transect: ['distance_m', 'value', 'elevation', 'lon', 'lat'],
		doy: ['region', 'date', 'value', 'n_images', 'n_pixels', 'coverage', 'partial', 'low_coverage'],
		doy_profile: ['region', 'variable', 'label', 'doy', 'value', 'n_years'],
		images: ['region', 'date', 'n_images', 'observations', 'observations_all', 'coverage', 'n_pixels'],
	};
	// the main columns of the table of the recovery metrics (more than 30: the others behind a button)
	const RECOVERY = ['series', 'region', 'n_reference', 'impact', 'impact_pct', 'impact_mad', 'DIT_years', 'RRT_years', 'RET_years',
		'recovered_pct'];
	// the values of the recovery table in Spanish (its CSV has them in English)
	const VALUES_ES = {affected: 'afectada', control: 'control', difference: 'diferencia', decrease: 'descenso', increase: 'aumento', mean: 'media', median: 'mediana'};
	// the titles of the columns of a table that are not those of COLUMNS
	const HEADS = {doy_profile: {label: L('Step of the year', 'Paso del año')}};
	// the statistics of the RBR of each region (burn_severity with the index RBR, without classes): a table, with the
	// standard deviation and the coefficient of variation (RBR_BASE: those of the reports published before them)
	const RBR_STATS = ['region', 'mean', 'median', 'std', 'cv', 'p10', 'p90', 'min', 'max', 'ha', 'no_data_ha', 'no_data_percent'];
	const RBR_BASE = ['region', 'mean', 'median', 'p10', 'p90', 'min', 'max', 'ha'];
	// the numbers and the dates of the charts in the language of the page (in Spanish 0,25 and 1.234; ene, feb...)
	const LOCALE = MO.es ? {decimal: ',', thousands: '.', grouping: [3], currency: ['', ' €'], minus: '−'} :
		{decimal: '.', thousands: ',', grouping: [3], currency: ['$', ''], minus: '−'};
	const TIME_LOCALE = {
		dateTime: '%A, %e %B %Y, %X', date: '%d/%m/%Y', time: '%H:%M:%S', periods: ['AM', 'PM'],
		days: MO.es ? ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'] :
			['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'],
		shortDays: MO.es ? ['dom', 'lun', 'mar', 'mié', 'jue', 'vie', 'sáb'] : ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'],
		months: MO.MONTH_NAMES || ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September',
			'October', 'November', 'December'],
		shortMonths: MO.MONTHS,
	};
	// The names of the parts of the year in the CSVs of the tools (written in English: 'January', 'Jan 1-14', 'days
	// 177-192', 'year', 'Feb 29') in the language of the page.
	const EN_MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October',
		'November', 'December'];
	const EN_SHORT = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
	function partLabel(text) {
		if (!MO.es || typeof text !== 'string') return text;
		const full = EN_MONTHS.indexOf(text);
		if (full >= 0) return MO.MONTH_NAMES[full];
		if (text === 'year') return 'año';
		return text.replace(/^days (\d+)-(\d+)$/, 'días $1-$2')
			.replace(/^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b/, (m) => MO.MONTHS[EN_SHORT.indexOf(m)]);
	}
	const views = [];
	let titleChars = 160;  // the characters of a line of the title of the chart being drawn, in the width of its card
	// TEXT in lines of titleChars at most: Vega does not wrap the titles, which cut or widened a narrow chart
	const inLines = (text) => String(text).split(' ').reduce((lines, w) => {
		const last = lines.length - 1;
		if (last >= 0 && (lines[last] + ' ' + w).length <= titleChars) lines[last] += ' ' + w;
		else lines.push(w);
		return lines;
	}, []);
	let narrow = false;  // the chart being drawn is narrow (a phone): shorter labels, one column of legend
	const monthLabel = () => narrow ? 'upper(slice(datum.label, 0, 1))' : 'slice(datum.label, 0, 3)';

	// the charts whose column label is the part of the year (a month, 16 days, the year)
	const PARTS = ['trends', 'comparison', 'doy_profile'];

	function parse(text, kind) {
		const rows = vega.read(text, {type: 'csv'});
		for (const r of rows) {
			for (const k of Object.keys(r)) {
				if (NUMERIC.has(k)) r[k] = r[k] === '' || r[k] === null ? null : Number(r[k]);
			}
			if ('significant' in r) r.significant = String(r.significant).toLowerCase() === 'true';
			if (PARTS.includes(kind) && typeof r.label === 'string') r.label = partLabel(r.label);
		}
		return rows;
	}

	function dark() {
		return getComputedStyle(document.documentElement).colorScheme.includes('dark');
	}

	function config() {
		const c = MO.css;
		return {
			background: null, font: c('--font'), padding: {left: 2, right: 8, top: 6, bottom: 2},
			view: {stroke: null},
			axis: {labelColor: c('--ink-2'), titleColor: c('--ink-2'), gridColor: c('--grid'), domainColor: c('--baseline'),
				tickColor: c('--baseline'), labelFontSize: 12, titleFontSize: 12, titleFontWeight: 'normal', labelFont: c('--font'),
				titleFont: c('--font')},
			axisY: {domain: false, ticks: false, titlePadding: 10},
			axisX: {grid: false},
			legend: {labelColor: c('--ink-2'), titleColor: c('--ink-2'), labelFontSize: 12.5, orient: 'top', title: null,
				labelFont: c('--font'), symbolStrokeWidth: 2.5, labelLimit: 360},
			title: {color: c('--ink'), fontSize: 13, fontWeight: 600, anchor: 'start', font: c('--font')},
			line: {strokeWidth: 2},
			bar: {cornerRadiusEnd: 3},
			text: {color: c('--ink-2'), font: c('--font')},
		};
	}

	function palette() {
		return ['--series-1', '--series-2', '--series-3', '--series-4'].map(MO.css)
			.concat(['#e87ba4', '#008300', '#6250d6', '#e34948']);
	}

	// The chart of SPEC in BOX; DESCRIPTION: what it shows, for screen readers (the descriptions that Vega writes of each
	// axis, legend and mark are in English: left out, the table of each chart has the values)
	async function embed(box, spec, description) {
		const stacked = Boolean(spec.vconcat);
		const c = config();
		for (const k of ['axis', 'legend', 'mark']) c[k] = Object.assign({}, c[k], {aria: false});
		spec = Object.assign({$schema: 'https://vega.github.io/schema/vega-lite/v6.json', config: c,
			description: description || L('Chart', 'Gráfico')}, spec);
		const res = await vegaEmbed(box, spec, {
			renderer: 'svg', actions: {export: true, source: false, compiled: false, editor: false},
			formatLocale: LOCALE, timeFormatLocale: TIME_LOCALE, tooltip: {theme: dark() ? 'dark' : 'light'},
			i18n: {PNG_ACTION: L('Save as PNG', 'Guardar como PNG'), SVG_ACTION: L('Save as SVG', 'Guardar como SVG'),
				CLICK_TO_VIEW_ACTIONS: L('Options of the chart', 'Opciones del gráfico')},
			...(stacked ? {patch: roomForAxes} : {}),
		});
		if (stacked) {  // the room that its y axis takes, once drawn: the plots give it up
			const svg = box.querySelector('svg'), room = res.view.signal(AXIS_ROOM) + svg.getBoundingClientRect().width -
				svg.parentElement.clientWidth;
			if (Number.isFinite(room)) await res.view.signal(AXIS_ROOM, Math.max(20, Math.min(160, Math.ceil(room)))).runAsync();
		}
		return res;
	}

	// Charts one over another (vconcat) of width 'container': Vega-Lite fits only the single charts in their container,
	// and gives these plots its whole width, so that their axis pushes them out of the card. Their compiled spec VG with
	// the width of the container less that of the axis (the signal AXIS_ROOM), also when the window changes.
	const AXIS_ROOM = 'axisRoom';
	function roomForAxes(vg) {
		const fit = (s) => {
			if (!JSON.stringify(s).includes('containerSize()[0]')) return s;
			const own = (x) => typeof x === 'string' ? x.replaceAll('containerSize()[0]', `(containerSize()[0] - ${AXIS_ROOM})`) : x;
			const on = (s.on || []).map((o) => ({...o, update: own(o.update)}));
			return {...s, init: own(s.init), on: on.concat(on.slice(0, 1).map((o) => ({...o, events: {signal: AXIS_ROOM}})))};
		};
		return {...vg, signals: [{name: AXIS_ROOM, value: 60}].concat((vg.signals || []).map(fit))};
	}

	const utc = (d) => {
		const [y, m, day] = String(d).slice(0, 10).split('-').map(Number);
		return Date.UTC(y, m - 1, day || 1);
	};
	const regionsOf = (rows) => [...new Set(rows.map((r) => r.region))];

	// The names of the steps, as monitoreo.composite (step_name) gives them in every tool: '2022', '2022-10' or the day and,
	// of the annual steps of a season that crosses the new year (from October 2022 to June 2023), '2022-23'. SEASON, that
	// of the call of the RESULT ([first, last day], 'MM-DD'), or null if it does not cross it (crossing); the year of
	// a date, that in which its season starts (seasonYear); the CSV keep the date
	const monthDay = (d) => String(d).split('-').map(Number);
	const before = (a, b) => a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]);
	function crossing(result) {
		const s = result?.call?.args?.season;
		return Array.isArray(s) && s.length === 2 && before(monthDay(s[1]), monthDay(s[0])) ? s : null;
	}
	const annualSeason = (result) => result?.step === 'annual' ? crossing(result) : null;
	const yearName = (y, season) => season ? `${y}-${String((Number(y) + 1) % 100).padStart(2, '0')}` : String(y);
	const seasonYear = (date, season) => Number(String(date).slice(0, 4)) -
		(season && before(monthDay(String(date).slice(5, 10)), monthDay(season[0])) ? 1 : 0);
	const stepName = (date, result) => annualSeason(result) ? yearName(seasonYear(date, crossing(result)), crossing(result)) :
		String(date).slice(0, {annual: 4, monthly: 7}[result.step] || 10);
	const YEAR_ROOM = 16;  // pixels at each side of the years, half a label: the first one does not touch the y axis
	const SEASON = L('Season', 'Temporada');
	// the names of the years of an axis, in the language of Vega: YEAR, the expression of the year
	const nameExpr = (year) => `${year} + '-' + slice(toString(${year} + 1), 2)`;
	// the axis of the annual steps that start on the days STARTS (in milliseconds, sorted): a label under the point of one of
	// every EVERY of them, its year or its SEASON; not on the 1 January of the calendar, as a season of July is in July
	const yearsAxis = (starts, every, season) => ({values: starts.filter((t, i) => i % every === 0), labelFlush: false,
		labelExpr: season ? nameExpr('utcyear(datum.value)') : "utcFormat(datum.value, '%Y')"});

	// The images and the valid observations of each step of one region (image_count, services.image_count): its valid
	// observations per pixel as bars from 0 and the fraction of the region with at least one (coverage) as a line on a
	// right axis, from 0 to 1; a step without observations, an empty place
	function imagesSpec(rows, result) {
		const data = rows.map((r) => ({...r, step: stepName(r.date, result)}));
		const steps = [...new Set(data.map((r) => r.step))].sort();
		const [bar, line] = palette();
		return {data: {values: data}, height: 280, width: 'container', resolve: {scale: {y: 'independent'}},
			encoding: {
				x: {field: 'step', type: 'ordinal', sort: steps, scale: {domain: steps}, title: null, axis: {labelOverlap: true}},
				tooltip: [annualSeason(result) ? {field: 'step', title: SEASON} : {field: 'date', title: COLUMNS.date},
					{field: 'n_images', title: COLUMNS.n_images},
					{field: 'observations', type: 'quantitative', title: COLUMNS.observations, format: '.3~f'},
					...(rows.some((r) => Number.isFinite(r.observations_all)) ?
						[{field: 'observations_all', type: 'quantitative', title: COLUMNS.observations_all, format: '.3~f'}] : []),
					{field: 'coverage', type: 'quantitative', title: COLUMNS.coverage, format: '.0%'},
					{field: 'n_pixels', title: COLUMNS.n_pixels}],
			},
			layer: [
				{mark: {type: 'bar', color: bar}, encoding: {y: {field: 'observations', type: 'quantitative',
					title: COLUMNS.observations, scale: {domainMin: 0}}}},
				{mark: {type: 'line', color: line, point: true}, encoding: {y: {field: 'coverage', type: 'quantitative',
					title: COLUMNS.coverage, scale: {domain: [0, 1]}, axis: {orient: 'right', format: '.0%', grid: false}}}},
			]};
	}

	// The snow cover days (metric days, result.bars): a bar per step from 0, those of the regions side by side, as the
	// charts of the package (charts.time_series_png); with the step daily, a bar per day with images (the share of its
	// clear pixels with snow, 0 to 1 day), and an empty place where a step has no value (a day all clouds).
	function barsSpec(rows, result) {
		const regions = regionsOf(rows);
		const stepOf = (r) => stepName(r.date, result);
		const data = rows.filter((r) => Number.isFinite(r.value)).map((r) => ({...r, step: stepOf(r)}));
		const steps = [...new Set(rows.map(stepOf))].sort();  // also those without a value: an empty place
		const color = {field: 'region', type: 'nominal', title: null, scale: {domain: regions, range: palette()},
			legend: regions.length > 1 ? {columns: narrow ? 1 : Math.min(regions.length, 2)} : null};
		// the steps with only a part of their days, without their fill
		const thin = data.some(partial) ? {fill: {condition: {test: 'datum.partial', value: HOLLOW_FILL()}, ...color},
			stroke: {...color, legend: null}} : {color};
		return {data: {values: data}, height: 280, width: 'container', mark: {type: 'bar'},
			encoding: Object.assign({
				x: {field: 'step', type: 'ordinal', sort: steps, scale: {domain: steps}, title: null, axis: {labelOverlap: true}},
				y: {field: 'value', type: 'quantitative', title: axisTitle(result)},
				...thin,
				tooltip: [annualSeason(result) ? {field: 'step', title: SEASON} : {field: 'date', title: COLUMNS.date}].concat(regions.length > 1 ? [{field: 'region', title: COLUMNS.region}] : [],
					[{field: 'value', type: 'quantitative', title: COLUMNS.value, format: '.4~g'},
						{field: 'n_images', type: 'quantitative', title: COLUMNS.n_images},
						{field: 'n_pixels', type: 'quantitative', title: COLUMNS.n_pixels, format: ',d'}]),
			}, regions.length > 1 ? {xOffset: {field: 'region', sort: regions}} : {})};
	}

	// Whether the point of the row R of a series is hollow: its value is that of less than half of the pixels of its
	// region, or its step is one of those that a warning names because they see less of it than the others (low_coverage:
	// timeseries.hollow); HOLLOW: what the chart says of them, under it
	const LOW_COVERAGE = 0.5;
	const hollow = (r) => Number.isFinite(r.value) &&
		(Boolean(r.low_coverage) || Number.isFinite(r.coverage) && r.coverage < LOW_COVERAGE);
	const HOLLOW = L('Hollow points or bars: data on part of the region (under 50 %, or 80 % of its best step) or of its days.',
		'Puntos o barras huecos: datos en parte de la región (menos del 50 %, o del 80 % de su mejor paso) o de sus días.');
	// Whether the step of the row R has only a part of its days (timeseries.partial): a hollow diamond, or a hollow bar;
	// PARTIAL: what the chart says of them, under it
	const partial = (r) => Number.isFinite(r.value) && Boolean(r.partial);
	const marked = (r) => hollow(r) || partial(r);
	const PARTIAL = L('Hollow diamonds or bars: only a part of the days or of the images of the step; do not compare its value with the others.',
		'Rombos o barras huecos: solo una parte de los días o de las imágenes del paso; no compares su valor con el de los demás.');
	const MARK_SHAPE = {condition: {test: 'datum.partial', value: 'diamond'}, value: 'circle'};
	const HOLLOW_FILL = () => MO.css('--surface') || '#ffffff';

	// Time series, with the Sen lines of the trends of the report over it (annual series) and, if it is long, an
	// overview to choose the years shown; the snow cover days with bars (barsSpec).
	function seriesSpec(rows, result) {
		if (result.bars) return barsSpec(rows, result);
		const regions = regionsOf(rows);
		const annual = result.step === 'annual', season = annualSeason(result);
		// a season that crosses the new year, on its first day also when the period cuts it: a point per year
		const at = (r) => season ? utc(`${seasonYear(r.date, season)}-${season[0]}`) : utc(r.date);
		const label = (r) => regions.length > 1 ? r : (season ? L('Mean of each season', 'Media de cada temporada') :
			annual ? L('Mean of each year', 'Media de cada año') :
			L('Mean of each month', 'Media de cada mes'));
		// the key of the region of each row (r0, r1...): the field of its column once pivoted, as a name with dots or
		// quotes ('P. nat.', "Ram's Head") would be read as a path by Vega-Lite
		const data = rows.map((r) => ({...r, t: at(r), ...(season ? {step: stepName(r.date, result)} : {}), serie: label(r.region), rk: `r${regions.indexOf(r.region)}`}));
		const md = season ? `-${season[0]}` : String(rows[0]?.date || '2000-01-01').slice(4, 10);
		const sen = (result.sen || []).flatMap((s) => [s.from, s.to].map((y) => ({
			t: utc(`${y}${md}`), value: s.intercept + s.slope * (y - s.origin), region: s.region,
			serie: `${L("Sen's line", 'Recta de Sen')} ${s.period}` + (regions.length > 1 ? ` · ${s.region}` : '') +
				(s.significant ? ` (${pText(s.p_value)}${lostAr1(s, s.alpha) ? `; MK-AR1: ${pText(s.p_ar1)}` : ''})` :
					L(' (not significant)', ' (no significativa)')),
			part: s.part ? 1 : 0, slope: s.slope, p_value: s.p_value})));
		// the lines of each part of a period (publish._change_lines), solid, have the colour of the line of the whole of it, dashed
		const whole = [...new Set(data.map((d) => d.serie).concat(sen.filter((d) => !d.part).map((d) => d.serie)))];
		const parts = new Map();
		sen.forEach((d, i) => {
			if (d.part && !whole.includes(d.serie)) parts.set(d.serie, sen.slice(0, i).reverse().find((o) => !o.part && o.region === d.region)?.serie);
		});
		const domain = [...whole, ...parts.keys()], colours = palette();
		const range = domain.map((s) => colours[Math.max(whole.indexOf(parts.get(s) ?? s), 0) % colours.length]);
		const color = {field: 'serie', type: 'nominal', scale: {domain, range},
			// the Sen lines of several regions have long names, with their p-values: a line each, whole
			legend: domain.length > 1 ? {columns: narrow || sen.length && regions.length > 1 ? 1 : 2, ...(narrow ? {} : {labelLimit: 640})} : null};
		const yTitle = axisTitle(result);
		// an annual series: a label under the point of each year (of one in 5 in a long one)
		const nYears = new Set(data.map((d) => String(d.date).slice(0, 4))).size;
		const starts = [...new Set(data.map((d) => d.t))].sort((a, b) => a - b);
		const yearTicks = annual ? yearsAxis(starts, nYears > 20 ? 5 : 1, season) : {};
		const x = (brush) => ({field: 't', type: 'temporal', title: null, scale: Object.assign({type: 'utc'}, annual ? {padding: YEAR_ROOM} : {},
			brush ? {domain: {param: 'brush', encoding: 'x'}} : {}), axis: Object.assign({labelOverlap: true}, yearTicks)});
		// a margin above and below, so that the highest and the lowest years are not drawn on the edge of the chart
		const y = {field: 'value', type: 'quantitative', title: yTitle, scale: {zero: false, padding: 12}};
		const long = !annual && rows.length > 60;
		const tipTime = season && regions.length === 1 ? {field: 'step', title: SEASON} : {field: 't', type: 'temporal', timeUnit: annual ? 'utcyear' : 'utcyearmonth',
			title: annual ? L('Year', 'Año') : L('Month', 'Mes'),
			format: annual ? '%Y' : '%B %Y'};
		const tooltip = regions.length > 1
			? [tipTime, ...regions.map((r, i) => ({field: `r${i}`, type: 'quantitative', title: r, format: '.4~g'}))]
			: [tipTime, {field: 'value', type: 'quantitative', title: COLUMNS.value, format: '.4~g'}].concat(
				// the images and the pixels of each step, if the table has them (not a table made from several results)
				rows.some((r) => Number.isFinite(r.n_images)) ? [{field: 'n_images', type: 'quantitative', title: COLUMNS.n_images}] : [],
				rows.some((r) => Number.isFinite(r.n_pixels)) ? [{field: 'n_pixels', type: 'quantitative', title: COLUMNS.n_pixels, format: ',d'}] : [],
				rows.some((r) => Number.isFinite(r.coverage)) ? [{field: 'coverage', type: 'quantitative', title: COLUMNS.coverage, format: '.0%'}] : []);
		const layers = [
			{mark: {type: 'line', interpolate: 'linear', invalid: 'break-paths-show-domains'}, encoding: {x: x(long), y, color}},
			annual && {mark: {type: 'point', filled: true, size: 40, opacity: 1}, encoding: {x: x(long), y, color}},
			data.some(marked) && {data: {values: data.filter(marked)}, mark: {type: 'point', filled: false, fill: HOLLOW_FILL(),
				size: 60, strokeWidth: 1.5, opacity: 1}, encoding: {x: x(long), y, color, shape: MARK_SHAPE}},
			sen.length && {data: {values: sen}, mark: {type: 'line', strokeWidth: 2},
				encoding: {x: x(long), y, color, detail: {field: 'serie'},
					strokeDash: {field: 'part', type: 'nominal', scale: {domain: [0, 1], range: [[6, 4], [1, 0]]}, legend: null},
					tooltip: [{field: 'serie', title: L('Line', 'Línea')}, {field: 'slope', title: L('Slope per year', 'Pendiente por año'), format: '+.3~g'}]}},
			{transform: regions.length > 1 ? [{pivot: 'rk', value: 'value', groupby: ['t']}] : [],
				mark: {type: 'rule', color: MO.css('--ink-2'), strokeWidth: 1},
				params: [{name: 'hover', select: {type: 'point', encodings: ['x'], nearest: true, on: 'pointerover', clear: 'pointerout'}}],
				encoding: {x: x(long), opacity: {condition: {param: 'hover', empty: false, value: 0.5}, value: 0}, tooltip}},
			{mark: {type: 'point', filled: true, size: 70},
				encoding: {x: x(long), y, color, opacity: {condition: {param: 'hover', empty: false, value: 1}, value: 0}}},
		].filter(Boolean);
		const detail = {height: 280, width: 'container', layer: layers};
		if (!long) return Object.assign({data: {values: data}}, detail);
		return {data: {values: data}, vconcat: [detail, {
			height: 46, width: 'container',
			mark: {type: 'line', strokeWidth: 1, invalid: 'break-paths-show-domains'},
			params: [{name: 'brush', select: {type: 'interval', encodings: ['x']}}],
			encoding: {x: {field: 't', type: 'temporal', title: L('Drag here to choose the years', 'Arrastra aquí para elegir los años'), scale: {type: 'utc'},
				axis: {format: '%Y', labelOverlap: true, titleFontSize: 11, titleColor: MO.css('--muted')}},
			y: {field: 'value', type: 'quantitative', title: null, axis: {labels: false, grid: false}, scale: {zero: false}},
			color: Object.assign({}, color, {legend: null})},
		}], spacing: 6};
	}

	// 'p = 0.09', 'p < 0.001'
	function pText(p) {
		const text = MO.pValue(p);
		return text.startsWith('<') ? `p ${text}` : `p = ${text}`;
	}

	// Whether the trend R, significant at ALPHA, is not when each year depends on the one before (its p_ar1: the test
	// MK-AR1, monitoreo.trends.ar1_warning); false in a report of an earlier version, without p_ar1
	const lostAr1 = (r, alpha) => Boolean(r.significant) && Number.isFinite(r.p_ar1) && r.p_ar1 >= (alpha || 0.05);

	// What the card of the significant trend R of RESULT says of MK-AR1, or null: nothing of a trend that is not
	// significant, nor if MK-AR1 was its test
	function ar1Text(r, result) {
		if (!r.significant || !Number.isFinite(r.p_ar1) || result.test === 'mk-ar1') return null;
		return lostAr1(r, result.alpha) ?
			L(`but not if each year depends on the one before (MK-AR1, ${pText(r.p_ar1)})`,
				`pero no si cada año depende del anterior (MK-AR1, ${pText(r.p_ar1)})`) :
			L(`also if each year depends on the one before (MK-AR1, ${pText(r.p_ar1)})`,
				`también si cada año depende del anterior (MK-AR1, ${pText(r.p_ar1)})`);
	}

	// The unit of the Sen slope as shown: that of the result ('°C/año'), or 'change per year' for data without a unit
	// (its slope_unit 'per year', 'por año').
	function slopeUnit(result) {
		const u = result.slope_unit;
		return !u || ['per year', 'por año'].includes(u) ? L('change per year', 'cambio por año') : u;
	}

	// Trends of each part of the year (Sen slope, coloured where significant).
	function trendsSpec(rows, result) {
		const alpha = result.alpha || 0.05;
		const yes = L(`Significant (p < ${MO.num(alpha)})`, `Significativa (p < ${MO.num(alpha)})`), no = L('Not significant', 'No significativa');
		const order = [...new Map(rows.map((r) => [r.key, r.label])).values()];
		const data = rows.map((r) => ({...r, sig: r.significant ? yes : no, decade: r.slope === null ? null : r.slope * 10}));
		const monthly = result.step === 'monthly';
		return {
			data: {values: data}, height: 260, width: 'container',
			layer: [
				{mark: {type: 'bar', width: {band: 0.7}},
					encoding: {
						x: {field: 'label', type: 'ordinal', sort: order, title: null,
							axis: {labelAngle: 0, labelExpr: monthly ? monthLabel() : 'datum.label'}},
						y: {field: 'slope', type: 'quantitative', title: `${L("Sen's slope", 'Pendiente de Sen')} (${slopeUnit(result)})`},
						color: {field: 'sig', type: 'nominal', scale: {domain: [yes, no], range: [MO.css('--series-1'), MO.css('--not-significant')]},
							legend: {columns: narrow ? 1 : 2}},
						tooltip: [{field: 'label', title: monthly ? L('Month', 'Mes') : COLUMNS.label},
							{field: 'slope', title: L('Slope per year', 'Pendiente por año'), format: '+.3~g'},
							{field: 'decade', title: L('Slope per decade', 'Pendiente por década'), format: '+.3~g'},
							{field: 'p_value', title: `${COLUMNS.p_value} (${TESTS[result.test] || TESTS.mk})`, format: '.2~g'},
							...(result.test !== 'mk-ar1' && rows.some((r) => Number.isFinite(r.p_ar1)) ?
								[{field: 'p_ar1', title: `${COLUMNS.p_value} (MK-AR1)`, format: '.2~g'}] : []),
							{field: 'tau', title: L("Kendall's τ", 'τ de Kendall'), format: '.2f'},
							{field: 'n', title: L('Years with data', 'Años con datos')}]}},
				{mark: {type: 'rule', color: MO.css('--baseline')}, encoding: {y: {datum: 0}}},
			],
		};
	}

	// Trend of the year (one part): the numbers, without a chart.
	function trendTiles(rows, result) {
		const unit = slopeUnit(result);
		const season = crossing(result), withData = season ? L('Seasons with data', 'Temporadas con datos') : L('Years with data', 'Años con datos');
		return rows.map((r) => el('div', {},
			rows.length > 1 && el('p', {class: 'region-name'}, r.region),
			el('div', {class: 'stats'},
				el('div', {class: 'stat'}, el('div', {class: 'label'}, `${L("Sen's slope", 'Pendiente de Sen')} (${unit})`),
					el('div', {class: 'value'}, MO.signed(r.slope, 3)),
					el('div', {class: 'sub'}, `${MO.signed(r.slope * 10, 3)} ${L('per decade', 'por década')}`)),
				el('div', {class: 'stat'}, el('div', {class: 'label'}, L(`${TESTS[result.test] || TESTS.mk} p-value`,
					`Valor p de ${TESTS[result.test] || TESTS.mk}`)),
					el('div', {class: 'value'}, MO.pValue(r.p_value)),
					el('div', {class: 'sub'}, el('span', {class: `badge ${r.significant ? 'yes' : 'no'}`},
						r.significant ? L(`Significant (p < ${MO.num(result.alpha || 0.05)})`, `Significativa (p < ${MO.num(result.alpha || 0.05)})`) :
							L('Not significant', 'No significativa'))),
					ar1Text(r, result) && el('div', {class: 'sub'}, ar1Text(r, result))),
				el('div', {class: 'stat'}, el('div', {class: 'label'}, L("Kendall's τ", 'τ de Kendall')), el('div', {class: 'value'}, MO.num(r.tau, 2))),
				el('div', {class: 'stat'}, el('div', {class: 'label'}, withData), el('div', {class: 'value'}, MO.num(r.n)),
					el('div', {class: 'sub'}, season ? `${yearName(r.first_year, season)}${L(' to ', ' a ')}${yearName(r.last_year, season)}` :
						`${r.first_year}-${r.last_year}`)))));
	}

	// the standardized anomalies (z) of each step (services.anomalies): a bar each, coloured by its sign, and the
	// threshold of the episodes (|z| at or above it) as dashed lines; the bars of the steps with data on a part
	// of the region (hollow), without their fill. Their colours: those of the result (colours: a temperature, the
	// aerosols), or the same for the others
	function anomaliesSpec(rows, result) {
		const t = Number.isFinite(result.threshold) ? result.threshold : 1.5;
		const annual = result.step === 'annual', season = annualSeason(result);
		const data = rows.filter((r) => Number.isFinite(r.z)).map((r) => ({...r, t: utc(r.date),
			low: hollow(r), sign: r.z < 0 ? L('Below the usual', 'Por debajo de lo habitual') : L('Above the usual', 'Por encima de lo habitual')}));
		// an annual step: a band per year, those without a value empty, and bars of 80 % of it, as the PNG
		const years = data.map((r) => seasonYear(r.date, season));
		const all = annual && years.length ? Array.from({length: Math.max(...years) - Math.min(...years) + 1},
			(_, i) => yearName(Math.min(...years) + i, season)) : [];
		if (annual) for (const r of data) r.year = yearName(seasonYear(r.date, season), season);
		const x = annual ? {field: 'year', type: 'ordinal', title: null, axis: {labelOverlap: true, labelAngle: 0},
			scale: {domain: all, paddingInner: 0.2, paddingOuter: 0.1}} :
			{field: 't', type: 'temporal', title: null, scale: {type: 'utc'}, axis: {labelOverlap: true}};
		const domain = [L('Below the usual', 'Por debajo de lo habitual'), L('Above the usual', 'Por encima de lo habitual')];
		const colours = Array.isArray(result.colours) && result.colours.length === 2 ? result.colours :
			[MO.css('--below'), MO.css('--above')];  // brown and teal, as the PNG and the other tools (trends.SIGNS)
		const color = {field: 'sign', type: 'nominal', scale: {domain, range: colours}, legend: {title: null, orient: 'top'}};
		const low = data.some((r) => r.low);  // the outline of every bar, and no fill in the hollow ones
		const monthly = result.step === 'monthly';
		const tooltip = [season ? {field: 'year', title: SEASON} : {field: 't', type: 'temporal', timeUnit: annual ? 'utcyear' : monthly ? 'utcyearmonth' : 'utcyearmonthdate',
			title: annual ? L('Year', 'Año') : monthly ? L('Month', 'Mes') : L('Date', 'Fecha'),
			format: annual ? '%Y' : monthly ? '%B %Y' : '%Y-%m-%d'},
			{field: 'z', type: 'quantitative', title: COLUMNS.z, format: '+.2f'},
			{field: 'value', type: 'quantitative', title: COLUMNS.value, format: '.4~g'}];
		return {
			data: {values: data}, height: 260, width: 'container',
			layer: [
				{mark: {type: 'bar'}, encoding: Object.assign({x, y: {field: 'z', type: 'quantitative', title: L('Standardized anomaly (z)', 'Anomalía estandarizada (z)')},
					color, tooltip}, low ? {stroke: Object.assign({}, color, {legend: null}), strokeWidth: {value: 1},
					fillOpacity: {condition: {test: 'datum.low', value: 0}, value: 1}} : {})},
				{mark: {type: 'rule', color: MO.css('--baseline')}, encoding: {y: {datum: 0}}},
				{mark: {type: 'rule', strokeDash: [6, 4], color: MO.css('--ink-2')}, encoding: {y: {datum: t}}},
				{mark: {type: 'rule', strokeDash: [6, 4], color: MO.css('--ink-2')}, encoding: {y: {datum: -t}}},
			],
		};
	}

	// Comparison of two periods with a single part of the year (the step annual): the value of each year (result.yearly),
	// a point of the colour of its period, and the mean of each period, a line over its years; without them (a CSV
	// without its call), the mean of each period and its standard deviation between the years. Their difference, in its
	// title.
	function comparisonYearsSpec(r, result, a, b) {
		const names = {reference: a, other: b}, season = crossing(result);
		const years = (result.yearly || []).filter((y) => y.region === r.region && names[y.period] && Number.isFinite(y.value))
			.map((y) => ({...y, name: names[y.period], shown: yearName(y.year, season)}));
		// all the years of its means, or none (an answer cut to its first rows): a line over some of them would mislead
		const whole = ['reference', 'other'].every((p) => !Number.isFinite(r[p]) ||
			years.filter((y) => y.period === p).length === (Number.isFinite(r[`n_${p}`]) ? r[`n_${p}`] : NaN));
		const seen = (p) => new Set(years.filter((y) => y.period === p).map((y) => y.year));
		const first = seen('reference'), second = seen('other');  // periods that overlap: the points of a year side by side
		for (const y of years) y.at = y.year + (first.has(y.year) && second.has(y.year) ? (y.period === 'other' ? 0.12 : -0.12) : 0);
		const means = ['reference', 'other'].filter((p) => Number.isFinite(r[p])).map((p) => {
			const own = years.filter((y) => y.period === p).map((y) => y.year);
			const sd = Number.isFinite(r[`std_${p}`]) ? r[`std_${p}`] : null;
			return {name: names[p], mean: r[p], sd, n: r[`n_${p}`], from: Math.min(...own) - 0.4, to: Math.max(...own) + 0.4,
				low: r[p] - (sd || 0), high: r[p] + (sd || 0)};
		});
		const scale = {domain: [a, b], range: [MO.css('--series-1'), MO.css('--series-other')]};
		const color = {field: 'name', type: 'nominal', title: null, scale};
		const shape = {field: 'name', type: 'nominal', title: null, scale: {domain: [a, b], range: ['circle', 'square']}};
		const y = (field) => ({field, type: 'quantitative', title: axisTitle(result), scale: {zero: false, padding: 14}});
		const about = [{field: 'name', title: L('Period', 'Periodo')}, {field: 'mean', title: COLUMNS.mean, format: '.4~g'},
			{field: 'sd', title: L('Standard deviation between years', 'Desviación típica entre años'), format: '.3~g'},
			{field: 'n', title: L('Years with data', 'Años con datos')}];
		const title = {text: `${L('Difference', 'Diferencia')} (${b} − ${a}): ${MO.signed(r.difference, 3)}` +
			(Number.isFinite(r.difference) && result.unit && !UNITLESS.test(String(result.unit)) ? ` ${result.unit}` : ''),
			fontSize: 12.5, fontWeight: 'normal', color: MO.css('--ink-2'), offset: 10};
		const size = {height: 280, width: 'container', title};
		if (!whole || !years.length) {
			const x = {field: 'name', type: 'ordinal', sort: [a, b], title: null, axis: {labelAngle: 0}};
			if (means.some((m) => m.sd !== null)) title.text += L('. Lines: ± 1 standard deviation between years',
				'. Líneas: ± 1 desviación típica entre años');
			title.text = inLines(title.text);
			return {...size, data: {values: means}, layer: [
				{transform: [{filter: 'datum.sd !== null'}], mark: {type: 'rule', strokeWidth: 2},
					encoding: {x, y: y('low'), y2: {field: 'high'}, color, tooltip: about}},
				{mark: {type: 'point', filled: true, size: 90, opacity: 1}, encoding: {x, y: y('mean'), color, shape, tooltip: about}},
			]};
		}
		title.text = inLines(title.text);
		const all = means.flatMap((m) => [m.from, m.to]);
		const x = (field) => ({field, type: 'quantitative', title: null, scale: {domain: [Math.min(...all) - 0.1, Math.max(...all) + 0.1],
			nice: false, zero: false}, axis: {format: 'd', tickMinStep: 1, labelOverlap: true,
			...(season ? {labelExpr: nameExpr('datum.value')} : {})}});
		const low = years.filter(hollow);
		return {...size, layer: [
			{data: {values: means}, mark: {type: 'rule', strokeWidth: 2.5}, encoding: {x: x('from'), x2: {field: 'to'}, y: y('mean'),
				color, tooltip: about}},
			{data: {values: years}, mark: {type: 'point', filled: true, size: 80, opacity: 1}, encoding: {x: x('at'), y: y('value'),
				color, shape, tooltip: [{field: 'shown', title: season ? SEASON : COLUMNS.year}, {field: 'name', title: L('Period', 'Periodo')},
					{field: 'value', title: COLUMNS.value, format: '.4~g'}]}},
			...(low.length ? [{data: {values: low}, mark: {type: 'point', filled: false, fill: HOLLOW_FILL(), size: 80, strokeWidth: 1.5,
				opacity: 1}, encoding: {x: x('at'), y: y('value'), color, shape}}] : []),
		]};
	}

	// Comparison of two periods: the value of each part of the year in both, and their difference.
	function comparisonSpec(rows, result) {
		const [a, b] = result.names || [L('Reference period', 'Periodo de referencia'), L('Other period', 'Otro periodo')];
		if (rows.length === 1) return comparisonYearsSpec(rows[0], result, a, b);
		const order = [...new Map(rows.map((r) => [r.key, r.label])).values()];
		const monthly = result.step === 'monthly';
		const long = rows.flatMap((r) => [
			{label: r.label, period: a, value: r.reference, years: r.n_reference, sd: r.std_reference, difference: r.difference},
			{label: r.label, period: b, value: r.other, years: r.n_other, sd: r.std_other, difference: r.difference}]);
		const x = {field: 'label', type: 'ordinal', sort: order, title: null,
			axis: {labelAngle: 0, labelExpr: monthly ? monthLabel() : 'datum.label'}};
		const color = {field: 'period', type: 'nominal', scale: {domain: [a, b], range: [MO.css('--series-1'), MO.css('--series-other')]}};
		const tooltip = [{field: 'label', title: monthly ? L('Month', 'Mes') : COLUMNS.label}, {field: 'period', title: L('Period', 'Periodo')},
			{field: 'value', title: COLUMNS.value, format: '.4~g'}, {field: 'years', title: L('Years with data', 'Años con datos')},
			...(rows.some((r) => Number.isFinite(r.std_reference) || Number.isFinite(r.std_other)) ? [{field: 'sd',
				title: L('Standard deviation between years', 'Desviación típica entre años'), format: '.3~g'}] : []),
			{field: 'difference', title: `${COLUMNS.difference} (${b} − ${a})`, format: '+.3~g'}];
		return {
			vconcat: [
				{data: {values: long}, height: 240, width: 'container', layer: [
					{mark: {type: 'line', invalid: 'break-paths-show-domains'}, encoding: {x, y: {field: 'value', type: 'quantitative', title: axisTitle(result)}, color}},
					{mark: {type: 'point', filled: true, size: 55, opacity: 1}, encoding: {x, y: {field: 'value', type: 'quantitative'}, color, tooltip}},
				]},
				{data: {values: rows}, height: 120, width: 'container',
					title: {text: inLines(L(`Difference: ${b} minus ${a}`, `Diferencia: ${b} menos ${a}`)), fontSize: 12.5, fontWeight: 'normal', color: MO.css('--ink-2')},
					layer: [
						{mark: {type: 'bar', width: {band: 0.6}, color: MO.css('--ink-2')},
							encoding: {x, y: {field: 'difference', type: 'quantitative', title: result.unit || result.call?.args?.variable || null},
								tooltip: [{field: 'label', title: monthly ? L('Month', 'Mes') : COLUMNS.label},
									{field: 'difference', title: COLUMNS.difference, format: '+.3~g'}]}},
						{mark: {type: 'rule', color: MO.css('--baseline')}, encoding: {y: {datum: 0}}},
					]},
			],
			spacing: 18,
		};
	}

	// The burn index of a result of burn severity with classes: 'RdNBR' (Miller & Thode 2007: its CSV has rdnbr_min) or
	// 'dNBR' (the classes of the USGS)
	const burnIndex = (rows, result) => result.index === 'RdNBR' || rows.some((r) => 'rdnbr_min' in r) ? 'RdNBR' : 'dNBR';

	// Burn severity: hectares of each class (without the unburned or unchanged one, much bigger), and the burned area.
	// The names of the classes are those of the legend of the result (its CSV may have been written in another
	// language).
	function burnSpec(rows, result) {
		const classes = result.classes || [];
		const index = burnIndex(rows, result);
		const key = index.toLowerCase();
		const names = new Map(classes.map((c) => [c.value, c.label]));
		const data = rows.filter((r) => r.class !== 0).map((r) => ({...r, label: names.get(r.class) ?? r.label}));
		const shown = classes.filter((c) => c.value !== 0);  // the legend: the classes of the bars
		return {
			data: {values: data}, width: 'container', height: {step: 30},
			layer: [
				{mark: {type: 'bar', height: {band: 0.7}},
					encoding: {
						y: {field: 'label', type: 'nominal', sort: classes.map((c) => c.label), title: null},
						x: {field: 'ha', type: 'quantitative', title: COLUMNS.ha},
						color: {field: 'label', type: 'nominal', scale: {domain: classes.map((c) => c.label),
							range: classes.map((c) => c.color)}, legend: {title: `${L('Severity', 'Severidad')} (${index})`, values: shown.map((c) => c.label),
							labelLimit: 320, columns: narrow || shown.some((c) => String(c.label).length > 14) ? 1 : Math.min(shown.length, 3)}},
						tooltip: [{field: 'label', title: COLUMNS.class}, {field: 'ha', title: COLUMNS.ha, format: ',.1f'},
							{field: `${key}_min`, title: `${index} ${L('from', 'desde')}`, format: index === 'RdNBR' ? '.3f' : '.2f'},
							{field: `${key}_max`, title: `${index} ${L('to', 'hasta')}`, format: index === 'RdNBR' ? '.3f' : '.2f'}]}},
				{mark: {type: 'text', align: 'left', dx: 5, fontSize: 12.5},
					transform: [{calculate: "datum.ha < 10 ? format(datum.ha, ',.1f') : format(datum.ha, ',.0f')", as: 'text'}],
					encoding: {y: {field: 'label', type: 'nominal', sort: classes.map((c) => c.label)}, x: {field: 'ha', type: 'quantitative'},
						text: {field: 'text', type: 'nominal'}}},
			],
		};
	}

	// The hectares of each class of a land cover map, of the classes of a variable or of a trend (area_by_class), with
	// the colours of its chart of Python
	function areasSpec(rows, result) {
		if (rows.some((r) => r.date)) return areaStepsSpec(rows, result);
		const classes = result.classes || [];
		const labels = classes.map((c) => c.label);
		// the names of the classes are those of the result (class_labels of the report, e.g. 'Dry' for 'below 0.05')
		const names = new Map(classes.map((c) => [String(c.class), c.label]));
		const data = rows.filter((r) => r.ha > 0).map((r) => ({...r, label: names.get(String(r.class)) ?? r.label}));
		const args = result.call?.args || {};
		const title = args.trend ? L(`Trend of ${args.variable || 'the variable'}`, `Tendencia de ${args.variable || 'la variable'}`) :
			args.breaks ? (args.variable || COLUMNS.class) : COLUMNS.class;
		return {
			data: {values: data}, width: 'container', height: {step: 24},
			layer: [
				{mark: {type: 'bar', height: {band: 0.7}},
					encoding: {
						y: {field: 'label', type: 'nominal', sort: labels, title: null},
						x: {field: 'ha', type: 'quantitative', title: COLUMNS.ha},
						color: {field: 'label', type: 'nominal', scale: {domain: labels,
							range: classes.map((c) => `#${c.colour || '6baed6'}`)}, legend: classes.length < 2 ? null :
							{title, values: labels, labelLimit: 320, columns: narrow || labels.some((l) => String(l).length > 14) ? 1 :
							Math.min(labels.length, 3)}},
						tooltip: [{field: 'label', title: COLUMNS.class}, {field: 'ha', title: COLUMNS.ha, format: ',.1f'},
							{field: 'percent', title: COLUMNS.percent, format: '.1f'}]}},
				{mark: {type: 'text', align: 'left', dx: 5, fontSize: 12},
					transform: [{calculate: "format(datum.percent, '.1f') + ' %'", as: 'text'}],
					encoding: {y: {field: 'label', type: 'nominal', sort: labels}, x: {field: 'ha', type: 'quantitative'},
						text: {field: 'text', type: 'nominal'}}},
			],
		};
	}

	// The hectares of each class of a variable through time (area_by_class with breaks and a step) of one region, as the chart
	// of Python: a panel per class (the first 8), each with its own axis from 0, so that a small class (the water of a
	// reservoir) is seen beside a big one, a dark line over the colour of the class (which may be almost white); hollow points in the steps that see less of the region than the others
	// (low_coverage) and hollow diamonds in the incomplete ones (partial)
	const LOW_AREA = L('Hollow points: the step sees less of the region than the others (too few hectares), or only part of its days; do not compare it.',
		'Puntos huecos: el paso ve menos región que los demás (hectáreas de menos), o solo parte de sus días; no lo compares.');
	const MORE_CLASSES = L('The chart shows the first 8 classes; the table has them all.',
		'El gráfico muestra las 8 primeras clases; la tabla las tiene todas.');
	function areaStepsSpec(rows, result) {
		const season = annualSeason(result), annual = result.step === 'annual';
		const at = (r) => season ? utc(`${seasonYear(r.date, season)}-${season[0]}`) : utc(r.date);
		const data = rows.map((r) => ({...r, t: at(r), step: stepName(r.date, result)}));
		const starts = [...new Set(data.map((d) => d.t))].sort((a, b) => a - b);
		const every = Math.ceil(starts.length / (narrow ? 6 : 14));
		const ticks = annual ? yearsAxis(starts, every, season) : {};
		const panels = (result.classes || []).slice(0, 8).map((c, i, all) => {
			const own = data.filter((r) => String(r.class) === String(c.class));
			const x = {field: 't', type: 'temporal', title: null, scale: {type: 'utc', domain: [starts[0], starts[starts.length - 1]], ...(annual ? {padding: YEAR_ROOM} : {})},
				axis: Object.assign({labelOverlap: true, labels: i === all.length - 1}, ticks)};
			const y = {field: 'ha', type: 'quantitative', title: COLUMNS.ha, scale: {zero: true}};
			const colour = MO.css('--ink-2');
			const low = own.filter((r) => Number.isFinite(r.ha) && (r.partial || r.low_coverage));
			return {data: {values: own}, height: 130, width: 'container', title: {text: c.label, fontSize: 12.5, fontWeight: 'normal'},
				layer: [
					{mark: {type: 'area', color: `#${c.colour || '6baed6'}`, opacity: 0.75, invalid: 'break-paths-show-domains'}, encoding: {x, y}},
					{mark: {type: 'line', color: colour, invalid: 'break-paths-show-domains'}, encoding: {x, y}},
					{mark: {type: 'point', filled: true, size: 40, opacity: 1, color: colour}, encoding: {x, y, tooltip: [
						{field: 'step', title: season ? SEASON : COLUMNS.date}, {field: 'label', title: COLUMNS.class},
						{field: 'ha', title: COLUMNS.ha, format: ',.1f'}, {field: 'percent', title: COLUMNS.percent, format: '.1f'},
						{field: 'coverage', title: COLUMNS.coverage, format: '.0%'},
						{field: 'no_data_ha', title: COLUMNS.no_data_ha, format: ',.1f'}]}},
					...(low.length ? [{data: {values: low}, mark: {type: 'point', filled: false, fill: HOLLOW_FILL(), stroke: colour, size: 60,
						strokeWidth: 1.5, opacity: 1, tooltip: null}, encoding: {x, y, shape: MARK_SHAPE}}] : []),
				]};
		});
		return {vconcat: panels, spacing: 12};
	}

	// The changes of the broad land covers of one region from a year to another (area_by_class with other_year, its
	// CSV of pairs of classes): a bar per broad land cover of the first year, its hectares split by the broad land cover
	// they have in the other year, in its colour; the pairs summed. Interactive: the tooltip of each part (from, to,
	// hectares, % of the region) and a click on the legend keeps a land cover of the other year. The names of the land
	// covers are those of the result (RESULT.classes, in the language of the report), the years RESULT.years.
	function transitionsSpec(rows, result) {
		const classes = result.classes || [];
		const name = new Map(classes.map((c) => [c.class, c.label]));
		const shown = (k) => name.get(k) ?? (k || L('No class', 'Sin clase'));
		const sums = new Map();
		let total = 0;
		for (const r of rows) {
			if (!(r.ha > 0)) continue;
			const key = `${r.from_landcover}\u0000${r.to_landcover}`;
			const s = sums.get(key) || {from: shown(r.from_landcover), to: shown(r.to_landcover), ha: 0,
				changed: r.from_landcover !== r.to_landcover};
			s.ha += r.ha;
			total += r.ha;
			sums.set(key, s);
		}
		const data = [...sums.values()].map((s) => ({...s, percent: total ? 100 * s.ha / total : null,
			kind: s.changed ? L('Changed', 'Cambió') : L('Unchanged', 'Sin cambios')}));
		const order = classes.map((c) => c.label).filter((l) => data.some((d) => d.from === l || d.to === l));
		for (const d of data) for (const l of [d.from, d.to]) if (!order.includes(l)) order.push(l);
		const colour = new Map(classes.map((c) => [c.label, `#${c.colour || '9e9e9e'}`]));
		const [year, other] = result.years || [];
		const inYear = (y) => y ? L(`Land cover in ${y}`, `Cubierta del suelo en ${y}`) : null;
		const pick = {name: 'to', select: {type: 'point', fields: ['to']}, bind: 'legend'};
		return {
			data: {values: data}, width: 'container', height: {step: 30}, params: [pick],
			mark: {type: 'bar', height: {band: 0.75}, stroke: MO.css('--surface') || '#ffffff', strokeWidth: 0.5},
			encoding: {
				y: {field: 'from', type: 'nominal', sort: order, title: inYear(year) || L('From', 'Desde')},
				x: {field: 'ha', type: 'quantitative', stack: 'zero', title: COLUMNS.ha},
				color: {field: 'to', type: 'nominal', scale: {domain: order, range: order.map((l) => colour.get(l) || '#9e9e9e')},
					legend: {title: inYear(other) || L('To', 'A'), orient: narrow ? 'bottom' : 'right', labelLimit: 220}},
				order: {field: 'changed', type: 'nominal'},
				opacity: {condition: {param: 'to', value: 1}, value: 0.25},
				tooltip: [{field: 'from', title: inYear(year) || COLUMNS.from_label},
					{field: 'to', title: inYear(other) || COLUMNS.to_label}, {field: 'kind', title: L('Change', 'Cambio')},
					{field: 'ha', title: COLUMNS.ha, format: ',.1f'},
					{field: 'percent', title: L('% of the region', '% de la región'), format: '.1f'}],
			},
		};
	}

	// The range [min, max] of a y axis of a result (ylim, other_ylim), or null (from the data)
	const range = (lim) => Array.isArray(lim) && lim.length === 2 && lim.every(Number.isFinite) && lim[0] < lim[1] ?
		lim : null;
	const yScale = (lim) => lim ? {domain: lim, nice: false, zero: false} : {zero: false};

	// The title of the y axis of a chart: the label or the unit of its result, but not a unit that is none
	// ('[unitless]', in the reports published before), which says nothing: then the variable (NDVI), or FALLBACK
	const UNITLESS = /^\[?\s*(unitless|none|1)?\s*\]?$/i;
	const axisTitle = (result, fallback = null) => [result.ylabel, result.unit].find((t) => t && !UNITLESS.test(String(t))) ||
		result.call?.args?.variable || fallback;

	// The year of a row of a series (of its date)
	const yearOf = (r) => String(r.date).slice(0, 4);

	// A time series with a line per year over the days of the year (time_series with doy), from the oldest year (light)
	// to the newest (dark, thicker); its y axis, that of the result (ylim) if one was given. YEARS: all the years of
	// the series, so that each year keeps its colour when the reader shows only some of them.
	function doySpec(rows, result, years) {
		const data = rows.map((r) => {
			const d = new Date(`${r.date}T00:00:00Z`);
			const doy = Math.round((d - Date.UTC(d.getUTCFullYear(), 0, 1)) / 864e5) + 1;
			return {...r, year: String(d.getUTCFullYear()), doy, day: new Date(Date.UTC(2000, 0, doy))};
		});
		const all = years || [...new Set(data.map((r) => r.year))].sort();
		const newest = all.reduce((y, x) => x > y ? x : y, '');
		const lim = range(result.ylim);
		const spec = {
			data: {values: data}, width: 'container', height: 260,
			mark: {type: 'line', point: {size: 18}, clip: Boolean(lim)},
			encoding: {
				// a tick on the first day of each month (with a season, only its months: not Jun, Jun, Jun...)
				x: {field: 'day', type: 'temporal', title: null, axis: {format: '%b', tickCount: {interval: 'month', step: 1}}},
				y: {field: 'value', type: 'quantitative', title: axisTitle(result, COLUMNS.value), scale: yScale(lim)},
				color: {field: 'year', type: 'ordinal', title: COLUMNS.year, scale: {scheme: 'viridis', reverse: true, domain: all},
					legend: {values: [...new Set(data.map((r) => r.year))].sort()}},  // only the years shown
				strokeWidth: {condition: {test: {field: 'year', equal: newest}, value: 2.5}, value: 1.2},
				tooltip: [{field: 'date', title: COLUMNS.date}, {field: 'value', title: COLUMNS.value, format: '.4~g'}],
			},
		};
		const low = data.filter(marked);
		if (!low.length) return spec;
		const {x, y, color} = spec.encoding;  // the hollow points over the lines
		return {data: spec.data, width: spec.width, height: spec.height, layer: [{mark: spec.mark, encoding: spec.encoding},
			{data: {values: low}, mark: {type: 'point', filled: false, fill: HOLLOW_FILL(), size: 34, strokeWidth: 1.3,
				opacity: 1, clip: Boolean(lim)}, encoding: {x, y, color, shape: MARK_SHAPE, tooltip: spec.encoding.tooltip}}]};
	}

	// The day of the year of the first day of each month (that of a year of 365 days, as charts.MONTH_STARTS of Python)
	const MONTH_STARTS = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335];
	// the colours of the line of the left axis and of the right axis of a profile (those of charts.doy_profile_png of
	// Python if the theme has none)
	const PROFILE_COLOURS = [['--series-1', '#1f77b4'], ['--series-other', '#d62728']];
	// the metric between the years of a profile, as the texts say it
	const BETWEEN = MO.es ? {mean: 'media', median: 'mediana', min: 'mínimo', max: 'máximo', std: 'desviación típica',
		cv: 'coeficiente de variación'} : {mean: 'mean', median: 'median', min: 'minimum', max: 'maximum',
		std: 'standard deviation', cv: 'coefficient of variation'};
	const betweenText = (m) => BETWEEN[m] || (/^p\d/.test(m) ? `${L('percentile', 'percentil')} ${m.slice(1)}` : m);

	// The seasonal profile by day of the year of one or two variables (time_series with doy and interannual or
	// other_variable): for each step of the year (each month, 16-day period or calendar day), the metric between the
	// years of its values, at its day of the year, a line per variable (result.variables, as the column variable of its
	// CSV names them). The first one on the left axis and the other one on the right axis, each with its own scale (the
	// range of the result, ylim and other_ylim, if given; else from the minimum to the maximum of its variable) and,
	// with two, its title and labels in the colour of its line; a line at 0 where it is inside an axis (that of the
	// right axis, dotted, only if its range is not that of the left one), as charts.doy_profile_png of Python.
	function doyProfileSpec(rows, result) {
		const names = (result.variables || []).length ? result.variables.slice(0, 2) :
			[...new Set(rows.map((r) => r.variable))].slice(0, 2);
		const labels = names.map((n, i) => (result.labels || [])[i] || n);
		const two = names.length > 1;
		const colours = PROFILE_COLOURS.map(([v, c]) => MO.css(v) || c);
		const lims = [range(result.ylim), two ? range(result.other_ylim) : null];
		const titles = [result.ylabel || labels[0], result.other_ylabel || labels[1]];
		const data = rows.filter((r) => r.doy !== null && names.includes(r.variable))
			.map((r) => ({...r, serie: labels[names.indexOf(r.variable)]}));
		const months = JSON.stringify(MO.MONTHS), starts = JSON.stringify(MONTH_STARTS);
		const month = `${months}[indexof(${starts}, datum.value)]`;
		const x = {field: 'doy', type: 'quantitative', title: null, scale: {domain: [1, 366], nice: false, zero: false},
			axis: {values: MONTH_STARTS, grid: false, labelExpr: narrow ? `slice(${month}, 0, 1)` : month}};
		const color = {field: 'serie', type: 'nominal', scale: {domain: labels, range: colours.slice(0, labels.length)},
			legend: two ? {columns: narrow ? 1 : 2} : null};
		const tooltip = [{field: 'label', title: COLUMNS.part}, {field: 'serie', title: 'Variable'},
			{field: 'value', title: L(`Value (${betweenText(result.interannual || 'median')} of the years)`,
				`Valor (${betweenText(result.interannual || 'median')} de los años)`), format: '.4~g'},
			{field: 'n_years', title: L('Years with a value', 'Años con valor')}, {field: 'doy', title: COLUMNS.doy}];
		const axis = (k) => {
			const lim = lims[k], c = colours[k];
			const only = {filter: {field: 'variable', equal: names[k]}};
			const values = data.filter((d) => d.variable === names[k] && Number.isFinite(d.value)).map((d) => d.value);
			const [lo, hi] = lim || (values.length ? [Math.min(...values), Math.max(...values)] : [0, 0]);
			const y = (more) => Object.assign({type: 'quantitative', title: titles[k], scale: yScale(lim),
				axis: Object.assign({orient: k ? 'right' : 'left', grid: !k}, two ? {titleColor: c, labelColor: c} : {})}, more);
			const layer = [
				{transform: [only], mark: {type: 'line', clip: Boolean(lim), invalid: 'break-paths-show-domains'},
					encoding: {x, y: y({field: 'value'}), color}},
				{transform: [only], mark: {type: 'point', filled: true, size: 30, opacity: 1, clip: Boolean(lim)},
					encoding: {x, y: y({field: 'value'}), color, tooltip}},
			];
			const same = k && lim && lims[0] && lim[0] === lims[0][0] && lim[1] === lims[0][1];
			if (lo < 0 && 0 < hi && !same) {  // below the lines; that of the right axis, dotted in its colour
				const zero = k ? {color: c, strokeDash: [2, 3]} : {color: MO.css('--baseline') || '#888888'};
				layer.unshift({data: {values: [{}]}, mark: Object.assign({type: 'rule', strokeWidth: 1}, zero),
					encoding: {y: y({datum: 0})}});
			}
			return {layer};
		};
		const spec = {data: {values: data}, width: 'container', height: 280};
		return two ? Object.assign(spec, {layer: [axis(0), axis(1)], resolve: {scale: {y: 'independent'}}}) :
			Object.assign(spec, axis(0));
	}

	// Two variables over the years (chart series_two: a table of two annual series, e.g. the NDVI and the LSWI), each
	// with its own axis, the first on the left and the second on the right, in the colours of the seasonal profile
	function seriesTwoSpec(rows, result) {
		const names = (result.variables || []).length ? result.variables.slice(0, 2) :
			[...new Set(rows.map((r) => r.variable))].slice(0, 2);
		const colours = PROFILE_COLOURS.map(([v, c]) => MO.css(v) || c);
		const titles = [result.ylabel || names[0], result.other_ylabel || names[1]];
		const series = [`${titles[0]} ${L('(left axis)', '(eje izquierdo)')}`, `${titles[1]} ${L('(right axis)', '(eje derecho)')}`];
		const data = rows.filter((r) => names.includes(r.variable) && Number.isFinite(r.value))
			.map((r) => ({...r, t: utc(r.date), serie: series[names.indexOf(r.variable)]}));
		const starts = [...new Set(data.map((d) => d.t))].sort((a, b) => a - b);
		const nYears = new Set(data.map((d) => String(d.date).slice(0, 4))).size;
		const x = {field: 't', type: 'temporal', title: null, scale: {type: 'utc', padding: YEAR_ROOM},
			axis: {...yearsAxis(starts, nYears > 20 ? 5 : 1), grid: false, labelOverlap: true}};
		const color = {field: 'serie', type: 'nominal', scale: {domain: series, range: colours.slice(0, 2)},
			legend: {columns: narrow ? 1 : 2}};
		const tooltip = [{field: 't', type: 'temporal', timeUnit: 'utcyear', title: COLUMNS.year, format: '%Y'},
			{field: 'variable', title: 'Variable'}, {field: 'value', title: COLUMNS.value, format: '.4~g'}];
		const axis = (k) => {
			const only = {filter: {field: 'variable', equal: names[k]}};
			const y = {field: 'value', type: 'quantitative', title: titles[k], scale: {zero: false, padding: 12},
				axis: {orient: k ? 'right' : 'left', grid: !k, titleColor: colours[k], labelColor: colours[k]}};
			return {layer: [
				{transform: [only], mark: {type: 'line'}, encoding: {x, y, color}},
				{transform: [only], mark: {type: 'point', filled: true, size: 40, opacity: 1}, encoding: {x, y, color, tooltip}},
			]};
		};
		return {data: {values: data}, width: 'container', height: 280, layer: [axis(0), axis(1)],
			resolve: {scale: {y: 'independent'}}};
	}

	// A profile along a line (transect): the variable against the distance, over the elevation in grey (not over the
	// sea, where it is 0 in the whole line: charts.flat_at_sea_level)
	function transectSpec(rows, result) {
		const data = rows.map((r) => ({...r, km: r.distance_m / 1000}));
		const high = rows.some((r) => Number.isFinite(r.elevation) && r.elevation !== 0);
		const across = {field: 'km', type: 'quantitative', title: L('Distance along the line (km)', 'Distancia a lo largo de la línea (km)')};
		return {
			data: {values: data}, width: 'container', height: 260, resolve: {scale: {y: 'independent'}},
			layer: [
				...(high ? [{mark: {type: 'area', color: '#bdbdbd', opacity: 0.5},
					encoding: {x: across,
						y: {field: 'elevation', type: 'quantitative', title: COLUMNS.elevation, axis: {orient: 'right'},
							scale: {zero: false}}}}] : []),
				{mark: {type: 'line', point: true, color: '#1f77b4'},
					encoding: {x: across,
						y: {field: 'value', type: 'quantitative', title: axisTitle(result, COLUMNS.value),
							scale: {zero: false}},
						tooltip: [{field: 'km', title: 'km', format: '.2f'}, {field: 'value', title: COLUMNS.value, format: '.4~g'},
							...(high ? [{field: 'elevation', title: COLUMNS.elevation, format: '.0f'}] : [])]}},
			],
		};
	}

	// The statistics of each zone (region_stats with zones: e.g. the elevation bands): the median (or else the mean, or
	// the first statistic) with the band of the percentiles 25 and 75 (or else 5 and 95) when they are there, in grey;
	// the legend says which
	function zonesSpec(rows, result) {
		const stats = result.stats || [];
		const mid = ['p50', 'median', 'mean'].find((s) => stats.includes(s)) || stats[0] || 'mean';
		const band = stats.includes('p25') && stats.includes('p75') ? ['p25', 'p75'] :
			stats.includes('p5') && stats.includes('p95') ? ['p5', 'p95'] : null;
		const order = [...new Set(rows.map((r) => r.zone_label))];
		const x = {field: 'zone_label', type: 'ordinal', sort: order, title: null, axis: {labelAngle: -20}};
		const name = COLUMNS[mid] || mid;
		const spread = band && L(`Percentiles ${band[0].slice(1)} to ${band[1].slice(1)}`, `Percentiles ${band[0].slice(1)} a ${band[1].slice(1)}`);
		const scale = {domain: band ? [name, spread] : [name], range: [palette()[0], '#9e9e9e']};
		const layer = [{mark: {type: 'line', point: true}, encoding: {x,
			y: {field: mid, type: 'quantitative', title: axisTitle(result, mid), scale: {zero: false}},
			color: {datum: name, scale},
			tooltip: [{field: 'zone_label', title: COLUMNS.zone_label}, {field: mid, title: name, format: '.4~g'},
				...(band || []).map((s) => ({field: s, title: COLUMNS[s] || s, format: '.4~g'})),
				{field: 'n_pixels', title: COLUMNS.count}]}}];
		if (band) layer.unshift({mark: {type: 'area', opacity: 0.3}, encoding: {x,
			y: {field: band[0], type: 'quantitative'}, y2: {field: band[1]}, color: {datum: spread, scale}}});
		return {data: {values: rows}, width: 'container', height: 240, layer};
	}

	// The feature of each row of an area by class (a function of the row), as the panels of its chart of Python: a new
	// one where the region changes or a class comes again; those with the same name numbered ('Sierra Nevada (2)')
	function features(rows) {
		if (rows.some((r) => r.date)) return (r) => r.region;  // in each step: their names are already numbered
		const of = new Map(), seen = new Map();
		let name, labels;
		rows.forEach((r, i) => {
			if (!i || r.region !== rows[i - 1].region || labels.has(r.label)) {
				seen.set(r.region, (seen.get(r.region) || 0) + 1);
				name = seen.get(r.region) > 1 ? `${r.region} (${seen.get(r.region)})` : r.region;
				labels = new Set();
			}
			labels.add(r.label);
			of.set(r, name);
		});
		return (r) => of.get(r);
	}

	// The hectares without data of the regions of ROWS (the same in all the rows of a region), a tile of burnTiles; none in the
	// CSVs written before them
	function noDataTile(rows) {
		const of = new Map(rows.filter((r) => Number.isFinite(r.no_data_ha)).map((r) => [r.region, r.no_data_ha]));
		if (!of.size) return [];
		const none = [...of.values()].reduce((a, b) => a + b, 0);
		const total = none + rows.reduce((s, r) => s + (r.ha || 0), 0);
		return [el('div', {class: 'stat'}, el('div', {class: 'label'}, L('Without data: not in the other figures', 'Sin datos: no está en las demás cifras')),
			el('div', {class: 'value'}, `${MO.round(none)} ha` + (none && total ? ` (${MO.num(Math.round(1000 * none / total) / 10)} %)` : '')))];
	}

	function burnTiles(rows, result) {
		const sum = (f) => rows.filter(f).reduce((s, r) => s + (r.ha || 0), 0);
		if (burnIndex(rows, result) === 'RdNBR') {  // the classes of Miller & Thode 2007: unchanged, low, moderate, high
			return el('div', {class: 'stats'},
				el('div', {class: 'stat'}, el('div', {class: 'label'}, L(`Changed area (RdNBR ≥ ${MO.num(result.burned_min ?? 0.069)})`,
					`Superficie cambiada (RdNBR ≥ ${MO.num(result.burned_min ?? 0.069)})`)),
					el('div', {class: 'value'}, `${MO.round(sum((r) => r.class >= 1))} ha`)),
				el('div', {class: 'stat'}, el('div', {class: 'label'}, L('Moderate or high severity', 'Severidad moderada o alta')),
					el('div', {class: 'value'}, `${MO.round(sum((r) => r.class >= 2))} ha`)),
				el('div', {class: 'stat'}, el('div', {class: 'label'}, L('Unchanged', 'Sin cambios')),
					el('div', {class: 'value'}, `${MO.round(sum((r) => r.class === 0))} ha`)), ...noDataTile(rows));
		}
		return el('div', {class: 'stats'},
			el('div', {class: 'stat'}, el('div', {class: 'label'}, L(`Burned area (dNBR ≥ ${MO.num(0.1)})`, `Superficie quemada (dNBR ≥ ${MO.num(0.1)})`)),
				el('div', {class: 'value'}, `${MO.round(sum((r) => r.class >= 1))} ha`)),
			el('div', {class: 'stat'}, el('div', {class: 'label'}, L('Moderate or high severity', 'Severidad moderada o alta')),
				el('div', {class: 'value'}, `${MO.round(sum((r) => r.class >= 2))} ha`)),
			el('div', {class: 'stat'}, el('div', {class: 'label'}, L('Unburned', 'No quemada')),
				el('div', {class: 'value'}, `${MO.round(sum((r) => r.class === 0))} ha`)),
			el('div', {class: 'stat'}, el('div', {class: 'label'}, L(`Regrowth (dNBR < −${MO.num(0.1)})`, `Rebrote (dNBR < −${MO.num(0.1)})`)),
				el('div', {class: 'value'}, `${MO.round(sum((r) => r.class < 0))} ha`)), ...noDataTile(rows));
	}

	// The table of the ROWS of a chart of KIND; that of the recovery metrics, with its main columns (RECOVERY) and a
	// button for the others
	function table(rows, kind, result = null) {
		const all = Object.keys(rows[0] || {});
		if (kind !== 'table' || !['DIT_years', 'RRT_years', 'recovered_pct'].every((c) => all.includes(c))) return tableOf(rows, kind, null, result);
		const box = el('div', {}, tableOf(rows, kind, RECOVERY));
		const more = L('Show all the columns', 'Mostrar todas las columnas');
		const fewer = L('Show only the main columns', 'Mostrar solo las columnas principales');
		const button = el('button', {type: 'button', class: 'button small more-columns', 'aria-expanded': 'false', onclick: () => {
			const open = button.getAttribute('aria-expanded') === 'true';
			box.replaceChildren(tableOf(rows, kind, open ? RECOVERY : null), button);
			button.setAttribute('aria-expanded', String(!open));
			button.textContent = open ? more : fewer;
			button.focus();
		}}, more);
		box.append(button);
		return box;
	}

	// The table of ROWS with the columns of its KIND, or only those of ONLY; the steps of the RESULT by their names if its
	// season crosses the new year (stepName)
	function tableOf(rows, kind, only = null, result = null) {
		const season = annualSeason(result), named = crossing(result);
		const all = Object.keys(rows[0] || {});
		const cols = (only || TABLES[kind] || (RBR_BASE.every((c) => all.includes(c)) ? RBR_STATS : all))
			.filter((c) => rows.length && c in rows[0] && (!OPTIONAL.includes(c) || rows.some((r) => r[c] != null && r[c] !== '')));
		const cell = (c, v) => season && c === 'date' && v ? stepName(v, result) :
			named && ['year', 'first_year', 'last_year', 'change_year', 'step_year'].includes(c) && Number.isFinite(v) ? yearName(v, named) :
			c === 'significant' ? (v ? L('yes', 'sí') : 'no') :
			['p_value', 'p_ar1', 'p_before', 'p_after', 'p_change', 'p_until', 'p_since', 'p_other'].includes(c) ? MO.pValue(v) :
			MO.es && ['series', 'direction', 'direction_given', 'other_metric'].includes(c) ? (VALUES_ES[v] || v || '–') :
			typeof v === 'number' ? (['n', 'n_images', 'n_pixels', 'first_year', 'last_year', 'change_year', 'step_year', 'class', 'n_reference', 'n_other',
				'doy', 'n_years'].includes(c) ? String(v) : MO.num(v)) : (v ?? '–');
		return el('div', {class: 'table-wrap'}, el('table', {class: 'data'},
			el('thead', {}, el('tr', {}, cols.map((c) => el('th', {scope: 'col'}, season && c === 'date' ? SEASON : (HEADS[kind] || {})[c] || COLUMNS[c] || c)))),
			el('tbody', {}, rows.map((r) => el('tr', {}, cols.map((c) => el('td', {}, cell(c, r[c]))))))));
	}

	// Draw the chart of RESULT (its CSV is BASE + result.csv) in CONTAINER; returns its rows.
	async function render(container, result, base) {
		const kind = result.chart;
		const rows = parse(await MO.text(base + result.csv), kind);
		// the names shown of its regions and zones (labels of the report: e.g. 'Dense pine forest' for pinar_denso)
		const names = result.region_labels;
		const shownName = (n) => names && Object.prototype.hasOwnProperty.call(names, n) ? names[n] : n;
		if (names) {
			for (const r of rows) {
				if ('region' in r) r.region = shownName(r.region);
				if ('zone_label' in r) r.zone_label = shownName(r.zone_label);
			}
			if (result.yearly) result = Object.assign({}, result, {yearly: result.yearly.map((r) => Object.assign({}, r, {region: shownName(r.region)}))});
			if (result.changes) result = Object.assign({}, result, {changes: result.changes.map((c) => Object.assign({}, c, {region: shownName(c.region)}))});
			if (result.sen) result = Object.assign({}, result, {sen: result.sen.map((s) => Object.assign({}, s, {region: shownName(s.region)}))});
		}
		// the names of the classes of its table: those of the result, in the language of the report (its CSV has them as
		// the tool wrote them, in English)
		if ((kind === 'areas' || kind === 'burn_severity') && (result.classes || []).length) {
			const classNames = new Map(result.classes.map((c) => [String(kind === 'areas' ? c.class : c.value), c.label]));
			for (const r of rows) r.label = classNames.get(String(r.class)) ?? r.label;
		}
		// the region of each row; of an area by class, its feature (one chart each, also those with the same name)
		const regionOf = kind === 'areas' ? features(rows) : (r) => r.region;
		const regions = [...new Set(rows.map(regionOf))];
		const box = el('div', {class: 'chart'});
		// a line per year: the years of the series and those shown (a checkbox each, with All and None)
		const allYears = kind === 'doy' ? [...new Set(rows.map(yearOf))].sort() : null;
		let shownYears = allYears && allYears.length > 1 ? new Set(allYears) : null;
		// what the hollow points of the chart are, under it, if it has any
		const inSteps = kind === 'areas' && rows.some((r) => r.date);  // the hectares of each class through time
		const lowArea = (r) => Number.isFinite(r.ha) && r.low_coverage && !r.partial;
		const note = el('p', {class: 'hint'}, inSteps ? LOW_AREA : HOLLOW), partialNote = el('p', {class: 'hint'}, PARTIAL),
			// by zones: whether their trends differ is not read from the test of each one
			zonesNote = result.zones_note ? [el('p', {class: 'hint'}, result.zones_note)] :
				inSteps && (result.classes || []).length > 8 ? [el('p', {class: 'hint'}, MORE_CLASSES)] : [];
		// the trends shown that change within the period, in words (publish._trend_changes)
		const changesNote = el('div', {});
		const draw = async (subset) => {
			box.replaceChildren();
			changesNote.replaceChildren(...(result.changes || []).filter((c) => subset.some((r) => (r.region || '') === (c.region || '') && (r.key ?? null) === (c.key ?? null)))
				.map((c) => el('p', {class: 'hint'}, [new Set(subset.map((r) => r.region)).size > 1 && c.region, c.label, c.text].filter(Boolean).join(': '))));
			note.hidden = !(inSteps && subset.some(lowArea) || ['series', 'doy', 'anomalies'].includes(kind) && !result.bars && subset.some(hollow) ||
				kind === 'comparison' && subset.length === 1 && (result.yearly || []).some((r) => r.region === subset[0].region && hollow(r)));
			partialNote.hidden = !(['series', 'doy'].includes(kind) && subset.some(partial) ||
				inSteps && subset.some((r) => Number.isFinite(r.ha) && r.partial));
			const room = box.clientWidth || container.clientWidth;
			narrow = room < 520;
			titleChars = Math.max(20, Math.floor((room - 60) / 7));
			const parts = new Set(subset.map((r) => r.key)).size;
			if (kind === 'series') return embed(box, seriesSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'trends' && parts > 1) return embed(box, trendsSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'trends') return box.append(...trendTiles(subset, result));
			if (kind === 'comparison') return embed(box, comparisonSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'areas') return embed(box, areasSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'transect') return embed(box, transectSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'anomalies') return embed(box, anomaliesSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'images') return embed(box, imagesSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'doy') {  // only the years the reader keeps checked
				const shown = shownYears ? subset.filter((r) => shownYears.has(yearOf(r))) : subset;
				if (!shown.length) return box.append(el('p', {class: 'empty'}, L('Choose one or more years.', 'Elige uno o más años.')));
				return embed(box, doySpec(shown, result, allYears), `${L('Chart', 'Gráfico')}: ${result.title}`);
			}
			if (kind === 'doy_profile') return embed(box, doyProfileSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'series_two') return embed(box, seriesTwoSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'zones') return embed(box, zonesSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			if (kind === 'transitions' && (result.classes || []).length && subset.some((r) => 'from_landcover' in r)) {
				// the changes of the broad land covers of the region chosen, then its pairs of classes
				const inner = el('div');
				box.append(inner);
				await embed(inner, transitionsSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
				return box.append(table(subset.filter((r) => r.ha > 0), kind));
			}
			if (kind === 'transitions') {  // its Sankey diagram (of the first region, by Python), the pairs of classes
				if (result.png && MO.safePath(result.png) && (regions.length < 2 || subset[0]?.region === regions[0])) {
					box.append(el('img', {class: 'sankey', src: base + result.png, loading: 'lazy',
						alt: `${result.title}: ${L('Sankey diagram of the changes of the broad land covers', 'diagrama de Sankey de los cambios de las cubiertas del suelo')}` +
							(regions.length > 1 ? ` (${regions[0]})` : '')}));
				}
				return box.append(table(subset.filter((r) => r.ha > 0), kind));
			}
			if (kind === 'burn_severity') {
				box.append(burnTiles(subset, result));
				const inner = el('div');
				box.append(inner);
				return embed(inner, burnSpec(subset, result), `${L('Chart', 'Gráfico')}: ${result.title}`);
			}
			return box.append(table(subset, kind, result));
		};
		let current = rows;
		if (regions.length > 1 &&
			['comparison', 'burn_severity', 'areas', 'transitions', 'zones', 'doy', 'doy_profile', 'series_two', 'anomalies', 'images'].includes(kind) ||
			regions.length > 1 && kind === 'trends' && new Set(rows.map((r) => r.key)).size > 1) {
			const id = `c-${result.id}-region`;
			current = rows.filter((r) => regionOf(r) === regions[0]);
			container.append(el('div', {class: 'map-controls'}, el('div', {class: 'field grow'},
				el('label', {for: id}, COLUMNS.region),
				el('select', {id, onchange: (e) => { current = rows.filter((r) => regionOf(r) === e.target.value); draw(current); }},
					regions.map((r) => el('option', {value: r}, r))))));
		}
		if (shownYears) {
			const boxes = allYears.map((y) => el('input', {type: 'checkbox', value: y, checked: true, onchange: (e) => {
				if (e.target.checked) shownYears.add(y); else shownYears.delete(y);
				draw(current);
			}}));
			const every = (on) => {
				boxes.forEach((b) => { b.checked = on; });
				shownYears = new Set(on ? allYears : []);
				draw(current);
			};
			container.append(el('div', {class: 'map-controls years', role: 'group', 'aria-label': L('Years shown in the chart', 'Años que muestra el gráfico')},
				el('span', {class: 'years-label'}, L('Years', 'Años')),
				allYears.map((y, i) => el('label', {class: 'check'}, boxes[i], y)),
				el('button', {type: 'button', class: 'button small', onclick: () => every(true)}, L('All', 'Todos')),
				el('button', {type: 'button', class: 'button small', onclick: () => every(false)}, L('None', 'Ninguno'))));
		}
		container.append(box, changesNote, note, partialNote, ...zonesNote);
		await draw(current);
		views.push(() => draw(current));
		return {rows, table: () => table(rows, kind, result)};
	}

	// draw the charts again with the colours of the theme when it changes
	window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => views.forEach((f) => f()));

	return {render, parse, table};
})();
