"""How RAVAN finds the AI tools on a computer it has never seen."""
from app import providers


def test_tool_installed_after_ravan_started_is_found(tmp_path, monkeypatch):
    """winget/npm add the tool's folder to the registry PATH; the running server's own PATH doesn't have it."""
    (tmp_path / "zz-ravan-test-cli.cmd").write_text("@echo off\n")
    monkeypatch.setattr(providers, "_registry_paths", lambda: [])
    assert providers._which("zz-ravan-test-cli") is None
    monkeypatch.setattr(providers, "_registry_paths", lambda: [str(tmp_path)])
    assert providers._which("zz-ravan-test-cli").lower().endswith("zz-ravan-test-cli.cmd")


def test_codex_app_found_when_its_saved_path_is_stale(tmp_path, monkeypatch):
    """After a Codex app update, config.toml can point at the old version folder."""
    (tmp_path / ".codex").mkdir()
    (tmp_path / ".codex/config.toml").write_text("CODEX_CLI_PATH = 'C:\\gone\\codex.exe'\n", encoding="utf-8")
    monkeypatch.setattr(providers, "HOME", tmp_path)
    monkeypatch.delenv("RAVAN_CODEX_EXE", raising=False)
    app = tmp_path / "codex.exe"
    app.write_text("")
    monkeypatch.setattr(providers, "_store_app_exe", lambda pkg, rel: str(app) if pkg == "OpenAI.Codex" else None)
    assert providers.CodexProvider().executable() == str(app)


def test_env_variable_wins(tmp_path, monkeypatch):
    exe = tmp_path / "my-claude.exe"
    exe.write_text("")
    monkeypatch.setenv("RAVAN_CLAUDE_EXE", str(exe))
    assert providers.ClaudeProvider().executable() == str(exe)
