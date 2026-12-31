// Viewer of results of MonitorEO-OBSNEV: helpers of the catalogue and the report pages (namespace MO).
// The texts come from catalog.json and report.json, written by monitoreo.publish; they are always shown as text.
// The viewer is in English or in Spanish (MO.lang): that of ?lang= in the address, else the one the reader chose
// (saved in the browser), else that of the browser (es* is Spanish, any other English). Each report is in one
// language; the catalogue shows those of the language chosen, and every text of the pages is in it.
'use strict';

const MO = (() => {
	const LANGS = ['en', 'es'];
	const NAMES = {en: 'English', es: 'Español'};
	const KEY = 'monitoreo-viewer-lang';

	// [language, where it comes from: 'address', 'saved' or 'browser'] (the charts are also drawn in Node by the tests,
	// without an address, storage nor browser: English)
	function chosenLang() {
		if (typeof location === 'undefined') return ['en', 'browser'];
		const asked = new URLSearchParams(location.search).get('lang');
		if (LANGS.includes(asked)) return [asked, 'address'];
		try {
			const saved = localStorage.getItem(KEY);
			if (LANGS.includes(saved)) return [saved, 'saved'];
		} catch (e) { /* no storage (private window, blocked): the language of the browser */ }
		return [typeof navigator !== 'undefined' && /^es\b/i.test(navigator.language || '') ? 'es' : 'en', 'browser'];
	}

	const [lang, langSource] = chosenLang();
	const es = lang === 'es';
	const locale = es ? 'es-ES' : 'en-US';
	document.documentElement.lang = lang;
	// The text in the language of the page: L('Map', 'Mapa').
	const L = (en, sp) => es ? sp : en;

	const MONTHS = es ? ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sept', 'oct', 'nov', 'dic'] :
		['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
	const MONTH_NAMES = es ? ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre',
		'octubre', 'noviembre', 'diciembre'] : ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
		'September', 'October', 'November', 'December'];
	// the names of the analyses of monitoreo.publish by their id (a report published by an older version may have them
	// in another language)
	const ANALYSES = es ? {series: 'Serie temporal', trend: 'Tendencia', comparison: 'Comparación de periodos',
		burn_severity: 'Severidad de incendios', map: 'Mapa', animation: 'Animación', areas: 'Superficie por clase',
		gradients: 'Gradientes', profile: 'Perfil estacional', anomalies: 'Anomalías estandarizadas',
		recovery: 'Recuperación tras una perturbación', images: 'Número de imágenes', statistics: 'Estadísticas de regiones'} : {series: 'Time series', trend: 'Trend',
		comparison: 'Comparison of periods', burn_severity: 'Burn severity', map: 'Map', animation: 'Animation',
		areas: 'Area by class', gradients: 'Gradients', profile: 'Seasonal profile', anomalies: 'Standardized anomalies',
		recovery: 'Recovery after a disturbance', images: 'Number of images', statistics: 'Statistics of regions'};

	// An address of the site relative to the page ('./', 'report.html', with its parameters and fragment).
	const relative = (u) => (u.pathname.split('/').pop() || './') + u.search + u.hash;

	// An address of the viewer (index.html or report.html, with its parameters) in the language K (default: that of
	// the page).
	function href(url, k) {
		const u = new URL(url, location.href);
		u.searchParams.set('lang', k || lang);
		return u.origin === location.origin ? relative(u) : u.href;
	}

	// The texts of the pages in Spanish: data-es (the text of the element), data-es-<attribute> (that attribute).
	function translatePage() {
		if (!es) return;
		for (const e of document.querySelectorAll('*')) {
			for (const a of [...e.attributes]) {
				if (a.name === 'data-es') e.textContent = a.value;
				else if (a.name.startsWith('data-es-')) e.setAttribute(a.name.slice(8), a.value);
			}
		}
	}

	// The switch of the language in the header (English / Español): the same page in the other language, the choice
	// saved; links to the catalogue keep the language.
	function languageSwitch() {
		if (typeof document.querySelectorAll !== 'function') return;  // no page (Node)
		translatePage();
		for (const a of document.querySelectorAll('a[data-keep-lang]')) a.setAttribute('href', href(a.getAttribute('href')));
		const nav = document.querySelector('.site-header nav');
		if (!nav) return;
		const box = el('span', {class: 'langs', role: 'group', 'aria-label': L('Language', 'Idioma')});
		LANGS.forEach((k, i) => {
			box.append(i ? el('span', {class: 'sep', 'aria-hidden': 'true'}, '/') : '',
				el('a', {href: href(location.href, k), hreflang: k, lang: k,
					'aria-current': k === lang ? 'true' : null, onclick: (e) => {
						e.currentTarget.href = href(location.href, k);  // with the filters of the address now
						try { localStorage.setItem(KEY, k); } catch (err) { /* not saved: the address has it */ }
					}}, NAMES[k]));
		});
		nav.append(box);
	}

	// A file of the site, checked with the server each time (no-cache); a 304 that reaches the page (a browser whose
	// cache lost the file but kept its date) asks for it again without the cache.
	async function get(url) {
		let r = await fetch(url, {cache: 'no-cache'});
		if (r.status === 304) r = await fetch(url, {cache: 'reload'});
		if (!r.ok) throw new Error(`${url}: ${r.status} ${r.statusText}`);
		return r;
	}

	async function json(url) {
		return (await get(url)).json();
	}

	async function text(url) {
		return (await get(url)).text();
	}

	// An element with attributes (on* are listeners) and children (nodes or texts, never HTML).
	function el(tag, attrs, ...children) {
		const e = document.createElement(tag);
		for (const [k, v] of Object.entries(attrs || {})) {
			if (v === null || v === undefined || v === false) continue;
			if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
			else if (k === 'class') e.className = v;
			else e.setAttribute(k, v === true ? '' : v);
		}
		for (const c of children.flat(Infinity)) {
			if (c === null || c === undefined || c === false) continue;
			e.append(c instanceof Node ? c : String(c));
		}
		return e;
	}

	// Paragraphs of a text (separated by a blank line).
	function paragraphs(t) {
		return String(t || '').split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean).map((p) => el('p', {}, p));
	}

	// A path of a file of the site: relative, without '..' (the files of report.json).
	function safePath(p) {
		return typeof p === 'string' && /^[A-Za-z0-9._\-/]+$/.test(p) && !p.split('/').includes('..') && !p.startsWith('/');
	}

	// grouped from the thousands in both languages (1.234 and 1,234), as the charts (charts.js, LOCALE): es-ES groups
	// only from 10.000 by default
	const grouping = {useGrouping: 'always'};
	const nf = new Intl.NumberFormat(locale, {maximumSignificantDigits: 4, ...grouping});

	// A number in the language of the page (0.25 or 0,25) with SIG significant digits (default 4), without -0.
	function num(v, sig) {
		if (v === null || v === undefined || v === '' || Number.isNaN(Number(v))) return '–';
		const x = Number(v);
		if (x === 0) return '0';
		const f = sig ? new Intl.NumberFormat(locale, {maximumSignificantDigits: sig, ...grouping}) : nf;
		return f.format(x).replace(/^-/, '−');
	}

	// A latitude or a longitude with 5 decimals.
	function coord(v) {
		return new Intl.NumberFormat(locale, {minimumFractionDigits: 5, maximumFractionDigits: 5, useGrouping: false})
			.format(v).replace(/^-/, '−');
	}

	// A number rounded to integer (or to one decimal below 10), e.g. hectares.
	function round(v) {
		if (v === null || v === undefined || Number.isNaN(Number(v))) return '–';
		const x = Number(v);
		return new Intl.NumberFormat(locale, {maximumFractionDigits: Math.abs(x) < 10 ? 1 : 0, ...grouping}).format(x).replace(/^-/, '−');
	}

	function signed(v, sig) {
		const s = num(v, sig);
		return Number(v) > 0 ? `+${s}` : s;
	}

	function pValue(p) {
		if (p === null || p === undefined || p === '') return '–';
		return Number(p) < 0.001 ? `< ${num(0.001)}` : num(p, 2);
	}

	function bytes(n) {
		if (n < 1024) return `${n} B`;
		if (n < 1024 * 1024) return `${num(n / 1024, 3)} KB`;
		return `${num(n / 1024 / 1024, 3)} MB`;
	}

	function date(d) {
		const [y, m, day] = String(d).slice(0, 10).split('-');
		return `${Number(day)} ${MONTHS[Number(m) - 1]} ${y}`;
	}

	// '2001-2024', '2023' or '15 May 2023 – 14 Aug 2023' (in Spanish '15 may 2023 – 14 ago 2023'), as
	// monitoreo.publish.period_text.
	function period(p) {
		const [a, b] = p;
		if (a.slice(5) === '01-01' && b.slice(5) === '12-31') return a.slice(0, 4) === b.slice(0, 4) ? a.slice(0, 4) : `${a.slice(0, 4)}-${b.slice(0, 4)}`;
		return `${date(a)} – ${date(b)}`;
	}

	function css(name) {
		return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
	}

	// The name of an analysis {id, name} of catalog.json or report.json.
	function analysis(a) {
		return ANALYSES[a.id] || a.name;
	}

	function variables(vs) {
		return (vs || []).map((v) => v.sensor ? `${v.variable} · ${v.sensor}` : v.variable);
	}

	// The name of a licence {name, url} of catalog.json or report.json, with a link to its text.
	function license(lic) {
		return /^https:\/\/\S+$/.test(lic.url || '') ? el('a', {href: lic.url, rel: 'license'}, lic.name) : lic.name;
	}

	// The alternative text of each logo of monitoreo.about, by its file name.
	const LOGO_ALT = es ? {
		'monitoreo_obsnev.png': 'Observatorio de Cambio Global de Sierra Nevada, Universidad de Granada, Ministerio de Ciencia, Innovación y Universidades, cofinanciado por la Unión Europea, Agencia Estatal de Investigación y Junta de Andalucía',
		'nevadeo_feder.jpg': 'Cofinanciado por la Unión Europea, Gobierno de España (Fondos Europeos), Junta de Andalucía y Universidad de Granada',
		'biodiversa.png': 'Biodiversa+, Asociación Europea para la Biodiversidad'} : {
		'monitoreo_obsnev.png': 'Sierra Nevada Global Change Observatory, University of Granada, Ministry of Science, Innovation and Universities, co-funded by the European Union, State Research Agency and Regional Government of Andalusia',
		'nevadeo_feder.jpg': 'Co-funded by the European Union, Government of Spain (European Funds), Regional Government of Andalusia and University of Granada',
		'biodiversa.png': 'Biodiversa+, European Biodiversity Partnership'};

	// The footer: description, acknowledgements, citation, disclaimer and logos of monitoreo.about in the language of the page, and
	// the licence of the site (in catalog.json: about_by_lang and license_by_lang; a catalogue published before the
	// languages has them in English only).
	function footer(catalog) {
		const f = document.querySelector('.site-footer .wrap');
		const about = catalog && ((catalog.about_by_lang || {})[lang] || (es ? null : catalog.about));
		const lic = catalog && ((catalog.license_by_lang || {})[lang] || (es ? null : catalog.license));
		if (!f || !about) return;
		const doi = /^10\.\d{4,9}\/\S+$/.test(about.doi || '') && `https://doi.org/${about.doi}`;
		f.replaceChildren(
			el('h2', {}, about.name || 'MonitorEO-OBSNEV'),
			el('p', {}, about.description),
			el('p', {}, about.acknowledgements),
			about.citation && el('p', {}, el('strong', {}, L('How to cite MonitorEO: ', 'Cómo citar MonitorEO: ')),
				doi ? [about.citation.replace(doi, ''), el('a', {href: doi}, doi)] : about.citation),
			about.disclaimer && el('p', {class: 'disclaimer'}, el('strong', {}, L('Disclaimer: ', 'Aviso: ')), about.disclaimer, ' ',
				/^https:\/\//.test(about.limitations || '') && el('a', {href: about.limitations}, L('More in the manual', 'Más en el manual'))),
			lic && el('p', {}, L('The data and maps of this site are published under the ',
				'Los datos y mapas de este sitio se publican con la licencia '), license(lic),
			L(' licence, unless a report says otherwise', ', salvo que un informe indique otra'), lic.text ? `: ${lic.text}` : '.',
			L(' Each report says how to cite it.', ' Cada informe dice cómo citarlo.')),
			el('div', {class: 'logos'}, (about.logos || []).filter(safePath).map(src =>
				el('img', {src, alt: LOGO_ALT[src.split('/').pop()] || '', loading: 'lazy'}))),
			el('div', {class: 'footer-links'},
				about.manual && el('a', {href: about.manual}, L('Manual', 'Manual')),
				about.repository && el('a', {href: about.repository}, L('Code (GPL-3.0)', 'Código (GPL-3.0)'))),
			feedbackLinks(about.feedback));
	}

	// "Suggest a change or report an error" (monitoreo.about.feedback): a new issue of GitHub or the anonymous form,
	// each with what it is (public with an account, or anonymous); only https links
	function feedbackLinks(fb) {
		const links = (fb && fb.links) || {};
		const ok = (u) => /^https:\/\//.test(u || '');
		if (!ok(links.issue) && !ok(links.form)) return null;
		document.querySelectorAll('a[href="#feedback"]').forEach(a => { a.hidden = false; });  // its link in the header
		return el('div', {class: 'feedback', id: 'feedback'}, el('h3', {}, fb.button || L('Suggest a change or report an error', 'Sugerir un cambio o informar de un error')),
			el('ul', {},
				ok(links.issue) && el('li', {}, el('a', {href: links.issue, target: '_blank', rel: 'noopener'}, fb.issue || 'GitHub')),
				ok(links.form) && el('li', {}, el('a', {href: links.form, target: '_blank', rel: 'noopener'}, fb.form || L('Anonymous form', 'Formulario anónimo')))));
	}

	function fail(container, message) {
		container.replaceChildren(el('div', {class: 'error', role: 'alert'}, message));
	}

	return {json, text, el, paragraphs, safePath, num, coord, round, signed, pValue, bytes, date, period, css, analysis, variables,
		license, footer, fail, MONTHS, MONTH_NAMES, lang, langSource, es, locale, L, href, languageSwitch, LANGS, NAMES};
})();
MO.languageSwitch();  // the pages load their scripts at the end of the body: the header and the footer are there
