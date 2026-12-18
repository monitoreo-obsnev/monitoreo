"""The MCP server and the R package give every argument of the services they wrap, but those left out on purpose:
an argument added to a service reaches its wrappers, or is named here with the reason (the reverse of the check of
test_assets_tools, that every argument of a tool goes to the services)."""

import asyncio
import inspect
import os
import re

import pytest

from monitoreo import services

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# left out by every wrapper: the files are named and written by the wrapper itself (csv, chart, path, thumbnail), the
# progress is not shown, the data come as their own keywords (source), the colours are those of the catalog (palette),
# the maps are clipped to the region (clip), the grid of the downloads is that of the services (max_pixels, tile,
# workers), and the quick maps are only for the QGIS plugin (quick)
EVERY = {'chart', 'csv', 'path', 'progress', 'source', 'palette', 'thumbnail', 'clip', 'max_pixels', 'tile', 'workers',
         'quick'}
MCP_OMITTED = {  # the tool of the MCP server: what it leaves out of the service of the same name
	'own_projects': {'known'},  # the projects that the server has seen, its own
	'describe_variable': {'lang', 'ref', 'variable_name'},  # the variable as one argument, in English
	'download_variables': {'buffer', 'drive_all', 'drive_dir', 'folder', 'layer', 'log', 'only', 'record', 'wait'},
	'publish_report': {'base', 'log', 'report'},  # the report is written from the arguments of the tool
}
MCP_SERVICE = {'export_time_series_to_drive': 'time_series_to_drive', 'export_image_to_drive': 'export_image'}
R_OMITTED = {
	'init': {'shared', 'warn'},  # mo_init chooses the account itself
	'map_figure': {'dimensions', 'width'},  # mo_map_figure sizes the figure itself
	'download_variables': {'buffer', 'drive_all', 'log', 'record'},
}
R_SERVICE = {'export_time_series': 'time_series_to_drive'}  # the functions of R named otherwise than their service


def _missing(wrapper, service, omitted):
	return set(inspect.signature(service).parameters) - set(wrapper) - EVERY - omitted


def test_the_mcp_server_gives_every_argument_of_the_services():
	mcp = pytest.importorskip('monitoreo.mcp_server')
	tools = [t.name for t in asyncio.run(mcp.server.list_tools())]
	checked = 0
	for name in tools:
		service = getattr(services, MCP_SERVICE.get(name, name), None)
		if not inspect.isfunction(service) or not hasattr(mcp, name):
			continue
		params = inspect.signature(getattr(mcp, name)).parameters
		assert not _missing(params, service, MCP_OMITTED.get(name, set())), name
		checked += 1
	assert checked > 20
	for name, args in (('transect', {'scale'}), ('compare_map', {'interannual'}),
	                   ('download_comparison', {'interannual'}), ('recovery_map', {'collection', 'band', 'crs'}),
	                   ('area_by_class', {'scale'}), ('export_image_to_drive', {'interannual'})):
		assert args <= set(inspect.signature(getattr(mcp, name)).parameters), name


def r_formals():
	"""{name of the function without mo_: its formals} of r/monitoreo/R/monitoreo.R, read to the parenthesis that
	closes the arguments (not the commas inside a default, c(1, 99))."""
	src = open(os.path.join(ROOT, 'r', 'monitoreo', 'R', 'monitoreo.R'), encoding='utf-8').read()
	out = {}
	for m in re.finditer(r'^mo_(\w+) <- function\(', src, re.M):
		depth, i, args, arg = 1, m.end(), [], ''
		while depth:
			ch = src[i]
			depth += {'(': 1, ')': -1}.get(ch, 0)
			if depth == 1 and ch == ',':
				args.append(arg)
				arg = ''
			elif depth:
				arg += ch
			i += 1
		args.append(arg)
		out[m.group(1)] = {a.split('=')[0].strip() for a in args if a.strip()}
	return out


def test_the_r_package_gives_every_argument_of_the_services():
	formals = r_formals()
	checked = 0
	for name, given in formals.items():
		service = getattr(services, R_SERVICE.get(name, name), None)
		if not inspect.isfunction(service):
			continue
		assert not _missing(given, service, R_OMITTED.get(name, set())), name
		checked += 1
	assert checked > 20 and {'operation'} == formals['task_status'] and 'save_parameters' in formals
	assert {'scale'} <= formals['transect'] and {'collection', 'band', 'crs'} <= formals['recovery_map']
	assert {'interannual'} <= formals['compare_map'] & formals['download_comparison'] & formals['export_image']
