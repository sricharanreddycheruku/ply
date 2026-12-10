# Contributing

This project accepts bug fixes and Python-version compatibility fixes only.
New features and behavior changes to `lex.py` or `yacc.py` are out of scope.

- Every fix needs a test in `test/`.
- Comment with your intended approach so we can avoid duplicate work.
- AI assistance is allowed, but you are responsible for understanding and testing the contribution. Disclose substantial assistance in the PR description.
- Run both suites before sending a change:

      python -m pip install .
      cd test
      python testlex.py
      python testyacc.py

- Keep changes small and describe the problem they fix.
