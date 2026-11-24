import re
import unittest
import xml.etree.ElementTree as ET
from types import SimpleNamespace

from modules import draw as draw_mod


def _fake_netlist() -> SimpleNamespace:
    return SimpleNamespace(
        cell_names=["a", "b&", "<c>", "dq"],
        net_names=["N_CUT", "N_UNCUT", "N_EMPTY", "N_SPECIAL<&>"],
        net_cells=[[0, 2], [0, 3], [], [1]],
    )


class DrawTests(unittest.TestCase):
    def test_draw_svg_is_well_formed_and_contains_required_annotations(self) -> None:
        netlist = _fake_netlist()
        side = [0, 1, 1, 0]

        svg = draw_mod.draw_svg(netlist, side)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))

        all_text_values = [
            (elem.text or "")
            for elem in root.iter()
            if elem.tag.endswith("text")
        ]

        for name in netlist.cell_names:
            self.assertIn(name, all_text_values)
        for name in netlist.net_names:
            self.assertIn(name, all_text_values)

        self.assertIn("&amp;", svg)
        self.assertIn("&lt;", svg)

        title_text = ""
        for elem in root.iter():
            if elem.tag.endswith("title"):
                title_text = elem.text or ""
                break

        self.assertRegex(title_text, re.compile(r"cut\s*=\s*1", re.IGNORECASE))
        self.assertRegex(title_text, re.compile(r"PART0\s*=\s*2", re.IGNORECASE))
        self.assertRegex(title_text, re.compile(r"PART1\s*=\s*2", re.IGNORECASE))

        self.assertIn("#e53e3e", svg)
        self.assertIn("#a0aec0", svg)

    def test_draw_svg_raises_on_wrong_side_length(self) -> None:
        netlist = _fake_netlist()
        with self.assertRaises(IndexError):
            draw_mod.draw_svg(netlist, [0, 1])

    def test_layout_cells_produces_distinct_coordinates_and_split_by_side(self) -> None:
        netlist = _fake_netlist()
        side = [0, 1, 1, 0]

        coords = draw_mod.layout_cells(netlist, side)
        self.assertEqual(set(coords.keys()), set(range(len(netlist.cell_names))))
        self.assertEqual(len(set(coords.values())), len(netlist.cell_names))

        part0_x = [coords[i][0] for i, s in enumerate(side) if s == 0]
        part1_x = [coords[i][0] for i, s in enumerate(side) if s == 1]
        self.assertLess(max(part0_x), min(part1_x))

    def test_net_center_returns_mean_and_rejects_empty(self) -> None:
        cx, cy = draw_mod.net_center([(0.0, 0.0), (2.0, 4.0), (4.0, 2.0)])
        self.assertAlmostEqual(cx, 2.0)
        self.assertAlmostEqual(cy, 2.0)

        with self.assertRaises(ZeroDivisionError):
            draw_mod.net_center([])


if __name__ == "__main__":
    unittest.main()
