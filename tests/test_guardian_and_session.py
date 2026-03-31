#!/usr/bin/env python3
"""
Tests pour hooks/compaction_guardian.py et hooks/session_start.py
Couvre : lecture transcript, sauvegarde mémoire, réinjection
"""

import json
import os
import sys
import time
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

HOOKS_DIR = Path(__file__).parent.parent / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import compaction_guardian as cg
import session_start as ss


# ══════════════════════════════════════════════
# COMPACTION GUARDIAN
# ══════════════════════════════════════════════

class TestReadTranscript(unittest.TestCase):
    """Lecture du transcript JSONL de session."""

    def _make_transcript(self, d, messages):
        path = Path(d) / "transcript.jsonl"
        with open(path, "w", encoding="utf-8") as f:
            for m in messages:
                f.write(json.dumps(m) + "\n")
        return str(path)

    def test_reads_simple_transcript(self):
        with tempfile.TemporaryDirectory() as d:
            path = self._make_transcript(d, [
                {"role": "user", "content": "fix the bug in auth.py"},
                {"role": "assistant", "content": "I found the issue in JWT validation"},
            ])
            result = cg.read_transcript(path)
            self.assertIsNotNone(result)
            self.assertIn("fix the bug", result)
            self.assertIn("JWT", result)

    def test_returns_none_for_missing_file(self):
        result = cg.read_transcript("/nonexistent/path/transcript.jsonl")
        self.assertIsNone(result)

    def test_returns_none_for_empty_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "empty.jsonl"
            path.write_text("", encoding="utf-8")
            result = cg.read_transcript(str(path))
            self.assertIsNone(result)

    def test_handles_content_as_list(self):
        """Le contenu peut être une liste de blocs (format Claude)."""
        with tempfile.TemporaryDirectory() as d:
            path = self._make_transcript(d, [{
                "role": "assistant",
                "content": [
                    {"type": "text", "text": "Here is the fix"},
                    {"type": "text", "text": " using TypeScript strict mode"},
                ]
            }])
            result = cg.read_transcript(str(path))
            self.assertIsNotNone(result)
            self.assertIn("Here is the fix", result)

    def test_skips_malformed_lines(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "mixed.jsonl"
            path.write_text(
                'NOT JSON\n{"role":"user","content":"valid message"}\nALSO BAD\n',
                encoding="utf-8"
            )
            result = cg.read_transcript(str(path))
            self.assertIsNotNone(result)
            self.assertIn("valid message", result)

    def test_limits_to_last_30_messages(self):
        with tempfile.TemporaryDirectory() as d:
            messages = [{"role": "user", "content": f"message {i}"} for i in range(50)]
            path = self._make_transcript(d, messages)
            result = cg.read_transcript(str(path))
            # Doit contenir les derniers messages
            self.assertIn("message 49", result)
            # Ne doit PAS contenir les tout premiers (tronqué à 30)
            self.assertNotIn("message 0", result)


class TestSaveMemory(unittest.TestCase):
    """Sauvegarde de la mémoire de session."""

    def test_creates_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = cg.save_memory("## Stack\n- TypeScript + Next.js", d)
            self.assertTrue(path.exists())

    def test_file_in_claude_dir(self):
        with tempfile.TemporaryDirectory() as d:
            path = cg.save_memory("test content", d)
            self.assertEqual(path.parent.name, ".claude")

    def test_includes_timestamp(self):
        with tempfile.TemporaryDirectory() as d:
            path = cg.save_memory("some memory", d)
            content = path.read_text(encoding="utf-8")
            self.assertIn("Sauvegardé le", content)

    def test_includes_memory_content(self):
        with tempfile.TemporaryDirectory() as d:
            memory_text = "## Stack\n- TypeScript + Next.js\n## Conventions\n- single quotes"
            path = cg.save_memory(memory_text, d)
            content = path.read_text(encoding="utf-8")
            self.assertIn("TypeScript", content)
            self.assertIn("single quotes", content)

    def test_creates_parent_dir_if_missing(self):
        with tempfile.TemporaryDirectory() as d:
            nested = Path(d) / "deep" / "nested"
            nested.mkdir(parents=True)
            # .claude n'existe pas encore dans nested
            path = cg.save_memory("content", str(nested))
            self.assertTrue(path.exists())

    def test_overwrites_existing_file(self):
        with tempfile.TemporaryDirectory() as d:
            cg.save_memory("first version", d)
            cg.save_memory("second version", d)
            path = Path(d) / ".claude" / "session-memory.md"
            content = path.read_text(encoding="utf-8")
            self.assertIn("second version", content)
            self.assertNotIn("first version", content)


class TestExtractMemory(unittest.TestCase):
    """Extraction IA de la mémoire (avec mock API)."""

    def test_returns_none_without_api_key(self):
        env = os.environ.copy()
        env.pop("ANTHROPIC_API_KEY", None)
        with patch.dict(os.environ, env, clear=True):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            result = cg.extract_memory("some transcript text")
        self.assertIsNone(result)

    def test_returns_extracted_memory_on_success(self):
        mock_response = json.dumps({
            "content": [{"text": "## Stack\n- TypeScript + Next.js\n## Décisions\n- Use JWT"}]
        }).encode()
        mock_resp = MagicMock()
        mock_resp.read.return_value = mock_response
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)

        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}):
            with patch("urllib.request.urlopen", return_value=mock_resp):
                result = cg.extract_memory("USER: fix bug\nASSISTANT: done")
        self.assertIsNotNone(result)
        self.assertIn("TypeScript", result)

    def test_returns_none_on_api_failure(self):
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-ant-test"}):
            with patch("urllib.request.urlopen", side_effect=OSError("network error")):
                result = cg.extract_memory("some text")
        self.assertIsNone(result)


class TestGuardianEndToEnd(unittest.TestCase):
    """Hook PreCompact complet."""

    def _run(self, payload):
        import subprocess
        return subprocess.run(
            [sys.executable, str(HOOKS_DIR / "compaction_guardian.py")],
            input=json.dumps(payload),
            capture_output=True, text=True,
        )

    def test_exits_cleanly_without_transcript(self):
        result = self._run({"cwd": "/tmp", "transcript_path": "/nonexistent.jsonl"})
        self.assertEqual(result.returncode, 0)

    def test_exits_cleanly_on_invalid_json(self):
        import subprocess
        result = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "compaction_guardian.py")],
            input="NOT JSON",
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0)

    def test_exits_cleanly_without_api_key(self):
        with tempfile.TemporaryDirectory() as d:
            # Créer un vrai transcript
            t = Path(d) / "t.jsonl"
            t.write_text('{"role":"user","content":"fix bug"}\n', encoding="utf-8")
            env = os.environ.copy()
            env["ANTHROPIC_API_KEY"] = ""
            import subprocess
            result = subprocess.run(
                [sys.executable, str(HOOKS_DIR / "compaction_guardian.py")],
                input=json.dumps({"cwd": d, "transcript_path": str(t)}),
                capture_output=True, text=True, env=env,
            )
            self.assertEqual(result.returncode, 0)


# ══════════════════════════════════════════════
# SESSION START
# ══════════════════════════════════════════════

class TestSessionStart(unittest.TestCase):
    """Chargement de la mémoire au démarrage de session."""

    def _run(self, cwd):
        import subprocess
        return subprocess.run(
            [sys.executable, str(HOOKS_DIR / "session_start.py")],
            input=json.dumps({"cwd": cwd, "session_id": "test-xyz"}),
            capture_output=True, text=True,
        )

    def test_no_output_when_no_memory(self):
        with tempfile.TemporaryDirectory() as d:
            result = self._run(d)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_injects_memory_when_file_exists(self):
        with tempfile.TemporaryDirectory() as d:
            memory_path = Path(d) / ".claude" / "session-memory.md"
            memory_path.parent.mkdir()
            memory_path.write_text(
                "# Session Memory\n## Stack\n- TypeScript + Next.js",
                encoding="utf-8",
            )
            result = self._run(d)
            self.assertEqual(result.returncode, 0)
            self.assertIn("SESSION MEMORY", result.stdout)
            self.assertIn("TypeScript", result.stdout)

    def test_ignores_old_memory(self):
        with tempfile.TemporaryDirectory() as d:
            memory_path = Path(d) / ".claude" / "session-memory.md"
            memory_path.parent.mkdir()
            memory_path.write_text("# Old memory", encoding="utf-8")
            # Vieillir le fichier de 8 jours
            old_time = time.time() - (8 * 86400)
            os.utime(memory_path, (old_time, old_time))
            result = self._run(d)
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_exits_cleanly_on_invalid_json(self):
        import subprocess
        result = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "session_start.py")],
            input="INVALID JSON",
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0)


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    if not result.wasSuccessful():
        sys.exit(1)
