"""MonitorEO for QGIS: time series, maps and exports of the variables of MonitorEO (OBSNEV) with Google Earth Engine."""


def classFactory(iface):
	from . import i18n
	i18n.install()  # the interface in the language of QGIS (Spanish or English), before its texts are made
	from .plugin import MonitorEOPlugin
	return MonitorEOPlugin(iface)
