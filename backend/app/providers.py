"""Bring-Your-Own-Agent providers.

Each provider wraps an official, unmodified CLI in its documented non-interactive mode,
running under the owner's own login. No consumer-UI automation, no credential reading.
Arguments are always passed as a list (never through a shell). The prompt goes via stdin
or argv, the schema via file, and the working directory is a per-task scoped folder.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from .schemas import REPORT_JSON_SCHEMA

HOME = Path.home()


def _registry_paths() -> list[str]:
    """The PATH Windows gives NEW programs: a CLI installed after RAVAN started is listed here, not in os.environ."""
    if sys.platform != "win32":
        return []
    import winreg
    out = []
    for root, key in ((winreg.HKEY_CURRENT_USER, "Environment"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
        try:
            with winreg.OpenKey(root, key) as k:
                out.append(os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]))
        except OSError:
            pass
    return out


def _which(name: str) -> str | None:
    return shutil.which(name, path=os.pathsep.join([os.environ.get("PATH", ""), *_registry_paths()]))


_appx_cache: dict[str, tuple[float, str | None]] = {}


def _store_app_exe(package: str, rel: str) -> str | None:
    """Exe inside a Microsoft Store app (WindowsApps can't be listed, but the package can be asked for its folder).
    Cached for a minute: it starts PowerShell."""
    if sys.platform != "win32":
        return None
    hit = _appx_cache.get(package)
    if hit and time.monotonic() - hit[0] < 60:
        return hit[1]
    code, out = _run(["powershell", "-NoProfile", "-Command", f"(Get-AppxPackage -Name {package}).InstallLocation"], 15)
    exe = Path(out.strip().splitlines()[0]) / rel if code == 0 and out.strip() else None
    found = str(exe) if exe and exe.is_file() else None
    _appx_cache[package] = (time.monotonic(), found)
    return found


@dataclass
class Invocation:
    argv: list[str]
    stdin: str | None
    result_file: Path        # where the provider's raw final output lands


@dataclass
class Capabilities:
    non_interactive: bool
    web_research: str        # "yes" | "no" | "unverified"
    structured_output: bool
    cancellable: bool = True
    checks_only: bool = False  # too slow for searches: only re-checks clients others found (unless it is the only one)
    notes: list[str] = field(default_factory=list)


class ResearchProvider:
    id: str = ""
    name: str = ""
    candidates: list[Path] = []
    env_var: str = ""

    def executable(self) -> str | None:
        override = os.environ.get(self.env_var)
        if override and Path(override).is_file():
            return override
        found = _which(self.id)
        if found:
            return found
        return next((str(p) for p in self.candidates if p.is_file()), None)

    def check_availability(self) -> dict:
        exe = self.executable()
        out = {"id": self.id, "name": self.name, "executable": exe, "installed": bool(exe),
               "version": None, "authenticated": None, "auth_detail": None}
        if not exe:
            return out
        out["version"] = _run([exe, "--version"])[1].strip()[:80] or None
        out["authenticated"], out["auth_detail"] = self._auth(exe)
        return out

    def _auth(self, exe) -> tuple[bool | None, str]:
        return None, "no documented non-interactive auth check"

    def login_argv(self) -> list[str] | None:
        """The tool's OWN sign-in command. RAVAN only starts it in a window the owner uses; it never sees credentials."""
        exe = self.executable()
        return [exe, *self.login_args] if exe else None

    login_args: tuple[str, ...] = ()

    def get_capabilities(self) -> Capabilities:
        raise NotImplementedError

    def build(self, prompt: str, run_dir: Path, timeout_s: int) -> Invocation:
        raise NotImplementedError

    def parse(self, inv: Invocation, stdout: str) -> tuple[dict | None, dict]:
        """Return (report_dict or None, usage info)."""
        raise NotImplementedError


def _run(argv, timeout=30) -> tuple[int, str]:
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, encoding="utf-8",
                           errors="replace", stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, str(e)


def _write_schema(run_dir: Path) -> Path:
    p = run_dir / "schema.json"
    p.write_text(json.dumps(REPORT_JSON_SCHEMA), encoding="utf-8")
    return p


class ClaudeProvider(ResearchProvider):
    id, name, env_var = "claude", "Anthropic Claude Code", "RAVAN_CLAUDE_EXE"
    login_args = ("auth", "login")
    candidates = [HOME / ".local/bin/claude.exe", HOME / ".local/bin/claude"]

    def _auth(self, exe):
        code, out = _run([exe, "auth", "status"])
        try:
            d = json.loads(out[out.index("{"):])
            return bool(d.get("loggedIn")), f"{d.get('authMethod')} ({d.get('subscriptionType')})"
        except (ValueError, KeyError):
            return None, out.strip()[:200]

    def get_capabilities(self):
        return Capabilities(True, "yes", True, notes=[
            "claude -p with --json-schema; tools restricted to WebSearch,WebFetch",
            "Runs the unmodified CLI under the owner's own subscription login",
            "Do not use --bare: it ignores subscription OAuth and requires an API key"])

    def build(self, prompt, run_dir, timeout_s):
        schema = json.dumps(REPORT_JSON_SCHEMA)
        argv = [self.executable(), "-p", "--output-format", "json", "--json-schema", schema,
                "--tools", "WebSearch,WebFetch", "--allowedTools", "WebSearch,WebFetch",
                "--no-session-persistence"]
        return Invocation(argv, prompt, run_dir / "stdout.txt")

    def parse(self, inv, stdout):
        d = json.loads(stdout[stdout.index("{"):])
        usage = {k: d.get(k) for k in ("duration_ms", "num_turns", "total_cost_usd", "is_error", "subtype")}
        if d.get("is_error"):
            raise RuntimeError(str(d.get("result"))[:500])
        return d.get("structured_output"), usage


class CodexProvider(ResearchProvider):
    id, name, env_var = "codex", "OpenAI Codex", "RAVAN_CODEX_EXE"
    login_args = ("login",)
    # The .sandbox-bin copy lacks codex-code-mode-host.exe, so its web tool cannot start (Phase 0 finding).
    candidates = [HOME / ".codex/.sandbox-bin/codex.exe"]

    def executable(self):
        override = os.environ.get(self.env_var)
        if override and Path(override).is_file():
            return override
        # The Codex desktop app records its full CLI location (WindowsApps can't be listed, only opened by path).
        try:
            cfg = (HOME / ".codex/config.toml").read_text(encoding="utf-8")
            m = re.search(r"""CODEX_CLI_PATH\s*=\s*['"]([^'"]+codex\.exe)['"]""", cfg)
            if m and Path(m.group(1)).is_file():
                return m.group(1)
        except OSError:
            pass
        # config.toml missing or pointing at an old version after an app update: ask Windows where the app is now
        return (_store_app_exe("OpenAI.Codex", r"app\resources\codex.exe") or _which("codex")
                or next((str(p) for p in self.candidates if p.is_file()), None))

    def _auth(self, exe):
        code, out = _run([exe, "login", "status"])
        return (code == 0 and "logged in" in out.lower()), out.strip()[:200]

    def get_capabilities(self):
        return Capabilities(True, "yes", True, notes=[
            "codex --search exec with --output-schema; read-only sandbox; --ignore-user-config",
            "Shares the ChatGPT plan's Codex usage limits (5-hour window)"])

    def build(self, prompt, run_dir, timeout_s):
        schema = _write_schema(run_dir)
        last = run_dir / "last_message.json"
        argv = [self.executable(), "--search", "exec", "--ignore-user-config", "--skip-git-repo-check",
                "--ephemeral", "--sandbox", "read-only", "--output-schema", str(schema),
                "-o", str(last), "--json", "-C", str(run_dir), "-"]
        return Invocation(argv, prompt, last)

    def parse(self, inv, stdout):
        usage, err = {}, None
        for line in stdout.splitlines():
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get("type") == "turn.completed":
                usage = e.get("usage") or {}
            elif e.get("type") in ("turn.failed", "error"):
                err = (e.get("error") or {}).get("message") or e.get("message")
        if not inv.result_file.is_file():
            raise RuntimeError(err or "codex produced no final message")
        return json.loads(inv.result_file.read_text(encoding="utf-8")), usage


class AntigravityProvider(ResearchProvider):
    id, name, env_var = "antigravity", "Google Antigravity (agy)", "RAVAN_AGY_EXE"
    candidates = [HOME / ".gemini/bin/agy.exe", HOME / ".gemini/bin/agy"]

    def _auth(self, exe):
        # `agy usage` reads the signed-in account's quota, so it only works when signed in
        code, out = _run([exe, "usage"])
        left = re.findall(r"(Weekly|Five Hour) Limit Remaining\s+(\d+%)", out)
        if code == 0 and left:
            return True, "Google account; " + ", ".join(f"{n.lower()} limit {p} left" for n, p in left)
        if code != 0 or re.search(r"sign.?in|log.?in|auth", out, re.I):
            return False, out.strip()[:200] or f"agy usage failed (exit {code})"
        return None, out.strip()[:200]

    def get_capabilities(self):
        return Capabilities(True, "yes", True, checks_only=True, notes=[
            "Used for second checks, not searches: a search takes about 10 minutes",
            "agy 1.5.23 (2026-12-03): a real client search returned a valid report with real source pages and quotes "
            "(about 10 minutes); Google redirect links, if any, are resolved by RAVAN",
            "Tool actions needing approval are soft-denied in headless mode"])

    def build(self, prompt, run_dir, timeout_s):
        schema = _write_schema(run_dir)
        argv = [self.executable(), "-p", prompt, "--output-format", "json", "--json-schema", str(schema),
                "--print-timeout", f"{max(60, timeout_s - 45)}s"]  # finish before RAVAN's own limit
        return Invocation(argv, None, run_dir / "stdout.txt")

    def parse(self, inv, stdout):
        d = json.loads(stdout[stdout.index("{"):])
        out = d.get("structured_output")
        text = d.get("response", d.get("result"))  # agy 1.5.x puts the answer in "response"
        if out is None and isinstance(text, str):
            try:
                out = json.loads(text[text.index("{"):text.rindex("}") + 1])
            except ValueError:
                pass
        return out, {k: v for k, v in d.items() if k not in ("structured_output", "result", "response")}


PROVIDERS: dict[str, ResearchProvider] = {p.id: p for p in (ClaudeProvider(), CodexProvider(), AntigravityProvider())}


class FixtureProvider(ResearchProvider):
    """UI tests only. With RAVAN_FIXTURE_AGENT=1 it replaces EVERY real agent, so end-to-end tests can press
    Start without running Claude, Codex or Antigravity. It returns one lead titled 'TEST FIXTURE - not real'."""
    id, name = "fixture", "Test fixture agent (UI tests only)"

    def executable(self):
        return sys.executable

    def login_argv(self):
        return None  # nothing to sign in to

    def check_availability(self) -> dict:
        return {"id": self.id, "name": self.name, "executable": sys.executable, "installed": True,
                "version": "test", "authenticated": True, "auth_detail": "test fixture"}

    def get_capabilities(self):
        return Capabilities(True, "yes", True, notes=["test fixture: never use outside UI tests"])

    def build(self, prompt, run_dir, timeout_s):
        script = Path(__file__).resolve().parents[1] / "tests" / "fake_agent.py"
        return Invocation([sys.executable, str(script), "ok"], prompt, run_dir / "stdout.txt")

    def parse(self, inv, stdout):
        return json.loads(stdout), {}


if os.environ.get("RAVAN_FIXTURE_AGENT") == "1":
    PROVIDERS = {"fixture": FixtureProvider()}
