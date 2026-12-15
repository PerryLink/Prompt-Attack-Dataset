"""CLI 辅助函数测试"""
from prompt_attack_dataset.cli import _resolve_api_key


def test_resolve_api_key_prefers_explicit_argument(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "from-env")
    assert _resolve_api_key("openai", "explicit") == "explicit"


def test_resolve_api_key_reads_provider_env(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-env")
    assert _resolve_api_key("anthropic", None) == "anthropic-env"


def test_resolve_api_key_returns_none_when_missing(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert _resolve_api_key("openai", None) is None
