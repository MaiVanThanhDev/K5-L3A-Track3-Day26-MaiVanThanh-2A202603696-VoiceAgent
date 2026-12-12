"""Hồi quy cho lỗi CLI học viên có thể gặp khi chạy trên Windows hoặc điền tài liệu."""

from __future__ import annotations

import os
import subprocess
import sys

from voice_agent.cli import count_todos

from .conftest import ROOT


def test_count_todos_counts_unfilled_cells_only():
    text = "Fail nếu còn chữ `TODO`.\n| STT | TODO | TODO |\nTODO: viết phần này"
    assert count_todos(text) == 3


def test_count_todos_ignores_explanation_in_backticks():
    assert count_todos("`voice-agent submission-check` fail nếu còn chữ `TODO`.") == 0


def test_templates_only_have_unfilled_cells_not_instruction_todo():
    """Sau khi điền hết ô bảng, câu hướng dẫn không được làm submission-check fail."""
    for rel in ("ARCHITECTURE.md", "docs/EVALUATION.md"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        head = text.split("\n## ", 1)[0]
        assert count_todos(head) == 0, rel


def test_cli_output_survives_non_utf8_console(tmp_path):
    """Redirect/pipe trên Windows (cp1252) không được làm CLI crash vì ký tự ✓ ✗."""
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "OPENAI_API_KEY": "sk-test-not-a-real-key"}
    env.pop("PYTHONUTF8", None)
    proc = subprocess.run(
        [sys.executable, "-m", "voice_agent.cli", "eval"],
        cwd=ROOT,
        env=env,
        capture_output=True,
    )
    assert b"UnicodeEncodeError" not in proc.stderr, proc.stderr.decode("utf-8", "replace")
    assert proc.returncode == 0



class _FakeModels:
    def __init__(self, ids):
        self._ids = ids

    def json(self):
        return {"data": [{"id": i} for i in self._ids]}


def test_missing_models_flags_deprecated_llm(base_env):
    from voice_agent.cli import missing_models
    from voice_agent.config import load_config

    cfg = load_config({**base_env, "LLM_MODEL": "gpt-4.1-nano"})
    ok = _FakeModels(["gpt-4.1-mini", "gpt-4o-transcribe", "gpt-realtime-2.1-mini"])
    assert missing_models(cfg, "openai", ok) == ["gpt-4.1-nano"]
    good = load_config(base_env)
    assert missing_models(good, "openai", ok) == []
    assert missing_models(good, "deepgram", ok) == []
