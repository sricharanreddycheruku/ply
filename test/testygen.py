from unittest import TestCase, main

import os
import sys

if ".." not in sys.path:
    sys.path.insert(0, "..")

import ply
from ply.ygen import filter_section, get_source_range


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

    def test_get_source_range_indented_markers(self):
        lines = [
            "before\n",
            "    #--! demo-start\n",
            "    body1\n",
            "    body2\n",
            "    #--! demo-end\n",
            "after\n",
        ]
        start, end = get_source_range(lines, 'demo')
        self.assertEqual((start, end), (2, 4))
        self.assertEqual(lines[start:end], ["    body1\n", "    body2\n"])

    def test_get_source_range_prefix_tag_not_confused(self):
        lines = [
            "#--! demo-notrack-start\n",
            "    notrack_body\n",
            "#--! demo-notrack-end\n",
            "middle\n",
            "    #--! demo-start\n",
            "    demo_body\n",
            "    #--! demo-end\n",
        ]
        start, end = get_source_range(lines, 'demo')
        self.assertEqual((start, end), (5, 6))
        self.assertEqual(lines[start:end], ["    demo_body\n"])
        self.assertEqual(get_source_range(lines, 'demo-notrack'), (1, 2))

    def test_get_source_range_real_yacc_tags(self):
        yacc_path = os.path.join(os.path.dirname(ply.__file__), "yacc.py")
        with open(yacc_path) as f:
            lines = f.readlines()
        for tag in ('parsedebug', 'parseopt', 'parseopt-notrack'):
            with self.subTest(tag=tag):
                start, end = get_source_range(lines, tag)
                self.assertLess(start, end)
                self.assertNotIn('#--!', lines[start])


main()
