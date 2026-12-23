"""The files of the MCP server: those of a call share their stamp, and two calls at once (AI clients ask for several
computations together), in the same second and with the same variable and dates, do not write over each other."""

import os
import re
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from monitoreo import publish

STAMP = r'_\d{8}-\d{6}-[0-9a-f]{4}'


@pytest.fixture
def mcp(monkeypatch, tmp_path):
	server = pytest.importorskip('monitoreo.mcp_server')
	monkeypatch.setattr(server, 'OUTPUT', str(tmp_path))
	monkeypatch.setattr(server, '_ready', lambda: None)
	return server


def test_two_calls_at_once_have_their_own_files(mcp, monkeypatch):
	together, files = Barrier(2, timeout=10), []

	def series(region, *args, csv, chart, **kw):
		together.wait()  # both are computing at the same time
		files.append((region['bbox'][0], csv, chart))
		return {'title': 't', 'unit': '', 'ylabel': '', 'scale': 250, 'rows': [], 'csv': csv, 'chart': None}
	monkeypatch.setattr(mcp.services, 'time_series', series)

	def call(west):
		return mcp.time_series({'bbox': [west, 37, west + 0.1, 37.1]}, 'NDVI', 'Modis', start='2021-01-01', end='2021-12-31')
	with ThreadPoolExecutor(2) as pool:
		answers = list(pool.map(call, (-4, -3)))
	assert len(files) == 2 and files[0][1] != files[1][1]
	for west, csv, chart in files:
		assert csv[:-4] == chart[:-4] and re.search(STAMP + '$', csv[:-4])  # the CSV and the chart of a call go together
		text = str(answers[0 if west == -4 else 1])
		assert os.path.basename(csv) in text  # each answer names its own file
	assert mcp._stamp.get() is None


def test_the_viewer_leaves_out_the_stamp(tmp_path):
	for stamp in ('_20261223-084630-3fa9', '_20261223-084630'):  # that of now, and that of the files of before
		assert publish._Files(str(tmp_path)).name(f'NDVI_Modis_2021{stamp}.csv', 'data') == 'data/NDVI_Modis_2021.csv'
