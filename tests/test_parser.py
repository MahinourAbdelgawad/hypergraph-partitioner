import tempfile
import unittest
from pathlib import Path

from modules import parser as parser_mod


class ParserTests(unittest.TestCase):
    def _write_temp_file(self, text: str) -> str:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        p = Path(td.name) / "input.txt"
        p.write_text(text, encoding="utf-8")
        return str(p)

    def test_parse_netlist_accumulates_cells_and_init(self) -> None:
        path = self._write_temp_file(
            """
            # comment-only line
            .cells b a c
            .cells d a

            .net N_MAIN a b c
            .net N_EMPTY
            .net N_SINGLE d
            .init b
            .init d
            """
        )

        netlist = parser_mod.parse_netlist(path)

        self.assertEqual(netlist.cell_names, ["a", "b", "c", "d"])
        self.assertEqual(netlist.net_names, ["N_MAIN", "N_EMPTY", "N_SINGLE"])

        a = netlist.cell_names.index("a")
        b = netlist.cell_names.index("b")
        c = netlist.cell_names.index("c")
        d = netlist.cell_names.index("d")

        self.assertEqual(netlist.net_cells[0], [a, b, c])
        self.assertEqual(netlist.net_cells[1], [])
        self.assertEqual(netlist.net_cells[2], [d])
        self.assertEqual(netlist.init_part0, {b, d})

    def test_parse_netlist_rejects_invalid_inputs(self) -> None:
        bad_cases = {
            "unknown directive": ".cells a\n.foo x\n",
            "net missing name": ".cells a\n.net\n",
            "unknown cell in net": ".cells a\n.net N a z\n",
            "unknown cell in init": ".cells a\n.init z\n",
        }

        for label, text in bad_cases.items():
            with self.subTest(label=label):
                path = self._write_temp_file(text)
                with self.assertRaises(ValueError):
                    parser_mod.parse_netlist(path)

    def test_parse_partition_parses_side_and_ignores_cut_line(self) -> None:
        netlist_path = self._write_temp_file(
            """
            .cells c b a
            .net N a b
            """
        )
        netlist = parser_mod.parse_netlist(netlist_path)

        partition_path = self._write_temp_file(
            """
            CUT 999
            PART1 c
            PART0 b a
            """
        )
        side = parser_mod.parse_partition(partition_path, netlist)

        self.assertEqual(len(side), len(netlist.cell_names))
        self.assertEqual(side[netlist.cell_names.index("a")], 0)
        self.assertEqual(side[netlist.cell_names.index("b")], 0)
        self.assertEqual(side[netlist.cell_names.index("c")], 1)

    def test_parse_partition_rejects_invalid_inputs(self) -> None:
        netlist_path = self._write_temp_file(
            """
            .cells a b c
            .net N a b
            """
        )
        netlist = parser_mod.parse_netlist(netlist_path)

        bad_cases = {
            "unknown line type": "BAD a\n",
            "unknown cell name": "PART0 a b\nPART1 z c\n",
            "unassigned cell": "PART0 a\nPART1 b\n",
        }

        for label, text in bad_cases.items():
            with self.subTest(label=label):
                partition_path = self._write_temp_file(text)
                with self.assertRaises(ValueError):
                    parser_mod.parse_partition(partition_path, netlist)


if __name__ == "__main__":
    unittest.main()
