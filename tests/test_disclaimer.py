"""The disclaimer of MonitorEO (monitoreo.about.DISCLAIMER: the data and the algorithms have errors, the statistical
tests give false positives and negatives) in every tool and in the wiki, with the same words. No Earth Engine."""

import json
import os
import re
import unicodedata

import pytest

from monitoreo import about, cli, publish, readme, report, services

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
WORDS = {'en': ('errors', 'continuous revision', 'false positives', 'false negatives'),
         'es': ('errores', 'continua revisión', 'falsos positivos', 'falsos negativos')}


def read(*path):
	with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
		return f.read()


def flat(text):
	"""TEXT without its line breaks nor the > of a quote."""
	return ' '.join(re.sub(r'^> ?', '', text, flags=re.M).split())


@pytest.mark.parametrize('lang', ['en', 'es'])
def test_the_disclaimer_in_python_and_the_command_line(lang, capsys):
	a = services.about(lang)
	assert a['disclaimer'] == about.DISCLAIMER[lang] and a['limitations'] == about.LIMITATIONS[lang]
	assert all(w in a['disclaimer'] for w in WORDS[lang])
	cli.main(['about', '--lang', lang])
	out = capsys.readouterr().out
	assert f"{about.DISCLAIMER_TITLE[lang]}: {about.DISCLAIMER[lang]}" in out and about.LIMITATIONS[lang] in out


def test_the_disclaimer_in_the_mcp_server():
	pytest.importorskip('mcp')
	from monitoreo import mcp_server
	assert about.DISCLAIMER['en'] in mcp_server.INSTRUCTIONS and about.LIMITATIONS['en'] in mcp_server.INSTRUCTIONS
	assert 'false positives' in str(mcp_server.about('en')[0])


def test_the_disclaimer_in_the_readme_of_the_files():
	text = readme.text('time_series', {'variable': 'NDVI', 'sensor': 'Sentinel-2', 'start': '2020-01-01',
	                                   'end': '2021-01-01'}, {}, [])
	assert about.DISCLAIMER['en'] in flat(text) and about.LIMITATIONS['en'] in text


@pytest.mark.parametrize('lang', ['en', 'es'])
def test_the_disclaimer_in_the_report_of_the_assistant(lang):
	html = report.html_report([], 'A title', lang=lang)
	assert f'<b>{about.DISCLAIMER_TITLE[lang]}:</b> {about.DISCLAIMER[lang]}' in html
	assert f'href="{about.LIMITATIONS[lang]}"' in html


def test_the_disclaimer_in_the_window_of_the_assistant():
	page = read('src', 'monitoreo', 'ui', 'assistant.html')
	assert f'<summary>{about.DISCLAIMER_SHORT["en"]}</summary>{about.DISCLAIMER["en"]}</details>' in page
	for texts in (about.DISCLAIMER_SHORT, about.DISCLAIMER):  # their translation
		assert f"'{texts['en']}':\n    '{texts['es']}'" in page


def test_the_disclaimer_in_the_results_viewer(tmp_path):
	publish.install_viewer(str(tmp_path))
	publish.update_catalog(str(tmp_path))
	cat = json.loads((tmp_path / 'catalog.json').read_text(encoding='utf-8'))
	for lang in ('en', 'es'):
		assert cat['about_by_lang'][lang]['disclaimer'] == about.DISCLAIMER[lang]
	assert 'about.disclaimer && el(' in read('src', 'monitoreo', 'viewer', 'assets', 'common.js')


def test_the_disclaimer_in_the_earth_engine_app_and_the_field_app():
	for path in (('gee', 'catalog.js'), ('campo', 'app', 'src', 'main', 'assets', 'www', 'lib', 'catalog.js')):
		text = read(*path)
		a = json.loads(text[text.index('{'):text.rstrip().rindex('}') + 1])['about']
		assert a['disclaimer'] == about.DISCLAIMER and a['limitations'] == about.LIMITATIONS
	assert read('gee', 'ui.js').count('disclaimer()') == 3  # the function, the results and the About
	assert read('campo', 'app', 'src', 'main', 'assets', 'www', 'app.js').count('disclaimerHtml()') == 3


def test_the_disclaimer_in_the_qgis_plugin():
	assert 'about.DISCLAIMER[lang()]' in read('qgis', 'monitoreo_qgis', 'helptexts.py')
	for name in ('dock.py', 'results.py'):  # the About and the window of each result
		assert 'disclaimer_html()' in read('qgis', 'monitoreo_qgis', name)


def test_the_disclaimer_in_the_r_package():
	text = re.sub(r'\\u([0-9a-f]{4})', lambda m: chr(int(m.group(1), 16)), read('r', 'monitoreo', 'R', 'monitoreo.R'))
	for lang in ('en', 'es'):
		assert f'{lang} = "{about.DISCLAIMER[lang]}"' in text and f'{lang} = "{about.LIMITATIONS[lang]}"' in text
	assert f'disclaimer_short = "{about.DISCLAIMER_SHORT["en"]}"' in text  # when the package is attached


def test_the_disclaimer_in_the_wiki_and_the_readme():
	anchor = lambda t: re.sub(r'[^\w\- ]', '', unicodedata.normalize('NFC', t).lower()).replace(' ', '-')
	for lang, home, page in (('es', 'Home.md', 'Conceptos'), ('en', 'English.md', 'Concepts')):
		concepts = read('wiki', f'{page}.md')
		assert f'/{page}#' in about.LIMITATIONS[lang]
		assert about.LIMITATIONS[lang].split('#')[1] in [anchor(h) for h in re.findall(r'^## (.+)$', concepts, re.M)]
		for text in (concepts, read('wiki', home), read('README.md')):
			assert about.DISCLAIMER[lang] in flat(text)
	footer = read('wiki', '_Footer.md')  # at the foot of every page
	assert all(about.DISCLAIMER_SHORT[lang] in footer for lang in ('en', 'es'))
