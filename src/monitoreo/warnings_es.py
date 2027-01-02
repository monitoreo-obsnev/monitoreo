"""The warnings of the results in Spanish, for the assistant in that language.

The tools write their texts in English, also the warnings of a result (monitoreo.coverage and the modules of each
analysis). The assistant shows them in the page, which can be in Spanish: `spanish` turns each one into Spanish by its
template (RULES, a regular expression of the English text and its Spanish one), as the page does with its own texts. A
warning without a rule stays in English, never half translated: a test (tests/test_warnings_es.py) reads the warnings in
the code and fails if one of them has no rule. The names of variables, datasets, regions and arguments are not translated.
"""
import functools
import re

from . import tides

# also in publish, which imports the services (and Earth Engine)
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November',
          'December']
MONTHS_ES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre',
             'diciembre']
_UNITS = {'day': 'día', 'days': 'días', 'month': 'mes', 'months': 'meses', 'year': 'año', 'years': 'años'}


def _comma(text):
	"""TEXT with the decimal point of its numbers as a comma (0.05: 0,05), not those of a date, a DOI or an ID, nor of the
	value of an argument (band_scale 0.1), which is written with a point."""
	return re.sub(r'(\w+_\w+ (?:de )?)?(?<![\w./-])([+-]?\d+)\.(\d+(?:e[+-]?\d+)?)(?![./-]*\w)',
	              lambda m: m[0] if m[1] else f'{m[2]},{m[3]}', text)


def _and(text):
	"""TEXT, a list of names in English, with its last «and» in Spanish."""
	return re.sub(r' and (?=\S+$)', ' y ', text)


def _data(text):
	"""The data of a warning (coverage.text: its IDs and, in brackets, its title), with the «and» between IDs in Spanish."""
	ids, sep, title = text.partition(' (')
	return _and(ids) + sep + title


def _gap(which, length, unit):
	"""«sus primeros 15 meses no tienen datos» (coverage._missing: WHICH first or last, LENGTH maybe None, UNIT)."""
	word = {'first': 'primer', 'last': 'último'}[which]
	if not length:
		return f'su {word} {_UNITS[unit]} no tiene datos'
	return f"sus {word}{'os' if which == 'first' else 's'} {length} {_UNITS[unit]} no tienen datos"


def _season(text):
	return ' (en su estación)' if text else ''


def _filter(m):
	name = {'aerosols': 'aerosoles', 'snow': 'nieve', 'water': 'agua'}.get(m['f'], m['f'])
	how = (f"da a la condición quality {m['q']}" if m['cond'] else
	       f"quality {m['q']} (línea de comandos: {m['cli']}; el complemento de QGIS y la app de Earth Engine lo quitan "
	       'solos)')
	return (f"el filtro de {name}, activado, quita los píxeles de lo que mide {m['index']} ({name}): sus valores no los "
	        f'incluyen. Para conservarlos, desactívalo: {how}')


def _water(m):
	how = (f"da a la condición quality {m['q']}" if m['cond'] else
	       f"quality {m['q']} (línea de comandos: --no-aerosols; el complemento de QGIS y la app de Earth Engine lo quitan "
	       'solos)')
	return (f"el filtro de aerosoles, activado, puede quitar gran parte del agua que mide {m['index']}: la banda de calidad "
	        'de Landsat 8 y 9 marca a menudo el agua abierta como aerosol alto, y la de Landsat 5 y 7 no, así que una serie '
	        f'puede cambiar en 2013 por eso. Para conservarla, desactívalo: {how}')


def _steps(m):
	return m['steps'].replace(' to ', ' a ') + (' y otros' if m['more'] else '')


def _part(m):
	return (f"La suma de {m['v']} de {_steps(m)} solo tiene una parte de sus días con datos de {_data(m['data'])}, así que es "
	        'menor que la del paso completo' + (': se deja fuera.' if m['out'] else ': no la leas como un descenso.'))


_METRICS = {'mean': 'La media', 'median': 'La mediana', 'min': 'El mínimo', 'max': 'El máximo', 'sum': 'La suma',
            'std': 'La desviación típica', 'cv': 'El coeficiente de variación', 'mosaic': 'El mosaico'}


_GAP_ADVICE = {': it is left out.': ': se deja fuera.', ': do not compare it with the others.': ': no lo compares con los demás.',
               ': the map takes it with the others.': ': el mapa lo toma con los demás.',
               ': the period has fewer images of that time of the year, so a part of the difference may be of the season.':
               ': el periodo tiene menos imágenes de esa época del año, así que parte de la diferencia puede ser de la estación.'}


def _with_gap(m):
	steps = re.sub(rf'({_DAY}) to ({_DAY}) \((\d+) of its (\d+) (images|days)\)',
	               lambda k: f"{k[1]} a {k[2]} ({k[3]} de sus {k[4]} {'imágenes' if k[5] == 'images' else 'días'})", m['steps'])
	name = m['metric'] and (_METRICS.get(m['metric']) or 'El ' + re.sub(r'^p(?=\d)', 'percentil ', m['metric']))
	what = f"{name + ' de ' if name else ''}{m['v']} de {steps}{' y otros' if m['more'] else ''}"
	if 'end' not in m.groupdict():
		return f'{what} no tiene valor: la colección no tiene imágenes en esas fechas.' + _fill(m)
	return (f"{what} no tiene una parte de sus "
	        'imágenes: la colección no las tiene en esas fechas, así que ' + ('es menor que el total' if m['low'] else
	        'su valor es el de los demás días, quizá de otra época del año') + _GAP_ADVICE[m['end']])


def _few_years(m):
	if m['n']:
		who = (f"{m['n']} de los {m['m']} píxeles con datos{' en puntos aleatorios de la región' if m['sampled'] else ''} ("
		       f"{'menos del 0,1' if m['p'] == 'less than 0.1' else _comma(m['p'])} %) tienen valor en menos de {m['k']} de los {m['y']} "
		       'años con datos y quedan fuera')
	else:
		who = (f"Los píxeles con valor en menos de {m['k2']} de los {m['y2']} años con datos, si los hay, quedan fuera (sin "
		       'contar)')
	return (f"{who}: la pendiente de pocos años es sobre todo ruido, y ensancha los colores de un mapa. min_years cambia ese "
	        f"número (es {m['is']}).")


def _snow_part(m):
	return (f"{m['v']} de {_steps(m)} solo tiene una parte de sus días con datos de {_data(m['data'])}, y "
	        + ('la nieve cambia a lo largo del año: no compares su media con la de un paso completo.' if m['mean'] else
	           ('su día de deshielo es el de la nieve vista hasta entonces' if m['melt'] else
	            'sus días de nieve salen solo de esa parte')
	           + (': se deja fuera.' if m['out'] else ': no lo leas como un cambio.')))


def _cut_season(m):
	steps = re.sub(rf'({_DAY}) to ({_DAY})', r'\1 a \2', m['steps'])
	for en, es in ((' and of ', ' y de '), ('(only from ', '(solo desde el '), ('(only until ', '(solo hasta el '),
	               (' until ', ' hasta el ')):
		steps = steps.replace(en, es)
	two = m['them'] == 'them'
	if m.groupdict().get('value'):
		what = (f"así que el valor de {m['value']} sale solo de esa parte: "
		        + (('se dejan fuera' if two else 'se deja fuera') if m['out'] else
		           f"no {'los' if two else 'lo'} compares con una temporada completa"))
	elif m['mean']:
		what = (f"y la nieve cambia a lo largo del año: no compares {'su' if not two else 'la'} media de {m['mean']} "
		        f"{'en ellos ' if two else ''}con la de un paso completo")
	else:
		what = (f"así que los días de nieve de {m['days']} salen solo de esa parte: " if m['days'] else
		        f"así que el día de deshielo de {m['melt']} es el de la nieve vista hasta entonces: " if m['melt'] else
		        f"así que la suma de {m['sum']} es menor que la del paso completo: ") + (
			('se dejan fuera' if two else 'se deja fuera') if m['out'] else
			f"no {'los' if two else 'lo'} leas como un {'descenso' if m['sum'] else 'cambio'}")
	advice = m['advice'].replace('start the period on ', 'empieza el periodo el ').replace(
		'end the period on ', 'termina el periodo el ').replace(' and ', ' y ')
	return f"El periodo solo tiene una parte de {steps}, {what}. Para tener{'los completos' if two else 'lo completo'}, {advice}."


def _cut(m):
	many = bool(m['years'])
	return (f"El periodo solo tiene una parte de {'algunos años' if many else 'un año'} de {'la suma de ' if m['sum'] else ''}{m['v']} "
	        f"({_steps(m)}): " + (('se dejan' if many else 'se deja') + ' fuera' if m['out'] else
	                              f"no compares {'sus valores' if many else 'su valor'} con los de años completos")
	        + '. Elige un periodo de años completos, o una estación con los mismos meses de cada año.')


def _one_a_year(m):
	return (f"{m['v']} tiene una imagen por año, fechada el 1 de enero, con el valor de todo el año: "
	        + (f"del {m['days'].replace(' to ', ' al ')} no hay ningún 1 de enero, así que no hay datos." if m['days'] else
	           'el valor de cada estación es el de todo el año de su 1 de enero, no el de la estación.'))


def _why_not(text):
	"""Why a variable of Landsat is not harmonized (sensors.no_harmonize), in Spanish; None if it is another text."""
	rules = [
		(r'(.+) measures water: the functions .+', lambda m: (
			f'{m[1]} mide agua, y las funciones de la armonización se ajustaron en tierra sin agua: en la reflectancia oscura '
			'del agua abierta, un error pequeño de una función es un cambio grande del índice')),
		(r'(.+) measures snow: the functions .+', lambda m: (
			f'{m[1]} mide nieve, y las funciones de la armonización se ajustaron en tierra sin nieve: en la reflectancia alta '
			'de la nieve, un error pequeño mueve el NDSI al otro lado de su umbral de nieve (alrededor de 0,4)')),
		(r'(.+) is not a surface reflectance of Landsat', r'\1 no es una reflectancia de superficie de Landsat'),
		(r'(.+) has its own rules for the snow in the shadow of the relief',
		 r'\1 tiene sus propias reglas para la nieve en la sombra del relieve'),
		(r'(.+) counts clouds, not reflectances', r'\1 cuenta nubes, no reflectancias'),
		(r'(.+) is not computed from surface reflectances', r'\1 no se calcula con reflectancias de superficie')]
	return _apply(rules, text)


def _harmonized(m):
	why = _why_not(m['why']) if m['why'] else None
	if m['why'] and not why:
		return None
	cause = (f'No se puede armonizar: {why}.' if why else
	         'Su armonización, activada por defecto, está desactivada (quality harmonize: false).')
	return (f"{m['name']} no está armonizado entre Landsat 5 y 7 (TM, ETM+) y Landsat 8 y 9 (OLI), y sus valores vienen de "
	        'ambos: cada sensor ve la misma superficie de forma un poco distinta, así que parte de un cambio o de una '
	        'tendencia puede venir del cambio de sensor (Landsat 8 empezó en 2013), y no de la superficie. ' + cause)


def _drift(m):
	why = {', when the surface has cooled less, which adds a false warming':
	       ', cuando la superficie se ha enfriado menos, lo que añade un calentamiento falso',
	       ', when the surface has warmed less, which adds a false cooling':
	       ', cuando la superficie se ha calentado menos, lo que añade un enfriamiento falso',
	       ', when the surface has cooled more, which adds a false cooling':
	       ', cuando la superficie se ha enfriado más, lo que añade un enfriamiento falso', '': ''}.get(m['why'])
	if why is None:
		return None
	return (f"La órbita de {m['sat']} deriva desde {m['since']}, así que MODIS ve la superficie "
	        f"{'antes' if m['how'] == 'earlier' else 'más tarde'} cada año: alrededor de las {m['now']} (hora solar local) en "
	        f"el verano de 2026, en vez de las {m['before']} hasta {m['last']}{why}. Parte de un cambio que llega a {m['year']} "
	        f"viene de la hora, no de la superficie: termina el periodo en {m['last']}, o compáralo con el resultado que lo "
	        f"hace. La hora está en la banda {m['band']} de {m['col']} (band_scale 0.1). La diferencia entre dos zonas "
	        'cercanas cambia menos con la hora.')


def _clouds_drift(m):
	return (f"La órbita de {m['sat']} deriva desde {m['since']}, así que MODIS ve las nubes "
	        f"{'antes' if m['how'] == 'earlier' else 'más tarde'} cada año: alrededor de las {m['now']} (hora solar local) en "
	        f"el verano de 2026, en vez de las {m['before']} hasta {m['last']}. Las nubes tienen un ciclo diario, así que parte de un "
	        f"cambio que llega a {m['year']} puede venir de la hora, no del clima; que añada o quite nubes depende del sitio y de la "
	        f"estación. Termina el periodo en {m['last']} y compáralo con {m['other']} ({m['product']}, hasta {m['until']}), que pasa a "
	        'otra hora: un cambio que solo está en los años posteriores, o solo en uno de los dos, no prueba un cambio del clima.')


def _reference(m):
	inside = f" ({m['top']} con {m['ty']} años)" if m['top'] else ''
	end = ''
	if m['t1']:
		end = f", por debajo del umbral {m['t1']}, así que ninguno puede ser anómalo"
	elif m['t2']:
		end = (f", por debajo del umbral {m['t2']}, así que los de las partes del año con pocos años no pueden ser "
		       'anómalos')
	return (f"los pasos dentro de la referencia ({m['ref']}) forman parte de su propia media y desviación típica: con "
	        f"{m['n']} años su |z| no puede pasar de {m['bound']}{inside}{end}; su p_value deja cada uno fuera de la "
	        'referencia. Da una referencia anterior a los años que estudias (reference) para compararlos con ella')


def _coverage(m):
	names = m['names'].replace('(no data)', '(sin datos)').replace('(less than 1 %)', '(menos del 1 %)')
	return (f"Solo una parte de la zona tiene datos en: {names}{' y otras' if m['more'] else ''}. Las hectáreas son las de "
	        'esa parte, no las de toda la región: no las compares con las de otro periodo u otra región sin mirar su '
	        'cobertura. Un periodo más largo o menos filtros de píxeles pueden dar más datos (image_count, count en la línea '
	        'de comandos, dice cuántas imágenes hay).')


def _cut_areas(m):
	return (f"Las superficies por clase de {m['steps'].replace(' and others', ' y otros')} son las de una parte del paso solo (el "
	        'periodo lo corta, o aún no ha terminado): se dejan fuera de las cifras clave. No las compares con las de los pasos '
	        'completos; un periodo de años completos, o una estación, lo evita.')


def _few(m):
	named = re.sub(r'\(about (\d+)\)', r'(unos \1)', m['named'])
	named = re.sub(r'; and (\d+) more$', r'; y \1 más', named)
	data = 'los datos' if m['data'] == 'the data' else m['data']
	return (f"Menos de {m['n']} píxeles de {data} (de unos {m['km']} km) en: {named}. Los valores son los de unos pocos "
	        'píxeles grandes, que suavizan las diferencias dentro de ellos (p. ej., '
	        f"{'entre la orilla y el agua abierta' if 'shore' in m['e'] else 'el relieve de una zona de montaña'}): "
	        'compáralos con medidas de campo antes de usar sus valores absolutos')


def _pre_fit(m):
	problems = m['problems']
	problems = re.sub(r'their difference had a trend before the event \((\S+) per year, Mann-Kendall p (\S+), (\d+) years\)',
	                  r'su diferencia tenía una tendencia antes del evento (\1 por año, p de Mann-Kendall \2, \3 años)', problems)
	problems = re.sub(r'their anomalies before the event do not go together \(r (\S+)\)',
	                  r'sus anomalías antes del evento no van juntas (r \1)', problems)
	return (f"el control {m['c']} no seguía a la zona afectada {m['a']}: {problems}, así que la diferencia entre la zona "
	        'afectada y el control después del evento mezcla el efecto de la perturbación con el de esa divergencia (un diseño '
	        'BACI supone una diferencia estable antes de él); da otro control o un anillo con condiciones de where')


def _tests(m):
	names = {'seasonal': 'estacional', 'regional': 'regional'}
	tests = [names[t] for t in re.findall(r'seasonal|regional', m['tests'])]
	who = (f'las pruebas de Kendall {" y ".join(tests)} tienen' if len(tests) > 1 else
	       f'la prueba de Kendall {tests[0]} tiene')
	return (f"{who} {m['y']} años (menos de {m['min']}): las covarianzas que usa p_corrected son inseguras, y puede ser "
	        'demasiado baja; fíate de una tendencia común solo si p_independent también es baja, o da un periodo más largo')


def _differ(m):
	out = []
	for part in m['tests'].split('; the '):  # that of the regions, that of the parts of the year, or both
		kind = 'regional' if 'the regional Kendall' in part else 'seasonal'
		what, name = ('las regiones', 'regional') if kind == 'regional' else ('las partes del año', 'estacional')
		which = re.search(r'combines \((.+); (\d+) of (\d+) tests\)$', part)
		if which:
			names = re.sub(r' and (\d+) more$', r' y \1 más', which[1])
			if kind == 'regional':
				names = re.sub(r'\bdays (\d+-\d+)', r'días \1', names)
				names = re.sub('|'.join(MONTHS), lambda x: MONTHS_ES[MONTHS.index(x[0])], names)
		out.append(f'{what} no comparten la tendencia que combina la prueba de Kendall {name}'
		           + (f' ({names}; {which[2]} de {which[3]} pruebas)' if which else ''))
	return ('; '.join(out) + ': la prueba de homogeneidad de van Belle y Hughes encuentra que son distintas, así que la '
	        'tendencia común y su pendiente no las describen a todas; lee la tendencia de cada una en su propia fila')


_REGIONS = r'(?:the trends of the regions (?:may )?differ|the homogeneity test of van Belle and Hughes finds that the regions )'


def _each(m):
	"""trends.homogeneity_warning with several sentences, each one by its own rule."""
	return '; '.join(spanish(x) for x in re.split(r'; (?=' + _REGIONS + ')', m[0]))


_P = r'p (?:=|<) [0-9.e-]+'


def _regions(m):
	"""trends.homogeneity_warning of a few regions, worded by the trend of their yearly difference."""
	def tests(text):  # ' (Mar, Apr; 2 of 12 tests)'
		found = re.fullmatch(r' \((.+); (\d+) of (\d+) tests\)', text or '')
		return f' ({_names(found[1])}; {found[2]} de {found[3]} pruebas)' if found else ''
	ps = f" ({_comma(m['p'])}" + (f"; con MK-AR1, {_comma(m['a'])}" if m['a'] else '') + ')' if m['p'] else ''
	if m['yes'] is not None:
		return (f"las tendencias de las regiones son distintas{tests(m['yes'])}: la de su diferencia cada año es significativa{ps}, así que la "
		        'tendencia común de la prueba de Kendall regional no las describe a todas; lee region_differences')
	if m['maybe'] is not None:
		return (f"las tendencias de las regiones podrían ser distintas{tests(m['maybe'])}: la de su diferencia cada año es significativa, pero no "
		        f'se sostiene si cada año depende del anterior{ps}. Tómalo como un indicio, no como una diferencia demostrada')
	return ('la prueba de homogeneidad de van Belle y Hughes encuentra que las regiones no comparten la tendencia'
	        f"{tests(m['no'])}, pero la tendencia de su diferencia cada año no es significativa{ps}: no se demuestra que sus pendientes sean "
	        'distintas. Esa prueba compara lo constante que es cada tendencia, y una región con años más variables puede salir distinta '
	        'con la misma pendiente')


def _small(m):
	from . import report_es
	def one(text):
		k = re.fullmatch(r'(?P<name>.+) \((?P<ha>[\d.,]+) ha, (?P<p>\S+) %\)', text)
		if not k:
			return re.sub(r'^and (\d+) more$', r'y \1 más', text)
		where, _, zone = k['name'].rpartition(': ')
		ha = k['ha'].replace(',', '\xa0').replace('.', ',')
		return f"{where + ': ' if where else ''}{report_es.cell(zone)} ({ha} ha, {_comma(k['p'])} %)"
	names = '; '.join(one(x) for x in m['names'].split('; '))
	rule = f"menos del {m['least']} % de la superficie de las zonas o de {m['px']} píxeles de su mapa"
	if m['all']:
		return f'zonas pequeñas ({rule}): {names}. Se comparan con las demás de todos modos: lee sus tendencias con cautela'
	return (f'zonas pequeñas ({rule}), fuera de la comparación de las tendencias pero no de la tabla: {names}. Cada zona más hace más '
	        'estricta la corrección de los demás pares' + ('. Para compararlas también, decídelo antes de mirar los valores p: "all_pairs": true '
	                                                       'en zones' if m['option'] else ''))


def _names(text):
	"""The parts of the year and regions NAMES of a warning, in Spanish."""
	text = re.sub(r' and (\d+) more$', r' y \1 más', re.sub(r'\bdays (\d+-\d+)', r'días \1', text))
	return re.sub(r'\b(?:' + '|'.join(MONTHS) + r')(?=, | y \d+ más$|$)', lambda x: MONTHS_ES[MONTHS.index(x[0])], text)


def _depend(m):
	out = []
	if m['k'] or m['only']:
		one = m['only'] or m['k'] == '1'
		found = m['names'] or m['name']
		names = f" ({_names(found)})" if found else ''
		who = f'la única tendencia significativa{names}' if m['only'] else f"{m['k']} de las {m['n']} tendencias significativas{names}"
		out.append(f"{who} no lo {'es' if one else 'son'} con MK-AR1 (p_ar1 >= {_comma(m['a'])}), que "
		           f"tiene en cuenta que cada año depende del anterior: {m['t']} puede ver una tendencia en unos pocos años buenos o malos "
		           'seguidos. Un cambio brusco (un incendio, una corta) le parece lo mismo a MK-AR1: mira los valores de cada año '
		           'antes de descartarla')
	if m['h']:
		names = f" ({_names(m['high'])})" if m['high'] else ''
		out.append(f"los años de {m['h']} tendencia{' significativa' if m['h'] == '1' else 's significativas'}{names} dependen mucho del anterior (phi por encima de "
		           f"{_comma(m['f'])}, estimada con pocos años): si de verdad es así, MK-AR1 también encuentra demasiadas tendencias falsas (en simulaciones de 26 años, el 9 % con phi 0,6 y el 12 % con 0,8, en vez del 5 %)")
	return '; '.join(out)


# a sentence of monitoreo.trends.change_text
_CHANGE = re.compile(r'it (?P<a>rose|fell|has no significant trend) until about (?P<y>\S+) \((?P<sa>.+?) per year\) and '
                     r'(?:(?P<b>rises|falls)(?P<how> faster| more slowly)?|has no significant trend) since \((?P<sb>.+?) per year\)')
_NEITHER = re.compile(r'its slope changes about (?P<y>\S+), though neither part has a significant trend \((?P<sa>.+?) per year until then, '
                      r'(?P<sb>.+?) per year since\)')


def _per_year(text):  # '+0.3 days': its number and its unit
	from .publish import UNIT_WORDS_ES
	return functools.reduce(lambda t, w: re.sub(rf'\b{w[0]}\b', w[1], t), UNIT_WORDS_ES, _comma(text)) + ' por año'


def _change(m):
	def one(c):
		start = {'rose': 'subió', 'fell': 'bajó'}.get(c['a'], 'no tiene tendencia significativa')
		end = {'rises': 'sube', 'falls': 'baja'}.get(c['b'], 'no tiene tendencia significativa')
		how = {' faster': ' más deprisa', ' more slowly': ' más despacio'}.get(c['how'], '')
		return f"{start} hasta alrededor de {c['y']} ({_per_year(c['sa'])}) y {end}{how} desde entonces ({_per_year(c['sb'])})"
	said = _CHANGE.sub(one, m['said'])
	said = _NEITHER.sub(lambda c: f"su pendiente cambia hacia {c['y']}, aunque ninguna de las dos partes tiene una tendencia significativa "
	                    f"({_per_year(c['sa'])} hasta entonces, {_per_year(c['sb'])} desde entonces)", said)
	said = re.sub(r', but an abrupt step in (\S+) fits at least as well', r', pero un escalón brusco en \1 encaja al menos igual de bien', said)
	said = re.sub(r'\b(?:' + '|'.join(MONTHS) + r')(?=: )', lambda x: MONTHS_ES[MONTHS.index(x[0])], re.sub(r'\bdays (\d+-\d+)(?=: )', r'días \1', said))
	return (f"la tendencia cambia dentro del periodo (p_change < {_comma(m['a'])}): {said}"
	        + (f"; y {m['more']} más" if m['more'] else '')
	        + '. La pendiente de todo el periodo no dice qué pasa ahora. El año es aproximado, y que no haya una tendencia '
	        'significativa no demuestra que nada cambie'
	        + (f". Unas {m['k']} de las {m['n']} tendencias probadas pueden parecer que cambian por azar" if m['n'] else ''))


# one trend of monitoreo.trends.metric_warning
_SUMMARIES = re.compile(r'\b(?P<a>mean|median) (?P<sa>\S+(?: [^(;]+?)?) per year \((?P<pa>p [=<] [\d.e-]+)\), (?P<b>mean|median) '
                        r'(?P<sb>\S+(?: [^(;]+?)?) per year \((?P<pb>p [=<] [\d.e-]+)\)')


def _summaries(m):
	es = {'mean': 'media', 'median': 'mediana'}

	def said(text):
		text = _SUMMARIES.sub(lambda c: f"{es[c['a']]} {_per_year(c['sa'])} ({_comma(c['pa'])}), {es[c['b']]} {_per_year(c['sb'])} ({_comma(c['pb'])})", text)
		return re.sub(r'; and (\d+) more$', r'; y \1 más', text)
	def of(k):
		return f" (en {m[k]} de {m[k + 'n']} tendencias)" if m[k] else ''
	out = []
	if m['sign']:
		out.append(f"el signo de la pendiente depende de cómo se resumen las imágenes de cada año{of('s')}: {said(m['sign'])}. Una pendiente con "
		           f"p >= {_comma(m['b'])} no es una tendencia en sentido contrario, pero la significativa depende de esa elección: algunas imágenes de "
		           'cada año (nubes, bruma, la marea, una inundación) o sus fechas pueden crearla. No la tomes como un cambio de la región antes de '
		           'mirar los valores de cada año y de cada día')
	if m['near']:
		out.append(f"{'La' if out else 'la'} tendencia es significativa (p < {_comma(m['a'])}) con solo uno de los dos resúmenes de las imágenes de cada año, "
		           f"sin cambiar de signo{of('k')}: {said(m['near'])}. Es un indicio débil, no una contradicción: dos resúmenes de la misma tendencia "
		           'difieren así a menudo por azar, sobre todo si es débil (hasta en la cuarta parte de las series de nuestras simulaciones). Da los dos, '
		           'y no elijas la métrica por su valor p')
	return '. '.join(out)


def _depend_common(m):
	out = []
	for kind, names in re.findall(r'the common trend of the (seasonal|regional) Kendall test(?: \((.+?)\))?(?= and the common trend of the | (?:is|are)$)', m['tests']):
		out.append(f"la tendencia común de la prueba de Kendall {'estacional' if kind == 'seasonal' else 'regional'}"
		           + (f' ({_names(names)})' if names else ''))
	many = len(out) > 1
	return (' y '.join(out) + f" no {'son significativas' if many else 'es significativa'} si cada año depende del anterior (p_ar1 >= {_comma(m['a'])}): "
	        f"{'se apoyan' if many else 'se apoya'} en tomar los años como independientes")


def _balance(m):
	k = re.sub(r': mean (\S+) against (\S+)\)', r': media \1 frente a \2)', m['k'])
	return (f'los píxeles del anillo de control difieren de los de la zona afectada en {k}: un |SMD| por encima de '
	        f"{m['lim']} es un desequilibrio que la diferencia entre la zona afectada y el control puede arrastrar; prueba "
	        'otra anchura del anillo, añade condiciones de where (una cubierta del suelo, la pendiente) o da otro control')


def _strata(m):
	how = ('ensancha el anillo (width), para que más píxeles promedien esas diferencias, o usa una variable de un sensor de '
	       'píxeles más finos (Sentinel-2, Landsat) si la hay: una escala más fina no ayuda, porque los datos son de '
	       f"{m['n']} m" if m['n'] else
	       'da una escala de 30 m o un sensor de píxeles más finos (Sentinel-2, Landsat) para conservar el emparejamiento')
	return ('el anillo de control se emparejó por estratos de elevación y orientación en píxeles de 30 m, y sus series se '
	        f"calcularon a {m['s']} m: un píxel de {m['s']} m mezcla varias elevaciones y orientaciones, así que el equilibrio "
	        f'de las dos zonas a esa escala puede ser peor que su SMD a 30 m; {how}')


def _pixels(m):
	k = m['k']
	has = (f"tiene {k} píxel{'' if k == '1' else 'es'} de {m['s']} m (menos de 30): su serie es la de unos pocos sitios, no la "
	       'del terreno sin quemar de alrededor, y puede cambiar por azar; ' if k else
	       f"no tiene ningún píxel de {m['s']} m con datos: no hay control con el que comparar; ")
	how = ('no se pudo buscar otro más ancho que tenga bastantes: prueba otras anchuras, o usa una variable de píxeles más '
	       'finos') if m['u'] else (f"da un anillo más ancho, p. ej. gap {m['g2']} y width {m['w2']} (unos {m['k2']} píxeles)" if m['w2'] else
	       f"ningún anillo de hasta {m['top']} m tiene 30: usa una variable de píxeles más finos, menos condiciones de where, "
	       'estratos con un elevation_step mayor o menos aspect_classes, o una zona de control tuya')
	return f"el anillo de control ({m['w']} m de ancho, a {m['g']} m de la zona afectada) {has}{how}"


def _fires(m):
	one = m['n'] == '1'
	fires = f"{m['n']} incendio{'' if one else 's'} más de EFFIS {'del periodo' if m['t'] == 'the period' else 'de cualquier año'}"
	named = re.sub(r' and (\d+) more$', r' y \1 más', m['f'])
	named = re.sub(r'(?<=\d),(?=\d{3} ha|\d{3},)', '\xa0', named)  # the thousands
	if m['w'] != 'inside':
		return f"{fires} fuera del anillo de control, excluido{'' if one else 's'}: {named}"
	return (f'{fires} dentro del anillo de control: {named}; el control también tiene terreno quemado, o que aún se recupera, lo '
	        f"que sesga la diferencia; exclúyelo{'' if one else 's'}{' también' if m['too'] else ''} con exclude {m['ids']}")


def _burn_no_data(m):
	named = re.sub(r'\((less than |more than )?([\d.]+)%, (\S+) of its (\S+) ha\)', lambda x: (
		f"({ {'less than ': 'menos del ', 'more than ': 'más del '}.get(x[1], '')}{x[2]} %, {x[3]} de sus {x[4]} ha)"), m['r'])
	named = re.sub(r'(?<=\d),(?=\d{3}\b)', '\xa0', named)  # the thousands
	named = re.sub(r' and (\d+) more$', r' y \1 más', named)
	why = [_filters(m['f']) + ' todas las imágenes'] if m['f'] else []
	why += ['las imágenes de Landsat 7 tienen franjas sin datos'] if m['l'] else []
	what = ('Las estadísticas' if m['w'] == 'The statistics' else
	        'Las hectáreas de cada clase' + (', la superficie quemada y su perímetro' if 'perimeter' in m['w'] else ' y la superficie quemada'))
	return (f"La severidad del incendio no tiene datos en una parte de: {named}, en uno de los dos periodos o en los dos: "
	        + ', o '.join(why + ['no hay imágenes']) + f'. {what} son las del resto, no las de toda la región: allí puede haberse quemado más. '
	        + ('Donde no hay ningún dato, 0 ha no quiere decir que no se quemara nada. ' if m['z'] else '')
	        + 'Con periodos más largos, otro sensor o menos filtros de píxeles puede haber más datos.')


_DIFFER = (r'(?P<r>[^\n]+?): (?P<ha><?[\d,.]+) ha differ between (?P<a>\d{4}) and (?P<b>\d{4})(?:; the consecutive maps that differ most are '
           r'(?P<top>\d{4}-\d{4}), with (?P<most><?[\d,.]+) ha, (?P<p><?[\d.]+) % of the area \(the others: (?P<rest>[^)]+)\)|, (?P<all><?[\d.]+) % of the '
           r'area)(?:\. |$)')


def _landcover_method(m):
	said = []
	for k in re.finditer(_DIFFER, m['said']):
		said.append(f"{k['r']}: {k['ha']} ha son distintas entre {k['a']} y {k['b']}" + (
			f"; los mapas seguidos que más difieren son los de {k['top']}, con {k['most']} ha, el {k['p']} % de la superficie (los demás: "
			f"{k['rest']})" if k['top'] else f", el {k['all']} % de la superficie"))
	text = re.sub(r'(?<=\d),(?=\d{3}\b)', '\xa0', '. '.join(said))  # the thousands
	more = int(m['more'] or 0)
	return (f"La diferencia entre dos mapas de {m['map']} mezcla cambios del terreno con cambios de método y correcciones de los mapas. "
	        f'{text}.' + (f" {more} {'regiones' if more > 1 else 'región'} más en la tabla de los pares de mapas (by_pair)." if more else '')
	        + (' En España, el mapa de 2006 se rehízo con otro método (a partir del SIOSE, un mapa más detallado) y el de 2000 no; los de Earth Engine parecen '
	           'llevar el rehecho, así que buena parte del cambio entre los dos puede ser del método.' if m['spain'] else '')
	        + ' No la leas como una tasa de cambio: Copernicus recomienda para eso sus capas CLC-Change, que MonitorEO no tiene. '
	          'Compruébala con una serie de satélite (p. ej. el NDVI) u ortofotos.')


def _short(m):
	one = {'pixel': 'un píxel', 'series': 'una serie'}[m['w']]
	return (f"una referencia de {m['n']} año{'' if m['n'] == '1' else 's'}: el intervalo mediana ± MAD de tan pocos valores es "
	        f"estrecho e inseguro, así que {one} sin ningún cambio vuelve a él solo alrededor del {m['p']} % de los años "
	        f"({m['q']} % con 20), y su RRT es en parte azar; " + ('una MAD cercana a 0, también por azar, hace enorme impact_mad; '
	                                                             if m['w'] == 'series' else '')
	        + 'da reference_years 5 o más si las imágenes lo permiten'
	        + (', y ring para ver las métricas de los píxeles sin la perturbación' if m['r'] else ''))


def _reference_years(m):
	n, asked = (re.findall(r'\d+', m['y']) + [None, None])[:2] if m['y'].startswith('only') else (
		'0', (re.findall(r'\d+', m['y']) or ['1'])[0])
	head = ('ninguno de los' if n == '0' else 'solo 1 de los' if n == '1' else f'solo {n} de los') + f' {asked} años de la referencia ' + (
		'tiene datos' if n in ('0', '1') else 'tienen datos') if asked != '1' else 'el año de la referencia no tiene datos'
	why = [f"{m['low']} fuera por su cobertura"] if m['low'] else []
	why += [f"{m['rest']} sin imágenes suficientes"] if m['rest'] else []
	return (head + (f" ({m['pair']})" if m['pair'] else '') + (' en la zona afectada y en su control a la vez' if m['both'] else '')
	        + f" ({', '.join(why)}): " + ('baja la cobertura mínima (min_coverage)' if m['low'] else 'da más reference_years')
	        + ' o usa otro sensor. ' + ('Con menos de 3, impact_mad, RRT y la parte recuperada quedan vacíos'
	                                    if m['few'].startswith(' With') else 'La MAD de esos años es 0: impact_mad, RRT y la parte '
	                                    'recuperada quedan vacíos' if m['few'].startswith(' The MAD') else 'El intervalo mediana ± MAD de tan pocos años es inseguro, '
	                                    'y con él impact_mad, RRT y la parte recuperada'))


def _sample(m):
	k = m['k'].replace(' points, all its pixels)', ' puntos, todos sus píxeles)').replace(' points)', ' puntos)')
	return (f"las clases {k} tienen menos de {m['n']} puntos (Olofsson et al. 2014, sección 5.1.2): su exactitud de usuario y "
	        'las áreas ajustadas que dependen de ellas tienen intervalos anchos e inseguros; une una clase de pocos píxeles '
	        'con otra vecina, déjala fuera del mapa o da más puntos')


def _changed(m):
	what = ('sus píxeles no son una distribución sin ella, y beyond_null deja fuera píxeles afectados' if m['b'] else
	        'la diferencia afectada - control subestima el impacto')
	return (f"el control {m['c']} también cambió, en la dirección de la zona afectada (impacto {m['i']}; la media de su "
	        f"primer año cambió un {m['s']} % de lo que cambió la de la zona afectada; p de una cola {m['p']} frente a sus {m['n']} años de referencia): puede que lo alcanzara la "
	        f'perturbación, o la meteorología. Si fue la perturbación (un temporal, una sequía, una helada), {what}; da un '
	        'control más lejano, de la misma vegetación, al que no llegara')


_Q = r"(?P<q>\{'\w+': false\})"  # the quality that turns a filter off
_OFF = rf"(?:(?P<cond>give the condition quality )|quality ){_Q}(?: \(command line: (?P<cli>[^;)]+); [^)]+\))?"
_DAY = r'\d{4}-\d{2}-\d{2}'
_PERIOD = rf'(?P<s> \(in its season\))?(?:, (?P<a>{_DAY}) to (?P<b>{_DAY}),)?'

def _nothing(m):
	what, a = {'trend': ('tendencia', 'una tendencia'), 'difference': ('diferencia', 'una diferencia')}[m['w']]
	keeps = (f"La menor q que conserva píxeles es {m['q']}, un mapa en el que se espera que hasta el {m['f']} % de los "
	         'píxeles conservados sean falsos' if m['q'] else 'Ninguna q menor que 1 conserva píxeles')
	return (f"Ningún píxel tiene {a} significativa ({m['asked']}), de {m['m']} píxeles con p-valor"
	        f"{' en puntos aleatorios de la región' if m['s'] else ''}: el mapa está vacío{' o casi' if m['n'] else ''}. "
	        + (f"El menor p-valor es aproximadamente {m['p']}. " if m['p'] else '') + f'{keeps}. Un umbral '
	        f'elegido para llenar el mapa ya no controla sus píxeles falsos, y un mapa vacío no prueba que no haya {what} '
	        '(con pocos años solo se ven las fuertes).')


_FILL = r"""(?P<fill> The images of Landsat 7 may fill them: check 'Also Landsat 7 after 2003', [^"]+"fill" \(command line: --landsat7-fill\)\.)?"""


_HALF_TEXT = (r"(?P<half> That is more than half of the steps with a value(?:: (?P<ways>.+?) would keep more of them)?\.)?"
              r"(?: From (?P<jump>.+?) on, the steps see (?P<sees>more|less) of the region than before, as when the images, their processing or "
              r"what the pixel filters remove changes: compare (?P<common>the common pixels .+?|only the steps of one side of that date)\.)?")
_HALF = (rf'(?:{_HALF_TEXT}|'  # or, of one of the zones (coverage._half_text): « In Trees and 2 more: that is more than half...»
         + re.sub(r'P<(ways|jump|sees|common)>', r'P<\g<1>2>', _HALF_TEXT).replace('(?P<half> That is', ' In (?P<in_zone>.+?): (?=that is|from )(?P<that>that is').replace(
	         '(?: From', '(?: ?[Ff]rom') + ')' + r'(?: No year is left of months? (?P<gone>[\d, ]+)(?P<gone_some> in some of the zones)?\.)?')


# coverage._lowest_text: the filter that explains the lowest step (_why)
_LOWEST = r'(?: In (?P<low_step>\d[\d-]*)(?P<lowest>, the lowest one)?: (?P<why>(?:the [a-z ]+ filter removes|its pixel filters?) .+))?'


def _fill(m):
	return (" Las imágenes de Landsat 7 pueden rellenarlos: marca 'usar también Landsat 7 después de 2003', solo en los pasos que los demás "
	        'ven a medias (complemento de QGIS, app de Earth Engine); en código, quality landsat7: "fill" (línea de comandos: '
	        '--landsat7-fill).') if m['fill'] else ''


def _no_images(m):
	one = m['n'] == '1'
	return (f"{m['v']} no tiene imágenes de {_where(m['where'])} en {m['n']} paso{'' if one else 's'}, que no tiene{'' if one else 'n'} valor: "
	        + re.sub(r' and (\d+) more$', r' y \1 más', m['steps']).replace(' to ', ' a ') + '.' + _fill(m))


def _where(text):
	"""Where a warning is true (coverage._some and the steps that all the zones share), in Spanish."""
	return {'some of the regions': 'alguna de las regiones', 'some of the zones': 'alguna de las zonas',
	        'all the zones': 'todas las zonas', 'every zone': 'cada una de las zonas'}.get(text, 'la región')


# coverage._by_zone: the steps of each zone that not all of them have
_ZONES = r'(?P<zones>(?:Also in some zones|By zones): .+?\. )?'


def _by_zone(text):
	"""coverage._by_zone in Spanish: «También en algunas zonas: 1988, 1995 en Trees; 1992 en Grassland y 2 más. »."""
	if not text:
		return ''
	head, _, groups = text.strip().rstrip('.').partition(': ')
	said = []
	for group in groups.split('; '):
		group = re.sub(r'^and others in (\d+) more$', r'y otros en \1 más', group)
		said.append(re.sub(r' and (\d+) more(?= en |$)', r' y \1 más', group.replace(' in ', ' en ', 1)))
	return f"{'También en algunas zonas' if head.startswith('Also') else 'Por zonas'}: {'; '.join(said)}. "


def _no_data(m):
	one = m['n'] == '1'
	return (f"{m['v']} no tiene datos en {_where(m['where'])} en {m['n']} "
	        f"paso{'' if one else 's'}, que no tiene{'' if one else 'n'} valor: " + re.sub(r' and (\d+) more', r' y \1 más', m['steps'])
	        + '. No hay imágenes de ella, o los filtros de píxeles los quitaron todos.' + _fill(m))


def _seen_part(m):
	text = _seen(m)
	if not m['why']:
		return text
	why = _why(m['why'][0].upper() + m['why'][1:])
	return f"{text} En {m['low_step']}{', el más bajo' if m['lowest'] else ''}: {why[0].lower()}{why[1:]}"


def _seen(m):
	has, where = m['n'] == '1', _where(m['where'])  # HAS: of the steps named first; ONE: of all (those of each zone too)
	one = m['end'].startswith(('Its', 'It is'))
	best = ' (de lo que ve su mejor paso)' if m['best'] else ''
	more = f", y {m['more']} más con una cobertura mayor" if m['more'] else ''
	text = (f"{m['n']} de los {m['m']} pasos de {m['v']} {'tiene' if has else 'tienen'} datos en menos del {_comma(m['p'][:-1])} % de "
	        f"{where}{best}: {_comma(re.sub(r'([0-9])%', r'\1 %', m['steps']))}{more}. {_by_zone(m['zones'])}")
	its = (f"{'Su valor es el' if one else 'Sus valores son los'} de los píxeles vistos, que pueden "
	       + ('no ser como los demás' if 'not be like the others' in m['end'] else 'ser los más secos o los más verdes'))
	if m['end'].startswith(('It is not', 'They are not')):
		return text + (f"No se {'deja' if one else 'dejan'} fuera, porque aquí un píxel sin datos puede ser un resultado, no un hueco: "
		               f"da min_coverage para dejarlo{'' if one else 's'} fuera.") + _fill(m)
	if 'do not compare' in m['end']:
		return f"{text}{its}: no lo{'' if one else 's'} compares con los demás.{_fill(m)}"
	return (f"{text}{its}, así que se {'deja' if one else 'dejan'} fuera (min_coverage: otra fracción, de todos los píxeles, o 0 para conservarlos todos)."
	        + _half(m)
	        + (f" No queda ningún año de {'los meses' if ',' in m['gone'] else 'el mes'} {m['gone']}{' en alguna de las zonas' if m['gone_some'] else ''}." if m['gone'] else '') + _fill(m))


_WAYS = (('a longer step (e.g. annual, with a season)', 'un paso más largo (p. ej. annual, con una temporada)'),
         ('a smaller min_coverage (e.g. 0.5)', 'una min_coverage menor (p. ej. 0,5)'),
         ('common_pixels with min_coverage 0', 'common_pixels con min_coverage 0'),
         ('min_coverage 0, as the common pixels are on,', 'min_coverage 0, porque los píxeles comunes están activados,'))


def _half(m):
	"""coverage._most_left_out in Spanish."""
	if m['in_zone']:  # of the zone that loses most of its steps
		text = _half_of({'half': m['that'], 'ways': m['ways2'], 'jump': m['jump2'], 'sees': m['sees2'], 'common': m['common2']}).strip()
		more = re.sub(r' and (\d+) more$', r' y \1 más', m['in_zone'])
		return f' En {more}: {text[0].lower()}{text[1:]}'
	return _half_of(m)


def _half_of(m):
	ways = [es for en, es in _WAYS if en in (m['ways'] or '')]
	text = (' Son más de la mitad de los pasos con valor'
	        + (f": con {' o '.join([', '.join(ways[:-1]), ways[-1]] if len(ways) > 1 else ways)} se conservarían más" if ways else '')
	        + '.') if m['half'] else ''
	if m['jump']:
		text += (f" Desde {m['jump']}, los pasos ven {'más' if m['sees'] == 'more' else 'menos'} región que antes, como cuando cambian las "
		         'imágenes, su procesado o lo que quitan los filtros de píxeles: compara ' + (
		             'los píxeles comunes (common_pixels true, con min_coverage 0) y mira si también sus valores saltan en esa fecha.' if m['common'].startswith('the common') else
		             'solo los pasos de un lado de esa fecha.'))
	return text


def _filled(m):
	steps = _comma(re.sub(r'\((\d+(?:\.\d)?)% to (\d+)%\)', r'(del \1 % al \2 %)', m['steps']))
	steps = re.sub(r'\((\d+) to (\d+) of its (\d+) days\)', r'(de \1 a \2 de sus \3 días)', steps)
	steps = re.sub(r'\((\d+) of its (\d+) days\)', r'(\1 de sus \2 días)', steps).replace(
		'(0 images over the region)', '(0 imágenes de la región)')
	return (f"{m['v']} toma también las imágenes de Landsat 7 posteriores al {m['d']} (quality landsat7: fill) en {m['n']} "
	        f"paso{'' if m['n'] == '1' else 's'}, de los que Landsat 5, 8 y 9 ven menos del {m['p']} % de la región"
	        + (f" o menos del {m['days']} % de sus días" if m['days'] else '') + " (entre paréntesis, la parte de la región"
	        + (' o los días vistos' if m['days'] else ' vista') + f" sin él y con él): {re.sub(r' and ([0-9]+) more$', r' y \1 más', steps)}. Alrededor del "
	        f"{m['q']} % de los píxeles de cada una de sus imágenes no tienen datos, en franjas, y su reflectancia es la del ETM+, no "
	        'la del OLI (Roy et al. 2016, https://doi.org/10.1016/j.rse.2015.12.024).')


def _days_in_part(m):
	"""coverage.days_in_part in Spanish."""
	has, one = m['n'] == '1', m['its'].startswith('Its')  # HAS: of the steps named first; ONE: of all (those of each zone too)
	what = {'season': 'estación', 'year': 'año'}[m['what']]
	parts = re.sub(rf'({_DAY}) to ({_DAY}), (\d+) of its (\d+) days\)', r'\1 a \2, \3 de sus \4 días)', m['steps'])
	more = f", y {m['more']} más con más días" if m['more'] else ''
	its = (f"{'Su valor es el' if one else 'Sus valores son los'} de esos días, quizá de otra época del año, y "
	       f"{'puede' if one else 'pueden'} parecer un cambio: ")
	advice = ('la diferencia entre los periodos puede venir en parte de la estación' if 'between the periods' in m['end'] else
	          f"el mapa {'lo' if one else 'los'} toma con los demás" if 'the map takes' in m['end'] else
	          f"{'está' if one else 'están'} en el análisis con los demás" if 'in the analysis' in m['end'] else
	          f"no {'lo' if one else 'los'} compares con los demás")
	return (f"{m['n']} de los {m['m']} pasos de {m['v']} {'tiene' if has else 'tienen'} datos en solo una parte de "
	        f"{'su' if has else 'sus'} {what if has else {'año': 'años', 'estación': 'estaciones'}[what]}"
	        f"{f" en {_where(m['some'])}" if m['some'] else ''}: {parts}{more}. {_by_zone(m['zones'])}{its}{advice}." + _fill(m))


def _low_names(text):
	"""coverage._low_names in Spanish: '11 % de Tabernas, 40 % de Baza y 2 regiones más'."""
	text = re.sub(r' and (\d+) more (region|zone)s?$', lambda m: f" y {m[1]} " + {
		'region1': 'región', 'region': 'regiones', 'zone1': 'zona', 'zone': 'zonas'}[m[2] + ('1' if m[1] == '1' else '')] + ' más', text)
	return re.sub(r'(^|, )(\d+)% of ', r'\1\2 % de ', text)


# coverage.how_off: how to turn a pixel filter off in the tools with a window, and in code
_HOW_OFF = (r"uncheck (?:'(?P<box>\w+)' in 'Remove pixels with'|the view zenith angle) \(QGIS plugin, Earth Engine app\); in code, quality "
            r"(?P<o>\{.+?\}) \(command line: (?P<c>[^)]+)\)")


def _how_off(m):
	box = f"desmarca '{_FILTER_NAMES[m['box']]}' en 'Quitar píxeles con'" if m['box'] else 'desmarca el ángulo cenital de visión'
	return f"{box} (complemento de QGIS, app de Earth Engine); en código, quality {m['o']} (línea de comandos: {m['c']})"


_COVERS = {'water': 'el agua', 'land': 'la tierra'}  # coverage._other_cover
_LOST = [  # the texts of coverage.lost_text, with those of coverage._why_no_data
	(r'The others have no data in the images \(e\.g\. (?P<e>water|land), or the edge of the images\)\.',
	 lambda m: f'Los demás no tienen datos en las imágenes (p. ej. {_COVERS[m["e"]]}, o el borde de las imágenes).'),
	(r'The pixel filters? \((?P<on>.+?)\) may have removed the others.+?\(e\.g\. (?P<e>water|land), .+',
	 lambda m: (f"{_the_filters(m['on'])} {'pueden' if ',' in m['on'] else 'puede'} haber quitado los "
	            'demás, también con cielo despejado si su indicador de calidad no es lo bastante bueno, o no tienen datos en las '
	            f'imágenes (p. ej. {_COVERS[m["e"]]}, o su borde): compáralo con el resultado sin los filtros.')),
	(r'Its pixel filters? \((?P<on>.+?)\) do(?:es)? not explain it: without (?:them|it), (?P<p>\d+)% of (?P<n>.+) has data\. The '
	 r'rest .+?\(e\.g\. (?P<e>water|land), .+',
	 lambda m: (f"{_the_filters(m['on'])} no {'lo explican: sin ellos' if ',' in m['on'] else 'lo explica: sin él'}, el "
	            f"{m['p']} % de {m['n']} tiene datos. El resto no los tiene en las imágenes (p. ej. {_COVERS[m['e']]}, o su borde).")),
	(r'Its pixel filters \((?P<on>.+?)\) remove (?P<p>\d+)% of (?P<n>.+) \((?P<q>\d+)% has data without them\), but several '
	 r'of them the same pixels: .+',
	 lambda m: (f"{_the_filters(m['on'])} quitan el {m['p']} % de {m['n']} (el {m['q']} % tiene datos sin ellos), pero varios de ellos los "
	            'mismos píxeles: quitar solo uno cambia poco. Compáralo con el resultado sin ellos.')),
	(r"The (?P<f>[a-z ]+) filter removes (?P<p>\d+)% of (?P<n>.+?)(?P<most>, the most of its filters)?: without it, (?P<q>\d+)% has "
	 rf"data\. To turn it off: {_HOW_OFF}\.(?P<end> .+)?", lambda m: _main_filter(m)),
]


def _the_filters(on):
	names = ', '.join(_FILTER_NAMES.get(f, f) for f in on.split(', '))
	return f"{'Los filtros' if ',' in on else 'El filtro'} de píxeles ({names})"


def _main_filter(m):
	name = _FILTER_NAMES[m['f']]
	end = m['end'] or ''
	if 'permanent' in end:
		end = " O quita solo el agua permanente: quality {'water': 'permanent'} (línea de comandos: --water permanent)."
	elif end:
		end = ' Pero así vuelven los píxeles que marca como malos: es más seguro un paso más largo u otra estación.'
	return (f"El filtro de {name} quita el {m['p']} % de {m['n']}{', el que más quita' if m['most'] else ''}: sin él, el {m['q']} % "
	        f'tiene datos. Para desactivarlo: {_how_off(m)}.{end}')


def _why(text):
	"""Why a region has data only on a part (coverage._why_no_data or lost_text), in Spanish."""
	return next((es(m) for m, es in ((re.fullmatch(en, text, re.S), es) for en, es in _LOST) if m), text)


def _never_whole(m):
	return (f"Ningún paso de {m['v']} tiene datos en más del {_low_names(m['low'])}: los valores son los de esa parte, y pueden no ser "
	        f"los de toda la {'zona' if m['whole'] == 'zone' else 'región'}{', y la cobertura de cada paso se compara con ella' if m['default'] else ''}. {_why(m['why'])}")


def _low_stats(m):
	return (f"{m['v']} solo tiene datos en el {_low_names(m['low'])}: los estadísticos son los de esa parte, y pueden no ser los de "
	        f"toda la región. {_why(m['why'])}")


_WHY = f"(?P<why>{'|'.join(re.sub(r'[(][?]P<[a-z]+>', '(?:', en) for en, _ in _LOST)})"  # (one group: _why)
_ADVICE = r' Use the mean, or turn the filters off if the images are good without them\.'
_ADVICE_ES = ' Usa la media, o quita los filtros si las imágenes son buenas sin ellos.'
_FILTER_NAMES = {'clouds': 'nubes', 'water': 'agua', 'snow': 'nieve', 'aerosols': 'aerosoles',
                 'view zenith': 'ángulo cenital de visión', 'view zenith angle': 'ángulo cenital de visión',
                 'clouds of the scene': 'nubes de la escena'}


def _filters(text):
	"""The pixel filters of a sum (coverage._filters_text) as the subject of «quitar»: «los filtros por píxel (...) quitaron»."""
	names = [_FILTER_NAMES.get(f, f) for f in text.split(', ')]
	return (f"los filtros por píxel ({', '.join(names)}) quitaron" if len(names) > 1 else
	        f'el filtro por píxel ({names[0]}) quitó')


def _filtered_sum(m):
	some = (' en algunas zonas' if 'zones' in m['some'] else ' en algunas regiones') if m['some'] else ''
	return (f"La suma de {m['v']} de {_steps(m)} solo suma una parte "
	        f"de sus imágenes{some} (el {m['p'][:-1]} % de las de cada píxel en la más baja): {_filters(m['f'])} las demás, así "
	        f"que es menor que el total: {'se deja fuera' if m['out'] else 'no lo leas como un descenso'}.{_ADVICE_ES}")


RULES = [  # (the English text whole, a regular expression; the Spanish one, a template or a function of its match)
	(r'The trend has at most (?P<n>\d+) years with data: the slope of so few years is mostly noise, and the Mann-Kendall test '
	 r'cannot find it significant \(p < 0\.05\) with fewer than (?P<k>\d+), however strong it is\. Choose a longer period\.',
	 lambda m: f"La tendencia tiene como mucho {m['n']} años con datos: la pendiente de tan pocos años es sobre todo ruido, y la "
	           f"prueba de Mann-Kendall no puede darla por significativa (p < 0,05) con menos de {m['k']}, por fuerte que sea. "
	           'Elige un periodo más largo.'),
	(rf'(?:The (?P<metric>\S+) of )?(?P<v>.+?) over (?P<steps>{_DAY} to .+?)(?P<more> and others)? misses a part of its images: '
	 r'the collection has none on those dates, so (?:(?P<low>it is lower than the total)|its value is that of the other days, '
	 r'maybe of another season)(?P<end>: .+)', _with_gap),
	(rf'(?:The (?P<metric>\S+) of )?(?P<v>.+?) over (?P<steps>{_DAY} to .+?)(?P<more> and others)? has no value: '
	 rf'the collection has no images on those dates\.{_FILL}', _with_gap),
	(rf'(?P<v>.+?) has no images over (?P<where>the region|some of the zones|every zone) in (?P<n>\d+) steps?, which ha(?:s|ve) no value: (?P<steps>.+?)\.{_FILL}', _no_images),
	(r'(?P<v>.+?) has no data over (?P<where>the region|some of the regions|some of the zones) in (?P<n>\d+) steps?, which ha(?:s|ve) no value: '
	 rf'(?P<steps>.+?)\. There are no images of it, or the pixel filters removed all their pixels\.{_FILL}', _no_data),
	(r'(?P<n>\d+) of the (?P<m>\d+) steps of (?P<v>.+?) (?:has|have) data on less than (?P<p>\d+(?:\.\d)?%) of (?P<where>the region|some of '
	 r'the regions|some of the zones|every zone)(?P<best> \(of what its best step sees\))?: (?P<steps>.+?)(?:, and (?P<more>\d+) more with a greater coverage)?\. '
	 rf'{_ZONES}(?P<end>(?:It is|They are|Its value|Their values) .+?\.){_HALF}{_FILL}{_LOWEST}', _seen_part),
	(rf'(?P<v>.+?) also takes the images of Landsat 7 after (?P<d>{_DAY}) \(quality landsat7: fill\) in (?P<n>\d+) steps?, which '
	 r'Landsat 5, 8 and 9 see on less than (?P<p>\d+)% of the region(?: or on less than (?P<days>\d+)% of their days)? \(in brackets, .+?\): (?P<steps>.+)\. About (?P<q>\d+) % of the '
	 r'pixels .+', _filled),
	(r'(?P<n>\d+) of the (?P<m>\d+) steps of (?P<v>.+?) ha(?:s|ve) data on only a part of (?:its|their) (?P<what>season|year)s?'
	 r'(?: in (?P<some>some of the regions|some of the zones|all the zones))?: (?P<steps>.+? days\))(?:, and (?P<more>\d+) more with more days)?\. '
	 rf'{_ZONES}(?P<its>Its value is that|Their values are those) of those days, maybe of another time of the year, and may look like a change: (?P<end>[^.]+)\.{_FILL}', _days_in_part),
	(r'Earth Engine could not compute on which days each (?P<what>season|year) of (?P<v>.+?) has data, so (?:(?P<fill>landsat7)|a (?:season|year)) .+',
	 lambda m: f"Earth Engine no pudo calcular en qué días tiene datos cada {'estación' if m['what'] == 'season' else 'año'} de {m['v']}, así que "
	           + ("landsat7 'fill' solo miró cuánta región se ve: repite el análisis, o prueba con una región menor o menos años." if m['fill'] else
	              f"aquí no se nombraría{' una' if m['what'] == 'season' else ' un'} {'estación vista' if m['what'] == 'season' else 'año visto'} solo unos días: mira "
	              'n_images, o prueba con una región menor o menos años.')),
	(r'No step of (?P<v>.+?) has data on half of its (?P<what>season|year) in (?P<r>.+?)(?: and (?P<more>\d+) more)? \(at most on '
	 r'(?P<n>\d+) of (?P<m>\d+) days, from the first to the last one\): .+',
	 lambda m: f"Ningún paso de {m['v']} tiene datos en la mitad de su {'estación' if m['what'] == 'season' else 'año'} en {m['r']}"
	           f"{' y ' + m['more'] + ' más' if m['more'] else ''} (como mucho en {m['n']} de {m['m']} días, del primero al último): los "
	           f"valores son los de una parte {'de la estación' if m['what'] == 'season' else 'del año'}, quizá no la misma en todos los pasos."),
	(r'No step of (?P<v>.+?) has data on more than (?P<low>.+?): the values are those of that part, and may not be those of the '
	 rf'whole (?P<whole>region|zone)(?P<default>, and the coverage .+?)?\. {_WHY}', _never_whole),
	(rf'(?P<v>.+?) has data only on (?P<low>.+?): the statistics are those of that part, and may not be those of the whole '
	 rf'region\. {_WHY}', _low_stats),
	(r'(?:(?P<n>\d+) of the (?P<m>\d+) pixels with data(?P<sampled> under random points of the region)? \((?P<p>less than 0\.1|[\d.]+) '
	 r'%\) have a value in fewer than (?P<k>\d+) of the (?P<y>\d+) years with data and are left out|The pixels with a value in fewer '
	 r'than (?P<k2>\d+) of the (?P<y2>\d+) years with data, if any, are left out \(not counted\)): the slope of few years is mostly '
	 r'noise, and it stretches the colours of a map\. min_years changes that number \(it is (?P<is>\d+)\)\.', _few_years),
	# monitoreo.coverage: the dates, the filters and the sensors of the data
	(rf'the aerosols filter, on, may remove much of the water that (?P<index>.+?) measures: .+ turn it off: {_OFF}', _water),
	(rf'the (?P<f>\w+) filter, on, removes the pixels of what (?P<index>.+?) measures \(\w+\): .+ turn it off: {_OFF}',
	 _filter),
	(rf'The images of (?P<data>.+) end on (?P<end>{_DAY}) \(in the copy of the Earth Engine data catalog of (?P<c>.+?)\): the '
	 rf'period asked for{_PERIOD} begins after them, so it may have no data, unless Earth Engine has added images since\.',
	 lambda m: f"Las imágenes de {_data(m['data'])} terminan el {m['end']} (en la copia del catálogo de datos de Earth Engine "
	           f"del {m['c']}): el periodo pedido{_season(m['s'])}, del {m['a']} al {m['b']}, empieza después de ellas, así que "
	           'puede no tener datos, salvo que Earth Engine haya añadido imágenes desde entonces.'),
	(rf'The images of (?P<data>.+) start on (?P<d>{_DAY}): the period asked for{_PERIOD} begins on (?P<x>{_DAY}), so its first '
	 r'(?:(?P<n>\d+) )?(?P<u>\w+) (?:has|have) no data\.',
	 lambda m: f"Las imágenes de {_data(m['data'])} empiezan el {m['d']}: el periodo pedido{_season(m['s'])} empieza el "
	           f"{m['x']}, así que {_gap('first', m['n'], m['u'])}."),
	(rf'The images of (?P<data>.+) end on (?P<d>{_DAY}): the period asked for{_PERIOD} ends on (?P<x>{_DAY}), so its last '
	 r'(?:(?P<n>\d+) )?(?P<u>\w+) (?:has|have) no data\.',
	 lambda m: f"Las imágenes de {_data(m['data'])} terminan el {m['d']}: el periodo pedido{_season(m['s'])} termina el "
	           f"{m['x']}, así que {_gap('last', m['n'], m['u'])}."),
	(rf'The sum of (?P<v>.+) over (?P<steps>{_DAY} to .+?)(?P<more> and others)? has only a part of its days with data of '
	 r'(?P<data>.+), so it is lower than that of the whole step(?:(?P<out>: it is left out\.)|: do not read it as a '
	 r'decrease\.)', _part),
	(rf'The sum of (?P<v>.+) over (?P<steps>{_DAY} to .+?)(?P<more> and others)? adds only a part of its images'
	 r'(?P<some> in some (?:regions|zones))? \((?P<p>\d+%) of those of each pixel in the lowest\): the pixel filters? \((?P<f>[^)]+)\) '
	 rf'removed the others, so it is lower than the total(?:(?P<out>: it is left out\.)|: do not read it as a decrease\.){_ADVICE}',
	 _filtered_sum),
	(rf'The sum of (?P<v>.+) leaves out, on each pixel, the steps in which the pixel filters? \((?P<f>[^)]+)\) removed more '
	 rf'than (?P<p>\d+%) of the images: a pixel without enough steps left has no value\.{_ADVICE}',
	 lambda m: f"La suma de {m['v']} deja fuera, en cada píxel, los pasos en los que {_filters(m['f'])} más del "
	           f"{m['p'][:-1]} % de las imágenes: un píxel al que no le quedan pasos suficientes no tiene valor.{_ADVICE_ES}"),
	(rf'The sum of (?P<v>.+) adds only the images that the pixel filters? \((?P<f>[^)]+)\) left on each pixel, so it is lower '
	 rf'than the total where more were removed\.{_ADVICE}',
	 lambda m: f"La suma de {m['v']} solo suma las imágenes que quedan en cada píxel ({_filters(m['f'])} las demás), así que "
	           f'es menor que el total donde quitaron más.{_ADVICE_ES}'),
	(rf'The values of (?P<v>.+?) from (?P<d>{_DAY}) on are provisional: they come from (?P<new>\S+), without the gaps left by '
	 r'the clouds filled, and those before from (?P<old>\S+), with them filled, which is made once a year\. Their annual value '
	 r'may change by some (?P<p>\d+) %, .+',
	 lambda m: f"Los valores de {m['v']} desde el {m['d']} son provisionales: vienen de {m['new']}, sin rellenar los huecos que "
	           f"dejan las nubes, y los anteriores de {m['old']}, con ellos rellenos, que se hace una vez al año. Su valor "
	           f"anual puede cambiar alrededor de un {m['p']} %, y el de un mes, más: no leas ahí un cambio pequeño como real."),
	(rf'(?P<v>.+?) over (?P<steps>{_DAY} to .+?)(?P<more> and others)? has only a part of its days with data of (?P<data>.+), '
	 r'and (?:(?P<mean>the snow changes along the year: do not compare its mean with that of a whole step\.)|(?:its snow cover '
	 r'days come only from that part|(?P<melt>its snow melt-out day is that of the snow seen until then))'
	 r'(?:(?P<out>: it is left out\.)|: do not read it as a change\.))',
	 _snow_part),
	(rf'(?P<v>.+?) over (?P<steps>{_DAY} to .+?)(?P<more> and others)? has only a part of its days with data of (?P<data>.+), '
	 r'and its value comes only from that part: (?:(?P<out>it is left out)|do not compare it with that of a whole season)\.',
	 lambda m: (f"{m['v']} de {_steps(m)} solo tiene una parte de sus días con datos de {_data(m['data'])}, y su valor sale solo de "
	            f"esa parte: {'se deja fuera' if m['out'] else 'no lo compares con el de una temporada completa'}.")),
	(rf'The period has only a part of (?P<steps>{_DAY} to .+?\)), so the value of (?P<value>.+) comes only from that part: '
	 r'(?:(?P<out>(?:it is|they are) left out)|do not compare (?:it|them) with a whole season)\. '
	 r'To have (?P<them>them|it) whole, (?P<advice>.+)\.', _cut_season),
	(rf'The period has only a part of (?P<steps>{_DAY} to .+?\)), (?:and the snow changes along the year: do not compare the mean '
	 r'of (?P<mean>.+) over (?:them|it) with that of a whole step|so (?:the snow cover days of (?P<days>.+) come only from that '
	 r'part|the snow melt-out day of (?P<melt>.+) is that of the snow seen until then|'
	 r'the sum of (?P<sum>.+) is lower than that of the whole step): (?:(?P<out>(?:it is|they are) left out)|do not read '
	 r'(?:them|it) as a (?:change|decrease)))\. To have (?P<them>them|it) whole, (?P<advice>.+)\.', _cut_season),
	(rf'The period has only a part of (?:(?P<years>some years)|a year) of (?P<sum>the sum of )?(?P<v>.+) \((?P<steps>{_DAY} to .+?)'
	 r'(?P<more> and others)?\): (?:(?P<out>(?:it is|they are) left out)|do not compare (?:its value|their values) with those of whole '
	 r'years)\. Choose a period of whole years, or a season with the same months of every year\.', _cut),
	(rf'(?P<v>.+?) has one image per year, dated on its 1 January, with the value of the whole year: (?:(?P<days>{_DAY} to .+) has '
	 r'no 1 January, so it has no data\.|the value of each season is that of the whole year of its 1 January, not that of the '
	 r'season\.)', _one_a_year),
	(rf'Part of the values come from Landsat 7 after the failure of its scan line corrector on (?P<f>{_DAY}) \(quality '
	 r'(?P<q>landsat7(?:: gap)?)\): its images of (?P<days>.+) have about (?P<p>\d+) % of their pixels without data, '
	 r'.+?\)\.(?: In (?P<y>\d+) it passed about (?P<min>\d+) minutes earlier than Landsat 8, .+)?',
	 lambda m: f"Parte de los valores vienen de Landsat 7 después del fallo de su corrector de líneas (SLC) el {m['f']} "
	           f"(quality {m['q']}): sus imágenes de {m['days'].replace(' to ', ' a ')} no tienen datos en alrededor del "
	           f"{m['p']} % de sus píxeles, en franjas que se ensanchan hacia los bordes de la escena, así que un paso con "
	           'pocas imágenes puede no tener valor en esas franjas, o mostrarlas. Su reflectancia es la del ETM+, no la del '
	           'OLI (Landsat 8 y 9; Roy et al. 2016, https://doi.org/10.1016/j.rse.2015.12.024).' + (
	            f" En {m['y']} pasaba unos {m['min']} minutos antes que Landsat 8, cuando la superficie se ha calentado menos, así "
	            'que su LST es más baja.' if m['y'] else '')),
	(r'(?P<n>Some|All the) images of Landsat 5 of (?P<days>.+?) (?:may have|are left out, also) .+',
	 lambda m: ('Algunas' if m['n'] == 'Some' else 'Todas las') + f" imágenes de Landsat 5 de {m['days'].replace(' to ', ' a ').replace(' and ', ' y ')} " + (
	            'pueden tener el obturador de su calibración, como dos franjas de rayas oscuras '
	            '(https://www.usgs.gov/landsat-missions/shutter-synchronization-anomalies). Las variables de la nieve y el albedo '
	            'necesitan todas las fechas, así que solo dejan fuera las que marca el USGS (marzo a mayo de 2002) y las de '
	            '2002-04-05: toma los valores de esos días con cautela.' if m['n'] == 'Some' else
	            'se dejan fuera, también las buenas (no en las variables de la nieve ni en el albedo): en muchas sale el obturador '
	            'de su calibración, como dos franjas de rayas oscuras '
	            '(https://www.usgs.gov/landsat-missions/shutter-synchronization-anomalies). Esos días solo quedan las de Landsat 7: '
	            'un paso que los incluya tiene menos imágenes y puede tener menos datos. Mira su número de imágenes y su '
	            'cobertura.')),
	(r'The satellites of Landsat did not always pass at the same hour: the images of (?P<a>\S+) are about (?P<min>\d+) minutes '
	 r'earlier than those of (?P<b>\S+) \(the orbit of Landsat (?P<sat>\d) .+?\)\. .+? so part of the change(?:, a false (?P<what>warming|cooling) over the years,)? '
	 r'comes from the hour, .+',
	 lambda m: f"Los satélites Landsat no han pasado siempre a la misma hora: las imágenes de {m['a']} son unos {m['min']} minutos más "
	           f"tempranas que las de {m['b']} (la órbita de Landsat {'5 derivó' if m['sat'] == '5' else '7 deriva desde 2017'}). La "
	           'superficie se calienta a lo largo de la mañana, varios grados por hora en verano, así que parte del cambio'
	           + (f", un {'calentamiento' if m['what'] == 'warming' else 'enfriamiento'} falso con los años," if m['what'] else '')
	           + ' viene de la hora, no de la superficie. '
	           'Compáralo con el cambio de una zona de control cercana con la misma cubierta (el suelo desnudo se calienta más '
	           f"rápido que la vegetación), {'o usa los años desde 2013, solo con Landsat 8 y 9' if m['sat'] == '5' else 'o deja fuera las imágenes de Landsat 7 posteriores a 2019'}."),
	(r'The LST does not take the images of Landsat 7 after (?P<d>\S+) \(quality landsat7: fill\): .+',
	 lambda m: f"La LST no toma las imágenes de Landsat 7 posteriores al {m['d']} (quality landsat7: fill): desde entonces pasa cada año más "
	           'temprano, cuando la superficie se ha calentado menos, así que añadirían un enfriamiento falso.'),
	(r'The steps of Landsat 8 and 9 of (?P<v>.+) have data on (?P<now>\d+)% of (?P<r>.+) on average, and those of Landsat 5 and 7 '
	 r'on (?P<old>\d+)%(?: \(and less also in (?P<n>\d+) more (?P<what>region|zone)s?\))?\. The aerosols filter, on, may be the cause: .+ without it: '
	 rf'{_HOW_OFF}\.',
	 lambda m: f"Los pasos de Landsat 8 y 9 de {m['v']} tienen datos en el {m['now']} % de {m['r']} de media, y los de Landsat 5 y 7, "
	           f"en el {m['old']} %" + (f" (y también en menos en {m['n']} {'zonas' if m['what'] == 'zone' else 'regiones'} más)" if m['n'] else '') + '. La causa puede ser el '
	           'filtro de aerosoles, que está activado: solo lo tienen Landsat 8 y 9, y también quita algunas cubiertas (invernaderos, '
	           'salinas, agua, laderas en sombra), así que parte de un cambio entre ambos puede venir de los píxeles perdidos. Mira '
	           f'si el resultado se mantiene sin él: {_how_off(m)}.'),
	(r'(?P<name>.+?) is not harmonized between Landsat 5 and 7 .+ not from the surface\. (?:It cannot be harmonized: '
	 r'(?P<why>.+)\.|Its harmonization, on by default, is off \(quality harmonize: false\)\.)', _harmonized),
	(r'The orbit of (?P<sat>\w+) drifts since (?P<since>\d+), so MODIS sees the surface (?P<how>earlier|later) each year: about '
	 r'(?P<now>\S+) local solar time in the summer of 2026, instead of (?P<before>\S+) until (?P<last>\d+)(?P<why>.*?)\. Part of '
	 r'a change that reaches (?P<year>\d+) comes from the hour, .+ The hour is in the band (?P<band>\S+) of (?P<col>\S+) '
	 r'\(band_scale 0\.1\)\. .+', _drift),
	(r'The orbit of (?P<sat>\w+) drifts since (?P<since>\d+), so MODIS sees the clouds (?P<how>earlier|later) each year: about '
	 r'(?P<now>\S+) local solar time in the summer of 2026, instead of (?P<before>\S+) until (?P<last>\d+)\. Clouds have .+ a change '
	 r'that reaches (?P<year>\d+) can come from the hour, .+ compare it with (?P<other>\w+) \((?P<product>\w+), until '
	 r'(?P<until>\d+)\), which .+', _clouds_drift),
	(r'(?P<v>.+?) of (?P<s>.+?) may cover a sea only in part: .+ For the whole of a sea, use (?P<m>.+)\.',
	 lambda m: f"{m['v']} de {m['s']} puede cubrir solo una parte de un mar: sus imágenes son de la tierra y de las aguas costeras (las de "
	           'Sentinel-2, hasta 20 km de la costa, pero todo el Mediterráneo y los mares cerrados). Mira la cobertura del resultado. '
	           f"Para un mar entero, usa {m['m']}."),
	(r'(?P<v>.+?) of (?P<s>.+?) is calibrated only for the small high-mountain lakes of Sierra Nevada \(Spain\): .+',
	 lambda m: f"{m['v']} de {m['s']} solo está calibrada para las pequeñas lagunas de alta montaña de Sierra Nevada (España): en "
	           'otros sitios sus valores no son clorofila. En mar abierto, usa Chl-a (Modis); en otros lagos, embalses y lagunas, '
	           'NDCI (Sentinel-2), un índice y no una concentración.'),
	(r'(?P<v>.+?) of (?P<s>.+?) is made for the open sea: .+ within about (?P<km>\d+) km of the land .+',
	 lambda m: f"{m['v']} de {m['s']} está hecha para el mar abierto: en lagos, lagunas costeras y aguas a menos de unos {m['km']} km de "
	           'la tierra sus valores no son fiables (sus píxeles de 4,6 km mezclan agua y tierra, y los sedimentos, la materia orgánica '
	           'disuelta y el fondo pueden pasar por clorofila). En aguas turbias o productivas, el NDCI (Sentinel-2, desde 2017) es una alternativa: un '
	           'índice, no una concentración, que un fondo somero también cambia.'),
	(r'The difference between two maps of (?P<map>.+?) mixes changes on the ground with changes of method and corrections of the maps\. '
	 r'(?P<said>.+?)\.(?: (?P<more>\d+) more regions? in the table of the pairs of maps \(by_pair\)\.)?(?P<spain> In Spain, the map of 2006 .+?)? Do not read it as a rate of change: .+',
	 _landcover_method),
	(r'Over a region with water and land, the (?P<stat>mean|median) NDWI depends on both: .+',
	 lambda m: f"En una región con agua y tierra, la {'media' if m['stat'] == 'mean' else 'mediana'} del NDWI depende de las dos: "
	           'también cambia con la tierra que rodea el agua, así que no dice cuánta agua hay. Para las hectáreas de agua abierta de un '
	           'embalse o un lago en cada periodo, usa la superficie por clase (Area by class, area_by_class; línea de comandos: areas) '
	           'con el corte 0 (agua: un NDWI de 0 o más). El agua turbia o muy somera y los cultivos inundados pueden quedar por debajo '
	           'de 0: para los arrozales, usa el LSWI en las semanas de la inundación, sin el filtro de agua, junto con el NDVI, porque '
	           'la vegetación verde también tiene un LSWI alto.'),
	(r'(?:About (?P<p>\d+) % of the region is not water .+?, and|It could not be checked whether the region has land, and) the (?P<v>\S+) counts '
	 r'it: .+',
	 lambda m: (f"Alrededor del {m['p']} % de la región no es agua (un NDWI medio de Sentinel-2 por debajo de 0 en el periodo), y el "
	            f"{m['v']} lo cuenta" if m['p'] else f"No se ha podido comprobar si la región tiene tierra, y el {m['v']} la cuenta")
	           + ': en tierra sus valores no son de la clorofila del agua, y pueden cambiar qué año es el más alto o el más bajo. Quédate '
	             'solo con el agua con la condición where NDWI (Sentinel-2) >= 0, [{"variable": "NDWI", "sensor": "Sentinel-2", "min": 0}], '
	             'una sola máscara para todo el periodo, o da el contorno del agua.'),
	(r'About (?P<p>\d+) % of the region is land that the tide can cover .+',
	 lambda m: f"Alrededor del {m['p']} % de la región es tierra que la marea puede cubrir (llanos intermareales, marismas y manglares del mapa "
	           'de Murray et al. 2022). Sentinel-2 y Landsat pasan siempre a una hora parecida, así que la marea de sus imágenes da una vuelta cada 14,8 '
	           'días, y cada año o paso tiene las mareas que pillaron sus imágenes despejadas: parte de un cambio puede ser del agua y no de la '
	           'vegetación. La mediana y el percentil 90 no lo corrigen. En una serie o una tabla de tendencias anual con la métrica mean, la '
	           'opción tide m2 estima ese ciclo y lo quita; si no, mira la serie diaria. Donde apenas hay marea (casi todo el Mediterráneo, '
	           'tierras detrás de un dique), no hagas caso de este aviso.'),
	(r'(?:.+: the tide was not taken out of the yearly values: |Years without a value, with fewer than ).+', lambda m: tides.warning_es(m.string)),
	(r'(?P<v>.+?) of (?P<s>.+?) has no data over the open sea: .+ Over a sea, use (?P<m>.+)\.',
	 lambda m: f"{m['v']} de {m['s']} no tiene datos sobre el mar abierto: sus datos son de la tierra (Sentinel-2 y Landsat solo "
	           f"ven las aguas costeras). Sobre un mar, usa {m['m']}."),
	# monitoreo.timeseries and monitoreo.classes: the pixels with data
	(r'Fewer than (?P<n>\d+) pixels of (?P<data>.+?) \(of about (?P<km>\S+) km\) in: (?P<named>.+)\. The values are those of a '
	 r'few big pixels, .+?\(e\.g\. (?P<e>.+?)\): .+', _few),
	(r'(?P<n>\d+) of the (?P<of>\d+) steps with images have no data, or data on few pixels of the region '
	 r'\((?P<days>[^)]*)\)\. The cloud mask of the aerosols of MODIS .+ \((?P<id>\S+), band (?P<b>\w+), .+\)',
	 lambda m: f"{m['n']} de los {m['of']} pasos con imágenes no tienen datos, o los tienen en pocos píxeles de la "
	           f"región ({m['days']}). La máscara de nubes de los aerosoles de MODIS puede tomar por nube el polvo o el humo "
	           'densos, así que ahí puede faltar un episodio, y las medias y los máximos pueden ser demasiado bajos. Compara '
	           f"esas fechas con el polvo del reanálisis MERRA-2 ({m['id']}, banda {m['b']}, en píxeles de unos 55 km)"),
	(r'Only a part of the area has data in: (?P<names>.+?)(?P<more> and others)?\. The hectares are those .+', _coverage),
	# monitoreo.anomalies and monitoreo.trends
	(r'the reference has (?P<n>\d+) years \(fewer than (?P<m>\d+)\): the mean and the standard deviation of each day .+',
	 r'la referencia tiene \g<n> años (menos de \g<m>): la media y la desviación típica de cada día son inseguras, y |z| llega al '
	 'umbral más a menudo que sin cambio'),
	(r'the reference has (?P<n>\d+) values of some part of the year \(fewer than (?P<m>\d+) years\): .+ about (?P<p>\d+) % of '
	 r'the steps outside it reach \|z\| >= (?P<t>\S+) without any change \((?P<q>\d+) % with many years\); .+',
	 r'la referencia tiene \g<n> valores de alguna parte del año (menos de \g<m> años): su media y su desviación típica son '
	 r'inseguras, así que alrededor del \g<p> % de los pasos fuera de ella llegan a |z| >= \g<t> sin ningún cambio (\g<q> % con '
	 'muchos años); mira p_value, y da una referencia más larga si puedes'),
	(r'the steps inside the reference \((?P<ref>[^)]+)\) are part of their own mean and standard deviation: with (?P<n>\d+) '
	 r'years their \|z\| cannot exceed (?P<bound>\d+\.\d+)(?: \((?P<top>\S+) with (?P<ty>\d+) years\))?(?:, below the threshold '
	 r'(?P<t1>\S+), so that none of them can be anomalous|, below the threshold (?P<t2>\S+), so that those of the parts of the '
	 r'year with few years cannot be anomalous)?; their p_value leaves .+', _reference),
	(r'the (?P<tests>seasonal|regional|seasonal and the regional) Kendall tests? (?:has|have) (?P<y>\d+) years \(fewer than '
	 r'(?P<min>\d+)\): .+', _tests),
	(r'the (?:trends of the regions|homogeneity test|regions|parts of the year) .+?; ' + _REGIONS + '.+', _each),
	(r'(?P<tests>the (?:regions|parts of the year) do not share the trend that the .+ Kendall test combines.*?): the homogeneity '
	 r'test .+', _differ),
	(r'(?:the trends of the regions differ(?P<yes>(?: \(.+?; \d+ of \d+ tests\))?): that of their yearly difference is significant'
	 r'|the trends of the regions may differ(?P<maybe>(?: \(.+?; \d+ of \d+ tests\))?): that of their yearly difference is significant, but it '
	 r'does not hold when each year depends on the one before'
	 r'|the homogeneity test of van Belle and Hughes finds that the regions do not share the trend(?P<no>(?: \(.+?; \d+ of \d+ tests\))?), but '
	 r'the trend of their yearly difference is not significant)(?: \((?P<p>' + _P + r')(?:; with MK-AR1, (?P<a>' + _P + r'))?\))?'
	 r'(?:, so the common trend .+|\. Take it as .+|: a difference of their slopes .+)', _regions),
	(r'small zones \(under (?P<least>\S+) % of the area of the zones or under (?P<px>\d+) pixels of their map\)(?:, left out of .+? of the '
	 r'table)?: (?P<names>.+? %\)(?:; and \d+ more)?)\. (?:(?P<all>They are compared .+)|Each zone more .+? stricter(?P<option>\. To .+)?)', _small),
	(r'the trend changes within the period \(p_change < (?P<a>[^)]+)\): (?P<said>.+?)(?:; and (?P<more>\d+) more)?\. The slope of the whole '
	 r'period does not say .+? nothing changes(?:\. About (?P<k>\d+) of the (?P<n>\d+) trends tested .+)?', _change),
	(r'(?=.)(?:the sign of the slope depends on how the images of each year are summarized(?: \(in (?P<s>\d+) of (?P<sn>\d+) trends\))?: (?P<sign>.+?)\. '
	 r'A slope with p >= (?P<b>\S+) is not a trend .+? each day)?(?:\. )?(?:[Tt]he trend is significant \(p < (?P<a>[^)]+)\) with only one of the two '
	 r'summaries of the images .+? of sign(?: \(in (?P<k>\d+) of (?P<kn>\d+) trends\))?: (?P<near>.+?)\. This is weak .+ p-value)?',
	 _summaries),
	(r'it could not be checked whether the trend depends on the metric: the (?P<m>\S+) of each year could not be computed \((?P<e>.+)\)',
	 lambda m: f"no se pudo comprobar si la tendencia depende de la métrica: no se pudo calcular la {'media' if m['m'] == 'mean' else 'mediana'} de cada año ({m['e']})"),
	(r'(?:(?:(?P<only>the only significant trend)(?: \((?P<name>.+?)\))?|(?P<k>\d+) of the (?P<n>\d+) significant trends(?: \((?P<names>.+?)\))?) (?:is|are) not significant with MK-AR1 \(p_ar1 >= (?P<a>[^)]+)\), which '
	 r'.+?: (?P<t>\S+) may see .+? before ruling it out)?(?:; )?(?:the years of (?P<h>\d+) significant trends?(?: \((?P<high>.+)\))? depend much on the one '
	 r'before \(phi above (?P<f>[^),]+), estimated from few years\): .+)?', _depend),
	(r'(?:the only significant difference|(?P<k>\d+) of the (?P<n>\d+) significant differences) between the trends of the zones (?:does|do) not resist MK-AR1 \(p_ar1_adjusted >= (?P<a>[^)]+)\), .+',
	 lambda m: ((f"{m['k']} de las {m['n']} diferencias significativas" if m['k'] else 'la única diferencia significativa')
	            + f" entre las tendencias de las zonas no resiste{'n' if (m['k'] or '1') != '1' else ''} MK-AR1 "
	            f"(p_ar1_adjusted >= {_comma(m['a'])}), que tiene en cuenta que cada año depende del anterior")),
	(r'(?P<tests>the common trend of the (?:seasonal|regional) Kendall test.*? (?:is|are)) not significant when each year .+?\(p_ar1 >= (?P<a>[^)]+)\): .+',
	 _depend_common),
	(r'(?P<t>Hamed-Rao|TFPW) finds more false trends than Mann-Kendall .+ of (?P<y>\d+) years .+ \(phi (?P<f>\S+)\), (?P<p>\d+) % instead of 5 % '
	 r'\(Mann-Kendall (?P<mk>\d+) %, MK-AR1 (?P<a>\d+) %\)\. Better test mk-ar1',
	 lambda m: (f"{m['t']} encuentra más tendencias falsas que Mann-Kendall en series tan cortas como las de los satélites: en simulaciones de "
	            f"{m['y']} años que dependen del anterior (phi {_comma(m['f'])}), un {m['p']} % en vez de un 5 % (Mann-Kendall, un {m['mk']} %; MK-AR1, un "
	            f"{m['a']} %). Mejor la prueba mk-ar1")),
	# the control ring, the recovery and the placebos
	(r'the pixels of the control ring differ from those of the affected area in (?P<k>.+): an \|SMD\| above (?P<lim>\S+) is an '
	 r'imbalance .+', _balance),
	(r'(?P<p>\d+) % of the pixels of the affected area are in strata of elevation and aspect without pixels in the control '
	 r'ring, .+',
	 r'el \g<p> % de los píxeles de la zona afectada están en estratos de elevación y orientación sin píxeles en el anillo de '
	 'control, y quedan fuera de la comparación: ensancha el anillo (width), o da estratos con un elevation_step mayor o menos '
	 'aspect_classes'),
	(r'the strata keep (?P<k>\d+) pixels of 30 m of the control ring \(fewer than (?P<n>\d+)\): .+',
	 r'los estratos conservan \g<k> píxeles de 30 m del anillo de control (menos de \g<n>): su serie es ruidosa; ensancha el '
	 'anillo, o da estratos con un elevation_step mayor o menos aspect_classes'),
	(r'the control ring was matched by strata .+ were computed at (?P<s>\S+) m: .+ SMD at 30 m; (?:give a scale of 30 m .+|'
	 r'widen the ring .+ the data are of (?P<n>\S+) m)', _strata),
	(r'the control ring \((?P<w>\S+) m wide, (?P<g>\S+) m from the affected area\) has (?:no pixel|(?P<k>\d+) pixels?) of '
	 r'(?P<s>\S+) m .+?; (?:give a wider ring, e\.g\. gap (?P<g2>\S+) and width (?P<w2>\S+) \(about (?P<k2>\d+) pixels\)|'
	 r'no ring of up to (?P<top>\S+) m .+|(?P<u>a wider ring with enough .+))', _pixels),
	(r'the control ring has (?P<n>\d+) pixels with an impact \(fewer than (?P<m>\d+)\): .+',
	 r'el anillo de control tiene \g<n> píxeles con impacto (menos de \g<m>): muy pocos para su distribución sin la '
	 'perturbación, así que beyond_null no tiene valores; da un anillo más ancho'),
	(r'the search of the other fires in EFFIS only has the burnt areas since (?P<y>\d+): .+',
	 r'la búsqueda de los otros incendios en EFFIS solo tiene las áreas quemadas desde \g<y>: no se han buscado los incendios '
	 'anteriores dentro del anillo de control; compruébalos en otra fuente'),
	(r'The burn severity has no data in a part of: (?P<r>.+), in one of the two periods or in both: (?:the pixel filters? \((?P<f>[^)]+)\) removed '
	 r'every image there, or )?(?P<l>the images of Landsat 7 have stripes without data, or )?there is no image\. (?P<w>.+?) are those of the rest, '
	 r'.+? burnt there\. (?P<z>Where .+? burnt\. )?Longer periods, .+', _burn_no_data),
	(r'EFFIS only has burnt areas since (?P<y>\d+): the earlier years .+',
	 r'EFFIS solo tiene áreas quemadas desde \g<y>: los años anteriores no se han buscado; búscalos en otra fuente (p. ej. el '
	 'inventario regional o nacional de incendios)'),
	(r'EFFIS did not answer for the years before (?P<y>\d+) \((?P<e>.*)\): .+',
	 r'EFFIS no ha contestado para los años anteriores a \g<y> (\g<e>): solo se han buscado las áreas quemadas desde \g<y>; '
	 'prueba más tarde'),
	(r'EFFIS did not give the perimeters of the other fires \((?P<e>.*)\): .+',
	 r'EFFIS no ha dado los perímetros de los otros incendios (\g<e>): no se han excluido del anillo de control'),
	(r'the gap of the control ring \((?P<g>\S+) m\) is smaller than the pixel \((?P<s>\S+) m\): .+',
	 r'la separación del anillo de control (\g<g> m) es menor que el píxel (\g<s> m): los píxeles del borde mezclan terreno de '
	 r'la zona afectada y del control, lo que acerca sus series; da una separación (gap) de \g<s> m o más'),
	(r'(?P<n>\d+) other fires? of EFFIS of (?P<t>the period|any year) (?P<w>left out of|inside) the control ring: (?P<f>.+?)(?:; the control has '
	 r'.+?; leave them out (?P<too>too, )?with .*?(?P<ids>\{.+\}))?', _fires),
	(r'EFFIS did not answer \((?P<e>.*)\): .+',
	 r'EFFIS no ha contestado (\g<e>): no se sabe si hay otros incendios dentro del anillo de control, y no se ha buscado ninguno para excluirlo; búscalos con '
	 'find_burnt_areas'),
	(r'the control (?P<c>.+?) did not follow the affected area (?P<a>.+?): (?P<problems>their .+), so that the difference '
	 r'affected - control .+', _pre_fit),
	(r'the series of (?P<a>.+?) has (?P<x>\d+) % of gaps and that of its control (?P<c>.+?) (?P<y>\d+) %: .+ rest \((?P<u>\d+) %\) '
	 r'by interpolation; .+',
	 r'la serie de \g<a> tiene un \g<x> % de huecos y la de su control \g<c> un \g<y> %: su diferencia usa solo los pasos con valor '
	 r'en las dos, y rellena el resto (\g<u> %) por interpolación; unos huecos tan distintos (nieve, nubes, un min_coverage al que '
	 'una zona no llega) hacen del control una referencia débil de las mismas fechas'),
	(r'the control (?P<c>.+?) changed too, in the direction of the affected area \(impact (?P<i>.+?); the mean of its first '
	 r'year changed (?P<s>\d+) % as much as that of the affected area; one-sided p (?P<p>\S+) against its (?P<n>\d+) reference years\): .+?(?P<b>and beyond_null .+)?', _changed),
	(rf'the reference starts before the period \((?P<a>{_DAY})\), so the series starts on (?P<b>{_DAY}): .+',
	 r'la referencia empieza antes que el periodo (\g<a>), así que la serie empieza el \g<b>: sus pasos y episodios anteriores al '
	 'periodo también están en el resultado (in_reference dice qué pasos son de la referencia)'),
	(r'only (?P<n>\d+) null events in (?P<s>.+): the p-value of its impact \((?P<i>[^)]+)\) among them is (?P<p>\S+), and cannot '
	 r'go below (?P<min>\S+); .+',
	 r'solo \g<n> eventos nulos en \g<s>: el valor p de su impacto (\g<i>) entre ellos es \g<p>, y no puede bajar de \g<min>; '
	 'una serie más larga antes del evento da más'),
	(r'the impact of (?P<s>.+) \((?P<i>[^()]+)\) is within those of (?P<n>\d+) null events on the same day of the years before '
	 r'\(p (?P<p>\S+)\): .+',
	 r'el impacto de \g<s> (\g<i>) está dentro de los de \g<n> eventos nulos en el mismo día de los años anteriores '
	 r'(p \g<p>): su severidad y sus tiempos de recuperación no se distinguen de los de un año sin ninguna perturbación'),
	(r'no null event fits before the event: the series needs more than (?P<n>\S+) years before the event of the year before it',
	 r'no cabe ningún evento nulo antes del evento: la serie necesita más de \g<n> años antes del evento del año anterior'),
	(r'a reference of (?P<n>\S+) years?: the interval median ± MAD .+ a (?P<w>pixel|series) without .+ only about (?P<p>\d+) % of '
	 r'the years \((?P<q>\d+) % with 20\), .+?(?P<r>, and ring to .+)?', _short),
	(r'a reference of (?P<n>\S+) years?: fewer than (?P<l>\d+) cannot tell .+',
	 lambda m: f"una referencia de {m['n']} año{'' if m['n'] == '1' else 's'}: menos de {m['l']} no dicen cuánto varían los años, "
	           'así que impact_mad, RRT y la parte recuperada quedan vacíos; da reference_years 5 o más si las imágenes lo permiten'),
	(r'(?P<y>none of the \d+ reference years has|only \d+ of the \d+ reference years ha(?:s|ve)|the reference year has no) data'
	 r'(?: \((?P<pair>.+? - .+?)\))?(?P<both> in both the affected area and its control)? \((?:(?P<low>\d+) left out for (?:its|their) '
	 r'coverage)?(?:, )?(?:(?P<rest>\d+) without enough images)?\): .+?(?P<few> With fewer than \d+, .+| The MAD .+| The interval .+)', _reference_years),
	(r'the MAD of the reference of (?P<w>the difference|the affected area)(?: \((?P<pair>.+)\))? is 0 .+',
	 lambda m: f"la MAD de la referencia de {'la diferencia' if m['w'] == 'the difference' else 'la zona afectada'}"
	           f"{' (' + m['pair'] + ')' if m['pair'] else ''} es 0 (la mitad de sus valores o más son iguales): impact_mad, RRT y la "
	           'parte recuperada quedan vacíos; da más reference_years'),
	(r'(?P<p>\d+) % of the pixels with an impact have data in fewer than (?P<n>\d+) reference years \(band n_reference\), .+',
	 r'el \g<p> % de los píxeles con un impacto tienen datos en menos de \g<n> años de la referencia (banda n_reference), o una '
	 'MAD de 0: impact_mad, RRT_years y recovered_pct no tienen valor ahí, lo que no significa que no se hayan recuperado, y la '
	 'parte recuperada del resumen los deja fuera; da más reference_years'),
	(r'a reference of (?P<n>\S+) years?: its values are many, .+?(?P<r>, and placebo .+)?',
	 lambda m: f"una referencia de {m['n']} año{'' if m['n'] == '1' else 's'}: sus valores son muchos, pero de tan pocos años "
	           'que apenas tienen la variabilidad entre ellos (una sequía, un año lluvioso), así que el intervalo mediana ± MAD '
	           'es inseguro, y con él impact_mad, RRT y la parte recuperada; da reference_years 5 o más si las imágenes lo '
	           'permiten' + (', y placebo para comparar el impacto con los de los años sin la perturbación' if m['r'] else '')),
	# monitoreo.assistant.pixels_warning: two areas computed with pixels of another size
	(r'these values are of pixels of (?P<a>\S+) m, and those of the same computation over (?P<n>.+), of (?P<b>\S+) m \(the pixel '
	 r'depends on .+',
	 r'estos valores son de píxeles de \g<a> m, y los del mismo cálculo en \g<n>, de \g<b> m (el píxel depende del tamaño de la '
	 'zona): para comparar las dos zonas, pídelas juntas o con el mismo tamaño de píxel'),
	# monitoreo.assistant.unfinished: the last year of the anomalies has not ended
	(r'the last year, from (?P<a>\S+), is not whole: it has data up to (?P<b>\S+) at most and is compared with whole (?:seasons|years), .+',
	 r'el último año, desde \g<a>, no está completo: tiene datos como mucho hasta \g<b> y se compara con años (o temporadas) completos, '
	 'así que su z puede ser solo la de sus primeros meses: no la tomes por una recuperación ni por una nueva caída'),
	# monitoreo.assistant.early_end: an open period that stops before its last complete season
	(r'this result ends on (?P<a>\S+), but its data reach the last complete (?:season|year), which ended on (?P<b>\S+): the years after '
	 r'(?P<c>\S+) are not in it',
	 r'este resultado termina el \g<a>, pero sus datos llegan hasta el último año (o temporada) completo, que acabó el \g<b>: los años '
	 r'posteriores al \g<c> no están en él'),
	# monitoreo.assistant_calls: what the result has different from the call that failed, and the elevation that only the model chose
	(r'the first attempt at this computation was too large for Earth Engine, so this result is computed differently: (?P<what>.+)',
	 lambda m: 'el primer intento de este cálculo era demasiado grande para Earth Engine, así que este resultado se ha calculado de otra forma: '
	           + '; '.join(_apply(_CHANGED, w) or w for w in m['what'].split('; '))),
	(r'this result has only the land (?:between (?P<a>\S+) and (?P<b>\S+) m|above (?P<low>\S+) m|below (?P<high>\S+) m), a limit that the '
	 r'assistant chose, .+',
	 lambda m: 'este resultado solo tiene el terreno ' + (f"entre {m['a']} y {m['b']} m" if m['a'] else f"por encima de {m['low']} m" if m['low']
	           else f"por debajo de {m['high']} m") + ', un límite que ha elegido el asistente, no tú: pide la zona entera, o sus franjas de '
	           'altitud, para ver qué pasa en el resto'),
	# monitoreo.assistant.greenness_warning: the recovery of a forest with an index of the green cover
	(r'the (?P<i>\S+) measures the green cover, and after a fire or a felling it often returns .+',
	 r'el \g<i> mide la cubierta verde, y tras un incendio o una corta suele volver con la hierba, los helechos o los matorrales años antes que '
	 'los árboles: para la recuperación de un bosque o un matorral mira también el NBR, que depende además de la humedad y la estructura del '
	 'dosel (Hislop et al. 2018, https://doi.org/10.3390/rs10030460)'),
	# LandTrendr and the sample of the accuracy
	(r'LandTrendr on (?P<n>\d+) years: .+ fewer than (?P<m>\d+) its F test .+',
	 r'LandTrendr con \g<n> años: se diseñó y se probó con series de 20 años o más, y con menos de \g<m> su prueba F rechaza muchos '
	 'modelos con un vértice (los píxeles sin vértice no tienen cambio); da un periodo más largo si las imágenes lo permiten, o un '
	 'pval_threshold de 0.1'),
	(r'(?P<p>\d+) % of the pixels have no vertex in the model of LandTrendr .+ \(pval_threshold (?P<v>\S+)\) or its slowest '
	 r'recovery allowed \(recovery_threshold (?P<r>\S+): (?P<y>\S+) years at least\) .+',
	 r'el \g<p> % de los píxeles no tienen ningún vértice en el modelo de LandTrendr (una recta en todo el periodo, no una ruptura), '
	 r'así que no tienen cambio: su prueba F (pval_threshold \g<v>) o la recuperación más lenta permitida (recovery_threshold \g<r>: '
	 r'\g<y> años al menos) rechazaron todos los modelos con un vértice; con una recuperación rápida (un matorral después de un '
	 'incendio) da recovery_threshold 1, con pocos años pval_threshold 0.1, y mira la banda n_segments'),
	(r'(?P<a>\S+(?: \S+)?) without min_magnitude: the change of a pixel may be a small one, .+',
	 r'\g<a> sin min_magnitude: el cambio de un píxel puede ser uno pequeño, de su ruido, en lugar del que importa; da el '
	 'menor cambio que quieres conservar (positivo, en la unidad de la variable)'),
	(r'the year of the change of (?P<n>\d+) pixels \((?P<p>\d+) %\) is not known: .+ \(most: (?P<y>.+?)\); .+?(?P<u>, or before .+)?',
	 lambda m: m.expand(r'no se sabe el año del cambio de \g<n> píxeles (\g<p> %): no tienen ningún valor en algunos años antes de que se vea (la '
	 r'mayoría: \g<y>); su cambio empezó en uno de esos años (de la banda year a la banda year_latest)') + (', o antes donde no se vio su inicio' if m['u'] else '')),
	(r'the start of the change was not seen on (?P<p>\d+) % of the area with a change \(most dated in (?P<y>.+?)\): .+ come from a '
	 r'(?P<w>low|high) first year: .+?(?:, or change_years \[(?P<a>\d+), (?P<b>\d+)\], .+)?',
	 lambda m: f"no se vio el inicio del cambio en el {m['p']} % de la superficie con cambio (la mayoría, con fecha de {m['y']}): "
	           'empieza en el primer año con datos, donde LandTrendr siempre pone un vértice. Puede ser más antiguo, o venir de un '
	           f"primer año {'bajo' if m['w'] == 'low' else 'alto'}: no leas ese año como la fecha del cambio. Da un inicio "
	           'anterior, si hay imágenes' + (f", o change_years [{m['a']}, {m['b']}], los cambios cuyo inicio se vio" if m['a'] else '')),
	(r'the classes (?P<k>.+) have fewer than (?P<n>\S+) points \(Olofsson et al\. 2014, section 5\.1\.2\): .+', _sample),
	# monitoreo.services.quota_warning
	(r'The shared account of MonitorEO has spent the noncommercial compute quota .+ use your own Google Cloud project registered '
	 r'in Earth Engine \((?P<u>\S+)\); .+?(?P<switch> In the assistant: .+)?',
	 lambda m: 'La cuenta compartida de MonitorEO ha gastado por ahora la cuota de cálculo no comercial de su proyecto de Earth '
	           'Engine, y Earth Engine lo ha puesto en modo restringido: los cálculos van lentos (menos a la vez) y pueden fallar '
	           'por demasiadas peticiones (HTTP 429). Para calcular sin esperas, usa tu propio proyecto de Google Cloud registrado '
	           f"en Earth Engine ({m['u']})." + (' En el asistente: pulsa «Usar mi cuenta de Google» y elige tu proyecto de '
	                                            'Google Cloud en Ajustes.' if m['switch'] else '')),
	# monitoreo.classes.cut_text: the classes of the steps that are not whole
	(r'The areas by class of (?P<steps>.+?) are those of a part of the step only .+', _cut_areas),
	# monitoreo.trends.nothing_text: a map without any significant pixel
	(r'No pixel has a significant (?P<w>trend|difference) \((?P<asked>.+?)\), of (?P<m>\d+) pixels with a p-value'
	 r'(?P<s> under random points of the region)?: the map is empty(?P<n>, or nearly)?\. (?:The smallest p-value is about '
	 r'(?P<p>\S+)\. )?(?:The smallest q that keeps pixels is (?P<q>\S+), a map in which up to (?P<f>\S+) % of the pixels '
	 r'kept are expected to be false|No q below 1 keeps any pixel)\. A threshold chosen .+', _nothing),
	(r'Your Earth Engine project (?P<p>\S+) has exceeded its noncommercial compute quota, .+ see (?P<u>\S+)\. For more quota, raise '
	 r'the tier of the project: (?P<v>\S+)',
	 r'Tu proyecto de Earth Engine \g<p> ha superado su cuota de cálculo no comercial, y Earth Engine lo ha puesto en modo '
	 r'restringido: los cálculos van lentos (menos a la vez) y pueden fallar por demasiadas peticiones (HTTP 429); mira \g<u>. Para '
	 r'más cuota, sube el nivel del proyecto: \g<v>'),
]


def _apply(rules, text):
	for pattern, to in rules:
		m = re.fullmatch(pattern, text, re.S)
		if m:
			return to(m) if callable(to) else m.expand(to)
	return None


# the parts of the warning of monitoreo.assistant_calls.changed_text
_STEPS_CHANGED = {'annual': 'anual', 'monthly': 'mensual', '16-day': 'de 16 días', 'daily': 'diario'}
_CHANGED = [
	(r'without the topographic correction', 'sin la corrección topográfica'),
	(r'with the topographic correction', 'con la corrección topográfica'),
	(r'over another area', 'en otra zona'),
	(r'with other pixel filters', 'con otros filtros de píxel'),
	(r'from (\S+) to (\S+) instead of from (\S+) to (\S+)', r'del \1 al \2 en lugar del \3 al \4'),
	(r'in the season (\S+) to (\S+)', r'en la temporada del \1 al \2'),
	(r'in the whole year, without a season', 'en todo el año, sin temporada'),
	(r'with the step (\S+) instead of (\S+)', lambda m: f'con el paso {_STEPS_CHANGED.get(m[1], m[1])} en lugar del {_STEPS_CHANGED.get(m[2], m[2])}'),
	(r'with the sensor (.+) instead of (.+)', r'con el sensor \1 en lugar de \2'),
	(r'with other conditions on the pixels', 'con otras condiciones sobre los píxeles'),
	(r'with other zones or classes', 'con otras zonas o clases'),
	(r'with pixels of another size', 'con píxeles de otro tamaño'),
]

# the start of the warnings of a condition of where (coverage.labelled: variable.where_specs) and of a result of the page
_LABEL = re.compile(r'(where, the condition on .+?: )(.+)', re.S)


def spanish(text):
	"""The warning TEXT of a result in Spanish, or None if it has no rule (the page then shows it in English)."""
	text = str(text)
	label = _LABEL.fullmatch(text)
	if label:
		out = spanish(label[2])
		return out and 'where, la condición sobre ' + label[1][len('where, the condition on '):] + out
	out = _apply(RULES, text)
	return out and _comma(out)
