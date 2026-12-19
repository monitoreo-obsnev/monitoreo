"""The Spanish interface of the QGIS plugin (monitoreo_qgis/i18n.py): the texts of the plugin to translate, its
translations in Qt Linguist's format (monitoreo_qgis/i18n/monitoreo_es.ts, edited by hand or with Qt Linguist) and the
binary file that Qt loads (monitoreo_es.qm), without the tools of Qt (lupdate and lrelease are not in QGIS):

    python qgis/translate.py          # adds the new texts to the .ts (unfinished), marks those no longer used
                                      # (vanished), and writes the .qm of the finished translations
    python qgis/translate.py --check  # fails if a text has no translation or the .qm is not that of the .ts

The texts are the string literals of the plugin given to tr(...) (i18n.tr), to the functions that translate their
first argument (TRANSLATED: the messages of the panel, its tabs and its groups) and the labels of the lists of the
panel that combo() fills (its lists of (label, value)), in the context i18n.CONTEXT. A text made at run time (an
f-string) is not translated.
"""

import argparse
import ast
import os
import struct
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.join(HERE, 'monitoreo_qgis')
FILES = ('dock.py', 'results.py', 'plugin.py', 'sendlogs.py')
TRANSLATED = {'tr': 0, 'message': 0, 'tab': 0, 'Section': 0}  # function: the position of its text
CONTEXT = 'MonitorEO'  # i18n.CONTEXT
LANGUAGE = 'es'
TS = os.path.join(PLUGIN, 'i18n', f'monitoreo_{LANGUAGE}.ts')
QM = os.path.join(PLUGIN, 'i18n', f'monitoreo_{LANGUAGE}.qm')


def _name(func):
	return func.attr if isinstance(func, ast.Attribute) else getattr(func, 'id', None)


def _text(node):
	return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.strip() \
		else None


def _labels(node, lists):
	"""The labels of the list of (label, value) NODE (a list, a name of LISTS or a sum of them)."""
	if isinstance(node, ast.BinOp):
		return _labels(node.left, lists) + _labels(node.right, lists)
	if isinstance(node, ast.Name):
		return _labels(lists[node.id], lists) if node.id in lists else []
	if isinstance(node, (ast.List, ast.Tuple)):
		return [_text(e.elts[0]) for e in node.elts if isinstance(e, ast.Tuple) and e.elts and _text(e.elts[0])]
	return []


def texts():
	"""The texts to translate, in the order of the files of the plugin (each once)."""
	out = []
	for name in FILES:
		with open(os.path.join(PLUGIN, name), encoding='utf-8') as f:
			tree = ast.parse(f.read())
		lists = {t.id: n.value for n in tree.body if isinstance(n, ast.Assign) for t in n.targets
		         if isinstance(t, ast.Name)}
		for node in ast.walk(tree):
			if not isinstance(node, ast.Call):
				continue
			func = _name(node.func)
			if func in TRANSLATED and len(node.args) > TRANSLATED[func]:
				out.append(_text(node.args[TRANSLATED[func]]))
			elif func == 'combo' and node.args:
				out += _labels(node.args[0], lists)
	seen = set()
	return [t for t in out if t and not (t in seen or seen.add(t))]


def read_ts(path=TS):
	"""{source: (translation, finished)} of the .ts PATH (without those vanished)."""
	if not os.path.exists(path):
		return {}
	out = {}
	for m in ET.parse(path).getroot().iter('message'):
		t = m.find('translation')
		kind = t.get('type') if t is not None else 'unfinished'
		if kind in ('vanished', 'obsolete'):
			continue
		out[m.findtext('source')] = ((t.text or '') if t is not None else '', kind != 'unfinished')
	return out


def write_ts(sources, old, path=TS):
	"""The .ts with SOURCES (its translations from OLD, unfinished without one) and, vanished, those of OLD no longer
	used."""
	ts = ET.Element('TS', version='2.1', language='es_ES', sourcelanguage='en')
	context = ET.SubElement(ts, 'context')
	ET.SubElement(context, 'name').text = CONTEXT
	for source in sources + [s for s in old if s not in sources]:
		m = ET.SubElement(context, 'message')
		ET.SubElement(m, 'source').text = source
		translation, finished = old.get(source, ('', False))
		t = ET.SubElement(m, 'translation')
		t.text = translation
		if source not in sources:
			t.set('type', 'vanished')
		elif not (finished and translation):
			t.set('type', 'unfinished')
	ET.indent(ts, space='    ')
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, 'w', encoding='utf-8') as f:
		f.write('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE TS>\n')
		f.write(ET.tostring(ts, encoding='unicode'))
		f.write('\n')


def elf_hash(text):
	"""The hash of a source text in a .qm (that of QTranslator: elfHash of its UTF-8)."""
	h = 0
	for byte in text.encode('utf-8'):
		h = ((h << 4) + byte) & 0xffffffff
		g = h & 0xf0000000
		if g:
			h ^= g >> 24
		h &= ~g & 0xffffffff
	return h or 1


MAGIC = bytes([0x3C, 0xB8, 0x64, 0x18, 0xCA, 0xEF, 0x9C, 0x95, 0xCD, 0x21, 0x1C, 0xBF, 0x60, 0xA1, 0xBD, 0xDD])
TAG_END, TAG_TRANSLATION, TAG_SOURCE, TAG_CONTEXT = 1, 3, 6, 7
HASHES, MESSAGES, LANGUAGE_TAG = 0x42, 0x69, 0xa7


def qm(translations):
	"""The .qm (bytes) of TRANSLATIONS ({source: translation}), as lrelease writes it: the hashes of the sources, sorted,
	each with the offset of its message (its translation in UTF-16, its source and its context, in UTF-8)."""
	messages, hashes = b'', []
	for source in sorted(translations):
		hashes.append((elf_hash(source), len(messages)))
		target = translations[source].encode('utf-16-be')
		src, ctx = source.encode('utf-8'), CONTEXT.encode('utf-8')
		messages += (struct.pack('>BI', TAG_TRANSLATION, len(target)) + target +
		             struct.pack('>BI', TAG_SOURCE, len(src)) + src +
		             struct.pack('>BI', TAG_CONTEXT, len(ctx)) + ctx + bytes([TAG_END]))
	table = b''.join(struct.pack('>II', h, o) for h, o in sorted(hashes))
	language = 'es_ES'.encode('utf-8')
	return (MAGIC + struct.pack('>BI', LANGUAGE_TAG, len(language)) + language +
	        struct.pack('>BI', HASHES, len(table)) + table + struct.pack('>BI', MESSAGES, len(messages)) + messages)


def finished(old):
	return {s: t for s, (t, done) in old.items() if done and t}


def main(argv=None):
	parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
	parser.add_argument('--check', action='store_true', help='fail if a text has no translation or the .qm is old')
	args = parser.parse_args(argv)
	sources, old = texts(), read_ts()
	if args.check:
		missing = [s for s in sources if not old.get(s, ('', False))[1] or not old[s][0]]
		stale = not os.path.exists(QM) or open(QM, 'rb').read() != qm({s: old[s][0] for s in sources if s not in missing})
		for s in missing:
			print(f'without translation: {s!r}')
		if stale:
			print(f'{QM} is not that of {TS}: run python qgis/translate.py')
		return 1 if missing or stale else 0
	write_ts(sources, old)
	done = {s: t for s, t in finished(read_ts()).items() if s in sources}
	with open(QM, 'wb') as f:
		f.write(qm(done))
	print(f'{len(sources)} texts, {len(done)} translated: {TS}, {QM}')
	return 0


if __name__ == '__main__':
	sys.exit(main())
