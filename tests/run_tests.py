#!/usr/bin/env python3
"""
run_tests.py - Lance toute la suite de tests avec rapport.
Usage : python3 tests/run_tests.py
"""

import sys
import os
import time
import unittest
from pathlib import Path

# Forcer UTF-8 sur Windows pour éviter les UnicodeEncodeError
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass  # Python 3.8 sur certaines configs

TESTS_DIR = Path(__file__).parent
HOOKS_DIR  = TESTS_DIR.parent / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

ANSI = {
    "reset": "\033[0m", "bold": "\033[1m", "dim": "\033[2m",
    "green": "\033[32m", "red": "\033[31m", "yellow": "\033[33m", "cyan": "\033[36m",
}

def c(text, *codes):
    if not sys.stdout.isatty():
        return text
    return "".join(ANSI[k] for k in codes) + text + ANSI["reset"]


def main():
    sep = "=" * 60  # ASCII pur — compatible tous les OS

    print(c("\n" + sep, "dim"))
    print(c("  CLAUDE PROMPT OPTIMIZER -- Test Suite", "bold", "cyan"))
    print(c(sep, "dim"))

    loader = unittest.TestLoader()
    suite  = loader.discover(str(TESTS_DIR), pattern="test_*.py")

    total_tests = suite.countTestCases()
    print(c("\n  {} tests decouverts\n".format(total_tests), "dim"))

    start = time.time()
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    elapsed = time.time() - start

    print(c("\n" + sep, "dim"))
    passed  = total_tests - len(result.failures) - len(result.errors)
    failed  = len(result.failures)
    errored = len(result.errors)
    skipped = len(result.skipped)

    print(c("  OK  {} passes".format(passed), "green", "bold"), end="  ")
    if failed:
        print(c("FAIL  {} echoues".format(failed), "red", "bold"), end="  ")
    if errored:
        print(c("ERR  {} erreurs".format(errored), "red"), end="  ")
    if skipped:
        print(c("SKIP  {} ignores".format(skipped), "yellow"), end="  ")
    print()
    print(c("  Duree : {:.2f}s".format(elapsed), "dim"))

    if result.wasSuccessful():
        print(c("\n  Tous les tests passent -- le code est pret !\n", "green", "bold"))
    else:
        print(c("\n  Des tests ont echoue. Voir les details ci-dessus.\n", "red", "bold"))

    print(c(sep + "\n", "dim"))
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
