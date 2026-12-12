from unittest import TestCase, main

import sys

if ".." not in sys.path:
    sys.path.insert(0, "..")

from ply.ygen import filter_section


class YGenTests(TestCase):
    "Tests for filter_section() in ply/ygen.py."

    def test_single_block(self):
        lines = [
            "before\n",
            "#--! DEBUG\n",
            "inside1\n",
            "inside2\n",
            "#--! DEBUG\n",
            "after\n",
        ]
        self.assertEqual(filter_section(lines, 'DEBUG'), ["before\n", "after\n"])

    def test_two_blocks(self):
        lines = [
            "start\n",
            "#--! DEBUG\n",
            "inside1\n",
            "#--! DEBUG\n",
            "middle\n",
            "#--! DEBUG\n",
            "inside2\n",
            "#--! DEBUG\n",
            "end\n",
        ]
        self.assertEqual(filter_section(lines, 'DEBUG'), ["start\n", "middle\n", "end\n"])

    def test_no_markers(self):
        lines = ["a\n", "b\n", "c\n"]
        self.assertEqual(filter_section(lines, 'DEBUG'), lines)

    def test_different_tag_left_alone(self):
        lines = [
            "before\n",
            "#--! TRACKING\n",
            "inside\n",
            "#--! TRACKING\n",
            "after\n",
        ]
        self.assertEqual(filter_section(lines, 'DEBUG'), lines)


main()
