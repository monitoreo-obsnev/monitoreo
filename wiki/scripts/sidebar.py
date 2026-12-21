"""Write _Sidebar.md: every page of the wiki with all its sections (## and ###), folded.

Run it from the wiki after adding, renaming or removing a section or a page:

    python scripts/sidebar.py

The order of the pages is the one of SIDEBAR below; each page shows its sections in a <details> that opens with its
arrow, with links to their anchors as GitHub makes them.
"""
import re
import unicodedata
from pathlib import Path

WIKI = Path(__file__).resolve().parent.parent

# (heading of the group, [(page, title in the sidebar), ...]) for each language
SIDEBAR = {
    "es": [
        ("Empezar", [("Home", "Inicio"),
                     ("Cuenta-de-Earth-Engine", "Cuenta de Earth Engine"),
                     ("Conceptos", "Conceptos")]),
        ("Herramientas", [("Visor-de-resultados", "Visor de resultados"),
                          ("Asistente", "Asistente de IA"),
                          ("App-de-Earth-Engine", "App de Earth Engine"),
                          ("QGIS", "QGIS"),
                          ("App-de-campo", "App de campo"),
                          ("R", "R"),
                          ("Python", "Python"),
                          ("Línea-de-comandos", "Línea de comandos"),
                          ("MCP", "MCP: Claude y otros asistentes")]),
        ("Ayuda", [("Problemas-frecuentes", "Problemas frecuentes"),
                   ("Publicaciones", "Publicaciones del equipo: ejemplos de preguntas"),
                   ("https://github.com/monitoreo-obsnev/monitoreo/issues", "Issues"),
                   ("Desarrollo", "Desarrollo"),
                   ("Descargas-del-plugin-de-QGIS", "Estadísticas de uso del plugin de QGIS")]),
    ],
    "en": [
        ("Start", [("English", "Home"),
                   ("Earth-Engine-account", "Earth Engine account"),
                   ("Concepts", "Concepts")]),
        ("Tools", [("Results-viewer", "Results viewer"),
                   ("Assistant", "AI assistant"),
                   ("Earth-Engine-app", "Earth Engine app"),
                   ("QGIS-plugin", "QGIS plugin"),
                   ("Field-app", "Field app"),
                   ("R-package", "R package"),
                   ("Python-package", "Python package"),
                   ("Command-line", "Command line"),
                   ("MCP-server", "MCP: Claude and other assistants")]),
        ("Help", [("Troubleshooting", "Troubleshooting"),
                  ("Publications", "Publications of the team: example questions"),
                  ("https://github.com/monitoreo-obsnev/monitoreo/issues", "Issues"),
                  ("Development", "Development"),
                  ("QGIS-plugin-downloads", "QGIS plugin usage statistics")]),
    ],
}

OPEN = ("Home", "English")  # pages whose sections show without opening them

HEAD = "**[Inicio](Home)** · **[English](English)**"
MIDDLE = "**[English](English)**"
FOOT = ("[Código / Code](https://github.com/monitoreo-obsnev/monitoreo) ·\n"
        "[Plugin de QGIS / QGIS plugin](https://github.com/monitoreo-obsnev/monitoreo/releases/latest)")


def plain(text):
    """The text of a heading as GitHub shows it: without links, code and emphasis."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"(?<![^\W_])_+|_+(?![^\W_])", "", text)  # _emphasis_, not the _ inside a word (CANOPY_HEIGHT)
    return re.sub(r"[`*]", "", text).strip()


def slug(text):
    """The anchor GitHub gives a heading: lower case, letters, digits, '-' and '_', spaces as '-'."""
    out = []
    for ch in text.lower():
        if ch in " -":
            out.append("-")
        elif ch == "_" or unicodedata.category(ch)[0] in "LN":
            out.append(ch)
    return "".join(out)


def sections(page):
    """The (level, text, anchor) of the ## and ### headings of a page, outside code blocks."""
    out, seen, fence = [], {}, False
    for line in (WIKI / f"{page}.md").read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            continue
        m = None if fence else re.match(r"(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if not m:
            continue
        text = plain(m.group(2))
        base = slug(text)
        n = seen.get(base, 0)
        seen[base] = n + 1
        anchor = base if n == 0 else f"{base}-{n}"
        if len(m.group(1)) in (2, 3):
            out.append((len(m.group(1)), text, anchor))
    return out


def page_block(page, title):
    if page.startswith("http"):
        return f"- [{title}]({page})"
    secs = sections(page)
    if not secs:
        return f"- [{title}]({page})"
    opened = " open" if page in OPEN else ""
    lines = [f'<details{opened}><summary><a href="{page}">{title}</a></summary>', ""]
    for level, text, anchor in secs:
        indent = "  " if level == 3 else ""
        lines.append(f"{indent}- [{text}]({page}#{anchor})")
    lines += ["", "</details>"]
    return "\n".join(lines)


def language(groups):
    parts = []
    for heading, pages in groups:
        parts.append(f"**{heading}**")
        parts.extend(page_block(page, title) for page, title in pages)
    return "\n\n".join(parts)


def main():
    text = "\n\n".join([HEAD, language(SIDEBAR["es"]), "---", MIDDLE, language(SIDEBAR["en"]), "---", FOOT]) + "\n"
    (WIKI / "_Sidebar.md").write_text(text, encoding="utf-8")
    print(f"_Sidebar.md: {text.count('](')} links")


if __name__ == "__main__":
    main()
