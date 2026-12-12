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

def make_preprocessor():
    p = Preprocessor(lex())
    # parse() sets the source name; these tests call the helpers directly.
    p.source = "test.c"
    p.errors = []
    p.error = lambda source, line, msg: p.errors.append((source, line, msg))
    return p

def tokenize(p, text):
    p.lexer.input(text)
    p.lexer.lineno = 1
    tokens = []
    while True:
        tok = p.lexer.token()
        if not tok:
            break
        tokens.append(tok)
    return tokens

def values(tokens):
    return [t.value for t in tokens]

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

    def __define(self, text):
        p = Preprocessor(lex())
        p.define(text)
        return p

    def test_define_empty_macro(self):
        p = self.__define("A")
        macro = p.macros["A"]
        self.assertEqual(macro.name, "A")
        self.assertEqual(macro.value, [])
        self.assertIsNone(macro.arglist)

    def test_define_object_like_macro(self):
        p = self.__define("B 42")
        macro = p.macros["B"]
        self.assertEqual("".join(t.value for t in macro.value), "42")
        self.assertIsNone(macro.arglist)
        self.assertFalse(macro.variadic)

    def test_define_function_like_macro(self):
        p = self.__define("ADD(x, y) x + y")
        macro = p.macros["ADD"]
        self.assertEqual(macro.arglist, ["x", "y"])
        self.assertFalse(macro.variadic)
        self.assertEqual("".join(t.value for t in macro.value), "x + y")

    def test_define_variadic_macro(self):
        p = self.__define("LOG(fmt, ...) fmt")
        macro = p.macros["LOG"]
        self.assertTrue(macro.variadic)
        self.assertEqual(macro.arglist, ["fmt", "__VA_ARGS__"])
        self.assertEqual(macro.arglist[-1], "__VA_ARGS__")

    def test_undef(self):
        p = self.__define("A")
        p.undef(p.tokenize("A"))
        self.assertNotIn("A", p.macros)
        # A name that was never defined is ignored.
        p.undef(p.tokenize("NEVER_DEFINED"))
        self.assertNotIn("NEVER_DEFINED", p.macros)

    def test_if_defined_parenthesized_when_defined(self):
        self.__test_preprocessing("""\
#define A
#if defined(A)
yes
#else
no
#endif"""
            , """\


yes

"""
        )

    def test_if_defined_parenthesized_when_undefined(self):
        self.__test_preprocessing("""\
#if defined(A)
yes
#else
no
#endif"""
            , """\


no
"""
        )

    def test_if_defined_without_parentheses_when_defined(self):
        self.__test_preprocessing("""\
#define A
#if defined A
yes
#else
no
#endif"""
            , """\


yes

"""
        )

    def test_if_defined_without_parentheses_when_undefined(self):
        self.__test_preprocessing("""\
#if defined A
yes
#else
no
#endif"""
            , """\


no
"""
        )

    def test_if_not_defined_when_defined(self):
        self.__test_preprocessing("""\
#define A
#if !defined(A)
yes
#else
no
#endif"""
            , """\



no
"""
        )

    def test_if_not_defined_when_undefined(self):
        self.__test_preprocessing("""\
#if !defined(A)
yes
#else
no
#endif"""
            , """\

yes

"""
        )

    def test_if_defined_combined_when_only_one_defined(self):
        self.__test_preprocessing("""\
#define A
#if defined(A) && defined(B)
yes
#else
no
#endif"""
            , """\



no
"""
        )

    def test_if_defined_combined_when_both_defined(self):
        self.__test_preprocessing("""\
#define A
#define B
#if defined(A) && defined(B)
yes
#else
no
#endif"""
            , """\



yes

"""
        )

    def test_ifdef_when_defined(self):
        self.__test_preprocessing("""\
#define A
#ifdef A
yes
#else
no
#endif"""
            , """\


yes

"""
        )

    def test_ifdef_when_undefined(self):
        self.__test_preprocessing("""\
#ifdef A
yes
#else
no
#endif"""
            , """\


no
"""
        )

    def test_ifndef_when_defined(self):
        self.__test_preprocessing("""\
#define A
#ifndef A
yes
#else
no
#endif"""
            , """\



no
"""
        )

    def test_ifndef_when_undefined(self):
        self.__test_preprocessing("""\
#ifndef A
yes
#else
no
#endif"""
            , """\

yes

"""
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

    def test_collect_args(self):
        p = make_preprocessor()
        tokens = tokenize(p, "(a, (b, c), d) rest")
        end, args, positions = p.collect_args(tokens)
        self.assertEqual([values(arg) for arg in args], [["a"], ["(", "b", ",", " ", "c", ")"], ["d"]])
        # end points just past the closing ')'.
        self.assertEqual(values(tokens[end:]), [" ", "rest"])
        self.assertEqual(positions, [1, 3, 11, 13])
        self.assertEqual(p.errors, [])

    def test_collect_args_skips_leading_whitespace(self):
        p = make_preprocessor()
        end, args, positions = p.collect_args(tokenize(p, " (a)"))
        self.assertEqual((end, [values(arg) for arg in args], positions), (4, [["a"]], [2, 3]))
        self.assertEqual(p.errors, [])

    def test_collect_args_empty(self):
        p = make_preprocessor()
        self.assertEqual(p.collect_args(tokenize(p, "()")), (2, [], [1]))
        self.assertEqual(p.errors, [])

    def test_collect_args_missing_open_paren(self):
        p = make_preprocessor()
        self.assertEqual(p.collect_args(tokenize(p, "x)")), (0, [], []))
        self.assertEqual(p.errors, [("test.c", 1, "Missing '(' in macro arguments")])

    def test_collect_args_missing_close_paren(self):
        p = make_preprocessor()
        self.assertEqual(p.collect_args(tokenize(p, "(a, (b)")), (0, [], []))
        self.assertEqual(p.errors, [("test.c", 1, "Missing ')' in macro arguments")])

main()
