"""Regression test: diagram kickers use Antique gold #945D17, never the old gold #9A6700."""
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "gvsdiagram.py"
OLD_GOLD = "#9A6700"
ANTIQUE = "#945D17"

SPEC = {
    "type": "flow",
    "width": 1080,
    "kicker": "Example · flow",
    "title": "A simple [[flow]]",
    "steps": [
        {"title": "Start", "sub": "First step", "kind": "you"},
        {"title": "Next", "sub": "Second step", "kind": "ai"},
    ],
}


def load_tool(deck=None):
    env_before = os.environ.get("GVS_DIAGRAM_DECK")
    if deck:
        os.environ["GVS_DIAGRAM_DECK"] = deck
    else:
        os.environ.pop("GVS_DIAGRAM_DECK", None)
    try:
        spec = importlib.util.spec_from_file_location("gvsdiagram_under_test", TOOL)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        if env_before is None:
            os.environ.pop("GVS_DIAGRAM_DECK", None)
        else:
            os.environ["GVS_DIAGRAM_DECK"] = env_before


def kick_rule(css):
    m = re.search(r"\.kick\{[^}]*\}", css)
    return m.group(0) if m else ""


def without_font_data(css):
    return re.sub(r"data:font/ttf;base64,[^)]*\)", "data:font/ttf;base64,)", css)


class TestKickerColor(unittest.TestCase):
    def test_builtin_css_kicker_is_antique_gold(self):
        mod = load_tool()
        rule = kick_rule(mod.A_CSS)
        self.assertIn(ANTIQUE, rule)
        self.assertNotIn(OLD_GOLD, rule.upper())
        self.assertEqual(mod.BDARK, ANTIQUE)

    def test_builtin_css_has_no_old_gold(self):
        mod = load_tool()
        self.assertNotIn(OLD_GOLD, without_font_data(mod.A_CSS).upper())

    def test_builtin_html_kicker_is_antique_gold(self):
        mod = load_tool()
        doc, _ = mod.build_html(json.loads(json.dumps(SPEC)), 1080)
        self.assertIn('class="kick"', doc)
        self.assertIn(ANTIQUE, kick_rule(doc))
        self.assertNotIn(OLD_GOLD, without_font_data(doc).upper())

    def test_font_data_is_preserved(self):
        mod = load_tool()
        m = re.search(r"data:font/ttf;base64,([^)]*)\)", mod.A_CSS)
        if m:
            import base64
            data = base64.b64decode(m.group(1))
            self.assertIn(data[:4], (b"\x00\x01\x00\x00", b"OTTO", b"true"))

    def test_cli_html_output_kicker_is_antique_gold(self):
        with tempfile.TemporaryDirectory() as d:
            spec = pathlib.Path(d) / "spec.json"
            spec.write_text(json.dumps(SPEC))
            html = pathlib.Path(d) / "out.html"
            env = dict(os.environ)
            env.pop("GVS_DIAGRAM_DECK", None)
            subprocess.run([sys.executable, str(TOOL), str(spec), "-o", str(pathlib.Path(d) / "out.png"),
                            "--html", str(html)], capture_output=True, env=env, timeout=120)
            self.assertTrue(html.exists())
            doc = html.read_text()
            self.assertIn(ANTIQUE, kick_rule(doc))
            self.assertNotIn(OLD_GOLD, without_font_data(doc).upper())

    def test_deck_mode_css_kicker_is_antique_gold(self):
        deck = os.environ.get("GVS_DIAGRAM_DECK")
        if not deck or not (pathlib.Path(deck) / "storyboard.py").is_file():
            self.skipTest("GVS_DIAGRAM_DECK not set")
        mod = load_tool(deck)
        self.assertIn(ANTIQUE, kick_rule(mod.A_CSS))
        self.assertNotIn(OLD_GOLD, without_font_data(mod.A_CSS).upper())


if __name__ == "__main__":
    unittest.main()
