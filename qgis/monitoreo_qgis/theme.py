"""The colours of the texts of the panel from the palette of the theme of QGIS (QPalette), which read on the light and
the dark themes, instead of fixed colours: a muted grey (the placeholder text of the palette), and the orange of the
warnings and the red of an alert, darker on a light window and lighter on a dark one (contrast of 4.5:1 or more on
the window of either theme, WCAG 1.4.3)."""

from qgis.PyQt.QtGui import QPalette
from qgis.PyQt.QtWidgets import QApplication

WARNING = ('#a14f00', '#ffb366')  # orange on a light window, on a dark one
ALERT = ('#b03a2e', '#ff8a7a')  # red


def is_dark():
	"""Whether the window of the theme is dark (its lightness below the middle)."""
	return QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128


def muted():
	"""The muted grey of the theme: the colour of its placeholder text, as a name (#rrggbb)."""
	return QApplication.palette().color(QPalette.ColorRole.PlaceholderText).name()


def warning():
	return WARNING[is_dark()]


def alert():
	return ALERT[is_dark()]
