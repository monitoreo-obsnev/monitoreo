"""The search of the protected areas (WDPA) and of the administrative units (FAO GAUL 2025) by name: with or without
accents and in any case, the closest names when none has the text (monitoreo.placenames), the same in the Earth Engine
app, and what each tool says of a search without results (daily check of 31 December 2026: "monfrague" and "Donana"
found nothing and said nothing). Earth Engine is faked by a table in Python."""
import json
import os
import re
import shutil
import subprocess
import types

import pytest

from monitoreo import areas, assistant, cli, placenames, services

GEE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gee')
NAMES = ['Monfragüe', 'Monfragüe y las Dehesas del Entorno', 'Parque Nacional de Doñana', 'El Teide', "L'Aquila",
         'São Joaquim', 'Coal Creek Moorage', 'Málaga', 'Malaga', 'Kočevje', 'PICOS DE EUROPA', 'Sierra (de) Baza',
         'Conceição', 'Órgãos']
TEXTS = ['monfrague', 'Monfragüe y las', 'DONANA', 'doñana', 'l’aquila', "d'Aran (Val)", 'sao  joaquim', 'Kočevje', 'a.b',
         '  Gerês-Xurés ', 'Österåker', '3rd', '', '保护区', 'Île', 'Conceição',
         'conceicoes', 'Órgãos']


def _finds(text, name):
	"""Whether the filter and the pattern of placenames.search keep NAME for TEXT."""
	words = placenames.words(text, plain=False)
	return (not words or any(s in name for s in placenames.spellings(max(words, key=len)))) and \
		re.search(placenames.pattern(text), name, re.I) is not None


@pytest.mark.parametrize('text, found', [
	('monfrague', NAMES[:2]), ('MONFRAGÜE', NAMES[:2]), ('Monfragué', NAMES[:2]), ('monfrague y las', [NAMES[1]]),
	('Donana', [NAMES[2]]), ('l’aquila', ["L'Aquila"]), ('sao joaquim', ['São Joaquim']), ('malaga', ['Málaga', 'Malaga']),
	('KOČEVJE', ['Kočevje']), ('picos de europa', ['PICOS DE EUROPA']), ('sierra (de)', ['Sierra (de) Baza']),
	('conceicao', ['Conceição']), ('CONCEIÇÃO', ['Conceição']), ('Órgãos', ['Órgãos']),  # two accents
	('Monfra.', []), ('teyde', [])])
def test_the_accents_and_the_case_do_not_matter(text, found):
	assert [n for n in NAMES if _finds(text, n)] == found


def test_the_closest_names():
	assert placenames.closest('monfrage', NAMES) == NAMES[:2]
	assert placenames.closest('teyde', NAMES) == ['El Teide']
	assert placenames.closest('Parque Nacional de Donyana', NAMES) == ['Parque Nacional de Doñana']
	assert placenames.closest('xqzzt', NAMES) == [] and placenames.closest('monfrage', NAMES, limit=1) == NAMES[:1]
	assert placenames.closest_names(None, 'NAME', 'xyz', 5) == []  # too short: not asked to Earth Engine


@pytest.mark.skipif(not shutil.which('node'), reason='no Node')
def test_the_app_writes_the_same_names_and_reference_days():
	script = r"""
var fs = require('fs'), path = require('path'), vm = require('vm');
function nothing() { return new Proxy(function () {}, {get: function () { return nothing(); }, apply: nothing}); }
global.ee = nothing();
['catalog.js', 'core.js'].forEach(function (f) {
	vm.runInThisContext(fs.readFileSync(path.join(process.argv[process.argv.length - 1], f), 'utf8'), {filename: f});
});
var input = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify({patterns: input.texts.map(MonitorEO.namePattern),
	spellings: input.words.map(MonitorEO.spellings)}));
"""
	words = sorted({w for t in TEXTS for w in placenames.words(t, plain=False)})
	run = subprocess.run(['node', '-e', script, GEE], input=json.dumps({'texts': TEXTS, 'words': words}),
	                     capture_output=True, text=True, timeout=120)
	assert run.returncode == 0, run.stderr
	got = json.loads(run.stdout)
	assert got['patterns'] == [placenames.pattern(t) for t in TEXTS]
	assert got['spellings'] == [placenames.spellings(w) for w in words]


def test_the_closest_ones_only_when_no_name_has_the_text(monkeypatch):
	table = [{'NAME': 'El Teide', 'SITE_ID': 2}, {'NAME': 'Teide Sur', 'SITE_ID': 1}]
	monkeypatch.setattr(areas.placenames, 'search', lambda fc, fields, text: 'exact')
	monkeypatch.setattr(areas.placenames, 'closest_names', lambda fc, field, text, limit: ['El Teide', 'Teide Sur'])
	monkeypatch.setattr(areas, 'ee', types.SimpleNamespace(Filter=types.SimpleNamespace(inList=lambda f, names: names)))
	fc = types.SimpleNamespace(filter=lambda names: 'near')
	assert areas._found(fc, ['NAME'], 'teide', 5, lambda found, n: table[:1]) == table[:1]  # one search, not flagged
	near = areas._found(fc, ['NAME'], 'teyde', 5, lambda found, n: [] if found == 'exact' else table[::-1])
	assert [(r['NAME'], r['closest']) for r in near] == [('El Teide', True), ('Teide Sur', True)]
	monkeypatch.setattr(areas.placenames, 'closest_names', lambda *args: [])
	assert areas._found(fc, ['NAME'], 'xqzzt', 5, lambda found, n: []) == []


TEIDE = {'SITE_ID': 389013, 'NAME': 'El Teide', 'DESIG': 'Parque Nacional', 'COUNTRY': 'Spain', 'ISO3': 'ESP',
         'REP_AREA': 189.9}
UNIT = {'GAUL2_CODE': 7, 'GAUL2_NAME': 'Málaga', 'DISP_EN': 'Málaga, Andalucía, Spain', 'ISO3_CODE': 'ESP', 'level': 2}


def test_the_command_line_says_that_nothing_was_found(monkeypatch, capsys):
	monkeypatch.setattr(services, 'init', lambda *args, **kw: None)
	for rows, said in (([], 'No protected area has \'teyde\' in its name, nor a similar one: try another spelling'),
	                   ([dict(TEIDE, closest=True)], "No protected area has 'teyde' in its name: the closest names"),
	                   ([TEIDE], '')):
		monkeypatch.setattr(services, 'find_protected_areas', lambda text, limit: rows)
		cli.main(['parks', 'teyde'])
		out = capsys.readouterr()
		assert out.err.strip() == said and ('El Teide' in out.out) == bool(rows)
	monkeypatch.setattr(services, 'find_admin_units', lambda *args: [])
	cli.main(['units', 'malagga', '--level', '2', '--country', 'esp'])
	assert "No administrative unit of level 2 of ESP has 'malagga' in its name" in capsys.readouterr().err


def test_the_assistant_asks_which_of_the_closest_names():
	near = [dict(TEIDE, closest=True)]
	text = assistant.areas_text(near, 'el teyde')
	assert text.startswith('No protected area contains that name') and 'ask the user' in text and '389013' in text
	assert assistant.must_choose(near, 'el teyde') and not assistant.must_choose(near, '', 'El Teide, WDPA 389013')
	assert not assistant.must_choose([TEIDE], 'teide')
	assert assistant.units_text([dict(UNIT, closest=True)]).startswith('No administrative unit contains that name')
	both = [UNIT, dict(UNIT, GAUL2_CODE=8, GAUL2_NAME='Vélez-Málaga')]
	assert not assistant.units_must_choose(both, 'malaga')  # without the accent, it is still the very name


@pytest.mark.ee
@pytest.mark.skipif(not os.environ.get('EE_PROJECT'), reason='EE_PROJECT not set')
def test_the_searches_in_earth_engine():
	services.init()
	assert services.find_protected_areas('monfrague')[0]['SITE_ID'] == 4820
	assert services.find_protected_areas('Donana', designation='ramsar')[0]['NAME'] == 'Parque Nacional de Doñana'
	near = services.find_protected_areas('monfrage')
	assert near[0]['NAME'] == 'Monfragüe' and all(r['closest'] for r in near)
	assert 'Málaga' in [r['GAUL2_NAME'] for r in services.find_admin_units('malaga', 2, 'ESP')]
	assert services.find_protected_areas('xqzzt') == []
