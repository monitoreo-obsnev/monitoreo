"""The Spanish interface of the QGIS plugin (qgis/monitoreo_qgis/i18n.py, qgis/translate.py), without QGIS: every text
of the plugin to translate has its translation in i18n/monitoreo_es.ts, the .qm that Qt loads is that of the .ts (as
Qt reads it: the hash of each source), and tr(...) is called only with texts that can be extracted. The panel in
Spanish, built by QGIS, is checked by qgis/test_spanish_offline.py."""

import ast
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'qgis'))
import translate  # noqa: E402


def test_every_text_has_its_translation_and_the_qm_is_that_of_the_ts(capsys):
	assert translate.main(['--check']) == 0, capsys.readouterr().out
	texts = translate.texts()
	assert len(texts) > 250 and 'Trend map' in texts and 'Monthly' in texts and 'Percentile 95' in texts
	spanish = translate.read_ts()
	assert spanish['Trend map'] == ('Mapa de tendencia', True) and spanish['Monthly'] == ('Mensual', True)


def test_tr_takes_only_literal_texts():
	"""tr(...) with a text that is not a literal would not be extracted into the .ts: only literals, and the argument of
	the functions that translate their first argument (TRANSLATED: message, tab, Section) and of combo (its labels)."""
	for name in translate.FILES:
		with open(os.path.join(translate.PLUGIN, name), encoding='utf-8') as f:
			tree = ast.parse(f.read())
		for node in ast.walk(tree):
			if isinstance(node, ast.Call) and translate._name(node.func) == 'tr' and node.args:
				arg = node.args[0]
				assert isinstance(arg, ast.Constant) or isinstance(arg, ast.Name) and arg.id in ('title', 'text', 'label'), \
					(name, node.lineno, ast.unparse(node))


def test_the_qm_is_read_as_qt_reads_it():
	"""A lookup like that of QTranslator: the hash of the source in the sorted table, then its message."""
	data = translate.qm({'Trend map': 'Mapa de tendencia', 'Año ñ τ': 'Year'})
	assert data[:16] == translate.MAGIC
	sections, at = {}, 16
	while at < len(data):
		tag, length = struct.unpack('>BI', data[at:at + 5])
		sections[tag] = data[at + 5:at + 5 + length]
		at += 5 + length
	table = sections[translate.HASHES]
	pairs = [struct.unpack('>II', table[i:i + 8]) for i in range(0, len(table), 8)]
	assert pairs == sorted(pairs)
	for source, target in (('Trend map', 'Mapa de tendencia'), ('Año ñ τ', 'Year')):
		offset = dict(pairs)[translate.elf_hash(source)]
		message = sections[translate.MESSAGES][offset:]
		tag, length = struct.unpack('>BI', message[:5])
		assert tag == translate.TAG_TRANSLATION and message[5:5 + length].decode('utf-16-be') == target
	assert translate.elf_hash('') == 1 and translate.elf_hash('Trend map') != translate.elf_hash('Trend maps')


def test_without_qt_the_texts_are_those_of_the_code(monkeypatch):
	"""i18n.tr without a translator (or without Qt, as in the tests that import the plugin with empty classes)."""
	import types
	for name in ('qgis', 'qgis.PyQt', 'qgis.PyQt.QtCore'):
		monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
	sys.modules['qgis.PyQt.QtCore'].QCoreApplication = type('QCoreApplication', (), {})
	sys.modules['qgis.PyQt.QtCore'].QTranslator = type('QTranslator', (), {})
	monkeypatch.syspath_prepend(os.path.join(ROOT, 'qgis'))
	sys.modules.pop('monitoreo_qgis.i18n', None)
	from monitoreo_qgis import i18n
	assert i18n.tr('Trend map') == 'Trend map' and i18n.lang() == 'en' and i18n.qgis_language() == ''
	assert i18n.install('fr') == 'en'
	sys.modules.pop('monitoreo_qgis.i18n', None)
	sys.modules.pop('monitoreo_qgis', None)


def test_the_lists_of_the_panel_keep_their_values():
	"""combo() translates the labels of its lists, never their values (the arguments of the services)."""
	with open(os.path.join(translate.PLUGIN, 'dock.py'), encoding='utf-8') as f:
		assert 'c.addItem(tr(label), value)' in f.read()
