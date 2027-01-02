// Maps of the reports: the Cloud Optimized GeoTIFF of a result drawn by OpenLayers (WebGL) with the legend of one of
// its bands, over a base map, and the values of every band of a pixel on click, read by geotiff.js at full
// resolution (the overviews of the COG only serve to draw it). A map of several bands can show another band on the
// left of a line that the reader moves (the swipe, as the split maps of geemap): e.g. the reference period and the
// other one of a comparison.
'use strict';

MO.map = (() => {
	const {el, L} = MO;
	const T = MO.L;  // L is also the legend of a band below
	const images = new Map();
	const maps = [];  // the maps of the page (to inspect them from the console)
	const NOT_SIGNIFICANT = '#c9c8c2';
	// breaks_map (LandTrendr): its bands of years, and those without a value where the model of the pixel (its band
	// n_segments) has no change (YEAR_BANDS and CHANGE_BANDS of publish.py)
	const YEAR_BANDS = ['year', 'year_latest'];
	const CHANGE_BANDS = [...YEAR_BANDS, 'magnitude', 'duration_years', 'pre_value', 'rate'];
	const BASEMAPS = [
		['osm', L('Map (OpenStreetMap)', 'Mapa (OpenStreetMap)'), () => new ol.source.OSM()],
		['pnoa', L('PNOA orthophoto (Spain)', 'Ortofoto PNOA (España)'), () => new ol.source.XYZ({
			url: 'https://www.ign.es/wmts/pnoa-ma?request=GetTile&service=WMTS&VERSION=1.0.0&Layer=OI.OrthoimageCoverage' +
				'&Style=default&Format=image/jpeg&TileMatrixSet=GoogleMapsCompatible&TileMatrix={z}&TileRow={y}&TileCol={x}',
			attributions: L('PNOA orthophoto © Instituto Geográfico Nacional (Spain)', 'Ortofoto PNOA © Instituto Geográfico Nacional (España)'),
			maxZoom: 19})],
		['none', L('No base map', 'Sin mapa de fondo'), null],
	];

	// The name of a band with its unit: the slope of data without a unit (unit 'per year', 'por año') in 'change per year'.
	const bandTitle = (b) => !b.unit ? b.label :
		`${b.label} (${['per year', 'por año'].includes(b.unit) ? T('change per year', 'cambio por año') : b.unit})`;
	const rgba = (hex, a = 1) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).concat(a);

	// The index (from 0) of the band that says where a pixel without a value in BAND has a model without a change, or -1.
	const modelBand = (result, band) => CHANGE_BANDS.includes(band.name) ? result.bands.findIndex((b) => b.name === 'n_segments') : -1;

	// 'No change detected', with the smallest change asked for (min_magnitude) if the map has one: the smaller ones have
	// no value either.
	function noChange(result) {
		const least = result.call && result.call.args && Number(result.call.args.min_magnitude);
		return least ? T(`No change of at least ${MO.num(least)} detected`, `Sin cambio de al menos ${MO.num(least)} detectado`) :
			T('No change detected', 'Sin cambio detectado');
	}

	// Colour expression of OpenLayers of a band (its index, from 1) with its legend.
	function colour(band, index) {
		const L = band.legend, v = ['band', index];
		if (L.type === 'categories') return ['match', v, ...L.classes.flatMap((c) => [c.value, rgba(c.color)]), [0, 0, 0, 0]];
		// in classes of its values: the colour of the first class whose upper break it does not reach
		if (L.type === 'breaks') return ['case', ...L.breaks.flatMap((b, i) => [['<', v, b], rgba(L.classes[i].color)]),
			rgba(L.classes[L.classes.length - 1].color)];
		const n = L.palette.length;
		return ['interpolate', ['linear'], v, ...L.palette.flatMap((c, k) => [L.min + (L.max - L.min) * k / (n - 1), rgba(c)])];
	}

	// The colours of the bar of the legend L, evenly spaced: its palette, or on a logarithmic scale (L.log) the colours
	// that the map paints at values evenly spaced on a logarithmic axis (maps.legend_colours)
	function barColours(L) {
		if (!L.log) return L.palette;
		const n = L.palette.length, rgb = L.palette.map((c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)));
		return L.palette.map((c, k) => {
			const v = L.min * Math.pow(L.max / L.min, k / (n - 1));
			const x = Math.min(Math.max((v - L.min) / (L.max - L.min), 0), 1) * (n - 1), i = Math.min(Math.floor(x), n - 2);
			return `rgb(${rgb[i].map((a, j) => Math.round(a + (rgb[i + 1][j] - a) * (x - i))).join(',')})`;
		});
	}

	function style(result, band, dim) {
		const names = result.bands.map((b) => b.name);
		let c = colour(band, names.indexOf(band.name) + 1);
		const sig = result.significance;
		if (dim && sig) c = ['case', ['>=', ['band', names.indexOf(sig.band) + 1], sig.alpha], rgba(NOT_SIGNIFICANT), c];
		// a pixel without a value in this band is not painted, or is grey where its model has no change
		const model = modelBand(result, band);
		const none = model < 0 ? [0, 0, 0, 0] :
			['case', ['==', ['band', model + 1], result.nodata], [0, 0, 0, 0], rgba(NOT_SIGNIFICANT)];
		// the source adds an alpha band after the bands of the file: 0 outside the image
		return {color: ['case', ['==', ['band', names.length + 1], 0], [0, 0, 0, 0],
			['==', ['band', names.indexOf(band.name) + 1], result.nodata], none, c]};
	}

	function legend(box, result, band, dim, side) {
		const L = band.legend;
		// with the swipe, each legend says its side of the line (SIDE: 'left' or 'right')
		const name = bandTitle(band);
		const title = side ? `${side === 'left' ? T('Left', 'Izquierda') : T('Right', 'Derecha')}: ${name}` : name;
		const items = [el('div', {class: 'legend-title'}, title)];
		if (L.type === 'categories' || L.type === 'breaks') {
			for (const c of L.classes) items.push(el('span', {class: 'legend-item'}, el('span', {class: 'swatch', style: `background:${c.color}`}), c.label));
		} else {
			const ticks = [L.min, L.max];
			if (L.min < 0 && L.max > 0) ticks.splice(1, 0, 0);
			if (L.log) ticks.splice(1, 0, Math.sqrt(L.min * L.max));  // the middle of a logarithmic axis
			// the values beyond the ends of the ramp have the colours of the ends (but τ goes from -1 to 1)
			const label = (v, i) => {
				const s = number(band, v);
				// the years go from the first to the last one, but in the reports with their percentiles 1 and 99
				if (L.open_start && i === 0) return `≤ ${s}`;  // the start of those changes was not seen
				if (YEAR_BANDS.includes(band.name) && band.stats && (i === 0 ? band.stats.min >= v : band.stats.max <= v)) return s;
				if (band.name === 'tau' || i === 1 && ticks.length === 3) return s;
				return i === 0 ? `≤ ${s}` : `≥ ${s}`;
			};
			items.push(el('div', {class: 'legend-ramp'},
				el('div', {class: 'legend-bar', style: `background:linear-gradient(to right,${barColours(L).join(',')})`}),
				el('div', {class: 'legend-ticks'}, ticks.map((v, i) => el('span', {}, band.name === 'p_value' && i === 0 ? '0' : label(v, i))))));
			// how the range of the colours was computed (percentiles 1 and 99 of the values, or given by the user)
			if (L.how) items.push(el('div', {class: 'legend-how'}, `${T('Colours', 'Colores')}: ${L.how}`));
		}
		if (modelBand(result, band) >= 0) {
			items.push(el('span', {class: 'legend-item'}, el('span', {class: 'swatch', style: `background:${NOT_SIGNIFICANT}`}), noChange(result)));
		}
		if (dim && result.significance) {
			items.push(el('span', {class: 'legend-item'}, el('span', {class: 'swatch', style: `background:${NOT_SIGNIFICANT}`}),
				T(`No significant trend (p ≥ ${MO.num(result.significance.alpha)})`,
					`Sin tendencia significativa (p ≥ ${MO.num(result.significance.alpha)})`)));
		}
		box.replaceChildren(...items);
	}

	// A value of BAND with 3 significant digits; a year, as a whole number without a separator (1994).
	const number = (band, v) => YEAR_BANDS.includes(band.name) ? String(Math.round(v)) : MO.num(v, 3);

	// The text of BAND in the pixel with VALUES (of every band; null: NoData), for the click.
	function cell(result, band, values) {
		const at = (name) => { const i = result.bands.findIndex((b) => b.name === name); return i < 0 ? null : values[i]; };
		const v = at(band.name), model = modelBand(result, band);
		if (v === null && model >= 0 && values[model] !== null) {
			const s = noChange(result);
			return s[0].toLowerCase() + s.slice(1);
		}
		// a change inside a gap of the images: the years in which it can have started
		const latest = band.name === 'year' && v !== null ? at('year_latest') : null;
		return latest !== null && latest > v ? `${format(band, v)}-${number(band, latest)}` : format(band, v);
	}

	function format(band, v) {
		if (v === null || v === undefined || Number.isNaN(v)) return L('no data', 'sin datos');
		if (band.legend.type === 'categories') {
			const c = band.legend.classes.find((x) => x.value === Math.round(v));
			return c ? c.label : number(band, v);
		}
		if (band.legend.type === 'breaks') {  // its value and its class
			const i = band.legend.breaks.filter((b) => v >= b).length;
			return `${number(band, v)} (${band.legend.classes[i].label})`;
		}
		if (band.name === 'p_value') return MO.pValue(v);
		if (band.name === 'n') return MO.num(v);
		// 'per year' and 'por año': a unit that is not one
		return number(band, v) + (band.unit && !['per year', 'por año'].includes(band.unit) ? ` ${band.unit}` : '');
	}

	// Values of every band of the pixel of the COG at COORD (web Mercator), or null outside it.
	async function query(url, result, coord) {
		if (!images.has(url)) images.set(url, GeoTIFF.fromUrl(url, {allowFullFile: true}).then((t) => t.getImage()));
		const img = await images.get(url);
		const [x, y] = ol.proj.transform(coord, 'EPSG:3857', result.crs);
		const [ox, oy] = img.getOrigin(), [rx, ry] = img.getResolution();
		const col = Math.floor((x - ox) / rx), row = Math.floor((y - oy) / ry);
		if (col < 0 || row < 0 || col >= img.getWidth() || row >= img.getHeight()) return null;
		const data = await img.readRasters({window: [col, row, col + 1, row + 1]});
		return result.bands.map((b, i) => {
			const v = data[i][0];
			return v === result.nodata || !Number.isFinite(v) ? null : v;
		});
	}

	function render(container, result, base) {
		const url = new URL(base + result.cog, location.href).href;
		if (!window.ol || !window.proj4 || !window.GeoTIFF) {
			container.append(el('p', {class: 'map-error'}, L('The libraries of the map could not be loaded (OpenLayers, proj4, geotiff.js).',
				'No se pudieron cargar las bibliotecas del mapa (OpenLayers, proj4, geotiff.js).')));
			return;
		}
		if (!ol.proj.get(result.crs)) {
			proj4.defs(result.crs, result.proj4);
			ol.proj.proj4.register(proj4);
		}
		let band = result.bands.find((b) => b.name === result.band) || result.bands[0];
		let dim = Boolean(result.significance);
		// nodata NaN, not that of the file: OpenLayers gives 0 to a band without a value where another band has one, which
		// has the colour of a true 0 (or the first one of the ramp); so the style gets the NoData of each band as it is
		const source = new ol.source.GeoTIFF({
			sources: [{url, nodata: NaN}], normalize: false, interpolate: false, projection: result.crs,
			sourceOptions: {allowFullFile: true}});
		const layer = new ol.layer.WebGLTile({source, style: style(result, band, dim), opacity: 0.9});
		// the base map that the report chose for this map (basemap of publish: osm, pnoa or none), or OpenStreetMap
		const initial = BASEMAPS.find((b) => b[0] === result.basemap) || BASEMAPS[0];
		const background = new ol.layer.Tile({source: initial[2] ? initial[2]() : null, visible: Boolean(initial[2])});
		const target = el('div', {class: 'map', role: 'region', 'aria-label': `${L('Map', 'Mapa')}: ${result.title}`});
		const box = el('div', {class: 'legend'});
		const leftBox = el('div', {class: 'legend legend-left', hidden: true});  // that of the layer on the left of the swipe
		// the legends of both layers: the main one, and that of the left one while the swipe compares them
		const legends = () => {
			legend(box, result, band, dim, left ? 'right' : null);
			leftBox.hidden = !left || !layer.getVisible();
			if (left) legend(leftBox, result, left, false, 'left');
		};
		const popup = el('div', {class: 'popup'});
		const overlay = new ol.Overlay({element: popup, positioning: 'bottom-center', offset: [0, -12], autoPan: {animation: {duration: 200}}});

		const id = `m-${result.id}`;
		const controls = el('div', {class: 'map-controls'});
		// the swipe: another band of the same file on the left of a line, drawn only there (scissor of WebGL)
		let left = null;
		// the line drawn on the map where the swipe divides the two layers, moved with the slider (not a control: the
		// slider is): shown only while they are compared and the layer is on
		const line = el('div', {class: 'swipe-line', hidden: true, 'aria-hidden': 'true'});
		const placeLine = () => {
			line.style.left = `${Number(swipe.value)}%`;
			line.hidden = !left || !layer.getVisible();
		};
		const swipe = el('input', {id: `${id}-swipe`, type: 'range', min: 0, max: 100, step: 1, value: 50, disabled: true,
			'aria-label': L('Position of the line between the two layers', 'Posición de la línea entre las dos capas'),
			oninput: () => { placeLine(); map && map.render(); }});
		target.append(line);
		const compared = new ol.layer.WebGLTile({source, style: style(result, band, false), opacity: 0.9, visible: false});
		// each layer only on its side of the line: a pixel without a value in one does not show the other
		const clip = (side) => (e) => {
			if (!left) return;
			const gl = e.context, size = map.getSize();
			const bottomLeft = ol.render.getRenderPixel(e, [0, size[1]]);
			const topRight = ol.render.getRenderPixel(e, [size[0], 0]);
			const width = topRight[0] - bottomLeft[0];
			const cut = Math.round((topRight[0] - bottomLeft[0]) * Number(swipe.value) / 100);
			if (side === 'right') {  // the first layer of the canvas: OpenLayers clears it inside the scissor only
				gl.bindFramebuffer(gl.FRAMEBUFFER, null);
				gl.clearColor(0, 0, 0, 0);
				gl.clear(gl.COLOR_BUFFER_BIT);
			}
			gl.enable(gl.SCISSOR_TEST);
			gl.scissor(bottomLeft[0] + (side === 'left' ? 0 : cut), bottomLeft[1], side === 'left' ? cut : width - cut,
				topRight[1] - bottomLeft[1]);
		};
		for (const [l, side] of [[compared, 'left'], [layer, 'right']]) {
			l.on('prerender', clip(side));
			l.on('postrender', (e) => e.context.disable(e.context.SCISSOR_TEST));
		}
		if (result.bands.length > 1) {
			controls.append(el('div', {class: 'field grow'}, el('label', {for: `${id}-band`}, L('Layer', 'Capa')),
				el('select', {id: `${id}-band`, onchange: (e) => {
					band = result.bands.find((b) => b.name === e.target.value);
					layer.setStyle(style(result, band, dim));
					legends();
				}}, result.bands.map((b) => el('option', {value: b.name, selected: b.name === band.name}, bandTitle(b))))));
		}
		if (result.bands.length > 1) {
			controls.append(el('div', {class: 'field'}, el('label', {for: `${id}-left`}, L('Compare with (left)', 'Comparar con (izquierda)')),
				el('select', {id: `${id}-left`, onchange: (e) => {
					left = result.bands.find((b) => b.name === e.target.value) || null;
					compared.setVisible(Boolean(left) && layer.getVisible());
					swipe.disabled = !left;
					if (left) compared.setStyle(style(result, left, false));
					placeLine();
					legends();
					map && map.render();
				}}, [el('option', {value: ''}, '—')].concat(result.bands.map((b) => el('option', {value: b.name},
					bandTitle(b)))))),
				el('div', {class: 'field grow'}, el('label', {for: `${id}-swipe`}, L('Line', 'Línea')), swipe));
		}
		if (result.significance) {
			controls.append(el('label', {class: 'check'}, el('input', {type: 'checkbox', checked: dim, onchange: (e) => {
				dim = e.target.checked;
				layer.setStyle(style(result, band, dim));
				legends();
			}}), L(`Grey where the trend is not significant (p ≥ ${MO.num(result.significance.alpha)})`,
				`En gris donde la tendencia no es significativa (p ≥ ${MO.num(result.significance.alpha)})`)));
		}
		controls.append(
			el('div', {class: 'field'}, el('label', {for: `${id}-base`}, L('Base map', 'Mapa de fondo')),
				el('select', {id: `${id}-base`, onchange: (e) => {
					const make = BASEMAPS.find((b) => b[0] === e.target.value)[2];
					background.setVisible(Boolean(make));
					if (make) background.setSource(make());
				}}, BASEMAPS.map(([v, label]) => el('option', {value: v, selected: v === initial[0]}, label)))),
			el('div', {class: 'field'}, el('label', {for: `${id}-opacity`}, L('Opacity', 'Opacidad')),
				el('input', {id: `${id}-opacity`, type: 'range', min: 0, max: 1, step: 0.05, value: 0.9,
					oninput: (e) => { layer.setOpacity(Number(e.target.value)); compared.setOpacity(Number(e.target.value)); }})),
			// the layer of the result on or off, to see the base map under it (and the layer of the comparison with it)
			el('label', {class: 'check'}, el('input', {id: `${id}-show`, type: 'checkbox', checked: true, onchange: (e) => {
				layer.setVisible(e.target.checked);
				compared.setVisible(e.target.checked && Boolean(left));
				placeLine();
				legends();
			}}), L('Show the layer', 'Mostrar la capa')));
		container.append(controls, target, leftBox, box,
			el('p', {class: 'map-note'}, L('Click on the map to see the values of all the layers at that pixel; zoom in and out with the mouse wheel or the buttons',
				'Haz clic en el mapa para ver los valores de todas las capas en ese píxel; acerca y aleja con la rueda del ratón o con los botones') +
				(result.resolution ? L(` (pixels of ${MO.num(result.resolution)} m`, ` (píxeles de ${MO.num(result.resolution)} m`) : '') +
				(result.images ? L(`; computed from ${result.images} images)`, `; calculado a partir de ${result.images} imágenes)`) : result.resolution ? ')' : '') + '.'));
		legends();

		const extent = ol.proj.transformExtent(result.bounds, 'EPSG:4326', 'EPSG:3857');
		// where it opens: its view if the report gave one (a part of the map, e.g. where small patches are seen), else all
		const start = Array.isArray(result.view) && result.view.length === 4 ?
			ol.proj.transformExtent(result.view, 'EPSG:4326', 'EPSG:3857') : extent;
		let map;
		try {
			map = new ol.Map({
				target, layers: [background, layer, compared], overlays: [overlay],
				view: new ol.View({projection: 'EPSG:3857', maxZoom: 19}),
				// the mouse wheel zooms the map in and out without Ctrl (the interactions of OpenLayers by default); the page
				// scrolls with the wheel outside the map
				controls: ol.control.defaults.defaults({
					zoomOptions: {zoomInTipLabel: L('Zoom in', 'Acercar'), zoomOutTipLabel: L('Zoom out', 'Alejar')},
					rotateOptions: {tipLabel: L('Reset rotation', 'Restablecer la rotación')},
					attributionOptions: {collapsible: true, tipLabel: L('Attributions', 'Atribuciones')}}).extend([
					new ol.control.ZoomToExtent({extent, label: '⤢', tipLabel: L('Show the whole map', 'Mostrar todo el mapa')}),
					new ol.control.ScaleLine({units: 'metric'}), new ol.control.FullScreen({tipLabel: L('Full screen', 'Pantalla completa')})]),
			});
		} catch (e) {
			target.replaceChildren(el('p', {class: 'map-error'}, L(`This browser cannot draw the map (WebGL): ${e.message}`,
				`Este navegador no puede dibujar el mapa (WebGL): ${e.message}`)));
			return;
		}
		// fit the map when it gets its size (the page adds it to the document later, which OpenLayers does not see)
		new ResizeObserver(() => map.updateSize()).observe(target);
		let fitted = false;
		const fit = () => {
			const size = map.getSize();
			if (fitted || !size || !size[0] || !size[1]) return;
			fitted = true;
			map.getView().fit(start, {padding: [16, 16, 16, 16]});
		};
		map.on('change:size', fit);
		fit();
		maps.push(map);
		source.on('tileloaderror', () => target.dataset.error = 'tiles');

		const close = () => overlay.setPosition(undefined);
		map.on('singleclick', async (e) => {
			let values;
			try {
				values = await query(url, result, e.coordinate);
			} catch (err) {
				values = undefined;
				popup.replaceChildren(el('button', {class: 'close', 'aria-label': L('Close', 'Cerrar'), onclick: close}, '×'),
					L(`Cannot read the pixel: ${err.message}`, `No se puede leer el píxel: ${err.message}`));
				overlay.setPosition(e.coordinate);
				return;
			}
			if (!values || values.every((v) => v === null)) {
				close();
				return;
			}
			const [lon, lat] = ol.proj.toLonLat(e.coordinate);
			popup.replaceChildren(
				el('button', {class: 'close', 'aria-label': L('Close', 'Cerrar'), onclick: close}, '×'),
				el('table', {}, result.bands.map((b) => el('tr', {class: b.name === band.name ? 'current' : null},
					el('td', {}, b.label), el('td', {}, cell(result, b, values))))),
				// latitude and longitude (in Spanish with decimal commas, separated by a semicolon)
				el('div', {class: 'where'}, `${MO.coord(lat)}${L(', ', '; ')}${MO.coord(lon)}`));
			overlay.setPosition(e.coordinate);
		});
		map.on('pointermove', (e) => {
			if (e.dragging) return;
			target.style.cursor = layer.getData(e.pixel) ? 'crosshair' : '';
		});
		return map;
	}

	return {render, query, maps, style, legend, cell};
})();
