"""The interface of the plugin in the language of QGIS: Spanish with a locale of QGIS that starts with 'es', English
(the texts of the code) otherwise. The translations are those of Qt: i18n/monitoreo_es.ts (the source, in the
repository) and i18n/monitoreo_es.qm (built from it by qgis/translate.py, which the plugin loads), in the context
CONTEXT. install() puts the translator in the application when the plugin starts (classFactory) and remove() takes it
out when it is unloaded; tr(text) is the text in that language, or TEXT itself if it has no translation (and without
Qt, as in the tests that import the plugin with empty classes)."""

import os

from qgis.PyQt.QtCore import QCoreApplication, QTranslator

CONTEXT = 'MonitorEO'
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'i18n')
LANGUAGES = ('es',)  # those with a translation (i18n/monitoreo_<language>.qm)
LANG = 'en'  # that of the interface, after install
_translator = None


def qgis_language():
	"""The language of QGIS (its two letters, e.g. 'es'): that of its settings (Settings → Options → General →
	Override system locale), else that of the system."""
	try:
		from qgis.core import QgsApplication
		locale = QgsApplication.locale()
	except Exception:  # without QGIS
		locale = ''
	return str(locale or '')[:2].lower()


def path(language):
	return os.path.join(HERE, f'monitoreo_{language}.qm')


def install(language=None):
	"""The translator of LANGUAGE (default: that of QGIS) in the application, if the plugin has its translation;
	returns the language of the interface ('en' without it)."""
	global LANG, _translator
	remove()
	language = qgis_language() if language is None else language
	if language in LANGUAGES and os.path.exists(path(language)):
		translator = QTranslator()
		if translator.load(path(language)) and QCoreApplication.installTranslator(translator):
			_translator, LANG = translator, language
	return LANG


def remove():
	global LANG, _translator
	if _translator is not None:
		QCoreApplication.removeTranslator(_translator)
	_translator, LANG = None, 'en'


def tr(text):
	"""TEXT in the language of the interface (see install)."""
	translate = getattr(QCoreApplication, 'translate', None)
	return translate(CONTEXT, text) if translate and text else text


def lang():
	"""The language of the interface, for the texts of monitoreo that have both ('en' or 'es')."""
	return LANG
