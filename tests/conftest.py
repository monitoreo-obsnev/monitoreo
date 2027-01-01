"""Fixtures of every test: no test reads the study areas nor the documents that the developer added to their own
assistant (~/MonitorEO/capas, ~/MonitorEO/documentos), which would change the instructions or the conversation of the
model and break the tests that compare them; no test writes in the logs of the developer, nor its reports in their folder
(~/MonitorEO/informes); no test reads the STAC records of the Earth Engine data catalog on
the internet (monitoreo.assets): those a test needs, it gives them; and every test begins as the package alone, with
no tool of MonitorEO said (services.set_app), which a test of a tool (the command line, the MCP server) would leave
for the next ones; and no test that is not marked ee computes in Earth Engine (nor connects to it): one that would,
fails with an error instead."""

import pytest


@pytest.fixture(autouse=True)
def empty_layers(tmp_path, monkeypatch):
	"""The study areas and the documents of the assistant in empty folders of the test, not in ~/MonitorEO."""
	from monitoreo import assistant
	monkeypatch.setattr(assistant, 'LAYERS', str(tmp_path / 'capas'))
	monkeypatch.setattr(assistant, 'DOCUMENTS', str(tmp_path / 'documentos'))


@pytest.fixture(autouse=True)
def own_logs(tmp_path, monkeypatch):
	"""The logs of the assistant and of the QGIS plugin (monitoreo.logs) in the folder of the test, not in
	~/MonitorEO: the errors that the tests cause would end in the logs that the developer sends."""
	from monitoreo import assistant, logs
	monkeypatch.setattr(assistant, 'LOG', str(tmp_path / 'assistant.log'))
	monkeypatch.setattr(logs, 'folder', lambda: str(tmp_path))


@pytest.fixture(autouse=True)
def own_reports(request, tmp_path, monkeypatch):
	"""The reports (monitoreo.report.write without a path) in a folder of the test, not in ~/MonitorEO/informes, and the ID
	of the user of the shared account not in ~/.config (except in the tests marked ee, which compute with it)."""
	from monitoreo import report, services
	monkeypatch.setattr(report, 'FOLDER', str(tmp_path / 'informes'))
	if 'ee' not in request.keywords:  # the ID of the user of the shared account, made the first time it is asked for
		monkeypatch.setattr(services, 'USER_FILE', str(tmp_path / 'user_id'))


@pytest.fixture(autouse=True)
def no_stac(request, monkeypatch):
	"""No STAC record from the internet, and none remembered from another test (except in the tests marked ee)."""
	from monitoreo import assets, references
	if 'ee' not in request.keywords:
		monkeypatch.setattr(assets, '_fetch_json', lambda url, timeout=10: None)
	monkeypatch.setattr(assets, '_stac', {})
	monkeypatch.setattr(assets, '_info', {})
	monkeypatch.setattr(references, 'DATA', {})


@pytest.fixture(autouse=True)
def command_line_run_once(monkeypatch):
	"""The commands of the command line without their run before Earth Engine (cli._before_earth_engine): the services
	that the tests fake never ask Earth Engine, so the command would run twice (tests/test_cli_json.py tests it)."""
	from monitoreo import cli
	monkeypatch.setattr(cli, 'CHECK_BEFORE_EARTH_ENGINE', False)


@pytest.fixture(autouse=True)
def no_app(monkeypatch):
	"""The package alone (services.set_app not called) at the start of every test, and after it as before."""
	from monitoreo import services
	monkeypatch.setattr(services, '_app', None)


class EarthEngineBlocked(RuntimeError):
	"""A test not marked ee tried to compute in Earth Engine (or to connect to it)."""


@pytest.fixture(autouse=True)
def no_earth_engine(request, monkeypatch):
	"""Every call to the servers of Earth Engine (ee.data._execute_cloud_call: computations, downloads, the info of an
	asset) and its initialization fail in the tests not marked ee, so that none computes with the account or the
	project of the developer, even when a change lets a call go past the checks that refused it before."""
	if 'ee' in request.keywords:
		return
	import ee

	def blocked(*args, **kwargs):
		raise EarthEngineBlocked('a test not marked ee tried to compute in Earth Engine: fake the call, or mark the '
		                         'test ee (it needs EE_PROJECT)')
	monkeypatch.setattr(ee.data, '_execute_cloud_call', blocked)
	monkeypatch.setattr(ee, 'Initialize', blocked)
	monkeypatch.setattr(ee.data, 'initialize', blocked)


async def with_maps(a, events):
	"""The EVENTS (an asynchronous generator) of the assistant A, and those of the maps of its results, which are prepared
	apart from the answer (Assistant.prepare_map)."""
	import asyncio
	before = len(a.events)
	out = [e async for e in events]
	tasks = [t for t in a.map_tasks.values() if not t.done()]
	if tasks:
		await asyncio.wait(tasks)
	return out + a.events[before:]
