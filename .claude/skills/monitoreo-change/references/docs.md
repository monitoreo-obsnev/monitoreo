# Documentation

## Where it goes

- **The wiki** of `monitoreo-obsnev/monitoreo` holds the manual of every tool, the concepts and the notes for
  developers. Its pages live in the folder `wiki/` of this repository (a flat folder of Markdown pages, with
  `images/` and `scripts/sidebar.py`), and the workflow **Wiki** (`.github/workflows/wiki.yml`) copies them over the
  `master` of the wiki repository (`monitoreo-obsnev/monitoreo.wiki`) each time `main` changes them (team decision,
  2026-12-21, as in `ecoser`). The wiki repository is no longer cloned nor pushed by hand.

- **`README.md`** has only the table of tools (with links to their wiki pages), how to cite (DOI) and the
  acknowledgements with the logos, first in Spanish and then in English, and at the end the changelog, in English
  only, linked from both languages. Touch it only to add a tool to the table, to change the citation or the
  acknowledgements, or to add the entries of a change to the changelog (`SKILL.md`, section 4).
- **Docstrings and roxygen** document functions for programmers (`help()` in Python, `?mo_...` in R). They are
  written in English, and the R help is regenerated with roxygen2.
- **The assistant** answers questions about MonitorEO by searching the wiki (`src/monitoreo/manual.py`). A feature
  missing from the wiki is a feature the assistant cannot explain.

## Two languages

Every Spanish page has its English page, and each page links to the other at the top. Write each new section in both,
with the same content:

| Spanish | English |
|---|---|
| Home | English |
| Cuenta-de-Earth-Engine | Earth-Engine-account |
| Conceptos | Concepts |
| App-de-Earth-Engine | Earth-Engine-app |
| QGIS | QGIS-plugin |
| MCP | MCP-server |
| Asistente | Assistant |
| Python | Python-package |
| Línea-de-comandos | Command-line |
| R | R-package |
| Visor-de-resultados | Results-viewer |
| Problemas-frecuentes | Troubleshooting |
| Desarrollo | Development |

`_Sidebar.md` and `_Footer.md` are bilingual.

## What to document for each kind of change

- **A variable**: `Conceptos`/`Concepts` (the table of variables, and its section in "what each variable measures",
  with its reference and DOI), and `Home`/`English` if they list the variables. See `new-variable.md`.
- **A function or option**: the page of each tool that offers it (Python, Command line, MCP, Assistant, QGIS, R,
  Earth Engine app), with an example of its use. The same example in every tool helps users move between them.
- **A concept** (a method, a filter, a kind of file): its section in `Conceptos`/`Concepts`, with references.
- **For developers** (where code lives, how to test, how to publish): `Desarrollo`/`Development`.
- **Errors users may meet**: `Problemas-frecuentes`/`Troubleshooting`.

## How to publish it

GitHub shows the wiki's `master`, and the workflow **Wiki** is the only one that writes it:

1. Edit the Spanish and English pages in `wiki/` on the branch of the change, and commit them with the code they
   document (a message in English, as the other commits). After adding, renaming or removing a section or a page, run
   `python wiki/scripts/sidebar.py` (it rewrites `wiki/_Sidebar.md`).
2. The PR shows the pages with the code; the reviewers read both. If two branches changed the same lines, keep both
   sides when merging `main`, as in the code.
3. When the PR is merged, the workflow **Wiki** publishes `wiki/` (pages deleted from `wiki/` are deleted from the
   wiki). Check its run: `gh run list --workflow wiki.yml --limit 1`. It uses the token of the workflow, or the secret
   `WIKI_TOKEN` (a token with write access to the wiki) if a run fails because the token cannot push.
4. Never edit the wiki in the web editor of GitHub: the next run overwrites it. Documentation alone that the developer
   asked for is a PR that changes only `wiki/`: open it and merge it when **Tests** is green, without asking again; it
   needs no release.

Links between pages are `[text](Page-name#anchor)`, as before: the folder `wiki/` is published as the root of the wiki,
so the links of the pages do not name it.
