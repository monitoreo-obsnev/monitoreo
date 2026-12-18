"""Fixtures of every test: no test reads the study areas nor the documents that the developer added to their own
assistant (~/MonitorEO/capas, ~/MonitorEO/documentos), which would change the instructions or the conversation of the
model and break the tests that compare them; no test writes in the logs of the developer; no test reads the STAC records of the Earth Engine data catalog on
the internet (monitoreo.assets): those a test needs, it gives them; and every test begins as the package alone, with
no tool of MonitorEO said (services.set_app), which a test of a tool (the command line, the MCP server) would leave
for the next ones."""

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
def no_stac(request, monkeypatch):
	"""No STAC record from the internet, and none remembered from another test (except in the tests marked ee)."""
	from monitoreo import assets, references
	if 'ee' not in request.keywords:
		monkeypatch.setattr(assets, '_fetch_json', lambda url, timeout=10: None)
	monkeypatch.setattr(assets, '_stac', {})
	monkeypatch.setattr(assets, '_info', {})
	monkeypatch.setattr(references, 'DATA', {})


@pytest.fixture(autouse=True)
def no_app(monkeypatch):
	"""The package alone (services.set_app not called) at the start of every test, and after it as before."""
	from monitoreo import services
	monkeypatch.setattr(services, '_app', None)
