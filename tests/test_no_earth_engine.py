"""The tests that are not marked ee cannot compute in Earth Engine nor connect to it (tests/conftest.py): a call that
would reach its servers fails, so that a change that lets a call go past the checks that refused it before shows as
a failing test, not as a computation with the account of the developer."""

import ee
import pytest

from conftest import EarthEngineBlocked
from monitoreo import services


def test_no_call_reaches_earth_engine():
	with pytest.raises(EarthEngineBlocked):
		ee.data._execute_cloud_call(None)
	with pytest.raises(EarthEngineBlocked):
		ee.Initialize(project='p')
	with pytest.raises(RuntimeError, match='a test not marked ee tried to compute in Earth Engine'):
		services.init('p')  # nor the connection of MonitorEO, with a project or the shared account
