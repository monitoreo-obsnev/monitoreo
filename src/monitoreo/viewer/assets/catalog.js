// Catalogue of the reports (catalog.json): a card per report, with filters by park, variable, analysis, year of the
// data and tag (e.g. the project of a report, PRESINMED) and a search box. The filters are kept in the address
// (?area=...&year=...&tag=...), to share a selection; the addresses of the viewer in Spanish
// (?parque=...&analisis=...&anio=...) are read too. It shows the reports in the language of the page (MO.lang; those
// of a catalogue published before the languages, without lang, are in English).
'use strict';

(async () => {
	const {el, L} = MO;
	const cards = document.getElementById('cards');
	const form = document.getElementById('filters');
	const count = document.getElementById('count');
	let catalog;
	try {
		catalog = await MO.json('catalog.json');
	} catch (e) {
		MO.fail(cards, L(`Cannot read the catalogue (catalog.json): ${e.message}`,
			`No se puede leer el catálogo (catalog.json): ${e.message}`));
		return;
	}
	MO.footer(catalog);
	const all = catalog.reports || [];
	const reports = all.filter((r) => (r.lang || 'en') === MO.lang);
	// no report in the language of the browser (or saved), but some in another one: the catalogue in that language
	const others = MO.LANGS.filter((k) => k !== MO.lang && all.some((r) => (r.lang || 'en') === k));
	if (!reports.length && others.length && MO.langSource !== 'address') {
		location.replace(MO.href(location.href, others[0]));
		return;
	}

	const fold = (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
	const yearsOf = (r) => (r.periods || []).flatMap(([a, b]) => {
		const out = [];
		for (let y = Number(a.slice(0, 4)); y <= Number(b.slice(0, 4)); y++) out.push(y);
		return out;
	});
	for (const r of reports) {
		r._years = new Set(yearsOf(r));
		r._text = fold([r.title, r.question, r.summary, r.region?.name, r.region?.full_name, r.collection,
			...(r.keywords || []), ...(r.tags || []), ...(r.variables || []).flatMap((v) => [v.variable, v.name, v.sensor]),
			...(r.analyses || []).flatMap((a) => [MO.analysis(a), a.name])].join(' '));
	}

	// options of the filters, from the reports
	const options = (id, pairs) => {
		const sel = document.getElementById(id);
		for (const [value, label] of pairs) sel.append(el('option', {value}, label));
	};
	const uniq = (pairs) => [...new Map(pairs).entries()];
	const byLabel = (a, b) => String(a[1]).localeCompare(String(b[1]), MO.lang);
	options('area', uniq(reports.map((r) => [r.region?.name, r.region?.name])).filter(([v]) => v).sort(byLabel));
	options('variable', uniq(reports.flatMap((r) => (r.variables || []).map((v) => [v.variable, v.name ? `${v.variable} · ${v.name}` : v.variable]))).sort(byLabel));
	options('analysis', uniq(reports.flatMap((r) => (r.analyses || []).map((a) => [a.id, MO.analysis(a)]))).sort(byLabel));
	const years = [...new Set(reports.flatMap((r) => [...r._years]))].sort((a, b) => b - a);
	options('year', years.map((y) => [String(y), String(y)]));
	const tags = uniq(reports.flatMap((r) => (r.tags || []).map((t) => [t, t]))).sort(byLabel);
	options('tag', tags);
	document.getElementById('tag').closest('.field').hidden = !tags.length;  // no report has tags

	// the filters of the address (and those of the addresses in Spanish)
	const params = new URLSearchParams(location.search);
	for (const [old, name] of [['parque', 'area'], ['analisis', 'analysis'], ['anio', 'year']]) {
		if (params.has(old) && !params.has(name)) params.set(name, params.get(old));
	}
	for (const name of ['q', 'area', 'variable', 'analysis', 'year', 'tag']) {
		const input = form.elements[name];
		if (params.has(name)) input.value = params.get(name);
	}

	function card(r) {
		const thumb = r.thumbnail && MO.safePath(r.thumbnail)
			? el('img', {src: r.thumbnail, alt: L(`Map or chart of the report: ${r.title}`, `Mapa o gráfico del informe: ${r.title}`),
				loading: 'lazy'})
			: el('span', {class: 'none'}, L('No image', 'Sin imagen'));
		const span = r.years ? (r.years[0] === r.years[1] ? String(r.years[0]) : `${r.years[0]}-${r.years[1]}`) : null;
		return el('a', {class: 'card', href: MO.href(`report.html?id=${encodeURIComponent(r.id)}`)},
			el('div', {class: 'thumb'}, thumb),
			el('div', {class: 'card-body'},
				el('div', {class: 'kicker'}, r.region?.name || ''),
				el('h2', {}, r.title),
				r.summary && el('p', {}, r.summary),
				el('div', {class: 'meta'},
					(r.tags || []).map((t) => el('span', {class: 'chip tag', title: L('Tag', 'Etiqueta')}, t)),
					MO.variables(r.variables).map((v) => el('span', {class: 'chip'}, v)),
					span && el('span', {class: 'chip', title: L('Years of the data', 'Años de los datos')}, span),
					(r.analyses || []).map((a) => el('span', {class: 'chip analysis'}, MO.analysis(a)))),
				el('div', {class: 'card-foot'}, L('Published on ', 'Publicado el ') + MO.date(r.published) +
					(r.collection ? ` · ${r.collection}` : ''))));
	}

	function update() {
		const f = Object.fromEntries(new FormData(form).entries());
		const q = fold(f.q).split(/\s+/).filter(Boolean);
		const shown = reports.filter((r) =>
			(!f.area || r.region?.name === f.area) &&
			(!f.variable || (r.variables || []).some((v) => v.variable === f.variable)) &&
			(!f.analysis || (r.analyses || []).some((a) => a.id === f.analysis)) &&
			(!f.year || r._years.has(Number(f.year))) &&
			(!f.tag || (r.tags || []).includes(f.tag)) &&
			q.every((w) => r._text.includes(w)));
		cards.replaceChildren(...(shown.length ? shown.map(card) :
			[el('p', {class: 'empty'}, reports.length ? L('No report matches these filters.', 'Ningún informe cumple estos filtros.') :
				all.length ? [L('No report is published in English yet. ', 'Aún no hay informes publicados en español. '),
					others.map((k) => el('a', {href: MO.href(location.href, k)},
						k === 'es' ? 'See those in Spanish' : 'Ver los publicados en inglés'))] :
					L('No report is published yet.', 'Aún no hay informes publicados.'))]));
		count.textContent = shown.length === reports.length
			? L(`${reports.length} report${reports.length === 1 ? '' : 's'} published`,
				`${reports.length} informe${reports.length === 1 ? '' : 's'} publicado${reports.length === 1 ? '' : 's'}`)
			: L(`${shown.length} of ${reports.length} reports`, `${shown.length} de ${reports.length} informes`);
		// the filters in the address, with the language of the page
		const p = new URLSearchParams(Object.entries(f).filter(([, v]) => v));
		p.set('lang', MO.lang);
		history.replaceState(null, '', `?${p}`);
	}

	form.addEventListener('input', update);
	form.addEventListener('submit', (e) => e.preventDefault());
	form.addEventListener('reset', () => setTimeout(update));
	update();
})();
