# Changelog

Releases before 3.12.0 are recorded in the `CHANGES` file.

## 3.12.0

First release of this maintained line. It is built from PLY 3.11 (the last
release on PyPI), not from the 2022 rewrite on the dabeaz/ply master branch,
which removed `lex(optimize=...)`, `yacc(tabmodule=...)` and the `ply.cpp`,
`ply.ctokens` and `ply.ygen` modules that dependents still use.

Changes:

- Tests: `assert_`, removed from `unittest` in Python 3.12, is replaced by
  `assertTrue` in `test/testlex.py` and `test/testyacc.py`.
- Tests: the removed `imp` module is no longer used to find cached bytecode
  paths, and `importlib.util.cache_from_source()` is called without the
  argument that Python 3.15 rejects (dabeaz/ply#318).
- Tests: `unittest.main()` only runs when the test files are executed as
  scripts, so they can be imported by other runners (dabeaz/ply#308).
- Tests: raw string for `'\#'` in `test/testlex.py`, which removes a
  SyntaxWarning on current Python versions (dabeaz/ply#307).
- Packaging: `pyproject.toml` replaces `setup.py` and `setup.cfg`; the license
  is declared as BSD-3-Clause (as in the source file headers) and a LICENSE
  file is included.
- Version: `ply.__version__` is now `3.12.0`.
- Python support: the package declares `requires-python >=3.8`. The test
  suite passes on CPython 3.8 to 3.15 and PyPy 3.10 and 3.11.
- CI and release workflows added (GitHub Actions, PyPI trusted publishing).
- Python 2 is no longer supported.

No change to `ply/lex.py`, `ply/yacc.py`, `ply/cpp.py`, `ply/ctokens.py` or
`ply/ygen.py`.
