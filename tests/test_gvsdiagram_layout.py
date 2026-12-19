"""Regression tests for rework loops in horizontal swimlanes and box title clearance beside the top-right icon."""
import copy
import importlib.util
import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "gvsdiagram.py"

PILOT = {
    "type": "swimlane",
    "width": 1080,
    "kicker": "Example · swimlane",
    "title": "How a draft gets ready for review",
    "lanes": [
        {"id": "you", "name": "You", "sub": "Decide", "you": True},
        {"id": "agents", "name": "Agents", "sub": "Do the work"},
    ],
    "steps": [
        {"id": "a", "lane": "you", "pos": 0, "n": "1", "title": "Send a brief", "sub": "Say what the piece is for", "kind": "you", "icon": "chat-dots"},
        {"id": "b", "lane": "agents", "pos": 1, "n": "2", "title": "Draft", "sub": "Write against the guides", "kind": "ai", "icon": "pencil-square"},
        {"id": "c", "lane": "agents", "pos": 2, "n": "3", "title": "Review", "sub": "Check with four lenses", "kind": "safe", "icon": "shield-check"},
        {"id": "d", "lane": "you", "pos": 3, "n": "4", "title": "4 Package", "sub": "Approve the bundle", "kind": "you", "icon": "clipboard-check"},
    ],
    "edges": [
        {"from": "a", "to": "b"},
        {"from": "b", "to": "c"},
        {"from": "c", "to": "d"},
        {"from": "c", "to": "b", "loop": True, "label": "Rework"},
    ],
    "note": {"icon": "inbox", "lead": "By the end:", "text": "you have a reviewed draft and a short summary to approve."},
}


def load_tool():
    spec = importlib.util.spec_from_file_location("gvsdiagram_layout_under_test", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def note_top(doc):
    m = re.search(r'top:([0-9.]+)px;display:flex;gap:12px;align-items:flex-start', doc)
    return float(m.group(1))


def loop_bottom(doc):
    """Lowest y of any loop path."""
    ys = []
    for d in re.findall(r'<path class="loop" d="([^"]+)"', doc) + re.findall(r'<path d="([^"]+)"[^>]*class="loop"', doc):
        nums = [float(n) for n in re.findall(r"-?[0-9.]+", d)]
        ys += nums[1::2]
    return max(ys)


def lane_heights(doc):
    return [float(h) for h in re.findall(r'height:([0-9.]+)px;background:[^;"]*;border-top:2px solid', doc)]


class TestReworkLoopClearance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = load_tool()

    def html(self, spec):
        return self.tool.build_html(copy.deepcopy(spec), spec.get("width", 1080))[0]

    def test_loop_and_label_stay_above_the_note(self):
        doc = self.html(PILOT)
        self.assertIn('class="loop"', doc)
        self.assertIn('class="loop-label"', doc)
        # The loop label pill extends about 13px below the loop line.
        self.assertGreaterEqual(note_top(doc), loop_bottom(doc) + 13 + 12)

    def test_last_lane_grows_to_hold_the_loop(self):
        with_loop = lane_heights(self.html(PILOT))
        no_loop = copy.deepcopy(PILOT)
        no_loop["edges"] = [e for e in no_loop["edges"] if not e.get("loop")]
        without = lane_heights(self.html(no_loop))
        self.assertEqual(len(with_loop), 2)
        self.assertEqual(with_loop[0], without[0])
        self.assertGreater(with_loop[-1], without[-1])

    def test_deeper_loop_grows_the_lane_further(self):
        deep = copy.deepcopy(PILOT)
        deep["edges"][-1]["depth"] = 120
        doc = self.html(deep)
        self.assertGreater(lane_heights(doc)[-1], lane_heights(self.html(PILOT))[-1])
        self.assertGreaterEqual(note_top(doc), loop_bottom(doc) + 13 + 12)

    def test_manual_lane_height_is_kept_when_large_enough(self):
        tall = copy.deepcopy(PILOT)
        tall["lanes"][-1]["h"] = 400
        self.assertEqual(lane_heights(self.html(tall))[-1], 400)

    def test_swimlane_without_loop_is_unchanged(self):
        no_loop = copy.deepcopy(PILOT)
        no_loop["edges"] = [e for e in no_loop["edges"] if not e.get("loop")]
        doc = self.html(no_loop)
        self.assertNotIn('class="loop"', doc)
        self.assertEqual(lane_heights(doc), [198.0, 198.0])

    def test_overlap_check_ignores_the_loop_label(self):
        doc = self.html(PILOT)
        self.assertIn("path.loop", doc)
        self.assertIn("!n.closest('.loop-label')", doc)


class TestTitleIconClearance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = load_tool()

    def test_title_reserves_room_for_the_icon(self):
        doc = self.tool.build_html(copy.deepcopy(PILOT), 1080)[0]
        reserved = self.tool.FS["icon"] + self.tool.ICON_CLEAR + 6
        self.assertGreaterEqual(self.tool.ICON_CLEAR, 12)
        titles = re.findall(r'class="bt" style="[^"]*padding-right:([0-9.]+)px"', doc)
        self.assertEqual(len(titles), 4)
        self.assertTrue(all(float(v) == reserved for v in titles), titles)

    def test_title_without_icon_has_no_reserved_padding(self):
        spec = copy.deepcopy(PILOT)
        for s in spec["steps"]:
            s.pop("icon")
        doc = self.tool.build_html(spec, 1080)[0]
        titles = re.findall(r'class="bt" style="[^"]*padding-right:([0-9.]+)px"', doc)
        self.assertTrue(titles and all(float(v) == 0 for v in titles), titles)

    def test_browser_check_reports_title_icon_collisions(self):
        doc = self.tool.build_html(copy.deepcopy(PILOT), 1080)[0]
        self.assertIn("querySelector('.ico')", doc)
        self.assertIn("':icon'", doc)
        self.assertIn('class="ico"', doc)


if __name__ == "__main__":
    unittest.main()
