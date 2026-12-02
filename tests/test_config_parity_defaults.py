"""The built-in defaults for the model and the concurrency cap (issue #1118)."""

import importlib

import devclaw.config as config


def test_exec_model_and_concurrency_defaults(monkeypatch):
    monkeypatch.delenv("DEVCLAW_EXEC_MODEL", raising=False)
    monkeypatch.delenv("DEVCLAW_MAX_CONCURRENT", raising=False)
    try:
        cfg = importlib.reload(config)
        assert cfg.EXEC_MODEL == "claude-sonnet-5-5"
        assert cfg.GLOBAL_MAX_CONCURRENT == 2
    finally:
        monkeypatch.undo()
        importlib.reload(config)
