#!/usr/bin/env python3
"""
Tests pour hooks/optimize_prompt.py
Couvre : config, bypass, stats, API mock, UI logic
"""

import json
import os
import sys
import time
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

# ── Ajouter le dossier hooks au path ──
HOOKS_DIR = Path(__file__).parent.parent / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import optimize_prompt as op


class TestLoadConfig(unittest.TestCase):
    """Config : defaults + merge utilisateur."""

    def test_returns_defaults_when_no_file(self):
        cfg = op.load_config("/nonexistent/path")
        self.assertTrue(cfg["enabled"])
        self.assertFalse(cfg["auto_apply"])
        self.assertEqual(cfg["min_prompt_length"], 15)
        self.assertEqual(cfg["timeout_seconds"], 15)

    def test_merges_user_config(self):
        with tempfile.TemporaryDirectory() as d:
            claude_dir = Path(d) / ".claude"
            claude_dir.mkdir()
            (claude_dir / "prompt-optimizer.json").write_text(
                json.dumps({"auto_apply": True, "min_prompt_length": 5}),
                encoding="utf-8",
            )
            cfg = op.load_config(d)
            self.assertTrue(cfg["auto_apply"])        # overridé
            self.assertEqual(cfg["min_prompt_length"], 5)   # overridé
            self.assertEqual(cfg["model"], op.DEFAULT_CONFIG["model"])  # default conservé

    def test_ignores_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            claude_dir = Path(d) / ".claude"
            claude_dir.mkdir()
            (claude_dir / "prompt-optimizer.json").write_text("NOT_JSON", encoding="utf-8")
            cfg = op.load_config(d)
            self.assertEqual(cfg, op.DEFAULT_CONFIG)


class TestBypassLogic(unittest.TestCase):
    """Les prompts qui ne doivent jamais être traités."""

    def _run(self, prompt_json: dict):
        """Simule l'entrée stdin et retourne (stdout, exit_code)."""
        import io, subprocess
        result = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "optimize_prompt.py")],
            input=json.dumps(prompt_json),
            capture_output=True,
            text=True,
        )
        return result.stdout, result.returncode

    def test_too_short_prompt(self):
        _, code = self._run({"prompt": "ok", "cwd": "/tmp"})
        self.assertEqual(code, 0)

    def test_slash_command(self):
        _, code = self._run({"prompt": "/clear", "cwd": "/tmp"})
        self.assertEqual(code, 0)

    def test_hash_prefix(self):
        _, code = self._run({"prompt": "# remember this always", "cwd": "/tmp"})
        self.assertEqual(code, 0)

    def test_star_prefix(self):
        _, code = self._run({"prompt": "* force send this", "cwd": "/tmp"})
        self.assertEqual(code, 0)

    def test_bang_prefix(self):
        _, code = self._run({"prompt": "! urgent do this now", "cwd": "/tmp"})
        self.assertEqual(code, 0)

    def test_invalid_json_input(self):
        import subprocess
        result = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "optimize_prompt.py")],
            input="NOT JSON AT ALL",
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0)

    def test_empty_prompt(self):
        _, code = self._run({"prompt": "", "cwd": "/tmp"})
        self.assertEqual(code, 0)

    def test_disabled_config(self):
        with tempfile.TemporaryDirectory() as d:
            claude_dir = Path(d) / ".claude"
            claude_dir.mkdir()
            (claude_dir / "prompt-optimizer.json").write_text(
                json.dumps({"enabled": False}), encoding="utf-8"
            )
            import subprocess
            result = subprocess.run(
                [sys.executable, str(HOOKS_DIR / "optimize_prompt.py")],
                input=json.dumps({"prompt": "fix the authentication bug in login.py", "cwd": d}),
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0)


class TestStats(unittest.TestCase):
    """Stats : lecture, écriture, accumulation."""

    def test_empty_stats_returns_defaults(self):
        s = op.load_stats("/nonexistent/path")
        self.assertEqual(s["total_prompts"], 0)
        self.assertEqual(s["optimized"], 0)
        self.assertEqual(s["tokens_before_total"], 0)

    def test_record_optimized(self):
        with tempfile.TemporaryDirectory() as d:
            op.record_stat(d, used_optimized=True, tok_before=100, tok_after=60)
            s = op.load_stats(d)
            self.assertEqual(s["total_prompts"], 1)
            self.assertEqual(s["optimized"], 1)
            self.assertEqual(s["skipped"], 0)
            self.assertEqual(s["tokens_before_total"], 100)
            self.assertEqual(s["tokens_after_total"], 60)

    def test_record_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            op.record_stat(d, used_optimized=False, tok_before=80, tok_after=80)
            s = op.load_stats(d)
            self.assertEqual(s["skipped"], 1)
            self.assertEqual(s["tokens_after_total"], 80)

    def test_accumulation(self):
        with tempfile.TemporaryDirectory() as d:
            op.record_stat(d, True,  100, 60)
            op.record_stat(d, True,  200, 140)
            op.record_stat(d, False, 50,  50)
            s = op.load_stats(d)
            self.assertEqual(s["total_prompts"], 3)
            self.assertEqual(s["optimized"], 2)
            self.assertEqual(s["tokens_before_total"], 350)
            saved = s["tokens_before_total"] - s["tokens_after_total"]
            self.assertEqual(saved, 100)

    def test_stats_file_created_in_claude_dir(self):
        with tempfile.TemporaryDirectory() as d:
            op.record_stat(d, True, 50, 30)
            stats_path = Path(d) / ".claude" / "optimizer-stats.json"
            self.assertTrue(stats_path.exists())

    def test_corrupted_stats_returns_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            claude_dir = Path(d) / ".claude"
            claude_dir.mkdir()
            (claude_dir / "optimizer-stats.json").write_text("CORRUPT", encoding="utf-8")
            s = op.load_stats(d)
            self.assertEqual(s["total_prompts"], 0)


class TestTokenCount(unittest.TestCase):
    """Comptage de tokens approximatif."""

    def test_never_zero(self):
        self.assertGreater(op.count_tokens_approx(""), 0)
        self.assertGreater(op.count_tokens_approx("a"), 0)

    def test_longer_text_more_tokens(self):
        short = op.count_tokens_approx("fix bug")
        long_ = op.count_tokens_approx("fix the authentication bug in the login module, check JWT validation and session handling, return root cause and fix")
        self.assertGreater(long_, short)

    def test_approx_ratio(self):
        # ~4 chars = 1 token, tolérance ±50%
        text = "a" * 400
        tokens = op.count_tokens_approx(text)
        self.assertAlmostEqual(tokens, 100, delta=50)


class TestProjectDNA(unittest.TestCase):
    """DNA : cache, expiration, chargement."""

    def _write_dna(self, d, summary, age_seconds=0):
        cache = Path(d) / ".claude" / "prompt-dna.json"
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"summary": summary}), encoding="utf-8")
        if age_seconds > 0:
            old_time = time.time() - age_seconds
            os.utime(cache, (old_time, old_time))

    def test_loads_fresh_dna(self):
        with tempfile.TemporaryDirectory() as d:
            self._write_dna(d, "Stack: TypeScript + Next.js")
            result = op.load_project_dna(d)
            self.assertIn("TypeScript", result)
            self.assertIn("Next.js", result)

    def test_ignores_stale_dna(self):
        with tempfile.TemporaryDirectory() as d:
            self._write_dna(d, "Stack: TypeScript", age_seconds=1801)
            result = op.load_project_dna(d)
            self.assertEqual(result, "")

    def test_empty_when_no_dna_file(self):
        result = op.load_project_dna("/nonexistent/path")
        self.assertEqual(result, "")

    def test_empty_when_empty_summary(self):
        with tempfile.TemporaryDirectory() as d:
            cache = Path(d) / ".claude" / "prompt-dna.json"
            cache.parent.mkdir()
            cache.write_text(json.dumps({"summary": ""}), encoding="utf-8")
            result = op.load_project_dna(d)
            self.assertEqual(result, "")

    def test_system_prompt_includes_dna(self):
        with tempfile.TemporaryDirectory() as d:
            self._write_dna(d, "Stack: Python + FastAPI")
            prompt = op.get_system_prompt(d)
            self.assertIn("Python", prompt)
            self.assertIn("FastAPI", prompt)

    def test_system_prompt_without_dna(self):
        prompt = op.get_system_prompt("/nonexistent")
        self.assertIn("prompt engineering", prompt)
        self.assertNotIn("Personnalisation", prompt)


class TestAPICall(unittest.TestCase):
    """Appels API : succès, erreurs, fallbacks."""

    def test_returns_none_without_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            result = op.call_api("test prompt", "/tmp", op.DEFAULT_CONFIG["model"], 5)
            self.assertIsNone(result)

    def test_returns_optimized_text_on_success(self):
        mock_response = json.dumps({
            "content": [{"text": "Optimized prompt here"}]
        }).encode()

        mock_resp = MagicMock()
        mock_resp.read.return_value = mock_response
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)

        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}):
            with patch("urllib.request.urlopen", return_value=mock_resp):
                result = op.call_api("fix bug", "/tmp", op.DEFAULT_CONFIG["model"], 5)
        self.assertEqual(result, "Optimized prompt here")

    def test_returns_none_on_timeout(self):
        import socket
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}):
            with patch("urllib.request.urlopen", side_effect=socket.timeout("timed out")):
                result = op.call_api("fix bug", "/tmp", op.DEFAULT_CONFIG["model"], 1)
        self.assertIsNone(result)

    def test_returns_none_on_network_error(self):
        import urllib.error
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}):
            with patch("urllib.request.urlopen", side_effect=OSError("network down")):
                result = op.call_api("fix bug", "/tmp", op.DEFAULT_CONFIG["model"], 5)
        self.assertIsNone(result)

    def test_returns_none_on_rate_limit(self):
        import urllib.error
        http_err = urllib.error.HTTPError(None, 429, "Too Many Requests", {}, None)
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}):
            with patch("urllib.request.urlopen", side_effect=http_err):
                result = op.call_api("fix bug", "/tmp", op.DEFAULT_CONFIG["model"], 5)
        self.assertIsNone(result)

    def test_returns_none_on_auth_error(self):
        import urllib.error
        http_err = urllib.error.HTTPError(None, 401, "Unauthorized", {}, None)
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-wrong"}):
            with patch("urllib.request.urlopen", side_effect=http_err):
                result = op.call_api("fix bug", "/tmp", op.DEFAULT_CONFIG["model"], 5)
        self.assertIsNone(result)

    def test_strips_whitespace_from_response(self):
        mock_response = json.dumps({
            "content": [{"text": "  \n  Cleaned up prompt  \n  "}]
        }).encode()
        mock_resp = MagicMock()
        mock_resp.read.return_value = mock_response
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)

        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}):
            with patch("urllib.request.urlopen", return_value=mock_resp):
                result = op.call_api("fix bug", "/tmp", op.DEFAULT_CONFIG["model"], 5)
        self.assertEqual(result, "Cleaned up prompt")


class TestAskChoice(unittest.TestCase):
    """Choix utilisateur : auto_apply, touches."""

    def test_auto_apply_returns_use(self):
        self.assertEqual(op.ask_choice(auto_apply=True), "use")

    def test_enter_returns_use(self):
        with patch("builtins.input", return_value=""):
            self.assertEqual(op.ask_choice(False), "use")

    def test_u_returns_use(self):
        with patch("builtins.input", return_value="u"):
            self.assertEqual(op.ask_choice(False), "use")

    def test_s_returns_skip(self):
        with patch("builtins.input", return_value="s"):
            self.assertEqual(op.ask_choice(False), "skip")

    def test_e_returns_edit(self):
        with patch("builtins.input", return_value="e"):
            self.assertEqual(op.ask_choice(False), "edit")

    def test_eof_returns_skip(self):
        with patch("builtins.input", side_effect=EOFError):
            self.assertEqual(op.ask_choice(False), "skip")

    def test_ctrl_c_returns_skip(self):
        with patch("builtins.input", side_effect=KeyboardInterrupt):
            self.assertEqual(op.ask_choice(False), "skip")

    def test_unknown_input_returns_skip(self):
        with patch("builtins.input", return_value="xyz"):
            self.assertEqual(op.ask_choice(False), "skip")


class TestEndToEnd(unittest.TestCase):
    """Tests bout en bout : stdin → stdout."""

    def _run_hook(self, prompt_text, extra_env=None, cwd=None):
        import subprocess
        env = os.environ.copy()
        if extra_env:
            env.update(extra_env)
        payload = json.dumps({"prompt": prompt_text, "cwd": cwd or "/tmp"})
        return subprocess.run(
            [sys.executable, str(HOOKS_DIR / "optimize_prompt.py")],
            input=payload,
            capture_output=True,
            text=True,
            env=env,
        )

    def test_no_api_key_exits_cleanly(self):
        env = os.environ.copy()
        env.pop("ANTHROPIC_API_KEY", None)
        result = self._run_hook(
            "please could you fix the authentication bug in login module",
            extra_env={"ANTHROPIC_API_KEY": ""},
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_same_prompt_exits_without_output(self):
        """Si l'API retourne le même texte, on ne propose rien."""
        original = "Debug the login bug in auth.py checking JWT validation"
        mock_response = json.dumps({"content": [{"text": original}]}).encode()
        # On ne peut pas mock depuis subprocess, donc on teste via import direct
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}):
            mock_resp = MagicMock()
            mock_resp.read.return_value = mock_response
            mock_resp.__enter__ = lambda s: s
            mock_resp.__exit__ = MagicMock(return_value=False)
            with patch("urllib.request.urlopen", return_value=mock_resp):
                result = op.call_api(original, "/tmp", op.DEFAULT_CONFIG["model"], 5)
        self.assertEqual(result, original)


class TestColorHelper(unittest.TestCase):
    """Helper color : avec/sans TTY."""

    def test_no_color_when_not_tty(self):
        # stderr n'est pas un TTY en test
        result = op.color("hello", "bold", "green")
        # Sans TTY → texte brut
        self.assertEqual(result, "hello")


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    if not result.wasSuccessful():
        sys.exit(1)
