"""The search of the names of the protected areas (WDPA) and of the administrative units (FAO GAUL 2025) in the tables
of Earth Engine, whatever their accents and case (areas.find_protected_areas, areas.find_admin_units).

Earth Engine only filters a table by an exact piece of text (ee.Filter.stringContains), and reading the 300,000 names
of WDPA to compare them takes over a minute. So the table is first filtered by the longest word of the text, written
in every case and with every accent (spellings: as it was typed, without accents or with one, as nearly all words
have, and the two of the Portuguese -ção), and then the whole text is compared with the few names left (pattern). When
no name has the text, closest_names gives those with a typo: a word with one wrong letter has its first or its second
half right. The Earth Engine app does the same (gee/core.js: spellings, namePattern and searchNames), without the
closest names."""

import difflib
import re

import ee

# the letters whose accents do not matter, with those accents: the vowels, the n and the c
ACCENTS = {'a': 'áàâãäå', 'c': 'ç', 'e': 'éèêë', 'i': 'íìîï', 'n': 'ñ', 'o': 'óòôõöø', 'u': 'úùûü'}
TWO = {'ca': 'çã', 'co': 'çõ'}  # the accents that go together
PLAIN = {x: letter for letter, marked in ACCENTS.items() for x in marked}
APOSTROPHES = "'\u2019\u2018\u02bc\u00b4"  # typed in one way or another (municipalities.APOSTROPHES)
# what separates two words: the ASCII signs and spaces, those of Latin-1 and the apostrophes
SEPARATORS = re.compile('[\\x00-\\x2f\\x3a-\\x40\\x5b-\\x60\\x7b-\\xbf\u2019\u2018\u02bc]+')
CLOSE = 0.75  # the least likeness (difflib) of a closest name, as that of the municipalities of Spain
BEST = 0.04  # and at most this much less than that of the closest one
CLOSE_LETTERS = 4  # of the longest word of a text, to look for its closest names: with fewer, too many are
CLOSE_LIMIT = 5  # closest names


def fold(text):
	"""TEXT in lower case and without the accents of ACCENTS."""
	return ''.join(PLAIN.get(c, c) for c in str(text).strip().lower())


def words(text, plain=True):
	"""The words of TEXT, folded, or (PLAIN False) in lower case with their accents."""
	return [w for w in SEPARATORS.split(fold(text) if plain else str(text).lower()) if w]


def spellings(word, start=True):
	"""The ways a name may write WORD (in lower case), sorted: as it is, without accents, with one or with those of the
	Portuguese -ção and -ções, in lower case, in capitals and, if it is the START of a word, with its first letter in
	capitals."""
	plain = fold(word)
	marked = [word, plain] + [plain[:i] + x + plain[i + 1:] for i, c in enumerate(plain) for x in ACCENTS.get(c, '')]
	marked += [plain[:i] + TWO[plain[i:i + 2]] + plain[i + 2:] for i in range(len(plain)) if plain[i:i + 2] in TWO]
	return sorted({v for w in marked for v in [w, w.upper()] + ([w[0].upper() + w[1:]] if start else [])})


def pattern(text):
	"""The regular expression (of ee.String.match, with the flag i) of the names that contain TEXT, with any accents."""
	out = []
	for c in fold(re.sub(r'\s+', ' ', str(text).strip())):
		if c in ACCENTS:
			out.append(f'[{c}{ACCENTS[c]}{ACCENTS[c].upper()}]')
		elif c in APOSTROPHES:
			out.append(f'[{APOSTROPHES}]')
		elif c == ' ':
			out.append('\\s+')
		elif c.isascii():
			out.append(c if c.isalnum() else '\\' + c)
		else:  # the flag i only knows the letters of ASCII
			out.append(f'[{c}{c.upper()}]')
	return ''.join(out)


def _contains(field, texts):
	return ee.Filter.Or(*[ee.Filter.stringContains(field, t) for t in texts])


def search(fc, fields, text):
	"""The features of FC (ee.FeatureCollection) with TEXT in one of their FIELDS, in any case and with or without
	accents."""
	found = words(text, plain=False)
	if found:
		longest = spellings(max(found, key=len))
		fc = fc.filter(ee.Filter.Or(*[_contains(f, longest) for f in fields]))

	def matches(x):
		names = ee.List([ee.Algorithms.If(x.get(f), x.get(f), '') for f in fields]).join(' | ')
		return x.set('MATCHES', ee.String(names).match(pattern(text), 'i').size())
	return fc.map(matches).filter(ee.Filter.gt('MATCHES', 0))


def closest(text, names, limit=CLOSE_LIMIT):
	"""Those of NAMES closest to TEXT, which none contains (a typo), the closest first and at most LIMIT: TEXT is
	compared with as many words of each name, so that «Teyde» finds «Parque Nacional del Teide»."""
	given = words(text)
	n, wanted = len(given), ' '.join(given)
	compare, scored = difflib.SequenceMatcher(None, '', wanted), []
	for name in names:
		its, score = words(name), 0
		for i in range(max(1, len(its) - n + 1)):
			compare.set_seq1(' '.join(its[i:i + n]))
			if compare.real_quick_ratio() >= CLOSE and compare.quick_ratio() >= CLOSE:
				score = max(score, compare.ratio())
		if score >= CLOSE:
			scored.append((-score, len(name), name))
	scored.sort()
	return [name for score, _, name in scored if -score >= -scored[0][0] - BEST][:min(int(limit), CLOSE_LIMIT)]


def closest_names(fc, field, text, limit=CLOSE_LIMIT):
	"""The names (FIELD) of FC closest to TEXT (see closest), read from Earth Engine: among those with the first or the
	second half of its longest word. [] when that word is too short."""
	word = max(words(text), key=len, default='')
	if len(word) < CLOSE_LETTERS:
		return []
	half = len(word) // 2
	near = ee.Filter.Or(_contains(field, spellings(word[:half])), _contains(field, spellings(word[half:], start=False)))
	return closest(text, fc.filter(near).aggregate_array(field).distinct().getInfo(), limit)
