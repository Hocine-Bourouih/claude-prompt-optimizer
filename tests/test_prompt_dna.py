#!/usr/bin/env python3
"""
Tests for hooks/prompt_dna.py
Compatible with Windows / macOS / Linux
"""

import json
import os
import sys
import time
import tempfile
import unittest
from pathlib import Path

HOOKS_DIR = Path(__file__).parent.parent / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import prompt_dna as dna


class TestScanTechStack(unittest.TestCase):

    def _make_project(self, files):
        d = tempfile.mkdtemp()
        for rel_path, content in files.items():
            p = Path(d) / rel_path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        return d

    def test_detects_typescript_nextjs(self):
        d = self._make_project({
            "package.json": json.dumps({
                "dependencies": {"next": "^14.0.0", "react": "^18.0.0"},
                "devDependencies": {"tailwindcss": "^3.0.0", "vitest": "^1.0.0"}
            }),
            "tsconfig.json": "{}",
        })
        stack = dna.scan_tech_stack(d)
        self.assertEqual(stack["language"], "TypeScript")
        self.assertIn("Next.js 14.0.0", stack["frameworks"])
        self.assertIn("React 18.0.0", stack["frameworks"])
        self.assertIn("Tailwind CSS", stack["frameworks"])
        self.assertEqual(stack["test_framework"], "vitest")

    def test_detects_javascript_express(self):
        d = self._make_project({
            "package.json": json.dumps({
                "dependencies": {"express": "^4.18.0"},
            }),
        })
        stack = dna.scan_tech_stack(d)
        self.assertEqual(stack["language"], "JavaScript")
        self.assertIn("Express", stack["frameworks"])

    def test_detects_python(self):
        d = self._make_project({"pyproject.toml": "[tool.poetry]\nname = 'myapp'"})
        stack = dna.scan_tech_stack(d)
        self.assertEqual(stack["language"], "Python")

    def test_detects_go(self):
        d = self._make_project({"go.mod": "module myapp\ngo 1.21"})
        stack = dna.scan_tech_stack(d)
        self.assertEqual(stack["language"], "Go")

    def test_detects_rust(self):
        d = self._make_project({"Cargo.toml": '[package]\nname = "myapp"'})
        stack = dna.scan_tech_stack(d)
        self.assertEqual(stack["language"], "Rust")

    def test_empty_project(self):
        with tempfile.TemporaryDirectory() as d:
            stack = dna.scan_tech_stack(d)
            self.assertEqual(stack, {})

    def test_handles_malformed_package_json(self):
        d = self._make_project({"package.json": "NOT JSON"})
        stack = dna.scan_tech_stack(d)
        self.assertIsInstance(stack, dict)


class TestScanConventions(unittest.TestCase):

    def _make_project(self, files):
        d = tempfile.mkdtemp()
        for rel_path, content in files.items():
            p = Path(d) / rel_path
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        return d

    def test_detects_eslint(self):
        d = self._make_project({".eslintrc.json": '{"rules": {}}'})
        conv = dna.scan_conventions(d)
        self.assertEqual(conv["linter"], "ESLint")

    def test_detects_prettier_single_quotes(self):
        d = self._make_project({
            ".prettierrc.json": json.dumps({"singleQuote": True, "semi": False, "tabWidth": 2})
        })
        conv = dna.scan_conventions(d)
        self.assertEqual(conv["formatter"], "Prettier")
        self.assertEqual(conv["quotes"], "single")
        self.assertFalse(conv["semicolons"])
        self.assertEqual(conv["indent"], 2)

    def test_detects_claude_md(self):
        d = self._make_project({"CLAUDE.md": "# Project\nUse TypeScript strict."})
        conv = dna.scan_conventions(d)
        self.assertIn("claude_md_preview", conv)
        self.assertIn("TypeScript", conv["claude_md_preview"])

    def test_empty_project(self):
        with tempfile.TemporaryDirectory() as d:
            conv = dna.scan_conventions(d)
            self.assertEqual(conv, {})


class TestScanProjectStructure(unittest.TestCase):

    def test_detects_common_dirs(self):
        with tempfile.TemporaryDirectory() as d:
            for folder in ["src", "components", "lib", "api"]:
                (Path(d) / folder).mkdir()
            dirs = dna.scan_project_structure(d)
            self.assertIn("src", dirs)
            self.assertIn("components", dirs)
            self.assertIn("lib", dirs)
            self.assertIn("api", dirs)

    def test_ignores_non_standard_dirs(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "my_custom_folder").mkdir()
            dirs = dna.scan_project_structure(d)
            self.assertNotIn("my_custom_folder", dirs)

    def test_empty_project(self):
        with tempfile.TemporaryDirectory() as d:
            dirs = dna.scan_project_structure(d)
            self.assertEqual(dirs, [])


class TestBuildDNASummary(unittest.TestCase):

    def test_full_stack_summary(self):
        stack = {
            "language": "TypeScript",
            "frameworks": ["Next.js 14.0.0", "Tailwind CSS"],
            "test_framework": "vitest",
        }
        conventions = {"linter": "ESLint", "formatter": "Prettier"}
        git = {"branch": "feature/auth"}
        dirs = ["src", "components"]
        summary = dna.build_dna_summary(stack, conventions, git, dirs)
        self.assertIn("TypeScript", summary)
        self.assertIn("Next.js", summary)
        self.assertIn("vitest", summary)
        self.assertIn("ESLint", summary)
        self.assertIn("feature/auth", summary)

    def test_empty_inputs(self):
        summary = dna.build_dna_summary({}, {}, {}, [])
        self.assertEqual(summary, "")

    def test_partial_data(self):
        stack = {"language": "Python"}
        summary = dna.build_dna_summary(stack, {}, {}, [])
        self.assertIn("Python", summary)

    def test_uses_pipe_separator(self):
        stack = {"language": "Go"}
        git = {"branch": "main"}
        summary = dna.build_dna_summary(stack, {}, git, [])
        self.assertIn("|", summary)


class TestDNACache(unittest.TestCase):

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as d:
            data = {"summary": "Stack: Python", "stack": {"language": "Python"}}
            dna.save_dna(data, d)
            loaded = dna.load_dna(d)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded["summary"], "Stack: Python")

    def test_cache_miss_when_stale(self):
        with tempfile.TemporaryDirectory() as d:
            data = {"summary": "Stack: Python"}
            dna.save_dna(data, d)
            cache_path = Path(d) / ".claude/prompt-dna.json"
            old_time = time.time() - 1801
            try:
                os.utime(cache_path, (old_time, old_time))
            except OSError:
                self.skipTest("os.utime not supported on this platform")
            result = dna.load_dna(d)
            self.assertIsNone(result)

    def test_cache_miss_when_no_file(self):
        with tempfile.TemporaryDirectory() as d:
            result = dna.load_dna(d)
            self.assertIsNone(result)

    def test_creates_claude_dir(self):
        with tempfile.TemporaryDirectory() as d:
            dna.save_dna({"summary": "test"}, d)
            self.assertTrue((Path(d) / ".claude" / "prompt-dna.json").exists())


class TestScanGitContext(unittest.TestCase):

    def test_no_crash_outside_git_repo(self):
        with tempfile.TemporaryDirectory() as d:
            result = dna.scan_git_context(d)
            self.assertIsInstance(result, dict)

    def test_returns_dict(self):
        with tempfile.TemporaryDirectory() as d:
            result = dna.scan_git_context(d)
            self.assertIsInstance(result, dict)


class TestValidateCwd(unittest.TestCase):

    def test_rejects_nonexistent_path(self):
        result = dna._validate_cwd("/nonexistent/path/xyz")
        self.assertIsNone(result)

    def test_accepts_real_directory(self):
        with tempfile.TemporaryDirectory() as d:
            result = dna._validate_cwd(d)
            self.assertIsNotNone(result)


class TestHookEndToEnd(unittest.TestCase):

    def _run(self, cwd):
        import subprocess
        return subprocess.run(
            [sys.executable, str(HOOKS_DIR / "prompt_dna.py")],
            input=json.dumps({"cwd": cwd, "session_id": "test-abc"}),
            capture_output=True,
            text=True,
        )

    def test_exits_cleanly_on_empty_project(self):
        with tempfile.TemporaryDirectory() as d:
            result = self._run(d)
            self.assertEqual(result.returncode, 0)

    def test_exits_cleanly_on_nextjs_project(self):
        with tempfile.TemporaryDirectory() as d:
            pkg = Path(d) / "package.json"
            pkg.write_text(json.dumps({
                "dependencies": {"next": "^14.0.0"},
                "devDependencies": {"typescript": "^5.0.0"},
            }), encoding="utf-8")
            (Path(d) / "tsconfig.json").write_text("{}", encoding="utf-8")
            result = self._run(d)
            self.assertEqual(result.returncode, 0)
            self.assertIn("TypeScript", result.stdout)

    def test_uses_cache_on_second_run(self):
        with tempfile.TemporaryDirectory() as d:
            pkg = Path(d) / "package.json"
            pkg.write_text(json.dumps({"dependencies": {"next": "^14.0.0"}}), encoding="utf-8")
            (Path(d) / "tsconfig.json").write_text("{}", encoding="utf-8")
            self._run(d)  # First run -> creates cache
            result = self._run(d)  # Second run -> uses cache
            self.assertNotIn("Scanning project", result.stderr)


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
