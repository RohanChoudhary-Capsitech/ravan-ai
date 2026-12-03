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


def test_each_tool_signs_in_with_its_own_command(tmp_path, monkeypatch):
    exe = str(tmp_path / "x.exe")
    for p in providers.PROVIDERS.values():
        monkeypatch.setattr(p, "executable", lambda: exe)
    assert providers.PROVIDERS["claude"].login_argv() == [exe, "auth", "login"]
    assert providers.PROVIDERS["codex"].login_argv() == [exe, "login"]
    assert providers.PROVIDERS["antigravity"].login_argv() == [exe]  # agy signs in on its first interactive run


def test_sign_in_endpoint_opens_the_tools_own_login(monkeypatch):
    from app import main
    from fastapi.testclient import TestClient
    started = []
    monkeypatch.setattr(main.subprocess, "Popen", lambda argv, **kw: started.append(argv))
    monkeypatch.setattr(main.sys, "platform", "win32")
    monkeypatch.setattr(main.subprocess, "CREATE_NEW_CONSOLE", 16, raising=False)
    monkeypatch.setattr(providers.PROVIDERS["codex"], "executable", lambda: r"C:\tools\codex.exe")
    with TestClient(main.app) as c:
        r = c.post("/api/agents/codex/login", json={"confirm": True})
        assert r.status_code == 200 and r.json()["command"] == "codex login"
        assert started == [[r"C:\tools\codex.exe", "login"]]
        # a plain form post from another website can't trigger it, and unknown tools are refused
        assert c.post("/api/agents/codex/login", data={"confirm": "true"}).status_code == 422
        assert c.post("/api/agents/nope/login", json={"confirm": True}).status_code == 404
    assert len(started) == 1


def test_ravan_login_runs_only_signed_out_tools(monkeypatch, capfd):
    import importlib.util
    import sys
    spec = importlib.util.spec_from_file_location("check_agents", providers.Path(__file__).resolve().parents[2] / "scripts" / "check_agents.py")
    ca = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ca)
    monkeypatch.setattr(ca, "report", lambda: None)

    class Tool:
        def __init__(self, name):
            self.name = name

        def login_argv(self):
            return [sys.executable, "-c", f"print('sign-in ran for {self.name}')"]

    ca.login([(Tool("A"), {"installed": True, "authenticated": False}),
              (Tool("B"), {"installed": True, "authenticated": True}),
              (Tool("C"), {"installed": False, "authenticated": None})], ask=False)
    out = capfd.readouterr().out
    assert "sign-in ran for A" in out and "for B" not in out and "for C" not in out


def test_antigravity_sign_in_is_read_from_its_usage_command(monkeypatch):
    from app import providers as P
    agy = P.AntigravityProvider()
    ok = "Gemini Models\tWeekly Limit Remaining\t86%\tx\nGemini Models\tFive Hour Limit Remaining\t84%\ty\n"
    monkeypatch.setattr(P, "_run", lambda argv, timeout=30: (0, ok))
    assert agy._auth("agy") == (True, "Google account; weekly limit 86% left, five hour limit 84% left")
    monkeypatch.setattr(P, "_run", lambda argv, timeout=30: (1, "Please sign in first"))
    assert agy._auth("agy")[0] is False
