"""The pages of the wiki in wiki/ of the repository, which the workflow Wiki publishes after each merge (team decision,
2026-12-21; references/docs.md of the skill monitoreo-change): its sidebar is that of its pages, and the pages are
those of the wiki that GitHub shows (a flat folder, with Home and the sidebar)."""
import importlib.util
import os

import pytest

WIKI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'wiki')
pytestmark = pytest.mark.skipif(not os.path.isdir(WIKI), reason='no folder wiki/ in this checkout')


def _sidebar():
	spec = importlib.util.spec_from_file_location('wiki_sidebar', os.path.join(WIKI, 'scripts', 'sidebar.py'))
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def test_the_sidebar_is_that_of_the_pages(tmp_path, monkeypatch):
	"""wiki/_Sidebar.md is what wiki/scripts/sidebar.py writes: run it after changing a section or a page."""
	sidebar = _sidebar()
	monkeypatch.setattr(sidebar, 'WIKI', tmp_path)
	for name in os.listdir(WIKI):
		if name.endswith('.md'):
			(tmp_path / name).write_bytes(open(os.path.join(WIKI, name), 'rb').read())
	sidebar.main()
	with open(os.path.join(WIKI, '_Sidebar.md'), encoding='utf-8') as f:
		assert (tmp_path / '_Sidebar.md').read_text(encoding='utf-8') == f.read(), \
			'wiki/_Sidebar.md is out of date: run python wiki/scripts/sidebar.py'


def test_the_pages_of_the_wiki():
	"""The pages GitHub shows: Home, the sidebar and the footer, Markdown pages at the top of the folder (the wiki has
	no folders of pages), and the images that they link."""
	names = os.listdir(WIKI)
	assert {'Home.md', 'English.md', '_Sidebar.md', '_Footer.md', 'Conceptos.md', 'Concepts.md'} <= set(names)
	for name in names:
		assert name.endswith('.md') or name in ('images', 'scripts'), name
	text = ''.join(open(os.path.join(WIKI, n), encoding='utf-8').read() for n in names if n.endswith('.md'))
	for image in os.listdir(os.path.join(WIKI, 'images')):
		assert 'images/' + image in text, f'wiki/images/{image} is linked by no page'
