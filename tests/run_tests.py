#!/usr/bin/env python3
"""
run_tests.py — Lance toute la suite de tests avec rapport coloré.
Usage : python3 tests/run_tests.py
"""

import sys
import os
import time
import unittest
from pathlib import Path

TESTS_DIR  = Path(__file__).parent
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
    sep = "═" * 60
    print(c(f"\n{sep}", "dim"))
    print(c("  ⚡ CLAUDE PROMPT OPTIMIZER — Test Suite", "bold", "cyan"))
    print(c(sep, "dim"))

    # Découverte automatique de tous les tests
    loader = unittest.TestLoader()
    suite  = loader.discover(str(TESTS_DIR), pattern="test_*.py")

    total_tests = suite.countTestCases()
    print(c(f"\n  📋 {total_tests} tests découverts\n", "dim"))

    # Lancer les tests
    start = time.time()
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    elapsed = time.time() - start

    # Rapport final
    print(c(f"\n{sep}", "dim"))
    passed  = total_tests - len(result.failures) - len(result.errors)
    failed  = len(result.failures)
    errored = len(result.errors)
    skipped = len(result.skipped)

    print(c(f"  ✅ {passed} passés", "green", "bold"), end="  ")
    if failed:
        print(c(f"❌ {failed} échoués", "red", "bold"), end="  ")
    if errored:
        print(c(f"💥 {errored} erreurs", "red"), end="  ")
    if skipped:
        print(c(f"⏭  {skipped} ignorés", "yellow"), end="  ")
    print()
    print(c(f"  ⏱  Durée : {elapsed:.2f}s", "dim"))

    if result.wasSuccessful():
        print(c("\n  🎉 Tous les tests passent — le code est prêt !\n", "green", "bold"))
    else:
        print(c("\n  ⚠️  Des tests ont échoué. Voir les détails ci-dessus.\n", "red", "bold"))

    print(c(sep + "\n", "dim"))
    sys.exit(0 if result.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
