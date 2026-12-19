// A report (report.html?id=<id>&lang=<lang>): its texts, a map or a chart for each result with its downloads, the call
// that produced it and the numbers of its references, the downloads of the report, its references and how to cite it.
// The report in the language of the page (reports/<id>/report.json in English, report.<lang>.json in another one); if
// it is not published in that language, the page says so, with links to the catalogue and to the other language.
'use strict';

(async () => {
	const {el, L} = MO;
	const main = document.getElementById('report');
	const id = new URLSearchParams(location.search).get('id') || '';
	MO.json('catalog.json').then((c) => MO.footer(c)).catch(() => {});
	const back = () => el('a', {href: MO.href('./')}, L('Go to the catalogue of results', 'Ir al catálogo de resultados'));
	if (!/^[a-z0-9][a-z0-9-]*$/.test(id)) {
		main.replaceChildren(el('div', {class: 'error', role: 'alert'},
			L('No report given: go back to the catalogue and choose one. ', 'No se ha indicado ningún informe: vuelve al catálogo y elige uno. '),
			back()));
		return;
	}
	const base = `reports/${id}/`;
	const fileOf = (k) => k === 'en' ? 'report.json' : `report.${k}.json`;
	let report;
	try {
		report = await MO.json(base + fileOf(MO.lang));
	} catch (e) {
		// not in this language: is it in another one?
		const others = [];
		for (const k of MO.LANGS.filter((x) => x !== MO.lang)) {
			try {
				await MO.json(base + fileOf(k));
				others.push(k);
			} catch (err) { /* not in K either */ }
		}
		// the language came only from the browser (an old link without lang): the report in the language it has
		if (others.length && MO.langSource === 'browser') {
			location.replace(MO.href(location.href, others[0]));
			return;
		}
		main.replaceChildren(el('div', {class: 'error', role: 'alert'}, others.length ?
			[L(`This report is not available in English. `, 'Este informe no está disponible en español. '),
				others.map((k) => el('a', {href: MO.href(location.href, k), hreflang: k},
					k === 'es' ? 'Read it in Spanish' : 'Leerlo en inglés')), ' · ', back()] :
			[L(`The report “${id}” does not exist or cannot be read (${e.message}). `,
				`El informe «${id}» no existe o no se puede leer (${e.message}). `), back()]));
		return;
	}
	const region = report.region || {};
	document.title = `${report.title} · ${region.name || ''} · ${L('Results of MonitorEO', 'Resultados de MonitorEO')}`;
	const files = new Map((report.files || []).map((f) => [f.path, f]));
	// the parameters of a result (monitoreo.parameters), as the file <id>.parameters.json that every tool opens
	// (apply_parameters; Parameters in the QGIS plugin and the assistant) to repeat it, and to copy
	function parametersBox(r) {
		const text = JSON.stringify(r.call.parameters, null, 1) + '\n';
		// the id of the report and of the result (r1, r2... in many reports): not the same name in the Downloads folder
		const name = `${[report.id, r.id].filter(Boolean).join('_').replace(/[^A-Za-z0-9._-]+/g, '_')}.parameters.json`;
		const url = URL.createObjectURL(new Blob([text], {type: 'application/json'}));
		const said = el('span', {class: 'copied', role: 'status', 'aria-live': 'polite'});
		const copy = el('button', {type: 'button', class: 'button small', onclick: async () => {
			try {
				await navigator.clipboard.writeText(text);
				said.textContent = L('Copied', 'Copiado');
			} catch (e) {
				said.textContent = L('Could not copy: download the file', 'No se pudo copiar: descarga el archivo');
			}
		}}, L('Copy the parameters', 'Copiar los parámetros'));
		return el('p', {class: 'parameters'},
			L('To repeat it with other dates or another region, open its parameters in any tool of MonitorEO: ',
				'Para repetirlo con otras fechas u otra región, abre sus parámetros en cualquier herramienta de MonitorEO: '),
			el('a', {class: 'button small', href: url, download: name}, L(`Download ${name}`, `Descargar ${name}`)), ' ',
			copy, ' ', said);
	}
	const link = (path, label, attrs) => MO.safePath(path)
		? el('a', Object.assign({class: 'button small', href: base + path, download: path.split('/').pop()}, attrs || {}),
			label + (files.has(path) ? ` · ${MO.bytes(files.get(path).bytes)}` : ''))
		: null;

	// head: region, title, its short answer (summary) right below it, facts
	const facts = [
		[L('Area', 'Zona'), [region.full_name || region.name,
			region.wdpa_id && [' · ', el('a', {href: `https://www.protectedplanet.net/${encodeURIComponent(region.wdpa_id)}`}, `WDPA ${region.wdpa_id}`)]]],
		region.area_km2 && [L('Surface area', 'Superficie'), `${MO.num(region.area_km2)} km²`],
		['Variables', (report.variables || []).map((v, i) => [i ? '; ' : '', v.sensor ? `${v.variable} ${L('from', 'de')} ${v.sensor}` : v.variable, v.name ? ` (${v.name})` : ''])],
		report.periods?.length > 0 && [L('Periods', 'Periodos'), report.periods.map(MO.period).join('; ')],
		[L('Analyses', 'Análisis'), (report.analyses || []).map(MO.analysis).join(', ')],
		[L('Published', 'Publicado'), MO.date(report.published)],
		[L('Authors', 'Autores'), (report.authors || []).join('; ')],
		report.collection && [L('Collection', 'Colección'), report.collection],
		// its tags, each a link to the catalogue of the reports with that tag
		report.tags?.length > 0 && [L('Tags', 'Etiquetas'), el('span', {class: 'tags'}, report.tags.map((t) =>
			el('a', {class: 'chip tag', href: MO.href(`./?tag=${encodeURIComponent(t)}`),
				title: L(`The reports with the tag ${t}`, `Los informes con la etiqueta ${t}`)}, t)))],
		report.license && [L('Licence', 'Licencia'), MO.license(report.license)],
	].filter(Boolean);
	const head = el('header', {class: 'report-head'},
		el('a', {class: 'back', href: MO.href('./')}, L('← Catalogue of results', '← Catálogo de resultados')),
		el('div', {class: 'kicker'}, region.name || ''),
		el('h1', {}, report.title),
		report.summary && el('p', {class: 'lead'}, report.summary),
		el('dl', {class: 'facts'}, facts.map(([k, v]) => el('div', {}, el('dt', {}, k), el('dd', {}, v)))));

	const parts = [head];
	if (report.question && report.question !== report.title) parts.push(el('p', {}, el('strong', {}, L('Question: ', 'Pregunta: ')), report.question));
	if (report.answer) parts.push(el('section', {class: 'prose'}, el('h2', {}, L('Answer', 'Respuesta')), MO.paragraphs(report.answer)));

	// results
	const pending = [];
	for (const r of report.results || []) {
		const section = el('section', {class: 'result', id: r.id, 'aria-labelledby': `${r.id}-title`});
		section.append(el('div', {class: 'result-head'}, el('h2', {id: `${r.id}-title`}, r.title), r.caption && el('p', {}, r.caption)));
		if (Array.isArray(r.warnings) && r.warnings.length) {  // those of its data (periods, Landsat sensors, pixel filters, sea), as the tools give them
			section.append(el('div', {class: 'result-warnings', role: 'note'},
				el('strong', {}, L('Warnings about the data', 'Avisos sobre los datos')),
				el('p', {}, L('Some days or pixels of this result may have no data, or values not comparable between sensors:',
					'Algunos días o píxeles de este resultado pueden no tener datos, o valores no comparables entre sensores ' +
					'(detalle en inglés, como lo dan las herramientas):')),
				el('ul', {}, r.warnings.map((w) => el('li', {}, String(w))))));
		}
		const content = el('div', {class: 'result-body'});
		section.append(content);
		const tools = el('div', {class: 'result-tools'});
		if (r.kind === 'figure' && MO.safePath(r.file)) {  // a figure of a map for reports and papers
			if (r.image && MO.safePath(r.image)) {
				content.append(el('figure', {class: 'animation'}, el('img', {src: base + r.image, alt: r.title, loading: 'lazy'})));
			}
			tools.append(...[link(r.file, L('Download the figure', 'Descargar la figura'))].filter(Boolean));
		} else if (r.kind === 'animation' && MO.safePath(r.gif)) {
			// an animation (a timelapse): the GIF of Earth Engine with its dates, title, colour ramp and credits on it
			content.append(el('figure', {class: 'animation'},
				el('img', {src: base + r.gif, alt: `${r.title}: ${L('a frame per time step', 'un fotograma por paso de tiempo')}` +
					(r.frames?.length ? ` (${r.frames[0]} ${L('to', 'a')} ${r.frames[r.frames.length - 1]})` : ''), loading: 'lazy'})));
			tools.append(...[link(r.gif, L('Download the GIF', 'Descargar el GIF')), r.mp4 && link(r.mp4, L('Video (MP4)', 'Vídeo (MP4)'))].filter(Boolean));
		} else if (r.kind === 'map' && MO.safePath(r.cog)) {
			try {
				MO.map.render(content, r, base);
			} catch (e) {
				content.append(el('p', {class: 'map-error'}, L(`Cannot draw the map: ${e.message}`, `No se puede dibujar el mapa: ${e.message}`)));
			}
			tools.append(...[link(r.cog, L('Download the GeoTIFF', 'Descargar el GeoTIFF'),
				{title: L('Cloud Optimized GeoTIFF, with all the layers', 'Cloud Optimized GeoTIFF, con todas las capas')})].filter(Boolean));
		} else if (r.kind === 'chart' && MO.safePath(r.csv)) {
			const tableBox = el('div');
			let table = null;
			const show = L('Show the table', 'Mostrar la tabla'), hide = L('Hide the table', 'Ocultar la tabla');
			const toggle = el('button', {class: 'button small', type: 'button', 'aria-expanded': 'false', disabled: true}, show);
			pending.push(MO.chart.render(content, r, base).then((res) => {
				toggle.disabled = false;
				toggle.addEventListener('click', () => {
					const open = toggle.getAttribute('aria-expanded') === 'true';
					if (!table) table = res.table();
					tableBox.replaceChildren(...(open ? [] : [table]));
					toggle.setAttribute('aria-expanded', String(!open));
					toggle.textContent = open ? show : hide;
				});
			}).catch((e) => content.append(el('p', {class: 'map-error'}, L(`Cannot draw the chart: ${e.message}`,
				`No se puede dibujar el gráfico: ${e.message}`)))));
			content.append(tableBox);
			// a result that is only a table (the RBR) is shown already: no button to show it again
			tools.append(...[r.chart !== 'table' && toggle, link(r.csv, L('Download the CSV', 'Descargar el CSV')),
				r.png && link(r.png, L('Chart (PNG)', 'Gráfico (PNG)'))].filter(Boolean));
		}
		section.append(tools);
		if (r.manual?.length) {  // what each variable is: its section of the manual (the wiki)
			// the section in the language of the page (the url of the report is in its language; url_es, in Spanish)
			section.append(el('p', {class: 'result-refs'}, L('What it is (manual): ', 'Qué es (manual): '), r.manual.map((m, i) =>
				[i ? ' · ' : '', el('a', {href: (MO.es && m.url_es) || m.url, target: '_blank', rel: 'noopener'}, m.title)])));
		}
		if (r.data_source) {  // the Earth Engine collections of its values and their product level
			section.append(el('p', {class: 'result-refs'}, L('Data: ', 'Datos: '), String(r.data_source)));
		}
		if (r.references?.length && report.references?.length) {
			section.append(el('p', {class: 'result-refs'}, L('References: ', 'Referencias: '), r.references.map((n, i) =>
				[i ? ', ' : '', el('a', {href: `#ref-${n}`}, `[${n}]`)])));
		}
		if (r.call) {
			const args = JSON.stringify(r.call.args, null, 1);
			section.append(el('details', {class: 'call'},
				el('summary', {}, L('How it was computed', 'Cómo se calculó')),
				el('p', {}, L('With the tool ', 'Con la herramienta '), el('code', {}, r.call.tool),
					L(' of MonitorEO (MCP server, QGIS plugin, Python and R). In Python:',
						' de MonitorEO (servidor MCP, complemento de QGIS, Python y R). En Python:')),
				el('pre', {}, `import monitoreo.services as mo\nmo.init('<${L('Google Cloud project', 'proyecto de Google Cloud')}>')\n${r.call.python}`),
				el('p', {}, L('Arguments of the call (JSON):', 'Argumentos de la llamada (JSON):')),
				el('pre', {}, args),
				r.call.parameters && parametersBox(r)));
		}
		parts.push(section);
	}

	if (report.method) parts.push(el('section', {class: 'prose'}, el('h2', {}, L('Method', 'Método')), MO.paragraphs(report.method)));
	for (const s of report.sections || []) parts.push(el('section', {class: 'prose'}, el('h2', {}, s.title), MO.paragraphs(s.text)));

	// downloads
	const rows = (report.files || []).filter((f) => MO.safePath(f.path)).map((f) => el('tr', {},
		el('td', {}, f.title), el('td', {class: 'type'}, f.type || ''), el('td', {class: 'size'}, MO.bytes(f.bytes)),
		el('td', {class: 'get'}, el('a', {class: 'button small', href: base + f.path, download: f.path.split('/').pop(),
			'aria-label': L(`Download ${f.title}`, `Descargar ${f.title}`)}, L('Download', 'Descargar')))));
	const json = fileOf(MO.lang);
	rows.push(el('tr', {}, el('td', {}, L(`Description of the report and of each result, with their calls (${json})`,
		`Descripción del informe y de cada resultado, con sus llamadas (${json})`)),
		el('td', {class: 'type'}, 'JSON'), el('td', {class: 'size'}, ''),
		el('td', {class: 'get'}, el('a', {class: 'button small', href: base + json}, L('Open', 'Abrir')))));
	parts.push(el('section', {class: 'block'}, el('h2', {}, L('Downloads', 'Descargas')), el('table', {class: 'downloads'}, el('tbody', {}, rows))));

	// references of the results (their variables, data and methods, Earth Engine and MonitorEO) and credits of the data
	if (report.references?.length) {
		parts.push(el('section', {class: 'prose references'}, el('h2', {}, L('References', 'Referencias')),
			el('ol', {}, report.references.map((ref, i) => el('li', {id: `ref-${i + 1}`}, ref.citation,
				ref.url && /^https?:\/\//.test(ref.url) ? [' ', el('a', {href: ref.url}, ref.url)] : ''))),
			report.credits?.length > 0 && el('p', {class: 'credits'}, report.credits.join(' · '))));
	}

	const url = location.href.split('#')[0];
	parts.push(el('section', {class: 'prose'}, el('h2', {}, L('How to cite', 'Cómo citar')),
		el('p', {}, `${(report.authors || []).join('; ')} (${report.published.slice(0, 4)}). ${region.full_name || region.name}: ` +
			`${report.title} ${L('Results of MonitorEO-OBSNEV', 'Resultados de MonitorEO-OBSNEV')}, ${MO.date(report.published)}. `, el('a', {href: url}, url)),
		report.license && el('p', {}, L('The data and maps of this report are published under the ',
			'Los datos y mapas de este informe se publican con la licencia '), MO.license(report.license),
		L(' licence', ''), report.license.text ? `: ${report.license.text}` : '.')));

	main.replaceChildren(...parts);
	if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
	await Promise.allSettled(pending);
})();
