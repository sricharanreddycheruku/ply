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

    def test_stringification(self):
        self.__test_preprocessing("""\
#define STR(x) #x
STR(hello)"""
            # The directive line becomes an empty line.
            , '\n"hello"'
        )

    def test_stringification_doubles_backslashes(self):
        self.__test_preprocessing("""\
#define STR(x) #x
STR(a\\b)"""
            , '\n"a\\\\b"'
        )

    def test_token_pasting_between_arguments(self):
        self.__test_preprocessing("""\
#define CAT(a, b) a ## b
CAT(foo, bar)"""
            , """\

foobar"""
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
