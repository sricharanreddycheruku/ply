from unittest import TestCase, main

from multiprocessing import Process, Queue
from six.moves.queue import Empty

import sys

if ".." not in sys.path:
    sys.path.insert(0, "..")

from ply.lex import lex
from ply.cpp import *
from ply.cpp import _trigraph_rep


def preprocessing(in_, out_queue):
    out = None

    try:
        p = Preprocessor(lex())
        p.parse(in_)
        tokens = [t.value for t in p.parser]
        out = "".join(tokens)
    finally:
        out_queue.put(out)

class CPPTests(TestCase):
    "Tests related to ANSI-C style lexical preprocessor."

    def __test_preprocessing(self, in_, expected, time_limit = 1.0):
        out_queue = Queue()

        preprocessor = Process(
            name = "PLY`s C preprocessor",
            target = preprocessing,
            args = (in_, out_queue)
        )

        preprocessor.start()

        try:
            out = out_queue.get(timeout = time_limit)
        except Empty:
            preprocessor.terminate()
            raise RuntimeError("Time limit exceeded!")
        else:
            self.assertMultiLineEqual(out, expected)

    def test_trigraph(self):
        expected = {
            "??=": "#",
            "??/": "\\",
            "??'": "^",
            "??(": "[",
            "??)": "]",
            "??!": "|",
            "??<": "{",
            "??>": "}",
            "??-": "~",
        }
        # Every entry of the table is covered, and no more.
        self.assertEqual(sorted(expected), sorted("??" + key for key in _trigraph_rep))
        for sequence, character in expected.items():
            self.assertEqual(trigraph(sequence), character, sequence)
            self.assertEqual(trigraph("a" + sequence + "b"), "a" + character + "b", sequence)

        self.assertEqual(
            trigraph("??=define ARR(x) x??(0??)"),
            "#define ARR(x) x[0]",
        )

    def test_trigraph_leaves_other_text_unchanged(self):
        for text in ("", "int main(void) { return 0; }", "??x", "??", "?=", "what??", "? ?="):
            self.assertEqual(trigraph(text), text, repr(text))

    def __group_lines(self, text):
        p = Preprocessor(lex())
        return [[t.value for t in line] for line in p.group_lines(text)]

    def test_group_lines_backslash_continuation(self):
        lines = self.__group_lines("#define A 1 \\\n + 2\nB\n")
        self.assertEqual(len(lines), 2)
        self.assertEqual("".join(lines[0]), "#define A 1  + 2\n\n")
        self.assertEqual(lines[1], ["B"])

    def test_group_lines_backslash_continuation_three_lines(self):
        lines = self.__group_lines("#define A 1 \\\n+ 2 \\\n+ 3\nB\n")
        self.assertEqual(len(lines), 2)
        # Each joined line leaves an empty line behind, so the newline count
        # (and the line numbers after the macro) stays the same.
        self.assertEqual("".join(lines[0]), "#define A 1 + 2 + 3\n\n\n")
        self.assertEqual(lines[1], ["B"])

    def test_group_lines_keeps_line_numbers(self):
        p = Preprocessor(lex())
        lines = list(p.group_lines("#define A 1 \\\n+ 2 \\\n+ 3\nB\n"))
        self.assertEqual([(t.value, t.lineno) for t in lines[1]], [("B", 4)])

    def test_group_lines_trailing_backslash_on_last_line(self):
        # There is no next line to join, so the backslash stays.
        lines = self.__group_lines("#define A 1 \\")
        self.assertEqual(["".join(line) for line in lines], ["#define A 1 \\"])

    def test_group_lines_without_continuation(self):
        lines = self.__group_lines("a\nb\nc\n")
        self.assertEqual(len(lines), 3)

    def test_continued_define_two_lines(self):
        # The #define takes two lines, so two empty lines come out before the
        # line that uses the macro.
        self.__test_preprocessing("""\
#define ADD(a, b) \\
    a + b
x = ADD(1, 2);
"""         , """\


x = 1 + 2;"""
        )

    def test_continued_define_three_lines(self):
        self.__test_preprocessing("""\
#define ADD3(a, b, c) \\
    a + \\
    b + c
x = ADD3(1, 2, 3);
"""         , """\



x = 1 +     2 + 3;"""
        )

    def test_trailing_backslash_on_last_line(self):
        # No line follows the backslash. The preprocessor must not raise,
        # and the backslash comes out as it went in.
        self.__test_preprocessing("""\
#define A 1
x = A; \\""", """\

x = 1; \\"""
        )

    def test_concatenation(self):
        self.__test_preprocessing("""\
#define a(x) x##_
#define b(x) _##x
#define c(x) _##x##_
#define d(x,y) _##x##y##_

a(i)
b(j)
c(k)
d(q,s)"""
            , """\





i_
_j
_k_
_qs_"""
        )

    def test_deadloop_macro(self):
        # If there is a word which equals to name of a parametrized macro, then
        # attempt to expand such word as a macro manages the parser to fall
        # into an infinite loop.

        self.__test_preprocessing("""\
#define a(x) x

a;"""
            , """\


a;"""
        )

    def test_index_error(self):
        # If there are no tokens after a word ("a") which equals to name of
        # a parameterized macro, then attempt to expand this word leads to
        # IndexError.

        self.__test_preprocessing("""\
#define a(x) x

a"""
            , """\


a"""
        )

main()
