"""What the assistant checks in code of each call of the model, whatever its instructions say: the costly options that the
user did not ask for (the topographic correction), the same call again after one that was too large for Earth Engine, the
options that changed between that one and its result, and the limits of elevation that only the model chose.

The functions get the messages of the user (SAID, all of them, the last one at the end) and the arguments of the call, and
compute nothing. The texts that the user reads are in English and Spanish."""
import json
import re

from . import sensors

CHOICE = re.compile(r'^(?:Calcula lo que he pedido|Compute what I asked for)\b')  # the message of a click on an area of a search
FOLLOW_UP = 6  # words: a shorter message answers the model («the one of Somiedo», «yes»), it is not another question

_AND = re.compile(r'^\W*(?:y|e|and|ahora|now|what about|lo mismo|the same|también|also)\b', re.I)
_AGAIN = re.compile(r'\b(?:repit\w+|repet\w+|repeat\w*|mism[oa]s?|same|again|otra vez|de nuevo)\b', re.I)
_AGREES = re.compile(r'^\W*(?:sí|si|yes|ok|okay|vale|claro|adelante|hazlo|de acuerdo|perfecto|bien|sure|please|go ahead|do it|great)\b', re.I)
_NO = re.compile(r"\b(?:sin(?! (?:problemas?|dudas?)\b)|no|not|without|quit\w+|remove\w*|drop|don't|dont|desactiv\w+|turn off|nor|ni)\b", re.I)
# a «no» that does not refuse it: «no olvides la corrección», «you did not apply it», «no problem», and the «sin nubes» of something else
_NOT_A_NO = re.compile(
	r"\bno (?:te )?olvid\w+|\b(?:don't|do not) forget\b|\bpor qué no\b|\bwhy (?:not|don't|didn't)\b|\b(?:no|sin|without) (?:hay )?(?:ningún )?(?:problem\w*|dudas?)\b|"
	r"\bno (?:me |lo |la |se )?(?:has?|han?|puedes?|podrías?)\b|\b(?:did not|didn't|can't you|cannot you|couldn't you)\b|"
	r'\b(?:sin|without|no|ni|nor) (?:(?:las?|los|el|the|any) )?(?:nubes?|nieve|agua|sombras?|clouds?|snow|water|shadows?)\b', re.I)
_WITHOUT_IT = re.compile(r"\b(?:sin|without)\s+(?:ell[ao]s?|él|eso|esa|it|that|(?:la |the |any )?(?:topogr\w+\s+)?corre\w+)|\b(?:pero|but)\s+no\b", re.I)
_RELIEF = r'(?:topogr[aá]\w*|relie(?:ve|f)|terrain|terreno|ilumina\w*|illumina\w*)'
_CORRECT = r'(?:corre[cgj]\w*|corrig\w*|normali[sz]\w*)'
CORRECTION = re.compile(rf'\b{_CORRECT}\b[^.?!;]{{0,40}}\b{_RELIEF}|\b{_RELIEF}\b[^.?!;]{{0,40}}\b{_CORRECT}\b|\bSCS\b', re.I)
_SIDE = r'(?:nor(?:te|th)|su[rd]|south|este|east|oeste|west)'
# slopes of different aspect, or the low sun of winter (of its words or of a date, not the 1 January nor 31 December of a period)
ASPECTS = re.compile(
	rf'\borientaci|\bumbr[ií]as?\b|\bsolanas?\b|\bexposici[oó]n(?:es)?\b|\b(?:slope|terrain|by|different)\s+aspects?\b|\baspects? of the (?:slopes?|terrain)\b|'
	rf'\b(?:{_SIDE}|sun)[- ]facing\b|\b(?:sunny|shady|shaded)\b|'
	rf'\b(?:laderas?|vertientes?|caras?|pendientes?)\s+(?:\w+\s+){{0,2}}{_SIDE}\b|\b{_SIDE}(?:ern)?\s+(?:and\s+\w+\s+)?(?:slopes?|faces?|sides?)\b', re.I)
_COLD = r'(?:noviembre|diciembre|enero|febrero|november|december|january|february)'
WINTER = re.compile(
	rf'\binviern\w*|\binvernal\w*|\bwinters?\b|\b{_COLD}\b|'
	r'\b\d{4}-(?!01-01|12-31)(?:1[12]|0[12])\b|\b(?!0?1/0?1/|31/12/)\d{1,2}/(?:1[12]|0?[12])/\d{2,4}\b', re.I)
# «de enero de 1985 a diciembre de 2024»: the months of a period of years are not winter dates
_PERIOD = re.compile(r'\b\w+\s+(?:del?\s+|of\s+)?((?:19|20)\d{2})\s*(?:-|–|al?|hasta|to|until)\s*\w+\s+(?:del?\s+|of\s+)?(?!\1)(?:19|20)\d{2}\b', re.I)


def accepts(text):
	"""Whether the message TEXT of the user says yes to what the model has just offered («yes», «the second one»)."""
	text = _NOT_A_NO.sub(' ', text)
	if _AGREES.search(text):
		return not _WITHOUT_IT.search(text)
	return not _NO.search(text) and '?' not in text and len(text.split()) <= FOLLOW_UP


def question_of(said):
	"""The messages of the question being answered (SAID, all those of the user): the last one and, if it only answers the
	model or goes on with the same («and in Ordesa?», «repeat it with the EVI»; up to FOLLOW_UP words, or the click on an area of a search), those
	before it up to the question."""
	out = []
	for text in reversed(said):
		out.insert(0, text)
		short = _AGAIN.search(text) or len(re.findall(r'\w+', text)) <= FOLLOW_UP and ('?' not in text or _AND.match(text))
		if not short and not CHOICE.match(text):
			break
	return out


def _wanted(text):
	"""Whether the message TEXT asks for the topographic correction (True), or asks to leave it out (False); None if it does not
	name it. A «no» counts if it governs the correction: not that of «sin nubes y con corrección topográfica»."""
	out = None
	for clause in re.split(r'[.?!;,]|\b(?:pero|but)\b', _NOT_A_NO.sub(' ', text)):
		for found in CORRECTION.finditer(clause):
			before, after = clause[:found.start()], clause[found.end():]
			words = before + found[0]  # «corrige, sin …»: the «no» may be inside the match too
			governed = any(not re.search(r'\b(?:con|with|y|and|e)\b', words[m.end():len(before)]) for m in _NO.finditer(words))
			out = not (governed or re.match(r"\s*(?:no|not|isn't)\b", after, re.I))
	return out


def topographic_asked(said, accepted=None, args=None):
	"""Whether the user asks for the topographic correction of a call with ARGS: in the last of their messages that names it,
	or that says yes to the model, which had offered it (ACCEPTED, {number of the message: text of the model}), or because they
	compare slopes of different aspect or winter dates, where the light of the relief changes the values most."""
	for i in reversed(range(len(said))):
		named = _wanted(said[i])
		if named is not None:
			return named
		if CORRECTION.search((accepted or {}).get(i, '')):
			return True
	if any(ASPECTS.search(t) or WINTER.search(_PERIOD.sub(' ', t)) for t in question_of(said)):
		return True
	return '"ASPECT"' in json.dumps([(args or {}).get(k) for k in ('where', 'zones', 'variable', 'other_variable')], default=str)


def without_topographic(args, said, accepted=None):
	"""ARGS of a call without the topographic correction, if they have it and the user did not ask for it (topographic_asked):
	it multiplies the computation (a trend of 41 years of Landsat went from 56 s to more than Earth Engine allows)."""
	quality = args.get('quality')
	if not isinstance(quality, dict) or not sensors.topographic(quality) or topographic_asked(said, accepted, args):
		return args
	quality = {k: v for k, v in quality.items() if k != 'topographic'}
	return {**{k: v for k, v in args.items() if k != 'quality'}, **({'quality': quality} if quality else {})}


TOPOGRAPHIC_LEFT_OUT = (' It was computed WITHOUT the topographic correction that you gave: the user did not ask for it, nor compares '
                        'slopes of different aspect or winter dates, and it costs much more. Do not say that it is corrected, and '
                        'do not send it again with the correction; offer it only if the question depends on the aspect.')

# the errors of Earth Engine of a computation that is too large, which fails again if it is sent again as it is
TOO_LARGE = re.compile(r'capacity exceeded|memory limit|computation timed out', re.I)
NOT_COMPUTED = ('lang', 'limit', 'quick', 'preview', 'vmin', 'vmax', 'percentiles', 'ylim', 'other_ylim', 'title')  # how it is shown


def same_call(tool, args):
	"""What tells a computation of TOOL with ARGS from another one, as text: without what only changes how it is shown, nor
	the options that are off."""
	kept = {k: v for k, v in args.items() if k not in NOT_COMPUTED and v not in (None, '', [], {})}
	if isinstance(kept.get('quality'), dict) and not sensors.topographic(kept['quality']):
		kept['quality'] = {k: v for k, v in kept['quality'].items() if k != 'topographic'}
		kept = {k: v for k, v in kept.items() if v != {}}
	if tool in ('trend_table', 'trend_map'):
		kept.setdefault('step', 'annual')
	return json.dumps([tool, kept], sort_keys=True, default=str)


def lighter(args):
	"""The ways of making the computation of ARGS lighter, the one that changes its meaning least first: [(English, Spanish)]."""
	quality, out = args.get('quality'), []
	if isinstance(quality, dict) and sensors.topographic(quality):
		out.append(('without the topographic correction', 'sin la corrección topográfica'))
	if args.get('step') in ('daily', '16-day', 'monthly'):
		out.append(('by years instead of shorter steps', 'por años en lugar de pasos más cortos'))
	if args.get('start') and args.get('end'):
		out.append(('over a shorter period', 'en un periodo más corto'))
	return out + [('over a smaller area', 'en una zona más pequeña')]


def too_large_texts(title, title_es, args, error):
	"""The error of the page (English, Spanish) of a computation that is too large for Earth Engine (ERROR): what happened
	and what comes next."""
	ways = lighter(args)[:2]
	return (f'The computation «{title}» is too large for Earth Engine, even in parts ({error.rstrip(". ")}). The assistant does not send it '
	        f"again as it is: it tries a lighter one, or proposes it to you ({' or '.join(w[0] for w in ways)}).",
	        f'El cálculo «{title_es or title}» es demasiado grande para Earth Engine, incluso por partes ({error.rstrip(". ")}). El asistente no '
	        f"lo repite tal cual: prueba uno más ligero, o te lo propone ({' o '.join(w[1] for w in ways)}).")


def lighter_text(args):
	"""What the model gets after a computation that was too large, or when it sends the same one again."""
	return ('It is too large for Earth Engine, and the same call would fail again: it is not accepted a second time in this answer. Send a '
	        f"lighter one: {'; or '.join(w[0] for w in lighter(args))}. Take the first of these that the user did not ask for, and change only "
	        'that; if the user asked for all of them, compute nothing: say what happened and propose the change. Say in your answer '
	        'what you changed.')


def _days(season):
	return ' to '.join(map(str, season)) if isinstance(season, (list, tuple)) else str(season)


def _apart(a, b):
	"""Whether the periods or the seasons A and B, (first, last) as text, have nothing in common."""
	try:
		return a[0] <= a[1] and b[0] <= b[1] and (a[1] < b[0] or b[1] < a[0])
	except (TypeError, IndexError):  # without one
		return False


def _classes(where):
	"""The land covers that the conditions WHERE keep, as text; None without them."""
	return next((json.dumps([c.get('classes'), c.get('exclude')]) for c in (where if isinstance(where, list) else [where])
	             if isinstance(c, dict) and c.get('landcover')), None)


_STEP_WORDS = {'annual': r'\banual|\bannual|\byearly|\baños?\b', 'monthly': r'\bmensual|\bmonth|\bmes(?:es)?\b', 'daily': r'\bdiari|\bdaily', '16-day': r'\b16[- ]d'}


def changed(failed, args, said=()):
	"""What the call ARGS, computed, has different from the one that FAILED (its arguments): [texts]. None if they are two
	computations and not one in place of the other: of other data, metric, period or season, or with what the user named in both (SAID)."""
	def of(call, key):
		return call.get(key) if call.get(key) not in ('', [], {}) else None
	text = ' '.join(said)
	named = [k for k in ('start', 'end') if of(failed, k) != of(args, k)]
	covers, steps = ([_classes(of(c, 'where')) for c in (failed, args)], [of(c, 'step') for c in (failed, args)])
	sensors_ = [of(c, 'sensor') for c in (failed, args)]
	if any(of(failed, k) != of(args, k) for k in ('variable', 'image', 'other_variable', 'metric')) or \
			_apart((of(failed, 'start'), of(failed, 'end')), (of(args, 'start'), of(args, 'end'))) or _apart(of(failed, 'season'), of(args, 'season')) or \
			(named and all(str(c.get(k))[:4] in text for c in (failed, args) for k in named)) or \
			(all(covers) and covers[0] != covers[1]) or \
			(steps[0] != steps[1] and all(re.search(_STEP_WORDS.get(s, '(?!)'), text, re.I) for s in steps)) or \
			(sensors_[0] != sensors_[1] and all(n and n.lower() in text.lower() for n in sensors_)):
		return []
	out, (a, b) = [], [c.get('quality') if isinstance(c.get('quality'), dict) else {} for c in (failed, args)]
	if of(failed, 'region') != of(args, 'region'):
		if not isinstance(args.get('region'), dict) or not {'bbox', 'boxes', 'point'} & set(args['region']):
			return []  # another place with a name, which its title says: the user may have asked for both
		out.append('over another area')
	if sensors.topographic(a) != sensors.topographic(b):
		out.append(f"{'without' if sensors.topographic(a) else 'with'} the topographic correction")
	if {k: v for k, v in a.items() if k != 'topographic'} != {k: v for k, v in b.items() if k != 'topographic'}:
		out.append('with other pixel filters')
	if named:
		out.append(f"from {args.get('start')} to {args.get('end')} instead of from {failed.get('start')} to {failed.get('end')}")
	if of(failed, 'season') != of(args, 'season'):
		out.append(f"in the season {_days(args['season'])}" if of(args, 'season') else 'in the whole year, without a season')
	for key in ('step', 'sensor'):
		if of(args, key) and of(failed, key) and failed[key] != args[key]:
			out.append(f'with the {key} {args[key]} instead of {failed[key]}')
	if of(failed, 'where') != of(args, 'where'):
		out.append('with other conditions on the pixels')
	if any(of(failed, k) != of(args, k) for k in ('zones', 'breaks', 'classes')):
		out.append('with other zones or classes')
	if of(failed, 'scale') != of(args, 'scale'):
		out.append('with pixels of another size')
	return out


def changed_text(failed, args, said=()):
	"""The warning of a result computed with ARGS after the call FAILED, too large for Earth Engine; None if nothing changed, or if
	it is another computation (changed)."""
	what = changed(failed, args, said)
	return ('the first attempt at this computation was too large for Earth Engine, so this result is computed differently: '
	        + '; '.join(what)) if what else None


_METRES = r'(?:m|mts?|msnm|metros|met(?:er|re)s)\b'
_HEIGHT = re.compile(r'\b(?:encima|debajo|sobre|above|below|over|under|higher|lower|cotas?|altitud|altura|elevation|altitude|a más de|a menos de)\b[^.,;?]{0,15}$', re.I)
# a number with its metres, or of two («entre 2000 y 2400 m»), or before its «de altitud»
_AS_METRES = re.compile(rf'\s*(?:(?:y|a|and|to|-|–)\s*[\d.,]+\s*)?(?:{_METRES}|(?:de\s+|of\s+)?(?:altitud|altura|cota|elevation|altitude)\b)', re.I)
_BANDS = re.compile(r'\bfranjas?\b|\bbands? of (?:elevation|altitude)|\b(?:elevation|altitud\w*) (?:bands?|belts?|zones?)|\b(?:pisos?|rangos?|gradientes?) (?:de )?altitud|'
                    r'\baltitudinal', re.I)
HIGHEST = 8849  # m


def without_heights(text, years=False):
	"""TEXT without its numbers of four digits that are elevations («above 2000 m») or, with YEARS, without those that are years."""
	def one(m):
		height = _HEIGHT.search(text[:m.start()]) or _AS_METRES.match(text[m.end():])
		return m[0] if bool(height) == years else ' '
	return re.sub(r'\b(?:19|20)\d{2}\b', one, text)


def _numbers(text):
	"""The numbers of TEXT that are not years, also those with a separator of thousands (1,400, 1.400, 1 400) or in km."""
	text = without_heights(text, years=True)
	plain = re.sub(r'(?<=\d)[.,\s\u202f](?=\d{3}(?!\d))', '', text)
	return {float(n) for n in re.findall(r'\d+', f'{text} {plain}')} | {
		round(float(n.replace(',', '.')) * 1000) for n in re.findall(r'(\d+(?:[.,]\d+)?)\s*km\b', text)}


def own_elevation(args, said, accepted=None):
	"""The limits of elevation (min, max; None without one, or if it leaves nothing out) of the where of ARGS that the user gave
	in no message (SAID) nor accepted from the model (ACCEPTED, as in topographic_asked); None if there are none, if they are in words or in feet,
	or if the user asks for the elevation bands."""
	text = '\n'.join([*said, *(accepted or {}).values()])
	if re.search(r'\bmil\b|\bthousand\b|\bfeet\b|\bft\b|\bpies\b', text, re.I) or _BANDS.search(' '.join(said)):
		return None
	where, given = args.get('where'), _numbers(text)
	for c in where if isinstance(where, list) else [where]:
		if isinstance(c, dict) and c.get('variable') == 'ELEVATION':
			try:
				low, high = (None if c.get(k) is None else float(c[k]) for k in ('min', 'max'))
			except (TypeError, ValueError):  # the tool will refuse it
				return None
			limits = low if low and 0 < low < HIGHEST else None, high if high and 0 < high < HIGHEST else None
			if any(v is not None and v not in given for v in limits):
				return limits
	return None


def elevation_text(limits):
	"""The warning of a result with the LIMITS of elevation that only the model chose (own_elevation)."""
	low, high = (None if v is None else f'{float(v):g}' for v in limits)
	which = f'between {low} and {high} m' if low and high else f'above {low} m' if low else f'below {high} m'
	return (f'this result has only the land {which}, a limit that the assistant chose, not you: ask for the whole area, or for its elevation '
	        'bands, to see what happens in the rest')
