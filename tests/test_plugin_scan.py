"""The security scan of the zip of the QGIS plugin (qgis/build_plugin.py): only the lines that are an ID of Earth
Engine go to the .secrets.baseline of our files, and the code of monitoreo has no finding of Bandit it can avoid."""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('build_plugin', os.path.join(HERE, '..', 'qgis', 'build_plugin.py'))
build_plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_plugin)


def test_only_the_ids_of_earth_engine_are_false_findings(tmp_path):
	lines = ['{', '  "users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1": {', '  "projects/sat-io/x/y_1": [',
	         '  "key": "AIzaSyD4b1f00cafe1234567890abcdefghijklm",', '  "users/a/b": "c3VwZXJzZWNyZXQ="',
	         '  "projects/AIzaSyD4b1f00cafe1234567890abcdefghijklm": {', '  "users/x":']
	(tmp_path / 'c.json').write_text('\n'.join(lines), encoding='utf-8')
	ok = [build_plugin.asset_id_line(str(tmp_path), 'c.json', n) for n in range(1, len(lines) + 1)]
	assert ok == [False, True, True, False, False, False, False]
	assert not build_plugin.asset_id_line(str(tmp_path), 'missing.json', 1)


def test_the_weak_hashes_of_monitoreo_are_not_for_security():
	# Bandit B324 stops the plugin: every md5 or sha1 of monitoreo says usedforsecurity=False
	import ast
	src = os.path.join(HERE, '..', 'src', 'monitoreo')
	for name in sorted(os.listdir(src)):
		if not name.endswith('.py'):
			continue
		with open(os.path.join(src, name), encoding='utf-8') as f:
			tree = ast.parse(f.read())
		for node in ast.walk(tree):
			if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ('md5', 'sha1'):
				ok = any(k.arg == 'usedforsecurity' and isinstance(k.value, ast.Constant) and k.value.value is False
				         for k in node.keywords)
				assert ok, f'{name}:{node.lineno} {node.func.attr} without usedforsecurity=False'


def test_the_long_ids_of_earth_engine_keep_their_allowlist_comment():
	# those that detect-secrets takes for a Base64 secret, which stop the zip of the QGIS plugin
	for name, text in (('catalog.py', "'col': 'users/nlang/ETH_GlobalCanopyHeight_2020_10m_v1'"),
	                   ('coverage.py', "'image': 'JCU/Murray/GIC/global_tidal_wetland_change/2019'")):
		with open(os.path.join(HERE, '..', 'src', 'monitoreo', name), encoding='utf-8') as f:
			lines = [l for l in f if text in l]
		assert lines and all('pragma: allowlist secret' in l for l in lines), name


def test_the_long_hex_strings_of_ours_have_the_allowlist_comment():
	# detect-secrets takes a long hex string (a checksum, such as that of the file of ISRIC of bedrock.py) for a secret
	# and stops the zip of the QGIS plugin (the releases v0.3.124 and v0.3.125 had no zip): the line says it is not.
	# Only the .py files that go into the zip (not those of MONITOREO_UNUSED, such as engine.py); a JSON file cannot
	# have the comment, and its IDs of Earth Engine go to the .secrets.baseline (asset_id_line). A quoted hex string
	# is a finding as detect-secrets judges it: Shannon entropy above 3.0 (less when it has only digits)
	import math
	import re
	hexa = re.compile(r"""['"]([0-9a-fA-F]{12,})['"]""")

	def secret(text):
		h = -sum(text.count(c) / len(text) * math.log2(text.count(c) / len(text)) for c in set(text))
		if text.isdigit():
			h -= 1.2 / math.log2(len(text))
		return h > 3.0
	for folder in (('src', 'monitoreo'), ('qgis', 'monitoreo_qgis')):
		root = os.path.join(HERE, '..', *folder)
		for path, dirs, files in os.walk(root):
			top = os.path.relpath(path, root) == '.'
			dirs[:] = [d for d in dirs if d not in ('ext', '__pycache__')
			           and not (top and folder[0] == 'src' and d in build_plugin.MONITOREO_UNUSED)]
			for name in files:
				if name.endswith('.py') and not (top and folder[0] == 'src' and name in build_plugin.MONITOREO_UNUSED):
					with open(os.path.join(path, name), encoding='utf-8') as f:
						for n, line in enumerate(f, 1):
							assert not any(secret(h) for h in hexa.findall(line)) or 'pragma: allowlist secret' in line, f'{path}/{name}:{n}'
