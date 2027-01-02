"""Build the app of MonitorEO for the Earth Engine Code Editor from the Python package of this repository:

  catalog.js         the catalog (catalog.json with the corrections and the NBR of catalog.py), with the band of every
                     name of the formulas resolved as sensors.parse_formula does, the tables of classes of the
                     categorical layers (classes: the ecoregions and biomes), the themes of the menu (also those of
                     the data of Earth Engine outside the catalog, catalog.OTHER_THEMES), a slim copy of the index of
                     the GEE Community Catalog (community.json.gz) and of that of the Earth Engine data catalog
                     (eecatalog.json.gz), the collections of each variable with the dates and short titles of their
                     images (coverage: the check of the periods and the line «Data: ...», monitoreo.coverage), the
                     texts of about.py and the credits and references of the administrative units and the seas
                     (regions: FAO GAUL 2025, the municipalities of Spain of the IGN and the sea areas of the IHO of
                     Marine Regions, as catalog.json gives them)
  monitoreo_app.js   catalog.js, core.js and ui.js in a single script: paste it in a new script of the Code Editor and
                     publish it as an app (Apps > New App); the fallback of the git route below

The app is published from the git repository of its scripts in Earth Engine, users/monitoreo-obsnev/monitoreo (see
modules and gee/push_app.py): Earth Engine refuses any file of a repository over 512 KiB and monitoreo_app.js is
bigger, so there the app is the script app (ui.js), which requires the module core (core.js), which requires the
module recovery (a block of core.js, see split_core) and the modules of the catalog catalog_1, catalog_2... They are written from the catalog.js, core.js and ui.js there are, without Earth Engine:

  python gee/build.py --modules DIR

Run it after changing catalog.json, about.py, community.json.gz, core.js or ui.js (Earth Engine is needed for the
band names):

  python gee/build.py --project my-ee-project

After changing only core.js or ui.js, monitoreo_app.js can be written from the catalog.js there is, without Earth
Engine (every run also copies catalog.js and core.js into the field app, campo/):

  python gee/build.py --app-only

At each release (a new version and date, see __released__), the about of catalog.js (version, date of the release and
the version in the links of suggestions), its credits of the administrative units and monitoreo_app.js are written
again, also without Earth Engine (and so after changing those credits or references in catalog.json):

  python gee/build.py --about-only
"""

import argparse
import base64
import io
import json
import os
import re
import shutil
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'src'))

from monitoreo import (__released__, __version__, about, areas, catalog, community, coverage, eecatalog,  # noqa: E402
                       municipalities, references, seas, sensors, services)

FIELDS = ['ref', 'type', 'type_en', 'index', 'vname', 'vname_en', 'sensor', 'col', 'm', 'tr', 'dr', 'unit', 'ft',
          'scale', 'offset', 'minp', 'maxp', 'pm', 'log_ramp', 'class_colours', 'blue_below', 'large_areas', 'sea', 'two_periods', 'metric', 'axis', 'static',
          'band', 'terrain', 'image_asset', 'theme', 'classes',  # classes: the key of the table of a categorical layer
          'circular',  # circular: an angle (ASPECT), whose conditions of where with min greater than max go across 0
          'product', 'hours',  # the QA of another product (the night LST of MODIS), the solar hours kept (ECOSTRESS)
          'denominator', 'min_denominator']  # EVI, CLre, CLreB7, MSI, NDCI: no data where the denominator of ft is below it
FEW = ['water_only', 'valid_area']  # only in the entries that have them: the Chl-a of Sentinel-2, only over water
LOGO_WIDTHS = [340, 340, 200]  # pixels of the logos of about.LOGOS in the app (the Code Editor shows them at their size)
COMMUNITY_DOCS = community.SITE + '/projects/'  # where the pages of the datasets of the GEE Community Catalog are
REPO = 'users/monitoreo-obsnev/monitoreo'  # the git repository of the scripts of the app in Earth Engine
MAX_FILE = 524288  # bytes: the biggest file Earth Engine takes in a push to a repository (measured; any push size)
LIMIT = 516096  # bytes of each file of the repository of the app (504 KiB), with a margin of 8 KiB under MAX_FILE: core.js
# and ui.js together took 515,822 bytes on 2026-11-27, so they are two files since then (the module core and the app)
MODULE = re.compile(r'app|core|recovery|catalog_[0-9]+')  # the names of the files that modules writes
BLOCK = re.compile(r'^\t// gee/build\.py: the module (\w+) begins here.*?\n(.*?)^\t// gee/build\.py: the module \1 ends here\n', re.M | re.S)
# the tables of the regions whose credits the app shows (core.js, CITED_REGIONS): the administrative units, FAO GAUL
# 2025 (levels 1 and 2) and the municipalities of Spain of the IGN (level 3), and the seas of the IHO (Marine Regions)
ADMIN_DATASETS = [areas.GAUL[1], areas.GAUL[2], municipalities.ASSET, seas.ASSET]


def entries():
	out = []
	for e in catalog.variables():
		kind, bands = sensors.parse_formula(e)
		out.append(dict({k: e.get(k) for k in FIELDS}, fk=kind, fb=bands,
		                **{k: e[k] for k in FEW if e.get(k)}))
	return out


def logo(path, width):
	"""Data URL of the logo PATH resized to WIDTH pixels: the apps of Earth Engine only show images of data URLs."""
	from PIL import Image

	img = Image.open(path)
	img = img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)
	buf = io.BytesIO()
	kind = 'jpeg' if img.mode == 'RGB' else 'png'
	img.save(buf, kind, **({'quality': 90} if kind == 'jpeg' else {'optimize': True}))
	return f'data:image/{kind};base64,' + base64.b64encode(buf.getvalue()).decode('ascii')


def eecatalog_index():
	"""The copy of the index of the Earth Engine data catalog (monitoreo.eecatalog) for the app, slim: each image or
	collection of images as [id, title, 1 if a collection of images (0: an image), first year, last year (None: it
	goes on, its last image at most eecatalog.OPEN days older than the copy or eecatalog.AHEAD days after it),
	keywords (with spaces)], in the order of the index (see searchCatalog in core.js). Without their descriptions,
	which the app does not search."""
	rows = []
	for d in eecatalog.load()['datasets']:
		rows.append([d['id'], d['title'], 1 if d['type'] == 'image_collection' else 0,
		             int(d['start'][:4]) if d.get('start') else None, int(d['end'][:4]) if d.get('end') else None,
		             ' '.join(d.get('keywords') or [])])
	return {'downloaded': eecatalog.load().get('downloaded'), 'datasets': rows}


def community_index():
	"""The copy of the index of the GEE Community Catalog (monitoreo.community) for the app, slim: its themes
	([English, Spanish], all of community.THEMES, in its order) and licences once, and each image or collection of
	images as [id, title, 1 if a collection of images (0: an image), theme (its index in themes), page (its URL after
	docs, or the whole URL if it is elsewhere), licence (its index in licences, or None)], in the order of the index
	(see communityDatasets in core.js)."""
	snap = community.load()
	themes = [[en, es] for en, es in community.THEMES]
	order = {en: i for i, (en, _) in enumerate(community.THEMES)}
	licences, rows = [], []
	for d in community.datasets():
		lic = d.get('license_text') if d.get('license') == 'custom' else d.get('license')  # as assets.cite
		if lic and lic not in licences:
			licences.append(lic)
		docs = d.get('docs') or ''
		rows.append([d['id'], d['title'], 1 if d['type'] == 'image_collection' else 0, order[d['theme']],
		             docs[len(COMMUNITY_DOCS):] if docs.startswith(COMMUNITY_DOCS) else docs,
		             licences.index(lic) if lic else None])
	return {'site': community.SITE, 'docs': COMMUNITY_DOCS, 'licence': community.LICENCE, 'source': snap.get('source'),
	        'date': snap.get('date'), 'themes': themes, 'licences': licences,
	        'datasets': rows}


def region_credits():
	"""The credits and references of the administrative units of the app (ADMIN_DATASETS), as the package cites a
	region of them (references.of_datasets, references.get): {table: {'credit': its line or None, 'references':
	[{'citation', 'url', 'text'}]}} (see adminCredits in core.js)."""
	out = {}
	for col in ADMIN_DATASETS:
		ids, credits = references.of_datasets([col])
		refs = [references.get(i) for i in ids]
		out[col] = {'credit': credits[0] if credits else None,
		            'references': [{k: r[k] for k in ('citation', 'url', 'text')} for r in refs]}
	return out


def catalog_text(data):
	"""The text of catalog.js for DATA: a JSON object (one per line, sorted), with the datasets of the GEE Community
	Catalog one per line, so that the copy of its index does not take a line per value."""
	slim = dict(data, community='@COMMUNITY@')
	text = json.dumps(slim, ensure_ascii=False, indent=1, sort_keys=True)
	index = data['community']
	head = json.dumps({k: v for k, v in index.items() if k != 'datasets'}, ensure_ascii=False, sort_keys=True,
	                  separators=(',', ':'))
	rows = ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in index['datasets'])
	return text.replace('"@COMMUNITY@"', head[:-1] + ',"datasets":[\n' + rows + '\n]}', 1)


def about_texts(logos=True):
	"""The texts of about.py for the app, with the version of the package and the date of its release; with LOGOS,
	the logos as data URLs (they need PIL)."""
	texts = {'name': 'MonitorEO-OBSNEV', 'description': about.DESCRIPTION, 'acknowledgements': about.ACKNOWLEDGEMENTS,
	         'citation': about.CITATION, 'doi': about.DOI, 'manual': about.MANUAL, 'repository': about.REPOSITORY,
	         'disclaimer': about.DISCLAIMER, 'limitations': about.LIMITATIONS,
	         'feedback': dict(about.FEEDBACK, links=about.feedback('gee', __version__)),
	         'version': __version__, 'released': __released__}  # shown under the subtitle
	if logos:
		texts['logos'] = [logo(p, w) for p, w in zip(about.LOGOS, LOGO_WIDTHS)]
	return texts


def read_catalog():
	"""The data of the catalog.js there is."""
	with open(os.path.join(HERE, 'catalog.js'), encoding='utf-8') as f:
		text = f.read()
	return json.loads(text[text.index('{'):text.rstrip().rindex('}') + 1])


def write_catalog(data):
	with open(os.path.join(HERE, 'catalog.js'), 'w', encoding='utf-8') as f:
		f.write('// Written by build.py from src/monitoreo (catalog.json, catalog.py, about.py, community.json.gz): do not '
		        'edit.\n')
		f.write(f'var CATALOG = {catalog_text(data)};\n')


def ascii_js(text):
	"""TEXT in ASCII only, with \\u escapes (valid in the strings, regular expressions and comments of these files; a
	character beyond U+FFFF as its two surrogates): pasting the script in the Code Editor cannot then garble the
	accents, nor can Earth Engine read the files of its repository in another encoding."""
	out = []
	for c in text:
		n = ord(c)
		if n < 128:
			out.append(c)
		elif n < 0x10000:
			out.append(f'\\u{n:04x}')
		else:
			n -= 0x10000
			out.append(f'\\u{0xd800 + (n >> 10):04x}\\u{0xdc00 + (n & 0x3ff):04x}')
	return ''.join(out)


def _read(name):
	with open(os.path.join(HERE, name), encoding='utf-8') as f:
		return f.read()


def app():
	"""Write monitoreo_app.js: catalog.js, core.js and ui.js in a single script; and copy catalog.js and core.js into
	the field app (campo/), which computes with them unchanged."""
	text = ascii_js('\n'.join(_read(name) for name in ('catalog.js', 'core.js', 'ui.js')))
	with open(os.path.join(HERE, 'monitoreo_app.js'), 'w', encoding='ascii') as f:
		f.write('// MonitorEO for the Earth Engine Code Editor and Earth Engine Apps. Written by gee/build.py from\n'
		        '// catalog.js, core.js and ui.js of https://github.com/monitoreo-obsnev/monitoreo: do not edit.\n\n')
		f.write(text)
	campo = os.path.join(HERE, '..', 'campo', 'app', 'src', 'main', 'assets', 'www', 'lib')  # the field app, next to HERE
	if os.path.isdir(campo):
		for name in ('catalog.js', 'core.js'):
			shutil.copyfile(os.path.join(HERE, name), os.path.join(campo, name))


def _js(value, depth=0):
	"""VALUE in JSON (a valid expression of JavaScript) with a line for each key of an object and each element of an
	array of objects or arrays, down to DEPTH 3: a line is a variable, a dataset or a text of the about, not a whole
	key of the catalog."""
	if depth < 3 and isinstance(value, dict) and value:
		return '{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ':' + _js(v, depth + 1)
		                          for k, v in value.items()) + '\n}'
	if depth < 3 and isinstance(value, list) and any(isinstance(v, (dict, list)) for v in value):
		return '[\n' + ',\n'.join(_js(v, depth + 1) for v in value) + '\n]'
	return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def _catalog_module(n, keys, entries):
	head = (f'MonitorEO for Earth Engine Apps: part {n} of the catalog (catalog.js), with its keys {", ".join(keys)}, '
	        'required by the script app of this repository. Written by gee/build.py from catalog.js of '
	        'https://github.com/monitoreo-obsnev/monitoreo: do not edit.')
	return (''.join(f'// {line}\n' for line in textwrap.wrap(head, 117, break_on_hyphens=False)) +
	        'exports.part = {\n' + ',\n'.join(entries[k] for k in keys) + '\n};\n')


def catalog_modules(data, limit=LIMIT):
	"""The modules of the catalog DATA (that of catalog.js) for the git repository of the app, [text of catalog_1,
	text of catalog_2...]: its keys, in their order, packed greedily into modules that set exports.part (an object
	with some keys of the catalog), each of at most LIMIT bytes, in ASCII. ValueError if a key alone does not fit."""
	entries = {k: ascii_js(json.dumps(k) + ':' + _js(v, 1)) for k, v in data.items()}
	out, keys = [], []
	for k in data:
		if keys and len(_catalog_module(len(out) + 1, keys + [k], entries)) > limit:
			out.append(_catalog_module(len(out) + 1, keys, entries))
			keys = []
		keys.append(k)
		if len(keys) == 1 and len(_catalog_module(len(out) + 1, keys, entries)) > limit:
			raise ValueError(f'the key {k!r} of the catalog alone takes '
			                 f'{len(_catalog_module(len(out) + 1, keys, entries))} bytes in a module, over the limit of '
			                 f'{limit} bytes of a file of the repository of the app: split it in gee/build.py')
	if keys:
		out.append(_catalog_module(len(out) + 1, keys, entries))
	return out


def without_comments(text, indent=True):
	"""The JavaScript TEXT without its lines that are only a comment (//), a quarter of core.js, nor the tabs its lines start
	with (22 KB; not with INDENT False): they do not fit in a file of the repository of the app (LIMIT) with the rest. The
	comments after code stay."""
	text = re.sub(r'^[ \t]*//.*\n', '', text, flags=re.M)
	return re.sub(r'^\t+', '', text, flags=re.M) if indent else text


def _plain(text):
	"""TEXT, lines of core.js, to look for its names: without comments nor the texts of its strings, and the declarations of
	several lines (var A = 1, and B = 2 in the next one) in one."""
	text = re.sub(r"'(?:[^'\\\n]|\\.)*'", "''", without_comments(text, False))
	text = re.sub(r'[ \t]*(?<![:\\])//.*$', '', text, flags=re.M)
	return re.sub(r'^\tvar .*(?:(?<=,)\n\t\t+[A-Za-z_$][\w$]* = .*)+', lambda m: re.sub(r',\n\t+', ', ', m.group(0)), text, flags=re.M)


def _declared(text):
	"""({functions}, {variables}) that TEXT, lines of core.js, declares in the scope of the core (with one tab): also those after
	a comma (var A = 1, B = 2) and those without a value."""
	lines = re.findall(r'^\tvar (.*)$', text, re.M)
	return set(re.findall(r'^\tfunction (\w+)\(', text, re.M)), {
		n for line in lines for n in re.findall(r'(?:^|, )(\w+)(?= = |[,;])', re.sub(r"'[^']*'|\[[^\]]*\]|\{[^}]*\}", '0', line))
		if not n[0].isdigit()}


def _reassigned(name, text):
	"""Whether TEXT, lines of core.js, gives the variable NAME another value after its declaration, or declares it without one."""
	return bool(re.search(rf'^\t(?!var ).*(?<![\w.])(?<!var ){name} *(?:[-+*/|]?=(?!=)|\+\+|--)', text, re.M) or
	            re.search(rf'^\tvar (?:.*, )?{name}[,;]', text, re.M))


def split_core(text):
	"""(core, {name: text}): core.js (TEXT) without the blocks between its lines «gee/build.py: the module NAME begins here» and
	«... ends here», and those blocks as modules, all without comments and in ASCII. The module of a block sets exports.make, a
	function of the functions and constants of the core that the block uses (an object), which gives those of the block; in its
	place, the core calls it and declares them, so that the rest of core.js does not change. core.js stays whole for the
	field app, monitoreo_app.js and the tests. ValueError if a block uses ee or CATALOG, or a variable that the core declares
	after it or that changes, or if a variable above it takes its value from the block (the module would have its first value)."""
	parts, found = {}, list(BLOCK.finditer(text))
	for m in found:
		name, block, before = m.group(1), _plain(m.group(2)), _plain(text[:m.start()])
		outside = before + _plain(text[m.end():])
		words = set(re.findall(r'(?<![\w.])[A-Za-z_$][\w$]*', block))
		functions, variables = _declared(block)
		core_functions, core_variables = _declared(outside)
		above = _declared(before)[1]
		own, uses = sorted(functions | variables), sorted((core_functions | core_variables) & words - functions - variables)
		local = lambda n, piece: re.search(rf'^\t\t+.*\bvar (?:[^;\n]*, )?{n}\b|function *\w*\([^)]*\b{n}\b', piece, re.M)  # noqa: E731
		pieces = re.split(r'^(?=\t(?:function|var)\b)', block, flags=re.M)  # a name of the core can be that of a variable of a function
		uses = [n for n in uses if n not in core_variables or any(
			re.search(rf'(?<![\w.$]){n}(?![\w$])', p) and not local(n, p) for p in pieces)]
		wrong = sorted(words & {'ee', 'CATALOG'}) + [n for n in uses if n in core_variables and (
			n not in above or _reassigned(n, outside))] + [n for n in sorted(variables) if _reassigned(n, block + outside)] + [
			n for n in own if re.search(rf'^\tvar .*(?<![\w.$]){n}(?![\w$]| *:)', before, re.M)]
		if wrong:
			raise ValueError(f"the module {name} of core.js cannot have {', '.join(wrong)}: move its lines of begin and end")
		lines = lambda names, sep, form: textwrap.fill(sep.join(form.format(n) for n in names), 117, break_long_words=False)  # noqa: E731
		parts[name] = ('exports.make = function (core) {\n' + lines(uses, ', ', '{0}=core.{0}').join(('var ', ';\n')) +
		               without_comments(ascii_js(m.group(2))) + 'return {\n' + lines(own, ', ', '{0}:{0}') + '\n};\n};\n')
		call = f"var {name}Module = {name}Made({{\n" + lines(uses, ', ', '{0}:{0}') + '\n});\nvar ' + lines(
			own, ', ', '{0}=' + name + 'Module.{0}') + ';\n'
		text = text.replace(m.group(0), call)
	return without_comments(ascii_js(text)), parts


def modules(repo=REPO, limit=LIMIT):
	"""The files of the git repository REPO of the app in Earth Engine, {name: text}, from the catalog.js, core.js and
	ui.js there are (without Earth Engine): app, the script published (ui.js, with the MonitorEO of the module core);
	core, the module of core.js (the catalog filled from the modules of the catalog, then core.js without the lines that are
	only a comment nor its indentation, which it exports as MonitorEO); recovery, the block of core.js with the metrics of the
	recovery, which the core requires too (split_core); and catalog_1, catalog_2..., the modules of the catalog
	(catalog_modules). Earth Engine refuses any file over 512 KiB (MAX_FILE), so each is in ASCII (with the \\u escapes of monitoreo_app.js) and of at most LIMIT bytes.
	Each file requires the modules by their literal paths (REPO:core, REPO:catalog_1), as Earth Engine needs to bundle
	them when it publishes the app. ValueError if a file does not fit in LIMIT."""
	if not re.fullmatch(r'[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)+', repo):
		raise ValueError(f'{repo!r} is not the path of a repository of Earth Engine (e.g. {REPO})')
	parts = catalog_modules(read_catalog(), limit)
	names = [f'catalog_{n}' for n in range(1, len(parts) + 1)]
	text, blocks = split_core(_read('core.js'))
	requires = ',\n'.join(f"\trequire('{repo}:{name}')" for name in names)
	source = ('// Written by gee/build.py from catalog.js, core.js and ui.js of\n'
	          '// https://github.com/monitoreo-obsnev/monitoreo: do not edit. Earth Engine refuses any file of a\n'
	          '// repository over 512 KiB: the app (ui.js) requires the module core (core.js), which requires the\n'
	          '// modules of the catalog catalog_1, catalog_2... The comments of core.js are in the repository of GitHub.\n\n')
	app = (f'// MonitorEO for Earth Engine Apps: the script app of the repository {repo}, published\n'
	       f'// with Apps > the pencil of MonitorEO > Overwrite from repository script path {repo}:app.\n' + source +
	       f"var MonitorEO = require('{repo}:core').MonitorEO;\n\n")
	core = (f'// MonitorEO for Earth Engine Apps: the module core of the repository {repo}, required by its\n'
	        '// script app.\n' + source +
	        'var CATALOG = {};\n'
	        f'[\n{requires}\n].forEach(function (m) {{\n'
	        '\tfor (var key in m.part) CATALOG[key] = m.part[key];\n'
	        '});\n' + ''.join(f"var {name}Made = require('{repo}:{name}').make;\n" for name in blocks) + '\n')
	files = {'app': app + ascii_js(_read('ui.js')),
	         'core': core + text + '\nexports.MonitorEO = MonitorEO;\n'}
	files.update((name, f'// MonitorEO for Earth Engine Apps: the module {name} of the repository {repo}, required by its\n'
	              '// module core.\n' + source + part) for name, part in blocks.items())
	files.update(zip(names, parts))
	for name, text in files.items():
		if len(text.encode('ascii')) > limit:
			raise ValueError(f'the file {name} of the repository of the app takes {len(text)} bytes, over the limit of '
			                 f'{limit}: split it in gee/build.py')
	return files


def write_modules(directory, files):
	"""Write FILES ({name: text}, those of modules) into DIRECTORY, and remove the files of an older build that are
	not among them (a catalog_N no longer needed); the other files stay. The names removed."""
	os.makedirs(directory, exist_ok=True)
	removed = sorted(n for n in os.listdir(directory)
	                 if MODULE.fullmatch(n) and n not in files and os.path.isfile(os.path.join(directory, n)))
	for name in removed:
		os.remove(os.path.join(directory, name))
	for name, text in files.items():
		with open(os.path.join(directory, name), 'w', encoding='ascii', newline='\n') as f:
			f.write(text)
	return removed


def main():
	parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	parser.add_argument('--project', help='Earth Engine project (default: EE_PROJECT)')
	parser.add_argument('--app-only', action='store_true',
	                    help='only write monitoreo_app.js, from the catalog.js there is (without Earth Engine)')
	parser.add_argument('--indexes-only', action='store_true',
	                    help='write the indexes of catalog.js again (the GEE Community Catalog and the Earth Engine data '
	                         'catalog, with the dates of the collections of the variables) and monitoreo_app.js, without '
	                         'Earth Engine: after refreshing them')
	parser.add_argument('--about-only', action='store_true',
	                    help='write the about of catalog.js again (version, date of the release, links of suggestions; '
	                         'its logos as they were), its credits of the administrative units (catalog.json) and '
	                         'monitoreo_app.js, without Earth Engine: at each release')
	parser.add_argument('--modules', metavar='DIR',
	                    help='only write the files of the git repository of the app in Earth Engine (app, catalog_1, '
	                         'catalog_2...) into DIR, from the catalog.js, core.js and ui.js there are, without Earth '
	                         'Engine (gee/push_app.py publishes them)')
	parser.add_argument('--repo', default=REPO,
	                    help=f'with --modules, the repository of Earth Engine the app requires its modules from '
	                         f'(default: {REPO})')
	args = parser.parse_args()
	if args.modules:
		files = modules(args.repo)
		removed = write_modules(args.modules, files)
		for name, text in files.items():
			print(f'wrote {name} ({len(text)} bytes)')
		if removed:
			print(f"removed {', '.join(removed)}")
		print(f'the app is {args.repo}:app')
		return
	if args.app_only:
		app()
		print('wrote monitoreo_app.js (catalog.js as it was)')
		return
	if args.indexes_only:
		data = read_catalog()
		data['community'] = community_index()
		data['eecatalog'] = eecatalog_index()
		data['coverage'] = coverage.app_index()  # the dates of the images of each variable, from the index
		write_catalog(data)
		app()
		print(f"wrote the indexes of catalog.js ({len(data['eecatalog']['datasets'])} datasets of the Earth Engine data "
		      'catalog) and monitoreo_app.js')
		return
	if args.about_only:
		data = read_catalog()
		data['about'] = dict(about_texts(logos=False), logos=data['about'].get('logos', []))
		data['regions'] = region_credits()
		write_catalog(data)
		app()
		print(f'wrote the about of catalog.js (MonitorEO {__version__}, released {__released__}), its credits of the '
		      'administrative units and monitoreo_app.js')
		return
	services.init(args.project)
	data = {'variables': entries(), 'collections': catalog.load()['collections'], 'about': about_texts(),
	        'landcover': catalog.load()['landcover'],  # the land cover maps and their classes (monitoreo.landcover)
	        'classes': catalog.load()['classes'],  # the classes of the categorical layers (monitoreo.categorical)
	        'themes': catalog.THEMES, 'other_themes': catalog.OTHER_THEMES, 'community': community_index(),
	        'eecatalog': eecatalog_index(), 'coverage': coverage.app_index(), 'regions': region_credits()}
	write_catalog(data)
	app()
	print(f"{len(data['variables'])} variables and {len(data['community']['datasets'])} datasets of the GEE Community "
	      'Catalog; wrote catalog.js and monitoreo_app.js')


if __name__ == '__main__':
	main()
