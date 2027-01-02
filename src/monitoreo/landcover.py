"""Land cover masks: the pixels of a study area of some land covers (e.g. water bodies, built-up areas) left out of a
result, or the only ones kept (e.g. the forests), after a land cover map of a year.

Each land cover map has its own classes, so the masks take a few broad land covers common to all of them (CLASSES:
water, trees, grassland, wetland, cropland, shrubland, built, bare, snow), and the table of correspondences of
catalog.json (landcover) says which classes of each map are each of them. A mask is a condition of where (see
monitoreo.variable.where_specs):

    {"landcover": "CORINE", "year": 2018, "exclude": ["water", "built"]}
    {"landcover": "CORINE", "year": 2018, "classes": ["trees"]}
    {"landcover": "CORINE", "year": 2018, "classes": [312]}

landcover is one of the maps (MAPS: ESA WorldCover, Dynamic World, CORINE Land Cover, MODIS MCD12Q1), year one of its
years (by default its last one) and either exclude, the broad land covers to leave out, or classes, those to keep. Both
also take the codes of the classes of the map, alone or with broad land covers: 312, the coniferous forest of CORINE,
without the transitional woodland-shrub (324) that its trees include. A pixel of the result is left out when the land
covers excluded cover half of it or more, or kept when the land covers of
classes, together, cover half of it or more, as the conditions on a categorical layer (monitoreo.categorical). On pixels
more than twice as big as those of the map, that is the share of its pixels of the map; otherwise, the class of the map
at the pixel. It is also left out where the map has no data (e.g. CORINE outside Europe), as the other conditions of
where: on a pixel partly out of the map, the share is that of its part with data. The zones of region_stats by a land cover map (check_zones) are different: each pixel is of its most frequent
land cover, which may cover less than half of it.

The broad land covers are the classes of Dynamic World. The classes of ESA WorldCover go to them as Venter et al.
(2022) did; those of CORINE Land Cover, as the correspondence of the CORINE classes and the ecosystem types of MAES
(BISE, 2023); those of MODIS MCD12Q1 (IGBP), by the definitions of its classes (see 'crosswalk' of each map).

References:
    Brown, C. F., Brumby, S. P., Guzder-Williams, B., et al. (2022). Dynamic World, Near real-time global 10 m land use
    land cover mapping. Scientific Data, 9, 251. https://doi.org/10.1038/s41597-022-01307-4
    Venter, Z. S., Barton, D. N., Chakraborty, T., Simensen, T., & Singh, G. (2022). Global 10 m land use land cover
    datasets: A comparison of Dynamic World, World Cover and Esri Land Cover. Remote Sensing, 14(16), 4101.
    https://doi.org/10.3390/rs14164101
    Biodiversity Information System for Europe (2023). Correspondence between CORINE Land Cover classes and ecosystem
    types. https://biodiversity.europa.eu/maes/correspondence-between-corine-land-cover-classes-and-ecosystem-types
"""

import datetime as dt
import difflib
import re
import unicodedata

from . import catalog

KEYS = {'landcover', 'year', 'classes', 'exclude'}  # of a land cover condition of where
# the names in Spanish of the classes of CORINE Land Cover, those that the Spanish administration uses: Ministerio para la
# Transición Ecológica y el Reto Demográfico, «Ficha introductoria al proyecto cartográfico de LULUCF» (Sistema Español de
# Inventario de Emisiones), table of the correspondence between LULUCF and CLC, and, for 334, the table of land uses of
# «Conservación de los invertebrados amenazados» (Inventario Español del Patrimonio Natural y de la Biodiversidad), both in
# miteco.gob.es. The other maps have no names of their own in Spanish: theirs stay as in the map
NAMES_ES = {'CORINE': {
	'111': 'Tejido urbano continuo', '112': 'Tejido urbano discontinuo', '121': 'Zonas industriales y comerciales',
	'122': 'Redes viarias, ferroviarias y terrenos asociados', '123': 'Zonas portuarias', '124': 'Aeropuertos',
	'131': 'Zonas de extracción minera', '132': 'Escombreras y vertederos', '133': 'Zonas en construcción',
	'141': 'Zonas verdes urbanas', '142': 'Instalaciones deportivas y recreativas', '211': 'Tierras de labor en secano',
	'212': 'Terrenos regados permanentemente', '213': 'Arrozales', '221': 'Viñedos',
	'222': 'Frutales y plantaciones de bayas', '223': 'Olivares', '231': 'Prados y praderas',
	'241': 'Cultivos anuales asociados con cultivos permanentes', '242': 'Mosaico de cultivos',
	'243': 'Terrenos principalmente agrícolas con importantes espacios de vegetación natural',
	'244': 'Sistemas agro-forestales', '311': 'Bosques de frondosas', '312': 'Bosques de coníferas', '313': 'Bosque mixto',
	'321': 'Pastizales naturales', '322': 'Landas y matorrales mesófilos', '323': 'Vegetación esclerófila',
	'324': 'Matorral boscoso de transición', '331': 'Playas, dunas y arenales', '332': 'Roquedo',
	'333': 'Espacios con vegetación escasa', '334': 'Zonas quemadas', '335': 'Glaciares y nieves permanentes',
	'411': 'Humedales y zonas pantanosas', '412': 'Turberas y prados turbosos', '421': 'Marismas', '422': 'Salinas',
	'423': 'Zonas llanas intermareales', '511': 'Cursos de agua', '512': 'Láminas de agua', '521': 'Lagunas costeras',
	'522': 'Estuarios', '523': 'Mares y océanos'}}
# the maps whose difference between two years mixes changes on the ground with changes of method and corrections of the maps (see
# classes.method_warning): each map of CORINE is made by photointerpretation or from other national maps, which changed between
# editions, and its producer maps the changes apart (CLC-Change), not as the difference of two maps
METHOD_CHANGES = ('CORINE',)
SHARE = 0.5  # a pixel is left out when the land covers excluded cover this share of it or more, or kept when those of classes do


def table():
	"""The table of correspondences of catalog.json: {'classes': [{key, en, es, ...}], 'maps': [{key, name, ...}]}."""
	return catalog.load()['landcover']


def classes():
	"""The broad land covers of the masks: [{'key', 'en', 'es', 'help'}], in the order of the menus."""
	return table()['classes']


def maps():
	"""The land cover maps: [{'key', 'name', 'm' (pixel size, m), 'coverage', 'band', 'dataset', ..., 'classes' ({code:
	broad land cover}), 'names' ({code: name of the class in the map})}]."""
	return table()['maps']


def find(key):
	"""The map KEY (its key or its name, in any case, without spaces: 'dynamicworld' is Dynamic World)."""
	low = lambda s: str(s).lower().replace(' ', '').replace('_', '').replace('-', '')
	for m in maps():
		if low(key) in (low(m['key']), low(m['name'])):
			return m
	raise ValueError(f"unknown land cover map {key!r}: use one of {', '.join(m['key'] for m in maps())}")


def years(m, today=None):
	"""The years of the map M: those of its images, or from its first year to its last (to this year if it has none)."""
	if m.get('years'):
		return [int(y) for y in m['years']]
	last = m.get('last_year') or (today or dt.date.today()).year
	return list(range(int(m['first_year']), int(last) + 1))


def default_year(m, today=None):
	"""The year of the map M when a condition gives none: its last one; for a map made every year until now (Dynamic
	World), the last whole year."""
	if m.get('years') or m.get('last_year'):
		return years(m)[-1]
	return (today or dt.date.today()).year - 1


def is_landcover(condition):
	return isinstance(condition, dict) and 'landcover' in condition


def check(condition):
	"""(map, year, [broad land covers or codes of the map]) of the land cover CONDITION of where, or ValueError with what
	is wrong (without Earth Engine). The land covers are those excluded, or those kept (see keeps)."""
	unknown = set(condition) - KEYS
	if unknown:
		raise ValueError(f"a land cover condition of where has unknown keys {', '.join(sorted(unknown))}: use "
		                 f"{', '.join(sorted(KEYS))}, e.g. {{\"landcover\": \"CORINE\", \"year\": 2018, \"exclude\": "
		                 '["water", "built"]}')
	m, year = map_of(condition)
	given = [condition[k] for k in ('classes', 'exclude') if _given(condition.get(k))]
	keys = [c['key'] for c in classes()]
	if len(given) != 1:
		raise ValueError("a land cover condition of where needs classes (the land covers to keep) or exclude (those to leave "
		                 f"out){', not both' if given else ''}, of {', '.join(keys)}, or codes of the map")
	names = [given[0]] if isinstance(given[0], (str, int, float)) else given[0]  # a single one (R: classes = 312)
	names = _keys(names, m)
	if keeps(condition) and not codes(m, names):
		raise ValueError(f"{m['name']} has no class of {', '.join(names)}: no pixel would be kept")
	return m, year, names


def keeps(condition):
	"""Whether the land cover CONDITION of where keeps its land covers (classes) instead of leaving them out (exclude)."""
	return _given(condition.get('classes'))


def _given(value):
	"""Whether a condition gives this VALUE of classes or exclude: not None nor empty (0 is a class of Dynamic World)."""
	return bool(value) or value == 0 and not isinstance(value, bool)


def map_of(condition):
	"""(map, year) of the land cover map CONDITION['landcover'] of its year (by default default_year), or ValueError."""
	m = find(condition['landcover'])
	year = condition.get('year')
	if year in (None, ''):
		year = default_year(m)
	try:
		year = int(year)
	except (TypeError, ValueError):
		raise ValueError(f"the year of the land cover map {m['name']} is a number, not {year!r}") from None
	ys = years(m)
	if year not in ys:
		span = ', '.join(map(str, ys)) if m.get('years') else f'{ys[0]} to {ys[-1]}'
		raise ValueError(f"{m['name']} has no map of {year}: its years are {span}")
	return m, year


def _code(x):
	"""The code of a class that X is (312, 312.0 or '312'), or None if it is not a whole number."""
	if isinstance(x, bool):
		return None
	if isinstance(x, float) and x.is_integer():  # R and JSON write 312 as a decimal number
		return int(x)
	text = str(x).strip()
	return int(text) if text.isascii() and text.isdigit() else None


def _keys(names, m=None):
	"""The broad land covers NAMES (their keys, in any case), each once, or ValueError. With the map M, also the codes of
	its classes (numbers), but those of a broad land cover of NAMES, which has them already."""
	keys = [c['key'] for c in classes()]
	out = []
	for x in names:
		k = str(x).strip().lower()
		code = _code(x)
		if code is not None and m is not None:
			if str(code) not in m['classes']:
				raise ValueError(f"{m['name']} has no class {code}: its classes are {', '.join(map(str, codes(m, keys)))} "
				                 f"(landcover_maps gives their names; command line: monitoreo landcover --map {m['key']})")
			k = code
		elif k not in keys:
			near = closest(x)
			raise ValueError(f"unknown land cover {x!r}" + (f" (perhaps {' or '.join(near)}?)" if near else '')
			                 + f": use {', '.join(keys)}" + (
				f", or the codes of the classes of {m['name']}" if m is not None else
				'. The zones are these broad land covers: for one class of the map, a condition of where, e.g. '
				'{"landcover": "CORINE", "year": 2018, "classes": [312]}' if code is not None else ''))
		if k not in out:
			out.append(k)
	return [k for k in out if isinstance(k, str) or m['classes'][str(k)] not in out]


def closest(name):
	"""The broad land covers closest to NAME, which is not one of them, the closest first, at most 2: ['grassland'] of
	'grass', 'grasslands' or 'pastizal'. Those with a word that begins as NAME, or like it, in their key or their names in
	English and Spanish; else, in what they include ('forest': trees). [] if none is close."""
	text = _words(name)
	if len(text) != 1 or len(text[0]) < 4:
		return []

	def like(word):
		same = word.startswith(text[0]) or len(word) > 3 and text[0].startswith(word)
		return 1.0 if same else difflib.SequenceMatcher(None, text[0], word).ratio()
	for fields, least in ((('key', 'en', 'es'), 0.75), (('help', 'help_es'), 0.85)):
		found = [(-max((like(w) for f in fields for w in _words(c.get(f) or '')), default=0), c['key']) for c in classes()]
		found = [key for score, key in sorted(found, key=lambda x: x[0]) if -score >= least]
		if found:
			return found[:2]
	return []


def _words(text):
	"""The words of TEXT in lower case, without accents."""
	text = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode('ascii').lower()
	return re.findall('[a-z]+', text)


def codes(m, keys):
	"""The classes (codes) of the map M that are the broad land covers KEYS, or whose codes are in KEYS."""
	return sorted(int(code) for code, k in m['classes'].items() if k in keys or int(code) in keys)


def source(m, year, region=None):
	"""The image of the classes of the map M of YEAR (band of the map, with its own projection)."""
	import ee
	band = m['band']
	if m.get('images'):  # an image per year (CORINE)
		return ee.Image(m['images'][str(year)]).select(band)
	if m.get('collections'):  # a collection with a single image per year (ESA WorldCover v100, v200)
		return ee.ImageCollection(m['collections'][str(year)]).first().select(band)
	col = ee.ImageCollection(m['collection']).filterDate(f'{year}-01-01', f'{year + 1}-01-01').select(band)
	if m.get('composite') == 'mode':  # the most frequent class of the images of the year (Dynamic World)
		if region is not None:
			col = col.filterBounds(region)
		return col.mode().setDefaultProjection(col.first().projection())
	return col.first()  # the image of the year (MODIS MCD12Q1)


def keep(condition, region, res):
	"""The image (1) of the pixels of RES metres kept by the land cover CONDITION: with exclude, 0 where those land
	covers cover SHARE of the pixel or more; with classes, 0 where they cover less; masked where the map has no data."""
	import ee
	m, year, keys = check(condition)
	cs = codes(m, keys)
	inside = source(m, year, region).remap(cs, [1] * len(cs), 0)  # 1: a land cover of the condition; masked: no data
	if res and res > 2 * float(m['m']):
		inside = inside.reduceResolution(ee.Reducer.mean(), True, 65535)  # the share of the pixel they cover
	return ee.Image(1).updateMask(inside.mask()).And(inside.gte(SHARE) if keeps(condition) else inside.lt(SHARE))


def check_zones(zones):
	"""(map, year, [broad land covers kept]) of the ZONES of region_stats by a land cover map, {'landcover': map, 'year':
	its year (default: its last one), 'classes': the broad land covers to keep (default: all those of the map)}, or
	ValueError (without Earth Engine)."""
	unknown = {k for k, v in zones.items() if v not in (None, '', [])} - {'landcover', 'year', 'classes', 'all_pairs'}
	if unknown:
		raise ValueError(f"the zones of a land cover map have unknown keys {', '.join(sorted(unknown))}: give landcover "
		                 'and year (and classes, the broad land covers to keep), e.g. {"landcover": "CORINE", "year": 2018}')
	m, year = map_of(zones)
	kept = zones.get('classes')
	if kept and not isinstance(kept, (str, list, tuple)):
		raise ValueError(f"the classes of the zones are the broad land covers to keep, e.g. ['trees', 'built'], not {kept!r}")
	kept = _keys([k.strip() for k in kept.split(',')] if isinstance(kept, str) else kept) if kept else None
	return m, year, [c['key'] for c in classes() if codes(m, [c['key']]) and (kept is None or c['key'] in kept)]


def zone_codes(keys):
	"""{number of the zone: broad land cover} of the broad land covers KEYS: their place, from 1, in classes()."""
	return {i: c['key'] for i, c in enumerate(classes(), 1) if c['key'] in keys}


def zone(m, year, keys, region, res):
	"""The image (band 'zone': the number of zone_codes) of the broad land covers KEYS of the map M of YEAR; on pixels
	of RES metres more than twice as big as those of the map, the most frequent of its broad land covers."""
	import ee
	every = zone_codes([c['key'] for c in classes()])
	numbers = {k: i for i, k in every.items()}
	cs = codes(m, list(numbers))
	img = source(m, year, region).remap(cs, [numbers[m['classes'][str(c)]] for c in cs])
	if res and res > 2 * float(m['m']):  # before leaving out classes: a pixel mostly of another one is not of KEYS
		img = img.reduceResolution(ee.Reducer.mode(), False, 65535)
	img = img.toInt()
	if any(codes(m, [k]) and k not in keys for k in numbers):  # only some land covers of the map
		kept = list(zone_codes(keys))
		img = img.remap(kept, kept)
	return img.rename('zone')


def zone_tiles(m, res):
	"""The tileScale of the statistics in the zones of the map M on pixels of RES metres: 16 when they are aggregated
	(see zone), as Earth Engine reads the pixels of a 10 m map in big tiles, too large from about 0.8° of region with 4."""
	return 16 if res and res > 2 * float(m['m']) else 4


def zone_error(error, m, res):
	"""The text of the ERROR of Earth Engine when the pixels of the map M are too small for the zones of pixels of RES
	metres over the region, with what to do; None for another error."""
	if not re.search(r'Reprojection output too large|Too many input pixels|memory limit', str(error)):
		return None
	return (f"Earth Engine cannot aggregate the {float(m['m']):g} m pixels of {m['name']} to {float(res):g} m over this region: "
	        f'use a land cover map with bigger pixels (CORINE, 100 m; MODIS, 500 m) or a smaller region ({error})')


def zones_name(zones, lang='en'):
	"""The ZONES by a land cover map in words: «land covers of CORINE Land Cover 2018»."""
	m, year = map_of(zones)
	return f"{'usos del suelo de' if lang == 'es' else 'land covers of'} {m['name']} {year}"


def label(key, lang='en'):
	c = next((c for c in classes() if c['key'] == key), None)
	return (c.get(lang) or c['en']) if c else key


def class_name(m, code, lang='en'):
	"""The name of the class CODE of the map M: that of the map or, with LANG 'es', that in Spanish if it has one
	(NAMES_ES)."""
	return (NAMES_ES.get(m['key'], {}).get(str(code)) if lang == 'es' else None) or m['names'][str(code)]


def classes_es():
	"""{'212 Permanently irrigated land': '212 Terrenos regados permanentemente'}: the classes with a name in Spanish, by
	their code and name as the results give them."""
	return {f"{code} {m['names'][code]}": f'{code} {name}' for m in maps() for code, name in NAMES_ES.get(m['key'], {}).items()}


def in_spanish(text):
	"""TEXT with the classes that it names by their code and name (212 Permanently irrigated land) by their name in Spanish, those
	that have one (classes_es)."""
	found = classes_es()
	return re.sub('|'.join(rf'(?<![\w.]){re.escape(n)}(?!\w)' for n in sorted(found, key=len, reverse=True)), lambda m: found[m[0]], text)


def _item(m, k, lang='en'):
	"""The land cover K of a condition on the map M in words: a broad land cover (trees), or a class of the map with its
	code and its name in the map (312 Coniferous forest), as the Earth Engine app (in Spanish, see in_spanish)."""
	return label(k, lang).lower() if isinstance(k, str) else f"{k} {m['names'][str(k)]}"


def classes_text(condition):
	"""The classes of the map that the land cover CONDITION keeps or leaves out, with their codes and names, for the
	READMEs: «kept, of CORINE Land Cover 2018: 311 Broad-leaved forest; 312 Coniferous forest; ...»; None if it is wrong."""
	try:
		m, year, keys = check(condition)
	except (ValueError, KeyError, TypeError):
		return None
	names = '; '.join(f"{c} {m['names'][str(c)]}" for c in codes(m, keys))
	return f"{'kept' if keeps(condition) else 'left out'}, of {m['name']} {year}: {names}"


def text(condition, lang='en'):
	"""The land cover CONDITION in words, e.g. «the land cover is not water or built-up (CORINE Land Cover 2018)»,
	or «the land cover is trees (CORINE Land Cover 2018)»; a class of the map, with its code and its name."""
	try:
		m, year, keys = check(condition)
	except ValueError:
		return str(condition)
	names, kept = [_item(m, k, lang) for k in keys], keeps(condition)
	which = f" {('o' if kept else 'ni') if lang == 'es' else 'or'} ".join([', '.join(names[:-1]), names[-1]] if len(names) > 1 else names)
	if lang == 'es':
		return f"el uso del suelo {'' if kept else 'no '}es {which} ({m['name']} {year})"
	return f"the land cover is {'' if kept else 'not '}{which} ({m['name']} {year})"


def short(condition, lang='en'):
	"""The land cover CONDITION in a few words, for the titles: «without water or built-up, CORINE 2018»; with
	classes, or when it leaves out more land covers of the map than it keeps, those kept: «only built-up, CORINE 2018»;
	with a class of the map, its code and name: «only 312 Coniferous forest, CORINE 2018»."""
	try:
		m, year, keys = check(condition)
	except ValueError:
		return str(condition)
	es = lang == 'es'
	kept = keys if keeps(condition) else [c['key'] for c in classes() if c['key'] not in keys and codes(m, [c['key']])]
	broad = all(isinstance(k, str) for k in keys)  # with a class of the map left out, the others of its land cover are kept
	only = keeps(condition) or broad and bool(kept) and len(kept) < len(keys)
	names = [_item(m, k, lang) for k in (kept if only else keys)]
	join = (' o ' if only else ' ni ') if es else ' or '
	which = join.join([', '.join(names[:-1]), names[-1]] if len(names) > 1 else names)
	head = ('solo' if only else 'sin') if es else ('only' if only else 'without')
	return f"{head} {which}, {m['name'].replace(' Land Cover', '')} {year}"


def dataset(m, year):
	"""The dataset of catalog.json (its citation and credit line) of the map M of YEAR: the image of the year of CORINE
	(each year has its own DOI), the collection of the year of ESA WorldCover, or the collection of the map."""
	if m.get('images'):
		return m['images'][str(year)]
	if m.get('collections'):
		return m['collections'][str(year)]
	return m['dataset']


def all_datasets(m):
	"""The datasets of catalog.json of every year of the map M."""
	if m.get('images') or m.get('collections'):
		return list(dict.fromkeys(dataset(m, y) for y in years(m)))
	return [m['dataset']]


def citations(condition):
	"""([dataset of the map of the year], [references of its table of correspondences]) of the land cover CONDITION (or
	zones),
	for its citations (see monitoreo.references); nothing if it is wrong."""
	try:
		m, year = map_of(condition)
	except (ValueError, KeyError, TypeError):
		return [], []
	return [dataset(m, year)], list(m.get('crosswalk_references') or [])


# bare dark surfaces in the land cover maps: Dynamic World over the lava of 2021 of La Palma (services.landcover_maps, wiki)
CAUTION = {
	'en': 'The land cover maps can take bare dark surfaces (e.g. recent lava) for water, trees or built-up areas: '
	      'check the changes of land cover with the NDVI or the true colour of the same dates.',
	'es': 'Los mapas de usos del suelo pueden tomar las superficies oscuras sin vegetación (p. ej. lava reciente) '
	      'por agua, árboles o zonas construidas: comprueba los cambios de uso con el NDVI o el color verdadero '
	      'de las mismas fechas.'}


def describe(lang='en'):
	"""The land cover maps and the broad land covers of the masks, for the tools that list them: {'classes': [{key,
	name, help}], 'maps': [{key, name, resolution_m, coverage, years, default_year, dataset, how, crosswalk (how its
	classes go to the broad land covers), classes: {broad land cover: ['code name', ...]}}], 'rule', 'caution' (the bare dark
	surfaces that they take for water or trees, in LANG)}."""
	out = {'classes': [{'key': c['key'], 'name': c.get(lang) or c['en'], 'help': c.get('help_' + lang) or c['help']}
	                   for c in classes()], 'maps': []}
	for m in maps():
		ys = years(m)
		by = {}
		for code, k in sorted(m['classes'].items(), key=lambda x: int(x[0])):
			by.setdefault(k, []).append(f'{code} {class_name(m, code, lang)}')
		out['maps'].append({'key': m['key'], 'name': m['name'], 'resolution_m': m['m'], 'coverage': m['coverage'],
		                    'years': ys if m.get('years') else f'{ys[0]}-{ys[-1]}', 'default_year': default_year(m),
		                    'dataset': m.get('dataset'), 'how': m.get('how', ''), 'crosswalk': m.get('crosswalk', ''),
		                    'classes': {c['key']: by.get(c['key'], []) for c in classes()}})
	out['rule'] = ('A pixel of the result is left out when the land covers of exclude cover half of it or more, or kept '
	               'when those of classes cover half of it or more; it is left out where the map has no data. The zones of region_stats '
	               'are different: each pixel is of its most frequent land cover.')
	out['caution'] = CAUTION.get(lang) or CAUTION['en']
	return out
